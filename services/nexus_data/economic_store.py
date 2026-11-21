"""Economic events store — P16.5 (T16.5).

يدير جدول economic_events في nexus.duckdb:
- المصدر: data/economic/nexus_economic_events.csv (موديل MQ5 — تقويم الوسيط MT5 نفسه).
- التحميل idempotent بـ event_id (ON CONFLICT DO UPDATE) — إعادة التحميل لا تكرر.
- التحديث دوري (الموديل MQ5 يحدّث الملف كل 5 دقائق).
- الاستخدام لاحقاً (T16.6): ميزات قبل/بعد الحدث مرتبطة بالشموع التاريخية.
"""
from __future__ import annotations

import csv
import os
from datetime import datetime, timezone
from pathlib import Path

import duckdb

_LONG_MIN = -9223372036854775808
_IMPORTANCE_MAP = {"HIGH": "high", "MODERATE": "medium", "LOW": "low"}

_SCHEMA = """
CREATE TABLE IF NOT EXISTS economic_events (
    event_id     VARCHAR PRIMARY KEY,
    event_name   VARCHAR NOT NULL,
    country      VARCHAR,
    currency     VARCHAR,
    importance   VARCHAR,
    time_broker  TIMESTAMP,
    time_utc     TIMESTAMP NOT NULL,
    server_offset_sec INTEGER,
    actual       DOUBLE,
    forecast     DOUBLE,
    previous     DOUBLE,
    actual_raw   VARCHAR,
    forecast_raw VARCHAR,
    previous_raw VARCHAR,
    change_id    VARCHAR,
    fetched_at_utc TIMESTAMP,
    source       VARCHAR
)
"""

_DDL_READY = False


def csv_path() -> Path:
    custom = os.getenv("NEXUS_ECONOMIC_CSV")
    if custom:
        return Path(custom)
    return Path(__file__).resolve().parents[2] / "data" / "economic" / "nexus_economic_events.csv"


def _num(raw: str | None) -> float | None:
    if raw is None or raw == "":
        return None
    try:
        v = float(raw)
    except ValueError:
        return None
    if v == _LONG_MIN:
        return None
    return v


def _ts(raw: str | None):
    if not raw:
        return None
    raw = raw.strip()
    for fmt in ("%Y.%m.%d %H:%M:%S", "%Y.%m.%d %H:%M"):
        try:
            return datetime.strptime(raw, fmt)
        except ValueError:
            continue
    return None


def ensure_schema(conn) -> None:
    global _DDL_READY
    conn.execute(_SCHEMA)
    _DDL_READY = True


def load_csv_rows(path: Path) -> list[tuple]:
    """قراءة CSV → tuples جاهزة للإدراج (event_id أولاً)."""
    if not path.exists():
        return []
    out: list[tuple] = []
    with path.open("r", encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(f):
            ts_utc = _ts(row.get("time_utc"))
            if ts_utc is None or not row.get("event_id"):
                continue
            out.append((
                row["event_id"].strip(),
                (row.get("event_name") or "").strip(),
                (row.get("country") or "").strip(),
                (row.get("currency") or "").strip().upper(),
                _IMPORTANCE_MAP.get((row.get("importance") or "").strip().upper(), "low"),
                _ts(row.get("time_broker")),
                ts_utc,
                _num(row.get("server_offset_sec")),
                _num(row.get("actual")),
                _num(row.get("forecast")),
                _num(row.get("previous")),
                row.get("actual_raw") or "",
                row.get("forecast_raw") or "",
                row.get("previous_raw") or "",
                (row.get("change_id") or "").strip(),
                _ts(row.get("fetched_at_utc")),
                (row.get("source") or "mt5").strip(),
            ))
    out.sort(key=lambda r: r[6])
    return out


def upsert_rows(conn, rows: list[tuple]) -> int:
    """إدراج/تحديث جماعي عبر جدول مرحلي — ON CONFLICT على event_id."""
    if not rows:
        return 0
    ensure_schema(conn)
    stage = "stage_economic_events"
    conn.execute(f"CREATE OR REPLACE TEMP TABLE {stage} AS SELECT * FROM economic_events LIMIT 0")
    conn.executemany(
        f"INSERT INTO {stage} VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
        rows,
    )
    conn.execute(f"""
        INSERT INTO economic_events SELECT * FROM {stage}
        ON CONFLICT (event_id) DO UPDATE SET
            actual = excluded.actual,
            forecast = excluded.forecast,
            previous = excluded.previous,
            change_id = excluded.change_id,
            fetched_at_utc = excluded.fetched_at_utc
    """)
    conn.execute(f"DROP TABLE IF EXISTS {stage}")
    return len(rows)


def sync_from_csv(conn, *, path: Path | None = None) -> dict:
    """مزامنة كاملة من ملف MT5 → economic_events. تُستدعى دورياً من nexus-data."""
    path = path or csv_path()
    rows = load_csv_rows(path)
    inserted = upsert_rows(conn, rows)
    total = conn.execute("SELECT COUNT(*) FROM economic_events").fetchone()[0]
    last = conn.execute("SELECT MAX(time_utc) FROM economic_events").fetchone()[0]
    return {"csv_rows": len(rows), "upserted": inserted, "table_rows": int(total),
            "last_event_utc": str(last) if last else None,
            "synced_at": datetime.now(timezone.utc).isoformat()}
