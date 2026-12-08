import sqlite3
import os
import json
import base64
from datetime import datetime, timezone

DATABASE_URL = os.environ.get("DATABASE_URL")

def get_connection():
    if DATABASE_URL:
        import psycopg2
        url = DATABASE_URL
        if url.startswith("postgres://"):
            url = url.replace("postgres://", "postgresql://", 1)
        conn = psycopg2.connect(url, connect_timeout=10)
        return conn, True
    else:
        DB_PATH = os.path.join(os.path.dirname(__file__), 'visage_scans.db')
        conn = sqlite3.connect(DB_PATH, timeout=15.0)
        conn.execute("PRAGMA journal_mode=WAL")
        conn.execute("PRAGMA synchronous=NORMAL")
        return conn, False

def _safe_json_loads(raw) -> dict:
    """Parse a JSON column safely, returning {} on null or malformed payloads."""
    if isinstance(raw, dict):
        return raw
    if not raw:
        return {}
    try:
        parsed = json.loads(raw)
        return parsed if isinstance(parsed, dict) else {}
    except (TypeError, ValueError):
        return {}


def _row_to_scan_dict(row, cursor, is_pg: bool) -> dict:
    if is_pg:
        colnames = [desc[0] for desc in cursor.description]
        row_dict = dict(zip(colnames, row))
    else:
        row_dict = dict(row)

    return {
        "id": row_dict["id"],
        "user_id": row_dict["user_id"],
        "full_name": row_dict["full_name"],
        "age": row_dict["age"],
        "gender": row_dict["gender"],
        "timestamp": row_dict["timestamp"],
        "image_base64": row_dict["image_base64"],
        "vitals_ai": _safe_json_loads(row_dict.get("vitals_json")),
        "empathic_ai": _safe_json_loads(row_dict.get("empathic_json")),
        "dermal_health": _safe_json_loads(row_dict.get("dermal_json"))
    }

def init_db():
    conn, is_pg = get_connection()
    try:
        c = conn.cursor()
        if is_pg:
            c.execute('''
                CREATE TABLE IF NOT EXISTS scans (
                    id SERIAL PRIMARY KEY,
                    user_id TEXT,
                    full_name TEXT,
                    age TEXT,
                    gender TEXT,
                    timestamp TEXT,
                    image_base64 TEXT,
                    vitals_json TEXT,
                    empathic_json TEXT,
                    dermal_json TEXT
                )
            ''')
        else:
            c.execute('''
                CREATE TABLE IF NOT EXISTS scans (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id TEXT,
                    full_name TEXT,
                    age TEXT,
                    gender TEXT,
                    timestamp TEXT,
                    image_base64 TEXT,
                    vitals_json TEXT,
                    empathic_json TEXT,
                    dermal_json TEXT
                )
            ''')
        c.execute('''
            CREATE INDEX IF NOT EXISTS idx_scans_user_id_ts
            ON scans (user_id, timestamp DESC)
        ''')
        conn.commit()
    finally:
        conn.close()

def insert_scan(user_id: str, full_name: str, age: str, gender: str, image_bytes: bytes, metrics: dict):
    conn, is_pg = get_connection()
    try:
        c = conn.cursor()
        timestamp = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
        image_b64 = base64.b64encode(image_bytes or b"").decode('utf-8')
        metrics = metrics or {}
        
        vitals_str = json.dumps(metrics.get("vitals_ai", {}))
        empathic_str = json.dumps(metrics.get("empathic_ai", {}))
        dermal_str = json.dumps(metrics.get("dermal_health", {}))
        
        param = "%s" if is_pg else "?"
        c.execute(f'''
            INSERT INTO scans (user_id, full_name, age, gender, timestamp, image_base64, vitals_json, empathic_json, dermal_json)
            VALUES ({param}, {param}, {param}, {param}, {param}, {param}, {param}, {param}, {param})
        ''', (user_id, full_name, age, gender, timestamp, image_b64, vitals_str, empathic_str, dermal_str))
        
        c.execute('''
            CREATE INDEX IF NOT EXISTS idx_scans_user_id_ts
            ON scans (user_id, timestamp DESC)
        ''')
        conn.commit()
    finally:
        conn.close()

def get_all_scans(limit: int = 100, offset: int = 0):
    safe_limit = max(1, min(int(limit), 500))
    safe_offset = max(0, int(offset))
    conn, is_pg = get_connection()
    try:
        if not is_pg:
            conn.row_factory = sqlite3.Row
        c = conn.cursor()
        param = "%s" if is_pg else "?"
        c.execute(
            f'SELECT * FROM scans ORDER BY timestamp DESC LIMIT {param} OFFSET {param}',
            (safe_limit, safe_offset),
        )
        rows = c.fetchall()
        return [_row_to_scan_dict(row, c, is_pg) for row in rows]
    finally:
        conn.close()

def get_scan_by_user_id(user_id: str):
    conn, is_pg = get_connection()
    try:
        if not is_pg:
            conn.row_factory = sqlite3.Row
        c = conn.cursor()
        param = "%s" if is_pg else "?"
        c.execute(f'SELECT * FROM scans WHERE user_id = {param} ORDER BY timestamp DESC LIMIT 1', (user_id,))
        row = c.fetchone()
        if not row:
            return None
        return _row_to_scan_dict(row, c, is_pg)
    finally:
        conn.close()


def check_db_health() -> bool:
    """Verify database connectivity with a lightweight SELECT 1 probe."""
    conn, _ = get_connection()
    try:
        c = conn.cursor()
        c.execute("SELECT 1")
        c.fetchone()
        return True
    finally:
        conn.close()
