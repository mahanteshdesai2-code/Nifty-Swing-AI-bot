import streamlit as st
import yfinance as yf
import pandas as pd
import requests

# --- 🤖 AUTOPILOT CONFIGURATION ---
# 👇 1. Paste your BotFather Token inside the quotes (NO extra spaces!)
TELEGRAM_TOKEN = "9143355999:AAEzwVmODMMwru7Y6piQ27pOr3aoq_iUiWs" 

# 👇 2. Paste YOUR Personal Chat ID from @userinfobot
CHAT_ID = "9203582309" 

def send_telegram_alert(message):
    url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage"
    payload = {'chat_id': CHAT_ID, 'text': message}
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
selected_stock = st.sidebar.selectbox("Select Stock", ["RELIANCE.NS", "TCS.NS", "HDFCBANK.NS", "INFY.NS", "SBIN.NS"])

if st.sidebar.button("🔍 Run Smart Scan"):
    with st.spinner('Scanning market data and AI sentiment...'):
        try:
            # 1. Fetch Data
            df = yf.download(selected_stock, period="6mo", interval="1d")
            if isinstance(df.columns, pd.MultiIndex):
                df.columns = df.columns.get_level_values(0)
            
            # 2. Calculate Indicators (Smart Logic)
            df['SMA_20'] = df['Close'].rolling(20).mean()
            df['SMA_50'] = df['Close'].rolling(50).mean()
            
            latest = df.iloc[-1]
            prev = df.iloc[-2]
            
            # 3. Autopilot Signal Logic
            signal = "HOLD ⏸️"
            color = "gray"
            
            # Golden Cross: Short-term avg crosses above long-term avg
            if prev['SMA_20'] <= prev['SMA_50'] and latest['SMA_20'] > latest['SMA_50']:
                signal = "🟢 STRONG BUY (Golden Cross)"
                color = "green"
            # Bearish: Price is below the long-term trend
            elif latest['Close'] < latest['SMA_50']:
                signal = "🔴 BEARISH"
                color = "red"
            else:
                signal = "⚪ NEUTRAL / HOLD"

            # 4. Display Dashboard
            col1, col2 = st.columns(2)
            col1.metric("Current Price", f"₹{latest['Close']:.2f}")
            col2.metric("Smart Signal", signal, delta_color="off")
            
            st.line_chart(df[['Close', 'SMA_20', 'SMA_50']])

            # 5. Send Telegram Alert ONLY on Strong Buy
            if "STRONG BUY" in signal:
                msg = f"🚀 ALERT: {selected_stock} triggered a STRONG BUY!\nPrice: ₹{latest['Close']:.2f}\nStrategy: Golden Cross detected."
                if send_telegram_alert(msg):
                    st.success("✅ Alert sent to your Telegram!")
                else:
                    st.warning("⚠️ Failed to send alert.")
            else:
                st.info("ℹ️ No strong signal detected. Bot is standing by.")

        except Exception as e:
            st.error(f"❌ System Error: {e}")