from flask import Flask, request, jsonify, session
from werkzeug.security import generate_password_hash, check_password_hash
from functools import wraps
import sqlite3

app = Flask(__name__)
app.secret_key = "change-this-secret-key"

DATABASE = "hospital.db"


def get_db():
    return sqlite3.connect(DATABASE)


def initialize_database():
    db = get_db()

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

    db.commit()
    db.close()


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


@app.route("/")
def home():
    return jsonify({
        "message": "Hospital Management System is running"
    })


@app.route("/register", methods=["POST"])
def register():
    data = request.get_json() or {}

    username = data.get("username")
    password = data.get("password")

    if not username or not password or len(password) < 8:
        return jsonify({"error": "Invalid username or password"}), 400

    db = get_db()

    try:
        db.execute(
            "INSERT INTO users (username, password, role) VALUES (?, ?, ?)",
            (username, generate_password_hash(password), "Member")
        )
        db.commit()
    except sqlite3.IntegrityError:
        db.close()
        return jsonify({"error": "Username already exists"}), 409

    db.close()
    return jsonify({"message": "Registration successful"}), 201


@app.route("/login", methods=["POST"])
def login():
    data = request.get_json() or {}

    db = get_db()
    user = db.execute(
        "SELECT id, username, password, role FROM users WHERE username = ?",
        (data.get("username"),)
    ).fetchone()
    db.close()

    if not user or not check_password_hash(user[2], data.get("password", "")):
        return jsonify({"error": "Invalid credentials"}), 401

    session.clear()
    session["user_id"] = user[0]
    session["username"] = user[1]
    session["role"] = user[3]

    return jsonify({
        "message": "Login successful",
        "role": user[3]
    })


@app.route("/logout", methods=["POST"])
def logout():
    session.clear()
    return jsonify({"message": "Logged out successfully"})


@app.route("/patients", methods=["GET"])
@role_required("Admin", "Manager", "Member")
def get_patients():
    db = get_db()

    if session["role"] == "Admin":
        patients = db.execute(
            "SELECT id, name, medical_info FROM patients"
        ).fetchall()

    elif session["role"] == "Manager":
        patients = db.execute(
            "SELECT id, name, medical_info FROM patients WHERE doctor_id = ?",
            (session["user_id"],)
        ).fetchall()

    else:
        patients = db.execute(
            "SELECT id, name, medical_info FROM patients WHERE id = ?",
            (session["user_id"],)
        ).fetchall()

    db.close()

    return jsonify([
        {"id": p[0], "name": p[1], "medical_info": p[2]}
        for p in patients
    ])


@app.route("/patients", methods=["POST"])
@role_required("Admin", "Manager")
def add_patient():
    data = request.get_json() or {}

    if not data.get("name"):
        return jsonify({"error": "Patient name required"}), 400

    db = get_db()

    db.execute(
        "INSERT INTO patients (name, medical_info, doctor_id) VALUES (?, ?, ?)",
        (
            data["name"],
            data.get("medical_info", ""),
            session["user_
