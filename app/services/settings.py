"""
Helpers for runtime-editable application settings.
"""
from pathlib import Path

from app.config import ENV_FILE, get_settings
from app.exceptions.http import InternalServerException


def _mask_api_key(value: str) -> str | None:
    normalized = value.strip()
    if not normalized:
        return None
    if len(normalized) <= 8:
        return "*" * len(normalized)
    return f"{normalized[:4]}{'*' * (len(normalized) - 8)}{normalized[-4:]}"


def get_provider_302_settings() -> dict[str, str | bool | None]:
    settings = get_settings()
    current_key = settings.PROVIDER_302_API_KEY.strip()
    return {
        "configured": bool(current_key),
        "masked_api_key": _mask_api_key(current_key),
        "base_url": settings.PROVIDER_302_BASE_URL,
    }


def _write_env_value(env_path: Path, key: str, value: str) -> None:
    lines = env_path.read_text(encoding="utf-8").splitlines() if env_path.exists() else []
    entry = f"{key}={value}"
    replaced = False
    updated_lines: list[str] = []

    for line in lines:
        if line.startswith(f"{key}="):
            updated_lines.append(entry)
            replaced = True
        else:
            updated_lines.append(line)

    if not replaced:
        updated_lines.append(entry)

    env_path.write_text("\n".join(updated_lines) + "\n", encoding="utf-8")


def update_provider_302_api_key(api_key: str) -> dict[str, str | bool | None]:
    normalized = api_key.strip()
    try:
        _write_env_value(ENV_FILE, "PROVIDER_302_API_KEY", normalized)
    except OSError as exc:
        raise InternalServerException(
            message="302 Key 保存失败，请稍后重试。",
            details=str(exc),
        ) from exc

    settings = get_settings()
    settings.PROVIDER_302_API_KEY = normalized
    return get_provider_302_settings()
