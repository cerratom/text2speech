"""Full-chain integration tests over the real HTTP stack.

The Qwen3-TTS model itself is mocked (no ~4GB download / GPU needed here);
everything else — routing, validation, storage, file serving — runs for real.

Run with: uv run pytest tests/ -v
"""

from pathlib import Path

import pytest
import soundfile as sf
from fastapi.testclient import TestClient

from backend.config import get_settings
from backend.main import app
from backend.services.tts_service import TTSService
from backend.utils.audio import make_test_tone

client = TestClient(app)


def _upload(tone_path: Path, name="Integ Voice", ref_text="hello world integration test"):
    with open(tone_path, "rb") as f:
        r = client.post(
            "/api/voices/upload",
            files={"file": (tone_path.name, f, "audio/wav")},
            data={"name": name, "language": "English", "ref_text": ref_text},
        )
    return r


def test_full_chain_upload_generate_download(tmp_path, monkeypatch):
    """Upload -> list -> sample -> generate -> download -> outputs list -> delete."""
    settings = get_settings()

    def fake_generate(self, voice, text, language):
        out = settings.outputs_dir / "fakeaudio01.wav"
        make_test_tone(out, duration_s=2.0, sample_rate=24000)
        return out, 24000, "fakeaudio01"

    monkeypatch.setattr(TTSService, "generate", fake_generate)

    tone = tmp_path / "ref.wav"
    make_test_tone(tone, duration_s=4.0)

    r = _upload(tone)
    assert r.status_code == 200, r.text
    voice_id = r.json()["voice"]["id"]

    try:
        assert any(v["id"] == voice_id for v in client.get("/api/voices").json()["voices"])

        r = client.get(f"/api/voices/{voice_id}/sample")
        assert r.status_code == 200
        assert r.headers["content-type"] == "audio/wav"

        r = client.post(
            "/api/tts/generate",
            json={"voice_id": voice_id, "text": "Hello from integration test", "language": "English"},
        )
        assert r.status_code == 200, r.text
        body = r.json()
        assert body["audio_id"] == "fakeaudio01"
        assert body["download_url"] == "/api/tts/fakeaudio01/download"

        r = client.get("/api/tts/fakeaudio01/download")
        assert r.status_code == 200
        assert r.headers["content-type"] == "audio/wav"
        assert len(r.content) > 1000

        r = client.get("/api/tts/outputs/list")
        assert any(o["audio_id"] == "fakeaudio01" for o in r.json()["outputs"])
    finally:
        client.delete(f"/api/voices/{voice_id}")
        (settings.outputs_dir / "fakeaudio01.wav").unlink(missing_ok=True)


@pytest.mark.parametrize("suffix", ["wav", "mp3", "flac", "ogg"])
def test_upload_audio_formats(tmp_path, suffix):
    """WAV/MP3/FLAC/OGG reference samples are accepted and normalized."""
    src = tmp_path / f"ref.{suffix}"
    make_test_tone(src, duration_s=4.0)
    # Rewrite in the target container format explicitly
    data, sr = sf.read(str(src))
    sf.write(str(src), data, sr, format=suffix.upper())

    r = _upload(src, name=f"Fmt {suffix}")
    assert r.status_code == 200, f"{suffix}: {r.text}"
    voice_id = r.json()["voice"]["id"]
    try:
        stored = Path(r.json()["voice"]["ref_audio_path"])
        assert stored.suffix == ".wav"  # normalized to wav
    finally:
        client.delete(f"/api/voices/{voice_id}")


def test_upload_rejects_text_file(tmp_path):
    bad = tmp_path / "notes.txt"
    bad.write_text("not audio")
    with open(bad, "rb") as f:
        r = client.post(
            "/api/voices/upload",
            files={"file": ("notes.txt", f, "text/plain")},
            data={"name": "Bad", "language": "English", "ref_text": "hi"},
        )
    assert r.status_code == 400


def test_upload_missing_transcript_rejected(tmp_path):
    tone = tmp_path / "ref.wav"
    make_test_tone(tone, duration_s=4.0)
    with open(tone, "rb") as f:
        r = client.post(
            "/api/voices/upload",
            files={"file": ("ref.wav", f, "audio/wav")},
            data={"name": "NoTranscript", "language": "English", "ref_text": "   "},
        )
    assert r.status_code in (400, 422)


def test_generate_validation():
    r = client.post("/api/tts/generate", json={"voice_id": "x", "text": "", "language": "English"})
    assert r.status_code == 422  # empty text rejected by schema
    r = client.post(
        "/api/tts/generate", json={"voice_id": "x", "text": "Hi", "language": "English"}
    )
    assert r.status_code == 404  # unknown voice


def test_missing_resources():
    assert client.get("/api/voices/novoice123/sample").status_code == 404
    assert client.delete("/api/voices/novoice123").status_code == 404
    assert client.get("/api/tts/../evil/download").status_code in (400, 404)
