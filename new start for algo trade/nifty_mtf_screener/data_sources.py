"""NSE universe, Angel token master, and yfinance data access."""

from __future__ import annotations

import io
import logging
from dataclasses import dataclass

import pandas as pd
import requests
import yfinance as yf

from .config import ANGEL_MASTER_URL, NIFTY_500_URL, REQUEST_TIMEOUT_SECONDS

LOGGER = logging.getLogger(__name__)
HEADERS = {
    "User-Agent": "Mozilla/5.0 (compatible; Nifty500MTFScanner/1.0)",
    "Referer": "https://www.niftyindices.com/",
}


@dataclass(frozen=True)
class Instrument:
    symbol: str
    ticker: str
    token: str
    angel_symbol: str


def _get(url: str) -> requests.Response:
    response = requests.get(url, headers=HEADERS, timeout=REQUEST_TIMEOUT_SECONDS)
    response.raise_for_status()
    return response


def load_nifty_500() -> list[str]:
    """Download the current Nifty 500 symbols from the official index CSV."""
    content = _get(NIFTY_500_URL).content
    frame = pd.read_csv(io.BytesIO(content))
    symbol_column = next(
        (column for column in frame.columns if column.strip().lower() == "symbol"),
        None,
    )
    if symbol_column is None:
        raise ValueError("Nifty 500 CSV does not contain a Symbol column")
    symbols = frame[symbol_column].dropna().astype(str).str.strip().str.upper()
    return sorted(symbol for symbol in symbols if symbol and symbol != "NAN")


def _fallback_angel_instruments() -> dict[str, Instrument]:
    """Create a minimal symbol map when the public Angel list is unreachable."""
    fallback: dict[str, Instrument] = {}
    for symbol in load_nifty_500():
        angel_symbol = f"{symbol}-EQ"
        fallback[symbol] = Instrument(symbol, f"{symbol}.NS", "", angel_symbol)
    return fallback


def load_angel_instruments() -> dict[str, Instrument]:
    """Load NSE equity tokens from Angel One's public instrument master."""
    try:
        records = _get(ANGEL_MASTER_URL).json()
    except (requests.RequestException, ValueError, TypeError) as exc:
        LOGGER.warning(
            "Angel One instrument master request failed (%s); using Nifty 500 fallback map.",
            exc,
        )
        fallback = _fallback_angel_instruments()
        if fallback:
            return fallback
        raise ValueError("Angel One instrument master unavailable and no fallback symbols were loaded")

    instruments: dict[str, Instrument] = {}
    for record in records:
        if record.get("exch_seg") != "NSE" or record.get("instrumenttype") not in (
            "",
            None,
        ):
            continue
        angel_symbol = str(record.get("symbol", "")).strip().upper()
        if not angel_symbol.endswith("-EQ"):
            continue
        symbol = angel_symbol.removesuffix("-EQ")
        token = str(record.get("token", "")).strip()
        if symbol:
            instruments[symbol] = Instrument(symbol, f"{symbol}.NS", token, angel_symbol)
    if instruments:
        return instruments

    LOGGER.warning("Angel One master returned no NSE equity records; using fallback map.")
    fallback = _fallback_angel_instruments()
    if fallback:
        return fallback
    raise ValueError("Angel One instrument master contained no NSE equity records")


def fetch_candles(instrument: Instrument, period: str, interval: str) -> pd.DataFrame:
    """Fetch one ticker's OHLCV candles without using Angel One market data."""
    data = yf.download(
        instrument.ticker,
        period=period,
        interval=interval,
        auto_adjust=False,
        progress=False,
        group_by="column",
        threads=False,
    )
    if isinstance(data.columns, pd.MultiIndex):
        data.columns = data.columns.get_level_values(0)
    required = {"Open", "High", "Low", "Close", "Volume"}
    if data.empty or not required.issubset(data.columns):
        raise ValueError(f"No complete OHLCV data returned for {instrument.ticker}")
    return data.dropna(subset=["Close"])