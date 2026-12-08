import json
import subprocess
import sys
from pathlib import Path
import streamlit as st

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "trader"
DATA.mkdir(exist_ok=True)

st.set_page_config(page_title="TRADER DESK", page_icon="📈", layout="wide")
st.markdown("""
<style>
.block-container {padding-top:1rem; padding-bottom:3rem; max-width:1100px}
div[data-testid="stMetric"] {background:rgba(120,120,128,.08);padding:12px;border-radius:12px}
.stButton button {width:100%;min-height:2.7rem;border-radius:10px}
</style>
""", unsafe_allow_html=True)
st.title("📈 TRADER DESK")
st.caption("Your mobile research and paper-trading workspace · 11 specialist modules")

with st.sidebar:
    st.header("Workspace settings")
    st.info("Tools run on this app server. Runtime settings and generated files are not committed to GitHub.")
    sec_name = st.text_input("SEC contact name", "Abdesslam")
    sec_email = st.text_input("SEC contact email", "", placeholder="your-contact@email.com")
    budget = st.number_input("Example budget (USD)", min_value=5.0, value=100.0, step=5.0)
    cash_buffer = st.slider("Cash buffer (%)", 0, 50, 10)
    max_position = st.slider("Maximum position (%)", 5, 100, 25)
    min_order = st.number_input("Minimum order (USD)", min_value=1.0, value=5.0, step=1.0)
    st.caption("Paper mode is locked ON. No live broker connection or order placement is enabled.")

def write_config():
    cfg = {
        "budget": float(budget), "cash_buffer_pct": int(cash_buffer),
        "max_position_pct": int(max_position), "max_order_usd": 2000,
        "min_order_usd": float(min_order), "max_orders_per_day": 10,
        "fractional": True, "broker": "none", "paper": True,
        "blocked": [], "allow_options": False, "allow_margin": False,
        "allow_short": False,
        "sec_user_agent": (sec_name.strip() + " " + sec_email.strip()).strip()
    }
    DATA.mkdir(exist_ok=True)
    (DATA / "config.json").write_text(json.dumps(cfg, indent=2), encoding="utf-8")

def run_tool(script, args, needs_sec=False):
    target = ROOT / script
    if not target.is_file():
        st.error("Tool file missing: " + script)
        return
    if needs_sec:
        if not sec_name.strip() or "@" not in sec_email or "." not in sec_email.split("@")[-1]:
            st.error("Enter a valid SEC contact name and email in the sidebar.")
            return
        write_config()
    try:
        result = subprocess.run([sys.executable, str(target), *[str(x) for x in args]],
            cwd=str(ROOT), capture_output=True, text=True, timeout=90)
        output = (result.stdout or "") + (("\n" + result.stderr) if result.stderr else "")
        if result.returncode == 0:
            st.success("Command completed (exit code 0).")
        else:
            st.warning("Exit code " + str(result.returncode) + ". Review the output; some tools use nonzero codes for no matches or no alerts.")
        st.code(output.strip() or "(No text output)", language="text")
    except subprocess.TimeoutExpired:
        st.error("Tool timed out after 90 seconds. Try a narrower request.")
    except Exception as exc:
        st.error("Could not run tool: " + str(exc))

def show_file(relpath, label):
    p = ROOT / relpath
    if p.is_file():
        data = p.read_bytes()
        st.download_button("Download " + label, data=data, file_name=p.name, mime="application/json")
        try: st.json(json.loads(data))
        except Exception: st.text(data.decode("utf-8", errors="replace"))
    else:
        st.info(label + " has not been generated yet.")

def ticker_list(default="AAPL AXP GOOGL KO BAC"):
    return st.text_input("Stock tickers (space-separated)", default).upper().split()

tabs = st.tabs(["🏠 Home","🧭 Copycat","📰 News","💵 Budget","🏛️ Pelosi","📊 Analyst","🔎 Screener","🛡️ Risk","🧾 Broker","🧮 Tax","🔔 Alerts","⚖️ Rebalance"])

with tabs[0]:
    st.subheader("Research-to-review workflow")
    a,b,c = st.columns(3)
    a.metric("Specialist modules","11")
    b.metric("Paper mode","ON")
    c.metric("Example budget", "$" + format(budget,",.2f"))
    st.markdown("**Typical flow:** Copycat → Budget → Risk → Broker ticket review\n\n**Other tools:** News, Pelosi disclosures, company fundamentals, screening, tax-lot arithmetic, alerts and rebalancing.")
    st.warning("No broker API is connected. This app cannot submit, cancel or amend orders.")

with tabs[1]:
    st.subheader("Copycat — SEC 13F research")
    investor = st.text_input("Investor name or CIK","buffett")
    top_n = st.number_input("Top positions",1,50,5)
    cik = investor if investor.isdigit() else "1067983"
    x,y = st.columns(2)
    if x.button("Find institution"): run_tool("trader-copycat/edgar13f.py",["find",investor])
    if y.button("Get filing history"): run_tool("trader-copycat/edgar13f.py",["filings",cik],True)
    if st.button("Read latest holdings"): run_tool("trader-copycat/edgar13f.py",["holdings",cik,"--combine","--top",int(top_n)],True)
    if st.button("Compare previous quarter"): run_tool("trader-copycat/edgar13f.py",["diff",cik],True)
    if st.button("Generate target portfolio"): run_tool("trader-copycat/edgar13f.py",["copy",cik,"--top",int(top_n),"--out","trader/targets.json"],True)
    show_file("trader/targets.json","targets.json")
    st.caption("13F data is a historical snapshot filed up to 45 days after quarter-end. It does not show an institution's entire or live portfolio.")

with tabs[2]:
    st.subheader("News — headlines and SEC filings")
    tickers = ticker_list()
    hours = st.number_input("Look-back hours",1,720,24)
    if st.button("Check news"): run_tool("trader-news/news.py",["--tickers",*tickers,"--hours",int(hours)],True)

with tabs[3]:
    st.subheader("Budget — proposed position sizing")
    st.write("Budget: $" + format(budget,",.2f") + " · Cash reserve: " + str(cash_buffer) + "% · Maximum position: " + str(max_position) + "%")
    if st.button("Calculate and save proposed orders"):
        write_config()
        run_tool("trader-budget/size.py",["--write"])
    show_file("trader/orders.json","orders.json")
    st.caption("Creates proposals only. No orders are sent to a broker.")

with tabs[4]:
    st.subheader("Pelosi — House public transaction disclosures")
    member = st.text_input("House member", "pelosi")
    year = st.number_input("Filing year",2020,2035,2026)
    if st.button("Search filing index"): run_tool("trader-pelosi/ptr.py",["index","--member",member,"--year",int(year)])
    if st.button("Check new disclosures"): run_tool("trader-pelosi/ptr.py",["new","--member",member,"--read"])
    st.caption("PTRs may be disclosed days or weeks after a trade. Amounts are ranges. Senate reports require the user to accept the site's agreement manually.")

with tabs[5]:
    st.subheader("Analyst — company fundamentals")
    symbols = ticker_list()
    if st.button("Analyze companies"):
        run_tool("trader-analyst/facts.py",[*symbols,"--metrics","trader/metrics.json"],True)
        show_file("trader/metrics.json","metrics.json")

with tabs[6]:
    st.subheader("Screener — apply your own rules")
    rules = st.text_area("Rules JSON",json.dumps({"name":"Starter screen","rules":[{"metric":"revenue_growth_yoy","op":">=","value":10}],"rank":[{"metric":"revenue_growth_yoy","order":"desc","weight":1}],"missing":"fail"},indent=2),height=180)
    if st.button("Run stock screen"):
        try:
            json.loads(rules)
            (DATA/"rules.json").write_text(rules,encoding="utf-8")
            run_tool("trader-screener/screen.py",["trader/metrics.json","--rules","trader/rules.json","--out","trader/shortlist.json"])
            show_file("trader/shortlist.json","shortlist.json")
        except json.JSONDecodeError as exc: st.error("Invalid rules JSON: "+str(exc))

with tabs[7]:
    st.subheader("Risk — check proposed orders")
    st.write("Checks format, blocked tickers, order size, position caps, cash, shorting/options restrictions, duplicates and daily limits.")
    if st.button("Run risk check"):
        write_config()
        run_tool("trader-risk/check.py",[])
        show_file("trader/state/risk.json","risk.json")
    st.caption("PASS is a rule check, not a buy recommendation or permission to trade.")

with tabs[8]:
    st.subheader("Broker — ticket review only")
    st.warning("No broker API is connected. Live trading is deliberately disabled in this app.")
    if st.button("Show prepared tickets"): run_tool("trader-broker/ticket.py",["show"])
    st.caption("ticket.py displays/logs tickets; this app does not execute them.")

with tabs[9]:
    st.subheader("Tax — cost basis and wash-sale arithmetic")
    task = st.selectbox("Task",["Report all lots","Harvest-loss candidates","Check wash sale","Estimate a sale"])
    if task == "Harvest-loss candidates":
        loss = st.number_input("Minimum loss (USD)",1.0,1000000.0,100.0)
        if st.button("Find candidates"): run_tool("trader-tax/lots.py",["harvest","--min-loss",loss])
    elif task == "Check wash sale":
        symbol = st.text_input("Ticker","KO").upper()
        if st.button("Check wash-sale window"): run_tool("trader-tax/lots.py",["wash",symbol])
    elif task == "Estimate a sale":
        symbol = st.text_input("Ticker to sell","KO").upper()
        shares = st.number_input("Shares",0.0001,1000000.0,1.0)
        price = st.number_input("Estimated sale price (USD)",0.01,1000000.0,90.11)
        if st.button("Estimate sale"): run_tool("trader-tax/lots.py",["sell",symbol,shares,"--price",price])
    else:
        if st.button("Report tax lots"): run_tool("trader-tax/lots.py",["report","--lots"])
    st.caption("The source tool uses US federal holding-period and wash-sale arithmetic. It is not tax advice and may not reflect Moroccan obligations or other accounts.")

with tabs[10]:
    st.subheader("Alerts — quotes and rules")
    action = st.selectbox("Task",["NYSE clock","Get quotes","List rules","Check alerts","Add above-price alert","Add below-price/stop alert","Add opening-bell alert"])
    if action == "Get quotes":
        symbols = ticker_list()
        if st.button("Fetch quotes"):
            run_tool("trader-alerts/alerts.py",["quote",*symbols,"--write"])
            show_file("trader/prices.json","prices.json")
    elif action in ["Add above-price alert","Add below-price/stop alert"]:
        symbol = st.text_input("Alert ticker","AAPL").upper()
        level = st.number_input("Alert price (USD)",0.01,1000000.0,100.0)
        if st.button("Save alert"):
            flag = "--above" if action == "Add above-price alert" else "--stop"
            run_tool("trader-alerts/alerts.py",["add","--symbol",symbol,flag,level])
    elif action == "Add opening-bell alert":
        if st.button("Add opening-bell alert"): run_tool("trader-alerts/alerts.py",["add","--opening-bell"])
    elif action == "List rules":
        if st.button("List rules"): run_tool("trader-alerts/alerts.py",["list"])
    elif action == "Check alerts":
        if st.button("Check now"): run_tool("trader-alerts/alerts.py",["check"])
    else:
        if st.button("Check NYSE clock"): run_tool("trader-alerts/alerts.py",["clock"])
    st.caption("Public quotes may be delayed. This hosted app checks only when you press a button; continuous alerts need a separate scheduler.")

with tabs[11]:
    st.subheader("Rebalance — portfolio drift")
    band = st.number_input("Band (percentage points)",0.5,30.0,5.0)
    if st.button("Calculate drift"): run_tool("trader-rebalance/rebalance.py",["--band",band])
    if st.button("Create rebalance proposals"): run_tool("trader-rebalance/rebalance.py",["--band",band,"--write"])
    st.caption("Requires portfolio, targets and price data. Outputs are proposals only.")

st.divider()
st.caption("Independent mobile interface around the MIT-licensed trader-skill repository. Research/education only. No broker orders are placed.")
