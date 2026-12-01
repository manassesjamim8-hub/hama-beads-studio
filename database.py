from contextlib import contextmanager
from datetime import date, datetime, timedelta
import hashlib
import json
import os
import secrets
import psycopg2
from psycopg2.extras import RealDictCursor
import streamlit as st

RANKS = [
    (0, "Aprendiz de Pino", "🌱"),
    (250, "Artesão de Beads", "🎨"),
    (700, "Mestre do Ferro", "🔥"),
    (1500, "Arquiteto Pixel", "💎"),
    (3000, "Grão-Mestre Hama", "👑"),
]

DAILY_MISSIONS_CATALOG = [
    {"key": "create_grid", "title": "Gerar ou editar um molde no Estúdio", "xp": 40},
    {"key": "social_interact", "title": "Curtir ou comentar uma arte na Comunidade", "xp": 35},
    {"key": "publish_or_save", "title": "Salvar um projeto ou publicar na Comunidade", "xp": 60},
]

DEFAULT_COLORS_SEED = [
    ("H01", "Branco", 248, 248, 248, 500, 100),
    ("H02", "Creme", 242, 232, 189, 300, 100),
    ("H03", "Amarelo", 245, 208, 45, 400, 100),
    ("H04", "Laranja", 235, 110, 35, 250, 100),
    ("H05", "Vermelho", 205, 35, 40, 400, 100),
    ("H06", "Rosa", 238, 130, 165, 200, 100),
    ("H07", "Roxo", 115, 55, 145, 200, 100),
    ("H08", "Azul Escuro", 30, 60, 140, 300, 100),
    ("H09", "Azul Claro", 65, 155, 220, 300, 100),
    ("H10", "Verde", 35, 145, 65, 350, 100),
    ("H11", "Verde Claro", 130, 200, 75, 200, 100),
    ("H12", "Marrom", 110, 65, 40, 250, 100),
    ("H17", "Cinza", 145, 150, 155, 300, 100),
    ("H18", "Preto", 25, 25, 28, 600, 150),
    ("H20", "Marrom Avermelhado", 145, 55, 45, 200, 100),
    ("H21", "Marrom Claro", 175, 125, 80, 200, 100),
    ("H22", "Vermelho Escuro", 145, 25, 35, 200, 100),
    ("H26", "Pele", 240, 190, 155, 250, 100),
    ("H27", "Bege", 215, 180, 140, 200, 100),
    ("H28", "Verde Escuro", 25, 85, 45, 250, 100),
    ("H29", "Vinhedo / Borgonha", 105, 30, 60, 150, 100),
    ("H43", "Amarelo Pastel", 248, 232, 130, 150, 100),
    ("H44", "Vermelho Pastel", 240, 120, 120, 150, 100),
    ("H45", "Roxo Pastel", 180, 145, 210, 150, 100),
    ("H46", "Azul Pastel", 140, 195, 235, 150, 100),
    ("H47", "Verde Pastel", 155, 220, 165, 150, 100),
    ("H48", "Rosa Pastel", 245, 180, 205, 150, 100),
]


def get_default_palette():
    return [
        {"code": c[0], "name": c[1], "r": c[2], "g": c[3], "b": c[4], "stock": c[5], "min_stock": c[6]}
        for c in DEFAULT_COLORS_SEED
    ]


def get_rank_info(xp):
    xp_val = max(0, int(xp or 0))
    level = (xp_val // 100) + 1
    current_rank = RANKS[0]
    next_rank_xp = None
    for idx, (req_xp, title, icon) in enumerate(RANKS):
        if xp_val >= req_xp:
            current_rank = (req_xp, title, icon)
            next_rank_xp = RANKS[idx + 1][0] if idx + 1 < len(RANKS) else None
    return {
        "level": level,
        "title": current_rank[1],
        "icon": current_rank[2],
        "next_rank_xp": next_rank_xp,
    }


def _resolve_database_url():
    if "DATABASE_URL" in st.secrets and st.secrets["DATABASE_URL"]:
        return st.secrets["DATABASE_URL"]
    env_url = os.environ.get("DATABASE_URL")
    if env_url:
        return env_url
    raise RuntimeError("DATABASE_URL não configurada em st.secrets nem nas variáveis de ambiente.")


def get_connection():
    return psycopg2.connect(_resolve_database_url(), cursor_factory=RealDictCursor)


@contextmanager
def _db_cursor(commit=False):
    conn = get_connection()
    cur = conn.cursor()
    try:
        yield cur
        if commit:
            conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        cur.close()
        conn.close()


def _hash_password(password, salt=None):
    if salt is None:
        salt = os.urandom(16).hex()
    pwd_hash = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt.encode("utf-8"), 100000).hex()
    return f"{salt}:{pwd_hash}"


def _verify_password(stored_password, provided_password):
    if not stored_password or ":" not in stored_password:
        return False
    salt, _ = stored_password.split(":", 1)
    return _hash_password(provided_password, salt) == stored_password


def _hash_token(token):
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def init_db():
    with _db_cursor(commit=True) as cur:
        cur.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id SERIAL PRIMARY KEY,
                name TEXT NOT NULL,
                email TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL,
                bio TEXT DEFAULT 'Apaixonado(a) por Hama Beads e Pixel Art!',
                avatar_color TEXT DEFAULT '#FF4B4B',
                avatar_base64 TEXT,
                xp INTEGER DEFAULT 0,
                created_at TEXT NOT NULL
            )
        """)
        cur.execute("ALTER TABLE users ADD COLUMN IF NOT EXISTS bio TEXT DEFAULT 'Apaixonado(a) por Hama Beads e Pixel Art!'")
        cur.execute("ALTER TABLE users ADD COLUMN IF NOT EXISTS avatar_color TEXT DEFAULT '#FF4B4B'")
        cur.execute("ALTER TABLE users ADD COLUMN IF NOT EXISTS avatar_base64 TEXT")
        cur.execute("ALTER TABLE users ADD COLUMN IF NOT EXISTS xp INTEGER DEFAULT 0")

        cur.execute("""
            CREATE TABLE IF NOT EXISTS user_sessions (
                token_hash TEXT PRIMARY KEY,
                user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                expires_at TIMESTAMP NOT NULL,
                created_at TIMESTAMP NOT NULL DEFAULT NOW()
            )
        """)

        cur.execute("""
            CREATE TABLE IF NOT EXISTS palette (
                user_id INTEGER REFERENCES users(id) ON DELETE CASCADE,
                code TEXT NOT NULL,
                name TEXT NOT NULL,
                r INTEGER NOT NULL,
                g INTEGER NOT NULL,
                b INTEGER NOT NULL,
                stock INTEGER DEFAULT 0,
                min_stock INTEGER DEFAULT 100,
                PRIMARY KEY (user_id, code)
            )
        """)
        cur.execute("ALTER TABLE palette ADD COLUMN IF NOT EXISTS stock INTEGER DEFAULT 0")
        cur.execute("ALTER TABLE palette ADD COLUMN IF NOT EXISTS min_stock INTEGER DEFAULT 100")

        cur.execute("""
            CREATE TABLE IF NOT EXISTS projects (
                id SERIAL PRIMARY KEY,
                user_id INTEGER REFERENCES users(id) ON DELETE CASCADE,
                name TEXT NOT NULL,
                width INTEGER NOT NULL,
                height INTEGER NOT NULL,
                grid_json TEXT NOT NULL,
                estimated_price REAL DEFAULT 0.0,
                created_at TEXT NOT NULL
            )
        """)

        cur.execute("""
            CREATE TABLE IF NOT EXISTS orders (
                id SERIAL PRIMARY KEY,
                user_id INTEGER REFERENCES users(id) ON DELETE CASCADE,
                client_name TEXT NOT NULL,
                project_id INTEGER REFERENCES projects(id) ON DELETE SET NULL,
                notes TEXT,
                price REAL NOT NULL,
                status TEXT DEFAULT 'Pendente',
                stock_deducted INTEGER DEFAULT 0,
                created_at TEXT NOT NULL
            )
        """)
        cur.execute("ALTER TABLE orders ADD COLUMN IF NOT EXISTS stock_deducted INTEGER DEFAULT 0")

        cur.execute("""
            CREATE TABLE IF NOT EXISTS community_posts (
                id SERIAL PRIMARY KEY,
                user_id INTEGER REFERENCES users(id) ON DELETE CASCADE,
                title TEXT NOT NULL,
                description TEXT,
                width INTEGER NOT NULL,
                height INTEGER NOT NULL,
                grid_json TEXT NOT NULL,
                views INTEGER DEFAULT 0,
                art_rank TEXT DEFAULT 'Rank B',
                xp_reward INTEGER DEFAULT 100,
                created_at TEXT NOT NULL
            )
        """)
        cur.execute("ALTER TABLE community_posts ADD COLUMN IF NOT EXISTS views INTEGER DEFAULT 0")
        cur.execute("ALTER TABLE community_posts ADD COLUMN IF NOT EXISTS art_rank TEXT DEFAULT 'Rank B'")
        cur.execute("ALTER TABLE community_posts ADD COLUMN IF NOT EXISTS xp_reward INTEGER DEFAULT 100")

        cur.execute("""
            CREATE TABLE IF NOT EXISTS post_likes (
                post_id INTEGER REFERENCES community_posts(id) ON DELETE CASCADE,
                user_id INTEGER REFERENCES users(id) ON DELETE CASCADE,
                PRIMARY KEY (post_id, user_id)
            )
        """)

        cur.execute("""
            CREATE TABLE IF NOT EXISTS post_comments (
                id SERIAL PRIMARY KEY,
                post_id INTEGER REFERENCES community_posts(id) ON DELETE CASCADE,
                user_id INTEGER REFERENCES users(id) ON DELETE CASCADE,
                content TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
        """)

        cur.execute("""
            CREATE TABLE IF NOT EXISTS daily_missions (
                user_id INTEGER REFERENCES users(id) ON DELETE CASCADE,
                mission_date TEXT NOT NULL,
                mission_key TEXT NOT NULL,
                completed INTEGER DEFAULT 0,
                PRIMARY KEY (user_id, mission_date, mission_key)
            )
        """)


def create_session_token(user_id, days=30):
    raw_token = secrets.token_urlsafe(32)
    token_hash = _hash_token(raw_token)
    expires_at = datetime.now() + timedelta(days=max(1, int(days)))
    with _db_cursor(commit=True) as cur:
        cur.execute("DELETE FROM user_sessions WHERE expires_at <= NOW()")
        cur.execute(
            "INSERT INTO user_sessions (token_hash, user_id, expires_at) VALUES (%s, %s, %s)",
            (token_hash, user_id, expires_at),
        )
    return raw_token


def get_user_by_session_token(raw_token):
    if not raw_token:
        return None
    token_hash = _hash_token(raw_token)
    with _db_cursor(commit=False) as cur:
        cur.execute(
            """
            SELECT u.id, u.name, u.email, u.bio, u.avatar_color, u.avatar_base64, u.xp, u.created_at
            FROM user_sessions s
            JOIN users u ON s.user_id = u.id
            WHERE s.token_hash = %s AND s.expires_at > NOW()
            """,
            (token_hash,),
        )
        row = cur.fetchone()
        return dict(row) if row else None


def delete_session_token(raw_token):
    if not raw_token:
        return
    token_hash = _hash_token(raw_token)
    with _db_cursor(commit=True) as cur:
        cur.execute("DELETE FROM user_sessions WHERE token_hash = %s", (token_hash,))


def _seed_user_palette(cur, user_id):
    rows = [(user_id, *c) for c in DEFAULT_COLORS_SEED]
    cur.executemany(
        """
        INSERT INTO palette (user_id, code, name, r, g, b, stock, min_stock)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
        ON CONFLICT (user_id, code) DO NOTHING
        """,
        rows,
    )


def register_user(name, email, password, avatar_color="#FF4B4B"):
    clean_email = (email or "").strip().lower()
    clean_name = (name or "").strip()
    try:
        with _db_cursor(commit=True) as cur:
            cur.execute(
                """
                INSERT INTO users (name, email, password_hash, avatar_color, xp, created_at)
                VALUES (%s, %s, %s, %s, 50, %s)
                RETURNING id, name, email, bio, avatar_color, avatar_base64, xp, created_at
                """,
                (clean_name, clean_email, _hash_password(password), avatar_color, datetime.now().strftime("%Y-%m-%d %H:%M")),
            )
            user = dict(cur.fetchone())
            _seed_user_palette(cur, user["id"])
            return True, user
    except psycopg2.IntegrityError:
        return False, "Este e-mail já está cadastrado."


def authenticate_user(email, password):
    clean_email = (email or "").strip().lower()
    with _db_cursor(commit=False) as cur:
        cur.execute("SELECT * FROM users WHERE email = %s", (clean_email,))
        row = cur.fetchone()
    if row and _verify_password(row["password_hash"], password):
        user = dict(row)
        user.pop("password_hash", None)
        return user
    return None


def get_user_profile(user_id):
    if not user_id:
        return None
    with _db_cursor(commit=False) as cur:
        cur.execute(
            "SELECT id, name, email, bio, avatar_color, avatar_base64, xp, created_at FROM users WHERE id = %s",
            (user_id,),
        )
        row = cur.fetchone()
        return dict(row) if row else None


def get_all_users():
    with _db_cursor(commit=False) as cur:
        cur.execute("SELECT id, name, bio, avatar_color, avatar_base64, xp, created_at FROM users ORDER BY xp DESC")
        return [dict(r) for r in cur.fetchall()]


def update_user_profile(user_id, name, bio, avatar_color, avatar_base64=None):
    with _db_cursor(commit=True) as cur:
        if avatar_base64 is not None:
            cur.execute(
                "UPDATE users SET name = %s, bio = %s, avatar_color = %s, avatar_base64 = %s WHERE id = %s",
                ((name or "").strip(), (bio or "").strip(), avatar_color, avatar_base64, user_id),
            )
        else:
            cur.execute(
                "UPDATE users SET name = %s, bio = %s, avatar_color = %s WHERE id = %s",
                ((name or "").strip(), (bio or "").strip(), avatar_color, user_id),
            )


def add_xp(user_id, amount):
    if not user_id:
        return 0
    with _db_cursor(commit=True) as cur:
        cur.execute(
            "UPDATE users SET xp = COALESCE(xp, 0) + %s WHERE id = %s RETURNING xp",
            (int(amount), user_id),
        )
        row = cur.fetchone()
        return row["xp"] if row else 0


def get_daily_missions_status(user_id):
    today = date.today().isoformat()
    done_map = {}
    if user_id:
        with _db_cursor(commit=False) as cur:
            cur.execute(
                "SELECT mission_key, completed FROM daily_missions WHERE user_id = %s AND mission_date = %s",
                (user_id, today),
            )
            done_map = {r["mission_key"]: r["completed"] for r in cur.fetchall()}

    return [{**m, "completed": bool(done_map.get(m["key"], 0))} for m in DAILY_MISSIONS_CATALOG]


def complete_daily_mission(user_id, mission_key):
    if not user_id:
        return False
    today = date.today().isoformat()
    mission = next((m for m in DAILY_MISSIONS_CATALOG if m["key"] == mission_key), None)
    if not mission:
        return False

    with _db_cursor(commit=True) as cur:
        cur.execute(
            "SELECT completed FROM daily_missions WHERE user_id = %s AND mission_date = %s AND mission_key = %s",
            (user_id, today, mission_key),
        )
        row = cur.fetchone()
        if row and row["completed"] == 1:
            return False
        cur.execute(
            """
            INSERT INTO daily_missions (user_id, mission_date, mission_key, completed)
            VALUES (%s, %s, %s, 1)
            ON CONFLICT (user_id, mission_date, mission_key) DO UPDATE SET completed = 1
            """,
            (user_id, today, mission_key),
        )
        cur.execute("UPDATE users SET xp = COALESCE(xp, 0) + %s WHERE id = %s", (mission["xp"], user_id))
        return True


def publish_community_post(user_id, title, description, width, height, grid, art_rank="Rank B", xp_reward=100):
    with _db_cursor(commit=True) as cur:
        cur.execute(
            """
            INSERT INTO community_posts (user_id, title, description, width, height, grid_json, views, art_rank, xp_reward, created_at)
            VALUES (%s, %s, %s, %s, %s, %s, 1, %s, %s, %s)
            """,
            (
                user_id,
                (title or "").strip(),
                (description or "").strip(),
                int(width),
                int(height),
                json.dumps(grid),
                art_rank,
                int(xp_reward),
                datetime.now().strftime("%Y-%m-%d %H:%M"),
            ),
        )
    add_xp(user_id, xp_reward)
    complete_daily_mission(user_id, "publish_or_save")


def increment_post_views(post_ids):
    if not post_ids:
        return
    with _db_cursor(commit=True) as cur:
        cur.execute("UPDATE community_posts SET views = COALESCE(views, 0) + 1 WHERE id = ANY(%s)", (list(post_ids),))


def get_community_posts(current_user_id=None, author_id=None, order_by="recent"):
    uid_param = current_user_id if current_user_id else -1
    params = [uid_param]
    where_clause = ""
    if author_id is not None:
        where_clause = "WHERE cp.user_id = %s"
        params.append(author_id)

    order_sql = "ORDER BY cp.id DESC"
    if order_by == "likes":
        order_sql = "ORDER BY likes_count DESC, cp.id DESC"
    elif order_by == "views":
        order_sql = "ORDER BY cp.views DESC, cp.id DESC"

    query = f"""
        SELECT cp.*, u.name as author_name, u.avatar_color as author_color, u.avatar_base64 as author_avatar, u.xp as author_xp,
               (SELECT COUNT(*) FROM post_likes pl WHERE pl.post_id = cp.id) as likes_count,
               (SELECT COUNT(*) FROM post_likes pl WHERE pl.post_id = cp.id AND pl.user_id = %s) as user_liked
        FROM community_posts cp
        JOIN users u ON cp.user_id = u.id
        {where_clause}
        {order_sql}
    """
    with _db_cursor(commit=False) as cur:
        cur.execute(query, tuple(params))
        posts = [dict(r) for r in cur.fetchall()]
        for p in posts:
            try:
                p["grid"] = json.loads(p["grid_json"])
            except Exception:
                p["grid"] = []
            cur.execute(
                """
                SELECT pc.*, u.name as author_name, u.xp as author_xp
                FROM post_comments pc
                JOIN users u ON pc.user_id = u.id
                WHERE pc.post_id = %s
                ORDER BY pc.id ASC
                """,
                (p["id"],),
            )
            p["comments"] = [dict(c) for c in cur.fetchall()]
    return posts


def toggle_post_like(post_id, user_id, author_id):
    with _db_cursor(commit=True) as cur:
        cur.execute("SELECT 1 FROM post_likes WHERE post_id = %s AND user_id = %s", (post_id, user_id))
        exists = cur.fetchone()
        if exists:
            cur.execute("DELETE FROM post_likes WHERE post_id = %s AND user_id = %s", (post_id, user_id))
            liked_now = False
        else:
            cur.execute("INSERT INTO post_likes (post_id, user_id) VALUES (%s, %s)", (post_id, user_id))
            liked_now = True
    if liked_now:
        if author_id != user_id:
            add_xp(author_id, 15)
        complete_daily_mission(user_id, "social_interact")


def add_post_comment(post_id, user_id, content):
    clean = (content or "").strip()
    if not clean:
        return
    with _db_cursor(commit=True) as cur:
        cur.execute(
            "INSERT INTO post_comments (post_id, user_id, content, created_at) VALUES (%s, %s, %s, %s)",
            (post_id, user_id, clean, datetime.now().strftime("%Y-%m-%d %H:%M")),
        )
    add_xp(user_id, 10)
    complete_daily_mission(user_id, "social_interact")


def delete_community_post(post_id, user_id):
    with _db_cursor(commit=True) as cur:
        cur.execute("DELETE FROM community_posts WHERE id = %s AND user_id = %s", (post_id, user_id))


def get_palette(user_id=None, only_in_stock=False):
    if not user_id:
        base = get_default_palette()
        return [c for c in base if c["stock"] > 0] if only_in_stock else base
    query = "SELECT * FROM palette WHERE user_id = %s"
    if only_in_stock:
        query += " AND stock > 0"
    query += " ORDER BY code"
    with _db_cursor(commit=False) as cur:
        cur.execute(query, (user_id,))
        rows = [dict(row) for row in cur.fetchall()]
    return rows if rows else get_default_palette()


def get_global_palette_map(user_id=None):
    global_map = {c["code"]: c for c in get_default_palette()}
    with _db_cursor(commit=False) as cur:
        cur.execute("SELECT DISTINCT ON (code) code, name, r, g, b FROM palette ORDER BY code, user_id")
        for row in cur.fetchall():
            global_map[row["code"]] = dict(row)
        if user_id:
            cur.execute("SELECT * FROM palette WHERE user_id = %s", (user_id,))
            for row in cur.fetchall():
                global_map[row["code"]] = dict(row)
    return global_map


def add_palette_color(user_id, code, name, r, g, b, stock, min_stock):
    clean_code = (code or "").strip().upper()
    clean_name = (name or "").strip()
    try:
        with _db_cursor(commit=True) as cur:
            cur.execute(
                """
                INSERT INTO palette (user_id, code, name, r, g, b, stock, min_stock)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                """,
                (user_id, clean_code, clean_name, int(r), int(g), int(b), max(0, int(stock)), max(0, int(min_stock))),
            )
        return True, "Cor cadastrada com sucesso!"
    except psycopg2.IntegrityError:
        return False, f"O código '{clean_code}' já existe na sua paleta."


def update_stock(user_id, code, new_stock):
    with _db_cursor(commit=True) as cur:
        cur.execute(
            "UPDATE palette SET stock = %s WHERE user_id = %s AND code = %s",
            (max(0, int(new_stock)), user_id, code),
        )


def deduct_stock_batch(user_id, counts_dict, allow_floor_zero=True):
    shortages = {}
    with _db_cursor(commit=True) as cur:
        for code, qty in (counts_dict or {}).items():
            req = int(qty or 0)
            if not code or req <= 0:
                continue
            cur.execute("SELECT stock FROM palette WHERE user_id = %s AND code = %s", (user_id, code))
            row = cur.fetchone()
            current = int(row["stock"]) if row else 0
            if current < req:
                shortages[code] = req - current
            if allow_floor_zero:
                cur.execute(
                    "UPDATE palette SET stock = GREATEST(0, stock - %s) WHERE user_id = %s AND code = %s",
                    (req, user_id, code),
                )
            else:
                if current < req:
                    raise ValueError(f"Saldo insuficiente para {code}: necessário {req}, disponível {current}.")
                cur.execute(
                    "UPDATE palette SET stock = stock - %s WHERE user_id = %s AND code = %s",
                    (req, user_id, code),
                )
    return shortages


def save_project(user_id, name, width, height, grid, estimated_price):
    with _db_cursor(commit=True) as cur:
        cur.execute(
            """
            INSERT INTO projects (user_id, name, width, height, grid_json, estimated_price, created_at)
            VALUES (%s, %s, %s, %s, %s, %s, %s)
            """,
            (
                user_id,
                (name or "").strip(),
                int(width),
                int(height),
                json.dumps(grid),
                float(estimated_price or 0.0),
                datetime.now().strftime("%Y-%m-%d %H:%M"),
            ),
        )
    add_xp(user_id, 30)
    complete_daily_mission(user_id, "publish_or_save")


def get_projects(user_id):
    with _db_cursor(commit=False) as cur:
        cur.execute("SELECT * FROM projects WHERE user_id = %s ORDER BY id DESC", (user_id,))
        rows = [dict(row) for row in cur.fetchall()]
    for r in rows:
        try:
            r["grid"] = json.loads(r["grid_json"])
        except Exception:
            r["grid"] = []
    return rows


def delete_project(user_id, project_id):
    with _db_cursor(commit=True) as cur:
        cur.execute("DELETE FROM projects WHERE id = %s AND user_id = %s", (project_id, user_id))


def create_order(user_id, client_name, project_id, notes, price):
    with _db_cursor(commit=True) as cur:
        cur.execute(
            """
            INSERT INTO orders (user_id, client_name, project_id, notes, price, status, created_at)
            VALUES (%s, %s, %s, %s, %s, 'Pendente', %s)
            """,
            (
                user_id,
                (client_name or "").strip(),
                project_id,
                (notes or "").strip(),
                float(price or 0.0),
                datetime.now().strftime("%Y-%m-%d %H:%M"),
            ),
        )


def get_orders(user_id):
    query = """
        SELECT o.*, p.name as project_name, p.grid_json
        FROM orders o
        LEFT JOIN projects p ON o.project_id = p.id
        WHERE o.user_id = %s
        ORDER BY o.id DESC
    """
    with _db_cursor(commit=False) as cur:
        cur.execute(query, (user_id,))
        return [dict(row) for row in cur.fetchall()]


def update_order_status(user_id, order_id, new_status, mark_deducted=False):
    with _db_cursor(commit=True) as cur:
        if mark_deducted:
            cur.execute(
                "UPDATE orders SET status = %s, stock_deducted = 1 WHERE id = %s AND user_id = %s",
                (new_status, order_id, user_id),
            )
        else:
            cur.execute(
                "UPDATE orders SET status = %s WHERE id = %s AND user_id = %s",
                (new_status, order_id, user_id),
            )
