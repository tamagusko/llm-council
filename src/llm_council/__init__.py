"""LLM Council - A system for querying multiple LLMs and aggregating their responses."""

__version__ = "0.1.0"

from .council import Council
from .models.base import ModelClient, ModelResponse
from .aggregation.base import AggregationStrategy

__all__ = ["Council", "ModelClient", "ModelResponse", "AggregationStrategy"]
