"""Strict, local JSON object extraction; no network or model dependency."""
import json
import re


def extract_json(text: str) -> str:
    if not isinstance(text, str) or not text.strip():
        return ""
    text = text.strip()
    try:
        json.loads(text)
        return text
    except json.JSONDecodeError:
        pass

    match = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", text, re.DOTALL)
    if match:
        candidate = match.group(1).strip()
        try:
            json.loads(candidate)
            return candidate
        except json.JSONDecodeError:
            pass

    decoder = json.JSONDecoder()
    for index, char in enumerate(text):
        if char == "{":
            try:
                _, end_index = decoder.raw_decode(text[index:])
                return text[index:index + end_index]
            except json.JSONDecodeError:
                continue
    return ""
