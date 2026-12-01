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
