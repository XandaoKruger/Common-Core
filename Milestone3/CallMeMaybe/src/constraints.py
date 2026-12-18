from pydantic import BaseModel
from src.vocab import Vocab


class TokenTables(BaseModel):
    """Token ids grouped by the kind of text they produce."""

    id_to_text: dict[int, str]
    digits: list[int]
    minus: int
    dot: int
    string_content: list[int]
    quote_tokens: list[tuple[int, str]]
    struct_tokens: list[tuple[int, str]]

    @classmethod
    def from_vocab(cls, vocab: Vocab) -> "TokenTables":
        """Classify every token of the vocabulary once."""

        texts = vocab.id_to_text
        by_text = {text: token_id for token_id, text in texts.items()}

        return cls(
            id_to_text=texts,
            digits=[by_text[d] for d in "0123456789"],
            minus=by_text["-"],
            dot=by_text["."],
            string_content=[
                i for i, t in texts.items()
                if t and not any(c in t for c in '"\n\r\ufffd')
            ],
            quote_tokens=[
                (i, t) for i, t in texts.items() if t.startswith('"')
            ],
            struct_tokens=[
                (i, t) for i, t in texts.items() if t[:1] in (",", "}")
            ],
        )


def closers_for (
        tokens: list[tuple[int, str]], forced: str, skip: int
) -> dict[int, str]:
    """Find the tokens that already start writing the text `forced`.

    `skip` is how many leading characters of a token do not count
    (1 for the quote that closes a string). Each token id maps to
    the part of `forced` that is still left to write after it.
    """

    result: dict[int, str] = {}

    for token_id, text in tokens:
        used = text[skip:]
        if forced.startswith(used):
            result[token_id] = forced[len(used):]

    return result


def number_ids(tables: TokenTables, text: str, integer: bool) -> list[int]:
    """Ids that may extend the number typed so far (closers excluded)."""

    if text == "":
        return tables.digits + [tables.minus]

    if text in ("0", "-0"):
        return [] if integer else [tables.dot]

    ids = list(tables.digits)

    if text != "-" and not integer and "." not in text:
        ids.append(tables.dot)

    return ids
