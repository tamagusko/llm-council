"""Weighted scoring aggregation strategy."""

import logging
from typing import List, Dict
from datetime import datetime

from .base import AggregationStrategy, AggregationResult
from ..models.base import ModelResponse

logger = logging.getLogger(__name__)


class WeightedScoreStrategy(AggregationStrategy):
    """Aggregation using weighted scores for each model.

    Each model can have a different weight/importance. The response from
    the highest-weighted model is selected, or weights are used to combine
    responses in a more sophisticated way.
    """

    @property
    def name(self) -> str:
        return "weighted_score"

    async def aggregate(self, responses: List[ModelResponse]) -> AggregationResult:
        """Aggregate using weighted scoring.

        Args:
            responses: List of model responses

        Returns:
            AggregationResult with the highest-weighted response
        """
        valid_responses = self.filter_valid_responses(responses)

        if not valid_responses:
            return AggregationResult(
                aggregated_content="No valid responses to aggregate.",
                method=self.name,
                individual_responses=responses,
                metadata={"error": "All responses failed or were empty"},
                timestamp=datetime.now(),
            )

        model_weights = self.config.get("model_weights", {})
        default_weight = self.config.get("default_weight", 1.0)

        scored_responses = []
        for response in valid_responses:
            weight = model_weights.get(response.model_name, default_weight)

            # Additional scoring factors
            length_score = min(len(response.content) / 1000, 1.0)

            # Combine weights
            total_score = weight * (0.7 + 0.3 * length_score)

            scored_responses.append({
                "response": response,
                "score": total_score,
                "weight": weight,
                "length_score": length_score,
            })

        best = max(scored_responses, key=lambda x: x["score"])

        scores_detail = {
            r["response"].model_name: {
                "score": r["score"],
                "weight": r["weight"],
                "length_score": r["length_score"],
            }
            for r in scored_responses
        }

        return AggregationResult(
            aggregated_content=best["response"].content,
            method=self.name,
            individual_responses=responses,
            metadata={
                "scores": scores_detail,
                "winner": best["response"].model_name,
                "winning_score": best["score"],
                "model_weights": model_weights,
            },
            timestamp=datetime.now(),
        )
