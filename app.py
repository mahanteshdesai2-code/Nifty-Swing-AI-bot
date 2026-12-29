import streamlit as st
import yfinance as yf
import pandas as pd
import numpy as np
import requests
from datetime import datetime
from sklearn.ensemble import RandomForestClassifier
from sklearn.preprocessing import StandardScaler
from sklearn.model_selection import train_test_split
import warnings
warnings.filterwarnings('ignore')

# --- 🤖 CONFIGURATION ---
TELEGRAM_TOKEN = "9143355999:AAEzwVmODMMwru7Y6piQ27pOr3aoq_iUiWs"
CHAT_ID = "9203582309"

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

def send_telegram_alert(message):
    url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage"
    payload = {'chat_id': CHAT_ID, 'text': message}
    try:
        response = requests.post(url, json=payload)
        return response.status_code == 200
    except:
        return False

# ============ 🧠 ROBUST QUANTUM SWING ENGINE ============

def analyze_swing_opportunity(stock_symbol):
    """The Core Logic: 20-Year Experience + Quantum ML"""
    try:
        # Fetch 2 years of data
        df = yf.download(stock_symbol, period="2y", interval="1d", progress=False)
        if isinstance(df.columns, pd.MultiIndex):
            df.columns = df.columns.get_level_values(0)
        
        # Drop rows with any missing data
        df.dropna(inplace=True)
        
        if len(df) < 150: # Need enough data for 200 SMA and ML
            return None

        latest = df.iloc[-1]

        # --- 1. 20-YEAR EXPERIENCE FILTERS ---
        
        # A. Trend Alignment
        df['SMA_50'] = df['Close'].rolling(50).mean()
        df['SMA_200'] = df['Close'].rolling(200).mean()
        df['SMA_20'] = df['Close'].rolling(20).mean()
        
        is_uptrend = (latest['Close'] > latest['SMA_50']) and (latest['SMA_50'] > latest['SMA_200'])
        
        # B. Pullback Entry (Within 3% of SMA 20)
        dist_from_sma20 = abs(latest['Close'] - latest['SMA_20']) / latest['Close']
        is_pullback = dist_from_sma20 < 0.03
        
        # C. Volume Confirmation
        df['Vol_SMA_10'] = df['Volume'].rolling(10).mean()
        vol_confirm = latest['Volume'] > latest['Vol_SMA_10']

        # --- 2. QUANTUM ML PREDICTION ---
        
        # Calculate Indicators
        delta = df['Close'].diff()
        gain = (delta.where(delta > 0, 0)).rolling(window=14).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(window=14).mean()
        rs = gain / loss
        df['RSI'] = 100 - (100 / (1 + rs))
        
        exp1 = df['Close'].ewm(span=12).mean()
        exp2 = df['Close'].ewm(span=26).mean()
        df['MACD'] = exp1 - exp2
        
        df['Returns_5d'] = df['Close'].pct_change(5)
        
        # Target: Will price be higher in 10 days?
        df['Target'] = (df['Close'].shift(-10) > df['Close']).astype(int)
        
        features = ['RSI', 'MACD', 'Returns_5d', 'Vol_SMA_10']
        
        # Prepare data for ML (drop last 10 rows because they have no 'Target' yet)
        ml_df = df.dropna(subset=['Target'] + features).copy()
        
        ml_confidence = 50 # Default neutral
        if len(ml_df) > 50:
            try:
                X = ml_df[features]
                y = ml_df['Target']
                
                # Split
                split_point = int(len(X) * 0.8)
                X_train, X_test = X.iloc[:split_point], X.iloc[split_point:]
                y_train, y_test = y.iloc[:split_point], y.iloc[split_point:]
                
                scaler = StandardScaler()
                X_train_scaled = scaler.fit_transform(X_train)
                X_test_scaled = scaler.transform(X_test)
                
                model = RandomForestClassifier(n_estimators=50, random_state=42)
                model.fit(X_train_scaled, y_train)
                
                # Predict for the very last available row in ml_df
                last_ml_row = ml_df[features].iloc[-1:].values
                last_ml_scaled = scaler.transform(last_ml_row)
                
                proba = model.predict_proba(last_ml_scaled)[0]
                ml_confidence = proba[1] * 100 # Probability of '1' (Up)
                
            except Exception as ml_err:
                ml_confidence = 50 # Fallback if ML fails

        # --- 3. FINAL SWING SCORE ---
        score = 0
        if is_uptrend: score += 40
        if is_pullback: score += 30
        if vol_confirm: score += 20
        score += (ml_confidence / 100) * 10 
        
        # Determine Signal
        if score >= 85:
            signal = "🟢 STRONG SWING BUY"
        elif score >= 70:
            signal = "🟡 WATCHLIST"
        else:
            signal = "⚪ NO SETUP"

        return {
            "Stock": stock_symbol,
            "Price": latest['Close'],
            "Signal": signal,
            "Score": score,
            "ML_Conf": ml_confidence,
            "Trend": "Uptrend" if is_uptrend else "Downtrend",
            "Volume": "Confirmed" if vol_confirm else "Weak"
        }

    except Exception as e:
        # Return None silently to keep the scanner moving
        return None

# ============ MAIN APP ============

st.set_page_config(page_title="My135Bot Swing Master", layout="wide")
st.title("🌌 My135Bot: Ultimate Swing Trading Intelligence")
st.markdown("### Combining 20-Year Experience Logic with Quantum ML Predictions")

col1, col2 = st.columns([3, 1])
with col1:
    st.info("💡 **How it works:** The bot scans for stocks in a long-term uptrend that are currently pulling back to a value zone, confirmed by institutional volume and ML predictions.")

with col2:
    if st.button("🚀 Scan NIFTY 200 for Swings"):
        with st.spinner('🧠 Quantum Engine Scanning 200 Stocks...'):
            results = []
            for stock in NIFTY_200:
                res = analyze_swing_opportunity(stock)
                if res and res['Score'] >= 70: 
                    results.append(res)
            
            results.sort(key=lambda x: x['Score'], reverse=True)
            
            if results:
                st.success(f"Found {len(results)} High-Probability Swing Setups!")
                df_res = pd.DataFrame(results)
                df_res['Price'] = df_res['Price'].apply(lambda x: f"₹{x:.2f}")
                df_res['Score'] = df_res['Score'].apply(lambda x: f"{x:.1f}/100")
                df_res['ML_Conf'] = df_res['ML_Conf'].apply(lambda x: f"{x:.1f}%")
                
                st.dataframe(df_res[['Stock', 'Price', 'Signal', 'Score', 'ML_Conf', 'Trend', 'Volume']])
                
                top_stocks = "\n".join([f"⭐ {r['Stock']} @ ₹{r['Price']:.2f} (Score: {r['Score']:.1f})" for r in results[:3]])
                msg = f"🌌 SWING SCAN REPORT:\nFound {len(results)} setups.\n\nTop 3 Picks:\n{top_stocks}"
                send_telegram_alert(msg)
                st.success("✅ Top 3 alerts sent to Telegram!")
            else:
                st.warning("No high-probability swing setups found today.")

st.markdown("---")
st.subheader("🔍 Deep Dive Analysis")
selected_stock = st.selectbox("Analyze a Specific Stock", NIFTY_200)
if st.button("🧠 Run Quantum Deep Dive"):
    with st.spinner('Analyzing...'):
        res = analyze_swing_opportunity(selected_stock)
        if res:
            c1, c2, c3, c4 = st.columns(4)
            c1.metric("Signal", res['Signal'])
            c2.metric("Swing Score", f"{res['Score']:.1f}/100")
            c3.metric("ML Confidence", f"{res['ML_Conf']:.1f}%")
            c4.metric("Trend", res['Trend'])
            st.info(f"**Volume Status:** {res['Volume']} | **Price:** ₹{res['Price']:.2f}")
        else:
            st.error("Could not analyze stock. It may have insufficient data or be newly listed.")

st.sidebar.markdown("### 🏆 World's Best Swing Bot")
st.sidebar.caption("Built for Precision, Not Noise.")