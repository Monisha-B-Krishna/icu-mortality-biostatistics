"""ICU Mortality & Hospital Quality Study - interactive dashboard.

Run locally:   streamlit run app.py
All numbers are read from the files the notebooks wrote (dashboard_data/, results/, data/india/).

Colour system (one meaning per colour):
  TEAL  = good / our bedside model / fewer deaths than expected
  RED   = danger / raises risk / more deaths than expected
  AMBER = warning / needs caution
  GREY  = context (comparisons, reference lines, "as expected")
"""
import json
import math
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

ROOT = Path(__file__).parent
st.set_page_config(page_title="ICU Mortality & Hospital Quality Study", page_icon=":material/monitor_heart:", layout="wide")

# ---------------------------------------------------------------- colours and style
TEAL, TEAL_LIGHT = "#0F766E", "#99D5CF"
RED, RED_LIGHT = "#C0392B", "#F2B8B0"
AMBER = "#D97706"
INDIGO = "#4F46E5"
INK, MUTED, GRID, CONTEXT = "#1F2933", "#6B7280", "#E5E7EB", "#A3AAB5"

st.markdown(f"""
<style>
  .block-container {{padding-top: 1.6rem; max-width: 1350px;}}
  h1, h2, h3 {{color: {INK}; letter-spacing: -0.01em;}}
  .hero {{background: linear-gradient(135deg, #F0FDFA 0%, #FFFFFF 65%); border: 1px solid #CCEDE9;
          border-radius: 14px; padding: 1.3rem 1.6rem; margin-bottom: 1.1rem;}}
  .hero h1 {{margin: 0 0 .4rem 0; font-size: 2.05rem;}}
  .hero p {{margin: 0; font-size: 1.08rem; color: {INK}; line-height: 1.55;}}
  .hero .sub {{margin-top: .55rem; font-size: .86rem; color: {MUTED};}}
  .hl-teal {{color: {TEAL}; font-weight: 700;}}
  .hl-red {{color: {RED}; font-weight: 700;}}
  .hl-amber {{color: {AMBER}; font-weight: 700;}}
  .kpi {{background: #FFFFFF; border: 1px solid {GRID}; border-left: 6px solid var(--c); border-radius: 12px;
         padding: .85rem 1rem; min-height: 132px; box-shadow: 0 1px 2px rgba(0,0,0,.04);}}
  .kpi .label {{font-size: .80rem; color: {MUTED}; text-transform: uppercase; letter-spacing: .04em;}}
  .kpi .value {{font-size: 2rem; font-weight: 700; color: var(--c); line-height: 1.15; margin: .15rem 0;}}
  .kpi .note {{font-size: .82rem; color: {MUTED}; line-height: 1.35;}}
  .callout {{border-radius: 10px; padding: .8rem 1rem; margin: .4rem 0 .8rem 0; font-size: .95rem; line-height: 1.5;
             background: var(--bg); border-left: 5px solid var(--c);}}
  .risk-box {{border-radius: 14px; padding: 1.2rem 1.4rem; background: var(--bg); border: 2px solid var(--c); text-align: center;}}
  .risk-box .num {{font-size: 3.4rem; font-weight: 800; color: var(--c); line-height: 1;}}
  .risk-box .band {{font-size: 1.15rem; font-weight: 700; color: var(--c); margin-top: .3rem;}}
  .risk-box .cmp {{font-size: .9rem; color: {MUTED}; margin-top: .25rem;}}
  .ms {{font-family: "Material Symbols Rounded"; font-weight: normal; font-style: normal; line-height: 1; vertical-align: -0.15em;
         display: inline-block; -webkit-font-feature-settings: "liga"; font-feature-settings: "liga";}}
  .hero .ms {{font-size: 2.3rem; color: {TEAL}; margin-right: .35rem; vertical-align: -0.28em;}}
  .kpi .ms {{font-size: 1.05rem; color: var(--c); margin-right: .3rem; vertical-align: -0.2em;}}
  .callout .ms {{font-size: 1.25rem; color: var(--c); margin-right: .35rem; vertical-align: -0.25em;}}
  .stTabs [data-baseweb="tab"] {{font-size: 1rem; font-weight: 600;}}
  .stTabs [aria-selected="true"] {{color: {TEAL} !important;}}
</style>
""", unsafe_allow_html=True)


def kpi(col, label, value, note, color, icon="analytics"):
    col.markdown(f'<div class="kpi" style="--c:{color}"><div class="label"><span class="ms">{icon}</span>{label}</div>'
                 f'<div class="value">{value}</div><div class="note">{note}</div></div>', unsafe_allow_html=True)


def callout(text, color=TEAL, bg="#F0FDFA", icon="lightbulb"):
    st.markdown(f'<div class="callout" style="--c:{color};--bg:{bg}"><span class="ms">{icon}</span>{text}</div>', unsafe_allow_html=True)


def style(fig, title, height=420, legend=True):
    """One clean look for every chart: white background, light grid, title states the finding."""
    fig.update_layout(
        title=dict(text=title, font=dict(size=16, color=INK), x=0, xanchor="left"),
        template="plotly_white", height=height, font=dict(family="Inter, Segoe UI, sans-serif", size=13, color=INK),
        margin=dict(l=10, r=10, t=60, b=10), showlegend=legend,
        legend=dict(orientation="h", yanchor="bottom", y=1.0, xanchor="right", x=1, title=None),
        hoverlabel=dict(bgcolor="white", font_size=13),
    )
    fig.update_xaxes(gridcolor=GRID, zeroline=False, linecolor=CONTEXT)
    fig.update_yaxes(gridcolor=GRID, zeroline=False, linecolor=CONTEXT)
    return fig


def show(fig, where=st):
    where.plotly_chart(fig, width="stretch", config={"displaylogo": False})


@st.cache_data
def rows(name):
    """Rows of one dashboard_data/<name>.json file."""
    return pd.DataFrame(json.loads((ROOT / "dashboard_data" / f"{name}.json").read_text())["rows"])


@st.cache_data
def csv(path):
    return pd.read_csv(ROOT / path)


k = rows("kpis").iloc[0]

# ---------------------------------------------------------------- header
st.markdown(f"""
<div class="hero">
  <h1><span class="ms">monitor_heart</span>ICU Mortality &amp; Hospital Quality Study</h1>
  <p>A bedside model built from 13 first-day measurements predicts in-hospital death
  <span class="hl-teal">as well as APACHE IV</span> (AUC {k.model_auc} vs {k.apache_auc}),
  while APACHE IV <span class="hl-red">over-predicts deaths by {int(k.apache_overpredict_pct)}%</span>.</p>
  <p class="sub">{int(k.patients):,} ICU stays · {int(k.hospitals)} hospitals · WiDS Datathon 2020 (MIT GOSSIS) + official Indian data (SRS, Census,
  Technical Group projections) · Biostatistics project (MDS531C) · Monisha, MSc Data Science, CHRIST University</p>
</div>""", unsafe_allow_html=True)

c = st.columns(5)
kpi(c[0], "In-hospital mortality", f"{k.mortality_pct}%", "Share of ICU patients who died before discharge", MUTED, "groups")
kpi(c[1], "Bedside model AUC", k.model_auc, f"vs APACHE IV {k.apache_auc}: no real difference", TEAL, "verified")
kpi(c[2], "APACHE IV over-prediction", f"{int(k.apache_overpredict_pct)}%", "More deaths predicted than happened", AMBER, "report")
kpi(c[3], "Excess-death hospitals", f"{int(k.hosp_higher)} / {int(k.hosp_assessed)}", "After adjusting for case-mix", RED, "emergency")
kpi(c[4], "ICU-to-ICU variation", f"MOR {k.mor_icu}", f"vs {k.mor_hospital} between hospitals", INDIGO, "compare_arrows")
st.write("")

tabs = st.tabs([":material/calculate: Risk calculator", ":material/insights: Model performance", ":material/warning: Who is at risk",
                ":material/local_hospital: Hospital quality", ":material/public: India population health", ":material/menu_book: Methods"])

# ---------------------------------------------------------------- risk calculator
with tabs[0]:
    st.subheader("Mortality risk calculator")
    st.caption("Enter first-24-hour values. Estimate from this study's logistic regression. Teaching tool, not validated for clinical use.")
    coef = rows("model_coef").set_index("term").coef
    left, right = st.columns([3, 2], gap="large")
    with left:
        a, b = st.columns(2)
        v = {
            "age": a.number_input("Age (years)", 16, 89, 65),
            "gcs_total": b.number_input("GCS, consciousness (3–15)", 3, 15, 15),
            "d1_heartrate_max": a.number_input("Highest heart rate (bpm)", 30, 200, 100),
            "d1_sysbp_min": b.number_input("Lowest systolic BP (mmHg)", 40, 200, 95),
            "d1_spo2_min": a.number_input("Lowest SpO₂ (%)", 50, 100, 93),
            "d1_resprate_max": b.number_input("Highest respiratory rate (/min)", 5, 60, 26),
            "d1_temp_min": a.number_input("Lowest temperature (°C)", 32.0, 40.0, 36.4, step=0.1),
        }
        checks = {"ventilated_apache": "On a ventilator", "elective_surgery": "Planned (elective) surgery", "sepsis": "Sepsis",
                  "cirrhosis": "Cirrhosis", "solid_tumor_with_metastasis": "Metastatic cancer", "immunosuppression": "Immunosuppressed"}
        cc = st.columns(3)
        for i, (key, label) in enumerate(checks.items()):
            v[key] = int(cc[i % 3].checkbox(label))
    lp = coef["Intercept"] + sum(coef[key] * val for key, val in v.items())
    risk = 100 / (1 + math.exp(-lp))
    band, col, bg = ((("Low risk", TEAL, "#F0FDFA") if risk < 5 else ("Moderate risk", AMBER, "#FFFBEB") if risk < 15
                      else ("High risk", RED, "#FEF2F2") if risk < 30 else ("Very high risk", "#7F1D1D", "#FEE2E2")))
    with right:
        st.markdown(f'<div class="risk-box" style="--c:{col};--bg:{bg}"><div class="cmp">Estimated chance of dying in hospital</div>'
                    f'<div class="num">{risk:.1f}%</div><div class="band">{band}</div>'
                    f'<div class="cmp">{risk / k.mortality_pct:.1f}× the average ICU patient ({k.mortality_pct}%)</div></div>', unsafe_allow_html=True)
        g = go.Figure(go.Indicator(mode="gauge", value=risk, gauge=dict(
            axis=dict(range=[0, 60], ticksuffix="%"), bar=dict(color=col, thickness=0.35),
            steps=[dict(range=[0, 5], color="#E6F4F1"), dict(range=[5, 15], color="#FEF3C7"), dict(range=[15, 30], color="#FDE2DE"),
                   dict(range=[30, 60], color="#FBCFC8")],
            threshold=dict(line=dict(color=INK, width=3), thickness=0.8, value=float(k.mortality_pct)))))
        show(style(g, "Black line = average patient", height=210, legend=False))
        base = {"age": 65, "gcs_total": 15, "d1_heartrate_max": 100, "d1_sysbp_min": 95, "d1_spo2_min": 93, "d1_resprate_max": 26, "d1_temp_min": 36.4}
        names = {"age": "Age", "gcs_total": "Consciousness (GCS)", "d1_heartrate_max": "Heart rate", "d1_sysbp_min": "Low blood pressure",
                 "d1_spo2_min": "Oxygen saturation", "d1_resprate_max": "Breathing rate", "d1_temp_min": "Low temperature", **checks}
        drivers = sorted(((names[key], coef[key] * (val - base.get(key, 0))) for key, val in v.items()), key=lambda t: -abs(t[1]))
        drivers = [d for d in drivers if abs(d[1]) > 0.05][:4]
        if drivers:
            st.markdown("**Biggest drivers vs a typical patient**")
            for n, d in drivers:
                st.markdown(f"<span style='color:{RED if d > 0 else TEAL};font-weight:600'>{'▲' if d > 0 else '▼'} {n}</span> "
                            f"<span style='color:{MUTED}'>odds ×{math.exp(d):.2f}</span>", unsafe_allow_html=True)

# ---------------------------------------------------------------- model performance
with tabs[1]:
    callout(f"<b>Headline:</b> 13 bedside variables match APACHE IV's 140+ inputs. AUC difference 95% CI "
            f"<b>{k.auc_diff_lo} to {k.auc_diff_hi}</b> crosses zero, so no real difference, and our model is better calibrated.")
    a, b = st.columns(2, gap="large")
    roc = rows("roc")
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=[0, 1], y=[0, 1], mode="lines", line=dict(color=CONTEXT, dash="dot"), name="Chance", hoverinfo="skip"))
    for name, color, width in [("APACHE IV", CONTEXT, 2.5), ("Bedside model", TEAL, 3.5)]:
        r = roc[roc.model == name].sort_values(["fpr", "tpr"])
        fig.add_trace(go.Scatter(x=r.fpr, y=r.tpr, mode="lines", name=f"{name} (AUC {k.model_auc if name == 'Bedside model' else k.apache_auc})",
                                 line=dict(color=color, width=width), hovertemplate="False alarms %{x:.0%}<br>Deaths caught %{y:.0%}"))
    fig.update_xaxes(title="False-alarm rate (1 − specificity)", tickformat=".0%")
    fig.update_yaxes(title="Deaths caught (sensitivity)", tickformat=".0%")
    show(style(fig, "Both scores rank patients equally well"), a)
    cal = rows("calibration")
    m = math.ceil(max(cal.predicted_pct.max(), cal.observed_pct.max()) / 10) * 10
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=[0, m], y=[0, m], mode="lines", line=dict(color=CONTEXT, dash="dot"), name="Perfect calibration", hoverinfo="skip"))
    fig.add_trace(go.Scatter(x=cal.predicted_pct, y=cal.observed_pct, mode="lines+markers", name="Bedside model",
                             line=dict(color=TEAL, width=3), marker=dict(size=10, color=TEAL, line=dict(color="white", width=2)),
                             hovertemplate="Predicted %{x}%<br>Observed %{y}%"))
    fig.update_xaxes(title="Predicted mortality %"); fig.update_yaxes(title="Observed mortality %")
    show(style(fig, "Predictions match what actually happened"), b)

    orr = rows("odds_ratios").sort_values("odds_ratio")
    colors = np.where(orr.odds_ratio > 1, RED, TEAL)
    fig = go.Figure(go.Scatter(x=orr.odds_ratio, y=orr.label, mode="markers",
                               error_x=dict(type="data", symmetric=False, array=orr.ci_high - orr.odds_ratio,
                                            arrayminus=orr.odds_ratio - orr.ci_low, color=CONTEXT, thickness=2),
                               marker=dict(size=13, color=colors, line=dict(color="white", width=1.5)),
                               hovertemplate="%{y}<br>OR %{x:.2f}<extra></extra>"))
    fig.add_vline(x=1, line_dash="dash", line_color=MUTED, annotation_text="no effect", annotation_position="bottom right", annotation_font_color=MUTED)
    fig.update_xaxes(type="log", title="Odds ratio (log scale)", tickvals=[0.25, 0.5, 1, 2, 4], ticktext=["0.25", "0.5", "1", "2", "4"], minor=dict(showgrid=False))
    show(style(fig, "Red raises the odds of death, teal lowers them", height=520, legend=False))

    st.subheader("APACHE IV as a screening test")
    st.caption("Like a smoke alarm: a low cut-off catches nearly every death but raises many false alarms.")
    cut = rows("apache_cutoffs").rename(columns={"cutoff": "Flag if risk ≥", "sensitivity_pct": "Sensitivity %", "specificity_pct": "Specificity %",
                                                 "ppv_pct": "PPV %", "npv_pct": "NPV %", "flagged_pct": "Flagged %"})
    st.dataframe(cut.style.background_gradient(cmap="BuGn", subset=["Sensitivity %", "Specificity %"]).format({"Flag if risk ≥": "{:.2f}", "Sensitivity %": "{:.1f}", "Specificity %": "{:.1f}", "PPV %": "{:.1f}", "NPV %": "{:.1f}", "Flagged %": "{:.1f}"}),
                 hide_index=True, width="stretch")

# ---------------------------------------------------------------- who is at risk
with tabs[2]:
    a, b = st.columns(2, gap="large")
    age = rows("mort_age")
    reds = ["#FDE2DE", "#F9C4BB", "#F19C8F", "#E36D5E", "#CF4636", RED]
    fig = go.Figure(go.Bar(x=age.age_group, y=age.mortality_pct, marker_color=reds[:len(age)], text=[f"{x}%" for x in age.mortality_pct],
                           textposition="outside", hovertemplate="Age %{x}<br>Mortality %{y}%<extra></extra>"))
    fig.update_xaxes(title="Age group"); fig.update_yaxes(title="Mortality %", range=[0, age.mortality_pct.max() * 1.2])
    show(style(fig, "Risk climbs steadily with age", legend=False), a)
    icu = rows("icu_rates").sort_values("standardised_pct")
    fig = go.Figure()
    for i, r in icu.reset_index(drop=True).iterrows():
        fig.add_trace(go.Scatter(x=[r.crude_pct, r.standardised_pct], y=[r.icu_type] * 2, mode="lines", line=dict(color=GRID, width=6),
                                 showlegend=False, hoverinfo="skip"))
    fig.add_trace(go.Scatter(x=icu.crude_pct, y=icu.icu_type, mode="markers", name="Crude", marker=dict(size=12, color=CONTEXT)))
    top = icu.standardised_pct == icu.standardised_pct.max()
    fig.add_trace(go.Scatter(x=icu.standardised_pct, y=icu.icu_type, mode="markers", name="Age-standardised",
                             marker=dict(size=14, color=np.where(top, RED, TEAL), line=dict(color="white", width=1.5))))
    fig.update_xaxes(title="Mortality %", ticksuffix="%")
    show(style(fig, "Medical ICUs stay highest even after age adjustment"), b)

    st.subheader("Risk of death by exposure (cohort view)")
    ex = rows("exposures").sort_values("relative_risk", ascending=False).rename(columns={
        "exposure": "Exposure", "risk_exposed_pct": "Died if present %", "risk_unexposed_pct": "Died if absent %",
        "relative_risk": "Relative risk", "rr_ci": "95% CI", "odds_ratio": "Odds ratio"})
    st.dataframe(ex.style.map(lambda x: f"color:{RED};font-weight:700" if x > 1 else f"color:{TEAL};font-weight:700", subset=["Relative risk"])
                 .format({"Died if present %": "{:.1f}", "Died if absent %": "{:.1f}", "Relative risk": "{:.2f}", "Odds ratio": "{:.2f}"}),
                 hide_index=True, width="stretch")
    a, b = st.columns(2)
    with a:
        callout(f"<b>Diabetes paradox:</b> crude OR {k.diab_crude_or}, still <b>{k.diab_adj_or}</b> after adjusting for age, diagnosis and severity. "
                "This points to unmeasured confounding or selection bias, not protection.", AMBER, "#FFFBEB", "help")
    with b:
        callout(f"<b>Missing tests carry information:</b> patients with lactate measured died <b>{k.lactate_measured_pct}%</b> of the time vs "
                f"{k.lactate_not_pct}% without, because doctors order it when worried.", AMBER, "#FFFBEB", "science")

# ---------------------------------------------------------------- hospital quality
with tabs[3]:
    smr = rows("smr")
    callout(f"<b>{int(k.hosp_higher)} of {int(k.hosp_assessed)}</b> hospitals have <span class='hl-red'>more deaths than expected</span> and "
            f"{int(k.hosp_lower)} have <span class='hl-teal'>fewer</span>, after adjusting for how sick their patients were.", RED, "#FEF2F2", "local_hospital")
    e = np.geomspace(smr.expected.min() * 0.9, smr.expected.max() * 1.1, 200)
    fig = go.Figure()
    for z, op, name in [(3.09, 0.06, "99.8% limits"), (1.96, 0.10, "95% limits")]:
        fig.add_trace(go.Scatter(x=np.r_[e, e[::-1]], y=np.r_[1 + z / np.sqrt(e), np.maximum(1 - z / np.sqrt(e[::-1]), 0)], fill="toself",
                                 fillcolor=f"rgba(107,114,128,{op})", line=dict(width=0), name=name, hoverinfo="skip"))
    for status, color, size in [("As expected", CONTEXT, 8), ("Lower than expected", TEAL, 11), ("Higher than expected", RED, 13)]:
        s = smr[smr.status == status]
        fig.add_trace(go.Scatter(x=s.expected, y=s.smr, mode="markers", name=status,
                                 marker=dict(size=size, color=color, line=dict(color="white", width=1)),
                                 customdata=s[["hospital", "admissions", "observed", "ci_low", "ci_high"]],
                                 hovertemplate="Hospital %{customdata[0]}<br>%{customdata[1]:,} admissions<br>Observed %{customdata[2]} vs "
                                               "expected %{x:.1f}<br>SMR %{y:.2f} (95% CI %{customdata[3]}–%{customdata[4]})<extra></extra>"))
    fig.add_hline(y=1, line_color=INK, line_width=1)
    fig.update_xaxes(type="log", title="Expected deaths (log scale)"); fig.update_yaxes(title="SMR (observed ÷ expected)")
    show(style(fig, "Red dots sit above the funnel: more deaths than chance explains", height=540))
    st.caption("Shaded funnel = range explained by chance; small hospitals get wider limits. A flag prompts an audit, not blame.")
    st.subheader("Hospitals with more deaths than expected")
    flagged = (smr[smr.status == "Higher than expected"].sort_values("smr", ascending=False).drop(columns="status")
               .rename(columns={"hospital": "Hospital", "admissions": "Admissions", "observed": "Observed deaths", "expected": "Expected deaths",
                                "smr": "SMR", "ci_low": "95% CI low", "ci_high": "95% CI high"}))
    st.dataframe(flagged.style.background_gradient(cmap="Reds", subset=["SMR"]).format({"Expected deaths": "{:.1f}", "SMR": "{:.2f}",
                 "95% CI low": "{:.2f}", "95% CI high": "{:.2f}"}), hide_index=True, width="stretch")

# ---------------------------------------------------------------- India
with tabs[4]:
    lt = {g: csv(f"results/tables/india/life_table_{g.lower()}.csv") for g in ["Total", "Male", "Female", "Rural", "Urban"]}
    c = st.columns(5)
    life_col = {"Total": MUTED, "Male": CONTEXT, "Female": INDIGO, "Rural": AMBER, "Urban": TEAL}
    for i, g in enumerate(lt):
        kpi(c[i], f"Life expectancy · {g}", f"{lt[g].ex[0]:.1f}", "years at birth (SRS 2016–20)", life_col[g], "favorite")
    st.write("")
    a, b = st.columns(2, gap="large")
    fig = go.Figure()
    for g in ["Male", "Female", "Rural", "Urban"]:
        fig.add_trace(go.Scatter(x=lt[g].x, y=lt[g].lx / 100, mode="lines", name=g,
                                 line=dict(color=life_col[g], width=3.5 if g in ("Urban", "Rural") else 2, dash="solid" if g in ("Urban", "Rural") else "dot"),
                                 hovertemplate=f"{g}<br>Age %{{x}}: %{{y:.0f}} of 1,000 alive<extra></extra>"))
    fig.update_xaxes(title="Age"); fig.update_yaxes(title="Survivors per 1,000 births")
    show(style(fig, "Urban Indians live 4.5 years longer than rural"), a)
    pop, tg = csv("data/india/census_population_1901_2011.csv"), csv("data/india/tg_projections_2011_2036.csv")
    proj = csv("results/tables/india/projection_comparison.csv")
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=pop.year, y=pop.pop_m, mode="markers", name="Census", marker=dict(size=9, color=INK)))
    fig.add_trace(go.Scatter(x=[2011, *proj.year], y=[1210.9, *proj.exponential], mode="lines", name="If 2001–11 growth continued",
                             line=dict(color=CONTEXT, dash="dash", width=2)))
    fig.add_trace(go.Scatter(x=tg.year, y=tg.total_m, mode="lines+markers", name="Official projection", line=dict(color=TEAL, width=3.5),
                             marker=dict(size=8)))
    fig.update_xaxes(title="Year"); fig.update_yaxes(title="Population (millions)")
    show(style(fig, "Growth is slowing below the simple trend"), b)

    dem = csv("results/tables/india/icu_demand_index.csv")
    mid = [col for col in dem.columns if col.startswith("index_p60")]
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=dem.year, y=dem[mid[-1]], mode="lines", line=dict(width=0), showlegend=False, hoverinfo="skip"))
    fig.add_trace(go.Scatter(x=dem.year, y=dem[mid[0]], mode="lines", fill="tonexty", line=dict(width=0), fillcolor="rgba(192,57,43,0.13)",
                             name="Uncertainty range"))
    fig.add_trace(go.Scatter(x=dem.year, y=dem.pop_index, mode="lines+markers", name="Population", line=dict(color=CONTEXT, width=2.5)))
    fig.add_trace(go.Scatter(x=dem.year, y=dem[mid[1]], mode="lines+markers", name="ICU demand", line=dict(color=RED, width=4), marker=dict(size=9)))
    fig.add_hline(y=100, line_color=GRID)
    end_d, end_p = dem[mid[1]].iloc[-1], dem.pop_index.iloc[-1]
    fig.add_annotation(x=2036, y=end_d, text=f"<b>+{end_d - 100:.0f}%</b>", showarrow=False, xanchor="left", xshift=10, font=dict(color=RED, size=16))
    fig.add_annotation(x=2036, y=end_p, text=f"+{end_p - 100:.0f}%", showarrow=False, xanchor="left", xshift=10, font=dict(color=MUTED, size=14))
    fig.update_xaxes(title="Year", range=[2009, 2039]); fig.update_yaxes(title="Index (2021 = 100)")
    show(style(fig, "ICU demand grows more than three times faster than the population", height=460))
    callout(f"By 2036 ICU demand rises about <span class='hl-red'>{end_d - 100:.0f}%</span> while the population grows only "
            f"{end_p - 100:.0f}%, because the 60+ population grows 65%. Planning ICU beds by population alone would under-provide. "
            "Assumes constant age-specific ICU use and a US ICU age mix.", RED, "#FEF2F2", "trending_up")

# ---------------------------------------------------------------- methods
with tabs[5]:
    st.markdown("""
**Data.** WiDS Datathon 2020 (MIT GOSSIS): first-24-hour data on adult ICU stays, mainly US hospitals; outcome = death before discharge.
Indian data: SRS Abridged Life Tables 2016–20, SRS fertility 2020, Census of India 1901–2011, Technical Group projections 2011–2036.

**Methods by unit.** (1) Variable types, descriptives, sensitivity/specificity/PPV/NPV, ROC. (2) t, Z, F, Bartlett, ANOVA + Tukey, two-way ANOVA,
ANCOVA, repeated-measures ANOVA, correlation, chi-square and their non-parametric twins. (3) Linear, logistic (three links), Poisson and negative binomial,
hierarchical mixed model. (4) Cohort RR/OR, nested case-control, Mantel-Haenszel, bias. (5) Direct and indirect standardisation (SMR), life tables,
fertility rates, growth models, demand projection.

**Colour key.** <span class="hl-teal">Teal</span> = good / our model · <span class="hl-red">Red</span> = danger / excess deaths ·
<span class="hl-amber">Amber</span> = caution · Grey = context.

**Limitations.** Retrospective, mostly US data; first-day data only; no treatment information; associations are not causal; the model needs external validation.

Code and notebooks: [github.com/Monisha-B-Krishna/icu-mortality-biostatistics](https://github.com/Monisha-B-Krishna/icu-mortality-biostatistics)
""", unsafe_allow_html=True)