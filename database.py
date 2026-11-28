import streamlit as st
import psycopg2
from psycopg2.extras import RealDictCursor
import json
import hashlib
import os
from datetime import datetime

def get_connection():
    return psycopg2.connect(st.secrets["DATABASE_URL"], cursor_factory=RealDictCursor)

def _hash_password(password, salt=None):
    if salt is None:
        salt = os.urandom(16).hex()
    pwd_hash = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt.encode("utf-8"), 100000).hex()
    return f"{salt}:{pwd_hash}"

def _verify_password(stored_password, provided_password):
    salt, _ = stored_password.split(":")
    return _hash_password(provided_password, salt) == stored_password

def init_db():
    conn = get_connection()
    cur = conn.cursor()

    cur.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id SERIAL PRIMARY KEY,
            name TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            created_at TEXT NOT NULL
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

    conn.commit()
    cur.close()
    conn.close()

def _seed_user_palette(cur, user_id):
    initial_colors = [
        (user_id, "H01", "Branco", 248, 248, 248, 500, 100),
        (user_id, "H02", "Creme", 242, 232, 189, 300, 100),
        (user_id, "H03", "Amarelo", 245, 208, 45, 400, 100),
        (user_id, "H04", "Laranja", 235, 110, 35, 250, 100),
        (user_id, "H05", "Vermelho", 205, 35, 40, 400, 100),
        (user_id, "H06", "Rosa", 238, 130, 165, 200, 100),
        (user_id, "H07", "Roxo", 115, 55, 145, 200, 100),
        (user_id, "H08", "Azul Escuro", 30, 60, 140, 300, 100),
        (user_id, "H09", "Azul Claro", 65, 155, 220, 300, 100),
        (user_id, "H10", "Verde", 35, 145, 65, 350, 100),
        (user_id, "H11", "Verde Claro", 130, 200, 75, 200, 100),
        (user_id, "H12", "Marrom", 110, 65, 40, 250, 100),
        (user_id, "H17", "Cinza", 145, 150, 155, 300, 100),
        (user_id, "H18", "Preto", 25, 25, 28, 600, 150),
        (user_id, "H20", "Marrom Avermelhado", 145, 55, 45, 200, 100),
        (user_id, "H21", "Marrom Claro", 175, 125, 80, 200, 100),
        (user_id, "H22", "Vermelho Escuro", 145, 25, 35, 200, 100),
        (user_id, "H26", "Pele", 240, 190, 155, 250, 100),
        (user_id, "H27", "Bege", 215, 180, 140, 200, 100),
        (user_id, "H28", "Verde Escuro", 25, 85, 45, 250, 100),
        (user_id, "H29", "Vinhedo / Borgonha", 105, 30, 60, 150, 100),
        (user_id, "H43", "Amarelo Pastel", 248, 232, 130, 150, 100),
        (user_id, "H44", "Vermelho Pastel", 240, 120, 120, 150, 100),
        (user_id, "H45", "Roxo Pastel", 180, 145, 210, 150, 100),
        (user_id, "H46", "Azul Pastel", 140, 195, 235, 150, 100),
        (user_id, "H47", "Verde Pastel", 155, 220, 165, 150, 100),
        (user_id, "H48", "Rosa Pastel", 245, 180, 205, 150, 100),
    ]
    cur.executemany(
        "INSERT INTO palette (user_id, code, name, r, g, b, stock, min_stock) VALUES (%s, %s, %s, %s, %s, %s, %s, %s)",
        initial_colors
    )

def register_user(name, email, password):
    conn = get_connection()
    cur = conn.cursor()
    clean_email = email.strip().lower()
    try:
        cur.execute(
            "INSERT INTO users (name, email, password_hash, created_at) VALUES (%s, %s, %s, %s) RETURNING id, name, email",
            (name.strip(), clean_email, _hash_password(password), datetime.now().strftime("%Y-%m-%d %H:%M"))
        )
        user = dict(cur.fetchone())
        _seed_user_palette(cur, user["id"])
        conn.commit()
        return True, user
    except psycopg2.IntegrityError:
        conn.rollback()
        return False, "Este e-mail já está cadastrado."
    finally:
        cur.close()
        conn.close()

def authenticate_user(email, password):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT id, name, email, password_hash FROM users WHERE email = %s", (email.strip().lower(),))
    row = cur.fetchone()
    cur.close()
    conn.close()
    if row and _verify_password(row["password_hash"], password):
        return {"id": row["id"], "name": row["name"], "email": row["email"]}
    return None

def get_palette(user_id, only_in_stock=False):
    conn = get_connection()
    cur = conn.cursor()
    query = "SELECT * FROM palette WHERE user_id = %s"
    if only_in_stock:
        query += " AND stock > 0"
    query += " ORDER BY code"
    cur.execute(query, (user_id,))
    rows = [dict(row) for row in cur.fetchall()]
    cur.close()
    conn.close()
    return rows

def add_palette_color(user_id, code, name, r, g, b, stock, min_stock):
    conn = get_connection()
    cur = conn.cursor()
    try:
        cur.execute(
            "INSERT INTO palette (user_id, code, name, r, g, b, stock, min_stock) VALUES (%s, %s, %s, %s, %s, %s, %s, %s)",
            (user_id, code.strip().upper(), name.strip(), int(r), int(g), int(b), int(stock), int(min_stock))
        )
        conn.commit()
        return True, "Cor cadastrada com sucesso!"
    except psycopg2.IntegrityError:
        conn.rollback()
        return False, f"O código '{code}' já existe na sua paleta."
    finally:
        cur.close()
        conn.close()

def update_stock(user_id, code, new_stock):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("UPDATE palette SET stock = %s WHERE user_id = %s AND code = %s", (max(0, int(new_stock)), user_id, code))
    conn.commit()
    cur.close()
    conn.close()

def deduct_stock_batch(user_id, counts_dict):
    conn = get_connection()
    cur = conn.cursor()
    for code, qty in counts_dict.items():
        if code and qty > 0:
            cur.execute("UPDATE palette SET stock = GREATEST(0, stock - %s) WHERE user_id = %s AND code = %s", (qty, user_id, code))
    conn.commit()
    cur.close()
    conn.close()

def save_project(user_id, name, width, height, grid, estimated_price):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        "INSERT INTO projects (user_id, name, width, height, grid_json, estimated_price, created_at) VALUES (%s, %s, %s, %s, %s, %s, %s)",
        (user_id, name, width, height, json.dumps(grid), estimated_price, datetime.now().strftime("%Y-%m-%d %H:%M"))
    )
    conn.commit()
    cur.close()
    conn.close()

def get_projects(user_id):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT * FROM projects WHERE user_id = %s ORDER BY id DESC", (user_id,))
    rows = [dict(row) for row in cur.fetchall()]
    cur.close()
    conn.close()
    for r in rows:
        r["grid"] = json.loads(r["grid_json"])
    return rows

def delete_project(user_id, project_id):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("DELETE FROM projects WHERE id = %s AND user_id = %s", (project_id, user_id))
    conn.commit()
    cur.close()
    conn.close()

def create_order(user_id, client_name, project_id, notes, price):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        "INSERT INTO orders (user_id, client_name, project_id, notes, price, status, created_at) VALUES (%s, %s, %s, %s, %s, 'Pendente', %s)",
        (user_id, client_name, project_id, notes, price, datetime.now().strftime("%Y-%m-%d %H:%M"))
    )
    conn.commit()
    cur.close()
    conn.close()

def get_orders(user_id):
    conn = get_connection()
    cur = conn.cursor()
    query = """
        SELECT o.*, p.name as project_name, p.grid_json
        FROM orders o
        LEFT JOIN projects p ON o.project_id = p.id
        WHERE o.user_id = %s
        ORDER BY o.id DESC
    """
    cur.execute(query, (user_id,))
    rows = [dict(row) for row in cur.fetchall()]
    cur.close()
    conn.close()
    return rows

def update_order_status(user_id, order_id, new_status, mark_deducted=False):
    conn = get_connection()
    cur = conn.cursor()
    if mark_deducted:
        cur.execute("UPDATE orders SET status = %s, stock_deducted = 1 WHERE id = %s AND user_id = %s", (new_status, order_id, user_id))
    else:
        cur.execute("UPDATE orders SET status = %s WHERE id = %s AND user_id = %s", (new_status, order_id, user_id))
    conn.commit()
    cur.close()
    conn.close()