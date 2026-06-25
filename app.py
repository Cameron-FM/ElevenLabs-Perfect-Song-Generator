import os
import json
from dotenv import load_dotenv

load_dotenv()  # MUST run before importing modules that read env vars at import time

from flask import (
    Flask, render_template, redirect, url_for, request, session, send_from_directory
)

from spotipy.exceptions import SpotifyException

from spotify_client import get_oauth, get_spotify, get_top_tracks, get_top_artists
from reccobeats_client import get_audio_features
from taste_profile import build_taste_profile
from prompt_builder import build_music_prompt
from music_client import generate_track, OUTPUT_DIR

app = Flask(__name__)
app.secret_key = os.environ["FLASK_SECRET_KEY"]


def error_page(message, status=500):
    """Render a friendly error page instead of a raw stack trace."""
    return render_template("error.html", message=message), status

# Simple in-memory cache of the heavy Spotify+ReccoBeats data, keyed by Spotify user id.
# Avoids re-fetching (which is slow) on every page load. Fine for a single-user demo.
_DATA_CACHE = {}

# History of generated tracks per user: {uid: [{"filename": ..., "prompt": ...}, ...]}.
# Kept server-side so it survives refreshes and doesn't bloat the session cookie.
_SONG_HISTORY = {}

# Allowed song lengths (ms) the user can pick on the Generate form.
ALLOWED_LENGTHS = {30000, 60000, 90000}


@app.route("/")
def index():
    # If the user is already authenticated, let them jump straight back in.
    logged_in = get_spotify() is not None
    return render_template("index.html", logged_in=logged_in)


@app.route("/login")
def login():
    auth_url = get_oauth().get_authorize_url()
    return redirect(auth_url)


@app.route("/callback")
def callback():
    # Spotify sends ?error=... (e.g. access_denied) instead of a code when the account
    # isn't allowed to authorize — most often because it's not on the app's allowlist
    # (Development Mode → User Management). Handle that explicitly.
    error = request.args.get("error")
    code = request.args.get("code")
    if error or not code:
        return error_page(
            "Spotify didn't authorize this account. In Development Mode, only accounts you've "
            "added under your Spotify app's User Management can sign in. Add this account's email "
            "there, then try connecting again. "
            "(Spotify said: " + (error or "no authorization code returned") + ".)",
            status=400,
        )
    try:
        get_oauth().get_access_token(code)
    except Exception:
        return error_page("We couldn't complete the Spotify sign-in. Please try connecting again.")
    return redirect(url_for("result"))


@app.route("/logout")
def logout():
    # Clear the session (Spotify token + prompt) so the user can sign out / switch accounts.
    session.clear()
    return redirect(url_for("index"))


@app.route("/result")
def result():
    sp = get_spotify()
    if sp is None:
        return redirect(url_for("index"))

    try:
        profile = sp.current_user()      # fast: just the profile
    except SpotifyException:
        session.clear()                  # token likely expired/revoked → re-auth
        return redirect(url_for("index"))

    uid = profile["id"]
    session["uid"] = uid                 # remember it so /generate can key the history

    # If we haven't fetched this user's data yet, show a loading screen first.
    # That page immediately re-requests /result?fetch=1, and the browser keeps
    # the spinner on screen while the slow fetch below runs.
    if uid not in _DATA_CACHE and not request.args.get("fetch"):
        return render_template("loading.html")

    if uid not in _DATA_CACHE:
        try:
            tracks = get_top_tracks(sp)
            artists = get_top_artists(sp)
            features = get_audio_features([t["id"] for t in tracks])
            for t in tracks:
                t["features"] = features.get(t["id"])
            taste = build_taste_profile(profile, tracks, artists)
        except SpotifyException:
            session.clear()
            return redirect(url_for("index"))
        except Exception:
            return error_page("We couldn't load your Spotify data right now. Please try again in a moment.")
        _DATA_CACHE[uid] = {"tracks": tracks, "artists": artists, "taste": taste}

    data = _DATA_CACHE[uid]
    return render_template(
        "result.html",
        profile=profile,
        tracks=data["tracks"], artists=data["artists"], taste=data["taste"],
        music_prompt=session.get("music_prompt"),
        song_history=_SONG_HISTORY.get(uid, []),
    )


@app.route("/refresh")
def refresh():
    # Re-pull fresh Spotify data and clear any existing prompt/song, without re-auth.
    sp = get_spotify()
    if sp is None:
        return redirect(url_for("index"))
    uid = sp.current_user()["id"]
    _DATA_CACHE.pop(uid, None)
    session.pop("music_prompt", None)
    session.pop("song_filename", None)
    return redirect(url_for("result"))


@app.route("/prompt", methods=["POST"])
def make_prompt():
    # The taste profile arrives in a hidden form field from the results page.
    taste_json = request.form.get("taste")
    if not taste_json:
        return redirect(url_for("result"))
    taste = json.loads(taste_json)
    try:
        session["music_prompt"] = build_music_prompt(taste)   # the one Claude call
    except Exception:
        return error_page("We couldn't create your music prompt — the AI service may be busy or unavailable. Please try again.")
    session.pop("song_filename", None)   # a fresh prompt invalidates any old song
    return redirect(url_for("result"))


@app.route("/generate", methods=["POST"])
def generate():
    # Use the (possibly edited) prompt text submitted from the textarea.
    prompt = request.form.get("prompt", "").strip()
    if not prompt:
        return redirect(url_for("result"))

    # Read the chosen length, falling back to 60s if it's missing or not allowed.
    try:
        length_ms = int(request.form.get("length_ms", 60000))
    except ValueError:
        length_ms = 60000
    if length_ms not in ALLOWED_LENGTHS:
        length_ms = 60000

    session["music_prompt"] = prompt
    try:
        filename = generate_track(prompt, length_ms=length_ms)
    except Exception:
        return error_page("We couldn't generate your song. The prompt may have been rejected, or your ElevenLabs account may be out of credits. Try editing the prompt and generating again.")

    # Save this track to the user's history so previous tracks stay available.
    uid = session.get("uid")
    if uid:
        _SONG_HISTORY.setdefault(uid, []).append(
            {"filename": filename, "prompt": prompt, "length_ms": length_ms}
        )

    return redirect(url_for("result"))


@app.route("/generated/<path:filename>")
def generated_file(filename):
    # Serve generated mp3s so the browser can stream or download them.
    return send_from_directory(OUTPUT_DIR, filename)


@app.errorhandler(404)
def not_found(_e):
    return error_page("That page doesn't exist.", status=404)


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=True)