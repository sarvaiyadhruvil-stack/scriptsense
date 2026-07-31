"""
Citation signal detector.
Critical: NEVER sets citation_score=0 for missing citations.
Returns citation_missing=True if no citations detected, and citation_score=None.
"""
import re
from typing import Dict, Any, Optional

# Citation pattern regexes
AUTHOR_YEAR_PATTERN = re.compile(r'\([A-Za-z][A-Za-z]+(?:\s+et al\.?)?,\s*\d{4}\)')
BRACKET_PATTERN = re.compile(r'\[\d+(?:,\s*\d+)*\]')
DOI_PATTERN = re.compile(r'10\.\d{4,9}/[-._;()/:A-Za-z0-9]+')
URL_PATTERN = re.compile(r'https?://[\w./-]+')
BIBLIOGRAPHY_PATTERN = re.compile(r'\b(References|Bibliography|Works Cited|Literature Cited)\b', re.I)


def score_citation(text: str) -> Dict[str, Any]:
    """
    Detects citation patterns and returns:
        - citation_score: float in [0,1] if citations exist (higher = more suspicious structure)
        - citation_missing: True if no citations detected at all

    CRITICAL: If citation_missing=True, citation_score is None (not 0).
    The meta-classifier handles missing values explicitly.
    """
    in_text_ay = AUTHOR_YEAR_PATTERN.findall(text)
    in_text_brackets = BRACKET_PATTERN.findall(text)
    dois = DOI_PATTERN.findall(text)
    urls = URL_PATTERN.findall(text)
    has_bibliography = bool(BIBLIOGRAPHY_PATTERN.search(text))

    all_citations = in_text_ay + in_text_brackets
    has_citations = bool(all_citations or dois)

    if not has_citations and not has_bibliography:
        # No citations at all — citation feature is missing
        return {
            "citation_score": None,  # NOT 0.0
            "citation_missing": True,
            "has_bibliography": False,
            "citation_count": 0,
            "flags": [],
        }

    # Citations exist: compute a suspicion score
    flags = []
    risk = 0.0

    # Count citations
    citation_count = len(all_citations)
    doi_count = len(dois)

    # Citation present but no bibliography
    if all_citations and not has_bibliography:
        flags.append("In-text citations found but no bibliography section.")
        risk += 0.3

    # Bibliography but no in-text
    if has_bibliography and not all_citations:
        flags.append("Bibliography found but no in-text citations.")
        risk += 0.2

    # Suspiciously repeated citations
    if citation_count > 0:
        cite_counts = {}
        for c in all_citations:
            cite_counts[c] = cite_counts.get(c, 0) + 1
        max_repeat = max(cite_counts.values())
        if max_repeat > 5:
            flags.append(f"Citation repeated {max_repeat} times — possible hallucination.")
            risk += 0.3

    # Malformed DOIs
    for doi in dois:
        if not re.match(r'^10\.\d{4,9}/[-._;()/:A-Za-z0-9]+$', doi):
            flags.append(f"Malformed DOI: {doi}")
            risk += 0.15

    citation_score = round(min(max(risk, 0.0), 1.0), 4)

    return {
        "citation_score": citation_score,
        "citation_missing": False,
        "has_bibliography": has_bibliography,
        "citation_count": citation_count,
        "flags": flags,
    }
