"""HTTP contract tests; all model calls are mocked and offline."""
import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient

from swarm.main import app


class ApiContractTests(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(app)

    def test_health_and_provider_routes(self):
        health = self.client.get("/api/health")
        providers = self.client.get("/api/providers")
        self.assertEqual(health.status_code, 200)
        self.assertEqual(health.json()["status"], "ok")
        self.assertEqual(health.json()["app"], "Project SWARM")
        self.assertEqual(providers.status_code, 200)
        self.assertIn("configured", providers.json())
        self.assertEqual(providers.json()["availability"], "not_configured")

    def test_homepage_serves_command_centre(self):
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        self.assertIn("SWARM", response.text)
        self.assertIn('id="runButton"', response.text)

    @patch("swarm.main.run_swarm", return_value={
        "run_id": "test-run",
        "status": "simulation_complete",
        "agents": [],
        "iterations": [],
        "tests": [],
    })
    def test_valid_mission_reaches_orchestrator(self, run_mock):
        response = self.client.post(
            "/api/run",
            json={"brief": "Build a task tracker", "max_iterations": 2},
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["run_id"], "test-run")
        run_mock.assert_called_once_with("Build a task tracker", 2)

    @patch("swarm.jobs.run_swarm", return_value={"status": "code_proposal_ready"})
    def test_background_mission_endpoint_returns_pollable_result(self, _run_mock):
        submitted = self.client.post(
            "/api/runs",
            json={"brief": "Build a task tracker", "max_iterations": 2},
        )
        self.assertEqual(submitted.status_code, 202)
        job_id = submitted.json()["job_id"]
        status = self.client.get(f"/api/runs/{job_id}")
        self.assertEqual(status.status_code, 200)
        self.assertEqual(status.json()["status"], "completed")
        self.assertEqual(status.json()["result"]["status"], "code_proposal_ready")
        _run_mock.assert_called_once_with("Build a task tracker", 2)

    def test_invalid_mission_lengths_are_rejected(self):
        short = self.client.post("/api/run", json={"brief": "tiny"})
        long = self.client.post("/api/run", json={"brief": "x" * 3001})
        self.assertEqual(short.status_code, 422)
        self.assertEqual(long.status_code, 422)

    def test_iteration_bounds_are_enforced(self):
        low = self.client.post(
            "/api/run", json={"brief": "Build a task tracker", "max_iterations": 0}
        )
        high = self.client.post(
            "/api/run", json={"brief": "Build a task tracker", "max_iterations": 4}
        )
        self.assertEqual(low.status_code, 422)
        self.assertEqual(high.status_code, 422)

    @patch("swarm.main.run_swarm", side_effect=RuntimeError("unexpected failure"))
    def test_unexpected_server_errors_are_not_reported_as_success(self, _run_mock):
        with self.assertRaises(RuntimeError):
            self.client.post("/api/run", json={"brief": "Build a task tracker"})


if __name__ == "__main__":
    unittest.main()
