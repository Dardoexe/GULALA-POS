from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QTableWidget,
    QTableWidgetItem, QMessageBox, QHeaderView, QAbstractItemView, QWidget as QW,
    QFrame, QGridLayout, QComboBox, QLineEdit
)
from PyQt6.QtCore import Qt

from database.connection import get_connection
from ui.customer_dialog import CustomerDialog


class CustomersView(QWidget):
    """Vista CLIENTES: listado, alta/edición/borrado, filtros y estadísticas de puntos."""

    def __init__(self):
        super().__init__()
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(16)

        # ---------------------------------------------------------------
        # Zona superior: estadísticas y filtros (equivalente a categorías en Ventas)
        # ---------------------------------------------------------------
        stats_frame = QFrame()
        stats_frame.setStyleSheet("""
            QFrame {
                background: #f8fafc;
                border: 1px solid #e2e8f0;
                border-radius: 10px;
            }
        """)
        stats_layout = QGridLayout(stats_frame)
        stats_layout.setContentsMargins(16, 14, 16, 14)
        stats_layout.setSpacing(16)

        self.lbl_total_clientes = QLabel("0")
        self.lbl_clientes_con_puntos = QLabel("0")
        self.lbl_top_puntos = QLabel("—")
        self.lbl_top_frecuente = QLabel("—")

        stats_layout.addWidget(self._stat_card("Total clientes", self.lbl_total_clientes), 0, 0)
        stats_layout.addWidget(self._stat_card("Con puntos acumulados", self.lbl_clientes_con_puntos), 0, 1)
        stats_layout.addWidget(self._stat_card("Más puntos", self.lbl_top_puntos), 0, 2)
        stats_layout.addWidget(self._stat_card("Más frecuente", self.lbl_top_frecuente), 0, 3)

        layout.addWidget(stats_frame)

        # Filtros rápidos
        filtros = QHBoxLayout()
        self.edit_buscar = QLineEdit()
        self.edit_buscar.setPlaceholderText("Buscar por nombre o DNI...")
        self.edit_buscar.setFixedWidth(260)
        self.edit_buscar.textChanged.connect(self._cargar_clientes)

        self.combo_filtro = QComboBox()
        self.combo_filtro.addItems([
            "Todos",
            "Con puntos > 0",
            "Sin puntos",
        ])
        self.combo_filtro.currentIndexChanged.connect(self._cargar_clientes)

        btn_add = QPushButton("+ Agregar cliente")
        btn_add.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_add.setStyleSheet("""
            QPushButton {
                background: #EA580C;
                color: #fff;
                font-weight: 600;
                padding: 8px 16px;
                border-radius: 6px;
                font-size: 13px;
            }
            QPushButton:hover { background: #C2410C; }
        """)
        btn_add.clicked.connect(self._agregar_cliente)

        filtros.addWidget(self.edit_buscar)
        filtros.addWidget(self.combo_filtro)
        filtros.addStretch()
        filtros.addWidget(btn_add)
        layout.addLayout(filtros)

        # ---------------------------------------------------------------
        # Tabla de clientes
        # ---------------------------------------------------------------
        self.table = QTableWidget()
        self.table.setColumnCount(7)
        self.table.setHorizontalHeaderLabels([
            "Nombre", "DNI", "WhatsApp", "Puntos", "Compras", "Gastado", "Acciones"
        ])
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.table.verticalHeader().setVisible(False)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.setAlternatingRowColors(True)
        layout.addWidget(self.table)

        self._cargar_clientes()

    # ------------------------------------------------------------------
    def _stat_card(self, titulo, valor_label):
        card = QFrame()
        card.setStyleSheet("""
            QFrame {
                background: #ffffff;
                border: 1px solid #e2e8f0;
                border-radius: 8px;
                padding: 10px;
            }
        """)
        cl = QVBoxLayout(card)
        cl.setContentsMargins(8, 6, 8, 6)
        lbl_t = QLabel(titulo)
        lbl_t.setStyleSheet("font-size: 11px; color: #64748b; font-weight: 600; text-transform: uppercase;")
        lbl_t.setAlignment(Qt.AlignmentFlag.AlignCenter)
        valor_label.setStyleSheet("font-size: 18px; font-weight: 800; color: #0f172a;")
        valor_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        cl.addWidget(lbl_t)
        cl.addWidget(valor_label)
        return card

    # ------------------------------------------------------------------
    def _cargar_clientes(self):
        conn = get_connection()
        cur = conn.cursor()

        query = """
            SELECT c.id, c.nombre, c.dni, c.whatsapp, c.puntos_acumulados,
                   COUNT(o.id) AS compras,
                   COALESCE(SUM(o.total), 0) AS gastado
            FROM customers c
            LEFT JOIN orders o ON o.customer_id = c.id AND o.estado = 'pagada'
        """
        params = []
        where = []
        busqueda = self.edit_buscar.text().strip()
        if busqueda:
            where.append("(c.nombre LIKE ? OR c.dni LIKE ?)")
            params.extend([f"%{busqueda}%", f"%{busqueda}%"])
        filtro = self.combo_filtro.currentText()
        if filtro == "Con puntos > 0":
            where.append("c.puntos_acumulados > 0")
        elif filtro == "Sin puntos":
            where.append("(c.puntos_acumulados IS NULL OR c.puntos_acumulados = 0)")
        if where:
            query += " WHERE " + " AND ".join(where)
        query += " GROUP BY c.id ORDER BY c.puntos_acumulados DESC, c.nombre ASC"

        clientes = cur.execute(query, params).fetchall()
        conn.close()

        # Estadísticas superiores
        conn2 = get_connection()
        cur2 = conn2.cursor()
        total = cur2.execute("SELECT COUNT(*) FROM customers").fetchone()[0]
        con_puntos = cur2.execute("SELECT COUNT(*) FROM customers WHERE puntos_acumulados > 0").fetchone()[0]
        top_puntos = cur2.execute(
            "SELECT nombre, puntos_acumulados FROM customers WHERE puntos_acumulados > 0 ORDER BY puntos_acumulados DESC LIMIT 1"
        ).fetchone()
        top_freq = cur2.execute("""
            SELECT c.nombre, COUNT(o.id) AS compras
            FROM customers c
            JOIN orders o ON o.customer_id = c.id AND o.estado = 'pagada'
            GROUP BY c.id
            ORDER BY compras DESC, c.nombre ASC
            LIMIT 1
        """).fetchone()
        conn2.close()

        self.lbl_total_clientes.setText(str(total))
        self.lbl_clientes_con_puntos.setText(str(con_puntos))
        self.lbl_top_puntos.setText(
            f"{top_puntos['nombre']} ({top_puntos['puntos_acumulados']} pts)" if top_puntos else "—"
        )
        self.lbl_top_frecuente.setText(
            f"{top_freq['nombre']} ({top_freq['compras']} compras)" if top_freq else "—"
        )

        # Tabla
        self.table.setRowCount(len(clientes))
        for i, c in enumerate(clientes):
            self.table.setItem(i, 0, QTableWidgetItem(c["nombre"] or ""))
            self.table.setItem(i, 1, QTableWidgetItem(c["dni"] or ""))
            self.table.setItem(i, 2, QTableWidgetItem(c["whatsapp"] or "—"))
            self.table.setItem(i, 3, QTableWidgetItem(str(c["puntos_acumulados"] or 0)))
            self.table.setItem(i, 4, QTableWidgetItem(str(c["compras"])))
            self.table.setItem(i, 5, QTableWidgetItem(
                f"${c['gastado']:,}".replace(",", ".")
            ))
            self.table.setItem(i, 6, QTableWidgetItem(str(c["id"])))

            btn_edit = QPushButton("✏️")
            btn_edit.setCursor(Qt.CursorShape.PointingHandCursor)
            btn_edit.setStyleSheet("""
                QPushButton { background: transparent; border: none; font-size: 15px; padding: 4px; }
                QPushButton:hover { color: #d97706; }
            """)
            btn_edit.clicked.connect(lambda _, cid=c["id"]: self._editar_cliente(cid))

            btn_del = QPushButton("🗑️")
            btn_del.setCursor(Qt.CursorShape.PointingHandCursor)
            btn_del.setStyleSheet("""
                QPushButton { background: transparent; border: none; color: #dc2626; font-size: 15px; padding: 4px; }
                QPushButton:hover { color: #b91c1c; }
            """)
            btn_del.clicked.connect(lambda _, cid=c["id"]: self._borrar_cliente(cid))

            actions_widget = QW()
            actions_layout = QHBoxLayout(actions_widget)
            actions_layout.setContentsMargins(0, 0, 0, 0)
            actions_layout.setSpacing(6)
            actions_layout.addWidget(btn_edit)
            actions_layout.addWidget(btn_del)
            actions_layout.addStretch()
            self.table.setCellWidget(i, 6, actions_widget)

    # ------------------------------------------------------------------
    def _agregar_cliente(self):
        dlg = CustomerDialog(self)
        if dlg.exec():
            self._cargar_clientes()

    def _editar_cliente(self, customer_id):
        dlg = CustomerDialog(self, customer_id)
        if dlg.exec():
            self._cargar_clientes()

    def _borrar_cliente(self, customer_id):
        conn = get_connection()
        cur = conn.cursor()
        tiene_ordenes = cur.execute(
            "SELECT COUNT(*) FROM orders WHERE customer_id=?", (customer_id,)
        ).fetchone()[0]
        conn.close()

        if tiene_ordenes > 0:
            QMessageBox.warning(
                self, "No se puede eliminar",
                "Este cliente tiene órdenes vinculadas. No se puede borrar.\n"
                "Edite sus datos en su lugar."
            )
            return

        reply = QMessageBox.question(
            self, "Eliminar cliente",
            "¿Está seguro de eliminar este cliente?\nEsta acción no se puede deshacer.",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if reply != QMessageBox.StandardButton.Yes:
            return

        conn = get_connection()
        cur = conn.cursor()
        try:
            cur.execute("DELETE FROM customers WHERE id=?", (customer_id,))
            conn.commit()
            self._cargar_clientes()
        except Exception as e:
            conn.rollback()
            QMessageBox.warning(self, "Error", f"No se pudo eliminar: {e}")
        finally:
            conn.close()
