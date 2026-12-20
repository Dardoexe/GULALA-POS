from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QTextEdit,
    QMessageBox, QFrame, QGridLayout, QLineEdit
)
from PyQt6.QtCore import Qt

from database.connection import get_connection


class TicketEditorWidget(QWidget):
    """Editor de textos del ticket del cliente (header, pie, datos del local)."""

    def __init__(self):
        super().__init__()
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(16)

        instruccion = QLabel(
            "Configurá los textos que aparecen en el ticket del cliente. "
            "Usá {nombre_local} para el nombre del negocio."
        )
        instruccion.setStyleSheet("font-size: 12px; color: #64748b;")
        layout.addWidget(instruccion)

        grid = QGridLayout()
        grid.setSpacing(12)

        self.edit_nombre_local = QLineEdit()
        self.edit_header = QTextEdit()
        self.edit_header.setMaximumHeight(80)
        self.edit_pie = QTextEdit()
        self.edit_pie.setMaximumHeight(80)

        grid.addWidget(QLabel("Nombre del local:"), 0, 0)
        grid.addWidget(self.edit_nombre_local, 0, 1)
        grid.addWidget(QLabel("Encabezado del ticket:"), 1, 0)
        grid.addWidget(self.edit_header, 1, 1)
        grid.addWidget(QLabel("Pie del ticket:"), 2, 0)
        grid.addWidget(self.edit_pie, 2, 1)

        layout.addLayout(grid)

        btn_guardar = QPushButton("Guardar configuración de ticket")
        btn_guardar.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_guardar.setStyleSheet("""
            QPushButton {
                background: #EA580C;
                color: #fff;
                font-weight: 600;
                padding: 10px 16px;
                border-radius: 6px;
                font-size: 13px;
            }
            QPushButton:hover { background: #C2410C; }
        """)
        btn_guardar.clicked.connect(self._guardar)
        layout.addWidget(btn_guardar)

        layout.addStretch()

        self._cargar_configuracion()

    # ------------------------------------------------------------------
    def _cargar_configuracion(self):
        conn = get_connection()
        cur = conn.cursor()
        defaults = {
            "nombre_local": "GULALA",
            "texto_ticket_header": "GULALA - BURRITOS Y COMBOS",
            "texto_ticket_pie": "¡Gracias por su compra!",
        }
        for key, default in defaults.items():
            row = cur.execute("SELECT value FROM settings WHERE key=?", (key,)).fetchone()
            valor = row["value"] if row else default
            if key == "nombre_local":
                self.edit_nombre_local.setText(valor)
            elif key == "texto_ticket_header":
                self.edit_header.setPlainText(valor)
            elif key == "texto_ticket_pie":
                self.edit_pie.setPlainText(valor)
        conn.close()

    def _guardar(self):
        datos = {
            "nombre_local": self.edit_nombre_local.text().strip() or "GULALA",
            "texto_ticket_header": self.edit_header.toPlainText().strip() or "GULALA - BURRITOS Y COMBOS",
            "texto_ticket_pie": self.edit_pie.toPlainText().strip() or "¡Gracias por su compra!",
        }
        conn = get_connection()
        cur = conn.cursor()
        for key, valor in datos.items():
            cur.execute(
                "INSERT INTO settings (key, value) VALUES (?,?) "
                "ON CONFLICT(key) DO UPDATE SET value=excluded.value",
                (key, valor),
            )
        conn.commit()
        conn.close()
        QMessageBox.information(self, "Guardado", "Configuración de ticket guardada correctamente.")
