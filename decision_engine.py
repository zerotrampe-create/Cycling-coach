"""
decision_engine.py - Decision Engine & Action Plan Generator
Module 4: Goal-Aware Training Prescription
"""

from enum import Enum
from pydantic import BaseModel, Field
from typing import Optional
from aggregator import AthleteState
from rule_engine import PhysiologyReport


class AthleteGoal(str, Enum):
    INCREASE_20MIN_POWER = "INCREASE_20MIN_POWER"
    INCREASE_VO2MAX      = "INCREASE_VO2MAX"


class ActionPlan(BaseModel):
    goal: AthleteGoal
    diagnose: str
    mismatch_found: bool
    limiter: str
    recommendations: list[str] = Field(default_factory=list)
    safety_override_active: bool = False
    warnings_present: list[str] = Field(default_factory=list)


class DecisionEngine:

    def generate_plan(
        self,
        goal: AthleteGoal,
        report: PhysiologyReport,
        state: AthleteState,
    ) -> ActionPlan:

        if report.warnings:
            return self._safety_override_plan(goal, report)

        if goal == AthleteGoal.INCREASE_20MIN_POWER:
            return self._plan_increase_20min_power(goal, report, state)
        elif goal == AthleteGoal.INCREASE_VO2MAX:
            return self._plan_increase_vo2max(goal, report, state)

        return ActionPlan(
            goal=goal,
            diagnose="Mål ikke understøttet i denne version.",
            mismatch_found=False,
            limiter="Ingen analyse tilgængelig.",
            recommendations=["Vælg INCREASE_20MIN_POWER eller INCREASE_VO2MAX."],
        )

    def _safety_override_plan(self, goal, report):
        return ActionPlan(
            goal=goal,
            diagnose=(
                "KRITISK: Dine træningsdata viser alvorlige røde flag. "
                "Ingen træning kan skabe fremgang under disse betingelser."
            ),
            mismatch_found=True,
            limiter="Akut overtræning / Fatigue",
            recommendations=[
                "⛔ De næste 7 dage: 100% hvile eller ren recovery (Z1 maks 45 min/dag). "
                "Alle intervaller AFLYSES.",
                "🔄 Fokus på søvn (8+ timer) og ernæring (kulhydrat-prioritet).",
                "📊 Genanalyser dine data efter 7 dages restitution.",
                "⚠️ Konsultér din træner hvis symptomerne vedvarer.",
            ],
            safety_override_active=True,
            warnings_present=report.warnings,
        )

    def _plan_increase_20min_power(self, goal, report, state):
        mismatch = (
            report.vo2max_status == "Overstimuleret"
            or report.anaerobic_status == "Overstimuleret"
            or report.threshold_status == "Understimuleret"
        )

        if report.aerobic_base_status in ("Understimuleret", "Intensitets-kompromitteret"):
            limiter = "Manglende Aerobic Base (Fundament)"
            diagnose = "Aerobic base er utilstrækkelig. Threshold-arbejde vil ikke give udbytte uden et solidt fundament."
            recommendations = [
                "📐 De næste 14 dage: Øg Z1/Z2 volumen til minimum 70% af samlet træningstid.",
                "🔇 Suspendér alle Z5/Z6/Z7 sessioner midlertidigt.",
                "🏗️ Prioritér lange, stabile Z2 ture (2-4 timer).",
                "📈 Introducer threshold-arbejde KUN når Z2 andelen overstige
