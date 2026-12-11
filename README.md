# Transfer Certificate Management System

Add students, issue a Transfer Certificate, and download it as a PDF generated straight from MongoDB.

**Stack:** Python (Flask) · MongoDB (PyMongo) · ReportLab (PDF) · HTML + CSS

## Project structure

```
tc_system/
├── app.py              # Flask routes
├── config.py           # Mongo URI, DB name, secret key
├── db.py               # MongoDB connection, indexes, TC numbering
├── pdf_generator.py    # Builds the TC PDF
├── seed.py             # Optional sample students
├── requirements.txt
├── DATABASE.md         # Full database documentation
├── templates/          # HTML pages (base, dashboard, students, forms, register, settings)
└── static/style.css    # "Paper & Seal" theme
```

## Run it

```bash
cd tc_system
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt

# make sure MongoDB is running (mongod), then:
python seed.py                  # optional: adds 4 sample students
python app.py
```

Open http://127.0.0.1:5000

The admin login defaults to username `admin` and password `admin123`. Set
`ADMIN_USERNAME`, `ADMIN_PASSWORD`, and `SECRET_KEY` environment variables for
a secure deployment.

To use MongoDB Atlas or another host, set `MONGO_URI` before starting:
```bash
export MONGO_URI="mongodb+srv://user:pass@cluster.mongodb.net"
```
The app and `seed.py` use `DB_NAME` from `config.py` as well; by default, sample students are written to `tc_system.students` on local MongoDB.

## How it works

1. **School** page: set the school name, address and affiliation printed on the certificate.
2. **Students**: add students (or run `seed.py`).
3. Click **Issue TC** on an active student, fill the leaving details and confirm.
4. **TC Register**: open or download the PDF. **Duplicate** prints a copy with a "DUPLICATE" watermark and counts how many were printed.

Each TC stores a frozen copy of the student's details, so later edits never change an issued certificate. TC numbers (`TC-2026-0001`, ...) are generated atomically per year.
