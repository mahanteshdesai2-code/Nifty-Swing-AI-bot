import streamlit as st
import yfinance as yf
import pandas as pd
import requests

# --- TELEGRAM CONFIGURATION ---
# Make sure there are NO spaces inside these quotes!
TELEGRAM_TOKEN = "API:9143355999:AAEzwVmODMMwru7Y6piQ27pOr3aoq_iUiWs"
CHAT_ID = "634500518"

def send_telegram_alert(message):
    url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage"
    payload = {'chat_id': CHAT_ID, 'text': message}
    
    try:
        response = requests.post(url, json=payload)
        
        # If it fails, show the exact error from Telegram
        if response.status_code != 200:
            st.error(f"❌ Telegram API Error: {response.text}")
            return False
            
        st.success("✅ Message sent successfully!")
        return True
        
    except Exception as e:
        st.error(f"❌ Connection Error: {e}")
        return False

st.set_page_config(page_title="My135Bot Dashboard", layout="wide")
st.title("🚀 My135Bot Swing Trader")

if st.button("Test Telegram Connection"):
    msg = "✅ Hello! My135Bot is online and working."
    send_telegram_alert(msg)