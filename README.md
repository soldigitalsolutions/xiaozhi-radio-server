# 📻 Xiaozhi Radio AI — Relay Server

Servidor relay y transcodificador de radio en tiempo real diseñado para robots basados en **ESP32-S3** y clientes web. Convierte transmisiones estándar (AAC/MP3) a **Ogg/Opus (48 kbps, mono)** al vuelo mediante `FFmpeg`, con gestión dinámica de emisoras y persistencia en la nube.

## 🚀 Arquitectura y Stack Tecnológico

* **Backend & Streaming:** Python, Flask, Gunicorn y `FFmpeg`.
* **Persistencia en la Nube:** Adaptador dual (`database.py`) conectado a **Turso (libSQL)** vía API HTTP v2 en producción, y **SQLite** aislado para pruebas locales.
* **Panel Administrativo (`/admin`):** Interfaz web protegida mediante encabezado `X-API-Key` para crear, editar URLs, activar/desactivar, eliminar y probar emisoras en vivo sin redesplegar el servidor.
* **Observabilidad (`/stats`):** Registro de reproducciones e intentos fallidos (`play_logs`) con métricas agregadas en tiempo real.
* **Despliegue y CI/CD:** Contenedor **Docker** desplegado en **Render** con *pipeline* de pruebas automatizadas (`pytest`) en **GitHub Actions**.

## 🔌 Endpoints Principales

| Método | Ruta | Acceso | Descripción |
| :--- | :--- | :--- | :--- |
| `GET` | `/` | Público | Estado del servidor y conteo de emisoras activas. |
| `GET` | `/stations` | Público | Lista en JSON de los `slugs` de emisoras activas. |
| `GET` | `/stream/<radio_id>` | Público | Flujo de audio transcodificado en tiempo real (`audio/ogg`). |
| `GET` | `/stats` | Público | Ranking de emisoras reproducidas y registros de fallos. |
| `GET` | `/admin` | Interfaz Web | Centro de control visual para administración y prueba de audio. |
| `GET` | `/admin/stations` | `X-API-Key` | Catálogo completo (activas e inactivas) con sus URLs de origen. |
| `POST` | `/stations` | `X-API-Key` | Agrega una nueva emisora a la base de datos. |
| `PUT` | `/stations/<radio_id>` | `X-API-Key` | Actualiza la URL o el estado (`is_active`) de una emisora. |
| `DELETE` | `/stations/<radio_id>` | `X-API-Key` | Elimina permanentemente una emisora. |

## ⚙️ Variables de Entorno

Para ejecutar en producción (Render) o localmente mediante un archivo `.env` (ignorado por Git):

    TURSO_DATABASE_URL=libsql://tu-base-de-datos.turso.io
    TURSO_AUTH_TOKEN=tu-token-de-acceso
    ADMIN_API_KEY=tu-clave-maestra-admin

## 🧪 Pruebas Automatizadas (QA)

    pytest -v
