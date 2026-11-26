import json
import re
import os
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter

# 1. Load products from data/products.js
with open('data/products.js', 'r', encoding='utf-8') as f:
    text = f.read()

match = re.search(r'\[.*\]', text, re.DOTALL)
if not match:
    raise ValueError("No se pudo encontrar el array de productos en products.js")

products = json.loads(match.group(0))
print(f"Total productos cargados: {len(products)}")

# 2. Create Workbook
wb = openpyxl.Workbook()

# Sheet 1: Catálogo Completo
ws = wb.active
ws.title = "Catálogo Max Joyería"
ws.views.sheetView[0].showGridLines = True

# Paleta de Colores Max Joyería
GOLD_DARK = "B8860B"
GOLD_PRIMARY = "D4AF37"
GOLD_LIGHT = "FFF8E7"
HEADER_BG = "1A1A1E"
WHITE = "FFFFFF"
GRAY_LIGHT = "F9F9FA"
GRAY_BORDER = "E0E0E0"

font_title = Font(name="Calibri", size=16, bold=True, color="1A1A1E")
font_subtitle = Font(name="Calibri", size=11, italic=True, color="555555")
font_header = Font(name="Calibri", size=11, bold=True, color=WHITE)
font_data = Font(name="Calibri", size=11, color="1A1A1E")
font_bold = Font(name="Calibri", size=11, bold=True, color="1A1A1E")

fill_header = PatternFill(start_color=HEADER_BG, end_color=HEADER_BG, fill_type="solid")
fill_zebra = PatternFill(start_color="F7F6F2", end_color="F7F6F2", fill_type="solid")
fill_gold_soft = PatternFill(start_color=GOLD_LIGHT, end_color=GOLD_LIGHT, fill_type="solid")

thin_border = Border(
    left=Side(style='thin', color=GRAY_BORDER),
    right=Side(style='thin', color=GRAY_BORDER),
    top=Side(style='thin', color=GRAY_BORDER),
    bottom=Side(style='thin', color=GRAY_BORDER)
)

header_border = Border(
    left=Side(style='thin', color="333338"),
    right=Side(style='thin', color="333338"),
    top=Side(style='medium', color=GOLD_PRIMARY),
    bottom=Side(style='medium', color=GOLD_PRIMARY)
)

# Title Block
ws.merge_cells("A1:F1")
ws["A1"] = "MAX JOYERÍA • CATÁLOGO OFICIAL Y LISTA DE PRECIOS"
ws["A1"].font = font_title
ws["A1"].alignment = Alignment(horizontal="left", vertical="center")
ws.row_dimensions[1].height = 28

ws.merge_cells("A2:F2")
ws["A2"] = f"Oro Laminado 18K • Total referencias registradas: {len(products)} joyas • WhatsApp Directo: 318 817 8457"
ws["A2"].font = font_subtitle
ws["A2"].alignment = Alignment(horizontal="left", vertical="center")
ws.row_dimensions[2].height = 20

ws.row_dimensions[3].height = 10 # Spacer row

# Headers
headers = [
    ("A4", "REFERENCIA", Alignment(horizontal="center", vertical="center")),
    ("B4", "NOMBRE DEL PRODUCTO", Alignment(horizontal="left", vertical="center")),
    ("C4", "PRECIO (COP)", Alignment(horizontal="right", vertical="center")),
    ("D4", "CATEGORÍA", Alignment(horizontal="left", vertical="center")),
    ("E4", "DISPONIBILIDAD", Alignment(horizontal="center", vertical="center")),
    ("F4", "STOCK", Alignment(horizontal="center", vertical="center"))
]

ws.row_dimensions[4].height = 26

for cell_ref, text_header, align in headers:
    cell = ws[cell_ref]
    cell.value = text_header
    cell.font = font_header
    cell.fill = fill_header
    cell.alignment = align
    cell.border = header_border

# Data Rows
current_row = 5
for idx, p in enumerate(products):
    sku = str(p.get("sku", "")).strip()
    title = str(p.get("title", "")).strip()
    price = int(p.get("price", 0))
    collection = str(p.get("collectionName", "Joyería")).strip()
    availability = str(p.get("availability", "disponible")).capitalize()
    stock = int(p.get("stock", 0))

    row_cells = [
        ("A", sku, Alignment(horizontal="center", vertical="center"), "@"),
        ("B", title, Alignment(horizontal="left", vertical="center"), None),
        ("C", price, Alignment(horizontal="right", vertical="center"), "$ #,##0"),
        ("D", collection, Alignment(horizontal="left", vertical="center"), None),
        ("E", availability, Alignment(horizontal="center", vertical="center"), None),
        ("F", stock, Alignment(horizontal="center", vertical="center"), "#,##0")
    ]

    is_zebra = (idx % 2 == 1)

    for col_letter, val, align, num_format in row_cells:
        cell = ws[f"{col_letter}{current_row}"]
        cell.value = val
        cell.font = font_data
        cell.alignment = align
        cell.border = thin_border
        if is_zebra:
            cell.fill = fill_zebra
        if num_format:
            cell.number_format = num_format

    ws.row_dimensions[current_row].height = 21
    current_row += 1

# Total / Summary Row at the bottom
total_row = current_row
ws.row_dimensions[total_row].height = 24
ws[f"A{total_row}"] = "TOTALES"
ws[f"A{total_row}"].font = font_bold
ws[f"A{total_row}"].alignment = Alignment(horizontal="center", vertical="center")
ws[f"A{total_row}"].fill = fill_gold_soft
ws[f"A{total_row}"].border = header_border

ws[f"B{total_row}"] = f"{len(products)} Referencias Únicas"
ws[f"B{total_row}"].font = font_bold
ws[f"B{total_row}"].alignment = Alignment(horizontal="left", vertical="center")
ws[f"B{total_row}"].fill = fill_gold_soft
ws[f"B{total_row}"].border = header_border

ws[f"C{total_row}"] = f"=AVERAGE(C5:C{total_row-1})"
ws[f"C{total_row}"].font = font_bold
ws[f"C{total_row}"].alignment = Alignment(horizontal="right", vertical="center")
ws[f"C{total_row}"].number_format = "$ #,##0"
ws[f"C{total_row}"].fill = fill_gold_soft
ws[f"C{total_row}"].border = header_border

ws[f"D{total_row}"] = "Promedio"
ws[f"D{total_row}"].font = Font(name="Calibri", size=9, italic=True)
ws[f"D{total_row}"].alignment = Alignment(horizontal="left", vertical="center")
ws[f"D{total_row}"].fill = fill_gold_soft
ws[f"D{total_row}"].border = header_border

ws[f"E{total_row}"] = "Stock Total"
ws[f"E{total_row}"].font = font_bold
ws[f"E{total_row}"].alignment = Alignment(horizontal="center", vertical="center")
ws[f"E{total_row}"].fill = fill_gold_soft
ws[f"E{total_row}"].border = header_border

ws[f"F{total_row}"] = f"=SUM(F5:F{total_row-1})"
ws[f"F{total_row}"].font = font_bold
ws[f"F{total_row}"].alignment = Alignment(horizontal="center", vertical="center")
ws[f"F{total_row}"].number_format = "#,##0"
ws[f"F{total_row}"].fill = fill_gold_soft
ws[f"F{total_row}"].border = header_border

# Auto-fit Column Widths with padding
for col in ws.columns:
    col_letter = get_column_letter(col[0].column)
    max_len = 0
    for cell in col:
        # Avoid checking row 1 and 2 (merged title) for length
        if cell.row in [1, 2]:
            continue
        val_str = str(cell.value or "")
        if len(val_str) > max_len:
            max_len = len(val_str)
    ws.column_dimensions[col_letter].width = max(max_len + 4, 12)

# Specific optimal column widths
ws.column_dimensions["A"].width = 16  # Referencia
ws.column_dimensions["B"].width = 54  # Nombre del Producto
ws.column_dimensions["C"].width = 18  # Precio
ws.column_dimensions["D"].width = 24  # Categoría
ws.column_dimensions["E"].width = 18  # Disponibilidad
ws.column_dimensions["F"].width = 14  # Stock

# Sheet 2: Resumen por Categoría
ws_resumen = wb.create_sheet(title="Resumen por Categoría")
ws_resumen.views.sheetView[0].showGridLines = True

ws_resumen.merge_cells("A1:D1")
ws_resumen["A1"] = "MAX JOYERÍA • RESUMEN POR CATEGORÍA"
ws_resumen["A1"].font = font_title
ws_resumen["A1"].alignment = Alignment(horizontal="left", vertical="center")
ws_resumen.row_dimensions[1].height = 28

ws_resumen.row_dimensions[2].height = 10

resumen_headers = [
    ("A3", "CATEGORÍA", Alignment(horizontal="left", vertical="center")),
    ("B3", "CANTIDAD JOYAS", Alignment(horizontal="center", vertical="center")),
    ("C3", "PRECIO PROMEDIO", Alignment(horizontal="right", vertical="center")),
    ("D3", "RANGO DE PRECIOS", Alignment(horizontal="center", vertical="center"))
]
ws_resumen.row_dimensions[3].height = 24

for cell_ref, text_header, align in resumen_headers:
    cell = ws_resumen[cell_ref]
    cell.value = text_header
    cell.font = font_header
    cell.fill = fill_header
    cell.alignment = align
    cell.border = header_border

# Group by category
categories = {}
for p in products:
    cat = p.get("collectionName", "Otras Joyas")
    if cat not in categories:
        categories[cat] = []
    categories[cat].append(p)

r_row = 4
for idx, (cat_name, items) in enumerate(sorted(categories.items())):
    prices = [int(i.get("price", 0)) for i in items if i.get("price", 0) > 0]
    count = len(items)
    avg_price = sum(prices) / len(prices) if prices else 0
    min_p = min(prices) if prices else 0
    max_p = max(prices) if prices else 0

    is_zebra = (idx % 2 == 1)

    r_cells = [
        ("A", cat_name, Alignment(horizontal="left", vertical="center"), None),
        ("B", count, Alignment(horizontal="center", vertical="center"), "#,##0"),
        ("C", round(avg_price), Alignment(horizontal="right", vertical="center"), "$ #,##0"),
        ("D", f"${min_p:,.0f} - ${max_p:,.0f}".replace(",", "."), Alignment(horizontal="center", vertical="center"), None)
    ]

    for col_l, val, align, num_fmt in r_cells:
        c = ws_resumen[f"{col_l}{r_row}"]
        c.value = val
        c.font = font_data
        c.alignment = align
        c.border = thin_border
        if is_zebra:
            c.fill = fill_zebra
        if num_fmt:
            c.number_format = num_fmt

    ws_resumen.row_dimensions[r_row].height = 20
    r_row += 1

# Total row in Resumen
ws_resumen[f"A{r_row}"] = "TOTAL GENERAL"
ws_resumen[f"A{r_row}"].font = font_bold
ws_resumen[f"A{r_row}"].fill = fill_gold_soft
ws_resumen[f"A{r_row}"].border = header_border

ws_resumen[f"B{r_row}"] = f"=SUM(B4:B{r_row-1})"
ws_resumen[f"B{r_row}"].font = font_bold
ws_resumen[f"B{r_row}"].alignment = Alignment(horizontal="center", vertical="center")
ws_resumen[f"B{r_row}"].number_format = "#,##0"
ws_resumen[f"B{r_row}"].fill = fill_gold_soft
ws_resumen[f"B{r_row}"].border = header_border

ws_resumen[f"C{r_row}"] = f"=AVERAGE(C4:C{r_row-1})"
ws_resumen[f"C{r_row}"].font = font_bold
ws_resumen[f"C{r_row}"].alignment = Alignment(horizontal="right", vertical="center")
ws_resumen[f"C{r_row}"].number_format = "$ #,##0"
ws_resumen[f"C{r_row}"].fill = fill_gold_soft
ws_resumen[f"C{r_row}"].border = header_border

ws_resumen[f"D{r_row}"] = ""
ws_resumen[f"D{r_row}"].fill = fill_gold_soft
ws_resumen[f"D{r_row}"].border = header_border
ws_resumen.row_dimensions[r_row].height = 22

ws_resumen.column_dimensions["A"].width = 28
ws_resumen.column_dimensions["B"].width = 18
ws_resumen.column_dimensions["C"].width = 20
ws_resumen.column_dimensions["D"].width = 28

# Save Excel files
excel_filename = "Max_Joyeria_Catalogo_Precios.xlsx"
wb.save(excel_filename)
print(f"Archivo Excel generado con éxito: {excel_filename}")

# Also generate a clean CSV version
import csv
csv_filename = "Max_Joyeria_Catalogo_Precios.csv"
with open(csv_filename, "w", newline="", encoding="utf-8-sig") as csvfile:
    writer = csv.writer(csvfile, delimiter=";")
    writer.writerow(["REFERENCIA", "NOMBRE DEL PRODUCTO", "PRECIO (COP)", "CATEGORÍA", "DISPONIBILIDAD", "STOCK"])
    for p in products:
        writer.writerow([
            p.get("sku", ""),
            p.get("title", ""),
            p.get("price", 0),
            p.get("collectionName", ""),
            p.get("availability", ""),
            p.get("stock", 0)
        ])
print(f"Archivo CSV generado con éxito: {csv_filename}")
