"""Aggregation strategies for combining multiple LLM responses."""

from .base import AggregationStrategy, AggregationResult
from .majority_vote import MajorityVoteStrategy
from .weighted_score import WeightedScoreStrategy
from .summarization import SummarizationStrategy

__all__ = [
    "AggregationStrategy",
    "AggregationResult",
    "MajorityVoteStrategy",
    "WeightedScoreStrategy",
    "SummarizationStrategy",
]
