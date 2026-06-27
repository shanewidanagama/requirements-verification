import json
import tempfile
import unittest
from pathlib import Path

from requirements_verification.parsers import load_requirements, requirements_from_payload


class ParserTests(unittest.TestCase):
    def test_parses_jira_issue_export(self):
        payload = {
            "issues": [
                {
                    "key": "BANK-12",
                    "self": "https://jira.example/rest/api/2/issue/BANK-12",
                    "fields": {
                        "summary": "Complaint acknowledgement",
                        "description": "Customer complaint acknowledgement timestamp is recorded.",
                        "priority": {"name": "High"},
                        "labels": ["fcac"],
                        "components": [{"name": "complaints"}],
                    },
                }
            ]
        }

        requirement = requirements_from_payload(payload)[0]

        self.assertEqual(requirement.id, "BANK-12")
        self.assertEqual(requirement.priority, "high")
        self.assertEqual(requirement.metadata["labels"], ["fcac"])
        self.assertEqual(requirement.links, ["https://jira.example/rest/api/2/issue/BANK-12"])

    def test_loads_csv_and_markdown_requirements(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            csv_path = root / "requirements.csv"
            md_path = root / "requirements.md"
            csv_path.write_text(
                "id,title,description,acceptance_criteria\n"
                "REQ-1,Encrypt data,Customer data must be encrypted.,Data is encrypted before storage.\n",
                encoding="utf-8",
            )
            md_path.write_text(
                "## REQ-2 Complaint case\n"
                "The bank must record complaint case history.\n"
                "- must record acknowledgement timestamp\n",
                encoding="utf-8",
            )

            requirements = load_requirements([str(csv_path), str(md_path)])

            self.assertEqual([requirement.id for requirement in requirements], ["REQ-1", "REQ-2"])

    def test_parses_json_items_alias(self):
        requirements = requirements_from_payload({"items": [{"id": "REQ-3", "title": "Audit log", "description": "Events are logged."}]})

        self.assertEqual(requirements[0].id, "REQ-3")


if __name__ == "__main__":
    unittest.main()

