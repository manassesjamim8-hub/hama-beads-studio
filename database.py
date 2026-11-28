import sqlite3
import json
from datetime import datetime

DB_NAME = "hama_beads.db"

def get_connection():
    conn = sqlite3.connect(DB_NAME, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn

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
            id INTEGER PRIMARY KEY AUTOINCREMENT,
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
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            client_name TEXT NOT NULL,
            project_id INTEGER,
            notes TEXT,
            price REAL NOT NULL,
            status TEXT DEFAULT 'Pendente',
            stock_deducted INTEGER DEFAULT 0,
            created_at TEXT NOT NULL,
            FOREIGN KEY (project_id) REFERENCES projects(id)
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
            "INSERT INTO palette (code, name, r, g, b, stock, min_stock) VALUES (?, ?, ?, ?, ?, ?, ?)",
            initial_colors
        )

    conn.commit()
    conn.close()

def get_palette(only_in_stock=False):
    conn = get_connection()
    query = "SELECT * FROM palette"
    if only_in_stock:
        query += " WHERE stock > 0"
    query += " ORDER BY code"
    rows = [dict(row) for row in conn.execute(query).fetchall()]
    conn.close()
    return rows

def add_palette_color(code, name, r, g, b, stock, min_stock):
    conn = get_connection()
    try:
        conn.execute(
            "INSERT INTO palette (code, name, r, g, b, stock, min_stock) VALUES (?, ?, ?, ?, ?, ?, ?)",
            (code.strip().upper(), name.strip(), int(r), int(g), int(b), int(stock), int(min_stock))
        )
        conn.commit()
        return True, "Cor cadastrada com sucesso!"
    except sqlite3.IntegrityError:
        return False, f"O código '{code}' já existe na paleta."
    finally:
        conn.close()

def update_stock(code, new_stock):
    conn = get_connection()
    conn.execute("UPDATE palette SET stock = ? WHERE code = ?", (max(0, int(new_stock)), code))
    conn.commit()
    conn.close()

def deduct_stock_batch(counts_dict):
    conn = get_connection()
    cur = conn.cursor()
    for code, qty in counts_dict.items():
        if code and qty > 0:
            cur.execute("UPDATE palette SET stock = MAX(0, stock - ?) WHERE code = ?", (qty, code))
    conn.commit()
    conn.close()

def save_project(name, width, height, grid, estimated_price):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        "INSERT INTO projects (name, width, height, grid_json, estimated_price, created_at) VALUES (?, ?, ?, ?, ?, ?)",
        (name, width, height, json.dumps(grid), estimated_price, datetime.now().strftime("%Y-%m-%d %H:%M"))
    )
    conn.commit()
    conn.close()

def get_projects():
    conn = get_connection()
    rows = [dict(row) for row in conn.execute("SELECT * FROM projects ORDER BY id DESC").fetchall()]
    conn.close()
    for r in rows:
        r["grid"] = json.loads(r["grid_json"])
    return rows

def delete_project(project_id):
    conn = get_connection()
    conn.execute("DELETE FROM projects WHERE id = ?", (project_id,))
    conn.commit()
    conn.close()

def create_order(client_name, project_id, notes, price):
    conn = get_connection()
    conn.execute(
        "INSERT INTO orders (client_name, project_id, notes, price, status, created_at) VALUES (?, ?, ?, ?, 'Pendente', ?)",
        (client_name, project_id, notes, price, datetime.now().strftime("%Y-%m-%d %H:%M"))
    )
    conn.commit()
    conn.close()

def get_orders():
    conn = get_connection()
    query = """
        SELECT o.*, p.name as project_name, p.grid_json
        FROM orders o
        LEFT JOIN projects p ON o.project_id = p.id
        ORDER BY o.id DESC
    """
    rows = [dict(row) for row in conn.execute(query).fetchall()]
    conn.close()
    return rows

def update_order_status(order_id, new_status, mark_deducted=False):
    conn = get_connection()
    if mark_deducted:
        conn.execute("UPDATE orders SET status = ?, stock_deducted = 1 WHERE id = ?", (new_status, order_id))
    else:
        conn.execute("UPDATE orders SET status = ? WHERE id = ?", (new_status, order_id))
    conn.commit()
    conn.close()