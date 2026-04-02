"""Shared HTTP utilities."""

from firesa.output import error


def print_api_error(context: str, response) -> None:
    """Print a concise API error message.

    Extracts the status code and message from a Google API error response.
    """
    try:
        data = response.json()
        err = data.get("error", {})
        message = err.get("message", response.text[:200]) if isinstance(err, dict) else str(err)
    except Exception:
        message = response.text[:200] if response.text else "empty response"

    error(f"{context} (HTTP {response.status_code}): {message}")
