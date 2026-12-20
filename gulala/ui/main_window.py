from PyQt6.QtWidgets import QMainWindow, QWidget, QHBoxLayout, QStackedWidget, QVBoxLayout

from ui.sidebar_widget import SidebarWidget
from ui.header_widget import HeaderWidget
from ui.sales_view import SalesView
from ui.products_view import ProductsView
from ui.customers_view import CustomersView
from ui.settings_view import SettingsView
from ui.sales_history_view import SalesHistoryView


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("GULALA - Sistema de Punto de Venta")
        self.setMinimumSize(800, 520)
        self.resize(1300, 820)
        self._aplicar_tema_general()

        central = QWidget()
        self.setCentralWidget(central)
        root = QVBoxLayout(central)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        # ---------- Header superior (todo el ancho) ----------
        self.header = HeaderWidget()
        root.addWidget(self.header)

        # ---------- Cuerpo: Sidebar + Vistas ----------
        body = QHBoxLayout()
        body.setContentsMargins(0, 0, 0, 0)
        body.setSpacing(0)

        self.sidebar = SidebarWidget()
        body.addWidget(self.sidebar)

        self.stack = QStackedWidget()
        body.addWidget(self.stack, stretch=1)

        root.addLayout(body, stretch=1)

        # ---------- Vistas ----------
        self.views = {}
        for name, widget in [
            ("ventas", SalesView()),
            ("productos", ProductsView()),
            ("clientes", CustomersView()),
            ("historial", SalesHistoryView()),
            ("ajustes", SettingsView()),
        ]:
            self.views[name] = widget
            self.stack.addWidget(widget)

        # ---------- Navegación ----------
        self.sidebar.nav_clicked.connect(self._on_nav)
        self.stack.setCurrentWidget(self.views["ventas"])

        # Conectar señal de cambio de logo desde Ajustes al header
        settings_view = self.views["ajustes"]
        settings_view.tab_logo.logo_cambiado.connect(self.header.actualizar_logo)

    # ------------------------------------------------------------------
    def _aplicar_tema_general(self):
        self.setStyleSheet("""
            QMainWindow { background: #FFFBF7; }
            QWidget { font-family: "Segoe UI", Arial, sans-serif; }

            QLineEdit, QComboBox, QDateEdit, QDoubleSpinBox, QSpinBox {
                background: #ffffff;
                border: 1px solid #FDBA74;
                border-radius: 6px;
                padding: 5px 8px;
                font-size: 13px;
                color: #431407;
            }
            QLineEdit:focus, QComboBox:focus, QDateEdit:focus {
                border-color: #EA580C;
            }

            QTableWidget {
                background: #ffffff;
                border: 1px solid #FED7AA;
                border-radius: 8px;
                gridline-color: #FFEDD5;
                font-size: 13px;
                color: #431407;
            }
            QHeaderView::section {
                background: #FFF1E8;
                color: #9A3412;
                font-weight: 700;
                border: none;
                border-bottom: 1px solid #FED7AA;
                padding: 6px;
            }

            QScrollBar:vertical { width: 10px; background: transparent; margin: 0; }
            QScrollBar::handle:vertical {
                background: #FDBA74;
                border-radius: 5px;
                min-height: 30px;
            }
            QScrollBar::handle:vertical:hover { background: #F97316; }
            QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; }
            QScrollBar:horizontal { height: 10px; background: transparent; margin: 0; }
            QScrollBar::handle:horizontal {
                background: #FDBA74;
                border-radius: 5px;
                min-width: 30px;
            }
            QScrollBar::handle:horizontal:hover { background: #F97316; }
            QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal { width: 0; }

            QMessageBox { background: #FFFBF7; }
            QToolTip {
                background: #EA580C;
                color: #ffffff;
                border: none;
                padding: 4px 6px;
                font-size: 12px;
            }
        """)

    # ------------------------------------------------------------------
    def _on_nav(self, name: str):
        if name in self.views:
            self.stack.setCurrentWidget(self.views[name])
            if name == "ventas":
                self.views["ventas"].recargar_grilla()
                self.header.actualizar_logo()
