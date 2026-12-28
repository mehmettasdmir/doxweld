import json
import os
import sys
import tempfile
from pathlib import Path

APP_NAME = "Doxweld"
APP_VERSION = "1.0.3"
BASE_DIR = Path(__file__).resolve().parent.parent
TEMP_DIR = Path(tempfile.gettempdir()) / "Doxweld"
TEMP_DIR.mkdir(parents=True, exist_ok=True)
MAX_UPLOAD_MB = 200


def get_resource_root() -> Path:
    if getattr(sys, "frozen", False):
        return Path(getattr(sys, "_MEIPASS", BASE_DIR.parent))
    return BASE_DIR.parent


def get_update_repo() -> str:
    env_repo = os.environ.get("DOXWELD_UPDATE_REPO", "").strip()
    if env_repo:
        return env_repo
    config_file = get_resource_root() / "assets" / "release_config.json"
    if config_file.is_file():
        try:
            data = json.loads(config_file.read_text(encoding="utf-8"))
            value = data.get("github_repo", "")
            if isinstance(value, str):
                return value.strip()
        except Exception:
            return ""
    return ""
