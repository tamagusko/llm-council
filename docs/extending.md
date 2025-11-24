# Extending LLM Council

This guide shows you how to extend LLM Council with new model providers and aggregation strategies.

## Adding a New Model Provider

Let's walk through adding support for a hypothetical "CustomAI" API.

### Step 1: Create the Client Class

Create `src/llm_council/models/custom_client.py`:

```python
"""Custom AI client implementation."""

import logging
from typing import Dict, Any, Optional
from datetime import datetime

from .base import ModelClient, ModelResponse

logger = logging.getLogger(__name__)


class CustomAIClient(ModelClient):
    """Client for Custom AI models.

    Add description of the API and its models here.
    """

    def __init__(self, model_name: str, config: Optional[Dict[str, Any]] = None):
        """Initialize Custom AI client.

        Args:
            model_name: Name of the Custom AI model
            config: Configuration including api_key, endpoint, etc.
        """
        super().__init__(model_name, config)

        # Extract configuration
        self.api_key = self.config.get("api_key")
        self.endpoint = self.config.get("endpoint", "https://api.customai.com/v1")

        # Initialize client library if needed
        # self.client = CustomAISDK(api_key=self.api_key)

    async def query(self, prompt: str, **kwargs) -> ModelResponse:
        """Query the Custom AI model.

        Args:
            prompt: The text prompt
            **kwargs: Additional parameters (temperature, max_tokens, etc.)

        Returns:
            ModelResponse with the model's output
        """
        if not self.api_key:
            return ModelResponse(
                model_name=self.model_name,
                content="",
                metadata={},
                timestamp=datetime.now(),
                error="Custom AI API key not configured"
            )

        start_time = datetime.now()

        try:
            # Make API call
            # response = await self.client.generate(
            #     model=self.model_name,
            #     prompt=prompt,
            #     temperature=kwargs.get("temperature", 0.7),
            #     max_tokens=kwargs.get("max_tokens", 1000),
            # )

            # For demonstration, return a mock response
            response_content = f"Mock response from {self.model_name}"

            end_time = datetime.now()
            latency = (end_time - start_time).total_seconds()

            return ModelResponse(
                model_name=self.model_name,
                content=response_content,
                metadata={
                    "latency_seconds": latency,
                    # Add other relevant metadata
                },
                timestamp=end_time,
            )

        except Exception as e:
            logger.error(f"Error querying Custom AI: {str(e)}")
            return ModelResponse(
                model_name=self.model_name,
                content="",
                metadata={},
                timestamp=datetime.now(),
                error=str(e)
            )

    def validate_config(self) -> bool:
        """Validate Custom AI configuration.

        Returns:
            True if configuration is valid
        """
        if not self.api_key:
            logger.warning("Custom AI API key not configured")
            return False

        # Add other validation checks
        # if not self.client:
        #     return False

        return True
```

### Step 2: Update Model Exports

Edit `src/llm_council/models/__init__.py`:

```python
from .custom_client import CustomAIClient

__all__ = [
    # ... existing exports ...
    "CustomAIClient",
]
```

### Step 3: Register in ConfigLoader

Edit `src/llm_council/config.py`:

```python
from .models import (
    # ... existing imports ...
    CustomAIClient,
)

class ConfigLoader:
    MODEL_TYPES = {
        # ... existing types ...
        "customai": CustomAIClient,
    }
```

### Step 4: Use in Configuration

Now you can use it in `config.yaml`:

```yaml
models:
  - type: customai
    name: custom-model-v1
    config:
      api_key: ${CUSTOMAI_API_KEY}
      endpoint: https://api.customai.com/v1
      temperature: 0.7
```

### Step 5: Add Tests

Create `tests/test_custom_client.py`:

```python
import pytest
from llm_council.models import CustomAIClient, ModelResponse

@pytest.mark.asyncio
async def test_custom_client_query():
    """Test Custom AI client query."""
    client = CustomAIClient("custom-model-v1", {"api_key": "test-key"})

    response = await client.query("Test prompt")

    assert isinstance(response, ModelResponse)
    assert response.model_name == "custom-model-v1"
    # Add more assertions

def test_custom_client_validation():
    """Test Custom AI client configuration validation."""
    # With API key
    client = CustomAIClient("custom-model-v1", {"api_key": "test-key"})
    assert client.validate_config() is True

    # Without API key
    client = CustomAIClient("custom-model-v1", {})
    assert client.validate_config() is False
```

## Adding a New Aggregation Strategy

Let's create a "confidence-based" strategy that weights responses by model confidence scores.

### Step 1: Create the Strategy Class

Create `src/llm_council/aggregation/confidence_strategy.py`:

```python
"""Confidence-based aggregation strategy."""

import logging
from typing import List
from datetime import datetime

from .base import AggregationStrategy, AggregationResult
from ..models.base import ModelResponse

logger = logging.getLogger(__name__)


class ConfidenceStrategy(AggregationStrategy):
    """Aggregation based on model confidence scores.

    This strategy weights responses by their confidence scores
    (extracted from metadata) and selects the highest-confidence response.
    """

    @property
    def name(self) -> str:
        return "confidence_based"

    async def aggregate(self, responses: List[ModelResponse]) -> AggregationResult:
        """Aggregate by confidence scores.

        Args:
            responses: List of model responses

        Returns:
            AggregationResult with the highest-confidence response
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

        # Extract confidence scores from metadata
        scored_responses = []
        for response in valid_responses:
            confidence = self._extract_confidence(response)
            scored_responses.append({
                "response": response,
                "confidence": confidence,
            })

        # Select highest confidence
        best = max(scored_responses, key=lambda x: x["confidence"])

        scores_detail = {
            r["response"].model_name: r["confidence"]
            for r in scored_responses
        }

        return AggregationResult(
            aggregated_content=best["response"].content,
            method=self.name,
            individual_responses=responses,
            metadata={
                "confidence_scores": scores_detail,
                "winner": best["response"].model_name,
                "winning_confidence": best["confidence"],
            },
            timestamp=datetime.now(),
        )

    def _extract_confidence(self, response: ModelResponse) -> float:
        """Extract confidence score from response metadata.

        Args:
            response: Model response

        Returns:
            Confidence score (0.0 to 1.0)
        """
        # Try to extract from metadata
        metadata = response.metadata or {}

        # Different providers might report confidence differently
        if "confidence" in metadata:
            return float(metadata["confidence"])

        # Fallback: use heuristics
        # Longer responses might indicate more confidence
        length_score = min(len(response.content) / 500, 1.0)

        # Use default confidence
        default_confidence = self.config.get("default_confidence", 0.5)

        return default_confidence + (0.3 * length_score)
```

### Step 2: Update Aggregation Exports

Edit `src/llm_council/aggregation/__init__.py`:

```python
from .confidence_strategy import ConfidenceStrategy

__all__ = [
    # ... existing exports ...
    "ConfidenceStrategy",
]
```

### Step 3: Register in ConfigLoader

Edit `src/llm_council/config.py`:

```python
from .aggregation import (
    # ... existing imports ...
    ConfidenceStrategy,
)

class ConfigLoader:
    AGGREGATION_STRATEGIES = {
        # ... existing strategies ...
        "confidence_based": ConfidenceStrategy,
    }
```

### Step 4: Use in Configuration

```yaml
aggregation:
  type: confidence_based
  config:
    default_confidence: 0.5
```

### Step 5: Add Tests

Create `tests/test_confidence_strategy.py`:

```python
import pytest
from datetime import datetime
from llm_council.aggregation import ConfidenceStrategy
from llm_council.models import ModelResponse

@pytest.mark.asyncio
async def test_confidence_strategy():
    """Test confidence-based aggregation."""
    responses = [
        ModelResponse(
            model_name="model1",
            content="Short answer",
            metadata={"confidence": 0.6},
            timestamp=datetime.now(),
        ),
        ModelResponse(
            model_name="model2",
            content="Much longer and more detailed answer with lots of content",
            metadata={"confidence": 0.9},
            timestamp=datetime.now(),
        ),
    ]

    strategy = ConfidenceStrategy()
    result = await strategy.aggregate(responses)

    assert result.aggregated_content == "Much longer and more detailed answer with lots of content"
    assert result.method == "confidence_based"
    assert "confidence_scores" in result.metadata
```

## Advanced: Custom Context Formatting

You can customize how council results are formatted for context injection.

### Option 1: Configuration Template

```yaml
council:
  context_template: |
    === COUNCIL ANALYSIS ===

    Question analyzed by {num_models} expert AI models
    Aggregation method: {method}
    Reliability: {success_rate:.0%}

    CONSENSUS ANSWER:
    {aggregated_content}

    === END COUNCIL ANALYSIS ===
```

### Option 2: Custom Formatter Function

```python
def custom_formatter(result: AggregationResult) -> str:
    """Custom formatting for council results."""
    lines = [
        "=" * 60,
        "AI COUNCIL DELIBERATION",
        "=" * 60,
        "",
        f"Question analyzed by {len(result.successful_responses)} models",
        f"Method: {result.method}",
        "",
        "SYNTHESIZED ANSWER:",
        result.aggregated_content,
        "",
    ]

    if result.metadata:
        lines.append("METADATA:")
        for key, value in result.metadata.items():
            lines.append(f"  {key}: {value}")

    lines.append("=" * 60)
    return "\n".join(lines)

# Use it
formatted = custom_formatter(result)
```

## Advanced: Response Post-Processing

Add middleware for processing responses before aggregation:

```python
from typing import List, Callable
from llm_council.models import ModelResponse

class PostProcessor:
    """Post-process model responses."""

    def __init__(self, processors: List[Callable[[ModelResponse], ModelResponse]]):
        self.processors = processors

    def process(self, responses: List[ModelResponse]) -> List[ModelResponse]:
        """Apply all processors to responses."""
        processed = responses
        for processor in self.processors:
            processed = [processor(r) for r in processed]
        return processed


# Example processors
def remove_markdown(response: ModelResponse) -> ModelResponse:
    """Remove markdown formatting from response."""
    content = response.content.replace("**", "").replace("*", "")
    return ModelResponse(
        model_name=response.model_name,
        content=content,
        metadata=response.metadata,
        timestamp=response.timestamp,
        error=response.error,
    )

def limit_length(response: ModelResponse, max_length: int = 500) -> ModelResponse:
    """Limit response length."""
    content = response.content[:max_length]
    return ModelResponse(
        model_name=response.model_name,
        content=content,
        metadata={**response.metadata, "truncated": len(response.content) > max_length},
        timestamp=response.timestamp,
        error=response.error,
    )


# Use with Council
post_processor = PostProcessor([remove_markdown, lambda r: limit_length(r, 1000)])

# In deliberation
responses = await council._query_all_models(prompt)
responses = post_processor.process(responses)
result = await strategy.aggregate(responses)
```

## Best Practices for Extensions

1. **Follow the Interface**: Always inherit from base classes and implement required methods
2. **Handle Errors Gracefully**: Return error responses rather than raising exceptions
3. **Add Logging**: Use the logger for debugging and monitoring
4. **Include Metadata**: Provide rich metadata for observability
5. **Write Tests**: Add comprehensive tests for new functionality
6. **Document**: Add docstrings and update documentation
7. **Type Hints**: Use type hints for better IDE support and type checking
8. **Validate Configuration**: Check configuration in `validate_config()`

## Contributing Extensions

If you create a useful extension, consider contributing it:

1. Fork the repository
2. Add your extension following the patterns above
3. Add tests and documentation
4. Submit a pull request

Popular extension ideas:
- Support for additional LLM providers (Cohere, AI21, etc.)
- Advanced aggregation strategies (debate, iterative refinement, etc.)
- Response quality scoring
- Cost optimization strategies
- Caching layers
