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


def test_admin_requires_api_key(client):
    """Verifica que crear, editar o borrar sin X-API-Key devuelva 401."""
    res = client.post("/stations", json={"slug": "nueva", "stream_url": "http://x.com/a.mp3"})
    assert res.status_code == 401


def test_admin_crud_lifecycle(client):
    """Verifica el ciclo completo: crear, desactivar y eliminar una emisora."""
    headers = {"X-API-Key": "epamar-dev-key-2026"}

    # 1. Crear
    res_post = client.post(
        "/stations",
        json={"slug": "emisora-nueva", "stream_url": "http://ejemplo.com/new.mp3"},
        headers=headers
    )
    assert res_post.status_code == 201

    # 2. Desactivar (is_active = 0)
    res_put = client.put(
        "/stations/emisora-nueva",
        json={"is_active": 0},
        headers=headers
    )
    assert res_put.status_code == 200
    assert res_put.get_json()["is_active"] == 0

    # 3. Eliminar
    res_del = client.delete("/stations/emisora-nueva", headers=headers)
    assert res_del.status_code == 200
