"""TTS generation endpoints."""


from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse

from backend.config import get_settings
from backend.models.tts import TTSGenerateRequest, TTSGenerateResponse
from backend.services import voice_service
from backend.services.tts_service import TTSService

router = APIRouter(prefix="/api/tts", tags=["tts"])


@router.post("/generate", response_model=TTSGenerateResponse)
def generate_speech(req: TTSGenerateRequest):
    voice = voice_service.get_voice(req.voice_id)
    if voice is None:
        raise HTTPException(404, "Voice not found. Upload a voice sample first.")
    try:
        out_path, sr, audio_id = TTSService.get().generate(voice, req.text, req.language)
    except Exception as e:  # noqa: BLE001 - mapped to HTTP 500
        raise HTTPException(500, f"Generation failed: {e}")
    return TTSGenerateResponse(
        audio_id=audio_id,
        voice_id=voice.id,
        text=req.text,
        language=req.language,
        sample_rate=sr,
        file_name=out_path.name,
        download_url=f"/api/tts/{audio_id}/download",
    )


@router.get("/{audio_id}/download")
def download_audio(audio_id: str):
    if not audio_id.replace("_", "").replace("-", "").isalnum():
        raise HTTPException(400, "Invalid audio id")
    path = get_settings().outputs_dir / f"{audio_id}.wav"
    if not path.exists():
        raise HTTPException(404, "Audio not found")
    return FileResponse(path, media_type="audio/wav", filename=path.name)


@router.get("/outputs/list")
def list_outputs():
    settings = get_settings()
    files = sorted(settings.outputs_dir.glob("*.wav"), key=lambda p: p.stat().st_mtime, reverse=True)
    return {
        "outputs": [
            {"audio_id": p.stem, "file_name": p.name, "download_url": f"/api/tts/{p.stem}/download"}
            for p in files
        ]
    }
