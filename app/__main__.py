from __future__ import annotations

import uvicorn

from app.core.settings import Settings


def main() -> None:
    settings = Settings()
    uvicorn.run(
        "app.server:app",
        host=settings.host,
        port=settings.port,
        log_level=settings.log_level.lower(),
        reload=settings.debug,
    )


if __name__ == "__main__":
    main()
