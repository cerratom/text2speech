"""Voice profile management (JSON store + normalized reference audio)."""

import json
import shutil
import uuid
from pathlib import Path

from backend.config import get_settings
from backend.models.voice import VoiceProfile
from backend.services import audio_service
from backend.utils.logger import get_logger

logger = get_logger(__name__)


def _store_path() -> Path:
    return get_settings().voices_dir / "voices.json"


def _load_all() -> list[VoiceProfile]:
    path = _store_path()
    if not path.exists():
        return []
    data = json.loads(path.read_text(encoding="utf-8"))
    return [VoiceProfile(**item) for item in data]


def _save_all(voices: list[VoiceProfile]) -> None:
    path = _store_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps([v.model_dump(mode="json") for v in voices], indent=2), encoding="utf-8"
    )


def list_voices() -> list[VoiceProfile]:
    return _load_all()


def get_voice(voice_id: str) -> VoiceProfile | None:
    for v in _load_all():
        if v.id == voice_id:
            return v
    return None


def save_voice(name: str, language: str, ref_text: str, uploaded_path: Path) -> VoiceProfile:
    """Validate + normalize an uploaded sample and persist a voice profile."""
    settings = get_settings()
    voice_id = uuid.uuid4().hex[:12]
    dest = settings.voices_dir / f"{voice_id}.wav"
    info = audio_service.normalize_upload(uploaded_path, dest)
    profile = VoiceProfile(
        id=voice_id,
        name=name.strip() or f"Voice {voice_id[:6]}",
        language=language,
        ref_audio_path=str(dest),
        ref_text=ref_text.strip(),
        sample_rate=info["sample_rate"],
        duration_s=round(info["duration_s"], 2),
    )
    voices = _load_all()
    voices.append(profile)
    _save_all(voices)
    logger.info("Saved voice %s (%s)", profile.id, profile.name)
    return profile


def delete_voice(voice_id: str) -> bool:
    voices = _load_all()
    remaining = [v for v in voices if v.id != voice_id]
    if len(remaining) == len(voices):
        return False
    _save_all(remaining)
    for v in voices:
        if v.id == voice_id:
            try:
                Path(v.ref_audio_path).unlink(missing_ok=True)
            except OSError:
                pass
    logger.info("Deleted voice %s", voice_id)
    return True


def copy_upload_to_staging(src: Path, suffix: str) -> Path:
    settings = get_settings()
    staging = settings.uploads_dir / f"{uuid.uuid4().hex[:12]}{suffix}"
    shutil.copy(src, staging)
    return staging
