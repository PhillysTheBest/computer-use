#!/usr/bin/env bash
# One-command Verified Apply demo (Linux / WSL / macOS).
#
#   bash scripts/demo.sh            # quota check, tunnel, server; then press Start in the dashboard
#   bash scripts/demo.sh --hello    # also run the T2 hello agent against the public test form first
#
# Needs HAI_API_KEY in .env (gitignored). Starts a cloudflared quick tunnel so the H cloud
# browser can reach the local test form, sets PUBLIC_BASE_URL, and serves http://localhost:8000.
set -euo pipefail
cd "$(dirname "$0")/.."
ROOT="$PWD"
PORT="${PORT:-8000}"
HELLO=0
[[ "${1:-}" == "--hello" ]] && HELLO=1

if [[ ! -f .env ]] || ! grep -qE '^HAI_API_KEY=.+' .env && [[ -z "${HAI_API_KEY:-}" ]]; then
  echo "HAI_API_KEY is missing. Put it in $ROOT/.env (cp .env.example .env)." >&2
  exit 1
fi

# 1. Python deps in a local venv.
if [[ ! -x .venv/bin/python ]]; then
  echo "== creating .venv"
  python3 -m venv .venv
fi
PY="$ROOT/.venv/bin/python"
"$PY" -m pip install -q -r server/requirements.txt

# 2. Key check (cheap: GET /sessions/quota).
echo "== checking HAI_API_KEY"
"$PY" server/hello.py --quota

# 3. cloudflared quick tunnel (downloaded into .venv/bin if not installed).
CF="$(command -v cloudflared || true)"
if [[ -z "$CF" ]]; then
  CF="$ROOT/.venv/bin/cloudflared"
  if [[ ! -x "$CF" ]]; then
    case "$(uname -s)-$(uname -m)" in
      Linux-x86_64) asset=cloudflared-linux-amd64 ;;
      Linux-aarch64) asset=cloudflared-linux-arm64 ;;
      *) echo "Install cloudflared (https://developers.cloudflare.com/cloudflare-one/connections/connect-networks/downloads/) and re-run." >&2; exit 1 ;;
    esac
    echo "== downloading cloudflared"
    curl -fsSL -o "$CF" "https://github.com/cloudflare/cloudflared/releases/latest/download/$asset"
    chmod +x "$CF"
  fi
fi

LOG="$(mktemp)"
cleanup() { kill "${CF_PID:-}" "${SRV_PID:-}" 2>/dev/null || true; rm -f "$LOG"; }
trap cleanup EXIT INT TERM

echo "== starting tunnel"
"$CF" tunnel --no-autoupdate --url "http://localhost:$PORT" >"$LOG" 2>&1 &
CF_PID=$!
URL=""
for _ in $(seq 1 60); do
  URL="$(grep -oE 'https://[a-z0-9-]+\.trycloudflare\.com' "$LOG" | head -1 || true)"
  [[ -n "$URL" ]] && break
  sleep 1
done
if [[ -z "$URL" ]]; then
  echo "Tunnel did not come up. cloudflared log:" >&2; cat "$LOG" >&2; exit 1
fi
export PUBLIC_BASE_URL="$URL"
echo "   PUBLIC_BASE_URL=$PUBLIC_BASE_URL"

# 4. Server (dashboard at /, test form at /form/, API at /api/*).
echo "== starting server on :$PORT"
"$PY" -m uvicorn --app-dir server main:app --host 0.0.0.0 --port "$PORT" &
SRV_PID=$!
for _ in $(seq 1 30); do
  curl -fsS "http://localhost:$PORT/form/index.html" >/dev/null 2>&1 && break
  sleep 1
done
# The tunnel can take a few seconds to route after it prints its URL.
for _ in $(seq 1 30); do
  curl -fsS "$PUBLIC_BASE_URL/form/index.html" >/dev/null 2>&1 && break
  sleep 2
done

if [[ "$HELLO" == 1 ]]; then
  echo "== T2 hello run on the public test form"
  "$PY" server/hello.py "$PUBLIC_BASE_URL/form/index.html" || echo "hello run did not finish cleanly (see above)"
fi

cat <<EOF

============================================================
 Verified Apply is running.
   Dashboard:  http://localhost:$PORT/      (press Start)
   Test form:  $PUBLIC_BASE_URL/form/index.html
 Ctrl+C stops the server and the tunnel.
============================================================
EOF
wait "$SRV_PID"
