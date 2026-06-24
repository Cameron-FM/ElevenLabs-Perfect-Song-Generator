import time
import requests

BASE = "https://api.reccobeats.com"

# The audio-feature fields we'll actually use to describe the user's taste.
FEATURE_KEYS = ["tempo", "energy", "danceability", "valence", "acousticness"]


def _get_with_backoff(url, params=None, max_retries=4):
    """GET a URL, retrying with exponential backoff if we hit HTTP 429 (rate limited)."""
    delay = 1.0
    for attempt in range(max_retries):
        resp = requests.get(url, params=params, timeout=15)
        if resp.status_code == 429:
            wait = float(resp.headers.get("Retry-After", delay))
            time.sleep(wait)
            delay *= 2          # double the wait each time: 1s, 2s, 4s...
            continue
        return resp
    return resp                 # give up after max_retries, return last response

def get_audio_features(spotify_track_ids):
    """Given Spotify track IDs, return {spotify_id: {feature: value, ...}} via ReccoBeats.
    Tracks ReccoBeats can't find are simply skipped."""
    ids = [tid for tid in spotify_track_ids if tid]   # drop any None ids
    if not ids:
        return {}

    # Step 1: translate Spotify IDs -> ReccoBeats track objects (one batch call).
    resp = _get_with_backoff(f"{BASE}/v1/track", params={"ids": ",".join(ids)})
    if resp.status_code != 200:
        return {}
    items = resp.json().get("content", [])

    # Step 2: for each found track, fetch its audio features and key it by Spotify id.
    features_by_id = {}
    for item in items:
        rb_id = item.get("id")
        spotify_id = item.get("href", "").rstrip("/").split("/")[-1]
        if not rb_id or not spotify_id:
            continue
        feat_resp = _get_with_backoff(f"{BASE}/v1/track/{rb_id}/audio-features")
        if feat_resp.status_code != 200:
            continue
        data = feat_resp.json()
        features_by_id[spotify_id] = {key: data.get(key) for key in FEATURE_KEYS}

    return features_by_id
