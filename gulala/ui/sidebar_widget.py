from PyQt6.QtWidgets import QWidget, QVBoxLayout, QPushButton, QFrame
from PyQt6.QtCore import pyqtSignal


class SidebarWidget(QWidget):
    """Sidebar izquierdo colapsable: VENTAS, CLIENTES, PRODUCTOS, HISTORIAL y AJUSTES."""

    nav_clicked = pyqtSignal(str)

    ANCHO_ABIERTO = 235
    ANCHO_COLAPSADO = 66

    def __init__(self):
        super().__init__()
        self._colapsado = False
        self.setFixedWidth(self.ANCHO_ABIERTO)
        self.setStyleSheet("""
            QWidget#Sidebar { background: #FFFBF7; border-right: 1px solid #FED7AA; }
            QPushButton {
                text-align: left;
                padding: 13px 16px;
                border: 1px solid transparent;
                background: transparent;
                font-size: 15px;
                font-weight: 700;
                color: #7C2D12;
                border-radius: 10px;
            }
            QPushButton:hover {
                background: #FFF1E8;
                color: #C2410C;
                border-color: #FED7AA;
            }
            QPushButton[active="true"] {
                background: #EA580C;
                color: #ffffff;
                border-color: #EA580C;
            }
            QPushButton[collapsed="true"] {
                text-align: center;
                padding: 13px 0;
                font-size: 17px;
            }
            QPushButton#BtnToggle {
                font-size: 17px;
                font-weight: 800;
                color: #9A3412;
                border: none;
            }
            QPushButton#BtnToggle:hover { background: #FFF1E8; }
        """)
        self.setObjectName("Sidebar")

        layout = QVBoxLayout(self)
        layout.setContentsMargins(10, 10, 10, 10)
        layout.setSpacing(6)

        # Botón colapsar / expandir
        self.btn_toggle = QPushButton("☰")
        self.btn_toggle.setObjectName("BtnToggle")
        self.btn_toggle.setCursor(self.cursor())
        self.btn_toggle.clicked.connect(self._toggle)
        layout.addWidget(self.btn_toggle)

        # Separador
        sep = QFrame()
        sep.setFixedHeight(1)
        sep.setStyleSheet("QFrame { background: #FED7AA; border: none; }")
        layout.addWidget(sep)
        layout.addSpacing(6)

        # Botones de navegación
        self._botones_nav = {}
        self._crear_boton(layout, "ventas", "🛒", "VENTAS")
        self._crear_boton(layout, "clientes", "👥", "CLIENTES")
        self._crear_boton(layout, "productos", "📦", "PRODUCTOS")
        self._crear_boton(layout, "historial", "🕘", "HISTORIAL")

        layout.addStretch()

        # AJUSTES abajo
        self.btn_ajustes = QPushButton("⚙  AJUSTES")
        self.btn_ajustes.setCursor(self.cursor())
        self.btn_ajustes.clicked.connect(lambda: self._set_active("ajustes"))
        layout.addWidget(self.btn_ajustes)

        self._set_active("ventas")

    # ------------------------------------------------------------------
    def _crear_boton(self, layout, name, icono, texto):
        btn = QPushButton(f"{icono}  {texto}")
        btn.setCursor(self.cursor())
        btn.setToolTip(texto)
        btn.clicked.connect(lambda: self._set_active(name))
        layout.addWidget(btn)
        self._botones_nav[name] = (btn, icono, texto)

    # ------------------------------------------------------------------
    def _toggle(self):
        self._colapsado = not self._colapsado
        self.setFixedWidth(self.ANCHO_COLAPSADO if self._colapsado else self.ANCHO_ABIERTO)

        for btn, icono, texto in self._botones_nav.values():
            btn.setText(icono if self._colapsado else f"{icono}  {texto}")
            btn.setProperty("collapsed", "true" if self._colapsado else "false")
            btn.style().unpolish(btn)
            btn.style().polish(btn)

        self.btn_ajustes.setText("⚙" if self._colapsado else "⚙  AJUSTES")
        self.btn_ajustes.setProperty("collapsed", "true" if self._colapsado else "false")
        self.btn_ajustes.style().unpolish(self.btn_ajustes)
        self.btn_ajustes.style().polish(self.btn_ajustes)

        # Forzar el recálculo del layout de la ventana (evita que el contenido
        # quede desbordado hasta maximizar/minimizar)
        self.updateGeometry()
        ventana = self.window()
        if ventana is not None:
            ventana.updateGeometry()
            if ventana.layout() is not None:
                ventana.layout().activate()

    # ------------------------------------------------------------------
    def _set_active(self, name):
        for n, (btn, _, _) in self._botones_nav.items():
            self._marcar(btn, n == name)
        self._marcar(self.btn_ajustes, name == "ajustes")
        self.nav_clicked.emit(name)

    @staticmethod
    def _marcar(btn, activo):
        btn.setProperty("active", "true" if activo else "false")
        btn.style().unpolish(btn)
        btn.style().polish(btn)
