import re
from typing import Dict, Any, List

def check_citation_risk(text: str) -> Dict[str, Any]:
    flags = []
    
    # Simple regex for (Author, YYYY)
    author_year_pattern = re.compile(r'\([A-Za-z]+(?: et al\.)?, \d{4}\)')
    bracket_pattern = re.compile(r'\[\d+\]')
    doi_pattern = re.compile(r'10\.\d{4,9}/[-._;()/:A-Z0-9]+', re.I)
    
    in_text_ay = author_year_pattern.findall(text)
    in_text_brackets = bracket_pattern.findall(text)
    dois = doi_pattern.findall(text)
    
    has_bibliography = bool(re.search(r'\b(References|Bibliography|Works Cited)\b', text, re.I))
    
    in_text_all = in_text_ay + in_text_brackets
    
    # Deduplicate but count repeats
    citation_counts = {}
    for c in in_text_all:
        citation_counts[c] = citation_counts.get(c, 0) + 1
        
    for c, count in citation_counts.items():
        if count > 5:
            flags.append(f"Suspiciously high repetition of citation {c} ({count} times).")
            
    if in_text_all and not has_bibliography:
        flags.append("In-text citations found, but no bibliography/references section detected.")
        
    if has_bibliography and not in_text_all:
        flags.append("Bibliography/References section detected, but no in-text citations found.")
        
    for doi in dois:
        if not re.match(r'^10\.\d{4,9}/[-._;()/:A-Za-z0-9]+$', doi):
            flags.append(f"Potentially malformed DOI pattern detected: {doi}")
            
    # Calculate simple risk score
    risk_score = min(len(flags) * 20, 100)
    
    if not in_text_all and not has_bibliography:
        risk_score = 0 # No citations used at all
        
    flags.append("This checks structural formatting only. Online verification not included.")
    
    return {
        "citation_risk_score": risk_score,
        "citation_flags": flags
    }
