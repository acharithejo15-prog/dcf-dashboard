# RiskWise DCF

An interactive web app that teaches how a company is valued, and why the answer is never a single number.

Type in a company, and the app pulls live financials, builds a discounted cash flow (DCF) valuation, stress-tests it with a Monte Carlo simulation, compares it with market sentiment, and explains each step in plain English.

> **Educational tool. Not investment advice.**

<!-- Add a screenshot or GIF here, e.g. ![Overview](docs/overview.png) -->
<!-- Add your live demo link here, if deployed (Streamlit Community Cloud is free) -->

---

## Why I built this

Most DCF calculators give you one fair value and stop there. That hides the most important lesson in valuation: the output depends heavily on a handful of guesses (growth, discount rate, terminal growth).

I wanted a tool that makes those guesses visible, shows how sensitive the answer is to them, and teaches the reasoning behind each number. The target user is a finance student or someone new to valuation, so the app is designed around explanation rather than a verdict.

---

## Features

| Tab | What it does |
|---|---|
| **Overview** | Live price chart (1D to Max, line or candlestick), latest news, bear/base/bull scenarios, a WACC vs. terminal-growth sensitivity heatmap, and historical free cash flow. |
| **Learn** | Explains the valuation in words that update with your assumptions: the big picture, where the value comes from (explicit years vs. terminal value), a reverse DCF, a glossary, and a quiz. |
| **Risk** | Monte Carlo simulation that reruns the DCF thousands of times with randomized assumptions, showing the spread of outcomes and the probability that fair value exceeds the price. |
| **Sentiment** | A 0 to 100 "hype score" built from momentum, analyst ratings, price targets and short interest, compared side by side with the DCF result. Also shows P/E and EPS. |
| **Games** | Interactive learning games that reinforce the concepts. |

Always visible above the tabs: current price, DCF fair value, upside/downside, free cash flow, and a bear-to-bull range bar with the current price marked on it.

---

## How the valuation works

1. **Free cash flow (FCF).** Operating cash flow minus capital expenditures. By default the model uses the 3-year average, so one unusual year does not distort the result.
2. **Projection.** FCF is grown for 3 to 10 years. Year-1 growth fades linearly toward the terminal growth rate, because no company outgrows the economy forever. The default year-1 growth is the company's own historical FCF growth rate, clamped between 2% and 12%.
3. **Terminal value.** Gordon Growth formula: `FCF x (1 + g) / (WACC - g)`.
4. **Discounting.** Every cash flow, and the terminal value, is discounted to today.
5. **Equity bridge.** Enterprise value minus net debt (debt minus cash), divided by shares outstanding, gives fair value per share.

**Discount rate.** The default comes from CAPM: `risk-free rate + beta x equity risk premium`. The risk-free rate is the live 10-year Treasury yield, beta comes from Yahoo Finance, and the equity risk premium is a user slider (default 5%). All of these can be overridden.

### Scenarios

| Scenario | Growth | WACC | Terminal growth |
|---|---|---|---|
| Bear | -4 pts | +1 pt | -0.5 pt |
| Base | as chosen | as chosen | as chosen |
| Bull | +4 pts | -1 pt | +0.5 pt |

### Monte Carlo

Each run draws growth from a normal distribution centered on the chosen value (std 3 pts), WACC (std 1 pt) and terminal growth (std 0.5 pt, clipped to 0% to 4%). WACC is forced to stay at least 1 pt above terminal growth so the formula stays valid. The random seed is fixed so results are reproducible. The app reports the 5th percentile, median, 95th percentile, and the share of runs where fair value exceeds the current price.

### Reverse DCF

Instead of asking "what is it worth?", this asks "what year-1 growth would justify today's price?" It is solved with bisection and compared with the company's actual historical growth.

### Sentiment score

Four signals are each scaled to the range -1 to +1 and averaged into a 0 to 100 score (50 is neutral):

- 3-month price momentum
- Analyst consensus rating
- Analyst target price vs. current price
- Short interest (as a share of float)

Trading volume vs. its 3-month average is shown as an "attention" indicator but is not scored, since a volume spike can be good or bad news.

---

## Design decisions

**Explain the number instead of just showing it.** Every assumption has a tooltip, and the Learn tab rewrites its explanations from the live inputs. If a user changes WACC, the text and the numbers change together.

**Show uncertainty, not false precision.** A single fair value looks authoritative but is not. The app shows scenarios, a sensitivity grid, and a simulation so users see a range. It also warns when more than 75% of the value comes from the terminal value, which is the model's biggest weakness.

**Careful language.** The verdict says "Model Value Above Price", not "Buy" or "Undervalued". The app describes what the model shows under the user's own assumptions, and repeats that it is not advice. For a tool aimed at learners, I think this framing is both more honest and more educational.

**Put volatility next to the valuation gap.** A 10% valuation gap means little for a stock that normally swings 40% a year. The verdict compares the gap with the stock's realized volatility and worst drawdown so beginners see that risk is not captured by the DCF alone.

**Handle the cases where a DCF breaks.** Negative free cash flow disables the model with an explanation instead of printing a meaningless number. Banks, insurers and REITs get a warning, because FCF does not mean the same thing for them.

**Fail gracefully on messy data.** Yahoo Finance data is often incomplete. The app falls back to alternative fields (for example computing trailing EPS from quarterly statements, or computing P/E from price and EPS), retries when company info comes back blank, and does not cache incomplete results.

**Keep the UI clean.** Navigation is a single sticky top bar, a summary strip stays visible on every tab, and charts and tables share one dark card style. The styling lives in one CSS block so it is easy to change.

---

## Limitations

I would rather state these than have them found:

- **The discount rate is cost of equity only.** A full WACC also blends in the cost of debt, weighted by capital structure. This version uses CAPM alone to keep the model understandable. The Learn tab says so.
- **Simple growth path.** Growth fades linearly from one starting rate. Real analysts forecast revenue, margins and reinvestment separately.
- **Terminal value dominates.** This is true of almost every DCF, and the app flags it, but it remains the biggest source of error.
- **Free-cash-flow DCF does not suit every company.** Financials, real estate, and young or unprofitable companies need different methods.
- **Data comes from `yfinance`,** an unofficial wrapper around Yahoo Finance. It can be incomplete, delayed, or temporarily blocked.
- **Monte Carlo inputs are assumed distributions,** not estimated from data, so it is a stress test of assumptions rather than a forecast.

---

## Tech stack

- **Python**, **Streamlit** (UI)
- **pandas**, **NumPy** (data and simulation)
- **Plotly** (interactive charts)
- **yfinance** (market data, financial statements, news)
- Custom CSS injected into Streamlit for the theme and navigation

---

## Run it locally

```bash
git clone <your-repo-url>
cd <your-repo-folder>
pip install -r requirements.txt
streamlit run app.py
```

Project layout:

```
app.py                  # the app: data loading, DCF model, all tabs
games.py                # Games tab
requirements.txt
.streamlit/config.toml  # dark theme settings
```

---

## What I would build next

- Full WACC with cost of debt and capital structure weights
- Revenue and margin based forecasting instead of a single growth rate
- An educator mode with preset case studies and an exportable worksheet
- Unit tests for the valuation functions (for example, checking against a hand-calculated example)
- Splitting `app.py` into modules (data, model, UI) as it grows

---

## Disclaimer

This project is for education only. It does not provide investment, financial, legal or tax advice, and nothing in it is a recommendation to buy or sell any security. Model outputs depend entirely on the assumptions chosen and on third-party data that may be wrong.

---

*Built by [Your Name]. [LinkedIn / email]*
