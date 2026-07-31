import torch
from transformers import pipeline
from typing import Dict, Any, List

# Lazy loaded pipelines
_primary_classifier = None
_backup_classifier = None
_zero_shot_classifier = None

def get_primary_classifier():
    global _primary_classifier
    if _primary_classifier is None:
        try:
            print("Loading primary RoBERTa detector (Hello-SimpleAI/chatgpt-detector-roberta)...")
            device = 0 if torch.cuda.is_available() else -1
            _primary_classifier = pipeline(
                "text-classification",
                model="Hello-SimpleAI/chatgpt-detector-roberta",
                device=device
            )
            print("Primary RoBERTa detector loaded successfully.")
        except Exception as e:
            print(f"Failed to load primary RoBERTa detector: {e}")
            _primary_classifier = "failed"
    return _primary_classifier

def get_backup_classifier():
    global _backup_classifier
    if _backup_classifier is None:
        try:
            print("Loading backup RoBERTa detector (roberta-large-openai-detector)...")
            device = 0 if torch.cuda.is_available() else -1
            _backup_classifier = pipeline(
                "text-classification",
                model="roberta-large-openai-detector",
                device=device
            )
            print("Backup RoBERTa detector loaded successfully.")
        except Exception as e:
            print(f"Failed to load backup RoBERTa detector: {e}")
            _backup_classifier = "failed"
    return _backup_classifier

def get_zero_shot_classifier():
    global _zero_shot_classifier
    if _zero_shot_classifier is None:
        try:
            print("Loading zero-shot classifier (distilbert-base-uncased)...")
            # We enforce CPU (-1) for zero-shot to save GPU memory
            _zero_shot_classifier = pipeline(
                "zero-shot-classification",
                model="distilbert-base-uncased",
                device=-1
            )
            print("Zero-shot classifier loaded successfully.")
        except Exception as e:
            print(f"Failed to load zero-shot classifier: {e}")
            _zero_shot_classifier = "failed"
    return _zero_shot_classifier

def run_classifier_chunked(text: str, classifier_pipeline) -> float:
    """
    Runs text-classification pipeline in chunks of 512 tokens to avoid length errors,
    using mean pooling of the probabilities.
    """
    # Simple character/word chunking for safety
    words = text.split()
    chunk_size = 350  # Roughly 500 tokens
    chunks = [" ".join(words[i:i+chunk_size]) for i in range(0, len(words), chunk_size)]
    
    scores = []
    for chunk in chunks:
        if not chunk.strip():
            continue
        try:
            res = classifier_pipeline(chunk)[0]
            label = res["label"].lower()
            score = res["score"]
            
            # Identify label representing AI/ChatGPT vs Human
            # Typically Hello-SimpleAI uses Label 0 for Human, Label 1 for ChatGPT
            # OpenAI detector uses Label 0 for Fake/AI, Label 1 for Real/Human or vice-versa
            # Let's map dynamically:
            if "chatgpt" in label or "fake" in label or "label_1" in label or "1" in label:
                ai_prob = score
            else:
                ai_prob = 1.0 - score
                
            scores.append(ai_prob)
        except Exception as chunk_err:
            print(f"Error classifying chunk: {chunk_err}")
            
    if not scores:
        return 0.5 # Neutral fallback
        
    return sum(scores) / len(scores)

def run_zero_shot(text: str) -> float:
    """
    Zero-shot fallback classifier using DistilBERT.
    """
    classifier = get_zero_shot_classifier()
    if classifier == "failed" or classifier is None:
        return 0.5
        
    try:
        # Run on a summary or first 400 words to keep it fast
        words = text.split()
        truncated = " ".join(words[:400])
        
        labels = ["written by a human", "written by an AI language model"]
        res = classifier(truncated, candidate_labels=labels)
        
        ai_index = res["labels"].index("written by an AI language model")
        ai_prob = res["scores"][ai_index]
        return ai_prob
    except Exception as e:
        print(f"Zero-shot classification error: {e}")
        return 0.5

def analyze_transformer(text: str) -> Dict[str, Any]:
    """
    Orchestrates the 3-tier transformer detection architecture.
    """
    primary = get_primary_classifier()
    
    # Tier 1 - Hello-SimpleAI RoBERTa
    if primary != "failed" and primary is not None:
        try:
            score = run_classifier_chunked(text, primary)
            return {
                "transformer_score": score * 100.0,
                "model_type": "roberta_chatgpt_detector",
                "status": "success"
            }
        except Exception as e:
            print(f"Primary classifier failed at runtime: {e}. Trying backup...")
            
    # Tier 1 Alt - OpenAI Detector
    backup = get_backup_classifier()
    if backup != "failed" and backup is not None:
        try:
            score = run_classifier_chunked(text, backup)
            return {
                "transformer_score": score * 100.0,
                "model_type": "roberta_openai_detector",
                "status": "success"
            }
        except Exception as e:
            print(f"Backup classifier failed at runtime: {e}. Trying Zero-shot...")
            
    # Tier 2 - DistilBERT Zero-Shot
    try:
        score = run_zero_shot(text)
        return {
            "transformer_score": score * 100.0,
            "model_type": "distilbert_zero_shot",
            "status": "zero_shot_fallback"
        }
    except Exception as e:
        print(f"Zero-shot fallback failed: {e}")
        # Final fallback to a mock neutral 50% score with error state
        return {
            "transformer_score": 50.0,
            "model_type": "none",
            "status": f"failed: {str(e)}"
        }
