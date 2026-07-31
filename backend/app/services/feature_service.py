import re
import math
import textstat
from typing import Dict, Any, List
from app.services.preprocessing_service import segment_sentences, tokenize_words
from app.utils.prompt_leakage import detect_prompt_leakage

# Expanded list of phrases heavily used by LLMs
AI_TRANSITION_PHRASES = [
    "furthermore", "moreover", "additionally", "in conclusion", 
    "it is important to note", "overall", "in today's world", "therefore",
    "conversely", "subsequently", "it is worth noting", "crucial to consider",
    "on the other hand", "to summarize", "delving deeper", "in essence",
    "first and foremost", "a testament to", "the realm of", "notably",
    "ultimately", "as mentioned earlier", "it goes without saying",
    "foster", "tap into", "unleash", "embark", "navigate", "landscape",
    "vibrant", "dynamic", "evolving", "leverage", "delve", "pivotal", "underscores",
    "tapestry", "shiver", "echoes", "interplay", "multifaceted", "paradigm shift"
]

def calculate_burstiness(sentence_lengths: List[int]) -> float:
    """
    Burstiness = (variance of sentence lengths) / (mean of sentence lengths)
    AI text has low burstiness (very uniform).
    Human text has high burstiness (naturally irregular).
    """
    if not sentence_lengths:
        return 0.0
    mean_len = sum(sentence_lengths) / len(sentence_lengths)
    if mean_len == 0:
        return 0.0
    if len(sentence_lengths) <= 1:
        return 0.0
    
    variance = sum((l - mean_len) ** 2 for l in sentence_lengths) / (len(sentence_lengths) - 1)
    return variance / mean_len

def get_unique_words_ratio(words: List[str]) -> float:
    if not words:
        return 0.0
    # Clean words to exclude punctuation
    cleaned_words = [w.lower() for w in words if w.isalnum()]
    if not cleaned_words:
        return 0.0
    return len(set(cleaned_words)) / len(cleaned_words)

def get_stopword_ratio(words: List[str]) -> float:
    """
    Calculates the ratio of stopwords in tokenized words.
    Uses NLTK stopwords if available.
    """
    if not words:
        return 0.0
    try:
        from nltk.corpus import stopwords
        stop_words = set(stopwords.words('english'))
    except Exception:
        # Basic list of English stopwords as fallback
        stop_words = {
            "a", "about", "above", "after", "again", "against", "all", "am", "an", "and", "any", "are", "aren't",
            "as", "at", "be", "because", "been", "before", "being", "below", "between", "both", "but", "by",
            "can", "can't", "cannot", "could", "couldn't", "did", "didn't", "do", "does", "doesn't", "doing",
            "don't", "down", "during", "each", "few", "for", "from", "further", "had", "hadn't", "has", "hasn't",
            "have", "haven't", "having", "he", "he'd", "he'll", "he's", "her", "here", "here's", "hers", "herself",
            "him", "himself", "his", "how", "how's", "i", "i'd", "i'll", "i'm", "i've", "if", "in", "into", "is",
            "isn't", "it", "it's", "its", "itself", "let's", "me", "more", "most", "mustn't", "my", "myself", "no",
            "nor", "not", "of", "off", "on", "once", "only", "or", "other", "ought", "our", "ours", "ourselves",
            "out", "over", "own", "same", "shan't", "she", "she'd", "she'll", "she's", "should", "shouldn't", "so",
            "some", "such", "than", "that", "that's", "the", "their", "theirs", "them", "themselves", "then",
            "there", "there's", "these", "they", "they'd", "they'll", "they're", "they've", "this", "those",
            "through", "to", "too", "under", "until", "up", "very", "was", "wasn't", "we", "we'd", "we'll",
            "we're", "we've", "were", "weren't", "what", "what's", "when", "when's", "where", "where's", "which",
            "while", "who", "who's", "whom", "why", "why's", "with", "won't", "would", "wouldn't", "you", "you'd",
            "you'll", "you're", "you've", "your", "yours", "yourself", "yourselves"
        }
        
    cleaned_words = [w.lower() for w in words if w.isalnum()]
    if not cleaned_words:
        return 0.0
    stop_count = sum(1 for w in cleaned_words if w in stop_words)
    return stop_count / len(cleaned_words)

def calculate_character_entropy(text: str) -> float:
    """
    Computes Shannon entropy of characters. Low entropy means predictable text.
    """
    if not text:
        return 0.0
    counts = {}
    for char in text:
        counts[char] = counts.get(char, 0) + 1
    total = len(text)
    entropy = -sum((count / total) * math.log2(count / total) for count in counts.values())
    return entropy

def get_structural_score(text: str) -> float:
    """
    Checks if text has a high density of bulleted lists or numbered lists,
    which is an LLM structural signature.
    """
    lines = text.split('\n')
    lines = [l.strip() for l in lines if l.strip()]
    if not lines:
        return 0.0
    
    pattern = re.compile(r'^(\*|-|\+|\d+\.)\s')
    list_line_count = sum(1 for l in lines if pattern.match(l))
    return list_line_count / len(lines)

def analyze_statistical_heuristics(text: str) -> Dict[str, Any]:
    """
    Computes linguistic features and predicts AI probability based on heuristics.
    """
    sentences = segment_sentences(text)
    words = tokenize_words(text)
    
    words_count = len([w for w in words if w.isalnum()])
    sentence_lengths = [len(tokenize_words(s)) for s in sentences]
    
    if words_count < 10:
        return {
            "statistical_score": 50.0,
            "burstiness": 0.0,
            "vocab_diversity": 1.0,
            "stopword_ratio": 0.0,
            "entropy": 0.0,
            "readability": {},
            "transition_density": 0.0,
            "model_type": "statistical_heuristic",
            "status": "text_too_short"
        }
        
    # Heuristics
    # 1. Prompt Leakage
    leakages = detect_prompt_leakage(text)
    leakage_score = 60.0 if leakages else 0.0
    
    # 2. Transition Phrase Density
    lower_text = text.lower()
    transition_count = 0
    found_transitions = []
    for phrase in AI_TRANSITION_PHRASES:
        matches = re.findall(r'\b' + re.escape(phrase) + r'\b', lower_text)
        if matches:
            transition_count += len(matches)
            found_transitions.append(phrase)
            
    transition_density = (transition_count / (words_count / 100)) if words_count > 0 else 0
    
    # Transition Score (max 30)
    transition_score = min((transition_density / 2.5) * 30.0, 30.0)
    
    # 3. Burstiness (Sentence length irregularity)
    burstiness_val = calculate_burstiness(sentence_lengths)
    # Calibrate: high burstiness is human (low score), low burstiness is AI (high score)
    # If burstiness <= 1.0 -> score 35. If burstiness >= 5.0 -> score 0.
    if burstiness_val <= 1.0:
        burstiness_score = 35.0
    elif burstiness_val >= 5.0:
        burstiness_score = 0.0
    else:
        burstiness_score = 35.0 - ((burstiness_val - 1.0) / 4.0) * 35.0
        
    # 4. Vocabulary Diversity
    vocab_diversity = get_unique_words_ratio(words)
    # Low diversity -> AI (high score). Map 0.35-0.65 to 25-0.
    if vocab_diversity <= 0.35:
        vocab_score = 25.0
    elif vocab_diversity >= 0.65:
        vocab_score = 0.0
    else:
        vocab_score = 25.0 - ((vocab_diversity - 0.35) / 0.30) * 25.0
        
    # 5. Stopword Ratio
    stopword_ratio = get_stopword_ratio(words)
    # AI has a highly grammatical sweet spot of 0.45 - 0.60
    if 0.45 <= stopword_ratio <= 0.60:
        stopword_score = 20.0
    else:
        stopword_score = 5.0
        
    # 6. Character Entropy
    entropy = calculate_character_entropy(text)
    # Low entropy -> AI. Map 3.5 - 4.5 to 20 - 0.
    if entropy <= 3.5:
        entropy_score = 20.0
    elif entropy >= 4.5:
        entropy_score = 0.0
    else:
        entropy_score = 20.0 - ((entropy - 3.5) / 1.0) * 20.0
        
    # 7. Structural Score (Lists/Bullets)
    struct_score = get_structural_score(text)
    # High lists -> AI. Map 0.0 - 0.4 to 0 - 15.
    struct_score_contrib = min((struct_score / 0.4) * 15.0, 15.0)
    
    # Combine subscores
    total_raw = leakage_score + transition_score + burstiness_score + vocab_score + stopword_score + entropy_score + struct_score_contrib
    
    # Over-polish score contribution (very high readability, zero spelling errors, uniform verbs)
    # Calculate readability
    fk_grade = textstat.flesch_kincaid_grade(text)
    gunning_fog = textstat.gunning_fog(text)
    smog = textstat.smog_index(text)
    
    # If the reading level is highly advanced but vocabulary is uniform and basic, it indicates AI
    over_polished = False
    if fk_grade > 12.0 and vocab_diversity < 0.50 and burstiness_val < 2.0:
        over_polished = True
        total_raw += 10.0
        
    # Standard normalization to 0-100 range
    final_score = min(max(total_raw, 1.0), 99.0)
    
    # Format detailed statistics
    analysis_details = {
        "sentence_count": len(sentences),
        "avg_sentence_length": round(sum(sentence_lengths) / len(sentences), 1) if sentences else 0,
        "burstiness_score": round(burstiness_val, 2),
        "transition_density": round(transition_density, 2),
        "prompt_leakage_count": len(leakages),
        "vocabulary_diversity": round(vocab_diversity, 3),
        "stopword_ratio": round(stopword_ratio, 3),
        "character_entropy": round(entropy, 2),
        "structural_score": round(struct_score, 2),
        "over_polished": over_polished
    }
    
    readability = {
        "flesch_kincaid_grade": round(fk_grade, 1),
        "gunning_fog": round(gunning_fog, 1),
        "smog_index": round(smog, 1)
    }
    
    return {
        "statistical_score": round(final_score, 1),
        "analysis_details": analysis_details,
        "readability": readability,
        "prompt_leakage_flags": leakages,
        "model_type": "statistical_heuristic",
        "status": "success"
    }
