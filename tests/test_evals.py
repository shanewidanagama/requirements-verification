import unittest

from requirements_verification.evals import render_eval_summary, run_eval_suite


class EvalSuiteTests(unittest.TestCase):
    def test_canada_bank_mvp_eval_suite_passes(self):
        result = run_eval_suite("evals/canada_bank_mvp.json")

        self.assertTrue(result["passed"], render_eval_summary(result))
        self.assertEqual(len(result["results"]), 5)

    def test_eval_summary_includes_case_results(self):
        result = run_eval_suite("evals/canada_bank_mvp.json")
        summary = render_eval_summary(result)

        self.assertIn("Eval suite: canada_bank_mvp", summary)
        self.assertIn("banking_happy_path", summary)


if __name__ == "__main__":
    unittest.main()

