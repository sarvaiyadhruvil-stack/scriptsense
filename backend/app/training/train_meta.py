"""
Trains the LightGBM meta-classifiers (Tier 1 and Tier 2).
Saves models to the trained_models directory.
"""
import os
import pickle
import pandas as pd
from sklearn.metrics import roc_auc_score, log_loss
from app.core.config import settings

try:
    import lightgbm as lgb
except ImportError:
    lgb = None

MODEL_DIR = os.path.join(settings.BASE_DIR, "trained_models")

def train_tier(train_df: pd.DataFrame, test_df: pd.DataFrame, tier: int):
    """
    Trains a specific tier.
    Tier 1 uses all features.
    Tier 2 drops 's_transformer' (RoBERTa + DeBERTa).
    """
    if lgb is None:
        raise ImportError("lightgbm is required for training")

    os.makedirs(MODEL_DIR, exist_ok=True)
    
    y_train = train_df["label"]
    X_train = train_df.drop(columns=["label"])
    
    y_test = test_df["label"]
    X_test = test_df.drop(columns=["label"])
    
    if tier == 2:
        # Tier 2 operates without the primary transformers
        drop_cols = ["s_transformer", "agreement"]
        X_train = X_train.drop(columns=[c for c in drop_cols if c in X_train.columns])
        X_test = X_test.drop(columns=[c for c in drop_cols if c in X_test.columns])
        
    print(f"--- Training Tier {tier} Classifier ---")
    print(f"Features: {list(X_train.columns)}")
    
    model = lgb.LGBMClassifier(
        n_estimators=100,
        learning_rate=0.05,
        max_depth=5,
        class_weight='balanced',
        random_state=42
    )
    
    model.fit(
        X_train, y_train,
        eval_set=[(X_test, y_test)],
        callbacks=[lgb.early_stopping(stopping_rounds=15)]
    )
    
    preds = model.predict_proba(X_test)[:, 1]
    auc = roc_auc_score(y_test, preds)
    ll = log_loss(y_test, preds)
    print(f"Tier {tier} Test AUC: {auc:.4f}, Log Loss: {ll:.4f}")
    
    model_path = os.path.join(MODEL_DIR, f"tier{tier}_meta.pkl")
    with open(model_path, "wb") as f:
        pickle.dump(model, f)
    print(f"Saved model to {model_path}")
    
    return model
