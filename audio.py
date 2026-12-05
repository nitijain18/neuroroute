import os
from dotenv import load_dotenv
from groq import Groq

load_dotenv()
_client = Groq(api_key=os.getenv("GROQ_API_KEY"))
STT_MODEL = os.getenv("STT_MODEL", "whisper-large-v3-turbo")


def transcribe(audio_file):
    """Speech to text using Groq Whisper. Returns the transcript as a string."""
    data = audio_file.getvalue() if hasattr(audio_file, "getvalue") else audio_file.read()
    name = getattr(audio_file, "name", None) or "voice.wav"
    r = _client.audio.transcriptions.create(
        file=(name, data), model=STT_MODEL, language="en")
    return (getattr(r, "text", r) or "").strip()