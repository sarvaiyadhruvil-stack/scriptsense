from bson import ObjectId
from datetime import datetime
from typing import Any, Dict

def serialize_mongo_doc(doc: Dict[str, Any]) -> Dict[str, Any]:
    """
    Serializes a MongoDB document, converting ObjectIds to strings
    and formatting datetimes.
    """
    if doc is None:
        return None
    
    serialized = {}
    for key, value in doc.items():
        if key == "_id":
            serialized["id"] = str(value)
        elif isinstance(value, ObjectId):
            serialized[key] = str(value)
        elif isinstance(value, datetime):
            serialized[key] = value.isoformat()
        elif isinstance(value, dict):
            serialized[key] = serialize_mongo_doc(value)
        elif isinstance(value, list):
            serialized[key] = [
                serialize_mongo_doc(item) if isinstance(item, dict) else (str(item) if isinstance(item, ObjectId) else item)
                for item in value
            ]
        else:
            serialized[key] = value
    return serialized
