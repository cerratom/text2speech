"""HTTP client for the text2speech backend."""

import httpx

from frontend.config import API_BASE_URL


def _client() -> httpx.Client:
    return httpx.Client(base_url=API_BASE_URL, timeout=300.0)


def health() -> dict:
    with _client() as c:
        r = c.get("/api/health")
        r.raise_for_status()
        return r.json()


def list_voices() -> list[dict]:
    with _client() as c:
        r = c.get("/api/voices")
        r.raise_for_status()
        return r.json().get("voices", [])


def upload_voice(
    file_bytes: bytes, filename: str, name: str, language: str, ref_text: str
) -> dict:
    with _client() as c:
        r = c.post(
            "/api/voices/upload",
            files={"file": (filename, file_bytes)},
            data={"name": name, "language": language, "ref_text": ref_text},
        )
        r.raise_for_status()
        return r.json()


def delete_voice(voice_id: str) -> dict:
    with _client() as c:
        r = c.delete(f"/api/voices/{voice_id}")
        r.raise_for_status()
        return r.json()


def sample_url(voice_id: str) -> str:
    return f"{API_BASE_URL}/api/voices/{voice_id}/sample"


def generate_speech(voice_id: str, text: str, language: str) -> dict:
    with _client() as c:
        r = c.post(
            "/api/tts/generate",
            json={"voice_id": voice_id, "text": text, "language": language},
        )
        r.raise_for_status()
        return r.json()


def download_audio(audio_id: str) -> bytes:
    with _client() as c:
        r = c.get(f"/api/tts/{audio_id}/download")
        r.raise_for_status()
        return r.content
