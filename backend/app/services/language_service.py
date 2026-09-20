from langdetect import detect
from typing import Dict, Any, List
import re

# Indian English characteristic words/phrases
INDIAN_ENGLISH_PHRASES = [
    r"\bdo(ing)? the needful\b",
    r"\bprepone(d|s)?\b",
    r"\bout of station\b",
    r"\bpass(ed)? out\b",  # meaning graduated
    r"\bbiodata\b",
    r"\bcousin (brother|sister)\b",
    r"\bbackpapers?\b",
    r"\btimepass\b",
    r"\bupliftment\b",
    r"\bgood name\b",
    r"\bconvent educated\b",
    r"\bintimate\b"  # meaning inform/notify
]

def identify_language(text: str) -> Dict[str, Any]:
    """
    Identifies the language of the text.
    Also checks for Indian English vocabulary patterns.
    """
    detected_lang = "en"
    confidence = 1.0
    
    try:
        if text.strip():
            detected_lang = detect(text)
    except Exception as e:
        print(f"Language detection failed: {e}")
        
    # Check for Indian English
    indian_english_matches = []
    text_lower = text.lower()
    
    for pattern in INDIAN_ENGLISH_PHRASES:
        match = re.findall(pattern, text_lower)
        if match:
            indian_english_matches.append(pattern.replace(r"\b", "").replace("?", ""))
            
    is_indian_english = len(indian_english_matches) >= 1
    
    return {
        "language": detected_lang,
        "is_english": detected_lang == "en",
        "is_indian_english": is_indian_english,
        "indian_english_markers": indian_english_matches
    }
