import re
import importlib
import hmac
from datetime import datetime

from flask import (Flask, abort, flash, redirect, render_template, request,
                   send_file, session, url_for)

try:
    _pymongo_errors = importlib.import_module("pymongo.errors")
    DuplicateKeyError = _pymongo_errors.DuplicateKeyError
    PyMongoError = _pymongo_errors.PyMongoError
except ImportError:
    class DuplicateKeyError(Exception):
        pass

    class PyMongoError(Exception):
        pass

import config
from db import (ensure_indexes, get_school, next_tc_number, save_school,
                students, tc_records)
from pdf_generator import build_tc_pdf, fmt_date

app = Flask(__name__)
app.secret_key = config.SECRET_KEY
app.jinja_env.filters["dmy"] = fmt_date

try:
    ensure_indexes()
except PyMongoError as exc:  # keep the app bootable so the error page can explain
    print(f"[warning] MongoDB not reachable yet: {exc}")

CLASSES = ["Nursery", "LKG", "UKG"] + [str(i) for i in range(1, 13)]


def today():
    return datetime.now().strftime("%Y-%m-%d")


@app.before_request
def require_admin_login():
    if request.endpoint in ("login", "logout", "static"):
        return None
    if not session.get("admin_logged_in"):
        return redirect(url_for("login", next=request.full_path if request.query_string else request.path))


@app.route("/login", methods=["GET", "POST"])
def login():
    if session.get("admin_logged_in"):
        return redirect(url_for("dashboard"))

    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        username_ok = hmac.compare_digest(username, config.ADMIN_USERNAME)
        password_ok = hmac.compare_digest(password, config.ADMIN_PASSWORD)
        if username_ok and password_ok:
            session.clear()
            session["admin_logged_in"] = True
            session["admin_username"] = username
            next_url = request.args.get("next", "")
            if next_url.startswith("/") and not next_url.startswith("//"):
                return redirect(next_url)
            return redirect(url_for("dashboard"))
        flash("Invalid username or password.", "error")

    return render_template("login.html")


@app.route("/logout")
def logout():
    session.clear()
    flash("You have been logged out.", "ok")
    return redirect(url_for("login"))


@app.errorhandler(PyMongoError)
def db_down(exc):
    return render_template("error.html", message=str(exc)), 500


@app.route("/")
def dashboard():
    year = str(datetime.now().year)
    stats = {
        "total": students.count_documents({}),
        "active": students.count_documents({"status": "active"}),
        "issued": tc_records.count_documents({}),
        "this_year": tc_records.count_documents({"tc_no": {"$regex": f"^TC-{year}-"}}),
    }
    recent = list(tc_records.find().sort("created_at", -1).limit(5))
    return render_template("dashboard.html", stats=stats, recent=recent, school=get_school())


@app.route("/students")
def student_list():
    q = request.args.get("q", "").strip()
    status = request.args.get("status", "").strip().lower()
    if status not in ("active", "transferred"):
        status = ""
    query = {}
    if q:
        rx = {"$regex": re.escape(q), "$options": "i"}
        query["$or"] = [{"name": rx}, {"admission_no": rx}, {"father_name": rx}]
    if status in ("active", "transferred"):
        query["status"] = status
    rows = list(students.find(query).sort("name", 1).limit(300))
    return render_template("students.html", rows=rows, q=q, status=status)


@app.route("/students/add", methods=["GET", "POST"])
def student_add():
    if request.method == "POST":
        f = request.form
        doc = {
            "admission_no": f["admission_no"].strip(),
            "name": f["name"].strip(),
            "father_name": f["father_name"].strip(),
            "mother_name": f.get("mother_name", "").strip(),
            "gender": f["gender"],
            "dob": f["dob"],
            "nationality": f.get("nationality", "Indian").strip() or "Indian",
            "category": f.get("category", "").strip(),
            "address": f.get("address", "").strip(),
            "admission_date": f["admission_date"],
            "class_admitted": f["class_admitted"],
            "current_class": f["current_class"],
            "status": "active",
            "created_at": datetime.utcnow(),
        }
        try:
            students.insert_one(doc)
        except DuplicateKeyError:
            flash(f"Admission number {doc['admission_no']} already exists.", "error")
            return render_template("student_form.html", classes=CLASSES, s=doc, today=today())
        flash(f"{doc['name']} added to the register.", "ok")
        return redirect(url_for("student_list"))
    return render_template("student_form.html", classes=CLASSES, s={}, today=today())


@app.route("/tc/issue/<admission_no>", methods=["GET", "POST"])
def tc_issue(admission_no):
    student = students.find_one({"admission_no": admission_no})
    if not student:
        abort(404)
    if student["status"] != "active":
        flash("A TC has already been issued to this student. Use the TC register to print a duplicate.", "error")
        return redirect(url_for("tc_list"))

    if request.method == "POST":
        f = request.form
        tc_no = next_tc_number()
        snapshot = {k: student.get(k) for k in (
            "admission_no", "name", "father_name", "mother_name", "gender", "dob",
            "nationality", "category", "address", "admission_date", "class_admitted")}
        record = {
            "tc_no": tc_no,
            "admission_no": admission_no,
            "student": snapshot,  # frozen copy: later edits never alter an issued TC
            "class_last_studied": f["class_last_studied"],
            "promotion_class": f.get("promotion_class", "").strip(),
            "fees_status": f["fees_status"],
            "date_of_leaving": f["date_of_leaving"],
            "reason": f["reason"].strip(),
            "conduct": f["conduct"],
            "remarks": f.get("remarks", "").strip(),
            "issued_on": today(),
            "duplicates_printed": 0,
            "created_at": datetime.utcnow(),
        }
        tc_records.insert_one(record)
        students.update_one({"_id": student["_id"]},
                            {"$set": {"status": "transferred", "left_on": f["date_of_leaving"]}})
        flash(f"{tc_no} issued for {student['name']}.", "ok")
        return redirect(url_for("tc_list", q=tc_no))

    return render_template("tc_issue.html", s=student, classes=CLASSES, today=today())


@app.route("/tc")
def tc_list():
    q = request.args.get("q", "").strip()
    query = {}
    if q:
        rx = {"$regex": re.escape(q), "$options": "i"}
        query["$or"] = [{"tc_no": rx}, {"admission_no": rx}, {"student.name": rx}]
    rows = list(tc_records.find(query).sort("created_at", -1).limit(300))
    return render_template("tc_list.html", rows=rows, q=q)


@app.route("/tc/<tc_no>/pdf")
def tc_pdf(tc_no):
    record = tc_records.find_one({"tc_no": tc_no})
    if record is None:
        abort(404)
    duplicate = request.args.get("duplicate") == "1"
    if duplicate:
        tc_records.update_one({"_id": record["_id"]}, {"$inc": {"duplicates_printed": 1}})
    pdf = build_tc_pdf(record, get_school(), duplicate=duplicate)
    name = f"{tc_no}{'-duplicate' if duplicate else ''}.pdf"
    return send_file(pdf, mimetype="application/pdf", download_name=name,
                     as_attachment=request.args.get("download") == "1")


@app.route("/settings", methods=["GET", "POST"])
def settings_page():
    if request.method == "POST":
        keys = ("name", "address", "affiliation", "school_code", "phone", "principal")
        save_school({k: request.form.get(k, "").strip() for k in keys})
        flash("School details saved. New PDFs will use them.", "ok")
        return redirect(url_for("settings_page"))
    return render_template("settings.html", school=get_school())


if __name__ == "__main__":
    app.run(debug=True, port=5000)
