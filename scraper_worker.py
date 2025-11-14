# scraper_worker.py - Worker persistente para Playwright (open -> wait -> scrape)
from playwright.sync_api import sync_playwright
import pandas as pd
import time, re, os, json, sys
from datetime import datetime

ITEMS_PER_PAGE = 49
OUTPUT_FOLDER = "scraped_data"
STATUS_FILE = "scraping_status.json"
WORKER_CONFIG_FILE = "worker_config.json"
CONTINUE_FILE = "continue.signal"

os.makedirs(OUTPUT_FOLDER, exist_ok=True)

def update_status(status, message, results=[], total=0, filename=""):
    data = {
        "status": status,
        "message": message,
        "results": results,
        "total": total,
        "filename": filename
    }
    with open(STATUS_FILE, "w") as f:
        json.dump(data, f)

def build_search_url(query: str) -> str:
    query_slug = query.lower().strip().replace(" ", "-")
    return f"https://listado.mercadolibre.com.ar/{query_slug}_NoIndex_True"

def build_page_url(base_url: str, page: int) -> str:
    if page == 0:
        return base_url
    offset = page * ITEMS_PER_PAGE
    return base_url.replace("_NoIndex_True", f"_Desde_{offset}_NoIndex_True")

def parse_card(card):
    def safe(sel):
        try:
            el = card.query_selector(sel)
            return el.inner_text().strip() if el else None
        except:
            return None
    def safe_attr(sel, attr):
        try:
            el = card.query_selector(sel)
            return el.get_attribute(attr) if el else None
        except:
            return None

    item = {
        "title": safe("a.poly-component__title"),
        "link": safe_attr("a.poly-component__title", "href"),
        "seller": safe("span.poly-component__seller"),
        "price": safe(".poly-price__current .andes-money-amount__fraction"),
        "old_price": safe("s.andes-money-amount--previous .andes-money-amount__fraction"),
        "discount": safe("span.poly-price__disc_label"),
        "installments": safe("span.poly-price__installments"),
        "shipping": safe("div.poly-component__shipping"),
        "rating": safe("span.poly-component__review-compacted"),
        "image": safe_attr("img.poly-component__picture", "src"),
    }

    link = item.get("link") or ""
    mla = None
    m = re.search(r"wid=(MLA\d+)", link)
    if m:
        mla = m.group(1)
    if mla is None:
        m = re.search(r"/p/(MLA\d+)", link)
        if m:
            mla = m.group(1)
    if mla is None:
        m = re.search(r"(MLA-?\d+)", link)
        if m:
            mla = m.group(1).replace("-", "")
    item["MLA"] = mla
    return item

def open_and_wait():
    # Leer configuración escrita por app.py
    if not os.path.exists(WORKER_CONFIG_FILE):
        update_status("error", "No hay configuración (worker_config.json faltante).")
        return

    with open(WORKER_CONFIG_FILE, "r") as f:
        cfg = json.load(f)

    query = cfg.get("query")
    max_pages_cfg = int(cfg.get("max_pages", 2))

    base_url = build_search_url(query)

    # Estado inicial
    update_status("waiting", "Abriendo navegador para configuracion manual...")

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=False)
        context = browser.new_context()
        manual_page = context.new_page()
        manual_page.goto(base_url)

        print("\n=====================================")
        print("🌐 Navegador abierto (una sola ventana).")
        print("👉 Configurá CP, precio, filtros, orden...")
        print("👉 Luego volvé a la app y presioná 'Continuar'")
        print("=====================================\n")

        # Esperar a que la app cree CONTINUE_FILE
        while not os.path.exists(CONTINUE_FILE):
            time.sleep(0.5)

        # Cuando aparece CONTINUE_FILE -> continuamos
        update_status("scraping", "Continuando: guardando sesión y comenzando scraping...")

        # Guardar storage state (cookies/session) para que la sesión se preserve
        try:
            storage_path = "state.json"
            context.storage_state(path=storage_path)
        except Exception as e:
            print("⚠️ No se pudo guardar storage_state:", e)
            storage_path = None

        # Capturar la pestaña activa (la más reciente)
        try:
            active_page = context.pages[-1]
            final_base_url = active_page.url or base_url
        except Exception:
            final_base_url = base_url

        print("🔗 URL que se usará para scrapear:", final_base_url)

        # Scraping usando el mismo context (misma sesión)
        all_items = []
        page = context.new_page()

        for page_num in range(max_pages_cfg):
            url = build_page_url(final_base_url, page_num)
            print(f"\n📄 Scrapeando página {page_num + 1}/{max_pages_cfg}: {url}")
            try:
                page.goto(url, timeout=60000)
            except Exception as e:
                print("⚠️ Error en page.goto:", e)
                continue
            time.sleep(1.2)
            cards = page.query_selector_all("div.poly-card")
            if not cards:
                print("⚠️ No hay productos en esta página.")
                break
            print(f"   → {len(cards)} cards encontrados")
            for c in cards:
                item = parse_card(c)
                if item.get("title"):
                    all_items.append(item)

        # Cerrar navegador
        try:
            browser.close()
        except:
            pass

        # Borrar señal de continue
        try:
            os.remove(CONTINUE_FILE)
        except:
            pass

        # Guardar resultados
        if not all_items:
            update_status("error", "No se encontraron productos.")
            return

        df = pd.DataFrame(all_items)
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"mercadolibre_{query.replace(' ','_')}_{timestamp}.xlsx"
        filepath = os.path.join(OUTPUT_FOLDER, filename)
        df.to_excel(filepath, index=False)

        # Actualizar estado final con preview (top 10)
        update_status("completed", "Scraping completado exitosamente", all_items[:10], len(all_items), filename)
        print(f"\n✅ Scraping completado. Archivo: {filename}")

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Uso: python scraper_worker.py [open]")
        sys.exit(1)

    cmd = sys.argv[1].lower()
    if cmd == "open":
        open_and_wait()
    else:
        print("Comando desconocido:", cmd)
