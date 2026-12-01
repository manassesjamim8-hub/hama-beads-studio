import json
import os
import secrets
from datetime import datetime, timedelta, timezone
import psycopg2
from psycopg2.extras import RealDictCursor


SESSION_TTL_DAYS = 30


def get_connection():
    db_url = os.environ.get("DATABASE_URL")
    if db_url:
        return psycopg2.connect(db_url, cursor_factory=RealDictCursor)
    return psycopg2.connect(
        host=os.environ.get("DB_HOST", "localhost"),
        port=int(os.environ.get("DB_PORT", "5432")),
        dbname=os.environ.get("DB_NAME", "postgres"),
        user=os.environ.get("DB_USER", "postgres"),
        password=os.environ.get("DB_PASSWORD", ""),
        cursor_factory=RealDictCursor,
    )


def init_session_tables():
    sql = """
    CREATE TABLE IF NOT EXISTS user_sessions (
        id SERIAL PRIMARY KEY,
        user_id INTEGER NOT NULL,
        session_token TEXT UNIQUE NOT NULL,
        expires_at TIMESTAMPTZ NOT NULL,
        created_at TIMESTAMPTZ DEFAULT NOW()
    );
    ALTER TABLE user_sessions ADD COLUMN IF NOT EXISTS user_id INTEGER;
    ALTER TABLE user_sessions ADD COLUMN IF NOT EXISTS session_token TEXT;
    ALTER TABLE user_sessions ADD COLUMN IF NOT EXISTS expires_at TIMESTAMPTZ;
    ALTER TABLE user_sessions ADD COLUMN IF NOT EXISTS created_at TIMESTAMPTZ DEFAULT NOW();
    CREATE UNIQUE INDEX IF NOT EXISTS idx_user_sessions_token ON user_sessions(session_token);
    """
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(sql)
        conn.commit()


def init_db():
    init_session_tables()


def create_session_token(user_id: int, days: int = SESSION_TTL_DAYS) -> str:
    init_session_tables()
    token = secrets.token_urlsafe(32)
    expires_at = datetime.now(timezone.utc) + timedelta(days=days)
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO user_sessions (user_id, session_token, expires_at)
                VALUES (%s, %s, %s)
                """,
                (user_id, token, expires_at),
            )
        conn.commit()
    return token


def get_user_by_session_token(token: str):
    if not token:
        return None
    init_session_tables()
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT u.*
                FROM user_sessions s
                JOIN users u ON u.id = s.user_id
                WHERE s.session_token = %s
                  AND s.expires_at > NOW()
                LIMIT 1
                """,
                (token,),
            )
            return cur.fetchone()


def revoke_session_token(token: str):
    if not token:
        return
    init_session_tables()
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("DELETE FROM user_sessions WHERE session_token = %s", (token,))
        conn.commit()


def _hex_to_rgb(hex_str: str) -> tuple[int, int, int]:
    cleaned = str(hex_str or "#FFFFFF").strip().lstrip("#")
    if len(cleaned) == 3:
        cleaned = "".join(ch * 2 for ch in cleaned)
    if len(cleaned) != 6:
        return (255, 255, 255)
    try:
        return (
            int(cleaned[0:2], 16),
            int(cleaned[2:4], 16),
            int(cleaned[4:6], 16),
        )
    except ValueError:
        return (255, 255, 255)


def _normalize_palette(items):
    normalized = []
    if isinstance(items, str):
        try:
            items = json.loads(items)
        except Exception:
            return []
    if not isinstance(items, list):
        return []
    for idx, item in enumerate(items, start=1):
        if not isinstance(item, dict):
            continue
        hex_val = str(item.get("hex") or item.get("color") or "#FFFFFF")
        code_val = str(item.get("code") or item.get("id") or f"H{idx:02d}")
        name_val = str(item.get("name") or code_val)
        r, g, b = _hex_to_rgb(hex_val)
        entry = dict(item)
        entry["code"] = code_val
        entry["name"] = name_val
        entry["hex"] = hex_val
        entry["r"] = int(item.get("r") if item.get("r") is not None else r)
        entry["g"] = int(item.get("g") if item.get("g") is not None else g)
        entry["b"] = int(item.get("b") if item.get("b") is not None else b)
        normalized.append(entry)
    return normalized


def get_palette(user_id=None):
    default_palette = _normalize_palette([
        {"code": "H01", "name": "Branco", "hex": "#FFFFFF"},
        {"code": "H02", "name": "Preto", "hex": "#111827"},
        {"code": "H03", "name": "Vermelho", "hex": "#EF4444"},
        {"code": "H04", "name": "Laranja", "hex": "#F97316"},
        {"code": "H05", "name": "Amarelo", "hex": "#EAB308"},
        {"code": "H06", "name": "Verde", "hex": "#22C55E"},
        {"code": "H07", "name": "Azul", "hex": "#3B82F6"},
        {"code": "H08", "name": "Roxo", "hex": "#A855F7"},
        {"code": "H09", "name": "Rosa", "hex": "#EC4899"},
        {"code": "H10", "name": "Marrom", "hex": "#92400E"},
        {"code": "H11", "name": "Cinza", "hex": "#9CA3AF"},
    ])
    if not user_id:
        return default_palette
    try:
        with get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    SELECT palette_data
                    FROM user_palettes
                    WHERE user_id = %s
                    LIMIT 1
                    """,
                    (user_id,),
                )
                row = cur.fetchone()
                if row and row.get("palette_data"):
                    parsed = _normalize_palette(row["palette_data"])
                    if parsed:
                        return parsed
    except Exception:
        pass
    return default_palette


def get_global_palette_map(user_id=None):
    palette_list = get_palette(user_id)
    palette_map = {}
    for idx, item in enumerate(palette_list, start=1):
        if not isinstance(item, dict):
            continue
        code = str(item.get("code") or item.get("id") or f"H{idx:02d}")
        entry = dict(item)
        entry["code"] = code
        palette_map[code] = entry
    return palette_map
