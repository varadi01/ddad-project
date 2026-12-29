import csv
import os
import sqlite3
from flask import Flask, jsonify, request
from flask_cors import CORS

app = Flask(__name__)
CORS(app)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
CSV_PATH = os.path.join(BASE_DIR, "cases.csv")
DB_PATH = os.path.join(BASE_DIR, "project_temp.sqlite")

API_SECRET = os.environ.get("API_SECRET")




def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_db()
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS cases (
            CaseID TEXT PRIMARY KEY,
            SiteName TEXT,
            CrewName TEXT,
            WorkDate TEXT,
            PlannedHours TEXT,
            Task_type TEXT,
            Status TEXT,
            Severity TEXT,
            RiskScore TEXT,
            ReviewDecision TEXT DEFAULT '',
            Notes TEXT DEFAULT '',
            ReasonCodes TEXT DEFAULT '',
            ApprovalStatus TEXT DEFAULT 'Pending'
        )
        """
    )
    conn.commit()

    cur.execute("SELECT COUNT(*) FROM cases")
    if cur.fetchone()[0] == 0 and os.path.exists(CSV_PATH):
        with open(CSV_PATH, mode="r", encoding="utf-8-sig", newline="") as f:
            sample = f.read(2048)
            f.seek(0)
            dialect = csv.Sniffer().sniff(sample, delimiters=",;")
            reader = csv.DictReader(f, dialect=dialect)

            rows = []
            for r in reader:
                rows.append((
                    r.get("CaseID", "").strip(),
                    r.get("SiteName", "").strip(),
                    r.get("CrewName", "").strip(),
                    r.get("WorkDate", "").strip(),
                    r.get("PlannedHours", "").strip(),
                    r.get("task_type", "").strip(),
                    r.get("Status", "New").strip() or "New",
                    r.get("Severity", "").strip(),
                    r.get("RiskScore", "").strip(),
                    r.get("ReviewDecision", "").strip(),
                    r.get("Notes", "").strip(),
                    r.get("ReasonCodes", "").strip(),
                    r.get("ApprovalStatus", "Pending").strip() or "Pending",
                ))

        cur.executemany(
            """
            INSERT OR IGNORE INTO cases (
                CaseID, SiteName, CrewName, WorkDate, PlannedHours,
                Task_type, Status, Severity, RiskScore,
                ReviewDecision, Notes, ReasonCodes, ApprovalStatus
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            rows,
        )
        conn.commit()
    conn.close()


@app.before_request
def check_auth():
    if request.method == "OPTIONS":
        return  # CORS preflight miatt
    if not API_SECRET or request.headers.get("X-API-Key") != API_SECRET:
        return jsonify({"error": "Unauthorized"}), 401

@app.route("/api/cases", methods=["GET"])
def list_cases():
    status = request.args.get("status", "All")
    severity = request.args.get("severity", "All")
    search = request.args.get("search", "").strip()

    query = "SELECT * FROM cases WHERE 1=1"
    params = []

    if status and status != "All":
        query += " AND Status = ?"
        params.append(status)
    if severity and severity != "All":
        query += " AND Severity = ?"
        params.append(severity)
    if search:
        query += " AND CaseID LIKE ?"
        params.append(f"%{search}%")

    query += " ORDER BY CaseID ASC"

    conn = get_db()
    rows = [dict(row) for row in conn.execute(query, params).fetchall()]
    conn.close()
    return jsonify(rows)


@app.route("/api/cases/<case_id>", methods=["GET"])
def get_case(case_id):
    conn = get_db()
    row = conn.execute("SELECT * FROM cases WHERE CaseID = ?", (case_id,)).fetchone()
    conn.close()
    if not row:
        return jsonify({"error": "Not found"}), 404
    return jsonify(dict(row))


@app.route("/api/cases/<case_id>", methods=["PATCH"])
def update_case(case_id):
    data = request.get_json() or {}
    allowed_fields = ["Status", "ReviewDecision", "Notes", "ReasonCodes", "ApprovalStatus"]
    updates = {k: v for k, v in data.items() if k in allowed_fields}

    if not updates:
        return jsonify({"error": "No valid fields to update"}), 400

    set_clause = ", ".join(f"{k} = ?" for k in updates.keys())
    values = list(updates.values()) + [case_id]

    conn = get_db()
    cur = conn.cursor()
    cur.execute(f"UPDATE cases SET {set_clause} WHERE CaseID = ?", values)
    conn.commit()

    if cur.rowcount == 0:
        conn.close()
        return jsonify({"error": "Case not found"}), 404

    updated = dict(conn.execute("SELECT * FROM cases WHERE CaseID = ?", (case_id,)).fetchone())
    conn.close()
    return jsonify(updated)


@app.route("/api/filters", methods=["GET"])
def get_filters():
    conn = get_db()
    statuses = [r[0] for r in conn.execute("SELECT DISTINCT Status FROM cases WHERE Status != '' ORDER BY Status").fetchall()]
    severities = [r[0] for r in conn.execute("SELECT DISTINCT Severity FROM cases WHERE Severity != '' ORDER BY Severity").fetchall()]
    conn.close()
    return jsonify({"statuses": statuses, "severities": severities})


if __name__ == "__main__":
    init_db()
    app.run(host="127.0.0.1", port=5000, debug=True)