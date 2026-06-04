import sqlite3
from contextlib import contextmanager
from datetime import datetime, date
from pathlib import Path
from typing import Optional

DB_PATH = Path("data/cases.db")

STATUSES = ["Open", "Under Investigation", "Pending Review", "Closed - Fraud", "Closed - No Fraud", "Escalated"]
PRIORITIES = ["Critical", "High", "Medium", "Low"]
FRAUD_TYPES = [
    "Account Takeover", "Identity Theft", "Payment Fraud", "Money Laundering",
    "Check Fraud", "Wire Fraud", "Card Fraud", "Phishing", "Insider Threat", "Other",
]


def _connect(db_path: Path = DB_PATH) -> sqlite3.Connection:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(db_path))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA foreign_keys=ON")
    return conn


@contextmanager
def get_conn(db_path: Path = DB_PATH):
    conn = _connect(db_path)
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db(db_path: Path = DB_PATH) -> None:
    with get_conn(db_path) as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS cases (
                id              INTEGER PRIMARY KEY AUTOINCREMENT,
                case_number     TEXT NOT NULL UNIQUE,
                title           TEXT NOT NULL,
                fraud_type      TEXT NOT NULL,
                priority        TEXT NOT NULL DEFAULT 'Medium',
                status          TEXT NOT NULL DEFAULT 'Open',
                assigned_to     TEXT DEFAULT '',
                amount_involved REAL DEFAULT 0.0,
                customer_id     TEXT DEFAULT '',
                account_number  TEXT DEFAULT '',
                description     TEXT DEFAULT '',
                opened_at       TEXT NOT NULL,
                updated_at      TEXT NOT NULL,
                closed_at       TEXT
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS notes (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                case_id     INTEGER NOT NULL,
                analyst     TEXT NOT NULL,
                content     TEXT NOT NULL,
                created_at  TEXT NOT NULL,
                FOREIGN KEY (case_id) REFERENCES cases(id) ON DELETE CASCADE
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS case_history (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                case_id     INTEGER NOT NULL,
                field       TEXT NOT NULL,
                old_value   TEXT,
                new_value   TEXT,
                changed_by  TEXT NOT NULL,
                changed_at  TEXT NOT NULL,
                FOREIGN KEY (case_id) REFERENCES cases(id) ON DELETE CASCADE
            )
        """)


def _next_case_number(conn: sqlite3.Connection) -> str:
    row = conn.execute("SELECT COUNT(*) as cnt FROM cases").fetchone()
    return f"CASE-{(row['cnt'] + 1):05d}"


def create_case(title: str, fraud_type: str, priority: str = "Medium",
                assigned_to: str = "", amount_involved: float = 0.0,
                customer_id: str = "", account_number: str = "",
                description: str = "", db_path: Path = DB_PATH) -> int:
    now = datetime.now().isoformat()
    with get_conn(db_path) as conn:
        case_number = _next_case_number(conn)
        cur = conn.execute("""
            INSERT INTO cases (case_number, title, fraud_type, priority, status, assigned_to,
                               amount_involved, customer_id, account_number, description,
                               opened_at, updated_at)
            VALUES (?, ?, ?, ?, 'Open', ?, ?, ?, ?, ?, ?, ?)
        """, (case_number, title, fraud_type, priority, assigned_to,
               amount_involved, customer_id, account_number, description, now, now))
        return cur.lastrowid


def update_case_status(case_id: int, new_status: str, changed_by: str = "System",
                       db_path: Path = DB_PATH) -> None:
    now = datetime.now().isoformat()
    with get_conn(db_path) as conn:
        old = conn.execute("SELECT status FROM cases WHERE id=?", (case_id,)).fetchone()
        old_status = old["status"] if old else ""
        closed_at = now if "Closed" in new_status else None

        if closed_at:
            conn.execute("UPDATE cases SET status=?, updated_at=?, closed_at=? WHERE id=?",
                         (new_status, now, closed_at, case_id))
        else:
            conn.execute("UPDATE cases SET status=?, updated_at=? WHERE id=?",
                         (new_status, now, case_id))

        conn.execute("""
            INSERT INTO case_history (case_id, field, old_value, new_value, changed_by, changed_at)
            VALUES (?, 'status', ?, ?, ?, ?)
        """, (case_id, old_status, new_status, changed_by, now))


def update_case(case_id: int, **kwargs) -> None:
    now = datetime.now().isoformat()
    allowed = {"title", "fraud_type", "priority", "assigned_to", "amount_involved",
                "customer_id", "account_number", "description"}
    updates = {k: v for k, v in kwargs.items() if k in allowed}
    if not updates:
        return
    set_clause = ", ".join(f"{k}=?" for k in updates)
    values = list(updates.values()) + [now, case_id]
    with get_conn() as conn:
        conn.execute(f"UPDATE cases SET {set_clause}, updated_at=? WHERE id=?", values)


def delete_case(case_id: int, db_path: Path = DB_PATH) -> None:
    with get_conn(db_path) as conn:
        conn.execute("DELETE FROM cases WHERE id=?", (case_id,))


def get_case(case_id: int, db_path: Path = DB_PATH) -> Optional[dict]:
    with get_conn(db_path) as conn:
        row = conn.execute("SELECT * FROM cases WHERE id=?", (case_id,)).fetchone()
    return dict(row) if row else None


def get_all_cases(status: Optional[str] = None, priority: Optional[str] = None,
                  fraud_type: Optional[str] = None, db_path: Path = DB_PATH) -> list[dict]:
    query = "SELECT * FROM cases WHERE 1=1"
    params = []
    if status:
        query += " AND status=?"
        params.append(status)
    if priority:
        query += " AND priority=?"
        params.append(priority)
    if fraud_type:
        query += " AND fraud_type=?"
        params.append(fraud_type)
    query += " ORDER BY opened_at DESC"
    with get_conn(db_path) as conn:
        rows = conn.execute(query, params).fetchall()
    return [dict(r) for r in rows]


def search_cases(query: str, db_path: Path = DB_PATH) -> list[dict]:
    q = f"%{query.lower()}%"
    with get_conn(db_path) as conn:
        rows = conn.execute("""
            SELECT * FROM cases
            WHERE lower(title) LIKE ? OR lower(case_number) LIKE ?
               OR lower(customer_id) LIKE ? OR lower(account_number) LIKE ?
            ORDER BY opened_at DESC
        """, (q, q, q, q)).fetchall()
    return [dict(r) for r in rows]


def add_note(case_id: int, analyst: str, content: str,
             db_path: Path = DB_PATH) -> int:
    now = datetime.now().isoformat()
    with get_conn(db_path) as conn:
        cur = conn.execute("""
            INSERT INTO notes (case_id, analyst, content, created_at)
            VALUES (?, ?, ?, ?)
        """, (case_id, analyst, content, now))
        conn.execute("UPDATE cases SET updated_at=? WHERE id=?", (now, case_id))
        return cur.lastrowid


def get_notes(case_id: int, db_path: Path = DB_PATH) -> list[dict]:
    with get_conn(db_path) as conn:
        rows = conn.execute(
            "SELECT * FROM notes WHERE case_id=? ORDER BY created_at DESC", (case_id,)
        ).fetchall()
    return [dict(r) for r in rows]


def get_history(case_id: int, db_path: Path = DB_PATH) -> list[dict]:
    with get_conn(db_path) as conn:
        rows = conn.execute(
            "SELECT * FROM case_history WHERE case_id=? ORDER BY changed_at DESC", (case_id,)
        ).fetchall()
    return [dict(r) for r in rows]


def get_summary_stats(db_path: Path = DB_PATH) -> dict:
    with get_conn(db_path) as conn:
        total = conn.execute("SELECT COUNT(*) as n FROM cases").fetchone()["n"]
        open_cases = conn.execute("SELECT COUNT(*) as n FROM cases WHERE status='Open'").fetchone()["n"]
        critical = conn.execute("SELECT COUNT(*) as n FROM cases WHERE priority='Critical'").fetchone()["n"]
        total_amount = conn.execute("SELECT COALESCE(SUM(amount_involved),0) as s FROM cases").fetchone()["s"]
        by_status = {r["status"]: r["cnt"] for r in conn.execute(
            "SELECT status, COUNT(*) as cnt FROM cases GROUP BY status"
        ).fetchall()}
        by_type = {r["fraud_type"]: r["cnt"] for r in conn.execute(
            "SELECT fraud_type, COUNT(*) as cnt FROM cases GROUP BY fraud_type ORDER BY cnt DESC LIMIT 5"
        ).fetchall()}
    return {
        "total": total,
        "open": open_cases,
        "critical": critical,
        "total_amount": round(total_amount, 2),
        "by_status": by_status,
        "by_type": by_type,
    }
