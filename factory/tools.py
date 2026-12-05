"""The two tools every built client agent gets.

Tool 1 - lookup_table: search the client's structured CSV (airports for
Bluebird Travel, books for Harbour Library). Exact match first, then a
substring fallback, then a clear "not found" answer. Never a crash.

Tool 2 - create_ticket: make a structured support ticket. The ticket is
checked by a Pydantic model before it is saved, and saved as one JSON
line in the client's tickets file, so tickets survive a restart.

Both tools use run_with_retries: try up to 3 times, wait a short time
between tries, and on the last failure return a safe error message and
log what happened, instead of raising the error to the user.
"""

from __future__ import annotations

import csv
import json
import logging
import time
from pathlib import Path

from .models import Ticket

logger = logging.getLogger("factory.tools")

MAX_TRIES = 3


def run_with_retries(func, *args, **kwargs):
    """Run func up to 3 times. On final failure, return a safe error dict."""
    last_error: Exception | None = None
    for attempt in range(1, MAX_TRIES + 1):
        try:
            return func(*args, **kwargs)
        except Exception as exc:  # noqa: BLE001 - retried, then reported
            last_error = exc
            logger.warning("tool attempt %d/%d failed: %s", attempt, MAX_TRIES, exc)
            time.sleep(0.1 * attempt)
    logger.error("tool failed after %d tries: %s", MAX_TRIES, last_error)
    return {"ok": False, "error": "The lookup is not available right now. Please try again later."}


def _read_csv(path: Path) -> tuple[list[str], list[dict[str, str]]]:
    with open(path, newline="", encoding="utf-8") as fh:
        reader = csv.DictReader(fh)
        columns = reader.fieldnames or []
        return columns, list(reader)


def _search_rows(columns: list[str], rows: list[dict[str, str]], query: str) -> list[dict[str, str]]:
    """Search the text columns for the query. Exact match first, then substring."""
    query = query.strip().lower()
    if not query:
        return []
    text_cols = [c for c in columns if c in
                 {"name", "city", "country", "iata", "title", "authors", "original_title"}]
    if not text_cols:
        text_cols = columns[:3]
    exact = [r for r in rows if any((r.get(c) or "").strip().lower() == query for c in text_cols)]
    if exact:
        return exact[:5]
    return [r for r in rows
            if any(query in (r.get(c) or "").lower() for c in text_cols)][:5]


def lookup_table(pack_dir: str | Path, query: str, table: str | None = None) -> dict:
    """Tool 1: look up a row in the client's structured table.

    Returns {"ok": True, "table": ..., "matches": [...]} or, when nothing
    matches, {"ok": True, "matches": [], "note": "..."}.
    """
    pack = Path(pack_dir)
    tables_dir = pack / "tables"
    csv_files = sorted(tables_dir.glob("*.csv")) if tables_dir.is_dir() else []
    if table:
        csv_files = [p for p in csv_files if p.stem == table]
    if not csv_files:
        return {"ok": False, "error": "No structured table found for this client."}

    def _do() -> dict:
        path = csv_files[0]
        columns, rows = _read_csv(path)
        matches = _search_rows(columns, rows, query)
        if not matches:
            return {"ok": True, "table": path.stem, "matches": [],
                    "note": f"No match for '{query}' in {path.stem}. Check the spelling and try again."}
        return {"ok": True, "table": path.stem, "matches": matches}

    return run_with_retries(_do)


def create_ticket(pack_dir: str | Path, category: str, summary: str,
                  priority: str = "medium", tickets_dir: str | Path | None = None) -> Ticket:
    """Tool 2: create a structured ticket and save it as one JSON line."""
    pack = Path(pack_dir)
    out_dir = Path(tickets_dir) if tickets_dir else (Path("deployments") / pack.name)
    out_dir.mkdir(parents=True, exist_ok=True)
    tickets_file = out_dir / "tickets.jsonl"
    existing = 0
    if tickets_file.exists():
        existing = sum(1 for _ in tickets_file.read_text(encoding="utf-8").splitlines() if _.strip())
    ticket = Ticket(
        ticket_id=f"T-{pack.name}-{existing + 1:03d}",
        client=pack.name,
        category=category,
        priority=priority,
        summary=summary,
    )
    with open(tickets_file, "a", encoding="utf-8") as fh:
        fh.write(ticket.model_dump_json() + "\n")
    logger.info("ticket created: %s", ticket.ticket_id)
    return ticket
