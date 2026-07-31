# MongoDB Writing Profile document structure description
# {
#     "_id": ObjectId,
#     "user_id": str (ObjectId of the student),
#     "samples": List[Dict[str, Any]],  # List of {text: str, added_at: datetime}
#     "avg_sentence_length": float,
#     "vocabulary_richness": float,
#     "style_metrics": Dict[str, Any],  # Average burstiness, POS distribution, etc.
#     "tfidf_vector": Optional[List[float]],  # Representing the centroid style vector
#     "vocabulary": Optional[List[str]],
#     "updated_at": datetime
# }
