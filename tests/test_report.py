import unittest

from requirements_verification.analysis.report import build_report
from requirements_verification.models import Requirement, SourceDocument


class ReportTests(unittest.TestCase):
    def test_report_contains_audit_metadata_and_pa_metrics(self):
        requirement = Requirement(
            id="REQ-300",
            title="Privacy consent and retention",
            description="Customer personal information requires consent purpose and retention deletion.",
            acceptance_criteria=["Consent purpose is recorded and personal information is deleted after retention."],
            metadata={"regulatory_domain": ["privacy"]},
        )
        source = SourceDocument("privacy.py", "# REQ-300\nconsent purpose personal information deleted retention", "hash")

        report = build_report([requirement], [source])

        self.assertIn("run_id", report["metadata"])
        self.assertIn("requirements_hash", report["metadata"])
        self.assertIn("performance_assessment", report)
        self.assertEqual(report["performance_assessment"]["adoption"]["requirements_analyzed"], 1)

    def test_previous_report_populates_trend_metrics(self):
        requirement = Requirement(
            id="REQ-301",
            title="Recovery failover",
            description="Payments recover using tested failover with RTO and RPO.",
            acceptance_criteria=["Failover test proves RTO under 60 minutes and RPO under 5 minutes."],
            metadata={"regulatory_domain": ["operational_resilience"]},
        )
        previous = build_report([requirement], [], fail_under=90)
        current = build_report(
            [requirement],
            [SourceDocument("recovery.py", "# REQ-301\nfailover test rto rpo recover monitor", "hash")],
            fail_under=90,
            previous_report=previous,
        )

        self.assertGreaterEqual(current["performance_assessment"]["trend"]["resolved_findings"], 1)


if __name__ == "__main__":
    unittest.main()

