import os
import spotipy
from spotipy.oauth2 import SpotifyOAuth
from spotipy.cache_handler import FlaskSessionCacheHandler
from flask import session

# Minimum scope: we only need to read the user's top items.
SCOPE = "user-top-read"


def get_oauth():
    """Build the Spotify OAuth manager. Tokens are stored in the Flask session."""
    return SpotifyOAuth(
        client_id=os.environ["SPOTIPY_CLIENT_ID"],
        client_secret=os.environ["SPOTIPY_CLIENT_SECRET"],
        redirect_uri=os.environ["SPOTIPY_REDIRECT_URI"],
        scope=SCOPE,
        cache_handler=FlaskSessionCacheHandler(session),
        show_dialog=True,  # show Spotify's account/approval screen so users can switch accounts
    )


def get_spotify():
    """Return an authenticated Spotify client, or None if the user isn't logged in."""
    oauth = get_oauth()
    token = oauth.cache_handler.get_cached_token()
    if not oauth.validate_token(token):
        return None
    return spotipy.Spotify(auth_manager=oauth)

def get_top_tracks(sp, limit=10):
    """Return the user's top tracks as a list of simple dicts."""
    resp = sp.current_user_top_tracks(limit=limit, time_range="medium_term")
    tracks = []
    for item in resp["items"]:
        album = item.get("album", {})            # album might be missing on local files
        tracks.append({
            "id": item.get("id"),                # None if absent — fine, we just won't query it later
            "name": item.get("name", "Unknown"),
            "artists": [artist["name"] for artist in item.get("artists", [])],
            "release_date": album.get("release_date", ""),
        })
    return tracks


def get_top_artists(sp, limit=10):
    """Return the user's top artists, each with their genres."""
    resp = sp.current_user_top_artists(limit=limit, time_range="medium_term")
    artists = []
    for item in resp["items"]:
        artists.append({
            "name": item.get("name", "Unknown"),
            "genres": item.get("genres", []),
        })
    return artists
