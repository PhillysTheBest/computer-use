#!/usr/bin/env bash
# Run the local demo and expose the test form to the H cloud browser.
set -euo pipefail
cd "$(dirname "$0")/.."

python=${PYTHON:-python}
port=${VERIFIED_APPLY_PORT:-8000}
origin="http://127.0.0.1:$port"
if curl --silent --output /dev/null --max-time 2 "$origin"; then
  echo "Port $port already has an HTTP server. Set VERIFIED_APPLY_PORT to use another port." >&2
  exit 1
fi

tunnel_log=$(mktemp)
tunnel_pid=
server_pid=
cleanup() {
  if [[ -n "$server_pid" ]]; then kill "$server_pid" 2>/dev/null || true; fi
  if [[ -n "$tunnel_pid" ]]; then kill "$tunnel_pid" 2>/dev/null || true; fi
  wait 2>/dev/null || true
  rm -f -- "$tunnel_log"
}
trap cleanup EXIT
trap 'exit 130' INT
trap 'exit 143' TERM

cloudflared tunnel --url "$origin" >"$tunnel_log" 2>&1 &
tunnel_pid=$!
PUBLIC_BASE_URL=
for ((attempt=0; attempt<45; attempt++)); do
  PUBLIC_BASE_URL=$(grep -m1 -oE 'https://[a-z0-9-]+\.trycloudflare\.com' "$tunnel_log" || true)
  if [[ -n "$PUBLIC_BASE_URL" ]]; then break; fi
  if ! kill -0 "$tunnel_pid" 2>/dev/null; then break; fi
  sleep 1
done
if [[ -z "$PUBLIC_BASE_URL" ]]; then
  cat "$tunnel_log" >&2
  echo "Cloudflare did not provide a tunnel URL" >&2
  exit 1
fi
export PUBLIC_BASE_URL

"$python" - <<'PY'
import os
from pathlib import Path
from tempfile import NamedTemporaryFile

env = Path(".env")
existing = env.read_text(encoding="utf-8").splitlines() if env.exists() else []
lines = [line for line in existing if line.partition("=")[0].strip() != "PUBLIC_BASE_URL"]
lines.append("PUBLIC_BASE_URL=" + os.environ["PUBLIC_BASE_URL"])
with NamedTemporaryFile(mode="w", encoding="utf-8", dir=".", prefix=".env.", delete=False) as temp:
    temp.write("\n".join(lines) + "\n")
try:
    Path(temp.name).replace(env)
finally:
    Path(temp.name).unlink(missing_ok=True)
PY

echo "Dashboard $origin"
echo "Public test form $PUBLIC_BASE_URL/form/index.html"
"$python" -m uvicorn server.main:app --host 127.0.0.1 --port "$port" &
server_pid=$!
# Exit if either half of the demo stops.
while kill -0 "$server_pid" 2>/dev/null && kill -0 "$tunnel_pid" 2>/dev/null; do
  sleep 1
done
if ! kill -0 "$server_pid" 2>/dev/null; then
  wait "$server_pid"
else
  wait "$tunnel_pid"
fi
