from database import get_db_connection

INITIAL_RADIOS = [
    ("olimpica-barranquilla", "https://playerservices.streamtheworld.com/api/livestream-redirect/OLP_BARRANQUILLAAAC.aac"),
    ("la-reina", "https://playerservices.streamtheworld.com/api/livestream-redirect/RNA_BARRANQUILLAAAC.aac"),
    ("amor-solo-pop", "https://playerservices.streamtheworld.com/api/livestream-redirect/AMOR_BOGOTAAAC.aac"),
    ("exitos-en-ingles", "https://stream.zeno.fm/0r0xa792kwzuv"),
    ("disney-radio-republica-dominicana", "https://stream.zeno.fm/4923415022quv"),
    ("radio-cristiana-colombia", "https://stream.zeno.fm/5224234389uv"),
    ("besame-barranquilla", "https://playerservices.streamtheworld.com/api/livestream-redirect/BESAME_BARRANQUILLAAAC.aac"),
    ("reggaeton-92-3", "https://stream.zeno.fm/6728931029uv"),
    ("mix-barranquilla", "https://playerservices.streamtheworld.com/api/livestream-redirect/MIX_BARRANQUILLAAAC.aac"),
    ("la-kalle", "https://playerservices.streamtheworld.com/api/livestream-redirect/LA_KALLEAAC.aac"),
    ("radio-tiempo-barranquilla", "https://playerservices.streamtheworld.com/api/livestream-redirect/RT_BARRANQUILLAAAC.aac"),
    ("dj-mixes-club", "https://stream.zeno.fm/8812349012uv"),
    ("80s-90s-super-pop-hits", "https://stream.zeno.fm/7734128901uv"),
    ("radio-pasion-cristiana", "https://stream.zeno.fm/9912345678uv"),
    ("himnos-cristianos-del-ayer", "https://stream.zeno.fm/1122334455uv"),
]


def initialize_database():
    """Crea las tablas si no existen y siembra las emisoras iniciales."""
    conn = get_db_connection()
    conn.execute("""
        CREATE TABLE IF NOT EXISTS stations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            slug TEXT UNIQUE NOT NULL,
            stream_url TEXT NOT NULL,
            is_active INTEGER DEFAULT 1
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS play_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            station_slug TEXT NOT NULL,
            played_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            status TEXT NOT NULL
        )
    """)

    for slug, url in INITIAL_RADIOS:
        conn.execute(
            "INSERT OR IGNORE INTO stations (slug, stream_url, is_active) VALUES (?, ?, 1)",
            (slug, url),
        )

    conn.commit()
    conn.close()


if __name__ == "__main__":
    initialize_database()
    print("Base de datos inicializada correctamente.")
