"""Exercise the private HTTPS package with seeded data and real provider calls."""

from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager, closing
import json
import os
from pathlib import Path
import re
import socket
import sqlite3
import ssl
import subprocess
import sys
from threading import Barrier
import time

from dotenv import load_dotenv
import httpx

from backend.memory.memory_manager import search_maintenance_history
from backend.tests.test_demo_reports import DemoReportChecks, M204_QUERY, V101_QUERY

ROOT = Path(__file__).resolve().parents[1]
ORIGIN = "https://127.0.0.1:8443"
CASES = (
    ("V-101", V101_QUERY, DemoReportChecks.assert_v101_report, {"882", "904"}),
    ("M-204", M204_QUERY, DemoReportChecks.assert_m204_report, {"1204", "1217"}),
)


@contextmanager
def running_staging(client, anonymous):
    for port in (3001, 5001, 8001, 8443):
        with socket.socket() as probe:
            if probe.connect_ex(("127.0.0.1", port)) == 0:
                raise RuntimeError(f"Stop the running service on port {port} before verifying staging")

    process = subprocess.Popen(["bash", "staging/staging.sh", "serve"], cwd=ROOT)
    try:
        with httpx.Client(trust_env=False) as backend:
            for _ in range(60):
                if process.poll() is not None:
                    break
                try:
                    front = client.get(ORIGIN, timeout=2)
                    ready = backend.get("http://127.0.0.1:5001/openapi.json", timeout=2)
                    if front.status_code == ready.status_code == 200:
                        break
                except httpx.TransportError:
                    pass
                time.sleep(1)
            else:
                raise RuntimeError("Private staging did not become ready in 60 attempts")
            if process.poll() is not None:
                raise RuntimeError(f"Private staging exited with status {process.returncode}")

        assert "A2A Diagnostic Console" in front.text
        assert anonymous.get(ORIGIN).status_code == 401
        assert anonymous.post(f"{ORIGIN}/api/diagnose", json={"query": V101_QUERY}).status_code == 401
        asset = re.search(r'<script[^>]+src="(/_next/static/[^"]+)"', front.text)
        assert asset, "The staging console did not reference its built JavaScript"
        client.get(ORIGIN + asset[1]).raise_for_status()
        print("HTTPS console and JavaScript served; anonymous console and API requests returned 401")
        yield
    finally:
        if process.poll() is None:
            process.terminate()
        process.wait(timeout=30)


def snapshot(state):
    uri = (state / "data/factory_inventory.db").as_uri() + "?mode=ro"
    with closing(sqlite3.connect(uri, uri=True)) as db:
        equipment = tuple(db.execute("SELECT * FROM equipment ORDER BY id"))
    history = {}
    for asset, _, _, expected_tickets in CASES:
        assert any(row[0] == asset for row in equipment), f"Missing SQLite record for {asset}"
        records = search_maintenance_history(asset, "")
        assert {record["ticket"] for record in records} == expected_tickets
        history[asset] = sorted(records, key=lambda record: record["ticket"])
    return equipment, history


def report(client, case, barrier=None):
    asset, query, check, _ = case
    chunks = []
    processing = completed = None
    if barrier is not None:
        barrier.wait(timeout=10)
    started = time.monotonic()
    with client.stream("POST", f"{ORIGIN}/api/diagnose", json={"query": query}) as response:
        response.raise_for_status()
        assert response.headers["content-type"].split(";")[0] == "text/event-stream"
        for line in response.iter_lines():
            if not line.startswith("data: "):
                continue
            event = json.loads(line[6:])
            if event["status"] == "error":
                raise RuntimeError(f"{asset}: {event['message']}")
            if event["status"] == "processing":
                processing = time.monotonic()
            elif event["status"] == "chunk":
                chunks.append(event["text"])
            elif event["status"] == "complete":
                completed = time.monotonic()
                break
    assert processing is not None and completed is not None and chunks, f"Incomplete stream for {asset}"
    check(DemoReportChecks(), "".join(chunks))
    print(f"{asset} HTTPS POST {response.status_code}, {len(chunks)} chunks, complete in {completed-started:.1f}s")
    return processing, completed


def main(pairs):
    if pairs < 1:
        raise SystemExit("Specify at least one concurrent pair")
    state = Path(os.environ["NEXUS_STAGING_DIR"])
    load_dotenv(ROOT / ".env")
    os.environ["NEXUS_MEM0_PATH"] = str(state / "memory")
    os.environ["MEM0_TELEMETRY"] = "false"
    os.environ["LANGCHAIN_TRACING_V2"] = os.environ["LANGSMITH_TRACING"] = "false"
    tls = ssl.create_default_context(cafile=str(state / "cert.pem"))
    auth = ("staging", (state / "password").read_text().strip())
    options = dict(verify=tls, trust_env=False, timeout=httpx.Timeout(150, connect=5))

    with httpx.Client(auth=auth, **options) as client, httpx.Client(**options) as anonymous:
        with running_staging(client, anonymous):
            before = snapshot(state)
            for case in CASES:
                report(client, case)

        with running_staging(client, anonymous), ThreadPoolExecutor(max_workers=2) as pool:
            assert snapshot(state) == before, "SQLite equipment or Mem0 tickets changed after restart"
            print("SQLite equipment and Mem0 tickets survived restart without reseeding")
            for pair in range(1, pairs + 1):
                barrier = Barrier(2)
                jobs = [pool.submit(report, client, case, barrier) for case in CASES]
                windows = [job.result() for job in jobs]
                overlap = min(end for _, end in windows) - max(begin for begin, _ in windows)
                assert overlap > 0, "Both reports must be in progress at the same time"
                print(f"Concurrent pair {pair}/{pairs} completed with {overlap:.1f}s overlap")


if __name__ == "__main__":
    main(int(sys.argv[1]))
