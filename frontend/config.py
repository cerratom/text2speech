"""Frontend configuration."""

import os

from dotenv import load_dotenv

load_dotenv()

API_BASE_URL: str = os.getenv("API_BASE_URL", "http://localhost:8000")

LANGUAGES: list[str] = [
    "English",
    "Chinese",
    "Japanese",
    "Korean",
    "German",
    "French",
    "Russian",
    "Portuguese",
    "Spanish",
    "Italian",
]

SUPPORTED_UPLOAD_TYPES: list[str] = ["wav", "mp3", "m4a", "flac", "ogg", "opus"]
