import os
from functools import wraps

import psycopg
from flask import Flask, Response, redirect, render_template, request

app = Flask(__name__)


# 1. Connexion a la base de donnees
def db():
    return psycopg.connect(os.environ["DATABASE_URL"])


# 2. Creation des tables et donnees d'exemple
def init_db():
    with db() as conn:
        conn.execute("CREATE TABLE IF NOT EXISTS departments (id SERIAL PRIMARY KEY, name TEXT, description TEXT)")
        conn.execute("CREATE TABLE IF NOT EXISTS announcements (id SERIAL PRIMARY KEY, title TEXT, content TEXT)")
        if conn.execute("SELECT COUNT(*) FROM departments").fetchone()[0] == 0:
            conn.execute("INSERT INTO departments (name, description) VALUES ('Informatique', 'Programmation, reseaux et cloud')")
            conn.execute("INSERT INTO departments (name, description) VALUES ('Mathematiques', 'Algebre, analyse et statistiques')")
            conn.execute("INSERT INTO departments (name, description) VALUES ('Science de la matiere', 'Chimie et physique des materiaux')")
            conn.execute("INSERT INTO departments (name, description) VALUES ('Physique', 'Mecanique et electronique')")
            conn.execute("INSERT INTO announcements (title, content) VALUES ('Rentree', 'Les cours ont commence')")


# 3. Protection de l'administration
def admin_required(view):
    @wraps(view)
    def wrapper(*args, **kwargs):
        auth = request.authorization
        if not auth or auth.username != os.environ["ADMIN_USER"] or auth.password != os.environ["ADMIN_PASSWORD"]:
            return Response("Acces refuse", 401, {"WWW-Authenticate": 'Basic realm="Admin"'})
        # refuse les formulaires envoyes depuis un autre site
        origin = request.headers.get("Origin")
        if request.method == "POST" and origin and origin.split("//")[-1] != request.host:
            return Response("Origine refusee", 403)
        return view(*args, **kwargs)
    return wrapper


# 4. Pages publiques
@app.route("/")
def home():
    with db() as conn:
        news = conn.execute("SELECT id, title, content FROM announcements ORDER BY id DESC LIMIT 3").fetchall()
    return render_template("home.html", news=news)


@app.route("/departments")
def departments():
    with db() as conn:
        rows = conn.execute("SELECT name, description FROM departments").fetchall()
    return render_template("departments.html", departments=rows)


@app.route("/announcements")
def announcements():
    with db() as conn:
        news = conn.execute("SELECT id, title, content FROM announcements ORDER BY id DESC").fetchall()
    return render_template("announcements.html", news=news)


# 5. Administration : afficher, ajouter, modifier, supprimer
@app.route("/admin")
@admin_required
def admin():
    with db() as conn:
        news = conn.execute("SELECT id, title, content FROM announcements ORDER BY id DESC").fetchall()
    return render_template("admin.html", news=news)


@app.route("/admin/add", methods=["POST"])
@admin_required
def add():
    with db() as conn:
        conn.execute("INSERT INTO announcements (title, content) VALUES (%s, %s)",
                     (request.form["title"], request.form["content"]))
    return redirect("/admin")


@app.route("/admin/edit/<int:id>", methods=["POST"])
@admin_required
def edit(id):
    with db() as conn:
        conn.execute("UPDATE announcements SET title = %s, content = %s WHERE id = %s",
                     (request.form["title"], request.form["content"], id))
    return redirect("/admin")


@app.route("/admin/delete/<int:id>", methods=["POST"])
@admin_required
def delete(id):
    with db() as conn:
        conn.execute("DELETE FROM announcements WHERE id = %s", (id,))
    return redirect("/admin")


init_db()
