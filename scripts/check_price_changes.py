import json
import re

with open('data/products.js', 'r', encoding='utf-8') as f:
    text = f.read()

match = re.search(r'\[.*\]', text, re.DOTALL)
local_products = json.loads(match.group(0))

with open('new_items_report.json', 'r', encoding='utf-8') as f:
    new_items_all = json.load(f)

# Load full shopify products
# In check_new_items.js we fetched them, let's write a quick script to compare existing
