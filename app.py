import sqlite3, secrets
from datetime import date
from flask import Flask, request, session, redirect, render_template_string, g, abort
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.secret_key = secrets.token_hex(16)
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"
DB = "learner.db"

def db():
    if "db" not in g:
        g.db = sqlite3.connect(DB)
        g.db.row_factory = sqlite3.Row
    return g.db

@app.teardown_appcontext
def close(e):
    if "db" in g:
        g.db.close()

def init_db():
    with sqlite3.connect(DB) as c:
        c.executescript("""
        CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY, name TEXT, email TEXT UNIQUE, password TEXT, joined TEXT);
        CREATE TABLE IF NOT EXISTS tasks(id INTEGER PRIMARY KEY, user_id INTEGER, title TEXT, due TEXT, priority TEXT, done INTEGER DEFAULT 0);
        """)

BASE = """<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Learner Tracker</title>
<style>
body{font-family:Segoe UI,Arial;background:#f4f2fc;color:#252244;margin:0}
nav{background:#24185c;padding:14px;display:flex;gap:18px;flex-wrap:wrap}
nav a{color:#fff;text-decoration:none}
main{max-width:800px;margin:24px auto;padding:0 16px}
.card{background:#fff;padding:22px;border-radius:14px;margin-bottom:14px;box-shadow:0 4px 18px #5b3cc417;overflow-x:auto}
input,select{width:100%;box-sizing:border-box;padding:11px;margin:6px 0;border:1px solid #ddd8ef;border-radius:8px}
button{background:#5b3cc4;color:#fff;border:0;padding:9px 16px;border-radius:8px;cursor:pointer}
table{width:100%;border-collapse:collapse}td,th{padding:9px;border-bottom:1px solid #eee;text-align:left}
form.inline{display:inline}progress{width:100%;height:24px}
</style>
{% if session.uid %}<nav><a href="/">🏠 Dashboard</a><a href="/add">➕ Add Task</a><a href="/tasks">📋 My Tasks</a>
<a href="/progress">📊 Progress</a><a href="/profile">👤 Profile</a><a href="/logout">🚪 Logout</a></nav>{% endif %}
<main>BODY</main>"""

def page(body, **kw):
    return render_template_string(BASE.replace("BODY", body), **kw)

@app.before_request
def guard():
    if request.method == "POST":
        if not secrets.compare_digest(request.form.get("token", ""), session.get("token", "-")):
            abort(400)
    if request.endpoint not in ("login", "signup") and "uid" not in session:
        return redirect("/login")

@app.context_processor
def token():
    session.setdefault("token", secrets.token_hex(16))
    return {"token": session["token"]}

AUTH = """<div class="card"><h2>🎓 Learner Tracker</h2><h3>{{title}}</h3><p style="color:red">{{error}}</p>
<form method="post"><input type="hidden" name="token" value="{{token}}">
{% if signup %}<input name="name" placeholder="Full Name" required>{% endif %}
<input name="email" type="email" placeholder="Email" required>
<input name="password" type="password" placeholder="Password (min 6)" minlength="6" required>
<button>{{title}}</button></form>
<p>{% if signup %}<a href="/login">Login</a>{% else %}<a href="/signup">Sign Up</a>{% endif %}</p></div>"""

@app.route("/signup", methods=["GET", "POST"])
def signup():
    error = ""
    if request.method == "POST":
        f = request.form
        try:
            cur = db().execute("INSERT INTO users(name,email,password,joined) VALUES(?,?,?,?)",
                (f["name"].strip(), f["email"].strip().lower(), generate_password_hash(f["password"]), date.today().strftime("%d-%m-%Y")))
            db().commit()
            session["uid"] = cur.lastrowid
            return redirect("/")
        except sqlite3.IntegrityError:
            error = "Ee email tho account already undi"
    return page(AUTH, title="Sign Up", signup=True, error=error)

@app.route("/login", methods=["GET", "POST"])
def login():
    error = ""
    if request.method == "POST":
        u = db().execute("SELECT * FROM users WHERE email=?", (request.form["email"].strip().lower(),)).fetchone()
        if u and check_password_hash(u["password"], request.form["password"]):
            session["uid"] = u["id"]
            return redirect("/")
        error = "Email leda password tappu"
    return page(AUTH, title="Login", signup=False, error=error)

@app.route("/logout")
def logout():
    session.clear()
    return page('<div class="card"><h2>✅ You have logged out successfully!</h2><a href="/login">Login Again</a></div>')

def me():
    return db().execute("SELECT * FROM users WHERE id=?", (session["uid"],)).fetchone()

def stats():
    rows = db().execute("SELECT done FROM tasks WHERE user_id=?", (session["uid"],)).fetchall()
    total, done = len(rows), sum(r["done"] for r in rows)
    return dict(total=total, done=done, pending=total - done, pct=round(done * 100 / total) if total else 0)

@app.route("/")
def dashboard():
    if not me():
        session.clear()
        return redirect("/login")
    return page("""<h1>Hello, {{u.name}}! 👋</h1><div class="card">📘 Total: {{total}}</div>
    <div class="card">✅ Completed: {{done}}</div><div class="card">🕒 Pending: {{pending}}</div>
    <div class="card">📊 Progress: {{pct}}%</div>""", u=me(), **stats())

@app.route("/add", methods=["GET", "POST"])
@app.route("/edit/<int:tid>", methods=["GET", "POST"])
def add(tid=None):
    task = None
    if tid:
        task = db().execute("SELECT * FROM tasks WHERE id=? AND user_id=?", (tid, session["uid"])).fetchone() or abort(404)
    if request.method == "POST":
        f = request.form
        values = (f["title"].strip(), f["due"], f["priority"])
        if tid:
            db().execute("UPDATE tasks SET title=?,due=?,priority=? WHERE id=?", values + (tid,))
        else:
            db().execute("INSERT INTO tasks(title,due,priority,user_id) VALUES(?,?,?,?)", values + (session["uid"],))
        db().commit()
        return redirect("/tasks")
    return page("""<div class="card"><h2>{{'Edit' if t else 'Add'}} Task</h2><form method="post">
    <input type="hidden" name="token" value="{{token}}">
    <input name="title" placeholder="Task Title" value="{{t.title if t else ''}}" required>
    <input name="due" type="date" value="{{t.due if t else ''}}" required>
    <select name="priority">{% for p in ['High','Medium','Low'] %}<option {{'selected' if t and t.priority==p}}>{{p}}</option>{% endfor %}</select>
    <button>Save</button></form></div>""", t=task)

@app.route("/tasks")
def tasks():
    rows = db().execute("SELECT * FROM tasks WHERE user_id=? ORDER BY due", (session["uid"],)).fetchall()
    return page("""<h1>My Learning Tasks</h1><div class="card"><table><tr><th>Title</th><th>Due</th><th>Priority</th><th>Status</th><th>Actions</th></tr>
    {% for t in rows %}<tr><td>{{t.title}}</td><td>{{t.due}}</td><td>{{t.priority}}</td>
    <td><form class="inline" method="post" action="/toggle/{{t.id}}"><input type="hidden" name="token" value="{{token}}"><button>{{'Completed' if t.done else 'Pending'}}</button></form></td>
. AI-Based Smart Campus Attendance & Energy Management System    <td><a href="/edit/{{t.id}}">✏️</a> <form class="inline" method="post" action="/delete/{{t.id}}"><input type="hidden" name="token" value="{{token}}"><button onclick="return confirm('Delete cheyala?')">🗑️</button></form></td></tr>
    {% else %}<tr><td colspan="5">Inka tasks levu</td></tr>{% endfor %}</table></div>""", rows=rows)

@app.route("/toggle/<int:tid>", methods=["POST"])
def toggle(tid):
    db().execute("UPDATE tasks SET done=1-done WHERE id=? AND user_id=?", (tid, session["uid"]))
    db().commit()
    return redirect("/tasks")

@app.route("/delete/<int:tid>", methods=["POST"])
def delete(tid):
    db().execute("DELETE FROM tasks WHERE id=? AND user_id=?", (tid, session["uid"]))
    db().commit()
    return redirect("/tasks")

@app.route("/progress")
def progress():
    return page("""<h1>Your Learning Progress</h1><div class="card"><h2>{{pct}}%</h2><progress value="{{pct}}" max="100"></progress>
    <p>✅ Completed: {{done}}</p><p>🕒 Pending: {{pending}}</p><p>📘 Total: {{total}}</p></div>""", **stats())

@app.route("/profile")
def profile():
    return page("""<h1>My Profile</h1><div class="card"><p>Name: {{u.name}}</p><p>Email: {{u.email}}</p><p>Joined: {{u.joined}}</p></div>""", u=me())

init_db()

if __name__ == "__main__":
    app.run(debug=False)
