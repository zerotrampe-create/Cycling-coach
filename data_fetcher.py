"""
data_fetcher.py - Intervals.icu API Client (til Streamlit Cloud)
"""

import streamlit as st
import httpx
import pandas as pd
from datetime import datetime, timedelta
from typing import Optional
from pydantic import BaseModel, Field

# =============================================
# Konfiguration til Streamlit Cloud (st.secrets)
# =============================================
INTERVALS_API_BASE = "https://intervals.icu/api/v1"
INTERVALS_API_KEY = st.secrets["intervals"]["API_KEY"]
INTERVALS_ATHLETE_ID = st.secrets["intervals"]["ATHLETE_ID"]

if not INTERVALS_API_KEY or not INTERVALS_ATHLETE_ID:
    raise EnvironmentError("Manglende secrets i Streamlit Cloud. Tjek .streamlit/secrets.toml")

# =============================================
# Pydantic Models
# =============================================
class Activity(BaseModel):
    id: str
    start_date_local: str
    type: str
    moving_time: Optional[int] = None
    normalized_power: Optional[float] = None
    average_watts: Optional[float] = None
    average_heartrate: Optional[float] = None
    tss: Optional[float] = None
    icu_ftp: Optional[float] = None
    icu_zone_times: Optional[list] = Field(default=None)

    class Config:
        extra = "ignore"

    @staticmethod
    def validate_ride_type(v):
        if v not in {"Ride", "VirtualRide"}:
            raise ValueError(f"Activity type '{v}' is not a cycling activity.")
        return v

class WellnessEntry(BaseModel):
    id: str
    ctl: Optional[float] = None
    atl: Optional[float] = None
    rampRate: Optional[float] = None
    eftp: Optional[float] = None

    class Config:
        extra = "ignore"

# =============================================
# API Client
# =============================================
class IntervalsClient:
    def __init__(self):
        self.base_url = f"{INTERVALS_API_BASE}/athlete/{INTERVALS_ATHLETE_ID}"
        self.auth = ("API_KEY", INTERVALS_API_KEY)
        self.headers = {"Accept": "application/json"}

    def _get(self, endpoint: str, params: dict = None):
        url = f"{self.base_url}/{endpoint}"
        with httpx.Client(timeout=30.0) as client:
            response = client.get(url, auth=self.auth, headers=self.headers, params=params)
            response.raise_for_status()
            return response.json()

    def fetch_activities(self, start_date: datetime, end_date: datetime) -> pd.DataFrame:
        params = {
            "oldest": start_date.strftime("%Y-%m-%dT00:00:00"),
            "newest": end_date.strftime("%Y-%m-%dT23:59:59"),
        }
        raw_data = self._get("activities", params=params)

        validated = []
        for item in raw_data:
            if item.get("type") not in {"Ride", "VirtualRide"}:
                continue
            try:
                activity = Activity(**item)
                validated.append(activity.dict())
            except:
                continue

        if not validated:
            return pd.DataFrame()

        df = pd.DataFrame(validated)
        df["start_date_local"] = pd.to_datetime(df["start_date_local"])
        df = df.set_index("start_date_local").sort_index()

        df["intensity_factor"] = df.apply(
            lambda row: round(row["normalized_power"] / row["icu_ftp"], 3)
            if pd.notna(row.get("normalized_power")) and pd.notna(row.get("icu_ftp")) and row["icu_ftp"] > 0
            else None, axis=1
        )
        return df

    def fetch_wellness(self, start_date: datetime, end_date: datetime) -> pd.DataFrame:
        params = {
            "oldest": start_date.strftime("%Y-%m-%d"),
            "newest": end_date.strftime("%Y-%m-%d"),
        }
        raw_data = self._get("wellness", params=params)

        validated = []
        for item in raw_data:
            try:
                entry = WellnessEntry(**item)
                validated.append(entry.dict())
            except:
                continue

        if not validated:
            return pd.DataFrame()

        df = pd.DataFrame(validated)
        df["id"] = pd.to_datetime(df["id"])
        df = df.rename(columns={"id": "date"}).set_index("date").sort_index()
        df["tsb"] = df["ctl"] - df["atl"]
        return df

# =============================================
# Public function
# =============================================
def get_last_n_days_data(n_days: int = 28):
    end_date = datetime.now()
    start_date = end_date - timedelta(days=n_days)

    client = IntervalsClient()
    activities_df = client.fetch_activities(start_date, end_date)
    wellness_df = client.fetch_wellness(start_date, end_date)

    return activities_df, wellness_df
