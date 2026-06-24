import os
from anthropic import Anthropic

client = Anthropic(api_key=os.environ["ANTHROPIC_API_KEY"])

MODEL = "claude-sonnet-4-6"

def build_music_prompt(taste):
    """Ask Claude to turn a taste profile into a vivid ElevenLabs music prompt."""
    instructions = f"""Here is a listener's music taste, derived from their Spotify account:

Top artists: {", ".join(taste["top_artists"]) or "unknown"}
Top tracks: {", ".join(taste["top_tracks"]) or "unknown"}
Genres (often sparse/empty): {", ".join(taste["top_genres"]) or "none provided"}
Eras: {", ".join(taste["eras"]) or "unknown"}
Average audio features (0-1 scales, tempo in BPM): {taste["audio_feature_averages"]}

Write a single, vivid music-generation prompt (2-3 sentences) describing the PERFECT
track for this listener, to feed an AI music generator.

Infer the genre, mood, instrumentation, tempo feel and vocal style from the artists and
tracks listed above.

STRICT RULES:
- Do NOT mention any artist, band, or song name. Describe the SOUND itself, never references.
- Be concrete about genre, mood, instrumentation, tempo, and vocal style.
- Output ONLY the prompt text — no preamble, no quotation marks, no explanation."""

    message = client.messages.create(
        model=MODEL,
        max_tokens=400,
        messages=[{"role": "user", "content": instructions}],
    )
    return message.content[0].text.strip()
