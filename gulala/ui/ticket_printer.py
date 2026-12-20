from PyQt6.QtPrintSupport import QPrinter, QPrintDialog, QPrinterInfo
from PyQt6.QtGui import QTextDocument, QPageLayout
from PyQt6.QtWidgets import QMessageBox
from PyQt6.QtCore import QDateTime, QByteArray, QMarginsF

from database.connection import get_connection
from config import format_money


class TicketPrinter:
    """Genera y envía a imprimir los dos tickets al cobrar, usando la configuración de Ajustes."""

    def __init__(self, parent_widget):
        self.parent = parent_widget
        self.config = self._cargar_config()

    # ------------------------------------------------------------------
    def _cargar_config(self):
        conn = get_connection()
        cur = conn.cursor()
        cfg = {}
        for key in ("nombre_local", "texto_ticket_header", "texto_ticket_pie",
                    "impresora_ticket", "impresora_comanda", "logo_bytes"):
            row = cur.execute("SELECT value FROM settings WHERE key=?", (key,)).fetchone()
            cfg[key] = row["value"] if row else None
        conn.close()
        return cfg

    # ------------------------------------------------------------------
    def _nombre_local(self):
        return self.config.get("nombre_local") or "GULALA"

    def _texto_header(self):
        return self.config.get("texto_ticket_header") or "GULALA - BURRITOS Y COMBOS"

    def _texto_pie(self):
        return self.config.get("texto_ticket_pie") or "¡Gracias por su compra!"

    def _logo_html(self):
        """Devuelve una <img> con el logo embebido en base64, o cadena vacía si no hay."""
        hex_val = self.config.get("logo_bytes")
        if not hex_val:
            return ""
        try:
            b64 = QByteArray.fromHex(hex_val.encode()).toBase64().data().decode()
            return f'<img src="data:image/png;base64,{b64}" style="width:60px; height:60px; float:left; margin-right:8px;">'
        except Exception:
            return ""

    # ------------------------------------------------------------------
    def imprimir_doble(self, pedido, order_number):
        """
        Imprime dos tickets diferenciados:
        1. Ticket del cliente (comprobante de entrega)
        2. Comanda de cocina (detalle de preparación)
        """
        ok_cliente = self._imprimir_con_impresora(
            self._html_ticket_cliente(pedido, order_number),
            self.config.get("impresora_ticket") or "",
            "Ticket Cliente",
            es_html=True,
        )
        ok_cocina = self._imprimir_con_impresora(
            self._texto_comanda_cocina(pedido, order_number),
            self.config.get("impresora_comanda") or "",
            "Comanda Cocina",
            es_html=False,
        )
        return ok_cliente and ok_cocina

    # ------------------------------------------------------------------
    def _imprimir_con_impresora(self, contenido, nombre_impresora, tipo, es_html=False):
        printer = QPrinter(QPrinter.PrinterMode.HighResolution)
        if nombre_impresora:
            printer.setPrinterName(nombre_impresora)
        printer.setPageMargins(QMarginsF(8, 8, 8, 8), QPageLayout.Unit.Millimeter)

        dialog = QPrintDialog(printer, self.parent)
        if dialog.exec() != dialog.DialogCode.Accepted:
            import os
            from config import BASE_DIR
            nombre_archivo = f"respaldo_{tipo.replace(' ', '_')}_{QDateTime.currentDateTime().toString('yyyyMMdd_hhmmss')}.pdf"
            ruta = os.path.join(BASE_DIR, nombre_archivo)
            printer.setOutputFileName(ruta)
            printer.setOutputFormat(QPrinter.OutputFormat.PdfFormat)

        doc = QTextDocument()
        if es_html:
            doc.setHtml(contenido)
        else:
            doc.setPlainText(contenido)
        doc.print(printer)
        return True

    # ------------------------------------------------------------------
    def _html_ticket_cliente(self, pedido, order_number):
        logo = self._logo_html()
        lineas = []
        lineas.append("<html><body style='font-family: monospace; font-size: 12px;'>")
        lineas.append("<div style='text-align:center;'>")
        lineas.append(logo)
        lineas.append(f"<div style='font-weight:800; font-size:16px;'>{self._nombre_local()}</div>")
        lineas.append(f"<div>{self._texto_header()}</div>")
        lineas.append("<div style='font-weight:800;'>Ticket de Cliente</div>")
        lineas.append("<hr>")
        lineas.append(f"Comanda #: {order_number}<br>")
        lineas.append(f"Fecha: {QDateTime.currentDateTime().toString('dd/MM/yyyy hh:mm')}<br>")
        lineas.append(f"Cliente: {pedido['customer_name']}<br>")
        if pedido["km_delivery"] > 0:
            lineas.append(f"Delivery: {pedido['km_delivery']} km<br>")
        lineas.append("<hr>")
        lineas.append("<table border='0' cellpadding='2'>")
        lineas.append("<tr><td style='width:200px;'><b>Ítem</b></td><td style='width:40px;'><b>Qty</b></td><td style='width:80px; text-align:right;'><b>Total</b></td></tr>")
        for it in pedido["items"]:
            nombre = it["nombre"]
            if it["opcion_proteina"]:
                nombre += f" ({it['opcion_proteina']})"
            lineas.append(f"<tr><td>{nombre[:24]}</td><td>{it['qty']}</td><td style='text-align:right;'>{format_money(it['line_total'])}</td></tr>")
            if it["excluded_ingredient_names"]:
                lineas.append(f"<tr><td colspan='3' style='font-size:10px; color:#666;'>&nbsp;&nbsp;Sin: {', '.join(it['excluded_ingredient_names'])}</td></tr>")
            if it["added_ingredient_names"]:
                lineas.append(f"<tr><td colspan='3' style='font-size:10px; color:#666;'>&nbsp;&nbsp;+ {', '.join(it['added_ingredient_names'])}</td></tr>")
            if it["side_nombre"]:
                lineas.append(f"<tr><td colspan='3' style='font-size:10px; color:#666;'>&nbsp;&nbsp;Acomp: {it['side_nombre']}</td></tr>")
            if it["drink_nombre"]:
                lineas.append(f"<tr><td colspan='3' style='font-size:10px; color:#666;'>&nbsp;&nbsp;Bebida: {it['drink_nombre']}</td></tr>")
            for ex in it.get("extras", []):
                lineas.append(f"<tr><td colspan='3' style='font-size:10px; color:#666;'>&nbsp;&nbsp;Extra: {ex['nombre']}</td></tr>")
            if it["nota_cocina"]:
                lineas.append(f"<tr><td colspan='3' style='font-size:10px; color:#666;'>&nbsp;&nbsp;Nota: {it['nota_cocina']}</td></tr>")
        lineas.append("</table>")
        lineas.append("<hr>")
        lineas.append(f"<div style='text-align:right;'><b>Subtotal:</b> {format_money(pedido['subtotal'])}</div>")
        if pedido["costo_delivery"] > 0:
            lineas.append(f"<div style='text-align:right;'><b>Delivery:</b> {format_money(pedido['costo_delivery'])}</div>")
        lineas.append(f"<div style='text-align:right;'><b>TOTAL:</b> {format_money(pedido['total'])}</div>")
        lineas.append(f"<div style='text-align:right;'><b>Pago:</b> {pedido['medio_pago']}</div>")
        lineas.append("<hr>")
        lineas.append(f"<div style='text-align:center;'>{self._texto_pie()}</div>")
        lineas.append(f"<div style='text-align:center;'>{self._nombre_local()}</div>")
        lineas.append("</div></body></html>")
        return "\n".join(lineas)

    # ------------------------------------------------------------------
    def _texto_comanda_cocina(self, pedido, order_number):
        lineas = []
        ancho = 38
        lineas.append("=" * ancho)
        lineas.append(self._nombre_local().center(ancho))
        lineas.append("COMANDA DE COCINA".center(ancho))
        lineas.append("=" * ancho)
        lineas.append(f"Comanda #: {order_number}")
        lineas.append(f"Fecha: {QDateTime.currentDateTime().toString('dd/MM/yyyy hh:mm')}")
        lineas.append(f"Cliente: {pedido['customer_name']}")
        if pedido["km_delivery"] > 0:
            lineas.append(f"Delivery: {pedido['km_delivery']} km")
        if pedido["observaciones"]:
            lineas.append("-" * ancho)
            lineas.append("OBSERVACIONES:")
            lineas.append(f"  {pedido['observaciones']}")
        lineas.append("-" * ancho)
        lineas.append("DETALLE DE PREPARACIÓN:")
        lineas.append("-" * ancho)
        for it in pedido["items"]:
            nombre = it["nombre"]
            if it["opcion_proteina"]:
                nombre += f" [{it['opcion_proteina']}]"
            lineas.append(f"• {nombre} x{it['qty']}")
            if it["excluded_ingredient_names"]:
                lineas.append(f"    SIN: {', '.join(it['excluded_ingredient_names'])}")
            if it["added_ingredient_names"]:
                lineas.append(f"    AGREGAR: {', '.join(it['added_ingredient_names'])}")
            if it["side_nombre"]:
                lineas.append(f"    Acompañamiento: {it['side_nombre']}")
            if it["drink_nombre"]:
                lineas.append(f"    Bebida: {it['drink_nombre']}")
            for ex in it.get("extras", []):
                lineas.append(f"    Extra: {ex['nombre']}")
            if it["nota_cocina"]:
                lineas.append(f"    Nota: {it['nota_cocina']}")
        lineas.append("-" * ancho)
        lineas.append(f"TOTAL: ${pedido['total']:,}".replace(",", "."))
        lineas.append(f"Pago: {pedido['medio_pago']}")
        lineas.append("=" * ancho)
        lineas.append("")
        return "\n".join(lineas).replace(",", ".")
