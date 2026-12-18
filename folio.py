"""
RiskWise Folio: portfolio analysis, shown as a tab inside the RiskWise app.
Used by app.py:  from folio import render_folio_tab
"""

import numpy as np
import pandas as pd
import yfinance as yf
import streamlit as st
import plotly.express as px
import plotly.graph_objects as go

GREEN, BLUE, RED, MUTED, LINE, PANEL = "#00C48C", "#4facfe", "#FF4B4B", "#8B96A8", "#1F2A3D", "#121826"


FOLIO_CSS = """
<style>
.rw-hero { text-align:center; margin:6px 0 10px 0; }
.rw-hero h1 { font-size:2rem; font-weight:800; margin:0;
    background:linear-gradient(90deg,#00C48C,#4facfe); -webkit-background-clip:text; -webkit-text-fill-color:transparent; }
.rw-hero p { color:#8B96A8; margin:4px 0 0 0; }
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



def render_folio_tab():
    st.markdown(FOLIO_CSS, unsafe_allow_html=True)
    st.markdown(
        '<div class="rw-hero"><h1>RiskWise Folio</h1>'
        "<p>Free. No sign-up. Enter your holdings to see performance, risk and diversification.</p></div>",
        unsafe_allow_html=True,
    )

    c_mode, c_per, c_bench = st.columns(3)
    mode = c_mode.radio(
        "My amounts are in", ["Shares", "Dollars", "Percent weights"], key="folio_mode",
        help="Shares: how many shares you own. Dollars: how much money is in each holding. Percent weights: just the split, like 40 / 30 / 30.",
    )
    period_label = c_per.selectbox("History to analyze", list(PERIODS.keys()), index=1, key="folio_period")
    bench_label = c_bench.selectbox("Compare against", list(BENCHMARKS.keys()), key="folio_bench")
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
                "Amount": st.column_config.NumberColumn("Amount", min_value=0.0, help="Shares, dollars or % depending on the setting in the sidebar"),
            },
        )
        submitted = st.form_submit_button("Analyze portfolio", type="primary")
    if submitted:
        st.session_state.folio_holdings = edited
        st.session_state.folio_is_sample = False
        st.rerun()

    if st.session_state.get("folio_is_sample"):
        st.caption("Showing a sample portfolio. Replace it with your own holdings above. The sample amounts are in shares.")

    # Clean the table
    h = st.session_state.folio_holdings.copy()
    h["Ticker"] = h["Ticker"].astype(str).str.upper().str.strip()
    h["Amount"] = pd.to_numeric(h["Amount"], errors="coerce")
    h = h[(h["Ticker"] != "") & (h["Ticker"] != "NAN") & (h["Amount"] > 0)]
    h = h.groupby("Ticker", as_index=False)["Amount"].sum()
    if h.empty:
        st.info("Add at least one holding with a positive amount to begin.")
        return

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
        return

    held = list(h["Ticker"])
    prices = prices_all[held + ([bench] if bench not in held else [])].dropna()
    if len(prices) < 60:
        st.error("Not enough overlapping price history. Try a shorter history window or remove very new tickers.")
        return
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

    # ---------------------------------------------------------------
    # TABS
    # ---------------------------------------------------------------
    tab_over, tab_risk, tab_div, tab_explore = st.tabs(["📊 Overview", "🎲 Risk", "🧩 Diversification", "🔭 Explore"])

    # ===================== OVERVIEW =====================
    with tab_over:
        k = st.columns(6)
        k[0].metric("Portfolio value" if show_dollars else "Holdings", f"${total:,.0f}" if show_dollars else f"{n}")
        k[1].metric("Annualized return", f"{p_ann:+.1%}", f"{p_ann - b_ann:+.1%} vs {bench}",
                    help="Average yearly growth rate over the selected history, assuming you held today's mix the whole time.")
        k[2].metric("Volatility", f"{p_vol:.1%}", help="How much returns swing in a typical year. Higher means a bumpier ride.")
        k[3].metric("Sharpe ratio", f"{sharpe:.2f}",
                    help="Return above the risk-free rate per unit of risk. Above 1 is generally considered good. Compare it with the benchmark.")
        k[4].metric("Worst drawdown", f"{p_dd:.1%}", help="Biggest fall from a peak to a low point in the period.")
        k[5].metric("Beta", f"{beta:.2f}", help="1.0 moves with the benchmark. Above 1 swings more than the market, below 1 swings less.")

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
    with tab_risk:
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
    with tab_div:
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
    with tab_explore:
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
