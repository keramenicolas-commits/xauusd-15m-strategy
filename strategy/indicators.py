"""Indicateurs techniques et signaux pour la strategie XAUUSD 15 minutes.

Strategie : suivi de tendance EMA 20/50, filtre RSI, stops et objectifs
cales sur l'ATR. Aucune dependance externe (Python pur).
"""

from dataclasses import dataclass


@dataclass
class Params:
    ema_fast: int = 20
    ema_slow: int = 50
    rsi_period: int = 14
    rsi_buy_min: float = 50.0
    rsi_buy_max: float = 70.0
    rsi_sell_max: float = 50.0
    rsi_sell_min: float = 30.0
    atr_period: int = 14
    sl_atr_mult: float = 1.5
    tp_atr_mult: float = 2.25
    session_start_hour: int = 7   # UTC, ouverture Londres
    session_end_hour: int = 20    # UTC, fin de session New York
    risk_pct: float = 1.0         # risque par trade en % du capital


def ema(values, period):
    k = 2.0 / (period + 1)
    out = [None] * len(values)
    if len(values) < period:
        return out
    seed = sum(values[:period]) / period
    out[period - 1] = seed
    prev = seed
    for i in range(period, len(values)):
        prev = values[i] * k + prev * (1 - k)
        out[i] = prev
    return out


def rsi(closes, period=14):
    out = [None] * len(closes)
    if len(closes) <= period:
        return out
    gains = 0.0
    losses = 0.0
    for i in range(1, period + 1):
        change = closes[i] - closes[i - 1]
        if change >= 0:
            gains += change
        else:
            losses -= change
    avg_gain = gains / period
    avg_loss = losses / period
    out[period] = 100.0 if avg_loss == 0 else 100.0 - 100.0 / (1.0 + avg_gain / avg_loss)
    for i in range(period + 1, len(closes)):
        change = closes[i] - closes[i - 1]
        gain = change if change > 0 else 0.0
        loss = -change if change < 0 else 0.0
        avg_gain = (avg_gain * (period - 1) + gain) / period
        avg_loss = (avg_loss * (period - 1) + loss) / period
        out[i] = 100.0 if avg_loss == 0 else 100.0 - 100.0 / (1.0 + avg_gain / avg_loss)
    return out


def atr(highs, lows, closes, period=14):
    out = [None] * len(closes)
    if len(closes) <= period:
        return out
    trs = []
    for i in range(1, len(closes)):
        tr = max(
            highs[i] - lows[i],
            abs(highs[i] - closes[i - 1]),
            abs(lows[i] - closes[i - 1]),
        )
        trs.append(tr)
    prev = sum(trs[:period]) / period
    out[period] = prev
    for i in range(period + 1, len(closes)):
        prev = (prev * (period - 1) + trs[i - 1]) / period
        out[i] = prev
    return out


def in_session(hour, p):
    return p.session_start_hour <= hour < p.session_end_hour


def build_signals(candles, params=None):
    """candles : liste de dicts {time, open, high, low, close, volume}.

    Retourne une liste de dicts {index, side, entry, stop, target} un par
    signal, calcule a la cloture de la bougie de signal (les ordres sont
    pris a l'ouverture de la bougie suivante).
    """
    p = params or Params()
    closes = [c["close"] for c in candles]
    highs = [c["high"] for c in candles]
    lows = [c["low"] for c in candles]
    ema_f = ema(closes, p.ema_fast)
    ema_s = ema(closes, p.ema_slow)
    rsi_v = rsi(closes, p.rsi_period)
    atr_v = atr(highs, lows, closes, p.atr_period)

    signals = []
    start = max(p.ema_slow, p.rsi_period, p.atr_period) + 1
    for i in range(start, len(candles)):
        if None in (ema_f[i], ema_s[i], rsi_v[i], atr_v[i]) or atr_v[i] == 0:
            continue
        hour = candles[i]["time"][11:13]
        try:
            hour = int(hour)
        except ValueError:
            continue
        if not in_session(hour, p):
            continue
        c = candles[i]
        up_trend = ema_f[i] > ema_s[i] and c["close"] > ema_f[i]
        down_trend = ema_f[i] < ema_s[i] and c["close"] < ema_f[i]
        if up_trend and p.rsi_buy_min <= rsi_v[i] <= p.rsi_buy_max:
            entry = c["close"]
            signals.append({
                "index": i,
                "side": "buy",
                "entry": entry,
                "stop": entry - p.sl_atr_mult * atr_v[i],
                "target": entry + p.tp_atr_mult * atr_v[i],
            })
        elif down_trend and p.rsi_sell_min <= rsi_v[i] <= p.rsi_sell_max:
            entry = c["close"]
            signals.append({
                "index": i,
                "side": "sell",
                "entry": entry,
                "stop": entry + p.sl_atr_mult * atr_v[i],
                "target": entry - p.tp_atr_mult * atr_v[i],
            })
    return signals
