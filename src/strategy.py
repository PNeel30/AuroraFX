import pandas as pd


# =========================
# STRATEGY
# =========================
def apply_strategy(df):

    required_cols = ['prediction', 'confidence', 'rsi', 'ema_50', 'close']

    for col in required_cols:
        if col not in df.columns:
            raise ValueError(f"Missing column: {col}")

    def generate_signal(row):

        score = ai_trade_filter(row)

        # 🔥 Balanced filter (not too strict)
        if score < 0.4:
            return 0

        if row['prediction'] == 1:
            return 1

        elif row['prediction'] == -1:
            return -1

        return 0

    df['signal'] = df.apply(generate_signal, axis=1)

    return df


# =========================
# AI FILTER (IMPROVED)
# =========================
def ai_trade_filter(row):

    score = 0

    # =========================
    # 1. MODEL CONFIDENCE
    # =========================
    if row['confidence'] > 0.75:
        score += 0.4
    elif row['confidence'] > 0.65:
        score += 0.3
    elif row['confidence'] > 0.55:
        score += 0.2

    # =========================
    # 2. RSI CONFIRMATION
    # =========================
    if row['prediction'] == 1 and row['rsi'] > 55:
        score += 0.2

    elif row['prediction'] == -1 and row['rsi'] < 45:
        score += 0.2

    # =========================
    # 3. TREND CONFIRMATION
    # =========================
    if row['prediction'] == 1 and row['close'] > row['ema_50']:
        score += 0.2

    elif row['prediction'] == -1 and row['close'] < row['ema_50']:
        score += 0.2

    # =========================
    # 4. VOLATILITY (ATR)
    # =========================
    if row.get('atr', 0) > 5:
        score += 0.1

    # =========================
    # 5. MOMENTUM
    # =========================
    if abs(row.get('return_3', 0)) > 0.001:
        score += 0.1

    return score


# =========================
# RISK MANAGEMENT (IMPROVED)
# =========================
def apply_risk_management(df, stop_loss=0.01, take_profit=0.015, trailing_stop=0.01):

    if 'signal' not in df.columns:
        raise ValueError("Missing 'signal' column")

    df['strategy_returns'] = 0.0

    position = 0
    entry_price = 0
    max_profit = 0

    for i in range(1, len(df)):

        signal = df['signal'].iloc[i]
        current_price = df['close'].iloc[i]

        # =========================
        # ENTRY
        # =========================
        if position == 0:
            if signal in [1, -1]:
                position = signal
                entry_price = current_price
                max_profit = 0
                continue

        # =========================
        # MANAGE TRADE
        # =========================
        if position != 0:

            change = (current_price - entry_price) / entry_price

            if position == -1:
                change = -change

            max_profit = max(max_profit, change)

            # 🔹 TRAILING STOP (more realistic)
            if max_profit > 0 and (max_profit - change) >= trailing_stop:
                df.at[i, 'strategy_returns'] = change
                position = 0
                continue

            # 🔹 STOP LOSS
            if change <= -stop_loss:
                df.at[i, 'strategy_returns'] = change
                position = 0
                continue

            # 🔹 TAKE PROFIT
            if change >= take_profit:
                df.at[i, 'strategy_returns'] = change
                position = 0
                continue

            df.at[i, 'strategy_returns'] = change

    return df