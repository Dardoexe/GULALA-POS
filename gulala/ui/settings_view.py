from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QTabWidget,
    QFrame, QFormLayout, QLineEdit, QTextEdit, QMessageBox, QFileDialog,
    QComboBox, QSpinBox, QDoubleSpinBox, QTableWidget, QTableWidgetItem,
    QHeaderView, QAbstractItemView, QWidget as QW
)
from PyQt6.QtCore import Qt, QByteArray, QBuffer, QIODevice
from PyQt6.QtGui import QPixmap

from database.connection import get_connection
from ui.settings_logo import LogoSettingsWidget
from ui.settings_ticket import TicketEditorWidget
from ui.settings_delivery import DeliverySettingsWidget
from ui.settings_printers import PrintersSettingsWidget
from ui.settings_points import PointsSettingsWidget


class SettingsView(QWidget):
    """Vista AJUSTES / CONFIGURACIÓN del sistema GULALA."""

    def __init__(self):
        super().__init__()
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(16)

        title = QLabel("AJUSTES / CONFIGURACIÓN")
        title.setStyleSheet("font-size: 18px; font-weight: 800; color: #0f172a;")
        layout.addWidget(title)

        self.tabs = QTabWidget()
        self.tabs.setStyleSheet("""
            QTabWidget::pane { border: 1px solid #e2e8f0; border-radius: 8px; background: #ffffff; }
            QTabBar::tab {
                background: #f8fafc;
                border: 1px solid #e2e8f0;
                border-bottom: none;
                border-top-left-radius: 8px;
                border-top-right-radius: 8px;
                padding: 10px 20px;
                font-weight: 700;
                color: #64748b;
                min-width: 110px;
            }
            QTabBar::tab:selected {
                background: #ffffff;
                color: #d97706;
                border-bottom: 2px solid #d97706;
            }
            QTabBar::tab:hover:!selected { background: #f1f5f9; }
        """)

        self.tab_logo = LogoSettingsWidget()
        self.tab_ticket = TicketEditorWidget()
        self.tab_printers = PrintersSettingsWidget()
        self.tab_delivery = DeliverySettingsWidget()
        self.tab_points = PointsSettingsWidget()

        self.tabs.addTab(self.tab_logo, "🖼️ Logo y marca")
        self.tabs.addTab(self.tab_ticket, "🧾 Editor de ticket")
        self.tabs.addTab(self.tab_printers, "🖨️ Impresoras")
        self.tabs.addTab(self.tab_delivery, "🚚 Tarifas delivery")
        self.tabs.addTab(self.tab_points, "⭐ Reglas de puntos")

        layout.addWidget(self.tabs)
