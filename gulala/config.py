import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "gulala.db")
RESOURCES_DIR = os.path.join(BASE_DIR, "resources")
LOGO_PATH = os.path.join(RESOURCES_DIR, "logo_gulala.png")

# ============================================================
# PALETA DE COLORES MARCA — NARANJA GULALA
# ============================================================
COLOR_PRIMARIO = "#EA580C"      # naranja marca
COLOR_PRIMARIO_HOVER = "#C2410C"
COLOR_PRIMARIO_SOFT = "rgba(234, 88, 12, 0.12)"
COLOR_PRIMARIO_CLARO = "#F97316"
COLOR_NARANJA_MEDIO = "#FB923C"
COLOR_NARANJA_SUAVE = "#FDBA74"
COLOR_NARANJA_MUY_SUAVE = "#FED7AA"

# Colores semánticos (todos derivados del naranja)
COLOR_EXITO = COLOR_PRIMARIO
COLOR_EXITO_SOFT = COLOR_PRIMARIO_SOFT
COLOR_PELIGRO = "#DC2626"
COLOR_PELIGRO_SOFT = "rgba(220, 38, 38, 0.12)"
COLOR_ADVERTENCIA = "#F59E0B"

# Tarifas de delivery por km (tramos hasta 10 km)
DELIVERY_ZONES = [
    (0.0, 1.5, 1500),
    (1.6, 2.5, 2000),
    (2.6, 3.5, 2500),
    (3.6, 4.5, 3000),
    (4.6, 5.5, 3500),
    (5.6, 6.5, 4500),
    (6.6, 7.5, 5000),
    (7.6, 8.5, 5500),
    (8.6, 9.5, 6000),
    (9.6, 10.0, 6500),
]

MAX_DELIVERY_KM = 10.0

# Colores para tarjetas de burritos (distintos tonos de naranja)
BURRITO_COLORS = {
    "CHAYERO": "#F97316",
    "CHIMUELO": "#FB923C",
    "MEXICANO": "#FDBA74",
    "ORTEGA": "#F59E0B",
    "MERO MERO": "#EA580C",
}

# Tonos para el hover de cada tarjeta (un paso más oscuro)
BURRITO_COLORS_HOVER = {
    "CHAYERO": "#EA580C",
    "CHIMUELO": "#F97316",
    "MEXICANO": "#FB923C",
    "ORTEGA": "#D97706",
    "MERO MERO": "#C2410C",
}

def format_money(amount):
    """Formatea dinero al estilo de las imágenes: $15.500 (puntos como miles)."""
    try:
        n = int(round(float(amount)))
    except (TypeError, ValueError):
        n = 0
    return f"${n:,}".replace(",", ".")