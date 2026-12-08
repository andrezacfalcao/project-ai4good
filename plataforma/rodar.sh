#!/usr/bin/env bash
set -euo pipefail
PLATFORM_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
if [[ ! -x "$PLATFORM_DIR/.venv/bin/python" || ! -f "$PLATFORM_DIR/frontend/dist/index.html" ]]; then
  echo "Prepare as dependências e compile o React conforme plataforma/README.md."
  exit 1
fi
exec "$PLATFORM_DIR/.venv/bin/python" -m uvicorn backend.app:app --app-dir "$PLATFORM_DIR" --host 127.0.0.1 --port "${MATH_TRACE_PORT:-8000}"
