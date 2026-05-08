import os
from flask import Flask, render_template
import MetaTrader5 as mt5
import pandas as pd

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
template_dir = os.path.join(BASE_DIR, "..", "templates")

app = Flask(__name__, template_folder=template_dir)

# CONNECT MT5
if not mt5.initialize():
    print("❌ MT5 initialization failed")
else:
    print("✅ MT5 Connected")


# =========================
# GET OHLC DATA
# =========================
def get_ohlc_data():
    mt5.symbol_select("XAUUSD", True)

    rates = mt5.copy_rates_from_pos("XAUUSD", mt5.TIMEFRAME_M5, 0, 100)

    if rates is None or len(rates) == 0:
        print("❌ NO MT5 DATA")
        return []

    df = pd.DataFrame(rates)

    data = []
    for _, row in df.iterrows():
        data.append({
            "time": int(row['time']),  # ✅ correct (seconds)
            "open": float(row['open']),
            "high": float(row['high']),
            "low": float(row['low']),
            "close": float(row['close'])
        })

    print("✅ FIRST CANDLE:", data[0])
    return data 


# =========================
# DASHBOARD
# =========================
@app.route('/')
def dashboard():
    account = mt5.account_info()

    if account is None:
        return "❌ MT5 not connected"

    balance = round(account.balance, 2)
    equity = round(account.equity, 2)

    positions = mt5.positions_get()

    trade_data = []
    total_profit = 0

    if positions:
        for pos in positions:
            profit = round(pos.profit, 2)
            total_profit += profit

            trade_data.append({
                "symbol": pos.symbol,
                "type": "BUY" if pos.type == 0 else "SELL",
                "volume": pos.volume,
                "profit": profit
            })

    ohlc = get_ohlc_data()

    return render_template(
        "dashboard.html",
        balance=balance,
        equity=equity,
        profit=total_profit,
        trades=len(trade_data),
        positions=trade_data,
        ohlc=ohlc,
        signal="LIVE"
    )


if __name__ == "__main__":
    app.run(debug=True)