from typing import Dict, Any, List
from app.services.preprocessing_service import tokenize_words

# Simple sentiment word lists
POSITIVE_WORDS = {"good", "great", "excellent", "amazing", "wonderful", "fantastic", "happy", "joy", "love", "beautiful", "perfect", "success", "benefit", "positive", "progress", "achieve", "improve", "effective", "valuable", "brilliant"}
NEGATIVE_WORDS = {"bad", "terrible", "awful", "horrible", "sad", "angry", "hate", "ugly", "fail", "failure", "negative", "loss", "decline", "worse", "worst", "poor", "harm", "damage", "flaw", "issue", "problem", "difficult"}

def analyze_emotion_density(text: str) -> Dict[str, Any]:
    paragraphs = [p for p in text.split('\n\n') if p.strip()]
    
    if not paragraphs:
        return {"emotion_density_score": 0.0, "emotion_variance": 0.0, "explanation": "No paragraphs to analyze."}
        
    paragraph_emotions = []
    
    for p in paragraphs:
        words = tokenize_words(p.lower())
        pos_count = sum(1 for w in words if w in POSITIVE_WORDS)
        neg_count = sum(1 for w in words if w in NEGATIVE_WORDS)
        total_words = len(words)
        
        if total_words > 0:
            density = (pos_count + neg_count) / total_words
            paragraph_emotions.append(density)
            
    if len(paragraph_emotions) > 1:
        mean_density = sum(paragraph_emotions) / len(paragraph_emotions)
        variance = sum((d - mean_density) ** 2 for d in paragraph_emotions) / (len(paragraph_emotions) - 1)
    else:
        variance = 0.0
        
    # Scale score to 0-100 (where low variance/flat emotion means AI, giving higher score)
    # AI variance is near zero.
    if variance < 0.0001:
        score = 80.0
        explanation = "Emotion density is extremely flat across paragraphs (near-zero variance), a common trait of AI generation."
    elif variance < 0.001:
        score = 50.0
        explanation = "Emotion density has minor variations, suggesting potential AI polishing."
    else:
        score = 10.0
        explanation = "Emotion density varies significantly across paragraphs, indicating organic human writing."
        
    return {
        "emotion_density_score": score,
        "emotion_variance": variance,
        "explanation": explanation
    }
