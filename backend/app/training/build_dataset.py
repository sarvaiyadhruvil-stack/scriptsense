"""
Dataset builder for training meta-classifiers.
Extracts signals from a raw text dataset to build the training feature matrix.
"""
import os
import pandas as pd
from typing import List, Dict, Any
from app.pipeline.signal_extraction import extract_signals, build_feature_vector

def build_feature_dataset(texts: List[str], labels: List[int], genres: List[str] = None) -> pd.DataFrame:
    """
    Given a list of texts and 0/1 labels (0=Human, 1=AI), extracts all signals
    and builds a Pandas DataFrame suitable for LightGBM training.
    """
    if genres is None:
        genres = ["general"] * len(texts)
        
    records = []
    for i, (text, label, genre) in enumerate(zip(texts, labels, genres)):
        if i % 100 == 0:
            print(f"Processing {i}/{len(texts)}...")
            
        signals = extract_signals(text, genre=genre)
        fv = build_feature_vector(signals)
        fv["label"] = label
        records.append(fv)
        
    df = pd.DataFrame(records)
    return df

def split_dataset(df: pd.DataFrame, test_size=0.15, calib_size=0.15, random_state=42):
    """Splits dataset into train, calib, and test sets."""
    from sklearn.model_selection import train_test_split
    
    train_val, test = train_test_split(df, test_size=test_size, random_state=random_state, stratify=df["label"])
    train, calib = train_test_split(train_val, test_size=calib_size/(1-test_size), random_state=random_state, stratify=train_val["label"])
    
    return train, calib, test
