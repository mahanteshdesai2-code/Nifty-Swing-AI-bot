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
selected_stock = st.sidebar.selectbox("Select Stock", ["RELIANCE.NS", "TCS.NS", "HDFCBANK.NS", "INFY.NS"])

if st.sidebar.button("🧠 Run Deep Analysis"):
    with st.spinner('Running Multi-Factor AI Model...'):
        try:
            # 1. Fetch Data
            df = yf.download(selected_stock, period="1y", interval="1d")
            if isinstance(df.columns, pd.MultiIndex):
                df.columns = df.columns.get_level_values(0)
            
            # Drop any rows with missing data to prevent errors
            df.dropna(inplace=True)

            # 2. Technical Indicators (The "Quant" Part)
            df['SMA_20'] = df['Close'].rolling(20).mean()
            df['SMA_50'] = df['Close'].rolling(50).mean() # <-- FIXED: Added SMA_50
            
            # RSI Calculation
            delta = df['Close'].diff()
            gain = (delta.where(delta > 0, 0)).rolling(window=14).mean()
            loss = (-delta.where(delta < 0, 0)).rolling(window=14).mean()
            rs = gain / loss
            df['RSI'] = 100 - (100 / (1 + rs))
            
            latest = df.iloc[-1]
            
            # 3. AI Sentiment Simulation (The "NLP" Part)
            headlines = [
                f"{selected_stock} shows strong momentum in today's session.",
                "Market analysts remain bullish on the sector.",
                "Global tech trends favor Indian stocks."
            ]
            avg_sentiment = sum(TextBlob(h).sentiment.polarity for h in headlines) / len(headlines)
            
            # 4. PhD-Level Scoring Logic
            score = 50 # Start at neutral
            
            # Technical Points
            if latest['SMA_20'] > latest['SMA_50