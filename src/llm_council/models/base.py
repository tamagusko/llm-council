"""Base classes for model clients."""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Dict, Any, Optional
from datetime import datetime


@dataclass
class ModelResponse:
    """Represents a response from an LLM model.

    Attributes:
        model_name: Name/identifier of the model that generated the response
        content: The actual text response from the model
        metadata: Additional information (tokens used, latency, etc.)
        timestamp: When the response was generated
        error: Error message if the request failed
    """
    model_name: str
    content: str
    metadata: Dict[str, Any]
    timestamp: datetime
    error: Optional[str] = None

    @property
    def is_error(self) -> bool:
        """Check if this response contains an error."""
        return self.error is not None

    @property
    def success(self) -> bool:
        """Check if this response was successful."""
        return self.error is None


class ModelClient(ABC):
    """Abstract base class for all LLM client implementations.

    This defines the interface that all model clients must implement,
    ensuring consistency across different LLM providers.
    """

    def __init__(self, model_name: str, config: Optional[Dict[str, Any]] = None):
        """Initialize the model client.

        Args:
            model_name: Name/identifier of the model to use
            config: Provider-specific configuration options
        """
        self.model_name = model_name
        self.config = config or {}

    @abstractmethod
    async def query(self, prompt: str, **kwargs) -> ModelResponse:
        """Query the model with a prompt.

        Args:
            prompt: The text prompt to send to the model
            **kwargs: Additional model-specific parameters

        Returns:
            ModelResponse containing the model's response or error
        """
        pass

    @abstractmethod
    def validate_config(self) -> bool:
        """Validate that the client is properly configured.

        Returns:
            True if configuration is valid, False otherwise
        """
        pass

    def __repr__(self) -> str:
        """String representation of the client."""
        return f"{self.__class__.__name__}(model_name='{self.model_name}')"
