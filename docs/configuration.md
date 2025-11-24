# Configuration Guide

## Overview

LLM Council uses YAML configuration files to define models, aggregation strategies, and other settings. This keeps code clean and makes it easy to experiment with different configurations.

## Configuration File Structure

```yaml
# Models to include in the council
models:
  - type: provider_type
    name: model_name
    base_url: url  # For Ollama only
    config:
      # Provider-specific options

# Aggregation strategy
aggregation:
  type: strategy_type
  config:
    # Strategy-specific options
  summarizer:  # Optional, for summarization strategy
    type: provider_type
    name: model_name

# Council settings
council:
  context_template: "..."  # Optional custom template
```

## Model Configuration

### Ollama (Local Models)

```yaml
models:
  - type: ollama
    name: llama2
    base_url: http://localhost:11434  # Default
    config:
      temperature: 0.7
      top_p: 0.9
      timeout: 120  # seconds
```

**Available Models** (depends on what you've pulled):
- llama2
- mistral
- codellama
- neural-chat
- etc.

**Setup**:
```bash
# Install Ollama
curl https://ollama.ai/install.sh | sh

# Pull a model
ollama pull llama2

# Start server
ollama serve
```

### OpenAI (GPT Models)

```yaml
models:
  - type: openai
    name: gpt-4
    config:
      api_key: ${OPENAI_API_KEY}  # Or set directly
      temperature: 0.7
      max_tokens: 1000
      top_p: 1.0
```

**Available Models**:
- gpt-4
- gpt-4-turbo-preview
- gpt-3.5-turbo
- etc.

**Setup**:
```bash
export OPENAI_API_KEY="sk-..."
pip install openai
```

### Anthropic (Claude Models)

```yaml
models:
  - type: anthropic
    name: claude-3-opus-20240229
    config:
      api_key: ${ANTHROPIC_API_KEY}
      temperature: 0.7
      max_tokens: 1000
```

**Available Models**:
- claude-3-opus-20240229
- claude-3-sonnet-20240229
- claude-3-haiku-20240307
- etc.

**Setup**:
```bash
export ANTHROPIC_API_KEY="sk-ant-..."
pip install anthropic
```

### Google Gemini

```yaml
models:
  - type: gemini
    name: gemini-pro
    config:
      api_key: ${GOOGLE_API_KEY}
      temperature: 0.7
      max_tokens: 1000
      top_p: 0.95
```

**Available Models**:
- gemini-pro
- gemini-pro-vision
- etc.

**Setup**:
```bash
export GOOGLE_API_KEY="..."
pip install google-generativeai
```

## Aggregation Configuration

### Majority Vote

Selects the most common response using similarity matching.

```yaml
aggregation:
  type: majority_vote
  config:
    similarity_threshold: 0.8  # 0.0 to 1.0, default 0.8
```

**When to Use**:
- Multiple models likely to agree
- Looking for consensus on factual questions
- Want to filter out outlier responses

**Parameters**:
- `similarity_threshold`: How similar responses must be to be grouped together (0-1)

### Weighted Score

Assigns weights to models and selects the highest-scored response.

```yaml
aggregation:
  type: weighted_score
  config:
    model_weights:
      gpt-4: 2.0
      claude-3-opus: 1.8
      llama2: 1.0
      mistral: 1.0
    default_weight: 1.0  # For models not listed
```

**When to Use**:
- Some models are more reliable than others
- Want to prioritize larger/better models
- Have performance data to inform weights

**Parameters**:
- `model_weights`: Dictionary mapping model names to weights
- `default_weight`: Weight for models not in the mapping

### Summarization

Uses an LLM to synthesize all responses into a coherent answer.

```yaml
aggregation:
  type: summarization
  config:
    summarization_prompt: |
      Synthesize the following responses from multiple AI models into a single,
      coherent answer. Identify common themes, highlight unique insights, and
      resolve any contradictions:

      {responses}

  summarizer:  # Optional: use LLM for summarization
    type: openai
    name: gpt-3.5-turbo
    config:
      api_key: ${OPENAI_API_KEY}
```

**When to Use**:
- Want to combine insights from all models
- Responses are complementary rather than redundant
- Need a comprehensive synthesis

**Parameters**:
- `summarization_prompt`: Template for the summarization prompt
- `summarizer`: Optional ModelClient config for LLM-based summarization

**Note**: If no summarizer is provided, uses a simple template-based summary.

## Council Configuration

```yaml
council:
  context_template: |
    Council Deliberation:
    {aggregated_content}

    This synthesis represents the collective wisdom of {num_models}
    AI models, with a {success_rate:.1%} success rate.
```

**Parameters**:
- `context_template`: Template for formatting results for context injection

**Template Variables**:
- `{aggregated_content}`: The final aggregated response
- `{num_models}`: Number of models in the council
- `{success_rate}`: Success rate (0.0 to 1.0)
- `{method}`: Name of aggregation method used

## Environment Variables

### Using Environment Variables in Config

```yaml
models:
  - type: openai
    name: gpt-4
    config:
      api_key: ${OPENAI_API_KEY}
```

The `${VAR_NAME}` syntax is replaced with the environment variable value.

### Required Environment Variables

Depending on which models you use:

```bash
# OpenAI
export OPENAI_API_KEY="sk-..."

# Anthropic
export ANTHROPIC_API_KEY="sk-ant-..."

# Google Gemini
export GOOGLE_API_KEY="..."
```

## Example Configurations

### Local Only (Ollama)

```yaml
models:
  - type: ollama
    name: llama2
  - type: ollama
    name: mistral
  - type: ollama
    name: neural-chat

aggregation:
  type: majority_vote
  config:
    similarity_threshold: 0.75
```

### Mixed Local + API

```yaml
models:
  - type: ollama
    name: llama2
  - type: openai
    name: gpt-3.5-turbo
    config:
      api_key: ${OPENAI_API_KEY}
  - type: anthropic
    name: claude-3-haiku-20240307
    config:
      api_key: ${ANTHROPIC_API_KEY}

aggregation:
  type: weighted_score
  config:
    model_weights:
      gpt-3.5-turbo: 1.5
      claude-3-haiku-20240307: 1.5
      llama2: 1.0
```

### Premium API Models with Summarization

```yaml
models:
  - type: openai
    name: gpt-4
    config:
      api_key: ${OPENAI_API_KEY}
  - type: anthropic
    name: claude-3-opus-20240229
    config:
      api_key: ${ANTHROPIC_API_KEY}
  - type: gemini
    name: gemini-pro
    config:
      api_key: ${GOOGLE_API_KEY}

aggregation:
  type: summarization
  summarizer:
    type: openai
    name: gpt-3.5-turbo
    config:
      api_key: ${OPENAI_API_KEY}
```

## Loading Configuration

### From Python Code

```python
from llm_council.config import ConfigLoader

# Load configuration
models, strategy, council_config = ConfigLoader.load_full_config(
    "config/my_config.yaml"
)

# Use with Council
from llm_council import Council
council = Council(models, strategy, council_config)
```

### From CLI

```bash
python examples/cli.py --config config/my_config.yaml --prompt "Your question"
```

## Validation

Configuration is validated when loaded. Common errors:

### Missing Required Fields
```
ConfigurationError: Both 'type' and 'name' are required for model config
```

**Fix**: Ensure all models have `type` and `name` fields.

### Invalid Model Type
```
ConfigurationError: Unknown model type: invalid_type
```

**Fix**: Use valid types: `ollama`, `openai`, `anthropic`, `gemini`

### Missing API Key
```
Warning: OpenAI client not initialized. Check API key and installation.
```

**Fix**: Set environment variable or add to config (not recommended)

### No Valid Models
```
ConfigurationError: No valid model clients could be created
```

**Fix**: Ensure at least one model is properly configured and dependencies are installed

## Best Practices

1. **Use Environment Variables for API Keys**: Don't commit secrets to git
2. **Start Local**: Test with Ollama before using paid APIs
3. **Validate Configuration**: Use the CLI to test configs before production
4. **Document Custom Configs**: Add comments explaining your choices
5. **Version Control Configs**: Track configuration changes
6. **Separate Configs by Environment**: dev, staging, production

## Configuration Debugging

Check what's available in your environment:

```python
from llm_council.utils import print_environment_status
print_environment_status()
```

Test a configuration:

```bash
python -c "from llm_council.config import ConfigLoader; \
ConfigLoader.load_full_config('config/config.yaml'); \
print('Configuration valid!')"
```

## Advanced: Programmatic Configuration

You can also create configurations programmatically:

```python
from llm_council.models import OllamaClient, OpenAIClient
from llm_council.aggregation import MajorityVoteStrategy
from llm_council import Council

# Create model clients
models = [
    OllamaClient("llama2"),
    OllamaClient("mistral"),
    OpenAIClient("gpt-3.5-turbo", {"api_key": "sk-..."}),
]

# Create aggregation strategy
strategy = MajorityVoteStrategy({"similarity_threshold": 0.8})

# Create council
council = Council(models, strategy)
```

This is useful for:
- Dynamic model selection
- Testing
- Integration with other systems
