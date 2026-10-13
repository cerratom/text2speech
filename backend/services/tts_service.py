"""Qwen3-TTS integration (lazy singleton, prompt caching, CPU fallback)."""

import threading
import uuid
from pathlib import Path

import torch

from backend.config import get_settings
from backend.models.voice import VoiceProfile
from backend.utils import audio as audio_utils
from backend.utils.logger import get_logger

logger = get_logger(__name__)

_DTYPE_MAP = {
    "bfloat16": torch.bfloat16,
    "float16": torch.float16,
    "float32": torch.float32,
}


class TTSService:
    _instance: "TTSService | None" = None
    _lock = threading.Lock()

    def __init__(self) -> None:
        self._settings = get_settings()
        self._model = None
        self._prompts: dict[str, object] = {}

    @classmethod
    def get(cls) -> "TTSService":
        with cls._lock:
            if cls._instance is None:
                cls._instance = TTSService()
            return cls._instance

    @property
    def is_loaded(self) -> bool:
        return self._model is not None

    def resolve_device(self) -> str:
        device = self._settings.model_device
        if device.startswith("cuda") and not torch.cuda.is_available():
            logger.warning("CUDA not available, falling back to CPU")
            return "cpu"
        return device

    def resolve_dtype(self) -> torch.dtype:
        return _DTYPE_MAP.get(self._settings.model_dtype, torch.bfloat16)

    def get_model(self):
        if self._model is None:
            with self._lock:
                if self._model is None:
                    from qwen_tts import Qwen3TTSModel

                    device = self.resolve_device()
                    kwargs: dict = {"device_map": device, "dtype": self.resolve_dtype()}
                    if self._settings.use_flash_attention and device.startswith("cuda"):
                        kwargs["attn_implementation"] = "flash_attention_2"
                    logger.info(
                        "Loading %s on %s ...", self._settings.model_name, device
                    )
                    self._model = Qwen3TTSModel.from_pretrained(
                        self._settings.model_name, **kwargs
                    )
                    logger.info("Model loaded")
        return self._model

    def get_or_create_prompt(self, voice: VoiceProfile):
        """Cache the voice-clone prompt per voice to avoid recomputation."""
        if voice.id not in self._prompts:
            model = self.get_model()
            self._prompts[voice.id] = model.create_voice_clone_prompt(
                ref_audio=voice.ref_audio_path,
                ref_text=voice.ref_text,
                x_vector_only_mode=False,
            )
        return self._prompts[voice.id]

    def drop_prompt(self, voice_id: str) -> None:
        self._prompts.pop(voice_id, None)

    def generate(self, voice: VoiceProfile, text: str, language: str) -> tuple[Path, int, str]:
        """Generate speech for text in the cloned voice. Returns (wav_path, sample_rate, audio_id)."""
        model = self.get_model()
        prompt = self.get_or_create_prompt(voice)
        wavs, sr = model.generate_voice_clone(
            text=text,
            language=language or voice.language,
            voice_clone_prompt=prompt,
        )
        audio_id = uuid.uuid4().hex[:12]
        out_path = self._settings.outputs_dir / f"{audio_id}.wav"
        audio_utils.write_wav(out_path, wavs[0], sr)
        logger.info("Generated %s (%s, %.1fs of text)", out_path, voice.id, len(text) / 15)
        return out_path, sr, audio_id
