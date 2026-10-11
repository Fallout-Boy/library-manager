"""Завантаження та validation YAML configuration."""

import logging
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml

from library_manager.domain.value_objects import MAX_YEAR, MIN_YEAR
from library_manager.importer.exceptions import ConfigurationError

LOG_LEVELS = ("DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL")


@dataclass(frozen=True, slots=True)
class ProcessingConfig:
    min_year: int
    max_year: int
    skip_invalid: bool


@dataclass(frozen=True, slots=True)
class LoggingConfig:
    level: str
    path: Path


@dataclass(frozen=True, slots=True)
class AppConfig:
    input_path: Path
    output_path: Path
    processing: ProcessingConfig
    logging: LoggingConfig


def load_config(path: Path) -> AppConfig:
    try:
        with path.open("r", encoding="utf-8") as file:
            raw: Any = yaml.safe_load(file)
    except FileNotFoundError as error:
        raise ConfigurationError(f"Configuration file not found: {path}") from error
    except yaml.YAMLError as error:
        raise ConfigurationError(f"Invalid YAML configuration: {path}") from error

    try:
        processing = raw["processing"]
        config = AppConfig(
            input_path=Path(raw["input"]["path"]),
            output_path=Path(raw["output"]["path"]),
            processing=ProcessingConfig(
                min_year=int(processing["min_year"]),
                max_year=int(processing["max_year"]),
                skip_invalid=bool(processing["skip_invalid"]),
            ),
            logging=LoggingConfig(
                level=str(raw["logging"]["level"]).upper(),
                path=Path(raw["logging"]["path"]),
            ),
        )
    except KeyError as error:
        raise ConfigurationError(f"Missing configuration key: {error}") from error
    except (TypeError, ValueError) as error:
        raise ConfigurationError("Configuration structure is invalid") from error

    validate_config(config)
    return config


def validate_config(config: AppConfig) -> None:
    """Fail-fast: некоректна configuration зупиняє застосунок до обробки даних."""
    p = config.processing
    if not MIN_YEAR <= p.min_year <= p.max_year <= MAX_YEAR:
        raise ConfigurationError(
            f"Year range must satisfy {MIN_YEAR} <= min_year <= max_year <= {MAX_YEAR}, "
            f"got {p.min_year}..{p.max_year}"
        )
    if config.logging.level not in LOG_LEVELS:
        raise ConfigurationError(f"Unknown logging level: {config.logging.level}")
    if not config.input_path.is_file():
        raise ConfigurationError(f"Input file not found: {config.input_path}")
    if config.output_path.suffix not in (".json", ".jsonl"):
        raise ConfigurationError("Output file must have .json or .jsonl extension")


def configure_default_logging() -> None:
    """Console logging до завантаження configuration."""
    logging.basicConfig(level=logging.INFO, format="%(levelname)s | %(message)s")
