import sqlite3
from datetime import date

def get_conn():
    conn = sqlite3.connect("user.db")
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    with get_conn() as conn:
        conn.execute("""CREATE TABLE IF NOT EXISTS user_data(
            user_id TEXT PRIMARY KEY, name TEXT NOT NULL, std INTEGER NOT NULL)""")
        conn.execute("""CREATE TABLE IF NOT EXISTS user_subjects(
            user_id TEXT, subject TEXT,
            PRIMARY KEY (user_id, subject),
            FOREIGN KEY (user_id) REFERENCES user_data(user_id))""")
        conn.execute("""CREATE TABLE IF NOT EXISTS progress(
            user_id TEXT, subject TEXT, chapter TEXT,
            theory INTEGER DEFAULT 0, pyq INTEGER DEFAULT 0, ncert_read INTEGER DEFAULT 0,
            PRIMARY KEY (user_id, subject, chapter),
            FOREIGN KEY (user_id) REFERENCES user_data(user_id))""")
        conn.execute("""CREATE TABLE IF NOT EXISTS prediction_history(
            user_id TEXT, subject TEXT, day TEXT,
            predicted_marks REAL, out_of INTEGER,
            PRIMARY KEY (user_id, subject, day),
            FOREIGN KEY (user_id) REFERENCES user_data(user_id))""")

def user_exists(user_id):
    with get_conn() as conn:
        return conn.execute("SELECT 1 FROM user_data WHERE user_id = ?", (user_id,)).fetchone() is not None

def create_user(user_id, name, std):
    with get_conn() as conn:
        conn.execute("INSERT INTO user_data VALUES (?, ?, ?)", (user_id, name, std))

def save_subjects(user_id, subjects):
    with get_conn() as conn:
        conn.execute("DELETE FROM user_subjects WHERE user_id = ?", (user_id,))
        conn.executemany("INSERT INTO user_subjects VALUES (?, ?)", [(user_id, s) for s in subjects])

def get_subjects(user_id):
    with get_conn() as conn:
        rows = conn.execute("SELECT subject FROM user_subjects WHERE user_id = ?", (user_id,)).fetchall()
    return [r["subject"] for r in rows]

def save_progress(user_id, subject, chapter, theory, pyq, ncert_read):
    with get_conn() as conn:
        conn.execute("""INSERT INTO progress VALUES (?, ?, ?, ?, ?, ?)
            ON CONFLICT(user_id, subject, chapter)
            DO UPDATE SET theory = excluded.theory, pyq = excluded.pyq, ncert_read = excluded.ncert_read""",
            (user_id, subject, chapter, theory, pyq, ncert_read))

def get_progress(user_id, subject):
    with get_conn() as conn:
        rows = conn.execute("SELECT chapter, theory, pyq, ncert_read FROM progress WHERE user_id = ? AND subject = ?",
                            (user_id, subject)).fetchall()
    return [dict(r) for r in rows]

def get_user(user_id):
    with get_conn() as conn:
        row = conn.execute("SELECT name, std FROM user_data WHERE user_id = ?", (user_id,)).fetchone()
    return dict(row) if row else None

def save_progress_bulk(user_id, subject, rows):
    """rows = list of dicts: chapter, theory, pyq, ncert_read"""
    with get_conn() as conn:
        conn.executemany("""INSERT INTO progress VALUES (?, ?, ?, ?, ?, ?)
            ON CONFLICT(user_id, subject, chapter)
            DO UPDATE SET theory = excluded.theory, pyq = excluded.pyq, ncert_read = excluded.ncert_read""",
            [(user_id, subject, r["chapter"], int(r["theory"]), int(r["pyq"]), int(r["ncert_read"])) for r in rows])

def get_all_progress(user_id):
    with get_conn() as conn:
        rows = conn.execute("SELECT subject, chapter, theory, pyq, ncert_read FROM progress WHERE user_id = ?",
                            (user_id,)).fetchall()
    return [dict(r) for r in rows]


def save_prediction(user_id, subject, predicted_marks, out_of):
    with get_conn() as conn:
        conn.execute("""INSERT INTO prediction_history VALUES (?, ?, ?, ?, ?)
            ON CONFLICT(user_id, subject, day)
            DO UPDATE SET predicted_marks = excluded.predicted_marks, out_of = excluded.out_of""",
            (user_id, subject, date.today().isoformat(), predicted_marks, out_of))

def get_history(user_id, subject):
    with get_conn() as conn:
        rows = conn.execute("""SELECT day, predicted_marks, out_of FROM prediction_history
            WHERE user_id = ? AND subject = ? ORDER BY day""", (user_id, subject)).fetchall()
    return [dict(r) for r in rows]

