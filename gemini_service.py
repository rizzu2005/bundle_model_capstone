"""Backend-only service for text generation with the Google Gen AI SDK."""

import logging
import os
from time import monotonic

import httpx
from google import genai
from google.genai import errors, types


LOGGER = logging.getLogger(__name__)

REQUEST_TIMEOUT_MS = 25_000
MAX_MESSAGE_CHARS = 2_000
MAX_SYSTEM_INSTRUCTION_CHARS = 2_000
MAX_CONTEXT_CHARS = 6_000
MAX_OUTPUT_TOKENS = 512


class GeminiServiceError(RuntimeError):
    """Base error for safe chatbot service failures."""


class GeminiConfigurationError(GeminiServiceError):
    """Raised when required server configuration is missing."""


class GeminiInputError(GeminiServiceError):
    """Raised when message or instruction limits are exceeded."""


class GeminiTimeoutError(GeminiServiceError):
    """Raised when the Gemini request exceeds its timeout."""


class GeminiAPIError(GeminiServiceError):
    """Raised when Gemini rejects or cannot process a request."""


class GeminiUnavailableError(GeminiAPIError):
    """Raised when Gemini returns HTTP 503."""


class GeminiRateLimitError(GeminiAPIError):
    """Raised when Gemini returns HTTP 429."""


class GeminiEmptyResponseError(GeminiServiceError):
    """Raised when Gemini returns no usable text."""


class GeminiService:
    def __init__(self, *, client_factory=None):
        self._api_key = os.getenv("GEMINI_API_KEY", "").strip()
        self._model = os.getenv("GEMINI_MODEL", "").strip()
        if not self._api_key:
            raise GeminiConfigurationError("GEMINI_API_KEY belum dikonfigurasi.")
        if not self._model:
            raise GeminiConfigurationError("GEMINI_MODEL belum dikonfigurasi.")
        self._client_factory = client_factory or genai.Client

    def generate_reply(self, message, *, system_instruction, context=""):
        if not isinstance(message, str) or not message.strip():
            raise GeminiInputError("Pesan harus berisi teks.")
        if len(message) > MAX_MESSAGE_CHARS:
            raise GeminiInputError("Pesan melebihi batas panjang.")
        if not isinstance(system_instruction, str) or not system_instruction.strip():
            raise GeminiInputError("System instruction harus berisi teks.")
        if len(system_instruction) > MAX_SYSTEM_INSTRUCTION_CHARS:
            raise GeminiInputError("System instruction melebihi batas panjang.")
        if not isinstance(context, str):
            raise GeminiInputError("Konteks harus berupa teks.")
        if len(context) > MAX_CONTEXT_CHARS:
            raise GeminiInputError("Konteks melebihi batas panjang.")

        instruction = system_instruction.strip()
        if context.strip():
            instruction = f"{instruction}\n\nKonteks:\n{context.strip()}"

        started = monotonic()
        try:
            with self._client_factory(
                api_key=self._api_key,
                http_options=types.HttpOptions(timeout=REQUEST_TIMEOUT_MS),
            ) as client:
                response = client.models.generate_content(
                    model=self._model,
                    contents=message.strip(),
                    config=types.GenerateContentConfig(
                        system_instruction=instruction,
                        max_output_tokens=MAX_OUTPUT_TOKENS,
                    ),
                )
        except httpx.TimeoutException:
            LOGGER.warning("Gemini timeout after %d ms", round((monotonic() - started) * 1000))
            raise GeminiTimeoutError("Permintaan ke Gemini melewati batas waktu.") from None
        except errors.APIError as error:
            LOGGER.warning("Gemini HTTP %d after %d ms (message_chars=%d, context_chars=%d)",
                           error.code, round((monotonic() - started) * 1000), len(message), len(context))
            if error.code == 429:
                raise GeminiRateLimitError("Batas permintaan Gemini tercapai.") from None
            if error.code == 503:
                raise GeminiUnavailableError("Layanan Gemini sementara tidak tersedia.") from None
            raise GeminiAPIError("Gemini API gagal memproses permintaan.") from None
        except httpx.HTTPError as error:
            LOGGER.warning("Gemini transport failure (%s) after %d ms",
                           type(error).__name__, round((monotonic() - started) * 1000))
            raise GeminiAPIError("Koneksi ke Gemini gagal.") from None

        try:
            reply = response.text
        except (AttributeError, ValueError):
            reply = None
        if not isinstance(reply, str) or not reply.strip():
            raise GeminiEmptyResponseError("Gemini tidak mengembalikan teks jawaban.")
        return reply.strip()
