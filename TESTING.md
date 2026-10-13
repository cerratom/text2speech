# Testing guide

## Run everything

```bash
uv sync --extra dev
uv run pytest tests/ -v
uv run ruff check backend tests scripts frontend
```

Current state: **23 tests, all passing, lint clean.**

## Suite layout

| File | What it covers |
|------|----------------|
| `tests/test_backend.py` | Unit-ish API tests: health, voice list, upload + delete round-trip, short-audio rejection, unknown-voice 404, missing download 404 |
| `tests/test_integration.py` | Full chain over the real HTTP stack with the **model mocked**: upload → list → sample → generate → download → outputs list → delete. Format matrix (WAV/MP3/FLAC/OGG accepted, normalized to 16 kHz mono WAV). Error cases: `.txt` upload → 400, blank transcript → 400/422, empty text → 422, unknown voice → 404, bad IDs, missing resources |
| `tests/test_frontend.py` | Streamlit `api_client` against `httpx.MockTransport` (all 7 functions + error surfacing) and page-presence check |

The model boundary is mocked at `TTSService.generate` — everything else (routing,
validation, storage, file serving) runs for real. Synthetic tones
(`backend.utils.audio.make_test_tone`) stand in for microphone audio.

## Live end-to-end (no GPU needed)

```bash
uv run uvicorn backend.main:app --host 127.0.0.1 --port 8000 &
uv run python -c "from backend.utils.audio import make_test_tone; make_test_tone('/tmp/ref.wav', duration_s=4.0)"
curl -X POST http://127.0.0.1:8000/api/voices/upload \
  -F "file=@/tmp/ref.wav;type=audio/wav" -F "name=E2E" \
  -F "language=English" -F "ref_text=hello world end to end test"
# → 200, normalized to 16000 Hz mono. Then:
curl http://127.0.0.1:8000/api/voices                      # list
curl -o sample.wav http://127.0.0.1:8000/api/voices/<id>/sample
```

Measured on CPU container: health ~0.03 s, upload+normalize ~0.6 s.

## GPU-machine checklist (deferred — needs CUDA + ~4 GB download)

Run these on the inference machine before calling it done:

- [ ] `uv run python scripts/download_models.py` succeeds (1.7B-Base + tokenizer)
- [ ] `uv run python -c "import torch; print(torch.cuda.is_available())"` → `True`
- [ ] Real inference: upload a real 3–10 s voice + transcript, generate <100 words,
      confirm output sounds like the reference and latency is **<10 s** after warmup
- [ ] Second language (e.g. German/French/Spanish) generation works
- [ ] `nvidia-smi` during generation: VRAM within budget (1.7B ≈ 4–6 GB, 0.6B ≈ 2–3 GB)
- [ ] 2–3 sequential generations reuse the cached prompt (no re-encoding in logs)
- [ ] Streamlit flow: clone → generate → play → download, on the real stack
- [ ] Optional: `flash-attn` install + `USE_FLASH_ATTENTION=true` smoke test
