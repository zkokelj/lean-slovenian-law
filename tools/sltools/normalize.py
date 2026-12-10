"""Text normalisation for PIS HTML fragments."""
import re

_BLOCK_TAG = re.compile(r"</?(?:div|p|br)\b[^>]*>", re.IGNORECASE)
_TAG = re.compile(r"<[^>]*>")
_WS = re.compile(r"\s+")


def normalize(text: str) -> str:
    """Strip HTML tags, turn NBSP into a space, collapse whitespace, strip."""
    text = _BLOCK_TAG.sub(" ", text)  # block tags separate words
    text = _TAG.sub("", text)  # inline tags (a, span, ...) do not
    text = text.replace("\xa0", " ")
    return _WS.sub(" ", text).strip()
