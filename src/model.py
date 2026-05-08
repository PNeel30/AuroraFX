import pandas as pd
import numpy as np
from xgboost import XGBClassifier
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix
import pickle
import os


# =========================
# FEATURE ENGINEERING
# =========================
def create_features(df):

    df = df.copy()

    df['return_1'] = df['close'].pct_change()
    df['return_3'] = df['close'].pct_change(3)

    df['range'] = df['high'] - df['low']
    df['volatility'] = df['range'].rolling(10).mean()

    df['momentum'] = df['close'] - df['close'].shift(5)

    df['atr'] = df['true_range'].rolling(14).mean()

    df = df.replace([np.inf, -np.inf], np.nan)
    df = df.dropna()

    return df


# =========================
# TARGET CREATION (IMPROVED)
# =========================
def create_target(df, horizon=3, threshold=3):

    df = df.copy()

    df['future_return'] = df['close'].shift(-horizon) - df['close']

    # 🔥 REMOVE NOISE (IMPORTANT)
    df = df[df['future_return'].abs() > threshold]

    # BUY = 1, SELL = 0
    df['target'] = (df['future_return'] > 0).astype(int)

    df = df.replace([np.inf, -np.inf], np.nan)
    df = df.dropna()

    return df


# =========================
# PREPARE DATA
# =========================
FEATURES = [
    'rsi', 'ema_20', 'ema_50',
    'return_1', 'return_3',
    'range', 'volatility',
    'momentum', 'atr'
]

def prepare_data(df):

    df = df.copy()

    X = df[FEATURES].copy()
    y = df['target'].copy()

    return X, y


# =========================
# SPLIT DATA (TIME SAFE)
# =========================
def split_data(X, y):

    split = int(len(X) * 0.8)

    X_train = X.iloc[:split]
    X_test = X.iloc[split:]

    y_train = y.iloc[:split]
    y_test = y.iloc[split:]

    return X_train, X_test, y_train, y_test


# =========================
# TRAIN MODEL (FIXED)
# =========================
def train_model(X_train, y_train):

    # 🔥 Handle imbalance
    scale_pos_weight = len(y_train[y_train == 0]) / max(1, len(y_train[y_train == 1]))

    model = XGBClassifier(
        n_estimators=200,
        max_depth=3,
        learning_rate=0.05,
        subsample=0.7,
        colsample_bytree=0.7,
        reg_alpha=2,
        reg_lambda=2,
        scale_pos_weight=scale_pos_weight,  # 🔥 IMPORTANT
        random_state=42,
        eval_metric='logloss'
    )

    model.fit(X_train, y_train)

    return model


# =========================
# EVALUATE MODEL
# =========================
def evaluate_model(model, X_test, y_test):

    predictions = model.predict(X_test)

    acc = accuracy_score(y_test, predictions)
    print(f"Accuracy: {acc * 100:.2f}%")

    print("\nClassification Report:")
    print(classification_report(y_test, predictions))

    print("\nConfusion Matrix:")
    print(confusion_matrix(y_test, predictions))

    return acc


# =========================
# SIGNAL GENERATION (IMPROVED)
# =========================
def get_signal(model, X_latest):

    proba = model.predict_proba(X_latest)[0]

    prob_down = proba[0]
    prob_up = proba[1]

    confidence = max(prob_up, prob_down)

    # 🔥 More realistic thresholds
    if prob_up > 0.52:
        return 1, confidence

    if prob_down > 0.52:
        return -1, confidence

    return 0, confidence


# =========================
# SAVE MODEL
# =========================
def save_model(model):

    os.makedirs("models", exist_ok=True)

    model_data = {
        "model": model,
        "features": FEATURES
    }

    with open("models/trading_model.pkl", "wb") as f:
        pickle.dump(model_data, f)