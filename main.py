from flask import Flask, request, jsonify, session
from werkzeug.security import generate_password_hash, check_password_hash
from functools import wraps
import sqlite3
import os

app = Flask(__name__)

app.secret_key = os.environ.get("SECRET_KEY")
if not app.secret_key:
    raise RuntimeError("SECRET_KEY must be configured")

DATABASE = "hospital.db"


def get_db():
    db = sqlite3.connect(DATABASE)
    db.row_factory = sqlite3.Row
    return db


def role_required(*roles):
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            if "user_id" not in session:
                return jsonify({"error": "Unauthorized"}), 401

            if session.get("role") not in roles:
                return jsonify({"error": "Forbidden"}), 403

            return func(*args, **kwargs)
        return wrapper
    return decorator


def initialize_database():
    with get_db() as db:
        db.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                password TEXT NOT NULL,
                role TEXT NOT NULL
            )
        """)

        db.execute("""
            CREATE TABLE IF NOT EXISTS patients (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                medical_info TEXT,
                doctor_id INTEGER
            )
        """)


@app.route("/")
def home():
    return jsonify({"message": "Hospital Management System"})


@app.route("/register", methods=["POST"])
def register():
    data = request.get_json() or {}
    username = data.get("username", "").strip()
    password = data.get("password", "")

    if not username or len(password) < 8:
        return jsonify({"error": "Invalid information"}), 400

    try:
        with get_db() as db:
            db.execute(
                "INSERT INTO users (username, password, role) VALUES (?, ?, ?)",
                (username, generate_password_hash(password), "Member")
            )
    except sqlite3.IntegrityError:
        return jsonify({"error": "Username already exists"}), 409

    return jsonify({"message": "Registration successful"}), 201


@app.route("/login", methods=["POST"])
def login():
    data = request.get_json() or {}

    with get_db() as db:
        user = db.execute(
            "SELECT * FROM users WHERE username = ?",
            (data.get("username", ""),)
        ).fetchone()

    if not user or not check_password_hash(
        user["password"], data.get("password", "")
    ):
        return jsonify({"error": "Invalid credentials"}), 401

    session.clear()
    session["user_id"] = user["id"]
    session["role"] = user["role"]

    return jsonify({"message": "Login successful"})


@app.route("/logout", methods=["POST"])
def logout():
    session.clear()
    return jsonify({"message": "Logged out"})


@app.route("/patients", methods=["GET"])
@role_required("Admin", "Manager", "Member")
def get_patients():
    with get_db() as db:
        role = session["role"]

        if role == "Admin":
            patients = db.execute(
                "SELECT id, name, medical_info FROM patients"
            ).fetchall()

        elif role == "Manager":
            patients = db.execute(
                """SELECT id, name, medical_info FROM patients
                   WHERE doctor_id = ?""",
                (session["user_id"],)
            ).fetchall()

        else:
            patients = db.execute(
                """SELECT p.id, p.name, p.medical_info
                   FROM patients p
                   JOIN users u ON u.id = p.id
                   WHERE u.id = ?""",
                (session["user_id"],)
            ).fetchall()

    return jsonify([dict(p) for p in patients])


@app.route("/patients", methods=["POST"])
@role_required("Admin", "Manager")
def add_patient():
    data = request.get_json() or {}

    if not data.get("name"):
        return jsonify({"error": "Patient name required"}), 400

    with get_db() as db:
        db.execute(
            """I
            NSERT INTO patients (name, medical_info, doctor_id)
               VALUES (?, ?, ?)""",
            (
                data["name"],
                data.get("medical_info", ""),
                session["user_id"]
            )
        )

    return jsonify({"message": "Patient added"}), 201


if __name__ == "__main__":
    initialize_database()
    app.run(debug=False)
