import numpy as np
import pandas as pd

from nifty_mtf_screener.indicators import evaluate_htf, evaluate_ltf


def candles(count: int = 260) -> pd.DataFrame:
    close = pd.Series(np.linspace(100, 300, count), name="Close")
    return pd.DataFrame({"Close": close})


def test_uptrend_passes_all_rules():
    higher = evaluate_htf(candles())
    lower = evaluate_ltf(candles(80))
    assert higher["macd_pass"] is True
    assert higher["ema_pass"] is True
    assert lower["ltf_ema_pass"] is True


def test_ltf_downturn_fails_ltf_rule():
    close = np.concatenate([np.linspace(100, 200, 60), np.linspace(200, 120, 20)])
    result = evaluate_ltf(pd.DataFrame({"Close": close}))
    assert result["ltf_ema_pass"] is False