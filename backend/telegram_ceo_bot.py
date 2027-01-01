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