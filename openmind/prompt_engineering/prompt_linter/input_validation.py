"""Local input checks used before prompt classification."""
import re
import unicodedata

MAX_PROMPT_LENGTH = 5000


def normalize_prompt(text: str) -> str:
    if not isinstance(text, str):
        return ""
    return unicodedata.normalize("NFC", text).strip()


def is_insufficient_prompt(text: str) -> bool:
    if not isinstance(text, str):
        return True
    normalized = normalize_prompt(text)
    if not normalized:
        return True
    return re.search(r"[^\W\d_]", normalized, flags=re.UNICODE) is None


def validate_prompt_input(text: str, *, max_length: int = MAX_PROMPT_LENGTH) -> str:
    if not isinstance(text, str):
        raise ValueError("Prompt phải là chuỗi.")
    normalized = normalize_prompt(text)
    if not normalized:
        raise ValueError("Prompt không được để trống.")
    if len(normalized) > max_length:
        raise ValueError(f"Prompt vượt quá giới hạn {max_length} ký tự.")
    if is_insufficient_prompt(normalized):
        raise ValueError("Prompt chưa có nội dung chữ đủ để phân tích.")
    return normalized
