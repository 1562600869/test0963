import sqlite3
import os

DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "tarot.db")


def get_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db():
    conn = get_conn()
    c = conn.cursor()
    c.execute("""
        CREATE TABLE IF NOT EXISTS members (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nickname TEXT NOT NULL UNIQUE,
            progress TEXT NOT NULL CHECK(progress IN ('初学', '进阶', '熟练')),
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    c.execute("""
        CREATE TABLE IF NOT EXISTS readings (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            member_id INTEGER NOT NULL,
            reading_date TEXT NOT NULL,
            spread_type TEXT NOT NULL CHECK(spread_type IN ('单张', '三张', '凯尔特十字', '七星阵', '自定义')),
            question TEXT NOT NULL,
            interpretation TEXT NOT NULL,
            is_public INTEGER NOT NULL DEFAULT 0,
            likes INTEGER NOT NULL DEFAULT 0,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (member_id) REFERENCES members(id)
        )
    """)
    conn.commit()
    conn.close()


def add_member(nickname, progress):
    conn = get_conn()
    try:
        conn.execute("INSERT INTO members (nickname, progress) VALUES (?, ?)", (nickname, progress))
        conn.commit()
        return True
    except sqlite3.IntegrityError:
        return False
    finally:
        conn.close()


def get_all_members():
    conn = get_conn()
    rows = conn.execute("SELECT id, nickname, progress, created_at FROM members ORDER BY id").fetchall()
    conn.close()
    return [dict(r) for r in rows]


def add_reading(member_id, reading_date, spread_type, question, interpretation, is_public):
    conn = get_conn()
    conn.execute(
        "INSERT INTO readings (member_id, reading_date, spread_type, question, interpretation, is_public) VALUES (?, ?, ?, ?, ?, ?)",
        (member_id, reading_date, spread_type, question, interpretation, 1 if is_public else 0),
    )
    conn.commit()
    conn.close()
    return True


def get_member_readings(member_id):
    conn = get_conn()
    rows = conn.execute(
        "SELECT r.*, m.nickname FROM readings r JOIN members m ON r.member_id = m.id WHERE r.member_id = ? ORDER BY r.reading_date DESC",
        (member_id,),
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_public_readings():
    conn = get_conn()
    rows = conn.execute(
        "SELECT r.*, m.nickname, m.progress FROM readings r JOIN members m ON r.member_id = m.id WHERE r.is_public = 1 ORDER BY r.reading_date DESC"
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def like_reading(reading_id):
    conn = get_conn()
    conn.execute("UPDATE readings SET likes = likes + 1 WHERE id = ?", (reading_id,))
    conn.commit()
    conn.close()
    return True


def get_member_stats(member_id):
    conn = get_conn()
    total = conn.execute("SELECT COUNT(*) as cnt FROM readings WHERE member_id = ?", (member_id,)).fetchone()["cnt"]
    dist_rows = conn.execute(
        "SELECT spread_type, COUNT(*) as cnt FROM readings WHERE member_id = ? GROUP BY spread_type", (member_id,)
    ).fetchall()
    conn.close()
    distribution = {dict(r)["spread_type"]: dict(r)["cnt"] for r in dist_rows}
    return {"total": total, "distribution": distribution}


def get_top5_active():
    conn = get_conn()
    rows = conn.execute(
        """
        SELECT m.id, m.nickname, m.progress, COUNT(r.id) as reading_count
        FROM members m
        JOIN readings r ON m.id = r.member_id
        WHERE strftime('%Y-%m', r.reading_date) = strftime('%Y-%m', 'now')
        GROUP BY m.id
        ORDER BY reading_count DESC
        LIMIT 5
        """
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]
