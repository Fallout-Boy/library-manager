"""Точка входу production-сервера: команда `book-catalog` (див. [project.scripts])."""

import uvicorn

from book_catalog.config import get_settings


def main() -> None:
    settings = get_settings()
    uvicorn.run(
        "book_catalog.api.app:create_app",
        factory=True,
        host=settings.host,
        port=settings.port,
        log_level=settings.log_level.lower(),
        reload=settings.environment == "development",
    )


if __name__ == "__main__":
    main()
