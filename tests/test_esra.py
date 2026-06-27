import unittest

from requirements_verification.analysis.esra import analyze_requirement
from requirements_verification.models import Requirement


class EsraTests(unittest.TestCase):
    def test_flags_ambiguous_and_missing_acceptance_criteria(self):
        requirement = Requirement(
            id="REQ-1",
            title="Fast login",
            description="The login should be fast and user-friendly for customers.",
        )

        result = analyze_requirement(requirement)
        codes = {finding["code"] for finding in result["findings"]}

        self.assertIn("AC_MISSING", codes)
        self.assertIn("AMBIGUOUS_LANGUAGE", codes)
        self.assertLess(result["score"], 100)

    def test_detects_sensitive_data(self):
        requirement = Requirement(
            id="REQ-2",
            title="Customer test data must be redacted",
            description="Do not include customer@example.com in any prompt.",
            acceptance_criteria=["The prompt is redacted before it is sent."],
        )

        result = analyze_requirement(requirement)
        codes = {finding["code"] for finding in result["findings"]}

        self.assertIn("SENSITIVE_DATA_IN_REQUIREMENT", codes)


if __name__ == "__main__":
    unittest.main()

