"""Provider-free preparation pipeline for prompt evaluation."""
from .evaluation_contract import prepare_evaluation
from .json_utils import extract_json
from .validator import calculate_final_score, validate_full_report


def finalize_evaluation(prepared: dict, report: dict) -> dict:
    """Validate and score a report supplied by a CoreAI-native reasoning system."""
    if not isinstance(prepared, dict) or not isinstance(report, dict):
        raise TypeError("prepared and report must be dictionaries")
    criteria = prepared["criteria"]
    validate_full_report(
        report,
        criteria["main"],
        criteria["tech"],
        prepared["prompt"],
    )
    total = calculate_final_score(
        report["scores"],
        criteria["main"],
        criteria["tech"],
    )
    return {
        "prompt": prepared["prompt"],
        "type": prepared["classification"]["main_task"],
        "techniques": prepared["classification"]["techniques"],
        "domain": report["identified_domain"],
        "total": total,
        "scores": report["scores"],
        "errors": report["errors"],
        "rewrite": report["rewrite"],
    }
