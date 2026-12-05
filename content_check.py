import re

BLOCK_HINTS = (
    "captcha", "unusual traffic", "access denied", "verify you are human",
    "just a moment", "robot or human", "are you a robot", "log in to",
    "sign in to", "enable javascript", "request blocked", "pardon our interruption",
)


def looks_real(text: str, must: list[str] | None = None) -> bool:
    """Return True only when the page holds real data, not a block page or an empty shell."""
    if not text:
        return False
    if must:  # patterns for the data you need, such as a price or a follower count
        return all(re.search(p, text) for p in must)
    if len(text) < 800:  # empty shells and most block pages are short
        return False
    return len(text) > 5000 or not any(h in text.lower() for h in BLOCK_HINTS)
