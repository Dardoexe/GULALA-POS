import os

from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QFileDialog,
    QMessageBox, QFrame
)
from PyQt6.QtCore import Qt, QByteArray, QBuffer, QIODevice, pyqtSignal
from PyQt6.QtGui import QPixmap

from database.connection import get_connection
from config import COLOR_PRIMARIO, COLOR_PRIMARIO_HOVER, LOGO_PATH, RESOURCES_DIR


class LogoSettingsWidget(QWidget):
    """Configuración del logo de la empresa (header y ticket)."""

    logo_cambiado = pyqtSignal()

    def __init__(self):
        super().__init__()
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(16)

        # Preview del logo actual
        self.lbl_preview = QLabel("Sin logo cargado")
        self.lbl_preview.setFixedSize(200, 120)
        self.lbl_preview.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.lbl_preview.setStyleSheet("""
            QLabel {
                border: 2px dashed #cbd5e1;
                border-radius: 8px;
                color: #64748b;
                font-size: 13px;
                background: #f8fafc;
            }
        """)
        layout.addWidget(self.lbl_preview)

        btn_cargar = QPushButton("Cargar / actualizar logo (PNG, JPG)")
        btn_cargar.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_cargar.setStyleSheet(f"""
            QPushButton {{
                background: {COLOR_PRIMARIO};
                color: #fff;
                font-weight: 600;
                padding: 10px 16px;
                border-radius: 6px;
                font-size: 13px;
            }}
            QPushButton:hover {{ background: {COLOR_PRIMARIO_HOVER}; }}
        """)
        btn_cargar.clicked.connect(self._cargar_logo)
        layout.addWidget(btn_cargar)

        btn_quitar = QPushButton("Quitar logo")
        btn_quitar.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_quitar.setStyleSheet("""
            QPushButton {
                background: transparent;
                border: 1px solid #dc2626;
                color: #dc2626;
                padding: 8px 16px;
                border-radius: 6px;
                font-size: 12px;
            }
            QPushButton:hover { background: #fef2f2; }
        """)
        btn_quitar.clicked.connect(self._quitar_logo)
        layout.addWidget(btn_quitar)

        layout.addStretch()

        self._cargar_logo_guardado()

    # ------------------------------------------------------------------
    def _cargar_logo_guardado(self):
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
            self.lbl_preview.setPixmap(
                pixmap.scaled(200, 120, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)
            )
            self.lbl_preview.setText("")

    def _cargar_logo(self):
        import os
        ruta, _ = QFileDialog.getOpenFileName(
            self, "Seleccionar logo", "",
            "Imágenes (*.png *.jpg *.jpeg *.bmp)"
        )
        if not ruta:
            return

        pixmap = QPixmap(ruta)
        if pixmap.isNull():
            QMessageBox.warning(self, "Error", "No se pudo cargar la imagen seleccionada.")
            return

        self.lbl_preview.setPixmap(
            pixmap.scaled(200, 120, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)
        )

        # Guardar en BD como hex
        buffer = QBuffer()
        buffer.open(QIODevice.OpenModeFlag.WriteOnly)
        pixmap.save(buffer, "PNG")
        hex_bytes = bytes(buffer.data()).hex()

        conn = get_connection()
        cur = conn.cursor()
        cur.execute(
            "INSERT INTO settings (key, value) VALUES ('logo_bytes', ?) "
            "ON CONFLICT(key) DO UPDATE SET value=excluded.value",
            (hex_bytes,),
        )
        conn.commit()
        conn.close()

        # También guardar como archivo en resources/ para uso directo
        try:
            os.makedirs(RESOURCES_DIR, exist_ok=True)
            pixmap.save(LOGO_PATH, "PNG")
        except Exception:
            pass

        self.logo_cambiado.emit()

    def _quitar_logo(self):
        import os
        conn = get_connection()
        cur = conn.cursor()
        cur.execute("DELETE FROM settings WHERE key='logo_bytes'")
        conn.commit()
        conn.close()
        self.lbl_preview.clear()
        self.lbl_preview.setText("Sin logo cargado")
        # Borrar archivo si existe
        try:
            if os.path.exists(LOGO_PATH):
                os.remove(LOGO_PATH)
        except Exception:
            pass
        self.logo_cambiado.emit()
