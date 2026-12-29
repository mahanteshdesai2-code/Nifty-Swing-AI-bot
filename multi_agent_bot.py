import yfinance as yf
import pandas as pd
import numpy as np
import requests
from datetime import datetime, timedelta

# --- 🤖 CONFIGURATION ---
TELEGRAM_TOKEN = "9143355999:AAEzwVmODMMwru7Y6piQ27pOr3aoq_iUiWs"
CHAT_ID = "9203582309"

# --- 🎯 MULTI-AGENT SYSTEM ---

class Agent:
    def __init__(self, name, role, goal):
        self.name = name
        self.role = role
        self.goal = goal
        self.report = ""
    
    def analyze(self, data):
        pass

# ============ AGENT 1: DATA VALIDATION ============
class DataValidationAgent(Agent):
    def __init__(self):
        super().__init__(
            name="Data Validation Agent",
            role="Data Quality Gatekeeper",
            goal="Ensure all market data is accurate and reliable"
        )
    
    def analyze(self, df, stock_symbol):
        issues = []
        if df.empty:
            return 0, ["❌ No data available"]
        if len(df) < 50:
            return 0, [f"❌ Insufficient data ({len(df)} days)"]
        
        latest = df.iloc[-1]
        prev = df.iloc[-2]
        price_change_pct = abs((latest['Close'] - prev['Close']) / prev['Close']) * 100
        
        if price_change_pct > 20:
            issues.append(f"🚨 PRICE ANOMALY: {price_change_pct:.1f}% change in 1 day")
        
        avg_price_30d = df['Close'].tail(30).mean()
        if latest['Close'] > avg_price_30d * 3 or latest['Close'] < avg_price_30d / 3:
            issues.append(f"🚨 Price anomaly detected")
        
        if issues:
            confidence = 0
        else:
            confidence = 100
        
        self.report = f"🛡️ DATA VALIDATION: {'✅ CLEAN' if not issues else '❌ ISSUES FOUND'}\n"
        if issues:
            self.report += "\n".join(issues)
        
        return confidence, issues

# ============ AGENT 2: TECHNICAL ANALYST ============
class TechnicalAnalystAgent(Agent):
    def __init__(self):
        super().__init__(
            name="Technical Analyst",
            role="Technical Analysis Specialist",
            goal="Identify trend and momentum using indicators"
        )
    
    def analyze(self, df):
        # Calculate indicators FIRST
        df['SMA_20'] = df['Close'].rolling(20).mean()
        df['SMA_50'] = df['Close'].rolling(50).mean()
        
        delta = df['Close'].diff()
        gain = (delta.where(delta > 0, 0)).rolling(window=14).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(window=14).mean()
        rs = gain / loss
        df['RSI'] = 100 - (100 / (1 + rs))
        
        # NOW access latest row (after columns are created)
        latest = df.iloc[-1]
        latest_rsi = df['RSI'].iloc[-1]
        
        trend = "BULLISH" if latest['Close'] > latest['SMA_20'] > latest['SMA_50'] else "BEARISH" if latest['Close'] < latest['SMA_20'] < latest['SMA_50'] else "NEUTRAL"
        momentum = "STRONG" if latest_rsi > 60 else "WEAK" if latest_rsi < 40 else "MODERATE"
        
        confidence = 70 if trend == "BULLISH" and momentum == "STRONG" else 50 if trend == "NEUTRAL" else 30
        
        self.report = f"""📊 TECHNICAL ANALYSIS:
• Trend: {trend} | Momentum: {momentum}
• RSI: {latest_rsi:.1f} | Price vs SMA20: {'Above' if latest['Close'] > latest['SMA_20'] else 'Below'}
• Confidence: {confidence}%"""
        return confidence

# ============ AGENT 3: MARKET REGIME ============
class MarketRegimeAgent(Agent):
    def __init__(self):
        super().__init__(
            name="Market Regime Detector",
            role="Market Environment Analyst",
            goal="Determine if market is trending, ranging, or volatile"
        )
    
    def analyze(self, df):
        nifty = yf.download("^NSEI", period="3mo", interval="1d", progress=False)
        if nifty.empty:
            self.report = "⚠️ Could not fetch NIFTY data"
            return 50
        
        if isinstance(nifty.columns, pd.MultiIndex):
            nifty.columns = nifty.columns.get_level_values(0)
        
        nifty['SMA_200'] = nifty['Close'].rolling(200).mean()
        latest_nifty = nifty.iloc[-1]
        returns = nifty['Close'].pct_change()
        volatility = returns.std() * np.sqrt(252) * 100
        
        if latest_nifty['Close'] > latest_nifty['SMA_200']:
            regime = "BULL MARKET"
            confidence = 75
        elif latest_nifty['Close'] < latest_nifty['SMA_200']:
            regime = "BEAR MARKET"
            confidence = 75
        else:
            regime = "SIDEWAYS"
            confidence = 50
        
        if volatility > 25:
            regime += " (HIGH VOLATILITY)"
            confidence -= 10
        
        self.report = f"""🌍 MARKET REGIME:
• Regime: {regime}
• NIFTY vs 200 SMA: {'Above' if latest_nifty['Close'] > latest_nifty['SMA_200'] else 'Below'}
• Volatility: {volatility:.1f}%
• Confidence: {confidence}%"""
        return confidence

# ============ AGENT 4: RISK MANAGER ============
class RiskManagerAgent(Agent):
    def __init__(self):
        super().__init__(
            name="Risk Manager",
            role="Risk Assessment Specialist",
            goal="Calculate risk-reward and veto dangerous trades"
        )
    
    def analyze(self, df):
        latest = df.iloc[-1]
        recent_high = df['High'].tail(20).max()
        recent_low = df['Low'].tail(20).min()
        
        potential_reward = recent_high - latest['Close']
        potential_risk = latest['Close'] - recent_low
        
        if potential_risk > 0:
            risk_reward = potential_reward / potential_risk
        else:
            risk_reward = 0
        
        if risk_reward >= 2:
            risk_level = "LOW RISK"
            confidence = 80
        elif risk_reward >= 1:
            risk_level = "MODERATE RISK"
            confidence = 60
        else:
            risk_level = "HIGH RISK"
            confidence = 30
        
        veto = "NO" if risk_reward >= 1.5 else "YES"
        
        self.report = f"""⚖️ RISK MANAGEMENT:
• Risk-Reward: {risk_reward:.2f}
• Risk Level: {risk_level}
• Veto: {veto}
• Confidence: {confidence}%"""
        return confidence if veto == "NO" else 0

# ============ 🆕 AGENT 5: VOLUME & ORDER-FLOW ANALYST ============
class VolumeOrderFlowAgent(Agent):
    def __init__(self):
        super().__init__(
            name="Volume & Order-Flow Analyst",
            role="Institutional Activity Detector",
            goal="Detect smart money through volume patterns and order flow"
        )
    
    def analyze(self, df):
        latest = df.iloc[-1]
        
        # 1. Volume Ratio
        df['Vol_SMA_20'] = df['Volume'].rolling(20).mean()
        vol_ratio = latest['Volume'] / df['Vol_SMA_20'].iloc[-1] if df['Vol_SMA_20'].iloc[-1] > 0 else 1
        
        # 2. On-Balance Volume (OBV) - Tracks accumulation/distribution
        obv = [0]
        for i in range(1, len(df)):
            if df['Close'].iloc[i] > df['Close'].iloc[i-1]:
                obv.append(obv[-1] + df['Volume'].iloc[i])
            elif df['Close'].iloc[i] < df['Close'].iloc[i-1]:
                obv.append(obv[-1] - df['Volume'].iloc[i])
            else:
                obv.append(obv[-1])
        df['OBV'] = obv
        df['OBV_SMA'] = df['OBV'].rolling(20).mean()
        
        obv_trend = "ACCUMULATION" if df['OBV'].iloc[-1] > df['OBV_SMA'].iloc[-1] else "DISTRIBUTION"
        
        # 3. Volume Price Trend (VPT)
        df['VPT'] = (df['Volume'] * df['Close'].pct_change()).cumsum()
        vpt_signal = "BULLISH" if df['VPT'].iloc[-1] > df['VPT'].iloc[-5] else "BEARISH"
        
        # 4. VWAP (Volume Weighted Average Price) - Last 20 days
        df['VWAP'] = (df['Close'] * df['Volume']).rolling(20).sum() / df['Volume'].rolling(20).sum()
        price_vs_vwap = "ABOVE" if latest['Close'] > df['VWAP'].iloc[-1] else "BELOW"
        
        # 5. Volume Spike Detection
        volume_spike = "YES" if vol_ratio > 2 else "NO"
        
        # Confidence scoring
        confidence = 50
        if vol_ratio > 1.5 and obv_trend == "ACCUMULATION":
            confidence += 25
        if price_vs_vwap == "ABOVE":
            confidence += 15
        if volume_spike == "YES":
            confidence += 10
        if vpt_signal == "BEARISH":
            confidence -= 20
        
        confidence = max(0, min(100, confidence))
        
        self.report = f"""📊 VOLUME & ORDER-FLOW:
• Volume Ratio: {vol_ratio:.2f}x Avg | Spike: {volume_spike}
• OBV Trend: {obv_trend}
• VWAP Position: {price_vs_vwap}
• Volume-Price Trend: {vpt_signal}
• Smart Money Signal: {'🟢 BUYING' if confidence >= 70 else '🔴 SELLING' if confidence <= 40 else '⚪ NEUTRAL'}
• Confidence: {confidence}%"""
        return confidence

# ============ 🆕 AGENT 6: OPTIONS/VOLATILITY ANALYST ============
class VolatilityAnalystAgent(Agent):
    def __init__(self):
        super().__init__(
            name="Options & Volatility Analyst",
            role="Volatility & Derivatives Specialist",
            goal="Analyze volatility regime as predictive signal for price moves"
        )
    
    def analyze(self, df):
        latest = df.iloc[-1]
        
        # 1. Historical Volatility (20-day)
        returns = df['Close'].pct_change()
        hv_20 = returns.rolling(20).std() * np.sqrt(252) * 100
        
        # 2. ATR (Average True Range) - Volatility measure
        high_low = df['High'] - df['Low']
        high_close = np.abs(df['High'] - df['Close'].shift())
        low_close = np.abs(df['Low'] - df['Close'].shift())
        tr = pd.concat([high_low, high_close, low_close], axis=1).max(axis=1)
        df['ATR'] = tr.rolling(14).mean()
        df['ATR_PCT'] = (df['ATR'] / df['Close']) * 100
        
        # 3. Bollinger Band Width (Volatility Squeeze)
        df['BB_middle'] = df['Close'].rolling(20).mean()
        bb_std = df['Close'].rolling(20).std()
        df['BB_upper'] = df['BB_middle'] + (bb_std * 2)
        df['BB_lower'] = df['BB_middle'] - (bb_std * 2)
        df['BB_width'] = (df['BB_upper'] - df['BB_lower']) / df['BB_middle'] * 100
        
        # 4. Volatility Percentile (Is current vol high or low vs history?)
        hv_percentile = (hv_20.rank(pct=True) * 100).iloc[-1]
        
        # 5. Volatility Regime Detection
        avg_hv = hv_20.mean()
        current_hv = hv_20.iloc[-1]
        
        if current_hv < avg_hv * 0.7:
            vol_regime = "LOW VOLATILITY (SQUEEZE)"
            outlook = "⚡ BREAKOUT IMMINENT"
            confidence = 75
        elif current_hv > avg_hv * 1.3:
            vol_regime = "HIGH VOLATILITY"
            outlook = "⚠️ CAUTION - Risk elevated"
            confidence = 40
        else:
            vol_regime = "NORMAL VOLATILITY"
            outlook = "📊 Standard conditions"
            confidence = 60
        
        # 6. Volatility Cone (Is vol at extremes?)
        vol_extreme = "YES" if hv_percentile > 80 or hv_percentile < 20 else "NO"
        
        self.report = f"""📈 VOLATILITY & OPTIONS ANALYSIS:
• Historical Volatility (20d): {current_hv:.1f}%
• Volatility Percentile: {hv_percentile:.0f}%
• Volatility Regime: {vol_regime}
• ATR: {df['ATR_PCT'].iloc[-1]:.2f}% of price
• BB Width: {df['BB_width'].iloc[-1]:.2f}%
• Vol Extreme: {vol_extreme}
• Outlook: {outlook}
• Confidence: {confidence}%"""
        return confidence

# ============ 🆕 AGENT 7: BACKTESTING ENGINE ============
class BacktestingEngine(Agent):
    def __init__(self):
        super().__init__(
            name="Backtesting Engine",
            role="Strategy Validator",
            goal="Test strategy on historical data to prove it works"
        )
    
    def analyze(self, df):
        # Strategy: Buy when price > SMA20 > SMA50 and RSI > 50
        df['SMA_20'] = df['Close'].rolling(20).mean()
        df['SMA_50'] = df['Close'].rolling(50).mean()
        
        delta = df['Close'].diff()
        gain = (delta.where(delta > 0, 0)).rolling(window=14).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(window=14).mean()
        rs = gain / loss
        df['RSI'] = 100 - (100 / (1 + rs))
        
        # Generate signals
        df['Signal'] = 0
        df.loc[(df['Close'] > df['SMA_20']) & 
               (df['SMA_20'] > df['SMA_50']) & 
               (df['RSI'] > 50), 'Signal'] = 1  # Buy signal
        
        # Simulate trades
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
                # Exit when price drops below SMA 20
                if df['Close'].iloc[i] < df['SMA_20'].iloc[i]:
                    exit_price = df['Close'].iloc[i]
                    pnl_pct = ((exit_price - entry_price) / entry_price) * 100
                    trades.append({
                        'entry_date': entry_date,
                        'entry_price': entry_price,
                        'exit_price': exit_price,
                        'pnl_pct': pnl_pct
                    })
                    position = False
        
        # Calculate metrics
        if len(trades) == 0:
            self.report = "⏪ BACKTEST: No trades triggered in historical data"
            return 50
        
        wins = [t for t in trades if t['pnl_pct'] > 0]
        losses = [t for t in trades if t['pnl_pct'] <= 0]
        
        win_rate = (len(wins) / len(trades)) * 100
        avg_win = np.mean([t['pnl_pct'] for t in wins]) if wins else 0
        avg_loss = abs(np.mean([t['pnl_pct'] for t in losses])) if losses else 1
        profit_factor = avg_win / avg_loss if avg_loss > 0 else 0
        
        # Max drawdown
        cumulative_returns = []
        capital = 100
        for t in trades:
            capital *= (1 + t['pnl_pct']/100)
            cumulative_returns.append(capital)
        
        peak = cumulative_returns[0]
        max_drawdown = 0
        for val in cumulative_returns:
            if val > peak:
                peak = val
            drawdown = ((peak - val) / peak) * 100
            if drawdown > max_drawdown:
                max_drawdown = drawdown
        
        total_return = ((cumulative_returns[-1] - 100) / 100) * 100
        
        # Confidence based on backtest quality
        confidence = 50
        if win_rate >= 60 and profit_factor >= 1.5:
            confidence = 85
        elif win_rate >= 50 and profit_factor >= 1:
            confidence = 65
        elif win_rate < 40 or profit_factor < 1:
            confidence = 30
        
        self.report = f"""⏪ BACKTEST RESULTS (Last 1 Year):
• Total Trades: {len(trades)}
• Win Rate: {win_rate:.1f}% ({len(wins)}W / {len(losses)}L)
• Avg Win: +{avg_win:.2f}% | Avg Loss: -{avg_loss:.2f}%
• Profit Factor: {profit_factor:.2f}
• Total Return: {total_return:+.2f}%
• Max Drawdown: {max_drawdown:.2f}%
• Strategy Validated: {'✅ YES' if confidence >= 65 else '❌ NO'}
• Confidence: {confidence}%"""
        return confidence

# ============ CIO AGENT ============
class CIOAgent(Agent):
    def __init__(self):
        super().__init__(
            name="Chief Investment Officer",
            role="Decision Maker",
            goal="Aggregate all agent reports and make final decision"
        )
    
    def make_decision(self, stock, reports, confidences):
        avg_confidence = sum(confidences) / len(confidences)
        
        if avg_confidence >= 75:
            decision = "🟢 STRONG BUY"
        elif avg_confidence >= 60:
            decision = "🟡 BUY ON DIPS"
        elif avg_confidence >= 40:
            decision = "⚪ HOLD / WAIT"
        else:
            decision = "🔴 AVOID / SELL"
        
        final_report = f"""
🎓 MULTI-AGENT ANALYSIS: {stock}
{'='*50}

{reports[0]}

{reports[1]}

{reports[2]}

{reports[3]}

{reports[4]}

{reports[5]}

{reports[6]}

{'='*50}
📋 FINAL DECISION: {decision}
📊 Overall Confidence: {avg_confidence:.1f}%
⏰ Analysis Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
"""
        return decision, final_report

# ============ TELEGRAM HELPER ============
def send_telegram_alert(message):
    url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage"
    payload = {'chat_id': CHAT_ID, 'text': message}
    try:
        response = requests.post(url, json=payload)
        return response.status_code == 200
    except:
        return False

# ============ MAIN EXECUTION ============
def run_multi_agent_analysis(stock_symbol):
    print(f"\n🚀 Starting 7-Agent Analysis for {stock_symbol}...\n")
    
    df = yf.download(stock_symbol, period="1y", interval="1d", progress=False)
    if df.empty:
        print("❌ No data available")
        return
    
    if isinstance(df.columns, pd.MultiIndex):
        df.columns = df.columns.get_level_values(0)
    
    df = df.dropna()
    
    # Initialize all 7 agents
    validation_agent = DataValidationAgent()
    tech_agent = TechnicalAnalystAgent()
    regime_agent = MarketRegimeAgent()
    risk_agent = RiskManagerAgent()
    volume_agent = VolumeOrderFlowAgent()
    volatility_agent = VolatilityAnalystAgent()
    backtest_agent = BacktestingEngine()
    cio_agent = CIOAgent()
    
    # STEP 1: Data Validation
    print("🛡️ [1/7] Data Validation Agent...")
    validation_confidence, issues = validation_agent.analyze(df, stock_symbol)
    
    if validation_confidence == 0:
        error_report = f"🚨 ANALYSIS ABORTED: {stock_symbol}\n{validation_agent.report}"
        print(error_report)
        send_telegram_alert(error_report)
        return "DATA ERROR"
    
    # STEP 2-7: Run all analysis agents
    print("📊 [2/7] Technical Analyst...")
    tech_confidence = tech_agent.analyze(df)
    
    print("🌍 [3/7] Market Regime Detector...")
    regime_confidence = regime_agent.analyze(df)
    
    print("⚖️ [4/7] Risk Manager...")
    risk_confidence = risk_agent.analyze(df)
    
    print("📊 [5/7] Volume & Order-Flow Analyst...")
    volume_confidence = volume_agent.analyze(df)
    
    print("📈 [6/7] Volatility Analyst...")
    volatility_confidence = volatility_agent.analyze(df)
    
    print("⏪ [7/7] Backtesting Engine...")
    backtest_confidence = backtest_agent.analyze(df)
    
    # Aggregate all reports
    reports = [
        validation_agent.report,
        tech_agent.report,
        regime_agent.report,
        risk_agent.report,
        volume_agent.report,
        volatility_agent.report,
        backtest_agent.report
    ]
    confidences = [
        validation_confidence,
        tech_confidence,
        regime_confidence,
        risk_confidence,
        volume_confidence,
        volatility_confidence,
        backtest_confidence
    ]
    
    # CIO makes final decision
    print("\n👔 CIO aggregating 7 agent reports...\n")
    decision, final_report = cio_agent.make_decision(stock_symbol, reports, confidences)
    
    print(final_report)
    
    if send_telegram_alert(final_report):
        print("✅ Report sent to Telegram!")
    else:
        print("❌ Failed to send to Telegram")
    
    return decision

# ============ RUN IT ============
# ============ RUN IT ============
if __name__ == "__main__":
    # Top stocks from Nifty 200 (high liquidity & volume)
    nifty_stocks = [
        "RELIANCE.NS", "TCS.NS", "HDFCBANK.NS", "INFY.NS", "ICICIBANK.NS",
        "HINDUNILVR.NS", "ITC.NS", "SBIN.NS", "BHARTIARTL.NS", "KOTAKBANK.NS",
        "LT.NS", "AXISBANK.NS", "ASIANPAINT.NS", "MARUTI.NS", "SUNPHARMA.NS",
        "BAJFINANCE.NS", "TITAN.NS", "ULTRACEMCO.NS", "NESTLEIND.NS", "WIPRO.NS"
    ]
    
    print(f"\n🚀 Analyzing {len(nifty_stocks)} Nifty Stocks...\n")
    
    strong_buys = []
    buys = []
    
    for i, stock in enumerate(nifty_stocks, 1):
        print(f"[{i}/{len(nifty_stocks)}] Analyzing {stock}...")
        try:
            decision = run_multi_agent_analysis(stock)
            
            if decision == "🟢 STRONG BUY":
                strong_buys.append(stock)
            elif decision == "🟡 BUY ON DIPS":
                buys.append(stock)
            
            # Small delay to avoid API rate limits
            import time
            time.sleep(2)
            
        except Exception as e:
            print(f"❌ Error analyzing {stock}: {str(e)}")
            continue
    
    # Send summary report
    summary = f"""
📊 NIFTY 200 SCAN SUMMARY
{'='*50}
⏰ Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
Total Stocks Scanned: {len(nifty_stocks)}

🟢 STRONG BUYS ({len(strong_buys)}):
{chr(10).join(strong_buys) if strong_buys else 'None'}

🟡 BUY ON DIPS ({len(buys)}):
{chr(10).join(buys) if buys else 'None'}

{'='*50}
"""
    
    print(summary)
    send_telegram_alert(summary)
    print("✅ Summary sent to Telegram!")