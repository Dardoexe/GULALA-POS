from datetime import date

from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QTableWidget,
    QTableWidgetItem, QHeaderView, QAbstractItemView, QFrame, QLineEdit,
    QComboBox, QMessageBox
)
from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QKeySequence

from database.connection import get_connection
from ui.customer_select_dialog import CustomerSelectDialog
from config import COLOR_PRIMARIO, COLOR_PRIMARIO_HOVER, format_money


class OrderPanel(QWidget):
    """
    Panel lateral derecho: vista previa del ticket del cliente.
    Muestra los ítems cargados, delivery, medio de pago y total,
    con el botón de cobro (atajo F12).
    """

    cobrar_solicitado = pyqtSignal(dict)

    def __init__(self, parent=None):
        super().__init__(parent)
        # Ancho flexible: se adapta al espacio disponible sin empujar el contenido
        self.setMinimumWidth(270)
        self.setMaximumWidth(380)
        self.setObjectName("OrderPanel")
        self.setStyleSheet(
            "QWidget#OrderPanel { background: #FFFBF7; border-left: 1px solid #FED7AA; }"
        )

        self.items = []
        self.customer_id = None
        self.customer_name = "Consumidor final"
        self.km = 0.0
        self.costo_delivery = 0
        self.medio_pago = "Efectivo"
        self._bloqueo_cobro = False

        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 10, 12, 10)
        layout.setSpacing(8)

        # ---------- Título del ticket ----------
        fila_titulo = QHBoxLayout()
        lbl_ticket = QLabel("TICKET")
        lbl_ticket.setStyleSheet(
            f"font-size: 20px; font-weight: 900; color: {COLOR_PRIMARIO}; letter-spacing: 1px;"
        )
        self.lbl_ticket_num = QLabel("#---")
        self.lbl_ticket_num.setStyleSheet("font-size: 15px; font-weight: 700; color: #9A3412;")
        fila_titulo.addWidget(lbl_ticket)
        fila_titulo.addWidget(self.lbl_ticket_num)
        fila_titulo.addStretch()
        layout.addLayout(fila_titulo)

        # ---------- Cliente (botón naranja con hover) ----------
        self.btn_cliente = QPushButton("👤  Consumidor final")
        self.btn_cliente.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_cliente.setToolTip("Asociar un cliente registrado (por DNI)")
        self.btn_cliente.setStyleSheet(f"""
            QPushButton {{
                background: {COLOR_PRIMARIO};
                color: #ffffff;
                border: none;
                border-radius: 8px;
                padding: 9px 12px;
                font-size: 13px;
                font-weight: 700;
                text-align: left;
            }}
            QPushButton:hover {{ background: {COLOR_PRIMARIO_HOVER}; }}
        """)
        self.btn_cliente.clicked.connect(self._seleccionar_cliente)
        layout.addWidget(self.btn_cliente)

        # ---------- Lista de ítems (ocupa la mayor parte) ----------
        self.table = QTableWidget()
        self.table.setColumnCount(3)
        self.table.setHorizontalHeaderLabels(["Ítem", "Cant.", "Importe"])
        self.table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        self.table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeMode.ResizeToContents)
        self.table.verticalHeader().setVisible(False)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.table.setAlternatingRowColors(False)
        self.table.setStyleSheet("""
            QTableWidget {
                background: #ffffff;
                border: 1px dashed #FDBA74;
                border-radius: 8px;
                font-size: 12px;
                color: #431407;
            }
            QTableWidget::item { padding: 3px 4px; }
            QHeaderView::section {
                background: #FFF1E8;
                color: #9A3412;
                font-weight: 700;
                font-size: 11px;
                border: none;
                border-bottom: 1px solid #FED7AA;
                padding: 4px;
            }
        """)
        layout.addWidget(self.table, stretch=1)

        btn_quitar = QPushButton("🗑  Quitar ítem seleccionado")
        btn_quitar.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_quitar.setStyleSheet("""
            QPushButton {
                background: transparent;
                border: 1px solid #FCA5A5;
                color: #DC2626;
                border-radius: 6px;
                padding: 4px 8px;
                font-size: 11px;
                font-weight: 600;
            }
            QPushButton:hover { background: #FEF2F2; }
        """)
        btn_quitar.clicked.connect(self._quitar_item)
        layout.addWidget(btn_quitar)

        # ---------- Delivery compacto ----------
        del_frame = QFrame()
        del_frame.setStyleSheet(
            "QFrame { background: #FFF7ED; border: 1px solid #FED7AA; border-radius: 8px; }"
        )
        del_lay = QHBoxLayout(del_frame)
        del_lay.setContentsMargins(8, 6, 8, 6)
        del_lay.setSpacing(6)

        lbl_del = QLabel("🚚")
        self.edit_km = QLineEdit()
        self.edit_km.setPlaceholderText("km")
        self.edit_km.setFixedWidth(48)
        self.edit_km.setStyleSheet("""
            QLineEdit {
                border: 1px solid #FDBA74;
                border-radius: 5px;
                padding: 3px 6px;
                font-size: 12px;
                background: #ffffff;
            }
            QLineEdit:focus { border-color: #EA580C; }
        """)
        self.edit_km.textChanged.connect(self._calcular_delivery)

        self.lbl_costo_delivery = QLabel("$0")
        self.lbl_costo_delivery.setStyleSheet(
            "font-size: 12px; font-weight: 800; color: #9A3412;"
        )

        del_lay.addWidget(lbl_del)
        del_lay.addWidget(self.edit_km)
        del_lay.addWidget(QLabel("→"))
        del_lay.addWidget(self.lbl_costo_delivery)
        del_lay.addStretch()
        layout.addWidget(del_frame)

        self.lbl_advertencia_km = QLabel("")
        self.lbl_advertencia_km.setStyleSheet(
            "color: #DC2626; font-size: 10px; font-weight: 700;"
        )
        self.lbl_advertencia_km.setWordWrap(True)
        layout.addWidget(self.lbl_advertencia_km)

        # ---------- Medio de pago ----------
        pago_row = QHBoxLayout()
        lbl_pago = QLabel("Pago:")
        lbl_pago.setStyleSheet("font-size: 12px; font-weight: 700; color: #7C2D12;")
        self.combo_pago = QComboBox()
        self.combo_pago.addItems(["Efectivo", "Tarjeta", "Transferencia"])
        self.combo_pago.setStyleSheet("""
            QComboBox {
                border: 1px solid #FDBA74;
                border-radius: 6px;
                padding: 4px 8px;
                font-size: 12px;
                background: #ffffff;
            }
            QComboBox:focus { border-color: #EA580C; }
        """)
        self.combo_pago.currentTextChanged.connect(self._set_medio_pago)
        pago_row.addWidget(lbl_pago)
        pago_row.addWidget(self.combo_pago, stretch=1)
        layout.addLayout(pago_row)

        # ---------- Totales ----------
        frame_totales = QFrame()
        frame_totales.setStyleSheet("""
            QFrame {
                background: #ffffff;
                border: 1px solid #FED7AA;
                border-radius: 8px;
            }
        """)
        tot_layout = QVBoxLayout(frame_totales)
        tot_layout.setContentsMargins(10, 8, 10, 8)
        tot_layout.setSpacing(4)

        self.lbl_subtotal = self._fila_total("Subtotal", "$0")
        self.lbl_delivery_row = self._fila_total("Delivery", "$0")
        self.lbl_total = self._fila_total("TOTAL", "$0", grande=True)

        tot_layout.addLayout(self.lbl_subtotal)
        tot_layout.addLayout(self.lbl_delivery_row)
        tot_layout.addLayout(self.lbl_total)
        layout.addWidget(frame_totales)

        # ---------- Botón cobrar (F12) ----------
        self.btn_cobrar = QPushButton("COBRAR / PAGAR  (F12)")
        self.btn_cobrar.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_cobrar.setFixedHeight(46)
        self.btn_cobrar.setShortcut(QKeySequence("F12"))
        self.btn_cobrar.setToolTip("Cobrar el pedido (F12)")
        self.btn_cobrar.setStyleSheet(f"""
            QPushButton {{
                background: {COLOR_PRIMARIO};
                color: #ffffff;
                font-weight: 900;
                font-size: 14px;
                border-radius: 9px;
                letter-spacing: 1px;
            }}
            QPushButton:hover {{ background: {COLOR_PRIMARIO_HOVER}; }}
            QPushButton:disabled {{ background: #d6d3d1; }}
        """)
        self.btn_cobrar.clicked.connect(self._cobrar)
        layout.addWidget(self.btn_cobrar)

        self._actualizar_numero_ticket()
        self._actualizar_tabla()

    # ------------------------------------------------------------------
    def _fila_total(self, etiqueta, valor, grande=False):
        h = QHBoxLayout()
        l1 = QLabel(etiqueta)
        l1.setStyleSheet(
            f"font-size: {'14px' if grande else '12px'}; font-weight: {'900' if grande else '600'}; color: #7C2D12;"
        )
        l2 = QLabel(valor)
        l2.setStyleSheet(
            f"font-size: {'19px' if grande else '13px'}; font-weight: 900; color: {COLOR_PRIMARIO if grande else '#0f172a'};"
        )
        h.addWidget(l1)
        h.addStretch()
        h.addWidget(l2)
        return h

    def _actualizar_numero_ticket(self):
        conn = get_connection()
        hoy = date.today().isoformat()
        r = conn.execute(
            "SELECT IFNULL(MAX(numero), 0) + 1 FROM orders WHERE fecha=?", (hoy,)
        ).fetchone()
        conn.close()
        self.lbl_ticket_num.setText(f"#{r[0]:04d}")

    # ------------------------------------------------------------------
    def agregar_item(self, item_dict):
        """Agrega un ítem al pedido actual y lo refleja en el ticket."""
        self.items.append(item_dict)
        self._actualizar_tabla()

    def _actualizar_tabla(self):
        self.table.setRowCount(len(self.items))
        subtotal = 0
        for i, it in enumerate(self.items):
            nombre = it["nombre"]
            if it["opcion_proteina"]:
                nombre += f" ({it['opcion_proteina']})"
            if it["excluded_ingredient_names"]:
                nombre += " | Sin: " + ", ".join(it["excluded_ingredient_names"])
            if it["side_nombre"]:
                nombre += f" + {it['side_nombre']}"
            if it["drink_nombre"]:
                nombre += f" + {it['drink_nombre']}"
            for ex in it.get("extras", []):
                nombre += f" + {ex['nombre']}"

            self.table.setItem(i, 0, QTableWidgetItem(nombre))
            self.table.setItem(i, 1, QTableWidgetItem(str(it["qty"])))
            self.table.setItem(i, 2, QTableWidgetItem(format_money(it["line_total"])))
            subtotal += it["line_total"]

        self._actualizar_totales(subtotal)

    def _actualizar_totales(self, subtotal):
        total = subtotal + self.costo_delivery
        self.lbl_subtotal.itemAt(2).widget().setText(format_money(subtotal))
        self.lbl_delivery_row.itemAt(2).widget().setText(format_money(self.costo_delivery))
        self.lbl_total.itemAt(2).widget().setText(format_money(total))

    # ------------------------------------------------------------------
    def _quitar_item(self):
        row = self.table.currentRow()
        if row < 0:
            return
        del self.items[row]
        self._actualizar_tabla()

    def _seleccionar_cliente(self):
        dlg = CustomerSelectDialog(self)
        if dlg.exec():
            conn = get_connection()
            c = conn.execute(
                "SELECT id, nombre, puntos_acumulados FROM customers WHERE id=?",
                (dlg.selected_id,),
            ).fetchone()
            conn.close()
            if c:
                self.customer_id = c["id"]
                self.customer_name = c["nombre"]
                self.btn_cliente.setText(
                    f"👤  {c['nombre']} ({c['puntos_acumulados'] or 0} pts)"
                )

    def _calcular_delivery(self):
        texto = self.edit_km.text().strip()
        self.lbl_advertencia_km.setText("")
        if not texto:
            self.km = 0.0
            self.costo_delivery = 0
            self.lbl_costo_delivery.setText("$0")
            self._actualizar_totales(self._subtotal_actual())
            return
        try:
            km = float(texto.replace(",", "."))
        except ValueError:
            self.lbl_advertencia_km.setText("Kilómetros inválidos.")
            self.costo_delivery = 0
            self.lbl_costo_delivery.setText("$0")
            self._actualizar_totales(self._subtotal_actual())
            return

        if km > 10.0:
            self.lbl_advertencia_km.setText("Máximo 10 km. No se efectúan deliveries.")
            self.km = km
            self.costo_delivery = 0
            self.lbl_costo_delivery.setText("fuera de rango")
            self._actualizar_totales(self._subtotal_actual())
            return
        if km < 0:
            self.lbl_advertencia_km.setText("Kilómetros inválidos.")
            self.costo_delivery = 0
            self.lbl_costo_delivery.setText("$0")
            self._actualizar_totales(self._subtotal_actual())
            return

        self.km = km
        conn = get_connection()
        zona = conn.execute(
            "SELECT precio FROM delivery_zones WHERE km_desde <= ? AND km_hasta >= ? ORDER BY km_desde LIMIT 1",
            (km, km),
        ).fetchone()
        conn.close()

        if zona:
            self.costo_delivery = zona["precio"]
            self.lbl_costo_delivery.setText(format_money(zona["precio"]))
        else:
            self.costo_delivery = 0
            self.lbl_costo_delivery.setText("$0")

        self._actualizar_totales(self._subtotal_actual())

    def _subtotal_actual(self):
        return sum(it["line_total"] for it in self.items)

    def _set_medio_pago(self, texto):
        self.medio_pago = texto

    # ------------------------------------------------------------------
    def _cobrar(self):
        if self._bloqueo_cobro:
            return
        if not self.items:
            QMessageBox.warning(self, "Error", "Agregá al menos un ítem antes de cobrar.")
            return
        if self.km > 10.0:
            QMessageBox.warning(self, "Error", "El delivery supera los 10 km permitidos. Corregí los kilómetros antes de cobrar.")
            return

        self._bloqueo_cobro = True
        self.btn_cobrar.setEnabled(False)

        pedido = {
            "customer_id": self.customer_id,
            "customer_name": self.customer_name,
            "subtotal": self._subtotal_actual(),
            "descuento": 0,
            "km_delivery": self.km,
            "costo_delivery": self.costo_delivery,
            "observaciones": "",
            "medio_pago": self.medio_pago,
            "total": self._subtotal_actual() + self.costo_delivery,
            "items": list(self.items),
        }
        self.cobrar_solicitado.emit(pedido)

    def desbloquear_cobro(self):
        self._bloqueo_cobro = False
        self.btn_cobrar.setEnabled(True)

    def vaciar_pedido(self):
        self.items = []
        self.customer_id = None
        self.customer_name = "Consumidor final"
        self.btn_cliente.setText("👤  Consumidor final")
        self.km = 0.0
        self.costo_delivery = 0
        self.edit_km.clear()
        self.medio_pago = "Efectivo"
        self.combo_pago.setCurrentIndex(0)
        self.lbl_costo_delivery.setText("$0")
        self.lbl_advertencia_km.setText("")
        self._actualizar_numero_ticket()
        self._actualizar_tabla()
