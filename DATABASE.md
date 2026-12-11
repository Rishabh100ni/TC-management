# Database Details — Transfer Certificate Management System

**Database engine:** MongoDB (via PyMongo)
**Database name:** `tc_system` (change in `config.py` or with the `DB_NAME` environment variable)
**Connection string:** `mongodb://localhost:27017` (change with `MONGO_URI`)

The app creates all collections and indexes automatically on first start (`db.ensure_indexes()`), so no manual setup is required.

---

## Collections overview

| Collection   | Purpose                                              |
|--------------|------------------------------------------------------|
| `students`   | Master register of every student                     |
| `tc_records` | One document per issued Transfer Certificate         |
| `counters`   | Atomic sequence numbers for TC numbering             |
| `settings`   | School details printed on the certificate header     |

Relationship: `tc_records.admission_no` → `students.admission_no` (one student has at most one original TC).

---

## 1. `students`

| Field            | Type     | Notes                                         |
|------------------|----------|-----------------------------------------------|
| `_id`            | ObjectId | Auto                                          |
| `admission_no`   | string   | **Unique index**                              |
| `name`           | string   | Indexed                                       |
| `father_name`    | string   |                                               |
| `mother_name`    | string   |                                               |
| `gender`         | string   | Male / Female / Other                         |
| `dob`            | string   | `YYYY-MM-DD`                                  |
| `nationality`    | string   | Default `Indian`                              |
| `category`       | string   | Religion / category                           |
| `address`        | string   |                                               |
| `admission_date` | string   | `YYYY-MM-DD`                                  |
| `class_admitted` | string   | Class at admission                            |
| `current_class`  | string   |                                               |
| `status`         | string   | `active` or `transferred` (indexed)           |
| `left_on`        | string   | Set when the TC is issued                     |
| `created_at`     | date     | UTC                                           |

Example:
```json
{
  "admission_no": "A-1001",
  "name": "Aarav Sharma",
  "father_name": "Rakesh Sharma",
  "mother_name": "Neha Sharma",
  "gender": "Male",
  "dob": "2012-05-14",
  "nationality": "Indian",
  "category": "General",
  "address": "Raipur, Chhattisgarh",
  "admission_date": "2018-04-02",
  "class_admitted": "1",
  "current_class": "8",
  "status": "active"
}
```

## 2. `tc_records`

A TC stores a **frozen snapshot** of the student (`student`), so editing the student later never changes a certificate that was already issued.

| Field                | Type     | Notes                                              |
|----------------------|----------|----------------------------------------------------|
| `_id`                | ObjectId | Auto                                               |
| `tc_no`              | string   | e.g. `TC-2026-0001`, **unique index**              |
| `admission_no`       | string   | Indexed, links to `students`                       |
| `student`            | object   | Snapshot of the student at the time of issue       |
| `class_last_studied` | string   |                                                    |
| `promotion_class`    | string   | Class the student qualified for                    |
| `fees_status`        | string   | `All dues cleared` / `Dues pending`                |
| `date_of_leaving`    | string   | `YYYY-MM-DD`                                       |
| `reason`             | string   | Reason for leaving                                 |
| `conduct`            | string   | Good / Very Good / Excellent / Satisfactory        |
| `remarks`            | string   |                                                    |
| `issued_on`          | string   | `YYYY-MM-DD`                                       |
| `duplicates_printed` | int      | Incremented each time a duplicate PDF is opened    |
| `created_at`         | date     | UTC                                                |

## 3. `counters`

```json
{ "_id": "tc_2026", "seq": 12 }
```
One document per year. `find_one_and_update` with `$inc` makes numbering atomic, so two clerks can never receive the same TC number.

## 4. `settings`

```json
{
  "_id": "school",
  "name": "Sunrise Public School",
  "address": "Civil Lines, Raipur, Chhattisgarh - 492001",
  "affiliation": "CBSE Affiliation No. 3300000",
  "school_code": "SPS-001",
  "phone": "+91 771 000 0000",
  "principal": "Principal"
}
```
Editable from the **School** page in the app.

---

## Indexes created automatically

```javascript
db.students.createIndex({ admission_no: 1 }, { unique: true })
db.students.createIndex({ name: 1 })
db.students.createIndex({ status: 1 })
db.tc_records.createIndex({ tc_no: 1 }, { unique: true })
db.tc_records.createIndex({ admission_no: 1 })
```

## Useful mongosh queries

```javascript
use tc_system

// All active students
db.students.find({ status: "active" })

// TCs issued in 2026
db.tc_records.find({ tc_no: /^TC-2026-/ })

// Students who left with dues pending
db.tc_records.find({ fees_status: "Dues pending" }, { tc_no: 1, "student.name": 1 })

// Reset everything (careful!)
db.dropDatabase()
```
