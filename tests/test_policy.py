import unittest

from requirements_verification.analysis.policy import evaluate_policy
from requirements_verification.models import Requirement


class PolicyTests(unittest.TestCase):
    def test_flags_weak_privacy_evidence(self):
        requirement = Requirement(
            id="REQ-200",
            title="Collect customer personal information",
            description="The bank collects customer personal information for onboarding.",
            acceptance_criteria=["Customer data is stored."],
            metadata={"regulatory_domain": ["privacy"]},
        )

        result = evaluate_policy([requirement])
        codes = {finding["code"] for finding in result["requirement_findings"]["REQ-200"]}

        self.assertIn("CONTROL_EVIDENCE_WEAK", codes)

    def test_policy_pack_reports_mandatory_gap(self):
        requirement = Requirement(
            id="REQ-201",
            title="Complaint history",
            description="Customer complaints keep case history and acknowledgement timestamp.",
            acceptance_criteria=["Record the case history timestamp."],
        )

        result = evaluate_policy([requirement])
        controls = {finding["control_id"] for finding in result["policy_findings"]}

        self.assertIn("OSFI_B13_ACCESS_CONTROL", controls)


if __name__ == "__main__":
    unittest.main()

