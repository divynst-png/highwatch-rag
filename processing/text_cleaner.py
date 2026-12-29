"""Text normalization helpers for extracted document content."""

import re
import unicodedata


def clean_text(text: str) -> str:
    """Normalize unicode, whitespace, line endings, and hyphenated line breaks."""
    if not text:
        return ""

    # Normalize unicode characters (e.g., smart quotes, ligatures, non-breaking spaces)
    text = unicodedata.normalize("NFKC", text)

    # Replace null bytes and non-breaking spaces
    text = text.replace("\x00", " ").replace("\u00a0", " ")

    # Normalize line endings
    text = text.replace("\r\n", "\n").replace("\r", "\n")

    # Fix words broken across lines with a hyphen (e.g., "compli-\nance" -> "compliance")
    text = re.sub(r"(\w)-\n(\w)", r"\1\2", text)

    # Trim trailing spaces on each line and collapse repeated spaces/tabs
    lines = [re.sub(r"[ \t]+", " ", line).strip() for line in text.split("\n")]
    text = "\n".join(lines)

    # Collapse 3+ consecutive newlines into a single paragraph break
    text = re.sub(r"\n{3,}", "\n\n", text)

    return text.strip()
