const fs = require('fs');
const path = require('path');

async function checkNewItems() {
  console.log('1. Loading local products from data/products.js...');
  const filePath = path.join(__dirname, '..', 'data', 'products.js');
  const fileContent = fs.readFileSync(filePath, 'utf8');
  const jsonMatch = fileContent.match(/const PRODUCTS_DATA = (\[[\s\S]*?\]);/);
  if (!jsonMatch) {
    console.error('Could not match PRODUCTS_DATA in data/products.js');
    process.exit(1);
  }
  const localProducts = JSON.parse(jsonMatch[1]);
  console.log(`Local products count: ${localProducts.length}`);

  const localSkus = new Set();
  const localTitles = new Set();
  const normalize = (s) => (s || '').toLowerCase().replace(/[^a-z0-9]/g, '');

  localProducts.forEach(p => {
    if (p.sku) localSkus.add(p.sku.toLowerCase().trim());
    if (p.title) localTitles.add(normalize(p.title));
  });

  console.log('\n2. Fetching all products from https://orolaminado18.com/products.json...');
  let shopifyProducts = [];
  let page = 1;
  while (true) {
    console.log(`Fetching page ${page}...`);
    try {
      const res = await fetch(`https://orolaminado18.com/products.json?limit=250&page=${page}`, {
        headers: {
          'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
          'Accept': 'application/json'
        }
      });
      if (!res.ok) {
        console.log(`Page ${page} returned status ${res.status}`);
        break;
      }
      const data = await res.json();
      if (!data.products || data.products.length === 0) {
        console.log(`No more products on page ${page}.`);
        break;
      }
      shopifyProducts.push(...data.products);
      console.log(`Page ${page}: got ${data.products.length} products. (Total so far: ${shopifyProducts.length})`);
      if (data.products.length < 250) break;
      page++;
      // Polite delay between pages
      await new Promise(r => setTimeout(r, 600));
    } catch (e) {
      console.error(`Error fetching page ${page}:`, e);
      break;
    }
  }

  console.log(`\nTotal products on provider site: ${shopifyProducts.length}`);

  // Analyze which ones are new
  const newItems = [];
  const existingItems = [];

  shopifyProducts.forEach(sp => {
    const sku = (sp.variants && sp.variants[0] && sp.variants[0].sku) ? sp.variants[0].sku.trim() : '';
    const normTitle = normalize(sp.title);

    const matchBySku = sku && localSkus.has(sku.toLowerCase());
    const matchByTitle = localTitles.has(normTitle);

    if (matchBySku || matchByTitle) {
      existingItems.push(sp);
    } else {
      newItems.push(sp);
    }
  });

  console.log(`\n================ RESULTADOS ================`);
  console.log(`Productos ya existentes en tu web: ${existingItems.length}`);
  console.log(`PRODUCTOS NUEVOS DETECTADOS: ${newItems.length}`);

  if (newItems.length > 0) {
    console.log(`\n--- LISTA DE PRODUCTOS NUEVOS (${newItems.length}) ---`);
    newItems.forEach((item, idx) => {
      const v = item.variants && item.variants[0] ? item.variants[0] : {};
      const sku = v.sku || 'SIN SKU';
      const precioMayorista = v.price ? parseFloat(v.price) : 0;
      const precioVentaSugerido = v.compare_at_price ? parseFloat(v.compare_at_price) : 0;
      const type = item.product_type || 'Sin categoría';
      const created = item.created_at ? item.created_at.substring(0, 10) : '';

      console.log(`${idx + 1}. [Ref: ${sku}] ${item.title}`);
      console.log(`   Tipo: ${type} | Creado: ${created} | Precio Proveedor: $${precioMayorista.toLocaleString('es-CO')} | Sugerido Venta: $${precioVentaSugerido.toLocaleString('es-CO')}`);
    });
  }

  // Also check if any new items are strictly oro laminado vs other metals (if any)
  console.log('\nDesglose de nuevos por tipo:');
  const typeCounts = {};
  newItems.forEach(i => {
    const t = i.product_type || 'Otros';
    typeCounts[t] = (typeCounts[t] || 0) + 1;
  });
  console.log(typeCounts);

  // Save report JSON for downstream use
  fs.writeFileSync(path.join(__dirname, '..', 'new_items_report.json'), JSON.stringify(newItems, null, 2), 'utf8');
  console.log('\nReporte guardado en new_items_report.json');
}

checkNewItems();
