"""Summarization aggregation strategy."""

import logging
from typing import List, Optional
from datetime import datetime

from .base import AggregationStrategy, AggregationResult
from ..models.base import ModelResponse

logger = logging.getLogger(__name__)


class SummarizationStrategy(AggregationStrategy):
    """Aggregation by synthesizing all responses into a summary.

    This strategy combines insights from all model responses, potentially
    using another LLM to create a coherent synthesis.
    """

    def __init__(self, config: dict = None, summarizer_client=None):
        """Initialize summarization strategy.

        Args:
            config: Configuration options
            summarizer_client: Optional ModelClient to use for summarization
        """
        super().__init__(config)
        self.summarizer_client = summarizer_client

    @property
    def name(self) -> str:
        return "summarization"

    async def aggregate(self, responses: List[ModelResponse]) -> AggregationResult:
        """Aggregate by summarizing all responses.

        Args:
            responses: List of model responses

        Returns:
            AggregationResult with synthesized summary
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

        if self.summarizer_client:
            summary = await self._llm_summarize(valid_responses)
            method = "llm_summarization"
        else:
            summary = self._simple_summarize(valid_responses)
            method = "template_summarization"

        return AggregationResult(
            aggregated_content=summary,
            method=method,
            individual_responses=responses,
            metadata={
                "num_responses_summarized": len(valid_responses),
                "used_llm": self.summarizer_client is not None,
            },
            timestamp=datetime.now(),
        )

    def _simple_summarize(self, responses: List[ModelResponse]) -> str:
        """Create a simple template-based summary.

        Args:
            responses: Valid responses to summarize

        Returns:
            Formatted summary string
        """
        summary_parts = [
            "Council Synthesis:",
            f"\nThe council of {len(responses)} models provided the following insights:\n"
        ]

        for idx, response in enumerate(responses, 1):
            summary_parts.append(
                f"\n{idx}. {response.model_name}:\n{response.content}\n"
            )

        summary_parts.append(
            "\nCommon themes: All models contributed their unique perspectives. "
            "Consider the collective wisdom above for a comprehensive answer."
        )

        return "\n".join(summary_parts)

    async def _llm_summarize(self, responses: List[ModelResponse]) -> str:
        """Use an LLM to create an intelligent summary.

        Args:
            responses: Valid responses to summarize

        Returns:
            LLM-generated summary
        """
        responses_text = "\n\n".join([
            f"Response from {r.model_name}:\n{r.content}"
            for r in responses
        ])

        summarization_prompt = self.config.get(
            "summarization_prompt",
            "Synthesize the following responses from multiple AI models into a single, "
            "coherent answer. Identify common themes, highlight unique insights, and "
            "resolve any contradictions:\n\n{responses}"
        )

        prompt = summarization_prompt.format(responses=responses_text)

        try:
            summary_response = await self.summarizer_client.query(prompt)
            if summary_response.success:
                return summary_response.content
            else:
                logger.warning(
                    f"Summarizer failed: {summary_response.error}. "
                    "Falling back to simple summary."
                )
                return self._simple_summarize(responses)
        except Exception as e:
            logger.error(f"Error in LLM summarization: {str(e)}")
            return self._simple_summarize(responses)
