from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QFormLayout, QLabel, QLineEdit,
    QSpinBox, QDoubleSpinBox, QCheckBox, QComboBox, QPushButton,
    QScrollArea, QWidget, QGridLayout, QMessageBox, QTextEdit,
    QDialogButtonBox
)
from PyQt6.QtCore import Qt

from database.connection import get_connection


class ProductDialog(QDialog):
    """Ventana modal para crear o editar un producto con su receta de ingredientes."""

    def __init__(self, parent=None, product_id=None):
        super().__init__(parent)
        self.product_id = product_id
        self.setWindowTitle("Nuevo producto" if product_id is None else "Editar producto")
        self.setMinimumWidth(600)
        self.setModal(True)

        layout = QVBoxLayout(self)

        # Área scrollable para el formulario
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        form_widget = QWidget()
        form = QFormLayout(form_widget)
        form.setFieldGrowthPolicy(QFormLayout.FieldGrowthPolicy.ExpandingFieldsGrow)

        # ----- Campos principales -----
        self.edit_nombre = QLineEdit()
        self.combo_categoria = QComboBox()
        self.edit_precio_papas = QDoubleSpinBox()
        self.edit_precio_nachos = QDoubleSpinBox()
        self.spin_puntos = QSpinBox()
        self.edit_descripcion = QTextEdit()
        self.edit_descripcion.setMaximumHeight(60)
        self.check_activo = QCheckBox("Activo en menú")
        self.check_activo.setChecked(True)
        self.check_proteina = QCheckBox("Tiene opción de proteína (carne / pollo / mixto / vegetariano)")

        self.edit_precio_papas.setRange(0, 999999)
        self.edit_precio_papas.setDecimals(0)
        self.edit_precio_nachos.setRange(0, 999999)
        self.edit_precio_nachos.setDecimals(0)
        self.spin_puntos.setRange(0, 9999)
        self.spin_puntos.setValue(10)

        # Cargar categorías
        conn = get_connection()
        cur = conn.cursor()
        cats = cur.execute("SELECT id, nombre FROM categories ORDER BY nombre").fetchall()
        for c in cats:
            self.combo_categoria.addItem(c["nombre"], c["id"])

        # ----- Sección receta / ingredientes -----
        receta_label = QLabel("Receta / Ingredientes (estos serán los checks premarcados en la tarjeta de venta)")
        receta_label.setStyleSheet("font-weight: 600; margin-top: 12px;")
        form.addRow(receta_label)

        self.ingredientes = cur.execute("SELECT id, nombre FROM ingredients ORDER BY nombre").fetchall()
        self.ing_checkboxes = {}

        self.ing_grid = QGridLayout()
        self.ing_grid.setSpacing(8)
        for i, ing in enumerate(self.ingredientes):
            cb = QCheckBox(ing["nombre"])
            self.ing_checkboxes[ing["id"]] = cb
            row = i // 3
            col = i % 3
            self.ing_grid.addWidget(cb, row, col)

        form.addRow(self.ing_grid)

        # Input para crear ingrediente nuevo
        new_ing_layout = QHBoxLayout()
        self.edit_new_ing = QLineEdit()
        self.edit_new_ing.setPlaceholderText("Nombre del nuevo ingrediente...")
        btn_add_ing = QPushButton("+ Agregar ingrediente")
        btn_add_ing.setStyleSheet("""
            QPushButton {
                background: #EA580C;
                color: #fff;
                font-weight: 600;
                padding: 6px 12px;
                border-radius: 4px;
            }
            QPushButton:hover { background: #C2410C; }
        """)
        btn_add_ing.clicked.connect(self._add_new_ingredient)
        new_ing_layout.addWidget(self.edit_new_ing)
        new_ing_layout.addWidget(btn_add_ing)
        form.addRow("Nuevo ingrediente:", new_ing_layout)

        conn.close()

        # Orden de campos en el formulario
        form.addRow("Nombre *:", self.edit_nombre)
        form.addRow("Categoría *:", self.combo_categoria)
        form.addRow("Precio con papas ($):", self.edit_precio_papas)
        form.addRow("Precio con nachos ($):", self.edit_precio_nachos)
        form.addRow("Puntos:", self.spin_puntos)
        form.addRow("Descripción:", self.edit_descripcion)
        form.addRow("", self.check_activo)
        form.addRow("", self.check_proteina)

        scroll.setWidget(form_widget)
        layout.addWidget(scroll)

        # Botones aceptar / cancelar
        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Save | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.button(QDialogButtonBox.StandardButton.Save).setText("Guardar")
        buttons.button(QDialogButtonBox.StandardButton.Cancel).setText("Cancelar")
        buttons.accepted.connect(self._save)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

        # Cargar si es edición
        if product_id:
            self._load_product()

    # ------------------------------------------------------------------
    def _add_new_ingredient(self):
        nombre = self.edit_new_ing.text().strip()
        if not nombre:
            return
        conn = get_connection()
        cur = conn.cursor()
        try:
            cur.execute("INSERT INTO ingredients (nombre) VALUES (?)", (nombre,))
            ing_id = cur.lastrowid
            conn.commit()

            cb = QCheckBox(nombre)
            cb.setChecked(True)
            row = len(self.ingredientes) // 3
            col = len(self.ingredientes) % 3
            self.ing_grid.addWidget(cb, row, col)
            self.ingredientes.append({"id": ing_id, "nombre": nombre})
            self.ing_checkboxes[ing_id] = cb
            self.edit_new_ing.clear()
        except Exception as e:
            conn.rollback()
            QMessageBox.warning(self, "Error", f"No se pudo crear el ingrediente: {e}")
        finally:
            conn.close()

    def _load_product(self):
        conn = get_connection()
        cur = conn.cursor()
        p = cur.execute("SELECT * FROM products WHERE id=?", (self.product_id,)).fetchone()
        if not p:
            conn.close()
            return

        self.edit_nombre.setText(p["nombre"] or "")
        idx = self.combo_categoria.findData(p["category_id"])
        if idx >= 0:
            self.combo_categoria.setCurrentIndex(idx)
        self.edit_precio_papas.setValue(p["precio_con_papas"] or 0)
        self.edit_precio_nachos.setValue(p["precio_con_nachos"] or 0)
        self.spin_puntos.setValue(p["puntos"] or 0)
        self.edit_descripcion.setText(p["descripcion"] or "")
        self.check_activo.setChecked(bool(p["activo"]))
        self.check_proteina.setChecked(bool(p["tiene_opcion_proteina"]))

        # Ingredientes de la receta
        rec_ings = cur.execute(
            "SELECT ingredient_id FROM product_ingredients WHERE product_id=?", (self.product_id,)
        ).fetchall()
        rec_ids = {r["ingredient_id"] for r in rec_ings}
        for ing_id, cb in self.ing_checkboxes.items():
            cb.setChecked(ing_id in rec_ids)

        conn.close()

    # ------------------------------------------------------------------
    def _save(self):
        nombre = self.edit_nombre.text().strip()
        if not nombre:
            QMessageBox.warning(self, "Error", "El nombre es obligatorio.")
            return

        cat_id = self.combo_categoria.currentData()
        precio_papas = int(self.edit_precio_papas.value())
        precio_nachos = int(self.edit_precio_nachos.value())
        puntos = self.spin_puntos.value()
        descripcion = self.edit_descripcion.toPlainText().strip()
        activo = 1 if self.check_activo.isChecked() else 0
        proteina = 1 if self.check_proteina.isChecked() else 0

        conn = get_connection()
        cur = conn.cursor()
        try:
            if self.product_id:
                cur.execute(
                    """
                    UPDATE products
                    SET nombre=?, category_id=?, precio_con_papas=?, precio_con_nachos=?,
                        puntos=?, descripcion=?, activo=?, tiene_opcion_proteina=?
                    WHERE id=?
                    """,
                    (nombre, cat_id, precio_papas, precio_nachos, puntos,
                     descripcion, activo, proteina, self.product_id),
                )
                cur.execute("DELETE FROM product_ingredients WHERE product_id=?", (self.product_id,))
            else:
                cur.execute(
                    """
                    INSERT INTO products
                        (nombre, category_id, precio_con_papas, precio_con_nachos, puntos,
                         descripcion, activo, tiene_opcion_proteina)
                    VALUES (?,?,?,?,?,?,?,?)
                    """,
                    (nombre, cat_id, precio_papas, precio_nachos, puntos,
                     descripcion, activo, proteina),
                )
                self.product_id = cur.lastrowid

            # Guardar receta (ingredientes seleccionados)
            for ing_id, cb in self.ing_checkboxes.items():
                if cb.isChecked():
                    cur.execute(
                        "INSERT OR IGNORE INTO product_ingredients (product_id, ingredient_id) VALUES (?,?)",
                        (self.product_id, ing_id),
                    )

            conn.commit()
            self.accept()
        except Exception as e:
            conn.rollback()
            QMessageBox.warning(self, "Error", f"No se pudo guardar el producto: {e}")
        finally:
            conn.close()
