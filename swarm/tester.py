"""Non-executing verification of generated project files and workspace bundles."""
import json
from html.parser import HTMLParser
from pathlib import PurePosixPath
from zipfile import BadZipFile, ZipFile


class _HTMLCheck(HTMLParser):
    """HTMLParser validates tokenization without executing scripts or markup."""


def test_proposal(proposal, workspace=None):
    """Run safe, deterministic checks; never import or execute generated code."""
    results = []
    files = proposal.get("files", []) if isinstance(proposal, dict) else []
    if not files:
        return [{"name": "Generated source checks", "status": "NOT RUN",
                 "detail": "No model-generated files were available."}]

    for item in files:
        path = item["path"]
        content = item["content"]
        suffix = PurePosixPath(path).suffix.lower()
        if suffix == ".py":
            try:
                compile(content, path, "exec")
                results.append({"name": f"Python syntax: {path}", "status": "PASS",
                                "detail": "Compiled to bytecode in memory; code was not executed."})
            except (SyntaxError, ValueError, TypeError) as exc:
                results.append({"name": f"Python syntax: {path}", "status": "FAIL",
                                "detail": str(exc)[:300]})
        elif suffix in {".html", ".htm"}:
            try:
                parser = _HTMLCheck()
                parser.feed(content)
                parser.close()
                results.append({"name": f"HTML tokenization: {path}", "status": "PASS",
                                "detail": "Parsed without executing scripts."})
            except Exception as exc:
                results.append({"name": f"HTML tokenization: {path}", "status": "FAIL",
                                "detail": str(exc)[:300]})
        elif suffix == ".json":
            try:
                json.loads(content)
                results.append({"name": f"JSON validity: {path}", "status": "PASS",
                                "detail": "Valid JSON document."})
            except (json.JSONDecodeError, TypeError) as exc:
                results.append({"name": f"JSON validity: {path}", "status": "FAIL",
                                "detail": str(exc)[:300]})
        else:
            results.append({"name": f"Language check: {path}", "status": "NOT RUN",
                            "detail": "No safe syntax checker is configured for this file type."})

    if workspace and workspace.get("archive_path"):
        try:
            with ZipFile(workspace["archive_path"]) as archive:
                bad_member = archive.testzip()
                if bad_member:
                    raise BadZipFile(f"Corrupt archive member: {bad_member}")
                manifest = json.loads(archive.read("manifest.json"))
                if manifest.get("file_count") != len(files):
                    raise ValueError("Workspace manifest file count does not match proposal.")
            results.append({"name": "Workspace ZIP integrity", "status": "PASS",
                            "detail": "Archive CRC and manifest verified."})
        except (OSError, BadZipFile, KeyError, ValueError, json.JSONDecodeError) as exc:
            results.append({"name": "Workspace ZIP integrity", "status": "FAIL",
                            "detail": str(exc)[:300]})
    else:
        results.append({"name": "Workspace ZIP integrity", "status": "NOT RUN",
                        "detail": "No approved workspace archive was created."})
    return results
