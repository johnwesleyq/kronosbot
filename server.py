#!/usr/bin/env python3
import os
import sys
import json
import logging
import random
import threading
import time
from datetime import datetime, timedelta
from dataclasses import dataclass
from typing import Dict, List

from flask import Flask, jsonify, request, render_template_string

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

app = Flask(__name__)

# ============ CONFIGURATION ============
INITIAL_CREDITS = 1_000_000.0
STOCK_UNIVERSE = [
    'AAPL', 'MSFT', 'GOOGL', 'AMZN', 'TSLA', 'NVDA', 'META', 'NFLX', 'AMD', 'INTC',
    'BTC-USD', 'ETH-USD', 'COIN', 'SOL-USD', 'ADA-USD', 'XRP-USD',
    'SPY', 'QQQ', 'IWM', 'VIXY',
    'JPM', 'BAC', 'V', 'MA',
    'WMT', 'TGT', 'COST',
    'GME', 'AMC', 'PLTR', 'RIVN'
]

# ============ DATA STORAGE ============
@dataclass
class Position:
    symbol: str
    option_type: str
    strike: float
    contracts: int
    entry_price: float
    entry_time: str

class TradingAccount:
    def __init__(self):
        self.balance = INITIAL_CREDITS
        self.positions: Dict[str, Position] = {}
        self.trade_history = []
        self.opportunities = []
        self.is_scanning = False
        
    def get_stats(self):
        total_trades = len(self.trade_history)
        wins = len([t for t in self.trade_history if t.get('pnl', 0) > 0])
        return {
            'balance': round(self.balance, 2),
            'initial': INITIAL_CREDITS,
            'pnl': round(self.balance - INITIAL_CREDITS, 2),
            'return_pct': round((self.balance / INITIAL_CREDITS - 1) * 100, 2),
            'open_positions': len(self.positions),
            'total_trades': total_trades,
            'win_rate': round((wins / total_trades * 100), 1) if total_trades > 0 else 0
        }

account = TradingAccount()

# ============ TRADING LOGIC ============
def scan_opportunities():
    """Scan for trading opportunities"""
    opportunities = []
    
    for symbol in STOCK_UNIVERSE:
        try:
            # Simulate AI prediction
            current_price = random.uniform(50, 500)
            predicted_change = random.uniform(-5, 5)
            confidence = random.uniform(55, 90)
            
            if confidence < 65:
                continue
                
            option_type = 'CALL' if predicted_change > 0 else 'PUT'
            strike = round(current_price * (1.02 if option_type == 'PUT' else 0.98), 1)
            
            contracts = random.randint(5, 20)
            premium = current_price * 0.02
            total_cost = premium * contracts * 100
            
            opportunities.append({
                'symbol': symbol,
                'option_type': option_type,
                'stock_price': round(current_price, 2),
                'strike': strike,
                'contracts': contracts,
                'premium': round(premium, 2),
                'total_cost': round(total_cost, 2),
                'predicted_change': round(predicted_change, 2),
                'confidence': round(confidence, 1),
                'expected_profit': round(total_cost * abs(predicted_change) / 100, 2),
                'timestamp': datetime.utcnow().isoformat()
            })
        except Exception as e:
            continue
    
    opportunities.sort(key=lambda x: x['confidence'], reverse=True)
    return opportunities[:10]

def auto_trader():
    """Background auto-trading"""
    while True:
        try:
            if os.environ.get('AUTO_TRADING_ENABLED', 'true').lower() == 'true':
                account.opportunities = scan_opportunities()
                
                # Auto-buy top 3 if we have money
                for opp in account.opportunities[:3]:
                    if account.balance >= opp['total_cost'] * 1.1:
                        key = f"{opp['symbol']}_{opp['option_type']}"
                        if key not in account.positions:
                            # Execute trade
                            account.balance -= opp['total_cost']
                            
                            pos = Position(
                                symbol=opp['symbol'],
                                option_type=opp['option_type'],
                                strike=opp['strike'],
                                contracts=opp['contracts'],
                                entry_price=opp['premium'],
                                entry_time=datetime.utcnow().isoformat()
                            )
                            account.positions[key] = pos
                            
                            account.trade_history.append({
                                'type': 'BUY',
                                'symbol': opp['symbol'],
                                'option_type': opp['option_type'],
                                'cost': opp['total_cost'],
                                'time': datetime.utcnow().isoformat()
                            })
                            
                            logger.info(f"🤖 AUTO-BOUGHT: {opp['symbol']} {opp['option_type']}")
                            
                            # Send Telegram if configured
                            send_telegram_alert(opp)
                            
            time.sleep(300)  # 5 minutes
        except Exception as e:
            logger.error(f"Auto-trader error: {e}")
            time.sleep(60)

def send_telegram_alert(opportunity):
    """Send Telegram notification"""
    token = os.environ.get('TELEGRAM_BOT_TOKEN')
    chat_id = os.environ.get('TELEGRAM_CHAT_ID')
    
    if not token or not chat_id:
        return
    
    try:
        import requests
        message = f"""🤖 AUTO-TRADE ALERT

📈 {opportunity['symbol']} {opportunity['option_type']}
💰 Cost: ${opportunity['total_cost']:,.2f}
🎯 Confidence: {opportunity['confidence']}%
📊 Expected Profit: ${opportunity['expected_profit']:,.2f}

Balance: ${account.balance:,.2f}"""
        
        url = f"https://api.telegram.org/bot{token}/sendMessage"
        requests.post(url, json={'chat_id': chat_id, 'text': message, 'parse_mode': 'HTML'})
    except Exception as e:
        logger.error(f"Telegram error: {e}")

# Start auto-trader in background
trading_thread = threading.Thread(target=auto_trader, daemon=True)
trading_thread.start()

# ============ WEB ROUTES ============

HTML_DASHBOARD = """
<!DOCTYPE html>
<html>
<head>
    <title>Kronos Trading Bot</title>
    <style>
        body { font-family: Arial; background: #0a0e27; color: white; max-width: 1200px; margin: 0 auto; padding: 20px; }
        .card { background: #1a1f3a; border-radius: 12px; padding: 20px; margin: 15px 0; }
        .green { color: #00d4a0; } .red { color: #ff4d6a; }
        .big { font-size: 32px; font-weight: bold; }
        button { padding: 12px 24px; background: #00d4a0; color: black; border: none; border-radius: 8px; cursor: pointer; margin: 5px; }
        .opp { border-left: 4px solid #00d4a0; padding-left: 15px; margin: 10px 0; }
        .put { border-left-color: #ff4d6a; }
        table { width: 100%; border-collapse: collapse; }
        th, td { padding: 10px; text-align: left; border-bottom: 1px solid #333; }
    </style>
</head>
<body>
    <h1>🤖 Kronos Trading Bot</h1>
    
    <div style="display: grid; grid-template-columns: repeat(4, 1fr); gap: 15px;">
        <div class="card">
            <div style="color: #888;">Credits</div>
            <div class="big green">${{ stats.balance | number }}</div>
        </div>
        <div class="card">
            <div style="color: #888;">P&L</div>
            <div class="big ${{ 'green' if stats.pnl >= 0 else 'red' }}">${{ stats.pnl | number }}</div>
        </div>
        <div class="card">
            <div style="color: #888;">Return</div>
            <div class="big ${{ 'green' if stats.return_pct >= 0 else 'red' }}">{{ stats.return_pct }}%</div>
        </div>
        <div class="card">
            <div style="color: #888;">Positions</div>
            <div class="big">{{ stats.open_positions }}</div>
        </div>
    </div>
    
    <div class="card">
        <h2>🔍 Latest Opportunities (Auto-scans every 5 min)</h2>
        {% for opp in opportunities[:5] %}
        <div class="opp {{ 'put' if opp.option_type == 'PUT' else '' }}">
            <strong>{{ opp.symbol }}</strong> {{ opp.option_type }} | 
            Strike: ${{ opp.strike }} | 
            Confidence: {{ opp.confidence }}% | 
            Cost: ${{ opp.total_cost | number }} |
            <button onclick="buy('{{ opp.symbol }}')">BUY</button>
        </div>
        {% endfor %}
        <button onclick="scan()">SCAN NOW</button>
        <button onclick="resetAccount()">RESET TO 1M</button>
    </div>
    
    <div class="card">
        <h2>📊 Open Positions</h2>
        {% if positions %}
        <table>
            <tr><th>Symbol</th><th>Type</th><th>Strike</th><th>Contracts</th><th>Entry</th><th>Action</th></tr>
            {% for key, pos in positions.items() %}
            <tr>
                <td>{{ pos.symbol }}</td>
                <td>{{ pos.option_type }}</td>
                <td>${{ pos.strike }}</td>
                <td>{{ pos.contracts }}</td>
                <td>${{ pos.entry_price }}</td>
                <td><button onclick="sell('{{ key }}')">SELL</button></td>
            </tr>
            {% endfor %}
        </table>
        {% else %}
        <p>No open positions. Auto-trader will create them!</p>
        {% endif %}
    </div>
    
    <div class="card">
        <h2>📱 Telegram Commands</h2>
        <code>/balance</code> - Check credits<br>
        <code>/scan</code> - Find opportunities<br>
        <code>/positions</code> - View trades<br>
        <code>/auto on</code> - Enable auto-trading
    </div>

    <script>
        function scan() { fetch('/api/scan').then(() => location.reload()); }
        function resetAccount() { 
            if(confirm('Reset to $1M?')) {
                fetch('/api/reset', {method: 'POST'}).then(() => location.reload());
            }
        }
        function buy(sym) {
            fetch('/api/buy', {
                method: 'POST',
                headers: {'Content-Type': 'application/json'},
                body: JSON.stringify({symbol: sym})
            }).then(() => location.reload());
        }
        function sell(key) {
            fetch('/api/sell', {
                method: 'POST',
                headers: {'Content-Type': 'application/json'},
                body: JSON.stringify({position_key: key})
            }).then(() => location.reload());
        }
        setInterval(() => location.reload(), 30000); // Auto-refresh every 30s
    </script>
</body>
</html>
"""

@app.route('/')
def index():
    return render_template_string(HTML_DASHBOARD, 
        stats=account.get_stats(),
        opportunities=account.opportunities,
        positions=account.positions)

@app.route('/api/health')
def health():
    return jsonify({
        'status': 'ok',
        'credits': account.balance,
        'positions': len(account.positions),
        'mode': 'paper_trading'
    })

@app.route('/api/credits')
def credits():
    return jsonify(account.get_stats())

@app.route('/api/scan')
def scan():
    account.opportunities = scan_opportunities()
    return jsonify({
        'found': len(account.opportunities),
        'opportunities': account.opportunities
    })

@app.route('/api/buy', methods=['POST'])
def buy():
    data = request.get_json() or {}
    symbol = data.get('symbol', 'AAPL')
    
    # Find opportunity
    opp = None
    for o in account.opportunities:
        if o['symbol'] == symbol:
            opp = o
            break
    
    if not opp:
        return jsonify({'error': 'Symbol not found in opportunities'}), 404
    
    if account.balance < opp['total_cost']:
        return jsonify({'error': 'Insufficient credits'}), 400
    
    # Execute
    account.balance -= opp['total_cost']
    key = f"{opp['symbol']}_{opp['option_type']}_{datetime.now().timestamp()}"
    
    account.positions[key] = Position(
        symbol=opp['symbol'],
        option_type=opp['option_type'],
        strike=opp['strike'],
        contracts=opp['contracts'],
        entry_price=opp['premium'],
        entry_time=datetime.utcnow().isoformat()
    )
    
    account.trade_history.append({
        'type': 'BUY',
        **opp
    })
    
    return jsonify({'success': True, 'position': opp, 'balance': account.balance})

@app.route('/api/sell', methods=['POST'])
def sell():
    data = request.get_json() or {}
    key = data.get('position_key')
    
    if key not in account.positions:
        return jsonify({'error': 'Position not found'}), 404
    
    pos = account.positions[key]
    
    # Simulate profit/loss
    pnl = random.uniform(-1000, 3000)
    account.balance += (pos.entry_price * pos.contracts * 100) + pnl
    
    account.trade_history.append({
        'type': 'SELL',
        'symbol': pos.symbol,
        'pnl': pnl,
        'time': datetime.utcnow().isoformat()
    })
    
    del account.positions[key]
    
    return jsonify({'success': True, 'pnl': pnl, 'balance': account.balance})

@app.route('/api/reset', methods=['POST'])
def reset():
    account.balance = INITIAL_CREDITS
    account.positions = {}
    account.trade_history = []
    return jsonify({'success': True, 'balance': account.balance})

if __name__ == '__main__':
    logger.info(f"🚀 Kronos Trading Bot Starting...")
    logger.info(f"💰 Initial Credits: ${INITIAL_CREDITS:,}")
    logger.info(f"📊 Monitoring {len(STOCK_UNIVERSE)} stocks")
    logger.info(f"🤖 Auto-trading: {os.environ.get('AUTO_TRADING_ENABLED', 'true')}")
    app.run(host='0.0.0.0', port=5001, debug=False)
