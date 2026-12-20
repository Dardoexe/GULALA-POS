import os

from PyQt6.QtWidgets import QWidget, QHBoxLayout, QLabel
from PyQt6.QtCore import Qt, QByteArray
from PyQt6.QtGui import QPixmap

from database.connection import get_connection
from config import COLOR_PRIMARIO, LOGO_PATH


class HeaderWidget(QWidget):
    """Barra superior: logo + marca GULALA."""

    def __init__(self):
        super().__init__()
        self.setFixedHeight(70)
        self.setStyleSheet(
            "QWidget { background: #ffffff; border-bottom: 1px solid #FED7AA; }"
        )

        layout = QHBoxLayout(self)
        layout.setContentsMargins(16, 0, 16, 0)
        layout.setSpacing(12)

        # Logo (izquierda)
        self.logo_label = QLabel()
        self.logo_label.setFixedSize(46, 46)
        self.logo_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.logo_label.setStyleSheet("QLabel { border: none; background: transparent; }")
        self._cargar_logo()

        self.txt_marca = QLabel("GULALA")
        self.txt_marca.setStyleSheet(
            f"font-size: 24px; font-weight: 900; color: {COLOR_PRIMARIO}; letter-spacing: 1px;"
        )

        layout.addWidget(self.logo_label)
        layout.addWidget(self.txt_marca)
        layout.addStretch()

    # ------------------------------------------------------------------
    def _cargar_logo(self):
        pixmap = None
        if os.path.exists(LOGO_PATH):
            pixmap = QPixmap(LOGO_PATH)
        else:
            conn = get_connection()
            cur = conn.cursor()
            row = cur.execute("SELECT value FROM settings WHERE key='logo_bytes'").fetchone()
            conn.close()
            if row and row["value"]:
                pixmap = QPixmap()
                pixmap.loadFromData(QByteArray.fromHex(row["value"].encode()))

        if pixmap and not pixmap.isNull():
            self.logo_label.setPixmap(
                pixmap.scaled(46, 46, Qt.AspectRatioMode.KeepAspectRatio,
                              Qt.TransformationMode.SmoothTransformation)
            )
            self.logo_label.setText("")
        else:
            self.logo_label.setText("🥣")
            self.logo_label.setStyleSheet(
                "QLabel { font-size: 24px; border: none; background: transparent; }"
            )

    def actualizar_logo(self):
        """Recarga el logo desde la BD o archivo (llamar después de guardar en Ajustes)."""
        self._cargar_logo()
