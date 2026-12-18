import os
import unittest
from types import SimpleNamespace
from unittest.mock import MagicMock, Mock, patch

import httpx
from google.genai import errors

from gemini_service import (
    GeminiConfigurationError,
    GeminiEmptyResponseError,
    GeminiInputError,
    GeminiRateLimitError,
    GeminiService,
    GeminiTimeoutError,
    GeminiUnavailableError,
    REQUEST_TIMEOUT_MS,
)


class GeminiServiceTest(unittest.TestCase):
    def setUp(self):
        self.environment = patch.dict(os.environ, {
            "GEMINI_API_KEY": "test-key-not-for-logs",
            "GEMINI_MODEL": "gemini-test-model",
        })
        self.environment.start()
        self.addCleanup(self.environment.stop)

    def make_client(self, *, reply="Jawaban uji.", error=None):
        client = MagicMock()
        client.__enter__.return_value = client
        if error is not None:
            client.models.generate_content.side_effect = error
        else:
            client.models.generate_content.return_value = SimpleNamespace(text=reply)
        factory = Mock(return_value=client)
        return factory, client

    def test_sends_server_configuration_message_and_bounded_context_to_sdk(self):
        factory, client = self.make_client(reply="  Jawaban uji.  ")
        service = GeminiService(client_factory=factory)

        result = service.generate_reply(
            "  Pertanyaan uji?  ",
            system_instruction="Jawab singkat.",
            context="Contoh konteks.",
        )

        self.assertEqual(result, "Jawaban uji.")
        factory.assert_called_once()
        self.assertEqual(factory.call_args.kwargs["api_key"], "test-key-not-for-logs")
        self.assertEqual(
            factory.call_args.kwargs["http_options"].timeout,
            REQUEST_TIMEOUT_MS,
        )
        call = client.models.generate_content.call_args.kwargs
        self.assertEqual(call["model"], "gemini-test-model")
        self.assertEqual(call["contents"], "Pertanyaan uji?")
        self.assertEqual(
            call["config"].system_instruction,
            "Jawab singkat.\n\nKonteks:\nContoh konteks.",
        )

    def test_requires_api_key_and_model_from_environment(self):
        for variable in ("GEMINI_API_KEY", "GEMINI_MODEL"):
            with self.subTest(variable=variable), patch.dict(os.environ, {variable: ""}):
                with self.assertRaises(GeminiConfigurationError):
                    GeminiService(client_factory=Mock())

    def test_rejects_oversized_message_and_context_before_sdk_call(self):
        factory, _client = self.make_client()
        service = GeminiService(client_factory=factory)

        with self.assertRaises(GeminiInputError):
            service.generate_reply(
                "x" * 2_001,
                system_instruction="Jawab singkat.",
            )
        with self.assertRaises(GeminiInputError):
            service.generate_reply(
                "Pertanyaan uji?",
                system_instruction="Jawab singkat.",
                context="x" * 6_001,
            )
        factory.assert_not_called()

    def test_maps_sdk_timeout_to_safe_error(self):
        factory, _client = self.make_client(error=httpx.ReadTimeout("private transport detail"))
        service = GeminiService(client_factory=factory)

        with self.assertRaises(GeminiTimeoutError) as raised:
            service.generate_reply("Pertanyaan uji?", system_instruction="Jawab singkat.")

        self.assertNotIn("private transport detail", str(raised.exception))
        self.assertNotIn("test-key-not-for-logs", str(raised.exception))

    def test_maps_api_error_without_exposing_provider_details(self):
        provider_error = errors.APIError(
            code=503,
            response_json={"error": {"message": "private provider detail"}},
        )
        factory, _client = self.make_client(error=provider_error)
        service = GeminiService(client_factory=factory)

        with self.assertLogs("gemini_service", level="WARNING") as logs:
            with self.assertRaises(GeminiUnavailableError) as raised:
                service.generate_reply("Pertanyaan uji?", system_instruction="Jawab singkat.")
        self.assertIn("Gemini HTTP 503", logs.output[0])
        self.assertNotIn("private provider detail", logs.output[0])
        self.assertNotIn("test-key-not-for-logs", logs.output[0])

        self.assertNotIn("private provider detail", str(raised.exception))
        self.assertNotIn("test-key-not-for-logs", str(raised.exception))

    def test_rejects_empty_response(self):
        factory, _client = self.make_client(reply="  ")
        service = GeminiService(client_factory=factory)

        with self.assertRaises(GeminiEmptyResponseError):
            service.generate_reply("Pertanyaan uji?", system_instruction="Jawab singkat.")

    def test_maps_rate_limit_without_exposing_provider_details(self):
        provider_error = errors.APIError(
            code=429,
            response_json={"error": {"message": "private quota detail"}},
        )
        factory, _client = self.make_client(error=provider_error)
        with self.assertRaises(GeminiRateLimitError) as raised:
            GeminiService(client_factory=factory).generate_reply(
                "Pertanyaan uji?", system_instruction="Jawab singkat."
            )
        self.assertNotIn("private quota detail", str(raised.exception))


if __name__ == "__main__":
    unittest.main()
