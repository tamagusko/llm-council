"""Configuration management for LLM Council."""

import logging
import os
from pathlib import Path
from typing import Dict, Any, Optional, List
import yaml

from .models import (
    ModelClient, OllamaClient, OpenAIClient, AnthropicClient, GeminiClient
)
from .aggregation import (
    AggregationStrategy, MajorityVoteStrategy,
    WeightedScoreStrategy, SummarizationStrategy
)

logger = logging.getLogger(__name__)


class ConfigurationError(Exception):
    """Raised when there's a configuration error."""
    pass


class ConfigLoader:
    """Loads and validates configuration from YAML files."""

    MODEL_TYPES = {
        "ollama": OllamaClient,
        "openai": OpenAIClient,
        "anthropic": AnthropicClient,
        "gemini": GeminiClient,
    }

    AGGREGATION_STRATEGIES = {
        "majority_vote": MajorityVoteStrategy,
        "weighted_score": WeightedScoreStrategy,
        "summarization": SummarizationStrategy,
    }

    @classmethod
    def load_from_file(cls, config_path: str) -> Dict[str, Any]:
        """Load configuration from a YAML file.

        Args:
            config_path: Path to the YAML configuration file

        Returns:
            Dictionary containing the configuration

        Raises:
            ConfigurationError: If file cannot be loaded or is invalid
        """
        config_file = Path(config_path)

        if not config_file.exists():
            raise ConfigurationError(f"Configuration file not found: {config_path}")

        try:
            with open(config_file, 'r') as f:
                config = yaml.safe_load(f)

            if config is None:
                raise ConfigurationError("Configuration file is empty")

            return config

        except yaml.YAMLError as e:
            raise ConfigurationError(f"Invalid YAML in configuration file: {str(e)}")
        except Exception as e:
            raise ConfigurationError(f"Error loading configuration: {str(e)}")

    @classmethod
    def create_model_clients(
        cls,
        models_config: List[Dict[str, Any]]
    ) -> List[ModelClient]:
        """Create model client instances from configuration.

        Args:
            models_config: List of model configuration dictionaries

        Returns:
            List of initialized ModelClient instances

        Raises:
            ConfigurationError: If model configuration is invalid
        """
        clients = []

        for model_conf in models_config:
            try:
                model_type = model_conf.get("type")
                model_name = model_conf.get("name")

                if not model_type or not model_name:
                    logger.warning(
                        f"Skipping invalid model config: {model_conf}. "
                        "Both 'type' and 'name' are required."
                    )
                    continue

                if model_type not in cls.MODEL_TYPES:
                    logger.warning(
                        f"Unknown model type: {model_type}. "
                        f"Available types: {list(cls.MODEL_TYPES.keys())}"
                    )
                    continue

                client_class = cls.MODEL_TYPES[model_type]
                client_config = model_conf.get("config", {})

                if model_type == "ollama":
                    base_url = model_conf.get("base_url", "http://localhost:11434")
                    client = client_class(model_name, client_config, base_url)
                else:
                    client = client_class(model_name, client_config)

                if client.validate_config():
                    clients.append(client)
                else:
                    logger.warning(
                        f"Model {model_name} ({model_type}) failed validation. "
                        "Check API keys and dependencies."
                    )

            except Exception as e:
                logger.error(f"Error creating model client: {str(e)}")
                continue

        if not clients:
            raise ConfigurationError(
                "No valid model clients could be created. "
                "Check your configuration and ensure required packages are installed."
            )

        return clients

    @classmethod
    def create_aggregation_strategy(
        cls,
        strategy_config: Dict[str, Any],
        summarizer_client: Optional[ModelClient] = None
    ) -> AggregationStrategy:
        """Create aggregation strategy from configuration.

        Args:
            strategy_config: Strategy configuration dictionary
            summarizer_client: Optional client for LLM-based summarization

        Returns:
            Initialized AggregationStrategy instance

        Raises:
            ConfigurationError: If strategy configuration is invalid
        """
        strategy_type = strategy_config.get("type", "majority_vote")
        strategy_params = strategy_config.get("config", {})

        if strategy_type not in cls.AGGREGATION_STRATEGIES:
            raise ConfigurationError(
                f"Unknown aggregation strategy: {strategy_type}. "
                f"Available strategies: {list(cls.AGGREGATION_STRATEGIES.keys())}"
            )

        strategy_class = cls.AGGREGATION_STRATEGIES[strategy_type]

        if strategy_type == "summarization" and summarizer_client:
            return strategy_class(strategy_params, summarizer_client)
        else:
            return strategy_class(strategy_params)

    @classmethod
    def load_full_config(
        cls,
        config_path: str
    ) -> tuple[List[ModelClient], AggregationStrategy, Dict[str, Any]]:
        """Load complete configuration and create all necessary objects.

        Args:
            config_path: Path to the YAML configuration file

        Returns:
            Tuple of (model_clients, aggregation_strategy, council_config)

        Raises:
            ConfigurationError: If configuration is invalid
        """
        config = cls.load_from_file(config_path)

        models_config = config.get("models", [])
        if not models_config:
            raise ConfigurationError("No models configured")

        model_clients = cls.create_model_clients(models_config)

        strategy_config = config.get("aggregation", {"type": "majority_vote"})

        summarizer_config = strategy_config.get("summarizer")
        summarizer_client = None
        if summarizer_config:
            summarizer_clients = cls.create_model_clients([summarizer_config])
            if summarizer_clients:
                summarizer_client = summarizer_clients[0]

        aggregation_strategy = cls.create_aggregation_strategy(
            strategy_config,
            summarizer_client
        )

        council_config = config.get("council", {})

        logger.info(
            f"Configuration loaded: {len(model_clients)} models, "
            f"{aggregation_strategy.name} strategy"
        )

        return model_clients, aggregation_strategy, council_config


def setup_logging(level: str = "INFO") -> None:
    """Setup logging configuration.

    Args:
        level: Logging level (DEBUG, INFO, WARNING, ERROR, CRITICAL)
    """
    logging.basicConfig(
        level=getattr(logging, level.upper()),
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )
