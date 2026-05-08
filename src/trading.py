def calculate_sl_tp(signal, price, atr):

    if atr is None or atr <= 0:
        return None, None

    # =========================
    # ATR SAFETY FILTER
    # =========================
    if atr > 30:
        return None, None

    # =========================
    # DYNAMIC RISK CONTROL
    # =========================
    # tighter for small account
    min_sl = 6
    max_sl = 20

    risk = atr * 1.2
    risk = max(min(risk, max_sl), min_sl)

    # =========================
    # BETTER RISK REWARD
    # =========================
    reward = risk * 1.8   # 🔥 improved profitability

    # =========================
    # CALCULATE SL/TP
    # =========================
    if signal == 1:  # BUY
        sl = price - risk
        tp = price + reward

    elif signal == -1:  # SELL
        sl = price + risk
        tp = price - reward

    else:
        return None, None

    # =========================
    # FINAL ROUNDING
    # =========================
    sl = round(sl, 2)
    tp = round(tp, 2)

    # =========================
    # MT5 SAFETY CHECK
    # =========================
    if abs(price - sl) < 1:
        return None, None

    return sl, tp