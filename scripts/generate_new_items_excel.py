import json
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter

# Load new items report
with open('new_items_report.json', 'r', encoding='utf-8') as f:
    items = json.load(f)

with open('price_changes_report.json', 'r', encoding='utf-8') as f:
    price_changes = json.load(f)

# Categorize items
recientes_nov = []
oro_laminado_otros = []
plata_items = []

for item in items:
    title = item.get('title', '')
    desc = item.get('body_html', '') or ''
    created = item.get('created_at', '')[:10]
    is_plata = 'plata' in title.lower() or 'plata' in desc.lower() or 'tp-top' in item.get('handle', '') or 'cpa-' in item.get('handle', '')
    
    v = item.get('variants', [{}])[0]
    sku = v.get('sku', '') or 'S/R'
    p_buy = float(v.get('price', 0))
    p_sell = float(v.get('compare_at_price', 0) or (p_buy * 1.35))
    
    entry = {
        'sku': sku,
        'title': title,
        'created': created,
        'p_buy': round(p_buy),
        'p_sell': round(p_sell),
        'images': [img['src'] for img in item.get('images', [])]
    }
    
    if is_plata:
        plata_items.append(entry)
    elif created >= '2026-11-01':
        recientes_nov.append(entry)
    else:
        oro_laminado_otros.append(entry)

wb = openpyxl.Workbook()

# Styles
HEADER_BG = "1A1A1E"
GOLD_PRIMARY = "D4AF37"
GOLD_LIGHT = "FFF8E7"
WHITE = "FFFFFF"
GRAY_BORDER = "E0E0E0"
GREEN_SOFT = "ECFDF5"

font_title = Font(name="Calibri", size=15, bold=True, color="1A1A1E")
font_subtitle = Font(name="Calibri", size=10, italic=True, color="555555")
font_header = Font(name="Calibri", size=10, bold=True, color=WHITE)
font_data = Font(name="Calibri", size=10, color="1A1A1E")
font_bold = Font(name="Calibri", size=10, bold=True, color="1A1A1E")

fill_header = PatternFill(start_color=HEADER_BG, end_color=HEADER_BG, fill_type="solid")
fill_zebra = PatternFill(start_color="F9F9FA", end_color="F9F9FA", fill_type="solid")
fill_gold_soft = PatternFill(start_color=GOLD_LIGHT, end_color=GOLD_LIGHT, fill_type="solid")
fill_green_soft = PatternFill(start_color=GREEN_SOFT, end_color=GREEN_SOFT, fill_type="solid")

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

def populate_sheet(ws, title, subtitle, headers_list, data_rows, is_new_nov=False):
    ws.views.sheetView[0].showGridLines = True
    
    # Title
    ws.merge_cells(f"A1:{get_column_letter(len(headers_list))}1")
    ws["A1"] = title
    ws["A1"].font = font_title
    ws["A1"].alignment = Alignment(horizontal="left", vertical="center")
    ws.row_dimensions[1].height = 26

    # Subtitle
    ws.merge_cells(f"A2:{get_column_letter(len(headers_list))}2")
    ws["A2"] = subtitle
    ws["A2"].font = font_subtitle
    ws["A2"].alignment = Alignment(horizontal="left", vertical="center")
    ws.row_dimensions[2].height = 18

    ws.row_dimensions[3].height = 8

    # Headers
    ws.row_dimensions[4].height = 24
    for idx, (col_name, align) in enumerate(headers_list, 1):
        col_letter = get_column_letter(idx)
        cell = ws[f"{col_letter}4"]
        cell.value = col_name
        cell.font = font_header
        cell.fill = fill_header
        cell.alignment = align
        cell.border = header_border

    # Data
    curr_row = 5
    for r_idx, row_values in enumerate(data_rows):
        is_zebra = (r_idx % 2 == 1)
        for col_idx, (val, align, num_fmt) in enumerate(row_values, 1):
            col_letter = get_column_letter(col_idx)
            cell = ws[f"{col_letter}{curr_row}"]
            cell.value = val
            cell.font = font_data
            cell.alignment = align
            cell.border = thin_border
            if is_new_nov:
                cell.fill = fill_green_soft if is_zebra else PatternFill(start_color="FFFFFF", end_color="FFFFFF", fill_type="solid")
            else:
                cell.fill = fill_zebra if is_zebra else PatternFill(start_color="FFFFFF", end_color="FFFFFF", fill_type="solid")
            if num_fmt:
                cell.number_format = num_fmt

        ws.row_dimensions[curr_row].height = 20
        curr_row += 1

    # Auto widths
    for col in ws.columns:
        col_letter = get_column_letter(col[0].column)
        max_len = 0
        for cell in col:
            if cell.row in [1, 2]:
                continue
            val_s = str(cell.value or "")
            if len(val_s) > max_len:
                max_len = len(val_s)
        ws.column_dimensions[col_letter].width = max(max_len + 4, 14)

# 1. Sheet 1: Nuevos Lanzamientos Nov 2026
ws1 = wb.active
ws1.title = "Novedades Noviembre 2026"
headers_nov = [
    ("REFERENCIA (SKU)", Alignment(horizontal="center", vertical="center")),
    ("NOMBRE DEL PRODUCTO", Alignment(horizontal="left", vertical="center")),
    ("FECHA LANZAMIENTO", Alignment(horizontal="center", vertical="center")),
    ("PRECIO COSTO PROVEEDOR", Alignment(horizontal="right", vertical="center")),
    ("PRECIO SUGERIDO VENTA", Alignment(horizontal="right", vertical="center")),
    ("MARGEN ESTIMADO", Alignment(horizontal="right", vertical="center")),
]

data_nov = []
for r in recientes_nov:
    margen = r['p_sell'] - r['p_buy']
    data_nov.append([
        (r['sku'], Alignment(horizontal="center", vertical="center"), "@"),
        (r['title'], Alignment(horizontal="left", vertical="center"), None),
        (r['created'], Alignment(horizontal="center", vertical="center"), None),
        (r['p_buy'], Alignment(horizontal="right", vertical="center"), "$ #,##0"),
        (r['p_sell'], Alignment(horizontal="right", vertical="center"), "$ #,##0"),
        (margen, Alignment(horizontal="right", vertical="center"), "$ #,##0"),
    ])

populate_sheet(ws1, "✨ NUEVOS LANZAMIENTOS NOVIEMBRE 2026 • ORO LAMINADO 18K",
               f"Total {len(recientes_nov)} referencias recién añadidas al proveedor desde tu última actualización",
               headers_nov, data_nov, is_new_nov=True)

# 2. Sheet 2: Otros Ítems Disponibles en Proveedor
ws2 = wb.create_sheet(title="Otros Disponibles en Proveedor")
headers_otros = [
    ("REFERENCIA (SKU)", Alignment(horizontal="center", vertical="center")),
    ("NOMBRE DEL PRODUCTO", Alignment(horizontal="left", vertical="center")),
    ("FECHA REGISTRO", Alignment(horizontal="center", vertical="center")),
    ("PRECIO COSTO PROVEEDOR", Alignment(horizontal="right", vertical="center")),
    ("PRECIO SUGERIDO VENTA", Alignment(horizontal="right", vertical="center")),
]
data_otros = []
for r in oro_laminado_otros:
    data_otros.append([
        (r['sku'], Alignment(horizontal="center", vertical="center"), "@"),
        (r['title'], Alignment(horizontal="left", vertical="center"), None),
        (r['created'], Alignment(horizontal="center", vertical="center"), None),
        (r['p_buy'], Alignment(horizontal="right", vertical="center"), "$ #,##0"),
        (r['p_sell'], Alignment(horizontal="right", vertical="center"), "$ #,##0"),
    ])

populate_sheet(ws2, "📦 OTROS PRODUCTOS ORO LAMINADO EN PROVEEDOR (No presentes en web)",
               f"Total {len(oro_laminado_otros)} productos en oro laminado que puedes incorporar al catálogo",
               headers_otros, data_otros)

# 3. Sheet 3: Cambios de Precios
ws3 = wb.create_sheet(title="Cambios de Precios Proveedor")
headers_precios = [
    ("REFERENCIA", Alignment(horizontal="center", vertical="center")),
    ("NOMBRE DEL PRODUCTO", Alignment(horizontal="left", vertical="center")),
    ("PRECIO ACTUAL EN WEB", Alignment(horizontal="right", vertical="center")),
    ("NUEVO PRECIO SUGERIDO", Alignment(horizontal="right", vertical="center")),
    ("DIFERENCIA", Alignment(horizontal="right", vertical="center")),
]
data_precios = []
for p in price_changes:
    data_precios.append([
        (p['sku'], Alignment(horizontal="center", vertical="center"), "@"),
        (p['title'], Alignment(horizontal="left", vertical="center"), None),
        (p['localPrice'], Alignment(horizontal="right", vertical="center"), "$ #,##0"),
        (p['remotePrice'], Alignment(horizontal="right", vertical="center"), "$ #,##0"),
        (p['diff'], Alignment(horizontal="right", vertical="center"), "+$ #,##0"),
    ])

populate_sheet(ws3, "🔄 AJUSTES DE PRECIOS DETECTADOS EN PROVEEDOR",
               f"Total {len(price_changes)} productos de tu web que tienen nuevo precio sugerido en el proveedor",
               headers_precios, data_precios)

output_excel = "Max_Joyeria_Novedades_Noviembre_2026.xlsx"
wb.save(output_excel)
print(f"Excel de Novedades generado con éxito: {output_excel}")

import shutil, os
art_dir = r'C:\Users\Soporte\.gemini\antigravity\brain\cbf3d054-4e50-4ba7-b314-af7aa05465cb'
shutil.copy(output_excel, os.path.join(art_dir, output_excel))
print(f"Copiado a {art_dir}")
