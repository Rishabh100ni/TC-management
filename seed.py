"""Optional: load a few sample students.  Run:  python seed.py"""
from datetime import datetime

from db import ensure_indexes, students

ensure_indexes()

SAMPLE = [
    ("A-1001", "Aarav Sharma", "Rakesh Sharma", "Neha Sharma", "Male", "2012-05-14", "General", "2018-04-02", "1", "8"),
    ("A-1002", "Diya Verma", "Manoj Verma", "Sunita Verma", "Female", "2011-11-03", "OBC", "2017-04-03", "1", "9"),
    ("A-1003", "Kabir Singh", "Harpreet Singh", "Gurleen Kaur", "Male", "2010-02-27", "General", "2016-04-04", "1", "10"),
    ("A-1004", "Ananya Patel", "Jignesh Patel", "Meera Patel", "Female", "2013-08-19", "General", "2019-04-01", "2", "7"),
]

added = 0
for adm, name, father, mother, gender, dob, cat, adm_date, cls_adm, cls_now in SAMPLE:
    if students.find_one({"admission_no": adm}):
        continue
    students.insert_one({
        "admission_no": adm, "name": name, "father_name": father, "mother_name": mother,
        "gender": gender, "dob": dob, "nationality": "Indian", "category": cat,
        "address": "Raipur, Chhattisgarh", "admission_date": adm_date,
        "class_admitted": cls_adm, "current_class": cls_now,
        "status": "active", "created_at": datetime.utcnow(),
    })
    added += 1
print(f"Seeded {added} student(s).")
