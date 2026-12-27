import yfinance as yf
import pandas as pd

# 1. Define your Watchlist (NIFTY 50 Stocks)
watchlist = ["RELIANCE.NS", "TCS.NS", "HDFCBANK.NS", "INFY.NS", "SBIN.NS"]

print("🤖 Starting Nifty Swing Scanner...")
print("-" * 50)

for stock in watchlist:
    try:
        # 2. Fetch Data (Last 6 months, Daily candles)
        df = yf.download(stock, period="6mo", interval="1d")
        
        if df.empty:
            continue
            
        # 3. Calculate Indicators (The "Brain")
        # SMA 20: Short-term trend
        df['SMA_20'] = df['Close'].rolling(window=20).mean()
        # SMA 50: Long-term trend
        df['SMA_50'] = df['Close'].rolling(window=50).mean()
        
        # Get the latest day's data
        latest = df.iloc[-1]
        prev = df.iloc[-2]
        
        current_price = latest['Close']
        sma_20 = latest['SMA_20']
        sma_50 = latest['SMA_50']
        
        # 4. The Swing Trading Logic
        signal = "WAIT"
        
        # Golden Cross: Short term crosses above Long term
        if prev['SMA_20'] <= prev['SMA_50'] and sma_20 > sma_50:
            signal = "🟢 BUY (Golden Cross)"
            
        # Death Cross: Short term crosses below Long term  
        elif prev['SMA_20'] >= prev['SMA_50'] and sma_20 < sma_50:
            signal = "🔴 SELL (Death Cross)"
            
        # Uptrend Check
        elif current_price > sma_50:
            signal = "⚪ HOLD (Uptrend)"
            
        print(f"{stock:<15} | Price: {current_price:>8.2f} | Signal: {signal}")

    except Exception as e:
        print(f"Error with {stock}: {e}")

print("-" * 50)
print("✅ Scan Complete!")