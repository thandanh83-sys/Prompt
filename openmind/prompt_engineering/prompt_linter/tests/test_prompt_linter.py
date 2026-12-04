import unittest

from library.prompt_engineering.prompt_linter import (
    ReportValidationError,
    calculate_final_score,
    classify_prompt,
    get_criteria_by_type,
    validate_full_report,
)
from library.prompt_engineering.prompt_linter.evaluation_contract import (
    build_evaluation_contract,
    prepare_evaluation,
)
from library.prompt_engineering.prompt_linter.input_validation import (
    is_insufficient_prompt,
    validate_prompt_input,
)
from library.prompt_engineering.prompt_linter.json_utils import extract_json
from library.prompt_engineering.prompt_linter.engine import finalize_evaluation
from library.prompt_engineering.prompt_linter.rules_v38 import (
    REQUIRED_REWRITE_SECTIONS,
    TYPE_EMPTY,
    TYPE_PROMPT_META,
    TYPE_TABLE,
)


class PromptLinterTests(unittest.TestCase):
    def test_empty_and_non_string_inputs(self):
        self.assertEqual(classify_prompt(None), {"main_task": TYPE_EMPTY, "techniques": []})
        self.assertEqual(classify_prompt("   "), {"main_task": TYPE_EMPTY, "techniques": []})
        self.assertTrue(is_insufficient_prompt("   "))

    def test_prompt_meta_and_table_classification(self):
        self.assertEqual(classify_prompt("Hãy đánh giá prompt này")["main_task"], TYPE_PROMPT_META)
        self.assertEqual(classify_prompt("Hãy tạo bảng so sánh hai phương án")["main_task"], TYPE_TABLE)

    def test_role_and_json_techniques(self):
        result = classify_prompt("Bạn là chuyên gia. Trả về JSON.")
        self.assertIn("ROLE_PLAY", result["techniques"])
        self.assertIn("FORMATTED_OUTPUT", result["techniques"])

    def test_criteria_are_valid_and_disjoint(self):
        criteria = get_criteria_by_type({"techniques": ["ROLE_PLAY", "FEW_SHOT"]})
        self.assertTrue(criteria["main"])
        self.assertTrue(criteria["tech"])
        self.assertFalse(set(criteria["main"]) & set(criteria["tech"]))

    def test_weighted_score_uses_all_criteria(self):
        self.assertEqual(
            calculate_final_score(
                {"P01": 10, "R01": 0},
                {"P01": {"weight": 1.0}},
                {"R01": {"weight": 3.0}},
            ),
            2.5,
        )

    def test_score_rejects_missing_criteria(self):
        with self.assertRaises(ValueError):
            calculate_final_score({}, {"P01": {"weight": 1.0}}, {})

    def _valid_report(self, prompt, main, tech=None):
        return {
            "identified_domain": "general",
            "scores": {key: 8 for key in {**main, **(tech or {})}},
            "errors": [],
            "rewrite": {
                section: "Hướng dẫn thực hiện nhiệm vụ cụ thể."
                for section in REQUIRED_REWRITE_SECTIONS
            },
        }

    def test_valid_report_passes(self):
        main = {"P01": {"name": "Task", "weight": 1.0, "rubric": "test"}}
        self.assertTrue(validate_full_report(self._valid_report("Viết tóm tắt", main), main, {}, "Viết tóm tắt"))

    def test_report_requires_exact_top_level_keys(self):
        main = {"P01": {"name": "Task", "weight": 1.0, "rubric": "test"}}
        report = self._valid_report("Viết tóm tắt", main)
        report["unexpected"] = True
        with self.assertRaises(ReportValidationError):
            validate_full_report(report, main, {}, "Viết tóm tắt")

    def test_evidence_must_match_original_prompt(self):
        main = {"P01": {"name": "Task", "weight": 1.0, "rubric": "test"}}
        report = self._valid_report("Viết tóm tắt", main)
        report["errors"] = [{"code": "C03", "evidence": "làm tốt hơn", "hint": "Nêu tiêu chí cụ thể để đánh giá kết quả."}]
        with self.assertRaises(ReportValidationError):
            validate_full_report(report, main, {}, "Viết tóm tắt")

    def test_rewrite_requires_all_sections_in_order(self):
        main = {"P01": {"name": "Task", "weight": 1.0, "rubric": "test"}}
        report = self._valid_report("Viết tóm tắt", main)
        report["rewrite"] = dict(reversed(list(report["rewrite"].items())))
        with self.assertRaises(ReportValidationError):
            validate_full_report(report, main, {}, "Viết tóm tắt")

    def test_json_extraction_handles_fenced_object(self):
        self.assertEqual(extract_json('prefix ```json\n{"ok": true}\n``` suffix'), '{"ok": true}')

    def test_json_extraction_rejects_invalid_content(self):
        self.assertEqual(extract_json("not json"), "")

    def test_contract_contains_rubrics_and_injection_boundary(self):
        contract = build_evaluation_contract({"techniques": []})
        self.assertIn("PROMPT-INJECTION BOUNDARY", contract)
        self.assertIn("P01", contract)

    def test_prepare_pipeline_does_not_call_provider(self):
        prepared = prepare_evaluation("Hãy đánh giá prompt này")
        self.assertTrue(prepared["generation_required"])
        self.assertIsNone(prepared["generation_provider"])
        self.assertIn("instruction", prepared)

    def test_finalize_report(self):
        prepared = prepare_evaluation("Hãy đánh giá prompt này")
        criteria = prepared["criteria"]
        report = {
            "identified_domain": "prompt engineering",
            "scores": {key: 8 for key in {**criteria["main"], **criteria["tech"]}},
            "errors": [],
            "rewrite": {
                section: "Hướng dẫn thực hiện nhiệm vụ cụ thể."
                for section in REQUIRED_REWRITE_SECTIONS
            },
        }
        result = finalize_evaluation(prepared, report)
        self.assertEqual(result["total"], 8.0)


if __name__ == "__main__":
    unittest.main()
