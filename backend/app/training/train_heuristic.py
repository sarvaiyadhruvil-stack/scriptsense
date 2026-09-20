"""
Trains the Tier 3 Logistic Regression heuristic fallback model.
"""
import os
import pickle
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import Pipeline
from sklearn.metrics import roc_auc_score
from app.core.config import settings

MODEL_DIR = os.path.join(settings.BASE_DIR, "trained_models")

def train_heuristic_fallback(train_df: pd.DataFrame, test_df: pd.DataFrame):
    """
    Trains a simple Logistic Regression model using ONLY linguistic features
    (Burstiness, Word Count, Citation, etc.) to act as a fallback when ML models fail.
    """
    os.makedirs(MODEL_DIR, exist_ok=True)
    
    # We define the heuristic features here
    heuristic_features = ["burstiness", "text_length", "citation_missing"]
    
    # Ensure all required features are present; if not, we can't train
    for f in heuristic_features:
        if f not in train_df.columns:
            print(f"Skipping heuristic training; missing feature {f}")
            return None
            
    X_train = train_df[heuristic_features].fillna(0) # Simple imputation for fallback
    y_train = train_df["label"]
    
    X_test = test_df[heuristic_features].fillna(0)
    y_test = test_df["label"]
    
    print("--- Training Tier 3 (Heuristic) Classifier ---")
    pipe = Pipeline([
        ('scaler', StandardScaler()),
        ('lr', LogisticRegression(class_weight='balanced', random_state=42))
    ])
    
    pipe.fit(X_train, y_train)
    
    preds = pipe.predict_proba(X_test)[:, 1]
    auc = roc_auc_score(y_test, preds)
    print(f"Tier 3 Test AUC: {auc:.4f}")
    
    model_path = os.path.join(MODEL_DIR, "tier3_heuristic.pkl")
    with open(model_path, "wb") as f:
        pickle.dump(pipe, f)
    print(f"Saved heuristic fallback to {model_path}")
    
    return pipe
