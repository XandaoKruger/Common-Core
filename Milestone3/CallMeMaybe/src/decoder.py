import numpy as np
from llm_sdk import Small_LLM_Model
from src.models import FunctionDef

PREFIX = '{"name": "'

def build_prompt(functions: list[FunctionDef], user_prompt: str) -> str:
    """Build a ChatML prompt that ends exactly where the answer starts."""

    lines: list[str] = []

    for fn in functions:
        params = ", ".join(
            f"{name} ({spec.type})" for name, spec in fn.parameters.items()
        )
        lines.append(f"- {fn.name}: {fn.description} Parameters: {params}")

    catalog = "\n".join(lines)

    return(
        "<|im_start|>system\n"
        "You turn a request into a function call. "
        "Available functions:\n"
        f"{catalog}\n"
        "Copy string values exactly from the request, without quotes. "
        "Write regular expressions in Python syntax. "
        "Answer with a JSON object only.<|im_end|>\n"
        "<|im_start|>user\n"
        f"{user_prompt}<|im_end|>\n"
        "<|im_start|>assistant\n"
        "<think>\n\n</think>\n\n"
    )

def encode_ids(model: Small_LLM_Model, text:str) -> list[int]:
    """Econde 'text' and returns its tokens ids as a plan list."""

    ids: list[int] = model.ecode(text)[0].tolist()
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
    
    Returnsthe index of the chosen candidate. When only one token is
    possible the model is not asked.
    """
     COMPLETAR


def select_function(
        model: Small_LLM_Model,
        functions: list[FunctionDef],
        user_prompt: str,
) -> FunctionDef:
    """Let the LLM pick a function, constrained to the known names."""

    text = build_prompt(functions, user_prompt)
    prompt_ids = model.encode(text)[0].tolist()
    prompt_ids += model.encode(PREFIX)[0].tolist()
    candidates =  [model.encode(fn.name)[0]. tolist() for fn in functions]
    chosen: list[int] = []

    while chosen not in candidates:
        k = len(chosen)
        alive = [c for c in candidates if c[:k] == chosen and len(c) > k]
        allowed = sorted({c[k] for c in alive})

        if len(allowed) == 1:
            next_id = allowed[0]
        else:
            logits = model.get_logits_from_input_ids(prompt_ids + chosen)
            next_id = argmax_allowed(logits, allowed)

        chosen.append(next_id)

    return functions[candidates.index(chosen)]
