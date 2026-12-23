import os
import tempfile
import unittest

import app as app_module


class LibraryBookTrackerTests(unittest.TestCase):
    def setUp(self):
        file_descriptor, app_module.DATABASE = tempfile.mkstemp(suffix=".db")
        os.close(file_descriptor)
        app_module.init_db()
        app_module.app.config["TESTING"] = True
        self.client = app_module.app.test_client()

    def tearDown(self):
        os.unlink(app_module.DATABASE)

    def test_add_and_list_book(self):
        response = self.client.post(
            "/",
            data={"title": "Clean Code", "author": "Robert Martin", "isbn": "9780132350884"},
            follow_redirects=True,
        )
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Clean Code", response.data)
        self.assertIn(b"Available", response.data)

    def test_search_and_available_filter(self):
        self.client.post("/", data={"title": "Python Crash Course", "author": "Eric Matthes"})
        self.client.post("/", data={"title": "Java Basics", "author": "Jane Doe"})

        search = self.client.get("/?search=Python")
        self.assertIn(b"Python Crash Course", search.data)
        self.assertNotIn(b"Java Basics", search.data)

        with app_module.get_db() as db:
            python_book = db.execute(
                "SELECT id FROM books WHERE title = ?", ("Python Crash Course",)
            ).fetchone()
        self.client.post(f"/books/{python_book['id']}/toggle")

        available = self.client.get("/?available=1")
        self.assertIn(b"Java Basics", available.data)
        self.assertNotIn(b"Python Crash Course", available.data)

    def test_issue_and_return_book(self):
        self.client.post("/", data={"title": "Dune", "author": "Frank Herbert"})
        with app_module.get_db() as db:
            book = db.execute("SELECT id FROM books WHERE title = ?", ("Dune",)).fetchone()

        self.client.post(f"/books/{book['id']}/toggle")
        with app_module.get_db() as db:
            issued = db.execute("SELECT is_available FROM books WHERE id = ?", (book["id"],)).fetchone()
        self.assertEqual(issued["is_available"], 0)

        self.client.post(f"/books/{book['id']}/toggle")
        with app_module.get_db() as db:
            returned = db.execute("SELECT is_available FROM books WHERE id = ?", (book["id"],)).fetchone()
        self.assertEqual(returned["is_available"], 1)


if __name__ == "__main__":
    unittest.main()
