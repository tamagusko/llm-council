"""Majority vote aggregation strategy."""

import logging
from typing import List, Dict
from datetime import datetime
from collections import Counter
import difflib

from .base import AggregationStrategy, AggregationResult
from ..models.base import ModelResponse

logger = logging.getLogger(__name__)


class MajorityVoteStrategy(AggregationStrategy):
    """Aggregation by finding the most common response.

    This strategy groups similar responses and selects the one that appears
    most frequently. Uses fuzzy matching to handle slight variations in wording.
    """

    @property
    def name(self) -> str:
        return "majority_vote"

    async def aggregate(self, responses: List[ModelResponse]) -> AggregationResult:
        """Aggregate by majority vote.

        Args:
            responses: List of model responses

        Returns:
            AggregationResult with the most common response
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

        similarity_threshold = self.config.get("similarity_threshold", 0.8)
        groups = self._group_similar_responses(valid_responses, similarity_threshold)

        largest_group = max(groups.values(), key=len)
        vote_counts = {k: len(v) for k, v in groups.items()}

        return AggregationResult(
            aggregated_content=largest_group[0].content,
            method=self.name,
            individual_responses=responses,
            metadata={
                "vote_counts": vote_counts,
                "total_groups": len(groups),
                "winning_group_size": len(largest_group),
                "similarity_threshold": similarity_threshold,
            },
            timestamp=datetime.now(),
        )

    def _group_similar_responses(
        self,
        responses: List[ModelResponse],
        threshold: float
    ) -> Dict[int, List[ModelResponse]]:
        """Group responses by similarity.

        Args:
            responses: List of responses to group
            threshold: Similarity threshold (0-1) for grouping

        Returns:
            Dictionary mapping group ID to list of similar responses
        """
        groups: Dict[int, List[ModelResponse]] = {}
        group_representatives: List[str] = []

        for response in responses:
            content = response.content.strip().lower()
            placed = False

            for idx, representative in enumerate(group_representatives):
                similarity = difflib.SequenceMatcher(
                    None, content, representative
                ).ratio()

                if similarity >= threshold:
                    groups[idx].append(response)
                    placed = True
                    break

            if not placed:
                new_group_id = len(group_representatives)
                groups[new_group_id] = [response]
                group_representatives.append(content)

        return groups
