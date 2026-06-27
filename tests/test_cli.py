import io
import json
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

from requirements_verification.cli import main


class CliTests(unittest.TestCase):
    def test_eval_command_passes_suite(self):
        stdout = io.StringIO()

        with redirect_stdout(stdout):
            exit_code = main(["eval", "evals/canada_bank_mvp.json"])

        self.assertEqual(exit_code, 0)
        self.assertIn("Passed: True", stdout.getvalue())

    def test_analyze_command_writes_json_report(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "report.json"

            exit_code = main(
                [
                    "analyze",
                    "--requirements",
                    "examples/requirements.json",
                    "--source",
                    "examples/sample_app.py",
                    "--output",
                    str(output),
                    "--fail-under",
                    "90",
                ]
            )

            report = json.loads(output.read_text(encoding="utf-8"))
            self.assertEqual(exit_code, 0)
            self.assertTrue(report["summary"]["passed"])
            self.assertIn("performance_assessment", report)


if __name__ == "__main__":
    unittest.main()

