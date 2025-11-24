"""Base classes for aggregation strategies."""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import List, Dict, Any
from datetime import datetime

from ..models.base import ModelResponse


@dataclass
class AggregationResult:
    """Result of aggregating multiple model responses.

    Attributes:
        aggregated_content: The final aggregated/synthesized response
        method: Name of the aggregation method used
        individual_responses: Original responses from each model
        metadata: Additional information about the aggregation process
        timestamp: When the aggregation was performed
    """
    aggregated_content: str
    method: str
    individual_responses: List[ModelResponse]
    metadata: Dict[str, Any]
    timestamp: datetime

    @property
    def successful_responses(self) -> List[ModelResponse]:
        """Get only the successful responses (no errors)."""
        return [r for r in self.individual_responses if r.success]

    @property
    def failed_responses(self) -> List[ModelResponse]:
        """Get only the failed responses."""
        return [r for r in self.individual_responses if r.is_error]

    @property
    def success_rate(self) -> float:
        """Calculate the success rate of responses."""
        if not self.individual_responses:
            return 0.0
        return len(self.successful_responses) / len(self.individual_responses)


class AggregationStrategy(ABC):
    """Abstract base class for aggregation strategies.

    Different strategies can be implemented to combine multiple LLM responses
    in various ways (voting, scoring, summarization, etc.).
    """

    def __init__(self, config: Dict[str, Any] = None):
        """Initialize the aggregation strategy.

        Args:
            config: Strategy-specific configuration options
        """
        self.config = config or {}

    @abstractmethod
    async def aggregate(self, responses: List[ModelResponse]) -> AggregationResult:
        """Aggregate multiple model responses into a single result.

        Args:
            responses: List of responses from different models

        Returns:
            AggregationResult containing the synthesized response
        """
        pass

    @property
    @abstractmethod
    def name(self) -> str:
        """Name of this aggregation strategy."""
        pass

    def filter_valid_responses(self, responses: List[ModelResponse]) -> List[ModelResponse]:
        """Filter out failed responses.

        Args:
            responses: List of all responses

        Returns:
            List of only successful responses
        """
        return [r for r in responses if r.success and r.content.strip()]
