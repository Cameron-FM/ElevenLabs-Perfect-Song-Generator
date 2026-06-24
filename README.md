# 🎵 Perfectune AI

**Connect your Spotify, and Perfectune AI composes an original song tuned to your taste.**

It reads your top tracks and artists, enriches them with audio features (tempo, energy,
danceability, valence), uses **Claude** to turn that into a vivid music prompt, and feeds it to
the **ElevenLabs Music API** to generate a brand-new track you can play and download.

> Built as a personal project to explore the ElevenLabs Music API end-to-end.

---

## What it does

1. **Connect Spotify** (OAuth) — read-only access to your listening.
2. **Read your taste** — your top tracks + artists, plus audio features from
   [ReccoBeats](https://reccobeats.com) (a free stand-in for Spotify's now-removed audio-features API).
3. **Summarise it** into one taste profile (genres, average tempo/energy/valence, eras).
4. **Write a prompt** — Claude (`claude-sonnet-4-6`) turns your taste into a music-generation
   prompt. You can edit it before generating.
5. **Generate the song** — ElevenLabs Music (`music_v2`) composes a 30/60/90-second track.
   Play it in the browser, download it, and keep a history of everything you've made.

### A note on the interesting engineering

Spotify **deprecated the Audio Features and Audio Analysis endpoints for new apps** (Nov 2024),
and **removed `popularity` for Development-Mode apps** (Feb 2026). The original design depended on
those. Perfectune AI routes around it: it pulls audio features from **ReccoBeats** and leans on
**Claude** to infer genre/mood from your artists and tracks. It also respects ElevenLabs'
copyright guardrail by instructing Claude never to name real artists/songs in the prompt (and
catches the `bad_prompt` error as a safety net).

---

## Tech stack

- **Python 3.12** + **Flask** (web server & OAuth callback)
- **spotipy** — Spotify OAuth + Web API
- **requests** — ReccoBeats audio features
- **anthropic** — Claude (prompt generation)
- **elevenlabs** — Music API (track generation)
- Plain HTML/CSS/Jinja front end (no framework)

---

## 🚀 Setup guide (from scratch on a new machine)

Beginner-friendly — follow top to bottom.

### 1. Install the prerequisites

- **Python 3.12** — https://www.python.org/downloads/
  On Windows, tick **"Add Python to PATH"** during install.
- **Git** — https://git-scm.com/downloads

Verify in a terminal:
```bash
python --version
git --version
```

### 2. Get the code

```bash
git clone <your-repo-url>
cd "ElevenLabs Perfect Song Generator"
```

### 3. Create a virtual environment & install dependencies

```bash
python -m venv .venv
# Windows (PowerShell):
.venv\Scripts\Activate.ps1
# macOS / Linux:
source .venv/bin/activate

pip install -r requirements.txt
```

> **Windows long-path note:** if `pip install` fails on the `elevenlabs` package with a path /
> filename error, Windows' 260-char path limit is the cause. Easiest fix: create the venv at a
> **short path** instead, e.g. `python -m venv C:\sgvenv`, then use `C:\sgvenv\Scripts\python.exe`
> to run things. (Or enable Long Paths in Windows.)

### 4. Create your accounts & API keys

| Service | Where | What you need |
|---|---|---|
| **Spotify** | [developer.spotify.com/dashboard](https://developer.spotify.com/dashboard) | Create an app → copy **Client ID** + **Client Secret** |
| **Anthropic (Claude)** | [console.anthropic.com](https://console.anthropic.com) | An **API key** (add a little credit) |
| **ElevenLabs** | [elevenlabs.io](https://elevenlabs.io/app/settings/api-keys) | An **API key** — ⚠️ the Music API needs a **paid plan** (Starter ~$5/mo is enough) |

**Spotify app settings (important):**
- Add this exact **Redirect URI**: `http://127.0.0.1:5000/callback`
  (use `127.0.0.1`, not `localhost` — Spotify rejects `localhost`).
- The app starts in **Development Mode**, so under **User Management** add the **email of the
  Spotify account** you'll log in with (otherwise the API returns 403).

### 5. Configure your secrets

Copy the example file to `.env` and fill in your values:

```bash
# Windows:  copy .env.example .env
# macOS/Linux:  cp .env.example .env
```

Edit `.env`:
```
SPOTIPY_CLIENT_ID=your_spotify_client_id
SPOTIPY_CLIENT_SECRET=your_spotify_client_secret
SPOTIPY_REDIRECT_URI=http://127.0.0.1:5000/callback
FLASK_SECRET_KEY=paste_a_random_value_here
ANTHROPIC_API_KEY=your_anthropic_key
ELEVENLABS_API_KEY=your_elevenlabs_key
```

Generate a `FLASK_SECRET_KEY` with:
```bash
python -c "import secrets; print(secrets.token_hex(32))"
```

> 🔒 **`.env` is gitignored — never commit it.** It holds your real secrets.

### 6. Run it

```bash
python app.py
```
Then open **http://127.0.0.1:5000** in your browser, click **Connect Spotify**, and go.

To **switch Spotify accounts**, use the **Sign out** button on the results page (top-right),
then connect again.

### Stopping the app

In the terminal where it's running, press **Ctrl + C**. That shuts the server down.
(If you closed that terminal, the server may still be running in the background — reopen a
terminal and the easiest reset is to close it, or end any lingering `python` process.)

---

## Which values need updating if something changes

- **`SPOTIPY_REDIRECT_URI`** must match the Redirect URI in your Spotify dashboard **exactly**.
- If you change the port from `5000`, update both the redirect URI (here **and** in the Spotify
  dashboard) and the `app.run(... port=...)` line in `app.py`.
- Rotate (regenerate) any API key in its dashboard if it's ever exposed.

---

## How it's organised

```
app.py                # Flask routes: login, callback, result, prompt, generate, refresh
spotify_client.py     # Spotify OAuth + top tracks/artists
reccobeats_client.py  # Audio features (with rate-limit backoff)
taste_profile.py      # Aggregates the data into one taste profile
prompt_builder.py     # Calls Claude to write the music prompt
music_client.py       # Calls ElevenLabs Music to generate the track
templates/            # index, result, loading, error pages (Jinja)
static/style.css      # Styling
generated/            # Output mp3s (gitignored)
```

## Limitations

- Spotify Development-Mode apps allow up to **25 manually-added users** and no longer expose
  `popularity`; artist `genres` are often sparse.
- The data cache and generated-track history live **in memory**, so they reset when the server
  restarts (fine for a personal demo).
- The dev server is for local use, not production.
