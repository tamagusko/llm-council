"""Unit tests for Council class."""

import pytest
from datetime import datetime
from unittest.mock import Mock, AsyncMock

from llm_council import Council
from llm_council.models import ModelClient, ModelResponse
from llm_council.aggregation import MajorityVoteStrategy


class MockModelClient(ModelClient):
    """Mock model client for testing."""

    def __init__(self, model_name: str, response_content: str = "Mock response", should_fail: bool = False):
        super().__init__(model_name, {})
        self.response_content = response_content
        self.should_fail = should_fail

    async def query(self, prompt: str, **kwargs) -> ModelResponse:
        """Return mock response."""
        if self.should_fail:
            return ModelResponse(
                model_name=self.model_name,
                content="",
                metadata={},
                timestamp=datetime.now(),
                error="Mock error"
            )

        return ModelResponse(
            model_name=self.model_name,
            content=self.response_content,
            metadata={"mock": True},
            timestamp=datetime.now(),
        )

    def validate_config(self) -> bool:
        """Mock validation."""
        return True


@pytest.mark.asyncio
async def test_council_basic_deliberation():
    """Test basic council deliberation."""
    models = [
        MockModelClient("model1", "Answer A"),
        MockModelClient("model2", "Answer A"),
        MockModelClient("model3", "Answer B"),
    ]

    strategy = MajorityVoteStrategy()
    council = Council(models, strategy)

    result = await council.deliberate("Test question")

    assert result is not None
    assert result.aggregated_content in ["Answer A", "Answer B"]
    assert len(result.individual_responses) == 3
    assert result.success_rate == 1.0


@pytest.mark.asyncio
async def test_council_with_failures():
    """Test council with some model failures."""
    models = [
        MockModelClient("model1", "Good answer"),
        MockModelClient("model2", "", should_fail=True),
        MockModelClient("model3", "Good answer"),
    ]

    strategy = MajorityVoteStrategy()
    council = Council(models, strategy)

    result = await council.deliberate("Test question")

    assert result is not None
    assert len(result.successful_responses) == 2
    assert len(result.failed_responses) == 1
    assert result.success_rate == pytest.approx(2/3)


@pytest.mark.asyncio
async def test_council_all_failures():
    """Test council when all models fail."""
    models = [
        MockModelClient("model1", "", should_fail=True),
        MockModelClient("model2", "", should_fail=True),
    ]

    strategy = MajorityVoteStrategy()
    council = Council(models, strategy)

    result = await council.deliberate("Test question")

    assert result is not None
    assert result.success_rate == 0.0
    assert "No valid responses" in result.aggregated_content


def test_council_add_model():
    """Test adding a model to council."""
    models = [MockModelClient("model1")]
    strategy = MajorityVoteStrategy()
    council = Council(models, strategy)

    assert len(council.models) == 1

    council.add_model(MockModelClient("model2"))
    assert len(council.models) == 2


def test_council_remove_model():
    """Test removing a model from council."""
    models = [
        MockModelClient("model1"),
        MockModelClient("model2"),
    ]
    strategy = MajorityVoteStrategy()
    council = Council(models, strategy)

    assert len(council.models) == 2

    removed = council.remove_model("model1")
    assert removed is True
    assert len(council.models) == 1

    removed = council.remove_model("nonexistent")
    assert removed is False
    assert len(council.models) == 1


@pytest.mark.asyncio
async def test_council_history():
    """Test council history tracking."""
    models = [MockModelClient("model1", "Answer")]
    strategy = MajorityVoteStrategy()
    council = Council(models, strategy)

    assert len(council.get_history()) == 0

    await council.deliberate("Question 1")
    assert len(council.get_history()) == 1

    await council.deliberate("Question 2")
    assert len(council.get_history()) == 2

    council.clear_history()
    assert len(council.get_history()) == 0


@pytest.mark.asyncio
async def test_council_statistics():
    """Test council statistics."""
    models = [
        MockModelClient("model1", "Answer"),
        MockModelClient("model2", "Answer"),
    ]
    strategy = MajorityVoteStrategy()
    council = Council(models, strategy)

    stats = council.get_statistics()
    assert stats["total_deliberations"] == 0

    await council.deliberate("Question 1")

    stats = council.get_statistics()
    assert stats["total_deliberations"] == 1
    assert stats["total_models"] == 2
    assert stats["aggregation_method"] == "majority_vote"
    assert "average_success_rate" in stats


def test_council_context_injection():
    """Test context injection formatting."""
    models = [MockModelClient("model1")]
    strategy = MajorityVoteStrategy()
    council = Council(models, strategy)

    from llm_council.aggregation.base import AggregationResult

    result = AggregationResult(
        aggregated_content="Test answer",
        method="test_method",
        individual_responses=[],
        metadata={},
        timestamp=datetime.now(),
    )

    context = council.get_context_for_injection(result)
    assert "Test answer" in context
    assert "0 AI models" in context or "models" in context.lower()


def test_council_custom_context_template():
    """Test custom context template."""
    models = [MockModelClient("model1")]
    strategy = MajorityVoteStrategy()
    council = Council(models, strategy, {
        "context_template": "Custom: {aggregated_content}"
    })

    from llm_council.aggregation.base import AggregationResult

    result = AggregationResult(
        aggregated_content="Test answer",
        method="test",
        individual_responses=[],
        metadata={},
        timestamp=datetime.now(),
    )

    context = council.get_context_for_injection(result)
    assert context == "Custom: Test answer"
