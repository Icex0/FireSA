"""Shared output helpers."""

import colorama

colorama.init()

GREEN = "\033[92m"
RED = "\033[91m"
YELLOW = "\033[93m"
RESET = "\033[0m"


def info(msg: str) -> None:
    """Print an info message with [+] prefix."""
    print(f"{GREEN}[+]{RESET} {msg}")


def warn(msg: str) -> None:
    """Print a warning message with [!] prefix."""
    print(f"{YELLOW}[!]{RESET} {msg}")


def error(msg: str) -> None:
    """Print an error message with [-] prefix."""
    print(f"{RED}[-]{RESET} {msg}")
