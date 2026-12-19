from datetime import date

from flask import Blueprint, jsonify, request, send_from_directory

from .db import get_db
from .validation import RESPONDED, STATUSES, validate

bp = Blueprint("api", __name__)

SORTS = {
    "newest": "applied_date DESC, id DESC",
    "oldest": "applied_date ASC, id ASC",
    "company": "company COLLATE NOCASE ASC",
}


def row_to_dict(row):
    return {key: row[key] for key in row.keys()}


def error(message, status=400, details=None):
    body = {"error": message}
    if details:
        body["details"] = details
    return jsonify(body), status


@bp.get("/")
def index():
    return send_from_directory(bp.root_path + "/static", "index.html")


@bp.get("/api/applications")
def list_applications():
    clauses, params = [], []

    status = request.args.get("status")
    if status:
        if status not in STATUSES:
            return error("invalid status filter")
        clauses.append("status = ?")
        params.append(status)

    q = request.args.get("q", "").strip()
    if q:
        clauses.append("(company LIKE ? OR role LIKE ?)")
        params.extend([f"%{q}%", f"%{q}%"])

    sort = request.args.get("sort", "newest")
    if sort not in SORTS:
        return error("invalid sort option")

    where = ("WHERE " + " AND ".join(clauses)) if clauses else ""
    rows = get_db().execute(
        f"SELECT * FROM applications {where} ORDER BY {SORTS[sort]}", params
    ).fetchall()
    return jsonify([row_to_dict(r) for r in rows])


@bp.post("/api/applications")
def create_application():
    clean, errors = validate(request.get_json(silent=True))
    if errors:
        return error("validation failed", 422, errors)

    clean.setdefault("status", "applied")
    clean.setdefault("applied_date", date.today().isoformat())

    db = get_db()
    cur = db.execute(
        "INSERT INTO applications (company, role, status, url, notes, applied_date) "
        "VALUES (:company, :role, :status, :url, :notes, :applied_date)",
        {"url": None, "notes": None, **clean},
    )
    db.commit()
    row = db.execute("SELECT * FROM applications WHERE id = ?", (cur.lastrowid,)).fetchone()
    return jsonify(row_to_dict(row)), 201


@bp.get("/api/applications/<int:app_id>")
def get_application(app_id):
    row = get_db().execute("SELECT * FROM applications WHERE id = ?", (app_id,)).fetchone()
    if row is None:
        return error("application not found", 404)
    return jsonify(row_to_dict(row))


@bp.route("/api/applications/<int:app_id>", methods=["PUT", "PATCH"])
def update_application(app_id):
    db = get_db()
    existing = db.execute("SELECT id FROM applications WHERE id = ?", (app_id,)).fetchone()
    if existing is None:
        return error("application not found", 404)

    clean, errors = validate(request.get_json(silent=True), partial=True)
    if errors:
        return error("validation failed", 422, errors)
    if not clean:
        return error("no updatable fields provided")

    assignments = ", ".join(f"{key} = :{key}" for key in clean)
    db.execute(
        f"UPDATE applications SET {assignments}, updated_at = CURRENT_TIMESTAMP WHERE id = :id",
        {**clean, "id": app_id},
    )
    db.commit()
    row = db.execute("SELECT * FROM applications WHERE id = ?", (app_id,)).fetchone()
    return jsonify(row_to_dict(row))


@bp.delete("/api/applications/<int:app_id>")
def delete_application(app_id):
    db = get_db()
    cur = db.execute("DELETE FROM applications WHERE id = ?", (app_id,))
    db.commit()
    if cur.rowcount == 0:
        return error("application not found", 404)
    return "", 204


@bp.get("/api/stats")
def stats():
    rows = get_db().execute(
        "SELECT status, COUNT(*) AS n FROM applications GROUP BY status"
    ).fetchall()
    by_status = {status: 0 for status in STATUSES}
    for row in rows:
        by_status[row["status"]] = row["n"]

    total = sum(by_status.values())
    submitted = total - by_status["wishlist"]
    responded = sum(by_status[s] for s in RESPONDED)
    response_rate = round(responded / submitted * 100, 1) if submitted else 0.0

    return jsonify(
        {
            "total": total,
            "submitted": submitted,
            "by_status": by_status,
            "response_rate_percent": response_rate,
        }
    )
