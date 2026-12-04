"""Optional read-only dashboard for the latest screener CSV."""

from pathlib import Path

import pandas as pd
import streamlit as st


st.set_page_config(page_title="Nifty 500 MTF Candidates", layout="wide")
st.title("Nifty 500 MTF Candidates")
files = sorted(Path("output").glob("screened_candidates_*.csv"), reverse=True)
if not files:
    st.info("Run the scanner first to create a screened_candidates CSV.")
else:
    data = pd.read_csv(files[0])
    data["TradingView"] = data["symbol"].map(
        lambda symbol: f"https://in.tradingview.com/chart/?symbol=NSE:{symbol}"
    )
    st.dataframe(
        data,
        column_config={"TradingView": st.column_config.LinkColumn("TradingView chart")},
        hide_index=True,
        use_container_width=True,
    )