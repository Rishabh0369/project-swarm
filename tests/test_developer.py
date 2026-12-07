"""Offline validation tests for bounded Developer proposals."""
import json
import unittest
from unittest.mock import patch

from swarm.developer import generate_code_proposal


GOOD = {
    "summary": "A small task API",
    "files": [{"path": "app.py", "content": "print('hello')"}],
    "verification_plan": ["Run unit tests"],
}


class DeveloperAgentTests(unittest.TestCase):
    @patch("swarm.developer.generate_text", return_value=json.dumps(GOOD))
    def test_returns_proposal_without_execution(self, _mock):
        result = generate_code_proposal("Build a task API", {"objective": "Tasks"})
        self.assertEqual(result["files"][0]["path"], "app.py")
        self.assertEqual(result["execution"], "not_executed")
        self.assertEqual(result["persistence"], "proposal_only")

    @patch("swarm.developer.generate_text", return_value=json.dumps({
        **GOOD, "files": [{"path": "../secrets.txt", "content": "x"}]
    }))
    def test_rejects_path_traversal(self, _mock):
        with self.assertRaisesRegex(ValueError, "unsafe file path"):
            generate_code_proposal("Build a task API", {})

    @patch("swarm.developer.generate_text", return_value=json.dumps({
        **GOOD, "files": [{"path": ".env", "content": "SECRET=x"}]
    }))
    def test_rejects_secret_paths(self, _mock):
        with self.assertRaisesRegex(ValueError, "protected path"):
            generate_code_proposal("Build a task API", {})

    @patch("swarm.developer.generate_text", return_value=json.dumps({
        **GOOD, "files": [{"path": "app.py", "content": "x" * 12001}]
    }))
    def test_enforces_file_size_limit(self, _mock):
        with self.assertRaisesRegex(ValueError, "size limit"):
            generate_code_proposal("Build a task API", {})


if __name__ == "__main__":
    unittest.main()
