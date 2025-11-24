# Configuration Guide

YAML configuration for models, aggregation strategies, and settings.

**Author:** Tiago Tamagusko (tamagusko@gmail.com)

## File Structure

```yaml
models:
  - type: provider_type
    name: model_name
    base_url: url  # Ollama only
    config:
      # Provider-specific options

aggregation:
  type: strategy_type
  config:
    # Strategy-specific options
  summarizer:  # Optional, for summarization
    type: provider_type
    name: model_name

council:
  context_template: "..."  # Optional
```

## Model Configuration

### Ollama (Local)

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

**Setup:**
```bash
curl https://ollama.ai/install.sh | sh
ollama pull llama2
ollama serve
```

### OpenAI

```yaml
models:
  - type: openai
    name: gpt-4
    config:
      api_key: ${OPENAI_API_KEY}
      temperature: 0.7
      max_tokens: 1000
```

**Models:** gpt-4, gpt-4-turbo-preview, gpt-3.5-turbo

**Setup:**
```bash
export OPENAI_API_KEY="sk-..."
pip install openai
```

### Anthropic

```yaml
models:
  - type: anthropic
    name: claude-3-opus-20240229
    config:
      api_key: ${ANTHROPIC_API_KEY}
      temperature: 0.7
      max_tokens: 1000
```

**Models:** claude-3-opus-20240229, claude-3-sonnet-20240229, claude-3-haiku-20240307

**Setup:**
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
```

**Models:** gemini-pro, gemini-pro-vision

**Setup:**
```bash
export GOOGLE_API_KEY="..."
pip install google-generativeai
```

## Aggregation Configuration

### Majority Vote

Groups similar responses, selects most common.

```yaml
aggregation:
  type: majority_vote
  config:
    similarity_threshold: 0.8  # 0.0-1.0, default 0.8
```

**Use when:**
- Models likely to agree
- Seeking consensus on factual questions
- Filtering outliers

### Weighted Score

Assigns model weights, selects highest-scored response.

```yaml
aggregation:
  type: weighted_score
  config:
    model_weights:
      gpt-4: 2.0
      claude-3-opus: 1.8
      llama2: 1.0
    default_weight: 1.0
```

**Use when:**
- Some models more reliable
- Prioritizing larger/better models
- Have performance data

### Summarization

LLM synthesizes all responses.

```yaml
aggregation:
  type: summarization
  config:
    summarization_prompt: |
      Synthesize the following responses into a single answer:
      {responses}

  summarizer:  # Optional
    type: openai
    name: gpt-3.5-turbo
    config:
      api_key: ${OPENAI_API_KEY}
```

**Use when:**
- Combining insights from all models
- Responses are complementary
- Need comprehensive synthesis

## Council Configuration

```yaml
council:
  context_template: |
    Council Deliberation:
    {aggregated_content}

    Consensus from {num_models} AI models ({success_rate:.1%} success rate).
```

**Variables:**
- `{aggregated_content}`: Final response
- `{num_models}`: Number of models
- `{success_rate}`: Success rate (0.0-1.0)
- `{method}`: Aggregation method

## Environment Variables

### In Config

```yaml
models:
  - type: openai
    name: gpt-4
    config:
      api_key: ${OPENAI_API_KEY}
```

Use `${VAR_NAME}` syntax for environment variable substitution.

### Required Variables

```bash
export OPENAI_API_KEY="sk-..."
export ANTHROPIC_API_KEY="sk-ant-..."
export GOOGLE_API_KEY="..."
```

## Example Configurations

### Local Only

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

### Premium with Summarization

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

### From Python

```python
from llm_council.config import ConfigLoader
from llm_council import Council

models, strategy, config = ConfigLoader.load_full_config("config/my_config.yaml")
council = Council(models, strategy, config)
```

### From CLI

```bash
python examples/cli.py --config config/my_config.yaml --prompt "Question"
```

## Validation

Common errors:

### Missing Required Fields
```
ConfigurationError: Both 'type' and 'name' are required
```
**Fix:** Ensure all models have `type` and `name`.

### Invalid Model Type
```
ConfigurationError: Unknown model type: invalid_type
```
**Fix:** Use: `ollama`, `openai`, `anthropic`, `gemini`

### Missing API Key
```
Warning: OpenAI client not initialized. Check API key.
```
**Fix:** Set environment variable.

### No Valid Models
```
ConfigurationError: No valid model clients could be created
```
**Fix:** Ensure at least one model properly configured.

## Best Practices

1. Use environment variables for API keys
2. Start with local models (Ollama) for testing
3. Validate configs before production
4. Document custom configs
5. Version control configs
6. Separate configs by environment (dev, staging, prod)

## Debug Configuration

Check environment:
```python
from llm_council.utils import print_environment_status
print_environment_status()
```

Test config:
```bash
python -c "from llm_council.config import ConfigLoader; \
ConfigLoader.load_full_config('config/config.yaml'); \
print('Valid')"
```

## Programmatic Configuration

```python
from llm_council.models import OllamaClient, OpenAIClient
from llm_council.aggregation import MajorityVoteStrategy
from llm_council import Council

models = [
    OllamaClient("llama2"),
    OllamaClient("mistral"),
    OpenAIClient("gpt-3.5-turbo", {"api_key": "sk-..."}),
]

strategy = MajorityVoteStrategy({"similarity_threshold": 0.8})
council = Council(models, strategy)
```

Use for:
- Dynamic model selection
- Testing
- Integration with other systems

---

Author: Tiago Tamagusko (tamagusko@gmail.com)
Repository: https://github.com/tamagusko/llm-council
