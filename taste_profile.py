from collections import Counter


def build_taste_profile(profile, tracks, artists):
    """Aggregate the user's listening data into a single summary dict for the LLM."""

    # 1. Genres: flatten every artist's genre list and count how often each appears.
    genre_counter = Counter()
    for a in artists:
        genre_counter.update(a.get("genres", []))
    top_genres = [genre for genre, _count in genre_counter.most_common(6)]

    # 2. Audio features: average each feature across the tracks that have it.
    feature_keys = ["tempo", "energy", "danceability", "valence", "acousticness"]
    sums = {k: 0.0 for k in feature_keys}
    counts = {k: 0 for k in feature_keys}
    for t in tracks:
        feats = t.get("features") or {}
        for k in feature_keys:
            value = feats.get(k)
            if value is not None:
                sums[k] += value
                counts[k] += 1
    averages = {k: round(sums[k] / counts[k], 3) for k in feature_keys if counts[k] > 0}

    # 3. Eras: turn each track's release year into a decade and count them.
    decade_counter = Counter()
    for t in tracks:
        year = t.get("release_date", "")[:4]
        if year.isdigit():
            decade_counter.update([f"{int(year) // 10 * 10}s"])
    top_eras = [decade for decade, _count in decade_counter.most_common(3)]

    # 4. Bundle it all into one dict.
    return {
        "display_name": profile.get("display_name"),
        "top_artists": [a["name"] for a in artists],
        "top_tracks": [t["name"] for t in tracks],
        "top_genres": top_genres,
        "audio_feature_averages": averages,
        "eras": top_eras,
    }
