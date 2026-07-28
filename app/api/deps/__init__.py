"""FastAPI dependencies.

Dependencies are split by concern to keep each module small.
"""

from app.api.deps.auth import require_api_key
from app.api.deps.crud import get_crud_manager
from app.api.deps.db import get_session
from app.api.deps.settings import get_settings

__all__ = ["get_crud_manager", "get_session", "get_settings", "require_api_key"]
