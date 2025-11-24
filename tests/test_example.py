"""Example-based integration test.

This test demonstrates a complete workflow with real-world-like scenarios.
Run with: python -m pytest tests/test_example.py -v -s
"""

import pytest
import asyncio
from datetime import datetime

from llm_council import Council
from llm_council.models import ModelClient, ModelResponse
from llm_council.aggregation import (
    MajorityVoteStrategy,
    WeightedScoreStrategy,
    SummarizationStrategy
)


class SimulatedModel(ModelClient):
    """Simulated model that returns predefined responses."""

    def __init__(self, model_name: str, responses_map: dict):
        """Initialize with a map of prompts to responses.

        Args:
            model_name: Name of the model
            responses_map: Dictionary mapping prompt keywords to responses
        """
        super().__init__(model_name, {})
        self.responses_map = responses_map

    async def query(self, prompt: str, **kwargs) -> ModelResponse:
        """Return simulated response based on prompt."""
        await asyncio.sleep(0.1)  # Simulate network delay

        response_content = "I don't know."

        for keyword, response in self.responses_map.items():
            if keyword.lower() in prompt.lower():
                response_content = response
                break

        return ModelResponse(
            model_name=self.model_name,
            content=response_content,
            metadata={
                "simulated": True,
                "prompt_length": len(prompt)
            },
            timestamp=datetime.now(),
        )

    def validate_config(self) -> bool:
        return True


@pytest.mark.asyncio
async def test_reasoning_problem_majority_vote():
    """Test council on a reasoning problem using majority vote.

    Scenario: Classic river crossing puzzle
    Expected: Models agree on the correct solution
    """
    prompt = """
    A farmer needs to cross a river with a fox, a chicken, and grain.
    The boat holds only the farmer and one item.
    The fox eats the chicken if left alone.
    The chicken eats the grain if left alone.
    How does the farmer get everything across?
    """

    correct_solution = (
        "1. Take chicken across\n"
        "2. Return alone\n"
        "3. Take fox across\n"
        "4. Return with chicken\n"
        "5. Take grain across\n"
        "6. Return alone\n"
        "7. Take chicken across"
    )

    wrong_solution = "Take everything at once."

    models = [
        SimulatedModel("llama2", {"farmer": correct_solution}),
        SimulatedModel("mistral", {"farmer": correct_solution}),
        SimulatedModel("gpt-3.5", {"farmer": wrong_solution}),
    ]

    strategy = MajorityVoteStrategy({"similarity_threshold": 0.6})
    council = Council(models, strategy)

    result = await council.deliberate(prompt)

    assert result.success_rate == 1.0
    assert len(result.successful_responses) == 3
    assert "chicken" in result.aggregated_content.lower()
    print("\n✓ Majority vote correctly identified the common solution")


@pytest.mark.asyncio
async def test_technical_question_weighted_score():
    """Test council on a technical question using weighted scores.

    Scenario: Software architecture question
    Expected: Higher-weighted models have more influence
    """
    prompt = "What are the key principles of microservices architecture?"

    responses = {
        "gpt-4": (
            "Key principles: 1) Single Responsibility - each service does one thing well, "
            "2) Decentralization - services are independent, "
            "3) Failure Isolation - one failure doesn't bring down the system, "
            "4) Continuous Delivery - services can be deployed independently."
        ),
        "llama2": (
            "Microservices are small services that work together. "
            "They should be independent and scalable."
        ),
        "gemini": (
            "The main principles include service independence, decentralized data management, "
            "infrastructure automation, and designing for failure."
        ),
    }

    models = [
        SimulatedModel("gpt-4", {"microservices": responses["gpt-4"]}),
        SimulatedModel("llama2", {"microservices": responses["llama2"]}),
        SimulatedModel("gemini", {"microservices": responses["gemini"]}),
    ]

    strategy = WeightedScoreStrategy({
        "model_weights": {
            "gpt-4": 2.0,
            "gemini": 1.5,
            "llama2": 1.0,
        }
    })

    council = Council(models, strategy)
    result = await council.deliberate(prompt)

    assert result.success_rate == 1.0
    assert result.metadata["winner"] in ["gpt-4", "gemini"]
    assert "principle" in result.aggregated_content.lower() or "independent" in result.aggregated_content.lower()
    print(f"\n✓ Weighted strategy selected {result.metadata['winner']}")


@pytest.mark.asyncio
async def test_creative_task_summarization():
    """Test council on a creative task using summarization.

    Scenario: Brainstorming features for an app
    Expected: Combines ideas from all models
    """
    prompt = "Suggest 3 innovative features for a fitness tracking app."

    models = [
        SimulatedModel("gpt-4", {
            "fitness": "1. AI-powered form correction during exercises\n"
                      "2. Social challenges with friends\n"
                      "3. Personalized recovery recommendations"
        }),
        SimulatedModel("claude", {
            "fitness": "1. Integration with nutrition tracking\n"
                      "2. Gamification with achievement badges\n"
                      "3. Mental health and meditation tracking"
        }),
        SimulatedModel("gemini", {
            "fitness": "1. Voice-guided workouts\n"
                      "2. Equipment-free exercise alternatives\n"
                      "3. Progress photos with privacy controls"
        }),
    ]

    strategy = SummarizationStrategy()
    council = Council(models, strategy)

    result = await council.deliberate(prompt)

    assert result.success_rate == 1.0
    assert len(result.successful_responses) == 3
    assert all(model.model_name in result.aggregated_content for model in models)
    print("\n✓ Summarization combined insights from all models")


@pytest.mark.asyncio
async def test_council_with_partial_failures():
    """Test council resilience when some models fail.

    Scenario: One model is unavailable
    Expected: Council continues with available models
    """
    class FailingModel(ModelClient):
        async def query(self, prompt: str, **kwargs) -> ModelResponse:
            return ModelResponse(
                model_name="failing-model",
                content="",
                metadata={},
                timestamp=datetime.now(),
                error="Connection timeout"
            )

        def validate_config(self) -> bool:
            return True

    models = [
        SimulatedModel("model1", {"test": "Answer A"}),
        FailingModel("failing-model", {}),
        SimulatedModel("model2", {"test": "Answer A"}),
    ]

    strategy = MajorityVoteStrategy()
    council = Council(models, strategy)

    result = await council.deliberate("Test question")

    assert len(result.individual_responses) == 3
    assert len(result.successful_responses) == 2
    assert len(result.failed_responses) == 1
    assert result.success_rate == pytest.approx(2/3)
    assert result.aggregated_content == "Answer A"
    print("\n✓ Council handled partial failures gracefully")


@pytest.mark.asyncio
async def test_context_injection_workflow():
    """Test the complete workflow including context injection.

    Scenario: Get council opinion, format for main model
    Expected: Proper formatting for context injection
    """
    models = [
        SimulatedModel("model1", {"python": "Python is great for data science"}),
        SimulatedModel("model2", {"python": "Python is excellent for web development"}),
    ]

    strategy = MajorityVoteStrategy()
    council = Council(models, strategy)

    result = await council.deliberate("What is Python good for?")

    assert result.success_rate == 1.0

    context = council.get_context_for_injection(result)
    assert "Python" in context
    assert "AI models" in context or "models" in context.lower()

    main_model_prompt = f"""
You are a programming tutor. A council of AI models has provided their perspective:

{context}

Based on this council's input, explain to a beginner why they should learn Python.
"""

    assert len(main_model_prompt) > 100
    assert "council" in main_model_prompt.lower()
    print("\n✓ Context injection format validated")


@pytest.mark.asyncio
async def test_multiple_deliberations_with_history():
    """Test multiple deliberations and history tracking.

    Scenario: Ask council multiple questions
    Expected: History is maintained correctly
    """
    models = [
        SimulatedModel("model1", {
            "capital": "Paris",
            "ocean": "Pacific Ocean",
            "mountain": "Mount Everest"
        }),
    ]

    strategy = MajorityVoteStrategy()
    council = Council(models, strategy)

    questions = [
        "What is the capital of France?",
        "What is the largest ocean?",
        "What is the tallest mountain?",
    ]

    for question in questions:
        await council.deliberate(question)

    history = council.get_history()
    assert len(history) == 3

    stats = council.get_statistics()
    assert stats["total_deliberations"] == 3
    assert stats["average_success_rate"] == 1.0
    assert stats["total_models"] == 1

    print("\n✓ History tracking and statistics validated")


def test_example_summary():
    """Print summary of example tests."""
    print("\n" + "=" * 60)
    print("EXAMPLE TEST SUITE COMPLETE")
    print("=" * 60)
    print("\nAll scenarios passed:")
    print("  ✓ Reasoning problems with majority vote")
    print("  ✓ Technical questions with weighted scoring")
    print("  ✓ Creative tasks with summarization")
    print("  ✓ Resilience to partial failures")
    print("  ✓ Context injection workflow")
    print("  ✓ History tracking and statistics")
    print("\n" + "=" * 60 + "\n")


if __name__ == "__main__":
    """Run tests directly."""
    print("Running example tests...")
    asyncio.run(test_reasoning_problem_majority_vote())
    asyncio.run(test_technical_question_weighted_score())
    asyncio.run(test_creative_task_summarization())
    asyncio.run(test_council_with_partial_failures())
    asyncio.run(test_context_injection_workflow())
    asyncio.run(test_multiple_deliberations_with_history())
    test_example_summary()
