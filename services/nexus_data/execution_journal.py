"""
Execution journal — one reliable record per broker action.

Reconciles MT5 ``history_deals_get``/``history_orders_get`` into the DuckDB
``execution_journal`` table, keeping Order / Deal / Position as SEPARATE
entities (they are not interchangeable):

- journal_orders : every order request, retcode, requested vs filled price
- journal_deals  : every deal (entry/exit), price, commission, swap, profit
- journal_slippage: per-deal slippage = deal price − intended price

Enables post-trade attribution: every row links back to position_id and
(optional) cycle_id so model decisions can be audited against real fills.
"""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

DEAL_ENTRY_IN = 0
DEAL_ENTRY_OUT = 1


def _ts(ms: int) -> datetime:
    return datetime.fromtimestamp(ms / 1000, tz=timezone.utc)


def reconcile_history(
    orders: list[dict[str, Any]],
    deals: list[dict[str, Any]],
    *,
    symbols: set[str] | None = None,
) -> dict[str, list[dict[str, Any]]]:
    """Turn raw MT5 history rows into normalized journal records.

    Parameters are plain dicts (what ``mt5.history_orders_get`` /
    ``history_deals_get`` expose via ``_asdict()``).
    """
    sym_f = (symbols or set()).__contains__

    journal_orders: list[dict[str, Any]] = []
    for o in orders:
        sym = str(o.get("symbol", "") or "").upper()
        if symbols and sym not in symbols:
            continue
        journal_orders.append({
            "order_ticket": int(o.get("ticket", 0)),
            "position_id": int(o.get("position_id", 0) or 0),
            "symbol": sym,
            "side": "BUY" if int(o.get("type", 0)) == 0 else "SELL",
            "order_type": int(o.get("type", 0)),
            "volume_requested": float(o.get("volume_initial", 0) or 0),
            "volume_filled": float(o.get("volume_current", 0) or 0),
            "price_requested": float(o.get("price_open", 0) or 0),
            "state": int(o.get("state", 0)),
            "retcode": int(o.get("ret_code", 0) or 0) or int(o.get("state", 0)),
            "comment": str(o.get("comment", "") or ""),
            "time_setup": _ts(int(o.get("time_setup_msc", 0) or 0)),
            "time_done": _ts(int(o.get("time_done_msc", 0) or 0)),
        })

    journal_deals: list[dict[str, Any]] = []
    journal_slippage: list[dict[str, Any]] = []
    intended_by_position: dict[int, float] = {}
    for o in orders:
        pid = int(o.get("position_id", 0) or 0)
        price = float(o.get("price_open", 0) or 0)
        if pid and price:
            intended_by_position.setdefault(pid, price)

    for t in deals:
        sym = str(t.get("symbol", "") or "").upper()
        if symbols and sym not in symbols:
            continue
        entry_type = int(t.get("entry", 0))
        row = {
            "deal_ticket": int(t.get("ticket", 0)),
            "order_ticket": int(t.get("order", 0) or 0),
            "position_id": int(t.get("position_id", 0) or 0),
            "symbol": sym,
            "side": "BUY" if int(t.get("type", 0)) == 0 else "SELL",
            "entry": "IN" if entry_type == DEAL_ENTRY_IN else "OUT",
            "volume": float(t.get("volume", 0) or 0),
            "price": float(t.get("price", 0) or 0),
            "commission": float(t.get("commission", 0) or 0),
            "swap": float(t.get("swap", 0) or 0),
            "profit": float(t.get("profit", 0) or 0),
            "comment": str(t.get("comment", "") or ""),
            "time": _ts(int(t.get("time_msc", 0) or 0)),
        }
        journal_deals.append(row)

        pid = row["position_id"]
        intended = intended_by_position.get(pid)
        if entry_type == DEAL_ENTRY_IN and intended:
            direction = 1 if row["side"] == "BUY" else -1
            journal_slippage.append({
                "position_id": pid,
                "symbol": sym,
                "deal_ticket": row["deal_ticket"],
                "side": row["side"],
                "intended_price": intended,
                "filled_price": row["price"],
                "slippage": direction * (row["price"] - intended),
                "slippage_points": direction * (row["price"] - intended) / 0.01 if sym.startswith("XAU") or sym.startswith("BTC") else 0.0,
                "time": row["time"],
            })

    return {
        "orders": journal_orders,
        "deals": journal_deals,
        "slippage": journal_slippage,
    }
