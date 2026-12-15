import sqlite3
import subprocess
from flask import Flask, Response, abort, jsonify
from init_db import initialize_database

app = Flask(__name__)
DB_PATH = "radio.db"  # ((DB_PATH: ruta del archivo de base de datos))
initialize_database()  # ((Asegura que radio.db y sus tablas existan al iniciar en local o en la nube))


def get_db_connection():
    """Abre una conexión segura a SQLite y permite leer columnas por nombre."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row  # ((Row: permite acceder a fila["slug"] en vez de fila[0]))
    return conn


@app.route("/")
def index():
    conn = get_db_connection()
    total_activas = conn.execute(
        "SELECT COUNT(*) FROM stations WHERE is_active = 1"
    ).fetchone()[0]  # ((fetchone()[0]: extrae el primer valor numérico de la consulta))
    conn.close()
    return (
        f"Servidor Relay de Radio Activo ({total_activas} emisoras activas en DB). "
        "Usa /stream/<radio_id> o consulta /stations"
    )


@app.route("/stations")
def list_stations():
    """Devuelve únicamente las emisoras marcadas como activas en la base de datos."""
    conn = get_db_connection()
    filas = conn.execute(
        "SELECT slug FROM stations WHERE is_active = 1 ORDER BY id ASC"
    ).fetchall()  # ((ORDER BY id ASC: ordena los resultados de menor a mayor ID))
    conn.close()

    emisoras_activas = [fila["slug"] for fila in filas]
    return jsonify({
        "total": len(emisoras_activas),
        "stations": emisoras_activas
    })


@app.route("/stream/<radio_id>")
def stream(radio_id):
    conn = get_db_connection()
    emisora = conn.execute(
        "SELECT stream_url, is_active FROM stations WHERE slug = ?",
        (radio_id,)
    ).fetchone()

    # Validamos si no existe o si el auditor QA la marcó como caída (is_active == 0)
    if emisora is None or emisora["is_active"] == 0:
        conn.execute(
            "INSERT INTO play_logs (station_slug, status) VALUES (?, ?)",
            (radio_id, "UNAVAILABLE")
        )
        conn.commit()
        conn.close()
        return abort(404, description="Emisora no encontrada o fuera de línea")

    # Registramos en telemetría que el cliente inició reproducción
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
    conn = get_db_connection()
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