"""Command-line entry point for the Nifty 500 MTF screener."""

from __future__ import annotations

import argparse
import logging

from rich.console import Console
from rich.table import Table

from nifty_mtf_screener.config import DEFAULT_OUTPUT_DIR, TimeframePair
from nifty_mtf_screener.screener import save_candidates, screen


def main() -> None:
    parser = argparse.ArgumentParser(description="Screen Nifty 500 with yfinance MTF rules")
    parser.add_argument("--timeframe", choices=[item.value for item in TimeframePair], default="weekly-daily")
    parser.add_argument("--workers", type=int, default=12)
    parser.add_argument("--output-dir", default=DEFAULT_OUTPUT_DIR)
    parser.add_argument("--verbose", action="store_true")
    args = parser.parse_args()
    logging.basicConfig(level=logging.DEBUG if args.verbose else logging.INFO)
    candidates = screen(TimeframePair(args.timeframe), max_workers=max(1, args.workers))
    table = Table(title=f"Nifty 500 MTF candidates ({args.timeframe})")
    for column in ("Symbol", "Angel Token", "LTP", "HTF MACD", "HTF 50>200", "LTF 9>15", "Timestamp"):
        table.add_column(column)
    for candidate in candidates:
        table.add_row(
            candidate.symbol,
            candidate.angel_token,
            f"{candidate.ltp:.2f}",
            candidate.htf_macd_status,
            candidate.htf_ema_status,
            candidate.ltf_ema_status,
            candidate.timestamp,
        )
    Console().print(table)
    print(f"Saved {len(candidates)} candidates to {save_candidates(candidates, args.output_dir)}")


if __name__ == "__main__":
    main()