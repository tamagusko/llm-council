# Extending LLM Council

Add custom model providers and aggregation strategies.

**Author:** Tiago Tamagusko (tamagusko@gmail.com)

## Add Model Provider

### 1. Create Client Class

Create `src/llm_council/models/custom_client.py`:

```python
"""Custom AI client implementation."""

import logging
from typing import Dict, Any, Optional
from datetime import datetime

from .base import ModelClient, ModelResponse

logger = logging.getLogger(__name__)


class CustomAIClient(ModelClient):
    """Client for Custom AI models."""

    def __init__(self, model_name: str, config: Optional[Dict[str, Any]] = None):
        super().__init__(model_name, config)
        self.api_key = self.config.get("api_key")
        self.endpoint = self.config.get("endpoint", "https://api.customai.com/v1")

    async def query(self, prompt: str, **kwargs) -> ModelResponse:
        """Query the Custom AI model."""
        if not self.api_key:
            return ModelResponse(
                model_name=self.model_name,
                content="",
                metadata={},
                timestamp=datetime.now(),
                error="API key not configured"
            )

        start_time = datetime.now()

        try:
            # Make API call
            response_content = "Response from API"

            end_time = datetime.now()
            latency = (end_time - start_time).total_seconds()

            return ModelResponse(
                model_name=self.model_name,
                content=response_content,
                metadata={"latency_seconds": latency},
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
        """Validate configuration."""
        if not self.api_key:
            logger.warning("API key not configured")
            return False
        return True
```

### 2. Update Exports

Edit `src/llm_council/models/__init__.py`:

```python
from .custom_client import CustomAIClient

__all__ = [
    # ... existing exports ...
    "CustomAIClient",
]
```

### 3. Register in ConfigLoader

Edit `src/llm_council/config.py`:

```python
from .models import CustomAIClient

class ConfigLoader:
    MODEL_TYPES = {
        # ... existing types ...
        "customai": CustomAIClient,
    }
```

### 4. Use in Configuration

```yaml
models:
  - type: customai
    name: custom-model-v1
    config:
      api_key: ${CUSTOMAI_API_KEY}
```

### 5. Add Tests

Create `tests/test_custom_client.py`:

```python
import pytest
from llm_council.models import CustomAIClient, ModelResponse

@pytest.mark.asyncio
async def test_custom_client_query():
    client = CustomAIClient("custom-model-v1", {"api_key": "test-key"})
    response = await client.query("Test prompt")
    assert isinstance(response, ModelResponse)
    assert response.model_name == "custom-model-v1"

def test_custom_client_validation():
    client = CustomAIClient("custom-model-v1", {"api_key": "test-key"})
    assert client.validate_config() is True

    client = CustomAIClient("custom-model-v1", {})
    assert client.validate_config() is False
```

## Add Aggregation Strategy

### 1. Create Strategy Class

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
    """Aggregation based on model confidence scores."""

    @property
    def name(self) -> str:
        return "confidence_based"

    async def aggregate(self, responses: List[ModelResponse]) -> AggregationResult:
        """Aggregate by confidence scores."""
        valid_responses = self.filter_valid_responses(responses)

        if not valid_responses:
            return AggregationResult(
                aggregated_content="No valid responses.",
                method=self.name,
                individual_responses=responses,
                metadata={"error": "All responses failed"},
                timestamp=datetime.now(),
            )

        # Extract confidence scores
        scored_responses = []
        for response in valid_responses:
            confidence = self._extract_confidence(response)
            scored_responses.append({
                "response": response,
                "confidence": confidence,
            })

        # Select highest confidence
        best = max(scored_responses, key=lambda x: x["confidence"])

        scores = {
            r["response"].model_name: r["confidence"]
            for r in scored_responses
        }

        return AggregationResult(
            aggregated_content=best["response"].content,
            method=self.name,
            individual_responses=responses,
            metadata={
                "confidence_scores": scores,
                "winner": best["response"].model_name,
            },
            timestamp=datetime.now(),
        )

    def _extract_confidence(self, response: ModelResponse) -> float:
        """Extract confidence score from metadata."""
        metadata = response.metadata or {}

        if "confidence" in metadata:
            return float(metadata["confidence"])

        # Fallback
        default = self.config.get("default_confidence", 0.5)
        length_score = min(len(response.content) / 500, 1.0)
        return default + (0.3 * length_score)
```

### 2. Update Exports

Edit `src/llm_council/aggregation/__init__.py`:

```python
from .confidence_strategy import ConfidenceStrategy

__all__ = [
    # ... existing exports ...
    "ConfidenceStrategy",
]
```

### 3. Register in ConfigLoader

Edit `src/llm_council/config.py`:

```python
from .aggregation import ConfidenceStrategy

class ConfigLoader:
    AGGREGATION_STRATEGIES = {
        # ... existing strategies ...
        "confidence_based": ConfidenceStrategy,
    }
```

### 4. Use in Configuration

```yaml
aggregation:
  type: confidence_based
  config:
    default_confidence: 0.5
```

### 5. Add Tests

Create `tests/test_confidence_strategy.py`:

```python
import pytest
from datetime import datetime
from llm_council.aggregation import ConfidenceStrategy
from llm_council.models import ModelResponse

@pytest.mark.asyncio
async def test_confidence_strategy():
    responses = [
        ModelResponse(
            model_name="model1",
            content="Short",
            metadata={"confidence": 0.6},
            timestamp=datetime.now(),
        ),
        ModelResponse(
            model_name="model2",
            content="Longer detailed answer",
            metadata={"confidence": 0.9},
            timestamp=datetime.now(),
        ),
    ]

    strategy = ConfidenceStrategy()
    result = await strategy.aggregate(responses)

    assert result.aggregated_content == "Longer detailed answer"
    assert result.method == "confidence_based"
    assert "confidence_scores" in result.metadata
```

## Custom Context Formatting

### Option 1: Configuration Template

```yaml
council:
  context_template: |
    === COUNCIL ANALYSIS ===

    Analyzed by {num_models} AI models
    Method: {method}
    Reliability: {success_rate:.0%}

    CONSENSUS:
    {aggregated_content}

    === END ===
```

### Option 2: Custom Formatter

```python
def custom_formatter(result: AggregationResult) -> str:
    """Custom formatting for results."""
    lines = [
        "=" * 60,
        "AI COUNCIL DELIBERATION",
        "=" * 60,
        "",
        f"Models: {len(result.successful_responses)}",
        f"Method: {result.method}",
        "",
        "ANSWER:",
        result.aggregated_content,
        "",
    ]

    if result.metadata:
        lines.append("METADATA:")
        for key, value in result.metadata.items():
            lines.append(f"  {key}: {value}")

    lines.append("=" * 60)
    return "\n".join(lines)

# Use
formatted = custom_formatter(result)
```

## Best Practices

1. Follow interfaces: Inherit from base classes
2. Handle errors gracefully: Return error responses
3. Add logging: Use logger for debugging
4. Include metadata: Provide observability
5. Write tests: Add comprehensive tests
6. Document: Add docstrings
7. Use type hints: For IDE support
8. Validate config: Check in `validate_config()`

## Contributing

To contribute extensions:

1. Fork repository
2. Add extension following patterns above
3. Add tests and documentation
4. Submit pull request

Popular extension ideas:
- Additional LLM providers (Cohere, AI21, HuggingFace)
- Advanced strategies (debate, iterative refinement)
- Response quality scoring
- Cost optimization
- Caching layers

---

Author: Tiago Tamagusko (tamagusko@gmail.com)
Repository: https://github.com/tamagusko/llm-council
