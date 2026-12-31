# -*- coding: utf-8 -*-
import io, re, httpx, edge_tts
from fastapi import APIRouter, Form
from fastapi.responses import StreamingResponse
import ai_engine

router = APIRouter()

# Natural Indian voices (Male & Female)
ELEVEN_VOICES = {
    "female": "21m00Tcm4TlvDq8ikWAM",  # Rachel / multilingual v2.5
    "male":   "pNInz6obpgDQGcFmaJgB"   # Adam / multilingual v2.5
}

def _clean_for_speech(text: str) -> str:
    # Remove markdown, emojis, URLs, symbols so voice sounds 100% human
    t = re.sub(r"https?://\S+", "", text or "")
    t = re.sub(r"[*_`#~>|]+", " ", t)
    t = re.sub(r"\s+", " ", t).strip()
    return t[:500]

@router.post("/api/voice/natural-tts")
async def natural_tts(
    text: str = Form(...),
    voice: str = Form("hi-IN-SwaraNeural"),
    rate: str = Form("+4%")
):
    clean = _clean_for_speech(text)
    if not clean:
        clean = "जी, बताइए।"

    # 1) Try ElevenLabs Flash v2.5 first (most human-like Hindi/Hinglish) if key exists
    el_key = ai_engine.get_api_key("elevenlabs")
    if el_key and len(el_key.strip()) > 10:
        is_fem = any(k in (voice or "").lower() for k in ("swara", "neerja", "female"))
        vid = ELEVEN_VOICES["female"] if is_fem else ELEVEN_VOICES["male"]
        try:
            async with httpx.AsyncClient(timeout=12.0) as client:
                r = await client.post(
                    f"https://api.elevenlabs.io/v1/text-to-speech/{vid}/stream",
                    headers={"xi-api-key": el_key.strip(), "Content-Type": "application/json"},
                    json={
                        "text": clean,
                        "model_id": "eleven_flash_v2_5",
                        "voice_settings": {"stability": 0.45, "similarity_boost": 0.78, "style": 0.35, "use_speaker_boost": True}
                    }
                )
                if r.status_code == 200 and len(r.content) > 500:
                    return StreamingResponse(io.BytesIO(r.content), media_type="audio/mpeg")
        except Exception:
            pass

    # 2) Ultra-clean Edge-TTS Neural Hindi fallback (Free, ₹0 cost, low latency)
    use_voice = voice if (voice and "Neural" in voice) else "hi-IN-SwaraNeural"
    comm = edge_tts.Communicate(clean, use_voice, rate=rate)
    buf = io.BytesIO()
    async for chunk in comm.stream():
        if chunk["type"] == "audio":
            buf.write(chunk["data"])
    buf.seek(0)
    return StreamingResponse(buf, media_type="audio/mpeg")