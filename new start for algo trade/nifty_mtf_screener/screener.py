"""Fail-fast concurrent multi-timeframe screening orchestration."""

from __future__ import annotations

import logging
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

from .config import MAX_WORKERS, TIMEFRAME_CONFIGS, TimeframePair
from .data_sources import Instrument, fetch_candles, load_angel_instruments, load_nifty_500
from .indicators import evaluate_htf, evaluate_ltf

LOGGER = logging.getLogger(__name__)


@dataclass
class Candidate:
    symbol: str
    ticker: str
    angel_token: str
    angel_symbol: str
    ltp: float
    htf_macd_status: str
    htf_ema_status: str
    ltf_ema_status: str
    macd: float
    macd_signal: float
    ema_50: float
    ema_200: float
    ema_9: float
    ema_15: float
    timestamp: str


def _screen_one(instrument: Instrument, timeframe: TimeframePair) -> Candidate | None:
    config = TIMEFRAME_CONFIGS[timeframe]
    try:
        htf = evaluate_htf(fetch_candles(instrument, config.higher_period, config.higher))
        if not htf["macd_pass"] or not htf["ema_pass"]:
            return None
        ltf_data = fetch_candles(instrument, config.lower_period, config.lower)
        ltf = evaluate_ltf(ltf_data)
        if not ltf["ltf_ema_pass"]:
            return None
        ltp = float(ltf_data["Close"].iloc[-1])
        return Candidate(
            symbol=instrument.symbol,
            ticker=instrument.ticker,
            angel_token=instrument.token,
            angel_symbol=instrument.angel_symbol,
            ltp=ltp,
            htf_macd_status="PASS",
            htf_ema_status="PASS",
            ltf_ema_status="PASS",
            macd=float(htf["macd"]),
            macd_signal=float(htf["macd_signal"]),
            ema_50=float(htf["ema_50"]),
            ema_200=float(htf["ema_200"]),
            ema_9=float(ltf["ema_9"]),
            ema_15=float(ltf["ema_15"]),
            timestamp=datetime.now(timezone.utc).isoformat(),
        )
    except (ValueError, KeyError, TypeError) as exc:
        LOGGER.debug("Skipping %s: %s", instrument.symbol, exc)
        return None
    except Exception:
        LOGGER.exception("Unexpected error while screening %s", instrument.symbol)
        return None


def build_instruments() -> list[Instrument]:
    symbols = set(load_nifty_500())
    angel = load_angel_instruments()
    return [angel[symbol] for symbol in sorted(symbols & angel.keys())]


def screen(
    timeframe: TimeframePair,
    instruments: list[Instrument] | None = None,
    max_workers: int = MAX_WORKERS,
) -> list[Candidate]:
    instruments = instruments if instruments is not None else build_instruments()
    candidates: list[Candidate] = []
    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        futures = {executor.submit(_screen_one, item, timeframe): item for item in instruments}
        for future in as_completed(futures):
            candidate = future.result()
            if candidate is not None:
                candidates.append(candidate)
    return sorted(candidates, key=lambda item: item.symbol)


def save_candidates(candidates: list[Candidate], output_dir: str = "output") -> Path:
    Path(output_dir).mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M")
    path = Path(output_dir) / f"screened_candidates_{timestamp}.csv"
    pd.DataFrame([asdict(candidate) for candidate in candidates]).to_csv(path, index=False)
    return path