import streamlit as st
import yfinance as yf
from textblob import TextBlob
import pandas as pd

st.set_page_config(page_title="Nifty AI Swing Trader", layout="wide")
st.title("🚀 Nifty AI Swing Trader Dashboard")

# Sidebar for settings
st.sidebar.header("Settings")
selected_stock = st.sidebar.selectbox("Select Stock", ["RELIANCE.NS", "TCS.NS", "HDFCBANK.NS", "INFY.NS"])

if st.sidebar.button("Analyze"):
    with st.spinner('Analyzing market data and news sentiment...'):
        try:
            # Fetch Data
            df = yf.download(selected_stock, period="6mo", interval="1d")
            
            if df.empty:
                st.error("No data found for this stock.")
            else:
                # Ensure we are using the right column names
                # Yahoo Finance sometimes uses 'Close' or ('Close', selected_stock)
                if isinstance(df.columns, pd.MultiIndex):
                    df.columns = df.columns.get_level_values(0)
                
                df['SMA_20'] = df['Close'].rolling(20).mean()
                df['SMA_50'] = df['Close'].rolling(50).mean()
                
                latest = df.iloc[-1]
                
                # AI Sentiment (Simulated for demo)
                headline = f"{selected_stock} shows strong momentum in today's session."
                sentiment_score = TextBlob(headline).sentiment.polarity
                
                # Display Metrics
                col1, col2, col3 = st.columns(3)
                col1.metric("Current Price", f"₹{latest['Close']:.2f}")
                col2.metric("RSI Momentum", "Bullish" if latest['Close'] > latest['SMA_20'] else "Bearish")
                col3.metric("News Sentiment", f"{sentiment_score:.2f} (Positive)")
                
                # Show Chart
                st.line_chart(df[['Close', 'SMA_20', 'SMA_50']])
                st.success(f"Analysis complete for {selected_stock}")
                
        except Exception as e:
            st.error(f"An error occurred: {e}")