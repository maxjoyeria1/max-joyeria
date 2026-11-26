const fs = require('fs');
const path = require('path');

async function compareFullCatalog() {
  const filePath = path.join(__dirname, '..', 'data', 'products.js');
  const fileContent = fs.readFileSync(filePath, 'utf8');
  const jsonMatch = fileContent.match(/const PRODUCTS_DATA = (\[[\s\S]*?\]);/);
  const localProducts = JSON.parse(jsonMatch[1]);

  console.log('Fetching remote products...');
  let shopifyProducts = [];
  for (let page of [1, 2, 3]) {
    try {
      const res = await fetch(`https://orolaminado18.com/products.json?limit=250&page=${page}`, {
        headers: {
          'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko)',
          'Accept': 'application/json'
        }
      });
      if (!res.ok) break;
      const data = await res.json();
      if (!data.products || data.products.length === 0) break;
      shopifyProducts.push(...data.products);
      if (data.products.length < 250) break;
      await new Promise(r => setTimeout(r, 500));
    } catch (e) {
      break;
    }
  }

  const bySku = new Map();
  const normalize = (s) => (s || '').toLowerCase().replace(/[^a-z0-9]/g, '');
  const byTitle = new Map();

  shopifyProducts.forEach(sp => {
    const sku = (sp.variants && sp.variants[0] && sp.variants[0].sku) ? sp.variants[0].sku.trim() : '';
    if (sku) bySku.set(sku.toLowerCase(), sp);
    byTitle.set(normalize(sp.title), sp);
  });

  // Check price discrepancies on existing products
  const priceChanges = [];
  localProducts.forEach(lp => {
    let match = null;
    if (lp.sku && bySku.has(lp.sku.toLowerCase().trim())) {
      match = bySku.get(lp.sku.toLowerCase().trim());
    } else if (byTitle.has(normalize(lp.title))) {
      match = byTitle.get(normalize(lp.title));
    }

    if (match && match.variants && match.variants[0]) {
      const v = match.variants[0];
      const remoteSuggested = v.compare_at_price ? Math.round(parseFloat(v.compare_at_price)) : 0;
      if (remoteSuggested > 0 && remoteSuggested !== lp.price) {
        priceChanges.push({
          sku: lp.sku,
          title: lp.title,
          localPrice: lp.price,
          remotePrice: remoteSuggested,
          diff: remoteSuggested - lp.price
        });
      }
    }
  });

  console.log(`\nProductos existentes con diferencia de precio sugerido: ${priceChanges.length}`);
  if (priceChanges.length > 0) {
    console.log('Muestra de diferencias de precio:');
    priceChanges.slice(0, 10).forEach(p => {
      console.log(`- Ref: ${p.sku} | ${p.title.substring(0, 30)} | Web: $${p.localPrice.toLocaleString('es-CO')} -> Proveedor Sugiere: $${p.remotePrice.toLocaleString('es-CO')}`);
    });
  }

  fs.writeFileSync(path.join(__dirname, '..', 'price_changes_report.json'), JSON.stringify(priceChanges, null, 2), 'utf8');
}

compareFullCatalog();
