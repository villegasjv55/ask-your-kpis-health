"""Villegas Analytics · Ask Your KPIs — Florida Medicare Edition.

App entry point: page setup, sidebar brand and grouped navigation. Each page lives in app/views/.
"""
from pathlib import Path

import streamlit as st

from ui import setup

APP = Path(__file__).resolve().parent
st.set_page_config(page_title="Villegas Analytics · Florida Medicare KPIs",
                   page_icon=str(APP / "assets" / "icon.svg"), layout="wide")
setup()
st.logo(str(APP / "assets" / "logo.svg"), size="large", icon_image=str(APP / "assets" / "icon.svg"),
        link="https://github.com/villegasjv55/ask-your-kpis-health")

V = APP / "views"
pages = {
    "Overview": [
        st.Page(V / "dashboard.py", title="Dashboard", icon=":material/space_dashboard:",
                default=True),
        st.Page(V / "ask.py", title="AI Analyst", icon=":material/auto_awesome:", url_path="ask"),
    ],
    "Explore": [
        st.Page(V / "counties.py", title="Counties", icon=":material/map:", url_path="counties"),
        st.Page(V / "hospitals.py", title="Hospitals", icon=":material/local_hospital:",
                url_path="hospitals"),
    ],
    "Analyst tools": [
        st.Page(V / "library.py", title="Question Library", icon=":material/menu_book:",
                url_path="library"),
        st.Page(V / "methodology.py", title="Data & Methodology", icon=":material/verified:",
                url_path="methodology"),
    ],
}
nav = st.navigation(pages)

with st.sidebar:
    st.markdown(
        '<div class="v-user"><span class="v-av" style="background:#F07158">JV</span><div>'
        '<div class="v-user-name">Juan Villegas</div><div class="v-user-role">Data Analyst · Miami, FL</div>'
        '<div class="v-user-links"><a href="https://www.linkedin.com/in/juan-villegas-9408643b7/" '
        'target="_blank">LinkedIn</a><a href="https://github.com/villegasjv55/ask-your-kpis-health" '
        'target="_blank">GitHub</a></div></div></div>', unsafe_allow_html=True)

nav.run()
