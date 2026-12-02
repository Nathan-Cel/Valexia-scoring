#!/usr/bin/env bash
# Lance l'interface locale VALEXIA : bash app/run.sh   (port : PORT=8000 par défaut)
set -euo pipefail
cd "$(dirname "$0")/.."

PY=.venv/bin/python
if [ ! -x "$PY" ]; then
  echo "Environnement Python absent. Créez-le d'abord :  python3 -m venv .venv && .venv/bin/pip install -r requirements.txt" >&2
  exit 1
fi
"$PY" -c "import fastapi, uvicorn, multipart, rapidfuzz, openai, reportlab" 2>/dev/null || "$PY" -m pip install -q -r requirements.txt
command -v pdftotext >/dev/null || echo "Attention : pdftotext est introuvable (sudo apt install poppler-utils). Aucun PDF ne pourra être lu." >&2

# Reconstruit l'interface si elle n'a jamais été construite ou si ses sources ont changé.
DIST=app/frontend/dist/index.html
if [ ! -f "$DIST" ] || [ -n "$(find app/frontend/src app/frontend/index.html app/frontend/package.json -newer "$DIST" -print -quit)" ]; then
  if ! command -v npm >/dev/null; then
    echo "Node.js (npm) est nécessaire pour construire l'interface." >&2
    exit 1
  fi
  (cd app/frontend && { [ -d node_modules ] || npm install; } && npm run build)
fi

PORT="${PORT:-8000}"
echo "VALEXIA : http://localhost:$PORT   (Ctrl+C pour arrêter)"
(sleep 1.5; xdg-open "http://localhost:$PORT" >/dev/null 2>&1 || true) &
exec "$PY" -m uvicorn app.backend.main:app --port "$PORT"
