from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QGridLayout, QLabel, QPushButton,
    QTableWidget, QTableWidgetItem, QHeaderView, QAbstractItemView, QFrame,
    QLineEdit, QComboBox, QMessageBox, QWidget as QW, QDateEdit
)
from PyQt6.QtCore import Qt, QDate

from database.connection import get_connection
from config import COLOR_PRIMARIO, COLOR_PRIMARIO_HOVER, format_money


class SalesHistoryView(QWidget):
    """Vista HISTORIAL DE VENTAS: listado de órdenes con filtros."""

    def __init__(self):
        super().__init__()
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(16)

        title = QLabel("HISTORIAL DE VENTAS")
        title.setStyleSheet("font-size: 18px; font-weight: 800; color: #0f172a;")
        layout.addWidget(title)

        # ---------- Filtros (grilla de 2 filas, anchos flexibles) ----------
        filtros_frame = QFrame()
        filtros_frame.setStyleSheet("""
            QFrame {
                background: #FFF7ED;
                border: 1px solid #FED7AA;
                border-radius: 8px;
            }
        """)
        filtros = QGridLayout(filtros_frame)
        filtros.setContentsMargins(12, 10, 12, 10)
        filtros.setHorizontalSpacing(8)
        filtros.setVerticalSpacing(8)

        def _lbl(texto):
            l = QLabel(texto)
            l.setStyleSheet("font-size: 12px; font-weight: 700; color: #7C2D12;")
            return l

        self.edit_buscar = QLineEdit()
        self.edit_buscar.setPlaceholderText("Buscar por cliente, comanda o DNI...")
        self.edit_buscar.setMinimumWidth(140)
        self.edit_buscar.textChanged.connect(self._cargar_ordenes)

        self.combo_medio = QComboBox()
        self.combo_medio.addItems(["Todos los medios", "Efectivo", "Tarjeta", "Transferencia"])
        self.combo_medio.setMinimumWidth(120)
        self.combo_medio.currentIndexChanged.connect(self._cargar_ordenes)

        self.combo_tipo = QComboBox()
        self.combo_tipo.addItems(["Todos", "Mostrador", "Delivery"])
        self.combo_tipo.setMinimumWidth(100)
        self.combo_tipo.currentIndexChanged.connect(self._cargar_ordenes)

        self.date_desde = QDateEdit()
        self.date_desde.setCalendarPopup(True)
        self.date_desde.setDate(QDate.currentDate().addDays(-30))
        self.date_desde.setDisplayFormat("dd/MM/yyyy")
        self.date_desde.setMinimumWidth(100)
        self.date_desde.dateChanged.connect(self._cargar_ordenes)

        self.date_hasta = QDateEdit()
        self.date_hasta.setCalendarPopup(True)
        self.date_hasta.setDate(QDate.currentDate())
        self.date_hasta.setDisplayFormat("dd/MM/yyyy")
        self.date_hasta.setMinimumWidth(100)
        self.date_hasta.dateChanged.connect(self._cargar_ordenes)

        btn_refresh = QPushButton("Refrescar")
        btn_refresh.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_refresh.setStyleSheet(f"""
            QPushButton {{
                background: {COLOR_PRIMARIO};
                color: #fff;
                font-weight: 700;
                padding: 5px 14px;
                border-radius: 6px;
                font-size: 12px;
                border: none;
            }}
            QPushButton:hover {{ background: {COLOR_PRIMARIO_HOVER}; }}
        """)
        btn_refresh.clicked.connect(self._cargar_ordenes)

        # Fila 0
        filtros.addWidget(_lbl("Buscar:"), 0, 0)
        filtros.addWidget(self.edit_buscar, 0, 1, 1, 3)
        filtros.addWidget(_lbl("Medio:"), 0, 4)
        filtros.addWidget(self.combo_medio, 0, 5)
        filtros.addWidget(_lbl("Tipo:"), 0, 6)
        filtros.addWidget(self.combo_tipo, 0, 7)
        # Fila 1
        filtros.addWidget(_lbl("Desde:"), 1, 0)
        filtros.addWidget(self.date_desde, 1, 1)
        filtros.addWidget(_lbl("Hasta:"), 1, 2)
        filtros.addWidget(self.date_hasta, 1, 3)
        filtros.addWidget(btn_refresh, 1, 7)

        filtros.setColumnStretch(1, 2)
        filtros.setColumnStretch(3, 2)
        filtros.setColumnStretch(5, 1)
        filtros.setColumnStretch(7, 1)

        layout.addWidget(filtros_frame)

        # ---------- Tabla de órdenes ----------
        self.table = QTableWidget()
        self.table.setColumnCount(9)
        self.table.setHorizontalHeaderLabels([
            "Comanda", "Fecha", "Cliente", "DNI", "Medio de pago",
            "Tipo", "Subtotal", "Delivery", "Total"
        ])
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.table.verticalHeader().setVisible(False)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.setAlternatingRowColors(True)
        self.table.doubleClicked.connect(self._ver_detalle)
        layout.addWidget(self.table)

        # ---------- Total del período ----------
        self.lbl_total_periodo = QLabel("Total del período: $0")
        self.lbl_total_periodo.setStyleSheet(
            "font-size: 14px; font-weight: 800; color: #0f172a; margin-top: 8px;"
        )
        layout.addWidget(self.lbl_total_periodo)

        self._cargar_ordenes()

    # ------------------------------------------------------------------
    def _cargar_ordenes(self):
        conn = get_connection()
        cur = conn.cursor()

        query = """
            SELECT o.id, o.numero, o.fecha, o.creado_en, o.customer_id,
                   o.customer_name, o.medio_pago, o.km_delivery, o.costo_delivery,
                   o.subtotal, o.total, o.observaciones
            FROM orders o
            WHERE o.estado = 'pagada'
        """
        params = []

        busqueda = self.edit_buscar.text().strip()
        if busqueda:
            query += " AND (o.customer_name LIKE ? OR o.numero LIKE ? OR o.customer_id LIKE ?)"
            params.extend([f"%{busqueda}%", f"%{busqueda}%", f"%{busqueda}%"])

        medio = self.combo_medio.currentText()
        if medio != "Todos los medios":
            query += " AND o.medio_pago = ?"
            params.append(medio)

        tipo = self.combo_tipo.currentText()
        if tipo == "Delivery":
            query += " AND o.km_delivery > 0"
        elif tipo == "Mostrador":
            query += " AND (o.km_delivery IS NULL OR o.km_delivery = 0)"

        desde = self.date_desde.date().toString("yyyy-MM-dd")
        hasta = self.date_hasta.date().toString("yyyy-MM-dd")
        query += " AND o.fecha BETWEEN ? AND ?"
        params.extend([desde, hasta])

        query += " ORDER BY o.creado_en DESC"

        ordenes = cur.execute(query, params).fetchall()

        # Obtener DNI de clientes
        self.table.setRowCount(len(ordenes))
        total_general = 0

        for i, o in enumerate(ordenes):
            dni = ""
            if o["customer_id"]:
                c = cur.execute(
                    "SELECT dni FROM customers WHERE id=?", (o["customer_id"],)
                ).fetchone()
                if c:
                    dni = c["dni"] or ""

            self.table.setItem(i, 0, QTableWidgetItem(str(o["numero"])))
            self.table.setItem(i, 1, QTableWidgetItem(o["fecha"] or ""))
            self.table.setItem(i, 2, QTableWidgetItem(o["customer_name"] or "Consumidor final"))
            self.table.setItem(i, 3, QTableWidgetItem(dni))
            self.table.setItem(i, 4, QTableWidgetItem(o["medio_pago"] or "Efectivo"))
            tipo_txt = "Delivery" if (o["km_delivery"] or 0) > 0 else "Mostrador"
            self.table.setItem(i, 5, QTableWidgetItem(tipo_txt))
            self.table.setItem(i, 6, QTableWidgetItem(format_money(o["subtotal"] or 0)))
            self.table.setItem(i, 7, QTableWidgetItem(format_money(o["costo_delivery"] or 0)))
            self.table.setItem(i, 8, QTableWidgetItem(format_money(o["total"] or 0)))
            self.table.setItem(i, 8, QTableWidgetItem(format_money(o["total"] or 0)))
            self.table.item(i, 8).setData(Qt.ItemDataRole.UserRole, o["id"])

            total_general += o["total"] or 0

        conn.close()

        self.lbl_total_periodo.setText(
            f"Total del período: {format_money(total_general)}"
        )

    # ------------------------------------------------------------------
    def _ver_detalle(self, index):
        row = index.row()
        order_id = self.table.item(row, 8).data(Qt.ItemDataRole.UserRole)
        if not order_id:
            return

        conn = get_connection()
        cur = conn.cursor()
        o = cur.execute("SELECT * FROM orders WHERE id=?", (order_id,)).fetchone()
        items = cur.execute(
            """
            SELECT oi.nombre_snapshot, oi.qty, oi.total_linea,
                   oi.opcion_proteina, oi.nota_cocina
            FROM order_items oi WHERE oi.order_id=?
            """,
            (order_id,),
        ).fetchall()
        conn.close()

        if not o:
            return

        detalle = (
            f"Comanda #{o['numero']}\n"
            f"Fecha: {o['fecha']} {o['creado_en'][11:] if o['creado_en'] else ''}\n"
            f"Cliente: {o['customer_name'] or 'Consumidor final'}\n"
            f"Medio de pago: {o['medio_pago']}\n"
            f"Delivery: {o['km_delivery'] or 0} km (${o['costo_delivery'] or 0})\n"
            f"Observaciones: {o['observaciones'] or '—'}\n\n"
            f"ÍTEMS:\n"
        )
        for it in items:
            detalle += (
                f"• {it['nombre_snapshot']} x{it['qty']} = ${it['total_linea']:,}\n"
                .replace(",", ".")
            )
            if it["opcion_proteina"]:
                detalle += f"      ({it['opcion_proteina']})\n"
            if it["nota_cocina"]:
                detalle += f"      Nota: {it['nota_cocina']}\n"

        detalle += f"\nTOTAL: ${o['total']:,}".replace(",", ".")

        msg = QMessageBox(self)
        msg.setWindowTitle(f"Detalle Comanda #{o['numero']}")
        msg.setText(detalle)
        msg.setStandardButtons(QMessageBox.StandardButton.Ok)
        msg.exec()
