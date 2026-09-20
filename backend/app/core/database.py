import os
import json
from motor.motor_asyncio import AsyncIOMotorClient
from app.core.config import settings
from bson import ObjectId

class MockCursor:
    def __init__(self, data):
        self.data = data
        self.index = 0

    def sort(self, key, direction=1):
        reverse = (direction == -1)
        def sort_key(x):
            val = x.get(key)
            if val is None:
                return ""
            return str(val)
        try:
            self.data.sort(key=sort_key, reverse=reverse)
        except Exception:
            pass
        return self

    async def to_list(self, length=None):
        if length is not None:
            return self.data[:length]
        return self.data

    def __aiter__(self):
        return self

    async def __anext__(self):
        if self.index >= len(self.data):
            raise StopAsyncIteration
        val = self.data[self.index]
        self.index += 1
        return val

class MockInsertResult:
    def __init__(self, inserted_id):
        self.inserted_id = inserted_id

class MockInsertManyResult:
    def __init__(self, inserted_ids):
        self.inserted_ids = inserted_ids

class MockUpdateResult:
    def __init__(self, modified_count):
        self.modified_count = modified_count

class MockDeleteResult:
    def __init__(self, deleted_count):
        self.deleted_count = deleted_count

class MockCollection:
    def __init__(self, db_file, collection_name):
        self.db_file = db_file
        self.name = collection_name

    def _load_data(self):
        if not os.path.exists(self.db_file):
            return {}
        try:
            with open(self.db_file, 'r', encoding='utf-8') as f:
                content = f.read()
                if not content:
                    return {}
                data = json.loads(content)
                # Parse ObjectIds and datetimes
                for coll in data:
                    for doc in data[coll]:
                        if "_id" in doc and isinstance(doc["_id"], dict) and "$oid" in doc["_id"]:
                            doc["_id"] = ObjectId(doc["_id"]["$oid"])
                        for k, v in list(doc.items()):
                            if isinstance(v, dict) and "$date" in v:
                                from datetime import datetime
                                doc[k] = datetime.fromisoformat(v["$date"].replace('Z', '+00:00'))
                            elif isinstance(v, str) and v.endswith('Z') and len(v) >= 19:
                                from datetime import datetime
                                try:
                                    doc[k] = datetime.fromisoformat(v.replace('Z', '+00:00'))
                                except:
                                    pass
                return data
        except Exception as e:
            print(f"Error loading mock database: {e}")
            return {}

    def _save_data(self, data):
        class MockEncoder(json.JSONEncoder):
            def default(self, obj):
                if isinstance(obj, ObjectId):
                    return {"$oid": str(obj)}
                from datetime import datetime
                if isinstance(obj, datetime):
                    return {"$date": obj.isoformat()}
                return super().default(obj)
        try:
            with open(self.db_file, 'w', encoding='utf-8') as f:
                json.dump(data, f, cls=MockEncoder, indent=2)
        except Exception as e:
            print(f"Error saving mock database: {e}")

    def _matches(self, doc, query):
        if not query:
            return True
        for k, v in query.items():
            doc_val = doc.get(k)
            if isinstance(v, dict):
                for op, op_val in v.items():
                    if op == "$gte":
                        if doc_val is None or doc_val < op_val: return False
                    elif op == "$lte":
                        if doc_val is None or doc_val > op_val: return False
                    elif op == "$gt":
                        if doc_val is None or doc_val <= op_val: return False
                    elif op == "$lt":
                        if doc_val is None or doc_val >= op_val: return False
                    elif op == "$ne":
                        if doc_val == op_val: return False
                    elif op == "$in":
                        if doc_val not in op_val: return False
                    elif op == "$nin":
                        if doc_val in op_val: return False
                    elif op == "$exists":
                        exists_expected = bool(op_val)
                        exists_actual = (k in doc)
                        if exists_actual != exists_expected: return False
                    elif op == "$size":
                        if not isinstance(doc_val, list) or len(doc_val) != op_val: return False
                    elif op == "$not":
                        if self._matches(doc, {k: op_val}): return False
            elif k == "$or" and isinstance(v, list):
                any_match = False
                for sub_q in v:
                    if self._matches(doc, sub_q):
                        any_match = True
                        break
                if not any_match:
                    return False
            else:
                if isinstance(doc_val, ObjectId) and isinstance(v, str):
                    if str(doc_val) != v: return False
                elif isinstance(doc_val, str) and isinstance(v, ObjectId):
                    if doc_val != str(v): return False
                elif doc_val != v:
                    return False
        return True

    async def find_one(self, query):
        data = self._load_data()
        docs = data.get(self.name, [])
        for doc in docs:
            if self._matches(doc, query):
                return doc
        return None

    def find(self, query=None):
        data = self._load_data()
        docs = data.get(self.name, [])
        matched = []
        for doc in docs:
            if self._matches(doc, query):
                matched.append(doc)
        return MockCursor(matched)

    async def insert_one(self, doc):
        data = self._load_data()
        if self.name not in data:
            data[self.name] = []
        if "_id" not in doc:
            doc["_id"] = ObjectId()
        doc_copy = dict(doc)
        data[self.name].append(doc_copy)
        self._save_data(data)
        return MockInsertResult(doc_copy["_id"])

    async def insert_many(self, docs):
        data = self._load_data()
        if self.name not in data:
            data[self.name] = []
        inserted_ids = []
        for doc in docs:
            if "_id" not in doc:
                doc["_id"] = ObjectId()
            doc_copy = dict(doc)
            data[self.name].append(doc_copy)
            inserted_ids.append(doc_copy["_id"])
        self._save_data(data)
        return MockInsertManyResult(inserted_ids)

    async def update_one(self, query, update):
        data = self._load_data()
        docs = data.get(self.name, [])
        modified = 0
        for doc in docs:
            if self._matches(doc, query):
                if "$set" in update:
                    for k, v in update["$set"].items():
                        doc[k] = v
                modified = 1
                break
        if modified:
            self._save_data(data)
        return MockUpdateResult(modified)

    async def update_many(self, query, update):
        data = self._load_data()
        docs = data.get(self.name, [])
        modified = 0
        for doc in docs:
            if self._matches(doc, query):
                if "$set" in update:
                    for k, v in update["$set"].items():
                        doc[k] = v
                modified += 1
        if modified > 0:
            self._save_data(data)
        return MockUpdateResult(modified)

    async def replace_one(self, query, replacement):
        data = self._load_data()
        docs = data.get(self.name, [])
        modified = 0
        for i, doc in enumerate(docs):
            if self._matches(doc, query):
                if "_id" not in replacement:
                    replacement["_id"] = doc["_id"]
                docs[i] = replacement
                modified = 1
                break
        if modified:
            self._save_data(data)
        return MockUpdateResult(modified)

    async def delete_one(self, query):
        data = self._load_data()
        docs = data.get(self.name, [])
        deleted = 0
        for i, doc in enumerate(docs):
            if self._matches(doc, query):
                docs.pop(i)
                deleted = 1
                break
        if deleted:
            self._save_data(data)
        return MockDeleteResult(deleted)

    async def delete_many(self, query):
        data = self._load_data()
        docs = data.get(self.name, [])
        initial_len = len(docs)
        remaining = [doc for doc in docs if not self._matches(doc, query)]
        data[self.name] = remaining
        deleted = initial_len - len(remaining)
        if deleted > 0:
            self._save_data(data)
        return MockDeleteResult(deleted)

    async def count_documents(self, query):
        data = self._load_data()
        docs = data.get(self.name, [])
        count = sum(1 for doc in docs if self._matches(doc, query))
        return count

    def aggregate(self, pipeline):
        data = self._load_data()
        docs = data.get(self.name, [])
        result = docs
        for stage in pipeline:
            if "$match" in stage:
                match_spec = stage["$match"]
                result = [doc for doc in result if self._matches(doc, match_spec)]
            elif "$limit" in stage:
                limit_val = stage["$limit"]
                result = result[:limit_val]
            elif "$group" in stage:
                group_spec = stage["$group"]
                if "avg_score" in group_spec and "$avg" in group_spec["avg_score"]:
                    field_name = group_spec["avg_score"]["$avg"].replace("$", "")
                    scores = [d.get(field_name, 0.0) for d in result if d.get(field_name) is not None]
                    avg_val = sum(scores) / len(scores) if scores else 0.0
                    result = [{"_id": None, "avg_score": avg_val}]
                elif "avg_score_platform" in group_spec and "$avg" in group_spec["avg_score_platform"]:
                    field_name = group_spec["avg_score_platform"]["$avg"].replace("$", "")
                    scores = [d.get(field_name, 0.0) for d in result if d.get(field_name) is not None]
                    avg_val = sum(scores) / len(scores) if scores else 0.0
                    result = [{"_id": None, "avg_score": avg_val}]
                else:
                    group_id_field = group_spec.get("_id")
                    if isinstance(group_id_field, str) and group_id_field.startswith("$"):
                        group_id_field = group_id_field.replace("$", "")
                    
                    groups = {}
                    for doc in result:
                        g_id = doc.get(group_id_field) if group_id_field else None
                        g_id_key = str(g_id) if g_id is not None else None
                        if g_id_key not in groups:
                            groups[g_id_key] = {"_id": g_id, "docs": []}
                        groups[g_id_key]["docs"].append(doc)
                    
                    grouped_results = []
                    for g_id_key, g_info in groups.items():
                        g_doc = {"_id": g_info["_id"]}
                        for field, op_spec in group_spec.items():
                            if field == "_id":
                                continue
                            if isinstance(op_spec, dict):
                                if "$sum" in op_spec:
                                    sum_val = op_spec["$sum"]
                                    if isinstance(sum_val, (int, float)):
                                        g_doc[field] = sum(sum_val for _ in g_info["docs"])
                                    elif isinstance(sum_val, str) and sum_val.startswith("$"):
                                        sum_field = sum_val.replace("$", "")
                                        g_doc[field] = sum(doc.get(sum_field, 0) for doc in g_info["docs"])
                                elif "$avg" in op_spec:
                                    avg_val = op_spec["$avg"]
                                    if isinstance(avg_val, str) and avg_val.startswith("$"):
                                        avg_field = avg_val.replace("$", "")
                                        vals = [doc.get(avg_field) for doc in g_info["docs"] if doc.get(avg_field) is not None]
                                        g_doc[field] = sum(vals) / len(vals) if vals else 0.0
                        grouped_results.append(g_doc)
                    result = grouped_results
            elif "$lookup" in stage:
                lookup = stage["$lookup"]
                from_coll = lookup["from"]
                local_field = lookup["let"]["student_id_str"].replace("$", "")
                foreign_docs = data.get(from_coll, [])
                for doc in result:
                    local_val = doc.get(local_field)
                    matched_foreign = []
                    for f_doc in foreign_docs:
                        if str(f_doc.get("_id")) == str(local_val) or f_doc.get("email") == str(local_val):
                            matched_foreign.append(f_doc)
                    doc[lookup["as"]] = matched_foreign
            elif "$unwind" in stage:
                unwind_field = stage["$unwind"]["path"].replace("$", "")
                unwound = []
                for doc in result:
                    arr = doc.get(unwind_field, [])
                    if isinstance(arr, list) and arr:
                        for item in arr:
                            d_copy = dict(doc)
                            d_copy[unwind_field] = item
                            unwound.append(d_copy)
                    elif isinstance(arr, list) and not arr:
                        if stage["$unwind"].get("preserveNullAndEmptyArrays"):
                            d_copy = dict(doc)
                            d_copy[unwind_field] = None
                            unwound.append(d_copy)
                    else:
                        d_copy = dict(doc)
                        d_copy[unwind_field] = arr
                        unwound.append(d_copy)
                result = unwound
            elif "$sort" in stage:
                sort_spec = stage["$sort"]
                for sort_k, sort_dir in sort_spec.items():
                    reverse = sort_dir == -1
                    result.sort(key=lambda x: str(x.get(sort_k, "")), reverse=reverse)
        return MockCursor(result)

class MockDatabase:
    def __init__(self, db_file):
        self.db_file = db_file
        self.collections = {}

    def __getitem__(self, name):
        if name not in self.collections:
            self.collections[name] = MockCollection(self.db_file, name)
        return self.collections[name]

    def __getattr__(self, name):
        return self[name]

class MockMotorClient:
    def __init__(self, uri, db_file="mock_db.json"):
        self.uri = uri
        self.db_file = db_file
        self.db = MockDatabase(db_file)

    def __getitem__(self, name):
        return self.db

    def close(self):
        pass

class MongoDB:
    client = None

db_client = MongoDB()

async def connect_to_mongo():
    try:
        # Check connection with a 2-second timeout
        db_client.client = AsyncIOMotorClient(settings.MONGO_URI, serverSelectionTimeoutMS=2000)
        # Try pinging database
        await db_client.client.admin.command('ping')
        print("Connected to MongoDB database successfully.")
    except Exception as e:
        print(f"Unable to connect to MongoDB server: {e}. Falling back to persistent JSON-file mock database...")
        db_client.client = MockMotorClient(settings.MONGO_URI)

async def close_mongo_connection():
    if db_client.client:
        db_client.client.close()
        print("Disconnected from MongoDB.")

async def get_database():
    if hasattr(db_client.client, "db"):
        return db_client.client.db
    # Extract DB name from URI or fallback to default
    db_name = settings.MONGO_URI.split("/")[-1] if "/" in settings.MONGO_URI.replace("mongodb://", "") else "scriptsense"
    return db_client.client[db_name]

