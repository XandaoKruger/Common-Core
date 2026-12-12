import sys
from contextlib import contextmanager
from typing import Generator


try:
    from rich.console import Console
    from rich.text import Text
    CONSOLE: Console | None = Console(stderr=True)
except ImportError:
    CONSOLE = None


def log(message: str, style: str = "cyan") -> None:
    """Print a status line to stderr."""
    if CONSOLE is not None:
        CONSOLE.print(Text(message, style=style))
    else:
        print(message, file=sys.stderr)


@contextmanager
def spinner(message: str) -> Generator[None, None, None]:
    """Show a spinner while a slow block runs."""

    if CONSOLE is None:
        log(message)
        yield
    else:
        with CONSOLE.status(message):
            yield
