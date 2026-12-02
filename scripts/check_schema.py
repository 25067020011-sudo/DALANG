"""Pastikan schema, view, query validasi, dan data awal SQL berjalan di SQLite."""

from __future__ import annotations

import sqlite3
import sys
from pathlib import Path

SQL_DIR = Path(__file__).resolve().parents[1] / "sql"


def main() -> int:
    conn = sqlite3.connect(":memory:")
    conn.execute("PRAGMA foreign_keys = ON;")
    for name in ["schema.sql", "views.sql", "seed_llm_models.sql"]:
        conn.executescript((SQL_DIR / name).read_text(encoding="utf-8"))
    for query in (SQL_DIR / "validation.sql").read_text(encoding="utf-8").split(";"):
        if "SELECT" in query:
            conn.execute(query).fetchall()
    n_tables = conn.execute("SELECT COUNT(*) FROM sqlite_master WHERE type='table'").fetchone()[0]
    n_views = conn.execute("SELECT COUNT(*) FROM sqlite_master WHERE type='view'").fetchone()[0]
    print(f"OK: {n_tables} tabel, {n_views} view, query validasi berjalan")
    return 0 if (n_tables, n_views) == (16, 5) else 1


if __name__ == "__main__":
    sys.exit(main())
