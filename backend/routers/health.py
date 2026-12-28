import platform
from fastapi import APIRouter
from backend.core.config import APP_NAME, APP_VERSION
from backend.core.external_tools import check_external_tools

router = APIRouter(prefix="/api", tags=["health"])


@router.get("/ping")
def ping() -> dict:
    return {"status": "ok"}


@router.get("/health")
def health_check(refresh: bool = False) -> dict:
    external_tools = check_external_tools(force_refresh=refresh)
    warnings = [tool.warning for tool in external_tools.values() if tool.warning]
    return {
        "status": "ok",
        "app": APP_NAME,
        "version": APP_VERSION,
        "python_version": platform.python_version(),
        "external_tools": {key: tool.model_dump() for key, tool in external_tools.items()},
        "warnings": warnings,
    }
