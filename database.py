import streamlit as st
import psycopg2
from psycopg2.extras import RealDictCursor
import json
from datetime import datetime

def get_connection():
    return psycopg2.connect(st.secrets["DATABASE_URL"], cursor_factory=RealDictCursor)

def init_db():
    conn = get_connection()
    cur = conn.cursor()

    cur.execute("""
        CREATE TABLE IF NOT EXISTS palette (
            code TEXT PRIMARY KEY,
            name TEXT NOT NULL,
            r INTEGER NOT NULL,
            g INTEGER NOT NULL,
            b INTEGER NOT NULL,
            stock INTEGER DEFAULT 0,
            min_stock INTEGER DEFAULT 100
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS projects (
            id SERIAL PRIMARY KEY,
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
            client_name TEXT NOT NULL,
            project_id INTEGER REFERENCES projects(id) ON DELETE SET NULL,
            notes TEXT,
            price REAL NOT NULL,
            status TEXT DEFAULT 'Pendente',
            stock_deducted INTEGER DEFAULT 0,
            created_at TEXT NOT NULL
        )
    """)

    cur.execute("SELECT COUNT(*) as total FROM palette")
    if cur.fetchone()["total"] == 0:
        initial_colors = [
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
        cur.executemany(
            "INSERT INTO palette (code, name, r, g, b, stock, min_stock) VALUES (%s, %s, %s, %s, %s, %s, %s)",
            initial_colors
        )

    conn.commit()
    cur.close()
    conn.close()

def get_palette(only_in_stock=False):
    conn = get_connection()
    cur = conn.cursor()
    query = "SELECT * FROM palette"
    if only_in_stock:
        query += " WHERE stock > 0"
    query += " ORDER BY code"
    cur.execute(query)
    rows = [dict(row) for row in cur.fetchall()]
    cur.close()
    conn.close()
    return rows

def add_palette_color(code, name, r, g, b, stock, min_stock):
    conn = get_connection()
    cur = conn.cursor()
    try:
        cur.execute(
            "INSERT INTO palette (code, name, r, g, b, stock, min_stock) VALUES (%s, %s, %s, %s, %s, %s, %s)",
            (code.strip().upper(), name.strip(), int(r), int(g), int(b), int(stock), int(min_stock))
        )
        conn.commit()
        return True, "Cor cadastrada com sucesso!"
    except psycopg2.IntegrityError:
        conn.rollback()
        return False, f"O código '{code}' já existe na paleta."
    finally:
        cur.close()
        conn.close()

def update_stock(code, new_stock):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("UPDATE palette SET stock = %s WHERE code = %s", (max(0, int(new_stock)), code))
    conn.commit()
    cur.close()
    conn.close()

def deduct_stock_batch(counts_dict):
    conn = get_connection()
    cur = conn.cursor()
    for code, qty in counts_dict.items():
        if code and qty > 0:
            cur.execute("UPDATE palette SET stock = GREATEST(0, stock - %s) WHERE code = %s", (qty, code))
    conn.commit()
    cur.close()
    conn.close()

def save_project(name, width, height, grid, estimated_price):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        "INSERT INTO projects (name, width, height, grid_json, estimated_price, created_at) VALUES (%s, %s, %s, %s, %s, %s)",
        (name, width, height, json.dumps(grid), estimated_price, datetime.now().strftime("%Y-%m-%d %H:%M"))
    )
    conn.commit()
    cur.close()
    conn.close()

def get_projects():
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT * FROM projects ORDER BY id DESC")
    rows = [dict(row) for row in cur.fetchall()]
    cur.close()
    conn.close()
    for r in rows:
        r["grid"] = json.loads(r["grid_json"])
    return rows

def delete_project(project_id):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("DELETE FROM projects WHERE id = %s", (project_id,))
    conn.commit()
    cur.close()
    conn.close()

def create_order(client_name, project_id, notes, price):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        "INSERT INTO orders (client_name, project_id, notes, price, status, created_at) VALUES (%s, %s, %s, %s, 'Pendente', %s)",
        (client_name, project_id, notes, price, datetime.now().strftime("%Y-%m-%d %H:%M"))
    )
    conn.commit()
    cur.close()
    conn.close()

def get_orders():
    conn = get_connection()
    cur = conn.cursor()
    query = """
        SELECT o.*, p.name as project_name, p.grid_json
        FROM orders o
        LEFT JOIN projects p ON o.project_id = p.id
        ORDER BY o.id DESC
    """
    cur.execute(query)
    rows = [dict(row) for row in cur.fetchall()]
    cur.close()
    conn.close()
    return rows

def update_order_status(order_id, new_status, mark_deducted=False):
    conn = get_connection()
    cur = conn.cursor()
    if mark_deducted:
        cur.execute("UPDATE orders SET status = %s, stock_deducted = 1 WHERE id = %s", (new_status, order_id))
    else:
        cur.execute("UPDATE orders SET status = %s WHERE id = %s", (new_status, order_id))
    conn.commit()
    cur.close()
    conn.close()