"""Configuration and timeframe lookback policy for the scanner."""

from dataclasses import dataclass
from enum import Enum


class TimeframePair(str, Enum):
    MONTHLY_WEEKLY = "monthly-weekly"
    WEEKLY_DAILY = "weekly-daily"
    DAILY_HOURLY = "daily-hourly"
    HOURLY_15MIN = "hourly-15min"


@dataclass(frozen=True)
class TimeframeConfig:
    higher: str
    lower: str
    higher_period: str
    lower_period: str


TIMEFRAME_CONFIGS = {
    TimeframePair.MONTHLY_WEEKLY: TimeframeConfig("1mo", "1wk", "max", "10y"),
    TimeframePair.WEEKLY_DAILY: TimeframeConfig("1wk", "1d", "10y", "2y"),
    TimeframePair.DAILY_HOURLY: TimeframeConfig("1d", "1h", "2y", "730d"),
    TimeframePair.HOURLY_15MIN: TimeframeConfig("1h", "15m", "730d", "60d"),
}

NIFTY_500_URL = "https://www.niftyindices.com/IndexConstituent/ind_nifty500list.csv"
ANGEL_MASTER_URL = (
    "https://margincalculator.angelbroking.com/"
    "OpenAPI_File/files/OpenAPIScripMaster.json"
)
DEFAULT_OUTPUT_DIR = "output"
MAX_WORKERS = 12
REQUEST_TIMEOUT_SECONDS = 90