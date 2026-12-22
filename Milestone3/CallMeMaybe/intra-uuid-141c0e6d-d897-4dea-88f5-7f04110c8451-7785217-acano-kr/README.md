*This project has been created as part of the 42 curriculum by acano-kr.*

# Call Me Maybe

 <p align="center">
  <a href="https://github.com/XandaoKruger"><img src="https://img.shields.io/badge/GitHub-acano--kr-181717?style=for-the-badge&logo=github" alt="acano-kr"/></a>

## Description

Introduction to function calling in LLMs. The program turns natural
language requests (e.g. "What is the sum of 2 and 3?") into structured
function calls (`fn_add_numbers` with `a=2.0, b=3.0`). It does not run
the functions: it only chooses the function and extracts its arguments.
It uses the small `Qwen/Qwen3-0.6B` model with **constrained decoding**
so the output is always valid JSON that follows the given schema.

## Instructions

    make install        # uv sync
    make run            # uses the default files in data/
    uv run python -m src --functions_definition <file> \
        --input <file> --output <file>
    make lint           # flake8 + mypy
    make lint-strict    # flake8 + mypy --strict

Requirements: Python 3.10+ and `uv`. The first run downloads the model
(about 1 GB) from Hugging Face.

## Algorithm explanation

At each step the model returns one logit per token of its vocabulary.
Instead of taking the best token overall, the program first builds the
set of token ids that are valid at that position and takes the best
logit among them only. The JSON structure (`{"name": "`, keys, commas,
braces) is written by the program, and the model only decides where
there is a real choice:

1. **Function name.** Every function name is tokenized into an id
   sequence. The next token is only allowed to continue one of those
   sequences. With a single option the model is not called.
2. **Numbers.** Only digit, `-` and `.` tokens, following number syntax
   (no leading zeros, one dot, at least one digit before closing).
3. **Strings.** Any token without a double quote, newline or broken
   UTF-8 byte, plus the tokens that close the string.
4. **Booleans.** Choice between the token sequences of `true`/`false`.

Closing tokens are accepted when they start writing the text that
would be forced anyway (e.g. `",` closes a string and starts the
comma). Generated text is read back into Python values and written
with `json.dump`, so numbers are floats and escapes are correct.

## Design decisions

- Structure is forced, not generated: no syntax errors and fewer calls.
- Two prompts per request: all functions to choose one, then only the
  chosen function to extract its arguments (shorter, faster).
- `Vocab` rebuilds the real text of each token from `vocab.json`
  (GPT-2 byte-to-unicode mapping) to know what each id writes.
- All classes use pydantic. `rich` is used only for terminal feedback,
  with a plain `print` fallback.
- Errors are handled per prompt: a failing prompt is skipped with a
  warning and the others are processed.

## Performance analysis

- Accuracy on the provided examples: <fill in, e.g. 11/11 functions,
  X/11 arguments>.
- Speed: <fill in> seconds for <N> prompts on <your machine>.
- Reliability: the output is always parseable JSON.

## Challenges faced

- Tokens that fuse a quote with punctuation (`",`), solved by accepting
  closing tokens that start the forced text.
- Regular expressions need backslashes: the model writes them as in
  JSON and they are decoded back.
- No KV cache in the SDK: each step recomputes the whole context, so
  the number of model calls was minimized.

## Testing strategy

<Describe what you really did: the provided examples, empty strings,
large numbers, negative numbers, special characters, missing and
invalid input files, functions with several parameters, lint.>

## Example usage

    $ make run
    [1/11] What is the sum of 2 and 3?
      fn_add_numbers {'a': 2.0, 'b': 3.0}

## Resources

- Qwen3 model card (Hugging Face): https://huggingface.co/Qwen/Qwen3-0.6B
- Vaswani et al., *Attention Is All You Need* (2017).
- Sennrich et al., *Neural Machine Translation of Rare Words with
  Subword Units* (BPE, 2016).
- Willard and Louf, *Efficient Guided Generation for LLMs* (2023).
- pydantic and uv documentation.

**Use of AI:** Claude was used as a tutor: to explain tokens, logits and
constrained decoding, to review code.