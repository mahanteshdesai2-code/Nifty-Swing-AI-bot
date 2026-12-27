import streamlit as st
import yfinance as yf
import pandas as pd
import requests

# --- TELEGRAM CONFIGURATION ---
TELEGRAM_TOKEN = "API:9143355999:AAEzwVm0DMMwru7Y6piQ27p0r3aoq_iUiWs"
CHAT_ID = "634500518"

def send_telegram_alert(message):
    url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage"
    payload = {'chat_id': CHAT_ID, 'text': message}
    try:
        response = requests.post(url, json=payload)
        return response.status_code == 200
    except Exception as e:
        st.error(f"Telegram Error: {e}")
        return False

st.set_page_config(page_title="My135Bot Dashboard", layout="wide")
st.title("🚀 My135Bot Swing Trader")

if st.button("Test Telegram Connection"):
    msg = "✅ Hello! My135Bot is online and working."
    if send_telegram_alert(msg):
        st.success("Message sent to Telegram successfully!")
    else:
        st.error("Failed to send message. Check your Token and Chat ID.")