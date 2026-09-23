"""Utilities for extracting and formatting sender information."""

from utils.email_helpers import clean_name, extract_name


def get_sender_name(*, ai_sender_name: str | None, sender_email: str) -> str:
    """Return the best available display name for a sender.

    Prioritizes AI-extracted name, falls back to email parsing, then "Sir".

    Args:
        ai_sender_name: Name extracted by AI classifier (may be None).
        sender_email: Email address of the sender.

    Returns:
        Display name for the sender.
    """
    name = clean_name(ai_sender_name)
    if name:
        return name

    parsed = clean_name(extract_name(sender_email))
    return parsed or "Sir"

