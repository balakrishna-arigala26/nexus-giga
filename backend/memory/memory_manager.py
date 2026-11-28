import os
from contextlib import contextmanager
from pathlib import Path

from dotenv import load_dotenv
from filelock import FileLock

DATA_DIR = Path(__file__).resolve().parents[2] / "data"
MAINTENANCE_USER = "nexus_maintenance_system"


@contextmanager
def maintenance_memory():
    path = Path(os.getenv("NEXUS_MEM0_PATH", DATA_DIR / "maintenance_memory")).resolve()
    path.mkdir(parents=True, exist_ok=True)
    os.environ.setdefault("MEM0_DIR", str(path))
    os.environ.setdefault("MEM0_TELEMETRY", "false")

    from mem0 import Memory

    # Embedded Qdrant allows one open client per path. Release it after each use
    # so a seed run and concurrent MCP requests can access the same store.
    with FileLock(path / "memory.lock", timeout=30):
        memory = Memory.from_config({
            "history_db_path": str(path / "history.db"),
            "vector_store": {
                "provider": "qdrant",
                "config": {
                    "path": str(path / "vectors"),
                    "collection_name": "maintenance_tickets",
                },
            },
            "embedder": {
                "provider": "openai",
                "config": {"model": "text-embedding-3-small"},
            },
            "llm": {"provider": "openai", "config": {"model": "gpt-4o-mini"}},
        })
        try:
            yield memory
        finally:
            memory.vector_store.client.close()
            memory.close()


def search_maintenance_history(machine_id: str, issue: str) -> list[dict]:
    filters = {"user_id": MAINTENANCE_USER, "machine_id": machine_id}
    with maintenance_memory() as memory:
        if issue:
            results = memory.search(f"{machine_id} {issue}", filters=filters, top_k=5)
        else:
            results = memory.get_all(filters=filters, top_k=5)
    return [
        {"ticket": item["metadata"]["ticket"], "text": item["memory"]}
        for item in results["results"]
    ]


def seed_historical_memory():
    tickets = [
        ("V-101", "882", "V-101 Vacuum Gripper experienced ERR-V101-01 on 2026-03-15. "
         "Resolved by replacing the worn polyurethane suction pad."),
        ("V-101", "904", "V-101 Vacuum Gripper reported low pressure on 2026-04-02. "
         "Diagnostics revealed a clogged intake filter. Cleansed with compressed air."),
        ("M-204", "1204", "M-204 Conveyor Motor displayed WARN-M204-TEMP on 2025-11-02. "
         "Technicians found lint blocking the rear cooling-air inlet screen. They cleaned the "
         "screen and confirmed that the warning cleared during a supervised run."),
        ("M-204", "1217", "M-204 Conveyor Motor ran hot and drew more current than usual on 2025-09-18. "
         "Technicians found the conveyor belt rubbing against a side guide. They corrected "
         "the belt tracking and confirmed that current and temperature returned to baseline."),
    ]
    with maintenance_memory() as memory:
        for machine_id, ticket, text in tickets:
            metadata = {"machine_id": machine_id, "ticket": ticket}
            saved = memory.get_all(filters={"user_id": MAINTENANCE_USER, **metadata}, top_k=1)
            if not saved["results"]:
                memory.add(text, user_id=MAINTENANCE_USER, metadata=metadata, infer=False)
                print(f"Stored maintenance ticket #{ticket}.")


if __name__ == "__main__":
    load_dotenv(DATA_DIR.parent / ".env")
    seed_historical_memory()
