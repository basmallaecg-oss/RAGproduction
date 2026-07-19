"""
Phase 4 / 7 — OpenAI Model Loader.

Thin wrapper around the OpenAI chat completions API with:
- Configurable model (gpt-4.1, gpt-4o, gpt-4.1-mini)
- Retry logic (via tenacity)
- Streaming support
- Token usage tracking
"""

import logging
from typing import Iterator, Optional

from openai import OpenAI, APIError, RateLimitError, APIConnectionError
from tenacity import (
    retry,
    stop_after_attempt,
    wait_exponential,
    retry_if_exception_type,
    before_sleep_log,
)

import config

logger = logging.getLogger(__name__)

_RETRYABLE = (RateLimitError, APIConnectionError)


class OpenAIModel:
    """
    Wrapper for OpenAI chat completion models.

    Supports streaming and returns token usage metadata.
    """

    def __init__(
        self,
        model_name: str,
        temperature: float = config.OPENAI_GENERATION_TEMPERATURE,
        max_tokens: int = config.OPENAI_MAX_TOKENS,
    ):
        if model_name not in config.LLM_MODELS:
            raise ValueError(f"Unknown model: {model_name}")
        if config.LLM_MODELS[model_name]["provider"] != "openai":
            raise ValueError(f"'{model_name}' is not an OpenAI model")

        self.model_name = model_name
        self.temperature = temperature
        self.max_tokens = max_tokens

        if not config.OPENAI_API_KEY:
            raise RuntimeError(
                "OPENAI_API_KEY is not set. Add it to your .env file."
            )

        self._client = OpenAI(api_key=config.OPENAI_API_KEY)
        logger.info(f"OpenAI model ready: {model_name}")

    # ──────────────────────────────────────────────────────────────────────────
    # Core generation
    # ──────────────────────────────────────────────────────────────────────────

    @retry(
        retry=retry_if_exception_type(_RETRYABLE),
        wait=wait_exponential(multiplier=1, min=2, max=30),
        stop=stop_after_attempt(4),
        before_sleep=before_sleep_log(logger, logging.WARNING),
        reraise=True,
    )
    def generate(
        self,
        prompt: str,
        system_message: Optional[str] = None,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
        stream: bool = False,
    ) -> dict:
        """
        Generate a response.

        Returns:
            {
                "answer": str,
                "model": str,
                "usage": {"prompt_tokens": int, "completion_tokens": int, "total_tokens": int}
            }
        """
        messages = []
        if system_message:
            messages.append({"role": "system", "content": system_message})
        messages.append({"role": "user", "content": prompt})

        kwargs = dict(
            model=self.model_name,
            messages=messages,
            temperature=temperature if temperature is not None else self.temperature,
            max_tokens=max_tokens or self.max_tokens,
            stream=stream,
        )

        if stream:
            return self._stream(kwargs)

        try:
            response = self._client.chat.completions.create(**kwargs)
        except APIError as exc:
            logger.error(f"OpenAI API error: {exc}")
            raise

        answer = response.choices[0].message.content.strip()
        usage = response.usage

        return {
            "answer": answer,
            "model": self.model_name,
            "usage": {
                "prompt_tokens": usage.prompt_tokens,
                "completion_tokens": usage.completion_tokens,
                "total_tokens": usage.total_tokens,
            },
        }

    def _stream(self, kwargs: dict) -> Iterator[str]:
        """Yield text chunks for SSE / streaming responses."""
        for chunk in self._client.chat.completions.create(**kwargs):
            delta = chunk.choices[0].delta
            if delta.content:
                yield delta.content

    # ──────────────────────────────────────────────────────────────────────────
    # Convenience
    # ──────────────────────────────────────────────────────────────────────────

    def generate_answer(self, prompt: str, system_message: Optional[str] = None) -> dict:
        """Alias matching the generator interface."""
        return self.generate(prompt=prompt, system_message=system_message)

    def __repr__(self) -> str:
        return (
            f"OpenAIModel(name={self.model_name!r}, "
            f"temp={self.temperature}, max_tokens={self.max_tokens})"
        )
