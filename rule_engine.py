"""
rule_engine.py - Physiological Rule Engine
Module 3: Expert System for Cycling Training Analysis
"""

from pydantic import BaseModel, Field
from typing import Optional
from aggregator import AthleteState


class PhysiologyReport(BaseModel):
    aerobic_base_status: str = "Ukendt"
    threshold_status: str = "Ukendt"
    vo2max_status: str = "Ukendt"
    anaerobic_status: str = "Ukendt"
    fatigue_resistance_status: str = "Ukendt"
    base_pct: Optional[float] = None
    hard_session_count: int = 0
    warnings: list[str] = Field(default_factory=list)
    analysis_confidence: str = "Høj"


class PhysiologyEngine:

    def __init__(self, state: AthleteState):
        self.state = state
        self.warnings: list[str] = []

    def analyze(self) -> PhysiologyReport:
        s = self.state

        if not s.has_activity_data and not s.has_wellness_data:
            return PhysiologyReport(
                analysis_confidence="Ingen data",
                warnings=["Advarsel: Ingen aktivitets- eller wellnessdata fundet."]
            )

        confidence = "Høj" if (s.has_activity_data and s.has_wellness_data) else "Lav"

        aerobic_base_status, base_pct = self._check_aerobic_base()
        threshold_status         = self._check_threshold()
        vo2max_status            = self._check_vo2max()
        anaerobic_status         = self._check_anaerobic()
        fatigue_resistance_status = self._check_fatigue_resistance()

        self._check_warnings()

        return PhysiologyReport(
            aerobic_base_status=aerobic_base_status,
            threshold_status=threshold_status,
            vo2max_status=vo2max_status,
            anaerobic_status=anaerobic_status,
            fatigue_resistance_status=fatigue_resistance_status,
            base_pct=base_pct,
            hard_session_count=self.state.hard_session_count,
            warnings=self.warnings,
            analysis_confidence=confidence,
        )

    def _check_aerobic_base(self):
        hours = self.state.total_training_hours
        zones = self.state.zones

        total_min = hours * 60
        if total_min <= 0:
            return "Understimuleret", None

        base_pct = round(zones.base_time_min / total_min, 3)

        if hours < 16:
            return "Understimuleret", base_pct
        if base_pct >= 0.70:
            return "Optimal", base_pct
        else:
            return "Intensitets-kompromitteret", base_pct

    def _check_threshold(self) -> str:
        mins = self.state.zones.threshold_min
        if mins < 100:
            return "Understimuleret"
        elif mins <= 240:
            return "Optimal"
        else:
            return "Overstimuleret"

    def _check_vo2max(self) -> str:
        mins = self.state.zones.vo2max_min
        if mins < 30:
            return "Understimuleret"
        elif mins <= 80:
            return "Optimal"
        else:
            return "Overstimuleret"

    def _check_anaerobic(self) -> str:
        mins = self.state.zones.anaerobic_min
        if mins < 15:
            return "Understimuleret"
        elif mins <= 40:
            return "Optimal"
        else:
            return "Overstimuleret"

    def _check_fatigue_resistance(self) -> str:
        ctl = self.state.current_status.ctl
        if ctl is None:
            return "Ukendt"
        return "God" if ctl >= 50 else "Underudviklet"

    def _check_warnings(self) -> None:
        status = self.state.current_status

        if status.tsb is not None and status.tsb < -25:
            self.warnings.append(
                f"Advarsel: For høj fatigue (TSB = {status.tsb:.1f} < -25). "
                f"Øget risiko for overtræning. Overvej 3-5 dages aktiv restitution."
            )

        if self.state.hard_session_count > 10:
            self.warnings.append(
                f"Advarsel: For mange hårde pas ({self.state.hard_session_count} "
                f"sessioner med IF ≥ 0.85 på 28 dage > 10). "
                f"Risiko for kronisk træthed og stagnation."
            )

        if self.state.eftp_trend == "Faldende":
            delta_str = (
                f" (Δ {self.state.eftp_trend_delta:+.1f}W)"
                if self.state.eftp_trend_delta is not None else ""
            )
            self.warnings.append(
                f"Advarsel: Faldende FTP-trend{delta_str} over 28 dage. "
                f"Overvej reduceret intensitet eller øget restitution."
            )
