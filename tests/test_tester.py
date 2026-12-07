"""Tests for safe generated-project verification."""
import unittest
from swarm.tester import test_proposal


class TesterTests(unittest.TestCase):
    def test_python_syntax_is_checked_without_execution(self):
        result = test_proposal({"files": [{"path": "app.py", "content": "value = 2\n"}]})
        self.assertEqual(result[0]["status"], "PASS")
        self.assertIn("not executed", result[0]["detail"])

    def test_python_syntax_error_fails(self):
        result = test_proposal({"files": [{"path": "app.py", "content": "def broken(:\n"}]})
        self.assertEqual(result[0]["status"], "FAIL")

    def test_json_is_validated(self):
        result = test_proposal({"files": [{"path": "config.json", "content": "{\"ok\": true}"}]})
        self.assertEqual(result[0]["status"], "PASS")

    def test_unknown_language_is_explicitly_not_run(self):
        result = test_proposal({"files": [{"path": "app.ts", "content": "const x = 1;"}]})
        self.assertEqual(result[0]["status"], "NOT RUN")

    def test_missing_proposal_is_not_reported_as_pass(self):
        result = test_proposal(None)
        self.assertEqual(result[0]["status"], "NOT RUN")


if __name__ == "__main__":
    unittest.main()
