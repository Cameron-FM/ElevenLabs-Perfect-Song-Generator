import os
import uuid
from elevenlabs.client import ElevenLabs
from elevenlabs.core.api_error import ApiError

client = ElevenLabs(api_key=os.environ["ELEVENLABS_API_KEY"])

OUTPUT_DIR = "generated"
MODEL = "music_v2"


def _compose(prompt, length_ms):
    """One call to the ElevenLabs Music API. Returns a stream of audio chunks."""
    return client.music.compose(prompt=prompt, music_length_ms=length_ms, model_id=MODEL)


def generate_track(prompt, length_ms=30000):
    """Generate a track from a text prompt, save it as an mp3, and return the filename."""
    os.makedirs(OUTPUT_DIR, exist_ok=True)

    try:
        track = _compose(prompt, length_ms)
    except ApiError as e:
        # Copyright guardrail: if the prompt slipped in something protected, ElevenLabs
        # rejects it with a 'bad_prompt' error AND hands back a safe rewrite to use instead.
        detail = e.body.get("detail", {}) if isinstance(e.body, dict) else {}
        if detail.get("status") == "bad_prompt":
            suggestion = detail.get("data", {}).get("prompt_suggestion")
            if not suggestion:
                raise
            track = _compose(suggestion, length_ms)
        else:
            raise

    filename = f"{uuid.uuid4().hex}.mp3"
    path = os.path.join(OUTPUT_DIR, filename)
    with open(path, "wb") as f:
        for chunk in track:
            f.write(chunk)
    return filename
