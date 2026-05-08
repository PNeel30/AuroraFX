import yfinance as yf
import pandas as pd
import MetaTrader5 as mt5


def fetch_gold_data():
    symbol = "XAUUSD"

    if not mt5.initialize():
        raise Exception("MT5 initialization failed")

    rates = mt5.copy_rates_from_pos(symbol, mt5.TIMEFRAME_H1, 0, 1000)

    if rates is None:
        raise Exception("No data fetched from MT5")

    df = pd.DataFrame(rates)
    df['time'] = pd.to_datetime(df['time'], unit='s')

    return df