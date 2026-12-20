from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QComboBox,
    QMessageBox, QFormLayout
)
from PyQt6.QtCore import Qt

from database.connection import get_connection
from PyQt6.QtPrintSupport import QPrinterInfo


class PrintersSettingsWidget(QWidget):
    """Configuración de impresoras: ticket cliente vs comanda de cocina."""

    def __init__(self):
        super().__init__()
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(16)

        instruccion = QLabel(
            "Seleccioná la impresora predeterminada para cada tipo de impresión. "
            "Si se deja en blanco, se usará la impresora predeterminada del sistema."
        )
        instruccion.setStyleSheet("font-size: 12px; color: #64748b;")
        layout.addWidget(instruccion)

        form = QFormLayout()
        form.setFieldGrowthPolicy(QFormLayout.FieldGrowthPolicy.ExpandingFieldsGrow)

        self.combo_ticket = QComboBox()
        self.combo_comanda = QComboBox()
        for cb in (self.combo_ticket, self.combo_comanda):
            cb.addItem("(Predeterminada del sistema)", "")
            for info in QPrinterInfo.availablePrinters():
                cb.addItem(info.printerName(), info.printerName())

        form.addRow("Impresora Ticket Cliente:", self.combo_ticket)
        form.addRow("Impresora Comanda Cocina:", self.combo_comanda)
        layout.addLayout(form)

        btn_guardar = QPushButton("Guardar impresoras")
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
        for key, combo in (("impresora_ticket", self.combo_ticket), ("impresora_comanda", self.combo_comanda)):
            row = cur.execute("SELECT value FROM settings WHERE key=?", (key,)).fetchone()
            valor = row["value"] if row else ""
            idx = combo.findData(valor)
            if idx >= 0:
                combo.setCurrentIndex(idx)
        conn.close()

    def _guardar(self):
        datos = {
            "impresora_ticket": self.combo_ticket.currentData() or "",
            "impresora_comanda": self.combo_comanda.currentData() or "",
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
        QMessageBox.information(self, "Guardado", "Impresoras configuradas correctamente.")
