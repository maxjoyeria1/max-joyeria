with open('server.py', 'r', encoding='utf-8') as f:
    text = f.read()

# 1. Add route to do_POST
old_route = "elif self.path == '/api/bulk-price':\n            self.handle_bulk_price()"
new_route = "elif self.path == '/api/bulk-price':\n            self.handle_bulk_price()\n        elif self.path == '/api/sync-supplier':\n            self.handle_sync_supplier()"

if old_route in text:
    text = text.replace(old_route, new_route)
    print("Added /api/sync-supplier route to do_POST")
else:
    print("Route could not be replaced exactly, checking...")

# 2. Add handle_sync_supplier
handler_code = '''
    def handle_sync_supplier(self):
        try:
            import urllib.request
            all_shopify = []
            for page in [1, 2, 3]:
                url = f"https://orolaminado18.com/products.json?limit=250&page={page}"
                req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'})
                try:
                    with urllib.request.urlopen(req, timeout=12) as resp:
                        data = json.loads(resp.read().decode('utf-8'))
                        prods = data.get('products', [])
                        if not prods:
                            break
                        all_shopify.extend(prods)
                        if len(prods) < 250:
                            break
                except Exception as e:
                    break

            # Compare with local
            with open(PRODUCTS_FILE, 'r', encoding='utf-8') as f:
                content = f.read()
            match = re.search(r'const PRODUCTS_DATA\s*=\s*(\[[\s\S]*?\]);', content)
            local_prods = json.loads(match.group(1)) if match else []

            local_skus = {str(p.get('sku', '')).lower().strip() for p in local_prods if p.get('sku')}
            local_titles = {re.sub(r'[^a-z0-9]', '', str(p.get('title', '')).lower()) for p in local_prods if p.get('title')}

            new_found = []
            price_changes = []

            for sp in all_shopify:
                title = sp.get('title', '')
                if 'plata' in title.lower():
                    continue
                v = sp.get('variants', [{}])[0]
                sku = (v.get('sku', '') or '').strip()
                norm_t = re.sub(r'[^a-z0-9]', '', title.lower())
                p_buy = float(v.get('price', 0))
                p_sell = float(v.get('compare_at_price', 0) or (p_buy * 1.35))

                if (sku and sku.lower() in local_skus) or (norm_t in local_titles):
                    pass
                else:
                    new_found.append({
                        'sku': sku if sku else 'S/R',
                        'title': title,
                        'p_buy': round(p_buy),
                        'p_sell': round(p_sell),
                        'image': sp.get('images', [{}])[0].get('src', '') if sp.get('images') else '',
                        'created': sp.get('created_at', '')[:10]
                    })

            self.send_json_response({
                'ok': True,
                'total': len(all_shopify),
                'newCount': len(new_found),
                'newItems': new_found,
                'priceChanges': price_changes
            })
        except Exception as e:
            self.send_json_response({'ok': False, 'error': str(e)}, status=500)
'''

idx_insert = text.rfind('def ')
if idx_insert != -1:
    end_of_class = text.find('\nclass ', idx_insert)
    if end_of_class == -1:
        end_of_class = text.find('\ndef run_server', idx_insert)
    if end_of_class != -1:
        text = text[:end_of_class] + handler_code + text[end_of_class:]
        print("Inserted handle_sync_supplier in server.py")

with open('server.py', 'w', encoding='utf-8') as f:
    f.write(text)

print("Updated server.py successfully")
