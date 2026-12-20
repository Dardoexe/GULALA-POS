from .connection import get_connection
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config import DELIVERY_ZONES  # noqa: E402

INGREDIENTES = [
    "Vegetales salteado", "Arroz", "Cheddar", "Muzzarella", "Pico de gallo",
    "Choclo", "Barbacoa", "Lechuga", "Tomate", "Guacamole", "Mayonesa",
    "Albahaca", "Carne desmechada", "Huevo", "Frijoles",
]

PRODUCTOS = [
    {
        "nombre": "CHIMUELO",
        "categoria": "BURRITOS",
        "precio_papas": 15500,
        "precio_nachos": 14000,
        "opcion_proteina": 1,
        "ingredientes": [
            "Vegetales salteado", "Arroz", "Cheddar", "Muzzarella", "Pico de gallo",
            "Choclo", "Barbacoa", "Lechuga", "Tomate", "Guacamole", "Mayonesa",
        ],
    },
    {
        "nombre": "MEXICANO",
        "categoria": "BURRITOS",
        "precio_papas": 14500,
        "precio_nachos": 13000,
        "opcion_proteina": 1,
        "ingredientes": [
            "Vegetales salteado", "Arroz", "Muzzarella", "Pico de gallo",
            "Guacamole", "Mayonesa",
        ],
    },
    {
        "nombre": "ORTEGA",
        "categoria": "BURRITOS",
        "precio_papas": 15000,
        "precio_nachos": 13500,
        "opcion_proteina": 1,
        "ingredientes": [
            "Vegetales salteado", "Arroz", "Muzzarella", "Choclo", "Lechuga",
            "Tomate", "Huevo", "Mayonesa",
        ],
    },
    {
        "nombre": "CHAYERO",
        "categoria": "BURRITOS",
        "precio_papas": 14000,
        "precio_nachos": 12500,
        "opcion_proteina": 1,
        "ingredientes": [
            "Vegetales salteado", "Arroz", "Muzzarella", "Albahaca", "Mayonesa",
        ],
    },
    {
        "nombre": "MERO MERO",
        "categoria": "BURRITOS",
        "precio_papas": 16000,
        "precio_nachos": 14500,
        "opcion_proteina": 0,
        "ingredientes": [
            "Carne desmechada", "Vegetales salteado", "Arroz", "Muzzarella",
            "Frijoles", "Guacamole", "Mayonesa", "Pico de gallo",
        ],
    },
]

ACOMPANAMIENTOS = [
    ("Papas", 5500),
    ("Nachos", 4000),
    ("Nachos con cheddar", 5000),
]

BEBIDAS = [
    ("Pepsi", 2500, "GASEOSAS"),
    ("Coca Cero", 2500, "GASEOSAS"),
    ("Sprite", 2500, "GASEOSAS"),
    ("Seven UP", 2500, "GASEOSAS"),
    ("Agua mineral", 2000, "OTROS"),
]

EXTRAS = [
    ("Pileta de cheddar", 3000),
    ("Cazuela de guacamole", 3000),
]


def seed_database():
    conn = get_connection()
    cur = conn.cursor()

    # Ingredientes
    cur.execute("SELECT COUNT(*) FROM ingredients")
    if cur.fetchone()[0] == 0:
        for ing in INGREDIENTES:
            cur.execute("INSERT INTO ingredients (nombre) VALUES (?)", (ing,))

    # Categorías
    cur.execute("SELECT COUNT(*) FROM categories")
    if cur.fetchone()[0] == 0:
        cur.execute("INSERT INTO categories (nombre) VALUES ('BURRITOS')")
        cur.execute("INSERT INTO categories (nombre) VALUES ('COMBOS')")

    # Productos + receta
    cur.execute("SELECT COUNT(*) FROM products")
    if cur.fetchone()[0] == 0:
        cat_burritos = cur.execute("SELECT id FROM categories WHERE nombre='BURRITOS'").fetchone()[0]
        for p in PRODUCTOS:
            cur.execute(
                "INSERT INTO products (nombre, category_id, precio_con_papas, precio_con_nachos, tiene_opcion_proteina, descripcion, activo, puntos) "
                "VALUES (?,?,?,?,?,?,1,10)",
                (p["nombre"], cat_burritos, p["precio_papas"], p["precio_nachos"],
                 p["opcion_proteina"], f"Burrito {p['nombre']}"),
            )
            pid = cur.lastrowid
            for ing_name in p["ingredientes"]:
                row = cur.execute("SELECT id FROM ingredients WHERE nombre=?", (ing_name,)).fetchone()
                if row:
                    cur.execute(
                        "INSERT INTO product_ingredients (product_id, ingredient_id) VALUES (?,?)",
                        (pid, row[0]),
                    )
    else:
        # Si ya existen, asegurar que tengan puntos por defecto (campaña inicial)
        cur.execute("UPDATE products SET puntos = 10 WHERE puntos IS NULL OR puntos = 0")

    # Acompañamientos (papas / nachos)
    cur.execute("SELECT COUNT(*) FROM combo_sides")
    if cur.fetchone()[0] == 0:
        for nom, prec in ACOMPANAMIENTOS:
            cur.execute("INSERT INTO combo_sides (nombre, precio) VALUES (?,?)", (nom, prec))

    # Bebidas
    cur.execute("SELECT COUNT(*) FROM combo_drinks")
    if cur.fetchone()[0] == 0:
        for nom, prec, cat in BEBIDAS:
            cur.execute(
                "INSERT INTO combo_drinks (nombre, precio, categoria) VALUES (?,?,?)",
                (nom, prec, cat),
            )
    else:
        # Asegurar la categoría en bebidas ya existentes
        cur.execute("UPDATE combo_drinks SET categoria='OTROS' WHERE nombre LIKE 'Agua%' AND (categoria IS NULL OR categoria != 'OTROS')")
        cur.execute("UPDATE combo_drinks SET categoria='GASEOSAS' WHERE categoria IS NULL")

    # Extras (con cargo)
    cur.execute("SELECT COUNT(*) FROM extras")
    if cur.fetchone()[0] == 0:
        for nom, prec in EXTRAS:
            cur.execute("INSERT INTO extras (nombre, precio) VALUES (?,?)", (nom, prec))

    # Tarifas de delivery
    cur.execute("SELECT COUNT(*) FROM delivery_zones")
    if cur.fetchone()[0] == 0:
        for desde, hasta, precio in DELIVERY_ZONES:
            cur.execute(
                "INSERT INTO delivery_zones (km_desde, km_hasta, precio) VALUES (?,?,?)",
                (desde, hasta, precio),
            )

    # Ajustes generales
    cur.execute("SELECT COUNT(*) FROM settings")
    if cur.fetchone()[0] == 0:
        cur.execute("INSERT INTO settings (key, value) VALUES ('nombre_local','GULALA')")
        cur.execute("INSERT INTO settings (key, value) VALUES ('texto_ticket_header','GULALA - Burritos y Combos')")
        cur.execute("INSERT INTO settings (key, value) VALUES ('texto_ticket_pie','¡Gracias por tu compra!')")
        cur.execute("INSERT INTO settings (key, value) VALUES ('impresora_ticket','')")
        cur.execute("INSERT INTO settings (key, value) VALUES ('impresora_comanda','')")

    conn.commit()
    conn.close()