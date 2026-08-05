"""Idempotent migration for databases created by the Streamlit version.

The old `runs` table had only (id, kind, config, created_at). This adds the
status/progress/prompt columns and backfills prompt data from config JSON so
historical runs show up in the new history views. Safe to run repeatedly.
"""

from __future__ import annotations

import json

from . import database as db

NEW_COLUMNS = {
    "status": "TEXT NOT NULL DEFAULT 'completed'",
    "prompt": "TEXT NOT NULL DEFAULT ''",
    "system_prompt": "TEXT",
    "responses_completed": "INTEGER NOT NULL DEFAULT 0",
    "responses_total": "INTEGER NOT NULL DEFAULT 0",
    "error": "TEXT",
    "completed_at": "TEXT",
    # v2: discovery-lab metadata (guided flow tags + what-changed linkage)
    "archetype_id": "TEXT",
    "label": "TEXT",
    "parent_run_id": "INTEGER",
}


def migrate_db() -> None:
    with db._conn() as c:
        existing = {row["name"] for row in c.execute("PRAGMA table_info(runs)")}
        missing = [col for col in NEW_COLUMNS if col not in existing]
        if not missing:
            return
        for col in missing:
            c.execute(f"ALTER TABLE runs ADD COLUMN {col} {NEW_COLUMNS[col]}")
        # backfill prompt/system_prompt from config JSON of pre-migration rows
        for row in c.execute("SELECT id, config FROM runs").fetchall():
            try:
                config = json.loads(row["config"])
            except (json.JSONDecodeError, TypeError):
                continue
            c.execute(
                "UPDATE runs SET prompt=?, system_prompt=?, status='completed' WHERE id=?",
                (config.get("prompt", ""), config.get("system_prompt"), row["id"]))
