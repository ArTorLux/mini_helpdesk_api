import sqlite3
from datetime import datetime
import os

DB = "tickets.db"

def set_test_db():
    """Przełącza na testową bazę danych (do użycia tylko w testach)."""
    global DB
    DB = "test_tickets.db"

def reset_db():
    """Usuwa plik testowej bazy, by każdy test startował od zera."""

    global DB
    if DB == "test_tickets.db" and os.path.exists(DB):
        os.remove(DB)
    init_db()

def init_db():
    conn = sqlite3.connect(DB)
    c = conn.cursor()
    c.execute("""
        CREATE TABLE IF NOT EXISTS tickets (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            description TEXT,
            status TEXT NOT NULL DEFAULT 'nowe',
            reporter TEXT NOT NULL,
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL
        )
    """)
    conn.commit()
    conn.close()


def create_ticket(title, description, reporter):
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    conn = sqlite3.connect(DB)
    c = conn.cursor()
    c.execute(
        """
        INSERT INTO tickets (
            title, 
            description, 
            status, 
            reporter, 
            created_at,
            updated_at
        ) 
        VALUES (?, ?, ?, ?, ?, ?)
    """,
        (title, description, "nowe", reporter, now, now),
    )
    conn.commit()
    ticket_id = c.lastrowid
    conn.close()
    return ticket_id


def get_all_tickets(status=None):
    conn = sqlite3.connect(DB)
    c = conn.cursor()
    if status:
        c.execute("SELECT * FROM tickets WHERE status=? ORDER BY id DESC", (status,))
    else:
        c.execute("SELECT * FROM tickets ORDER BY id DESC")
    rows = c.fetchall()
    conn.close()
    return rows


def get_ticket_by_id(ticket_id):
    conn = sqlite3.connect(DB)
    c = conn.cursor()
    c.execute("SELECT * FROM tickets WHERE id = ?", (ticket_id,))
    row = c.fetchone()
    conn.close()
    return row


def update_ticket_status(ticket_id, new_status):
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    conn = sqlite3.connect(DB)
    c = conn.cursor()
    c.execute(
        "UPDATE tickets SET status=?, updated_at=? WHERE id=?",
        (new_status, now, ticket_id),
    )
    conn.commit()
    conn.close()


def delete_ticket_by_id(ticket_id):
    conn = sqlite3.connect(DB)
    c = conn.cursor()
    c.execute("DELETE FROM tickets WHERE id = ?", (ticket_id,))
    conn.commit()
    conn.close()
