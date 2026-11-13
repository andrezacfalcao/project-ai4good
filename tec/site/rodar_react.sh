#!/usr/bin/env bash
# Abre a interface React do Atlas do Erro em http://localhost:8502.
set -euo pipefail
cd "$(dirname "$0")/../.."
exec env HF_HUB_OFFLINE="${HF_HUB_OFFLINE:-1}" tec/.venv/bin/python tec/site/servidor_react.py "$@"
