import os
import sqlite3
import subprocess
from flask import Flask, Response, abort, jsonify, render_template, request
from database import get_db_connection
from init_db import initialize_database

app = Flask(__name__)
DB_PATH = None  # Usado por pytest para inyectar una base temporal aislada
ADMIN_API_KEY = os.environ.get("ADMIN_API_KEY", "epamar-dev-key-2026")
initialize_database()


def open_db():
    return get_db_connection(force_local_path=DB_PATH)


def verificar_api_key():
    """Valida que la petición incluya el header X-API-Key correcto."""
    clave_recibida = request.headers.get("X-API-Key")
    if not clave_recibida or clave_recibida != ADMIN_API_KEY:
        abort(401, description="No autorizado: X-API-Key inválida o ausente")


@app.route("/")
def index():
    conn = open_db()
    total_activas = conn.execute(
        "SELECT COUNT(*) FROM stations WHERE is_active = 1"
    ).fetchone()[0]
    conn.close()
    return (
        f"Servidor Relay de Radio Activo ({total_activas} emisoras activas en DB). "
        "Usa /stream/<radio_id>, /stations o /admin"
    )


@app.route("/admin")
def admin_ui():
    """Interfaz web visual para gestionar emisoras sin tocar código."""
    return render_template("admin.html")


@app.route("/admin/stations", methods=["GET"])
def admin_list_stations():
    """Lista todas las emisoras (activas e inactivas) con sus URLs para el panel."""
    verificar_api_key()
    conn = open_db()
    filas = conn.execute(
        "SELECT id, slug, stream_url, is_active FROM stations ORDER BY id ASC"
    ).fetchall()
    conn.close()
    return jsonify({"stations": [dict(fila) for fila in filas]})


@app.route("/stations", methods=["GET"])
def list_stations():
    """Devuelve únicamente las emisoras marcadas como activas en la base de datos."""
    conn = open_db()
    filas = conn.execute(
        "SELECT slug FROM stations WHERE is_active = 1 ORDER BY id ASC"
    ).fetchall()
    conn.close()

    emisoras_activas = [fila["slug"] for fila in filas]
    return jsonify({
        "total": len(emisoras_activas),
        "stations": emisoras_activas
    })


@app.route("/stations", methods=["POST"])
def create_station():
    """Agrega una nueva emisora a la base de datos (requiere X-API-Key)."""
    verificar_api_key()
    datos = request.get_json(silent=True) or {}
    slug = (datos.get("slug") or "").strip().lower()
    stream_url = (datos.get("stream_url") or "").strip()

    if not slug or not stream_url:
        abort(400, description="Los campos 'slug' y 'stream_url' son obligatorios")

    conn = open_db()
    try:
        conn.execute(
            "INSERT INTO stations (slug, stream_url, is_active) VALUES (?, ?, 1)",
            (slug, stream_url)
        )
        conn.commit()
    except sqlite3.IntegrityError:
        conn.close()
        abort(409, description=f"La emisora '{slug}' ya existe")
    conn.close()

    return jsonify({"message": "Emisora creada", "slug": slug}), 201


@app.route("/stations/<radio_id>", methods=["PUT"])
def update_station(radio_id):
    """Actualiza la URL o el estado (is_active) de una emisora (requiere X-API-Key)."""
    verificar_api_key()
    datos = request.get_json(silent=True) or {}

    conn = open_db()
    emisora = conn.execute(
        "SELECT id, stream_url, is_active FROM stations WHERE slug = ?",
        (radio_id,)
    ).fetchone()

    if emisora is None:
        conn.close()
        abort(404, description="Emisora no encontrada")

    nueva_url = (datos.get("stream_url") or emisora["stream_url"]).strip()
    nuevo_estado = datos.get("is_active", emisora["is_active"])

    conn.execute(
        "UPDATE stations SET stream_url = ?, is_active = ? WHERE slug = ?",
        (nueva_url, int(bool(nuevo_estado)), radio_id)
    )
    conn.commit()
    conn.close()

    return jsonify({
        "message": "Emisora actualizada",
        "slug": radio_id,
        "stream_url": nueva_url,
        "is_active": int(bool(nuevo_estado))
    })


@app.route("/stations/<radio_id>", methods=["DELETE"])
def delete_station(radio_id):
    """Elimina permanentemente una emisora (requiere X-API-Key)."""
    verificar_api_key()
    conn = open_db()
    cursor = conn.execute("DELETE FROM stations WHERE slug = ?", (radio_id,))
    conn.commit()
    filas_borradas = cursor.rowcount
    conn.close()

    if filas_borradas == 0:
        abort(404, description="Emisora no encontrada")

    return jsonify({"message": f"Emisora '{radio_id}' eliminada"})


@app.route("/stream/<radio_id>")
def stream(radio_id):
    conn = open_db()
    emisora = conn.execute(
        "SELECT stream_url, is_active FROM stations WHERE slug = ?",
        (radio_id,)
    ).fetchone()

    if emisora is None or emisora["is_active"] == 0:
        conn.execute(
            "INSERT INTO play_logs (station_slug, status) VALUES (?, ?)",
            (radio_id, "UNAVAILABLE")
        )
        conn.commit()
        conn.close()
        return abort(404, description="Emisora no encontrada o fuera de línea")

    conn.execute(
        "INSERT INTO play_logs (station_slug, status) VALUES (?, ?)",
        (radio_id, "PLAYING")
    )
    conn.commit()
    conn.close()

    radio_url = emisora["stream_url"]

    def generate():
        cmd = [
            "ffmpeg",
            "-reconnect", "1",
            "-reconnect_streamed", "1",
            "-reconnect_delay_max", "5",
            "-fflags", "nobuffer",
            "-i", radio_url,
            "-acodec", "libopus",
            "-b:a", "48k",
            "-ac", "1",
            "-application", "audio",
            "-f", "ogg",
            "pipe:1",
        ]
        process = subprocess.Popen(
            cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL
        )
        try:
            while True:
                chunk = process.stdout.read(4096)
                if not chunk:
                    break
                yield chunk
        finally:
            process.terminate()

    return Response(generate(), mimetype="audio/ogg")


@app.route("/stats")
def stats():
    """Devuelve métricas de reproducción acumuladas desde la tabla play_logs."""
    conn = open_db()
    top_emisoras = conn.execute("""
        SELECT station_slug, COUNT(*) as reproducciones
        FROM play_logs
        WHERE status = 'PLAYING'
        GROUP BY station_slug
        ORDER BY reproducciones DESC
    """).fetchall()

    errores = conn.execute("""
        SELECT station_slug, COUNT(*) as intentos_fallidos
        FROM play_logs
        WHERE status = 'UNAVAILABLE'
        GROUP BY station_slug
        ORDER BY intentos_fallidos DESC
    """).fetchall()
    conn.close()

    return jsonify({
        "top_played": [dict(fila) for fila in top_emisoras],
        "unavailable_attempts": [dict(fila) for fila in errores]
    })


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=10000)
