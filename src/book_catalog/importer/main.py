"""CSV → validation → JSON. Запуск: python -m book_catalog.importer.main [--config FILE]"""

import argparse
import logging
from pathlib import Path

from book_catalog.importer.config import configure_default_logging, load_config
from book_catalog.importer.exceptions import ApplicationError
from book_catalog.importer.exporters import get_exporter
from book_catalog.importer.logging_config import configure_logging
from book_catalog.importer.services import ImportStatistics, import_books
from book_catalog.importer.utils import logged_operation

logger = logging.getLogger("book_catalog.importer")


def run(config_path: Path) -> int:
    config = load_config(config_path)
    configure_logging(config.logging.level, config.logging.path)
    mode = "tolerant" if config.processing.skip_invalid else "strict"
    logger.info(
        "Config %s loaded: %s -> %s, mode=%s, years=%s..%s",
        config_path,
        config.input_path,
        config.output_path,
        mode,
        config.processing.min_year,
        config.processing.max_year,
    )

    statistics = ImportStatistics()
    try:
        with logged_operation("Book import/export"):
            books = import_books(
                config.input_path,
                min_year=config.processing.min_year,
                max_year=config.processing.max_year,
                skip_invalid=config.processing.skip_invalid,
                statistics=statistics,
            )
            exporter = get_exporter(config.output_path)
            statistics.exported = exporter.export(books, config.output_path)
    finally:
        # статистика логується і при успіху, і при перериванні в strict mode
        logger.info(
            "Total=%s, valid=%s, invalid=%s, exported=%s",
            statistics.total,
            statistics.valid,
            statistics.invalid,
            statistics.exported,
        )
    return 0


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="Імпорт каталогу книг CSV → JSON")
    parser.add_argument("--config", type=Path, default=Path("config.yaml"))
    args = parser.parse_args(argv)
    configure_default_logging()
    try:
        run(args.config)
    except ApplicationError as error:
        cause = f" (cause: {type(error.__cause__).__name__}: {error.__cause__})" if error.__cause__ else ""
        logger.error("Application error: %s%s", error, cause)
        raise SystemExit(1) from error


if __name__ == "__main__":
    main()
