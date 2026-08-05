"""SQLite persistence for Fireworks Model Lab (stdlib sqlite3, no ORM).

DB path defaults to model_lab.db (gitignored); override with MODEL_LAB_DB.
Short-lived connections per call — safe under a single uvicorn worker.
"""

from __future__ import annotations

import json
import os
import sqlite3
from typing import Optional

from .schemas import (EvaluationRun, HumanRating, ModelResponse, ScoreResult,
                      TestCase, utcnow)

def db_path() -> str:
    """Resolved per call so tests (and embedders) can repoint MODEL_LAB_DB
    after import time without reloading this module."""
    return os.environ.get("MODEL_LAB_DB", "model_lab.db")


# Back-compat alias for anything importing DB_PATH directly.
DB_PATH = db_path()

SCHEMA = """
CREATE TABLE IF NOT EXISTS test_cases (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL UNIQUE,
    category TEXT NOT NULL DEFAULT 'general',
    user_prompt TEXT NOT NULL,
    system_prompt TEXT,
    expected_answer TEXT,
    required_phrases TEXT NOT NULL DEFAULT '[]',
    forbidden_phrases TEXT NOT NULL DEFAULT '[]',
    json_schema TEXT,
    rubric TEXT,
    min_response_chars INTEGER,
    max_response_chars INTEGER,
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS runs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    kind TEXT NOT NULL,
    config TEXT NOT NULL DEFAULT '{}',
    status TEXT NOT NULL DEFAULT 'pending',
    prompt TEXT NOT NULL DEFAULT '',
    system_prompt TEXT,
    archetype_id TEXT,
    label TEXT,
    parent_run_id INTEGER,
    responses_completed INTEGER NOT NULL DEFAULT 0,
    responses_total INTEGER NOT NULL DEFAULT 0,
    error TEXT,
    completed_at TEXT,
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS responses (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    run_id INTEGER NOT NULL REFERENCES runs(id),
    test_case_id INTEGER REFERENCES test_cases(id),
    model_id TEXT NOT NULL,
    content TEXT,
    reasoning_content TEXT,
    error TEXT,
    latency_s REAL,
    ttft_s REAL,
    prompt_tokens INTEGER,
    completion_tokens INTEGER,
    total_tokens INTEGER,
    finish_reason TEXT,
    retry_count INTEGER NOT NULL DEFAULT 0,
    fireworks_headers TEXT NOT NULL DEFAULT '{}',
    estimated_cost_usd REAL,
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS scores (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    response_id INTEGER NOT NULL REFERENCES responses(id),
    evaluator TEXT NOT NULL,
    score REAL NOT NULL,
    passed INTEGER NOT NULL,
    details TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS human_ratings (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    response_id INTEGER NOT NULL REFERENCES responses(id),
    run_id INTEGER NOT NULL REFERENCES runs(id),
    kind TEXT NOT NULL,
    notes TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL
);
"""


def _conn() -> sqlite3.Connection:
    conn = sqlite3.connect(db_path())
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    with _conn() as c:
        c.executescript(SCHEMA)


# ------------------------------------------------------------ test cases ---

def upsert_test_case(tc: TestCase) -> int:
    row = (
        tc.name, tc.category, tc.user_prompt, tc.system_prompt, tc.expected_answer,
        json.dumps(tc.required_phrases), json.dumps(tc.forbidden_phrases),
        json.dumps(tc.json_schema) if tc.json_schema else None, tc.rubric,
        tc.min_response_chars, tc.max_response_chars, tc.created_at.isoformat(),
    )
    with _conn() as c:
        if tc.id is None:
            cur = c.execute(
                """INSERT INTO test_cases (name, category, user_prompt, system_prompt,
                   expected_answer, required_phrases, forbidden_phrases, json_schema,
                   rubric, min_response_chars, max_response_chars, created_at)
                   VALUES (?,?,?,?,?,?,?,?,?,?,?,?)""", row)
            return cur.lastrowid
        c.execute(
            """UPDATE test_cases SET name=?, category=?, user_prompt=?, system_prompt=?,
               expected_answer=?, required_phrases=?, forbidden_phrases=?, json_schema=?,
               rubric=?, min_response_chars=?, max_response_chars=?, created_at=?
               WHERE id=?""", row + (tc.id,))
        return tc.id


def get_test_case(case_id: int) -> Optional[TestCase]:
    with _conn() as c:
        row = c.execute("SELECT * FROM test_cases WHERE id=?", (case_id,)).fetchone()
    return _row_to_case(row) if row else None


def list_test_cases() -> list[TestCase]:
    with _conn() as c:
        rows = c.execute("SELECT * FROM test_cases ORDER BY category, name").fetchall()
    return [_row_to_case(r) for r in rows]


def delete_test_case(case_id: int) -> None:
    with _conn() as c:
        c.execute("DELETE FROM test_cases WHERE id=?", (case_id,))


def _row_to_case(r: sqlite3.Row) -> TestCase:
    return TestCase(
        id=r["id"], name=r["name"], category=r["category"],
        user_prompt=r["user_prompt"], system_prompt=r["system_prompt"],
        expected_answer=r["expected_answer"],
        required_phrases=json.loads(r["required_phrases"]),
        forbidden_phrases=json.loads(r["forbidden_phrases"]),
        json_schema=json.loads(r["json_schema"]) if r["json_schema"] else None,
        rubric=r["rubric"],
        min_response_chars=r["min_response_chars"],
        max_response_chars=r["max_response_chars"],
        created_at=r["created_at"],
    )


# ------------------------------------------------------------------ runs ---

def create_run(run: EvaluationRun, prompt: str = "",
               system_prompt: Optional[str] = None,
               archetype_id: Optional[str] = None,
               label: Optional[str] = None,
               parent_run_id: Optional[int] = None,
               responses_total: int = 0) -> int:
    with _conn() as c:
        cur = c.execute(
            """INSERT INTO runs (kind, config, status, prompt, system_prompt,
               archetype_id, label, parent_run_id, responses_total, created_at)
               VALUES (?,?,?,?,?,?,?,?,?,?)""",
            (run.kind, json.dumps(run.config), "pending", prompt, system_prompt,
             archetype_id, label, parent_run_id, responses_total,
             run.created_at.isoformat()))
        return cur.lastrowid


def update_run_status(run_id: int, status: str, error: Optional[str] = None,
                      completed: bool = False) -> None:
    with _conn() as c:
        if completed:
            c.execute("UPDATE runs SET status=?, error=?, completed_at=? WHERE id=?",
                      (status, error, utcnow().isoformat(), run_id))
        else:
            c.execute("UPDATE runs SET status=?, error=? WHERE id=?",
                      (status, error, run_id))


def set_run_error(run_id: int, error: str) -> None:
    """Attach a non-fatal error note (e.g. judge failure) to a completed run."""
    with _conn() as c:
        c.execute("UPDATE runs SET error=? WHERE id=?", (error, run_id))


def bump_run_progress(run_id: int, delta: int = 1) -> None:
    with _conn() as c:
        c.execute(
            "UPDATE runs SET responses_completed = responses_completed + ? WHERE id=?",
            (delta, run_id))


def mark_orphaned_runs_failed() -> int:
    """Runs left pending/running by a crashed or stopped server are failed
    at startup (no resumption in v1)."""
    with _conn() as c:
        cur = c.execute(
            """UPDATE runs SET status='failed',
               error='server stopped while run was in flight'
               WHERE status IN ('pending','running')""")
        return cur.rowcount


def get_run(run_id: int) -> Optional[dict]:
    with _conn() as c:
        row = c.execute("SELECT * FROM runs WHERE id=?", (run_id,)).fetchone()
    return dict(row) if row else None


def list_runs(limit: int = 50, offset: int = 0) -> list[dict]:
    with _conn() as c:
        rows = c.execute(
            "SELECT * FROM runs ORDER BY created_at DESC, id DESC LIMIT ? OFFSET ?",
            (limit, offset)).fetchall()
    return [dict(r) for r in rows]


def list_child_runs(parent_run_id: int) -> list[dict]:
    with _conn() as c:
        rows = c.execute(
            "SELECT * FROM runs WHERE parent_run_id=? ORDER BY created_at DESC, id DESC",
            (parent_run_id,)).fetchall()
    return [dict(r) for r in rows]


def winners_for_runs(run_ids: list[int]) -> dict[int, str]:
    """run_id -> model_id of the response marked winner, for history cards."""
    if not run_ids:
        return {}
    marks = ",".join("?" * len(run_ids))
    with _conn() as c:
        rows = c.execute(
            f"""SELECT hr.run_id, resp.model_id FROM human_ratings hr
                JOIN responses resp ON resp.id = hr.response_id
                WHERE hr.kind='winner' AND hr.run_id IN ({marks})""",
            run_ids).fetchall()
    return {r["run_id"]: r["model_id"] for r in rows}


def fetch_trend_rows(sql: str, params: list) -> list[dict]:
    """Trend queries are metric-specific; the SQL templates live in
    routes/results.py, the connection stays private here."""
    with _conn() as c:
        return [dict(r) for r in c.execute(sql, params).fetchall()]


# -------------------------------------------------------------- responses ---

def insert_response(r: ModelResponse) -> int:
    with _conn() as c:
        cur = c.execute(
            """INSERT INTO responses (run_id, test_case_id, model_id, content,
               reasoning_content, error, latency_s, ttft_s, prompt_tokens,
               completion_tokens, total_tokens, finish_reason, retry_count,
               fireworks_headers, estimated_cost_usd, created_at)
               VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
            (r.run_id, r.test_case_id, r.model_id, r.content, r.reasoning_content,
             r.error, r.latency_s, r.ttft_s, r.prompt_tokens, r.completion_tokens,
             r.total_tokens, r.finish_reason, r.retry_count,
             json.dumps(r.fireworks_headers), r.estimated_cost_usd,
             r.created_at.isoformat()))
        return cur.lastrowid


def get_response(response_id: int) -> Optional[dict]:
    with _conn() as c:
        row = c.execute("SELECT * FROM responses WHERE id=?", (response_id,)).fetchone()
    return dict(row) if row else None


def responses_for_run(run_id: int) -> list[dict]:
    with _conn() as c:
        rows = c.execute(
            "SELECT * FROM responses WHERE run_id=? ORDER BY id", (run_id,)).fetchall()
    return [dict(r) for r in rows]


def insert_score(response_id: int, prefixed_name: str, s: ScoreResult) -> int:
    with _conn() as c:
        cur = c.execute(
            """INSERT INTO scores (response_id, evaluator, score, passed, details, created_at)
               VALUES (?,?,?,?,?,?)""",
            (response_id, prefixed_name, s.score, int(s.passed), s.details,
             utcnow().isoformat()))
        return cur.lastrowid


def clear_judge_scores(run_id: int) -> int:
    """Drop this run's judge scores so a re-judge replaces rather than
    duplicates them. Deterministic evaluator scores are left alone."""
    with _conn() as c:
        cur = c.execute(
            """DELETE FROM scores WHERE evaluator LIKE 'judge.%' AND response_id IN
               (SELECT id FROM responses WHERE run_id=?)""", (run_id,))
        return cur.rowcount


def scores_for_run(run_id: int) -> list[dict]:
    with _conn() as c:
        rows = c.execute(
            """SELECT s.* FROM scores s
               JOIN responses r ON r.id = s.response_id
               WHERE r.run_id=? ORDER BY s.id""", (run_id,)).fetchall()
    return [dict(r) for r in rows]


# ----------------------------------------------------------- human rating ---

def save_thumb(response_id: int, run_id: int, kind: str) -> None:
    """One thumb per response: replaces any existing thumb."""
    assert kind in ("thumbs_up", "thumbs_down")
    with _conn() as c:
        c.execute(
            "DELETE FROM human_ratings WHERE response_id=? AND kind IN ('thumbs_up','thumbs_down')",
            (response_id,))
        c.execute(
            "INSERT INTO human_ratings (response_id, run_id, kind, notes, created_at) VALUES (?,?,?,?,?)",
            (response_id, run_id, kind, "", utcnow().isoformat()))


def save_winner(run_id: int, response_id: int) -> None:
    """One winner per run: replaces any existing winner for the run."""
    with _conn() as c:
        c.execute("DELETE FROM human_ratings WHERE run_id=? AND kind='winner'", (run_id,))
        c.execute(
            "INSERT INTO human_ratings (response_id, run_id, kind, notes, created_at) VALUES (?,?,'winner','',?)",
            (response_id, run_id, utcnow().isoformat()))


def save_note(response_id: int, run_id: int, notes: str) -> None:
    with _conn() as c:
        c.execute("DELETE FROM human_ratings WHERE response_id=? AND kind='note'", (response_id,))
        c.execute(
            "INSERT INTO human_ratings (response_id, run_id, kind, notes, created_at) VALUES (?,?,'note',?,?)",
            (response_id, run_id, notes, utcnow().isoformat()))


def ratings_for_run(run_id: int) -> list[dict]:
    with _conn() as c:
        rows = c.execute(
            "SELECT * FROM human_ratings WHERE run_id=? ORDER BY id", (run_id,)).fetchall()
    return [dict(r) for r in rows]


def fetch_ratings(run_ids: Optional[list[int]] = None) -> list[dict]:
    with _conn() as c:
        if run_ids:
            rows = c.execute(
                f"SELECT * FROM human_ratings WHERE run_id IN ({','.join('?' * len(run_ids))})",
                run_ids).fetchall()
        else:
            rows = c.execute("SELECT * FROM human_ratings").fetchall()
    return [dict(r) for r in rows]


# --------------------------------------------------------------- results ---

def fetch_results(categories: Optional[list[str]] = None,
                  model_ids: Optional[list[str]] = None,
                  date_from: Optional[str] = None,
                  date_to: Optional[str] = None) -> list[dict]:
    """Responses joined with test-case category. Dates are ISO strings;
    lexicographic comparison works for ISO-8601."""
    sql = """SELECT r.*, COALESCE(tc.category, '(compare)') AS category,
                    COALESCE(tc.name, '(ad-hoc)') AS test_case_name
             FROM responses r
             LEFT JOIN test_cases tc ON r.test_case_id = tc.id
             WHERE 1=1"""
    params: list = []
    if categories:
        sql += f" AND COALESCE(tc.category, '(compare)') IN ({','.join('?' * len(categories))})"
        params += categories
    if model_ids:
        sql += f" AND r.model_id IN ({','.join('?' * len(model_ids))})"
        params += model_ids
    if date_from:
        sql += " AND r.created_at >= ?"
        params.append(date_from)
    if date_to:
        sql += " AND r.created_at <= ?"
        params.append(date_to + "T23:59:59")
    sql += " ORDER BY r.created_at DESC"
    with _conn() as c:
        return [dict(r) for r in c.execute(sql, params).fetchall()]


def fetch_scores(response_ids: list[int]) -> list[dict]:
    if not response_ids:
        return []
    with _conn() as c:
        rows = c.execute(
            f"SELECT * FROM scores WHERE response_id IN ({','.join('?' * len(response_ids))})",
            response_ids).fetchall()
    return [dict(r) for r in rows]


def distinct_categories() -> list[str]:
    with _conn() as c:
        cats = [r[0] for r in c.execute("SELECT DISTINCT category FROM test_cases ORDER BY 1")]
        has_compare = c.execute(
            "SELECT 1 FROM responses WHERE test_case_id IS NULL LIMIT 1").fetchone()
    if has_compare:
        cats.append("(compare)")
    return cats
