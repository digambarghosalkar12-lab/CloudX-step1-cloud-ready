import json
import os
import threading
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


APP_NAME = os.getenv("APP_NAME", "CloudX - Request Understanding Engine")
APP_VERSION = os.getenv("APP_VERSION", "1.1.0")
CONFIG_FILE = Path(os.getenv("CLOUDX_CONFIG_FILE", "data/cloudx-config.json"))
ADMIN_TOKEN = os.getenv("CLOUDX_ADMIN_TOKEN", "")


class RuntimeConfig(BaseModel):
    """Non-secret settings that maintainers may change without rebuilding."""

    model_config = ConfigDict(extra="forbid")

    provider: Literal["ollama", "foundry", "bedrock"] = "ollama"
    model: str = Field(default="cloudx-interpreter", min_length=1, max_length=200)
    endpoint: str = Field(default="http://localhost:11434", max_length=500)
    aws_region: str = Field(default="us-east-1", max_length=100)
    temperature: float = Field(default=0, ge=0, le=2)
    timeout_seconds: int = Field(default=180, ge=5, le=600)


_lock = threading.Lock()


def _environment_defaults() -> RuntimeConfig:
    return RuntimeConfig(
        provider=os.getenv("MODEL_PROVIDER", "ollama"),
        model=os.getenv("MODEL_NAME", os.getenv("OLLAMA_MODEL", "cloudx-interpreter")),
        endpoint=os.getenv(
            "MODEL_ENDPOINT", os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
        ),
        aws_region=os.getenv("AWS_REGION", "us-east-1"),
        temperature=float(os.getenv("MODEL_TEMPERATURE", "0")),
        timeout_seconds=int(os.getenv("MODEL_TIMEOUT_SECONDS", os.getenv("OLLAMA_TIMEOUT_SECONDS", "180"))),
    )


def get_runtime_config() -> RuntimeConfig:
    defaults = _environment_defaults()
    if not CONFIG_FILE.exists():
        return defaults
    try:
        saved = json.loads(CONFIG_FILE.read_text(encoding="utf-8"))
        return RuntimeConfig.model_validate({**defaults.model_dump(), **saved})
    except (OSError, ValueError):
        return defaults


def save_runtime_config(config: RuntimeConfig) -> RuntimeConfig:
    with _lock:
        CONFIG_FILE.parent.mkdir(parents=True, exist_ok=True)
        temporary = CONFIG_FILE.with_suffix(".tmp")
        temporary.write_text(
            json.dumps(config.model_dump(), indent=2) + "\n", encoding="utf-8"
        )
        temporary.replace(CONFIG_FILE)
    return config


def provider_secret_is_configured(provider: str) -> bool:
    if provider == "foundry":
        return bool(os.getenv("FOUNDRY_API_KEY"))
    return True
