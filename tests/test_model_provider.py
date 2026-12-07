"""Offline tests for Gemini retries and model fallback."""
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
    @patch.dict("os.environ", {
        "GEMINI_API_KEY": "test-key",
        "GEMINI_FALLBACK_MODELS": "",
    })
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

    @patch.dict("os.environ", {
        "GEMINI_API_KEY": "test-key",
        "GEMINI_MODEL": "gemini-primary",
        "GEMINI_FALLBACK_MODELS": "gemini-fallback",
    })
    @patch("swarm.model_provider.time.sleep")
    @patch("swarm.model_provider.urlopen")
    def test_quota_exhaustion_skips_retries_and_same_model_transport(
        self, urlopen_mock, sleep_mock
    ):
        quota_error = http_error(
            429,
            b'{"error":{"status":"RESOURCE_EXHAUSTED","message":"Daily request quota exceeded"}}',
        )
        urlopen_mock.side_effect = [
            quota_error,
            FakeResponse({"output_text": "Fallback model response"}),
        ]

        self.assertEqual(
            model_provider.generate_text("plan this"),
            "Fallback model response",
        )
        self.assertEqual(urlopen_mock.call_count, 2)
        self.assertIn("gemini-primary", urlopen_mock.call_args_list[0].args[0].data.decode("utf-8"))
        self.assertIn("gemini-fallback", urlopen_mock.call_args_list[1].args[0].data.decode("utf-8"))
        sleep_mock.assert_not_called()
        self.assertFalse(any(
            ":generateContent" in call.args[0].full_url
            for call in urlopen_mock.call_args_list
        ))

    @patch.dict("os.environ", {
        "GEMINI_API_KEY": "test-key",
        "GEMINI_FALLBACK_MODELS": "",
    })
    @patch("swarm.model_provider.time.sleep")
    @patch("swarm.model_provider.urlopen")
    def test_does_not_retry_authentication_errors(self, urlopen_mock, sleep_mock):
        urlopen_mock.side_effect = http_error(401)

        with self.assertRaisesRegex(model_provider.ModelProviderError, "HTTP 401"):
            model_provider.generate_text("plan this")

        self.assertEqual(urlopen_mock.call_count, 1)
        sleep_mock.assert_not_called()

    @patch.dict("os.environ", {
        "GEMINI_API_KEY": "test-key",
        "GEMINI_FALLBACK_MODELS": "",
    })
    @patch("swarm.model_provider.time.sleep")
    @patch("swarm.model_provider.urlopen")
    def test_stops_after_two_transient_failures(self, urlopen_mock, sleep_mock):
        urlopen_mock.side_effect = [
            http_error(503), http_error(503), http_error(503)
        ]

        with self.assertRaisesRegex(model_provider.ModelProviderError, "All configured Gemini models failed transiently"):
            model_provider.generate_text("plan this")

        self.assertEqual(urlopen_mock.call_count, 3)
        self.assertEqual(sleep_mock.call_count, 1)

    @patch.dict("os.environ", {
        "GEMINI_API_KEY": "test-key",
        "GEMINI_MODEL": "gemini-primary",
        "GEMINI_FALLBACK_MODELS": "gemini-fallback, gemini-fallback",
    })
    @patch("swarm.model_provider.time.sleep")
    @patch("swarm.model_provider.urlopen")
    def test_falls_back_after_primary_exhausts_retries(
        self, urlopen_mock, sleep_mock
    ):
        urlopen_mock.side_effect = [
            http_error(503), http_error(503), http_error(503),
            FakeResponse({"output_text": "Fallback plan"}),
        ]

        self.assertEqual(model_provider.generate_text("plan this"), "Fallback plan")
        self.assertEqual(urlopen_mock.call_count, 4)
        interactions_models = [
            json.loads(call.args[0].data.decode("utf-8"))["model"]
            for call in urlopen_mock.call_args_list
            if "/interactions" in call.args[0].full_url
        ]
        self.assertEqual(interactions_models, ["gemini-primary"] * 2 + ["gemini-fallback"])
        self.assertIn("/models/gemini-primary:generateContent", urlopen_mock.call_args_list[2].args[0].full_url)
        self.assertEqual(model_provider.provider_status()["availability"], "unknown")
        self.assertEqual(model_provider.provider_status()["mode"], "configured_unverified")
        self.assertEqual(model_provider.provider_status()["fallback_models"], [
            "gemini-fallback"
        ])

    @patch.dict("os.environ", {
        "GEMINI_API_KEY": "test-key",
        "GEMINI_FALLBACK_MODELS": "gemini-fallback",
    })
    @patch("swarm.model_provider.time.sleep")
    @patch("swarm.model_provider.urlopen")
    def test_authentication_error_does_not_trigger_fallback(
        self, urlopen_mock, sleep_mock
    ):
        urlopen_mock.side_effect = http_error(401)

        with self.assertRaisesRegex(model_provider.ModelProviderError, "HTTP 401"):
            model_provider.generate_text("plan this")

        self.assertEqual(urlopen_mock.call_count, 1)
        sleep_mock.assert_not_called()



    @patch.dict("os.environ", {
        "GEMINI_API_KEY": "test-key",
        "GEMINI_FALLBACK_MODELS": "",
    })
    @patch("swarm.model_provider.time.sleep")
    @patch("swarm.model_provider.urlopen")
    def test_generate_content_transport_recovers_after_interactions_503(self, urlopen_mock, _sleep):
        urlopen_mock.side_effect = [
            http_error(503), http_error(503),
            FakeResponse({"candidates": [{"content": {"parts": [{"text": "Recovered plan"}]}}]}),
        ]
        self.assertEqual(model_provider.generate_text("plan this"), "Recovered plan")
        self.assertEqual(urlopen_mock.call_count, 3)
        self.assertIn(":generateContent", urlopen_mock.call_args_list[2].args[0].full_url)

    @patch.dict("os.environ", {}, clear=True)
    def test_default_fallback_chain_includes_flash_lite(self):
        primary, fallbacks = model_provider._configured_models()
        self.assertEqual(primary, "gemini-3.5-flash-lite")
        self.assertEqual(fallbacks, ["gemini-3.6-flash", "gemini-3.8-flash", "gemini-3.1-flash-lite"])

    @patch.dict("os.environ", {
        "MODEL_PROVIDER": "openai",
        "OPENAI_API_KEY": "test-openai-key",
    })
    @patch("swarm.openai_provider.urlopen")
    def test_openai_responses_api_is_used_when_selected(self, urlopen_mock):
        urlopen_mock.return_value = FakeResponse({"output_text": "OpenAI plan"})
        self.assertEqual(model_provider.generate_text("plan this"), "OpenAI plan")
        request = urlopen_mock.call_args.args[0]
        self.assertEqual(request.full_url, "https://api.openai.com/v1/responses")
        self.assertEqual(request.get_header("Authorization"), "Bearer test-openai-key")


if __name__ == "__main__":
    unittest.main()
