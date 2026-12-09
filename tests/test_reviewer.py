import unittest
from swarm.reviewer import review_proposal


class ReviewerTests(unittest.TestCase):
    def test_approves_valid_python(self):
        result = review_proposal({"files": [{"path": "app.py", "content": "def add(a,b):\n return a+b\n"}]})
        self.assertTrue(result["approved"])

    def test_blocks_syntax_errors(self):
        result = review_proposal({"files": [{"path": "app.py", "content": "def broken(:\n pass"}]})
        self.assertFalse(result["approved"])
        self.assertIn("syntax error", result["findings"][0]["issue"])

    def test_flags_dangerous_calls(self):
        result = review_proposal({"files": [{"path": "app.py", "content": "import subprocess\neval('1')"}]})
        self.assertFalse(result["approved"])
        self.assertGreaterEqual(len(result["findings"]), 2)

    def test_flags_hard_coded_secrets(self):
        result = review_proposal({"files": [{"path": "config.py", "content": "API_KEY = 'super-secret-value-123'"}]})
        self.assertFalse(result["approved"])
        self.assertEqual(result["findings"][0]["severity"], "critical")


    def test_flags_dynamic_execution_in_inline_html_script(self):
        html = """<html><script>eval("alert(1)")</script></html>"""
        result = review_proposal({"files": [{"path": "index.HTML", "content": html}]})
        self.assertFalse(result["approved"])
        self.assertTrue(any("eval()" in item["issue"] for item in result["findings"]))

    def test_reviews_javascript_extensions_case_insensitively(self):
        result = review_proposal({"files": [{"path": "app.JS", "content": "new Function('return 1')"}]})
        self.assertFalse(result["approved"])
        self.assertTrue(any("Function constructor" in item["issue"] for item in result["findings"]))

    def test_never_executes_code(self):
        result = review_proposal({"files": [{"path": "app.py", "content": "x=1"}]})
        self.assertEqual(result["execution"], "not_executed")


if __name__ == "__main__":
    unittest.main()
