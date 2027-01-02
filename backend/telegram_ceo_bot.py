
# __SMART_AUTO_IMAGE_V1__
import os as _os, re as _re, requests as _req

def _gk_is_image_request(txt: str) -> bool:
    t = (txt or "").lower()
    if t.startswith("/"):
        return False
    img_words = ["thumbnail", "thumb", "image", "photo", "poster", "banner", "pic", "picture", "इमेज", "फोटो", "थंबनेल", "पोस्टर"]
    act_words = ["bana", "banao", "create", "generate", "make", "de", "do", "बना", "बनाओ", "दो", "चाहिए"]
    return any(w in t for w in img_words) and (any(a in t for a in act_words) or len(t.split()) <= 5)

def _gk_send_photo_file(chat_id, file_path: str, caption: str = ""):
    tok = _os.getenv("TELEGRAM_BOT_TOKEN", "").strip()
    if not tok or not file_path or not _os.path.exists(file_path):
        return False
    url = f"https://api.telegram.org/bot{tok}/sendPhoto"
    with open(file_path, "rb") as img:
        r = _req.post(url, data={"chat_id": chat_id, "caption": caption[:900]}, files={"photo": img}, timeout=30)
    return r.ok

def _gk_auto_make_image(prompt: str) -> str:
    # 1. Try existing employee_tools_engine thumbnail generator
    try:
        import employee_tools_engine as ete
        if hasattr(ete, "create_thumbnail"):
            res = ete.create_thumbnail(prompt)
            if isinstance(res, dict) and res.get("path") and _os.path.exists(res["path"]):
                return res["path"]
            if isinstance(res, str) and _os.path.exists(res):
                return res
    except Exception:
        pass
    # 2. Clean Pillow HD Thumbnail Fallback (always works 100%)
    from PIL import Image, ImageDraw, ImageFont
    out_dir = _os.path.join("workspace", "thumbnails")
    _os.makedirs(out_dir, exist_ok=True)
    out_path = _os.path.join(out_dir, f"auto_thumb_{abs(hash(prompt)) % 100000}.png")
    img = Image.new("RGB", (1280, 720), (15, 23, 42))
    draw = ImageDraw.Draw(img)
    for y in range(720):
        c = int(15 + (y / 720) * 35)
        draw.line([(0, y), (1280, y)], fill=(c, 20, 60 + int((y / 720) * 40)))
    draw.rectangle([(40, 40), (1240, 680)], outline=(56, 189, 248), width=6)
    clean_title = _re.sub(r"(?i)(ak|ek|yt|youtube|thumbnail|image|photo|bana\s*ke\s*do|banao|create|generate|please|pls)", "", prompt).strip()
    if not clean_title:
        clean_title = "GAUTAM AI CORPORATION"
    try:
        font_big = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 64)
        font_sm = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 34)
    except Exception:
        font_big = ImageFont.load_default()
        font_sm = ImageFont.load_default()
    draw.text((90, 120), "GAUTAM AI STUDIO", fill=(56, 189, 248), font=font_sm)
    draw.text((90, 260), clean_title[:36].upper(), fill=(255, 255, 255), font=font_big)
    draw.text((90, 560), "Generated 24x7 by Gautam AI Super-Brain", fill=(148, 163, 184), font=font_sm)
    img.save(out_path)
    return out_path

# -*- coding: utf-8 -*-
import os, json, urllib.request
from pathlib import Path
from fastapi import APIRouter, Request

router = APIRouter()
ROOT_DIR = Path(__file__).resolve().parent.parent
CEO_ID_FILE = ROOT_DIR / "data" / "telegram_ceo_id.txt"
CEO_ID_FILE.parent.mkdir(parents=True, exist_ok=True)

def _tg_send(chat_id: int, text: str):
    token = (os.getenv("TELEGRAM_BOT_TOKEN") or "").strip()
    if not token:
        return
    url = f"https://api.telegram.org/bot{token}/sendMessage"
    payload = {"chat_id": chat_id, "text": text[:4000]}
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST"
    )
    try:
        urllib.request.urlopen(req, timeout=8).read()
    except Exception:
        pass

def _get_or_lock_ceo(chat_id: int) -> bool:
    env_id = (os.getenv("TELEGRAM_CEO_CHAT_ID") or "").strip()
    if env_id:
        return str(chat_id) == env_id
    if CEO_ID_FILE.exists():
        saved = CEO_ID_FILE.read_text(encoding="utf-8").strip()
        return str(chat_id) == saved
    CEO_ID_FILE.write_text(str(chat_id), encoding="utf-8")
    return True

@router.post("/api/telegram/webhook")
async def telegram_webhook(request: Request):
    data = await request.json()
    msg = data.get("message") or data.get("edited_message") or {}
    chat = msg.get("chat") or {}
    chat_id = chat.get("id")
    text = (msg.get("text") or "").strip()
        if _gk_is_image_request(text):
            try:
                _p = _gk_auto_make_image(text)
                if _gk_send_photo_file(chat_id, _p, f"🎨 Boss, aapki image ready hai: {text}"):
                    return {"ok": True}
            except Exception as _e:
                print("Auto image error:", _e)
    if not chat_id or not text:
        return {"ok": True}

    if not _get_or_lock_ceo(chat_id):
        _tg_send(chat_id, "🔒 Access Denied: यह बॉट सिर्फ़ CEO के लिए लॉक है।")
        return {"ok": True}

    if text.lower() == "/start":
        _tg_send(
            chat_id,
            "✅ Gautam AI Corporation (Telegram CEO Control) कनेक्ट हो गया है!\n\n"
            "• @gautam / @alex / @neon / @aria / @ryan / @finzo लिखकर किसी से भी बात करें\n"
            "• /thumb <टाइटल> — असली Thumbnail\n"
            "• /pdf <टाइटल> — असली PDF रिपोर्ट\n"
            "• /web <टाइटल> — असली वेबसाइट\n"
            "• /status | /stop | /resume | /help"
        )
        return {"ok": True}

    try:
        import gautam_whatsapp_hub as hub
        res = await hub.process_ceo_whatsapp_command("918999268120", text)
        _tg_send(chat_id, res.get("reply", "Done"))
    except Exception as e:
        _tg_send(chat_id, f"❌ Error: {e}")

    return {"ok": True}