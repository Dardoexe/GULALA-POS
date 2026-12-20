from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QFormLayout, QLineEdit, QDoubleSpinBox,
    QDialogButtonBox, QMessageBox, QSpinBox
)


class ManualItemDialog(QDialog):
    """Diálogo para agregar un ítem manual al vuelo (nombre y precio)."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Ítem manual al vuelo")
        self.setMinimumWidth(400)
        self.setModal(True)

        layout = QVBoxLayout(self)
        form = QFormLayout()
        form.setFieldGrowthPolicy(QFormLayout.FieldGrowthPolicy.ExpandingFieldsGrow)

        self.edit_nombre = QLineEdit()
        self.edit_nombre.setPlaceholderText("Ej: Porción extra de papas")
        self.edit_precio = QDoubleSpinBox()
        self.edit_precio.setRange(0, 999999)
        self.edit_precio.setDecimals(0)
        self.edit_precio.setPrefix("$ ")
        self.spin_qty = QSpinBox()
        self.spin_qty.setRange(1, 99)
        self.spin_qty.setValue(1)
        self.edit_nota = QLineEdit()
        self.edit_nota.setPlaceholderText("Nota opcional para cocina...")

        form.addRow("Nombre del producto *:", self.edit_nombre)
        form.addRow("Precio unitario ($):", self.edit_precio)
        form.addRow("Cantidad:", self.spin_qty)
        form.addRow("Nota de cocina:", self.edit_nota)

        layout.addLayout(form)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.button(QDialogButtonBox.StandardButton.Ok).setText("Agregar")
        buttons.button(QDialogButtonBox.StandardButton.Cancel).setText("Cancelar")
        buttons.button(QDialogButtonBox.StandardButton.Ok).setStyleSheet("""
            QPushButton {
                background: #EA580C;
                color: #fff;
                font-weight: 700;
                padding: 8px 16px;
                border-radius: 6px;
                min-width: 100px;
            }
            QPushButton:hover { background: #C2410C; }
        """)
        buttons.accepted.connect(self._accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def _accept(self):
        nombre = self.edit_nombre.text().strip()
        if not nombre:
            QMessageBox.warning(self, "Error", "El nombre es obligatorio.")
            return
        precio = int(self.edit_precio.value())
        qty = self.spin_qty.value()
        nota = self.edit_nota.text().strip()

        self.result_data = {
            "product_id": None,
            "nombre": nombre,
            "precio_unitario": precio,
            "qty": qty,
            "es_manual": 1,
            "opcion_proteina": None,
            "excluded_ingredient_ids": [],
            "excluded_ingredient_names": [],
            "added_ingredient_ids": [],
            "added_ingredient_names": [],
            "side_id": -1,
            "side_nombre": None,
            "drink_id": -1,
            "drink_nombre": None,
            "drink_precio": 0,
            "nota_cocina": nota,
            "line_total": precio * qty,
            "tipo": "manual",
        }
        self.accept()
