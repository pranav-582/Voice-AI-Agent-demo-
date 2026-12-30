"""Settings from .env, and the few constants every module shares."""
import os
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
load_dotenv(ROOT / ".env")

SLOTS = ["9-11", "11-1", "2-4", "4-6"]
INDIA = ZoneInfo("Asia/Kolkata")

# Tests and the failure demo switch this, so they never touch the demo data.
# It names both the Postgres schema and the MongoDB database.
workspace = "repair"


def setting(name, default=None):
    value = os.getenv(name) or default
    if value is None:
        raise RuntimeError(f"{name} is missing. Add it to the .env file.")
    return value


def tomorrow():
    """Tomorrow in India, even if the computer or server uses another time zone."""
    return (datetime.now(INDIA) + timedelta(days=1)).date()
