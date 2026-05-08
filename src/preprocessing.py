import pandas as pd
import numpy as np
import ta


def preprocess_data(df):

    df = df.copy()
    df.columns = df.columns.str.lower()

    # =========================
    # VALIDATION
    # =========================
    required_cols = ['open', 'high', 'low', 'close']
    for col in required_cols:
        if col not in df.columns:
            raise ValueError(f"Missing column: {col}")

    # =========================
    # SORT DATA (VERY IMPORTANT)
    # =========================
    if 'time' in df.columns:
        df = df.sort_values('time')

    # =========================
    # BASIC CLEANING
    # =========================
    df = df.replace([np.inf, -np.inf], np.nan)

    # =========================
    # CORE INDICATORS (KEEP ONLY IMPORTANT)
    # =========================

    # RSI (used in strategy filter)
    df['rsi'] = ta.momentum.RSIIndicator(df['close'], window=14).rsi()

    # EMA (trend confirmation)
    df['ema_20'] = ta.trend.EMAIndicator(df['close'], window=20).ema_indicator()
    df['ema_50'] = ta.trend.EMAIndicator(df['close'], window=50).ema_indicator()

    # =========================
    # TRUE RANGE (BASE FOR ATR)
    # =========================
    df['prev_close'] = df['close'].shift(1)

    tr1 = df['high'] - df['low']
    tr2 = (df['high'] - df['prev_close']).abs()
    tr3 = (df['low'] - df['prev_close']).abs()

    df['true_range'] = pd.concat([tr1, tr2, tr3], axis=1).max(axis=1)

    # =========================
    # FINAL CLEAN
    # =========================
    df = df.drop(columns=['prev_close'], errors='ignore')
    df = df.dropna()

    return df