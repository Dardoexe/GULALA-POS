from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QTableWidget,
    QTableWidgetItem, QHeaderView, QAbstractItemView, QMessageBox, QDialog,
    QDialogButtonBox, QLineEdit, QDoubleSpinBox, QFormLayout
)
from PyQt6.QtCore import Qt

from database.connection import get_connection


class DeliverySettingsWidget(QWidget):
    """Gestión de tarifas de delivery por kilómetros (hasta 10 km)."""

    def __init__(self):
        super().__init__()
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(16)

        title = QLabel("Tarifas de delivery por km (máximo 10 km)")
        title.setStyleSheet("font-size: 15px; font-weight: 800; color: #0f172a;")
        layout.addWidget(title)

        self.table = QTableWidget()
        self.table.setColumnCount(4)
        self.table.setHorizontalHeaderLabels(["Desde (km)", "Hasta (km)", "Precio ($)", "Acciones"])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.table.verticalHeader().setVisible(False)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.setAlternatingRowColors(True)
        layout.addWidget(self.table)

        btns = QHBoxLayout()
        btn_add = QPushButton("+ Agregar tramo")
        btn_add.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_add.setStyleSheet("""
            QPushButton {
                background: #EA580C;
                color: #fff;
                font-weight: 600;
                padding: 6px 12px;
                border-radius: 6px;
                font-size: 12px;
            }
            QPushButton:hover { background: #C2410C; }
        """)
        btn_add.clicked.connect(self._agregar_tramo)
        btns.addWidget(btn_add)
        btns.addStretch()
        layout.addLayout(btns)

        layout.addStretch()

        self._cargar_tramos()

    # ------------------------------------------------------------------
    def _cargar_tramos(self):
        conn = get_connection()
        cur = conn.cursor()
        filas = cur.execute(
            "SELECT id, km_desde, km_hasta, precio FROM delivery_zones ORDER BY km_desde"
        ).fetchall()
        conn.close()

        self.table.setRowCount(len(filas))
        for i, f in enumerate(filas):
            self.table.setItem(i, 0, QTableWidgetItem(str(f["km_desde"])))
            self.table.setItem(i, 1, QTableWidgetItem(str(f["km_hasta"])))
            self.table.setItem(i, 2, QTableWidgetItem(f"${f['precio']:,}".replace(",", ".")))
            self.table.setItem(i, 3, QTableWidgetItem(str(f["id"])))

            btn_edit = QPushButton("✏️")
            btn_edit.setCursor(Qt.CursorShape.PointingHandCursor)
            btn_edit.setStyleSheet("""
                QPushButton { background: transparent; border: none; font-size: 15px; padding: 4px; }
                QPushButton:hover { color: #d97706; }
            """)
            btn_edit.clicked.connect(lambda _, fid=f["id"]: self._editar_tramo(fid))

            btn_del = QPushButton("🗑️")
            btn_del.setCursor(Qt.CursorShape.PointingHandCursor)
            btn_del.setStyleSheet("""
                QPushButton { background: transparent; border: none; color: #dc2626; font-size: 15px; padding: 4px; }
                QPushButton:hover { color: #b91c1c; }
            """)
            btn_del.clicked.connect(lambda _, fid=f["id"]: self._borrar_tramo(fid))

            actions_widget = QWidget()
            from PyQt6.QtWidgets import QHBoxLayout as QH
            lay = QH(actions_widget)
            lay.setContentsMargins(0, 0, 0, 0)
            lay.setSpacing(6)
            lay.addWidget(btn_edit)
            lay.addWidget(btn_del)
            lay.addStretch()
            self.table.setCellWidget(i, 3, actions_widget)

    # ------------------------------------------------------------------
    def _agregar_tramo(self):
        dlg = TrampoDialog(self)
        if dlg.exec():
            self._cargar_tramos()

    def _editar_tramo(self, tramo_id):
        dlg = TrampoDialog(self, tramo_id)
        if dlg.exec():
            self._cargar_tramos()

    def _borrar_tramo(self, tramo_id):
        conn = get_connection()
        cur = conn.cursor()
        cur.execute("DELETE FROM delivery_zones WHERE id=?", (tramo_id,))
        conn.commit()
        conn.close()
        self._cargar_tramos()


class TrampoDialog(QDialog):
    def __init__(self, parent=None, tramo_id=None):
        super().__init__(parent)
        self.tramo_id = tramo_id
        self.setWindowTitle("Nuevo tramo de delivery" if tramo_id is None else "Editar tramo")
        self.setMinimumWidth(350)
        self.setModal(True)

        layout = QVBoxLayout(self)
        form = QFormLayout()
        form.setFieldGrowthPolicy(QFormLayout.FieldGrowthPolicy.ExpandingFieldsGrow)

        self.spin_desde = QDoubleSpinBox()
        self.spin_desde.setRange(0, 10)
        self.spin_desde.setDecimals(1)
        self.spin_hasta = QDoubleSpinBox()
        self.spin_hasta.setRange(0, 10)
        self.spin_hasta.setDecimals(1)
        self.spin_precio = QDoubleSpinBox()
        self.spin_precio.setRange(0, 99999)
        self.spin_precio.setDecimals(0)

        form.addRow("Desde (km):", self.spin_desde)
        form.addRow("Hasta (km):", self.spin_hasta)
        form.addRow("Precio ($):", self.spin_precio)

        layout.addLayout(form)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.button(QDialogButtonBox.StandardButton.Ok).setText("Guardar")
        buttons.button(QDialogButtonBox.StandardButton.Cancel).setText("Cancelar")
        buttons.accepted.connect(self._guardar)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

        if tramo_id:
            self._cargar(tramo_id)

    def _cargar(self, tramo_id):
        conn = get_connection()
        cur = conn.cursor()
        r = cur.execute("SELECT km_desde, km_hasta, precio FROM delivery_zones WHERE id=?", (tramo_id,)).fetchone()
        conn.close()
        if r:
            self.spin_desde.setValue(r["km_desde"])
            self.spin_hasta.setValue(r["km_hasta"])
            self.spin_precio.setValue(r["precio"])

    def _guardar(self):
        desde = self.spin_desde.value()
        hasta = self.spin_hasta.value()
        precio = int(self.spin_precio.value())
        if desde >= hasta:
            from PyQt6.QtWidgets import QMessageBox
            QMessageBox.warning(self, "Error", "El 'Desde' debe ser menor que el 'Hasta'.")
            return
        if hasta > 10:
            from PyQt6.QtWidgets import QMessageBox
            QMessageBox.warning(self, "Error", "El límite máximo es 10 km.")
            return

        conn = get_connection()
        cur = conn.cursor()
        if self.tramo_id:
            cur.execute(
                "UPDATE delivery_zones SET km_desde=?, km_hasta=?, precio=? WHERE id=?",
                (desde, hasta, precio, self.tramo_id),
            )
        else:
            cur.execute(
                "INSERT INTO delivery_zones (km_desde, km_hasta, precio) VALUES (?,?,?)",
                (desde, hasta, precio),
            )
        conn.commit()
        conn.close()
        self.accept()
