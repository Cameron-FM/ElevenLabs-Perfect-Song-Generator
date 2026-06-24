import os
from dotenv import load_dotenv
from flask import Flask, render_template, redirect, url_for, request

from spotify_client import get_oauth, get_spotify, get_top_tracks, get_top_artists

from reccobeats_client import get_audio_features
from taste_profile import build_taste_profile
from prompt_builder import build_music_prompt

load_dotenv()  # load keys from .env before we use them

app = Flask(__name__)
app.secret_key = os.environ["FLASK_SECRET_KEY"]  # needed for sessions


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/login")
def login():
    # Step 2 of the flow: send the user to Spotify's authorize page.
    auth_url = get_oauth().get_authorize_url()
    return redirect(auth_url)


@app.route("/callback")
def callback():
    # Step 4: Spotify redirected back with ?code=...; exchange it for a token.
    code = request.args.get("code")
    get_oauth().get_access_token(code)  # caches the token in the session
    return redirect(url_for("result"))


@app.route("/result")
def result():
    sp = get_spotify()
    if sp is None:
        return redirect(url_for("index"))  # not logged in
    profile = sp.current_user()
    tracks = get_top_tracks(sp)
    artists = get_top_artists(sp)

    # Attach ReccoBeats audio features to each track (keyed by Spotify id).
    features = get_audio_features([t["id"] for t in tracks])
    for t in tracks:
        t["features"] = features.get(t["id"])

    taste = build_taste_profile(profile, tracks, artists)
    music_prompt = build_music_prompt(taste)

    return render_template(
        "result.html",
        profile=profile, tracks=tracks, artists=artists,
        taste=taste, music_prompt=music_prompt,
    )


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=True)
