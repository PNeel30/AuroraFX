import numpy as np
import pandas as pd
import time
import os
import pickle

from src.data_collector import fetch_gold_data
from src.preprocessing import preprocess_data
from src.model import create_features,create_target,prepare_data,split_data,train_model,evaluate_model,save_model
from src.strategy import apply_risk_management, apply_strategy
from src.mt5_connector import connect_mt5
from src.trader import run_trading_bot
from src.trading import calculate_sl_tp


# =========================
# 1. FETCH DATA
# =========================
df = fetch_gold_data()

if df is None or df.empty:
    print("❌ Data fetch failed")
    exit()


# =========================
# 2. PREPROCESS + FEATURES
# =========================
df = preprocess_data(df)
df = create_features(df)
df = create_target(df)

if df is None or df.empty:
    print("❌ Feature engineering failed")
    exit()

print("\n===== FEATURES =====")
print(df.columns)


# =========================
# 3. PREPARE DATA
# =========================
X, y = prepare_data(df)

if len(X) == 0:
    print("❌ No training data available")
    exit()


# =========================
# 4. SPLIT DATA (TIME SAFE)
# =========================
X_train, X_test, y_train, y_test = split_data(X, y)


# =========================
# 5. TRAIN MODEL
# =========================
print("\n🚀 Training model...")

model = train_model(X_train, y_train)

evaluate_model(model, X_test, y_test)
save_model(model)

print("Train Accuracy:", model.score(X_train, y_train))
print("Test Accuracy:", model.score(X_test, y_test))


# =========================
# 6. LOAD MODEL FEATURES
# =========================
with open("models/trading_model.pkl", "rb") as f:
    model_data = pickle.load(f)

features = model_data["features"]


# =========================
# 7. BACKTEST DATA
# =========================
df_test = df.loc[X_test.index].copy()


# =========================
# 8. PREDICTIONS
# =========================
X_test = df_test[features].copy()

X_test = X_test.replace([np.inf, -np.inf], np.nan).dropna()
df_test = df_test.loc[X_test.index]

if len(X_test) == 0:
    print("❌ No valid test data after cleaning")
    exit()

proba = model.predict_proba(X_test)

df_test['prediction'] = model.predict(X_test)
df_test['confidence'] = proba.max(axis=1)

# Convert to trading format
df_test['prediction'] = np.where(df_test['prediction'] == 0, -1, 1)


# =========================
# 9. APPLY STRATEGY
# =========================
df_test = apply_strategy(df_test)

if df_test.empty:
    print("❌ Strategy returned empty data")
    exit()


# =========================
# 10. SL/TP CALCULATION
# =========================
row = df_test.iloc[-1]

signal = row['signal']

if signal != 0:
    price = row['close']
    atr = row.get('atr', None)

    if atr is None or pd.isna(atr) or atr <= 0:
        print("❌ Invalid ATR → skipping SL/TP")
    else:
        sl, tp = calculate_sl_tp(signal, price, atr)
        print(f"Signal: {signal}, SL: {sl}, TP: {tp}")
else:
    print("No trade signal")


# =========================
# 11. RISK MANAGEMENT
# =========================
df_test = apply_risk_management(df_test.copy())

cost = 0.0015
df_test.loc[df_test['strategy_returns'] != 0, 'strategy_returns'] -= cost


# =========================
# 12. PERFORMANCE
# =========================
print("\n===== PERFORMANCE =====")

total_returns = df_test['strategy_returns'].sum()
total_trades = (df_test['strategy_returns'] != 0).sum()

print("Final Strategy Returns:", total_returns)
print("Total Trades:", total_trades)

cum_returns = df_test['strategy_returns'].cumsum()
drawdown = (cum_returns.cummax() - cum_returns).max()

print("Max Drawdown:", drawdown)

returns = df_test['strategy_returns']

if np.std(returns) != 0:
    sharpe = np.mean(returns) / np.std(returns) * np.sqrt(252)
else:
    sharpe = 0

print("Sharpe Ratio:", sharpe)


# =========================
# 13. RUN LIVE BOT
# =========================
def start_bot():
    retries = 0
    max_retries = 3

    print("\n🚀 Starting Live Trading Bot...\n")

    while True:
        try:
            run_trading_bot()
            time.sleep(60)
            retries = 0

        except KeyboardInterrupt:
            print("\n🛑 Bot stopped manually")
            break

        except Exception as e:
            print("Bot error:", str(e))
            retries += 1

            if retries >= max_retries:
                print("❌ Bot stopped after multiple errors")
                break


# =========================
# MAIN ENTRY
# =========================
if __name__ == "__main__":
    if connect_mt5():
        start_bot()