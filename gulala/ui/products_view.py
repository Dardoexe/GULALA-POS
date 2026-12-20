from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QTableWidget,
    QTableWidgetItem, QMessageBox, QHeaderView, QAbstractItemView, QWidget as QW
)
from PyQt6.QtCore import Qt

from database.connection import get_connection
from ui.product_dialog import ProductDialog


class ProductsView(QWidget):
    """Vista PRODUCTOS: listado con editar/borrar y modal de alta/edición con receta."""

    def __init__(self):
        super().__init__()
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(16)

        # Toolbar superior
        toolbar = QHBoxLayout()
        title = QLabel("PRODUCTOS")
        title.setStyleSheet("font-size: 18px; font-weight: 800; color: #0f172a;")
        btn_add = QPushButton("+ Agregar producto")
        btn_add.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_add.setStyleSheet("""
            QPushButton {
                background: #EA580C;
                color: #fff;
                font-weight: 600;
                padding: 8px 16px;
                border-radius: 6px;
                font-size: 13px;
            }
            QPushButton:hover { background: #C2410C; }
        """)
        btn_add.clicked.connect(self._agregar_producto)
        toolbar.addWidget(title)
        toolbar.addStretch()
        toolbar.addWidget(btn_add)
        layout.addLayout(toolbar)

        # Tabla de productos
        self.table = QTableWidget()
        self.table.setColumnCount(8)
        self.table.setHorizontalHeaderLabels([
            "Nombre", "Categoría", "Papas", "Nachos", "Puntos", "Activo", "Acciones", "id"
        ])
        self.table.hideColumn(7)  # ID oculto
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.table.verticalHeader().setVisible(False)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.setAlternatingRowColors(True)
        layout.addWidget(self.table)

        self._cargar_productos()

    # ------------------------------------------------------------------
    def _cargar_productos(self):
        conn = get_connection()
        cur = conn.cursor()
        productos = cur.execute("""
            SELECT p.id, p.nombre, c.nombre AS categoria,
                   p.precio_con_papas, p.precio_con_nachos,
                   COALESCE(p.puntos, 0) AS puntos, p.activo
            FROM products p
            JOIN categories c ON p.category_id = c.id
            ORDER BY p.nombre
        """).fetchall()
        conn.close()

        self.table.setRowCount(len(productos))
        for i, p in enumerate(productos):
            self.table.setItem(i, 0, QTableWidgetItem(p["nombre"] or ""))
            self.table.setItem(i, 1, QTableWidgetItem(p["categoria"] or ""))
            self.table.setItem(i, 2, QTableWidgetItem(
                f"${p['precio_con_papas']:,}".replace(",", ".")
            ))
            self.table.setItem(i, 3, QTableWidgetItem(
                f"${p['precio_con_nachos']:,}".replace(",", ".")
            ))
            self.table.setItem(i, 4, QTableWidgetItem(str(p["puntos"])))
            self.table.setItem(i, 5, QTableWidgetItem("Sí" if p["activo"] else "No"))
            self.table.setItem(i, 7, QTableWidgetItem(str(p["id"])))

            # Botones editar / borrar
            btn_edit = QPushButton("✏️")
            btn_edit.setCursor(Qt.CursorShape.PointingHandCursor)
            btn_edit.setStyleSheet("""
                QPushButton { background: transparent; border: none; font-size: 15px; padding: 4px; }
                QPushButton:hover { color: #d97706; }
            """)
            btn_edit.clicked.connect(lambda _, pid=p["id"]: self._editar_producto(pid))

            btn_del = QPushButton("🗑️")
            btn_del.setCursor(Qt.CursorShape.PointingHandCursor)
            btn_del.setStyleSheet("""
                QPushButton { background: transparent; border: none; color: #dc2626; font-size: 15px; padding: 4px; }
                QPushButton:hover { color: #b91c1c; }
            """)
            btn_del.clicked.connect(lambda _, pid=p["id"]: self._borrar_producto(pid))

            actions_widget = QW()
            actions_layout = QHBoxLayout(actions_widget)
            actions_layout.setContentsMargins(0, 0, 0, 0)
            actions_layout.setSpacing(6)
            actions_layout.addWidget(btn_edit)
            actions_layout.addWidget(btn_del)
            actions_layout.addStretch()
            self.table.setCellWidget(i, 6, actions_widget)

    # ------------------------------------------------------------------
    def _agregar_producto(self):
        dlg = ProductDialog(self)
        if dlg.exec():
            self._cargar_productos()

    def _editar_producto(self, product_id):
        dlg = ProductDialog(self, product_id)
        if dlg.exec():
            self._cargar_productos()

    def _borrar_producto(self, product_id):
        reply = QMessageBox.question(
            self, "Eliminar producto",
            "¿Está seguro de eliminar este producto?\nEsta acción no se puede deshacer.",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if reply != QMessageBox.StandardButton.Yes:
            return

        conn = get_connection()
        cur = conn.cursor()
        try:
            # Liberar la referencia en órdenes históricas: el ítem conserva su
            # nombre y precio guardados (snapshot), así el historial no se rompe.
            cur.execute("UPDATE order_items SET product_id = NULL WHERE product_id = ?", (product_id,))
            cur.execute("DELETE FROM products WHERE id=?", (product_id,))
            conn.commit()
            self._cargar_productos()
        except Exception as e:
            conn.rollback()
            QMessageBox.warning(self, "Error", f"No se pudo eliminar: {e}")
        finally:
            conn.close()
