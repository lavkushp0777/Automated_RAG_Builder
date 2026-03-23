"""User settings API - API keys and model preferences."""
import uuid
import base64
from datetime import datetime
from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.core.database import get_db
from app.core.security import get_current_user
from app.core.config import settings as app_settings
from app.models.settings import UserSetting

router = APIRouter()

SETTING_KEYS = {
    "openai_api_key",
    "anthropic_api_key",
    "google_api_key",
    "default_llm_provider",
    "default_llm_model",
    "default_embedding_model",
}


class SettingsUpdate(BaseModel):
    openai_api_key: str | None = None
    anthropic_api_key: str | None = None
    google_api_key: str | None = None
    default_llm_provider: str | None = None
    default_llm_model: str | None = None
    default_embedding_model: str | None = None


class SettingsResponse(BaseModel):
    openai_api_key: str = ""  # Masked
    anthropic_api_key: str = ""
    google_api_key: str = ""
    default_llm_provider: str = "openai"
    default_llm_model: str = "gpt-4-turbo-preview"
    default_embedding_model: str = "text-embedding-3-small"
    has_openai_key: bool = False
    has_anthropic_key: bool = False
    has_google_key: bool = False


def _mask(key: str) -> str:
    if not key or len(key) < 8:
        return ""
    return key[:4] + "****" + key[-4:]


def _encode(val: str) -> str:
    return base64.b64encode(val.encode()).decode()


def _decode(val: str) -> str:
    try:
        return base64.b64decode(val.encode()).decode()
    except Exception:
        return ""


@router.get("/", response_model=SettingsResponse)
async def get_settings(
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """Get user settings (API keys masked)."""
    result = await db.execute(
        select(UserSetting).where(UserSetting.user_id == uuid.UUID(current_user["sub"]))
    )
    rows = result.scalars().all()
    data = {r.key: _decode(r.value) for r in rows}

    return SettingsResponse(
        openai_api_key=_mask(data.get("openai_api_key", "")) or ("****" if app_settings.OPENAI_API_KEY else ""),
        anthropic_api_key=_mask(data.get("anthropic_api_key", "")) or ("****" if app_settings.ANTHROPIC_API_KEY else ""),
        google_api_key=_mask(data.get("google_api_key", "")) or ("****" if app_settings.GOOGLE_API_KEY else ""),
        default_llm_provider=data.get("default_llm_provider") or app_settings.DEFAULT_LLM_PROVIDER,
        default_llm_model=data.get("default_llm_model") or app_settings.DEFAULT_LLM_MODEL,
        default_embedding_model=data.get("default_embedding_model") or app_settings.DEFAULT_EMBEDDING_MODEL,
        has_openai_key=bool(data.get("openai_api_key") or app_settings.OPENAI_API_KEY),
        has_anthropic_key=bool(data.get("anthropic_api_key") or app_settings.ANTHROPIC_API_KEY),
        has_google_key=bool(data.get("google_api_key") or app_settings.GOOGLE_API_KEY),
    )


@router.put("/", response_model=SettingsResponse)
async def update_settings(
    data: SettingsUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """Update user settings (API keys, model preferences)."""
    user_id = uuid.UUID(current_user["sub"])
    updates = data.model_dump(exclude_none=True)

    for key, value in updates.items():
        if key not in SETTING_KEYS:
            continue
        if not value and key.endswith("_key"):
            continue
        result = await db.execute(
            select(UserSetting).where(
                UserSetting.user_id == user_id,
                UserSetting.key == key,
            )
        )
        existing = result.scalar_one_or_none()
        if existing:
            existing.value = _encode(value) if value else ""
            existing.updated_at = datetime.utcnow()
        else:
            db.add(UserSetting(user_id=user_id, key=key, value=_encode(value) if value else ""))

    await db.commit()

    result = await db.execute(
        select(UserSetting).where(UserSetting.user_id == user_id)
    )
    rows = result.scalars().all()
    saved = {r.key: _decode(r.value) for r in rows}
    return SettingsResponse(
        openai_api_key=_mask(saved.get("openai_api_key", "")) or ("****" if app_settings.OPENAI_API_KEY else ""),
        anthropic_api_key=_mask(saved.get("anthropic_api_key", "")) or ("****" if app_settings.ANTHROPIC_API_KEY else ""),
        google_api_key=_mask(saved.get("google_api_key", "")) or ("****" if app_settings.GOOGLE_API_KEY else ""),
        default_llm_provider=saved.get("default_llm_provider") or app_settings.DEFAULT_LLM_PROVIDER,
        default_llm_model=saved.get("default_llm_model") or app_settings.DEFAULT_LLM_MODEL,
        default_embedding_model=saved.get("default_embedding_model") or app_settings.DEFAULT_EMBEDDING_MODEL,
        has_openai_key=bool(saved.get("openai_api_key") or app_settings.OPENAI_API_KEY),
        has_anthropic_key=bool(saved.get("anthropic_api_key") or app_settings.ANTHROPIC_API_KEY),
        has_google_key=bool(saved.get("google_api_key") or app_settings.GOOGLE_API_KEY),
    )


async def get_user_settings(db: AsyncSession, user_id: str) -> dict:
    """Get user settings for LLM/embedding. Returns provider, model, api keys."""
    result = await db.execute(
        select(UserSetting).where(UserSetting.user_id == uuid.UUID(user_id))
    )
    rows = result.scalars().all()
    data = {r.key: _decode(r.value) for r in rows}
    return {
        "openai_api_key": data.get("openai_api_key") or app_settings.OPENAI_API_KEY,
        "anthropic_api_key": data.get("anthropic_api_key") or app_settings.ANTHROPIC_API_KEY,
        "google_api_key": data.get("google_api_key") or app_settings.GOOGLE_API_KEY,
        "default_llm_provider": data.get("default_llm_provider") or app_settings.DEFAULT_LLM_PROVIDER,
        "default_llm_model": data.get("default_llm_model") or app_settings.DEFAULT_LLM_MODEL,
        "default_embedding_model": data.get("default_embedding_model") or app_settings.DEFAULT_EMBEDDING_MODEL,
    }
