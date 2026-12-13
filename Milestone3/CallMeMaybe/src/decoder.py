import numpy as np


def argmax_allowed(logits: list[float], allowed: list[int]) -> int:
    """Return the allowed token id with the highest logit."""

    if not allowed:
        raise ValueError("No allowed tokens to choose from")

    scores = np.array(logits)[allowed]

    return allowed[int(np.argmax(scores))]
