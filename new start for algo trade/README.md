# Nifty 500 MTF Screener

This scanner downloads the current Nifty 500 list, maps each NSE equity to the public Angel One instrument master, and uses `yfinance` for all OHLCV data. It does not log in to Angel One, send alerts, or place orders.

## Setup

```powershell
python -m pip install -r requirements.txt
```

`pandas-ta` is used when supported by the interpreter. Python 3.14 currently cannot install its `numba` dependency, so the project uses an equivalent pandas EWM implementation there.

## Run

```powershell
python run_screen.py --timeframe weekly-daily
python run_screen.py --timeframe monthly-weekly --workers 8
```

Valid pairs are `monthly-weekly`, `weekly-daily`, `daily-hourly`, and `hourly-15min`. Results are printed with `rich` and saved under `output/screened_candidates_YYYYMMDD_HHMM.csv`.

The optional read-only dashboard loads the newest output file:

```powershell
streamlit run streamlit_dashboard.py
```

The NSE constituent endpoint and Angel One instrument master are public services and can change availability or schema. A ticker without valid OHLCV data is skipped and logged at debug level.