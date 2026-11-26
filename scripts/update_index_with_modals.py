with open('index.html', 'r', encoding='utf-8') as f:
    html = f.read()

# 1. Add buttons to adminFloatingBar
old_buttons = '''      <button onclick="exportUpdatedProductsJs()" class="btn-admin-action" style="background: rgba(16, 185, 129, 0.15); border: 1px solid #10b981; color: #10b981;" title="Descargar archivo data/products.js con todos tus cambios para subir al hosting">💾 Guardar / Exportar DB</button>
            <button onclick="openBulkPriceModal()" class="btn-admin-action primary">⚡ Ajuste Masivo (%)</button>'''

new_buttons = '''      <button onclick="openGoogleSheetsModal()" class="btn-admin-action" style="background: rgba(59, 130, 246, 0.15); border: 1px solid #3b82f6; color: #60a5fa;" title="Vincular y alimentar precios desde Google Sheets en vivo">📊 Precios Google Sheets</button>
      <button onclick="openSupplierSyncModal()" class="btn-admin-action" style="background: rgba(245, 158, 11, 0.15); border: 1px solid #f59e0b; color: #fbbf24;" title="Web scraping en tiempo real con proveedor oficial para detectar nuevos productos">🔄 Sincronizar Proveedor (Scraping)</button>
      <button onclick="exportUpdatedProductsJs()" class="btn-admin-action" style="background: rgba(16, 185, 129, 0.15); border: 1px solid #10b981; color: #10b981;" title="Descargar archivo data/products.js con todos tus cambios para subir al hosting">💾 Guardar / Exportar DB</button>
      <button onclick="openBulkPriceModal()" class="btn-admin-action primary">⚡ Ajuste Masivo (%)</button>'''

if old_buttons in html:
    html = html.replace(old_buttons, new_buttons)
    print("Replaced admin bar buttons (exact match)")
else:
    idx_export = html.find('exportUpdatedProductsJs')
    if idx_export != -1:
        prev_btn = html.rfind('<button', 0, idx_export)
        next_bulk = html.find('openBulkPriceModal', idx_export)
        end_bulk = html.find('</button>', next_bulk) + 9
        html = html[:prev_btn] + new_buttons + html[end_bulk:]
        print("Replaced admin bar buttons via boundary slice")

# 2. Add Google Sheets Modal and Supplier Sync Modal right after bulkPriceModal
modal_insertion_marker = '<!-- Bulk Price Adjustment Modal -->'
idx_bulk = html.find(modal_insertion_marker)
if idx_bulk != -1:
    end_bulk_modal = html.find('</div>\n  </div>', idx_bulk)
    if end_bulk_modal == -1:
        end_bulk_modal = html.find('</div>\r\n  </div>', idx_bulk)
    if end_bulk_modal != -1:
        end_bulk_modal += len('</div>\n  </div>')
        
        modals_code = '''

  <!-- =====================================================================
       GOOGLE SHEETS LIVE PRICING MODAL
       ===================================================================== -->
  <div id="googleSheetsModal" class="zoom-modal-backdrop" role="dialog" aria-modal="true">
    <div class="zoom-modal-dialog" style="max-width: 580px; padding: 32px 28px;">
      <button class="zoom-modal-close" onclick="closeGoogleSheetsModal()" aria-label="Cerrar modal">
        <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><line x1="18" y1="6" x2="6" y2="18"></line><line x1="6" y1="6" x2="18" y2="18"></line></svg>
      </button>

      <div style="text-align: center; margin-bottom: 20px;">
        <div style="width: 52px; height: 52px; border-radius: 50%; background: rgba(16, 185, 129, 0.12); border: 1.5px solid #10b981; display: flex; align-items: center; justify-content: center; margin: 0 auto 12px; color: #10b981;">
          <svg width="26" height="26" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"></path><polyline points="14 2 14 8 20 8"></polyline><line x1="16" y1="13" x2="8" y2="13"></line><line x1="16" y1="17" x2="8" y2="17"></line><polyline points="10 9 9 9 8 9"></polyline></svg>
        </div>
        <h3 class="font-serif" style="font-size: 1.4rem; margin-bottom: 4px;">Alimentar Precios desde Google Sheets</h3>
        <p style="font-size: 0.84rem; color: var(--text-secondary); line-height: 1.4;">
          Actualiza los precios en vivo de tu web editando tu hoja de cálculo, sin tocar código ni subir archivos a GitHub.
        </p>
      </div>

      <!-- Status Banner -->
      <div id="sheetStatusBanner" style="display: flex; align-items: center; justify-content: space-between; padding: 10px 14px; border-radius: var(--radius-sm); background: var(--bg-secondary); border: 1px solid var(--border-subtle); margin-bottom: 18px; font-size: 0.8rem;">
        <div style="display: flex; align-items: center; gap: 8px;">
          <span id="sheetStatusDot" style="width: 10px; height: 10px; border-radius: 50%; background: #9ca3af;"></span>
          <span id="sheetStatusText" style="font-weight: 600;">Estado: Sin vincular</span>
        </div>
        <button type="button" onclick="syncGoogleSheetPrices(true)" class="btn-admin-action" style="padding: 4px 10px; font-size: 0.72rem; background: var(--gold-primary); color: #000; border: none; font-weight: 700;">
          ⚡ Recargar Precios
        </button>
      </div>

      <!-- Input Form -->
      <form onsubmit="saveGoogleSheetConfig(event)">
        <div style="margin-bottom: 14px;">
          <label style="display: block; font-size: 0.78rem; font-weight: 700; text-transform: uppercase; color: var(--text-muted); margin-bottom: 6px;">
            Enlace o ID de tu Google Sheet:
          </label>
          <input 
            type="text" 
            id="googleSheetUrlInput" 
            class="search-input" 
            placeholder="https://docs.google.com/spreadsheets/d/1ABC123xyz.../edit" 
            style="font-size: 0.85rem; padding: 10px 12px; width: 100%;" 
            required 
          />
          <span style="font-size: 0.72rem; color: var(--text-muted); margin-top: 4px; display: block;">
            Pega el enlace completo de tu hoja de cálculo o el código ID que aparece en la URL.
          </span>
        </div>

        <div style="display: flex; gap: 10px; margin-bottom: 20px;">
          <button type="submit" class="btn-luxury-primary" style="flex: 1.2; justify-content: center; padding: 10px;">
            <span>💾 Guardar y Conectar</span>
          </button>
          <button type="button" id="btnOpenGoogleSheet" onclick="openGoogleSheetInNewTab()" class="btn-admin-action secondary" style="flex: 1; justify-content: center; padding: 10px; display: inline-flex; align-items: center; gap: 6px;" title="Abrir la hoja de Google Sheets en una nueva pestaña para editar precios">
            <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M18 13v6a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h6"></path><polyline points="15 3 21 3 21 9"></polyline><line x1="10" y1="14" x2="21" y2="3"></line></svg>
            <span>Abrir en Google</span>
          </button>
        </div>
      </form>

      <!-- Quick Setup Instructions Box -->
      <div style="background: var(--bg-secondary); border: 1px solid var(--border-subtle); border-radius: var(--radius-sm); padding: 14px; font-size: 0.78rem; line-height: 1.5; color: var(--text-secondary);">
        <strong style="color: var(--text-primary); display: block; margin-bottom: 6px;">📋 ¿Cómo configurarlo en 3 pasos?</strong>
        <ol style="margin: 0; padding-left: 18px; color: var(--text-muted);">
          <li>Descarga la plantilla con las 421 joyas: <a href="Max_Joyeria_Precios_GoogleSheets.xlsx" download style="color: var(--gold-primary); text-decoration: underline; font-weight: 600;">Descargar Plantilla Excel (.xlsx)</a> o <a href="Max_Joyeria_Precios_GoogleSheets.csv" download style="color: var(--gold-primary); text-decoration: underline; font-weight: 600;">CSV</a>.</li>
          <li>Súbela a tu <strong>Google Drive</strong> y ábrela con Google Sheets.</li>
          <li>En Google Sheets pulsa <strong>Compartir > Acceso General > Cualquier persona con el enlace (Lector)</strong>, copia el enlace y pégalo arriba.</li>
        </ol>
        <div style="margin-top: 10px; font-size: 0.74rem; color: var(--gold-primary);">
          💡 <em>En la columna <strong>PRECIO_ORIGEN</strong> ves el costo proveedor y en <strong>PRECIO_VENTA</strong> colocas el precio que tus clientes verán en Max Joyería.</em>
        </div>
      </div>
    </div>
  </div>

  <!-- =====================================================================
       SUPPLIER LIVE WEB SCRAPING & SYNCHRONIZER MODAL
       ===================================================================== -->
  <div id="supplierSyncModal" class="zoom-modal-backdrop" role="dialog" aria-modal="true">
    <div class="zoom-modal-dialog" style="max-width: 680px; padding: 32px 28px; max-height: 90vh; overflow-y: auto;">
      <button class="zoom-modal-close" onclick="closeSupplierSyncModal()" aria-label="Cerrar modal">
        <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><line x1="18" y1="6" x2="6" y2="18"></line><line x1="6" y1="6" x2="18" y2="18"></line></svg>
      </button>

      <div style="text-align: center; margin-bottom: 20px;">
        <div style="width: 52px; height: 52px; border-radius: 50%; background: rgba(245, 158, 11, 0.12); border: 1.5px solid #f59e0b; display: flex; align-items: center; justify-content: center; margin: 0 auto 12px; color: #f59e0b;">
          <svg width="26" height="26" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><polyline points="23 4 23 10 17 10"></polyline><polyline points="1 20 1 14 7 14"></polyline><path d="M3.51 9a9 9 0 0 1 14.85-3.36L23 10M1 14l4.64 4.36A9 9 0 0 0 20.49 15"></path></svg>
        </div>
        <h3 class="font-serif" style="font-size: 1.4rem; margin-bottom: 4px;">Sincronización en Tiempo Real con Proveedor</h3>
        <p style="font-size: 0.84rem; color: var(--text-secondary); line-height: 1.4;">
          Escanea la tienda oficial (<strong>orolaminado18.com</strong>) para detectar nuevos lanzamientos, fotos oficiales y cambios de precio.
        </p>
      </div>

      <!-- Action Trigger -->
      <div style="display: flex; gap: 10px; margin-bottom: 20px;">
        <button type="button" id="btnRunScraping" onclick="runSupplierLiveScraping()" class="btn-luxury-primary" style="flex: 1.5; justify-content: center; padding: 12px; font-size: 0.92rem;">
          <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2"><path d="M21 12a9 9 0 1 1-6.219-8.56"></path></svg>
          <span id="btnRunScrapingText">🚀 Escanear Proveedor en Tiempo Real</span>
        </button>
      </div>

      <!-- Live Results Box (Dynamic) -->
      <div id="supplierScrapeResults" style="display: none;">
        <!-- Status summary pills -->
        <div style="display: grid; grid-template-columns: repeat(3, 1fr); gap: 10px; margin-bottom: 16px;">
          <div style="background: var(--bg-secondary); border: 1px solid var(--border-subtle); border-radius: var(--radius-sm); padding: 12px; text-align: center;">
            <div style="font-size: 0.72rem; color: var(--text-muted); text-transform: uppercase;">Total Proveedor</div>
            <div id="scrapeTotalCount" style="font-size: 1.3rem; font-weight: 700; color: var(--text-primary); margin-top: 2px;">0</div>
          </div>
          <div style="background: rgba(16, 185, 129, 0.1); border: 1px solid #10b981; border-radius: var(--radius-sm); padding: 12px; text-align: center;">
            <div style="font-size: 0.72rem; color: #10b981; text-transform: uppercase; font-weight: 700;">Nuevas Joyas</div>
            <div id="scrapeNewCount" style="font-size: 1.3rem; font-weight: 700; color: #10b981; margin-top: 2px;">0</div>
          </div>
          <div style="background: rgba(245, 158, 11, 0.1); border: 1px solid #f59e0b; border-radius: var(--radius-sm); padding: 12px; text-align: center;">
            <div style="font-size: 0.72rem; color: #f59e0b; text-transform: uppercase; font-weight: 700;">Precios Modificados</div>
            <div id="scrapePriceDiffCount" style="font-size: 1.3rem; font-weight: 700; color: #f59e0b; margin-top: 2px;">0</div>
          </div>
        </div>

        <!-- Scrollable list of new items -->
        <div style="margin-bottom: 16px;">
          <label style="display: block; font-size: 0.78rem; font-weight: 700; text-transform: uppercase; color: var(--text-muted); margin-bottom: 8px;">
            Nuevos Productos Encontrados:
          </label>
          <div id="scrapeNewItemsList" style="max-height: 220px; overflow-y: auto; border: 1px solid var(--border-subtle); border-radius: var(--radius-sm); background: var(--bg-secondary); padding: 8px;">
            <!-- Rendered by JS -->
          </div>
        </div>

        <!-- Download & Commit Options -->
        <div style="display: flex; flex-direction: column; gap: 8px;">
          <button type="button" onclick="integrateScrapedItemsToWeb()" class="btn-luxury-primary" style="justify-content: center; padding: 12px;">
            <span>📥 Integrar Nuevas Joyas al Catálogo en Vivo</span>
          </button>
          <div style="display: grid; grid-template-columns: 1fr 1fr; gap: 8px;">
            <button type="button" onclick="exportUpdatedProductsJs()" class="btn-admin-action" style="padding: 10px; justify-content: center; background: rgba(16, 185, 129, 0.15); border: 1px solid #10b981; color: #10b981;">
              💾 Descargar products.js (GitHub)
            </button>
            <button type="button" onclick="downloadUpdatedGoogleSheetCsv()" class="btn-admin-action" style="padding: 10px; justify-content: center; background: rgba(59, 130, 246, 0.15); border: 1px solid #3b82f6; color: #60a5fa;">
              📊 Exportar CSV para Google Sheets
            </button>
          </div>
        </div>
      </div>

    </div>
  </div>
'''
        html = html[:end_bulk_modal] + modals_code + html[end_bulk_modal:]
        print("Inserted googleSheetsModal and supplierSyncModal in index.html")

with open('index.html', 'w', encoding='utf-8') as f:
    f.write(html)

print("Updated index.html successfully")
