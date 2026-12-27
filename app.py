"""
RiskWise: DCF valuation + portfolio analysis in one app.
Run with:  streamlit run app.py      (needs games.py next to this file)

Top bar:  Overview | Learn | Risk | Sentiment | Games   (RiskWise DCF)      Folio (RiskWise Folio)
"""

import time
import numpy as np
import pandas as pd
import yfinance as yf
import streamlit as st
import plotly.express as px
import plotly.graph_objects as go
import plotly.io as pio
from games import render_games_tab

st.set_page_config(page_title="RiskWise", page_icon=str(__import__("pathlib").Path(__file__).with_name("riskwise_icon.png")), layout="wide")

# ===============================================================
# THEME: dark layout, cards, big top navigation bar
# ===============================================================
PANEL, LINE, MUTED, TEXT, ACCENT = "#121826", "#1F2A3D", "#8B96A8", "#E6EAF2", "#00C48C"
GREEN, BLUE, RED = "#00C48C", "#4facfe", "#FF4B4B"

THEME_CSS = f"""
<style>
:root {{ --bg:#0B0F17; --panel:{PANEL}; --line:{LINE}; --muted:{MUTED}; --text:{TEXT}; --accent:{ACCENT}; }}
@keyframes fadeUp {{
    from {{ opacity: 0; transform: translateY(16px); }}
    to   {{ opacity: 1; transform: translateY(0); }}
}}
.stApp {{ background: var(--bg); }}
header[data-testid="stHeader"] {{ background: transparent; }}
#MainMenu, footer {{ visibility: hidden; }}
.block-container {{ padding-top: 1.4rem; max-width: 1320px; }}
section[data-testid="stSidebar"] {{ background:#0E1420; border-right:1px solid var(--line); }}

/* ---- Page background + header ---- */
.stApp {{ background: radial-gradient(1100px 420px at 50% -8%, rgba(0,196,140,.10), transparent 70%), var(--bg); }}
header[data-testid="stHeader"] {{ background: var(--bg); }}

/* ---- Tabs inside a page (Learn, Games): simple pills ---- */
div[data-baseweb="tab-list"] {{ gap:8px; border-bottom:none; margin-bottom:12px; flex-wrap:wrap; }}
button[data-baseweb="tab"] {{ height:38px; padding:0 16px; border-radius:20px; border:1px solid var(--line);
    background:transparent; color:var(--muted); font-weight:600; transition:color .15s, background .15s; }}
button[data-baseweb="tab"]:hover {{ color:var(--text); background:var(--panel); }}
button[data-baseweb="tab"][aria-selected="true"] {{ background:rgba(0,196,140,.12); border-color:var(--accent); color:var(--accent); }}
div[data-baseweb="tab-highlight"], div[data-baseweb="tab-border"] {{ display:none; }}

/* ---- TOP NAVIGATION BAR: big, sticky, always visible ---- */
.st-key-topnav {{ position:sticky; top:3.75rem; z-index:100; background:rgba(14,20,32,.93); backdrop-filter:blur(12px);
    border:1px solid var(--line); border-radius:18px; padding:6px 14px; margin:0 0 20px 0; box-shadow:0 8px 28px rgba(0,0,0,.45); }}
.st-key-topnav [data-testid="stHorizontalBlock"] {{ flex-wrap:nowrap !important; align-items:center; gap:4px !important; overflow-x:auto; }}
.st-key-topnav [data-testid="stColumn"], .st-key-topnav [data-testid="column"] {{ flex:0 0 auto !important; width:auto !important; min-width:0 !important; }}
.st-key-topnav [data-testid="stColumn"]:last-child, .st-key-topnav [data-testid="column"]:last-child {{ margin-left:auto; }}
.st-key-topnav button {{ background:transparent !important; border:none !important; box-shadow:none !important; color:var(--muted);
    padding:10px 18px; min-height:0; height:auto; border-radius:12px; transition:background .15s; }}
.st-key-topnav button p {{ font-size:1.15rem !important; font-weight:700 !important; color:inherit !important; white-space:nowrap; margin:0; }}
.st-key-topnav button:hover {{ background:var(--panel) !important; color:var(--text); }}
.st-key-topnav button[kind="primary"], .st-key-topnav button[data-testid="stBaseButton-primary"] {{ background:rgba(0,196,140,.14) !important; color:var(--accent); }}
.st-key-nav_Folio button {{ border:1px solid rgba(124,108,255,.45) !important; background:rgba(124,108,255,.10) !important; color:#A99BFF; }}
.st-key-nav_Folio button[kind="primary"], .st-key-nav_Folio button[data-testid="stBaseButton-primary"] {{ background:rgba(124,108,255,.28) !important; color:#CFC8FF; }}
.rw-navbrand {{ font-weight:800; font-size:1.3rem; letter-spacing:.01em; padding:0 18px 0 6px; margin-right:6px;
    border-right:1px solid var(--line); color:var(--text); white-space:nowrap; }}
.rw-navbrand span {{ background:linear-gradient(90deg,#00C48C,#4facfe); -webkit-background-clip:text; -webkit-text-fill-color:transparent; }}

/* ---- Cards ---- */
[data-testid="stPlotlyChart"], [data-testid="stDataFrame"] {{ background:var(--panel); border:1px solid var(--line);
    border-radius:14px; padding:8px; animation: fadeUp 0.8s ease-out; }}
[data-testid="stMetric"] {{ background:var(--panel); border:1px solid var(--line); border-radius:12px; padding:14px 16px;
    transition: transform 0.2s ease, box-shadow 0.2s ease, border-color 0.2s ease; }}
[data-testid="stMetric"]:hover {{ transform: translateY(-3px); border-color:var(--accent);
    box-shadow: 0 8px 24px rgba(0,196,140,0.2); }}
[data-testid="stMetricValue"], [data-testid="stMetricValue"] * {{ font-size:1.3rem !important; line-height:1.2 !important;
    white-space:normal !important; overflow:visible !important; text-overflow:clip !important; }}
[data-testid="stExpander"] {{ background:var(--panel); border:1px solid var(--line); border-radius:12px; }}
h2, h3 {{ font-weight:700; letter-spacing:-.01em; margin-top:1.4rem; }}

/* ---- Custom components ---- */
.rw-brand {{ font-weight:800; font-size:1.05rem; letter-spacing:.02em; color:var(--text); margin-bottom:6px; }}
.rw-brand span {{ color:var(--accent); }}
.rw-home-title {{ text-align:center; font-size:3rem; font-weight:800; margin:10px 0 0 0;
    background:linear-gradient(90deg,#00C48C,#4facfe); -webkit-background-clip:text; -webkit-text-fill-color:transparent;
    animation: fadeUp 0.8s ease-out; }}
.rw-title {{ font-size:2rem; font-weight:800; line-height:1.15; color:var(--text); margin:4px 0 6px 0; }}
.rw-title small {{ font-size:1rem; font-weight:600; color:var(--muted); margin-left:10px; }}
.rw-kpis {{ display:grid; grid-template-columns:repeat(4,1fr); gap:12px; margin:14px 0 18px 0; }}
.rw-kpi {{ background:var(--panel); border:1px solid var(--line); border-radius:14px; padding:16px 18px; }}
.rw-kpi .lbl {{ color:var(--muted); font-size:.78rem; text-transform:uppercase; letter-spacing:.06em; }}
.rw-kpi .val {{ font-size:1.7rem; font-weight:800; margin-top:4px; color:var(--text); }}
.rw-kpi .sub {{ font-size:.82rem; margin-top:2px; color:var(--muted); }}
@media (max-width: 800px) {{ .rw-kpis {{ grid-template-columns:repeat(2,1fr); }} }}

/* ---- Hero header + valuation range ---- */
.rw-hero {{ display:flex; justify-content:space-between; align-items:center; gap:16px;
    background:linear-gradient(135deg,#121826,#0F1B2B); border:1px solid var(--line); border-radius:16px;
    padding:18px 24px; margin:4px 0 10px 0; animation: fadeUp .7s ease-out; }}
.rw-hero .sub {{ color:var(--muted); font-size:.85rem; }}
.rw-hero .px {{ font-size:2.1rem; font-weight:800; line-height:1.1; }}
.rw-hero .chg {{ font-size:.95rem; font-weight:600; margin-top:2px; }}
.rw-kpi {{ transition: transform .2s ease, border-color .2s ease; animation: fadeUp .7s ease-out; }}
.rw-kpi:hover {{ transform: translateY(-3px); border-color: var(--accent); }}
.rw-range {{ background:var(--panel); border:1px solid var(--line); border-radius:14px; padding:14px 20px 8px 20px; margin:0 0 18px 0; }}
.rw-range .ttl {{ color:var(--muted); font-size:.78rem; text-transform:uppercase; letter-spacing:.06em; }}
.rw-bar {{ position:relative; height:10px; margin:44px 12px 84px 12px; background:#1B2538; border-radius:6px; }}
.rw-fill {{ position:absolute; top:0; height:10px; border-radius:6px; background:linear-gradient(90deg,#FF4B4B,#F5A623,#00C48C); opacity:.9; }}
.rw-mk {{ position:absolute; top:-7px; width:4px; height:24px; border-radius:2px; transform:translateX(-50%); }}
.rw-mk span {{ position:absolute; left:50%; transform:translateX(-50%); white-space:nowrap; font-size:.78rem; font-weight:700; }}
.rw-mk.up span {{ bottom:30px; }}
.rw-mk.down span {{ top:30px; }}

/* ---- Home page feature cards ---- */
.rw-features {{ display:grid; grid-template-columns:repeat(3,1fr); gap:14px; margin:30px auto 8px auto; max-width:980px; }}
.rw-feature {{ background:var(--panel); border:1px solid var(--line); border-radius:14px; padding:18px 20px; animation: fadeUp .9s ease-out; }}
.rw-feature .ic {{ font-size:1.5rem; }}
.rw-feature .tt {{ font-weight:700; margin-top:6px; }}
.rw-feature .ds {{ color:var(--muted); font-size:.88rem; margin-top:4px; }}
@media (max-width: 800px) {{ .rw-features {{ grid-template-columns:1fr; }} }}
</style>
"""
st.markdown(THEME_CSS, unsafe_allow_html=True)

# Make every Plotly chart (even ones that say template="plotly_dark") blend into the cards
_t = pio.templates["plotly_dark"].layout
_t.paper_bgcolor = "rgba(0,0,0,0)"
_t.plot_bgcolor = "rgba(0,0,0,0)"
_t.font.color = TEXT
_t.xaxis.gridcolor = LINE
_t.yaxis.gridcolor = LINE
pio.templates.default = "plotly_dark"

# ===============================================================
# TOP NAVIGATION BAR
# ===============================================================
import base64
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
# RISKWISE FOLIO (portfolio analysis): its own layout
# ===============================================================
FOLIO_CSS = """
<style>
:root { --accent:#7C6CFF; }
.stApp { background: radial-gradient(1100px 460px at 20% -10%, rgba(124,108,255,.16), transparent 70%), #0B0F17; }
.rw-folio-banner { display:flex; align-items:center; justify-content:space-between; gap:16px; margin:0 0 18px 0; padding:22px 28px;
    border-radius:18px; border:1px solid rgba(124,108,255,.35);
    background:linear-gradient(120deg, rgba(124,108,255,.22), rgba(79,172,254,.10) 60%, #121826); }
.rw-folio-banner h1 { margin:0; font-size:2rem; font-weight:800; color:#F2F0FF; }
.rw-folio-banner p { margin:4px 0 0 0; color:#B9B4D9; }
.rw-chips span { display:inline-block; margin-left:8px; padding:4px 12px; border-radius:20px; font-size:.8rem; font-weight:600;
    background:rgba(124,108,255,.18); color:#CFC8FF; border:1px solid rgba(124,108,255,.4); }
.st-key-folio_left { background:#121826; border:1px solid #1F2A3D; border-radius:16px; padding:16px 18px; }
[data-testid="stMetric"]:hover { border-color:#7C6CFF !important; box-shadow:0 8px 24px rgba(124,108,255,.22) !important; }
.rw-note { background:#121826; border:1px solid #1F2A3D; border-left:5px solid var(--c,#4facfe);
    border-radius:12px; padding:12px 16px; margin-bottom:10px; color:#E6EAF2; }
.rw-note b { color:var(--c,#4facfe); }
</style>
"""

TD = 252  # trading days per year
BENCHMARKS = {"S&P 500 (SPY)": "SPY", "Nasdaq 100 (QQQ)": "QQQ", "US Total Market (VTI)": "VTI", "Global Stocks (VT)": "VT"}
PERIODS = {"1 year": "1y", "3 years": "3y", "5 years": "5y"}
SAMPLE = pd.DataFrame({"Ticker": ["AAPL", "MSFT", "NVDA", "KO", "JNJ", "VTI"], "Amount": [10.0, 6.0, 5.0, 25.0, 8.0, 12.0]})


# ---------------------------------------------------------------
# DATA
# ---------------------------------------------------------------
@st.cache_data(ttl=3600, show_spinner=False)
def load_prices(tickers, period):
    data = yf.download(list(tickers), period=period, auto_adjust=True, progress=False)
    close = data["Close"] if "Close" in data else data
    if isinstance(close, pd.Series):
        close = close.to_frame(tickers[0])
    return close.dropna(how="all")


@st.cache_data(ttl=3600, show_spinner=False)
def risk_free():
    try:
        return float(yf.Ticker("^TNX").history(period="5d")["Close"].iloc[-1]) / 100
    except Exception:
        return 0.04


@st.cache_data(ttl=86400, show_spinner=False)
def get_sector(t):
    try:
        i = yf.Ticker(t).get_info()
        if i.get("quoteType") in ("ETF", "MUTUALFUND"):
            return "ETF / Fund"
        return i.get("sector") or "Unknown"
    except Exception:
        return "Unknown"


def ann_return(r):
    return float((1 + r).prod() ** (TD / len(r)) - 1)


def ann_vol(r):
    return float(r.std() * np.sqrt(TD))


def drawdown(r):
    c = (1 + r).cumprod()
    return c / c.cummax() - 1


def note(text, color=BLUE):
    st.markdown(f'<div class="rw-note" style="--c:{color};">{text}</div>', unsafe_allow_html=True)


def render_folio():
    st.markdown(FOLIO_CSS, unsafe_allow_html=True)
    st.markdown(
        '<div class="rw-folio-banner"><div><h1>Folio</h1>'
    "<p>See how your whole portfolio performs, how risky it is, and how diversified it really is.</p></div>"
    '<div class="rw-chips"><span>Free</span><span>No sign-up</span><span>Nothing stored</span></div></div>',
        unsafe_allow_html=True,
    )

    left_col, right_col = st.columns([1, 3], gap="large")
    with left_col:
        with st.container(key="folio_left"):
            st.markdown("#### Your portfolio")
            mode = st.radio(
                "My amounts are in", ["Shares", "Dollars", "Percent weights"], key="folio_mode",
                help="Shares: how many shares you own. Dollars: how much money is in each holding. Percent weights: just the split, like 40 / 30 / 30.",
            )
            period_label = st.selectbox("History to analyze", list(PERIODS.keys()), index=1, key="folio_period")
            bench_label = st.selectbox("Compare against", list(BENCHMARKS.keys()), key="folio_bench")
            up = st.file_uploader("Or upload a CSV (columns: Ticker, Amount)", type="csv", key="folio_upload")
            st.caption("Your holdings are only used to run the analysis in this session. Nothing is stored.")

            if "folio_holdings" not in st.session_state:
                st.session_state.folio_holdings = SAMPLE.copy()
                st.session_state.folio_is_sample = True

            if up is not None and st.session_state.get("folio_up_id") != (up.name, up.size):
                try:
                    df_up = pd.read_csv(up)
                    df_up.columns = [str(c).strip().title() for c in df_up.columns]
                    if {"Ticker", "Amount"} <= set(df_up.columns):
                        st.session_state.folio_holdings = df_up[["Ticker", "Amount"]]
                        st.session_state.folio_is_sample = False
                        st.session_state.folio_up_id = (up.name, up.size)
                        st.rerun()
                    else:
                        st.error("The CSV needs columns named Ticker and Amount.")
                except Exception:
                    st.error("Could not read that CSV.")

            with st.form("folio_form"):
                st.markdown("**Your holdings** (add or delete rows, then press Analyze)")
                edited = st.data_editor(
                    st.session_state.folio_holdings, num_rows="dynamic", use_container_width=True, hide_index=True,
                    column_config={
                        "Ticker": st.column_config.TextColumn("Ticker", help="Stock or ETF symbol, e.g. AAPL, VTI"),
                        "Amount": st.column_config.NumberColumn("Amount", min_value=0.0, help="Shares, dollars or % depending on the setting above"),
                    },
                )
                submitted = st.form_submit_button("Analyze portfolio", type="primary")
            if submitted:
                st.session_state.folio_holdings = edited
                st.session_state.folio_is_sample = False
                st.rerun()

            if st.session_state.get("folio_is_sample"):
                st.caption("Showing a sample portfolio. Replace it with your own holdings. The sample amounts are in shares.")
    with right_col:
        # Clean the table
        h = st.session_state.folio_holdings.copy()
        h["Ticker"] = h["Ticker"].astype(str).str.upper().str.strip()
        h["Amount"] = pd.to_numeric(h["Amount"], errors="coerce")
        h = h[(h["Ticker"] != "") & (h["Ticker"] != "NAN") & (h["Amount"] > 0)]
        h = h.groupby("Ticker", as_index=False)["Amount"].sum()
        if h.empty:
            st.info("Add at least one holding with a positive amount to begin.")
            st.stop()

        # ---------------------------------------------------------------
        # BUILD THE PORTFOLIO
        # ---------------------------------------------------------------
        bench = BENCHMARKS[bench_label]
        want = list(h["Ticker"])
        with st.spinner("Loading market data..."):
            prices_all = load_prices(tuple(dict.fromkeys(want + [bench])), PERIODS[period_label])

        missing = [t for t in want if t not in prices_all.columns or prices_all[t].dropna().empty]
        if missing:
            st.warning(f"No price data found for: {', '.join(missing)}. They were left out. Check the ticker symbols.")
        h = h[~h["Ticker"].isin(missing)].reset_index(drop=True)
        if h.empty or bench not in prices_all.columns:
            st.error("Could not load enough data to run the analysis. Try again in a minute.")
            st.stop()

        held = list(h["Ticker"])
        prices = prices_all[held + ([bench] if bench not in held else [])].dropna()
        if len(prices) < 60:
            st.error("Not enough overlapping price history. Try a shorter history window or remove very new tickers.")
            st.stop()
        if prices.index[0] > prices_all.dropna(how="all").index[0] + pd.Timedelta(days=10):
            st.info(f"Some holdings are newer, so the analysis starts on {prices.index[0]:%b %d, %Y} when all of them have data.")

        last = prices.iloc[-1]
        if mode == "Shares":
            value = h["Amount"].values * last[held].values
        elif mode == "Dollars":
            value = h["Amount"].values
        else:
            value = h["Amount"].values / h["Amount"].sum() * 10000.0
        total = float(value.sum())
        w = value / total
        show_dollars = mode != "Percent weights"
        start_amt = total if show_dollars else 10000.0

        rets = prices.pct_change().dropna()
        port = pd.Series(rets[held].values @ w, index=rets.index)  # current weights held constant
        b_ret = rets[bench]
        rf = risk_free()

        p_ann, p_vol = ann_return(port), ann_vol(port)
        b_ann, b_vol = ann_return(b_ret), ann_vol(b_ret)
        sharpe = (p_ann - rf) / p_vol if p_vol > 0 else np.nan
        beta = float(np.cov(port, b_ret)[0, 1] / np.var(b_ret, ddof=1))
        p_dd, b_dd = float(drawdown(port).min()), float(drawdown(b_ret).min())
        var95 = float(np.percentile(port, 5))

        cov = rets[held].cov() * TD
        vols = rets[held].std() * np.sqrt(TD)
        port_var = float(w @ cov.values @ w)
        risk_share = w * (cov.values @ w) / port_var if port_var > 0 else w
        n = len(held)
        hhi = float((w ** 2).sum())
        eff_n = 1 / hhi
        corr = rets[held].corr()
        avg_corr = float(corr.values[np.triu_indices(n, 1)].mean()) if n > 1 else np.nan
        div_ratio = float((w * vols.values).sum() / np.sqrt(port_var)) if port_var > 0 else np.nan

        with st.spinner("Looking up sectors..."):
            sectors = [get_sector(t) for t in held]
        period_ret = (prices[held].iloc[-1] / prices[held].iloc[0] - 1).values

        table = pd.DataFrame({
            "Ticker": held, "Sector": sectors, "Weight": w, "Value": value if show_dollars else np.nan,
            "Return (period)": period_ret, "Volatility": vols.values, "Share of risk": risk_share,
        }).sort_values("Weight", ascending=False).reset_index(drop=True)

        # Key numbers stay visible in every view
        ka = st.columns(3)
        ka[0].metric("Portfolio value" if show_dollars else "Holdings", f"${total:,.0f}" if show_dollars else f"{n}")
        ka[1].metric("Annualized return", f"{p_ann:+.1%}", f"{p_ann - b_ann:+.1%} vs {bench}",
                     help="Average yearly growth rate over the selected history, assuming you held today's mix the whole time.")
        ka[2].metric("Volatility", f"{p_vol:.1%}", help="How much returns swing in a typical year. Higher means a bumpier ride.")
        kb = st.columns(3)
        kb[0].metric("Sharpe ratio", f"{sharpe:.2f}",
                     help="Return above the risk-free rate per unit of risk. Above 1 is generally considered good. Compare it with the benchmark.")
        kb[1].metric("Worst drawdown", f"{p_dd:.1%}", help="Biggest fall from a peak to a low point in the period.")
        kb[2].metric("Beta", f"{beta:.2f}", help="1.0 moves with the benchmark. Above 1 swings more than the market, below 1 swings less.")

        view = st.session_state.folio_tab

        # VIEWS
        # ---------------------------------------------------------------

        # ===================== OVERVIEW =====================
        if view == "Risk Score":
            render_risk_score(table, p_vol, p_dd, beta, avg_corr, n)
        elif view == "Overview":
            # What stands out
            st.subheader("What stands out")
            flags = []
            top = table.iloc[0]
            if top["Weight"] > 0.30 and n > 1:
                flags.append((RED, "Concentration", f"{top['Ticker']} is {top['Weight']:.0%} of the portfolio. One bad outcome there moves the whole portfolio."))
            sec = table[~table["Sector"].isin(["ETF / Fund", "Unknown"])].groupby("Sector")["Weight"].sum()
            if len(sec) and sec.max() > 0.50:
                flags.append(("#F5A623", "Sector tilt", f"{sec.idxmax()} makes up {sec.max():.0%} of the portfolio, so a sector-wide downturn would hit you hard."))
            if n > 1 and avg_corr > 0.70:
                flags.append(("#F5A623", "Holdings move together", f"The average correlation between your holdings is {avg_corr:.2f}. They tend to rise and fall at the same time, which limits diversification."))
            if n < 5:
                flags.append(("#F5A623", "Few holdings", f"With only {n} holding(s), individual stock risk is high. Broad funds spread this risk across hundreds of companies."))
            if beta > 1.2:
                flags.append(("#F5A623", "Higher market risk", f"Beta of {beta:.2f} means the portfolio has tended to move about {beta:.1f}x as much as {bench}."))
            elif beta < 0.8:
                flags.append((BLUE, "Lower market risk", f"Beta of {beta:.2f} means the portfolio has tended to move less than {bench}."))
            if eff_n < n * 0.6 and n > 2:
                flags.append((BLUE, "Uneven weights", f"You hold {n} positions, but because of how the money is split it behaves like about {eff_n:.1f} equally weighted ones."))
            flags.append((GREEN if p_ann >= b_ann else BLUE, "Versus the benchmark",
                          f"Over {period_label}, today's mix would have returned {p_ann:.1%} a year with {p_vol:.1%} volatility, against {b_ann:.1%} and {b_vol:.1%} for {bench}."))
            for c, t, msg in flags:
                note(f"<b>{t}.</b> {msg}", c)

            # Growth chart
            st.subheader(f"Growth of {'your portfolio' if show_dollars else '$10,000'} vs {bench}")
            g = pd.DataFrame({"Portfolio": (1 + port).cumprod() * start_amt, bench: (1 + b_ret).cumprod() * start_amt})
            fig = go.Figure()
            fig.add_trace(go.Scatter(x=g.index, y=g["Portfolio"], name="Portfolio", line=dict(color=GREEN, width=2.5)))
            fig.add_trace(go.Scatter(x=g.index, y=g[bench], name=bench, line=dict(color=BLUE, width=1.8, dash="dot")))
            fig.update_layout(height=380, hovermode="x unified", yaxis_tickprefix="$", margin=dict(l=10, r=10, t=10, b=10),
                              legend=dict(orientation="h", y=1.08))
            st.plotly_chart(fig, use_container_width=True)
            st.caption("Backtest of today's holdings and weights as if you had held them for the whole period. It ignores trading costs and taxes, and past results do not predict the future.")

            c1, c2 = st.columns([2, 3])
            with c1:
                st.subheader("Allocation")
                fig_pie = px.pie(table, names="Ticker", values="Weight", hole=0.55,
                                 color_discrete_sequence=px.colors.qualitative.Set3)
                fig_pie.update_traces(textinfo="label+percent", textposition="inside")
                fig_pie.update_layout(height=360, showlegend=False, margin=dict(l=10, r=10, t=10, b=10))
                st.plotly_chart(fig_pie, use_container_width=True)
            with c2:
                st.subheader("Holdings")
                shown = table.copy()
                for c in ["Weight", "Return (period)", "Volatility", "Share of risk"]:
                    shown[c] = shown[c] * 100
                st.dataframe(
                    shown, hide_index=True, use_container_width=True, height=360,
                    column_config={
                        "Weight": st.column_config.NumberColumn("Weight", format="%.1f%%"),
                        "Value": st.column_config.NumberColumn("Value", format="$%.0f"),
                        "Return (period)": st.column_config.NumberColumn("Return (period)", format="%.1f%%"),
                        "Volatility": st.column_config.NumberColumn("Volatility", format="%.1f%%"),
                        "Share of risk": st.column_config.NumberColumn("Share of risk", format="%.1f%%",
                                                                       help="How much of the portfolio's total risk comes from this holding."),
                    },
                )
                st.download_button("Download table (CSV)", table.to_csv(index=False), "portfolio_analysis.csv", "text/csv")

        # ===================== RISK =====================
        elif view == "Risk":
            st.subheader("Drawdowns: how far it fell from its peak")
            dd = pd.DataFrame({"Portfolio": drawdown(port), bench: drawdown(b_ret)})
            fig_dd = go.Figure()
            fig_dd.add_trace(go.Scatter(x=dd.index, y=dd["Portfolio"], name="Portfolio", line=dict(color=RED, width=2),
                                        fill="tozeroy", fillcolor="rgba(255,75,75,0.12)"))
            fig_dd.add_trace(go.Scatter(x=dd.index, y=dd[bench], name=bench, line=dict(color=BLUE, width=1.5, dash="dot")))
            fig_dd.update_layout(height=340, hovermode="x unified", yaxis_tickformat=".0%", margin=dict(l=10, r=10, t=10, b=10),
                                 legend=dict(orientation="h", y=1.1))
            st.plotly_chart(fig_dd, use_container_width=True)
            st.caption(f"Worst fall: portfolio {p_dd:.1%}, {bench} {b_dd:.1%}.")

            r1, r2 = st.columns(2)
            with r1:
                st.subheader("Daily return distribution")
                fig_h = px.histogram(x=port * 100, nbins=60, labels={"x": "Daily return (%)"})
                fig_h.add_vline(x=var95 * 100, line_dash="dash", line_color=RED, annotation_text="5% worst days")
                fig_h.update_layout(height=340, showlegend=False, margin=dict(l=10, r=10, t=10, b=10))
                st.plotly_chart(fig_h, use_container_width=True)
                st.caption(f"On roughly 1 day in 20, this portfolio lost {abs(var95):.1%} or more.")
            with r2:
                st.subheader("Where the risk comes from")
                rc = table.sort_values("Share of risk", ascending=True)
                fig_rc = go.Figure()
                fig_rc.add_trace(go.Bar(y=rc["Ticker"], x=rc["Weight"], name="Share of money", orientation="h", marker_color=BLUE))
                fig_rc.add_trace(go.Bar(y=rc["Ticker"], x=rc["Share of risk"], name="Share of risk", orientation="h", marker_color=RED))
                fig_rc.update_layout(barmode="group", height=340, xaxis_tickformat=".0%", margin=dict(l=10, r=10, t=10, b=10),
                                     legend=dict(orientation="h", y=1.1))
                st.plotly_chart(fig_rc, use_container_width=True)
                st.caption("When the red bar is longer than the blue one, that holding adds more risk than its size suggests.")

            st.subheader("Stress test: what if the market falls?")
            drop = st.slider("Market drop", -50, -5, -20, 5, format="%d%%",
                             help="Estimates the loss using beta. Real losses can be bigger or smaller, because beta only describes past behavior.")
            est = beta * drop / 100
            s1, s2 = st.columns(2)
            s1.metric("Estimated portfolio move", f"{est:+.1%}")
            if show_dollars:
                s2.metric("Estimated change in value", f"{total * est:+,.0f} USD")
            st.caption(f"Estimate = beta ({beta:.2f}) x market move. A rough rule of thumb, not a forecast.")

        # ===================== DIVERSIFICATION =====================
        elif view == "Diversification":
            d = st.columns(4)
            d[0].metric("Holdings", f"{n}")
            d[1].metric("Effective holdings", f"{eff_n:.1f}",
                        help="How many equally sized positions would be as concentrated as yours. Far below your actual count means a few positions dominate.")
            d[2].metric("Largest position", f"{table.iloc[0]['Weight']:.0%}", table.iloc[0]["Ticker"], delta_color="off")
            d[3].metric("Avg. correlation", f"{avg_corr:.2f}" if n > 1 else "N/A",
                        help="1 means holdings move in lockstep, 0 means unrelated, negative means they move in opposite directions. Lower is better for diversification.")
            if n > 1:
                st.metric("Diversification ratio", f"{div_ratio:.2f}",
                          help="Average holding volatility divided by portfolio volatility. Above 1 means diversification is lowering your risk.")

            q1, q2 = st.columns(2)
            with q1:
                st.subheader("By sector")
                sec_df = table.groupby("Sector", as_index=False)["Weight"].sum().sort_values("Weight", ascending=False)
                fig_s = px.bar(sec_df, x="Sector", y="Weight", color_discrete_sequence=[GREEN])
                fig_s.update_layout(height=360, yaxis_tickformat=".0%", margin=dict(l=10, r=10, t=10, b=10))
                st.plotly_chart(fig_s, use_container_width=True)
                st.caption("Funds and ETFs are grouped together because they already hold many sectors inside them.")
            with q2:
                st.subheader("Correlation between holdings")
                if n > 1:
                    fig_c = px.imshow(corr, text_auto=".2f", color_continuous_scale="RdBu_r", zmin=-1, zmax=1, aspect="auto")
                    fig_c.update_layout(height=360, margin=dict(l=10, r=10, t=10, b=10))
                    st.plotly_chart(fig_c, use_container_width=True)
                else:
                    st.info("Add a second holding to see correlations.")

        # ===================== EXPLORE =====================
        elif view == "Explore":
            st.subheader("Risk vs. return: could the same stocks be mixed differently?")
            if n < 2:
                st.info("Add at least two holdings to explore different mixes.")
            else:
                mu = rets[held].mean().values * TD
                rng = np.random.default_rng(7)
                W = rng.dirichlet(np.ones(n), 4000)
                r_s = W @ mu
                v_s = np.sqrt(np.einsum("ij,jk,ik->i", W, cov.values, W))
                sh_s = (r_s - rf) / v_s
                i_best, i_min = int(np.argmax(sh_s)), int(np.argmin(v_s))
                fig_f = go.Figure()
                fig_f.add_trace(go.Scatter(x=v_s, y=r_s, mode="markers", name="Random mixes",
                                           marker=dict(size=5, color=sh_s, colorscale="Viridis", showscale=True,
                                                       colorbar=dict(title="Sharpe")), hoverinfo="skip"))
                for nm, x, y, col, sym in [("Your portfolio", p_vol, float(w @ mu), GREEN, "star"),
                                           ("Best Sharpe mix", v_s[i_best], r_s[i_best], "#F5A623", "diamond"),
                                           ("Lowest-risk mix", v_s[i_min], r_s[i_min], BLUE, "diamond")]:
                    fig_f.add_trace(go.Scatter(x=[x], y=[y], mode="markers", name=nm,
                                               marker=dict(size=16, color=col, symbol=sym, line=dict(width=1, color="white"))))
                fig_f.update_layout(height=420, xaxis_title="Volatility (risk)", yaxis_title="Expected return (historical)",
                                    xaxis_tickformat=".0%", yaxis_tickformat=".0%", margin=dict(l=10, r=10, t=10, b=10),
                                    legend=dict(orientation="h", y=1.1))
                st.plotly_chart(fig_f, use_container_width=True)
                mix = pd.DataFrame({"Ticker": held, "Your weight": w, "Best Sharpe mix": W[i_best], "Lowest-risk mix": W[i_min]})
                mix_show = mix.copy()
                mix_show[mix.columns[1:]] = mix_show[mix.columns[1:]] * 100
                st.dataframe(mix_show, hide_index=True, use_container_width=True,
                             column_config={c: st.column_config.NumberColumn(c, format="%.1f%%") for c in mix.columns[1:]})
                note("<b>Read this carefully.</b> These mixes are built from past returns, and past returns are a poor guide to future ones. "
             "The 'best' mix just reflects which stocks did well recently. Use this to see how weights change risk, not as a recommendation.", "#F5A623")

            st.subheader("Where could this portfolio be in the future?")
            f1, f2, f3 = st.columns(3)
            yrs = f1.slider("Years", 1, 30, 10)
            exp_r = f2.slider("Assumed yearly return", -5.0, 15.0, float(np.clip(round(p_ann * 100, 1), 0.0, 10.0)), 0.5, format="%.1f%%",
                              help="Defaults to your historical return, capped at 10%. Recent history can be unusually good or bad, so change this to see how much it matters.") / 100
            exp_v = f3.slider("Assumed yearly volatility", 5.0, 50.0, float(np.clip(round(p_vol * 100, 1), 5.0, 50.0)), 0.5, format="%.1f%%") / 100
            rng2 = np.random.default_rng(11)
            steps, dt, sims = yrs * 12, 1 / 12, 2000
            z = rng2.standard_normal((sims, steps))
            paths = start_amt * np.exp(np.cumsum((exp_r - 0.5 * exp_v ** 2) * dt + exp_v * np.sqrt(dt) * z, axis=1))
            xs = np.arange(1, steps + 1) / 12
            pct = {p: np.percentile(paths, p, axis=0) for p in (5, 25, 50, 75, 95)}
            fig_p = go.Figure()
            fig_p.add_trace(go.Scatter(x=xs, y=pct[95], line=dict(width=0), showlegend=False, hoverinfo="skip"))
            fig_p.add_trace(go.Scatter(x=xs, y=pct[5], fill="tonexty", fillcolor="rgba(79,172,254,0.12)", line=dict(width=0), name="5th to 95th percentile"))
            fig_p.add_trace(go.Scatter(x=xs, y=pct[75], line=dict(width=0), showlegend=False, hoverinfo="skip"))
            fig_p.add_trace(go.Scatter(x=xs, y=pct[25], fill="tonexty", fillcolor="rgba(0,196,140,0.18)", line=dict(width=0), name="25th to 75th percentile"))
            fig_p.add_trace(go.Scatter(x=xs, y=pct[50], line=dict(color=GREEN, width=2.5), name="Median"))
            fig_p.update_layout(height=380, xaxis_title="Years from now", yaxis_tickprefix="$", yaxis_tickformat=",.0f",
                                margin=dict(l=10, r=10, t=10, b=10), legend=dict(orientation="h", y=1.1))
            st.plotly_chart(fig_p, use_container_width=True)
            e1, e2, e3 = st.columns(3)
            label = "your portfolio" if show_dollars else "$10,000"
            e1.metric("Bad case (5th pct.)", f"${pct[5][-1]:,.0f}", help=f"Only 1 in 20 simulations ended lower, starting from {label}.")
            e2.metric("Median", f"${pct[50][-1]:,.0f}")
            e3.metric("Good case (95th pct.)", f"${pct[95][-1]:,.0f}", help="Only 1 in 20 simulations ended higher.")
            st.caption("Simulated with random monthly returns around your assumptions. It is a way to see the range of outcomes, not a prediction. Deposits, withdrawals, fees and taxes are not included.")

        st.markdown(
            '<div style="margin:26px 0 6px 0; font-size:0.8rem; color:#8B96A8;">Educational tool using Yahoo Finance data, which can be delayed or incomplete. '
    "Not investment, tax or legal advice. Past performance does not predict future results.</div>",
            unsafe_allow_html=True,
        )


if st.session_state.tool == "home":
    render_home()
    st.stop()
if st.session_state.tool == "folio":
    render_folio()
    st.stop()


# ===============================================================
# RISKWISE DCF
# ===============================================================
def brand():
    st.markdown('<div class="rw-brand">Risk<span>Wise</span> DCF</div>', unsafe_allow_html=True)


def company_title(name, tkr):
    return f'<div class="rw-title">{name}<small>{tkr}</small></div>'


def kpi_strip(price, fair_value, upside, fcf0, label, color):
    """Always-visible summary above the tabs."""
    up_color = ACCENT if upside >= 0 else "#FF4B4B"
    st.markdown(
        f"""
<div class="rw-kpis">
  <div class="rw-kpi"><div class="lbl">Current price</div><div class="val">&#36;{price:,.2f}</div></div>
  <div class="rw-kpi" style="border-color:{color};"><div class="lbl">DCF fair value</div>
       <div class="val" style="color:{color};">&#36;{fair_value:,.2f}</div><div class="sub">{label}</div></div>
  <div class="rw-kpi"><div class="lbl">Upside / downside</div>
       <div class="val" style="color:{up_color};">{upside:+.1%}</div></div>
  <div class="rw-kpi"><div class="lbl">Free cash flow</div><div class="val">&#36;{fcf0 / 1e9:,.1f}B</div></div>
</div>""",
        unsafe_allow_html=True,
    )


def hero_card(name, tkr, px_now, day_chg, exch):
    chg_html = ""
    if day_chg is not None:
        c = ACCENT if day_chg >= 0 else "#FF4B4B"
        arrow = "▲" if day_chg >= 0 else "▼"
        chg_html = f'<div class="chg" style="color:{c};">{arrow} {day_chg:+.2%} today</div>'
    st.markdown(
        f'<div class="rw-hero"><div><div class="rw-title">{name}<small>{tkr}</small></div>'
        f'<div class="sub">{exch or ""}</div></div>'
        f'<div style="text-align:right;"><div class="px">&#36;{px_now:,.2f}</div>{chg_html}</div></div>',
        unsafe_allow_html=True,
    )


def valuation_range(bear, base, bull, px_now):
    """Bear-to-bull fair value bar with the current price marked on it."""
    vals = [bear, base, bull, px_now]
    lo, hi = min(vals), max(vals)
    pad = (hi - lo) * 0.12 or 1
    lo, hi = lo - pad, hi + pad
    pos = lambda v: (v - lo) / (hi - lo) * 100
    st.markdown(
        f"""
<div class="rw-range"><div class="ttl">Fair value range (bear to bull) vs. current price</div>
<div class="rw-bar">
  <div class="rw-fill" style="left:{pos(bear):.1f}%; width:{pos(bull) - pos(bear):.1f}%;"></div>
  <div class="rw-mk down" style="left:{pos(bear):.1f}%; background:#FF4B4B;"><span style="color:#FF4B4B;">Bear &#36;{bear:,.0f}</span></div>
  <div class="rw-mk down" style="left:{pos(bull):.1f}%; background:#00C48C;"><span style="color:#00C48C;">Bull &#36;{bull:,.0f}</span></div>
  <div class="rw-mk down" style="left:{pos(base):.1f}%; background:#4facfe;"><span style="color:#4facfe; top:56px;">Base &#36;{base:,.0f}</span></div>
  <div class="rw-mk up" style="left:{pos(px_now):.1f}%; background:#FFFFFF;"><span style="color:#FFFFFF;">Price &#36;{px_now:,.0f}</span></div>
</div></div>""",
        unsafe_allow_html=True,
    )


# ---------------- Company search ----------------
POPULAR = {
    "apple": "AAPL", "microsoft": "MSFT", "google": "GOOGL", "alphabet": "GOOGL",
    "amazon": "AMZN", "tesla": "TSLA", "nvidia": "NVDA", "meta": "META",
    "facebook": "META", "netflix": "NFLX", "coca cola": "KO", "coca-cola": "KO",
    "pepsi": "PEP", "walmart": "WMT", "nike": "NKE", "disney": "DIS",
    "mcdonalds": "MCD", "mcdonald's": "MCD", "starbucks": "SBUX", "home depot": "HD",
    "at&t": "T", "verizon": "VZ", "intel": "INTC", "amd": "AMD", "costco": "COST",
}


@st.cache_data(ttl=3600)
def search_companies(query):
    """Look up companies by name. Returns a list of (ticker, name, exchange)."""
    out = []
    try:
        for r in yf.Search(query, max_results=10).quotes:
            if r.get("quoteType") == "EQUITY" and r.get("symbol"):
                name = r.get("longname") or r.get("shortname") or r["symbol"]
                out.append((r["symbol"], name, r.get("exchDisp") or r.get("exchange") or ""))
    except Exception:
        pass
    if not out and query.lower() in POPULAR:  # backup if the search service is unavailable
        out.append((POPULAR[query.lower()], query.title(), ""))
    return out


# ---------------- Page routing: home vs. analysis ----------------
if "page" not in st.session_state:
    st.session_state.page = "home"
    st.session_state.ticker = None


def go_analysis(t):
    st.session_state.ticker = t
    st.session_state.page = "analysis"


def go_home():
    st.session_state.page = "home"


if st.session_state.page == "home":
    if st.session_state.dcf_tab == "Games":
        render_games_tab()
        st.stop()
    if st.session_state.dcf_tab != "Overview":
        st.info(f"Pick a company below to open {st.session_state.dcf_tab}.")
    st.markdown('<div class="rw-home-title">Value a company</div>', unsafe_allow_html=True)
    st.markdown(
        '<div style="text-align:center; margin:6px 0 22px 0; color:#9AA4B2; font-size:1.1rem;">'
        "Learn how a company is valued, and why. Type a company below to begin."
        "</div>",
        unsafe_allow_html=True,
    )
    _, mid, _ = st.columns([1, 2, 1])
    with mid:
        q = st.text_input(
            "Company", placeholder="Type a company name or ticker, e.g. Nike, Coca Cola, KO",
            label_visibility="collapsed",
        ).strip()
        found = search_companies(q) if q else []
        if found:
            labels = [f"{n} ({s})" + (f" · {e}" if e else "") for s, n, e in found]
            pick = st.selectbox("Select a match", labels)
            st.button(
                "Analyze →", type="primary", use_container_width=True,
                on_click=go_analysis, args=(found[labels.index(pick)][0],),
            )
        elif q:
            st.caption("No company found by that name. Check the spelling, or try it as a ticker.")
            st.button("Try it as a ticker", on_click=go_analysis, args=(q.upper(),))

        st.markdown("**Or start with an example:**")
        ex_cols = st.columns(4)
        for col, (nm, tk) in zip(ex_cols, [("Apple", "AAPL"), ("Coca-Cola", "KO"), ("Nike", "NKE"), ("Nvidia", "NVDA")]):
            col.button(nm, key=f"ex_{tk}", on_click=go_analysis, args=(tk,), use_container_width=True)

    st.markdown(
        """
<div class="rw-features">
  <div class="rw-feature"><div class="ic">📊</div><div class="tt">Value it</div>
    <div class="ds">Build a DCF from live cash flow data and see bear, base and bull cases.</div></div>
  <div class="rw-feature"><div class="ic">🎲</div><div class="tt">Stress test it</div>
    <div class="ds">Run thousands of simulations to see how fragile the valuation really is.</div></div>
  <div class="rw-feature"><div class="ic">🎓</div><div class="tt">Learn why</div>
    <div class="ds">Plain-English explanations that update as you change the assumptions.</div></div>
</div>""",
        unsafe_allow_html=True,
    )
    st.caption("Educational tool using live Yahoo Finance data. Not investment advice.")
    st.stop()

# ---------------- Scrolling ticker tape ----------------
TAPE_SYMBOLS = {
    "^GSPC": "S&P 500", "^DJI": "DOW", "^IXIC": "NASDAQ",
    "AAPL": "AAPL", "MSFT": "MSFT", "NVDA": "NVDA", "AMZN": "AMZN",
    "GOOGL": "GOOGL", "TSLA": "TSLA", "META": "META", "JPM": "JPM", "KO": "KO",
}


@st.cache_data(ttl=300)
def load_tape():
    """Latest price and daily % change for each symbol (refreshes every 5 minutes)."""
    data = yf.download(list(TAPE_SYMBOLS.keys()), period="5d", progress=False)["Close"]
    items = []
    for sym, name in TAPE_SYMBOLS.items():
        try:
            s = data[sym].dropna()
            last, prev = float(s.iloc[-1]), float(s.iloc[-2])
            items.append((name, last, last / prev - 1))
        except Exception:
            continue
    return items


try:
    tape = load_tape()
except Exception:
    tape = []

if tape:
    pieces = []
    for name, last, chg in tape:
        cls = "up" if chg >= 0 else "down"
        arrow = "▲" if chg >= 0 else "▼"
        pieces.append(
            f'<span class="tape-item"><b>{name}</b> {last:,.2f} <span class="{cls}">{arrow} {chg:+.2%}</span></span>'
        )
    tape_html = "".join(pieces)

    st.markdown(
        """
<style>
.tape-wrap { overflow: hidden; background: #0A0E14; border: 1px solid #1F2A3D;
             border-radius: 10px; padding: 10px 0; margin-bottom: 14px; }
.tape-track { display: inline-flex; white-space: nowrap; animation: tapeScroll 45s linear infinite; }
.tape-wrap:hover .tape-track { animation-play-state: paused; }
.tape-item { padding: 0 28px; font-size: 0.95rem; color: #FAFAFA; }
.tape-item .up { color: #00C48C; font-weight: 600; }
.tape-item .down { color: #FF4B4B; font-weight: 600; }
@keyframes tapeScroll { from { transform: translateX(0); } to { transform: translateX(-50%); } }
</style>
""",
        unsafe_allow_html=True,
    )
    st.markdown(
        f'<div class="tape-wrap"><div class="tape-track">{tape_html}{tape_html}</div></div>',
        unsafe_allow_html=True,
    )
st.caption("Live data from Yahoo Finance. For educational purposes, not investment advice.")


# ---------------------------------------------------------------
# 1. DATA: pull live market data and financial statements
# ---------------------------------------------------------------
def _fetch_info(ticker):
    """Company info from Yahoo, retried, with a backup source for sector/industry."""
    t = yf.Ticker(ticker)
    info = {}
    for attempt in range(3):
        try:
            info = dict(t.get_info() or {})
        except Exception:
            info = {}
        if info.get("sector") or info.get("longName"):
            break
        time.sleep(1.0 + attempt)
    if not info.get("sector"):  # backup: Yahoo's search results often carry sector and industry
        try:
            for r in yf.Search(ticker, max_results=5).quotes:
                if r.get("symbol", "").upper() == ticker.upper():
                    info.setdefault("sector", r.get("sectorDisp") or r.get("sector"))
                    info.setdefault("industry", r.get("industryDisp") or r.get("industry"))
                    info.setdefault("longName", r.get("longname") or r.get("shortname"))
                    break
        except Exception:
            pass
    return info


@st.cache_data(ttl=3600)
def _info_cached(ticker):
    info = _fetch_info(ticker)
    if not info.get("sector"):
        raise ValueError("incomplete info, do not cache")  # exceptions are never cached
    return info


def load_info(ticker):
    try:
        return _info_cached(ticker)
    except Exception:
        return _fetch_info(ticker)  # incomplete result is shown but not remembered


@st.cache_data(ttl=3600)
def _cashflow(ticker):
    return yf.Ticker(ticker).cashflow


def load_data(ticker):
    return _cashflow(ticker), load_info(ticker)


@st.cache_data(ttl=3600)
def get_ttm_eps(ticker_symbol):
    try:
        stock = yf.Ticker(ticker_symbol)
        quarterly = stock.quarterly_income_stmt

        if quarterly is None or quarterly.empty:
            return None

        eps_row = None
        for row in ["Diluted EPS", "Basic EPS"]:
            if row in quarterly.index:
                eps_row = row
                break

        if eps_row is None:
            return None

        eps_values = quarterly.loc[eps_row].dropna()

        if len(eps_values) < 4:
            return None

        return float(eps_values.iloc[:4].sum())

    except Exception:
        return None


@st.cache_data(ttl=3600)
def get_risk_free_rate():
    """10-year US Treasury yield (^TNX) as the risk-free rate."""
    try:
        price = yf.Ticker("^TNX").history(period="5d")["Close"].iloc[-1]
        return price / 100
    except Exception:
        return 0.04  # fallback if the data call fails


def get_fcf_history(cf):
    """Free cash flow = operating cash flow - capital expenditures."""
    if "Free Cash Flow" in cf.index:
        return cf.loc["Free Cash Flow"].dropna().sort_index()
    ocf = cf.loc["Operating Cash Flow"]
    capex = cf.loc["Capital Expenditure"]  # reported as a negative number
    return (ocf + capex).dropna().sort_index()


@st.cache_data(ttl=3600)
def load_price_history(ticker):
    """One year of daily price and volume data."""
    return yf.Ticker(ticker).history(period="1y")


# ---------------------------------------------------------------
# 2. THE DCF MODEL
# ---------------------------------------------------------------
def dcf_value(fcf0, growth, wacc, terminal_g, years, net_debt, shares):
    """Returns fair value per share. Growth fades gradually toward terminal growth."""
    flows = []
    fcf = fcf0
    for t in range(1, years + 1):
        g_t = growth + (terminal_g - growth) * (t - 1) / max(years - 1, 1)
        fcf = fcf * (1 + g_t)
        flows.append(fcf)
    pv_flows = sum(f / (1 + wacc) ** t for t, f in enumerate(flows, start=1))
    terminal_value = flows[-1] * (1 + terminal_g) / (wacc - terminal_g)
    pv_terminal = terminal_value / (1 + wacc) ** years
    enterprise_value = pv_flows + pv_terminal
    equity_value = enterprise_value - net_debt
    return equity_value / shares


# ---------------------------------------------------------------
# 3. SIDEBAR INPUTS
# ---------------------------------------------------------------
st.sidebar.header("Inputs")


st.sidebar.button("← Change company", on_click=go_home, use_container_width=True)
ticker = st.session_state.ticker
st.sidebar.markdown(f"**Analyzing: {ticker}**")
try:
    cf, info = load_data(ticker)
    fcf_hist = get_fcf_history(cf)
except Exception as e:
    st.error(f"Could not load data for {ticker}. Check the ticker and try again. ({e})")
    st.stop()

price = info.get("currentPrice") or info.get("regularMarketPrice") or info.get("previousClose")
if not price:
    try:
        price = float(yf.Ticker(ticker).history(period="5d")["Close"].dropna().iloc[-1])
    except Exception:
        price = None
shares = info.get("sharesOutstanding")
if not shares:
    try:
        shares = yf.Ticker(ticker).fast_info["shares"]
    except Exception:
        shares = None
net_debt = (info.get("totalDebt") or 0) - (info.get("totalCash") or 0)
beta = info.get("beta") or 1.0
rf = get_risk_free_rate()
erp = st.sidebar.slider(
    "Equity risk premium", 0.03, 0.08, 0.05, 0.005, format="%.3f",
    help="The extra return investors expect for owning stocks instead of safe Treasuries. Historically around 4-6%.",
)
suggested_wacc = rf + beta * erp  # CAPM

if not price or not shares or fcf_hist.empty:
    st.error("This ticker is missing price, share count, or cash flow data.")
    st.stop()

use_avg = st.sidebar.checkbox(
    "Use 3-year average FCF", value=True,
    help="Averages the last three years of free cash flow, so one unusual year does not distort the valuation.",
)
fcf0 = float(fcf_hist.tail(3).mean()) if use_avg else float(fcf_hist.iloc[-1])
if fcf0 <= 0:
    st.warning("Latest free cash flow is negative, so a simple DCF will not be meaningful for this company.")

default_g = 0.06
if len(fcf_hist) >= 3 and fcf_hist.iloc[0] > 0 and fcf_hist.iloc[-1] > 0:
    cagr = (fcf_hist.iloc[-1] / fcf_hist.iloc[0]) ** (1 / (len(fcf_hist) - 1)) - 1
    default_g = float(np.clip(cagr, 0.02, 0.12))
default_g = round(default_g / 0.005) * 0.005

growth = st.sidebar.slider(
    "FCF growth rate (year 1)", -0.05, 0.30, float(default_g), 0.005, format="%.3f",
    help="Starting growth rate. It fades gradually toward the terminal growth rate. The default is based on the company's own past cash flow growth, kept between 2% and 12%.",
)
wacc = st.sidebar.slider(
    "Discount rate (WACC)", 0.05, 0.15, float(np.clip(round(suggested_wacc, 3), 0.05, 0.15)), 0.005, format="%.3f"
)
terminal_g = st.sidebar.slider("Terminal growth rate", 0.00, 0.04, 0.025, 0.0025, format="%.4f")
years = st.sidebar.slider("Projection years", 3, 10, 5)

if wacc <= terminal_g:
    st.error("WACC must be higher than terminal growth.")
    st.stop()

# ---------------------------------------------------------------
# 4. HEADLINE RESULTS
# ---------------------------------------------------------------
fair_value = dcf_value(fcf0, growth, wacc, terminal_g, years, net_debt, shares)
st.toast(f"Loaded {ticker}: fair value ${fair_value:,.2f}", icon="📈")
upside = fair_value / price - 1
# ---------------- Model verdict ----------------
# Volatility: how much the price has swung over the last year
_h = load_price_history(ticker)
vol, max_dd = None, None
if len(_h) > 60:
    _r = _h["Close"].pct_change().dropna()
    _v = float(_r.std() * np.sqrt(252))  # annualized
    if np.isfinite(_v):
        vol = _v
        max_dd = float((_h["Close"] / _h["Close"].cummax() - 1).min())

if vol is None:
    vol_label, vol_color = "Unknown", "#9AA4B2"
elif vol < 0.20:
    vol_label, vol_color = "Low", "#00C48C"
elif vol < 0.35:
    vol_label, vol_color = "Moderate", "#4facfe"
elif vol < 0.50:
    vol_label, vol_color = "High", "#F5A623"
else:
    vol_label, vol_color = "Very high", "#FF4B4B"

# Bear and bull values (same assumptions as the scenario table)
bear_val = bull_val = None
if fcf0 > 0:
    bear_val = dcf_value(fcf0, growth - 0.04, wacc + 0.01, max(terminal_g - 0.005, 0), years, net_debt, shares)
    bull_val = dcf_value(fcf0, growth + 0.04, max(wacc - 0.01, terminal_g + 0.01), terminal_g + 0.005, years, net_debt, shares)

# Verdict
if fcf0 <= 0:
    label, color, icon = "Model Not Reliable", "#F5A623", "⚠️"
    verdict_text = "This company has negative free cash flow, so a cash flow based DCF cannot produce a meaningful valuation."
elif upside > 0.15:
    label, color, icon = "Model Value Above Price", "#00C48C", "📈"
    verdict_text = (
        f"Based on your assumptions, the model estimates a fair value of ${fair_value:,.2f}, "
        f"about {upside:.0%} above the current price of ${price:,.2f}. "
        f"If the assumptions hold, the stock may be trading below its intrinsic value."
    )
elif upside < -0.15:
    label, color, icon = "Model Value Below Price", "#FF4B4B", "📉"
    verdict_text = (
        f"Based on your assumptions, the model estimates a fair value of ${fair_value:,.2f}, "
        f"about {abs(upside):.0%} below the current price of ${price:,.2f}. "
        f"The market may be pricing in more growth than these assumptions allow."
    )
else:
    label, color, icon = "Model Value Near Price", "#4facfe", "⚖️"
    verdict_text = (
        f"Based on your assumptions, the model estimates a fair value of ${fair_value:,.2f}, "
        f"within about 15% of the current price of ${price:,.2f}. "
        f"The market price is roughly in line with the model."
    )

# Extra sections inside the banner
extra_html = ""

# 1) Potential upside / downside (all verdicts)
if bear_val is not None:
    bear_up = bear_val / price - 1
    bull_up = bull_val / price - 1
    extra_html += (
        '<div style="margin-top:12px; color:#FAFAFA;">'
        '<b>Potential upside / downside:</b> across the bear to bull scenarios, the model\'s fair value ranges from '
        f'${bear_val:,.2f} to ${bull_val:,.2f} per share, which is '
        f'<b style="color:#FF4B4B;">{bear_up:+.0%}</b> to <b style="color:#00C48C;">{bull_up:+.0%}</b> '
        'versus the current price.</div>'
    )

# 2) Margin of safety (fairly valued)
if label == "Model Value Near Price":
    mos = (fair_value - price) / fair_value
    if mos > 0:
        mos_text = f"The current price sits <b>{mos:.1%}</b> below fair value, a small cushion."
    else:
        mos_text = f"The current price sits <b>{abs(mos):.1%}</b> above fair value, so there is <b>no cushion</b> right now."
    extra_html += (
        '<div style="margin-top:12px; padding:10px 14px; background:#0E1117; border-radius:8px; color:#FAFAFA;">'
        '<b>🛡️ Margin of safety:</b> the gap between what a stock is worth and what you pay, which protects you if your estimates are wrong. '
        f'{mos_text} Many value investors wait for a 20% to 30% cushion, which in this case would mean a price of about '
        f'<b>${fair_value * 0.8:,.2f}</b> or lower (20%) or <b>${fair_value * 0.7:,.2f}</b> or lower (30%).</div>'
    )

# 3) Volatility (all verdicts, emphasized)
if vol is not None:
    if fcf0 > 0 and abs(upside) < vol:
        gap_text = (
            f"The valuation gap ({upside:+.0%}) is <b>smaller</b> than this stock's normal yearly swings, "
            "so day-to-day price movement can easily outweigh it."
        )
    elif fcf0 > 0:
        gap_text = (
            f"The valuation gap ({upside:+.0%}) is larger than normal yearly swings, "
            "but the price can still move sharply against you before any gap closes."
        )
    else:
        gap_text = ""
    dd_text = f" Its worst drop from a peak in the past year was <b>{max_dd:.0%}</b>." if max_dd is not None else ""
    extra_html += (
        f'<div style="margin-top:12px; padding:10px 14px; border:1px solid {vol_color}; border-radius:8px; color:#FAFAFA;">'
        f'<b style="color:{vol_color};">⚡ Volatility: {vol_label} ({vol:.0%} per year).</b> '
        f'In a typical year this stock\'s price can swing roughly ±{vol:.0%}.{dd_text} {gap_text}</div>'
    )

st.toast(f"{ticker}: {label}", icon=icon)

# The banner is built here but shown inside the Overview tab (see below)
verdict_html = (
    f'<div style="border-left:6px solid {color}; background:#121826; border-top:1px solid #1F2A3D; '
    f'border-right:1px solid #1F2A3D; border-bottom:1px solid #1F2A3D; padding:16px 20px; border-radius:12px; margin:12px 0;">'
    f'<div style="font-size:1.3rem; font-weight:700; color:{color};">{icon} What the model shows: {label}</div>'
    f'<div style="margin-top:6px; color:#FAFAFA;">{verdict_text}</div>'
    f'{extra_html}'
    '<div style="margin-top:12px; font-size:0.8rem; color:#9AA4B2;">'
    'Educational model output based on the assumptions in the sidebar. Volatility is based on the past year and does not predict the future. '
    'Not investment advice and no guarantee of future results.</div>'
    '</div>'
)

_prev = info.get("regularMarketPreviousClose") or info.get("previousClose")
_day_chg = (price / _prev - 1) if _prev else None
hero_card(info.get("longName", ticker), ticker, price, _day_chg, info.get("fullExchangeName") or info.get("exchange"))
# ---------------- Sector badge + "About" popup ----------------
SECTOR_STYLE = {
    "Technology": ("#4facfe", "💻", "Companies that make software, chips, hardware, and internet services. Often high growth, but sensitive to interest rates and shifts in technology."),
    "Healthcare": ("#00C48C", "🏥", "Drug makers, biotech, medical devices, and health services. Demand is steady, but results depend on trials, approvals, and regulation."),
    "Financial Services": ("#F5A623", "🏦", "Banks, insurers, asset managers, and payment firms. Earnings are tied to interest rates and the health of the economy."),
    "Consumer Cyclical": ("#E056FD", "🛍️", "Businesses people spend on when times are good, like cars, retail, travel, and restaurants. Rises and falls with the economy."),
    "Consumer Defensive": ("#7BED9F", "🛒", "Everyday essentials like food, drinks, and household goods. Demand holds up in recessions, so growth is usually slower but steadier."),
    "Communication Services": ("#FF6B81", "📡", "Media, entertainment, social platforms, and telecom. Mixes steady subscription income with ad-driven swings."),
    "Industrials": ("#A4B0BE", "🏭", "Manufacturing, aerospace, defense, transport, and construction. Closely tied to business investment and the economic cycle."),
    "Energy": ("#FF7F50", "🛢️", "Oil, gas, and energy services. Profits move with commodity prices, which can swing sharply."),
    "Utilities": ("#70A1FF", "💡", "Electric, gas, and water providers. Regulated and stable, often paying dividends, with limited growth."),
    "Real Estate": ("#FFD32A", "🏢", "Property owners and REITs. Income comes from rent, and values are sensitive to interest rates."),
    "Basic Materials": ("#B8860B", "⛏️", "Miners, chemical makers, and raw-material producers. Moves with commodity prices and global demand."),
}

sector = info.get("sector")
industry = info.get("industry")
summary = info.get("longBusinessSummary")
s_color, s_icon, s_blurb = SECTOR_STYLE.get(sector, ("#9AA4B2", "📊", "Sector information is not available for this company."))

b1, b2 = st.columns([4, 1])
b1.markdown(
    f'<span style="background:{s_color}22; color:{s_color}; border:1px solid {s_color}; '
    f'padding:4px 12px; border-radius:20px; font-weight:600; font-size:0.9rem;">'
    f'{s_icon} {sector or "Sector unknown"}</span>'
    f'<span style="color:#9AA4B2; margin-left:10px; font-size:0.9rem;">{industry or ""}</span>',
    unsafe_allow_html=True,
)


def about_content():
    st.markdown(
        f'<div style="border-left:5px solid {s_color}; padding:6px 12px; margin-bottom:10px;">'
        f'<b style="color:{s_color};">{s_icon} {sector or "Sector unknown"}</b><br>'
        f'<span style="font-size:0.9rem;">{s_blurb}</span></div>',
        unsafe_allow_html=True,
    )
    if summary:
        cut = summary[:650]
        if len(summary) > 650:
            cut = cut[: cut.rfind(".") + 1] or cut + "..."
        st.write(cut)
    else:
        st.write("No business description is available for this company.")

    mcap = info.get("marketCap")
    emp = info.get("fullTimeEmployees")
    site = info.get("website")
    facts = []
    if mcap:
        facts.append(f"**Market cap:** ${mcap / 1e9:,.1f}B")
    if emp:
        facts.append(f"**Employees:** {emp:,}")
    if info.get("country"):
        facts.append(f"**Country:** {info['country']}")
    if site:
        facts.append(f"**Website:** {site}")
    if facts:
        st.markdown("  \n".join(facts))


if hasattr(st, "popover"):
    with b2.popover("ℹ️ About"):
        about_content()
else:
    with st.expander("ℹ️ About this company"):
        about_content()

if sector in ("Financial Services", "Real Estate"):
    st.warning(
        f"**Heads up:** a free-cash-flow DCF works poorly for {sector.lower()} companies. "
        "Banks, insurers, and REITs have cash flows that don't mean the same thing, so treat this number as a "
        "teaching example, not a reliable valuation."
    )

# ---------------------------------------------------------------
# Helper functions (defined once, up here so every tab can use them)
# ---------------------------------------------------------------
import html as _html


@st.cache_data(ttl=300)
def load_chart_data(ticker, period, interval):
    return yf.Ticker(ticker).history(period=period, interval=interval)


@st.cache_data(ttl=900)
def load_news(ticker, limit=3):
    """Latest headlines for a ticker (refreshes every 15 minutes)."""
    try:
        raw = yf.Ticker(ticker).news or []
    except Exception:
        return []

    items = []
    for n in raw:
        c = n.get("content", n)  # newer yfinance nests data under "content"
        title = c.get("title")
        link = (
            (c.get("canonicalUrl") or {}).get("url")
            or (c.get("clickThroughUrl") or {}).get("url")
            or n.get("link")
        )
        provider = c.get("provider")
        publisher = provider.get("displayName") if isinstance(provider, dict) else n.get("publisher")

        when = None
        if c.get("pubDate"):
            when = pd.to_datetime(c["pubDate"], utc=True)
        elif n.get("providerPublishTime"):
            when = pd.to_datetime(n["providerPublishTime"], unit="s", utc=True)

        if title and link:
            items.append({"title": title, "link": link, "publisher": publisher or "News", "when": when})
        if len(items) >= limit:
            break
    return items


def time_ago(ts):
    if ts is None:
        return ""
    secs = (pd.Timestamp.now(tz="UTC") - ts).total_seconds()
    if secs < 3600:
        return f"{max(int(secs // 60), 1)} min ago"
    if secs < 86400:
        return f"{int(secs // 3600)} hr ago"
    return f"{int(secs // 86400)} days ago"


def money(x):
    return f"\\${x:,.2f}"  # escaped so Streamlit doesn't treat $ as math


def dcf_breakdown(fcf0, growth, wacc, terminal_g, years):
    """Splits enterprise value into 'next few years of cash' vs. 'everything after'."""
    flows, fcf = [], fcf0
    for t in range(1, years + 1):
        g_t = growth + (terminal_g - growth) * (t - 1) / max(years - 1, 1)
        fcf *= 1 + g_t
        flows.append(fcf)
    pv_flows = sum(f / (1 + wacc) ** t for t, f in enumerate(flows, start=1))
    tv = flows[-1] * (1 + terminal_g) / (wacc - terminal_g)
    pv_tv = tv / (1 + wacc) ** years
    return pv_flows, pv_tv


def implied_growth(target_price):
    """Reverse DCF: what year-1 growth would justify today's price? (bisection)"""
    lo, hi = -0.30, 0.60
    if not (dcf_value(fcf0, lo, wacc, terminal_g, years, net_debt, shares)
            <= target_price
            <= dcf_value(fcf0, hi, wacc, terminal_g, years, net_debt, shares)):
        return None
    for _ in range(60):
        mid = (lo + hi) / 2
        if dcf_value(fcf0, mid, wacc, terminal_g, years, net_debt, shares) < target_price:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def clean_num(value):
    """Convert Yahoo Finance data into a valid number."""
    try:
        value = float(value)
        return value if np.isfinite(value) else None
    except (TypeError, ValueError):
        return None


# Summary strip that stays visible above every tab
kpi_strip(price, fair_value, upside, fcf0, label, color)
if bear_val is not None:
    valuation_range(bear_val, fair_value, bull_val, price)

SECTION = st.session_state.dcf_tab  # which part of the DCF is open

# ===============================================================
# OVERVIEW TAB
# ===============================================================
if SECTION == "Overview":
    st.markdown(verdict_html, unsafe_allow_html=True)
    st.caption(
        f"Risk-free rate (10Y Treasury): {rf:.2%} | Beta: {beta:.2f} | "
    f"CAPM-suggested discount rate: {suggested_wacc:.2%} | Net debt: ${net_debt / 1e9:,.1f}B"
    )
    # ---------------------------------------------------------------
    # PRICE CHART with selectable time range
    # ---------------------------------------------------------------
    RANGES = {
        "1D": ("1d", "5m"),
        "1W": ("5d", "30m"),
        "1M": ("1mo", "1d"),
        "3M": ("3mo", "1d"),
        "6M": ("6mo", "1d"),
        "YTD": ("ytd", "1d"),
        "1Y (TTM)": ("1y", "1d"),
        "5Y": ("5y", "1wk"),
        "Max": ("max", "1mo"),
    }

    st.subheader(
        "Price chart",
        help="Choose a time range to see how the stock has moved. Green means the price is up over the selected period, red means it is down. 1D shows the most recent trading day. TTM means 'trailing twelve months', the last year.",
    )

    ctl1, ctl2, ctl3 = st.columns([4, 2, 2])
    choice = ctl1.radio("Time range", list(RANGES.keys()), index=6, horizontal=True, label_visibility="collapsed")
    chart_type = ctl2.radio("Chart type", ["Line", "Candlestick"], horizontal=True, label_visibility="collapsed")
    show_fv = ctl3.checkbox("Show DCF fair value", value=False)

    period, interval = RANGES[choice]
    px_data = load_chart_data(ticker, period, interval)

    if px_data.empty:
        st.info("No price data available for this range.")
    else:
        start_px = float(px_data["Close"].iloc[0])
        end_px = float(px_data["Close"].iloc[-1])
        change = end_px / start_px - 1
        line_color = "#00C48C" if change >= 0 else "#FF4B4B"

        s1, s2, s3 = st.columns(3)
        s1.metric(f"Change ({choice})", f"{change:+.2%}")
        s2.metric("Period high", f"${px_data['High'].max():,.2f}")
        s3.metric("Period low", f"${px_data['Low'].min():,.2f}")

        fig_price = go.Figure()
        if chart_type == "Line":
            fig_price.add_trace(
                go.Scatter(
                    x=px_data.index, y=px_data["Close"], mode="lines", name="Price",
                    line=dict(color=line_color, width=2),
                    fill="tozeroy", fillcolor="rgba(0,196,140,0.06)" if change >= 0 else "rgba(255,75,75,0.06)",
                    hovertemplate="$%{y:,.2f}<extra></extra>",
                )
            )
        else:
            fig_price.add_trace(
                go.Candlestick(
                    x=px_data.index,
                    open=px_data["Open"], high=px_data["High"], low=px_data["Low"], close=px_data["Close"],
                    increasing_line_color="#00C48C", decreasing_line_color="#FF4B4B", name="Price",
                )
            )
        if show_fv:
            fig_price.add_hline(y=fair_value, line_dash="dash", line_color="#4facfe", annotation_text="DCF fair value")

        if choice != "1D":
            fig_price.update_xaxes(rangebreaks=[dict(bounds=["sat", "mon"])])  # hide weekend gaps

        hover_fmt = "%b %d, %I:%M %p" if choice in ("1D", "1W") else "%b %d, %Y"
        fig_price.update_xaxes(
            showspikes=True, spikemode="across", spikethickness=1, spikedash="dot",
            spikecolor="#9AA4B2", spikesnap="cursor", hoverformat=hover_fmt, fixedrange=True,
        )
        fig_price.update_yaxes(
            showspikes=True, spikemode="across", spikethickness=1, spikedash="dot",
            spikecolor="#9AA4B2", spikesnap="cursor", fixedrange=True, tickprefix="$",
        )
        fig_price.update_layout(
            height=420, template="plotly_dark",
            hovermode="x unified", dragmode=False,
            xaxis_rangeslider_visible=False, margin=dict(l=10, r=10, t=10, b=10),
            hoverlabel=dict(bgcolor="#1A1F2B", font_size=13),
        )
        st.plotly_chart(
            fig_price, use_container_width=True, key="price_chart",
            config={"displayModeBar": False, "scrollZoom": False, "doubleClick": False},
        )

    # ---------------------------------------------------------------
    # LATEST NEWS
    # ---------------------------------------------------------------
    st.subheader(
        f"Latest news on {ticker}",
        help="Recent headlines about this company from news outlets, so you can see what may be moving the stock. Headlines are not analyzed or endorsed by this tool, and they are not investment advice.",
    )

    news_items = load_news(ticker)
    if not news_items:
        st.info("No recent news found for this ticker.")
    else:
        for item in news_items:
            st.markdown(
                f"""
            <a href="{_html.escape(item['link'])}" target="_blank" style="text-decoration:none;">
              <div style="border-left:5px solid #4facfe; background:#121826; border:1px solid #1F2A3D;
                          border-left:5px solid #4facfe; padding:12px 16px;
                          border-radius:10px; margin-bottom:10px;">
                <div style="color:#FAFAFA; font-weight:600; font-size:1rem;">{_html.escape(item['title'])}</div>
                <div style="color:#9AA4B2; font-size:0.8rem; margin-top:4px;">
                  {_html.escape(item['publisher'])} · {time_ago(item['when'])} ↗
                </div>
              </div>
            </a>
            """,
                unsafe_allow_html=True,
            )
    # ---------------------------------------------------------------
    # 5. SCENARIOS: bear / base / bull
    # ---------------------------------------------------------------
    st.subheader("Scenario analysis")
    scenarios = {
        "Bear": dict(growth=growth - 0.04, wacc=wacc + 0.01, terminal_g=max(terminal_g - 0.005, 0)),
        "Base": dict(growth=growth, wacc=wacc, terminal_g=terminal_g),
        "Bull": dict(growth=growth + 0.04, wacc=max(wacc - 0.01, terminal_g + 0.01), terminal_g=terminal_g + 0.005),
    }
    rows = []
    for name, p in scenarios.items():
        v = dcf_value(fcf0, p["growth"], p["wacc"], p["terminal_g"], years, net_debt, shares)
        rows.append(
            {
                "Scenario": name,
                "Growth": f"{p['growth']:.1%}",
                "WACC": f"{p['wacc']:.1%}",
                "Terminal g": f"{p['terminal_g']:.2%}",
                "Fair value": round(v, 2),
                "vs. price": f"{v / price - 1:+.1%}",
            }
        )
    scen_df = pd.DataFrame(rows)

    left, right = st.columns([1, 1])
    left.dataframe(scen_df, hide_index=True, use_container_width=True)

    fig_scen = go.Figure(go.Bar(x=scen_df["Scenario"], y=scen_df["Fair value"], marker_color=["#c0392b", "#7f8c8d", "#27ae60"]))
    fig_scen.add_hline(y=price, line_dash="dash", annotation_text="Current price")
    fig_scen.update_layout(title="Fair value by scenario", yaxis_title="$ per share", height=320)
    right.plotly_chart(fig_scen, use_container_width=True, key="scenario_chart")

    # ---------------------------------------------------------------
    # 6 + 8. SENSITIVITY HEATMAP and HISTORICAL FCF, side by side
    # ---------------------------------------------------------------
    hm_col, fcf_col = st.columns([3, 2])

    hm_col.__enter__()
    st.subheader("Sensitivity: fair value across WACC and terminal growth")
    wacc_range = np.round(np.arange(wacc - 0.02, wacc + 0.0201, 0.005), 4)
    tg_range = np.round(np.arange(max(terminal_g - 0.01, 0), terminal_g + 0.0101, 0.005), 4)
    grid = pd.DataFrame(index=[f"{w:.1%}" for w in wacc_range], columns=[f"{g:.1%}" for g in tg_range], dtype=float)
    for w in wacc_range:
        for g in tg_range:
            if w > g + 0.005:
                grid.loc[f"{w:.1%}", f"{g:.1%}"] = dcf_value(fcf0, growth, w, g, years, net_debt, shares)

    fig_heat = px.imshow(
        grid.values,
        x=grid.columns,
        y=grid.index,
        text_auto=".0f",
        color_continuous_scale="RdYlGn",
        aspect="auto",
        labels=dict(x="Terminal growth", y="WACC", color="$/share"),
    )
    fig_heat.update_layout(height=420)
    st.plotly_chart(fig_heat, use_container_width=True, key="heatmap_chart")
    hm_col.__exit__(None, None, None)

    fcf_col.__enter__()
    st.subheader("Historical free cash flow")
    fig_fcf = px.bar(x=fcf_hist.index.year, y=fcf_hist.values / 1e9, labels={"x": "Year", "y": "FCF ($B)"})
    fig_fcf.update_layout(height=420)
    st.plotly_chart(fig_fcf, use_container_width=True, key="fcf_history_chart")
    fcf_col.__exit__(None, None, None)

    with st.expander("How this model works"):
        st.markdown(
            """
        1. Take the latest free cash flow (operating cash flow minus capex).
        2. Project it forward using the growth rate you choose.
        3. Estimate a terminal value with the Gordon Growth formula: FCF x (1+g) / (WACC - g).
        4. Discount everything back to today at the WACC.
        5. Subtract net debt and divide by shares outstanding.
        The Monte Carlo run repeats this thousands of times with randomized assumptions to show a range of outcomes.
        """
        )

# ===============================================================
# RISK TAB
# ===============================================================
if SECTION == "Risk":
    # ---------------------------------------------------------------
    # 7. RISK MODEL: Monte Carlo simulation
    # ---------------------------------------------------------------
    st.subheader(
        "Risk model: Monte Carlo simulation",
        help="""
**What is this?**
Nobody can know exactly how fast a company will grow or what return investors will demand in the future. So instead of calculating one answer, this tool calculates thousands of answers, each using slightly different, randomly chosen assumptions.

**How do I read the chart?**
Each bar shows how many of the runs ended up at that stock value. Tall bars mean that value is more likely. The red dashed line is today's stock price.

**What should I look for?**
- If most of the bars sit to the **right** of the red line, the model thinks the stock is worth more than its price.
- If most sit to the **left**, it suggests the stock may be overpriced.
- A **narrow** chart means the valuation is stable. A **wide** chart means the answer is very sensitive to the assumptions, so treat it with caution.

This is a stress test of the assumptions, not a prediction of the future.
""",
    )
    n_sims = st.slider(
        "Number of simulations",
        500, 10000, 2000, 500,
        help="How many times the model is re-run with slightly different assumptions. More runs give a smoother, more reliable picture, but the overall conclusion should stay about the same. 2,000 to 5,000 is plenty.",
    )

    if fcf0 <= 0:
        st.info("The simulation is skipped because this company has negative free cash flow, so the DCF cannot value it.")
    else:
        rng = np.random.default_rng(42)
        g_draws = rng.normal(growth, 0.03, n_sims)
        w_draws = rng.normal(wacc, 0.01, n_sims)
        t_draws = np.clip(rng.normal(terminal_g, 0.005, n_sims), 0, 0.04)

        w_draws = np.maximum(w_draws, t_draws + 0.01)  # keep WACC above terminal growth
        results = np.array([
            dcf_value(fcf0, g, w, tg, years, net_debt, shares)
            for g, w, tg in zip(g_draws, w_draws, t_draws)
        ])

        p5, p50, p95 = np.percentile(results, [5, 50, 95])
        prob_undervalued = (results > price).mean()

        m1, m2, m3, m4 = st.columns(4)
        m1.metric("5th percentile", f"${p5:,.2f}",
                  help="A pessimistic outcome. Only 5 out of every 100 runs gave a value lower than this.")
        m2.metric("Median", f"${p50:,.2f}",
                  help="The middle result. Half of the runs gave a higher value and half gave a lower one.")
        m3.metric("95th percentile", f"${p95:,.2f}",
                  help="An optimistic outcome. Only 5 out of every 100 runs gave a value higher than this.")
        m4.metric("Probability fair value > price", f"{prob_undervalued:.0%}",
                  help="The share of runs where the model's value came out higher than today's stock price. Near 50% means it's roughly a coin flip. Much higher suggests the stock may be undervalued, and much lower suggests it may be overvalued.")

        fig_mc = px.histogram(x=results, nbins=60, labels={"x": "Fair value per share ($)"})
        fig_mc.add_vline(x=price, line_dash="dash", line_color="red", annotation_text="Current price")
        fig_mc.add_vline(x=p50, line_color="white", annotation_text="Median")
        fig_mc.update_layout(height=380, showlegend=False)
        st.plotly_chart(fig_mc, use_container_width=True, key="monte_carlo_chart")

# ===============================================================
# SENTIMENT TAB
# ===============================================================
if SECTION == "Sentiment":
    # ---------------------------------------------------------------
    # 7b. MARKET SENTIMENT: what investors think
    # ---------------------------------------------------------------
    st.subheader(
        "Market sentiment: what investors think",
        help="""
**What is this?**
"Hype" is how excited or worried the market is about a stock right now. This section measures it using real data: recent price momentum, Wall Street analyst ratings, analyst price targets, and how many investors are betting against the stock (short interest).

**How is the score made?**
Each signal is scored from negative (pessimistic) to positive (optimistic) and averaged into a 0 to 100 score. 50 is neutral.

**Why compare it to the valuation?**
Hype tells you what people *feel*. The DCF tells you what the cash flows *support*. When they disagree, it's worth a closer look. Strong hype with a high price can mean expectations are running ahead of fundamentals. Weak sentiment with a low price can mean the stock is out of favor.

**Important:** popular stocks can keep rising or fall hard. Sentiment is not a prediction.
""",
    )

    hist = load_price_history(ticker)
    signals = []  # list of (name, score from -1 to +1, description)

    # Signal 1: 3-month price momentum
    r1 = r3 = r6 = None
    if len(hist) > 130:
        close = hist["Close"]
        r1 = close.iloc[-1] / close.iloc[-21] - 1
        r3 = close.iloc[-1] / close.iloc[-63] - 1
        r6 = close.iloc[-1] / close.iloc[-126] - 1
        signals.append(("Price momentum", float(np.clip(r3 / 0.30, -1, 1)), f"{r3:+.1%} over 3 months"))

    # Signal 2: analyst rating (1 = strong buy, 5 = sell)
    rec_mean = info.get("recommendationMean")
    n_analysts = info.get("numberOfAnalystOpinions")
    if rec_mean:
        signals.append(("Analyst rating", float(np.clip((3 - rec_mean) / 2, -1, 1)), f"{rec_mean:.1f} out of 5 (1 = strong buy)"))

    # Signal 3: analyst average price target vs. current price
    target = info.get("targetMeanPrice")
    if target and price:
        t_up = target / price - 1
        signals.append(("Analyst price target", float(np.clip(t_up / 0.30, -1, 1)), f"{t_up:+.1%} vs. current price"))

    # Signal 4: short interest (investors betting against the stock)
    short_pct = info.get("shortPercentOfFloat")
    if short_pct is not None:
        signals.append(("Short interest", float(-np.clip(short_pct / 0.10, 0, 1)), f"{short_pct:.1%} of shares sold short"))

    # Attention (not scored, since a volume spike can be good or bad news)
    vol_ratio = None
    if len(hist) > 63:
        vol_ratio = hist["Volume"].tail(5).mean() / hist["Volume"].tail(63).mean()

    # Drop any signal whose data came back blank (NaN)
    signals = [s for s in signals if np.isfinite(s[1])]

    if not signals:
        st.info("Not enough sentiment data is available for this ticker.")
    else:
        hype_score = (np.mean([s[1] for s in signals]) + 1) * 50  # 0 to 100

        if hype_score >= 65:
            h_label, h_color, h_icon = "High optimism", "#00C48C", "🔥"
        elif hype_score >= 35:
            h_label, h_color, h_icon = "Mixed sentiment", "#4facfe", "😐"
        else:
            h_label, h_color, h_icon = "Pessimistic", "#FF4B4B", "🧊"

        # Metrics row
        k1, k2, k3, k4 = st.columns(4)
        k1.metric("Hype score", f"{hype_score:.0f} / 100",
                  help="Average of the signals below. 50 is neutral, above 65 is high optimism, below 35 is pessimistic.")
        k2.metric("Sentiment", f"{h_icon} {h_label}")
        k3.metric("Analyst opinions", f"{n_analysts}" if n_analysts else "N/A",
                  help="How many Wall Street analysts cover this stock. More analysts means the consensus is more meaningful.")
        k4.metric("Trading attention", f"{vol_ratio:.1f}x" if vol_ratio and np.isfinite(vol_ratio) else "N/A",
                  help="Trading volume over the last 5 days compared to the 3-month average. Well above 1x means unusual attention, which often follows big news.")

        # Signal breakdown
        st.dataframe(
            pd.DataFrame(
                [
                    {
                        "Signal": n,
                        "Reading": d,
                        "Leaning": "Optimistic" if s > 0.15 else ("Pessimistic" if s < -0.15 else "Neutral"),
                    }
                    for n, s, d in signals
                ]
            ),
            hide_index=True,
            use_container_width=True,
        )

    # ---------- P/E AND EPS CALCULATIONS ----------

    # Retrieve Yahoo Finance values
    pe_t = clean_num(info.get("trailingPE"))
    eps_t = clean_num(info.get("trailingEps"))

    # Retrieve forward estimates from Yahoo Finance
    eps_f = clean_num(info.get("forwardEps"))
    pe_f = clean_num(info.get("forwardPE"))

    # Fallback: analyst consensus for next year, if Yahoo's main field is empty
    if eps_f is None:
        try:
            est = yf.Ticker(ticker).earnings_estimate
            eps_f = clean_num(est.loc["+1y", "avg"])
        except Exception:
            eps_f = None
    # BACKUP 1: Calculate trailing EPS from quarterly statements
    if eps_t is None:
        eps_t = get_ttm_eps(ticker)

    # BACKUP 2: Calculate trailing P/E using current stock price
    if pe_t is None and eps_t is not None and eps_t > 0:
        pe_t = price / eps_t

    # BACKUP 3: Calculate forward P/E if forward EPS exists
    if pe_f is None and eps_f is not None and eps_f > 0:
        pe_f = price / eps_f

    # Display earnings metrics
    st.markdown("### Earnings and valuation multiples")

    e1, e2, e3, e4 = st.columns(4)

    # Trailing P/E
    if pe_t is not None and pe_t > 0:
        pe_t_display = f"{pe_t:.2f}x"
    else:
        pe_t_display = "N/M" if eps_t is not None and eps_t <= 0 else "N/A"

    # Forward P/E
    if pe_f is not None and pe_f > 0:
        pe_f_display = f"{pe_f:.2f}x"
    else:
        pe_f_display = "N/M" if eps_f is not None and eps_f <= 0 else "N/A"

    # Trailing EPS
    eps_t_display = (
        f"${eps_t:,.2f}" if eps_t is not None else "N/A"
    )

    # Forward EPS
    eps_f_display = (
        f"${eps_f:,.2f}" if eps_f is not None else "N/A"
    )

    e1.metric("P/E ratio (trailing)", pe_t_display)
    e2.metric("P/E ratio (forward)", pe_f_display)
    e3.metric("EPS (trailing)", eps_t_display)
    e4.metric("EPS (forward estimate)", eps_f_display)

    # Explain the results
    if eps_t is not None and eps_t > 0:
        st.success(
            f"Investors are paying ${pe_t:.2f} for every $1 "
        f"of trailing annual earnings."
            if pe_t is not None
            else f"Trailing EPS is ${eps_t:.2f}."
        )

    elif eps_t is not None and eps_t <= 0:
        st.warning(
            "The company currently has zero or negative earnings. "
        "A positive P/E ratio is not meaningful."
        )

    if eps_t is not None and eps_f is not None and eps_t > 0:
        earnings_growth = eps_f / eps_t - 1

        st.write(
            f"Expected EPS growth: {earnings_growth:+.2%}"
        )

    st.caption(
        "Trailing EPS uses the last 12 months of earnings. "
    "Forward EPS uses analyst estimates when available. "
    "P/E is calculated using current share price and EPS."
    )

    if signals:
        if fcf0 <= 0:
            v_text = "The DCF is not reliable for this company (negative free cash flow), so sentiment can't be compared to valuation."
            v_color = "#F5A623"
        elif hype_score >= 65 and upside < -0.15:
            v_text = ("**Hype is ahead of the numbers.** Investors are optimistic, but the price is above the model's fair value. "
                  "The market may be expecting more growth than these assumptions allow.")
            v_color = "#FF4B4B"
        elif hype_score >= 65 and upside > 0.15:
            v_text = ("**Sentiment and valuation agree.** Investors are optimistic and the model also sees room above the current price.")
            v_color = "#00C48C"
        elif hype_score < 35 and upside > 0.15:
            v_text = ("**Out of favor, but the model sees value.** Sentiment is weak while the price looks low versus fair value. "
                  "This can mean an overlooked stock, or that the market sees risks the model doesn't capture.")
            v_color = "#4facfe"
        elif hype_score < 35 and upside < -0.15:
            v_text = ("**Both signals are negative.** Investors are pessimistic and the model also sees the price above fair value.")
            v_color = "#FF4B4B"
        else:
            v_text = ("**No strong disagreement.** Sentiment and valuation are not sending a clear conflicting or confirming message.")
            v_color = "#4facfe"

        st.markdown(
            f"""
        <div style="border-left: 6px solid {v_color}; background: #121826; border-top:1px solid #1F2A3D;
                    border-right:1px solid #1F2A3D; border-bottom:1px solid #1F2A3D;
                    padding: 16px 20px; border-radius: 12px; margin: 12px 0;">
            <div style="font-size: 1.1rem; font-weight: 700; color: {v_color};">Hype vs. valuation</div>
            <div style="margin-top: 6px; color: #FAFAFA;">{v_text}</div>
            <div style="margin-top: 8px; font-size: 0.8rem; color: #9AA4B2;">
                Educational output from public data. Sentiment can change quickly and is not a prediction
                or investment advice.
            </div>
        </div>
        """,
            unsafe_allow_html=True,
        )

        # Price chart with the DCF fair value for context
        if len(hist) > 0:
            fig_px = go.Figure()
            fig_px.add_trace(go.Scatter(x=hist.index, y=hist["Close"], name="Price", line=dict(color="#4facfe")))
            fig_px.add_trace(go.Scatter(x=hist.index, y=hist["Close"].rolling(50).mean(), name="50-day average",
                                        line=dict(color="#F5A623", width=1, dash="dot")))
            fig_px.add_hline(y=fair_value, line_dash="dash", line_color="#00C48C", annotation_text="DCF fair value")
            fig_px.update_layout(title="1-year price vs. DCF fair value", yaxis_title="$ per share", height=360, template="plotly_dark")
            st.plotly_chart(fig_px, use_container_width=True, key="sentiment_price_chart")

# ===============================================================
# LEARN TAB
# ===============================================================
if SECTION == "Learn":
    # ---------------------------------------------------------------
    # LEARN: why is this stock valued this way?
    # ---------------------------------------------------------------
    st.header(
        "Learn: why is this stock valued this way?",
        help="This section explains the reasoning behind the number, not just the number. Change the sidebar assumptions and watch the explanations update.",
    )

    if fcf0 <= 0:
        st.info(
            "This company has negative free cash flow, so a DCF can't value it well. "
        "That is a lesson in itself: a DCF only works for businesses whose cash flows can be "
        "reasonably forecast. Young or unprofitable companies are usually valued on other things, "
        "like revenue growth or future potential."
        )
    else:
        pv_flows, pv_tv = dcf_breakdown(fcf0, growth, wacc, terminal_g, years)
        ev = pv_flows + pv_tv
        tv_share = pv_tv / ev
        imp_g = implied_growth(price)
        cost_of_equity = rf + beta * erp

        tab1, tab2, tab3, tab4 = st.tabs(
            ["📖 The big picture", "🧩 Where the value comes from", "🔍 What the market is assuming", "📚 Glossary"]
        )

        # ---- Tab 1: the story ----
        with tab1:
            st.markdown(
                f"""
**The core idea:** a company is worth the cash it will hand to its owners over its lifetime,
adjusted for the fact that money received later is worth less than money received today.

For **{info.get('longName', ticker)}**, this model does the following:

1. **Starts with real cash.** The company generates about **{money(fcf0 / 1e9)}B** of free cash flow per year
   (cash left over after running the business and paying for equipment and buildings).
2. **Guesses how it grows.** You assumed **{growth:.1%}** growth in year 1, fading toward **{terminal_g:.2%}**
   by year {years}. A fast grower slows down eventually, because no company can outgrow the economy forever.
3. **Shrinks future cash back to today's money.** Using a discount rate of **{wacc:.1%}**, a dollar received in
   year {years} is only worth about **{money(1 / (1 + wacc) ** years)}** today.
4. **Adds a "forever" value.** After year {years}, the company keeps earning, so the model adds a terminal value for all those later years.
5. **Subtracts debt and divides by shares.** The owners only get what is left after debt is paid, split across **{shares / 1e9:,.2f}B** shares.

**Result: {money(fair_value)} per share, compared with a market price of {money(price)}.**
"""
            )
            if upside > 0.15:
                st.markdown(
                    f"The model's value is **{upside:.0%} above** the price. That means the market is assuming "
                "*less* growth, or a *higher* discount rate, than you chose. Either the market is "
                "being too cautious, or **your assumptions are too optimistic.** A good analyst asks both questions."
                )
            elif upside < -0.15:
                st.markdown(
                    f"The model's value is **{abs(upside):.0%} below** the price. That means the market is assuming "
                "*more* growth, or a *lower* discount rate, than you chose. Either the market is being "
                "too hopeful, or **your assumptions are too pessimistic** (or the company has strengths a cash flow model doesn't capture, like a strong brand)."
                )
            else:
                st.markdown(
                    "The model's value is close to the market price, so your assumptions are roughly **in line with what the market is assuming.**"
                )
            st.caption(
                "A DCF is only as good as its inputs. It shows what *must be true* for a price to make sense. It doesn't tell you what will happen."
            )

        # ---- Tab 2: where value comes from ----
        with tab2:
            st.markdown(
                "Here is how much of the company's value comes from **cash in the next "
            f"{years} years** versus **everything after that** (the terminal value)."
            )
            fig_src = go.Figure(
                go.Bar(
                    x=[f"Cash flows, years 1-{years}", "Terminal value (after that)"],
                    y=[pv_flows / 1e9, pv_tv / 1e9],
                    marker_color=["#4facfe", "#00C48C"],
                    text=[f"{money(pv_flows / 1e9)}B", f"{money(pv_tv / 1e9)}B"],
                    textposition="auto",
                )
            )
            fig_src.update_layout(
                height=320, template="plotly_dark", yaxis_title="Present value ($B)",
                margin=dict(l=10, r=10, t=10, b=10),
            )
            st.plotly_chart(fig_src, use_container_width=True, key="value_source_chart")
            st.markdown(
                f"**{tv_share:.0%} of this company's value comes from the terminal value.** "
            "That is typical for a DCF, and it is the model's biggest weakness: most of the answer "
            "depends on a guess about the distant future. This is why the sensitivity heatmap on the Overview tab "
            "matters so much."
            )
            if tv_share > 0.75:
                st.warning("More than 75% of this value rests on the terminal value, so this estimate is very sensitive to long-term guesses.")

            st.markdown("**From company value to price per share:**")
            bridge = pd.DataFrame(
                [
                    {"Step": "Enterprise value (PV of all future cash)", "Amount": f"{money(ev / 1e9)}B"},
                    {"Step": "Minus: net debt (debt minus cash)", "Amount": f"-{money(net_debt / 1e9)}B"},
                    {"Step": "Equity value (what belongs to shareholders)", "Amount": f"{money((ev - net_debt) / 1e9)}B"},
                    {"Step": f"Divided by shares ({shares / 1e9:,.2f}B)", "Amount": f"{money(fair_value)} per share"},
                ]
            )
            st.dataframe(bridge, hide_index=True, use_container_width=True)

        # ---- Tab 3: reverse DCF ----
        with tab3:
            st.markdown(
                "Instead of asking *'what is the stock worth?'*, flip the question: "
            "**'what would have to be true for today's price to be fair?'** This is called a **reverse DCF**, "
            "and many professionals consider it more useful than the forward version."
            )
            if imp_g is None:
                st.info("With your other assumptions, no reasonable growth rate matches today's price. Try changing the discount rate.")
            else:
                rc1, rc2, rc3 = st.columns(3)
                rc1.metric("Growth you assumed (yr 1)", f"{growth:.1%}")
                rc2.metric("Growth the price implies", f"{imp_g:.1%}")
                rc3.metric("Gap", f"{(imp_g - growth) * 100:+.1f} pts")
                hist_g = None
                if len(fcf_hist) >= 3 and fcf_hist.iloc[0] > 0 and fcf_hist.iloc[-1] > 0:
                    hist_g = (fcf_hist.iloc[-1] / fcf_hist.iloc[0]) ** (1 / (len(fcf_hist) - 1)) - 1
                st.markdown(
                    f"With your discount rate ({wacc:.1%}) and terminal growth ({terminal_g:.2%}), today's price of "
                f"{money(price)} makes sense **only if free cash flow grows about {imp_g:.1%} a year** at the start."
                )
                if hist_g is not None:
                    st.markdown(
                        f"For context, this company's free cash flow has actually grown about **{hist_g:.1%} per year** "
                    "over the years of data available. Ask yourself: is the required growth realistic compared with the past?"
                    )
            st.markdown("**Try it yourself:** move the discount rate slider up and watch the implied growth needed to justify the same price rise. Higher required returns demand more growth.")

        # ---- Tab 4: glossary ----
        with tab4:
            with st.expander("What is WACC (discount rate)?", expanded=True):
                st.markdown(
                    f"""
**WACC** stands for *Weighted Average Cost of Capital*. It is the **return investors demand** for
putting money into this company instead of somewhere else. A company is financed by shareholders and lenders,
and each wants to be paid for the risk they take. WACC blends those required returns.

**Why do we discount future cash with it?** Because of two ideas:
- *Time value of money:* {money(100)} today can be invested and grow, so {money(100)} next year is worth less.
- *Risk:* the riskier the company, the higher the return investors demand, so the more future cash is shrunk.

**How this app estimates it (CAPM):**

`required return = risk-free rate + beta × equity risk premium`

| Piece | Meaning | {ticker} today |
|---|---|---|
| Risk-free rate | What a "safe" 10-year US Treasury pays | {rf:.2%} |
| Beta | How much the stock moves vs. the market (1.0 = same as market) | {beta:.2f} |
| Equity risk premium | Extra return investors expect for owning stocks instead of Treasuries (assumed) |{erp:.2%}|
| **Result** | | **{cost_of_equity:.2%}** |

**Honest caveat:** a full WACC also blends in the company's cost of *debt*, weighted by how much debt it has.
This app uses the CAPM figure only (technically the *cost of equity*) to keep things simple. Real analysts build the full blend.

**Why it matters so much:** a small change in WACC moves the valuation a lot, because it affects every year of cash flow and the terminal value. Check the sensitivity heatmap on the Overview tab.
"""
                )
            with st.expander("What is free cash flow (FCF)?"):
                st.markdown(
                    "Cash a company generates from operations **minus** what it must spend on equipment and facilities (capital expenditures) to keep the business running. "
                "It is the cash that could be paid to owners without hurting the business. Unlike accounting profit, it is hard to dress up with accounting choices."
                )
            with st.expander("What is terminal growth?"):
                st.markdown(
                    "The steady growth rate assumed from the end of the forecast **forever**. It has to be small, usually near long-run inflation or economic growth (about 2-3%). "
                "If it were higher than the economy's growth, the company would eventually become bigger than the entire economy, which is impossible."
                )
            with st.expander("What is terminal value?"):
                st.markdown(
                    "A company doesn't stop existing after year 5 or 10. Terminal value is a shortcut for the value of **all the cash flows after the forecast ends**, "
                "calculated with the Gordon Growth formula: `FCF × (1 + g) / (WACC − g)`. Notice that the gap between WACC and g is in the denominator, so when they get close, the value explodes. That's why the model requires WACC > terminal growth."
                )
            with st.expander("What is net debt?"):
                st.markdown(
                    "Total debt minus cash. The cash flows we valued belong to *everyone* who funded the company, including lenders. "
                "Lenders get paid first, so we subtract net debt to find what is left for shareholders."
                )
            with st.expander("What is a margin of safety?"):
                st.markdown(
                    "Because every DCF rests on guesses, careful investors want a price well below their estimate of value, as a cushion against being wrong. "
                "It's a way of building humility into the process."
                )
            with st.expander("What does the Monte Carlo simulation teach?"):
                st.markdown(
                    "Instead of trusting one set of guesses, it runs thousands of slightly different versions. A **wide** spread of results means the valuation "
                "is very sensitive to the assumptions. That is a sign to be cautious about any single number."
                )

        st.markdown(
            '<div style="margin-top:10px; font-size:0.8rem; color:#9AA4B2;">'
        "Educational content only. This model explains how valuation works and does not recommend buying or selling any security."
        "</div>",
            unsafe_allow_html=True,
        )
        st.subheader("🧠 Test yourself")

        q1 = st.radio(
            "If you raise the discount rate (WACC), the fair value usually...",
            ["Goes up", "Goes down", "Stays the same"], index=None, key="quiz1",
        )
        if q1:
            if q1 == "Goes down":
                st.success("Correct! A higher required return shrinks the value of all future cash flows.")
            else:
                st.error("Not quite. Try moving the WACC slider and watch the fair value.")
if SECTION == "Games":
    render_games_tab()
