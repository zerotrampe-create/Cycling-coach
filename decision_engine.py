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
                "📈 Introducer threshold-arbejde KUN når Z2 andelen overstiger 70%.",
            ]
        elif report.threshold_status == "Understimuleret":
            limiter = "Mangel på Threshold-stimulans (CP Density)"
            diagnose = (
                f"Threshold-tid (Z4) er kun {state.zones.threshold_min:.0f} min "
                f"over 28 dage — under minimumstærsklen på 100 min."
            )
            recommendations = [
                "⚡ De næste 14 dage: Kør 2 threshold-sessioner per uge (fx 2×20 min eller 3×15 min).",
                "📉 Reducer VO2max-arbejde til max 1 kort session/uge.",
                "🔒 Bevar Z2 volumen — reducer IKKE den aerobe base-tid.",
                "📊 Mål dine 20-minutters effekt igen om 4-6 uger.",
            ]
        elif report.anaerobic_status == "Overstimuleret":
            limiter = "For høj anaerob bias æder din aerobe kapacitet"
            diagnose = (
                f"Anaerob tid (Z6+Z7) er {state.zones.anaerobic_min:.0f} min — "
                f"over den anbefalede grænse på 40 min/28 dage."
            )
            recommendations = [
                "🚫 De næste 14 dage: Fjern ALT Z6/Z7 arbejde.",
                "🎯 Erstat med lange Z4 intervaller: fx 3×15 min ved 95-105% FTP.",
                "💤 Mindst 2 fulde hviledage per uge.",
                "🔁 For FTP-fokus er anaerobt arbejde sjældent nødvendigt.",
            ]
        else:
            limiter = "Ingen kritisk limiter identificeret"
            diagnose = "Træningsprofilen er godt afbalanceret for 20-minutters effekt. Fortsæt den nuværende plan."
            recommendations = [
                "✅ Oprethold den nuværende zone-fordeling.",
                "📈 Øg samlet TSS med 5-8% over de næste 2 uger.",
                "🔬 Næste performance test om 3-4 uger.",
                f"💡 eFTP trend er '{state.eftp_trend}' — " +
                ("hold kursen." if state.eftp_trend == "Stigende" else "overvej om belastningen er tilstrækkelig."),
            ]

        return ActionPlan(
            goal=goal,
            diagnose=diagnose,
            mismatch_found=mismatch,
            limiter=limiter,
            recommendations=recommendations,
            warnings_present=report.warnings,
        )

    def _plan_increase_vo2max(self, goal, report, state):
        mismatch = (
            report.vo2max_status == "Understimuleret"
            or report.aerobic_base_status in ("Understimuleret", "Intensitets-kompromitteret")
            or report.anaerobic_status == "Overstimuleret"
        )

        if report.aerobic_base_status in ("Understimuleret", "Intensitets-kompromitteret"):
            limiter = "Utilstrækkelig aerob base til at absorbere VO2max-arbejde"
            diagnose = "Aerob base er for svag. VO2max-intervaller kræver hurtig recovery — kun muligt med stærkt aerob fundament."
            recommendations = [
                "🏗️ De næste 14 dage: Byg aerob base op til >70% Z1/Z2.",
                "⏸️ Suspendér VO2max-intervaller midlertidigt.",
                "🔄 Kør 3-4 lange Z2 ture (90+ min) denne blok.",
                "📅 Planlæg genintroduktion af VO2max-arbejde i uge 3.",
            ]
        elif report.vo2max_status == "Understimuleret":
            limiter = "Utilstrækkelig VO2max-stimulus (for få Z5-minutter)"
            diagnose = (
                f"VO2max-tid (Z5) er kun {state.zones.vo2max_min:.0f} min "
                f"over 28 dage — under minimumsgrænsen på 30 min."
            )
            recommendations = [
                "🎯 De næste 14 dage: 2 VO2max-sessioner per uge (4×4 min ved 110-115% FTP).",
                "📐 Uge 1: 4×4 min × 2. Uge 2: 5×4 min × 2 hvis RPE tillader.",
                "🔒 Bevar Z2 volumen — VO2max erstatter Z3/Z4, ikke Z2.",
                "⚡ Minimum 48 timers restitution mellem VO2max-sessioner.",
            ]
        elif report.anaerobic_status == "Overstimuleret":
            limiter = "Anaerob overtoning blokerer VO2max-adaptationer"
            diagnose = (
                f"For meget anaerobt arbejde (Z6+Z7: {state.zones.anaerobic_min:.0f} min) "
                f"udtømmer muskelfibre der bruges i VO2max-intervaller."
            )
            recommendations = [
                "🚫 De næste 14 dage: Eliminer alt sprint- og anaerobt arbejde.",
                "🔄 Erstat med kontrollerede VO2max-intervaller: 4-5×4 min ved 110% FTP.",
                "💡 Disciplin i zoneoverholdelse er afgørende.",
                "📊 Evaluer Power:HR ratio over de næste 3 uger som VO2max-markør.",
            ]
        else:
            limiter = "Ingen kritisk limiter identificeret"
            diagnose = "VO2max-træningsprofil er godt afbalanceret. Fortsæt progressionen."
            recommendations = [
                "✅ Den nuværende struktur understøtter VO2max-udvikling.",
                "📈 Progressér med +1 interval per session hver 2. uge.",
                "🧪 Varier med 30/15s-intervaller eller 8×2 min for ny stimulans.",
                "📅 Test VO2max-fremgang om 6 uger via rampetest.",
            ]

        return ActionPlan(
            goal=goal,
            diagnose=diagnose,
            mismatch_found=mismatch,
            limiter=limiter,
            recommendations=recommendations,
            warnings_present=report.warnings,
        )
