import os
import secrets
import sqlite3

from flask import Flask, g, jsonify, request, send_from_directory, session
from werkzeug.security import check_password_hash, generate_password_hash

BASE = os.path.dirname(os.path.abspath(__file__))
DB = os.path.join(BASE, "tracker.db")

app = Flask(__name__, static_folder=None)
# A new key on every start, so users log in again after a restart
app.secret_key = secrets.token_hex(32)


def db():
    if "db" not in g:
        g.db = sqlite3.connect(DB)
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys = ON")
    return g.db


@app.teardown_appcontext
def close_db(_):
    if "db" in g:
        g.db.close()


def init_db():
    con = sqlite3.connect(DB)
    with open(os.path.join(BASE, "database.sql"), encoding="utf-8") as f:
        con.executescript(f.read())
    con.close()


def error(message, code=400):
    return jsonify(error=message), code


def body():
    return request.get_json(silent=True) or {}


def current_user():
    return db().execute("SELECT * FROM users WHERE id = ?", (session.get("uid"),)).fetchone()


def user_json(u):
    return jsonify(name=u["name"], email=u["email"], joined=u["joined"])


# ---------- Pages ----------
@app.get("/")
def home():
    return send_from_directory(BASE, "index.html")


@app.get("/style.css")
def css():
    return send_from_directory(BASE, "style.css")


@app.get("/script.js")
def js():
    return send_from_directory(BASE, "script.js")


# ---------- Login / Sign up ----------
@app.post("/api/signup")
def signup():
    d = body()
    name = str(d.get("name", "")).strip()
    email = str(d.get("email", "")).strip().lower()
    password = str(d.get("password", ""))
    if not name or not email or len(password) < 6:
        return error("Enter name, email and a password of 6+ characters")
    try:
        cur = db().execute(
            "INSERT INTO users (name, email, password) VALUES (?, ?, ?)",
            (name, email, generate_password_hash(password)),
        )
        db().commit()
    except sqlite3.IntegrityError:
        return error("An account with this email already exists")
    session["uid"] = cur.lastrowid
    return user_json(current_user())


@app.post("/api/login")
def login():
    d = body()
    email = str(d.get("email", "")).strip().lower()
    u = db().execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()
    if not u or not check_password_hash(u["password"], str(d.get("password", ""))):
        return error("Incorrect email or password", 401)
    session["uid"] = u["id"]
    return user_json(u)


@app.post("/api/logout")
def logout():
    session.clear()
    return jsonify(ok=True)


# ---------- Profile ----------
@app.route("/api/me", methods=["GET", "PUT"])
def me():
    if not current_user():
        return error("Please login", 401)
    if request.method == "PUT":
        name = str(body().get("name", "")).strip()
        if not name:
            return error("Name cannot be empty")
        db().execute("UPDATE users SET name = ? WHERE id = ?", (name, session["uid"]))
        db().commit()
    return user_json(current_user())


# ---------- Tasks ----------
def task_fields():
    d = body()
    title = str(d.get("title", "")).strip()
    due = str(d.get("due", ""))
    priority = d.get("priority")
    if not title or not due or priority not in ("High", "Medium", "Low"):
        return None
    return title, due, priority


@app.route("/api/tasks", methods=["GET", "POST"])
def tasks():
    if not current_user():
        return error("Please login", 401)
    if request.method == "POST":
        fields = task_fields()
        if not fields:
            return error("Fill all task details")
        db().execute(
            "INSERT INTO tasks (title, due, priority, user_id) VALUES (?, ?, ?, ?)",
            (*fields, session["uid"]),
        )
        db().commit()
    rows = db().execute(
        "SELECT id, title, due, priority, done FROM tasks WHERE user_id = ? ORDER BY id",
        (session["uid"],),
    ).fetchall()
    return jsonify([dict(r) for r in rows])


@app.route("/api/tasks/<int:task_id>", methods=["PUT", "PATCH", "DELETE"])
def task(task_id):
    if not current_user():
        return error("Please login", 401)
    owner = (task_id, session["uid"])
    if request.method == "DELETE":
        cur = db().execute("DELETE FROM tasks WHERE id = ? AND user_id = ?", owner)
    elif request.method == "PATCH":  # Pending <-> Completed
        cur = db().execute("UPDATE tasks SET done = 1 - done WHERE id = ? AND user_id = ?", owner)
    else:
        fields = task_fields()
        if not fields:
            return error("Fill all task details")
        cur = db().execute(
            "UPDATE tasks SET title = ?, due = ?, priority = ? WHERE id = ? AND user_id = ?",
            (*fields, *owner),
        )
    db().commit()
    if cur.rowcount == 0:
        return error("Task not found", 404)
    return jsonify(ok=True)


init_db()

if __name__ == "__main__":
    app.run(port=5000)
