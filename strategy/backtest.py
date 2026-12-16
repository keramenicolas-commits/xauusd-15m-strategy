"""Backtest simple de la strategie XAUUSD 15 minutes (Python pur).

Une position a la fois, entree a l'ouverture de la bougie suivant le
signal, sortie sur stop loss, take profit, ou cloture de session.
Donnees attendues : CSV avec colonnes time,open,high,low,close,volume
(export MT5 ou TradingView, bougies de 15 minutes, heure UTC).
"""

import csv
import json
import os

from indicators import Params, build_signals


def load_candles(path):
    candles = []
    with open(path, newline="") as f:
        for row in csv.DictReader(f):
            candles.append({
                "time": row["time"],
                "open": float(row["open"]),
                "high": float(row["high"]),
                "low": float(row["low"]),
                "close": float(row["close"]),
                "volume": float(row.get("volume") or 0),
            })
    return candles


def run_backtest(candles, params=None, initial_capital=10000.0):
    p = params or Params()
    signals = build_signals(candles, p)
    capital = initial_capital
    equity_curve = [capital]
    trades = []
    position = None

    for sig in signals:
        i = sig["index"]
        if position is not None and position["index"] >= i:
            continue

        entry_price = candles[i + 1]["open"] if i + 1 < len(candles) else None
        if entry_price is None:
            break

        risk_amount = capital * p.risk_pct / 100.0
        stop_dist = abs(entry_price - sig["stop"])
        if stop_dist == 0:
            continue
        # Taille de position en onces : risque fixe / distance de stop
        # Lot minimum 0.01 (1 oz) : avec un petit capital, le risque reel
        # par trade peut depasser risk_pct si le stop est large.
        lots = risk_amount / (stop_dist * 100.0)  # 1 lot = 100 oz
        lots = max(0.01, round(min(lots, 20.0), 2))

        exit_price = None
        exit_reason = None
        exit_index = None
        for j in range(i + 1, len(candles)):
            bar = candles[j]
            if sig["side"] == "buy":
                if bar["low"] <= sig["stop"]:
                    exit_price, exit_reason, exit_index = sig["stop"], "SL", j
                    break
                if bar["high"] >= sig["target"]:
                    exit_price, exit_reason, exit_index = sig["target"], "TP", j
                    break
            else:
                if bar["high"] >= sig["stop"]:
                    exit_price, exit_reason, exit_index = sig["stop"], "SL", j
                    break
                if bar["low"] <= sig["target"]:
                    exit_price, exit_reason, exit_index = sig["target"], "TP", j
                    break
            # Cloture de session : 21h00 UTC
            if bar["time"][11:13] == "21" and bar["time"][14:16] == "00":
                exit_price, exit_reason, exit_index = bar["close"], "EOD", j
                break
        if exit_price is None:
            exit_price, exit_reason, exit_index = candles[-1]["close"], "END", len(candles) - 1

        direction = 1 if sig["side"] == "buy" else -1
        pnl = (exit_price - entry_price) * direction * lots * 100.0
        capital += pnl
        equity_curve.append(capital)
        trades.append({
            "signal_time": candles[i]["time"],
            "side": sig["side"],
            "entry": round(entry_price, 2),
            "exit": round(exit_price, 2),
            "lots": lots,
            "pnl": round(pnl, 2),
            "reason": exit_reason,
            "bars_held": exit_index - i - 1,
        })
        position = {"index": exit_index}

    wins = [t for t in trades if t["pnl"] > 0]
    losses = [t for t in trades if t["pnl"] <= 0]
    gross_win = sum(t["pnl"] for t in wins)
    gross_loss = abs(sum(t["pnl"] for t in losses))
    peak = 0.0
    max_dd = 0.0
    for eq in equity_curve:
        peak = max(peak, eq)
        max_dd = max(max_dd, (peak - eq) / peak * 100.0 if peak else 0.0)

    stats = {
        "initial_capital": initial_capital,
        "final_capital": round(capital, 2),
        "net_pnl": round(capital - initial_capital, 2),
        "return_pct": round((capital / initial_capital - 1) * 100, 2),
        "trades": len(trades),
        "win_rate_pct": round(len(wins) / len(trades) * 100, 1) if trades else 0.0,
        "profit_factor": round(gross_win / gross_loss, 2) if gross_loss else None,
        "max_drawdown_pct": round(max_dd, 2),
        "avg_pnl": round(sum(t["pnl"] for t in trades) / len(trades), 2) if trades else 0.0,
    }
    return stats, trades


def main():
    base = os.path.dirname(os.path.abspath(__file__))
    cfg_path = os.path.join(base, "..", "config.json")
    with open(cfg_path) as f:
        cfg = json.load(f)

    data_path = cfg.get("data_csv")
    if data_path and not os.path.isabs(data_path):
        data_path = os.path.normpath(os.path.join(base, "..", data_path))
    if not data_path or not os.path.exists(data_path):
        print("Aucun fichier de donnees trouve. Placez un CSV XAUUSD 15m")
        print("et renseignez 'data_csv' dans config.json.")
        return

    p = Params(**{k: v for k, v in cfg.items() if k in Params.__dataclass_fields__})
    candles = load_candles(data_path)
    stats, trades = run_backtest(candles, p, cfg.get("initial_capital", 10000.0))

    print("=== Backtest XAUUSD 15m ===")
    for k, v in stats.items():
        print(f"{k}: {v}")
    out = os.path.join(base, "..", "backtest_trades.csv")
    with open(out, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(trades[0].keys()) if trades else ["signal_time"])
        writer.writeheader()
        writer.writerows(trades)
    print(f"\n{len(trades)} trades ecrits dans {out}")


if __name__ == "__main__":
    main()
