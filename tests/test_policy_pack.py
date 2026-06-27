import unittest

from requirements_verification.analysis.policy import load_policy_pack


class PolicyPackTests(unittest.TestCase):
    def test_canada_bank_pack_contains_required_regulatory_domains(self):
        pack = load_policy_pack("canada_bank")
        reference_ids = {reference["id"] for reference in pack["references"]}
        control_ids = {control["id"] for control in pack["controls"]}

        self.assertEqual(pack["jurisdiction"], "Canada")
        self.assertTrue({"OSFI-B13", "OSFI-B10", "PIPEDA", "FCAC-COMPLAINTS", "FINTRAC"}.issubset(reference_ids))
        self.assertTrue(
            {
                "OSFI_B13_ACCESS_CONTROL",
                "OSFI_B13_CYBER_LOGGING",
                "PIPEDA_PRIVACY",
                "FCAC_COMPLAINT_HANDLING",
                "FINTRAC_AML_KYC",
                "OPERATIONAL_RESILIENCE",
            }.issubset(control_ids)
        )


if __name__ == "__main__":
    unittest.main()

