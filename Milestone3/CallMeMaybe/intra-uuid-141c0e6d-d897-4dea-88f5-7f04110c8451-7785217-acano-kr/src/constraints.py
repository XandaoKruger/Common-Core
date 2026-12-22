from pydantic import BaseModel
from src.vocab import Vocab


def escaped_quotes(text: str) -> bool:
    """True if every double quote in the token is escaped by a backslash."""

    for k, c in enumerate(text):
        if c != '"':
            continue
        before = text[:k]
        slashes = len(before) - len(before.rstrip("\\"))
        if slashes % 2 == 0:
            return False

    return True


def first_quote(text: str) -> int:
    """Index of the first double quote not escaped by a backslash, or -1."""

    for k, c in enumerate(text):
        if c == '"':
            before = text[:k]
            if (len(before) - len(before.rstrip("\\"))) % 2 == 0:
                return k

    return -1


class TokenTables(BaseModel):
    """Token ids grouped by the kind of text they produce."""

    id_to_text: dict[int, str]
    digits: list[int]
    minus: int
    dot: int
    string_content: list[int]
    quote_tokens: list[tuple[int, str]]
    struct_tokens: list[tuple[int, str]]
    open_tokens: list[tuple[int, str]]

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
                if t
                and not any(c in t for c in "\n\r\ufffd")
                and escaped_quotes(t)
            ],
            quote_tokens=[
                (i, t) for i, t in texts.items()
                if first_quote(t) >= 0
                and not any(c in t[:first_quote(t)] for c in "\n\r\ufffd")
            ],
            struct_tokens=[
                (i, t) for i, t in texts.items() if t[:1] in (",", "}")
            ],
            open_tokens=[
                (i, t) for i, t in texts.items()
                if t.startswith(' "')
                and not any(c in t[2:] for c in "\n\r\ufffd")
                and escaped_quotes(t[2:])
            ],
        )


def closers_for(
        tokens: list[tuple[int, str]], forced: str, is_string: bool
) -> dict[int, tuple[str, str]]:
    """Find the tokens that already start writing the text `forced`.

    Each token id maps to (content, rest): the value text the token adds
    before the closing quote, and the part of `forced` still to write.
    """

    result: dict[int, tuple[str, str]] = {}

    for token_id, text in tokens:
        if is_string:
            p = first_quote(text)
            if p < 0:
                continue
            content, used = text[:p], text[p + 1:]
        else:
            content, used = "", text
        if forced.startswith(used):
            result[token_id] = (content, forced[len(used):])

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
