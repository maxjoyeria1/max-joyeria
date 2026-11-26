import json

with open('new_items_report.json', 'r', encoding='utf-8') as f:
    items = json.load(f)

print(f"Total ítems no presentes en la web actual: {len(items)}")

recientes_nov = []
oro_laminado_previos = []
plata_items = []

for item in items:
    title = item.get('title', '')
    desc = item.get('body_html', '') or ''
    created = item.get('created_at', '')[:10]
    
    # Check if plata
    is_plata = 'plata' in title.lower() or 'plata' in desc.lower() or 'tp-top' in item.get('handle', '') or 'cpa-' in item.get('handle', '')
    
    v = item.get('variants', [{}])[0]
    sku = v.get('sku', '') or 'S/R'
    p_buy = float(v.get('price', 0))
    p_sell = float(v.get('compare_at_price', 0) or 0)
    if p_sell == 0:
        p_sell = p_buy * 1.35
    
    entry = {
        'sku': sku,
        'title': title,
        'created': created,
        'p_buy': p_buy,
        'p_sell': p_sell,
        'is_plata': is_plata,
        'images_count': len(item.get('images', []))
    }
    
    if is_plata:
        plata_items.append(entry)
    elif created >= '2026-11-01':
        recientes_nov.append(entry)
    else:
        oro_laminado_previos.append(entry)

print(f"\n1. NUEVOS LANZAMIENTOS EN NOVIEMBRE 2026 (ORO LAMINADO): {len(recientes_nov)}")
for r in recientes_nov:
    print(f"   [{r['created']}] Ref: {r['sku']:<18} | {r['title']:<45} | Proveedor: ${r['p_buy']:>9,.0f} | Venta: ${r['p_sell']:>9,.0f}")

print(f"\n2. OTROS PRODUCTOS EN ORO LAMINADO DISPONIBLES EN PROVEEDOR: {len(oro_laminado_previos)}")
for r in oro_laminado_previos:
    print(f"   [{r['created']}] Ref: {r['sku']:<18} | {r['title']:<45} | Proveedor: ${r['p_buy']:>9,.0f} | Venta: ${r['p_sell']:>9,.0f}")

print(f"\n3. ÍTEMS EN PLATA / OTROS METALES (Excluidos de Oro Laminado 18K): {len(plata_items)}")
for r in plata_items[:8]:
    print(f"   [{r['created']}] Ref: {r['sku']:<18} | {r['title']:<45}")
