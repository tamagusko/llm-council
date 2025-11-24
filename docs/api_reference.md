# API Reference

Complete API documentation for LLM Council.

**Author:** Tiago Tamagusko (tamagusko@gmail.com)

## Core Classes

### Council

Main orchestrator for querying multiple LLMs and aggregating responses.

```python
from llm_council import Council

council = Council(
    models: List[ModelClient],
    aggregation_strategy: AggregationStrategy,
    config: Optional[Dict[str, Any]] = None
)
```

#### Methods

**deliberate(prompt, **kwargs) -> AggregationResult**
```python
result = await council.deliberate("What is machine learning?")
```

**get_context_for_injection(result, format_template=None) -> str**
```python
context = council.get_context_for_injection(result)
```

**add_model(model) -> None**
```python
council.add_model(new_model)
```

**remove_model(model_name) -> bool**
```python
council.remove_model("llama2")
```

**get_history(limit=None) -> List[Dict]**
```python
history = council.get_history(limit=10)
```

**get_statistics() -> Dict**
```python
stats = council.get_statistics()
# Returns: {total_deliberations, average_success_rate, average_time, ...}
```

## Model Clients

### ModelClient (Base)

Abstract base class for model clients.

```python
from llm_council.models import ModelClient

# Abstract methods:
async def query(prompt: str, **kwargs) -> ModelResponse
def validate_config() -> bool
```

### OllamaClient

```python
from llm_council.models import OllamaClient

client = OllamaClient("llama2", base_url="http://localhost:11434")
response = await client.query("Hello!")
```

### OpenAIClient

```python
from llm_council.models import OpenAIClient

client = OpenAIClient("gpt-4", {"api_key": "sk-..."})
response = await client.query("Explain quantum computing")
```

### AnthropicClient

```python
from llm_council.models import AnthropicClient

client = AnthropicClient("claude-3-opus-20240229", {"api_key": "sk-ant-..."})
response = await client.query("Write a poem")
```

### GeminiClient

```python
from llm_council.models import GeminiClient

client = GeminiClient("gemini-pro", {"api_key": "..."})
response = await client.query("Explain photosynthesis")
```

## Data Classes

### ModelResponse

Response from an LLM model.

```python
from llm_council.models import ModelResponse

# Attributes:
model_name: str
content: str
metadata: Dict[str, Any]
timestamp: datetime
error: Optional[str]

# Properties:
is_error: bool
success: bool
```

### AggregationResult

Result of aggregating multiple model responses.

```python
from llm_council.aggregation import AggregationResult

# Attributes:
aggregated_content: str
method: str
individual_responses: List[ModelResponse]
metadata: Dict[str, Any]
timestamp: datetime

# Properties:
successful_responses: List[ModelResponse]
failed_responses: List[ModelResponse]
success_rate: float
```

## Aggregation Strategies

### AggregationStrategy (Base)

Abstract base class for aggregation strategies.

```python
from llm_council.aggregation import AggregationStrategy

# Abstract methods:
async def aggregate(responses: List[ModelResponse]) -> AggregationResult
@property
def name(self) -> str
```

### MajorityVoteStrategy

```python
from llm_council.aggregation import MajorityVoteStrategy

strategy = MajorityVoteStrategy({"similarity_threshold": 0.75})
```

### WeightedScoreStrategy

```python
from llm_council.aggregation import WeightedScoreStrategy

strategy = WeightedScoreStrategy({
    "model_weights": {
        "gpt-4": 2.0,
        "claude-3-opus": 1.8,
    },
    "default_weight": 1.0,
})
```

### SummarizationStrategy

```python
from llm_council.aggregation import SummarizationStrategy
from llm_council.models import OpenAIClient

summarizer = OpenAIClient("gpt-3.5-turbo")
strategy = SummarizationStrategy({}, summarizer)
```

## Configuration

### ConfigLoader

Loads and validates configuration from YAML files.

```python
from llm_council.config import ConfigLoader

# Load configuration
models, strategy, config = ConfigLoader.load_full_config("config.yaml")

# Create council
council = Council(models, strategy, config)
```

#### Class Methods

**load_from_file(config_path) -> Dict**

**create_model_clients(models_config) -> List[ModelClient]**

**create_aggregation_strategy(strategy_config, summarizer_client=None) -> AggregationStrategy**

**load_full_config(config_path) -> tuple[List[ModelClient], AggregationStrategy, Dict]**

## Utilities

### format_result_as_json(result) -> str

```python
from llm_council.utils import format_result_as_json
json_str = format_result_as_json(result)
```

### save_result_to_file(result, filepath)

```python
from llm_council.utils import save_result_to_file
save_result_to_file(result, "output.json")
```

### format_result_as_markdown(result) -> str

```python
from llm_council.utils import format_result_as_markdown
markdown = format_result_as_markdown(result)
```

### print_result_summary(result)

```python
from llm_council.utils import print_result_summary
print_result_summary(result)
```

### validate_environment() -> Dict[str, bool]

```python
from llm_council.utils import validate_environment
packages = validate_environment()
# Returns: {"aiohttp": True, "openai": False, ...}
```

### print_environment_status()

```python
from llm_council.utils import print_environment_status
print_environment_status()
```

### setup_logging(level)

```python
from llm_council.config import setup_logging
setup_logging("INFO")  # or "DEBUG", "WARNING"
```

## Exceptions

### ConfigurationError

```python
from llm_council.config import ConfigurationError

try:
    config = ConfigLoader.load_from_file("invalid.yaml")
except ConfigurationError as e:
    print(f"Configuration error: {e}")
```

## Common Patterns

### Complete Workflow

```python
import asyncio
from llm_council.config import ConfigLoader, setup_logging
from llm_council import Council

async def main():
    setup_logging("INFO")
    models, strategy, config = ConfigLoader.load_full_config("config.yaml")
    council = Council(models, strategy, config)

    result = await council.deliberate("Your question")
    print(result.aggregated_content)

    stats = council.get_statistics()
    print(stats)

asyncio.run(main())
```

### Error Handling

```python
from llm_council.config import ConfigurationError

try:
    models, strategy, config = ConfigLoader.load_full_config("config.yaml")
    council = Council(models, strategy, config)
    result = await council.deliberate("Question")

    if result.success_rate < 0.5:
        print("Warning: Low success rate")

    for response in result.failed_responses:
        print(f"Failed: {response.model_name} - {response.error}")

except ConfigurationError as e:
    print(f"Configuration error: {e}")
except Exception as e:
    print(f"Error: {e}")
```

### Dynamic Model Management

```python
council = Council(initial_models, strategy)

# Add model
new_model = OpenAIClient("gpt-4")
council.add_model(new_model)

# Remove model
council.remove_model("llama2")

# Query
result = await council.deliberate("Question")
```

---

Author: Tiago Tamagusko (tamagusko@gmail.com)
Repository: https://github.com/tamagusko/llm-council
