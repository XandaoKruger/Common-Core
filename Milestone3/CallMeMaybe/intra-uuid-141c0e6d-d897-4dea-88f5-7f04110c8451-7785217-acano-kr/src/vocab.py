import json
from pydantic import BaseModel


def bytes_to_unicode() -> dict[int, str]:
    """GPT-2 byte -> printable unicode char table."""

    bs = (
        list(range(ord("!"), ord("~") + 1))
        + list(range(ord("¡"), ord("¬") + 1))
        + list(range(ord("®"), ord("ÿ") + 1))
    )

    cs = bs[:]
    n = 0

    for b in range(256):
        if b not in bs:
            bs.append(b)
            cs.append(256 + n)
            n += 1

    return dict(zip(bs, (chr(c) for c in cs)))


class Vocab(BaseModel):
    """Maps token ids to the real text they produce."""

    id_to_text: dict[int, str]

    @classmethod
    def from_file(cls, path: str) -> "Vocab":
        """Load vocab.json and build the id -> text table."""

        try:
            with open(path, encoding="utf-8") as f:
                raw: dict[str, int] = json.load(f)
        except (OSError, json.JSONDecodeError) as exc:
            raise ValueError(f"Cannot read vocab file {path}: {exc}") from exc

        byte_of = {ch: b for b, ch in bytes_to_unicode().items()}
        table: dict[int, str] = {}

        for token, token_id in raw.items():
            data = bytes(byte_of[c] for c in token)
            table[token_id] = data.decode("utf-8", errors="replace")

        return cls(id_to_text=table)
