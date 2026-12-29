import streamlit as st
import yfinance as yf
import pandas as pd
import numpy as np
import requests
import feedparser
from datetime import datetime
from sklearn.ensemble import RandomForestClassifier
from sklearn.preprocessing import StandardScaler
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score
import warnings
warnings.filterwarnings('ignore')

# --- 🤖 CONFIGURATION ---
TELEGRAM_TOKEN = "9143355999:AAEzwVmODMMwru7Y6piQ27pOr3aoq_iUiWs"
CHAT_ID = "9203582309"

# --- 📊 NIFTY 200 ---
NIFTY_200 = [
    "RELIANCE.NS", "TCS.NS", "HDFCBANK.NS", "INFY.NS", "ICICIBANK.NS", "HINDUNILVR.NS",
    "SBIN.NS", "BHARTIARTL.NS", "ITC.NS", "KOTAKBANK.NS", "LT.NS", "AXISBANK.NS",
    "ASIANPAINT.NS", "MARUTI.NS", "SUNPHARMA.NS", "TITAN.NS", "BAJFINANCE.NS", "ULTRACEMCO.NS",
    "NESTLEIND.NS", "WIPRO.NS", "ONGC.NS", "POWERGRID.NS", "M&M.NS", "TATAMOTORS.NS",
    "JSWSTEEL.NS", "TATASTEEL.NS", "ADANIENT.NS", "ADANIPORTS.NS", "COALINDIA.NS", "NTPC.NS",
    "GRASIM.NS", "HCLTECH.NS", "DIVISLAB.NS", "BRITANNIA.NS", "EICHERMOT.NS", "INDUSINDBK.NS",
    "BAJAJFINSV.NS", "SHREECEM.NS", "DRREDDY.NS", "CIPLA.NS", "PIDILITIND.NS", "DABUR.NS",
    "GODREJCP.NS", "HAVELLS.NS", "BERGEPAINT.NS", "VOLTAS.NS", "SIEMENS.NS", "ABB.NS",
    "LUPIN.NS", "BIOCON.NS", "AUROPHARMA.NS", "TORNTPHARM.NS", "ALKEM.NS", "LAURUSLABS.NS",
    "ZOMATO.NS", "NYKAA.NS", "POLICYBZR.NS", "IRCTC.NS", "RVNL.NS", "IREDA.NS",
    "SJVN.NS", "NHPC.NS", "TATAPOWER.NS", "ADANIPOWER.NS", "SUZLON.NS", "VEDL.NS",
    "HINDALCO.NS", "NMDC.NS", "SAIL.NS", "TRENT.NS", "DMART.NS", "APOLLOHOSP.NS",
    "SBILIFE.NS", "HDFCLIFE.NS", "CANBK.NS", "PNB.NS", "BANKBARODA.NS", "IDFCFIRSTB.NS",
    "TATAELXSI.NS", "TECHM.NS", "PERSISTENT.NS", "TATACOMM.NS", "KPITTECH.NS", "BEL.NS", "HAL.NS"
]

SECTOR_ETFS = {
    "NIFTY IT": "IT", "NIFTY BANK": "BANKBEES.NS", "NIFTY PHARMA": "PHARMABEES.NS",
    "NIFTY AUTO": "AUTBEES.NS", "NIFTY FMCG": "CONSMBEES.NS", "NIFTY METAL": "METALBEES.NS"
}

def send_telegram_alert(message):
    url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage"
    payload = {'chat_id': CHAT_ID, 'text': message}
    try:
        response = requests.post(url, json=payload)
        return response.status_code == 200
    except:
        return False

# ============ 🧠 ML ENGINE ============
def create_ml_features(df):
    features = pd.DataFrame(index=df.index)
    features['returns_1d'] = df['Close'].pct_change(1)
    features['returns_5d'] = df['Close'].pct_change(5)
    for period in [5, 10, 20, 50]:
        features[f'SMA_{period}'] = df['Close'].rolling(period).mean()
        features[f'price_vs_SMA_{period}'] = df['Close'] / features[f'SMA_{period}'] - 1
    features['volatility_20'] = df['Close'].pct_change().rolling(20).std()
    delta = df['Close'].diff()
    gain = (delta.where(delta > 0, 0)).rolling(window=14).mean()
    loss = (-delta.where(delta < 0, 0)).rolling(window=14).mean()
    rs = gain / loss
    features['RSI'] = 100 - (100 / (1 + rs))
    exp1 = df['Close'].ewm(span=12).mean()
    exp2 = df['Close'].ewm(span=26).mean()
    features['MACD'] = exp1 - exp2
    features['MACD_signal'] = features['MACD'].ewm(span=9).mean()
    features['volume_ratio'] = df['Volume'] / df['Volume'].rolling(20).mean()
    return features

def run_ml_prediction(df):
    try:
        features = create_ml_features(df)
        future_returns = df['Close'].shift(-5) / df['Close'] - 1
        target = (future_returns > 0.03).astype(int)
        valid_idx = features.dropna().index.intersection(target.dropna().index)
        X = features.loc[valid_idx]
        y = target.loc[valid_idx]
        if len(X) < 100: return 0, 0.5, "Insufficient data"
        X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)
        scaler = StandardScaler()
        X_train_scaled = scaler.fit_transform(X_train)
        X_test_scaled = scaler.transform(X_test)
        rf_model = RandomForestClassifier(n_estimators=50, random_state=42)
        rf_model.fit(X_train_scaled, y_train)
        rf_acc = accuracy_score(y_test, rf_model.predict(X_test_scaled))
        latest_features = features.iloc[[-1]].dropna(axis=1)
        common_cols = latest_features.columns.intersection(scaler.feature_names_in_)
        latest_scaled = scaler.transform(latest_features[common_cols])
        ml_pred = rf_model.predict(latest_scaled)[0]
        ml_prob = rf_model.predict_proba(latest_scaled)[0][1]
        return ml_pred, ml_prob, f"RF Accuracy: {rf_acc:.1%}"
    except:
        return 0, 0.5, "Error"

# ============ 📰 NEWS SUMMARIZER ============
def fetch_and_summarize_news(stock_symbol):
    try:
        company_name = stock_symbol.replace('.NS', '').replace('.', ' ')
        url = f"https://news.google.com/rss/search?q={company_name}+stock&hl=en-IN&gl=IN&ceid=IN:en"
        feed = feedparser.parse(url)
        items = []
        for entry in feed.entries[:3]:
            title = entry.title
            summary = "Neutral impact on stock."
            if any(w in title.lower() for w in ['profit', 'growth', 'beat', 'rally', 'gain', 'upgrade']):
                summary = "🟢 Positive: Likely bullish catalyst detected."
            elif any(w in title.lower() for w in ['loss', 'fall', 'crash', 'downgrade', 'penalty']):
                summary = "🔴 Negative: Likely bearish catalyst detected."
            items.append({"title": title, "link": entry.link, "summary": summary})
        return items
    except:
        return []

# ============ 💼 PAPER TRADING ENGINE ============
def init_paper_trading():
    if 'paper_balance' not in st.session_state:
        st.session_state.paper_balance = 100000.0
    if 'paper_positions' not in st.session_state:
        st.session_state.paper_positions = []
    if 'paper_history' not in st.session_state:
        st.session_state.paper_history = []

def paper_buy(stock, shares, price):
    cost = shares * price
    if cost <= st.session_state.paper_balance:
        st.session_state.paper_balance -= cost
        st.session_state.paper_positions.append({
            "stock": stock, "shares": shares, "buy_price": price, "date": datetime.now()
        })
        return True
    return False

def paper_sell(index, current_price):
    pos = st.session_state.paper_positions.pop(index)
    proceeds = pos['shares'] * current_price
    pnl = proceeds - (pos['shares'] * pos['buy_price'])
    st.session_state.paper_balance += proceeds
    st.session_state.paper_history.append({
        "stock": pos['stock'], "pnl": pnl, "date": datetime.now()
    })
    return pnl

# ============ MAIN APP ============
st.set_page_config(page_title="My135Bot ULTIMATE", layout="wide")
st.title("🌌 My135Bot: ULTIMATE World's Best Trading Bot")

init_paper_trading()

tab1, tab2, tab3, tab4, tab5, tab6, tab7, tab8 = st.tabs([
    "🧠 Quantum AI", "📊 Options", "📰 AI News", "⏪ Backtest", 
    "🔔 Alerts", "💼 Portfolio", "🌍 Sectors", "🎮 Paper Trade"
])

with tab1:
    st.header("🧠 Quantum AI Analysis")
    selected_stock = st.selectbox("Select Stock", NIFTY_200, key="q_stock")
    if st.button("🚀 Analyze", key="q_btn"):
        with st.spinner('Training ML...'):
            df = yf.download(selected_stock, period="2y", interval="1d", progress=False)
            if isinstance(df.columns, pd.MultiIndex): df.columns = df.columns.get_level_values(0)
            df.dropna(inplace=True)
            latest = df.iloc[-1]
            ml_pred, ml_prob, ml_msg = run_ml_prediction(df)
            c1, c2, c3 = st.columns(3)
            c1.metric("ML Signal", "🟢 BUY" if ml_pred==1 else "🔴 SELL")
            c2.metric("Confidence", f"{ml_prob:.0%}")
            c3.metric("Price", f"₹{latest['Close']:.2f}")
            st.line_chart(df[['Close']].tail(100))

with tab2:
    st.header("📊 Options Chain")
    opt_stock = st.selectbox("Select F&O Stock", NIFTY_200[:20], key="o_stock")
    if st.button("🔍 Fetch Data", key="o_btn"):
        ticker = yf.Ticker(opt_stock)
        try:
            exp = ticker.options[0]
            chain = ticker.option_chain(exp)
            pcr = chain.puts['openInterest'].sum() / chain.calls['openInterest'].sum()
            st.metric("Put-Call Ratio (PCR)", f"{pcr:.2f}")
            st.info(f"Expiry: {exp} | Calls OI: {chain.calls['openInterest'].sum():,.0f} | Puts OI: {chain.puts['openInterest'].sum():,.0f}")
        except:
            st.error("Options data unavailable for this stock.")

with tab3:
    st.header("📰 AI News Summarizer")
    news_stock = st.selectbox("Select Stock", NIFTY_200[:20], key="n_stock")
    if st.button("📡 Get Summary", key="n_btn"):
        items = fetch_and_summarize_news(news_stock)
        for item in items:
            st.markdown(f"**{item['title']}**")
            st.caption(item['summary'])
            st.markdown("---")

with tab4:
    st.header("⏪ Backtesting")
    bt_stock = st.selectbox("Select Stock", NIFTY_200[:20], key="b_stock")
    if st.button("⏪ Run Test", key="b_btn"):
        df = yf.download(bt_stock, period="2y", interval="1d", progress=False)
        if isinstance(df.columns, pd.MultiIndex): df.columns = df.columns.get_level_values(0)
        df['SMA_20'] = df['Close'].rolling(20).mean()
        df['SMA_50'] = df['Close'].rolling(50).mean()
        df['Signal'] = (df['Close'] > df['SMA_20']) & (df['SMA_20'] > df['SMA_50'])
        trades = len(df[df['Signal']])
        st.metric("Total Signals Generated", trades)
        st.info("Strategy: Buy when Price > SMA20 > SMA50")

with tab5:
    st.header("🔔 Smart Alerts")
    st.info("Set alerts and get Telegram notifications when triggered.")
    alert_stock = st.selectbox("Stock", NIFTY_200[:20], key="a_stock")
    target = st.number_input("Target Price", value=100.0)
    if st.button("Set Alert"):
        send_telegram_alert(f"🔔 Alert Set: {alert_stock} at ₹{target}")
        st.success("Alert registered!")

with tab6:
    st.header("💼 Live Portfolio")
    st.metric("Cash Balance", f"₹{st.session_state.paper_balance:,.2f}")
    if st.session_state.paper_positions:
        st.dataframe(pd.DataFrame(st.session_state.paper_positions))

with tab7:
    st.header("🌍 Sector Rotation")
    if st.button("🔄 Check Sectors"):
        for name, ticker in SECTOR_ETFS.items():
            try:
                df = yf.download(ticker, period="5d", progress=False)
                if isinstance(df.columns, pd.MultiIndex): df.columns = df.columns.get_level_values(0)
                ret = (df['Close'].iloc[-1] / df['Close'].iloc[0] - 1) * 100
                st.metric(name, f"{ret:.2f}%")
            except: pass

with tab8:
    st.header("🎮 Live Paper Trading Simulator")
    st.info("Practice trading with ₹100,000 virtual cash. No real money at risk!")
    
    c1, c2, c3 = st.columns([2, 1, 1])
    pt_stock = c1.selectbox("Stock", NIFTY_200[:20], key="pt_stock")
    pt_shares = c2.number_input("Shares", value=10, step=1)
    
    # Get live price
    try:
        live_df = yf.download(pt_stock, period="1d", progress=False)
        if isinstance(live_df.columns, pd.MultiIndex): live_df.columns = live_df.columns.get_level_values(0)
        live_price = live_df['Close'].iloc[-1]
        c3.metric("Live Price", f"₹{live_price:.2f}")
        
        if st.button("🟢 BUY NOW", use_container_width=True):
            if paper_buy(pt_stock, pt_shares, live_price):
                st.success(f"Bought {pt_shares} shares of {pt_stock}")
                send_telegram_alert(f"🎮 PAPER BUY: {pt_shares} {pt_stock} @ ₹{live_price:.2f}")
                st.rerun()
            else:
                st.error("Insufficient virtual balance!")
    except:
        st.error("Could not fetch live price.")

    st.markdown("---")
    st.subheader("📂 Your Open Positions")
    
    if not st.session_state.paper_positions:
        st.info("No open positions. Buy some stocks above!")
    else:
        for i, pos in enumerate(st.session_state.paper_positions):
            with st.expander(f"{pos['stock']} - {pos['shares']} Shares", expanded=True):
                c1, c2, c3, c4 = st.columns([2, 1, 1, 1])
                c1.write(f"**Avg Buy:** ₹{pos['buy_price']:.2f}")
                
                try:
                    curr_df = yf.download(pos['stock'], period="1d", progress=False)
                    if isinstance(curr_df.columns, pd.MultiIndex): curr_df.columns = curr_df.columns.get_level_values(0)
                    curr_price = curr_df['Close'].iloc[-1]
                    
                    pnl = (curr_price - pos['buy_price']) * pos['shares']
                    pnl_pct = ((curr_price / pos['buy_price']) - 1) * 100
                    
                    c2.metric("Current Price", f"₹{curr_price:.2f}")
                    c3.metric("P&L", f"₹{pnl:,.2f}", delta=f"{pnl_pct:.2f}%")
                    
                    if c4.button("🔴 SELL", key=f"sell_{i}", use_container_width=True):
                        profit = paper_sell(i, curr_price)
                        st.success(f"Sold! Realized P&L: ₹{profit:,.2f}")
                        send_telegram_alert(f"🎮 PAPER SELL: {pos['stock']} | P&L: ₹{profit:,.2f}")
                        st.rerun()
                except:
                    c2.write("Loading...")

st.sidebar.info("🌌 ULTIMATE EDITION: 8 Features + Paper Trading")