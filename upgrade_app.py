"""Run once, next to app.py:  python upgrade_app.py   (your old file is saved as app_old.py)"""
import sys
from pathlib import Path

NAV = r'''import base64
from pathlib import Path

DCF_TABS = [("Overview", "📊"), ("Learn", "🎓"), ("Risk", "🎲"), ("Sentiment", "💬"), ("Games", "🎮")]
FOLIO_TABS = [("Overview", "📊"), ("Risk Score", "🎯"), ("Risk", "📉"), ("Diversification", "🧩"), ("Explore", "🔭")]
for _k, _v in {"tool": "home", "dcf_tab": "Overview", "folio_tab": "Overview"}.items():
    st.session_state.setdefault(_k, _v)

st.markdown("""<style>
.st-key-subnav { border-bottom:1px solid #1F2A3D; margin:-8px 0 18px 0; padding-bottom:10px; }
.st-key-subnav button { border-radius:20px; }
.st-key-home_dcf, .st-key-home_folio { background:#121826; border:1px solid #1F2A3D; border-radius:16px; padding:22px; }
.st-key-home_folio { border-color:rgba(124,108,255,.45); }
</style>""", unsafe_allow_html=True)


def logo_img(height):
    f = Path(__file__).with_name("riskwise_logo.png")
    if not f.exists():
        return '<b style="font-size:1.4rem;">RiskWise</b>'
    data = base64.b64encode(f.read_bytes()).decode()
    return f'<img alt="RiskWise" src="data:image/png;base64,{data}" style="height:{height}px; max-width:100%; object-fit:contain;">'


def open_tool(name):
    st.session_state.tool = name


def open_tab(key, name):
    st.session_state[key] = name


def kind(active):
    return "primary" if active else "secondary"


tool = st.session_state.tool
with st.container(key="topnav"):
    c = st.columns(4)
    c[0].markdown(logo_img(42), unsafe_allow_html=True)
    c[1].button("📈 DCF", key="app_dcf", on_click=open_tool, args=("dcf",), type=kind(tool == "dcf"))
    c[2].button("💼 Folio", key="nav_Folio", on_click=open_tool, args=("folio",), type=kind(tool == "folio"))
    c[3].button("🏠 Home", key="app_home", on_click=open_tool, args=("home",))

# Subtabs only exist after a tool has been chosen
if tool != "home":
    tabs = DCF_TABS if tool == "dcf" else FOLIO_TABS
    state_key = f"{tool}_tab"
    with st.container(key="subnav"):
        for col, (name, icon) in zip(st.columns(len(tabs)), tabs):
            col.button(f"{icon} {name}", key=f"sub_{tool}_{name}", on_click=open_tab, args=(state_key, name),
                       type=kind(st.session_state[state_key] == name), use_container_width=True)


def render_home():
    st.markdown(f'<div style="text-align:center; margin:30px 0 8px 0;">{logo_img(120)}</div>'
                '<h3 style="text-align:center;">What would you like to analyze?</h3>', unsafe_allow_html=True)
    _, a, b, _ = st.columns([1, 3, 3, 1], gap="medium")
    with a, st.container(key="home_dcf"):
        st.markdown("### 📈 DCF\nWhat is one company worth? Value it, stress test it and learn why.")
        st.button("Open DCF", on_click=open_tool, args=("dcf",), type="primary", use_container_width=True)
    with b, st.container(key="home_folio"):
        st.markdown("### 💼 Folio\nHow risky is your whole portfolio? Get a score out of 100.")
        st.button("Open Folio", on_click=open_tool, args=("folio",), type="primary", use_container_width=True)
    st.caption("Educational tool using Yahoo Finance data. Not investment advice.")


def render_risk_score(table, vol, dd, beta, avg_corr, n):
    """0 = calm, 100 = very risky."""
    scale = lambda x, lo, hi: float(np.clip((x - lo) / (hi - lo), 0, 1))
    stocks = table[table["Sector"] != "ETF / Fund"]
    conc = float((stocks["Weight"] ** 2).sum())
    if n > 1:
        corr_part = scale(avg_corr, 0.2, 0.8)
    else:
        corr_part = 1.0 if len(stocks) else 0.0
    parts = [
        ("Volatility", 35, scale(vol, 0.08, 0.35), f"{vol:.1%} a year"),
        ("Worst drawdown", 25, scale(abs(dd), 0.10, 0.50), f"{dd:.1%}"),
        ("Market sensitivity (beta)", 15, scale(beta, 0.5, 1.5), f"{beta:.2f}"),
        ("Single-stock concentration", 15, scale(conc, 0.05, 0.50), "funds not counted"),
        ("Holdings moving together", 10, corr_part, f"{avg_corr:.2f} correlation" if n > 1 else "one holding"),
    ]
    score = round(sum(pts * x for _, pts, x, _ in parts))
    label, color = [("Low risk", GREEN), ("Moderate risk", BLUE), ("High risk", "#F5A623"),
                    ("Very high risk", RED)][min(score // 25, 3)]
    left, right = st.columns([2, 3], gap="large")
    with left:
        fig = go.Figure(go.Indicator(mode="gauge+number", value=score, number={"suffix": " / 100"},
                                     gauge={"axis": {"range": [0, 100]}, "bar": {"color": color}}))
        fig.update_layout(height=300, margin=dict(l=30, r=30, t=30, b=10))
        st.plotly_chart(fig, use_container_width=True)
        st.markdown(f'<h3 style="color:{color}; text-align:center;">{label}</h3>', unsafe_allow_html=True)
    with right:
        st.markdown("**What makes up your score**")
        for name, pts, x, reading in parts:
            st.progress(x, text=f"{name}: {pts * x:.0f} of {pts} points ({reading})")
    st.caption("Higher means riskier. This is RiskWise's own educational formula based on past prices, not an industry "
               "standard. All ETFs and funds are treated as diversified, even narrow ones.")


# ===============================================================
'''

ROUTE = r'''if st.session_state.tool == "home":
    render_home()
    st.stop()
if st.session_state.tool == "folio":
    render_folio()
    st.stop()
'''

SEARCH = r'''if st.session_state.page == "home":
    if st.session_state.dcf_tab == "Games":
        render_games_tab()
        st.stop()
    if st.session_state.dcf_tab != "Overview":
        st.info(f"Pick a company below to open {st.session_state.dcf_tab}.")
'''

app = Path("app.py")
src = app.read_text(encoding="utf-8")
if "def render_home" in src:
    sys.exit("app.py is already updated.")


def swap(old, new, end=None):
    """Replace `old`, or everything from `old` up to (not including) `end`."""
    global src
    if src.count(old) != 1 or (end and src.count(end) != 1):
        sys.exit(f"Nothing changed. Could not find exactly one match for: {old!r}")
    a = src.index(old)
    b = src.index(end) if end else a + len(old)
    src = src[:a] + new + src[b:]


swap("NAV_ITEMS = [", NAV, end="# RISKWISE FOLIO (portfolio analysis)")
swap('page_icon="📈"', 'page_icon=str(__import__("pathlib").Path(__file__).with_name("riskwise_icon.png"))')
swap("<h1>RiskWise Folio</h1>", "<h1>Folio</h1>")
swap("view = st.segmented_control(", "view = st.session_state.folio_tab\n\n        ", end="# VIEWS")
swap('if view == "Overview":\n', 'if view == "Risk Score":\n'
     '            render_risk_score(table, p_vol, p_dd, beta, avg_corr, n)\n'
     '        elif view == "Overview":\n')
swap('if st.session_state.nav == "Folio":', ROUTE + "\n\n", end="# RISKWISE DCF\n")
src = src.replace(ROUTE + "\n\n# RISKWISE DCF", ROUTE + "\n\n# ===============================================================\n# RISKWISE DCF")
swap('if st.session_state.page == "home":\n', SEARCH)
swap('rw-home-title">RiskWise DCF<', 'rw-home-title">Value a company<')
swap('"← Back to home"', '"← Change company"')
swap("SECTION = st.session_state.nav", "SECTION = st.session_state.dcf_tab")

compile(src, "app.py", "exec")
Path("app_old.py").write_text(app.read_text(encoding="utf-8"), encoding="utf-8")
app.write_text(src, encoding="utf-8")
print("Done. Now run: streamlit run app.py")
