"""Voice management endpoints."""

import shutil
import uuid
from pathlib import Path

from fastapi import APIRouter, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse

from backend.config import get_settings
from backend.models.voice import VoiceListResponse, VoiceUploadResponse
from backend.services import audio_service, voice_service
from backend.services.tts_service import TTSService

router = APIRouter(prefix="/api/voices", tags=["voices"])


@router.post("/upload", response_model=VoiceUploadResponse)
async def upload_voice(
    file: UploadFile = File(...),  # noqa: B008 - standard FastAPI pattern
    name: str = Form(...),
    language: str = Form("English"),
    ref_text: str = Form(...),
):
    if not ref_text.strip():
        raise HTTPException(400, "ref_text (transcript of the reference audio) is required")
    suffix = Path(file.filename or "upload.wav").suffix.lower() or ".wav"
    # Write upload to staging
    settings = get_settings()
    staging_path = settings.uploads_dir / f"{uuid.uuid4().hex[:12]}{suffix}"
    with open(staging_path, "wb") as f:  # noqa: ASYNC230 - short local file write
        shutil.copyfileobj(file.file, f)
    try:
        audio_service.validate_upload(staging_path, file.filename or "upload.wav")
        profile = voice_service.save_voice(name, language, ref_text, staging_path)
    except audio_service.AudioValidationError as e:
        staging_path.unlink(missing_ok=True)
        raise HTTPException(400, str(e))
    except Exception as e:  # noqa: BLE001 - mapped to HTTP 500
        staging_path.unlink(missing_ok=True)
        raise HTTPException(500, f"Failed to save voice: {e}")
    finally:
        staging_path.unlink(missing_ok=True)
    return VoiceUploadResponse(voice=profile)


@router.get("", response_model=VoiceListResponse)
def list_voices():
    voices = voice_service.list_voices()
    return VoiceListResponse(voices=voices, count=len(voices))


@router.get("/{voice_id}/sample")
def voice_sample(voice_id: str):
    voice = voice_service.get_voice(voice_id)
    if voice is None or not Path(voice.ref_audio_path).exists():
        raise HTTPException(404, "Voice not found")
    return FileResponse(voice.ref_audio_path, media_type="audio/wav", filename=f"{voice.name}.wav")


@router.delete("/{voice_id}")
def remove_voice(voice_id: str):
    if not voice_service.delete_voice(voice_id):
        raise HTTPException(404, "Voice not found")
    TTSService.get().drop_prompt(voice_id)
    return {"deleted": voice_id}
