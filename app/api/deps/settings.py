from __future__ import annotations

from app.core.settings import Settings, app_settings


def get_settings() -> Settings:
    """Return the application settings singleton.

    Used as a FastAPI dependency and by infrastructure code.
    """

    return app_settings
