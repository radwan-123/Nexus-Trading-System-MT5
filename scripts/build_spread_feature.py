"""بحث الحافة — ميزة السبريد الحقيقي من ملف التِكات (9 أشهر، 4GB).

- يقرأ ملف تِكات الوسيط مباشرة بـ duckdb (بدون استيراد كامل).
- يحسب متوسط السبريد لكل دقيقة → جدول spread_by_minute في nexus.duckdb.
- الـ builder يستخدمه (عبر --with-spread) لعمود f_spread_real في الـdataset.
"""
from __future__ import annotations

import io, sys as _sys
if hasattr(_sys.stdout, "buffer"): _sys.stdout = io.TextIOWrapper(_sys.stdout.buffer, encoding="utf-8", errors="replace")
import argparse
from datetime import datetime
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parents[1]
DB_PATH = ROOT / "data" / "nexus.duckdb"
TICKS_CSV = ROOT / "C:/Users/rd66/Downloads/بيانات حقيقيه/XAUUSDs_202601280200_202610280238_TICKS.csv"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--ticks", default=r"C:/Users/rd66/Downloads/بيانات حقيقيه/XAUUSDs_202601280200_202610280238_TICKS.csv")
    args = ap.parse_args()

    con = duckdb.connect(str(DB_PATH))
    con.execute(
        """CREATE TABLE IF NOT EXISTS spread_by_minute (
               symbol VARCHAR, minute TIMESTAMP, avg_spread DOUBLE, n_ticks BIGINT)"""
    )
    con.execute("DELETE FROM spread_by_minute WHERE symbol='XAUUSD'")

    con.execute(
        f"""
        INSERT INTO spread_by_minute
        SELECT 'XAUUSD' AS symbol,
               time_bucket(INTERVAL 1 MINUTE, ts) AS minute,
               AVG(ask - bid) AS avg_spread,
               COUNT(*) AS n_ticks
        FROM (
            SELECT strptime(date || ' ' || time, '%Y.%m.%d %H:%M:%S.%f') AS ts,
                   bid::DOUBLE AS bid,
                   ask::DOUBLE AS ask
            FROM read_csv('{args.ticks}',
                header=true, delim='\t',
                columns={{'date':'VARCHAR','time':'VARCHAR','bid':'VARCHAR','ask':'VARCHAR',
                          'last':'VARCHAR','vol':'VARCHAR','flags':'VARCHAR'}})
            WHERE length(trim(bid)) > 0 AND length(trim(ask)) > 0
        )
        GROUP BY 2
        """
    )
    con.execute("CHECKPOINT")
    stats = con.execute(
        """SELECT COUNT(*), MIN(minute), MAX(minute),
                  APPROX_QUANTILE(avg_spread, 0.5), MAX(avg_spread)
           FROM spread_by_minute WHERE symbol='XAUUSD'"""
    ).fetchone()
    print("spread_by_minute rows:", stats[0], "| range:", stats[1], "→", stats[2],
          "| median spread:", round(stats[3] or 0, 4), "| max:", round(stats[4] or 0, 4))
    con.close()


if __name__ == "__main__":
    main()
