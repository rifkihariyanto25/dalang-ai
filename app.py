import os
import re
import time
from collections import deque
from math import ceil
from threading import Lock

from dotenv import load_dotenv
from flask import Flask, jsonify, render_template, request
from groq import Groq, RateLimitError
from werkzeug.middleware.proxy_fix import ProxyFix

load_dotenv()

app = Flask(__name__)

DEFAULT_MODEL = "qwen/qwen3.6-27b"
PLATFORMS = {
    "YouTube": (
        "Tulis naskah video 3 sampai 5 menit: judul video, pembuka 10 detik, "
        "isi per bagian dengan arahan gambar singkat dalam tanda kurung, lalu penutup."
    ),
    "Instagram": (
        "Tulis carousel 5 sampai 7 slide, tiap slide paling banyak 30 kata, "
        "lalu caption paling banyak 150 kata dan 5 tagar."
    ),
    "Podcast": (
        "Tulis naskah tutur sekitar 5 menit untuk didengar, bukan dilihat: pembuka, "
        "isi per segmen, lalu penutup. Pakai kalimat pendek dan jangan ada arahan gambar."
    ),
}
TONES = ("serius", "santai", "edukatif")
MAX_LAKON_LENGTH = 100
UNKNOWN_LAKON = "TIDAK_DIKENAL"
MAX_REQUESTS = 10
WINDOW_SECONDS = 10 * 60

# Tanpa ini semua pengunjung di belakang proxy terbaca sebagai satu IP
if proxy_count := int(os.getenv("PROXY_COUNT") or 0):
    app.wsgi_app = ProxyFix(app.wsgi_app, x_for=proxy_count, x_proto=0, x_host=0)

# shortcut: hitungan per proses di memori, pindahkan ke Redis bila memakai banyak worker
recent_requests = {}
recent_lock = Lock()


def seconds_until_allowed(ip, now):
    """Catat satu permintaan dan kembalikan 0, atau lama tunggu bila jatahnya habis."""
    with recent_lock:
        for key, times in list(recent_requests.items()):
            while times and times[0] <= now - WINDOW_SECONDS:
                times.popleft()
            if not times:
                del recent_requests[key]
        times = recent_requests.setdefault(ip, deque())
        if len(times) >= MAX_REQUESTS:
            return ceil(times[0] + WINDOW_SECONDS - now)
        times.append(now)
        return 0


def get_groq_client():
    api_key = os.getenv("GROQ_API_KEY")
    if not api_key or api_key == "api_key_kamu_disini":
        raise RuntimeError("GROQ_API_KEY belum dikonfigurasi di file .env")
    return Groq(api_key=api_key)


def clean_story(text):
    """Buang proses berpikir model, termasuk yang terpotong sebelum ceritanya sempat ditulis."""
    return re.sub(r"<think>.*?(</think>|$)", "", text or "", flags=re.DOTALL).strip()


@app.get("/")
def index():
    return render_template(
        "index.html", platforms=list(PLATFORMS), tones=TONES, max_lakon_length=MAX_LAKON_LENGTH
    )


@app.post("/generate")
def generate():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        data = {}
    lakon = " ".join(str(data.get("lakon", "")).split())
    platform = str(data.get("platform", "")).strip()
    tone = str(data.get("tone", "")).strip()

    if not all((lakon, platform, tone)):
        return jsonify({"error": "Lakon, platform, dan tone wajib diisi."}), 400
    if len(lakon) > MAX_LAKON_LENGTH:
        return jsonify({"error": f"Nama lakon paling panjang {MAX_LAKON_LENGTH} karakter."}), 400
    if platform not in PLATFORMS or tone not in TONES:
        return jsonify({"error": "Platform atau tone tidak tersedia."}), 400

    wait = seconds_until_allowed(request.remote_addr, time.monotonic())
    if wait:
        message = f"Terlalu banyak permintaan, coba lagi dalam {ceil(wait / 60)} menit."
        return jsonify({"error": message}), 429, {"Retry-After": str(wait)}

    system_prompt = (
        "Kamu adalah asisten adaptasi cerita wayang Indonesia yang ahli dalam budaya "
        "Jawa dan storytelling modern. Ubah lakon wayang {lakon} menjadi konten "
        "{platform} dengan tone {tone}. Pertahankan nilai filosofi wayang, gunakan "
        "bahasa Indonesia yang segar, sertakan hook pembuka yang menarik, akhiri "
        "dengan ajakan eksplorasi wayang lebih lanjut. Untuk format, cukup pakai judul, "
        "daftar, tebal, dan miring. Jangan memakai tabel. {format_guide} "
        "Pakai tokoh, alur, dan nilai yang memang ada dalam tradisi pedalangan, jangan "
        "mengarang. Kalau kamu tidak mengenal lakon itu, balas hanya dengan {unknown}."
    ).format(
        lakon=lakon,
        platform=platform,
        tone=tone,
        format_guide=PLATFORMS[platform],
        unknown=UNKNOWN_LAKON,
    )

    try:
        response = get_groq_client().chat.completions.create(
            model=os.getenv("GROQ_MODEL") or DEFAULT_MODEL,
            messages=[
                {"role": "system", "content": system_prompt},
                {
                    "role": "user",
                    "content": f"Buatkan konten untuk lakon {lakon} di {platform} dengan tone {tone}.",
                },
            ],
            temperature=0.8,
        )
        result = clean_story(response.choices[0].message.content)
        if not result:
            app.logger.error("Balasan AI kosong")
            return jsonify({"error": "Cerita belum berhasil dibuat, coba lagi."}), 502
        if result.strip("*`\"'. ").startswith(UNKNOWN_LAKON):
            message = "Lakon ini belum dikenali. Periksa ejaannya atau coba lakon lain."
            return jsonify({"error": message}), 422
        return jsonify({"result": result})
    except RateLimitError:
        app.logger.exception("Kuota Groq habis")
        return jsonify({"error": "Kuota AI sedang habis, coba lagi beberapa menit lagi."}), 429
    except Exception:
        # Rincian hanya untuk log server, karena bisa memuat data akun Groq
        app.logger.exception("Gagal membuat konten")
        return jsonify({"error": "Layanan AI sedang bermasalah, coba lagi nanti."}), 502


if __name__ == "__main__":
    app.run()
