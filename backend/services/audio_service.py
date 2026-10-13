"""Service-level audio operations (validation + normalization)."""

from pathlib import Path

from backend.config import get_settings
from backend.utils import audio as audio_utils
from backend.utils.logger import get_logger

logger = get_logger(__name__)

SUPPORTED_SUFFIXES = {".wav", ".mp3", ".m4a", ".flac", ".ogg", ".opus"}


class AudioValidationError(ValueError):
    pass


def validate_upload(path: Path, original_name: str) -> None:
    settings = get_settings()
    suffix = Path(original_name).suffix.lower()
    if suffix not in SUPPORTED_SUFFIXES:
        raise AudioValidationError(f"Unsupported format '{suffix}'. Supported: {sorted(SUPPORTED_SUFFIXES)}")
    size_mb = path.stat().st_size / (1024 * 1024)
    if size_mb > settings.max_upload_size_mb:
        raise AudioValidationError(f"File too large ({size_mb:.1f} MB > {settings.max_upload_size_mb} MB)")


def normalize_upload(src: Path, dst: Path) -> dict:
    """Validate duration and normalize an uploaded file to mono WAV."""
    settings = get_settings()
    info = audio_utils.get_audio_info(src)
    if info["duration_s"] < settings.min_ref_duration_s:
        raise AudioValidationError(
            f"Reference audio too short ({info['duration_s']:.1f}s). "
            f"Provide at least {settings.min_ref_duration_s:.0f}s of clear speech."
        )
    out_info = audio_utils.normalize_to_wav(src, dst)
    logger.info("Normalized %s -> %s (%.1fs)", src, dst, out_info["duration_s"])
    return out_info
