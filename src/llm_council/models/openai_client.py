"""OpenAI API client for GPT models."""

import logging
from typing import Dict, Any, Optional
from datetime import datetime
import os

try:
    from openai import AsyncOpenAI
except ImportError:
    AsyncOpenAI = None

from .base import ModelClient, ModelResponse

logger = logging.getLogger(__name__)


class OpenAIClient(ModelClient):
    """Client for OpenAI GPT models via API.

    Supports GPT-4, GPT-3.5-turbo, and other OpenAI models.
    Requires OPENAI_API_KEY environment variable or api_key in config.
    """

    def __init__(self, model_name: str, config: Optional[Dict[str, Any]] = None):
        """Initialize OpenAI client.

        Args:
            model_name: Name of the OpenAI model (e.g., 'gpt-4', 'gpt-3.5-turbo')
            config: Configuration including api_key, organization, etc.
        """
        super().__init__(model_name, config)
        api_key = self.config.get("api_key") or os.getenv("OPENAI_API_KEY")

        if AsyncOpenAI is None:
            self.client = None
            logger.warning("openai package not installed")
        elif api_key:
            self.client = AsyncOpenAI(
                api_key=api_key,
                organization=self.config.get("organization"),
            )
        else:
            self.client = None
            logger.warning("No OpenAI API key provided")

    async def query(self, prompt: str, **kwargs) -> ModelResponse:
        """Query the OpenAI model.

        Args:
            prompt: The text prompt
            **kwargs: Additional parameters (temperature, max_tokens, etc.)

        Returns:
            ModelResponse with the model's output
        """
        if self.client is None:
            return ModelResponse(
                model_name=self.model_name,
                content="",
                metadata={},
                timestamp=datetime.now(),
                error="OpenAI client not initialized. Check API key and installation."
            )

        start_time = datetime.now()

        try:
            response = await self.client.chat.completions.create(
                model=self.model_name,
                messages=[
                    {"role": "user", "content": prompt}
                ],
                temperature=kwargs.get("temperature", 0.7),
                max_tokens=kwargs.get("max_tokens", 1000),
                top_p=kwargs.get("top_p", 1.0),
            )

            end_time = datetime.now()
            latency = (end_time - start_time).total_seconds()

            content = response.choices[0].message.content or ""

            return ModelResponse(
                model_name=self.model_name,
                content=content,
                metadata={
                    "prompt_tokens": response.usage.prompt_tokens,
                    "completion_tokens": response.usage.completion_tokens,
                    "total_tokens": response.usage.total_tokens,
                    "latency_seconds": latency,
                    "finish_reason": response.choices[0].finish_reason,
                },
                timestamp=end_time,
            )

        except Exception as e:
            logger.error(f"Error querying OpenAI: {str(e)}")
            return ModelResponse(
                model_name=self.model_name,
                content="",
                metadata={},
                timestamp=datetime.now(),
                error=str(e)
            )

    def validate_config(self) -> bool:
        """Validate OpenAI configuration."""
        if AsyncOpenAI is None:
            logger.warning("openai package not installed")
            return False
        if self.client is None:
            logger.warning("OpenAI client not initialized")
            return False
        return True
