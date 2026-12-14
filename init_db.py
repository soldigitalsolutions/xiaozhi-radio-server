import sqlite3

INITIAL_RADIOS = {
    "olimpica-barranquilla": "https://master.letio.com/io/?gs=9102&type=live.mp3",
    "la-reina": "https://playerservices.streamtheworld.com/api/livestream-redirect/RNA_BARRANQUILLAAAC.aac",
    "amor-solo-pop": "https://playerservices.streamtheworld.com/api/livestream-redirect/ACIR03_s01AAC.aac",
    "exitos-en-ingles": "https://playerservices.streamtheworld.com/api/livestream-redirect/ACIR31_s01AAC.aac",
    "disney-radio-republica-dominicana": "https://stream.zeno.fm/zky9fvlfkootv",
    "radio-cristiana-colombia": "https://stream.zeno.fm/a3y646rxcfhvv",
    "besame-barranquilla": "https://playerservices.streamtheworld.com/api/livestream-redirect/BESAME_BARRANQUILLA_SC",
    "reggaeton-92-3": "https://streampanel.online/8495/stream",
    "mix-barranquilla": "https://playerservices.streamtheworld.com/api/livestream-redirect/MIX_BARRANQUILLAAAC.aac?dist=oro_web",
    "la-kalle": "https://playerservices.streamtheworld.com/api/livestream-redirect/LA_KALLE.mp3",
    "radio-tiempo-barranquilla": "https://radio.garden/api/ara/content/listen/bQueuUi0/channel.mp3?1721304580410",
    "dj-mixes-club": "https://radio.djmixes.club/listen/djmixesclub/radio.mp3",
    "80s-90s-super-pop-hits": "https://s4.myradiostream.com:7344/listen.mp3",
    "radio-pasion-cristiana": "https://stream.zeno.fm/ff5at146ctzuv",
    "himnos-cristianos-del-ayer": "https://stream.zeno.fm/vkancadp2v8uv",
}

def initialize_database():
    conn = sqlite3.connect("radio.db")
    cursor = conn.cursor()

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS stations (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        slug TEXT UNIQUE NOT NULL,
        stream_url TEXT NOT NULL,
        is_active INTEGER DEFAULT 1
    )
    """)

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS play_logs (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        station_slug TEXT NOT NULL,
        played_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        status TEXT NOT NULL
    )
    """)

    for slug, url in INITIAL_RADIOS.items():
        cursor.execute(
            "INSERT OR IGNORE INTO stations (slug, stream_url) VALUES (?, ?)",
            (slug, url)
        )

    conn.commit()
    conn.close()

if __name__ == "__main__":
    initialize_database()
    print("Base de datos verificada/inicializada correctamente.")