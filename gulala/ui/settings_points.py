from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QSpinBox,
    QMessageBox, QFrame, QFormLayout
)
from PyQt6.QtCore import Qt

from database.connection import get_connection


class PointsSettingsWidget(QWidget):
    """Configuración de reglas de puntos por producto/compra."""

    def __init__(self):
        super().__init__()
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(16)

        instruccion = QLabel(
            "Configurá cuántos puntos se otorgan por cada compra. "
            "Estos puntos se acumulan en el perfil del cliente y se pueden canjear por premios o descuentos."
        )
        instruccion.setStyleSheet("font-size: 12px; color: #64748b;")
        layout.addWidget(instruccion)

        form = QFrame()
        form.setStyleSheet("""
            QFrame {
                background: #f8fafc;
                border: 1px solid #e2e8f0;
                border-radius: 8px;
                padding: 16px;
            }
        """)
        fl = QFormLayout(form)
        fl.setFieldGrowthPolicy(QFormLayout.FieldGrowthPolicy.ExpandingFieldsGrow)

        self.spin_pts_por_peso = QSpinBox()
        self.spin_pts_por_peso.setRange(0, 100000)
        self.spin_pts_por_peso.setValue(1)
        self.spin_pts_por_peso.setSuffix(" punto por cada $1.000")

        self.spin_pts_min_compra = QSpinBox()
        self.spin_pts_min_compra.setRange(0, 100000)
        self.spin_pts_min_compra.setValue(5000)
        self.spin_pts_min_compra.setSuffix(" compra mínima")

        fl.addRow("Puntos por compra:", self.spin_pts_por_peso)
        fl.addRow("Compra mínima para sumar puntos:", self.spin_pts_min_compra)

        layout.addWidget(form)

        btn_guardar = QPushButton("Guardar reglas de puntos")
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
        row = cur.execute("SELECT value FROM settings WHERE key='puntos_por_peso'").fetchone()
        if row:
            self.spin_pts_por_peso.setValue(int(row["value"]))
        row = cur.execute("SELECT value FROM settings WHERE key='puntos_compra_minima'").fetchone()
        if row:
            self.spin_pts_min_compra.setValue(int(row["value"]))
        conn.close()

    def _guardar(self):
        datos = {
            "puntos_por_peso": str(self.spin_pts_por_peso.value()),
            "puntos_compra_minima": str(self.spin_pts_min_compra.value()),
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
        QMessageBox.information(self, "Guardado", "Reglas de puntos guardadas correctamente.")
