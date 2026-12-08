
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
