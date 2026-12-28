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

st.set_page_config(page_title="My135Bot Trend Scanner", layout="wide")
st.title("🎓 My135Bot: NIFTY 200 Trend Strength Scanner")

if st.button("🚀 Scan for Strong Uptrends"):
    progress_bar = st.progress(0)
    status_text = st.empty()
    strong_trends = []
    
    total_stocks = len(NIFTY_200)
    
    for i, stock in enumerate(NIFTY_200):
        # Update Progress
        progress_bar.progress((i + 1) / total_stocks)
        status_text.text(f"Analyzing trend for {stock}... ({i+1}/{total_stocks})")
        
        try:
            # Fetch Data
            df = yf.download(stock, period="6mo", interval="1d", progress=False)
            if df.empty or len(df) < 50: continue
            
            if isinstance(df.columns, pd.MultiIndex):
                df.columns = df.columns.get_level_values(0)
            
            df.dropna(inplace=True)
            
            # Indicators
            df['SMA_20'] = df['Close'].rolling(20).mean()
            df['SMA_50'] = df['Close'].rolling(50).mean()
            
            latest = df.iloc[-1]
            
            # TREND STRENGTH LOGIC:
            # 1. Price is above SMA 20 (Short term strength)
            # 2. SMA 20 is above SMA 50 (Long term strength)
            if latest['Close'] > latest['SMA_20'] and latest['SMA_20'] > latest['SMA_50']:
                
                # Calculate how far price is from SMA 20 (Momentum)
                momentum = ((latest['Close'] - latest['SMA_20']) / latest['SMA_20']) * 100
                
                strong_trends.append({
                    "Stock": stock,
                    "Price": f"₹{latest['Close']:.2f}",
                    "Momentum": f"{momentum:.2f}%",
                    "Trend": "STRONG UPTREND"
                })
                
        except:
            continue

    status_text.text("✅ Scan Complete!")
    
    # Sort by Momentum (Highest first)
    strong_trends.sort(key=lambda x: float(x['Momentum'].replace('%','')), reverse=True)

    # Display Results
    if strong_trends:
        st.success(f"Found {len(strong_trends)} Stocks in Strong Uptrend!")
        st.dataframe(pd.DataFrame(strong_trends))
        
        # Send Telegram Summary (Top 5)
        msg = f"🎓 TREND SCAN REPORT:\nFound {len(strong_trends)} stocks in strong uptrend.\n\nTop 5 Momentum:\n"
        for item in strong_trends[:5]:
            msg += f"🚀 {item['Stock']} @ {item['Price']} (Mom: {item['Momentum']})\n"
        
        if send_telegram_alert(msg):
            st.info("Top 5 Trends sent to Telegram!")
    else:
        st.warning("No stocks are currently showing a strong aligned uptrend.")