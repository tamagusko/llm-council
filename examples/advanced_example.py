"""Advanced example using configuration files and multiple strategies.

This example demonstrates:
1. Loading configuration from YAML
2. Comparing different aggregation strategies
3. Working with mixed local and API models
4. Saving results to files
"""

import asyncio
import logging
from pathlib import Path
from llm_council.config import ConfigLoader, setup_logging
from llm_council import Council
from llm_council.aggregation import (
    MajorityVoteStrategy,
    WeightedScoreStrategy,
    SummarizationStrategy
)
from llm_council.utils import (
    print_result_summary,
    save_result_to_file,
    format_result_as_markdown
)

logger = logging.getLogger(__name__)


async def compare_strategies(models, question):
    """Compare different aggregation strategies."""
    print("\n" + "=" * 80)
    print("COMPARING AGGREGATION STRATEGIES")
    print("=" * 80 + "\n")

    strategies = {
        "Majority Vote": MajorityVoteStrategy({"similarity_threshold": 0.8}),
        "Weighted Score": WeightedScoreStrategy({
            "model_weights": {
                "gpt-4": 2.0,
                "claude-3-opus": 1.8,
                "llama2": 1.0,
            },
            "default_weight": 1.0,
        }),
        "Summarization": SummarizationStrategy({}),
    }

    results = {}

    for strategy_name, strategy in strategies.items():
        print(f"\n{strategy_name}:")
        print("-" * 80)

        council = Council(models, strategy)
        result = await council.deliberate(question)

        results[strategy_name] = result

        print(f"Success Rate: {result.success_rate:.1%}")
        print(f"Aggregated Answer (first 200 chars):")
        print(f"{result.aggregated_content[:200]}...")

    return results


async def demonstrate_context_injection(council, question):
    """Demonstrate preparing results for context injection."""
    print("\n" + "=" * 80)
    print("CONTEXT INJECTION DEMONSTRATION")
    print("=" * 80 + "\n")

    result = await council.deliberate(question)

    # Default formatting
    print("1. Default Formatting:")
    print("-" * 40)
    context = council.get_context_for_injection(result)
    print(context)

    # Custom template
    print("\n2. Custom Template Formatting:")
    print("-" * 40)
    custom_template = """
EXPERT COUNCIL ANALYSIS
-----------------------
{num_models} AI models analyzed this question
Consensus method: {method}
Reliability: {success_rate:.0%}

RECOMMENDED ANSWER:
{aggregated_content}
"""
    custom_context = council.get_context_for_injection(result, custom_template)
    print(custom_context)


async def demonstrate_dynamic_council():
    """Demonstrate dynamic model management."""
    print("\n" + "=" * 80)
    print("DYNAMIC COUNCIL MANAGEMENT")
    print("=" * 80 + "\n")

    from llm_council.models import OllamaClient
    from llm_council.aggregation import MajorityVoteStrategy

    # Start with two models
    models = [
        OllamaClient("llama2"),
        OllamaClient("mistral"),
    ]

    strategy = MajorityVoteStrategy()
    council = Council(models, strategy)

    print(f"Initial council: {len(council.models)} models")

    question = "What is the capital of France?"

    print("\n1. Deliberating with initial council...")
    result1 = await council.deliberate(question)
    print(f"   Success rate: {result1.success_rate:.1%}")

    # Add a model
    print("\n2. Adding neural-chat model...")
    council.add_model(OllamaClient("neural-chat"))
    print(f"   Council now has: {len(council.models)} models")

    print("\n3. Deliberating with expanded council...")
    result2 = await council.deliberate(question)
    print(f"   Success rate: {result2.success_rate:.1%}")

    # Remove a model
    print("\n4. Removing mistral model...")
    removed = council.remove_model("mistral")
    print(f"   Model removed: {removed}")
    print(f"   Council now has: {len(council.models)} models")

    print("\n5. Deliberating with modified council...")
    result3 = await council.deliberate(question)
    print(f"   Success rate: {result3.success_rate:.1%}")

    # Show history
    print("\n6. Council history:")
    history = council.get_history()
    for idx, entry in enumerate(history, 1):
        print(f"   {idx}. {entry['prompt'][:50]}... "
              f"({entry['result'].success_rate:.1%} success)")


async def main():
    """Run advanced examples."""
    setup_logging("INFO")

    print("\n" + "=" * 80)
    print("LLM COUNCIL - ADVANCED EXAMPLES")
    print("=" * 80)

    # Check if config file exists
    config_path = Path(__file__).parent.parent / "config" / "example_config.yaml"

    if config_path.exists():
        print(f"\nLoading configuration from {config_path}...\n")

        try:
            models, strategy, config = ConfigLoader.load_full_config(str(config_path))
            council = Council(models, strategy, config)

            # Example 1: Basic deliberation
            question = """
            What are the key principles of good software architecture?
            Provide 3-5 main principles.
            """

            print("\nExample 1: Basic Deliberation")
            print("-" * 80)
            result = await council.deliberate(question)
            print_result_summary(result)

            # Save result
            output_path = Path(__file__).parent / "output" / "result.json"
            output_path.parent.mkdir(exist_ok=True)
            save_result_to_file(result, str(output_path))
            print(f"\nResult saved to: {output_path}")

            # Example 2: Compare strategies
            await compare_strategies(models, question)

            # Example 3: Context injection
            await demonstrate_context_injection(council, question)

        except Exception as e:
            logger.error(f"Error with config-based examples: {e}")
            print(f"\nSkipping config-based examples due to: {e}")

    # Example 4: Dynamic council (doesn't require config)
    print("\n\nExample 4: Dynamic Council Management")
    await demonstrate_dynamic_council()

    print("\n" + "=" * 80)
    print("All examples complete!")
    print("=" * 80 + "\n")


if __name__ == "__main__":
    asyncio.run(main())
