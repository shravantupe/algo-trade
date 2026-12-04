"""Pure technical indicator calculations used by the screening rules."""

from __future__ import annotations

import pandas as pd

try:
    import pandas_ta as ta
except ImportError:  # pandas-ta currently does not support Python 3.14.
    ta = None


def _close_series(data: pd.DataFrame) -> pd.Series:
    if "Close" not in data or data["Close"].dropna().empty:
        raise ValueError("Candle data has no usable Close column")
    return data["Close"].astype(float)


def add_indicators(data: pd.DataFrame, ema_fast: int, ema_slow: int) -> pd.DataFrame:
    """Return a copy with EMA and MACD columns added."""
    close = _close_series(data)
    result = data.copy()
    if ta is not None:
        result[f"EMA_{ema_fast}"] = ta.ema(close, length=ema_fast)
        result[f"EMA_{ema_slow}"] = ta.ema(close, length=ema_slow)
        macd = ta.macd(close, fast=12, slow=26, signal=9)
        if macd is None or macd.empty:
            raise ValueError("Unable to calculate MACD from candle data")
        result["MACD"] = macd.iloc[:, 0]
        result["MACD_SIGNAL"] = macd.iloc[:, 2]
    else:
        result[f"EMA_{ema_fast}"] = close.ewm(span=ema_fast, adjust=False, min_periods=ema_fast).mean()
        result[f"EMA_{ema_slow}"] = close.ewm(span=ema_slow, adjust=False, min_periods=ema_slow).mean()
        fast = close.ewm(span=12, adjust=False, min_periods=12).mean()
        slow = close.ewm(span=26, adjust=False, min_periods=26).mean()
        result["MACD"] = fast - slow
        result["MACD_SIGNAL"] = result["MACD"].ewm(span=9, adjust=False, min_periods=9).mean()
    return result


def evaluate_htf(data: pd.DataFrame) -> dict[str, bool | float]:
    """Evaluate MACD and 50/200 EMA conditions on the higher timeframe."""
    values = add_indicators(data, 50, 200).dropna(
        subset=["EMA_50", "EMA_200", "MACD", "MACD_SIGNAL"]
    )
    if values.empty:
        raise ValueError("Not enough higher-timeframe bars for indicators")
    latest = values.iloc[-1]
    return {
        "macd_pass": bool(latest["MACD"] > latest["MACD_SIGNAL"]),
        "ema_pass": bool(latest["EMA_50"] > latest["EMA_200"]),
        "macd": float(latest["MACD"]),
        "macd_signal": float(latest["MACD_SIGNAL"]),
        "ema_50": float(latest["EMA_50"]),
        "ema_200": float(latest["EMA_200"]),
    }


def evaluate_ltf(data: pd.DataFrame) -> dict[str, bool | float]:
    """Evaluate the 9/15 EMA condition on the lower timeframe."""
    values = add_indicators(data, 9, 15).dropna(subset=["EMA_9", "EMA_15"])
    if values.empty:
        raise ValueError("Not enough lower-timeframe bars for indicators")
    latest = values.iloc[-1]
    return {
        "ltf_ema_pass": bool(latest["EMA_9"] > latest["EMA_15"]),
        "ema_9": float(latest["EMA_9"]),
        "ema_15": float(latest["EMA_15"]),
    }