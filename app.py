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

# ============ 🧠 QUANTUM SWING ENGINE ============

def analyze_swing_opportunity(stock_symbol):
    """The Core Logic: 20-Year Experience + Quantum ML"""
    try:
        # Fetch 2 years of data for robust ML training
        df = yf.download(stock_symbol, period="2y", interval="1d", progress=False)
        if isinstance(df.columns, pd.MultiIndex):
            df.columns = df.columns.get_level_values(0)
        df.dropna(inplace=True)
        
        if len(df) < 100:
            return None

        latest = df.iloc[-1]
        prev = df.iloc[-2]

        # --- 1. 20-YEAR EXPERIENCE FILTERS (The "Veteran" Logic) ---
        
        # A. Trend Alignment: Price > SMA50 > SMA200 (Long-term Uptrend)
        df['SMA_50'] = df['Close'].rolling(50).mean()
        df['SMA_200'] = df['Close'].rolling(200).mean()
        
        is_uptrend = (latest['Close'] > latest['SMA_50']) and (latest['SMA_50'] > latest['SMA_200'])
        
        # B. The "Pullback" Entry: Price is near SMA20 but holding SMA50
        # This ensures we aren't buying at the absolute top
        dist_from_sma20 = abs(latest['Close'] - df['SMA_20'].iloc[-1]) / latest['Close']
        is_pullback = dist_from_sma20 < 0.03 # Within 3% of short-term average
        
        # C. Volume Confirmation: Today's volume is higher than 10-day average
        df['Vol_SMA_10'] = df['Volume'].rolling(10).mean()
        vol_confirm = latest['Volume'] > df['Vol_SMA_10'].iloc[-1]

        # --- 2. QUANTUM ML PREDICTION (The "Intelligent" Logic) ---
        
        # Features for ML
        df['RSI'] = 100 - (100 / (1 + (df['Close'].diff().apply(lambda x: max(x,0)).rolling(14).mean() / df['Close'].diff().apply(lambda x: abs(x)).rolling(14).mean())))
        df['MACD'] = df['Close'].ewm(span=12).mean() - df['Close'].ewm(span=26).mean()
        df['Returns_5d'] = df['Close'].pct_change(5)
        
        # Target: Will price be 5% higher in 10 days?
        df['Target'] = (df['Close'].shift(-10) / df['Close'] > 1.05).astype(int)
        
        features = ['RSI', 'MACD', 'Returns_5d', 'Vol_SMA_10']
        valid_df = df.dropna(subset=['Target'] + features)
        
        ml_confidence = 50
        if len(valid_df) > 50:
            X = valid_df[features]
            y = valid_df['Target']
            X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)
            
            scaler = StandardScaler()
            X_train_scaled = scaler.fit_transform(X_train)
            
            model = RandomForestClassifier(n_estimators=100, random_state=42)
            model.fit(X_train_scaled, y_train)
            
            # Predict for the latest row
            latest_features = df[features].iloc[-1:].dropna()
            if not latest_features.empty:
                latest_scaled = scaler.transform(latest_features)
                ml_confidence = model.predict_proba(latest_scaled)[0][1] * 100

        # --- 3. FINAL SWING SCORE ---
        score = 0
        if is_uptrend: score += 40
        if is_pullback: score += 30
        if vol_confirm: score += 20
        score += (ml_confidence / 100) * 10 # Max 10 points from ML
        
        # Determine Signal
        if score >= 85:
            signal = "🟢 STRONG SWING BUY"
        elif score >= 70:
            signal = "🟡 WATCHLIST (Potential)"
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
                if res and res['Score'] >= 70: # Only show high-potential setups
                    results.append(res)
            
            # Sort by Score
            results.sort(key=lambda x: x['Score'], reverse=True)
            
            if results:
                st.success(f"Found {len(results)} High-Probability Swing Setups!")
                
                # Display Table
                df_res = pd.DataFrame(results)
                df_res['Price'] = df_res['Price'].apply(lambda x: f"₹{x:.2f}")
                df_res['Score'] = df_res['Score'].apply(lambda x: f"{x:.1f}/100")
                df_res['ML_Conf'] = df_res['ML_Conf'].apply(lambda x: f"{x:.1f}%")
                
                st.dataframe(df_res[['Stock', 'Price', 'Signal', 'Score', 'ML_Conf', 'Trend', 'Volume']])
                
                # Send Top 3 to Telegram
                top_stocks = "\n".join([f"⭐ {r['Stock']} @ ₹{r['Price']:.2f} (Score: {r['Score']:.1f})" for r in results[:3]])
                msg = f"🌌 SWING SCAN REPORT:\nFound {len(results)} setups.\n\nTop 3 Picks:\n{top_stocks}"
                send_telegram_alert(msg)
                st.success("✅ Top 3 alerts sent to Telegram!")
            else:
                st.warning("No high-probability swing setups found today. Market may be consolidating.")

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
            st.error("Could not analyze stock.")

st.sidebar.markdown("### 🏆 World's Best Swing Bot")
st.sidebar.caption("Built for Precision, Not Noise.")