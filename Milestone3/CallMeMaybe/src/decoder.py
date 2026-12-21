import json
import numpy as np

from typing import Any
from llm_sdk import Small_LLM_Model
from src.models import FunctionDef
from src.constraints import TokenTables, closers_for, number_ids

PREFIX = '{"name": "'
KINDS = ("number", "integer", "string", "boolean")
MAX_STRING_TOKENS = 64
MAX_NUMBER_TOKENS = 32
EXAMPLES = (
    "Examples with other functions:\n"
    "Request: Count the words in 'one two'\n"
    '{"name": "fn_count", "parameters": {"text": "one two"}}\n'
    "Request: Run 'DELETE FROM t WHERE id = 1' on the test database\n"
    '{"name": "fn_run", "parameters": {"query": "DELETE FROM t WHERE '
    'id = 1", "database": "test"}}\n'
    "Request: Open /var/log/app.log\n"
    '{"name": "fn_open", "parameters": {"path": "/var/log/app.log"}}\n'
    'Request: Print Say "hi" now\n'
    '{"name": "fn_print", "parameters": {"text": "Say \\"hi\\" now"}}\n'
)


def build_prompt(functions: list[FunctionDef], user_prompt: str) -> str:
    """Build a ChatML prompt that ends exactly where the answer starts."""

    lines: list[str] = []

    for fn in functions:
        params = ", ".join(
            f"{name} ({spec.type})" for name, spec in fn.parameters.items()
        )
        lines.append(f"- {fn.name}: {fn.description} Parameters: {params}")

    catalog = "\n".join(lines)

    return (
        "<|im_start|>system\n"
        "You turn a request into a function call. "
        "Available functions:\n"
        f"{catalog}\n"
        + EXAMPLES
        + "Copy string values exactly from the request: "
        "do not shorten, extend "
        "or reword them, and keep full file paths. "
        "Do not include the quotes that wrap the whole value in the request. "
        "Inside a value, write a double quote as \\\". "
        "Write regular expressions in Python syntax. "
        "Answer with a JSON object only.<|im_end|>\n"
        "<|im_start|>user\n"
        f"{user_prompt}<|im_end|>\n"
        "<|im_start|>assistant\n"
        "<think>\n\n</think>\n\n"
    )


def encode_ids(model: Small_LLM_Model, text: str) -> list[int]:
    """Encode text and return its token ids as a plain list."""

    ids: list[int] = model.encode(text)[0].tolist()
    return ids


def argmax_allowed(logits: list[float], allowed: list[int]) -> int:
    """Return the allowed token id with the highest logit."""

    if not allowed:
        raise ValueError("No allowed tokens to choose from")

    scores = np.array(logits)[allowed]

    return allowed[int(np.argmax(scores))]


def pick_sequence(
        model: Small_LLM_Model,
        context: list[int],
        candidates: list[list[int]],
) -> int:
    """Let the LLM choose one of the candidate id sequences.

    Returns the index of the chosen candidate. When only one token is
    possible the model is not asked.
    """

    chosen: list[int] = []

    while chosen not in candidates:
        k = len(chosen)
        alive = [c for c in candidates if c[:k] == chosen and len(c) > k]
        allowed = sorted({c[k] for c in alive})

        if len(allowed) == 1:
            next_id = allowed[0]
        else:
            logits = model.get_logits_from_input_ids(context + chosen)
            next_id = argmax_allowed(logits, allowed)

        chosen.append(next_id)

    return candidates.index(chosen)


def select_function(
        model: Small_LLM_Model,
        functions: list[FunctionDef],
        user_prompt: str,
) -> FunctionDef:
    """Let the LLM pick a function, constrained to the known names."""

    context = encode_ids(model, build_prompt(functions, user_prompt))
    context += encode_ids(model, PREFIX)
    candidates = [encode_ids(model, fn.name) for fn in functions]

    return functions[pick_sequence(model, context, candidates)]


def param_head(name: str, kind: str) -> str:
    """Text written before a value: the key, the colon, the open quote."""

    head = json.dumps(name) + ":"

    if kind == "string":
        return head
    if kind == "boolean":
        return head

    return head + " "


def generate_value(
        model: Small_LLM_Model,
        tables: TokenTables,
        ids: list[int],
        kind: str,
        forced: str,
) -> tuple[str, str]:
    """Generate one value token by token; `ids` grows in place.

    `forced` is the text that always follows the value. Returns the raw
    text of the value and the part of `forced` still left to write.
    """

    if kind == "boolean":
        options = [encode_ids(model, " true"), encode_ids(model, " false")]
        pick = pick_sequence(model, ids, options)
        ids += options[pick]
        return ("true", "false")[pick], forced

    is_string = kind == "string"
    closers = closers_for(
        tables.quote_tokens if is_string else tables.struct_tokens,
        forced,
        is_string,
    )
    text = ""
    if is_string:
        open_ids = [i for i, _ in tables.open_tokens]
        first = argmax_allowed(model.get_logits_from_input_ids(ids), open_ids)
        ids.append(first)
        text = tables.id_to_text[first][2:]
    limit = MAX_STRING_TOKENS if is_string else MAX_NUMBER_TOKENS

    for _ in range(limit):
        if is_string:
            pending = len(text) - len(text.rstrip("\\"))
            usable = [] if pending % 2 else list(closers)
            allowed = tables.string_content + usable
        else:
            allowed = number_ids(tables, text, kind == "integer")
            if text[-1:].isdigit():
                allowed += list(closers)

        logits = model.get_logits_from_input_ids(ids)
        next_id = argmax_allowed(logits, allowed)
        ids.append(next_id)

        if next_id in closers:
            content, rest = closers[next_id]
            return text + content, rest

        text += tables.id_to_text[next_id]

    return text, ('"' + forced) if is_string else forced


def convert_value(raw: str, kind: str) -> Any:
    """Turn the generated text into a Python value of the right type."""

    if kind == "number":
        return float(raw)
    if kind == "integer":
        return int(raw)
    if kind == "boolean":
        return raw == "true"

    try:
        return json.loads(f'"{raw}"')
    except json.JSONDecodeError:
        return raw.replace('\\"', '"')


def generate_parameters(
        model: Small_LLM_Model,
        tables: TokenTables,
        fn: FunctionDef,
        user_prompt: str,
) -> dict[str, Any]:
    """Generate the arguments of `fn`, constrained by their types."""

    specs = list(fn.parameters.items())

    for name, spec in specs:
        if spec.type not in KINDS:
            raise ValueError(f"Unsupported type '{spec.type}' for '{name}'")

    if not specs:
        return {}

    ids = encode_ids(model, build_prompt([fn], user_prompt))
    first_name, first_spec = specs[0]
    ids += encode_ids(
        model,
        PREFIX + fn.name + '", "parameters": {'
        + param_head(first_name, first_spec.type),
    )
    result: dict[str, Any] = {}

    for n, (name, spec) in enumerate(specs):
        if n + 1 < len(specs):
            next_name, next_spec = specs[n + 1]
            forced = ", " + param_head(next_name, next_spec.type)
        else:
            forced = "}}"

        raw, rest = generate_value(model, tables, ids, spec.type, forced)
        result[name] = convert_value(raw, spec.type)

        if rest:
            ids += encode_ids(model, rest)

    return result
