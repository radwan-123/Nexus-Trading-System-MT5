"""
Clean retrain for ML/DL traders (I-014 gate) — audit-compliant.

Builds a point-in-time dataset from DuckDB candles using the PRODUCTION
feature engine (services.nexus_features.indicators.calculate_all), the exact
trader feature schema (models_store/<SYM>/feature_names.json), and honest
future labels: label = 1 if close[t+1] > close[t] else 0 (no past-looking
targets, no duplication, no oversampling before the split — DLTrader now
handles chronological split + train-only scaler internally).

Full OHLCV rows are passed as the third array so SL/TP/ATR targets use real
market values (audit F-02).

Usage:
    .venv/Scripts/python.exe scripts/train_traders_clean.py [--timeframe M5]
"""
from __future__ import annotations

import io, sys as _sys
if hasattr(_sys.stdout, "buffer"): _sys.stdout = io.TextIOWrapper(_sys.stdout.buffer, encoding="utf-8", errors="replace")
import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from services.nexus_features.indicators import calculate_all  # noqa: E402
from shared.label_contract import (  # noqa: E402  (T4 عقد Labels)
    LABEL_HORIZONS_BARS,
    assert_class_minimum,
    drop_last_horizon,
    future_label,
    label_distribution,
)

import importlib.util
_spec = importlib.util.spec_from_file_location("train_baseline", ROOT / "scripts" / "train_baseline.py")
_tb = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_tb)

MODEL_DIR = ROOT / "models_store"


def build_dataset(symbol: str, timeframe: str) -> tuple[np.ndarray, np.ndarray, np.ndarray, list[str]]:
    df = _tb.load_candles(symbol, timeframe=timeframe)
    feats = calculate_all(df.copy())

    names_path = MODEL_DIR / symbol / "feature_names.json"
    feat_cols = json.loads(names_path.read_text(encoding="utf-8"))
    missing = [c for c in feat_cols if c not in feats.columns]
    if missing:
        raise RuntimeError(f"feature engine missing columns: {missing}")

    # Future 1-bar label (ق19.7): 1 إذا close[t+1] > close[t] — عبر عقد T4.
    # آخر LABEL_HORIZONS_BARS["live_history"] صفوف تُستبعد (لا مستقبل لتسميتها).
    horizon = LABEL_HORIZONS_BARS["live_history"]
    close = feats["close"].to_numpy()
    label = np.zeros(len(feats), dtype=np.int8)
    label[:-horizon] = np.array(
        [future_label(close[i], close[i + horizon]) for i in range(len(close) - horizon)],
        dtype=np.int8,
    )
    feats["label"] = label

    keep_n = drop_last_horizon(len(feats), horizon)
    data = feats.dropna(subset=["label"] + feat_cols).iloc[:keep_n].reset_index(drop=True)

    X = data[feat_cols].to_numpy(dtype=np.float64)
    y = data["label"].to_numpy(dtype=np.int64)
    ohlcv = data[["open", "high", "low", "close", "volume"]].to_numpy(dtype=np.float64)
    X = np.nan_to_num(X, nan=0.0, posinf=0.0, neginf=0.0)
    ohlcv = np.nan_to_num(ohlcv, nan=0.0, posinf=0.0, neginf=0.0)
    return X, y, ohlcv, feat_cols


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--symbol", default="XAUUSD")
    ap.add_argument("--timeframe", default="M5")
    args = ap.parse_args()

    X, y, ohlcv, feat_cols = build_dataset(args.symbol, args.timeframe)
    # T4: التوزيع يُطبع دائماً + رفض التدريب إذا أحد الاتجاهين < الحد الأدنى.
    dist = label_distribution(y)
    print(f"label distribution: {json.dumps(dist)}")
    assert_class_minimum(y)
    up_pct = float(np.mean(y == 1))
    print(f"dataset: {len(X)} rows | {len(feat_cols)} features | up_share={up_pct:.3f}")
    if len(X) < 500 or not (0.2 < up_pct < 0.8):
        raise SystemExit("dataset too small or degenerate — refusing to train")

    from services.nexus_ml.traders.ml_trader import MLTrader
    from services.nexus_ml.traders.dl_trader import DLTrader

    # Reproducibility: identical data + identical seed → identical weights.
    import random, torch
    random.seed(42)
    np.random.seed(42)
    torch.manual_seed(42)
    if torch.cuda.is_available():
        torch.cuda.manual_seed_all(42)

    print("── training MLTrader (XGBoost+LightGBM, real OHLCV for SL/TP) ──")
    ml = MLTrader()
    ml_metrics = ml.train(X, y, ohlcv=ohlcv, feature_names=feat_cols, symbol=args.symbol)
    print("ML metrics:", json.dumps({k: round(float(v), 4) for k, v in ml_metrics.items() if isinstance(v, (int, float))}))
    ml.save()

    print("── training DLTrader (chronological 80/20, train-only scaler) ──")
    dl = DLTrader()
    dl_metrics = dl.train(X, y, ohlcv=ohlcv, feature_names=feat_cols, symbol=args.symbol)
    print("DL metrics:", json.dumps({k: round(float(v), 4) for k, v in dl_metrics.items() if isinstance(v, (int, float))}))
    dl.save()

    print("clean retrain complete — models saved to models_store/traders/")


if __name__ == "__main__":
    main()
