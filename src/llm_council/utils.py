"""Utility functions for LLM Council."""

import json
from typing import Dict, Any
from datetime import datetime
from pathlib import Path

from .aggregation.base import AggregationResult


def format_result_as_json(result: AggregationResult) -> str:
    """Format an AggregationResult as JSON.

    Args:
        result: The aggregation result to format

    Returns:
        JSON string representation
    """
    data = {
        "aggregated_content": result.aggregated_content,
        "method": result.method,
        "timestamp": result.timestamp.isoformat(),
        "success_rate": result.success_rate,
        "metadata": result.metadata,
        "individual_responses": [
            {
                "model_name": r.model_name,
                "content": r.content,
                "error": r.error,
                "success": r.success,
                "timestamp": r.timestamp.isoformat(),
                "metadata": r.metadata,
            }
            for r in result.individual_responses
        ],
    }
    return json.dumps(data, indent=2)


def save_result_to_file(result: AggregationResult, output_path: str) -> None:
    """Save an AggregationResult to a JSON file.

    Args:
        result: The aggregation result to save
        output_path: Path where to save the file
    """
    output_file = Path(output_path)
    output_file.parent.mkdir(parents=True, exist_ok=True)

    with open(output_file, 'w') as f:
        f.write(format_result_as_json(result))


def format_result_as_markdown(result: AggregationResult) -> str:
    """Format an AggregationResult as Markdown.

    Args:
        result: The aggregation result to format

    Returns:
        Markdown string representation
    """
    lines = [
        f"# Council Deliberation Result",
        f"",
        f"**Method:** {result.method}",
        f"**Timestamp:** {result.timestamp.strftime('%Y-%m-%d %H:%M:%S')}",
        f"**Success Rate:** {result.success_rate:.1%}",
        f"",
        f"## Aggregated Answer",
        f"",
        result.aggregated_content,
        f"",
        f"## Individual Responses",
        f"",
    ]

    for idx, response in enumerate(result.individual_responses, 1):
        status = "✓ Success" if response.success else f"✗ Error: {response.error}"
        lines.extend([
            f"### {idx}. {response.model_name} - {status}",
            f"",
        ])

        if response.success:
            lines.extend([
                response.content,
                f"",
            ])

        if response.metadata:
            lines.append(f"**Metadata:** {json.dumps(response.metadata, indent=2)}")
            lines.append("")

    if result.metadata:
        lines.extend([
            f"## Aggregation Metadata",
            f"",
            f"```json",
            json.dumps(result.metadata, indent=2),
            f"```",
        ])

    return "\n".join(lines)


def print_result_summary(result: AggregationResult) -> None:
    """Print a concise summary of the result to console.

    Args:
        result: The aggregation result to summarize
    """
    print("\n" + "=" * 80)
    print(f"COUNCIL DELIBERATION - {result.method.upper()}")
    print("=" * 80)
    print(f"\nSuccess Rate: {result.success_rate:.1%}")
    print(f"Models: {len(result.successful_responses)}/{len(result.individual_responses)} responded")
    print("\n" + "-" * 80)
    print("AGGREGATED ANSWER:")
    print("-" * 80)
    print(result.aggregated_content)
    print("\n" + "=" * 80 + "\n")


def validate_environment() -> Dict[str, bool]:
    """Check which optional dependencies are available.

    Returns:
        Dictionary mapping package names to availability status
    """
    packages = {
        "aiohttp": False,
        "openai": False,
        "anthropic": False,
        "google-generativeai": False,
        "yaml": False,
    }

    try:
        import aiohttp
        packages["aiohttp"] = True
    except ImportError:
        pass

    try:
        from openai import AsyncOpenAI
        packages["openai"] = True
    except ImportError:
        pass

    try:
        from anthropic import AsyncAnthropic
        packages["anthropic"] = True
    except ImportError:
        pass

    try:
        import google.generativeai
        packages["google-generativeai"] = True
    except ImportError:
        pass

    try:
        import yaml
        packages["yaml"] = True
    except ImportError:
        pass

    return packages


def print_environment_status() -> None:
    """Print the status of optional dependencies."""
    packages = validate_environment()

    print("\nEnvironment Status:")
    print("-" * 40)
    for package, available in packages.items():
        status = "✓ Installed" if available else "✗ Not installed"
        print(f"{package:25} {status}")
    print("-" * 40)

    missing = [pkg for pkg, avail in packages.items() if not avail]
    if missing:
        print(f"\nTo install missing packages:")
        print(f"pip install {' '.join(missing)}")
    print()
