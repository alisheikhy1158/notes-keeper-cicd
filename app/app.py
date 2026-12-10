"""Notes Keeper: a small Flask web app that stores notes in a MySQL database."""
import os
import time

import pymysql
from flask import Flask, flash, jsonify, redirect, render_template, request, url_for

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "dev-secret-key")

DB_CONFIG = {
    "host": os.environ.get("DB_HOST", "localhost"),
    "port": int(os.environ.get("DB_PORT", "3306")),
    "user": os.environ.get("DB_USER", "notes_user"),
    "password": os.environ.get("DB_PASSWORD", "notes_pass"),
    "database": os.environ.get("DB_NAME", "notesdb"),
    "cursorclass": pymysql.cursors.DictCursor,
    "autocommit": True,
}

_table_ready = False


def get_connection(retries=10, delay=3):
    """Open a DB connection, retrying while the DB container is still starting."""
    last_error = None
    for _ in range(retries):
        try:
            return pymysql.connect(**DB_CONFIG)
        except pymysql.MySQLError as err:
            last_error = err
            time.sleep(delay)
    raise last_error


def ensure_table():
    """Create the notes table the first time the app talks to the DB."""
    global _table_ready
    if _table_ready:
        return
    conn = get_connection()
    with conn.cursor() as cur:
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS notes (
                id INT AUTO_INCREMENT PRIMARY KEY,
                title VARCHAR(100) NOT NULL,
                content TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
            """
        )
    conn.close()
    _table_ready = True


@app.route("/")
def index():
    ensure_table()
    conn = get_connection()
    with conn.cursor() as cur:
        cur.execute("SELECT id, title, content, created_at FROM notes ORDER BY id DESC")
        notes = cur.fetchall()
    conn.close()
    return render_template("index.html", notes=notes)


@app.route("/add", methods=["POST"])
def add_note():
    title = request.form.get("title", "").strip()
    content = request.form.get("content", "").strip()
    if not title:
        flash("Title is required.", "error")
        return redirect(url_for("index"))
    ensure_table()
    conn = get_connection()
    with conn.cursor() as cur:
        cur.execute("INSERT INTO notes (title, content) VALUES (%s, %s)", (title, content))
    conn.close()
    flash("Note added successfully.", "success")
    return redirect(url_for("index"))


@app.route("/delete/<int:note_id>", methods=["POST"])
def delete_note(note_id):
    ensure_table()
    conn = get_connection()
    with conn.cursor() as cur:
        cur.execute("DELETE FROM notes WHERE id = %s", (note_id,))
    conn.close()
    flash("Note deleted.", "success")
    return redirect(url_for("index"))


@app.route("/health")
def health():
    """Used by the pipeline to check that the app is up and can reach MySQL."""
    try:
        conn = get_connection(retries=1, delay=0)
        with conn.cursor() as cur:
            cur.execute("SELECT 1")
        conn.close()
        return jsonify(status="ok", database="connected"), 200
    except pymysql.MySQLError as err:
        return jsonify(status="error", database=str(err)), 503


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
