import re
import unicodedata


def normalize_tamil_text(text: str) -> str:
    """Normalize Tamil text to Unicode NFC and clean invisible whitespace noise."""
    if not text:
        return ""

    # 1. Standardize composed Tamil characters (e.g., கெ + ா -> கொ)
    text = unicodedata.normalize("NFC", text)

    # 2. Remove zero-width characters often copied from web pages
    text = re.sub(r"[\u200b\u200c\u200d\ufeff]", "", text)

    # 3. Normalize Windows/Mac line endings to \n
    text = text.replace("\r\n", "\n").replace("\r", "\n")

    # 4. Collapse extra spaces/tabs inside lines while keeping line breaks
    cleaned_lines = [re.sub(r"[ \t]+", " ", line).strip() for line in text.split("\n")]
    return "\n".join(cleaned_lines).strip()