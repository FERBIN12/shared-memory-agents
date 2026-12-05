import pathlib
import tomllib

SETTINGS_PATH = pathlib.Path(__file__).resolve().parent.parent / "settings.toml"


def flag(name: str, default: bool = False) -> bool:
    """Feature flags come only from settings.toml [flags]."""
    if not SETTINGS_PATH.exists():
        return default
    data = tomllib.loads(SETTINGS_PATH.read_text())
    return bool(data.get("flags", {}).get(name, default))
