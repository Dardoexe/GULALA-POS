from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QFrame, QScrollArea, QMessageBox
)
from PyQt6.QtCore import Qt

from database.connection import get_connection
from ui.product_customizer_dialog import ProductCustomizerDialog
from ui.manual_item_dialog import ManualItemDialog
from ui.order_panel import OrderPanel
from ui.ticket_printer import TicketPrinter
from ui.flow_layout import FlowLayout
from config import (
    COLOR_PRIMARIO, COLOR_PRIMARIO_HOVER, COLOR_PRIMARIO_SOFT,
    BURRITO_COLORS, BURRITO_COLORS_HOVER, format_money
)
from datetime import date


class SalesView(QWidget):
    """Vista VENTAS: grilla fluida de burritos y panel derecho de ticket/cobro."""

    def __init__(self):
        super().__init__()
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        # ---------- Header de la sección ----------
        header = QFrame()
        header.setFixedHeight(52)
        header.setStyleSheet("QFrame { background: #ffffff; border-bottom: 1px solid #FED7AA; }")
        h_layout = QHBoxLayout(header)
        h_layout.setContentsMargins(20, 0, 20, 0)
        lbl_title = QLabel("VENTAS")
        lbl_title.setStyleSheet("font-size: 18px; font-weight: 800; color: #0f172a;")
        btn_manual = QPushButton("+ Agregar manual")
        btn_manual.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_manual.setStyleSheet(f"""
            QPushButton {{
                background: #FFF1E8;
                border: 1px solid #FDBA74;
                border-radius: 8px;
                padding: 6px 14px;
                font-size: 12px;
                font-weight: 700;
                color: {COLOR_PRIMARIO};
            }}
            QPushButton:hover {{ background: #FFE4D6; border-color: {COLOR_PRIMARIO}; }}
        """)
        btn_manual.clicked.connect(self._agregar_manual)
        h_layout.addWidget(lbl_title)
        h_layout.addStretch()
        h_layout.addWidget(btn_manual)
        layout.addWidget(header)

        # ---------- Contenido: grilla + panel derecho ----------
        content = QHBoxLayout()
        content.setContentsMargins(14, 14, 0, 14)
        content.setSpacing(14)

        # Zona de grilla (fluida, se adapta al espacio disponible)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setWidget(self._crear_widget_grilla())
        content.addWidget(scroll, stretch=1)

        # Panel derecho (ticket/cobro)
        self.order_panel = OrderPanel()
        self.order_panel.cobrar_solicitado.connect(self._procesar_cobro)
        content.addWidget(self.order_panel)

        layout.addLayout(content, stretch=1)

    # ------------------------------------------------------------------
    def _crear_widget_grilla(self):
        self.grid_widget = QWidget()
        self.flow = FlowLayout(self.grid_widget, h_spacing=12, v_spacing=12)
        self._poblar_grilla()
        return self.grid_widget

    def recargar_grilla(self):
        """Vuelve a dibujar las tarjetas desde la BD (productos nuevos o editados)."""
        self._poblar_grilla()

    def _poblar_grilla(self):
        # Limpiar tarjetas anteriores
        while self.flow.count():
            item = self.flow.takeAt(0)
            w = item.widget() if item else None
            if w is not None:
                w.deleteLater()

        conn = get_connection()
        cur = conn.cursor()
        rows = cur.execute("""
            SELECT p.id, p.nombre, p.precio_con_papas, p.precio_con_nachos
            FROM products p
            JOIN categories c ON p.category_id = c.id
            WHERE c.nombre = 'BURRITOS' AND p.activo = 1
            ORDER BY p.nombre
        """).fetchall()
        conn.close()

        for row in rows:
            card = QFrame()
            color = BURRITO_COLORS.get(row["nombre"], COLOR_PRIMARIO)
            hover = BURRITO_COLORS_HOVER.get(row["nombre"], COLOR_PRIMARIO_HOVER)
            card.setFixedSize(150, 105)
            card.setCursor(Qt.CursorShape.PointingHandCursor)
            card.setStyleSheet(f"""
                QFrame {{
                    background: {color};
                    border-radius: 12px;
                    border: 2px solid transparent;
                }}
                QFrame:hover {{
                    background: {hover};
                    border: 2px solid #FFEDD5;
                }}
            """)

            cl = QVBoxLayout(card)
            cl.setContentsMargins(10, 8, 10, 8)
            cl.setSpacing(2)

            name = QLabel(row["nombre"])
            name.setStyleSheet(
                "font-weight: 800; font-size: 13px; color: #ffffff; background: transparent;"
            )
            name.setWordWrap(True)

            price = QLabel(
                f"{format_money(row['precio_con_papas'])} / {format_money(row['precio_con_nachos'])}"
            )
            price.setStyleSheet(
                "font-size: 10px; color: rgba(255,255,255,0.95); background: transparent;"
            )

            # Que las etiquetas no interfieran con el hover/clic de la tarjeta
            for lbl in (name, price):
                lbl.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)

            cl.addWidget(name)
            cl.addWidget(price)
            cl.addStretch()

            card.mousePressEvent = lambda e, pid=row["id"]: self._abrir_personalizador(pid)
            self.flow.addWidget(card)

        self.grid_widget.updateGeometry()

    # ------------------------------------------------------------------
    def _abrir_personalizador(self, product_id):
        dlg = ProductCustomizerDialog(self, product_id=product_id, is_combo=False)
        if dlg.exec():
            self.order_panel.agregar_item(dlg.result_data)

    def _agregar_manual(self):
        dlg = ManualItemDialog(self)
        if dlg.exec():
            self.order_panel.agregar_item(dlg.result_data)

    # ------------------------------------------------------------------
    def _procesar_cobro(self, pedido):
        """Guarda el pedido en BD, registra puntos, imprime doble ticket y vacía el pedido."""
        try:
            self._guardar_pedido(pedido)
        except Exception as e:
            QMessageBox.critical(self, "Error al guardar", f"No se pudo guardar la orden: {e}")
            self.order_panel.desbloquear_cobro()
            return

        # Doble impresión
        printer = TicketPrinter(self)
        try:
            printer.imprimir_doble(pedido, pedido["numero"])
        except Exception as e:
            QMessageBox.warning(self, "Impresión", f"Hubo un problema al imprimir: {e}")

        QMessageBox.information(
            self, "Cobro realizado",
            f"Comanda #{pedido['numero']} cobrada por {format_money(pedido['total'])}."
        )

        self.order_panel.vaciar_pedido()
        self.order_panel.desbloquear_cobro()

    # ------------------------------------------------------------------
    def _guardar_pedido(self, pedido):
        conn = get_connection()
        cur = conn.cursor()

        hoy = date.today().isoformat()
        cur.execute("SELECT IFNULL(MAX(numero), 0) FROM orders WHERE fecha=?", (hoy,))
        max_num = cur.fetchone()[0]
        numero = max_num + 1

        cur.execute(
            """
            INSERT INTO orders
                (numero, fecha, creado_en, customer_id, customer_name,
                 subtotal, descuento, km_delivery, costo_delivery, observaciones,
                 medio_pago, total, estado)
            VALUES (?,?,datetime('now'),?,?,?,?,?,?,?,?,?,'pagada')
            """,
            (
                numero, hoy,
                pedido["customer_id"],
                pedido["customer_name"],
                pedido["subtotal"],
                pedido["descuento"],
                pedido["km_delivery"],
                pedido["costo_delivery"],
                pedido["observaciones"],
                pedido["medio_pago"],
                pedido["total"],
            ),
        )
        order_id = cur.lastrowid
        pedido["numero"] = numero

        for it in pedido["items"]:
            cur.execute(
                """
                INSERT INTO order_items
                    (order_id, product_id, nombre_snapshot, precio_snapshot, puntos_snapshot,
                     opcion_proteina, qty, es_manual, nota_cocina, total_linea)
                VALUES (?,?,?,?,?,?,?,?,?,?)
                """,
                (
                    order_id,
                    it["product_id"],
                    it["nombre"],
                    it["precio_unitario"],
                    0,
                    it["opcion_proteina"],
                    it["qty"],
                    it["es_manual"],
                    it["nota_cocina"],
                    it["line_total"],
                ),
            )
            item_id = cur.lastrowid

            for iid in it["excluded_ingredient_ids"]:
                cur.execute(
                    "INSERT INTO order_item_exclusions (order_item_id, ingredient_id) VALUES (?,?)",
                    (item_id, iid),
                )
            for iid in it["added_ingredient_ids"]:
                cur.execute(
                    "INSERT INTO order_item_additions (order_item_id, ingredient_id) VALUES (?,?)",
                    (item_id, iid),
                )
            if it["side_id"] > 0:
                cur.execute(
                    "INSERT INTO order_item_side (order_item_id, side_id) VALUES (?,?)",
                    (item_id, it["side_id"]),
                )
            if it["drink_id"] > 0:
                cur.execute(
                    "INSERT INTO order_item_drink (order_item_id, drink_id) VALUES (?,?)",
                    (item_id, it["drink_id"]),
                )
            for ex in it.get("extras", []):
                cur.execute(
                    "INSERT OR IGNORE INTO order_item_extras (order_item_id, extra_id) VALUES (?,?)",
                    (item_id, ex["id"]),
                )

        cur.execute(
            """
            INSERT INTO transactions
                (tipo, fuente, order_id, fecha, creado_en, categoria, descripcion, monto)
            VALUES ('ingreso','comanda',?,datetime('now'),datetime('now'),'Ventas Menú',?,?)
            """,
            (
                order_id,
                f"Comanda #{numero} — {pedido['customer_name']} [{pedido['medio_pago']}]",
                pedido["total"],
            ),
        )

        if pedido["customer_id"]:
            puntos_venta = sum(it["qty"] * 10 for it in pedido["items"])
            cur.execute(
                "UPDATE customers SET puntos_acumulados = puntos_acumulados + ? WHERE id=?",
                (puntos_venta, pedido["customer_id"]),
            )

        conn.commit()
        conn.close()
