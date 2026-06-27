import hashlib
import unittest

from requirements_verification.analysis.ac2 import analyze_requirement_coverage
from requirements_verification.models import Requirement, SourceDocument


class Ac2Tests(unittest.TestCase):
    def test_covers_requirement_when_id_and_terms_are_present(self):
        requirement = Requirement(
            id="REQ-100",
            title="Audit payment decisions",
            description="Payment authentication decisions must be logged with correlation ID.",
            acceptance_criteria=["Log payment decision with correlation ID."],
        )
        content = "# REQ-100\nlog payment authentication decision correlation_id"
        source = SourceDocument("payments.py", content, hashlib.sha256(content.encode()).hexdigest())

        result = analyze_requirement_coverage(requirement, [source])

        self.assertTrue(result["covered"])
        self.assertGreaterEqual(result["score"], 60)

    def test_reports_missing_source(self):
        requirement = Requirement(id="REQ-101", title="Encrypt data", description="Data must be encrypted.")

        result = analyze_requirement_coverage(requirement, [])
        codes = {finding["code"] for finding in result["findings"]}

        self.assertIn("NO_SOURCE_INPUT", codes)


if __name__ == "__main__":
    unittest.main()

