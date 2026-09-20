import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from typing import List, Dict, Any
from app.services.preprocessing_service import tokenize_words, segment_sentences
from app.services.feature_service import get_unique_words_ratio, get_stopword_ratio

def analyze_style_metrics(text: str) -> Dict[str, Any]:
    """
    Computes style signatures of a text sample.
    """
    words = tokenize_words(text)
    sentences = segment_sentences(text)
    
    words_count = len([w for w in words if w.isalnum()])
    sentence_lengths = [len(tokenize_words(s)) for s in sentences]
    
    avg_sentence_len = sum(sentence_lengths) / len(sentences) if sentences else 0.0
    vocab_richness = get_unique_words_ratio(words)
    stopword_ratio = get_stopword_ratio(words)
    
    # Sentence length variance (raw)
    sentence_len_std = 0.0
    if len(sentence_lengths) > 1:
        variance = sum((l - avg_sentence_len) ** 2 for l in sentence_lengths) / (len(sentence_lengths) - 1)
        sentence_len_std = float(np.sqrt(variance))
        
    return {
        "avg_sentence_length": float(avg_sentence_len),
        "vocabulary_richness": float(vocab_richness),
        "stopword_ratio": float(stopword_ratio),
        "sentence_length_std": float(sentence_len_std),
        "word_count": int(words_count)
    }

def train_writing_profile(samples: List[str]) -> Dict[str, Any]:
    """
    Creates a centroid profile from multiple writing samples.
    """
    if not samples:
        return {}
        
    # 1. TF-IDF vectorization
    vectorizer = TfidfVectorizer(max_features=500, stop_words='english')
    tfidf_matrix = vectorizer.fit_transform(samples)
    
    # Calculate centroid vector (mean across all sample vectors)
    centroid_vector = tfidf_matrix.mean(axis=0).tolist()[0]
    vocabulary = list(vectorizer.vocabulary_.keys())
    
    # 2. Average stylistic metrics
    metrics_list = [analyze_style_metrics(s) for s in samples]
    
    avg_sentence_length = sum(m["avg_sentence_length"] for m in metrics_list) / len(samples)
    vocabulary_richness = sum(m["vocabulary_richness"] for m in metrics_list) / len(samples)
    stopword_ratio = sum(m["stopword_ratio"] for m in metrics_list) / len(samples)
    sentence_length_std = sum(m["sentence_length_std"] for m in metrics_list) / len(samples)
    
    return {
        "tfidf_centroid": centroid_vector,
        "vocabulary": vocabulary,
        "avg_sentence_length": float(avg_sentence_length),
        "vocabulary_richness": float(vocabulary_richness),
        "style_metrics": {
            "stopword_ratio": float(stopword_ratio),
            "sentence_length_std": float(sentence_length_std)
        }
    }

def calculate_style_deviation(text: str, profile: Dict[str, Any]) -> float:
    """
    Compares text against a writing profile and returns a deviation score (0.0 to 100.0).
    A deviation of 100% means the text is completely different in style.
    """
    if not profile:
        return 0.0
        
    current_metrics = analyze_style_metrics(text)
    
    # 1. Metric deviations (percentage difference, normalized)
    def pct_diff(curr, prof):
        if prof == 0:
            return 0.0
        return min(abs(curr - prof) / prof, 1.0)
        
    dev_sent_len = pct_diff(current_metrics["avg_sentence_length"], profile["avg_sentence_length"])
    dev_vocab = pct_diff(current_metrics["vocabulary_richness"], profile["vocabulary_richness"])
    
    prof_style = profile.get("style_metrics", {})
    dev_stopword = pct_diff(current_metrics["stopword_ratio"], prof_style.get("stopword_ratio", 0.45))
    dev_std = pct_diff(current_metrics["sentence_length_std"], prof_style.get("sentence_length_std", 5.0))
    
    # Stylistic metric deviation (mean of component deviations)
    style_metric_dev = (dev_sent_len + dev_vocab + dev_stopword + dev_std) / 4.0
    
    # 2. Content similarity via vocabulary/semantic comparison
    cosine_sim = 0.5
    try:
        # Re-vectorize current text matching profile vocabulary
        vocab = profile.get("vocabulary", [])
        if vocab:
            vectorizer = TfidfVectorizer(vocabulary=vocab, stop_words='english')
            current_vector = vectorizer.fit_transform([text]).toarray()[0]
            
            centroid = np.array(profile["tfidf_centroid"])
            # Match sizes
            if len(current_vector) == len(centroid):
                sim = cosine_similarity([current_vector], [centroid])[0][0]
                cosine_sim = float(sim)
    except Exception as e:
        print(f"Error calculating cosine similarity for writing profile: {e}")
        
    # Vocabulary deviation is opposite of cosine similarity
    vocab_deviation = 1.0 - cosine_sim
    
    # Combine metric deviations (50%) and vocabulary deviations (50%)
    final_deviation = 0.5 * style_metric_dev + 0.5 * vocab_deviation
    
    # Convert to 0-100 range
    return round(min(max(final_deviation * 100.0, 0.0), 100.0), 1)
