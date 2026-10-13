"""Backend tests (no model download required).

Run with: uv run pytest tests/ -v
"""


from fastapi.testclient import TestClient

from backend.main import app
from backend.utils.audio import make_test_tone

client = TestClient(app)


def test_health():
    r = client.get("/api/health")
    assert r.status_code == 200
    body = r.json()
    assert body["status"] == "ok"
    assert "model_name" in body


def test_voices_empty_list():
    r = client.get("/api/voices")
    assert r.status_code == 200
    assert "voices" in r.json()


def test_upload_and_delete_voice(tmp_path):
    wav = tmp_path / "ref.wav"
    make_test_tone(wav, duration_s=4.0)
    with open(wav, "rb") as f:
        r = client.post(
            "/api/voices/upload",
            files={"file": ("ref.wav", f, "audio/wav")},
            data={"name": "Test Voice", "language": "English", "ref_text": "hello world test"},
        )
    assert r.status_code == 200, r.text
    voice_id = r.json()["voice"]["id"]

    r = client.get("/api/voices")
    assert any(v["id"] == voice_id for v in r.json()["voices"])

    r = client.get(f"/api/voices/{voice_id}/sample")
    assert r.status_code == 200

    r = client.delete(f"/api/voices/{voice_id}")
    assert r.status_code == 200


def test_upload_rejects_short_audio(tmp_path):
    wav = tmp_path / "short.wav"
    make_test_tone(wav, duration_s=1.0)
    with open(wav, "rb") as f:
        r = client.post(
            "/api/voices/upload",
            files={"file": ("short.wav", f, "audio/wav")},
            data={"name": "Short", "language": "English", "ref_text": "hi"},
        )
    assert r.status_code == 400


def test_generate_unknown_voice():
    r = client.post(
        "/api/tts/generate",
        json={"voice_id": "doesnotexist", "text": "Hello", "language": "English"},
    )
    assert r.status_code == 404


def test_download_missing():
    r = client.get("/api/tts/000000000000/download")
    assert r.status_code == 404
