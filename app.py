from flask import Flask, render_template, request, redirect, url_for, session, flash
import sqlite3
from werkzeug.security import generate_password_hash, check_password_hash
from functools import wraps
from pathlib import Path

app = Flask(__name__)
app.secret_key = "change-this-secret-key-before-deployment"
DB = Path(__file__).with_name("learnbridge.db")

def db():
    con = sqlite3.connect(DB)
    con.row_factory = sqlite3.Row
    return con

def init_db():
    con = db()
    con.executescript("""
    CREATE TABLE IF NOT EXISTS users(
      id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL,
      email TEXT UNIQUE NOT NULL, password TEXT NOT NULL,
      role TEXT NOT NULL DEFAULT 'student');
    CREATE TABLE IF NOT EXISTS subjects(
      id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL, description TEXT);
    CREATE TABLE IF NOT EXISTS topics(
      id INTEGER PRIMARY KEY AUTOINCREMENT, subject_id INTEGER NOT NULL,
      title TEXT NOT NULL, description TEXT,
      FOREIGN KEY(subject_id) REFERENCES subjects(id));
    CREATE TABLE IF NOT EXISTS resources(
      id INTEGER PRIMARY KEY AUTOINCREMENT, topic_id INTEGER NOT NULL,
      title TEXT NOT NULL, resource_type TEXT NOT NULL, resource_url TEXT NOT NULL,
      FOREIGN KEY(topic_id) REFERENCES topics(id));
    CREATE TABLE IF NOT EXISTS questions(
      id INTEGER PRIMARY KEY AUTOINCREMENT, topic_id INTEGER NOT NULL,
      question TEXT NOT NULL, a TEXT NOT NULL, b TEXT NOT NULL,
      c TEXT NOT NULL, d TEXT NOT NULL, answer TEXT NOT NULL,
      FOREIGN KEY(topic_id) REFERENCES topics(id));
    CREATE TABLE IF NOT EXISTS attempts(
      id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER NOT NULL,
      topic_id INTEGER NOT NULL, score INTEGER NOT NULL, total INTEGER NOT NULL,
      attempted_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP);
    CREATE TABLE IF NOT EXISTS progress(
      id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER NOT NULL,
      topic_id INTEGER NOT NULL, completed INTEGER DEFAULT 0,
      UNIQUE(user_id, topic_id));
    """)
    admin = con.execute("SELECT id FROM users WHERE email=?", ("admin@learnbridge.local",)).fetchone()
    if not admin:
        con.execute("INSERT INTO users(name,email,password,role) VALUES(?,?,?,?)",
                    ("LearnBridge Admin","admin@learnbridge.local",
                     generate_password_hash("Admin@123"),"admin"))
    student = con.execute("SELECT id FROM users WHERE email=?", ("student@example.com",)).fetchone()
    if not student:
        con.execute("INSERT INTO users(name,email,password,role) VALUES(?,?,?,?)",
                    ("Demo Student","student@example.com",
                     generate_password_hash("Student@123"),"student"))
    if con.execute("SELECT COUNT(*) n FROM subjects").fetchone()["n"] == 0:
        con.execute("INSERT INTO subjects(name,description) VALUES(?,?)",
                    ("Computer Science","Foundational computer science learning resources."))
        sid = con.execute("SELECT id FROM subjects LIMIT 1").fetchone()["id"]
        con.execute("INSERT INTO topics(subject_id,title,description) VALUES(?,?,?)",
                    (sid,"Introduction to Python","Learn variables, data types and basic Python syntax."))
        tid = con.execute("SELECT id FROM topics LIMIT 1").fetchone()["id"]
        con.execute("INSERT INTO resources(topic_id,title,resource_type,resource_url) VALUES(?,?,?,?)",
                    (tid,"Python Official Tutorial","Website","https://docs.python.org/3/tutorial/"))
        con.execute("INSERT INTO questions(topic_id,question,a,b,c,d,answer) VALUES(?,?,?,?,?,?,?)",
                    (tid,"Which keyword defines a function in Python?","func","def","function","define","b"))
        con.execute("INSERT INTO questions(topic_id,question,a,b,c,d,answer) VALUES(?,?,?,?,?,?,?)",
                    (tid,"Which data type stores True or False?","int","str","bool","list","c"))
    con.commit()
    con.close()

def login_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if "user_id" not in session:
            flash("Please log in first.")
            return redirect(url_for("login"))
        return fn(*args, **kwargs)
    return wrapper

def admin_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if session.get("role") != "admin":
            flash("Administrator access required.")
            return redirect(url_for("dashboard"))
        return fn(*args, **kwargs)
    return wrapper

@app.route("/")
def index():
    return render_template("index.html")

@app.route("/register", methods=["GET","POST"])
def register():
    if request.method == "POST":
        name, email, password = (request.form.get(x,"").strip() for x in ("name","email","password"))
        if not name or not email or len(password) < 8:
            flash("Enter all details. Password must contain at least 8 characters.")
            return redirect(url_for("register"))
        con = db()
        try:
            con.execute("INSERT INTO users(name,email,password,role) VALUES(?,?,?,?)",
                        (name,email,generate_password_hash(password),"student"))
            con.commit()
            flash("Registration successful. Please log in.")
            return redirect(url_for("login"))
        except sqlite3.IntegrityError:
            flash("This email is already registered.")
        finally:
            con.close()
    return render_template("register.html")

@app.route("/login", methods=["GET","POST"])
def login():
    if request.method == "POST":
        email, password = request.form.get("email","").strip(), request.form.get("password","")
        con = db()
        user = con.execute("SELECT * FROM users WHERE email=?", (email,)).fetchone()
        con.close()
        if user and check_password_hash(user["password"], password):
            session.update(user_id=user["id"], name=user["name"], role=user["role"])
            return redirect(url_for("dashboard"))
        flash("Invalid email or password.")
    return render_template("login.html")

@app.route("/logout")
def logout():
    session.clear()
    flash("You have been logged out.")
    return redirect(url_for("index"))

@app.route("/dashboard")
@login_required
def dashboard():
    con = db()
    subjects = con.execute("SELECT * FROM subjects ORDER BY name").fetchall()
    attempts = con.execute("""SELECT a.score,a.total,a.attempted_at,t.title
                              FROM attempts a JOIN topics t ON t.id=a.topic_id
                              WHERE a.user_id=? ORDER BY a.id DESC LIMIT 5""",
                           (session["user_id"],)).fetchall()
    completed = con.execute("SELECT COUNT(*) n FROM progress WHERE user_id=? AND completed=1",
                            (session["user_id"],)).fetchone()["n"]
    con.close()
    return render_template("dashboard.html", subjects=subjects, attempts=attempts, completed=completed)

@app.route("/subject/<int:subject_id>")
@login_required
def subject(subject_id):
    con = db()
    item = con.execute("SELECT * FROM subjects WHERE id=?", (subject_id,)).fetchone()
    topics = con.execute("SELECT * FROM topics WHERE subject_id=? ORDER BY title", (subject_id,)).fetchall()
    con.close()
    if not item:
        flash("Subject not found.")
        return redirect(url_for("dashboard"))
    return render_template("subject.html", subject=item, topics=topics)

@app.route("/topic/<int:topic_id>")
@login_required
def topic(topic_id):
    con = db()
    item = con.execute("""SELECT t.*,s.name subject_name FROM topics t
                          JOIN subjects s ON s.id=t.subject_id WHERE t.id=?""",(topic_id,)).fetchone()
    resources = con.execute("SELECT * FROM resources WHERE topic_id=?", (topic_id,)).fetchall()
    con.close()
    if not item:
        flash("Topic not found.")
        return redirect(url_for("dashboard"))
    return render_template("topic.html", topic=item, resources=resources)

@app.route("/complete/<int:topic_id>", methods=["POST"])
@login_required
def complete(topic_id):
    con = db()
    exists = con.execute("SELECT id FROM topics WHERE id=?", (topic_id,)).fetchone()
    if exists:
        con.execute("""INSERT INTO progress(user_id,topic_id,completed) VALUES(?,?,1)
                       ON CONFLICT(user_id,topic_id) DO UPDATE SET completed=1""",
                    (session["user_id"],topic_id))
        con.commit()
        flash("Topic marked as completed.")
    con.close()
    return redirect(url_for("topic", topic_id=topic_id))

@app.route("/quiz/<int:topic_id>", methods=["GET","POST"])
@login_required
def quiz(topic_id):
    con = db()
    questions = con.execute("SELECT * FROM questions WHERE topic_id=?", (topic_id,)).fetchall()
    if request.method == "POST":
        if not questions:
            flash("No quiz questions are available for this topic.")
            con.close()
            return redirect(url_for("topic",topic_id=topic_id))
        score = sum(1 for q in questions if request.form.get(str(q["id"])) == q["answer"])
        con.execute("INSERT INTO attempts(user_id,topic_id,score,total) VALUES(?,?,?,?)",
                    (session["user_id"],topic_id,score,len(questions)))
        con.commit()
        con.close()
        return render_template("result.html", score=score, total=len(questions), topic_id=topic_id)
    con.close()
    return render_template("quiz.html", questions=questions, topic_id=topic_id)

@app.route("/admin", methods=["GET","POST"])
@login_required
@admin_required
def admin():
    con = db()
    if request.method == "POST":
        action = request.form.get("action")
        if action == "subject":
            name = request.form.get("name","").strip()
            desc = request.form.get("description","").strip()
            if name:
                con.execute("INSERT INTO subjects(name,description) VALUES(?,?)",(name,desc))
                con.commit()
                flash("Subject added.")
        elif action == "topic":
            title = request.form.get("title","").strip()
            sid = request.form.get("subject_id","")
            desc = request.form.get("description","").strip()
            if title and sid.isdigit():
                con.execute("INSERT INTO topics(subject_id,title,description) VALUES(?,?,?)",(int(sid),title,desc))
                con.commit()
                flash("Topic added.")
        elif action == "resource":
            title = request.form.get("title","").strip()
            tid = request.form.get("topic_id","")
            kind = request.form.get("resource_type","Website")
            url = request.form.get("resource_url","").strip()
            if title and tid.isdigit() and url.startswith(("https://","http://")):
                con.execute("INSERT INTO resources(topic_id,title,resource_type,resource_url) VALUES(?,?,?,?)",
                            (int(tid),title,kind,url))
                con.commit()
                flash("Resource added.")
        elif action == "question":
            tid = request.form.get("topic_id","")
            fields = [request.form.get(k,"").strip() for k in ("question","a","b","c","d","answer")]
            if tid.isdigit() and all(fields) and fields[-1] in ("a","b","c","d"):
                con.execute("INSERT INTO questions(topic_id,question,a,b,c,d,answer) VALUES(?,?,?,?,?,?,?)",
                            (int(tid),*fields))
                con.commit()
                flash("Quiz question added.")
    subjects = con.execute("SELECT * FROM subjects ORDER BY name").fetchall()
    topics = con.execute("SELECT t.*,s.name subject_name FROM topics t JOIN subjects s ON s.id=t.subject_id").fetchall()
    con.close()
    return render_template("admin.html",subjects=subjects,topics=topics)

if __name__ == "__main__":
    init_db()
    app.run(debug=True)
