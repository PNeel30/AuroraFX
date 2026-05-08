import MetaTrader5 as mt5
from config import MT5_LOGIN, MT5_PASSWORD, MT5_SERVER
from datetime import datetime, timedelta
import time


# =========================
# CONNECT (ROBUST)
# =========================
def connect_mt5():
    if not mt5.initialize(login=MT5_LOGIN,
                          password=MT5_PASSWORD,
                          server=MT5_SERVER):
        print("❌ MT5 Initialization Failed!")
        return False

    print("\n✅ Connected to MetaTrader5")
    return True


# =========================
# SAFE RECONNECT
# =========================
def ensure_connection():
    if not mt5.terminal_info():
        print("⚠️ Reconnecting MT5...")
        return connect_mt5()
    return True


# =========================
# GET DATA
# =========================
def get_data(symbol="XAUUSD", timeframe=mt5.TIMEFRAME_M1, n=500):

    if not ensure_connection():
        return None

    if not mt5.symbol_select(symbol, True):
        print("❌ Symbol not found:", symbol)
        return None

    utc_to = datetime.now()
    utc_from = utc_to - timedelta(minutes=n)

    rates = mt5.copy_rates_range(symbol, timeframe, utc_from, utc_to)

    if rates is None or len(rates) == 0:
        print("❌ No data from MT5")
        return None

    return rates


# =========================
# PLACE TRADE (PRO VERSION)
# =========================
def place_trade(symbol, signal, lot, sl, tp):

    if not ensure_connection():
        return None

    symbol_info = mt5.symbol_info(symbol)
    if symbol_info is None:
        print("❌ Symbol info not found")
        return None

    tick = mt5.symbol_info_tick(symbol)
    if tick is None:
        print("❌ Tick data missing")
        return None

    # =========================
    # PRICE & TYPE
    # =========================
    if signal == 1:
        order_type = mt5.ORDER_TYPE_BUY
        price = tick.ask
    elif signal == -1:
        order_type = mt5.ORDER_TYPE_SELL
        price = tick.bid
    else:
        return None

    # =========================
    # LOT VALIDATION
    # =========================
    lot = max(symbol_info.volume_min,
              min(lot, symbol_info.volume_max))

    lot = round(lot, 2)

    # =========================
    # STOP LEVEL FIX
    # =========================
    point = symbol_info.point
    digits = symbol_info.digits

    stop_level = symbol_info.trade_stops_level * point

    # Add safety buffer
    min_distance = max(stop_level, 0.5)  

    if signal == 1:  # BUY
        if (price - sl) < min_distance:
            sl = price - min_distance
        if (tp - price) < min_distance:
            tp = price + min_distance

    elif signal == -1:  # SELL
        if (sl - price) < min_distance:
            sl = price + min_distance
        if (price - tp) < min_distance:
            tp = price - min_distance

    # =========================
    # SPREAD CHECK
    # =========================
    spread = abs(tick.ask - tick.bid)
    if spread > 5:
        print("❌ Spread too high")
        return None

    # =========================
    # REQUEST
    # =========================
    request = {
        "action": mt5.TRADE_ACTION_DEAL,
        "symbol": symbol,
        "volume": lot,
        "type": order_type,
        "price": price,
        "sl": round(sl, digits),
        "tp": round(tp, digits),
        "deviation": 10,
        "magic": 123456,
        "comment": "AuroraFX",
        "type_time": mt5.ORDER_TIME_GTC,
        "type_filling": mt5.ORDER_FILLING_IOC,
    }

    # =========================
    # RETRY LOGIC (IMPORTANT)
    # =========================
    for attempt in range(3):
        result = mt5.order_send(request)

        if result is None:
            print("❌ Order send failed")
            return None

        if result.retcode == mt5.TRADE_RETCODE_DONE:
            print(f"✅ Trade executed | Ticket: {result.order}")
            return result

        print(f"⚠️ Attempt {attempt+1} failed → Code: {result.retcode}")
        time.sleep(1)

    print("❌ Trade failed after retries")
    return None