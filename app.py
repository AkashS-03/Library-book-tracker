from flask import Flask, redirect, render_template, request, url_for
from pathlib import Path
import sqlite3
from contextlib import contextmanager


BASE_DIR = Path(__file__).resolve().parent
DATABASE = BASE_DIR / "library.db"

app = Flask(__name__)


@contextmanager
def get_db():
    connection = sqlite3.connect(DATABASE)
    connection.row_factory = sqlite3.Row
    try:
        yield connection
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


def init_db():
    with get_db() as db:
        db.execute(
            """
            CREATE TABLE IF NOT EXISTS books (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                author TEXT NOT NULL,
                isbn TEXT,
                is_available INTEGER NOT NULL DEFAULT 1
            )
            """
        )


init_db()


@app.route("/", methods=["GET", "POST"])
def index():
    if request.method == "POST":
        title = request.form.get("title", "").strip()
        author = request.form.get("author", "").strip()
        isbn = request.form.get("isbn", "").strip()

        if title and author:
            with get_db() as db:
                db.execute(
                    "INSERT INTO books (title, author, isbn) VALUES (?, ?, ?)",
                    (title, author, isbn),
                )
        return redirect(url_for("index"))

    search = request.args.get("search", "").strip()
    filter_available = request.args.get("available") == "1"

    query = "SELECT * FROM books WHERE 1 = 1"
    parameters = []

    if search:
        query += " AND title LIKE ?"
        parameters.append(f"%{search}%")

    if filter_available:
        query += " AND is_available = 1"

    query += " ORDER BY id DESC"

    with get_db() as db:
        books = db.execute(query, parameters).fetchall()

    return render_template(
        "index.html",
        books=books,
        search=search,
        filter_available=filter_available,
    )


@app.route("/books/<int:book_id>/toggle", methods=["POST"])
def toggle_status(book_id):
    with get_db() as db:
        book = db.execute("SELECT is_available FROM books WHERE id = ?", (book_id,)).fetchone()
        if book:
            db.execute(
                "UPDATE books SET is_available = ? WHERE id = ?",
                (0 if book["is_available"] else 1, book_id),
            )
    return redirect(request.referrer or url_for("index"))


@app.route("/books/<int:book_id>/delete", methods=["POST"])
def delete_book(book_id):
    with get_db() as db:
        db.execute("DELETE FROM books WHERE id = ?", (book_id,))
    return redirect(request.referrer or url_for("index"))


if __name__ == "__main__":
    init_db()
    app.run(host="0.0.0.0",
        port=5000,
        debug=False)
