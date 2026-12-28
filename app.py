import streamlit as st
import yfinance as yf
import pandas as pd
import requests
from textblob import TextBlob
import time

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

st.set_page_config(page_title="My135Bot Market Scanner", layout="wide")
st.title("🎓 My135Bot: NIFTY 200 Market Scanner")

if st.button("🚀 Scan Entire NIFTY 200 for Strong Buys"):
    progress_bar = st.progress(0)
    status_text = st.empty()
    strong_buys = []
    
    total_stocks = len(NIFTY_200)
    
    for i, stock in enumerate(NIFTY_200):
        # Update Progress
        progress_bar.progress((i + 1) / total_stocks)
        status_text.text(f"Scanning {stock}... ({i+1}/{total_stocks})")
        
        try:
            # Fetch Data (Short period for speed)
            df = yf.download(stock, period="3mo", interval="1d", progress=False)
            if df.empty or len(df) < 50: continue
            
            if isinstance(df.columns, pd.MultiIndex):
                df.columns = df.columns.get_level_values(0)
            
            df.dropna(inplace=True)
            
            # Quick Indicators
            df['SMA_20'] = df['Close'].rolling(20).mean()
            df['SMA_50'] = df['Close'].rolling(50).mean()
            
            latest = df.iloc[-1]
            prev = df.iloc[-2]
            
            # Logic: Golden Cross + Price above SMA 50
            if prev['SMA_20'] <= prev['SMA_50'] and latest['SMA_20'] > latest['SMA_50']:
                strong_buys.append({
                    "Stock": stock,
                    "Price": f"₹{latest['Close']:.2f}",
                    "SMA_20": f"{latest['SMA_20']:.2f}",
                    "SMA_50": f"{latest['SMA_50']:.2f}"
                })
                
        except:
            continue # Skip if data fails

    status_text.text("✅ Scan Complete!")
    
    # Display Results
    if strong_buys:
        st.success(f"Found {len(strong_buys)} Strong Buy Opportunities!")
        st.dataframe(pd.DataFrame(strong_buys))
        
        # Send Telegram Summary
        msg = f"🎓 MARKET SCAN REPORT:\nFound {len(strong_buys)} Strong Buys in NIFTY 200.\n\n"
        for item in strong_buys[:5]: # Only send top 5 to keep message short
            msg += f"🟢 {item['Stock']} @ {item['Price']}\n"
        
        if send_telegram_alert(msg):
            st.info("Summary sent to Telegram!")
    else:
        st.warning("No Strong Buy signals found in the current market conditions.")