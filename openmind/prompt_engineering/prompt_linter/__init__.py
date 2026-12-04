"""Provider-independent Prompt Linter primitives.

This package contains deterministic classification, rubric configuration,
error definitions, report validation, and weighted scoring. It does not
perform model inference or make network/API calls.
"""
from .rules_v38 import classify_prompt, get_criteria_by_type
from .validator import (
    ReportValidationError,
    calculate_final_score,
    validate_full_report,
    validate_scores_only,
)

__all__ = [
    "classify_prompt",
    "get_criteria_by_type",
    "ReportValidationError",
    "calculate_final_score",
    "validate_full_report",
    "validate_scores_only",
]
