import pg8000.dbapi
import streamlit as st
from contextlib import contextmanager
from datetime import date
from urllib.parse import urlparse, unquote
import threading

_lock = threading.Lock()

@st.cache_resource
def _connect():
    u = urlparse(st.secrets["DB_URL"])
    return pg8000.dbapi.connect(
        user=unquote(u.username),
        password=unquote(u.password),
        host=u.hostname,
        port=u.port or 5432,
        database=u.path.lstrip("/"),
        ssl_context=True,
    )

@contextmanager
def get_conn():
    with _lock:                          # one user at a time on this connection
        conn = _connect()
        try:
            conn.cursor().execute("SELECT 1")     # still alive?
        except Exception:
            _connect.clear()                      # dead, so reconnect
            conn = _connect()
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise


def rows_to_dicts(cur):
    names = [col[0] for col in cur.description]
    return [dict(zip(names, row)) for row in cur.fetchall()]


def init_db():
    with get_conn() as conn:
        cur = conn.cursor()
        cur.execute("""CREATE TABLE IF NOT EXISTS user_data(
            user_id TEXT PRIMARY KEY, name TEXT NOT NULL, std INTEGER NOT NULL)""")
        cur.execute("""CREATE TABLE IF NOT EXISTS user_subjects(
            user_id TEXT, subject TEXT,
            PRIMARY KEY (user_id, subject),
            FOREIGN KEY (user_id) REFERENCES user_data(user_id))""")
        cur.execute("""CREATE TABLE IF NOT EXISTS progress(
            user_id TEXT, subject TEXT, chapter TEXT,
            theory INTEGER DEFAULT 0, pyq INTEGER DEFAULT 0, ncert_read INTEGER DEFAULT 0,
            PRIMARY KEY (user_id, subject, chapter),
            FOREIGN KEY (user_id) REFERENCES user_data(user_id))""")
        cur.execute("""CREATE TABLE IF NOT EXISTS prediction_history(
            user_id TEXT, subject TEXT, day TEXT,
            predicted_marks REAL, out_of INTEGER,
            PRIMARY KEY (user_id, subject, day),
            FOREIGN KEY (user_id) REFERENCES user_data(user_id))""")
        # lock the tables against Supabase's public web API
        for table in ("user_data", "user_subjects", "progress", "prediction_history"):
            cur.execute(f"ALTER TABLE {table} ENABLE ROW LEVEL SECURITY")


def user_exists(user_id):
    with get_conn() as conn:
        cur = conn.cursor()
        cur.execute("SELECT 1 FROM user_data WHERE user_id = %s", (user_id,))
        return cur.fetchone() is not None

def user_name(user_id):
    with get_conn() as conn:
        cur = conn.cursor()
        cur.execute("SELECT name FROM user_data WHERE user_id = %s", (user_id,))
        return cur.fetchone() is not None


def create_user(user_id, name, std):
    with get_conn() as conn:
        cur = conn.cursor()
        cur.execute("INSERT INTO user_data VALUES (%s, %s, %s)", (user_id, name, std))


def save_subjects(user_id, subjects):
    with get_conn() as conn:
        cur = conn.cursor()
        cur.execute("DELETE FROM user_subjects WHERE user_id = %s", (user_id,))
        cur.executemany("INSERT INTO user_subjects VALUES (%s, %s)",
                        [(user_id, s) for s in subjects])


def get_subjects(user_id):
    with get_conn() as conn:
        cur = conn.cursor()
        cur.execute("SELECT subject FROM user_subjects WHERE user_id = %s", (user_id,))
        rows = rows_to_dicts(cur)
    return [r["subject"] for r in rows]


def save_progress(user_id, subject, chapter, theory, pyq, ncert_read):
    with get_conn() as conn:
        cur = conn.cursor()
        cur.execute("""INSERT INTO progress VALUES (%s, %s, %s, %s, %s, %s)
            ON CONFLICT(user_id, subject, chapter)
            DO UPDATE SET theory = excluded.theory, pyq = excluded.pyq, ncert_read = excluded.ncert_read""",
            (user_id, subject, chapter, theory, pyq, ncert_read))


def get_progress(user_id, subject):
    with get_conn() as conn:
        cur = conn.cursor()
        cur.execute("SELECT chapter, theory, pyq, ncert_read FROM progress WHERE user_id = %s AND subject = %s",
                    (user_id, subject))
        return rows_to_dicts(cur)


def get_user(user_id):
    with get_conn() as conn:
        cur = conn.cursor()
        cur.execute("SELECT name, std FROM user_data WHERE user_id = %s", (user_id,))
        rows = rows_to_dicts(cur)
    return rows[0] if rows else None


def save_progress_bulk(user_id, subject, rows):
    """rows = list of dicts: chapter, theory, pyq, ncert_read"""
    with get_conn() as conn:
        cur = conn.cursor()
        cur.executemany("""INSERT INTO progress VALUES (%s, %s, %s, %s, %s, %s)
            ON CONFLICT(user_id, subject, chapter)
            DO UPDATE SET theory = excluded.theory, pyq = excluded.pyq, ncert_read = excluded.ncert_read""",
            [(user_id, subject, r["chapter"], int(r["theory"]), int(r["pyq"]), int(r["ncert_read"])) for r in rows])


def get_all_progress(user_id):
    with get_conn() as conn:
        cur = conn.cursor()
        cur.execute("SELECT subject, chapter, theory, pyq, ncert_read FROM progress WHERE user_id = %s",
                    (user_id,))
        return rows_to_dicts(cur)


def save_prediction(user_id, subject, predicted_marks, out_of):
    with get_conn() as conn:
        cur = conn.cursor()
        cur.execute("""INSERT INTO prediction_history VALUES (%s, %s, %s, %s, %s)
            ON CONFLICT(user_id, subject, day)
            DO UPDATE SET predicted_marks = excluded.predicted_marks, out_of = excluded.out_of""",
            (user_id, subject, date.today().isoformat(), predicted_marks, int(round(out_of))))
        
def get_history(user_id, subject):
    with get_conn() as conn:
        cur = conn.cursor()
        cur.execute("""SELECT day, predicted_marks, out_of FROM prediction_history
            WHERE user_id = %s AND subject = %s ORDER BY day""", (user_id, subject))
        return rows_to_dicts(cur)