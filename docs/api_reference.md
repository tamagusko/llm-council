# API Reference

Complete API documentation for LLM Council.

## Core Classes

### Council

Main orchestrator for querying multiple LLMs and aggregating responses.

```python
from llm_council import Council
```

#### Constructor

```python
Council(
    models: List[ModelClient],
    aggregation_strategy: AggregationStrategy,
    config: Optional[Dict[str, Any]] = None
)
```

**Parameters:**
- `models`: List of model clients to query
- `aggregation_strategy`: Strategy for aggregating responses
- `config`: Optional council configuration

#### Methods

##### deliberate()

```python
async def deliberate(prompt: str, **kwargs) -> AggregationResult
```

Query all models and aggregate their responses.

**Parameters:**
- `prompt`: The question/prompt to send to all models
- `**kwargs`: Additional parameters to pass to model clients

**Returns:** `AggregationResult`

**Example:**
```python
result = await council.deliberate("What is machine learning?")
print(result.aggregated_content)
```

##### get_context_for_injection()

```python
def get_context_for_injection(
    result: AggregationResult,
    format_template: Optional[str] = None
) -> str
```

Format the council result for injection into a main model's context.

**Parameters:**
- `result`: The aggregation result to format
- `format_template`: Optional custom template

**Returns:** Formatted string

**Example:**
```python
context = council.get_context_for_injection(result)
```

##### add_model()

```python
def add_model(model: ModelClient) -> None
```

Add a new model to the council.

##### remove_model()

```python
def remove_model(model_name: str) -> bool
```

Remove a model from the council. Returns True if removed.

##### get_history()

```python
def get_history(limit: Optional[int] = None) -> List[Dict[str, Any]]
```

Get council deliberation history.

##### get_statistics()

```python
def get_statistics() -> Dict[str, Any]
```

Get performance statistics.

**Returns:**
```python
{
    "total_deliberations": int,
    "average_success_rate": float,
    "average_deliberation_time": float,
    "total_models": int,
    "aggregation_method": str,
}
```

---

## Model Clients

### ModelClient (Base Class)

Abstract base class for all model clients.

```python
from llm_council.models import ModelClient
```

#### Abstract Methods

##### query()

```python
async def query(prompt: str, **kwargs) -> ModelResponse
```

Query the model with a prompt.

##### validate_config()

```python
def validate_config() -> bool
```

Validate that the client is properly configured.

---

### OllamaClient

Client for Ollama-hosted local models.

```python
from llm_council.models import OllamaClient
```

#### Constructor

```python
OllamaClient(
    model_name: str,
    config: Optional[Dict[str, Any]] = None,
    base_url: str = "http://localhost:11434"
)
```

**Example:**
```python
client = OllamaClient("llama2", base_url="http://localhost:11434")
response = await client.query("Hello!")
```

---

### OpenAIClient

Client for OpenAI GPT models.

```python
from llm_council.models import OpenAIClient
```

#### Constructor

```python
OpenAIClient(
    model_name: str,
    config: Optional[Dict[str, Any]] = None
)
```

**Config Keys:**
- `api_key`: OpenAI API key
- `organization`: Optional organization ID

**Example:**
```python
client = OpenAIClient("gpt-4", {"api_key": "sk-..."})
response = await client.query("Explain quantum computing")
```

---

### AnthropicClient

Client for Anthropic Claude models.

```python
from llm_council.models import AnthropicClient
```

#### Constructor

```python
AnthropicClient(
    model_name: str,
    config: Optional[Dict[str, Any]] = None
)
```

**Config Keys:**
- `api_key`: Anthropic API key

**Example:**
```python
client = AnthropicClient("claude-3-opus-20240229", {"api_key": "sk-ant-..."})
response = await client.query("Write a poem")
```

---

### GeminiClient

Client for Google Gemini models.

```python
from llm_council.models import GeminiClient
```

#### Constructor

```python
GeminiClient(
    model_name: str,
    config: Optional[Dict[str, Any]] = None
)
```

**Config Keys:**
- `api_key`: Google API key

**Example:**
```python
client = GeminiClient("gemini-pro", {"api_key": "..."})
response = await client.query("Explain photosynthesis")
```

---

## Data Classes

### ModelResponse

Represents a response from an LLM model.

```python
from llm_council.models import ModelResponse
```

#### Attributes

- `model_name: str`: Name of the model
- `content: str`: The response text
- `metadata: Dict[str, Any]`: Additional information
- `timestamp: datetime`: When generated
- `error: Optional[str]`: Error message if failed

#### Properties

- `is_error: bool`: True if response contains an error
- `success: bool`: True if response was successful

---

### AggregationResult

Result of aggregating multiple model responses.

```python
from llm_council.aggregation import AggregationResult
```

#### Attributes

- `aggregated_content: str`: Final synthesized response
- `method: str`: Aggregation method used
- `individual_responses: List[ModelResponse]`: Original responses
- `metadata: Dict[str, Any]`: Aggregation metadata
- `timestamp: datetime`: When aggregated

#### Properties

- `successful_responses: List[ModelResponse]`: Only successful responses
- `failed_responses: List[ModelResponse]`: Only failed responses
- `success_rate: float`: Success rate (0.0 to 1.0)

---

## Aggregation Strategies

### AggregationStrategy (Base Class)

Abstract base class for aggregation strategies.

```python
from llm_council.aggregation import AggregationStrategy
```

#### Abstract Methods

##### aggregate()

```python
async def aggregate(responses: List[ModelResponse]) -> AggregationResult
```

Aggregate multiple model responses.

##### name (property)

```python
@property
def name(self) -> str
```

Name of the aggregation strategy.

---

### MajorityVoteStrategy

Groups similar responses and selects the most common.

```python
from llm_council.aggregation import MajorityVoteStrategy
```

#### Constructor

```python
MajorityVoteStrategy(config: Dict[str, Any] = None)
```

**Config Keys:**
- `similarity_threshold: float`: Threshold for grouping (0.0-1.0, default 0.8)

**Example:**
```python
strategy = MajorityVoteStrategy({"similarity_threshold": 0.75})
```

---

### WeightedScoreStrategy

Assigns weights to models and selects highest-scored response.

```python
from llm_council.aggregation import WeightedScoreStrategy
```

#### Constructor

```python
WeightedScoreStrategy(config: Dict[str, Any] = None)
```

**Config Keys:**
- `model_weights: Dict[str, float]`: Weights for each model
- `default_weight: float`: Weight for unlisted models (default 1.0)

**Example:**
```python
strategy = WeightedScoreStrategy({
    "model_weights": {
        "gpt-4": 2.0,
        "claude-3-opus": 1.8,
    },
    "default_weight": 1.0,
})
```

---

### SummarizationStrategy

Synthesizes all responses using an LLM or template.

```python
from llm_council.aggregation import SummarizationStrategy
```

#### Constructor

```python
SummarizationStrategy(
    config: Dict[str, Any] = None,
    summarizer_client: Optional[ModelClient] = None
)
```

**Config Keys:**
- `summarization_prompt: str`: Template for summarization prompt

**Example:**
```python
from llm_council.models import OpenAIClient

summarizer = OpenAIClient("gpt-3.5-turbo")
strategy = SummarizationStrategy({}, summarizer)
```

---

## Configuration

### ConfigLoader

Loads and validates configuration from YAML files.

```python
from llm_council.config import ConfigLoader
```

#### Class Methods

##### load_from_file()

```python
@classmethod
def load_from_file(cls, config_path: str) -> Dict[str, Any]
```

Load configuration from YAML file.

##### create_model_clients()

```python
@classmethod
def create_model_clients(
    cls,
    models_config: List[Dict[str, Any]]
) -> List[ModelClient]
```

Create model client instances from configuration.

##### create_aggregation_strategy()

```python
@classmethod
def create_aggregation_strategy(
    cls,
    strategy_config: Dict[str, Any],
    summarizer_client: Optional[ModelClient] = None
) -> AggregationStrategy
```

Create aggregation strategy from configuration.

##### load_full_config()

```python
@classmethod
def load_full_config(
    cls,
    config_path: str
) -> tuple[List[ModelClient], AggregationStrategy, Dict[str, Any]]
```

Load complete configuration and create all objects.

**Returns:** `(model_clients, aggregation_strategy, council_config)`

**Example:**
```python
models, strategy, config = ConfigLoader.load_full_config("config.yaml")
council = Council(models, strategy, config)
```

---

## Utilities

### format_result_as_json()

```python
from llm_council.utils import format_result_as_json

json_str = format_result_as_json(result)
```

Convert AggregationResult to JSON string.

### save_result_to_file()

```python
from llm_council.utils import save_result_to_file

save_result_to_file(result, "output.json")
```

Save result to JSON file.

### format_result_as_markdown()

```python
from llm_council.utils import format_result_as_markdown

markdown = format_result_as_markdown(result)
```

Convert result to Markdown format.

### print_result_summary()

```python
from llm_council.utils import print_result_summary

print_result_summary(result)
```

Print concise summary to console.

### validate_environment()

```python
from llm_council.utils import validate_environment

packages = validate_environment()
# Returns: {"aiohttp": True, "openai": False, ...}
```

Check which optional dependencies are available.

### print_environment_status()

```python
from llm_council.utils import print_environment_status

print_environment_status()
```

Print status of optional dependencies.

### setup_logging()

```python
from llm_council.config import setup_logging

setup_logging("INFO")  # or "DEBUG", "WARNING", etc.
```

Configure logging for the application.

---

## Exceptions

### ConfigurationError

```python
from llm_council.config import ConfigurationError
```

Raised when there's a configuration error.

**Example:**
```python
try:
    config = ConfigLoader.load_from_file("invalid.yaml")
except ConfigurationError as e:
    print(f"Configuration error: {e}")
```

---

## Type Hints

The library uses comprehensive type hints. Example:

```python
from typing import List, Dict, Any, Optional
from llm_council import Council
from llm_council.models import ModelClient, ModelResponse
from llm_council.aggregation import AggregationStrategy, AggregationResult

async def my_function(
    council: Council,
    prompt: str
) -> AggregationResult:
    result: AggregationResult = await council.deliberate(prompt)
    return result
```

---

## Common Patterns

### Complete Workflow

```python
import asyncio
from llm_council.config import ConfigLoader, setup_logging
from llm_council import Council

async def main():
    # Setup
    setup_logging("INFO")
    models, strategy, config = ConfigLoader.load_full_config("config.yaml")
    council = Council(models, strategy, config)

    # Query
    result = await council.deliberate("Your question here")

    # Use result
    print(result.aggregated_content)

    # Get statistics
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
    print(f"Unexpected error: {e}")
```

### Dynamic Model Management

```python
# Start with some models
council = Council(initial_models, strategy)

# Add a model
new_model = OpenAIClient("gpt-4")
council.add_model(new_model)

# Remove a model
council.remove_model("llama2")

# Query with updated council
result = await council.deliberate("Question")
```
