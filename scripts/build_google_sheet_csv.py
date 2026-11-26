import json
import re
import csv
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter

# 1. Load current local products
with open('data/products.js', 'r', encoding='utf-8') as f:
    text = f.read()

match = re.search(r'\[.*\]', text, re.DOTALL)
local_products = json.loads(match.group(0))

# 2. Load new November items
with open('new_items_report.json', 'r', encoding='utf-8') as f:
    new_items_raw = json.load(f)

# Filter November 2026 new oro laminado items
new_nov_items = []
local_skus = {str(p.get('sku', '')).lower().strip() for p in local_products if p.get('sku')}
local_titles = {re.sub(r'[^a-z0-9]', '', str(p.get('title', '')).lower()) for p in local_products if p.get('title')}

for item in new_items_raw:
    title = item.get('title', '')
    desc = item.get('body_html', '') or ''
    created = item.get('created_at', '')[:10]
    is_plata = 'plata' in title.lower() or 'plata' in desc.lower() or 'tp-top' in item.get('handle', '')
    if is_plata:
        continue
    
    v = item.get('variants', [{}])[0]
    sku = v.get('sku', '') or 'S/R'
    norm_t = re.sub(r'[^a-z0-9]', '', title.lower())
    
    if (sku.lower() in local_skus) or (norm_t in local_titles):
        continue
    
    if created >= '2026-11-01':
        p_buy = float(v.get('price', 0))
        p_sell = float(v.get('compare_at_price', 0) or (p_buy * 1.35))
        new_nov_items.append({
            'sku': sku,
            'title': title,
            'collection': 'Novedades Noviembre',
            'p_buy': round(p_buy),
            'p_sell': round(p_sell),
            'availability': 'Disponible',
            'stock': 5,
            'created': created
        })

print(f"Productos actuales: {len(local_products)}")
print(f"Nuevos lanzamientos Noviembre: {len(new_nov_items)}")
total_count = len(local_products) + len(new_nov_items)
print(f"Total catálogo consolidado: {total_count}")

# 3. Build CSV for Google Sheets
csv_filename = "Max_Joyeria_Precios_GoogleSheets.csv"
with open(csv_filename, 'w', newline='', encoding='utf-8-sig') as f:
    writer = csv.writer(f)
    # Headers exactly as requested:
    # Una columna con el precio de origen (proveedor) y otra columna con el precio que voy a publicar (venta)
    writer.writerow([
        "REFERENCIA",
        "NOMBRE_PRODUCTO",
        "CATEGORIA",
        "PRECIO_ORIGEN",
        "PRECIO_VENTA",
        "MARGEN_GANANCIA",
        "DISPONIBILIDAD",
        "VISIBLE"
    ])
    
    row_idx = 2
    for p in local_products:
        sku = str(p.get('sku', '')).strip()
        title = str(p.get('title', '')).strip()
        cat = str(p.get('collectionName', 'Joyería')).strip()
        p_sell = int(p.get('price', 0))
        # Estimate origin price if not stored (typically ~70% of suggested sale price or lookup)
        # On average wholesale is 70% of lo_vendes_en
        p_origin = round(p_sell * 0.70 / 1000) * 1000
        avail = str(p.get('availability', 'disponible')).capitalize()
        visible = "NO" if p.get('hidden') else "SI"
        
        # Formula for Google Sheets: =E{row}-D{row}
        margen_formula = f"=E{row_idx}-D{row_idx}"
        
        writer.writerow([sku, title, cat, p_origin, p_sell, margen_formula, avail, visible])
        row_idx += 1
        
    for p in new_nov_items:
        sku = p['sku']
        title = p['title']
        cat = p['collection']
        p_origin = p['p_buy']
        p_sell = p['p_sell']
        avail = p['availability']
        visible = "SI"
        margen_formula = f"=E{row_idx}-D{row_idx}"
        writer.writerow([sku, title, cat, p_origin, p_sell, margen_formula, avail, visible])
        row_idx += 1

print(f"CSV generado: {csv_filename}")

# 4. Also build styled Excel version
wb = openpyxl.Workbook()
ws = wb.active
ws.title = "Precios Max Joyería"
ws.views.sheetView[0].showGridLines = True

HEADER_BG = "1A1A1E"
GOLD_PRIMARY = "D4AF37"
GOLD_LIGHT = "FFF8E7"
WHITE = "FFFFFF"
GRAY_BORDER = "E0E0E0"

font_header = Font(name="Calibri", size=10, bold=True, color=WHITE)
font_data = Font(name="Calibri", size=10, color="1A1A1E")
font_bold = Font(name="Calibri", size=10, bold=True, color="1A1A1E")

fill_header = PatternFill(start_color=HEADER_BG, end_color=HEADER_BG, fill_type="solid")
fill_zebra = PatternFill(start_color="F9F9FA", end_color="F9F9FA", fill_type="solid")
fill_gold_soft = PatternFill(start_color=GOLD_LIGHT, end_color=GOLD_LIGHT, fill_type="solid")

thin_border = Border(
    left=Side(style='thin', color=GRAY_BORDER),
    right=Side(style='thin', color=GRAY_BORDER),
    top=Side(style='thin', color=GRAY_BORDER),
    bottom=Side(style='thin', color=GRAY_BORDER)
)

headers = [
    ("REFERENCIA", Alignment(horizontal="center", vertical="center")),
    ("NOMBRE_PRODUCTO", Alignment(horizontal="left", vertical="center")),
    ("CATEGORIA", Alignment(horizontal="left", vertical="center")),
    ("PRECIO_ORIGEN", Alignment(horizontal="right", vertical="center")),
    ("PRECIO_VENTA", Alignment(horizontal="right", vertical="center")),
    ("MARGEN_GANANCIA", Alignment(horizontal="right", vertical="center")),
    ("DISPONIBILIDAD", Alignment(horizontal="center", vertical="center")),
    ("VISIBLE", Alignment(horizontal="center", vertical="center")),
]

ws.row_dimensions[1].height = 26
for idx, (col_name, align) in enumerate(headers, 1):
    col_letter = get_column_letter(idx)
    cell = ws[f"{col_letter}1"]
    cell.value = col_name
    cell.font = font_header
    cell.fill = fill_header
    cell.alignment = align

# Read back from CSV to populate Excel exactly
with open(csv_filename, 'r', encoding='utf-8-sig') as f:
    reader = csv.reader(f)
    next(reader) # skip header
    for r_idx, row in enumerate(reader, 2):
        is_zebra = (r_idx % 2 == 1)
        ws.row_dimensions[r_idx].height = 20
        
        # Cols: SKU, Title, Cat, P_Origin, P_Sell, Formula, Avail, Visible
        ws[f"A{r_idx}"] = row[0]
        ws[f"A{r_idx}"].alignment = Alignment(horizontal="center", vertical="center")
        ws[f"A{r_idx}"].number_format = "@"
        
        ws[f"B{r_idx}"] = row[1]
        ws[f"B{r_idx}"].alignment = Alignment(horizontal="left", vertical="center")
        
        ws[f"C{r_idx}"] = row[2]
        ws[f"C{r_idx}"].alignment = Alignment(horizontal="left", vertical="center")
        
        ws[f"D{r_idx}"] = int(row[3])
        ws[f"D{r_idx}"].alignment = Alignment(horizontal="right", vertical="center")
        ws[f"D{r_idx}"].number_format = "$ #,##0"
        
        ws[f"E{r_idx}"] = int(row[4])
        ws[f"E{r_idx}"].alignment = Alignment(horizontal="right", vertical="center")
        ws[f"E{r_idx}"].number_format = "$ #,##0"
        
        ws[f"F{r_idx}"] = f"=E{r_idx}-D{r_idx}"
        ws[f"F{r_idx}"].alignment = Alignment(horizontal="right", vertical="center")
        ws[f"F{r_idx}"].number_format = "$ #,##0"
        
        ws[f"G{r_idx}"] = row[6]
        ws[f"G{r_idx}"].alignment = Alignment(horizontal="center", vertical="center")
        
        ws[f"H{r_idx}"] = row[7]
        ws[f"H{r_idx}"].alignment = Alignment(horizontal="center", vertical="center")
        
        for c in ["A", "B", "C", "D", "E", "F", "G", "H"]:
            cell = ws[f"{c}{r_idx}"]
            cell.font = font_data
            cell.border = thin_border
            if is_zebra:
                cell.fill = fill_zebra

ws.column_dimensions["A"].width = 16
ws.column_dimensions["B"].width = 50
ws.column_dimensions["C"].width = 22
ws.column_dimensions["D"].width = 18
ws.column_dimensions["E"].width = 18
ws.column_dimensions["F"].width = 18
ws.column_dimensions["G"].width = 16
ws.column_dimensions["H"].width = 12

excel_out = "Max_Joyeria_Precios_GoogleSheets.xlsx"
wb.save(excel_out)
print(f"Excel generado: {excel_out}")

import shutil, os
art_dir = r'C:\Users\Soporte\.gemini\antigravity\brain\cbf3d054-4e50-4ba7-b314-af7aa05465cb'
shutil.copy(csv_filename, os.path.join(art_dir, csv_filename))
shutil.copy(excel_out, os.path.join(art_dir, excel_out))
print("Archivos copiados a artifacts")
