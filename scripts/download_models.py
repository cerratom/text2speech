"""Pre-download Qwen3-TTS model weights (avoids first-request latency).

Run with: uv run python scripts/download_models.py
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from backend.config import get_settings
from backend.utils.logger import get_logger

logger = get_logger(__name__)


def main() -> int:
    from huggingface_hub import snapshot_download

    settings = get_settings()
    for repo_id in (settings.model_name, "Qwen/Qwen3-TTS-Tokenizer-12Hz"):
        logger.info("Downloading %s ...", repo_id)
        path = snapshot_download(repo_id=repo_id)
        logger.info("%s -> %s", repo_id, path)
    logger.info("Done.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
