"""Offline tests for SWARM's orchestration contract."""
import json
import unittest
from unittest.mock import patch

from swarm import orchestrator


VALID_ARCHITECT_RESPONSE = {
    "objective": "Build a task tracker",
    "target_users": ["Small teams"],
    "requirements": ["Create tasks"],
    "assumptions": ["Single workspace"],
    "architecture": {
        "frontend": "HTML",
        "backend": "FastAPI",
        "data_storage": "SQLite",
        "integrations": [],
    },
    "implementation_plan": [
        {"step": "Build API", "deliverable": "Working task endpoints"}
    ],
    "acceptance_criteria": ["A task can be created"],
    "risks": [{"risk": "Data loss", "mitigation": "Backups"}],
}


class OrchestratorTests(unittest.TestCase):
    @patch("swarm.orchestrator.is_configured", return_value=False)
    def test_simulation_returns_five_roles_and_requested_iterations(self, _configured):
        result = orchestrator.run_swarm("Build a task tracker", 3)
        self.assertEqual(result["status"], "provider_not_configured")
        self.assertEqual(len(result["agents"]), 5)
        self.assertEqual(len(result["iterations"]), 0)
        self.assertEqual(result["tests"][0]["status"], "PASS")
        execution_check = next(item for item in result["tests"] if item["name"] == "Generated-code execution and runtime tests")
        self.assertEqual(execution_check["status"], "NOT IMPLEMENTED")
        source_check = next(item for item in result["tests"] if item["name"] == "Generated source checks")
        self.assertEqual(source_check["status"], "NOT RUN")
        self.assertEqual(result["mode"], "planning_only")
        self.assertEqual(result["agents"][1]["output"]["execution"], "not_run")

    @patch("swarm.orchestrator.is_configured", return_value=True)
    @patch("swarm.orchestrator.generate_text", return_value=json.dumps(VALID_ARCHITECT_RESPONSE))
    @patch("swarm.developer.generate_text", return_value=json.dumps({
        "summary": "Initial task tracker implementation",
        "files": [{"path": "app.py", "content": "from fastapi import FastAPI\napp = FastAPI()\n"}],
        "verification_plan": ["Run API tests"],
    }))
    def test_live_architect_and_developer_use_structured_model_responses(self, _developer, _generate, _configured):
        result = orchestrator.run_swarm("Build a task tracker", 2)
        self.assertEqual(result["status"], "code_proposal_ready")
        self.assertEqual(result["architect_details"]["objective"], "Build a task tracker")
        self.assertEqual(result["plan"][0]["step"], "Build API")
        self.assertEqual(len(result["iterations"]), 1)
        self.assertEqual(result["iterations"][0]["action"], "approved")
        developer = next(agent for agent in result["agents"] if agent["agent"] == "Developer")
        self.assertEqual(developer["mode"], "live_model")
        self.assertEqual(developer["output"]["execution"], "not_executed")
        self.assertEqual(developer["output"]["persistence"], "saved_to_workspace")
        self.assertIn("workspace", result)
        self.assertTrue(result["workspace"]["archive_url"].endswith("/download") if "archive_url" in result["workspace"] else result["workspace"].get("archive"))
        checks = {item["name"]: item["status"] for item in result["tests"]}
        self.assertEqual(checks["Python syntax: app.py"], "PASS")
        self.assertEqual(checks["Workspace ZIP integrity"], "PASS")
        self.assertEqual(checks["Generated-code execution and runtime tests"], "NOT IMPLEMENTED")

    @patch("swarm.orchestrator.is_configured", return_value=True)
    @patch("swarm.orchestrator.generate_text", side_effect=orchestrator.ModelProviderError(
        "All configured Gemini models failed transiently (gemini-3.5-flash-lite, gemini-3.6-flash). HTTP 503"
    ))
    def test_transient_provider_outage_returns_offline_mission(self, _generate, _configured):
        result = orchestrator.run_swarm("Build a task tracker", 1)
        self.assertEqual(result["status"], "provider_unavailable_simulation")
        self.assertEqual(result["mode"], "offline_fallback")
        self.assertIn("provider_error", result)
        self.assertIn("no source code was generated", result["summary"])
        self.assertEqual(len(result["agents"]), 5)

    @patch("swarm.orchestrator.is_configured", return_value=True)
    @patch("swarm.orchestrator.generate_text", return_value='{"objective":"missing fields"}')
    def test_invalid_architect_contract_fails_clearly(self, _generate, _configured):
        with self.assertRaisesRegex(ValueError, "missing required structured fields"):
            orchestrator.run_swarm("Build a task tracker", 1)

    @patch("swarm.orchestrator.is_configured", return_value=True)
    @patch("swarm.orchestrator.generate_text", return_value=json.dumps({
        **VALID_ARCHITECT_RESPONSE,
        "implementation_plan": ["not a structured step"],
    }))
    def test_malformed_implementation_plan_is_rejected(self, _generate, _configured):
        with self.assertRaisesRegex(ValueError, "implementation_plan"):
            orchestrator.run_swarm("Build a task tracker", 1)


    @patch("swarm.orchestrator.is_configured", return_value=True)
    @patch("swarm.orchestrator.generate_text", return_value=json.dumps(VALID_ARCHITECT_RESPONSE))
    @patch("swarm.developer.generate_text", side_effect=[
        json.dumps({"summary":"Unsafe first draft","files":[{"path":"app.py","content":"import subprocess" + chr(10)}],"verification_plan":["Review imports"]}),
        json.dumps({"summary":"Repaired implementation","files":[{"path":"app.py","content":"def main():" + chr(10) + "    return 'ready'" + chr(10)}],"verification_plan":["Check Python syntax"]}),
    ])
    def test_critic_findings_trigger_real_developer_repair(self, _developer, _architect, _configured):
        result = orchestrator.run_swarm("Build a task tracker", 2)
        self.assertEqual(result["status"], "code_proposal_ready")
        self.assertEqual(len(result["iterations"]), 2)
        self.assertEqual(result["iterations"][0]["action"], "developer_repair_requested")
        self.assertEqual(result["iterations"][1]["action"], "approved")
        optimizer = next(agent for agent in result["agents"] if agent["agent"] == "Optimizer")
        self.assertTrue(optimizer["output"]["repair_loop_executed"])
        developer = next(agent for agent in result["agents"] if agent["agent"] == "Developer")
        self.assertTrue(developer["output"]["repair_pass"])


if __name__ == "__main__":
    unittest.main()
