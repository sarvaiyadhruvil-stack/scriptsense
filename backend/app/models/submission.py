# MongoDB Submission document structure description
# {
#     "_id": ObjectId,
#     "user_id": str (ObjectId of the student),
#     "file_name": str,
#     "file_type": str (pdf | png | jpg | jpeg),
#     "file_size": int (in bytes),
#     "extracted_text": str,
#     "ai_probability": float (0.0 to 100.0),
#     "human_probability": float (0.0 to 100.0),
#     "confidence_level": str ("Low" | "Medium" | "High"),
#     "reliability_score": int (0 to 100),
#     "explanations": List[str],
#     "prompt_leakage_flags": List[str],
#     "sentence_analysis": List[Dict],
#     "model_scores": Dict,
#     "heatmap_data": List[Dict],
#     "report_path": Optional[str],
#     "created_at": datetime
# }
