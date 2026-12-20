#!/usr/bin/env bash
set -euo pipefail
umask 077
cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.."
root=$PWD
state=$(realpath -m "${NEXUS_STAGING_DIR:-$root/.env.private-staging/package}")
python=$root/.venv/bin/python
export NEXUS_STAGING_DIR="$state"

case ${1:-} in
  prepare|serve)
    mkdir -p -- "$state"
    exec 9>"$state/lifecycle.lock"
    flock -n 9 || { echo 'Staging is already preparing or running for this data directory.' >&2; exit 1; }
    ;;
  verify)
    exec "$python" -m staging.verify "${2:-3}"
    ;;
  *) echo 'Usage: bash staging/staging.sh {prepare|serve|verify [concurrent-pairs]}' >&2; exit 2 ;;
esac

export NEXUS_DB_PATH="$state/data/factory_inventory.db" NEXUS_MEM0_PATH="$state/memory"
export LANGCHAIN_TRACING_V2=false LANGSMITH_TRACING=false MEM0_TELEMETRY=false

if [[ $1 == prepare ]]; then
  if [[ ! -s $state/password ]]; then openssl rand -hex 24 >"$state/password"; fi
  if [[ ! -s $state/namespace ]]; then printf 'nexus-giga-staging-%s\n' "$(openssl rand -hex 8)" >"$state/namespace"; fi
  if [[ ! -s $state/cert.pem || ! -s $state/key.pem ]]; then
    openssl req -x509 -newkey rsa:2048 -nodes -days 90 -keyout "$state/key.pem" -out "$state/cert.pem" \
      -subj /CN=localhost -addext 'subjectAltName=DNS:localhost,IP:127.0.0.1'
  fi
fi

export PINECONE_NAMESPACE
PINECONE_NAMESPACE=$(cat "$state/namespace")

if [[ $1 == prepare ]]; then
  uv sync --locked --python 3.12
  (cd -- "$state" && PYTHONPATH="$root" "$python" -m scripts.init_db)
  "$python" -m backend.memory.memory_manager
  "$python" -m backend.rag.ingest
  (
    cd frontend
    npm ci --no-audit --no-fund --prefer-offline
    NEXT_PUBLIC_API_URL=https://127.0.0.1:8443 NEXT_TELEMETRY_DISABLED=1 npm run build
    release=$(mktemp -d "$state/frontend.XXXXXX")
    cp -a .next/standalone/. "$release/"
    cp -a .next/static "$release/.next/"
    cp -a public "$release/"
    ln -sfn "${release##*/}" "$state/frontend"
  )
  echo "Prepared staging data and frontend in $state"
  exit 0
fi

for file in cert.pem key.pem password data/factory_inventory.db frontend/server.js; do
  if [[ ! -s $state/$file ]]; then
    echo "Missing staging file $file. Run prepare first." >&2
    exit 1
  fi
done
"$python" - <<'PY'
import socket

for port in (3001, 5001, 8001, 8443):
    with socket.socket() as probe:
        probe.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        try:
            probe.bind(("127.0.0.1", port))
        except OSError as error:
            raise SystemExit(f"Staging requires free local port {port}: {error}") from error
PY

pids=()
cleanup() {
  for pid in "${pids[@]}"; do kill -TERM -- "-$pid" 2>/dev/null || true; done
  for pid in "${pids[@]}"; do wait "$pid" 2>/dev/null || true; done
}
trap cleanup EXIT
trap 'exit 130' INT
trap 'exit 143' TERM

PORT=5001 NEXUS_API_HOST=127.0.0.1 NEXUS_FRONTEND_ORIGINS=https://127.0.0.1:8443 \
  setsid bash ./start_backend.sh >>"$state/backend.log" 2>&1 &
pids+=("$!")
HOSTNAME=127.0.0.1 PORT=3001 setsid node "$state/frontend/server.js" >>"$state/frontend.log" 2>&1 &
pids+=("$!")
setsid node staging/proxy.cjs >>"$state/proxy.log" 2>&1 &
pids+=("$!")
echo "Starting staging at https://127.0.0.1:8443/ (logs in $state)"
wait -n "${pids[@]}"
