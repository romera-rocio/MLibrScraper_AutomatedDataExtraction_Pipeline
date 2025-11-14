# app.py - Backend Flask con Playwright (worker persistente)
from flask import Flask, render_template, request, jsonify, send_file
from flask_cors import CORS
import os, json, subprocess, sys, time

app = Flask(__name__)
CORS(app)

OUTPUT_FOLDER = "scraped_data"
STATUS_FILE = "scraping_status.json"
WORKER_CONFIG_FILE = "worker_config.json"
CONTINUE_FILE = "continue.signal"

os.makedirs(OUTPUT_FOLDER, exist_ok=True)

# Estado simple en disco
def save_status(status_obj):
    with open(STATUS_FILE, "w") as f:
        json.dump(status_obj, f)

def load_status():
    if os.path.exists(STATUS_FILE):
        with open(STATUS_FILE, "r") as f:
            return json.load(f)
    return {"status":"idle","message":"","results":[],"total":0,"filename":""}

# Inicializar estado
save_status(load_status())

@app.route("/")
def index():
    return render_template("index.html")

@app.route("/api/start-config", methods=["POST"])
def start_config():
    data = request.json or {}
    query = data.get("query")
    max_pages = int(data.get("max_pages", 2))

    if not query:
        return jsonify({"error":"Búsqueda requerida"}), 400

    # Guardar config que el worker usará (y que open process leerá)
    cfg = {
        "query": query,
        "max_pages": max_pages
    }
    with open(WORKER_CONFIG_FILE, "w") as f:
        json.dump(cfg, f)

    # Actualizar estado
    status = {
        "status": "waiting",
        "message": 'Navegador abierto. Configura filtros en la pestaña que se abrirá y luego presiona "Continuar".',
        "results": [],
        "total": 0,
        "filename": ""
    }
    save_status(status)

    # Lanzar el worker en modo "open" (no bloqueante)
    subprocess.Popen([sys.executable, "scraper_worker.py", "open"], shell=False)

    return jsonify({"success": True, "message": "Abriendo navegador..."})

@app.route("/api/continue-scraping", methods=["POST"])
def continue_scraping_route():
    # Señalizamos al worker que continúe creando el archivo CONTINUE_FILE
    if not os.path.exists(WORKER_CONFIG_FILE):
        return jsonify({"error":"No hay worker en ejecución. Inicia configuración primero."}), 400

    # create (or touch) the continue file
    with open(CONTINUE_FILE, "w") as f:
        f.write(str(time.time()))

    return jsonify({"success": True, "message": "Señal enviada. El worker continuará con el scraping."})

@app.route("/api/status", methods=["GET"])
def get_status():
    return jsonify(load_status())

@app.route("/api/download/<filename>")
def download(filename):
    path = os.path.join(OUTPUT_FOLDER, filename)
    if os.path.exists(path):
        return send_file(path, as_attachment=True)
    return jsonify({"error":"Archivo no encontrado"}), 404

if __name__ == "__main__":
    print("\n==============================")
    print("🚀 SCRAPER WEB MANAGER - Servidor Iniciado")
    print("==============================")
    app.run(debug=True, port=5000, threaded=True, use_reloader=False)
