"""Google Gemini API client."""

import logging
from typing import Dict, Any, Optional
from datetime import datetime
import os

try:
    import google.generativeai as genai
    from google.generativeai.types import GenerationConfig
except ImportError:
    genai = None
    GenerationConfig = None

from .base import ModelClient, ModelResponse

logger = logging.getLogger(__name__)


class GeminiClient(ModelClient):
    """Client for Google Gemini models via API.

    Supports Gemini Pro and other Google AI models.
    Requires GOOGLE_API_KEY environment variable or api_key in config.
    """

    def __init__(self, model_name: str, config: Optional[Dict[str, Any]] = None):
        """Initialize Gemini client.

        Args:
            model_name: Name of the Gemini model (e.g., 'gemini-pro')
            config: Configuration including api_key
        """
        super().__init__(model_name, config)
        api_key = self.config.get("api_key") or os.getenv("GOOGLE_API_KEY")

        if genai is None:
            self.model = None
            logger.warning("google-generativeai package not installed")
        elif api_key:
            genai.configure(api_key=api_key)
            self.model = genai.GenerativeModel(self.model_name)
        else:
            self.model = None
            logger.warning("No Google API key provided")

    async def query(self, prompt: str, **kwargs) -> ModelResponse:
        """Query the Gemini model.

        Args:
            prompt: The text prompt
            **kwargs: Additional parameters (temperature, max_tokens, etc.)

        Returns:
            ModelResponse with the model's output
        """
        if self.model is None:
            return ModelResponse(
                model_name=self.model_name,
                content="",
                metadata={},
                timestamp=datetime.now(),
                error="Gemini client not initialized. Check API key and installation."
            )

        start_time = datetime.now()

        try:
            generation_config = GenerationConfig(
                temperature=kwargs.get("temperature", 0.7),
                top_p=kwargs.get("top_p", 0.95),
                max_output_tokens=kwargs.get("max_tokens", 1000),
            )

            response = await self.model.generate_content_async(
                prompt,
                generation_config=generation_config,
            )

            end_time = datetime.now()
            latency = (end_time - start_time).total_seconds()

            content = response.text if response.text else ""

            return ModelResponse(
                model_name=self.model_name,
                content=content,
                metadata={
                    "latency_seconds": latency,
                    "finish_reason": response.candidates[0].finish_reason.name if response.candidates else None,
                    "safety_ratings": [
                        {
                            "category": rating.category.name,
                            "probability": rating.probability.name
                        }
                        for rating in response.candidates[0].safety_ratings
                    ] if response.candidates else [],
                },
                timestamp=end_time,
            )

        except Exception as e:
            logger.error(f"Error querying Gemini: {str(e)}")
            return ModelResponse(
                model_name=self.model_name,
                content="",
                metadata={},
                timestamp=datetime.now(),
                error=str(e)
            )

    def validate_config(self) -> bool:
        """Validate Gemini configuration."""
        if genai is None:
            logger.warning("google-generativeai package not installed")
            return False
        if self.model is None:
            logger.warning("Gemini client not initialized")
            return False
        return True
