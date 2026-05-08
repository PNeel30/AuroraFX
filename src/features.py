def create_features(df):

    df = df.copy()

    # =========================
    # RETURNS
    # =========================
    df['return_1'] = df['close'].pct_change()
    df['return_3'] = df['close'].pct_change(3)

    # =========================
    # PRICE STRUCTURE
    # =========================
    df['range'] = df['high'] - df['low']
    df['body'] = abs(df['close'] - df['open'])

    df['upper_wick'] = df['high'] - df[['open', 'close']].max(axis=1)
    df['lower_wick'] = df[['open', 'close']].min(axis=1) - df['low']

    # =========================
    # VOLATILITY
    # =========================
    df['volatility'] = df['range'].rolling(10).mean()

    # =========================
    # MOMENTUM
    # =========================
    df['momentum'] = df['close'] - df['close'].shift(5)

    # =========================
    # TREND STRENGTH
    # =========================
    df['trend_strength'] = df['close'] - df['close'].rolling(10).mean()

    # =========================
    # SAFE ATR (NO DEPENDENCY)
    # =========================
    df['prev_close'] = df['close'].shift(1)

    df['tr1'] = df['high'] - df['low']
    df['tr2'] = abs(df['high'] - df['prev_close'])
    df['tr3'] = abs(df['low'] - df['prev_close'])

    df['true_range'] = df[['tr1', 'tr2', 'tr3']].max(axis=1)
    df['atr'] = df['true_range'].rolling(14).mean()

    # =========================
    # CLEANUP
    # =========================
    df = df.drop(columns=['prev_close', 'tr1', 'tr2', 'tr3'], errors='ignore')

    df = df.replace([float('inf'), float('-inf')], float('nan'))
    df = df.dropna()

    return df