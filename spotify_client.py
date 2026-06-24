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
        show_dialog=True,  # always show the approve screen (handy while testing)
    )


def get_spotify():
    """Return an authenticated Spotify client, or None if the user isn't logged in."""
    oauth = get_oauth()
    token = oauth.cache_handler.get_cached_token()
    if not oauth.validate_token(token):
        return None
    return spotipy.Spotify(auth_manager=oauth)
