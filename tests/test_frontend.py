"""Frontend API-client tests (mocked HTTP transport, no servers needed).

Run with: uv run pytest tests/ -v
"""

import httpx
import pytest

from frontend.utils import api_client

VOICE = {
    "id": "abc123",
    "name": "Test Voice",
    "language": "English",
    "ref_audio_path": "data/voices/abc123.wav",
    "ref_text": "hello",
    "sample_rate": 16000,
    "duration_s": 4.0,
    "created_at": "2026-01-01T00:00:00",
}


def _client(handler) -> httpx.Client:
    return httpx.Client(transport=httpx.MockTransport(handler), base_url="http://test")


@pytest.fixture
def mock_client(monkeypatch):
    def handler(request: httpx.Request) -> httpx.Response:
        path = request.url.path
        if path == "/api/voices" and request.method == "GET":
            return httpx.Response(200, json={"voices": [VOICE], "count": 1})
        if path == "/api/voices/upload":
            return httpx.Response(200, json={"voice": VOICE, "message": "Voice cloned and saved"})
        if path == "/api/voices/abc123" and request.method == "DELETE":
            return httpx.Response(200, json={"deleted": "abc123"})
        if path == "/api/tts/generate":
            return httpx.Response(
                200,
                json={
                    "audio_id": "out1",
                    "voice_id": "abc123",
                    "text": "Hi",
                    "language": "English",
                    "sample_rate": 24000,
                    "file_name": "out1.wav",
                    "download_url": "/api/tts/out1/download",
                },
            )
        if path == "/api/tts/out1/download":
            return httpx.Response(200, content=b"RIFF" + b"\x00" * 100)
        if path == "/api/health":
            return httpx.Response(
                200,
                json={
                    "status": "ok",
                    "model_name": "m",
                    "device": "cpu",
                    "cuda_available": False,
                    "model_loaded": False,
                },
            )
        return httpx.Response(404, json={"detail": "not found"})

    monkeypatch.setattr(api_client, "_client", lambda: _client(handler))


def test_health(mock_client):
    assert api_client.health()["status"] == "ok"


def test_list_voices(mock_client):
    voices = api_client.list_voices()
    assert len(voices) == 1 and voices[0]["id"] == "abc123"


def test_upload_voice(mock_client):
    res = api_client.upload_voice(b"data", "ref.wav", "Test Voice", "English", "hello")
    assert res["voice"]["id"] == "abc123"


def test_delete_voice(mock_client):
    assert api_client.delete_voice("abc123")["deleted"] == "abc123"


def test_sample_url():
    assert api_client.sample_url("abc123").endswith("/api/voices/abc123/sample")


def test_generate_and_download(mock_client):
    res = api_client.generate_speech("abc123", "Hi", "English")
    assert res["audio_id"] == "out1"
    data = api_client.download_audio("out1")
    assert data.startswith(b"RIFF")


def test_error_surfaces_status(mock_client, monkeypatch):
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(404, json={"detail": "Voice not found"})

    monkeypatch.setattr(api_client, "_client", lambda: _client(handler))
    with pytest.raises(httpx.HTTPStatusError):
        api_client.delete_voice("missing")


def test_frontend_pages_present():
    from pathlib import Path

    pages = sorted((Path(__file__).resolve().parent.parent / "frontend" / "pages").glob("*.py"))
    assert len(pages) == 3, pages
    assert Path("frontend/app.py").exists()
