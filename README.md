# text2speech 🎙️

Voice-cloning text-to-speech app: upload a short voice sample (3s minimum, 8–10s optimum),
clone the voice with **Qwen3-TTS**, type a script, generate speech, download the audio.

- **Frontend:** Streamlit (`frontend/`)
- **Backend:** FastAPI REST API (`backend/`)
- **TTS engine:** Qwen3-TTS Base model — rapid voice cloning from 3s, best with 8–10s (`qwen-tts` package)
- **Environment manager:** [uv](https://docs.astral.sh/uv/) (required)
- **Target machine:** local Linux box with NVIDIA GPU (CUDA). CPU fallback works but is slow.

See [`PLAN.md`](PLAN.md) for the original project plan and [`TESTING.md`](TESTING.md) for the test suite.

## Features

- 🎤 Upload a voice sample (WAV/MP3/M4A/FLAC/OGG/OPUS, 8–10s optimum, 3s minimum) + exact transcript → cloned voice profile
- 📝 Pick a cloned voice, enter a script (up to 5000 chars), choose 1 of 10 languages → speech
- 🔊 In-browser playback + ⬇️ WAV download
- 📚 Voice library: preview and delete cloned voices
- ⚡ Voice-clone prompts are cached per voice, so repeat generations skip re-encoding
- 🔌 Split frontend/backend: the API can later run on a separate GPU inference machine

## Prerequisites

- Linux with Python 3.12 (managed automatically by `uv`)
- `uv` package manager
- NVIDIA GPU with CUDA 12.x driver + **4–6 GB free VRAM** for the 1.7B model
  (or **2–3 GB** for the lighter `Qwen/Qwen3-TTS-12Hz-0.6B-Base`)
- ~10 GB free disk (model weights + audio)
- Optional, recommended on GPU: `flash-attn` for lower memory / faster inference

## Quick start

```bash
# 1. Install uv (if needed)
curl -LsSf https://astral.sh/uv/install.sh | sh

# 2. Set up the environment (or run ./scripts/setup_env.sh)
uv python pin 3.12
uv sync
cp -n .env.example .env   # adjust MODEL_NAME / MODEL_DEVICE if needed

# 3. Pre-download model weights (~4 GB, GPU machine)
uv run python scripts/download_models.py

# 4. Terminal 1 — backend
uv run uvicorn backend.main:app --reload --host 0.0.0.0 --port 8000

# 5. Terminal 2 — frontend
uv run streamlit run frontend/app.py
```

Open http://localhost:8501. API docs at http://localhost:8000/docs.

## Usage

1. **🎤 Voice Cloning** — upload an 8–10s clip of clear speech (3s minimum), give the voice a name,
   pick the reference language, and paste the **exact transcript** of the clip
   (Qwen3-TTS needs it for cloning). Click *Clone voice*.
2. **📝 Text to Speech** — select the cloned voice, type/paste the script, pick the output
   language, click *Generate speech*. First generation loads the model (tens of seconds);
   later ones are fast. Play back and download the WAV.
3. **📚 Voice Library** — preview saved voices and delete the ones you don't need.

Tips for best cloning quality: 8–10 s of clean speech (3 s minimum), single speaker,
no background noise/music, exact transcript, and matching reference/output language.

## API reference

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/api/health` | Status, model, device, CUDA, loaded flag |
| `POST` | `/api/voices/upload` | Multipart: `file`, `name`, `language`, `ref_text` → voice profile |
| `GET` | `/api/voices` | List cloned voices |
| `GET` | `/api/voices/{id}/sample` | Download normalized reference WAV |
| `DELETE` | `/api/voices/{id}` | Delete voice (+ cached prompt) |
| `POST` | `/api/tts/generate` | JSON `{voice_id, text, language}` → audio metadata |
| `GET` | `/api/tts/{id}/download` | Download generated WAV |
| `GET` | `/api/tts/outputs/list` | List generated files |

## Configuration (`.env`)

| Variable | Default | Purpose |
|----------|---------|---------|
| `MODEL_NAME` | `Qwen/Qwen3-TTS-12Hz-1.7B-Base` | Cloning model (use `...-0.6B-Base` for low VRAM) |
| `MODEL_DEVICE` | `cuda:0` | Falls back to `cpu` automatically if no CUDA |
| `MODEL_DTYPE` | `bfloat16` | `bfloat16` / `float16` / `float32` |
| `USE_FLASH_ATTENTION` | `true` | `flash_attention_2` on CUDA (needs `flash-attn` installed) |
| `VOICES_DIR` / `UPLOADS_DIR` / `OUTPUTS_DIR` | `./data/...` | Storage locations |
| `MAX_UPLOAD_SIZE_MB` | `50` | Upload limit |
| `API_BASE_URL` | `http://localhost:8000` | Backend URL used by Streamlit |

## Project structure

```
backend/    FastAPI app (config, models, services, api routes, utils)
frontend/   Streamlit app (app.py, pages/, components/, utils/api_client.py)
scripts/    setup_env.sh, download_models.py, test_tts.py
tests/      test_backend.py, test_integration.py, test_frontend.py
docker/     Dockerfiles + docker-compose.yml (GPU deployment)
data/       voices/, uploads/, outputs/ (gitignored contents)
models/     optional local model dir (gitignored)
```

## Testing

```bash
uv sync --extra dev
uv run pytest tests/ -v
uv run ruff check backend tests scripts frontend
```

Details and the GPU-machine checklist: [`TESTING.md`](TESTING.md).

## Docker (GPU machine)

```bash
cd docker
docker compose up --build
```

Backend on `:8000` (with GPU), frontend on `:8501`. Models download on first run
(or bake them in by running `download_models.py` during build).
Requires the [NVIDIA Container Toolkit](https://docs.nvidia.com/datacenter/cloud-native/container-toolkit/).
`docker/` files were authored without a local Docker daemon — validate with
`docker compose config` on the target machine.

## Troubleshooting

| Symptom | Fix |
|---------|-----|
| `cuda_available: false` | No GPU visible — install NVIDIA driver + CUDA toolkit; check `nvidia-smi` |
| CUDA out of memory | Switch to `MODEL_NAME=Qwen/Qwen3-TTS-12Hz-0.6B-Base`, close other GPU apps |
| `flash-attn is not installed` warning | Optional speedup: `uv pip install flash-attn --no-build-isolation` (needs CUDA build tools) |
| Upload rejected: "too short" | Reference must be ≥ 3 s of decodable audio |
| Frontend "Backend unreachable" | Start backend first; check `API_BASE_URL` in `.env` |
| First generation is slow | Expected — model weights load once, then stay cached |
| `address already in use` | Another process owns the port (`ss -tlnp`); pick a free `--port` |

## Roadmap

- Remote inference host (point `API_BASE_URL` at the GPU box; add auth)
- MP3 export, batch script processing, CustomVoice/VoiceDesign modes
- llama.cpp/GGUF path for LM-Studio-style serving (Qwen3-TTS GGUF variants exist)
