"""Villegas Analytics design system.

Near-black warm surfaces, one coral accent, compact cards and titled panels. Pages build with:
  topbar()  page title + one-line purpose, returns a slot for page controls
  kpis()    compact KPI cards: colored stripe, value, filled +/- badge, hover help
  panel()   titled card that wraps charts and tables
  watch_list(), rings(), note(), howto(), footer()
"""
import html
import re
from contextlib import contextmanager

import plotly.graph_objects as go
import plotly.io as pio
import streamlit as st

# ── Palette ────────────────────────────────────────────────────────────────
BG, SURFACE, SURFACE_2, BORDER = "#0B0A0A", "#151313", "#1D1A1A", "#2A2625"
TEXT, MUTED, SUBTLE, TRACK = "#F5F2F1", "#A39B98", "#6F6764", "#262121"
CORAL, TEAL, GREEN, PURPLE, AMBER, RED = "#F07158", "#22B3A6", "#22C55E", "#8B7CF6", "#F5A524", "#EF4444"
GRAY = "#7A716E"
ACCENTS = [CORAL, TEAL, GREEN, PURPLE]
MAP_SCALE = ["#241A19", "#4A2A25", "#7A3A2F", "#B24E3C", "#F07158", "#FFB9A8"]

pio.templates["villegas"] = go.layout.Template(layout=dict(
    font=dict(family="Inter, system-ui, sans-serif", size=12, color="#B8AFAC"),
    colorway=[CORAL, TEAL, GREEN, PURPLE, AMBER, GRAY],
    paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
    xaxis=dict(showgrid=False, zeroline=False, linecolor=BORDER, tickcolor=BORDER,
               tickfont=dict(color="#8E8582")),
    yaxis=dict(gridcolor="rgba(255,255,255,0.06)", griddash="dot", zeroline=False,
               linecolor="rgba(0,0,0,0)", tickfont=dict(color="#8E8582")),
    hoverlabel=dict(bgcolor="#211D1D", bordercolor=BORDER, font=dict(color=TEXT, size=12)),
    legend=dict(bgcolor="rgba(0,0,0,0)", font=dict(color="#CFC7C4")),
    barcornerradius=4,
    margin=dict(l=0, r=0, t=10, b=0),
))
pio.templates.default = "plotly_dark+villegas"

CSS = f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@400;500&display=swap');
html, body, .stApp, input, textarea, select, .stMarkdown, [data-testid="stWidgetLabel"] p {{
  font-family: 'Inter', system-ui, sans-serif; }}
code, pre, .mono {{ font-family: 'JetBrains Mono', ui-monospace, monospace !important; }}
.stApp {{ background: {BG}; }}
[data-testid="stHeader"] {{ background: transparent; }}
.block-container {{ padding-top: 1.4rem; padding-bottom: 2.5rem; max-width: 1400px; }}
h1, h2, h3, h4 {{ color: {TEXT}; letter-spacing: -0.01em; }}

/* Sidebar + grouped navigation */
section[data-testid="stSidebar"] {{ border-right: 1px solid {BORDER}; }}
[data-testid="stSidebarHeader"] {{ padding-bottom: .4rem; }}
[data-testid="stNavSectionHeader"] {{ text-transform: uppercase; font-size: 11px !important;
  letter-spacing: .12em; color: {SUBTLE} !important; font-weight: 600; margin-top: .6rem; }}
[data-testid="stSidebarNavLink"] {{ border-radius: 9px; padding: 5px 10px; margin: 1px 0; }}
[data-testid="stSidebarNavLink"] span {{ color: #CFC7C4; font-size: 14px; }}
[data-testid="stSidebarNavLink"]:hover {{ background: {SURFACE_2}; }}
[data-testid="stSidebarNavLink"][aria-current="page"] {{ background: rgba(240,113,88,.10); }}
[data-testid="stSidebarNavLink"][aria-current="page"] span {{ color: {CORAL}; font-weight: 600; }}
.v-user {{ display: flex; gap: 10px; align-items: center; border-top: 1px solid {BORDER};
  padding: 14px 4px 4px; margin-top: 10px; }}
.v-user .v-av {{ width: 36px; height: 36px; font-size: 13px; }}
.v-user-name {{ color: {TEXT}; font-weight: 600; font-size: 14px; line-height: 1.2; }}
.v-user-role {{ color: {MUTED}; font-size: 12px; }}
.v-user-links a {{ color: {MUTED} !important; font-size: 12px; text-decoration: none; margin-right: 10px; }}
.v-user-links a:hover {{ color: {CORAL} !important; }}

/* Top bar */
.st-key-topbar {{ border-bottom: 1px solid {BORDER}; padding-bottom: 14px; margin-bottom: 8px; }}
.v-title {{ color: {TEXT}; font-size: 24px; font-weight: 700; letter-spacing: -0.02em; line-height: 1.2; }}
.v-sub {{ color: {MUTED}; font-size: 13.5px; margin-top: 4px; line-height: 1.5; }}
.v-chip {{ display: inline-block; border: 1px solid {BORDER}; background: {SURFACE}; color: #CFC7C4;
  border-radius: 999px; padding: 3px 10px; font-size: 12px; margin: 8px 6px 0 0; }}
.v-chip b {{ color: {TEXT}; font-weight: 600; }}
[class*="st-key-cta"] [data-testid="stPageLink"] a {{ background: {CORAL}; border-radius: 9px;
  padding: 7px 14px; justify-content: center; box-shadow: 0 4px 14px rgba(240,113,88,.25); }}
[class*="st-key-cta"] [data-testid="stPageLink"] a:hover {{ background: #F4846E; }}
[class*="st-key-cta"] [data-testid="stPageLink"] a span,
[class*="st-key-cta"] [data-testid="stPageLink"] a p {{ color: #fff !important; font-weight: 600; }}

/* KPI cards */
.k-grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(210px, 1fr)); gap: 12px;
  margin: 6px 0 4px; }}
.k-card {{ background: {SURFACE}; border: 1px solid {BORDER}; border-left: 3px solid var(--accent);
  border-radius: 12px; padding: 12px 14px 11px; }}
.k-label {{ color: {MUTED}; font-size: 12.5px; font-weight: 500; display: flex; align-items: center; }}
.k-row {{ display: flex; align-items: center; gap: 8px; margin-top: 6px; flex-wrap: wrap; }}
.k-value {{ color: {TEXT}; font-size: 23px; font-weight: 700; letter-spacing: -0.02em; }}
.k-badge {{ font-size: 11.5px; font-weight: 700; padding: 2px 7px; border-radius: 6px; }}
.k-good {{ background: {GREEN}; color: #052E16; }} .k-bad {{ background: {RED}; color: #fff; }}
.k-neutral {{ background: #3A3433; color: #E6DFDC; }}
.k-foot {{ color: {SUBTLE}; font-size: 12px; margin-top: 6px; }}

/* Hover help */
.v-tip {{ display: inline-flex; width: 15px; height: 15px; border-radius: 50%; border: 1px solid #4A4341;
  color: {MUTED}; font-size: 9.5px; font-weight: 700; align-items: center; justify-content: center;
  cursor: help; position: relative; margin-left: 6px; font-style: normal; flex: none; }}
.v-tip:hover {{ border-color: {CORAL}; color: {CORAL}; }}
.v-tip:hover::after {{ content: attr(data-tip); position: absolute; left: 50%; bottom: 140%;
  transform: translateX(-30%); width: 250px; background: #211D1D; border: 1px solid {BORDER};
  color: {TEXT}; padding: 9px 11px; border-radius: 9px; font-size: 12px; line-height: 1.5;
  font-weight: 400; z-index: 9999; white-space: normal; box-shadow: 0 10px 30px rgba(0,0,0,.55); }}

/* Panels */
[class*="st-key-panel_"] {{ background: {SURFACE}; border: 1px solid {BORDER}; border-radius: 14px;
  padding: 16px 18px 12px; }}
.p-title {{ color: {TEXT}; font-size: 15.5px; font-weight: 600; display: flex; align-items: center; }}
.p-sub {{ color: {MUTED}; font-size: 12.5px; margin: 3px 0 2px; line-height: 1.5; }}

/* Watch list */
.w-row {{ display: flex; align-items: center; gap: 12px; padding: 9px 2px; border-bottom: 1px solid {SURFACE_2}; }}
.w-row:last-child {{ border-bottom: 0; }}
.v-av {{ width: 34px; height: 34px; border-radius: 50%; display: inline-flex; align-items: center;
  justify-content: center; color: #fff; font-weight: 700; font-size: 12px; flex: none; }}
.w-main {{ flex: 1; min-width: 0; }}
.w-name {{ color: {TEXT}; font-size: 13.5px; font-weight: 500; white-space: nowrap; overflow: hidden;
  text-overflow: ellipsis; }}
.w-tag {{ display: inline-block; border: 1px solid {BORDER}; color: #CFC7C4; font-size: 11px;
  border-radius: 5px; padding: 0 6px; margin: 3px 5px 0 0; }}
.w-tag.mono {{ color: {MUTED}; }}

/* Notes, steps, legends */
.v-note {{ color: {MUTED}; font-size: 12.5px; line-height: 1.55; margin: 6px 0 2px; }}
.v-note b {{ color: #E6DFDC; font-weight: 600; }}
.v-legend {{ display: flex; gap: 14px; flex-wrap: wrap; justify-content: center; color: #CFC7C4;
  font-size: 12px; margin-top: 2px; }}
.v-dot {{ width: 9px; height: 9px; border-radius: 50%; display: inline-block; margin-right: 6px; }}
.s-row {{ display: flex; gap: 12px; padding: 9px 0; border-bottom: 1px solid {SURFACE_2}; }}
.s-row:last-child {{ border-bottom: 0; }}
.s-num {{ width: 24px; height: 24px; border-radius: 7px; background: rgba(240,113,88,.14); color: {CORAL};
  font-weight: 700; font-size: 12px; display: inline-flex; align-items: center; justify-content: center; flex: none; }}
.s-title {{ color: {TEXT}; font-size: 13.5px; font-weight: 600; }}
.s-text {{ color: {MUTED}; font-size: 12.5px; line-height: 1.5; margin-top: 1px; }}
.f-row {{ display: flex; gap: 10px; padding: 8px 0; color: #D8D0CD; font-size: 13.5px; line-height: 1.55; }}
.f-mark {{ width: 4px; border-radius: 4px; flex: none; }}

[data-testid="stExpander"] details {{ background: {SURFACE}; border: 1px solid {BORDER}; border-radius: 12px; }}
[data-testid="stExpander"] summary p {{ font-size: 13.5px; color: #CFC7C4; }}
.v-footer {{ margin-top: 28px; padding-top: 14px; border-top: 1px solid {BORDER}; color: {SUBTLE};
  font-size: 12px; line-height: 1.6; }}
.v-footer a {{ color: {MUTED} !important; }}
</style>
"""


CHART_CONFIG = {"displayModeBar": False}


def chart(fig) -> None:
    """Plotly chart with this app's template (theme=None stops Streamlit restyling it)."""
    st.plotly_chart(fig, width="stretch", config=CHART_CONFIG, theme=None)


def esc(text) -> str:
    return html.escape(str(text))


def setup() -> None:
    st.markdown(CSS, unsafe_allow_html=True)


def tip(text: str) -> str:
    return f'<i class="v-tip" data-tip="{esc(text)}">i</i>' if text else ""


def topbar(title: str, subtitle: str, chips: list[str] | None = None, controls: int = 0,
           widths: list[float] | None = None):
    """Page header. Returns a list of `controls` columns on the right for selectors/buttons."""
    box = st.container(key="topbar")
    widths = widths or ([3] + [1] * controls if controls else [1])
    cols = box.columns(widths, vertical_alignment="bottom")
    c = "".join(f'<span class="v-chip">{x}</span>' for x in (chips or []))
    cols[0].markdown(f'<div class="v-title">{esc(title)}</div><div class="v-sub">{subtitle}</div>{c}',
                     unsafe_allow_html=True)
    return cols[1:]


def kpis(cards: list[dict]) -> None:
    """cards: label, value, badge?, tone (good|bad|neutral), accent?, tip?, foot?"""
    out = []
    for i, c in enumerate(cards):
        badge = (f'<span class="k-badge k-{c.get("tone", "neutral")}">{esc(c["badge"])}</span>'
                 if c.get("badge") else "")
        foot = f'<div class="k-foot">{esc(c["foot"])}</div>' if c.get("foot") else ""
        out.append(f'<div class="k-card" style="--accent:{c.get("accent", ACCENTS[i % 4])}">'
                   f'<div class="k-label">{esc(c["label"])}{tip(c.get("tip", ""))}</div>'
                   f'<div class="k-row"><span class="k-value">{esc(c["value"])}</span>{badge}</div>'
                   f'{foot}</div>')
    st.markdown(f'<div class="k-grid">{"".join(out)}</div>', unsafe_allow_html=True)


@contextmanager
def panel(title: str, subtitle: str = "", key: str | None = None, help: str = "", min_height: int = 0):
    k = key or re.sub(r"[^a-z0-9]+", "_", title.lower()).strip("_")[:40]
    if min_height:
        st.markdown(f"<style>.st-key-panel_{k} {{ min-height: {min_height}px; }}</style>",
                    unsafe_allow_html=True)
    with st.container(key=f"panel_{k}"):
        st.markdown(f'<div class="p-title">{esc(title)}{tip(help)}</div>'
                    f'{f"<div class=p-sub>{subtitle}</div>" if subtitle else ""}', unsafe_allow_html=True)
        yield


def initials(name: str) -> str:
    words = [w for w in re.split(r"[\s\-]+", str(name)) if w and w[0].isalnum()]
    return "".join(w[0] for w in words[:2]).upper() or "?"


def watch_list(rows: list[dict]) -> None:
    """rows: name, tags (list), value, tone, color?"""
    html_rows = []
    for i, r in enumerate(rows):
        color = r.get("color", ACCENTS[i % 4])
        tags = "".join(f'<span class="w-tag">{esc(t)}</span>' for t in r.get("tags", []))
        val = (f'<span class="k-badge k-{r.get("tone", "neutral")}">{esc(r["value"])}</span>'
               if r.get("value") is not None else "")
        html_rows.append(f'<div class="w-row"><span class="v-av" style="background:{color}">'
                         f'{esc(initials(r["name"]))}</span><div class="w-main"><div class="w-name">'
                         f'{esc(r["name"])}</div>{tags}</div>{val}</div>')
    st.markdown("".join(html_rows), unsafe_allow_html=True)


def rings(items: list[tuple[str, float, str]], center: str, center_sub: str, height: int = 300) -> go.Figure:
    """Concentric progress rings, outermost first. items: (label, fraction 0-1, color)."""
    fig = go.Figure()
    sizes = [(0.00, 1.00), (0.10, 0.90), (0.20, 0.80)]
    holes = [0.86, 0.83, 0.79]
    for (label, frac, color), (a, b), hole in zip(items, sizes, holes):
        fig.add_trace(go.Pie(values=[frac, 1 - frac], hole=hole, sort=False, direction="clockwise",
                             rotation=0, marker=dict(colors=[color, TRACK], line=dict(width=0)),
                             textinfo="none", hoverinfo="skip", domain=dict(x=[a, b], y=[a, b]),
                             showlegend=False, name=label))
    fig.add_annotation(text=f"<b>{center}</b>", x=0.5, y=0.54, showarrow=False,
                       font=dict(size=28, color=TEXT))
    fig.add_annotation(text=center_sub, x=0.5, y=0.40, showarrow=False, font=dict(size=12, color=MUTED))
    fig.update_layout(height=height, margin=dict(l=10, r=10, t=10, b=10))
    return fig


def legend(items: list[tuple[str, str]]) -> None:
    st.markdown('<div class="v-legend">' + "".join(
        f'<span><span class="v-dot" style="background:{c}"></span>{esc(t)}</span>' for t, c in items)
        + "</div>", unsafe_allow_html=True)


def note(html_text: str) -> None:
    st.markdown(f'<div class="v-note">{html_text}</div>', unsafe_allow_html=True)


def steps(items: list[tuple[str, str]]) -> None:
    st.markdown("".join(f'<div class="s-row"><span class="s-num">{i}</span><div>'
                        f'<div class="s-title">{esc(t)}</div><div class="s-text">{d}</div></div></div>'
                        for i, (t, d) in enumerate(items, 1)), unsafe_allow_html=True)


def findings(items: list[tuple[str, str]]) -> None:
    """items: (color, html text)"""
    st.markdown("".join(f'<div class="f-row"><span class="f-mark" style="background:{c}"></span>'
                        f'<div>{t}</div></div>' for c, t in items), unsafe_allow_html=True)


def howto(title: str, html_text: str) -> None:
    with st.expander(title):
        st.markdown(f'<div class="v-note" style="font-size:13.5px">{html_text}</div>',
                    unsafe_allow_html=True)


def tone(diff: float, better: str) -> str:
    if better == "context" or diff == 0:
        return "neutral"
    return "good" if (diff < 0) == (better == "lower") else "bad"


def footer() -> None:
    st.markdown(
        '<div class="v-footer">Villegas Analytics · Ask Your KPIs, Florida Medicare Edition · '
        'Source: CMS Medicare Geographic Variation 2014–2024, Hospital Readmissions Reduction Program '
        'FY2026, Hospital General Information. Public, summarized data, no patient-level records. '
        '<a href="https://github.com/villegasjv55/ask-your-kpis-health">View source</a></div>',
        unsafe_allow_html=True)
