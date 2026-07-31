import torch
import math
from transformers import AutoModelForCausalLM, AutoTokenizer
from typing import List, Dict, Any

# Lazy-loaded model and tokenizer
_model = None
_tokenizer = None

def get_gpt2_model():
    global _model, _tokenizer
    if _model is None:
        try:
            print("Loading GPT-2 model for perplexity scoring...")
            model_id = "gpt2"
            _tokenizer = AutoTokenizer.from_pretrained(model_id)
            _model = AutoModelForCausalLM.from_pretrained(model_id)
            _model.eval()
            if torch.cuda.is_available():
                _model = _model.to("cuda")
                print("GPT-2 loaded on GPU.")
            else:
                print("GPT-2 loaded on CPU.")
        except Exception as e:
            print(f"Error loading GPT-2 model: {e}")
            _model = None
            _tokenizer = None
    return _model, _tokenizer

def calculate_sentence_perplexity(sentence: str) -> float:
    """
    Calculates the perplexity of a sentence under the GPT-2 model.
    Low perplexity means the text is highly predictable (AI-like).
    """
    model, tokenizer = get_gpt2_model()
    if model is None:
        # Return fallback neutral perplexity
        return 50.0
        
    try:
        inputs = tokenizer(sentence, return_tensors="pt")
        input_ids = inputs["input_ids"]
        
        # Skip extremely short sentences
        if input_ids.shape[1] <= 2:
            return 80.0 # Neutral/slightly high perplexity
            
        if torch.cuda.is_available():
            input_ids = input_ids.to("cuda")
            
        with torch.no_grad():
            outputs = model(input_ids, labels=input_ids)
            loss = outputs.loss
            
        perplexity = math.exp(loss.item())
        return perplexity
    except Exception as e:
        print(f"Error calculating perplexity: {e}")
        return 50.0

def score_perplexity_ai_probability(perplexity: float) -> float:
    """
    Converts raw perplexity into an AI probability score (0 to 100).
    AI text has low perplexity (typically < 30).
    Human text has high perplexity (typically > 80).
    """
    # Calibration mapping
    if perplexity <= 15:
        # Extremely low perplexity -> almost certainly AI
        return 95.0 + (15 - perplexity) / 3.0
    elif perplexity <= 40:
        # Low perplexity -> likely AI
        # Map 15..40 to 95..65
        return 95.0 - ((perplexity - 15) / 25.0) * 30.0
    elif perplexity <= 80:
        # Medium perplexity
        # Map 40..80 to 65..25
        return 65.0 - ((perplexity - 40) / 40.0) * 40.0
    elif perplexity <= 150:
        # High perplexity -> likely human
        # Map 80..150 to 25..5
        return 25.0 - ((perplexity - 80) / 70.0) * 20.0
    else:
        # Extremely high perplexity -> human
        # Decay to 1%
        return max(1.0, 5.0 - (perplexity - 150) / 100.0)

def score_text_perplexity(text: str) -> Dict[str, Any]:
    """
    Evaluates perplexity across a text document using a sliding window if long,
    and returns a summary.
    """
    model, tokenizer = get_gpt2_model()
    if model is None:
        return {
            "perplexity": 50.0,
            "perplexity_ai_score": 45.0,
            "status": "fallback_model_unavailable"
        }
        
    try:
        inputs = tokenizer(text, return_tensors="pt")
        input_ids = inputs["input_ids"]
        seq_len = input_ids.shape[1]
        
        if seq_len == 0:
            return {"perplexity": 50.0, "perplexity_ai_score": 0.0, "status": "empty_text"}
            
        # Sliding window scoring
        max_length = 512
        stride = 256
        
        losses = []
        for begin_loc in range(0, seq_len, stride):
            end_loc = min(begin_loc + max_length, seq_len)
            trg_len = end_loc - begin_loc
            
            # Ensure target length is greater than zero
            if trg_len <= 0:
                break
                
            input_window = input_ids[:, begin_loc:end_loc]
            target_window = input_window.clone()
            
            # Mask out the context window if we have stride history
            if begin_loc > 0:
                target_window[:, :stride] = -100
                
            if torch.cuda.is_available():
                input_window = input_window.to("cuda")
                target_window = target_window.to("cuda")
                
            with torch.no_grad():
                outputs = model(input_window, labels=target_window)
                # Filter out -100 values to get loss for target only
                loss = outputs.loss
                if not torch.isnan(loss):
                    losses.append(loss.item())
                    
        if not losses:
            return {"perplexity": 50.0, "perplexity_ai_score": 45.0, "status": "error_no_loss"}
            
        avg_loss = sum(losses) / len(losses)
        perplexity = math.exp(avg_loss)
        
        # Normalize to 0-100 range for the UI
        perplexity_ai_score = score_perplexity_ai_probability(perplexity)
        
        return {
            "perplexity": min(perplexity, 500.0), # cap display perplexity
            "perplexity_ai_score": perplexity_ai_score,
            "status": "success"
        }
    except Exception as e:
        print(f"Perplexity scoring error: {e}")
        return {
            "perplexity": 50.0,
            "perplexity_ai_score": 45.0,
            "status": f"error: {str(e)}"
        }
