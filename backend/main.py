"""FastAPI application entry point."""

import torch
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.api import tts, voices
from backend.config import get_settings
from backend.models.tts import HealthResponse
from backend.services.tts_service import TTSService
from backend.utils.logger import get_logger

logger = get_logger(__name__)

app = FastAPI(title="text2speech API", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(voices.router)
app.include_router(tts.router)


@app.get("/")
def root():
    return {"name": "text2speech API", "docs": "/docs"}


@app.get("/api/health", response_model=HealthResponse)
def health():
    settings = get_settings()
    svc = TTSService.get()
    return HealthResponse(
        status="ok",
        model_name=settings.model_name,
        device=svc.resolve_device(),
        cuda_available=torch.cuda.is_available(),
        model_loaded=svc.is_loaded,
    )
