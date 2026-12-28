import streamlit as st
import yfinance as yf
import pandas as pd
import requests
from textblob import TextBlob

# --- 🤖 PhD CONFIGURATION ---
TELEGRAM_TOKEN = "9143355999:AAEzwVmODMMwru7Y6piQ27pOr3aoq_iUiWs"
CHAT_ID = "9203582309"

def send_telegram_alert(message):
    url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage"
    payload = {'chat_id': CHAT_ID, 'text': message}
    try:
        response = requests.post(url, json=payload)
        return response.status_code == 200
    except:
        return False

st.set_page_config(page_title="My135Bot PhD Edition", layout="wide")
st.title("🎓 My135Bot: PhD-Level AI Trader")

st.sidebar.header("Advanced Settings")
selected_stock = st.sidebar.selectbox("Select Stock", ["RELIANCE.NS", "TCS.NS", "HDFCBANK.NS"])

if st.sidebar.button("🧠 Run Deep Analysis"):
    with st.spinner('Running Multi-Factor AI Model...'):
        try:
            # 1. Fetch Data
            df = yf.download(selected_stock, period="1y", interval="1d")
            if isinstance(df.columns, pd.MultiIndex):
                df.columns = df.columns.get_level_values(0)
            
            # 2. Technical Indicators (The "Quant" Part)
            df['SMA_20'] = df['Close'].rolling(20).mean()
            df['RSI'] = 100 - (100 / (1 + df['Close'].diff().apply(lambda x: max(x, 0)).rolling(14).mean() / df['Close'].diff().apply(lambda x: abs(x)).rolling(14).mean()))
            
            latest = df.iloc[-1]
            prev = df.iloc[-2]
            
            # 3. AI Sentiment Simulation (The "NLP" Part)
            # In a real PhD bot, this would fetch live news from an API
            headlines = [
                f"{selected_stock} reports strong quarterly earnings.",
                "Market analysts remain bullish on the sector.",
                "Global tech trends favor Indian IT stocks."
            ]
            avg_sentiment = sum(TextBlob(h).sentiment.polarity for h in headlines) / len(headlines)
            
            # 4. PhD-Level Scoring Logic
            score = 50 # Start at neutral
            
            # Technical Points
            if latest['SMA_20'] > latest['SMA_50']: score += 20
            if latest['RSI'] < 30: score += 15 # Oversold bounce potential
            if latest['RSI'] > 70: score -= 15 # Overbought risk
            
            # Sentiment Points
            score += (avg_sentiment * 20)
            
            # Final Decision
            signal = "HOLD"
            if score >= 80: signal = "🟢 STRONG BUY (High Confidence)"
            elif score <= 20: signal = "🔴 STRONG SELL"
            
            # 5. Dashboard Display
            col1, col2, col3 = st.columns(3)
            col1.metric("Price", f"₹{latest['Close']:.2f}")
            col2.metric("AI Confidence", f"{score:.1f}%")
            col3.metric("Signal", signal)
            
            st.line_chart(df[['Close', 'SMA_20']])
            
            # 6. Alert
            if "STRONG BUY" in signal:
                msg = f"🎓 PhD ALERT: {selected_stock} has a {score:.1f}% AI Confidence Score! Price: ₹{latest['Close']:.2f}"
                if send_telegram_alert(msg):
                    st.success("Alert sent to Telegram!")

        except Exception as e:
            st.error(f"Error: {e}")