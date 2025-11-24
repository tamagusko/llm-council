"""Anthropic API client for Claude models."""

import logging
from typing import Dict, Any, Optional
from datetime import datetime
import os

try:
    from anthropic import AsyncAnthropic
except ImportError:
    AsyncAnthropic = None

from .base import ModelClient, ModelResponse

logger = logging.getLogger(__name__)


class AnthropicClient(ModelClient):
    """Client for Anthropic Claude models via API.

    Supports Claude 3 (Opus, Sonnet, Haiku) and other Anthropic models.
    Requires ANTHROPIC_API_KEY environment variable or api_key in config.
    """

    def __init__(self, model_name: str, config: Optional[Dict[str, Any]] = None):
        """Initialize Anthropic client.

        Args:
            model_name: Name of the Claude model (e.g., 'claude-3-opus-20240229')
            config: Configuration including api_key
        """
        super().__init__(model_name, config)
        api_key = self.config.get("api_key") or os.getenv("ANTHROPIC_API_KEY")

        if AsyncAnthropic is None:
            self.client = None
            logger.warning("anthropic package not installed")
        elif api_key:
            self.client = AsyncAnthropic(api_key=api_key)
        else:
            self.client = None
            logger.warning("No Anthropic API key provided")

    async def query(self, prompt: str, **kwargs) -> ModelResponse:
        """Query the Anthropic model.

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
                error="Anthropic client not initialized. Check API key and installation."
            )

        start_time = datetime.now()

        try:
            response = await self.client.messages.create(
                model=self.model_name,
                max_tokens=kwargs.get("max_tokens", 1000),
                temperature=kwargs.get("temperature", 0.7),
                messages=[
                    {"role": "user", "content": prompt}
                ]
            )

            end_time = datetime.now()
            latency = (end_time - start_time).total_seconds()

            content = response.content[0].text if response.content else ""

            return ModelResponse(
                model_name=self.model_name,
                content=content,
                metadata={
                    "input_tokens": response.usage.input_tokens,
                    "output_tokens": response.usage.output_tokens,
                    "latency_seconds": latency,
                    "stop_reason": response.stop_reason,
                },
                timestamp=end_time,
            )

        except Exception as e:
            logger.error(f"Error querying Anthropic: {str(e)}")
            return ModelResponse(
                model_name=self.model_name,
                content="",
                metadata={},
                timestamp=datetime.now(),
                error=str(e)
            )

    def validate_config(self) -> bool:
        """Validate Anthropic configuration."""
        if AsyncAnthropic is None:
            logger.warning("anthropic package not installed")
            return False
        if self.client is None:
            logger.warning("Anthropic client not initialized")
            return False
        return True
