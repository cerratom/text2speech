"""Smoke test: verify TTS dependencies import correctly.

Full model inference test (downloads ~4GB) is done via scripts/download_models.py
in Phase 2. Run with: uv run python scripts/test_tts.py
"""

import sys


def main() -> int:
    import fastapi
    import qwen_tts
    import streamlit
    import torch

    print(f"python: {sys.version.split()[0]}")
    print(f"torch: {torch.__version__}, cuda_available: {torch.cuda.is_available()}")
    print(f"fastapi: {fastapi.__version__}, streamlit: {streamlit.__version__}")
    print(f"qwen_tts: {qwen_tts.__file__}")
    print("SMOKE TEST PASSED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
