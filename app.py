import subprocess
from flask import Flask, Response, abort, jsonify

app = Flask(__name__)

# Catálogo de emisoras: claves en formato slug (sin tildes ni espacios) para URLs limpias
RADIOS = {
    # --- Emisoras originales ---
    "olimpica-barranquilla": (
        "https://master.letio.com/io/?gs=9102&type=live.mp3"
    ),
    "la-reina": (
        "https://playerservices.streamtheworld.com/api/livestream-redirect/RNA_BARRANQUILLAAAC.aac"
    ),
    "amor-solo-pop": (
        "https://playerservices.streamtheworld.com/api/livestream-redirect/ACIR03_s01AAC.aac"
    ),
    "exitos-en-ingles": (
        "https://playerservices.streamtheworld.com/api/livestream-redirect/ACIR31_s01AAC.aac"
    ),
    "disney-radio-republica-dominicana": (
        "https://stream.zeno.fm/zky9fvlfkootv"
    ),
    "radio-cristiana-colombia": (
        "https://stream.zeno.fm/a3y646rxcfhvv"
    ),
    "besame-barranquilla": (
        "https://playerservices.streamtheworld.com/api/livestream-redirect/BESAME_BARRANQUILLA_SC"
    ),

    # --- Nuevas emisoras integradas ---
    "reggaeton-92-3": (
        "https://streampanel.online/8495/stream"
    ),
    "mix-barranquilla": (
        "https://playerservices.streamtheworld.com/api/livestream-redirect/MIX_BARRANQUILLAAAC.aac?dist=oro_web"
    ),
    "la-kalle": (
        "https://playerservices.streamtheworld.com/api/livestream-redirect/LA_KALLE.mp3"
    ),
    "radio-tiempo-barranquilla": (
        "https://radio.garden/api/ara/content/listen/bQueuUi0/channel.mp3?1721304580410"
    ),
    "dj-mixes-club": (
        "https://radio.djmixes.club/listen/djmixesclub/radio.mp3"
    ),
    "80s-90s-super-pop-hits": (
        "https://s4.myradiostream.com:7344/listen.mp3"
    ),
    "radio-pasion-cristiana": (
        "https://stream.zeno.fm/ff5at146ctzuv"
    ),
    "himnos-cristianos-del-ayer": (
        "https://stream.zeno.fm/vkancadp2v8uv"
    ),
}


@app.route("/")
def index():
    return (
        f"Servidor Relay de Radio Activo ({len(RADIOS)} emisoras disponibles). "
        "Usa /stream/<radio_id> o consulta /stations"
    )


@app.route("/stations")
def list_stations():
    """Endpoint auxiliar para consultar el catálogo de IDs disponibles."""
    return jsonify({
        "total": len(RADIOS),
        "stations": list(RADIOS.keys())
    })


@app.route("/stream/<radio_id>")
def stream(radio_id):
    if radio_id not in RADIOS:
        return abort(404, description="Emisora no encontrada")

    radio_url = RADIOS[radio_id]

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


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=10000)
