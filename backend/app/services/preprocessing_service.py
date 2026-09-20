import re
import spacy
import nltk
from typing import List

# Lazy loaded SpaCy NLP model
_nlp = None

def get_nlp():
    global _nlp
    if _nlp is None:
        try:
            _nlp = spacy.load("en_core_web_sm")
        except OSError:
            print("Downloading spaCy model 'en_core_web_sm'...")
            try:
                from spacy.cli import download as spacy_download
                spacy_download("en_core_web_sm")
                _nlp = spacy.load("en_core_web_sm")
            except Exception as e:
                print(f"Failed to load or download spaCy model: {e}")
                # Fallback to a basic pipeline or mock
                _nlp = spacy.blank("en")
    return _nlp

# Initialize NLTK resources
def initialize_nltk():
    for resource, path in [('punkt_tab', 'tokenizers/punkt_tab'), ('punkt', 'tokenizers/punkt')]:
        try:
            nltk.data.find(path)
        except LookupError:
            try:
                nltk.download(resource, quiet=True)
            except Exception:
                pass
    try:
        nltk.data.find('corpora/stopwords')
    except LookupError:
        nltk.download('stopwords', quiet=True)

initialize_nltk()

import unicodedata

def clean_text(text: str) -> str:
    """
    1-5: Preprocessing Pipeline
    """
    if not text:
        return ""
    
    # 2. Normalize unicode (NFKC)
    text = unicodedata.normalize('NFKC', text)
    
    # 3. Fix broken line breaks (PDF artifact cleanup)
    # Replaces single newlines that are not preceded by a period, question mark, etc., with a space.
    # We must be careful not to destroy actual paragraphs (double newlines).
    text = re.sub(r'(?<!\n)\n(?!\n)(?<![.?!])', ' ', text)
    
    # 4. Remove repeated whitespace (except newlines)
    text = re.sub(r'[ \t\r\f\v]+', ' ', text)
    
    # 5. Remove duplicate consecutive lines
    lines = text.split('\n')
    cleaned_lines = []
    for line in lines:
        if not cleaned_lines or line != cleaned_lines[-1]:
            cleaned_lines.append(line)
    
    text = '\n'.join(cleaned_lines)
    
    # Remove control characters except newlines
    text = "".join(ch for ch in text if ch.isprintable() or ch == '\n')
    return text.strip()

def segment_sentences(text: str) -> List[str]:
    """
    Segments text into sentences using spaCy. Falls back to regex if spaCy fails.
    """
    cleaned = clean_text(text)
    if not cleaned:
        return []
    
    try:
        nlp = get_nlp()
        # Process in chunks if extremely long to avoid spaCy OOM / token limit issues
        max_length = 1000000
        if len(cleaned) > max_length:
            # Simple fallback split for massive texts
            sentences = []
            for chunk in [cleaned[i:i+max_length] for i in range(0, len(cleaned), max_length)]:
                doc = nlp(chunk)
                sentences.extend([sent.text.strip() for sent in doc.sents if sent.text.strip()])
            return sentences
        
        doc = nlp(cleaned)
        return [sent.text.strip() for sent in doc.sents if sent.text.strip()]
    except Exception as e:
        print(f"spaCy sentence segmentation failed: {e}. Falling back to regex splitting.")
        # Fallback regex sentence segmentation
        sentence_endings = re.compile(r'(?<!\w\.\w.)(?<![A-Z][a-z]\.)(?<=\.|\?)\s')
        parts = sentence_endings.split(cleaned)
        return [p.strip() for p in parts if p.strip()]

def tokenize_words(text: str) -> List[str]:
    """
    Tokenizes text into words using NLTK word_tokenize.
    """
    cleaned = clean_text(text)
    if not cleaned:
        return []
    try:
        from nltk.tokenize import word_tokenize
        return word_tokenize(cleaned)
    except Exception as e:
        print(f"NLTK word tokenization failed: {e}. Falling back to regex word tokenization.")
        return re.findall(r'\b\w+\b', cleaned)
