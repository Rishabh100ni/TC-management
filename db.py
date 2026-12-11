"""MongoDB connection and small data helpers."""
from datetime import datetime

from pymongo import MongoClient, ASCENDING, ReturnDocument

import config

class srv:
    ...

class mongodb:
    ...

client = MongoClient("mongodb+srv://rishabhsoni76930_db_user:1D4lWBr6fJVZ4NU4@cluster0.bdodcr3.mongodb.net", serverSelectionTimeoutMS=4000)
db = client[("Cluster0")]

students = db["students"]
tc_records = db["tc_records"]
counters = db["counters"]
settings = db["settings"]

DEFAULT_SCHOOL = {
    "_id": "school",
    "name": "Sunrise Public School",
    "address": "Civil Lines, Raipur, Chhattisgarh - 492001",
    "affiliation": "CBSE Affiliation No. 3300000",
    "school_code": "SPS-001",
    "phone": "+91 771 000 0000",
    "principal": "Principal",
}


def ensure_indexes():
    """Create indexes and seed default settings (safe to run repeatedly)."""
    students.create_index([("admission_no", ASCENDING)], unique=True)
    students.create_index([("name", ASCENDING)])
    students.create_index([("status", ASCENDING)])
    tc_records.create_index([("tc_no", ASCENDING)], unique=True)
    tc_records.create_index([("admission_no", ASCENDING)])
    settings.update_one({"_id": "school"}, {"$setOnInsert": DEFAULT_SCHOOL}, upsert=True)


def get_school():
    return settings.find_one({"_id": "school"}) or DEFAULT_SCHOOL


def save_school(data: dict):
    settings.update_one({"_id": "school"}, {"$set": data}, upsert=True)


def next_tc_number():
    """Atomic, per-year sequential number such as TC-2026-0001."""
    year = datetime.now().year
    doc = counters.find_one_and_update(
        {"_id": f"tc_{year}"},
        {"$inc": {"seq": 1}},
        upsert=True,
        return_document=ReturnDocument.AFTER,
    )
    if doc is None:
        raise RuntimeError("Could not allocate a TC number")
    return f"TC-{year}-{doc['seq']:04d}"
