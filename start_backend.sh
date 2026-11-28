#!/usr/bin/env bash
set -euo pipefail
cd -- "$(dirname -- "${BASH_SOURCE[0]}")"

uv sync --locked --python 3.12
python=.venv/bin/python

"$python" backend/api/a2a_server.py &
a2a_pid=$!
trap 'kill "$a2a_pid" 2>/dev/null || true; wait "$a2a_pid" 2>/dev/null || true' EXIT
trap 'exit 130' INT
trap 'exit 143' TERM

# Wait for the A2A card, which is created after the MCP tools are discovered.
for ((attempt = 0; attempt < 60; attempt++)); do
  if curl --noproxy '*' --fail --silent --max-time 1 \
    http://127.0.0.1:8001/.well-known/agent-card.json >/dev/null; then
    NEXUS_API_HOST="${NEXUS_API_HOST:-127.0.0.1}" "$python" backend/api/main.py
    exit
  fi
  if ! kill -0 "$a2a_pid" 2>/dev/null; then
    echo 'The A2A server exited before it was ready.' >&2
    exit 1
  fi
  sleep 1
done

echo 'Timed out waiting for the A2A server.' >&2
exit 1
