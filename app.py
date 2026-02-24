"""
app.py - Streamlit Dashboard
Visual frontend for the Cycling Training Analysis MVP.

Run with: streamlit run app.py
"""

import streamlit as st
from data_fetcher import get_last_n_days_data
from aggregator import aggregate_28_days
from rule_engine import PhysiologyEngine
from decision_engine import DecisionEngine, AthleteGoal

# ---------------------------------------------------------------------------
# Page Configuration
# ---------------------------------------------------------------------------

st.set_page_config(
    page_title="🚴 Cycling Training Analysis",
    page_icon="🚴",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ---------------------------------------------------------------------------
# Custom CSS
# ---------------------------------------------------------------------------

st.markdown("""
<style>
    .main-header {
        font-size: 2.2rem;
        font-weight: 700;
        color: #FF6B35;
        margin-bottom: 0.2rem;
    }
    .sub-header {
        font-size: 1.0rem;
        color: #888;
        margin-bottom: 2rem;
    }
    .metric-card {
        background: #1E1E2E;
        border-radius: 12px;
        padding: 1.2rem;
        text-align: center;
        border: 1px solid #2E2E4E;
    }
    .metric-value {
        font-size: 2rem;
        font-weight: 700;
        color: #FF6B35;
    }
    .metric-label {
        font-size: 0.8rem;
        color: #aaa;
        text-transform: uppercase;
        letter-spacing: 0.05em;
    }
    .status-optimal {
        background: #1a3a2a;
        border-left: 4px solid #2ecc71;
        padding: 0.6rem 1rem;
        border-radius: 0 8px 8px 0;
        margin: 0.3rem 0;
        font-weight: 600;
        color: #2ecc71;
    }
    .status-understimuleret {
        background: #3a3a1a;
        border-left: 4px solid #f1c40f;
        padding: 0.6rem 1rem;
        border-radius: 0 8px 8px 0;
        margin: 0.3rem 0;
        font-weight: 600;
        color: #f1c40f;
    }
    .status-overstimuleret {
        background: #3a1a1a;
        border-left: 4px solid #e74c3c;
        padding: 0.6rem 1rem;
        border-radius: 0 8px 8px 0;
        margin: 0.3rem 0;
        font-weight: 600;
        color: #e74c3c;
    }
    .status-other {
        background: #1a2a3a;
        border-left: 4px solid #3498db;
        padding: 0.6rem 1rem;
        border-radius: 0 8px 8px 0;
        margin: 0.3rem 0;
        font-weight: 600;
        color: #3498db;
    }
    .warning-box {
        background: #3a1a1a;
        border: 1px solid #e74c3c;
        border-radius: 10px;
        padding: 1rem 1.2rem;
        margin: 0.5rem 0;
        color: #e74c3c;
    }
    .override-banner {
        background: #5a0a0a;
        border: 2px solid #e74c3c;
        border-radius: 10px;
        padding: 1.2rem;
        text-align: center;
        color: #ff6b6b;
        font-size: 1.1rem;
        font-weight: 700;
        margin-bottom: 1rem;
    }
    .recommendation-card {
        background: #1E1E2E;
        border-radius: 10px;
        padding: 1rem 1.2rem;
        margin: 0.5rem 0;
        border: 1px solid #2E2E4E;
        color: #ddd;
        font-size: 0.95rem;
        line-height: 1.6;
    }
    .limiter-box {
        background: #2a1f0a;
        border: 1px solid #f39c12;
        border-radius: 10px;
        padding: 1rem 1.2rem;
        color: #f39c12;
        font-weight: 600;
        font-size: 1.05rem;
    }
    .section-title {
        font-size: 1.3rem;
        font-weight: 700;
        color: #eee;
        margin: 1.5rem 0 0.8rem 0;
        padding-bottom: 0.3rem;
        border-bottom: 2px solid #FF6B35;
    }
    .mismatch-yes {
        color: #e74c3c;
        font-weight: 700;
    }
    .mismatch-no {
        color: #2ecc71;
        font-weight: 700;
    }
</style>
""", unsafe_allow_html=True)


# ---------------------------------------------------------------------------
# Helper: Status → HTML class
# ---------------------------------------------------------------------------

def status_class(status: str) -> str:
    s = status.lower()
    if "optimal" in s or "god" in s:
        return "status-optimal"
    elif "understimuleret" in s or "underudviklet" in s:
        return "status-understimuleret"
    elif "overstimuleret" in s:
        return "status-overstimuleret"
    else:
        return "status-other"


def status_icon(status: str) -> str:
    s = status.lower()
    if "optimal" in s or "god" in s:
        return "✅"
    elif "understimuleret" in s or "underudviklet" in s:
        return "⚠️"
    elif "overstimuleret" in s:
        return "🔴"
    else:
        return "🔵"


# ---------------------------------------------------------------------------
# Sidebar
# ---------------------------------------------------------------------------

with st.sidebar:
    st.markdown("## 🚴 Træningsanalyse")
    st.markdown("---")

    st.markdown("### 🎯 Dit mål")
    goal_options = {
        "Øg 20 min power (FTP)": AthleteGoal.INCREASE_20MIN_POWER,
        "Øg VO2max": AthleteGoal.INCREASE_VO2MAX,
    }
    selected_goal_label = st.selectbox(
        "Vælg dit primære træningsmål:",
        options=list(goal_options.keys()),
    )
    selected_goal = goal_options[selected_goal_label]

    st.markdown("### ⚙️ Indstillinger")
    days_lookback = st.slider(
        "Analyseperiode (dage):",
        min_value=14,
        max_value=84,
        value=28,
        step=7,
        help="Antal dage bagud der analyseres. 28 dage er standard."
    )

    st.markdown("---")

    analyze_button = st.button(
        "🔍 Analyser min træning",
        type="primary",
        use_container_width=True,
    )

    st.markdown("---")
    st.markdown(
        "<div style='color:#666; font-size:0.75rem; text-align:center;'>"
        "Deterministisk regelbaseret analyse<br>"
        "Ingen AI-gætterier — kun fysiologi"
        "</div>",
        unsafe_allow_html=True,
    )

# ---------------------------------------------------------------------------
# Main Content
# ---------------------------------------------------------------------------

st.markdown(
    '<div class="main-header">🚴 Cycling Training Analysis</div>',
    unsafe_allow_html=True
)
st.markdown(
    '<div class="sub-header">Fysiologisk analyse af dine Intervals.icu data '
    '— deterministisk, regelbaseret, evidensbaseret.</div>',
    unsafe_allow_html=True
)

# ---------------------------------------------------------------------------
# Run Pipeline on Button Click
# ---------------------------------------------------------------------------

if analyze_button:

    # ---- Fetch & process with progress feedback ------------------------
    with st.status("🔄 Henter og analyserer dine træningsdata...",
                   expanded=True) as status_widget:

        st.write("📡 Forbinder til Intervals.icu...")
        try:
            activities_df, wellness_df = get_last_n_days_data(
                n_days=days_lookback
            )
        except Exception as e:
            st.error(f"❌ Fejl ved hentning af data: {e}")
            st.stop()

        st.write("🧮 Aggregerer træningsblok...")
        try:
            state = aggregate_28_days(activities_df, wellness_df)
        except Exception as e:
            st.error(f"❌ Fejl i aggregering: {e}")
            st.stop()

        st.write("🔬 Kører fysiologisk regelmotor...")
        try:
            report = PhysiologyEngine(state).analyze()
        except Exception as e:
            st.error(f"❌ Fejl i regelmotor: {e}")
            st.stop()

        st.write("📋 Genererer handlingsplan...")
        try:
            plan = DecisionEngine().generate_plan(
                goal=selected_goal,
                report=report,
                state=state,
            )
        except Exception as e:
            st.error(f"❌ Fejl i beslutningsmotor: {e}")
            st.stop()

        status_widget.update(
            label="✅ Analyse komplet!",
            state="complete",
            expanded=False
        )

    # ====================================================================
    # SECTION 1: Training Overview Metrics
    # ====================================================================

    st.markdown(
        '<div class="section-title">📊 Træningsoverblik — '
        f'Seneste {days_lookback} dage</div>',
        unsafe_allow_html=True
    )

    col1, col2, col3, col4, col5 = st.columns(5)

    with col1:
        st.metric(
            label="⏱️ Træningstimer",
            value=f"{state.total_training_hours:.1f}h",
            help="Samlet bevægelsestid for perioden"
        )
    with col2:
        st.metric(
            label="📈 Total TSS",
            value=f"{state.total_tss:.0f}",
            help="Training Stress Score — samlet belastning"
        )
    with col3:
        st.metric(
            label="🔥 CTL (Fitness)",
            value=f"{state.current_status.ctl or 'N/A'}",
            help="Chronic Training Load — 42-dages fitness-indikator"
        )
    with col4:
        tsb = state.current_status.tsb
        tsb_display = f"{tsb:.1f}" if tsb is not None else "N/A"
        delta_color = "normal"
        st.metric(
            label="⚡ TSB (Form)",
            value=tsb_display,
            help="Training Stress Balance — positiv = frisk, negativ = træt"
        )
    with col5:
        st.metric(
            label="💪 eFTP",
            value=f"{state.current_status.eftp or 'N/A'}W",
            delta=f"{state.eftp_trend_delta:+.1f}W trend"
            if state.eftp_trend_delta is not None else None,
            help="Estimeret Functional Threshold Power"
        )

    # Zone distribution bar chart
    st.markdown("#### Zonefordeling (minutter)")
    zone_data = {
        "Zone": ["Base (Z1+Z2)", "Tempo/SS (Z3)", "Threshold (Z4)",
                 "VO2max (Z5)", "Anaerob (Z6+Z7)"],
        "Minutter": [
            state.zones.base_time_min,
            state.zones.sweetspot_tempo_min,
            state.zones.threshold_min,
            state.zones.vo2max_min,
            state.zones.anaerobic_min,
        ],
        "Farve": ["#2ecc71", "#3498db", "#f39c12", "#e67e22", "#e74c3c"]
    }

    import pandas as pd
    zone_df = pd.DataFrame(zone_data).set_index("Zone")
    st.bar_chart(zone_df["Minutter"], color="#FF6B35")

    # ====================================================================
    # SECTION 2: Safety Override Banner
    # ====================================================================

    if plan.safety_override_active:
        st.markdown(
            '<div class="override-banner">'
            '⛔ SIKKERHEDSOVERRIDE AKTIV — '
            'Kritiske røde flag er opdaget. '
            'Al normal analyse er suspenderet.'
            '</div>',
            unsafe_allow_html=True
        )

    # ====================================================================
    # SECTION 3: Physiological Report
    # ====================================================================

    st.markdown(
        '<div class="section-title">🔬 Fysiologisk Rapport</div>',
        unsafe_allow_html=True
    )

    if report.analysis_confidence == "Ingen data":
        st.warning("⚠️ Ingen træningsdata fundet for den valgte periode.")
    else:
        st.markdown(
            f"**Analysekvalitet:** `{report.analysis_confidence}` &nbsp;|&nbsp; "
            f"**Aktiviteter:** `{state.activities_count}` &nbsp;|&nbsp; "
            f"**Hårde sessioner (IF ≥ 0.85):** `{report.hard_session_count}`"
        )

        col_left, col_right = st.columns(2)

        dimensions = [
            ("🏔️ Aerobic Base", report.aerobic_base_status),
            ("⚡ Threshold (Z4)", report.threshold_status),
            ("🔥 VO2max (Z5)", report.vo2max_status),
            ("💥 Anaerob (Z6+Z7)", report.anaerobic_status),
            ("🛡️ Fatigue Resistance", report.fatigue_resistance_status),
        ]

        for i, (label, status) in enumerate(dimensions):
            col = col_left if i % 2 == 0 else col_right
            with col:
                icon = status_icon(status)
                css_class = status_class(status)
                st.markdown(
                    f'<div class="{css_class}">'
                    f'{icon} <strong>{label}</strong><br>'
                    f'<span style="font-size:1.1rem">{status}</span>'
                    f'</div>',
                    unsafe_allow_html=True
                )

        # Base percentage detail
        if report.base_pct is not None:
            pct = report.base_pct * 100
            color = "#2ecc71" if pct >= 70 else "#f1c40f"
            st.markdown(
                f"<div style='margin-top:0.8rem; color:{color};'>"
                f"📐 Aerob base-andel (Z1+Z2): "
                f"<strong>{pct:.1f}%</strong> "
                f"(mål: ≥70%)</div>",
                unsafe_allow_html=True
            )

    # Warnings
    if report.warnings:
        st.markdown("#### ⚠️ Røde Flag")
        for warning in report.warnings:
            st.markdown(
                f'<div class="warning-box">⚠️ {warning}</div>',
                unsafe_allow_html=True
            )

    # ====================================================================
    # SECTION 4: 14-Day Action Plan
    # ====================================================================

    st.markdown(
        '<div class="section-title">📋 14-Dages Handlingsplan</div>',
        unsafe_allow_html=True
    )

    # Goal + Mismatch header
    mismatch_html = (
        '<span class="mismatch-yes">Ja — træning matcher IKKE målet</span>'
        if plan.mismatch_found
        else '<span class="mismatch-no">Nej — træning er i god overensstemmelse</span>'
    )

    col_goal, col_mismatch = st.columns(2)
    with col_goal:
        st.markdown(
            f"**🎯 Mål:** `{selected_goal_label}`"
        )
    with col_mismatch:
        st.markdown(
            f"**🔄 Mismatch:** {mismatch_html}",
            unsafe_allow_html=True
        )

    # Diagnose
    st.markdown("#### 🩺 Diagnose")
    st.info(plan.diagnose)

    # Primary Limiter
    st.markdown("#### 🚧 Primær Limiter")
    st.markdown(
        f'<div class="limiter-box">⚠️ {plan.limiter}</div>',
        unsafe_allow_html=True
    )

    # Recommendations
    st.markdown("#### 💡 Anbefalinger")
    for i, rec in enumerate(plan.recommendations, 1):
        st.markdown(
            f'<div class="recommendation-card">'
            f'<strong>#{i}</strong> &nbsp; {rec}'
            f'</div>',
            unsafe_allow_html=True
        )

    # ====================================================================
    # SECTION 5: Raw JSON (collapsible, for debugging)
    # ====================================================================

    with st.expander("🔧 Rådata (JSON) — til debugging"):
        st.json({
            "state": state.model_dump(),
            "report": report.model_dump(),
            "plan": plan.model_dump(),
        })

# ---------------------------------------------------------------------------
# Default state (before button is clicked)
# ---------------------------------------------------------------------------

else:
    st.markdown("---")
    st.markdown(
        """
        <div style='text-align:center; padding: 3rem; color: #666;'>
            <div style='font-size: 4rem'>🚴</div>
            <div style='font-size: 1.3rem; margin-top: 1rem; color: #888;'>
                Vælg dit mål i sidebaren og tryk
                <strong style='color:#FF6B35'>'Analyser min træning'</strong>
            </div>
            <div style='font-size: 0.9rem; margin-top: 0.8rem; color: #555;'>
                Systemet henter dine data fra Intervals.icu og identificerer
                din fysiologiske limiter på under 10 sekunder.
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )
