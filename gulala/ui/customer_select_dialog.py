from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit, QPushButton,
    QTableWidget, QTableWidgetItem, QHeaderView, QDialogButtonBox,
    QMessageBox, QWidget, QAbstractItemView
)
from PyQt6.QtCore import Qt

from database.connection import get_connection


class CustomerSelectDialog(QDialog):
    """
    Diálogo para asociar un cliente a la venta.
    Permite buscar por DNI o nombre. Si no existe, ofrece crearlo rápido.
    Devuelve (customer_id, customer_name) o (None, "Consumidor final").
    """

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Asociar cliente")
        self.setMinimumWidth(600)
        self.setModal(True)

        self.selected_id = None
        self.selected_name = "Consumidor final"

        layout = QVBoxLayout(self)

        lbl = QLabel("Buscar cliente por DNI o nombre (opcional):")
        lbl.setStyleSheet("font-weight: 600;")
        layout.addWidget(lbl)

        self.edit_buscar = QLineEdit()
        self.edit_buscar.setPlaceholderText("Ingresar DNI o nombre...")
        self.edit_buscar.textChanged.connect(self._buscar)
        layout.addWidget(self.edit_buscar)

        self.table = QTableWidget()
        self.table.setColumnCount(4)
        self.table.setHorizontalHeaderLabels(["Nombre", "DNI", "WhatsApp", "Puntos"])
        self.table.setSelectionBehavior(self.table.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(self.table.SelectionMode.SingleSelection)
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.table.verticalHeader().setVisible(False)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.itemSelectionChanged.connect(self._on_select)
        layout.addWidget(self.table)

        btn_crear = QPushButton("+ Crear cliente nuevo")
        btn_crear.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_crear.setStyleSheet("""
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
        btn_crear.clicked.connect(self._crear_cliente)
        layout.addWidget(btn_crear)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.button(QDialogButtonBox.StandardButton.Ok).setText("Asociar")
        buttons.button(QDialogButtonBox.StandardButton.Cancel).setText("Cancelar / Consumidor final")
        buttons.button(QDialogButtonBox.StandardButton.Ok).setEnabled(False)
        buttons.button(QDialogButtonBox.StandardButton.Ok).setStyleSheet("""
            QPushButton {
                background: #EA580C;
                color: #fff;
                font-weight: 700;
                padding: 8px 16px;
                border-radius: 6px;
                min-width: 100px;
            }
            QPushButton:disabled { background: #cbd5e1; color: #94a3b8; }
            QPushButton:hover:!disabled { background: #C2410C; }
        """)
        buttons.accepted.connect(self._accept)
        buttons.rejected.connect(self.reject)
        self.btn_ok = buttons.button(QDialogButtonBox.StandardButton.Ok)
        layout.addWidget(buttons)

        self._buscar()

    # ------------------------------------------------------------------
    def _buscar(self):
        texto = self.edit_buscar.text().strip()
        conn = get_connection()
        cur = conn.cursor()
        if texto:
            rows = cur.execute(
                """
                SELECT id, nombre, dni, whatsapp, puntos_acumulados
                FROM customers
                WHERE dni LIKE ? OR nombre LIKE ?
                ORDER BY nombre
                LIMIT 20
                """,
                (f"%{texto}%", f"%{texto}%"),
            ).fetchall()
        else:
            rows = cur.execute(
                "SELECT id, nombre, dni, whatsapp, puntos_acumulados FROM customers ORDER BY nombre LIMIT 20"
            ).fetchall()
        conn.close()

        self.table.setRowCount(len(rows))
        for i, r in enumerate(rows):
            self.table.setItem(i, 0, QTableWidgetItem(r["nombre"] or ""))
            self.table.setItem(i, 1, QTableWidgetItem(r["dni"] or ""))
            self.table.setItem(i, 2, QTableWidgetItem(r["whatsapp"] or "—"))
            self.table.setItem(i, 3, QTableWidgetItem(str(r["puntos_acumulados"] or 0)))

    def _on_select(self):
        row = self.table.currentRow()
        if row < 0:
            self.selected_id = None
            self.btn_ok.setEnabled(False)
            return
        self.selected_id = int(self.table.item(row, 0).data(Qt.ItemDataRole.UserRole) or 0)
        # Obtener el id real oculto
        self.selected_id = self._get_selected_id()
        self.selected_name = self.table.item(row, 0).text()
        self.btn_ok.setEnabled(True)

    def _get_selected_id(self):
        row = self.table.currentRow()
        if row < 0:
            return None
        # Volver a consultar por nombre+DNI para obtener id seguro
        nombre = self.table.item(row, 0).text()
        dni = self.table.item(row, 1).text()
        conn = get_connection()
        cur = conn.cursor()
        r = cur.execute(
            "SELECT id FROM customers WHERE nombre=? AND dni=?",
            (nombre, dni),
        ).fetchone()
        conn.close()
        return r["id"] if r else None

    def _crear_cliente(self):
        from ui.customer_dialog import CustomerDialog
        dlg = CustomerDialog(self)
        if dlg.exec():
            self._buscar()

    def _accept(self):
        if self.selected_id:
            self.accept()
        else:
            self.reject()
