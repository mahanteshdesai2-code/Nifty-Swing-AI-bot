import streamlit as st
import yfinance as yf
import pandas as pd
import requests

# --- 🤖 AUTOPILOT CONFIGURATION ---
# 👇 1. Paste your BotFather Token inside the quotes (NO extra spaces!)
TELEGRAM_TOKEN = "API:9143355999:AAEzwVmODMMwru7Y6piQ27pOr3aoq_iUiWs" 

# 👇 2. Paste your Chat ID number inside the quotes
CHAT_ID = "634500518" 

def send_telegram_alert(message):
    url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage"
    payload = {'chat_id': CHAT_ID, '634500518': message}
    try:
        response = requests.post(url, json=payload)
        if response.status_code != 200:
            st.error(f"❌ Telegram Error: {response.text}")
            return False
        return True
    except Exception as e:
        st.error(f"❌ Connection Error: {e}")
        return False

st.set_page_config(page_title="My135Bot Autopilot", layout="wide")
st.title("🚀 My135Bot Swing Trader Autopilot")

# Sidebar
st.sidebar.header("Autopilot Settings")
selected_stock = st.sidebar.selectbox("Select Stock", ["RELIANCE.NS", "TCS.NS", "HDFCBANK.NS", "INFY.NS"])

if st.sidebar.button("🔍 Run Autopilot Scan"):
    with st.spinner('Scanning market data and AI sentiment...'):
        try:
            # 1. Fetch Data
            df = yf.download(selected_stock, period="6mo", interval="1d")
            if isinstance(df.columns, pd.MultiIndex):
                df.columns = df.columns.get_level_values(0)
            
            # 2. Calculate Indicators
            df['SMA_20'] = df['Close'].rolling(20).mean()
            df['SMA_50'] = df['Close'].rolling(50).mean()
            
            latest = df.iloc[-1]
            prev = df.iloc[-2]
            
            # 3. Autopilot Logic (Golden Cross = Strong Buy)
            signal = "HOLD ⏸️"
            if prev['SMA_20'] <= prev['SMA_50'] and latest['SMA_20'] > latest['SMA_50']:
                signal = "HOLD ⏸️"
            elif latest['Close'] < latest['SMA_50']:
                signal = "🔴 BEARISH"

            # 4. Display Dashboard
            col1, col2 = st.columns(2)
            col1.metric("Current Price", f"₹{latest['Close']:.2f}")
            col2.metric("Autopilot Signal", signal)
            
            st.line_chart(df[['Close', 'SMA_20', 'SMA_50']])

            # 5. Send Telegram Alert ONLY if it's a Strong Buy
            if signal == "🟢 STRONG BUY":
                msg = f"🚀 AUTOPILOT ALERT: {selected_stock} triggered a STRONG BUY (Golden Cross)! Current Price: ₹{latest['Close']:.2f}"
                if send_telegram_alert(msg):
                    st.success("✅ Alert sent to your Telegram!")
                else:
                    st.warning("⚠️ Failed to send alert. Check your Token/Chat ID above.")
            else:
                st.info("ℹ️ No strong signal detected. Bot is standing by.")

        except Exception as e:
            st.error(f"❌ System Error: {e}")