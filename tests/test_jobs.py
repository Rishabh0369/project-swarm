"""Tests for asynchronous mission job state transitions."""
import unittest
from unittest.mock import patch

from swarm import jobs


class MissionJobTests(unittest.TestCase):
    def test_job_moves_from_queued_to_completed(self):
        job_id = jobs.create_job()
        self.assertEqual(jobs.get_job(job_id)["status"], "queued")
        with patch("swarm.jobs.run_swarm", return_value={"status": "code_proposal_ready"}):
            jobs.execute_job(job_id, "Build a task tracker", 2)
        job = jobs.get_job(job_id)
        self.assertEqual(job["status"], "completed")
        self.assertEqual(job["result"]["status"], "code_proposal_ready")
        self.assertIsNotNone(job["finished_at"])

    def test_job_records_failure_without_claiming_success(self):
        job_id = jobs.create_job()
        with patch("swarm.jobs.run_swarm", side_effect=RuntimeError("provider failed")):
            jobs.execute_job(job_id, "Build a task tracker", 1)
        job = jobs.get_job(job_id)
        self.assertEqual(job["status"], "failed")
        self.assertEqual(job["error"], "provider failed")
        self.assertIsNone(job["result"])

    def test_unknown_job_returns_none(self):
        self.assertIsNone(jobs.get_job("not-a-job"))


if __name__ == "__main__":
    unittest.main()
