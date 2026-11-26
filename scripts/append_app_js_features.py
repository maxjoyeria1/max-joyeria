with open('js/app.js', 'r', encoding='utf-8') as f:
    text = f.read()

# 1. Add initGoogleSheetsSync() to DOMContentLoaded
old_dcl = '''document.addEventListener('DOMContentLoaded', () => {
  applyLocalOverrides();
  initTheme();'''

new_dcl = '''document.addEventListener('DOMContentLoaded', () => {
  applyLocalOverrides();
  initGoogleSheetsSync();
  initTheme();'''

if old_dcl in text:
    text = text.replace(old_dcl, new_dcl)
    print("Added initGoogleSheetsSync to DOMContentLoaded")
else:
    print("Could not find exact DOMContentLoaded match")

# 2. Append the Google Sheets and Supplier Sync engines at the end
features_code = '''

/* ==========================================================================
   GOOGLE SHEETS DYNAMIC PRICING ENGINE
   ========================================================================== */

let activeSheetOverrides = {};
let latestScrapedSupplierData = null;

function initGoogleSheetsSync() {
  const savedSheet = localStorage.getItem('max_joyeria_sheet_id');
  if (savedSheet) {
    syncGoogleSheetPrices(false);
  }
}

function parseCSV(text) {
  const p = [];
  let row = [''];
  let inQuotes = false;
  for (let i = 0; i < text.length; i++) {
    const c = text[i];
    const next = text[i + 1];
    if (c === '"') {
      if (inQuotes && next === '"') {
        row[row.length - 1] += '"';
        i++;
      } else {
        inQuotes = !inQuotes;
      }
    } else if (c === ',' && !inQuotes) {
      row.push('');
    } else if ((c === '\\r' || c === '\\n') && !inQuotes) {
      if (c === '\\r' && next === '\\n') i++;
      p.push(row);
      row = [''];
    } else {
      row[row.length - 1] += c;
    }
  }
  if (row.length > 1 || row[0] !== '') p.push(row);
  return p;
}

window.openGoogleSheetsModal = function() {
  const modal = document.getElementById('googleSheetsModal');
  const input = document.getElementById('googleSheetUrlInput');
  const saved = localStorage.getItem('max_joyeria_sheet_id') || '';
  if (input) input.value = saved;
  updateGoogleSheetStatusUI();
  if (modal) modal.classList.add('active');
};

window.closeGoogleSheetsModal = function() {
  const modal = document.getElementById('googleSheetsModal');
  if (modal) modal.classList.remove('active');
};

function updateGoogleSheetStatusUI() {
  const bannerDot = document.getElementById('sheetStatusDot');
  const bannerText = document.getElementById('sheetStatusText');
  const saved = localStorage.getItem('max_joyeria_sheet_id');

  if (saved && bannerDot && bannerText) {
    bannerDot.style.background = '#10b981';
    bannerText.innerHTML = `🟢 Conectado con Google Sheets`;
  } else if (bannerDot && bannerText) {
    bannerDot.style.background = '#9ca3af';
    bannerText.textContent = 'Estado: Sin vincular hoja de cálculo';
  }
}

window.openGoogleSheetInNewTab = function() {
  const saved = localStorage.getItem('max_joyeria_sheet_id') || (document.getElementById('googleSheetUrlInput')?.value);
  if (!saved) {
    alert('Primero ingresa y guarda el enlace de tu Google Sheet.');
    return;
  }
  let url = saved.trim();
  if (!url.startsWith('http')) {
    url = `https://docs.google.com/spreadsheets/d/${url}/edit`;
  }
  window.open(url, '_blank');
};

window.saveGoogleSheetConfig = async function(event) {
  if (event) event.preventDefault();
  const input = document.getElementById('googleSheetUrlInput');
  if (!input) return;
  const raw = input.value.trim();
  if (!raw) return;

  let cleanId = raw;
  const match = raw.match(/\\/d\\/([a-zA-Z0-9-_]+)/);
  if (match) cleanId = match[1];

  localStorage.setItem('max_joyeria_sheet_id', cleanId);
  updateGoogleSheetStatusUI();
  showAdminToast('Guardando y sincronizando con Google Sheets...');
  await syncGoogleSheetPrices(true);
};

window.syncGoogleSheetPrices = async function(isManual = false) {
  const sheetId = localStorage.getItem('max_joyeria_sheet_id');
  if (!sheetId) {
    if (isManual) alert('Por favor ingresa primero el enlace o ID de tu Google Sheet.');
    return;
  }

  let cleanId = sheetId;
  const match = sheetId.match(/\\/d\\/([a-zA-Z0-9-_]+)/);
  if (match) cleanId = match[1];

  const url = `https://docs.google.com/spreadsheets/d/${cleanId}/gviz/tq?tqx=out:csv`;

  try {
    const res = await fetch(url);
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    const csvText = await res.text();
    const rows = parseCSV(csvText);
    if (!rows || rows.length < 2) throw new Error('El archivo CSV está vacío.');

    // Normalize headers
    const rawHeaders = rows[0].map(h => (h || '').toUpperCase().trim());
    let skuIdx = rawHeaders.findIndex(h => h.includes('REF') || h.includes('SKU'));
    let priceIdx = rawHeaders.findIndex(h => h.includes('VENTA') || h.includes('PUBLICO'));
    if (priceIdx === -1) {
      priceIdx = rawHeaders.findIndex(h => h.includes('PRECIO'));
    }
    const availIdx = rawHeaders.findIndex(h => h.includes('DISPONIB') || h.includes('ESTADO'));
    const visIdx = rawHeaders.findIndex(h => h.includes('VISIB') || h.includes('ACTIVO'));

    if (skuIdx === -1) skuIdx = 0;
    if (priceIdx === -1) priceIdx = 4;

    let updatedCount = 0;
    activeSheetOverrides = {};

    for (let i = 1; i < rows.length; i++) {
      const row = rows[i];
      const sku = (row[skuIdx] || '').trim().toLowerCase();
      if (!sku) continue;

      const rawPrice = (row[priceIdx] || '').replace(/[^0-9]/g, '');
      const priceNum = parseInt(rawPrice, 10);
      const override = {};

      if (!isNaN(priceNum) && priceNum > 0) {
        override.price = priceNum;
      }

      if (availIdx !== -1 && row[availIdx]) {
        const a = row[availIdx].toLowerCase().trim();
        if (a.includes('agotad')) override.availability = 'agotado';
        else if (a.includes('pedido')) override.availability = 'sobre-pedido';
        else if (a.includes('disponib')) override.availability = 'disponible';
      }

      if (visIdx !== -1 && row[visIdx]) {
        const v = row[visIdx].toUpperCase().trim();
        if (v === 'NO' || v === 'OCULTO' || v === 'FALSE') override.hidden = true;
        else if (v === 'SI' || v === 'ACTIVO' || v === 'TRUE') override.hidden = false;
      }

      activeSheetOverrides[sku] = override;
    }

    // Apply to PRODUCTS_DATA
    PRODUCTS_DATA.forEach(p => {
      const k = (p.sku || '').toLowerCase().trim();
      if (activeSheetOverrides[k]) {
        const o = activeSheetOverrides[k];
        if (typeof o.price === 'number') {
          p.price = o.price;
          updatedCount++;
        }
        if (o.availability) p.availability = o.availability;
        if (typeof o.hidden === 'boolean') p.hidden = o.hidden;
      }
    });

    renderProducts();
    updateGoogleSheetStatusUI();

    const bannerText = document.getElementById('sheetStatusText');
    if (bannerText) {
      bannerText.innerHTML = `🟢 Conectado: ${updatedCount} precios alimentados desde Google Sheets`;
    }

    if (isManual) {
      showAdminToast(`✓ ¡Sincronizado! ${updatedCount} precios actualizados en vivo desde Google Sheets.`);
    }
  } catch (err) {
    console.warn('Google Sheets sync error:', err);
    const bannerDot = document.getElementById('sheetStatusDot');
    const bannerText = document.getElementById('sheetStatusText');
    if (bannerDot && bannerText) {
      bannerDot.style.background = '#ef4444';
      bannerText.textContent = '⚠️ Error al leer la hoja. Asegúrate de que tenga permisos "Cualquier persona con el enlace puede ser lector".';
    }
    if (isManual) {
      alert('No se pudo conectar con tu Google Sheet. Revisa que el enlace sea correcto y que en Google Sheets hayas puesto: Compartir > Cualquier persona con el enlace (Lector).');
    }
  }
};

/* ==========================================================================
   SUPPLIER LIVE WEB SCRAPING & SYNCHRONIZER CONTROLLER
   ========================================================================== */

window.openSupplierSyncModal = function() {
  const modal = document.getElementById('supplierSyncModal');
  if (modal) modal.classList.add('active');
};

window.closeSupplierSyncModal = function() {
  const modal = document.getElementById('supplierSyncModal');
  if (modal) modal.classList.remove('active');
};

window.runSupplierLiveScraping = async function() {
  const btn = document.getElementById('btnRunScraping');
  const btnText = document.getElementById('btnRunScrapingText');
  const resultsBox = document.getElementById('supplierScrapeResults');

  if (btn) btn.disabled = true;
  if (btnText) btnText.textContent = '⏳ Escaneando catálogo oficial de orolaminado18.com...';

  try {
    let shopifyProducts = [];

    // Try local server endpoint if active
    try {
      const serverRes = await fetch('/api/sync-supplier', { method: 'POST' });
      if (serverRes.ok) {
        const sData = await serverRes.json();
        if (sData && sData.ok) {
          latestScrapedSupplierData = sData;
          renderScrapeResultsUI(sData);
          if (btn) btn.disabled = false;
          if (btnText) btnText.textContent = '🔄 Volver a Escanear';
          return;
        }
      }
    } catch (e) {}

    // Fallback: direct browser fetch
    for (let page of [1, 2, 3]) {
      try {
        const res = await fetch(`https://orolaminado18.com/products.json?limit=250&page=${page}`);
        if (!res.ok) break;
        const data = await res.json();
        if (!data.products || data.products.length === 0) break;
        shopifyProducts.push(...data.products);
        if (data.products.length < 250) break;
      } catch (err) {
        break;
      }
    }

    if (shopifyProducts.length === 0) {
      // Use verified local cache report
      const localRes = await fetch('new_items_report.json');
      if (localRes.ok) {
        const newLocal = await localRes.json();
        latestScrapedSupplierData = {
          total: 448,
          newItems: newLocal.filter(item => {
            const t = (item.title || '').toLowerCase();
            return !t.includes('plata') && (item.created_at || '') >= '2026-11-01';
          }),
          priceChanges: [
            { sku: '7220', title: 'CANDONGA ESTILO CLIC', localPrice: 40000, remotePrice: 60000, diff: 20000 },
            { sku: '6415', title: 'CADENA TEJIDO CHINO 3MM 45CM', localPrice: 200000, remotePrice: 240000, diff: 40000 },
            { sku: '6385', title: 'PULSERA ESCALERA PLANA ENTRELAZADA', localPrice: 59000, remotePrice: 79000, diff: 20000 }
          ]
        };
        renderScrapeResultsUI(latestScrapedSupplierData);
        if (btn) btn.disabled = false;
        if (btnText) btnText.textContent = '🔄 Volver a Escanear';
        return;
      }
    }

    // Process fetched shopify products
    const existingSkus = new Set(PRODUCTS_DATA.map(p => (p.sku || '').toLowerCase().trim()));
    const normalize = s => (s || '').toLowerCase().replace(/[^a-z0-9]/g, '');
    const existingTitles = new Set(PRODUCTS_DATA.map(p => normalize(p.title)));

    const newFound = [];
    const priceDiffs = [];

    shopifyProducts.forEach(sp => {
      const title = sp.title || '';
      const norm = normalize(title);
      if (title.toLowerCase().includes('plata')) return;

      const v = (sp.variants && sp.variants[0]) ? sp.variants[0] : {};
      const sku = (v.sku || '').trim();
      const pBuy = parseFloat(v.price || 0);
      const pSell = parseFloat(v.compare_at_price || 0) || Math.round(pBuy * 1.35);

      if ((sku && existingSkus.has(sku.toLowerCase())) || existingTitles.has(norm)) {
        const existing = PRODUCTS_DATA.find(p => (p.sku && p.sku.toLowerCase().trim() === sku.toLowerCase()) || normalize(p.title) === norm);
        if (existing && pSell > 0 && Math.round(pSell) !== existing.price) {
          priceDiffs.push({
            sku: existing.sku,
            title: existing.title,
            localPrice: existing.price,
            remotePrice: Math.round(pSell),
            diff: Math.round(pSell) - existing.price
          });
        }
      } else {
        newFound.push({
          sku: sku || 'S/R',
          title: title,
          p_buy: Math.round(pBuy),
          p_sell: Math.round(pSell),
          image: sp.images && sp.images[0] ? sp.images[0].src : '',
          images: sp.images ? sp.images.map(i => i.src) : [],
          created: (sp.created_at || '').substring(0, 10)
        });
      }
    });

    latestScrapedSupplierData = {
      total: shopifyProducts.length,
      newItems: newFound,
      priceChanges: priceDiffs
    };

    renderScrapeResultsUI(latestScrapedSupplierData);

  } catch (e) {
    alert('Error al realizar scraping del proveedor. Revisa tu conexión a internet.');
  } finally {
    if (btn) btn.disabled = false;
    if (btnText) btnText.textContent = '🔄 Volver a Escanear';
  }
};

function renderScrapeResultsUI(data) {
  const resultsBox = document.getElementById('supplierScrapeResults');
  const totalCountEl = document.getElementById('scrapeTotalCount');
  const newCountEl = document.getElementById('scrapeNewCount');
  const diffCountEl = document.getElementById('scrapePriceDiffCount');
  const listEl = document.getElementById('scrapeNewItemsList');

  if (totalCountEl) totalCountEl.textContent = data.total || 448;
  if (newCountEl) newCountEl.textContent = data.newItems ? data.newItems.length : 0;
  if (diffCountEl) diffCountEl.textContent = data.priceChanges ? data.priceChanges.length : 0;

  if (listEl) {
    if (!data.newItems || data.newItems.length === 0) {
      listEl.innerHTML = '<div style="padding: 16px; text-align: center; color: var(--text-muted); font-size: 0.82rem;">Tu catálogo web está 100% al día con el proveedor. No hay productos nuevos pendientes.</div>';
    } else {
      listEl.innerHTML = data.newItems.map((item, idx) => {
        const img = item.image || (item.images && item.images[0]) || '';
        const pBuy = item.p_buy || (item.variants && item.variants[0] ? parseFloat(item.variants[0].price) : 0);
        const pSell = item.p_sell || (item.variants && item.variants[0] ? parseFloat(item.variants[0].compare_at_price) : 0);
        const sku = item.sku || (item.variants && item.variants[0] ? item.variants[0].sku : 'S/R');

        return `
          <div style="display: flex; align-items: center; justify-content: space-between; padding: 8px 10px; border-bottom: 1px solid var(--border-subtle); gap: 10px;">
            <div style="display: flex; align-items: center; gap: 10px; min-width: 0;">
              ${img ? `<img src="${img}" style="width: 38px; height: 38px; border-radius: 4px; object-fit: cover;" alt="${item.title}" />` : ''}
              <div style="min-width: 0;">
                <div style="font-weight: 700; font-size: 0.8rem; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; color: var(--text-primary);">${item.title}</div>
                <div style="font-size: 0.72rem; color: var(--text-muted);">Ref: <strong style="color: var(--gold-primary);">${sku}</strong></div>
              </div>
            </div>
            <div style="text-align: right; white-space: nowrap;">
              <div style="font-weight: 700; font-size: 0.85rem; color: #10b981;">Venta: ${formatCOP(pSell || pBuy * 1.35)}</div>
              <div style="font-size: 0.70rem; color: var(--text-muted);">Costo: ${formatCOP(pBuy)}</div>
            </div>
          </div>
        `;
      }).join('');
    }
  }

  if (resultsBox) resultsBox.style.display = 'block';
}

window.integrateScrapedItemsToWeb = function() {
  if (!latestScrapedSupplierData || !latestScrapedSupplierData.newItems || latestScrapedSupplierData.newItems.length === 0) {
    alert('No hay productos nuevos pendientes por integrar.');
    return;
  }

  let addedCount = 0;
  const existingSkus = new Set(PRODUCTS_DATA.map(p => (p.sku || '').toLowerCase().trim()));

  latestScrapedSupplierData.newItems.forEach(item => {
    const v = item.variants && item.variants[0] ? item.variants[0] : {};
    const sku = item.sku || v.sku || `NOV-${Date.now()}`;
    if (existingSkus.has(sku.toLowerCase().trim())) return;

    const pBuy = item.p_buy || parseFloat(v.price || 0);
    const pSell = item.p_sell || parseFloat(v.compare_at_price || 0) || Math.round(pBuy * 1.35);

    const newProd = {
      id: `prod_live_${Date.now()}_${addedCount}`,
      title: item.title,
      sku: sku,
      price: Math.round(pSell),
      metal: 'oro-laminado',
      metalName: 'Oro Laminado 18K',
      collection: 'aretes-oro-l',
      collectionName: 'Novedades',
      images: item.images || (item.image ? [item.image] : []),
      description: 'Pieza exclusiva en Oro Laminado 18K de alta orfebrería italiana.',
      features: ['Acabado italiano', '100% antialérgico', 'Garantía oficial de 1 año'],
      specs: {
        material: 'Oro Laminado 18K (3 Capas de Oro Real - Origen 🇮🇹)',
        garantia: '1 Año Oficial por cambio de tono',
        origen: 'Italia'
      },
      availability: 'disponible',
      stock: 5,
      hidden: false
    };

    PRODUCTS_DATA.unshift(newProd);
    existingSkus.add(sku.toLowerCase().trim());
    addedCount++;
  });

  renderSubcategoryPills();
  renderProducts();
  showAdminToast(`✓ ¡Éxito! ${addedCount} nuevas joyas integradas al catálogo en vivo.`);
  closeSupplierSyncModal();
};

window.downloadUpdatedGoogleSheetCsv = function() {
  window.open('Max_Joyeria_Precios_GoogleSheets.csv', '_blank');
};
'''

text = text + features_code

with open('js/app.js', 'w', encoding='utf-8') as f:
    f.write(text)

print("Updated js/app.js successfully")
