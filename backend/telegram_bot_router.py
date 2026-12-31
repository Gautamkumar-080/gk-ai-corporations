# -*- coding: utf-8 -*-
import io, re, asyncio, httpx, psutil
from datetime import datetime
from pathlib import Path
from fastapi import APIRouter
from pydantic import BaseModel
from database import get_conn
import ai_engine

router = APIRouter()
ROOT_DIR = Path(__file__).parent.parent
WS_DIR = ROOT_DIR / "workspace"
EMP_DIR = WS_DIR / "employees"
WS_DIR.mkdir(parents=True, exist_ok=True)

_BOT_TASK = None
_BOT_RUNNING = False
_LAST_UPDATE_ID = 0

MAIN_KEYBOARD = {
    "inline_keyboard": [
        [{"text": "📊 Live Status", "callback_data": "/status"}, {"text": "👥 19 Employees", "callback_data": "/team"}],
        [{"text": "📂 Recent Files", "callback_data": "/files"}, {"text": "▶ YouTube Status", "callback_data": "/yt"}],
        [{"text": "☀ Morning Brief", "callback_data": "/brief"}, {"text": "⛔ Stop / Resume", "callback_data": "/toggle_stop"}]
    ]
}

async def _tg_send(token: str, chat_id: str, text: str, reply_markup: dict = None):
    payload = {"chat_id": chat_id, "text": (text or "Done")[:4000]}
    if reply_markup:
        payload["reply_markup"] = reply_markup
    async with httpx.AsyncClient(timeout=20.0) as client:
        await client.post(f"https://api.telegram.org/bot{token}/sendMessage", json=payload)

async def _tg_send_file(token: str, chat_id: str, file_path: Path, caption: str = ""):
    ext = file_path.suffix.lower()
    endpoint = "sendPhoto" if ext in (".png", ".jpg", ".jpeg") else "sendAudio" if ext in (".mp3", ".wav", ".ogg") else "sendVideo" if ext in (".mp4", ".mov") else "sendDocument"
    field = "photo" if endpoint == "sendPhoto" else "audio" if endpoint == "sendAudio" else "video" if endpoint == "sendVideo" else "document"
    async with httpx.AsyncClient(timeout=45.0) as client:
        with open(file_path, "rb") as f:
            await client.post(
                f"https://api.telegram.org/bot{token}/{endpoint}",
                data={"chat_id": chat_id, "caption": caption[:900]},
                files={field: (file_path.name, f)}
            )

async def _tg_send_voice_bytes(token: str, chat_id: str, audio_bytes: bytes, caption: str = ""):
    async with httpx.AsyncClient(timeout=30.0) as client:
        await client.post(
            f"https://api.telegram.org/bot{token}/sendAudio",
            data={"chat_id": chat_id, "caption": caption[:500], "title": "Gautam AI Voice"},
            files={"audio": ("reply.mp3", io.BytesIO(audio_bytes), "audio/mpeg")}
        )

async def _handle_command(token: str, chat_id: str, text: str):
    t = (text or "").strip()
    low = t.lower()

    if low in ("/start", "/help", "menu", "help"):
        msg = (
            "🏢 GAUTAM AI CORPORATION — Mobile CEO Super Control\n\n"
            "अब आप यहीं Telegram से पूरी कंपनी चला सकते हैं:\n"
            "• सीधा कोई भी काम लिखें -> AI करके असली फाइल यहीं भेजेगा\n"
            "• /vision <काम> या /neon <काम> -> किसी भी एम्प्लॉई को सीधा ऑर्डर\n"
            "• /voice <सवाल> -> एम्प्लॉई हिंदी में बोलकर ऑडियो भेजेगा\n"
            "• /thumb <टाइटल> -> 1280×720 थंबनेल बनाकर भेजेगा\n"
            "• /broadcast <ऑर्डर> -> चारों डिपार्टमेंट हेड को एक साथ ऑर्डर\n"
            "• /files -> फाइल्स की लिस्ट देखें | /get <नाम> -> फाइल डाउनलोड करें\n"
            "• /stop या /resume -> पूरी कंपनी का इमरजेंसी स्टॉप"
        )
        await _tg_send(token, chat_id, msg, MAIN_KEYBOARD)
        return

    if low == "/status":
        b = ai_engine.get_budget_status()
        vm = psutil.virtual_memory()
        cpu = psutil.cpu_percent(interval=0.1)
        msg = (
            f"📊 Live Company Telemetry\n"
            f"• Budget: ₹{b['spent_inr']} / ₹{b['limit_inr']} ({b['percent']}%)\n"
            f"• Laptop CPU: {cpu}% | RAM: {vm.percent}%\n"
            f"• Primary AI: {ai_engine.get_setting('primary_provider', 'gemini').upper()}"
        )
        await _tg_send(token, chat_id, msg, MAIN_KEYBOARD)
        return

    if low == "/team":
        conn = get_conn()
        emps = conn.execute("SELECT id, name, designation, department FROM company_employees").fetchall()
        conn.close()
        lines = ["👥 आपकी AI टीम (कमांड भेजने के लिए /ID लिखें):\n"]
        for e in emps:
            lines.append(f"• /{e['id'].lower()} — {e['name']} ({e['designation']})")
        await _tg_send(token, chat_id, "\n".join(lines))
        return

    if low == "/files":
        files = [f for f in sorted(WS_DIR.rglob("*"), key=lambda x: x.stat().st_mtime, reverse=True) if f.is_file() and f.name not in ("brain.json", "memory.md")][:12]
        if not files:
            await _tg_send(token, chat_id, "📂 अभी workspace में कोई फाइल सेव नहीं है।")
            return
        lines = ["📂 हाल की फाइलें (मँगवाने के लिए लिखें: /get फाइलनाम):\n"]
        for f in files:
            lines.append(f"• {f.name} ({round(f.stat().st_size/1024, 1)} KB)")
        await _tg_send(token, chat_id, "\n".join(lines))
        return

    if low.startswith("/get "):
        q = t[5:].strip().lower()
        found = next((f for f in WS_DIR.rglob("*") if f.is_file() and q in f.name.lower()), None)
        if not found:
            await _tg_send(token, chat_id, f"❌ '{t[5:].strip()}' नाम की फाइल नहीं मिली। /files से नाम चेक करें।")
            return
        await _tg_send_file(token, chat_id, found, f"📎 {found.name}")
        return

    if low == "/yt":
        try:
            import youtube_oauth_router as _yor
            st = _yor.api_yt_status()
            if st["connected"]:
                await _tg_send(token, chat_id, f"▶ YouTube Connected ✓\nChannel: {st['channel_title']}\nSubscribers: {st['subscribers']}")
            else:
                await _tg_send(token, chat_id, f"▶ YouTube Not Connected yet.\nclient_secret.json Ready: {st['secret_exists']}\nलैपटॉप ऐप में '🔗 Connect & Mobile -> Auto Connect YouTube' दबाएं।")
        except Exception as e:
            await _tg_send(token, chat_id, f"YouTube status error: {e}")
        return

    if low == "/brief":
        try:
            import v2_corp_engine as _v2
            br = _v2.api_v2_briefing("morning")
            await _tg_send(token, chat_id, f"📋 CEO Briefing:\n{br['speech_text']}", MAIN_KEYBOARD)
        except Exception:
            b = ai_engine.get_budget_status()
            await _tg_send(token, chat_id, f"📋 CEO Brief: Spend ₹{b['spent_inr']} / ₹{b['limit_inr']}. ऑफिस लाइव है।")
        return

    if low in ("/stop", "/resume", "/toggle_stop"):
        conn = get_conn()
        cur = conn.execute("SELECT value FROM v2_security_settings WHERE key='emergency_stop'").fetchone()
        cur_val = cur["value"] if cur else "0"
        new_val = "1" if low == "/stop" else "0" if low == "/resume" else ("0" if cur_val == "1" else "1")
        conn.execute("INSERT OR REPLACE INTO v2_security_settings (key, value) VALUES ('emergency_stop', ?)", (new_val,))
        conn.commit()
        conn.close()
        await _tg_send(token, chat_id, "⛔ Emergency Stop चालू कर दिया गया है।" if new_val == "1" else "▶ कंपनी फिर से Resume हो गई है।", MAIN_KEYBOARD)
        return

    if low.startswith("/thumb "):
        title = t[7:].strip() or "GAUTAM AI CORP"
        await _tg_send(token, chat_id, "🎨 1280×720 थंबनेल बन रहा है...")
        try:
            import master_suite_router as _msr
            res = _msr.api_create_thumbnail(_msr.ThumbnailReq(title=title, subtitle="GAUTAM AI CORP"))
            fpath = WS_DIR / res["rel_path"]
            if fpath.exists():
                await _tg_send_file(token, chat_id, fpath, f"🎨 Thumbnail Ready: {res['file']}")
                return
        except Exception as e:
            await _tg_send(token, chat_id, f"Thumbnail error: {e}")
            return

    if low.startswith("/broadcast "):
        order = t[11:].strip()
        await _tg_send(token, chat_id, f"📢 चारों डिपार्टमेंट हेड को ऑर्डर भेजा जा रहा है: {order}")
        conn = get_conn()
        leads = conn.execute("SELECT id, name, designation, system_prompt FROM company_employees WHERE id IN ('ALEX', 'NEON', 'VISION', 'NOVA')").fetchall()
        conn.close()
        out_lines = [f"📢 Broadcast Report ({order}):\n"]
        for ld in leads:
            rep, _, _ = await ai_engine.generate_agent_reply(ld["id"], ld["system_prompt"] or "", [], f"[CEO Mobile Broadcast] {order} (Reply in 2 crisp Hindi lines)", voice_mode=False)
            out_lines.append(f"👤 {ld['name']}: {rep}\n")
        await _tg_send(token, chat_id, "\n".join(out_lines))
        return

    # Voice reply mode: /voice <message>
    want_voice = False
    if low.startswith("/voice "):
        want_voice = True
        t = t[7:].strip()

    # Specific employee routing (/vision, /neon, /sophia, etc.) or default ALEX
    agent_id = "ALEX"
    user_msg = t
    if t.startswith("/") and " " in t:
        cmd, rest = t.split(" ", 1)
        cand = cmd[1:].upper()
        conn = get_conn()
        found = conn.execute("SELECT id FROM company_employees WHERE id=?", (cand,)).fetchone()
        conn.close()
        if found:
            agent_id = cand
            user_msg = rest.strip()

    conn = get_conn()
    emp = conn.execute("SELECT * FROM company_employees WHERE id=?", (agent_id,)).fetchone()
    conn.close()
    ename = emp["name"] if emp else agent_id
    sys_p = (emp["system_prompt"] if emp else "You are Arjun, MD at Gautam AI Corp.") + "\nRespond helpfully and concisely in natural Hindi/Hinglish for the CEO on Telegram."

    reply, prov, cost = await ai_engine.generate_agent_reply(agent_id, sys_p, [], user_msg, voice_mode=want_voice)

    # Auto-save as real file & send to Telegram if CEO asked to write/create something
    wants_file = any(w in user_msg.lower() for w in ("लिखो", "बनाओ", "बना दो", "लिख दो", "स्क्रिप्ट", "टाइटल", "प्लान", "script", "title", "plan", "code", "create", "write"))
    if wants_file and len(reply) > 120:
        dest = EMP_DIR / agent_id / "work"
        dest.mkdir(parents=True, exist_ok=True)
        fname = f"TG_{agent_id}_{datetime.now().strftime('%H%M%S')}.txt"
        fpath = dest / fname
        fpath.write_text(f"CEO TELEGRAM ORDER: {user_msg}\nAGENT: {ename}\n{'='*45}\n\n{reply}\n", encoding="utf-8")
        await _tg_send(token, chat_id, f"👤 {ename}:\n{reply[:1200]}")
        await _tg_send_file(token, chat_id, fpath, f"✅ Workspace में सेव हो गई: {fname}")
    else:
        await _tg_send(token, chat_id, f"👤 {ename}:\n{reply}")

    if want_voice:
        try:
            import edge_tts
            vname = (emp["voice"] if emp and emp["voice"] else "hi-IN-MadhurNeural")
            comm = edge_tts.Communicate(re.sub(r"[*_`#]+", " ", reply)[:400], vname)
            buf = io.BytesIO()
            async for ch in comm.stream():
                if ch["type"] == "audio":
                    buf.write(ch["data"])
            if buf.tell() > 200:
                await _tg_send_voice_bytes(token, chat_id, buf.getvalue(), f"🎙 {ename}")
        except Exception:
            pass

async def _polling_loop():
    global _BOT_RUNNING, _LAST_UPDATE_ID
    _BOT_RUNNING = True
    while _BOT_RUNNING:
        token = ai_engine.get_api_key("telegram_bot_token")
        allowed = ai_engine.get_setting("telegram_chat_id", "").strip()
        if not token:
            await asyncio.sleep(5)
            continue
        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                r = await client.get(
                    f"https://api.telegram.org/bot{token.strip()}/getUpdates",
                    params={"offset": _LAST_UPDATE_ID + 1, "timeout": 20}
                )
                data = r.json()
                for upd in data.get("result", []):
                    _LAST_UPDATE_ID = upd["update_id"]
                    cb = upd.get("callback_query")
                    if cb:
                        cid = str(cb.get("message", {}).get("chat", {}).get("id", ""))
                        txt = cb.get("data", "")
                        await client.post(f"https://api.telegram.org/bot{token.strip()}/answerCallbackQuery", json={"callback_query_id": cb["id"]})
                    else:
                        msg = upd.get("message") or {}
                        cid = str(msg.get("chat", {}).get("id", ""))
                        txt = msg.get("text", "")
                    if not cid or not txt:
                        continue
                    if not allowed:
                        ai_engine.set_setting("telegram_chat_id", cid)
                        allowed = cid
                    if allowed and cid != allowed:
                        continue
                    asyncio.create_task(_handle_command(token.strip(), cid, txt))
        except Exception:
            await asyncio.sleep(4)

@router.on_event("startup")
async def _auto_start_tg():
    global _BOT_TASK
    if ai_engine.get_api_key("telegram_bot_token") and (_BOT_TASK is None or _BOT_TASK.done()):
        _BOT_TASK = asyncio.create_task(_polling_loop())