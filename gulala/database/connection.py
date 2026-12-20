import sqlite3
import os
import sys

# Asegurar que config sea importable tanto desde paquete como directo
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config import DB_PATH  # noqa: E402


def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db():
    conn = get_connection()
    cur = conn.cursor()
    cur.executescript("""
    CREATE TABLE IF NOT EXISTS settings (
        key TEXT PRIMARY KEY,
        value TEXT
    );
    CREATE TABLE IF NOT EXISTS delivery_zones (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        km_desde REAL NOT NULL,
        km_hasta REAL NOT NULL,
        precio INTEGER NOT NULL
    );
    CREATE TABLE IF NOT EXISTS categories (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        nombre TEXT NOT NULL UNIQUE
    );
    CREATE TABLE IF NOT EXISTS ingredients (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        nombre TEXT NOT NULL UNIQUE
    );
    CREATE TABLE IF NOT EXISTS products (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        nombre TEXT NOT NULL,
        category_id INTEGER NOT NULL,
        precio_con_papas INTEGER NOT NULL,
        precio_con_nachos INTEGER NOT NULL,
        tiene_opcion_proteina INTEGER DEFAULT 1,
        descripcion TEXT,
        activo INTEGER DEFAULT 1,
        FOREIGN KEY (category_id) REFERENCES categories(id)
    );
    CREATE TABLE IF NOT EXISTS product_ingredients (
        product_id INTEGER NOT NULL,
        ingredient_id INTEGER NOT NULL,
        PRIMARY KEY (product_id, ingredient_id),
        FOREIGN KEY (product_id) REFERENCES products(id) ON DELETE CASCADE,
        FOREIGN KEY (ingredient_id) REFERENCES ingredients(id) ON DELETE CASCADE
    );
    CREATE TABLE IF NOT EXISTS combo_sides (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        nombre TEXT NOT NULL,
        precio INTEGER NOT NULL
    );
    CREATE TABLE IF NOT EXISTS combo_drinks (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        nombre TEXT NOT NULL,
        precio INTEGER NOT NULL,
        categoria TEXT DEFAULT 'GASEOSAS'
    );
    CREATE TABLE IF NOT EXISTS extras (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        nombre TEXT NOT NULL UNIQUE,
        precio INTEGER NOT NULL
    );
    CREATE TABLE IF NOT EXISTS order_item_extras (
        order_item_id INTEGER NOT NULL,
        extra_id INTEGER NOT NULL,
        PRIMARY KEY (order_item_id, extra_id),
        FOREIGN KEY (order_item_id) REFERENCES order_items(id) ON DELETE CASCADE,
        FOREIGN KEY (extra_id) REFERENCES extras(id)
    );
    CREATE TABLE IF NOT EXISTS customers (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        nombre TEXT NOT NULL,
        dni TEXT NOT NULL UNIQUE,
        whatsapp TEXT,
        puntos_acumulados INTEGER DEFAULT 0,
        creado_en TEXT NOT NULL
    );
    CREATE TABLE IF NOT EXISTS orders (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        numero INTEGER NOT NULL,
        fecha TEXT NOT NULL,
        creado_en TEXT NOT NULL,
        customer_id INTEGER,
        customer_name TEXT,
        subtotal INTEGER DEFAULT 0,
        descuento INTEGER DEFAULT 0,
        km_delivery REAL DEFAULT 0,
        costo_delivery INTEGER DEFAULT 0,
        observaciones TEXT,
        medio_pago TEXT,
        total INTEGER DEFAULT 0,
        estado TEXT DEFAULT 'pagada',
        impreso_ticket INTEGER DEFAULT 0,
        impreso_comanda INTEGER DEFAULT 0,
        FOREIGN KEY (customer_id) REFERENCES customers(id)
    );
    CREATE TABLE IF NOT EXISTS order_items (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        order_id INTEGER NOT NULL,
        product_id INTEGER,
        nombre_snapshot TEXT NOT NULL,
        precio_snapshot INTEGER NOT NULL,
        puntos_snapshot INTEGER DEFAULT 0,
        opcion_proteina TEXT,
        qty INTEGER DEFAULT 1,
        es_manual INTEGER DEFAULT 0,
        nota_cocina TEXT,
        total_linea INTEGER NOT NULL,
        FOREIGN KEY (order_id) REFERENCES orders(id) ON DELETE CASCADE,
        FOREIGN KEY (product_id) REFERENCES products(id)
    );
    CREATE TABLE IF NOT EXISTS order_item_exclusions (
        order_item_id INTEGER NOT NULL,
        ingredient_id INTEGER NOT NULL,
        PRIMARY KEY (order_item_id, ingredient_id),
        FOREIGN KEY (order_item_id) REFERENCES order_items(id) ON DELETE CASCADE,
        FOREIGN KEY (ingredient_id) REFERENCES ingredients(id)
    );
    CREATE TABLE IF NOT EXISTS order_item_additions (
        order_item_id INTEGER NOT NULL,
        ingredient_id INTEGER NOT NULL,
        PRIMARY KEY (order_item_id, ingredient_id),
        FOREIGN KEY (order_item_id) REFERENCES order_items(id) ON DELETE CASCADE,
        FOREIGN KEY (ingredient_id) REFERENCES ingredients(id)
    );
    CREATE TABLE IF NOT EXISTS order_item_side (
        order_item_id INTEGER NOT NULL,
        side_id INTEGER NOT NULL,
        PRIMARY KEY (order_item_id, side_id),
        FOREIGN KEY (order_item_id) REFERENCES order_items(id) ON DELETE CASCADE,
        FOREIGN KEY (side_id) REFERENCES combo_sides(id)
    );
    CREATE TABLE IF NOT EXISTS order_item_drink (
        order_item_id INTEGER NOT NULL,
        drink_id INTEGER NOT NULL,
        PRIMARY KEY (order_item_id, drink_id),
        FOREIGN KEY (order_item_id) REFERENCES order_items(id) ON DELETE CASCADE,
        FOREIGN KEY (drink_id) REFERENCES combo_drinks(id)
    );
    CREATE TABLE IF NOT EXISTS transactions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        tipo TEXT NOT NULL,
        fuente TEXT,
        order_id INTEGER,
        fecha TEXT NOT NULL,
        creado_en TEXT NOT NULL,
        categoria TEXT,
        descripcion TEXT,
        monto INTEGER NOT NULL,
        FOREIGN KEY (order_id) REFERENCES orders(id)
    );
    """)
    conn.commit()

    # Migración: agregar columna puntos si la tabla ya existía sin ella
    try:
        cols = [row[1] for row in cur.execute("PRAGMA table_info(products)").fetchall()]
        if "puntos" not in cols:
            cur.execute("ALTER TABLE products ADD COLUMN puntos INTEGER DEFAULT 0")
            conn.commit()
    except Exception:
        pass

    # Migración: categoría de bebidas (GASEOSAS / OTROS)
    try:
        cols = [row[1] for row in cur.execute("PRAGMA table_info(combo_drinks)").fetchall()]
        if "categoria" not in cols:
            cur.execute("ALTER TABLE combo_drinks ADD COLUMN categoria TEXT DEFAULT 'GASEOSAS'")
            conn.commit()
    except Exception:
        pass

    conn.close()