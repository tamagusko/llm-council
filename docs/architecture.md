# Architecture

## Overview

LLM Council is designed with a clean, extensible architecture that separates concerns and makes it easy to add new providers and strategies.

## Design Principles

1. **Separation of Concerns**: Each component has a single, well-defined responsibility
2. **Extensibility**: New models and strategies can be added without modifying core code
3. **Type Safety**: Comprehensive type hints throughout
4. **Error Resilience**: Graceful handling of failures in individual models
5. **Async First**: Efficient parallel execution using asyncio

## Component Layers

### 1. Model Client Layer

**Location**: `src/llm_council/models/`

**Purpose**: Abstract away differences between LLM providers

**Key Classes**:
- `ModelClient` (Abstract Base Class): Defines the interface all clients must implement
- `ModelResponse`: Standardized response format
- Provider-specific implementations (OllamaClient, OpenAIClient, etc.)

**Design Decisions**:
- All clients use async/await for non-blocking I/O
- Responses include metadata (tokens, latency) for observability
- Errors are captured in responses rather than raising exceptions (fail-safe)
- Configuration validation happens at initialization

### 2. Aggregation Layer

**Location**: `src/llm_council/aggregation/`

**Purpose**: Combine multiple responses using different strategies

**Key Classes**:
- `AggregationStrategy` (Abstract Base Class): Defines aggregation interface
- `AggregationResult`: Standardized result format with metadata
- Strategy implementations (MajorityVote, WeightedScore, Summarization)

**Design Decisions**:
- Strategies are stateless and reusable
- Failed responses are filtered before aggregation
- Metadata includes information about the aggregation process
- Summarization strategy can use another LLM for synthesis

### 3. Orchestration Layer

**Location**: `src/llm_council/council.py`

**Purpose**: Coordinate the entire deliberation process

**Key Class**: `Council`

**Responsibilities**:
- Manage collection of model clients
- Query all models in parallel
- Handle exceptions gracefully
- Apply aggregation strategy
- Maintain history of deliberations
- Format results for context injection

**Design Decisions**:
- Uses `asyncio.gather()` for parallel querying
- Exceptions in individual queries don't stop others
- History is maintained for analysis
- Statistics tracking for observability

### 4. Configuration Layer

**Location**: `src/llm_council/config.py`

**Purpose**: Load and validate configuration

**Key Class**: `ConfigLoader`

**Responsibilities**:
- Parse YAML configuration files
- Validate configuration structure
- Instantiate model clients from config
- Instantiate aggregation strategies from config
- Environment variable substitution

**Design Decisions**:
- YAML for human-readable configuration
- Validation happens early (fail-fast)
- Supports environment variable interpolation
- Factory pattern for creating clients and strategies

## Data Flow

```
1. User Query
   ↓
2. Council.deliberate(prompt)
   ↓
3. Parallel Queries → [Model1, Model2, Model3, ...]
   ↓
4. Collect ModelResponses
   ↓
5. AggregationStrategy.aggregate(responses)
   ↓
6. AggregationResult
   ↓
7. Optional: Format for context injection
   ↓
8. Return to user
```

## Extension Points

### Adding New Model Providers

1. Inherit from `ModelClient`
2. Implement required abstract methods:
   - `query(prompt, **kwargs) -> ModelResponse`
   - `validate_config() -> bool`
3. Register in `ConfigLoader.MODEL_TYPES`

Example:
```python
class CustomClient(ModelClient):
    async def query(self, prompt: str, **kwargs) -> ModelResponse:
        # Implementation
        pass

    def validate_config(self) -> bool:
        # Validation
        return True
```

### Adding New Aggregation Strategies

1. Inherit from `AggregationStrategy`
2. Implement required abstract methods:
   - `aggregate(responses) -> AggregationResult`
   - `name` property
3. Register in `ConfigLoader.AGGREGATION_STRATEGIES`

Example:
```python
class CustomStrategy(AggregationStrategy):
    @property
    def name(self) -> str:
        return "custom"

    async def aggregate(self, responses: List[ModelResponse]) -> AggregationResult:
        # Implementation
        pass
```

## Error Handling Strategy

### Model Client Errors
- Network failures: Return ModelResponse with error field
- Timeout: Return ModelResponse with timeout error
- Invalid API key: Caught during validation
- Rate limiting: Return ModelResponse with error

### Council Errors
- Individual model failures: Log and continue with other models
- All models fail: Aggregation returns error message
- Configuration errors: Raise ConfigurationError early

### Aggregation Errors
- No valid responses: Return result with error metadata
- Summarization LLM fails: Fallback to template-based summary

## Performance Considerations

### Parallelization
- All model queries run concurrently using asyncio
- No sequential bottlenecks in the main path
- Timeout per model prevents slow models from blocking

### Memory Management
- Responses are processed as they arrive
- History can be cleared if memory is a concern
- Streaming responses (future enhancement)

### Latency
- Overall latency = slowest model + aggregation time
- Aggregation is typically fast (<100ms)
- Can set per-model timeouts

## Security Considerations

### API Keys
- Should be set via environment variables
- Not hardcoded in configuration files
- ConfigLoader supports ${ENV_VAR} syntax

### Input Validation
- Prompts are passed as-is to models (no sanitization needed)
- Configuration is validated on load
- Model responses are not executed as code

### Dependencies
- All external API clients use official SDKs
- Optional dependencies reduce attack surface
- Requirements are pinned for reproducibility

## Testing Strategy

### Unit Tests
- Test each model client independently
- Test each aggregation strategy independently
- Mock external API calls

### Integration Tests
- Test full Council workflow
- Test configuration loading
- Test error scenarios

### Example Tests
- Realistic end-to-end scenarios
- Document expected behavior

## Future Architecture Enhancements

### 1. Plugin System
Allow dynamic loading of model clients and strategies without code changes.

### 2. Middleware Pipeline
Support preprocessing/postprocessing hooks:
- Prompt templating
- Response filtering
- Cost tracking
- Logging

### 3. Caching Layer
Cache responses for identical prompts:
- In-memory cache
- Persistent cache (Redis/DB)
- TTL configuration

### 4. Response Streaming
Support streaming responses from models:
- Stream individual responses
- Progressive aggregation

### 5. MCP Server
Expose as Model Context Protocol server:
- Standard interface for AI applications
- Tool registration
- Context management

### 6. Web UI
Dashboard for:
- Viewing deliberations
- Comparing responses
- Analyzing statistics
- Managing configuration

## Comparison to Alternatives

### vs. LangChain
- More focused: specifically for multi-model deliberation
- Simpler: no complex chains or agents
- Lighter: fewer dependencies

### vs. Direct API Calls
- Abstraction: unified interface across providers
- Aggregation: built-in synthesis strategies
- Error handling: graceful degradation

### vs. Ensemble Models
- Multiple distinct models, not variations of one
- Different model families (GPT, Claude, Llama)
- More diversity in perspectives

## Conclusion

The architecture prioritizes:
1. **Simplicity**: Easy to understand and extend
2. **Reliability**: Graceful error handling
3. **Performance**: Parallel execution
4. **Flexibility**: Multiple strategies and providers

This makes LLM Council suitable for both research and production use cases.
