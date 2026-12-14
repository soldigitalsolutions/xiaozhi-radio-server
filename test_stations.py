import sqlite3
import requests

# 1. Nos conectamos a tu base de datos SQL
conn = sqlite3.connect("radio.db")
cursor = conn.cursor()

# 2. Leemos todas las emisoras guardadas en la tabla 'stations'
cursor.execute("SELECT id, slug, stream_url FROM stations")
emisoras = cursor.fetchall()

print(f"Iniciando auditoría QA de {len(emisoras)} emisoras...\n")

# 3. Probamos cada URL en internet (Health Check: chequeo de salud)
for station_id, slug, url in emisoras:
    try:
        # stream=True evita descargar toda la música; solo revisa si responde el servidor
        # timeout=5 significa que si tarda más de 5 segundos, lo marca como caído
        respuesta = requests.get(url, stream=True, timeout=5)
        codigo = respuesta.status_code  # ((status_code: código HTTP como 200, 404, 500))
        respuesta.close()

        if codigo == 200:
            estado = "ONLINE"
            activo = 1
        else:
            estado = f"ERROR_{codigo}"
            activo = 0
    except Exception:
        estado = "OFFLINE_TIMEOUT"
        activo = 0

    # 4. Actualizamos el estado real en la base de datos (SQL UPDATE)
    cursor.execute("UPDATE stations SET is_active = ? WHERE id = ?", (activo, station_id))
    
    # 5. Guardamos el evento en la tabla de analítica 'play_logs' (SQL INSERT)
    cursor.execute(
        "INSERT INTO play_logs (station_slug, status) VALUES (?, ?)",
        (slug, estado)
    )
    print(f"[{estado}] {slug}")

conn.commit()
conn.close()
print("\nAuditoría completada y resultados guardados en 'radio.db'.")