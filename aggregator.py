"""
aggregator.py - Feature Engineering & Aggregation
Module 2: Athlete State Snapshot
"""

import pandas as pd
import numpy as np
from pydantic import BaseModel, Field
from typing import Optional


class ZoneDistribution(BaseModel):
    base_time_min: float = 0.0
    sweetspot_tempo_min: float = 0.0
    threshold_min: float = 0.0
    vo2max_min: float = 0.0
    anaerobic_min: float = 0.0


class CurrentStatus(BaseModel):
    ctl: Optional[float] = None
    atl: Optional[float] = None
    tsb: Optional[float] = None
    eftp: Optional[float] = None


class AthleteState(BaseModel):
    total_training_hours: float = 0.0
    total_tss: float = 0.0
    zones: ZoneDistribution = Field(default_factory=ZoneDistribution)
    hard_session_count: int = 0
    current_status: CurrentStatus = Field(default_factory=CurrentStatus)
    eftp_trend: str = "Ukendt"
    eftp_trend_delta: Optional[float] = None
    has_activity_data: bool = False
    has_wellness_data: bool = False
    activities_count: int = 0


def _parse_zone_times(activities_df: pd.DataFrame) -> ZoneDistribution:
    zone_totals = [0.0] * 7

    for _, row in activities_df.iterrows():
        zone_list = row.get("icu_zone_times")
        if zone_list is None or not isinstance(zone_list, list):
            continue
        if len(zone_list) < 7:
            continue
        for i in range(7):
            val = zone_list[i]
            if isinstance(val, (int, float)) and not np.isnan(val):
                zone_totals[i] += val

    def sec_to_min(s: float) -> float:
        return round(s / 60, 1)

    return ZoneDistribution(
        base_time_min=sec_to_min(zone_totals[0] + zone_totals[1]),
        sweetspot_tempo_min=sec_to_min(zone_totals[2]),
        threshold_min=sec_to_min(zone_totals[3]),
        vo2max_min=sec_to_min(zone_totals[4]),
        anaerobic_min=sec_to_min(zone_totals[5] + zone_totals[6]),
    )


def _calculate_eftp_trend(wellness_df: pd.DataFrame, delta_threshold_watts: float = 3.0):
    eftp_series = wellness_df["eftp"].dropna()

    if eftp_series.empty or len(eftp_series) < 7:
        return "Ukendt", None

    sorted_index = eftp_series.sort_index()
    first_week_mean = sorted_index.iloc[:7].mean()
    last_week_mean = sorted_index.iloc[-7:].mean()
    delta = round(last_week_mean - first_week_mean, 1)

    if delta > delta_threshold_watts:
        trend = "Stigende"
    elif delta < -delta_threshold_watts:
        trend = "Faldende"
    else:
        trend = "Flad"

    return trend, delta


def _safe_float(val) -> Optional[float]:
    try:
        f = float(val)
        return None if np.isnan(f) else round(f, 1)
    except (TypeError, ValueError):
        return None


def aggregate_28_days(
    activities_df: pd.DataFrame,
    wellness_df: pd.DataFrame
) -> AthleteState:

    has_activities = activities_df is not None and not activities_df.empty
    has_wellness = wellness_df is not None and not wellness_df.empty

    if has_activities:
        total_seconds = activities_df["moving_time"].fillna(0).sum()
        total_hours = round(total_seconds / 3600, 2)
        total_tss = round(activities_df["tss"].fillna(0).sum(), 1)
        activities_count = len(activities_df)
    else:
        total_hours = 0.0
        total_tss = 0.0
        activities_count = 0

    zones = _parse_zone_times(activities_df) if has_activities else ZoneDistribution()

    if has_activities and "intensity_factor" in activities_df.columns:
        hard_session_count = int(
            (activities_df["intensity_factor"].fillna(0) >= 0.85).sum()
        )
    else:
        hard_session_count = 0

    if has_wellness:
        latest = wellness_df.sort_index().iloc[-1]
        current_status = CurrentStatus(
            ctl=_safe_float(latest.get("ctl")),
            atl=_safe_float(latest.get("atl")),
            tsb=_safe_float(latest.get("tsb")),
            eftp=_safe_float(latest.get("eftp")),
        )
    else:
        current_status = CurrentStatus()

    eftp_trend, eftp_delta = (
        _calculate_eftp_trend(wellness_df)
        if has_wellness
        else ("Ukendt", None)
    )

    return AthleteState(
        total_training_hours=total_hours,
        total_tss=total_tss,
        zones=zones,
        hard_session_count=hard_session_count,
        current_status=current_status,
        eftp_trend=eftp_trend,
        eftp_trend_delta=eftp_delta,
        has_activity_data=has_activities,
        has_wellness_data=has_wellness,
        activities_count=activities_count,
    )
