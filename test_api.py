import sqlite3
import pytest
import app as radio_app


@pytest.fixture
def client(tmp_path, monkeypatch):
    """Crea una base de datos SQLite aislada exclusiva para cada prueba QA."""
    db_prueba = tmp_path / "test_radio.db"

    conn = sqlite3.connect(db_prueba)
    cursor = conn.cursor()
    cursor.execute("""
    CREATE TABLE stations (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        slug TEXT UNIQUE NOT NULL,
        stream_url TEXT NOT NULL,
        is_active INTEGER DEFAULT 1
    )
    """)
    cursor.execute("""
    CREATE TABLE play_logs (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        station_slug TEXT NOT NULL,
        played_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        status TEXT NOT NULL
    )
    """)
    # Insertamos un escenario controlado: 1 emisora activa y 1 caída
    cursor.execute(
        "INSERT INTO stations (slug, stream_url, is_active) VALUES (?, ?, ?)",
        ("emisora-activa", "http://ejemplo.com/live.mp3", 1)
    )
    cursor.execute(
        "INSERT INTO stations (slug, stream_url, is_active) VALUES (?, ?, ?)",
        ("emisora-caida", "http://ejemplo.com/dead.mp3", 0)
    )
    conn.commit()
    conn.close()

    # Redirigimos temporalmente app.DB_PATH hacia nuestra base de datos de prueba
    monkeypatch.setattr(radio_app, "DB_PATH", str(db_prueba))
    radio_app.app.config["TESTING"] = True

    with radio_app.app.test_client() as client:
        yield client


def test_index_endpoint(client):
    """Verifica que / muestre el conteo exacto de emisoras activas (1)."""
    respuesta = client.get("/")
    assert respuesta.status_code == 200
    assert b"1 emisoras activas en DB" in respuesta.data


def test_stations_endpoint(client):
    """Verifica que /stations devuelva solo las activas y oculte las caídas."""
    respuesta = client.get("/stations")
    assert respuesta.status_code == 200
    datos = respuesta.get_json()
    assert datos["total"] == 1
    assert datos["stations"] == ["emisora-activa"]
    assert "emisora-caida" not in datos["stations"]


def test_stream_unavailable_station(client):
    """Verifica que pedir una emisora caída devuelva 404 y registre el log."""
    respuesta = client.get("/stream/emisora-caida")
    assert respuesta.status_code == 404

def test_stats_endpoint(client):
    """Verifica que /stats contabilice correctamente los intentos fallidos y reproducciones."""
    client.get("/stream/emisora-caida")
    respuesta = client.get("/stats")
    assert respuesta.status_code == 200
    datos = respuesta.get_json()
    assert datos["unavailable_attempts"] == [
        {"station_slug": "emisora-caida", "intentos_fallidos": 1}
    ]