#!/usr/bin/env bash
# One command to set up (first time) and start the app.
#   ./run.sh          laptop only:  http://127.0.0.1:8000
#   ./run.sh --phone  also gives a private https link + QR code for your phone
set -e
cd "$(dirname "$0")"

# 1. Secrets file: copy the template once; you paste your key into .env yourself.
if [ ! -f .env ]; then
  cp .env.example .env
  echo "Created .env - open it and paste your free Groq key (console.groq.com/keys)."
fi

# 2. Python packages in a private folder (.venv), installed only when needed.
if [ ! -d .venv ]; then python3 -m venv .venv; fi
if [ ! -f .venv/.installed ] || [ backend/requirements.txt -nt .venv/.installed ]; then
  .venv/bin/pip install -q -r backend/requirements.txt && touch .venv/.installed
fi

# 3. Build the React page into frontend/dist (FastAPI serves it).
if [ ! -d frontend/node_modules ]; then (cd frontend && npm install --no-fund --no-audit); fi
(cd frontend && npm run build --silent)

# 4. Rebuild the search index if any note is newer than it.
mkdir -p data/uploads
if [ ! -f backend/index/notes.faiss ] || [ -n "$(find data -type f -newer backend/index/notes.faiss)" ]; then
  .venv/bin/python backend/ingest.py
fi

# 5. Phone mode: a free Cloudflare tunnel gives an https link (phones need https for the mic).
if [ "$1" = "--phone" ]; then
  PIN=$(grep -E '^APP_PIN=' .env | cut -d= -f2- | tr -d '[:space:]')
  if [ ${#PIN} -lt 4 ]; then
    echo "Phone mode makes the app reachable from the internet, so it needs a PIN."
    echo "Open .env and set APP_PIN= to at least 4 digits, then run ./run.sh --phone again."
    exit 1
  fi
  if ! command -v cloudflared >/dev/null; then
    echo "cloudflared is missing. Install it once with:  brew install cloudflared"
    exit 1
  fi
  TUNNEL_LOG=$(mktemp -t tunnel)
  cloudflared tunnel --no-autoupdate --url http://127.0.0.1:8000 >"$TUNNEL_LOG" 2>&1 &
  TUNNEL_PID=$!
  trap 'kill $TUNNEL_PID 2>/dev/null' EXIT   # Ctrl+C also closes the tunnel
  (.venv/bin/python backend/phone_link.py "$TUNNEL_LOG") &
fi

# 6. Start the server (and open the laptop browser).
echo "Laptop: http://127.0.0.1:8000  (Ctrl+C to stop)"
[ -z "$NO_OPEN" ] && (sleep 2 && open http://127.0.0.1:8000) >/dev/null 2>&1 &
.venv/bin/uvicorn main:app --app-dir backend --host 127.0.0.1 --port 8000
