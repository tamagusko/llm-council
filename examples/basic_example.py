"""Basic example of using LLM Council.

This example demonstrates:
1. Creating model clients programmatically
2. Setting up an aggregation strategy
3. Creating and using a council
4. Interpreting results
"""

import asyncio
import logging
from llm_council.models import OllamaClient
from llm_council.aggregation import MajorityVoteStrategy
from llm_council import Council
from llm_council.utils import print_result_summary

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


async def main():
    """Run basic council example."""
    print("\n" + "=" * 80)
    print("LLM COUNCIL - BASIC EXAMPLE")
    print("=" * 80 + "\n")

    # Create model clients
    print("Setting up council with 3 Ollama models...\n")
    models = [
        OllamaClient("llama2"),
        OllamaClient("mistral"),
        OllamaClient("neural-chat"),
    ]

    # Create aggregation strategy
    strategy = MajorityVoteStrategy({"similarity_threshold": 0.8})

    # Create council
    council = Council(models, strategy)

    # Example question - a reasoning problem
    question = """
    A farmer needs to cross a river with a fox, a chicken, and a bag of grain.
    The boat can only hold the farmer and one item at a time.
    If left alone, the fox will eat the chicken, and the chicken will eat the grain.
    How can the farmer get everything across safely?
    """

    print(f"Question: {question.strip()}\n")
    print("Querying council members...\n")

    # Deliberate
    result = await council.deliberate(question)

    # Print results
    print_result_summary(result)

    # Show individual responses
    print("\nINDIVIDUAL RESPONSES:")
    print("-" * 80)
    for idx, response in enumerate(result.individual_responses, 1):
        print(f"\n{idx}. {response.model_name}:")
        if response.success:
            print(f"   {response.content[:200]}...")
        else:
            print(f"   ERROR: {response.error}")

    # Show metadata
    print("\n\nAGGREGATION METADATA:")
    print("-" * 80)
    for key, value in result.metadata.items():
        print(f"{key}: {value}")

    # Get formatted context for injection
    print("\n\nFORMATTED FOR CONTEXT INJECTION:")
    print("-" * 80)
    context = council.get_context_for_injection(result)
    print(context)

    # Show statistics
    print("\n\nCOUNCIL STATISTICS:")
    print("-" * 80)
    stats = council.get_statistics()
    for key, value in stats.items():
        print(f"{key}: {value}")

    print("\n" + "=" * 80)
    print("Example complete!")
    print("=" * 80 + "\n")


if __name__ == "__main__":
    asyncio.run(main())
