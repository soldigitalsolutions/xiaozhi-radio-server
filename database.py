import os
import sqlite3
import requests

DB_PATH = "radio.db"


def load_local_env():
    """Carga variables desde .env si existe en el directorio local."""
    if os.path.exists(".env"):
        with open(".env", "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith("#") and "=" in line:
                    k, v = line.split("=", 1)
                    os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))


load_local_env()


class TursoCursor:
    """Emula un cursor estándar de sqlite3 sobre la API HTTP v2 de Turso."""
    def __init__(self, rows=None, rowcount=0):
        self._rows = rows or []
        self.rowcount = rowcount

    def fetchall(self):
        return self._rows

    def fetchone(self):
        return self._rows[0] if self._rows else None


class TursoConnection:
    """Conexión persistente a Turso (libSQL) vía HTTPS sin compilar Rust."""
    def __init__(self, url, token):
        self.http_url = url.replace("libsql://", "https://").rstrip("/") + "/v2/pipeline"
        self.headers = {
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
        }

    def _convert_arg(self, val):
        if val is None:
            return {"type": "null"}
        if isinstance(val, bool):
            return {"type": "integer", "value": "1" if val else "0"}
        if isinstance(val, int):
            return {"type": "integer", "value": str(val)}
        if isinstance(val, float):
            return {"type": "float", "value": val}
        return {"type": "text", "value": str(val)}

    def _parse_val(self, cell):
        t = cell.get("type")
        if t == "null":
            return None
        if t == "integer":
            return int(cell["value"])
        if t == "float":
            return float(cell["value"])
        return cell.get("value")

    def execute(self, sql, params=()):
        stmt = {"sql": sql}
        if params:
            stmt["args"] = [self._convert_arg(p) for p in params]

        payload = {"requests": [{"type": "execute", "stmt": stmt}, {"type": "close"}]}
        resp = requests.post(self.http_url, json=payload, headers=self.headers, timeout=15)
        resp.raise_for_status()
        data = resp.json()

        first = data["results"][0]
        if first["type"] == "error":
            err_msg = first["error"].get("message", "Turso SQL error")
            if "UNIQUE constraint failed" in err_msg:
                raise sqlite3.IntegrityError(err_msg)
            raise RuntimeError(err_msg)

        result = first["response"]["result"]
        cols = [c["name"] for c in result.get("cols", [])]
        rows = []
        for raw_row in result.get("rows", []):
            parsed = [self._parse_val(cell) for cell in raw_row]
            rows.append(dict(zip(cols, parsed)))

        return TursoCursor(rows=rows, rowcount=result.get("affected_row_count", 0))

    def commit(self):
        pass  # Turso HTTP auto-confirma cada sentencia execute

    def close(self):
        pass


def get_db_connection(force_local_path=None):
    """Devuelve conexión a Turso si hay credenciales, o SQLite local en pruebas."""
    if force_local_path:
        conn = sqlite3.connect(force_local_path)
        conn.row_factory = sqlite3.Row
        return conn

    turso_url = os.environ.get("TURSO_DATABASE_URL", "").strip()
    turso_token = os.environ.get("TURSO_AUTH_TOKEN", "").strip()

    if turso_url and turso_token:
        return TursoConnection(turso_url, turso_token)

    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn
