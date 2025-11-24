# Architecture

Clean, extensible architecture for multi-LLM orchestration.

**Author:** Tiago Tamagusko (tamagusko@gmail.com)

## Design Principles

1. Separation of Concerns: Single responsibility per component
2. Extensibility: Add models and strategies without modifying core
3. Type Safety: Comprehensive type hints
4. Error Resilience: Graceful handling of individual failures
5. Async First: Efficient parallel execution

## Component Layers

### 1. Model Client Layer

**Location:** `src/llm_council/models/`

**Purpose:** Abstract LLM provider differences

**Key Classes:**
- `ModelClient`: Abstract base class
- `ModelResponse`: Standardized response format
- Provider implementations: Ollama, OpenAI, Anthropic, Gemini

**Design Decisions:**
- All clients use async/await
- Responses include metadata (tokens, latency)
- Errors captured in responses (fail-safe)
- Configuration validated at initialization

### 2. Aggregation Layer

**Location:** `src/llm_council/aggregation/`

**Purpose:** Combine responses using different strategies

**Key Classes:**
- `AggregationStrategy`: Abstract base class
- `AggregationResult`: Standardized result format
- Strategies: MajorityVote, WeightedScore, Summarization

**Design Decisions:**
- Stateless and reusable strategies
- Failed responses filtered before aggregation
- Metadata includes aggregation process info
- Summarization can use another LLM

### 3. Orchestration Layer

**Location:** `src/llm_council/council.py`

**Key Class:** `Council`

**Responsibilities:**
- Manage model client collection
- Query all models in parallel
- Handle exceptions gracefully
- Apply aggregation strategy
- Maintain deliberation history
- Format results for context injection

**Design Decisions:**
- `asyncio.gather()` for parallel querying
- Individual query exceptions don't stop others
- History maintained for analysis
- Statistics tracked for observability

### 4. Configuration Layer

**Location:** `src/llm_council/config.py`

**Key Class:** `ConfigLoader`

**Responsibilities:**
- Parse YAML configuration
- Validate configuration structure
- Instantiate model clients from config
- Instantiate aggregation strategies from config
- Environment variable substitution

**Design Decisions:**
- YAML for human-readable config
- Early validation (fail-fast)
- Environment variable interpolation
- Factory pattern for object creation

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

### Add Model Provider

1. Inherit from `ModelClient`
2. Implement:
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

### Add Aggregation Strategy

1. Inherit from `AggregationStrategy`
2. Implement:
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

## Error Handling

### Model Client Errors
- Network failures: Return ModelResponse with error field
- Timeout: Return ModelResponse with timeout error
- Invalid API key: Caught during validation
- Rate limiting: Return ModelResponse with error

### Council Errors
- Individual model failures: Log and continue
- All models fail: Aggregation returns error message
- Configuration errors: Raise ConfigurationError early

### Aggregation Errors
- No valid responses: Return result with error metadata
- Summarization LLM fails: Fallback to template-based summary

## Performance

### Parallelization
- All model queries run concurrently
- No sequential bottlenecks
- Per-model timeouts prevent blocking

### Memory
- Responses processed as they arrive
- History can be cleared if needed
- Streaming responses (future)

### Latency
- Overall latency = slowest model + aggregation time
- Aggregation typically <100ms
- Per-model timeouts configurable

## Security

### API Keys
- Use environment variables
- No hardcoding in config
- `${ENV_VAR}` syntax in ConfigLoader

### Input Validation
- Prompts passed as-is to models
- Configuration validated on load
- Model responses not executed as code

### Dependencies
- Official SDKs for API clients
- Optional dependencies reduce surface
- Requirements pinned for reproducibility

## Testing Strategy

### Unit Tests
- Test each component independently
- Mock external API calls
- Fast execution for CI/CD

### Integration Tests
- Full Council workflow
- Configuration loading
- Error scenarios

### Example Tests
- End-to-end scenarios
- Document expected behavior

## Future Enhancements

1. **Plugin System**: Dynamic loading without code changes
2. **Middleware Pipeline**: Preprocessing/postprocessing hooks
3. **Caching Layer**: In-memory and persistent caching
4. **Response Streaming**: Progressive aggregation
5. **MCP Server**: Model Context Protocol interface
6. **Web UI**: Dashboard for viewing deliberations

## Comparison

### vs. LangChain
- More focused on multi-model deliberation
- Simpler (no complex chains)
- Fewer dependencies

### vs. Direct API Calls
- Unified interface across providers
- Built-in synthesis strategies
- Graceful error handling

### vs. Ensemble Models
- Multiple distinct models (not variations)
- Different model families
- More diversity in perspectives

---

Author: Tiago Tamagusko (tamagusko@gmail.com)
Repository: https://github.com/tamagusko/llm-council
