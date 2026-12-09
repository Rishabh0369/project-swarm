"""Static review of generated source; never executes or imports it."""
import ast
import re
from pathlib import PurePosixPath

SECRET = re.compile(r"""(?i)(?:api[_-]?key|secret|password|access[_-]?token)\s*[:=]\s*['"][^'"]{8,}['"]""")
JS_RISKS = [(re.compile(r"\beval\s*\("), "Dynamic eval() execution"),
            (re.compile(r"\bnew\s+Function\s*\("), "Dynamic Function constructor"),
            (re.compile(r"""require\s*\(\s*['"]child_process['"]\s*\)"""), "Child-process access")]



def _review_javascript(content: str, path: str, findings: list):
    for pattern, issue in JS_RISKS:
        if pattern.search(content):
            findings.append({"file": path, "severity": "high", "issue": issue,
                             "recommendation": "Review dynamic execution or process access."})


def review_proposal(proposal: dict) -> dict:
    findings = []
    for item in proposal.get("files", []):
        path, content = item["path"], item["content"]
        if SECRET.search(content):
            findings.append({"file": path, "severity": "critical",
                             "issue": "Possible hard-coded credential detected.",
                             "recommendation": "Remove it and use server-side secret configuration."})
        suffix = PurePosixPath(path).suffix.lower()
        if suffix == ".py":
            try:
                tree = ast.parse(content, filename=path)
            except SyntaxError as exc:
                findings.append({"file": path, "severity": "high",
                                 "issue": f"Python syntax error at line {exc.lineno}: {exc.msg}",
                                 "recommendation": "Repair syntax before accepting this file."})
                continue
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    names = [x.name.split(".")[0] for x in node.names]
                elif isinstance(node, ast.ImportFrom):
                    names = [(node.module or "").split(".")[0]]
                else:
                    names = []
                for name in names:
                    if name in {"subprocess", "pty"}:
                        findings.append({"file": path, "severity": "high",
                                         "issue": f"Imports powerful system module '{name}'.",
                                         "recommendation": "Require explicit human review."})
                if isinstance(node, ast.Call):
                    func = node.func
                    name = func.id if isinstance(func, ast.Name) else func.attr if isinstance(func, ast.Attribute) else ""
                    if name in {"eval", "exec", "system", "popen", "Popen", "run", "check_output"}:
                        findings.append({"file": path, "severity": "high",
                                         "issue": f"Uses potentially dangerous call '{name}'.",
                                         "recommendation": "Inspect arguments and restrict dynamic or shell execution."})
        elif suffix in {".js", ".mjs", ".cjs", ".ts", ".tsx", ".jsx"}:
            _review_javascript(content, path, findings)
        elif suffix in {".html", ".htm"}:
            # Inline scripts are executable JavaScript too; review them instead
            # of treating HTML containers as inert markup.
            for script in re.findall(r"<script\b[^>]*>(.*?)</script\s*>", content, flags=re.IGNORECASE | re.DOTALL):
                _review_javascript(script, path, findings)
    critical = sum(x["severity"] == "critical" for x in findings)
    high = sum(x["severity"] == "high" for x in findings)
    return {"approved": not findings, "status": "review_passed" if not findings else "review_required",
            "findings": findings,
            "summary": f"Reviewed {len(proposal.get('files', []))} files; {critical} critical and {high} high findings.",
            "execution": "not_executed"}
