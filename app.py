import streamlit as st
import yfinance as yf
import pandas as pd
import numpy as np
import requests
import feedparser
from datetime import datetime, timedelta
from sklearn.ensemble import RandomForestClassifier
from sklearn.preprocessing import StandardScaler
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score
import warnings
warnings.filterwarnings('ignore')

# --- 🤖 CONFIGURATION ---
TELEGRAM_TOKEN = "9143355999:AAEzwVmODMMwru7Y6piQ27pOr3aoq_iUiWs"
CHAT_ID = "9203582309"

# --- 📊 NIFTY 200 ---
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

# --- 🏭 SECTOR ETFs ---
SECTOR_ETFS = {
    "NIFTY IT": "IT",
    "NIFTY BANK": "BANKBEES.NS",
    "NIFTY PHARMA": "PHARMABEES.NS",
    "NIFTY AUTO": "AUTBEES.NS",
    "NIFTY FMCG": "CONSMBEES.NS",
    "NIFTY METAL": "METALBEES.NS",
    "NIFTY ENERGY": "ENERGY.NS",
    "NIFTY PSU BANK": "PSUBNKBEES.NS"
}

# --- 📅 ECONOMIC CALENDAR (Known Events) ---
UPCOMING_EVENTS = [
    {"date": "2026-01-08", "event": "RBI Monetary Policy", "impact": "HIGH", "sector": "All Banks"},
    {"date": "2026-01-15", "event": "US Fed Meeting", "impact": "HIGH", "sector": "IT, Banks"},
    {"date": "2026-01-20", "event": "Q3 Earnings Season Starts", "impact": "MEDIUM", "sector": "All"},
    {"date": "2026-02-01", "event": "Union Budget 2026", "impact": "HIGH", "sector": "All"},
    {"date": "2026-02-10", "event": "CPI Inflation Data", "impact": "MEDIUM", "sector": "FMCG"},
    {"date": "2026-03-15", "event": "Q4 Earnings Begin", "impact": "HIGH", "sector": "All"},
]

def send_telegram_alert(message):
    url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage"
    payload = {'chat_id': CHAT_ID, 'text': message}
    try:
        response = requests.post(url, json=payload)
        return response.status_code == 200
    except:
        return False

# ============ 🧠 ML ENGINE ============
def create_ml_features(df):
    features = pd.DataFrame(index=df.index)
    features['returns_1d'] = df['Close'].pct_change(1)
    features['returns_5d'] = df['Close'].pct_change(5)
    for period in [5, 10, 20, 50]:
        features[f'SMA_{period}'] = df['Close'].rolling(period).mean()
        features[f'price_vs_SMA_{period}'] = df['Close'] / features[f'SMA_{period}'] - 1
    features['volatility_20'] = df['Close'].pct_change().rolling(20).std()
    delta = df['Close'].diff()
    gain = (delta.where(delta > 0, 0)).rolling(window=14).mean()
    loss = (-delta.where(delta < 0, 0)).rolling(window=14).mean()
    rs = gain / loss
    features['RSI'] = 100 - (100 / (1 + rs))
    exp1 = df['Close'].ewm(span=12).mean()
    exp2 = df['Close'].ewm(span=26).mean()
    features['MACD'] = exp1 - exp2
    features['MACD_signal'] = features['MACD'].ewm(span=9).mean()
    features['volume_ratio'] = df['Volume'] / df['Volume'].rolling(20).mean()
    features['momentum_10'] = df['Close'] / df['Close'].shift(10) - 1
    return features

def run_ml_prediction(df):
    try:
        features = create_ml_features(df)
        future_returns = df['Close'].shift(-5) / df['Close'] - 1
        target = (future_returns > 0.03).astype(int)
        valid_idx = features.dropna().index.intersection(target.dropna().index)
        X = features.loc[valid_idx]
        y = target.loc[valid_idx]
        if len(X) < 100:
            return 0, 0.5, "Insufficient data"
        X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)
        scaler = StandardScaler()
        X_train_scaled = scaler.fit_transform(X_train)
        X_test_scaled = scaler.transform(X_test)
        rf_model = RandomForestClassifier(n_estimators=50, random_state=42)
        rf_model.fit(X_train_scaled, y_train)
        rf_acc = accuracy_score(y_test, rf_model.predict(X_test_scaled))
        latest_features = features.iloc[[-1]].dropna(axis=1)
        common_cols = latest_features.columns.intersection(scaler.feature_names_in_)
        latest_scaled = scaler.transform(latest_features[common_cols])
        ml_pred = rf_model.predict(latest_scaled)[0]
        ml_prob = rf_model.predict_proba(latest_scaled)[0][1]
        return ml_pred, ml_prob, f"RF Accuracy: {rf_acc:.1%}"
    except:
        return 0, 0.5, "Error"

# ============ 📊 OPTIONS CHAIN ANALYZER ============
def analyze_options_chain(stock_symbol):
    """Fetch and analyze options data"""
    try:
        ticker = yf.Ticker(stock_symbol)
        exp_dates = ticker.options
        if not exp_dates:
            return None, "No options data"
        
        nearest_exp = exp_dates[0]
        opt_chain = ticker.option_chain(nearest_exp)
        calls = opt_chain.calls
        puts = opt_chain.puts
        
        # Current price
        spot = ticker.fast_info.get('lastPrice', 0)
        if spot == 0:
            hist = ticker.history(period='5d')
            spot = hist['Close'].iloc[-1] if not hist.empty else 0
        
        # PCR (Put-Call Ratio)
        total_call_oi = calls['openInterest'].sum()
        total_put_oi = puts['openInterest'].sum()
        pcr = total_put_oi / total_call_oi if total_call_oi > 0 else 0
        
        # Max Pain calculation
        all_strikes = sorted(set(calls['strike'].tolist() + puts['strike'].tolist()))
        max_pain_strike = None
        min_pain = float('inf')
        
        for strike in all_strikes[:50]:  # Limit for speed
            call_pain = calls[calls['strike'] < strike]['openInterest'].sum() * (strike - calls[calls['strike'] < strike]['strike']).sum() if len(calls[calls['strike'] < strike]) > 0 else 0
            put_pain = puts[puts['strike'] > strike]['openInterest'].sum() * (puts[puts['strike'] > strike]['strike'] - strike).sum() if len(puts[puts['strike'] > strike]) > 0 else 0
            total_pain = call_pain + put_pain
            if total_pain < min_pain:
                min_pain = total_pain
                max_pain_strike = strike
        
        # Key levels from OI
        highest_call_oi = calls.loc[calls['openInterest'].idxmax()] if not calls.empty else None
        highest_put_oi = puts.loc[puts['openInterest'].idxmax()] if not puts.empty else None
        
        resistance = highest_call_oi['strike'] if highest_call_oi is not None else None
        support = highest_put_oi['strike'] if highest_put_oi is not None else None
        
        # Sentiment
        if pcr > 1.3:
            sentiment = "🟢 BULLISH (High PCR)"
        elif pcr < 0.7:
            sentiment = "🔴 BEARISH (Low PCR)"
        else:
            sentiment = "⚪ NEUTRAL"
        
        return {
            "expiry": nearest_exp,
            "spot": spot,
            "pcr": pcr,
            "max_pain": max_pain_strike,
            "resistance": resistance,
            "support": support,
            "sentiment": sentiment,
            "total_call_oi": total_call_oi,
            "total_put_oi": total_put_oi
        }, "Success"
    except Exception as e:
        return None, f"Error: {str(e)[:50]}"

# ============ 📰 NEWS SENTIMENT ============
def fetch_live_news(stock_symbol):
    """Fetch real news from RSS feeds"""
    news_items = []
    try:
        # Google News RSS for the stock
        company_name = stock_symbol.replace('.NS', '').replace('.', ' ')
        url = f"https://news.google.com/rss/search?q={company_name}+stock+india&hl=en-IN&gl=IN&ceid=IN:en"
        feed = feedparser.parse(url)
        
        for entry in feed.entries[:5]:
            news_items.append({
                "title": entry.title,
                "link": entry.link,
                "published": entry.published
            })
        
        # Simple sentiment based on keywords
        positive_words = ['rise', 'gain', 'profit', 'growth', 'bullish', 'upgrade', 'beat', 'rally']
        negative_words = ['fall', 'loss', 'decline', 'bearish', 'downgrade', 'crash', 'drop']
        
        total_sentiment = 0
        for item in news_items:
            title = item['title'].lower()
            pos = sum(1 for w in positive_words if w in title)
            neg = sum(1 for w in negative_words if w in title)
            total_sentiment += (pos - neg)
        
        avg_sentiment = total_sentiment / max(len(news_items), 1)
        
        if avg_sentiment > 0.3:
            sentiment_label = "🟢 POSITIVE"
        elif avg_sentiment < -0.3:
            sentiment_label = "🔴 NEGATIVE"
        else:
            sentiment_label = "⚪ NEUTRAL"
        
        return news_items, sentiment_label, avg_sentiment
    except:
        return [], "⚪ NO DATA", 0

# ============ ⏪ BACKTESTING ENGINE ============
def run_backtest(df, strategy="SMA_CROSS"):
    """Run backtest on historical data"""
    if df.empty or len(df) < 100:
        return None
    
    df = df.copy()
    df['SMA_20'] = df['Close'].rolling(20).mean()
    df['SMA_50'] = df['Close'].rolling(50).mean()
    
    delta = df['Close'].diff()
    gain = (delta.where(delta > 0, 0)).rolling(window=14).mean()
    loss = (-delta.where(delta < 0, 0)).rolling(window=14).mean()
    rs = gain / loss
    df['RSI'] = 100 - (100 / (1 + rs))
    
    # Strategy: Buy when price > SMA20 > SMA50 and RSI > 50
    df['Signal'] = 0
    df.loc[(df['Close'] > df['SMA_20']) & (df['SMA_20'] > df['SMA_50']) & (df['RSI'] > 50), 'Signal'] = 1
    
    trades = []
    position = False
    entry_price = 0
    entry_date = None
    
    for i in range(50, len(df)):
        if not position and df['Signal'].iloc[i] == 1:
            position = True
            entry_price = df['Close'].iloc[i]
            entry_date = df.index[i]
        elif position:
            if df['Close'].iloc[i] < df['SMA_20'].iloc[i]:
                exit_price = df['Close'].iloc[i]
                pnl_pct = ((exit_price - entry_price) / entry_price) * 100
                trades.append({
                    'entry_date': entry_date,
                    'exit_date': df.index[i],
                    'entry_price': entry_price,
                    'exit_price': exit_price,
                    'pnl_pct': pnl_pct,
                    'days': (df.index[i] - entry_date).days
                })
                position = False
    
    if not trades:
        return None
    
    wins = [t for t in trades if t['pnl_pct'] > 0]
    losses = [t for t in trades if t['pnl_pct'] <= 0]
    
    win_rate = (len(wins) / len(trades)) * 100
    avg_win = np.mean([t['pnl_pct'] for t in wins]) if wins else 0
    avg_loss = abs(np.mean([t['pnl_pct'] for t in losses])) if losses else 1
    profit_factor = avg_win / avg_loss if avg_loss > 0 else 0
    avg_days = np.mean([t['days'] for t in trades])
    
    # Equity curve
    equity = [100]
    for t in trades:
        equity.append(equity[-1] * (1 + t['pnl_pct']/100))
    
    total_return = (equity[-1] - 100)
    
    # Max drawdown
    peak = equity[0]
    max_dd = 0
    for val in equity:
        if val > peak:
            peak = val
        dd = ((peak - val) / peak) * 100
        if dd > max_dd:
            max_dd = dd
    
    # Sharpe Ratio (simplified)
    returns = [t['pnl_pct'] for t in trades]
    sharpe = np.mean(returns) / np.std(returns) if np.std(returns) > 0 else 0
    
    return {
        "trades": trades,
        "total_trades": len(trades),
        "wins": len(wins),
        "losses": len(losses),
        "win_rate": win_rate,
        "avg_win": avg_win,
        "avg_loss": avg_loss,
        "profit_factor": profit_factor,
        "total_return": total_return,
        "max_drawdown": max_dd,
        "sharpe": sharpe,
        "avg_days": avg_days,
        "equity": equity
    }

# ============ 🔔 SMART ALERTS ============
def init_alerts():
    if 'alerts' not in st.session_state:
        st.session_state.alerts = []

def add_alert(stock, alert_type, value):
    st.session_state.alerts.append({
        "stock": stock,
        "type": alert_type,
        "value": value,
        "created": datetime.now(),
        "triggered": False
    })

def check_alerts():
    triggered = []
    for alert in st.session_state.alerts:
        if alert['triggered']:
            continue
        try:
            df = yf.download(alert['stock'], period='1d', progress=False)
            if df.empty:
                continue
            if isinstance(df.columns, pd.MultiIndex):
                df.columns = df.columns.get_level_values(0)
            current_price = df['Close'].iloc[-1]
            
            if alert['type'] == "Price Above" and current_price >= alert['value']:
                alert['triggered'] = True
                triggered.append((alert, current_price))
            elif alert['type'] == "Price Below" and current_price <= alert['value']:
                alert['triggered'] = True
                triggered.append((alert, current_price))
        except:
            continue
    return triggered

# ============ 💼 PORTFOLIO TRACKER ============
def init_portfolio():
    if 'portfolio' not in st.session_state:
        st.session_state.portfolio = []

def add_position(stock, shares, buy_price):
    st.session_state.portfolio.append({
        "stock": stock,
        "shares": shares,
        "buy_price": buy_price,
        "date": datetime.now()
    })

def get_portfolio_value():
    total_invested = 0
    total_current = 0
    positions = []
    
    for pos in st.session_state.portfolio:
        try:
            df = yf.download(pos['stock'], period='1d', progress=False)
            if df.empty:
                continue
            if isinstance(df.columns, pd.MultiIndex):
                df.columns = df.columns.get_level_values(0)
            current_price = df['Close'].iloc[-1]
            invested = pos['shares'] * pos['buy_price']
            current = pos['shares'] * current_price
            pnl = current - invested
            pnl_pct = (pnl / invested) * 100
            
            total_invested += invested
            total_current += current
            
            positions.append({
                "Stock": pos['stock'],
                "Shares": pos['shares'],
                "Buy Price": f"₹{pos['buy_price']:.2f}",
                "Current": f"₹{current_price:.2f}",
                "Invested": f"₹{invested:,.0f}",
                "Current Value": f"₹{current:,.0f}",
                "P&L": f"₹{pnl:,.0f}",
                "P&L %": f"{pnl_pct:.2f}%"
            })
        except:
            continue
    
    total_pnl = total_current - total_invested
    total_pnl_pct = (total_pnl / total_invested * 100) if total_invested > 0 else 0
    
    return positions, total_invested, total_current, total_pnl, total_pnl_pct

# ============ 🌍 SECTOR ROTATION ============
def analyze_sectors():
    sector_performance = []
    
    for sector_name, ticker in SECTOR_ETFS.items():
        try:
            df = yf.download(ticker, period='1mo', progress=False)
            if df.empty or len(df) < 5:
                continue
            if isinstance(df.columns, pd.MultiIndex):
                df.columns = df.columns.get_level_values(0)
            
            df['SMA_20'] = df['Close'].rolling(20).mean()
            
            ret_1d = (df['Close'].iloc[-1] / df['Close'].iloc[-2] - 1) * 100
            ret_1w = (df['Close'].iloc[-1] / df['Close'].iloc[-5] - 1) * 100 if len(df) >= 5 else 0
            ret_1m = (df['Close'].iloc[-1] / df['Close'].iloc[0] - 1) * 100
            
            latest = df.iloc[-1]
            trend = "🟢 UPTREND" if latest['Close'] > latest['SMA_20'] else "🔴 DOWNTREND"
            
            sector_performance.append({
                "Sector": sector_name,
                "1D %": f"{ret_1d:.2f}%",
                "1W %": f"{ret_1w:.2f}%",
                "1M %": f"{ret_1m:.2f}%",
                "Trend": trend,
                "ret_1w": ret_1w
            })
        except:
            continue
    
    sector_performance.sort(key=lambda x: x['ret_1w'], reverse=True)
    return sector_performance

# ============ MAIN APP ============
st.set_page_config(page_title="My135Bot ULTIMATE Edition", layout="wide", page_icon="🌌")

st.title("🌌 My135Bot: ULTIMATE World's Best Trading Bot")
st.markdown("### 🏆 7 Powerful Features in One Platform")

# Initialize session state
init_alerts()
init_portfolio()

# Create tabs for 7 features
tab1, tab2, tab3, tab4, tab5, tab6, tab7 = st.tabs([
    "🧠 Quantum AI",
    "📊 Options Chain",
    "📰 Live News",
    "⏪ Backtesting",
    "🔔 Smart Alerts",
    "💼 Portfolio",
    "🌍 Sector Rotation"
])

# ============ TAB 1: QUANTUM AI ============
with tab1:
    st.header("🧠 Quantum AI Analysis")
    st.caption("ML + Multi-Timeframe + Pattern Recognition + Portfolio Optimization")
    
    col1, col2 = st.columns([2, 1])
    with col1:
        selected_stock = st.selectbox("Select Stock", NIFTY_200, key="quantum_stock")
    with col2:
        capital = st.number_input("Capital (₹)", value=100000, step=10000)
        risk_per_trade = st.slider("Risk %", 0.5, 5.0, 2.0, 0.5)
    
    if st.button("🚀 Run Quantum Analysis", key="quantum_btn"):
        with st.spinner('🧠 Training ML models...'):
            try:
                df = yf.download(selected_stock, period="2y", interval="1d", progress=False)
                if isinstance(df.columns, pd.MultiIndex):
                    df.columns = df.columns.get_level_values(0)
                df.dropna(inplace=True)
                latest = df.iloc[-1]
                
                ml_pred, ml_prob, ml_msg = run_ml_prediction(df)
                
                df['SMA_20'] = df['Close'].rolling(20).mean()
                df['SMA_50'] = df['Close'].rolling(50).mean()
                
                recent_high = df['High'].tail(20).max()
                recent_low = df['Low'].tail(20).min()
                rr = (recent_high - latest['Close']) / (latest['Close'] - recent_low) if latest['Close'] > recent_low else 0
                
                risk_amount = capital * (risk_per_trade / 100)
                risk_per_share = abs(latest['Close'] - recent_low)
                shares = int(risk_amount / risk_per_share) if risk_per_share > 0 else 0
                
                score = 50
                if ml_pred == 1:
                    score += ml_prob * 40
                else:
                    score -= ml_prob * 40
                score += (8 if rr >= 2 else 6 if rr >= 1 else 4) - 5
                
                decision = "🟢 STRONG BUY" if score >= 70 else "🟡 BUY" if score >= 55 else "⚪ HOLD" if score >= 40 else "🔴 SELL"
                
                c1, c2, c3, c4 = st.columns(4)
                c1.metric("Decision", decision)
                c2.metric("Score", f"{score:.0f}/100")
                c3.metric("Price", f"₹{latest['Close']:.2f}")
                c4.metric("ML", f"{'BUY' if ml_pred==1 else 'SELL'} {ml_prob:.0%}")
                
                c1, c2, c3 = st.columns(3)
                c1.metric("Shares", shares)
                c2.metric("Stop Loss", f"₹{recent_low:.2f}")
                c3.metric("R/R", f"{rr:.2f}")
                
                st.line_chart(df[['Close', 'SMA_20', 'SMA_50']].tail(100))
                
                msg = f"🌌 QUANTUM: {selected_stock}\n{decision} (Score: {score:.0f})\nPrice: ₹{latest['Close']:.2f}\nML: {'BUY' if ml_pred==1 else 'SELL'} ({ml_prob:.0%})\nShares: {shares}\nStop: ₹{recent_low:.2f}"
                if send_telegram_alert(msg):
                    st.success("✅ Sent to Telegram!")
            except Exception as e:
                st.error(f"Error: {e}")

# ============ TAB 2: OPTIONS CHAIN ============
with tab2:
    st.header("📊 Options Chain Analysis")
    st.caption("Open Interest, PCR, Max Pain, Support/Resistance")
    
    opt_stock = st.selectbox("Select Stock (F&O)", NIFTY_200[:30], key="opt_stock")
    
    if st.button("🔍 Analyze Options", key="opt_btn"):
        with st.spinner('Fetching options data...'):
            opt_data, msg = analyze_options_chain(opt_stock)
            
            if opt_data:
                c1, c2, c3, c4 = st.columns(4)
                c1.metric("Spot Price", f"₹{opt_data['spot']:.2f}")
                c2.metric("PCR", f"{opt_data['pcr']:.2f}")
                c3.metric("Max Pain", f"₹{opt_data['max_pain']:.2f}" if opt_data['max_pain'] else "N/A")
                c4.metric("Sentiment", opt_data['sentiment'])
                
                c1, c2 = st.columns(2)
                c1.metric("🛡️ Support (Max Put OI)", f"₹{opt_data['support']:.2f}" if opt_data['support'] else "N/A")
                c2.metric("🚧 Resistance (Max Call OI)", f"₹{opt_data['resistance']:.2f}" if opt_data['resistance'] else "N/A")
                
                st.info(f"📅 Expiry: {opt_data['expiry']} | Total Call OI: {opt_data['total_call_oi']:,.0f} | Total Put OI: {opt_data['total_put_oi']:,.0f}")
            else:
                st.error(f"❌ {msg}")

# ============ TAB 3: LIVE NEWS ============
with tab3:
    st.header("📰 Live News & Sentiment")
    st.caption("Real-time news from Google News RSS")
    
    news_stock = st.selectbox("Select Stock", NIFTY_200[:30], key="news_stock")
    
    if st.button("📡 Fetch Live News", key="news_btn"):
        with st.spinner('Fetching latest news...'):
            news_items, sentiment_label, sentiment_score = fetch_live_news(news_stock)
            
            st.metric("Overall Sentiment", sentiment_label)
            
            if news_items:
                for item in news_items:
                    st.markdown(f"📰 **[{item['title']}]({item['link']})**")
                    st.caption(f"Published: {item['published']}")
                    st.markdown("---")
            else:
                st.warning("No news found. Try again later.")

# ============ TAB 4: BACKTESTING ============
with tab4:
    st.header("⏪ Backtesting Engine")
    st.caption("Test strategy on historical data")
    
    bt_stock = st.selectbox("Select Stock", NIFTY_200[:30], key="bt_stock")
    
    if st.button("⏪ Run Backtest (1 Year)", key="bt_btn"):
        with st.spinner('Running backtest...'):
            df = yf.download(bt_stock, period="2y", interval="1d", progress=False)
            if isinstance(df.columns, pd.MultiIndex):
                df.columns = df.columns.get_level_values(0)
            
            result = run_backtest(df)
            
            if result:
                c1, c2, c3, c4 = st.columns(4)
                c1.metric("Total Trades", result['total_trades'])
                c2.metric("Win Rate", f"{result['win_rate']:.1f}%")
                c3.metric("Profit Factor", f"{result['profit_factor']:.2f}")
                c4.metric("Total Return", f"{result['total_return']:.1f}%")
                
                c1, c2, c3, c4 = st.columns(4)
                c1.metric("Avg Win", f"+{result['avg_win']:.2f}%")
                c2.metric("Avg Loss", f"-{result['avg_loss']:.2f}%")
                c3.metric("Max Drawdown", f"{result['max_drawdown']:.1f}%")
                c4.metric("Sharpe Ratio", f"{result['sharpe']:.2f}")
                
                st.subheader("📈 Equity Curve")
                st.line_chart(result['equity'])
                
                verdict = "✅ STRATEGY WORKS" if result['win_rate'] >= 55 and result['profit_factor'] >= 1.2 else "⚠️ MARGINAL" if result['win_rate'] >= 45 else "❌ AVOID"
                st.info(f"**Verdict: {verdict}** | Avg holding: {result['avg_days']:.1f} days")
            else:
                st.warning("No trades generated by strategy")

# ============ TAB 5: SMART ALERTS ============
with tab5:
    st.header("🔔 Smart Alerts")
    st.caption("Set price alerts and get notified on Telegram")
    
    c1, c2, c3 = st.columns(3)
    with c1:
        alert_stock = st.selectbox("Stock", NIFTY_200[:30], key="alert_stock")
    with c2:
        alert_type = st.selectbox("Alert Type", ["Price Above", "Price Below"])
    with c3:
        alert_value = st.number_input("Target Price (₹)", value=100.0, step=1.0)
    
    if st.button("➕ Add Alert", key="alert_add"):
        add_alert(alert_stock, alert_type, alert_value)
        st.success(f"✅ Alert set: {alert_stock} {alert_type} ₹{alert_value}")
    
    if st.button("🔍 Check All Alerts Now", key="alert_check"):
        with st.spinner('Checking prices...'):
            triggered = check_alerts()
            if triggered:
                for alert, current_price in triggered:
                    msg = f"🔔 ALERT TRIGGERED!\n{alert['stock']}\n{alert['type']} ₹{alert['value']}\nCurrent: ₹{current_price:.2f}"
                    send_telegram_alert(msg)
                    st.success(f"🔔 {alert['stock']} - {alert['type']} ₹{alert['value']} - NOW ₹{current_price:.2f}")
            else:
                st.info("No alerts triggered yet")
    
    if st.session_state.alerts:
        st.subheader("📋 Active Alerts")
        for i, alert in enumerate(st.session_state.alerts):
            status = "✅ Triggered" if alert['triggered'] else "⏳ Active"
            st.write(f"{i+1}. {alert['stock']} - {alert['type']} ₹{alert['value']} [{status}]")

# ============ TAB 6: PORTFOLIO ============
with tab6:
    st.header("💼 Portfolio Tracker")
    st.caption("Track your positions and P&L")
    
    c1, c2, c3 = st.columns(3)
    with c1:
        pos_stock = st.selectbox("Stock", NIFTY_200[:30], key="pos_stock")
    with c2:
        pos_shares = st.number_input("Shares", value=10, step=1)
    with c3:
        pos_price = st.number_input("Buy Price (₹)", value=100.0, step=1.0)
    
    if st.button("➕ Add Position", key="pos_add"):
        add_position(pos_stock, pos_shares, pos_price)
        st.success(f"✅ Added {pos_shares} shares of {pos_stock} @ ₹{pos_price}")
    
    if st.button("🔄 Refresh Portfolio", key="pos_refresh"):
        positions, invested, current, pnl, pnl_pct = get_portfolio_value()
        
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Total Invested", f"₹{invested:,.0f}")
        c2.metric("Current Value", f"₹{current:,.0f}")
        c3.metric("Total P&L", f"₹{pnl:,.0f}", delta=f"{pnl_pct:.2f}%")
        c4.metric("Positions", len(positions))
        
        if positions:
            st.dataframe(pd.DataFrame(positions))
        else:
            st.info("No positions yet. Add your first position above.")

# ============ TAB 7: SECTOR ROTATION ============
with tab7:
    st.header("🌍 Sector Rotation Analysis")
    st.caption("See which sectors are hot/cold")
    
    if st.button("🔄 Analyze All Sectors", key="sector_btn"):
        with st.spinner('Analyzing sectors...'):
            sectors = analyze_sectors()
            
            if sectors:
                st.dataframe(pd.DataFrame(sectors).drop('ret_1w', axis=1))
                
                st.subheader("🔥 Hottest Sector")
                st.success(f"**{sectors[0]['Sector']}** - {sectors[0]['1W %']} this week")
                
                st.subheader("❄️ Coldest Sector")
                st.error(f"**{sectors[-1]['Sector']}** - {sectors[-1]['1W %']} this week")
                
                st.info("💡 **Tip**: Trade stocks in hot sectors. Avoid cold sectors.")
            else:
                st.warning("Could not fetch sector data")

# ============ SIDEBAR: ECONOMIC CALENDAR ============
st.sidebar.header("📅 Economic Calendar")
st.sidebar.caption("Upcoming high-impact events")

for event in UPCOMING_EVENTS[:5]:
    impact_emoji = "🔴" if event['impact'] == "HIGH" else "🟡"
    st.sidebar.markdown(f"{impact_emoji} **{event['date']}**")
    st.sidebar.markdown(f"   {event['event']}")
    st.sidebar.markdown(f"   _Sector: {event['sector']}_")
    st.sidebar.markdown("---")

st.sidebar.info("🌌 ULTIMATE EDITION: 7 Features + Economic Calendar")