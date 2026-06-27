import unittest

from requirements_verification.analysis.pa import assess_performance


class PerformanceAssessmentTests(unittest.TestCase):
    def test_reports_adoption_and_defects(self):
        report = {
            "summary": {"gate_score": 75, "findings_by_severity": {"high": 1}},
            "requirements": [
                {
                    "id": "REQ-1",
                    "coverage": {"covered": True},
                    "findings": [{"code": "REQ_NOT_COVERED", "severity": "high", "control_id": None}],
                },
                {"id": "REQ-2", "coverage": {"covered": False}, "findings": []},
            ],
            "policy_findings": [],
        }

        result = assess_performance(report)

        self.assertEqual(result["adoption"]["requirements_analyzed"], 2)
        self.assertEqual(result["adoption"]["coverage_adoption_rate"], 0.5)
        self.assertEqual(result["defects"]["open_findings"], 1)
        self.assertEqual(result["defects"]["high_risk_requirements"], ["REQ-1"])

    def test_reports_trend(self):
        previous = {
            "summary": {"gate_score": 50},
            "requirements": [
                {"id": "REQ-1", "coverage": {"covered": False}, "findings": [{"code": "AC_MISSING", "severity": "high"}]}
            ],
            "policy_findings": [],
        }
        current = {
            "summary": {"gate_score": 95, "findings_by_severity": {}},
            "requirements": [{"id": "REQ-1", "coverage": {"covered": True}, "findings": []}],
            "policy_findings": [],
        }

        result = assess_performance(current, previous)

        self.assertEqual(result["trend"]["resolved_findings"], 1)
        self.assertEqual(result["trend"]["introduced_findings"], 0)


if __name__ == "__main__":
    unittest.main()
