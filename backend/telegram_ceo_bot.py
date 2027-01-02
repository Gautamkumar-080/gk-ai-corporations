import os
import re
import time
import asyncio
import requests
from collections import deque
from fastapi import APIRouter, Request

router = APIRouter()

# Chat Memory (last 10 turns per chat_id) & Owner Lock
CHAT_MEMORY = {}
OWNER_CHAT_ID = os.getenv("TELEGRAM_OWNER_ID", "").strip()
BOT_PAUSED = False

def _token() -> str:
    return os.getenv("TELEGRAM_BOT_TOKEN", "").strip()

def _tg_api(method: str, payload: dict = None, files: dict = None, timeout: int = 25):
    tok = _token()
    if not tok:
        return None
    url = f"https://api.telegram.org/bot{tok}/{method}"
    try:
        if files:
            r = requests.post(url, data=payload or {}, files=files, timeout=timeout)
        else:
            r = requests.post(url, json=payload or {}, timeout=timeout)
        return r.json()
    except Exception as e:
        print(f"TG API error ({method}):", e)
        return None

def _send_action(chat_id, action: str = "typing"):
    _tg_api("sendChatAction", {"chat_id": chat_id, "action": action}, timeout=5)

def _send_text(chat_id, text: str, reply_markup: dict = None):
    payload = {"chat_id": chat_id, "text": text[:4000]}
    if reply_markup:
        payload["reply_markup"] = reply_markup
    res = _tg_api("sendMessage", payload)
    if res and res.get("ok"):
        return res["result"]["message_id"]
    return None

def _edit_text(chat_id, message_id: int, text: str):
    if not message_id:
        _send_text(chat_id, text)
        return
    res = _tg_api("editMessageText", {
        "chat_id": chat_id,
        "message_id": message_id,
        "text": text[:4000]
    })
    if not (res and res.get("ok")):
        _send_text(chat_id, text)

def _delete_msg(chat_id, message_id: int):
    if message_id:
        _tg_api("deleteMessage", {"chat_id": chat_id, "message_id": message_id}, timeout=5)

def _send_photo(chat_id, file_path: str, caption: str = "") -> bool:
    if not file_path or not os.path.exists(file_path):
        return False
    _send_action(chat_id, "upload_photo")
    with open(file_path, "rb") as f:
        res = _tg_api("sendPhoto", {"chat_id": chat_id, "caption": caption[:900]}, files={"photo": f}, timeout=40)
    return bool(res and res.get("ok"))

def _send_doc(chat_id, file_path: str, caption: str = "") -> bool:
    if not file_path or not os.path.exists(file_path):
        return False
    _send_action(chat_id, "upload_document")
    with open(file_path, "rb") as f:
        res = _tg_api("sendDocument", {"chat_id": chat_id, "caption": caption[:900]}, files={"document": f}, timeout=40)
    return bool(res and res.get("ok"))

def _quick_keyboard():
    return {
        "keyboard": [
            [{"text": "📊 /status"}, {"text": "🎨 /thumb New Video 2027"}],
            [{"text": "📄 /pdf Daily Report"}, {"text": "🧹 /clear"}]
        ],
        "resize_keyboard": True,
        "one_time_keyboard": False
    }

def _is_image_request(txt: str) -> bool:
    t = (txt or "").lower()
    if t.startswith("/"):
        return False
    img_words = ["thumbnail", "thumb", "image", "photo", "poster", "banner", "pic", "picture", "इमेज", "फोटो", "थंबनेल", "पोस्टर"]
    act_words = ["bana", "banao", "create", "generate", "make", "de", "do", "बना", "बनाओ", "दो", "चाहिए"]
    return any(w in t for w in img_words) and (any(a in t for a in act_words) or len(t.split()) <= 5)

def _generate_hd_thumbnail(title_text: str) -> str:
    # 1. Try existing engine first
    try:
        import employee_tools_engine as ete
        if hasattr(ete, "create_thumbnail"):
            res = ete.create_thumbnail(title_text)
            if isinstance(res, dict):
                p = res.get("path") or res.get("file") or ""
                if p and os.path.exists(p):
                    return p
                if p and os.path.exists(os.path.join("workspace", p)):
                    return os.path.join("workspace", p)
            elif isinstance(res, str) and os.path.exists(res):
                return res
    except Exception as e:
        print("ete thumbnail fallback:", e)

    # 2. Built-in HD 1280x720 Pillow Generator (100% reliable)
    from PIL import Image, ImageDraw, ImageFont
    out_dir = os.path.join("workspace", "thumbnails")
    os.makedirs(out_dir, exist_ok=True)
    out_path = os.path.join(out_dir, f"thumb_{int(time.time())}.png")

    img = Image.new("RGB", (1280, 720), (12, 18, 34))
    draw = ImageDraw.Draw(img)
    for y in range(720):
        r = int(12 + (y / 720) * 35)
        g = int(18 + (y / 720) * 15)
        b = int(45 + (y / 720) * 75)
        draw.line([(0, y), (1280, y)], fill=(r, g, b))

    # Neon border & badge
    draw.rectangle([(36, 36), (1244, 684)], outline=(56, 189, 248), width=8)
    draw.rectangle([(80, 85), (460, 145)], fill=(239, 68, 68))

    clean = re.sub(r"(?i)(^/thumb|ak|ek|yt|youtube|thumbnail|image|photo|bana\s*ke\s*do|banao|create|generate|please|pls)", "", title_text).strip()
    if not clean:
        clean = "GAUTAM AI CORPORATION"

    try:
        font_badge = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 32)
        font_big = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 72)
        font_sub = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 34)
    except Exception:
        font_badge = font_big = font_sub = ImageFont.load_default()

    draw.text((105, 97), "GAUTAM AI STUDIO", fill=(255, 255, 255), font=font_badge)

    # Wrap title into 2 lines
    words = clean.upper().split()
    line1, line2 = "", ""
    for w in words:
        if len(line1) + len(w) <= 20:
            line1 = (line1 + " " + w).strip()
        else:
            line2 = (line2 + " " + w).strip()

    draw.text((85, 230), line1[:24], fill=(255, 255, 255), font=font_big)
    if line2:
        draw.text((85, 330), line2[:24], fill=(250, 204, 21), font=font_big)

    draw.text((85, 580), "Generated 24x7 by Gautam AI Super-Brain", fill=(148, 163, 184), font=font_sub)
    img.save(out_path)
    return out_path

def _generate_pdf(title_text: str) -> str:
    from reportlab.lib.pagesizes import A4
    from reportlab.pdfgen import canvas
    out_dir = os.path.join("workspace", "reports")
    os.makedirs(out_dir, exist_ok=True)
    out_path = os.path.join(out_dir, f"report_{int(time.time())}.pdf")
    c = canvas.Canvas(out_path, pagesize=A4)
    c.setFont("Helvetica-Bold", 20)
    c.drawString(50, 780, "GAUTAM AI CORPORATION — REPORT")
    c.setFont("Helvetica", 14)
    c.drawString(50, 740, f"Topic: {title_text[:70]}")
    c.setFont("Helvetica", 11)
    c.drawString(50, 700, f"Generated on: {time.strftime('%Y-%m-%d %H:%M:%S')}")
    c.drawString(50, 670, "Status: Automated 24x7 Cloud CEO System Active.")
    c.save()
    return out_path

async def _ask_ai(chat_id, agent_name: str, user_text: str) -> str:
    hist = CHAT_MEMORY.setdefault(chat_id, deque(maxlen=10))
    history_list = list(hist)

    sys_prompt = (
        f"Tum {agent_name} ho, Gautam AI Corporation ke smart AI assistant. "
        "Hamesha Hindi/Hinglish mein seedha, tez aur practical jawab do. "
        "Agar user koi script, plan ya kaam maange, toh 'shuru karun kya?' mat poocho — seedha poora jawab likh kar do."
    )

    try:
        import ai_engine
        reply, prov, err = await ai_engine.generate_agent_reply(
            agent_name, sys_prompt, history_list, user_text, voice_mode=False
        )
        if not reply:
            reply = f"⚠️ AI Error: {err or 'No response'}"
    except Exception as e:
        reply = f"⚠️ System Error: {e}"

    hist.append({"role": "user", "content": user_text})
    hist.append({"role": "assistant", "content": reply[:1500]})
    return reply

@router.post("/api/telegram/webhook")
async def telegram_webhook(request: Request):
    global OWNER_CHAT_ID, BOT_PAUSED
    data = await request.json()
    msg = data.get("message") or data.get("edited_message")
    if not msg:
        return {"ok": True}

    chat_id = msg["chat"]["id"]
    text = (msg.get("text") or "").strip()
    if not text:
        return {"ok": True}

    # Clean button prefixes
    for pref in ["📊 ", "🎨 ", "📄 ", "🧹 "]:
        if text.startswith(pref):
            text = text[len(pref):].strip()

    # Owner Lock
    if not OWNER_CHAT_ID:
        OWNER_CHAT_ID = str(chat_id)
    elif str(chat_id) != str(OWNER_CHAT_ID):
        _send_text(chat_id, "🔒 Unauthorized: Yeh bot sirf Gautam Sir ke liye locked hai.")
        return {"ok": True}

    low = text.lower()

    # 1. /start & /menu
    if low in ["/start", "/menu", "/help"]:
        _send_text(
            chat_id,
            "✅ Gautam AI Corporation v2.0 Pro कनेक्ट है!\n\n"
            "• कुछ भी सीधे पूछें (अब पिछली बात याद रहेगी)\n"
            "• /thumb <टाइटल> या 'image बनाओ' — सीधे असली फोटो आएगी\n"
            "• /pdf <टाइटल> — सीधे PDF फाइल आएगी\n"
            "• @alex / @neon / @aria / @finzo — टीम से सीधी बात\n"
            "• /status | /clear | /stop | /resume",
            reply_markup=_quick_keyboard()
        )
        return {"ok": True}

    # 2. /status
    if low == "/status":
        mem_cnt = len(CHAT_MEMORY.get(chat_id, []))
        st = "⏸️ PAUSED" if BOT_PAUSED else "🟢 ONLINE (24x7 Fast Mode)"
        _send_text(chat_id, f"🏢 Gautam AI Corporation\nStatus: {st}\nMemory Active: {mem_cnt} msgs\nImage & PDF Upload: ON")
        return {"ok": True}

    # 3. /clear
    if low == "/clear":
        CHAT_MEMORY.pop(chat_id, None)
        _send_text(chat_id, "🧹 चैट मेमोरी क्लियर हो गई! अब नया टॉपिक शुरू करें।")
        return {"ok": True}

    # 4. /stop & /resume
    if low == "/stop":
        BOT_PAUSED = True
        _send_text(chat_id, "⏸️ बॉट पॉज़ कर दिया गया है। दोबारा चालू करने के लिए /resume भेजें।")
        return {"ok": True}
    if low == "/resume":
        BOT_PAUSED = False
        _send_text(chat_id, "▶️ बॉट दोबारा चालू हो गया है!")
        return {"ok": True}

    if BOT_PAUSED:
        return {"ok": True}

    # 5. Real Image / Thumbnail Generation (/thumb OR natural text)
    if low.startswith("/thumb") or _is_image_request(text):
        _send_action(chat_id, "upload_photo")
        wait_id = _send_text(chat_id, "🎨 इमेज/थंबनेल बन रहा है, 3 सेकंड रुकें...")
        try:
            img_path = _generate_hd_thumbnail(text)
            ok = _send_photo(chat_id, img_path, caption=f"✅ Boss, aapki HD image ready hai!")
            _delete_msg(chat_id, wait_id)
            if not ok:
                _send_text(chat_id, "⚠️ इमेज बन गई लेकिन Telegram अपलोड में दिक्कत आई।")
        except Exception as e:
            _edit_text(chat_id, wait_id, f"⚠️ इमेज बनाने में एरर आया: {e}")
        return {"ok": True}

    # 6. Real PDF Generation
    if low.startswith("/pdf"):
        _send_action(chat_id, "upload_document")
        wait_id = _send_text(chat_id, "📄 PDF रिपोर्ट तैयार हो रही है...")
        try:
            title = text[4:].strip() or "Gautam AI Daily Report"
            pdf_path = _generate_pdf(title)
            ok = _send_doc(chat_id, pdf_path, caption=f"📄 {title}")
            _delete_msg(chat_id, wait_id)
            if not ok:
                _send_text(chat_id, "⚠️ PDF अपलोड नहीं हो पाई।")
        except Exception as e:
            _edit_text(chat_id, wait_id, f"⚠️ PDF एरर: {e}")
        return {"ok": True}

    # 7. Normal AI Chat with Instant Live Indicator
    _send_action(chat_id, "typing")
    wait_id = _send_text(chat_id, "⚡ सोच रहा हूँ...")

    agent = "Gautam AI Super-Brain"
    m = re.match(r"^@(\w+)\s*(.*)", text)
    if m:
        agent = m.group(1).upper()
        text = m.group(2).strip() or "अपना स्टेटस बताओ"

    reply = await _ask_ai(chat_id, agent, text)
    _edit_text(chat_id, wait_id, f"🤖 {agent}:\n{reply}")
    return {"ok": True}