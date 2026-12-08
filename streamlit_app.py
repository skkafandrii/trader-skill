
import streamlit as st
import pandas as pd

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
    st.subheader("Portfolio tracker")
    st.caption("Example entries are not real holdings. Edit them to match your paper portfolio.")

    if "holdings" not in st.session_state:
        st.session_state.holdings = pd.DataFrame(
            columns=["Ticker", "Shares", "Average cost ($)"]
        )

    with st.form("add_holding"):
        ticker = st.text_input("Ticker").upper()
        shares = st.number_input("Number of shares", min_value=0.0, step=1.0)
        cost = st.number_input("Average cost per share ($)", min_value=0.0)
        submitted = st.form_submit_button("Add holding")
        if submitted and ticker and shares > 0:
            new_row = pd.DataFrame([{
                "Ticker": ticker,
                "Shares": shares,
                "Average cost ($)": cost
            }])
            st.session_state.holdings = pd.concat(
                [st.session_state.holdings, new_row],
                ignore_index=True
            )

    st.dataframe(st.session_state.holdings, use_container_width=True)

elif page == "Position Calculator":
    st.subheader("Position size calculator")
    capital = st.number_input("Account size ($)", min_value=0.0, value=100.0)
    risk_pct = st.number_input(
        "Maximum risk per trade (%)",
        min_value=0.1, max_value=5.0, value=1.0, step=0.1
    )
    entry = st.number_input("Entry price ($)", min_value=0.01, value=10.0)
    stop = st.number_input("Stop-loss price ($)", min_value=0.0, value=9.0)

    risk_amount = capital * risk_pct / 100
    risk_per_share = abs(entry - stop)

    if st.button("Calculate position"):
        if entry == stop:
            st.error("Entry and stop prices must be different.")
        else:
            shares = int(risk_amount / risk_per_share)
            st.metric("Maximum planned loss", f"${risk_amount:.2f}")
            st.metric("Position size", f"{shares} shares")
            st.metric("Approximate position value", f"${shares * entry:.2f}")
            st.caption("Calculation only. Gaps, slippage and fees can increase losses.")

st.divider()
st.caption(
    "TRADER DESK · Research and education only · "
    "No brokerage connection · No real orders · Not financial advice"
)
