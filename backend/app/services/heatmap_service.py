"""
Deprecated.
Paragraph segmentation and scoring is now handled natively by app.pipeline.
This file remains as a pass-through to prevent import errors in older code.
"""
from typing import List, Dict, Any

def generate_heatmap_data(text: str) -> List[Dict[str, Any]]:
    # This function is no longer called by detection_service.py
    # returning empty list if called by mistake.
    return []
