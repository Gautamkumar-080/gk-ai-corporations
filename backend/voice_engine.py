# -*- coding: utf-8 -*-
import os, re, hashlib, httpx, keyring, edge_tts
from pathlib import Path

SERVICE_NAME = "GautamAICorporation"
CACHE_DIR = Path(__file__).parent.parent / "data" / "voice_cache"
CACHE_DIR.mkdir(parents=True, exist_ok=True)

ELEVEN_MALE_VOICE = "pNInz6obpgDQGcFmaJgB"    # Adam (natural warm male)
ELEVEN_FEMALE_VOICE = "21m00Tcm4TlvDq8ikWAM"  # Rachel (natural expressive female)

def clean_for_speech(text: str) -> str:
    t = text or ""
    t = re.sub(r'https?://\S+', 'link', t)
    t = re.sub(r'[*_`#>\[\]~|]', ' ', t)
    t = re.sub(r'\s+', ' ', t).strip()
    return t[:600]

def transcribe_audio(file_path: str):
    return {"text": "", "language": "hi"}

async def synthesize_speech(text: str, voice: str = "hi-IN-MadhurNeural", rate: str = "+0%"):
    spoken = clean_for_speech(text)
    if not spoken:
        spoken = "Ji Gautam Sir."

    key_hash = hashlib.md5(f"v2|{spoken}|{voice}|{rate}".encode("utf-8")).hexdigest()
    cached_file = CACHE_DIR / f"{key_hash}.mp3"
    if cached_file.exists() and cached_file.stat().st_size > 500:
        return str(cached_file)

    api_key = keyring.get_password(SERVICE_NAME, "elevenlabs_api_key") or os.getenv("ELEVENLABS_API_KEY")

    if api_key:
        is_female = any(f in (voice or "") for f in ["Swara", "Neerja"])
        voice_id = ELEVEN_FEMALE_VOICE if is_female else ELEVEN_MALE_VOICE
        url = f"https://api.elevenlabs.io/v1/text-to-speech/{voice_id}?optimize_streaming_latency=4"
        headers = {
            "xi-api-key": api_key,
            "Content-Type": "application/json",
            "Accept": "audio/mpeg"
        }
        payload = {
            "text": spoken,
            "model_id": "eleven_flash_v2_5",
            "voice_settings": {
                "stability": 0.38,
                "similarity_boost": 0.80,
                "style": 0.35,
                "use_speaker_boost": True
            }
        }
        try:
            async with httpx.AsyncClient(timeout=14.0) as client:
                r = await client.post(url, headers=headers, json=payload)
                if r.status_code == 200 and len(r.content) > 500:
                    cached_file.write_bytes(r.content)
                    return str(cached_file)
        except Exception as e:
            print("ElevenLabs fallback to Edge-TTS:", e)

    try:
        await edge_tts.Communicate(text=spoken, voice=voice or "hi-IN-MadhurNeural", rate=rate).save(str(cached_file))
    except Exception:
        await edge_tts.Communicate(text=spoken, voice="hi-IN-MadhurNeural", rate=rate).save(str(cached_file))
    return str(cached_file)
