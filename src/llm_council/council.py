"""Main Council orchestrator for querying multiple LLMs."""

import logging
import asyncio
from typing import List, Dict, Any, Optional
from datetime import datetime

from .models.base import ModelClient, ModelResponse
from .aggregation.base import AggregationStrategy, AggregationResult

logger = logging.getLogger(__name__)


class Council:
    """Orchestrates querying multiple LLMs and aggregating their responses.

    The Council manages a collection of model clients, queries them in parallel,
    and uses an aggregation strategy to synthesize a final answer.
    """

    def __init__(
        self,
        models: List[ModelClient],
        aggregation_strategy: AggregationStrategy,
        config: Optional[Dict[str, Any]] = None
    ):
        """Initialize the Council.

        Args:
            models: List of model clients to query
            aggregation_strategy: Strategy for aggregating responses
            config: Optional configuration for the council
        """
        self.models = models
        self.aggregation_strategy = aggregation_strategy
        self.config = config or {}
        self.history: List[Dict[str, Any]] = []

    async def deliberate(
        self,
        prompt: str,
        **kwargs
    ) -> AggregationResult:
        """Query all models and aggregate their responses.

        This is the main method that orchestrates the entire council process:
        1. Query all models in parallel
        2. Collect responses
        3. Aggregate using the configured strategy
        4. Store in history

        Args:
            prompt: The question/prompt to send to all models
            **kwargs: Additional parameters to pass to model clients

        Returns:
            AggregationResult with the council's synthesized answer
        """
        logger.info(f"Council deliberating on prompt with {len(self.models)} models")
        start_time = datetime.now()

        responses = await self._query_all_models(prompt, **kwargs)

        result = await self.aggregation_strategy.aggregate(responses)

        end_time = datetime.now()
        deliberation_time = (end_time - start_time).total_seconds()

        self.history.append({
            "prompt": prompt,
            "result": result,
            "deliberation_time": deliberation_time,
            "timestamp": end_time,
        })

        logger.info(
            f"Council deliberation complete. "
            f"Success rate: {result.success_rate:.1%}, "
            f"Time: {deliberation_time:.2f}s"
        )

        return result

    async def _query_all_models(
        self,
        prompt: str,
        **kwargs
    ) -> List[ModelResponse]:
        """Query all models in parallel.

        Args:
            prompt: The prompt to send
            **kwargs: Additional parameters for model queries

        Returns:
            List of ModelResponse objects from all models
        """
        tasks = [
            self._query_single_model(model, prompt, **kwargs)
            for model in self.models
        ]

        responses = await asyncio.gather(*tasks, return_exceptions=True)

        processed_responses = []
        for idx, response in enumerate(responses):
            if isinstance(response, Exception):
                logger.error(
                    f"Exception querying {self.models[idx]}: {str(response)}"
                )
                processed_responses.append(
                    ModelResponse(
                        model_name=self.models[idx].model_name,
                        content="",
                        metadata={},
                        timestamp=datetime.now(),
                        error=str(response),
                    )
                )
            else:
                processed_responses.append(response)

        return processed_responses

    async def _query_single_model(
        self,
        model: ModelClient,
        prompt: str,
        **kwargs
    ) -> ModelResponse:
        """Query a single model with error handling.

        Args:
            model: The model client to query
            prompt: The prompt to send
            **kwargs: Additional parameters

        Returns:
            ModelResponse from the model
        """
        try:
            response = await model.query(prompt, **kwargs)
            return response
        except Exception as e:
            logger.error(f"Error querying {model.model_name}: {str(e)}")
            return ModelResponse(
                model_name=model.model_name,
                content="",
                metadata={},
                timestamp=datetime.now(),
                error=str(e),
            )

    def get_context_for_injection(
        self,
        result: AggregationResult,
        format_template: Optional[str] = None
    ) -> str:
        """Format the council result for injection into a main model's context.

        This prepares the council's deliberation in a format suitable for
        adding to a main chat model's context window.

        Args:
            result: The aggregation result to format
            format_template: Optional custom template for formatting

        Returns:
            Formatted string ready for context injection
        """
        if format_template is None:
            format_template = self.config.get(
                "context_template",
                "Council Deliberation:\n{aggregated_content}\n\n"
                "This synthesis represents the collective wisdom of {num_models} "
                "AI models, with a {success_rate:.1%} success rate."
            )

        return format_template.format(
            aggregated_content=result.aggregated_content,
            num_models=len(result.individual_responses),
            success_rate=result.success_rate,
            method=result.method,
        )

    def add_model(self, model: ModelClient) -> None:
        """Add a new model to the council.

        Args:
            model: ModelClient to add
        """
        self.models.append(model)
        logger.info(f"Added model {model.model_name} to council")

    def remove_model(self, model_name: str) -> bool:
        """Remove a model from the council.

        Args:
            model_name: Name of the model to remove

        Returns:
            True if model was removed, False if not found
        """
        original_count = len(self.models)
        self.models = [m for m in self.models if m.model_name != model_name]
        removed = len(self.models) < original_count

        if removed:
            logger.info(f"Removed model {model_name} from council")
        else:
            logger.warning(f"Model {model_name} not found in council")

        return removed

    def get_history(self, limit: Optional[int] = None) -> List[Dict[str, Any]]:
        """Get council deliberation history.

        Args:
            limit: Optional limit on number of history entries to return

        Returns:
            List of historical deliberations
        """
        if limit is None:
            return self.history
        return self.history[-limit:]

    def clear_history(self) -> None:
        """Clear the council's deliberation history."""
        self.history = []
        logger.info("Council history cleared")

    def get_statistics(self) -> Dict[str, Any]:
        """Get statistics about the council's performance.

        Returns:
            Dictionary with performance statistics
        """
        if not self.history:
            return {
                "total_deliberations": 0,
                "average_success_rate": 0.0,
                "average_deliberation_time": 0.0,
            }

        success_rates = [
            entry["result"].success_rate for entry in self.history
        ]
        deliberation_times = [
            entry["deliberation_time"] for entry in self.history
        ]

        return {
            "total_deliberations": len(self.history),
            "average_success_rate": sum(success_rates) / len(success_rates),
            "average_deliberation_time": sum(deliberation_times) / len(deliberation_times),
            "total_models": len(self.models),
            "aggregation_method": self.aggregation_strategy.name,
        }

    def __repr__(self) -> str:
        """String representation of the Council."""
        return (
            f"Council(models={len(self.models)}, "
            f"strategy={self.aggregation_strategy.name})"
        )
