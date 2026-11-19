#!/usr/bin/env bash
# Abre o site do ensaio do sem3 (regra x Qwen x Gemma) em http://localhost:8503.
# Precisa do Ollama ativo, com qwen2.5:1.5b e gemma3:1b instalados.
set -euo pipefail
cd "$(dirname "$0")/../.."
exec env HF_HUB_OFFLINE="${HF_HUB_OFFLINE:-1}" tec/.venv/bin/streamlit run exp/piloto/site_sem3.py --server.port 8503 "$@"
