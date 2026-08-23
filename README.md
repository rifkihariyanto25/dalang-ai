# Dalang.AI

Dalang.AI adalah aplikasi web berbasis Flask untuk mengadaptasi lakon wayang Indonesia menjadi konten digital. Pengguna dapat memilih platform dan tone, kemudian Groq AI akan menghasilkan cerita dengan hook pembuka, nilai filosofi wayang, serta ajakan untuk mengeksplorasi wayang lebih lanjut.

## Fitur

- Form adaptasi lakon wayang
- Platform konten: YouTube, Instagram, dan Podcast
- Tone konten: serius, santai, dan edukatif
- Integrasi Groq API
- Antarmuka responsif dengan nuansa Jawa, navy, dan gold
- Validasi input dan pesan error pada frontend maupun backend

## Teknologi

- Python 3.11+
- Flask
- Groq Python SDK
- python-dotenv
- HTML, CSS, dan JavaScript

## Struktur Project

```text
.
├── app.py
├── requirements.txt
├── .env                 # konfigurasi lokal, tidak di-commit
├── templates/
│   └── index.html
└── static/
    ├── script.js
    └── style.css
```

## Instalasi

1. Clone repository dan masuk ke folder project.

2. Buat virtual environment:

   ```powershell
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   ```

3. Install dependency:

   ```powershell
   pip install -r requirements.txt
   ```

4. Buat atau edit file `.env`:

   ```env
   GROQ_API_KEY=your_groq_api_key
   ```

   API key dapat dibuat melalui [Groq Console](https://console.groq.com/keys).

## Menjalankan Aplikasi

```powershell
python app.py
```

Buka alamat berikut di browser:

```text
http://127.0.0.1:5000
```

## API

### `POST /generate`

Membuat adaptasi konten berdasarkan lakon, platform, dan tone.

Request:

```json
{
  "lakon": "Bima Suci",
  "platform": "YouTube",
  "tone": "edukatif"
}
```

Contoh menggunakan PowerShell:

```powershell
$body = @{
  lakon = "Bima Suci"
  platform = "YouTube"
  tone = "edukatif"
} | ConvertTo-Json

Invoke-RestMethod `
  -Uri "http://127.0.0.1:5000/generate" `
  -Method Post `
  -ContentType "application/json" `
  -Body $body
```

Respons berhasil:

```json
{
  "result": "Konten adaptasi yang dihasilkan AI..."
}
```

Jika ada input yang kosong, API mengembalikan status `400`. Jika terjadi masalah saat menghubungi Groq, API mengembalikan status `502` dengan pesan error.

## Keamanan

- Jangan commit file `.env` atau membagikan API key.
- Jika API key terlanjur terlihat atau dibagikan, segera revoke di Groq Console dan buat key baru.
- Gunakan server WSGI production saat deployment, bukan Flask development server.

## Lisensi

Project ini dibuat untuk kebutuhan pembelajaran dan hackathon.
