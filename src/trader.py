import pickle
import pandas as pd
import numpy as np
import MetaTrader5 as mt5
import time
import os

from openpyxl import load_workbook
from openpyxl.styles import PatternFill
from openpyxl.formatting.rule import CellIsRule

from src.mt5_connector import get_data, place_trade, connect_mt5
from src.preprocessing import preprocess_data
from src.model import get_signal, create_features
from src.trading import calculate_sl_tp
from datetime import datetime


# =========================
# SETTINGS
# =========================
SYMBOL = "XAUUSD"
COOLDOWN_SECONDS = 60
last_trade_time = 0

MAX_TRADES = 3
MAX_TOTAL_RISK = 2


# =========================
# MARKET CHECK
# =========================
def is_market_open():
    return datetime.utcnow().weekday() < 5


# =========================
# SNIPER ENTRY
# =========================
def sniper_entry_filter(row, signal, confidence):

    if confidence < 0.45:
        return False

    if signal == 1 and row['ema_20'] < row['ema_50']:
        return False

    if signal == -1 and row['ema_20'] > row['ema_50']:
        return False

    return True


# =========================
# LOT CALCULATION
# =========================
def calculate_lot(balance, sl_points, risk_percent=0.5):

    if sl_points <= 0:
        return 0.01

    risk_amount = balance * (risk_percent / 100)

    lot = risk_amount / (sl_points * 10)
    lot = max(0.01, min(lot, 0.03))

    return round(lot, 2)


# =========================
# TOTAL RISK
# =========================
def get_total_risk():

    positions = mt5.positions_get(symbol=SYMBOL)

    if positions is None:
        return 0

    total_risk = 0

    for pos in positions:
        if pos.sl > 0:
            total_risk += abs(pos.price_open - pos.sl) * pos.volume

    return total_risk


# =========================
# MAIN BOT
# =========================
def run_trading_bot():

    global last_trade_time

    if not connect_mt5():
        return

    if not is_market_open():
        print("❌ Market closed")
        return

    if mt5.positions_total() >= MAX_TRADES:
        print("Max trades reached")
        return

    current_risk = get_total_risk()
    print(f"Current risk: {current_risk:.2f}")

    if current_risk >= MAX_TOTAL_RISK:
        print("Max risk reached")
        return

    if time.time() - last_trade_time < COOLDOWN_SECONDS:
        return

    # =========================
    # LOAD MODEL
    # =========================
    with open("models/trading_model.pkl", "rb") as f:
        model_data = pickle.load(f)

    model = model_data["model"]
    features = model_data["features"]

    # =========================
    # GET DATA
    # =========================
    data = get_data()
    if data is None:
        print("No data")
        return

    df = pd.DataFrame(data)

    df = preprocess_data(df)
    df = create_features(df)

    if df.empty:
        print("No valid data after preprocessing")
        return

    # =========================
    # FEATURE PREP
    # =========================
    X = df[features].replace([np.inf, -np.inf], np.nan).dropna()
    df = df.loc[X.index]

    if len(X) == 0:
        print("No valid feature data")
        return

    X_latest = X.iloc[[-1]]
    row = df.iloc[-1]

    # =========================
    # SIGNAL
    # =========================
    signal, confidence = get_signal(model, X_latest)

    print(f"DEBUG → Signal:{signal} Confidence:{confidence:.2f}")

    if signal == 0:
        print("⏸ No trade signal")
        return

    if not sniper_entry_filter(row, signal, confidence):
        print("❌ Sniper filter blocked trade")
        return

    # =========================
    # PRICE + ATR
    # =========================
    tick = mt5.symbol_info_tick(SYMBOL)
    if tick is None:
        return

    price = tick.ask if signal == 1 else tick.bid

    atr = row.get('atr')
    if atr is None or pd.isna(atr) or atr <= 0:
        print("Invalid ATR")
        return

    sl, tp = calculate_sl_tp(signal, price, atr)
    if sl is None:
        return

    sl_points = abs(price - sl)

    account = mt5.account_info()
    if account is None:
        return

    lot = calculate_lot(account.balance, sl_points)

    # =========================
    # SPREAD CHECK
    # =========================
    spread = abs(tick.ask - tick.bid)
    if spread > 5:
        print("Spread too high")
        return

    print(f"Executing → Signal:{signal} Lot:{lot} SL:{sl} TP:{tp}")

    # =========================
    # EXECUTE TRADE
    # =========================
    result = place_trade(SYMBOL, signal, lot, sl, tp)

    if result and result.retcode == mt5.TRADE_RETCODE_DONE:
        last_trade_time = time.time()
    else:
        print("❌ Trade failed")    