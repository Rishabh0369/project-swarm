"""Offline tests for bounded Gemini provider retries."""
import io
import json
import unittest
from unittest.mock import patch
from urllib.error import HTTPError

from swarm import model_provider


class FakeResponse:
    def __init__(self, payload):
        self.payload = json.dumps(payload).encode("utf-8")

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def read(self):
        return self.payload


def http_error(code, body=b'{"error":"temporary"}', headers=None):
    return HTTPError(
        "https://generativelanguage.googleapis.com/v1beta/interactions",
        code,
        "provider error",
        headers or {},
        io.BytesIO(body),
    )


class RetryTests(unittest.TestCase):
    @patch.dict("os.environ", {"GEMINI_API_KEY": "test-key"})
    @patch("swarm.model_provider.time.sleep")
    @patch("swarm.model_provider.urlopen")
    def test_retries_503_then_succeeds(self, urlopen_mock, sleep_mock):
        urlopen_mock.side_effect = [
            http_error(503),
            FakeResponse({"output_text": "Architect plan"}),
        ]

        self.assertEqual(model_provider.generate_text("plan this"), "Architect plan")
        self.assertEqual(urlopen_mock.call_count, 2)
        sleep_mock.assert_called_once()

    @patch.dict("os.environ", {"GEMINI_API_KEY": "test-key"})
    @patch("swarm.model_provider.time.sleep")
    @patch("swarm.model_provider.urlopen")
    def test_does_not_retry_authentication_errors(self, urlopen_mock, sleep_mock):
        urlopen_mock.side_effect = http_error(401)

        with self.assertRaisesRegex(model_provider.ModelProviderError, "HTTP 401"):
            model_provider.generate_text("plan this")

        self.assertEqual(urlopen_mock.call_count, 1)
        sleep_mock.assert_not_called()

    @patch.dict("os.environ", {"GEMINI_API_KEY": "test-key"})
    @patch("swarm.model_provider.time.sleep")
    @patch("swarm.model_provider.urlopen")
    def test_stops_after_three_transient_failures(self, urlopen_mock, sleep_mock):
        urlopen_mock.side_effect = [http_error(503), http_error(503), http_error(503)]

        with self.assertRaisesRegex(model_provider.ModelProviderError, "after 3 attempts"):
            model_provider.generate_text("plan this")

        self.assertEqual(urlopen_mock.call_count, 3)
        self.assertEqual(sleep_mock.call_count, 2)


if __name__ == "__main__":
    unittest.main()
