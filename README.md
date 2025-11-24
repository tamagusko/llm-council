# LLM Council

A production-ready system for querying multiple Large Language Models (LLMs), orchestrating their deliberation on complex problems, and aggregating their responses into a synthesized consensus. Perfect for improving decision quality on hard reasoning tasks.

## Overview

LLM Council enables you to:
- Query multiple LLMs simultaneously (local via Ollama or APIs like GPT/Claude/Gemini)
- Aggregate responses using various strategies (majority vote, weighted scoring, LLM-based summarization)
- Inject the council's consensus back into a main model's context
- Track deliberation history and performance statistics
- Easily extend with new models and aggregation strategies

## Features

- **Multi-Provider Support**: Works with Ollama (local), OpenAI, Anthropic, and Google Gemini
- **Flexible Aggregation**: Multiple strategies for combining responses
- **Async/Parallel**: Efficient parallel querying of all models
- **Production Ready**: Comprehensive error handling, logging, and type hints
- **Extensible Architecture**: Easy to add new models and strategies
- **Configuration-Based**: All settings managed via YAML config files
- **Context Injection**: Format results for feeding back into main model context

## Quick Start

### Installation

```bash
# Clone the repository
git clone https://github.com/yourusername/llm-council.git
cd llm-council

# Install dependencies
pip install -r requirements.txt

# For specific providers, install optional dependencies:
pip install aiohttp  # For Ollama
pip install openai  # For OpenAI GPT models
pip install anthropic  # For Anthropic Claude
pip install google-generativeai  # For Google Gemini
```

### Basic Usage

1. **Create a configuration file** (see `config/example_config.yaml`):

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

2. **Run the example**:

```bash
python examples/basic_example.py
```

3. **Use in your code**:

```python
import asyncio
from llm_council.config import ConfigLoader, setup_logging
from llm_council import Council

async def main():
    setup_logging("INFO")

    # Load configuration
    models, strategy, config = ConfigLoader.load_full_config("config/config.yaml")

    # Create council
    council = Council(models, strategy, config)

    # Deliberate on a question
    result = await council.deliberate(
        "What are the key factors to consider when designing a distributed system?"
    )

    # Use the result
    print(result.aggregated_content)

    # Get formatted context for injection
    context = council.get_context_for_injection(result)
    print(context)

asyncio.run(main())
```

## Project Structure

```
llm-council/
├── src/
│   └── llm_council/
│       ├── __init__.py
│       ├── council.py              # Main Council orchestrator
│       ├── config.py                # Configuration management
│       ├── utils.py                 # Utility functions
│       ├── models/
│       │   ├── __init__.py
│       │   ├── base.py              # Base model client interface
│       │   ├── ollama_client.py     # Ollama client
│       │   ├── openai_client.py     # OpenAI client
│       │   ├── anthropic_client.py  # Anthropic client
│       │   └── gemini_client.py     # Google Gemini client
│       └── aggregation/
│           ├── __init__.py
│           ├── base.py              # Base aggregation strategy
│           ├── majority_vote.py     # Majority vote strategy
│           ├── weighted_score.py    # Weighted scoring strategy
│           └── summarization.py     # LLM-based summarization
├── tests/
│   ├── __init__.py
│   ├── test_council.py
│   └── test_example.py
├── examples/
│   ├── basic_example.py
│   ├── advanced_example.py
│   └── cli.py
├── config/
│   ├── example_config.yaml
│   └── local_only_config.yaml
├── docs/
│   ├── architecture.md
│   ├── configuration.md
│   ├── extending.md
│   └── api_reference.md
├── requirements.txt
├── setup.py
├── .gitignore
└── README.md
```

## Configuration

The system is configured via YAML files. Key sections:

### Models Configuration

```yaml
models:
  - type: ollama
    name: llama2
    base_url: http://localhost:11434
    config:
      temperature: 0.7
```

### Aggregation Configuration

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

See [docs/configuration.md](docs/configuration.md) for complete details.

## Aggregation Strategies

### 1. Majority Vote
Groups similar responses and selects the most common answer.

```python
from llm_council.aggregation import MajorityVoteStrategy

strategy = MajorityVoteStrategy({"similarity_threshold": 0.8})
```

### 2. Weighted Score
Assigns weights to models and selects the highest-scored response.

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

### 3. Summarization
Uses an LLM to synthesize all responses into a coherent answer.

```python
from llm_council.aggregation import SummarizationStrategy
from llm_council.models import OpenAIClient

summarizer = OpenAIClient("gpt-3.5-turbo")
strategy = SummarizationStrategy({}, summarizer)
```

## Examples

### CLI Usage

```bash
# Basic query
python examples/cli.py --config config/config.yaml --prompt "Explain quantum computing"

# Save output
python examples/cli.py --config config/config.yaml --prompt "..." --output result.json

# Show statistics
python examples/cli.py --config config/config.yaml --stats
```

### Context Injection

```python
# Get council's deliberation
result = await council.deliberate("Complex question here")

# Format for main model context
context = council.get_context_for_injection(result)

# Use with your main model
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

## Extending the System

### Adding a New Model Provider

1. Create a new client class inheriting from `ModelClient`
2. Implement `query()` and `validate_config()` methods
3. Register in `ConfigLoader.MODEL_TYPES`

See [docs/extending.md](docs/extending.md) for details.

### Adding a New Aggregation Strategy

1. Create a class inheriting from `AggregationStrategy`
2. Implement `aggregate()` method and `name` property
3. Register in `ConfigLoader.AGGREGATION_STRATEGIES`

## API Keys

Set environment variables for external APIs:

```bash
export OPENAI_API_KEY="sk-..."
export ANTHROPIC_API_KEY="sk-ant-..."
export GOOGLE_API_KEY="..."
```

Or specify in configuration files (not recommended for production).

## Future Extensions

- **MCP Server Integration**: Expose council as a Model Context Protocol server
- **Advanced Logging**: Structured logging with correlation IDs
- **Visualization**: Web UI for viewing deliberations and comparing responses
- **Caching**: Cache responses for identical prompts
- **Streaming**: Support for streaming responses
- **Fine-tuned Weights**: Automatic weight adjustment based on performance
- **Response Validation**: Validate responses against ground truth when available
- **Cost Tracking**: Monitor API costs across providers

## Architecture

The system follows a clean, layered architecture:

1. **Model Layer**: Abstract clients for different LLM providers
2. **Aggregation Layer**: Strategies for combining responses
3. **Orchestration Layer**: Council manages the entire flow
4. **Configuration Layer**: YAML-based configuration management

See [docs/architecture.md](docs/architecture.md) for detailed design decisions.

## Contributing

Contributions are welcome! Please:
1. Fork the repository
2. Create a feature branch
3. Add tests for new functionality
4. Ensure code follows type hints and docstring conventions
5. Submit a pull request

## License

MIT License - see LICENSE file for details.

## Troubleshooting

### Ollama Connection Issues
Ensure Ollama is running: `ollama serve`

### Missing Dependencies
Run: `python -c "from llm_council.utils import print_environment_status; print_environment_status()"`

### API Key Issues
Verify environment variables are set correctly.

## Acknowledgments

Built with inspiration from ensemble methods in machine learning and the concept of "wisdom of crowds" applied to AI systems.

---

For detailed documentation, see the [docs/](docs/) directory.
