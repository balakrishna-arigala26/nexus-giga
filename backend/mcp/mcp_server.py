import logging
import os
import sqlite3
from contextlib import closing
from pathlib import Path

from fastmcp import FastMCP
from fastmcp.exceptions import ToolError

from backend.memory.memory_manager import search_maintenance_history
from backend.rag.ingest import search_manuals

DATA_DIR = Path(__file__).resolve().parents[2] / "data"
logger = logging.getLogger(__name__)
mcp = FastMCP("Nexus_Giga_Tools")


@mcp.tool()
def get_equipment_status(equipment_id: str) -> dict:
    """Read the recorded equipment status and last maintenance from SQLite by ID."""
    path = Path(os.getenv("NEXUS_DB_PATH", DATA_DIR / "factory_inventory.db")).resolve()
    try:
        with closing(sqlite3.connect(f"{path.as_uri()}?mode=ro", uri=True)) as db:
            db.row_factory = sqlite3.Row
            row = db.execute(
                "SELECT id, name, status, last_maintenance FROM equipment WHERE id = ?",
                (equipment_id.strip().upper(),),
            ).fetchone()
    except sqlite3.Error as exc:
        logger.error("SQLite equipment lookup failed: %s", type(exc).__name__)
        raise ToolError("SQLite equipment lookup unavailable") from exc
    return {"source": "SQLite", "equipment": dict(row) if row is not None else None}


@mcp.tool()
def search_technical_manual(query: str, equipment_id: str = "") -> dict:
    """Find PDF passages in Pinecone for a fault, scoped to the supplied equipment ID."""
    try:
        return {"source": "Pinecone", "passages": search_manuals(query.strip(), equipment_id.strip().upper())}
    except Exception as exc:
        logger.error("Pinecone manual lookup failed: %s", type(exc).__name__)
        raise ToolError("Pinecone manual lookup unavailable") from exc


@mcp.tool()
def check_memory_history(machine_id: str, issue: str = "") -> dict:
    """Find Mem0 maintenance tickets for an equipment ID, ranked by the supplied issue."""
    try:
        tickets = search_maintenance_history(machine_id.strip().upper(), issue.strip())
        return {"source": "Mem0", "tickets": tickets}
    except Exception as exc:
        logger.error("Mem0 maintenance lookup failed: %s", type(exc).__name__)
        raise ToolError("Mem0 maintenance lookup unavailable") from exc


if __name__ == "__main__":
    mcp.run(show_banner=False, log_level="INFO")
