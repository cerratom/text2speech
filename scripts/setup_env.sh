#!/usr/bin/env bash
# Environment setup for text2speech (uses uv)
set -euo pipefail

if ! command -v uv >/dev/null 2>&1; then
  echo "Installing uv..."
  curl -LsSf https://astral.sh/uv/install.sh | sh
  export PATH="$HOME/.local/bin:$PATH"
fi

uv python pin 3.12
uv sync

if [ ! -f .env ] && [ -f .env.example ]; then
  cp .env.example .env
  echo "Created .env from .env.example"
fi

echo "Setup complete. Verify GPU with:"
echo '  uv run python -c "import torch; print(torch.cuda.is_available())"'
