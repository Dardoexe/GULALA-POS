from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit,
    QScrollArea, QWidget, QGridLayout, QCheckBox,
    QMessageBox, QFrame, QRadioButton, QButtonGroup, QPushButton,
)
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QGuiApplication

from database.connection import get_connection
from config import COLOR_PRIMARIO, COLOR_PRIMARIO_HOVER, format_money


# ---------------------------------------------------------------------------
# Estilos del diálogo (opciones tipo "chip" con borde naranja, como la referencia)
# ---------------------------------------------------------------------------
_OPCION_QSS = """
QCheckBox, QRadioButton {
    font-size: 12px;
    font-weight: 700;
    spacing: 6px;
    padding: 5px 10px;
    border: 1px solid #FDBA74;
    border-radius: 6px;
    background: #FFFFFF;
    color: #7C2D12;
}
QCheckBox:hover, QRadioButton:hover { border-color: #F97316; }
QCheckBox:checked, QRadioButton:checked {
    background: #FFF1E8;
    border-color: #F97316;
    color: #C2410C;
}
QCheckBox::indicator {
    width: 15px; height: 15px;
    border: 2px solid #FB923C;
    border-radius: 4px;
    background: #FFFFFF;
}
QCheckBox::indicator:checked { background: #EA580C; border-color: #EA580C; }
QRadioButton::indicator {
    width: 14px; height: 14px;
    border-radius: 7px;
    border: 2px solid #FB923C;
    background: #FFFFFF;
}
QRadioButton::indicator:checked { background: #EA580C; border: 4px solid #FFEDD5; }
"""


class ProductCustomizerDialog(QDialog):
    """
    Modal de personalización de un producto (burrito o combo), con la estética
    de referencia GULALA: header naranja, secciones con chips durazno y
    opciones seleccionables grandes.
    """

    def __init__(self, parent=None, product_id=None, is_combo=False):
        super().__init__(parent)
        self.product_id = product_id
        self.is_combo = is_combo
        self.setWindowTitle("Opciones y Complementos")
        self.setModal(True)

        # Tamaño adaptado a la pantalla disponible (nunca más grande que ella)
        screen = QGuiApplication.primaryScreen()
        if screen is not None:
            avail = screen.availableGeometry()
            w = min(640, max(420, avail.width() - 60))
            h = min(720, max(400, avail.height() - 70))
            self.resize(w, h)
            self.move(
                avail.x() + (avail.width() - w) // 2,
                avail.y() + (avail.height() - h) // 2,
            )
        else:
            self.resize(640, 700)
        self.setStyleSheet(_OPCION_QSS)

        # Estado de datos
        self.product = None
        self.ingredientes_receta = []   # SOLO los ingredientes de la receta
        self.ing_nombres = {}
        self.sides = {}
        self.drinks = {}
        self.extras = {}
        self._cargar_datos()

        if not self.product:
            QMessageBox.warning(self, "Error", "No se pudo cargar el producto.")
            self.reject()
            return

        root = QVBoxLayout(self)
        root.setContentsMargins(16, 16, 16, 16)
        root.setSpacing(10)

        # ---------- Header naranja ----------
        header = QFrame()
        header.setStyleSheet("QFrame { background: #F97316; border-radius: 8px; }")
        hl = QHBoxLayout(header)
        hl.setContentsMargins(16, 10, 8, 10)
        col = QVBoxLayout()
        col.setSpacing(0)
        lbl_nombre = QLabel(self.product["nombre"])
        lbl_nombre.setStyleSheet("color: #ffffff; font-size: 20px; font-weight: 800; background: transparent;")
        lbl_sub = QLabel("Opciones y Complementos")
        lbl_sub.setStyleSheet("color: #FFF7ED; font-size: 12px; font-weight: 600; background: transparent;")
        col.addWidget(lbl_nombre)
        col.addWidget(lbl_sub)
        hl.addLayout(col)
        hl.addStretch()
        btn_close = QPushButton("✕")
        btn_close.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_close.setFixedSize(32, 32)
        btn_close.setStyleSheet("""
            QPushButton {
                color: #ffffff;
                background: transparent;
                border: none;
                font-size: 18px;
                font-weight: 800;
            }
            QPushButton:hover { background: rgba(255,255,255,0.2); border-radius: 6px; }
        """)
        btn_close.clicked.connect(self.reject)
        hl.addWidget(btn_close)
        root.addWidget(header)

        # ---------- Precio ----------
        self.lbl_precio = QLabel()
        self.lbl_precio.setStyleSheet(
            f"font-size: 16px; font-weight: 800; color: {COLOR_PRIMARIO}; padding-left: 2px;"
        )
        root.addWidget(self.lbl_precio)

        # ---------- Cuerpo scrollable ----------
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        inner = QWidget()
        inner_lay = QVBoxLayout(inner)
        inner_lay.setContentsMargins(2, 2, 8, 2)
        inner_lay.setSpacing(14)

        # ----- INGREDIENTES (proteína + receta del burrito) -----
        sec_ing = self._seccion(inner_lay, "INGREDIENTES")

        self.proteina_group = None
        if self.product["tiene_opcion_proteina"] and not self.is_combo:
            self.proteina_group = QButtonGroup(self)
            grid_prot = QGridLayout()
            grid_prot.setHorizontalSpacing(10)
            grid_prot.setVerticalSpacing(8)
            for i, txt in enumerate(["CARNE", "POLLO", "MIXTO", "VEGETARIANO"]):
                rb = QRadioButton(txt)
                self.proteina_group.addButton(rb)
                grid_prot.addWidget(rb, 0, i)
            self.proteina_group.buttons()[0].setChecked(True)
            sec_ing.addLayout(grid_prot)

        self.ing_checks = {}
        if self.ingredientes_receta:
            grid = QGridLayout()
            grid.setHorizontalSpacing(10)
            grid.setVerticalSpacing(8)
            for i, ing in enumerate(self.ingredientes_receta):
                cb = QCheckBox(ing["nombre"].upper())
                cb.setChecked(True)  # premarcado: viene en la receta
                self.ing_checks[ing["id"]] = cb
                grid.addWidget(cb, i // 3, i % 3)
            sec_ing.addLayout(grid)
        else:
            sin_ing = QLabel("Este producto no tiene ingredientes configurados.")
            sin_ing.setStyleSheet("color: #9a3412; font-size: 12px; font-style: italic;")
            sec_ing.addWidget(sin_ing)

        # ----- ACOMPAÑAMIENTO -----
        sec_side = self._seccion(inner_lay, "ACOMPAÑAMIENTO")
        self.side_group = QButtonGroup(self)
        grid_side = QGridLayout()
        grid_side.setHorizontalSpacing(10)
        grid_side.setVerticalSpacing(8)
        for i, (sid, s) in enumerate(self.sides.items()):
            rb = QRadioButton(s["nombre"].upper())
            self.side_group.addButton(rb, sid)
            grid_side.addWidget(rb, i // 3, i % 3)
            if s["nombre"].lower() == "papas":
                rb.setChecked(True)
        sec_side.addLayout(grid_side)

        # ----- EXTRAS -----
        sec_extra = self._seccion(inner_lay, "EXTRAS")
        self.extra_checks = {}
        grid_extra = QGridLayout()
        grid_extra.setHorizontalSpacing(10)
        grid_extra.setVerticalSpacing(8)
        for i, (eid, e) in enumerate(self.extras.items()):
            cb = QCheckBox(e["nombre"].upper())
            self.extra_checks[eid] = cb
            grid_extra.addWidget(cb, i // 2, i % 2)
        sec_extra.addLayout(grid_extra)

        # ----- BEBIDAS (con subcategorías) -----
        sec_beb = self._seccion(inner_lay, "BEBIDAS")
        self.drink_group = QButtonGroup(self)
        rb_sin = QRadioButton("SIN BEBIDA")
        rb_sin.setChecked(True)
        self.drink_group.addButton(rb_sin, -1)

        por_categoria = {}
        for did, d in self.drinks.items():
            por_categoria.setdefault(d.get("categoria") or "GASEOSAS", []).append((did, d))

        primera = True
        for cat in ["GASEOSAS", "OTROS"] + [c for c in por_categoria if c not in ("GASEOSAS", "OTROS")]:
            if cat not in por_categoria:
                continue
            sub = QLabel(cat)
            sub.setStyleSheet("color: #64748b; font-weight: 700; font-size: 10px; letter-spacing: 1px;")
            sec_beb.addWidget(sub)
            grid_beb = QGridLayout()
            grid_beb.setHorizontalSpacing(10)
            grid_beb.setVerticalSpacing(8)
            col = 0
            if primera:
                grid_beb.addWidget(rb_sin, 0, col)
                col += 1
                primera = False
            for did, d in por_categoria[cat]:
                rb = QRadioButton(d["nombre"].upper())
                self.drink_group.addButton(rb, did)
                grid_beb.addWidget(rb, 0, col)
                col += 1
            sec_beb.addLayout(grid_beb)
        if primera:
            sec_beb.addWidget(rb_sin)

        inner_lay.addStretch()
        scroll.setWidget(inner)
        root.addWidget(scroll, stretch=1)

        # ---------- Línea compacta: cantidad (+/-) + nota ----------
        linea = QHBoxLayout()
        self._qty = 1

        lbl_qty = QLabel("Cantidad:")
        lbl_qty.setStyleSheet("font-size: 13px; font-weight: 700; color: #7C2D12;")

        _qty_btn_qss = """
            QPushButton {
                background: #FFF1E8;
                color: #EA580C;
                border: 2px solid #FDBA74;
                border-radius: 8px;
                font-size: 18px;
                font-weight: 800;
                min-width: 38px;
                min-height: 32px;
                padding: 0px;
            }
            QPushButton:hover { background: #FFE4D6; border-color: #F97316; }
            QPushButton:pressed { background: #FDBA74; }
        """

        btn_menos = QPushButton("−")
        btn_menos.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_menos.setStyleSheet(_qty_btn_qss)

        self.lbl_qty_valor = QLabel("1")
        self.lbl_qty_valor.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.lbl_qty_valor.setStyleSheet(
            "font-size: 17px; font-weight: 800; color: #7C2D12; min-width: 32px;"
        )

        btn_mas = QPushButton("+")
        btn_mas.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_mas.setStyleSheet(_qty_btn_qss)

        def _cambiar_qty(delta):
            self._qty = max(1, min(99, self._qty + delta))
            self.lbl_qty_valor.setText(str(self._qty))

        btn_menos.clicked.connect(lambda: _cambiar_qty(-1))
        btn_mas.clicked.connect(lambda: _cambiar_qty(1))
        self.edit_nota = QLineEdit()
        self.edit_nota.setPlaceholderText("Nota de cocina para este ítem...")
        self.edit_nota.setStyleSheet("""
            QLineEdit {
                border: 1px solid #FDBA74;
                border-radius: 6px;
                padding: 5px 8px;
                font-size: 13px;
                background: #ffffff;
            }
            QLineEdit:focus { border-color: #EA580C; }
        """)
        linea.addWidget(lbl_qty)
        linea.addWidget(btn_menos)
        linea.addWidget(self.lbl_qty_valor)
        linea.addWidget(btn_mas)
        linea.addSpacing(10)
        linea.addWidget(self.edit_nota, stretch=1)
        root.addLayout(linea)

        # ---------- Botones CANCELAR / CONFIRMAR ----------
        pie = QHBoxLayout()
        pie.setSpacing(10)
        btn_cancel = QPushButton("CANCELAR")
        btn_cancel.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_cancel.setFixedHeight(42)
        btn_cancel.setStyleSheet("""
            QPushButton {
                background: #ffffff;
                color: #EA580C;
                border: 2px solid #FDBA74;
                font-weight: 800;
                border-radius: 8px;
                font-size: 13px;
            }
            QPushButton:hover { background: #FFF7ED; border-color: #F97316; }
        """)
        btn_cancel.clicked.connect(self.reject)

        btn_ok = QPushButton("CONFIRMAR")
        btn_ok.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_ok.setFixedHeight(42)
        btn_ok.setStyleSheet(f"""
            QPushButton {{
                background: #F97316;
                color: #ffffff;
                font-weight: 800;
                border-radius: 8px;
                font-size: 13px;
                border: none;
            }}
            QPushButton:hover {{ background: {COLOR_PRIMARIO_HOVER}; }}
        """)
        btn_ok.clicked.connect(self._accept)

        pie.addWidget(btn_cancel, stretch=1)
        pie.addWidget(btn_ok, stretch=1)
        root.addLayout(pie)

        # Actualización del precio
        self.side_group.idClicked.connect(lambda _: self._actualizar_precio())
        self.drink_group.idClicked.connect(lambda _: self._actualizar_precio())
        for cb in self.extra_checks.values():
            cb.toggled.connect(lambda _: self._actualizar_precio())

        self._actualizar_precio()

    # ------------------------------------------------------------------
    # Datos
    # ------------------------------------------------------------------
    def _cargar_datos(self):
        conn = get_connection()
        cur = conn.cursor()
        self.product = cur.execute(
            """
            SELECT p.id, p.nombre, p.precio_con_papas, p.precio_con_nachos,
                   p.tiene_opcion_proteina, p.descripcion, p.activo
            FROM products p WHERE p.id=?
            """,
            (self.product_id,),
        ).fetchone()
        if not self.product:
            conn.close()
            return

        # SOLO los ingredientes de la receta de este producto
        self.ingredientes_receta = cur.execute(
            """
            SELECT i.id, i.nombre
            FROM ingredients i
            JOIN product_ingredients pi ON pi.ingredient_id = i.id
            WHERE pi.product_id = ?
            ORDER BY i.nombre
            """,
            (self.product_id,),
        ).fetchall()
        self.ing_nombres = {r["id"]: r["nombre"] for r in self.ingredientes_receta}

        for s in cur.execute("SELECT id, nombre, precio FROM combo_sides ORDER BY precio DESC").fetchall():
            self.sides[s["id"]] = {"nombre": s["nombre"], "precio": s["precio"]}

        cols_beb = [r[1] for r in cur.execute("PRAGMA table_info(combo_drinks)").fetchall()]
        if "categoria" in cols_beb:
            filas_beb = cur.execute("SELECT id, nombre, precio, categoria FROM combo_drinks ORDER BY nombre").fetchall()
            self.drinks = {d["id"]: {"nombre": d["nombre"], "precio": d["precio"], "categoria": d["categoria"]} for d in filas_beb}
        else:
            filas_beb = cur.execute("SELECT id, nombre, precio FROM combo_drinks ORDER BY nombre").fetchall()
            self.drinks = {d["id"]: {"nombre": d["nombre"], "precio": d["precio"], "categoria": "GASEOSAS"} for d in filas_beb}

        for e in cur.execute("SELECT id, nombre, precio FROM extras ORDER BY nombre").fetchall():
            self.extras[e["id"]] = {"nombre": e["nombre"], "precio": e["precio"]}

        conn.close()

    # ------------------------------------------------------------------
    # UI helpers
    # ------------------------------------------------------------------
    def _chip(self, texto):
        lbl = QLabel(texto)
        lbl.setStyleSheet("""
            QLabel {
                background: #FFE4D6;
                color: #C2410C;
                font-weight: 800;
                font-size: 11px;
                letter-spacing: 1px;
                padding: 3px 9px;
                border-radius: 4px;
            }
        """)
        return lbl

    def _seccion(self, parent_lay, titulo):
        cont = QWidget()
        lay = QVBoxLayout(cont)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(6)
        lay.addWidget(self._chip(titulo), 0, Qt.AlignmentFlag.AlignLeft)
        parent_lay.addWidget(cont)
        return lay

    # ------------------------------------------------------------------
    # Precio
    # ------------------------------------------------------------------
    def _calcular_precio_unitario(self):
        base = self.product["precio_con_papas"]
        side_id = self.side_group.checkedId() if self.side_group else -1
        if side_id > 0 and side_id in self.sides:
            side = self.sides[side_id]
            if "papa" in side["nombre"].lower():
                base = self.product["precio_con_papas"]
            else:
                base = self.product["precio_con_nachos"]
                nachos_std = next(
                    (s["precio"] for s in self.sides.values()
                     if s["nombre"].strip().lower() == "nachos"),
                    None,
                )
                if nachos_std is not None and side["precio"] > nachos_std:
                    base += side["precio"] - nachos_std

        drink_id = self.drink_group.checkedId() if self.drink_group else -1
        if drink_id > 0 and drink_id in self.drinks:
            base += self.drinks[drink_id]["precio"]

        for eid, cb in self.extra_checks.items():
            if cb.isChecked() and eid in self.extras:
                base += self.extras[eid]["precio"]
        return base

    def _actualizar_precio(self):
        self.lbl_precio.setText(f"Precio unitario: {format_money(self._calcular_precio_unitario())}")

    # ------------------------------------------------------------------
    # Confirmar
    # ------------------------------------------------------------------
    def _accept(self):
        qty = self._qty
        nota = self.edit_nota.text().strip()

        opcion_proteina = None
        if self.proteina_group:
            rb = self.proteina_group.checkedButton()
            opcion_proteina = rb.text().capitalize() if rb else "Carne"

        excluded_ids = [iid for iid, cb in self.ing_checks.items() if not cb.isChecked()]
        excluded_nombres = [self.ing_nombres[iid] for iid in excluded_ids]

        side_id = self.side_group.checkedId() if self.side_group else -1
        side_nombre = self.sides[side_id]["nombre"] if side_id in self.sides else None

        drink_id = self.drink_group.checkedId() if self.drink_group else -1
        drink_nombre = None
        drink_precio = 0
        if drink_id in self.drinks:
            drink_nombre = self.drinks[drink_id]["nombre"]
            drink_precio = self.drinks[drink_id]["precio"]

        extras_sel = [
            {"id": eid, "nombre": self.extras[eid]["nombre"], "precio": self.extras[eid]["precio"]}
            for eid, cb in self.extra_checks.items() if cb.isChecked() and eid in self.extras
        ]

        precio_unit = self._calcular_precio_unitario()

        self.result_data = {
            "product_id": self.product_id,
            "nombre": self.product["nombre"],
            "precio_unitario": precio_unit,
            "qty": qty,
            "es_manual": 0,
            "opcion_proteina": opcion_proteina,
            "excluded_ingredient_ids": excluded_ids,
            "excluded_ingredient_names": excluded_nombres,
            "added_ingredient_ids": [],
            "added_ingredient_names": [],
            "extras": extras_sel,
            "side_id": side_id,
            "side_nombre": side_nombre,
            "drink_id": drink_id,
            "drink_nombre": drink_nombre,
            "drink_precio": drink_precio,
            "nota_cocina": nota,
            "line_total": precio_unit * qty,
            "tipo": "combo" if self.is_combo else "burrito",
        }
        self.accept()
