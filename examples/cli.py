#!/usr/bin/env python3
"""Command-line interface for LLM Council.

Usage:
    python cli.py --config config.yaml --prompt "Your question"
    python cli.py --config config.yaml --prompt "Your question" --output result.json
    python cli.py --config config.yaml --interactive
"""

import argparse
import asyncio
import sys
from pathlib import Path

from llm_council.config import ConfigLoader, setup_logging, ConfigurationError
from llm_council import Council
from llm_council.utils import (
    print_result_summary,
    save_result_to_file,
    format_result_as_markdown,
    print_environment_status
)


async def run_single_query(council: Council, prompt: str, output_path: str = None):
    """Run a single query and display results."""
    print(f"\nQuery: {prompt}\n")
    print("Deliberating with council...\n")

    result = await council.deliberate(prompt)

    print_result_summary(result)

    if output_path:
        save_result_to_file(result, output_path)
        print(f"\nResult saved to: {output_path}")

    return result


async def interactive_mode(council: Council):
    """Run in interactive mode."""
    print("\n" + "=" * 80)
    print("LLM COUNCIL - INTERACTIVE MODE")
    print("=" * 80)
    print("\nType your questions below. Commands:")
    print("  /stats    - Show council statistics")
    print("  /history  - Show deliberation history")
    print("  /clear    - Clear history")
    print("  /quit     - Exit interactive mode")
    print("\n" + "=" * 80 + "\n")

    while True:
        try:
            prompt = input("\nYour question: ").strip()

            if not prompt:
                continue

            if prompt == "/quit":
                print("\nExiting interactive mode. Goodbye!")
                break

            elif prompt == "/stats":
                stats = council.get_statistics()
                print("\nCouncil Statistics:")
                print("-" * 40)
                for key, value in stats.items():
                    print(f"{key}: {value}")
                continue

            elif prompt == "/history":
                history = council.get_history()
                print(f"\nDeliberation History ({len(history)} entries):")
                print("-" * 40)
                for idx, entry in enumerate(history, 1):
                    print(f"{idx}. {entry['prompt'][:60]}...")
                    print(f"   Success rate: {entry['result'].success_rate:.1%}")
                    print(f"   Time: {entry['deliberation_time']:.2f}s")
                continue

            elif prompt == "/clear":
                council.clear_history()
                print("\nHistory cleared.")
                continue

            print("\nDeliberating...\n")
            result = await council.deliberate(prompt)
            print_result_summary(result)

        except KeyboardInterrupt:
            print("\n\nInterrupted. Exiting...")
            break
        except EOFError:
            print("\nExiting...")
            break
        except Exception as e:
            print(f"\nError: {e}")


def main():
    """Main CLI entry point."""
    parser = argparse.ArgumentParser(
        description="LLM Council - Query multiple LLMs and aggregate responses",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Single query
  %(prog)s --config config.yaml --prompt "What is machine learning?"

  # Save output
  %(prog)s --config config.yaml --prompt "Explain AI" --output result.json

  # Interactive mode
  %(prog)s --config config.yaml --interactive

  # Check environment
  %(prog)s --check-env
        """
    )

    parser.add_argument(
        "--config",
        type=str,
        help="Path to YAML configuration file"
    )

    parser.add_argument(
        "--prompt",
        type=str,
        help="Question to ask the council"
    )

    parser.add_argument(
        "--output",
        type=str,
        help="Path to save output (JSON format)"
    )

    parser.add_argument(
        "--interactive",
        action="store_true",
        help="Run in interactive mode"
    )

    parser.add_argument(
        "--format",
        choices=["summary", "json", "markdown"],
        default="summary",
        help="Output format (default: summary)"
    )

    parser.add_argument(
        "--log-level",
        choices=["DEBUG", "INFO", "WARNING", "ERROR"],
        default="INFO",
        help="Logging level (default: INFO)"
    )

    parser.add_argument(
        "--check-env",
        action="store_true",
        help="Check environment and installed packages"
    )

    args = parser.parse_args()

    # Check environment
    if args.check_env:
        print_environment_status()
        return 0

    # Validate arguments
    if not args.config:
        parser.error("--config is required (unless using --check-env)")

    if not args.interactive and not args.prompt:
        parser.error("Either --prompt or --interactive is required")

    # Setup logging
    setup_logging(args.log_level)

    # Load configuration
    try:
        print(f"Loading configuration from {args.config}...")
        models, strategy, council_config = ConfigLoader.load_full_config(args.config)
        print(f"✓ Loaded {len(models)} models with {strategy.name} strategy\n")

    except ConfigurationError as e:
        print(f"Configuration error: {e}", file=sys.stderr)
        return 1
    except Exception as e:
        print(f"Error loading configuration: {e}", file=sys.stderr)
        return 1

    # Create council
    council = Council(models, strategy, council_config)

    # Run based on mode
    try:
        if args.interactive:
            asyncio.run(interactive_mode(council))
        else:
            result = asyncio.run(run_single_query(council, args.prompt, args.output))

            # Additional output formats
            if args.format == "json":
                from llm_council.utils import format_result_as_json
                print("\n" + format_result_as_json(result))
            elif args.format == "markdown":
                print("\n" + format_result_as_markdown(result))

    except KeyboardInterrupt:
        print("\n\nInterrupted by user.")
        return 130
    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        return 1

    return 0


if __name__ == "__main__":
    sys.exit(main())
