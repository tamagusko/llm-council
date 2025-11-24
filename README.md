# LLM Council

Query multiple LLMs, aggregate responses, and synthesize consensus answers.

## Features

- Multi-provider support: Ollama (local), OpenAI, Anthropic, Google Gemini
- Multiple aggregation strategies: majority vote, weighted scoring, LLM-based summarization
- Async parallel querying
- Extensible architecture
- YAML configuration
- Context injection for main models

## Quick Start

### Installation

```bash
git clone https://github.com/tamagusko/llm-council.git
cd llm-council
pip install -r requirements.txt

# Optional provider dependencies:
pip install aiohttp  # Ollama
pip install openai  # OpenAI
pip install anthropic  # Anthropic
pip install google-generativeai  # Gemini
```

### Basic Usage

1. Create configuration file (see `config/example_config.yaml`):

```yaml
models:
  - type: ollama
    name: llama2
    base_url: http://localhost:11434

  - type: ollama
    name: mistral
    base_url: http://localhost:11434

  - type: openai
    name: gpt-3.5-turbo
    config:
      api_key: ${OPENAI_API_KEY}

aggregation:
  type: majority_vote
  config:
    similarity_threshold: 0.8
```

2. Run example:

```bash
python examples/basic_example.py
```

3. Use in code:

```python
import asyncio
from llm_council.config import ConfigLoader, setup_logging
from llm_council import Council

async def main():
    setup_logging("INFO")
    models, strategy, config = ConfigLoader.load_full_config("config/config.yaml")
    council = Council(models, strategy, config)

    result = await council.deliberate(
        "What are the key factors to consider when designing a distributed system?"
    )

    print(result.aggregated_content)
    context = council.get_context_for_injection(result)
    print(context)

asyncio.run(main())
```

## Project Structure

```
llm-council/
├── src/llm_council/
│   ├── council.py              # Main orchestrator
│   ├── config.py               # Configuration management
│   ├── utils.py                # Utilities
│   ├── models/                 # Model clients
│   │   ├── base.py
│   │   ├── ollama_client.py
│   │   ├── openai_client.py
│   │   ├── anthropic_client.py
│   │   └── gemini_client.py
│   └── aggregation/            # Aggregation strategies
│       ├── base.py
│       ├── majority_vote.py
│       ├── weighted_score.py
│       └── summarization.py
├── tests/
├── examples/
├── config/
└── docs/
```

## Configuration

### Models

```yaml
models:
  - type: ollama
    name: llama2
    base_url: http://localhost:11434
    config:
      temperature: 0.7
```

### Aggregation

```yaml
aggregation:
  type: majority_vote  # or weighted_score, summarization
  config:
    similarity_threshold: 0.8

  # Optional: LLM-based summarization
  summarizer:
    type: openai
    name: gpt-3.5-turbo
```

See [docs/configuration.md](docs/configuration.md) for details.

## Aggregation Strategies

### Majority Vote
Groups similar responses, selects most common answer.

```python
from llm_council.aggregation import MajorityVoteStrategy
strategy = MajorityVoteStrategy({"similarity_threshold": 0.8})
```

### Weighted Score
Assigns model weights, selects highest-scored response.

```python
from llm_council.aggregation import WeightedScoreStrategy
strategy = WeightedScoreStrategy({
    "model_weights": {
        "gpt-4": 2.0,
        "claude-3-opus": 1.8,
        "llama2": 1.0,
    }
})
```

### Summarization
Uses LLM to synthesize all responses.

```python
from llm_council.aggregation import SummarizationStrategy
from llm_council.models import OpenAIClient

summarizer = OpenAIClient("gpt-3.5-turbo")
strategy = SummarizationStrategy({}, summarizer)
```

## CLI Usage

```bash
# Basic query
python examples/cli.py --config config/config.yaml --prompt "Explain quantum computing"

# Save output
python examples/cli.py --config config/config.yaml --prompt "..." --output result.json

# Show statistics
python examples/cli.py --config config/config.yaml --stats
```

## Context Injection

```python
result = await council.deliberate("Complex question here")
context = council.get_context_for_injection(result)

main_model_prompt = f"""
You are a helpful assistant. You have access to a council of AI models
that has deliberated on relevant topics.

{context}

User question: How should I approach this problem?
"""
```

## Testing

```bash
# Run all tests
python -m pytest tests/

# Run specific test
python -m pytest tests/test_council.py -v

# Run example test
python tests/test_example.py
```

## Extending

### Add Model Provider

1. Create class inheriting from `ModelClient`
2. Implement `query()` and `validate_config()`
3. Register in `ConfigLoader.MODEL_TYPES`

### Add Aggregation Strategy

1. Create class inheriting from `AggregationStrategy`
2. Implement `aggregate()` and `name` property
3. Register in `ConfigLoader.AGGREGATION_STRATEGIES`

See [docs/extending.md](docs/extending.md) for details.

## API Keys

```bash
export OPENAI_API_KEY="sk-..."
export ANTHROPIC_API_KEY="sk-ant-..."
export GOOGLE_API_KEY="..."
```

## Architecture

Layered architecture:
1. Model Layer: Abstract clients for LLM providers
2. Aggregation Layer: Response combination strategies
3. Orchestration Layer: Council manages workflow
4. Configuration Layer: YAML-based config

See [docs/architecture.md](docs/architecture.md) for details.

## Documentation

- [Quick Start Guide](QUICKSTART.md)
- [Project Overview](PROJECT_OVERVIEW.md)
- [Architecture](docs/architecture.md)
- [Configuration](docs/configuration.md)
- [Extending](docs/extending.md)
- [API Reference](docs/api_reference.md)

## Contributing

1. Fork repository
2. Create feature branch
3. Add tests
4. Follow type hints and docstring conventions
5. Submit pull request

## License

MIT License - see LICENSE file.

## Troubleshooting

### Ollama Connection
Ensure Ollama is running: `ollama serve`

### Missing Dependencies
Run: `python -c "from llm_council.utils import print_environment_status; print_environment_status()"`

### API Keys
Verify environment variables are set.