
import streamlit as st
import pandas as pd
import json
from datetime import date

st.set_page_config(
    page_title="TRADER DESK",
    page_icon="📈",
    layout="wide",
    initial_sidebar_state="collapsed"
)

st.markdown("""
<style>
.block-container {padding-top:1.2rem; padding-bottom:3rem;}
[data-testid="stMetric"] {
    background:#17212f; padding:14px; border-radius:12px;
}
.stButton>button {
    width:100%; border-radius:10px; min-height:45px;
}
h1,h2,h3 {letter-spacing:-0.4px;}
</style>
""", unsafe_allow_html=True)

SKILLS = {
    "Copycat": "Research institutional 13F holdings. Remember: filings are delayed and incomplete.",
    "News": "Review market headlines and company SEC 8-K filings.",
    "Budget": "Calculate position size and portfolio allocation.",
    "Pelosi": "Review publicly disclosed congressional trades. Disclosures may be delayed.",
    "Analyst": "Review company fundamentals, earnings and financial performance.",
    "Screener": "Build a stock-screening checklist using your chosen criteria.",
    "Risk": "Check a proposed trade against your risk limits.",
    "Broker": "Prepare a hypothetical order ticket. No orders are placed.",
    "Tax": "Organize cost basis, gains, losses and tax-lot questions.",
    "Alerts": "Plan price levels and market reminders. No live alerts are connected yet.",
    "Rebalance": "Compare current portfolio weights with target allocations."
}


def show_prepared_request(tool_name, ticker, details):
    request = (
        f"Use trader-{tool_name} for research. "
        f"Ticker: {ticker or 'Not specified'}. "
        f"Question: {details}"
    )
    st.success("Your research brief is ready to copy into ChatGPT.")
    st.code(request, language="text")
    st.caption(
        "This app prepares the request; it does not run the original Python "
        "skill or fetch external data automatically."
    )


def parse_weight_text(raw):
    weights = {}
    for item in raw.split(","):
        item = item.strip()
        if not item:
            continue
        if "=" not in item:
            raise ValueError("Use the format TICKER=weight, for example AAPL=25.")
        ticker, value = item.split("=", 1)
        ticker = ticker.strip().upper()
        if not ticker or ticker in weights:
            raise ValueError("Tickers must be non-empty and unique.")
        weights[ticker] = float(value.strip())
        if weights[ticker] < 0:
            raise ValueError("Weights cannot be negative.")
    if not weights:
        raise ValueError("Enter at least one ticker and weight.")
    return weights


if "page" not in st.session_state:
    st.session_state.page = "Overview"

st.title("📈 TRADER DESK")
st.caption("Your personal market research workspace · Paper trading only")

pages = ["Overview"] + list(SKILLS.keys()) + ["Portfolio", "Position Calculator"]

st.markdown("### Navigate")
cols = st.columns(3)
for i, page in enumerate(pages):
    with cols[i % 3]:
        if st.button(page, key="nav_" + page):
            st.session_state.page = page
            st.rerun()

st.divider()
page = st.session_state.page

if page == "Overview":
    st.subheader("Your trading workspace")
    a, b, c = st.columns(3)
    a.metric("Starting test budget", "$100")
    b.metric("Mode", "Paper trading")
    c.metric("Live broker", "Not connected")

    st.info("Start with research. Never copy a filing or public trade blindly.")
    st.subheader("11 research tools")
    for name, description in SKILLS.items():
        with st.expander("🔹 " + name):
            st.write(description)

    st.subheader("Suggested workflow")
    st.write("1. Research → 2. Analyse → 3. Set budget → 4. Check risk")
    st.write("5. Prepare hypothetical ticket → 6. Review and record")

elif page == "Budget":
    st.subheader("Position sizing calculator")
    st.write(
        "Estimate one hypothetical position from your account size, risk limit, "
        "entry price and stop-loss distance. This is a calculator only; it does "
        "not fetch live prices or place orders."
    )

    with st.form("budget_position_form"):
        ticker = st.text_input("Ticker", value="AAPL").strip().upper()
        account = st.number_input(
            "Total paper-trading account ($)",
            min_value=0.01, value=100.00, step=10.00, format="%.2f"
        )
        risk_pct = st.number_input(
            "Maximum account risk per trade (%)",
            min_value=0.01, max_value=100.00,
            value=1.00, step=0.10, format="%.2f"
        )
        entry = st.number_input(
            "Hypothetical entry price ($)",
            min_value=0.01, value=349.46, step=0.01, format="%.2f"
        )
        stop_pct = st.number_input(
            "Stop-loss distance below entry (%)",
            min_value=0.01, max_value=99.00,
            value=5.00, step=0.10, format="%.2f"
        )
        fractional = st.checkbox("Allow fractional shares", value=True)
        calculate = st.form_submit_button("Calculate position size")

    if calculate:
        risk_budget = account * risk_pct / 100.0
        stop_price = entry * (1.0 - stop_pct / 100.0)
        risk_per_share = entry - stop_price

        if not ticker:
            st.error("Enter a ticker symbol.")
        elif risk_budget <= 0 or risk_per_share <= 0:
            st.error("Check the account, risk percentage and stop-loss distance.")
        else:
            shares_from_risk = risk_budget / risk_per_share
            shares_from_cash = account / entry
            raw_shares = min(shares_from_risk, shares_from_cash)

            if fractional:
                shares = int(raw_shares * 1_000_000) / 1_000_000
            else:
                shares = int(raw_shares)

            position_value = shares * entry
            planned_loss = shares * risk_per_share
            cash_remaining = account - position_value
            risk_used_pct = planned_loss / account * 100.0

            st.divider()
            st.subheader(f"Calculated paper position: {ticker}")
            c1, c2 = st.columns(2)
            c1.metric("Maximum dollar risk", "$" + f"{risk_budget:,.2f}")
            c2.metric("Estimated position value", "$" + f"{position_value:,.2f}")

            c3, c4 = st.columns(2)
            c3.metric("Estimated shares", f"{shares:,.6f}" if fractional else f"{shares:,}")
            c4.metric("Hypothetical stop price", "$" + f"{stop_price:,.2f}")

            c5, c6 = st.columns(2)
            c5.metric("Planned loss at stop", "$" + f"{planned_loss:,.2f}")
            c6.metric("Cash remaining", "$" + f"{cash_remaining:,.2f}")

            if shares_from_cash < shares_from_risk:
                st.info(
                    "Available cash limits the position before the full risk budget "
                    "is used. The calculated position stays within the account value."
                )
            elif not fractional and shares == 0:
                st.warning(
                    "The risk-based size is less than one whole share. With fractional "
                    "shares disabled, this calculator returns zero shares."
                )
            else:
                st.success(
                    f"Estimated account risk used: {risk_used_pct:.3f}% "
                    "($" + f"{planned_loss:,.2f}" + ")."
                )

            st.markdown("**Calculation details**")
            st.write(
                "Risk budget: $" + f"{account:,.2f}" + " × " +
                f"{risk_pct:.2f}% = $" + f"{risk_budget:,.2f}"
            )
            st.write(
                "Stop price: $" + f"{entry:,.2f}" + " × (1 − " +
                f"{stop_pct:.2f}%) = $" + f"{stop_price:,.2f}"
            )
            st.write(
                "Risk per share: $" + f"{entry:,.2f}" + " − $" +
                f"{stop_price:,.2f}" + " = $" + f"{risk_per_share:,.4f}"
            )
            st.write(
                "Risk-based shares: $" + f"{risk_budget:,.2f}" +
                " ÷ $" + f"{risk_per_share:,.4f}" +
                " = " + f"{shares_from_risk:,.6f}"
            )
            st.write(
                "Cash-based shares: $" + f"{account:,.2f}" +
                " ÷ $" + f"{entry:,.2f}" +
                " = " + f"{shares_from_cash:,.6f}"
            )
            st.caption(
                "Fractional shares are rounded down to six decimal places so the "
                "planned loss does not exceed the entered risk budget."
            )

    st.warning(
        "Educational paper-trading estimate only. A stop order may execute below "
        "its trigger price; gaps, slippage, fees and taxes can increase losses. "
        "Enter a current quote yourself—this app does not retrieve live market prices."
    )
    st.caption(
        "This single-position calculator is not yet the full trader-budget workflow "
        "from the repository skill: it does not import trader/targets.json, apply "
        "the configured cash buffer or per-stock caps, or write trader/orders.json."
    )

elif page == "Copycat":
    st.subheader("Institutional portfolio research")
    st.write(
        "Find a fund or investment manager, inspect its public 13F snapshot, "
        "compare quarters and prepare target weights."
    )
    with st.form("copycat_professional_form"):
        investor = st.text_input("Investor or institution", value="Berkshire Hathaway")
        cik = st.text_input("SEC CIK (optional)", placeholder="e.g. 0001067983")
        top_n = st.select_slider("Holdings to review", options=[5, 10, 15, 20], value=10)
        compare = st.checkbox("Compare with the previous quarter", value=True)
        include_form4 = st.checkbox("Include insider Form 4 filings where relevant", value=False)
        submitted = st.form_submit_button("Prepare 13F research brief")
    st.info(
        "13F reports are delayed snapshots of reportable long US-listed positions. "
        "They do not show shorts, cash, private holdings or trades made and reversed "
        "within the quarter."
    )
    if submitted:
        details = (
            f"Research {investor}. SEC CIK: {cik or 'identify from SEC EDGAR'}. "
            f"Verify the latest original 13F-HR and any amendments, report the "
            f"quarter-end date, filing date, accession and portfolio value; list "
            f"the top {top_n} holdings with share classes combined and weights; "
            f"{'compare share counts with the prior quarter; ' if compare else ''}"
            f"{'also inspect relevant Form 4s; ' if include_form4 else ''}"
            "cite SEC primary sources, flag uncertain ticker mappings and explain "
            "what 13F cannot reveal."
        )
        show_prepared_request("copycat", cik or investor, details)

elif page == "News":
    st.subheader("Market news & SEC filing monitor")
    st.write("Build a focused news check for your holdings or watchlist.")
    with st.form("news_professional_form"):
        tickers = st.text_input("Tickers (comma-separated)", value="AAPL, AXP, GOOGL, KO, BAC")
        hours = st.select_slider("Look-back window", options=[6, 12, 24, 48, 72], value=24)
        include_8k = st.checkbox("SEC Form 8-K filings", value=True)
        include_10q = st.checkbox("SEC Form 10-Q filings", value=False)
        include_headlines = st.checkbox("Company and market headlines", value=True)
        only_new = st.checkbox("Prioritise newly published items", value=True)
        submitted = st.form_submit_button("Prepare news briefing")
    st.info(
        "Headlines are leads, not verified facts. Filings take priority when "
        "they conflict with a headline. The app does not run a continuous monitor."
    )
    if submitted:
        forms = []
        if include_8k:
            forms.append("8-K")
        if include_10q:
            forms.append("10-Q")
        details = (
            f"Check the last {hours} hours for tickers {tickers}. "
            f"SEC forms: {', '.join(forms) if forms else 'no SEC forms selected'}. "
            f"Include headlines: {include_headlines}. New items first: {only_new}. "
            "Verify each material story against the original article or SEC filing, "
            "include publication and event dates, affected tickers, category and "
            "source links, separate confirmed facts from speculation, and do not "
            "predict price moves."
        )
        show_prepared_request("news", tickers, details)

elif page == "Pelosi":
    st.subheader("Congressional disclosure tracker")
    st.write("Prepare a review of public Periodic Transaction Reports (PTRs).")
    with st.form("pelosi_professional_form"):
        member = st.text_input("Member of Congress", value="Nancy Pelosi")
        year = st.number_input("Filing year", min_value=2012, max_value=2035, value=2026, step=1)
        lookback = st.select_slider("Recent filing window (days)", options=[7, 14, 30, 45, 90], value=45)
        read_pdfs = st.checkbox("Read the original House Clerk PTR PDFs", value=True)
        flag_holdings = st.checkbox("Flag transactions matching my watchlist", value=True)
        submitted = st.form_submit_button("Prepare disclosure review")
    st.warning(
        "Congressional PTRs are delayed disclosures, not real-time trade alerts. "
        "Report transaction amounts as ranges and identify whether the owner is "
        "the member, spouse, joint or dependent."
    )
    if submitted:
        details = (
            f"Check House Clerk disclosures for {member}, filing year {year}, "
            f"covering the last {lookback} days. Read original PTR PDFs: {read_pdfs}. "
            f"Flag matches to my watchlist: {flag_holdings}. Extract filing date, "
            "trade date, owner, ticker, buy/sell, amount range, option details and "
            "disclosure delay. Link every row to the Clerk document; flag reports "
            "filed more than 45 days after the trade. Do not treat a PTR as a live signal."
        )
        show_prepared_request("pelosi", "", details)

elif page == "Analyst":
    st.subheader("Company fundamentals & earnings")
    st.write("Review reported financial performance using SEC filings and earnings exhibits.")
    with st.form("analyst_professional_form"):
        tickers = st.text_input("Company tickers", value="AAPL")
        quarters = st.select_slider("Historical quarters", options=[4, 6, 8, 12], value=8)
        compare_yoy = st.checkbox("Compare with the same quarter one year earlier", value=True)
        include_release = st.checkbox("Include the latest earnings release and guidance", value=True)
        submitted = st.form_submit_button("Prepare company analysis")
    st.info(
        "Use filed numbers first. Mark derived quarters and approximate EPS, "
        "flag any lag between the SEC facts API and the newest filing, and identify one-offs."
    )
    if submitted:
        details = (
            f"Analyse {tickers} using SEC company facts, latest 10-Q/10-K and "
            f"latest earnings 8-K. Show {quarters} quarters, revenue, gross, "
            "operating and net margins, net income, diluted EPS and trailing "
            f"twelve-month metrics. Year-over-year comparisons: {compare_yoy}. "
            f"Read earnings release and guidance: {include_release}. "
            "Cite each filing, note data dates and lags, mark derived Q4 values, "
            "and explain unusual non-operating items without unsupported adjectives."
        )
        show_prepared_request("analyst", tickers, details)

elif page == "Screener":
    st.subheader("Rule-based stock screener")
    st.write("Define measurable criteria. A screen produces a shortlist, not a buy recommendation.")
    with st.form("screener_professional_form"):
        tickers = st.text_input("Candidate tickers (comma-separated)", value="AAPL, AXP, GOOGL, KO, BAC")
        c1, c2 = st.columns(2)
        min_growth = c1.number_input("Minimum revenue growth YoY (%)", min_value=-100.0, max_value=500.0, value=10.0, step=1.0)
        min_margin = c2.number_input("Minimum operating margin (%)", min_value=-100.0, max_value=100.0, value=15.0, step=1.0)
        max_pe = st.number_input("Maximum P/E (requires positive EPS and price)", min_value=0.0, max_value=500.0, value=35.0, step=1.0)
        missing = st.selectbox("Missing metric treatment", ["Fail the candidate", "Skip that rule and disclose it"])
        submitted = st.form_submit_button("Prepare screening rules")
    st.caption(
        "The repository screener reads SEC-derived metrics or a supplied CSV. "
        "P/E also requires a dated price input. Missing data must be disclosed."
    )
    if submitted:
        details = (
            f"Screen {tickers}. Require revenue growth YoY >= {min_growth:.2f}%, "
            f"operating margin >= {min_margin:.2f}%, and P/E <= {max_pe:.2f}. "
            f"Missing metrics: {missing.lower()}. Use dated SEC metrics and dated "
            "prices where required. Show every pass and fail with actual value, "
            "threshold, missing-data reason and source date. Rank only candidates "
            "that pass; do not describe any pass as a buy."
        )
        show_prepared_request("screener", tickers, details)

elif page == "Risk":
    st.subheader("Pre-trade risk gate")
    st.write(
        "Check a single hypothetical stock order against editable account and "
        "order limits. This is a local calculator, not the repository's batch "
        "risk engine and not an approval to trade."
    )
    with st.form("risk_professional_form"):
        ticker = st.text_input("Ticker", value="AAPL").strip().upper()
        side = st.selectbox("Side", ["buy", "sell"])
        c1, c2 = st.columns(2)
        account_value = c1.number_input("Total account value (USD)", min_value=0.01, value=100.00, step=10.0)
        cash_available = c2.number_input("Available cash (USD)", min_value=0.0, value=100.00, step=10.0)
        order_value = st.number_input("Proposed order value (USD)", min_value=0.01, value=20.00, step=1.0)
        current_value = st.number_input("Current value of this stock (USD)", min_value=0.0, value=0.0, step=1.0)
        c3, c4 = st.columns(2)
        max_position_pct = c3.number_input("Maximum position (% of account)", min_value=1.0, max_value=100.0, value=25.0, step=1.0)
        cash_buffer_pct = c4.number_input("Required cash buffer (%)", min_value=0.0, max_value=100.0, value=10.0, step=1.0)
        c5, c6 = st.columns(2)
        min_order = c5.number_input("Minimum order (USD)", min_value=0.0, value=5.0, step=1.0)
        max_order = c6.number_input("Maximum order (USD)", min_value=0.01, value=2000.0, step=10.0)
        blocked = st.text_input("Blocked tickers (comma-separated)", value="")
        orders_today = st.number_input("Orders already placed today", min_value=0, value=0, step=1)
        daily_limit = st.number_input("Daily order limit", min_value=1, value=10, step=1)
        submitted = st.form_submit_button("Run risk checks")
    if submitted:
        blocked_symbols = [x.strip().upper() for x in blocked.split(",") if x.strip()]
        cash_buffer = account_value * cash_buffer_pct / 100.0
        projected_value = current_value + order_value if side == "buy" else current_value - order_value
        cash_after = cash_available - order_value if side == "buy" else cash_available + order_value
        projected_weight = projected_value / account_value * 100.0
        checks = [
            ("Ticker format", bool(ticker), "Enter a ticker."),
            ("Blocked ticker", ticker not in blocked_symbols, "This ticker is on your blocked list."),
            ("Order size", min_order <= order_value <= max_order, "Order is outside the minimum/maximum order limits."),
            ("Position cap", projected_value >= 0 and projected_weight <= max_position_pct, "Projected position is negative or exceeds the position cap."),
            ("Cash buffer", cash_after >= cash_buffer, "Order would leave cash below the required buffer."),
            ("Daily order limit", orders_today < daily_limit, "Daily order limit has been reached.")
        ]
        if side == "sell" and order_value > current_value:
            checks.append(("No short selling", False, "Sell value exceeds the current holding; short selling is disabled."))
        st.divider()
        passed = all(ok for _, ok, _ in checks)
        if passed:
            st.success("LOCAL CHECK: PASS — all displayed checks passed.")
        else:
            st.error("LOCAL CHECK: BLOCK — one or more limits failed.")
        st.dataframe(
            pd.DataFrame([
                {"Check": name, "Result": "PASS" if ok else "BLOCK", "Detail": "Within limit" if ok else reason}
                for name, ok, reason in checks
            ]),
            use_container_width=True,
            hide_index=True
        )
        c1, c2, c3 = st.columns(3)
        c1.metric("Projected stock weight", f"{projected_weight:.2f}%")
        c2.metric("Cash after order", f"{cash_after:.2f} USD")
        c3.metric("Required buffer", f"{cash_buffer:.2f} USD")
        st.caption(
            "This simple single-order pre-check does not validate order-file fingerprints, "
            "duplicates against broker history, asset type, margin, options, crypto or batch interactions. "
            "A PASS here is not a broker-ready risk verdict."
        )

elif page == "Broker":
    st.subheader("Paper order ticket")
    st.write("Prepare a readable hypothetical order ticket. This screen never submits an order.")
    with st.form("broker_professional_form"):
        ticker = st.text_input("Ticker", value="AAPL").strip().upper()
        side = st.selectbox("Side", ["buy", "sell"])
        order_type = st.selectbox("Order type", ["market", "limit"])
        sizing = st.selectbox("Order sizing", ["Notional amount (USD)", "Number of shares"])
        amount = st.number_input("Amount (USD or shares)", min_value=0.01, value=20.00, step=1.0)
        limit_price = st.number_input("Limit price (USD; required for limit orders)", min_value=0.0, value=0.0, step=0.01)
        tif = st.selectbox("Time in force", ["day", "gtc"])
        submitted = st.form_submit_button("Prepare paper ticket")
    if submitted:
        errors = []
        if not ticker:
            errors.append("Ticker is required.")
        if order_type == "limit" and limit_price <= 0:
            errors.append("A limit order requires a positive limit price.")
        if sizing.startswith("Notional") and (order_type != "market" or tif != "day"):
            errors.append("Notional orders are limited here to market + day.")
        if errors:
            for error in errors:
                st.error(error)
        else:
            ticket = {
                "symbol": ticker,
                "side": side,
                "type": order_type,
                "time_in_force": tif,
                "notional" if sizing.startswith("Notional") else "qty": f"{amount:.2f}" if sizing.startswith("Notional") else f"{amount:.6f}"
            }
            if order_type == "limit":
                ticket["limit_price"] = f"{limit_price:.2f}"
            st.success("Hypothetical ticket prepared — not submitted.")
            st.json(ticket)
            st.warning(
                "No brokerage is connected. A real order would require a fresh risk "
                "PASS, a separate explicit approval and broker-side confirmation. "
                "Never paste API keys or broker passwords into this app."
            )

elif page == "Tax":
    st.subheader("Cost basis & sale scenario")
    st.write("Calculate lot-level gain or loss from figures you provide. No tax bill or tax filing is calculated.")
    with st.form("tax_professional_form"):
        ticker = st.text_input("Ticker", value="AAPL").strip().upper()
        c1, c2 = st.columns(2)
        shares_owned = c1.number_input("Shares in this lot", min_value=0.000001, value=1.0, step=0.1, format="%.6f")
        total_basis = c2.number_input("Total cost basis (USD)", min_value=0.0, value=100.0, step=1.0)
        current_price = st.number_input("Current or hypothetical sale price per share (USD)", min_value=0.0, value=110.0, step=0.01)
        shares_to_sell = st.number_input("Shares in sale scenario", min_value=0.0, value=1.0, step=0.1, format="%.6f")
        method = st.selectbox("Lot selection method", ["FIFO", "HIFO", "Specific lot (user identified)"])
        bought_recently = st.checkbox("I bought the same or substantially identical stock within 30 days before/after this sale")
        submitted = st.form_submit_button("Calculate lot scenario")
    if submitted:
        if not ticker or shares_owned <= 0 or total_basis < 0 or shares_to_sell <= 0 or shares_to_sell > shares_owned:
            st.error("Check the ticker, basis and share quantities. Shares to sell cannot exceed this lot.")
        else:
            cost_per_share = total_basis / shares_owned
            allocated_basis = cost_per_share * shares_to_sell
            proceeds = current_price * shares_to_sell
            gain_loss = proceeds - allocated_basis
            st.divider()
            st.subheader(f"{ticker} sale scenario")
            a, b = st.columns(2)
            a.metric("Allocated cost basis", f"{allocated_basis:,.2f} USD")
            b.metric("Estimated proceeds", f"{proceeds:,.2f} USD")
            c, d = st.columns(2)
            c.metric("Estimated gain / loss", f"{gain_loss:,.2f} USD")
            d.metric("Cost per share", f"{cost_per_share:,.4f} USD")
            st.write(f"Lot method selected: **{method}**")
            if bought_recently:
                st.warning("Potential wash-sale issue flagged by your answer. Check all accounts and relevant rules.")
            else:
                st.info("No recent identical-stock purchase was declared. The app cannot verify other accounts or purchases.")
    st.warning(
        "Tax tool limitation: this is basis arithmetic only, not tax advice. "
        "The repository's lot and wash-sale rules are US-focused; they are not "
        "automatically applicable to Moroccan tax treatment. Confirm your situation with a qualified tax professional."
    )

elif page == "Alerts":
    st.subheader("Price alert rule builder")
    st.write("Prepare an alert rule. A saved screen here does not monitor prices or send notifications.")
    with st.form("alerts_professional_form"):
        ticker = st.text_input("Ticker", value="AAPL").strip().upper()
        alert_type = st.selectbox("Alert condition", ["Price reaches or exceeds", "Price falls to or below / stop", "Percent move from previous close", "NYSE opening bell"])
        threshold = st.number_input("Price or percentage threshold", min_value=0.01, value=350.00, step=0.5)
        direction = st.selectbox("Percent move direction", ["up", "down"])
        note = st.text_input("Note (optional)", placeholder="e.g. Review my AAPL position")
        submitted = st.form_submit_button("Prepare alert rule")
    if submitted:
        if not ticker and alert_type != "NYSE opening bell":
            st.error("Enter a ticker for a price-based alert.")
        else:
            if alert_type == "Price reaches or exceeds":
                rule = {"symbol": ticker, "type": "above", "price": threshold, "note": note}
            elif alert_type == "Price falls to or below / stop":
                rule = {"symbol": ticker, "type": "stop", "price": threshold, "note": note}
            elif alert_type == "Percent move from previous close":
                rule = {"symbol": ticker, "type": "pct_move", "pct": threshold, "direction": direction, "note": note}
            else:
                rule = {"type": "opening_bell", "note": note}
            st.success("Alert rule prepared — not yet saved or monitored.")
            st.json(rule)
            st.caption(
                "The repository skill stores rules in trader/alerts.json, checks "
                "them against delayed quotes and rings once. This Streamlit form "
                "does not yet write that file or run scheduled checks."
            )

elif page == "Rebalance":
    st.subheader("Portfolio drift & rebalance planner")
    st.write("Compare current holding weights with your chosen target weights.")
    with st.form("rebalance_professional_form"):
        target_text = st.text_area(
            "Target weights (ticker=percent, comma-separated)",
            value="AAPL=34.87, AXP=21.19, GOOGL=16.72, KO=15.82, BAC=11.40",
            height=90
        )
        current_text = st.text_area(
            "Current portfolio weights (ticker=percent, comma-separated)",
            value="AAPL=40, AXP=20, GOOGL=15, KO=15, BAC=10",
            height=90
        )
        band = st.number_input("Rebalance band (percentage points)", min_value=0.0, max_value=50.0, value=5.0, step=0.5)
        submitted = st.form_submit_button("Calculate portfolio drift")
    if submitted:
        try:
            target = parse_weight_text(target_text)
            current = parse_weight_text(current_text)
            if abs(sum(target.values()) - 100.0) > 0.1:
                raise ValueError("Target weights must total 100%.")
            if abs(sum(current.values()) - 100.0) > 0.1:
                raise ValueError("Current portfolio weights must total 100%.")
            rows = []
            for symbol in sorted(set(target) | set(current)):
                target_weight = target.get(symbol, 0.0)
                current_weight = current.get(symbol, 0.0)
                drift = current_weight - target_weight
                rows.append({
                    "Ticker": symbol,
                    "Target %": target_weight,
                    "Current %": current_weight,
                    "Drift (pp)": drift,
                    "Outside band": abs(drift) > band
                })
            result = pd.DataFrame(rows)
            st.dataframe(result.style.format({
                "Target %": "{:.2f}%",
                "Current %": "{:.2f}%",
                "Drift (pp)": "{:+.2f}"
            }), use_container_width=True, hide_index=True)
            outside = result[result["Outside band"]]
            if outside.empty:
                st.success("No holding is outside the selected rebalance band.")
            else:
                st.warning(f"{len(outside)} holding(s) are outside the selected band.")
                st.write("These are review candidates, not trade instructions.")
                st.dataframe(outside[["Ticker", "Drift (pp)"]], use_container_width=True, hide_index=True)
            st.caption(
                "This is a weight-only comparison. The full repository workflow needs "
                "portfolio holdings, fresh prices, targets, cash buffer and per-stock "
                "caps before it can calculate proposed share or dollar orders."
            )
        except (ValueError, TypeError) as exc:
            st.error(str(exc))

elif page in SKILLS:
    st.subheader("Trader " + page)
    st.write(SKILLS[page])

    ticker = st.text_input("Company ticker (optional)", placeholder="e.g. AAPL")
    question = st.text_area(
        "What would you like to research?",
        placeholder="Describe the company, trade idea or question..."
    )

    if st.button("Prepare research request"):
        if ticker or question:
            st.session_state["last_request"] = {
                "tool": page,
                "ticker": ticker.upper(),
                "question": question
            }
            st.success("Request prepared. Send this to ChatGPT for research:")
            st.code(
                f"Use trader-{page.lower()} for research. "
                f"Ticker: {ticker.upper()}. Question: {question}"
            )
        else:
            st.warning("Enter a ticker or a research question.")

elif page == "Portfolio":
    st.subheader("Paper portfolio")
    st.write("Track your paper positions using figures you enter. No broker or live quote feed is connected.")

    if "holdings" not in st.session_state:
        st.session_state.holdings = pd.DataFrame(
            columns=["Ticker", "Shares", "Average cost (USD)", "Manual mark (USD)"]
        )
    if "paper_cash" not in st.session_state:
        st.session_state.paper_cash = 100.00

    st.session_state.paper_cash = st.number_input(
        "Available paper cash (USD)",
        min_value=0.0,
        value=float(st.session_state.paper_cash),
        step=10.0,
        key="portfolio_cash_input"
    )

    with st.form("add_holding_professional_form"):
        st.markdown("**Add or record a holding**")
        c1, c2 = st.columns(2)
        ticker = c1.text_input("Ticker", placeholder="e.g. AAPL").strip().upper()
        shares = c2.number_input("Shares", min_value=0.000001, value=0.1, step=0.1, format="%.6f")
        c3, c4 = st.columns(2)
        cost = c3.number_input("Average cost per share (USD)", min_value=0.0, value=0.0, step=0.01)
        mark = c4.number_input("Manual mark price (USD)", min_value=0.0, value=0.0, step=0.01)
        add_holding = st.form_submit_button("Add holding")
    if add_holding:
        if not ticker or shares <= 0 or cost <= 0:
            st.error("Enter a ticker, positive share quantity and positive average cost.")
        else:
            new_row = pd.DataFrame([{
                "Ticker": ticker,
                "Shares": shares,
                "Average cost (USD)": cost,
                "Manual mark (USD)": mark
            }])
            st.session_state.holdings = pd.concat(
                [st.session_state.holdings, new_row],
                ignore_index=True
            )
            st.success(f"{ticker} added to your paper portfolio.")

    holdings = st.session_state.holdings.copy()
    if not holdings.empty:
        holdings["Cost basis (USD)"] = holdings["Shares"] * holdings["Average cost (USD)"]
        holdings["Price used (USD)"] = holdings.apply(
            lambda row: row["Manual mark (USD)"] if row["Manual mark (USD)"] > 0 else row["Average cost (USD)"],
            axis=1
        )
        holdings["Estimated value (USD)"] = holdings["Shares"] * holdings["Price used (USD)"]
        holdings["Unrealized P/L (USD)"] = holdings["Estimated value (USD)"] - holdings["Cost basis (USD)"]
        total_basis = float(holdings["Cost basis (USD)"].sum())
        total_value = float(holdings["Estimated value (USD)"].sum())
        total_pnl = total_value - total_basis
    else:
        total_basis = 0.0
        total_value = 0.0
        total_pnl = 0.0

    st.divider()
    m1, m2 = st.columns(2)
    m1.metric("Holdings", str(len(holdings)))
    m2.metric("Available cash", f"{st.session_state.paper_cash:,.2f} USD")
    m3, m4 = st.columns(2)
    m3.metric("Total cost basis", f"{total_basis:,.2f} USD")
    m4.metric("Estimated account value", f"{(total_value + st.session_state.paper_cash):,.2f} USD")
    st.metric("Unrealized P/L (estimate)", f"{total_pnl:+,.2f} USD")

    if not holdings.empty:
        st.markdown("**Positions**")
        st.dataframe(
            holdings[[
                "Ticker", "Shares", "Average cost (USD)",
                "Manual mark (USD)", "Estimated value (USD)", "Unrealized P/L (USD)"
            ]],
            use_container_width=True,
            hide_index=True
        )
    else:
        st.info("No paper positions recorded yet. Add your first holding above.")

    st.caption(
        "If a manual mark is left at zero, the display uses average cost as a neutral "
        "placeholder—not a current market price. Update marks yourself. Values are estimates."
    )

elif page == "Position Calculator":
    st.subheader("Position size calculator")
    st.write("Calculate share quantity from a maximum dollar-risk limit and a stop distance.")
    with st.form("position_calculator_professional_form"):
        c1, c2 = st.columns(2)
        capital = c1.number_input("Account size (USD)", min_value=0.01, value=100.0, step=10.0)
        risk_pct = c2.number_input("Risk per trade (%)", min_value=0.01, max_value=100.0, value=1.0, step=0.1)
        entry = st.number_input("Entry price (USD)", min_value=0.01, value=100.0, step=0.01)
        stop = st.number_input("Stop price (USD)", min_value=0.0, value=95.0, step=0.01)
        fractional = st.checkbox("Allow fractional shares", value=True)
        calculate_position = st.form_submit_button("Calculate position")
    if calculate_position:
        if entry <= stop:
            st.error("For this long-position calculator, the stop must be below the entry price.")
        else:
            risk_budget = capital * risk_pct / 100.0
            risk_per_share = entry - stop
            shares_by_risk = risk_budget / risk_per_share
            shares_by_cash = capital / entry
            raw_shares = min(shares_by_risk, shares_by_cash)
            shares = int(raw_shares * 1_000_000) / 1_000_000 if fractional else int(raw_shares)
            position_value = shares * entry
            planned_loss = shares * risk_per_share
            a, b = st.columns(2)
            a.metric("Maximum dollar risk", f"{risk_budget:,.2f} USD")
            b.metric("Position value", f"{position_value:,.2f} USD")
            c, d = st.columns(2)
            c.metric("Estimated shares", f"{shares:,.6f}" if fractional else f"{shares:,}")
            d.metric("Planned loss at stop", f"{planned_loss:,.2f} USD")
            st.metric("Cash remaining", f"{capital - position_value:,.2f} USD")
            st.caption(
                "Calculation only. Gaps, slippage, fees and stop execution differences "
                "can cause actual losses to exceed the estimate."
            )

st.divider()
st.caption(
    "TRADER DESK · Research and education only · "
    "No brokerage connection · No real orders · Not financial advice"
)
