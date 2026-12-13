
import sqlite3
from pathlib import Path

DB = Path(__file__).parent / "jarvis_memory.db"


def init_memory():
    with sqlite3.connect(DB) as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS conversations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_message TEXT NOT NULL,
                assistant_message TEXT NOT NULL,
                agent TEXT NOT NULL,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP
            )
        """)


def save_memory(user_message, assistant_message, agent):
    with sqlite3.connect(DB) as conn:
        conn.execute("""
            INSERT INTO conversations
            (user_message, assistant_message, agent)
            VALUES (?, ?, ?)
        """, (user_message, assistant_message, agent))


def load_memory(limit=5):
    with sqlite3.connect(DB) as conn:
        rows = conn.execute("""
            SELECT user_message, assistant_message, agent
            FROM conversations
            ORDER BY id DESC
            LIMIT ?
        """, (limit,)).fetchall()

    history = []

    for user, assistant, agent in reversed(rows):
        history.append(
            f"Uzytkownik: {user[:500]}\n"
            f"{agent}: {assistant[:1000]}"
        )

    return "\n\n".join(history)


def memory_count():
    with sqlite3.connect(DB) as conn:
        return conn.execute(
            "SELECT COUNT(*) FROM conversations"
        ).fetchone()[0]


def clear_memory():
    with sqlite3.connect(DB) as conn:
        conn.execute("DELETE FROM conversations")
