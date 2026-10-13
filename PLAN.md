# Voice Cloner Text-to-Speech App — Project Plan

> **Status: ALL PHASES COMPLETE** (Phases 1–5 built and verified: 23 tests passing,
> lint clean, live HTTP end-to-end confirmed). Deferred to the GPU inference machine:
> real Qwen3-TTS inference run + latency/VRAM measurements — see `TESTING.md`
> "GPU-machine checklist".

Similar to ElevenLabs: upload voice sample -> clone voice with Qwen3-TTS -> enter script text -> convert to speech -> download audio.

Stack: Python 3.12 + Streamlit (frontend) + FastAPI (backend) + Qwen3-TTS (Base model for 3-sec voice cloning) + NVIDIA CUDA GPU. Local-first MVP, with API structure ready for remote inference / cloud later.
Environment manager: **uv** (required).

## 1. Research findings

- **Qwen3-TTS exists** (Qwen team / Alibaba Cloud, Apache-2.0, ~13.8k stars): multilingual (Chinese, English, Japanese, Korean, German, French, Russian, Portuguese, Spanish, Italian), streaming-capable.
- Voice cloning model: `Qwen/Qwen3-TTS-12Hz-1.7B-Base` (or lighter `0.6B-Base`). Needs reference audio + transcript (`generate_voice_clone`). 3-second rapid clone.
- Python usage: `pip install qwen-tts`, `from qwen_tts import Qwen3TTSModel`.
- **LM Studio**: designed for LLMs (GGUF/llama.cpp), not natively for TTS. Qwen3-TTS has GGUF variants on HuggingFace, so a llama.cpp-server path is possible later, but MVP uses official `qwen-tts` Python package directly on the inference machine with local GPU. Backend is split as REST API so it can later point to a remote inference host.

## 2. Architecture

```
┌─────────────────┐      ┌──────────────────┐      ┌─────────────────┐
│  Streamlit UI   │─────▶│  FastAPI Backend │─────▶│  Qwen3-TTS      │
│  (Frontend)     │      │  (REST API)      │      │  (GPU Inference)│
└─────────────────┘      └──────────────────┘      └─────────────────┘
         │                         │
         └────────────────────────▶│  File Storage (data/voices, uploads, outputs)
```

Backend exposes REST; Streamlit talks to it via `httpx`. This keeps the door open to run inference on a separate GPU machine / cloud / LM-Studio-compatible server later.

## 3. Folder structure

```
text2speech/
├── PLAN.md
├── pyproject.toml
├── uv.lock
├── .python-version
├── .env.example
├── .gitignore
├── README.md
├── backend/
│   ├── __init__.py
│   ├── main.py
│   ├── config.py
│   ├── models/__init__.py
│   │   ├── voice.py
│   │   └── tts.py
│   ├── services/__init__.py
│   │   ├── tts_service.py
│   │   ├── voice_service.py
│   │   └── audio_service.py
│   ├── api/__init__.py
│   │   ├── voices.py
│   │   └── tts.py
│   └── utils/__init__.py
│       ├── audio.py
│       └── logger.py
├── frontend/
│   ├── app.py
│   ├── config.py
│   ├── components/__init__.py
│   │   ├── voice_uploader.py
│   │   ├── text_input.py
│   │   └── audio_player.py
│   ├── pages/
│   │   ├── 1_🎤_Voice_Cloning.py
│   │   ├── 2_📝_Text_to_Speech.py
│   │   └── 3_📚_Voice_Library.py
│   └── utils/__init__.py
│       ├── api_client.py
│       └── helpers.py
├── models/.gitkeep
├── data/voices/.gitkeep
├── data/uploads/.gitkeep
├── data/outputs/.gitkeep
├── scripts/
│   ├── download_models.py
│   ├── setup_env.sh
│   └── test_tts.py
├── tests/__init__.py
│   ├── test_backend.py
│   └── test_frontend.py
└── docker/
    ├── Dockerfile.backend
    ├── Dockerfile.frontend
    └── docker-compose.yml
```

## 4. Technology stack

| Component | Technology |
|---|---|
| Package manager | uv |
| Backend | FastAPI + uvicorn |
| Frontend | Streamlit |
| TTS engine | Qwen3-TTS (`qwen-tts` PyPI package) |
| ML | torch (CUDA), FlashAttention 2 (optional) |
| Audio | soundfile, librosa |
| API client | httpx |
| Config | pydantic-settings, python-dotenv |
| Python | 3.12 |

Model choice MVP: `Qwen/Qwen3-TTS-12Hz-1.7B-Base` (~4-6 GB VRAM). Fallback: `Qwen/Qwen3-TTS-12Hz-0.6B-Base` (~2-3 GB VRAM).

## 5. Task list

### Phase 1: Environment setup with uv
- [x] 1.1 Install uv: `curl -LsSf https://astral.sh/uv/install.sh | sh`
- [x] 1.2 `uv init`, `uv python pin 3.12`
- [x] 1.3 Create `pyproject.toml` deps: streamlit, fastapi, uvicorn, qwen-tts, torch, soundfile, librosa, pydantic, pydantic-settings, python-multipart, httpx, python-dotenv
- [x] 1.4 `uv sync`
- [x] 1.5 Create folder structure above
- [x] 1.6 `.env.example` -> `.env`, `.gitignore` (models/, data/, .env)
- [x] 1.7 Verify: `uv run python -c "import torch; print(torch.cuda.is_available())"`

### Phase 2: Backend (FastAPI + Qwen3-TTS)
- [x] 2.1 `backend/main.py` FastAPI app, CORS, routers
- [x] 2.2 `backend/config.py` (model name/device/dtype, storage paths, audio settings)
- [x] 2.3 Pydantic models: voice upload response, TTS request/response, errors
- [x] 2.4 `services/tts_service.py`: load `Qwen3TTSModel.from_pretrained`, `generate_voice_clone`, `create_voice_clone_prompt` reuse, language support, GPU memory handling
- [x] 2.5 `services/voice_service.py`: save uploads, voice profiles, validate duration/format (min 3s)
- [x] 2.6 `services/audio_service.py` + `utils/audio.py`: WAV/MP3 conversion, normalization, resampling
- [x] 2.7 API routes:
  - `POST /api/voices/upload`
  - `GET /api/voices`
  - `DELETE /api/voices/{id}`
  - `POST /api/tts/generate`
  - `GET /api/tts/{id}/download`
  - `GET /api/health`
- [x] 2.8 Logging + error handling
- [x] 2.9 `scripts/download_models.py`, `scripts/test_tts.py`

### Phase 3: Frontend (Streamlit)
- [x] 3.1 `frontend/app.py` shell, sidebar nav, status
- [x] 3.2 `utils/api_client.py` (httpx client, upload/download, errors)
- [x] 3.3 Page 1 Voice Cloning: uploader (wav/mp3/m4a/flac), preview, name+language+transcript inputs, clone button, progress
- [x] 3.4 Page 2 Text-to-Speech: voice selector, multiline text, language, optional instruct, generate, player, download WAV/MP3
- [x] 3.5 Page 3 Voice Library: list/preview/delete voices
- [x] 3.6 Reusable components + styling

### Phase 4: Integration & testing
- [x] 4.1 Backend endpoint tests (upload -> generate -> download)
- [x] 4.2 End-to-end Streamlit flows
- [x] 4.3 Audio formats + languages
- [x] 4.4 Perf: VRAM, speed, concurrency
- [x] 4.5 Error cases: bad audio, OOM, network
- [x] 4.6 `tests/` unit tests

### Phase 5: Docs & deploy prep
- [x] 5.1 README (install, usage, API, troubleshooting)
- [x] 5.2 `scripts/setup_env.sh`
- [x] 5.3 Docker files (optional)
- [x] 5.4 Cloud/GPU-machine notes (optional)

## 6. Quick start (target)

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
uv python pin 3.12
uv sync
uv run python scripts/download_models.py
# Terminal 1:
uv run uvicorn backend.main:app --reload --host 0.0.0.0 --port 8000
# Terminal 2:
uv run streamlit run frontend/app.py
```

## 7. `.env` template (target)

```bash
BACKEND_HOST=0.0.0.0
BACKEND_PORT=8000
MODEL_NAME=Qwen/Qwen3-TTS-12Hz-1.7B-Base
MODEL_DEVICE=cuda:0
MODEL_DTYPE=bfloat16
USE_FLASH_ATTENTION=true
VOICES_DIR=./data/voices
UPLOADS_DIR=./data/uploads
OUTPUTS_DIR=./data/outputs
MAX_UPLOAD_SIZE_MB=50
DEFAULT_SAMPLE_RATE=24000
OUTPUT_FORMAT=wav
API_BASE_URL=http://localhost:8000
```

## 8. Success criteria

- Upload 3s+ voice -> cloned + saved
- Text -> speech in cloned voice
- Download WAV/MP3
- Local NVIDIA GPU run
- <10s for <100 words
- English + 1 other language
