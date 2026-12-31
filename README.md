# Dalang.AI

Dalang.AI is a Flask-based web application that adapts Indonesian wayang (shadow puppet) stories, known as lakon, into digital content. Users choose a platform and tone, and Groq AI then generates a story with an opening hook, wayang philosophical values, and an invitation to explore wayang further.

## Features

- Wayang story adaptation form
- Content platforms, each with its own format: video script (YouTube), carousel and caption (Instagram), and spoken script (Podcast)
- Content tones: serious, casual, and educational
- Groq API integration
- Shadow-play interface: a real wayang kulit puppet shows its shadow side, and its gold side appears under the lamp and when the story is ready
- Input validation and error messages on both the frontend and backend

## Technologies

- Python 3.11+
- Flask
- Groq Python SDK
- python-dotenv
- HTML, CSS, and JavaScript

## Project Structure

```text
.
├── app.py
├── requirements.txt
├── test_app.py
├── .env                 # local configuration, not committed
├── templates/
│   └── index.html
└── static/
    ├── script.js
    ├── style.css
    ├── wayang*.webp     # puppet cut out from the museum photos
    └── funnel-*         # fonts and their license
```

## Installation

1. Clone the repository and enter the project folder.

2. Create a virtual environment:

   ```powershell
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   ```

3. Install the dependencies:

   ```powershell
   pip install -r requirements.txt
   ```

4. Create or edit the `.env` file:

   ```env
   GROQ_API_KEY=your_groq_api_key
   # Optional, defaults to qwen/qwen3.6-27b
   GROQ_MODEL=
   # Number of reverse proxies in front of the app, 0 when there is none
   PROXY_COUNT=0
   ```

   You can create an API key through the [Groq Console](https://console.groq.com/keys).

## Running the Application

```powershell
python app.py
```

Open this address in a browser:

```text
http://127.0.0.1:5000
```

To reload on code changes while developing, set `$env:FLASK_DEBUG = 1` first. Never turn it on for a public server.

## Tests

```powershell
python -m unittest
```

## API

### `POST /generate`

Creates a content adaptation based on the story (`lakon`), platform, and tone.

Request:

```json
{
  "lakon": "Bima Suci",
  "platform": "YouTube",
  "tone": "edukatif"
}
```

Example using PowerShell:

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

Successful response:

```json
{
  "result": "AI-generated adapted content..."
}
```

`platform` is `YouTube`, `Instagram`, or `Podcast`, and `tone` is `serius`, `santai`, or `edukatif`. `lakon` is at most 100 characters. If any input is empty or invalid, the API returns status `400`. If the AI does not recognize the `lakon`, it returns `422`. If a problem occurs while contacting Groq or the story comes back empty, the API returns status `502`, or `429` when the Groq quota is used up. The details are written to the server log only.

Each IP address can create 10 stories every 10 minutes. After that the API returns `429` with a `Retry-After` header.

## Security

- Behind a reverse proxy, set `PROXY_COUNT` so the request limit sees each visitor instead of the proxy. Keep it at `0` without one, because visitors could then fake their address.
- Set a spending limit in the Groq Console as a second safeguard.
- Do not commit the `.env` file or share the API key.
- If an API key has been exposed or shared, revoke it in the Groq Console immediately and create a new one.
- Use a production WSGI server for deployment, not the Flask development server.

## Credits

- Puppet: [Arjuna Bertapa](https://artgallery.yale.edu/collections/objects/236333) by Ki Kertiwanda and Ki Bekel Prawirasucitra, Yogyakarta, 1913. Yale University Art Gallery, public domain. Background removed for this project.
- Fonts: Funnel Display and Funnel Sans, [SIL Open Font License 1.1](static/funnel-OFL.txt).

## License

This project was created for learning and hackathon purposes.

[MIT License](LICENSE). Copyright (c) 2026 Rifki Aditya Hariyanto. Keep this copyright notice when you copy or reuse the code.
