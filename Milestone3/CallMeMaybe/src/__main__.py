import argparse
import json
import os
import sys
import time

from typing import TypeVar
from pydantic import TypeAdapter

from llm_sdk import Small_LLM_Model
from src.constraints import TokenTables
from src.decoder import generate_parameters, select_function
from src.models import FunctionCall, FunctionDef, PromptItem
from src.ui import log, spinner
from src.vocab import Vocab

T = TypeVar("T")


def parse_args() -> argparse.Namespace:
    """Read the command line options."""

    parser = argparse.ArgumentParser(
        description="Turn natural language requests into function calls"
    )
    parser.add_argument(
        "--functions_definition",
        default="data/input/functions_definition.json",
        help="JSON file with the available functions",
    )
    parser.add_argument(
        "--input",
        default="data/input/function_calling_tests.json",
        help="JSON file with the prompts",
    )
    parser.add_argument(
        "--output",
        default="data/output/function_calls.json",
        help="where the results are written",
    )

    return parser.parse_args()


def load_list(path: str, adapter: TypeAdapter[list[T]]) -> list[T]:
    """Read a JSON file that holds a list and validate every item."""

    try:
        with open(path, encoding="utf-8") as f:
            return adapter.validate_json(f.read())
    except OSError as exc:
        raise ValueError(f"Cannot read {path}: {exc}") from exc
    except ValueError as exc:
        raise ValueError(f"Invalid content in {path}: {exc}") from exc


def write_output(path: str, result: list[FunctionCall]) -> None:
    """Write the results as a JSON list, creating the folder if needed."""

    folder = os.path.dirname(path)

    if folder:
        os.makedirs(folder, exist_ok=True)

    data = [item.model_dump() for item in result]

    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)


def main() -> int:
    """Run the whole pipeline and return the exit code."""

    args = parse_args()

    try:
        functions = load_list(
            args.functions_definition, TypeAdapter(list[FunctionDef])
        )
        prompts = load_list(args.input, TypeAdapter(list[PromptItem]))
    except ValueError as exc:
        log(f"Error: {exc}", "red")
        return 1

    if not functions:
        log("Error: no functions defined", "red")
        return 1

    try:
        with spinner("Loading the model..."):
            model = Small_LLM_Model(device="cpu")
            vocab = Vocab.from_file(model.get_path_to_vocab_file())
            tables = TokenTables.from_vocab(vocab)
    except Exception as exc:
        log(f"Error: could not load the model: {exc}", "red")
        return 1

    start = time.perf_counter()
    results: list[FunctionCall] = []

    for n, item in enumerate(prompts, 1):
        log(f"[{n}/{len(prompts)}] {item.prompt}")

        try:
            fn = select_function(model, functions, item.prompt)
            params = generate_parameters(model, tables, fn, item.prompt)
        except Exception as exc:
            log(f"  skipped: {exc}", "yellow")
            continue

        results.append(
            FunctionCall(prompt=item.prompt, name=fn.name, parameters=params)
        )
        log(f"  {fn.name} {params}", "green")

    try:
        write_output(args.output, results)
    except OSError as exc:
        log(f"Error: cannot write {args.output}: {exc}", "red")
        return 1

    elapsed = time.perf_counter() - start
    log(
        f"Done: {len(results)} / {len(prompts)} prompts in {elapsed:.1f}s"
        f"-> {args.output}",
        "cyan",
    )

    return 0


if __name__ == "__main__":
    sys.exit(main())
