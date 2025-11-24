"""Ollama client for local LLM inference."""

import logging
from typing import Dict, Any, Optional
from datetime import datetime
import asyncio

try:
    import aiohttp
except ImportError:
    aiohttp = None

from .base import ModelClient, ModelResponse

logger = logging.getLogger(__name__)


class OllamaClient(ModelClient):
    """Client for querying Ollama-hosted local models.

    Ollama provides a simple REST API for running local LLMs.
    Default endpoint is http://localhost:11434
    """

    def __init__(
        self,
        model_name: str,
        config: Optional[Dict[str, Any]] = None,
        base_url: str = "http://localhost:11434"
    ):
        """Initialize Ollama client.

        Args:
            model_name: Name of the Ollama model (e.g., 'llama2', 'mistral')
            config: Additional configuration options
            base_url: Base URL for Ollama API
        """
        super().__init__(model_name, config)
        self.base_url = base_url.rstrip('/')
        self.endpoint = f"{self.base_url}/api/generate"

    async def query(self, prompt: str, **kwargs) -> ModelResponse:
        """Query the Ollama model.

        Args:
            prompt: The text prompt
            **kwargs: Additional parameters (temperature, top_p, etc.)

        Returns:
            ModelResponse with the model's output
        """
        if aiohttp is None:
            return ModelResponse(
                model_name=self.model_name,
                content="",
                metadata={},
                timestamp=datetime.now(),
                error="aiohttp not installed. Install with: pip install aiohttp"
            )

        start_time = datetime.now()

        payload = {
            "model": self.model_name,
            "prompt": prompt,
            "stream": False,
            "options": {
                "temperature": kwargs.get("temperature", 0.7),
                "top_p": kwargs.get("top_p", 0.9),
            }
        }

        try:
            async with aiohttp.ClientSession() as session:
                async with session.post(
                    self.endpoint,
                    json=payload,
                    timeout=aiohttp.ClientTimeout(total=kwargs.get("timeout", 120))
                ) as response:
                    if response.status != 200:
                        error_text = await response.text()
                        logger.error(f"Ollama API error: {error_text}")
                        return ModelResponse(
                            model_name=self.model_name,
                            content="",
                            metadata={"status_code": response.status},
                            timestamp=datetime.now(),
                            error=f"API error: {error_text}"
                        )

                    result = await response.json()
                    end_time = datetime.now()
                    latency = (end_time - start_time).total_seconds()

                    return ModelResponse(
                        model_name=self.model_name,
                        content=result.get("response", ""),
                        metadata={
                            "total_duration": result.get("total_duration"),
                            "load_duration": result.get("load_duration"),
                            "eval_count": result.get("eval_count"),
                            "latency_seconds": latency,
                        },
                        timestamp=end_time,
                    )

        except asyncio.TimeoutError:
            logger.error(f"Timeout querying Ollama model {self.model_name}")
            return ModelResponse(
                model_name=self.model_name,
                content="",
                metadata={},
                timestamp=datetime.now(),
                error="Request timeout"
            )
        except Exception as e:
            logger.error(f"Error querying Ollama: {str(e)}")
            return ModelResponse(
                model_name=self.model_name,
                content="",
                metadata={},
                timestamp=datetime.now(),
                error=str(e)
            )

    def validate_config(self) -> bool:
        """Validate Ollama configuration."""
        if aiohttp is None:
            logger.warning("aiohttp not installed")
            return False
        return True
