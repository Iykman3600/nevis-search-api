import re

_NON_ALPHANUMERIC = re.compile(r"[^a-z0-9]")


def normalize(text: str) -> str:
    """Lowercase and drop everything except a-z and 0-9 ("NevisWealth" -> "neviswealth")."""
    return _NON_ALPHANUMERIC.sub("", text.lower())
