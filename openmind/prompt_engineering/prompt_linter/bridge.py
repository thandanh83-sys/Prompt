"""Allowlisted local JSON bridge for the provider-independent Prompt Linter."""
import json
import sys
from pathlib import Path

REPOSITORY_ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPOSITORY_ROOT))

from library.prompt_engineering.prompt_linter import classify_prompt
from library.prompt_engineering.prompt_linter.engine import finalize_evaluation
from library.prompt_engineering.prompt_linter.evaluation_contract import prepare_evaluation
from library.prompt_engineering.prompt_linter.error_rules import ERROR_RULES


def dispatch(payload):
    operation = payload.get("operation")
    if operation == "classify_prompt":
        return classify_prompt(payload.get("prompt"))
    if operation == "prepare_evaluation":
        return prepare_evaluation(payload.get("prompt"))
    if operation == "finalize_evaluation":
        return finalize_evaluation(payload.get("prepared"), payload.get("report"))
    if operation == "list_error_rules":
        return ERROR_RULES
    raise ValueError("Unsupported Prompt Linter operation")


def main():
    try:
        payload = json.load(sys.stdin)
        if not isinstance(payload, dict):
            raise ValueError("Bridge input must be a JSON object")
        result = dispatch(payload)
        sys.stdout.write(json.dumps({"ok": True, "result": result}, ensure_ascii=False))
    except Exception as error:
        sys.stdout.write(json.dumps({"ok": False, "error": str(error)}, ensure_ascii=False))
        sys.exit(1)


if __name__ == "__main__":
    main()
