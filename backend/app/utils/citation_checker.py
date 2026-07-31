import re
from typing import List, Dict, Any

def check_citations(text: str) -> Dict[str, Any]:
    """
    Checks the document for citation styling and validity.
    Finds in-text citations (like [1], (Author, Year)) and matches them against references.
    Identifies placeholder/hallucination flags.
    """
    findings = []
    has_citations = False
    unmatched_count = 0
    suspicious_citations = []
    
    # Try to find bibliography/references section
    bib_match = re.search(r'(references|bibliography|works cited)\b', text, re.IGNORECASE)
    has_bibliography = bib_match is not None
    
    # 1. Parse parenthetical citations (Name, Year)
    parenthetical_citations = re.findall(r'\(([A-Z][a-zA-Z\s]+,\s*(?:19|20)\d{2})\)', text)
    # 2. Parse bracketed citations [1], [2], [1-3]
    bracketed_citations = re.findall(r'\[(\d+)\]', text)
    
    citation_set = set()
    for citation in parenthetical_citations:
        citation_set.add(citation)
    for citation in bracketed_citations:
        citation_set.add(f"[{citation}]")
        
    if citation_set:
        has_citations = True
        
    # Check for hallucinated reference indicators
    # Examples: repeating the same template, futuristic years, empty URLs, lorem ipsum in references
    references_text = ""
    if bib_match:
        references_text = text[bib_match.start():]
        
    # Check for futuristic years (e.g. 2028-2099)
    future_years = re.findall(r'\b(20[3-9]\d)\b', text)
    if future_years:
        for y in future_years:
            suspicious_citations.append(f"Futuristic citation year detected: {y}")
            findings.append(f"Suspicious future year '{y}' in text or references (potential hallucination).")
            
    # Check for placeholder URLs
    placeholders = ["example.com", "yourdomain.com", "url-here", "doi-here"]
    for p in placeholders:
        if p in references_text.lower():
            findings.append(f"Placeholder reference element detected: '{p}'")
            
    # If there's citations but no bibliography
    if has_citations and not has_bibliography:
        findings.append("In-text citations were found, but no bibliography/references section was detected.")
        unmatched_count = len(citation_set)
    elif has_citations and has_bibliography:
        # Check matching
        for cit in citation_set:
            # simple check: does the author name or citation index appear in the reference section?
            clean_cit = cit.strip("()[]")
            if "," in clean_cit:
                author = clean_cit.split(",")[0].strip()
            else:
                author = clean_cit
                
            if author.lower() not in references_text.lower():
                unmatched_count += 1
                suspicious_citations.append(f"Unresolved citation: {cit}")
                
        if unmatched_count > 0:
            findings.append(f"{unmatched_count} in-text citation(s) could not be resolved in the references list.")
            
    # Calculate a citation risk score (0 to 100, where higher is worse risk)
    risk_score = 0.0
    if has_citations:
        base_risk = (unmatched_count / len(citation_set)) * 50 if len(citation_set) > 0 else 0
        risk_score += base_risk
    if suspicious_citations:
        risk_score += min(len(suspicious_citations) * 15, 50)
        
    # Cap risk score
    risk_score = min(risk_score, 100.0)
    
    return {
        "has_citations": has_citations,
        "has_bibliography": has_bibliography,
        "citation_count": len(citation_set),
        "unmatched_count": unmatched_count,
        "suspicious_citations": suspicious_citations,
        "findings": findings,
        "citation_risk_score": risk_score
    }
