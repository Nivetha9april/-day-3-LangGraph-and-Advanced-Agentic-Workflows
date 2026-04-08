"""
Moderation logic to determine if content is clean or flagged.
"""

# Hardcoded bad words for simple toxicity detection
BAD_WORDS = ["badword", "toxic", "spam", "hate", "abuse"]


def is_content_flagged(content: str) -> bool:
    """
    Check if the given content contains any flagged words.

    Args:
        content (str): The string content to verify.

    Returns:
        bool: True if the content is flagged as toxic/bad, False otherwise.
    """
    content_lower = content.lower()
    for word in BAD_WORDS:
        if word in content_lower:
            return True
    return False
