"""Application configuration (reads .env via pydantic-settings)."""

from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

REPO_ROOT = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    # Server
    backend_host: str = "0.0.0.0"
    backend_port: int = 8000

    # Qwen3-TTS model (Base variants support 3-second voice cloning)
    model_name: str = "Qwen/Qwen3-TTS-12Hz-1.7B-Base"
    model_device: str = "cuda:0"
    model_dtype: str = "bfloat16"  # bfloat16 | float16 | float32
    use_flash_attention: bool = True

    # Storage
    voices_dir: Path = Path("./data/voices")
    uploads_dir: Path = Path("./data/uploads")
    outputs_dir: Path = Path("./data/outputs")
    max_upload_size_mb: int = 50

    # Audio
    default_sample_rate: int = 24000
    output_format: str = "wav"
    min_ref_duration_s: float = 3.0

    def ensure_dirs(self) -> None:
        self.voices_dir.mkdir(parents=True, exist_ok=True)
        self.uploads_dir.mkdir(parents=True, exist_ok=True)
        self.outputs_dir.mkdir(parents=True, exist_ok=True)


@lru_cache
def get_settings() -> Settings:
    settings = Settings()
    settings.ensure_dirs()
    return settings
