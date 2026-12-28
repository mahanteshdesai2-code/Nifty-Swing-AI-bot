import streamlit as st
import yfinance as yf
import pandas as pd
import requests
from textblob import TextBlob

# --- 🤖 PhD CONFIGURATION ---
TELEGRAM_TOKEN = "9143355999:AAEzwVmODMMwru7Y6piQ27pOr3aoq_iUiWs"
CHAT_ID = "9203582309"

# --- 📊 NIFTY 200 STOCK LIST ---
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
    "SYNGENE.NS", "NATCOPHARM.NS", "SANOFI.NS", "GLAND.NS", "CONCOR.NS", "DELHIVERY.NS",
    "ZOMATO.NS", "NYKAA.NS", "POLICYBZR.NS", "IRCTC.NS", "RVNL.NS", "IREDA.NS", 
    "SJVN.NS", "NHPC.NS", "TORNTPOWER.NS", "TATAPOWER.NS", "ADANIPOWER.NS", "SUZLON.NS", 
    "RPOWER.NS", "VEDL.NS", "HINDALCO.NS", "NMDC.NS", "SAIL.NS", "JINDALSTEL.NS", 
    "APLAPOLLO.NS", "RAJESHEXPO.NS", "TRENT.NS", "DMART.NS", "ZYDUSWELL.NS", "MAXHEALTH.NS", 
    "FORTIS.NS", "APOLLOHOSP.NS", "METROPOLIS.NS", "LALPATHLAB.NS", "STARHEALTH.NS", 
    "ICICIPRULI.NS", "SBILIFE.NS", "HDFCLIFE.NS", "BAJAJHL.NS", "MANAPPURAM.NS", "CHOLAFIN.NS", 
    "MUTHOOTFIN.NS", "SRTRANSFIN.NS", "BAJAJHLDNG.NS", "JIOFIN.NS", "CANBK.NS", "PNB.NS", 
    "BANKBARODA.NS", "UNIONBANK.NS", "INDIANB.NS", "FEDERALBNK.NS", "IDFCFIRSTB.NS", 
    "BANDHANBNK.NS", "AUBANK.NS", "RBLBANK.NS", "YESBANK.NS", "IDBI.NS", "TATAELXSI.NS", 
    "TECHM.NS", "MPHASIS.NS", "LTTS.NS", "COFORGE.NS", "PERSISTENT.NS", "TATACOMM.NS", 
    "RAILTEL.NS", "KPITTECH.NS", "SONATSOFT.NS", "CYIENT.NS", "HAPPSTMNDS.NS", "ZENSARTECH.NS", 
    "RAMCOCEM.NS", "ACC.NS", "AMBUJACEM.NS", "JKCEMENT.NS", "HEIDELBERG.NS", "INDIACEM.NS", 
    "DALMIABHA.NS", "TATAELECSI.NS", "BEL.NS", "HAL.NS", "BDL.NS", "MAZDOCK.NS", "COCHINSHIP.NS"
]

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

# Searchable Dropdown for NIFTY 200
selected_stock = st.sidebar.selectbox(
    "🔍 Search NIFTY 200 Stock", 
    options=NIFTY_200,
    index=0
)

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
            df['SMA_50'] = df['Close'].rolling(50).mean() 
            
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
            if latest['SMA_20'] > latest['SMA_50']: 
                score += 20
            if latest['RSI'] < 30: 
                score += 15 # Oversold bounce potential
            if latest['RSI'] > 70: 
                score -= 15 # Overbought risk
            
            # Sentiment Points
            score += (avg_sentiment * 20)
            
            # Final Decision
            signal = "HOLD ⏸️"
            if score >= 80: 
                signal = "🟢 STRONG BUY (High Confidence)"
            elif score <= 20: 
                signal = "🔴 STRONG SELL"
            
            # 5. Dashboard Display
            col1, col2, col3 = st.columns(3)
            col1.metric("Price", f"₹{latest['Close']:.2f}")
            col2.metric("AI Confidence", f"{score:.1f}%")
            col3.metric("Signal", signal)
            
            st.line_chart(df[['Close', 'SMA_20', 'SMA_50']])
            
            # 6. Alert
            if "STRONG BUY" in signal:
                msg = f"🎓 PhD ALERT: {selected_stock} has a {score:.1f}% AI Confidence Score! Price: ₹{latest['Close']:.2f}"
                if send_telegram_alert(msg):
                    st.success("Alert sent to Telegram!")
                else:
                    st.warning("Failed to send alert.")
            else:
                st.info(f"ℹ️ Analysis complete. Confidence: {score:.1f}%")

        except Exception as e:
            st.error(f"❌ System Error: {e}")