"""Villegas Analytics design system: theme, cards, banners and explainer blocks.

Every page calls page() first, then builds with hero(), section(), kpi_grid(), explain()
and steps(). Plotly charts get a matching 'villegas' template automatically.
"""
import html

import plotly.graph_objects as go
import plotly.io as pio
import streamlit as st

# ── Palette ────────────────────────────────────────────────────────────────
BG, PANEL, CARD, LINE = "#0A1628", "#0E1D35", "#112440", "#1E3A5F"
NAVY = "#E6EDF7"            # headline text / strong lines (light on the dark background)
TEAL, TEAL_SOFT = "#2DD4BF", "rgba(45,212,191,.14)"
SKY = "#38BDF8"
GREEN, RED, AMBER = "#34D399", "#F87171", "#FBBF24"
GRAY, MUTED, INK = "#7B8BA5", "#94A8C4", "#E6EDF7"
SEQ = ["#123050", "#0E5A73", "#0E7490", "#14B8A6", "#5EEAD4", "#CCFBF1"]

pio.templates["villegas"] = go.layout.Template(layout=dict(
    font=dict(family="Inter, system-ui, sans-serif", size=13, color="#C7D4E6"),
    colorway=[TEAL, SKY, "#A78BFA", AMBER, RED, GRAY],
    paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
    xaxis=dict(gridcolor="#1B3354", zerolinecolor="#1B3354", linecolor="#2A4A73"),
    yaxis=dict(gridcolor="#1B3354", zerolinecolor="#1B3354", linecolor="#2A4A73"),
    hoverlabel=dict(bgcolor=CARD, bordercolor=LINE, font=dict(color=INK)),
    legend=dict(bgcolor="rgba(0,0,0,0)"),
    coloraxis=dict(colorbar=dict(tickfont=dict(color="#C7D4E6"))),
))
pio.templates.default = "plotly_dark+villegas"

CSS = f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');
html, body, [class*="st-"], .stMarkdown, .stText, button, input, textarea, select {{
  font-family: 'Inter', system-ui, sans-serif !important; }}
.stApp {{ background: radial-gradient(1200px 600px at 85% -10%, rgba(45,212,191,.10), transparent 60%), radial-gradient(900px 500px at -10% 10%, rgba(56,189,248,.08), transparent 60%), {BG}; }}
.block-container {{ padding-top: 1.6rem; padding-bottom: 3rem; max-width: 1280px; }}
h1, h2, h3, h4 {{ color: {NAVY}; letter-spacing: -0.02em; }}
[data-testid="stSidebar"] {{ background: {PANEL}; border-right: 1px solid {LINE}; }}
[data-testid="stHeader"] {{ background: transparent; }}

/* Hero banner */
.v-hero {{ background: linear-gradient(120deg, #0B2847 0%, #0E5A73 50%, #0D9488 100%); border: 1px solid rgba(94,234,212,.25);
  color: #fff; border-radius: 20px; padding: 30px 34px 26px; margin: 4px 0 22px;
  box-shadow: 0 18px 40px rgba(0,0,0,.35), 0 0 60px rgba(45,212,191,.10); position: relative; overflow: hidden; }}
.v-hero:after {{ content: ""; position: absolute; right: -60px; top: -60px; width: 260px; height: 260px;
  border-radius: 50%; background: rgba(255,255,255,.06); }}
.v-eyebrow {{ font-size: 12px; font-weight: 700; letter-spacing: .14em; text-transform: uppercase;
  opacity: .8; margin-bottom: 8px; }}
.v-hero h1 {{ color: #fff; font-size: 34px; font-weight: 800; margin: 0 0 10px; line-height: 1.15; }}
.v-hero p {{ font-size: 16px; line-height: 1.55; opacity: .92; max-width: 900px; margin: 0; }}
.v-badges {{ margin-top: 16px; display: flex; flex-wrap: wrap; gap: 8px; }}
.v-badge {{ background: rgba(255,255,255,.14); border: 1px solid rgba(255,255,255,.25);
  padding: 5px 12px; border-radius: 999px; font-size: 12.5px; font-weight: 600; }}

/* Section titles */
.v-section {{ margin: 26px 0 10px; }}
.v-section .v-kicker {{ color: {TEAL}; font-size: 12px; font-weight: 700; letter-spacing: .12em;
  text-transform: uppercase; }}
.v-section h2 {{ font-size: 23px; font-weight: 800; margin: 2px 0 4px; color: {NAVY}; }}
.v-section p {{ color: {MUTED}; font-size: 15px; margin: 0; line-height: 1.55; max-width: 980px; }}

/* KPI cards */
.v-grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(230px, 1fr)); gap: 14px; }}
.v-card {{ background: linear-gradient(180deg, #13294A, {CARD}); border: 1px solid {LINE}; border-radius: 16px; padding: 16px 18px;
  box-shadow: 0 8px 24px rgba(0,0,0,.25); }}
.v-card .v-label {{ color: {MUTED}; font-size: 13px; font-weight: 600; display: flex; gap: 8px;
  align-items: center; }}
.v-card .v-icon {{ width: 30px; height: 30px; border-radius: 9px; background: {TEAL_SOFT};
  display: inline-flex; align-items: center; justify-content: center; font-size: 16px; }}
.v-card .v-value {{ color: {NAVY}; font-size: 28px; font-weight: 800; margin: 10px 0 6px;
  letter-spacing: -0.02em; }}
.v-pill {{ display: inline-block; font-size: 12px; font-weight: 700; padding: 3px 9px; border-radius: 999px; }}
.v-good {{ background: rgba(52,211,153,.16); color: #6EE7B7; }} .v-bad {{ background: rgba(248,113,113,.16); color: #FCA5A5; }}
.v-neutral {{ background: rgba(148,163,184,.16); color: #CBD5E1; }}
.v-card .v-note {{ color: {MUTED}; font-size: 12.5px; margin-top: 8px; line-height: 1.45; }}

/* Explainer callout */
.v-explain {{ background: rgba(45,212,191,.07); border: 1px solid rgba(45,212,191,.28); border-left: 5px solid {TEAL};
  border-radius: 14px; padding: 14px 18px; margin: 8px 0 14px; color: #C9E6E1; font-size: 14.5px;
  line-height: 1.6; color: #C9E6E1; }}
.v-explain b {{ color: {NAVY}; }} .v-explain .v-explain-title {{ font-weight: 800; color: {NAVY};
  margin-bottom: 4px; font-size: 15px; }}
.v-explain ul {{ margin: 6px 0 0 18px; padding: 0; }}

/* Steps / pipeline */
.v-steps {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(140px, 1fr)); gap: 12px; margin-bottom: 16px; }}
.v-step {{ background: {CARD}; border: 1px solid {LINE}; border-radius: 16px; padding: 16px; position: relative; }}
.v-step .v-num {{ width: 28px; height: 28px; border-radius: 50%; background: {TEAL}; color: {BG};
  font-weight: 800; font-size: 13px; display: inline-flex; align-items: center; justify-content: center; }}
.v-step .v-step-title {{ font-weight: 800; color: {NAVY}; margin: 10px 0 4px; font-size: 15px; }}
.v-step .v-step-text {{ color: {MUTED}; font-size: 13px; line-height: 1.5; }}

/* Insight cards */
.v-insight {{ background: {CARD}; border: 1px solid {LINE}; border-radius: 16px; padding: 18px;
  border-top: 4px solid {TEAL}; height: 100%; }}
.v-insight.bad {{ border-top-color: {RED}; }} .v-insight.info {{ border-top-color: {SKY}; }}
.v-insight .v-big {{ font-size: 26px; font-weight: 800; color: {NAVY}; }}
.v-insight .v-ins-title {{ font-weight: 700; color: {NAVY}; margin: 4px 0 6px; }}
.v-insight .v-ins-text {{ color: {MUTED}; font-size: 13.5px; line-height: 1.55; }}

/* Brand block + footer */
.v-brand {{ background: linear-gradient(135deg, #0E5A73, #0D9488); border: 1px solid rgba(94,234,212,.3); color: #fff; border-radius: 14px;
  padding: 14px 16px; margin-bottom: 8px; }}
.v-brand .v-brand-name {{ font-weight: 800; font-size: 17px; letter-spacing: -0.01em; }}
.v-brand .v-brand-sub {{ font-size: 12px; opacity: .85; margin-top: 2px; }}
.v-footer {{ margin-top: 36px; padding: 18px 0 4px; border-top: 1px solid {LINE}; color: {MUTED};
  font-size: 13px; line-height: 1.6; }}
.v-footer b {{ color: {NAVY}; }}
div[data-testid="stMetric"] {{ background: {CARD}; border: 1px solid {LINE}; border-radius: 14px;
  padding: 12px 16px; }}
div[data-testid="stExpander"] details {{ border-radius: 14px; border: 1px solid {LINE}; background: {CARD}; }}
.v-footer a, .stMarkdown a {{ color: {SKY}; }}
code {{ color: #5EEAD4 !important; background: rgba(45,212,191,.10) !important; }}
</style>
"""


def page(title: str, icon: str = "✦") -> None:
    """Call first on every page: page config, styles and the Villegas sidebar brand."""
    st.set_page_config(page_title=f"{title} · Villegas Analytics", page_icon=icon, layout="wide")
    st.markdown(CSS, unsafe_allow_html=True)
    with st.sidebar:
        st.markdown(
            '<div class="v-brand"><div class="v-brand-name">✦ Villegas Analytics</div>'
            '<div class="v-brand-sub">Ask Your KPIs · Florida Medicare Edition</div></div>',
            unsafe_allow_html=True)
        st.caption("Real CMS data · every number tied out · AI answers show their SQL")
        st.markdown("Built by **Juan Villegas**  \n"
                    "[LinkedIn](https://www.linkedin.com/in/juan-villegas-9408643b7/) · "
                    "[GitHub](https://github.com/villegasjv55/ask-your-kpis-health)")


def _esc(text: str) -> str:
    return html.escape(str(text))


def hero(eyebrow: str, title: str, text: str, badges: list[str] | None = None) -> None:
    b = "".join(f'<span class="v-badge">{_esc(x)}</span>' for x in (badges or []))
    st.markdown(f'<div class="v-hero"><div class="v-eyebrow">{_esc(eyebrow)}</div>'
                f'<h1>{_esc(title)}</h1><p>{text}</p>'
                f'{f"<div class=v-badges>{b}</div>" if b else ""}</div>', unsafe_allow_html=True)


def section(title: str, text: str = "", kicker: str = "") -> None:
    st.markdown(f'<div class="v-section">{f"<div class=v-kicker>{_esc(kicker)}</div>" if kicker else ""}'
                f'<h2>{_esc(title)}</h2>{f"<p>{text}</p>" if text else ""}</div>',
                unsafe_allow_html=True)


def kpi_card(label: str, value: str, pill: str = "", tone: str = "neutral",
             note: str = "", icon: str = "📊") -> str:
    p = f'<span class="v-pill v-{tone}">{_esc(pill)}</span>' if pill else ""
    n = f'<div class="v-note">{_esc(note)}</div>' if note else ""
    return (f'<div class="v-card"><div class="v-label"><span class="v-icon">{icon}</span>'
            f'{_esc(label)}</div><div class="v-value">{_esc(value)}</div>{p}{n}</div>')


def kpi_grid(cards: list[str]) -> None:
    st.markdown(f'<div class="v-grid">{"".join(cards)}</div>', unsafe_allow_html=True)


def explain(title: str, body_html: str, icon: str = "💡") -> None:
    st.markdown(f'<div class="v-explain"><div class="v-explain-title">{icon} {_esc(title)}</div>'
                f'{body_html}</div>', unsafe_allow_html=True)


def steps(items: list[tuple[str, str]]) -> None:
    cards = "".join(f'<div class="v-step"><span class="v-num">{i}</span>'
                    f'<div class="v-step-title">{_esc(t)}</div><div class="v-step-text">{d}</div></div>'
                    for i, (t, d) in enumerate(items, 1))
    st.markdown(f'<div class="v-steps">{cards}</div>', unsafe_allow_html=True)


def insights(items: list[tuple[str, str, str, str]]) -> None:
    """items: (big number, title, text, tone: '' | 'bad' | 'info')."""
    cols = st.columns(len(items))
    for col, (big, title, text, tone) in zip(cols, items):
        col.markdown(f'<div class="v-insight {tone}"><div class="v-big">{_esc(big)}</div>'
                     f'<div class="v-ins-title">{_esc(title)}</div>'
                     f'<div class="v-ins-text">{text}</div></div>', unsafe_allow_html=True)


def tone(diff: float, better: str) -> str:
    """good / bad / neutral for a value vs its benchmark, given which direction is better."""
    if better == "context" or diff == 0:
        return "neutral"
    return "good" if (diff < 0) == (better == "lower") else "bad"


def footer() -> None:
    st.markdown(
        '<div class="v-footer"><b>✦ Villegas Analytics</b> · Ask Your KPIs, Florida Medicare Edition · '
        'Built by <b>Juan Villegas</b>, Miami, FL<br>'
        'Data: CMS Medicare Geographic Variation 2014–2024, Hospital Readmissions Reduction Program '
        'FY2026 and Hospital General Information (public, no patient-level data). Cost and use KPIs '
        'cover Original Medicare (fee-for-service) beneficiaries. '
        '<a href="https://github.com/villegasjv55/ask-your-kpis-health">Source code on GitHub</a></div>',
        unsafe_allow_html=True)
