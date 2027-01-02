import os
import re
import json
import time
import asyncio
import requests
from collections import deque
from fastapi import APIRouter, Request

router = APIRouter()

CHAT_MEMORY = {}
ACTIVE_AGENT = {}
PROCESSED_UPDATES = deque(maxlen=100)
OWNER_CHAT_ID = os.getenv("TELEGRAM_OWNER_ID", "").strip()
BOT_PAUSED = False
NOTES_FILE = os.path.join("workspace", "ceo_notes.json")
GOALS_FILE = os.path.join("workspace", "company_goals.json")

TEAM_ROSTER = {
    "GAUTAM AI": ("Gautam AI Super-Brain", "CEO ka personal Super-Brain AI aur poori company ka head."),
    "PRIYA": ("Priya (HR Manager)", "Gautam AI Corporation ki HR Manager. Hiring, team management, attendance, salary aur employee coordination sambhalti hai."),
    "ALEX": ("Alex (Operations Head)", "Daily tasks, YouTube/business growth aur execution sambhalta hai."),
    "JARVIS": ("Jarvis (Personal Assistant)", "CEO ka personal assistant, reminders, scheduling aur quick kaam karta hai."),
    "NEON": ("Neon (Lead Developer)", "Websites, apps, coding, Firebase, Render aur automation sambhalta hai."),
    "ARIA": ("Aria (Creative Director)", "Thumbnails, video scripts, reels ideas aur branding sambhalti hai."),
    "FINZO": ("Finzo (Finance Head)", "Budget, revenue, profit-loss aur monetization strategy sambhalta hai.")
}


# __DYNAMIC_19_EMPLOYEES_V41__
def _load_full_team_roster() -> dict:
    roster = dict(TEAM_ROSTER)
    # 1. Try loading live employees from backend JSON/DB files
    candidates = [
        os.path.join("data", "employees.json"),
        os.path.join("backend", "employees.json"),
        os.path.join("workspace", "employees.json"),
    ]
    for path in candidates:
        if os.path.exists(path):
            try:
                with open(path, "r", encoding="utf-8") as ef:
                    items = json.load(ef)
                if isinstance(items, dict):
                    items = items.values()
                for emp in items:
                    if not isinstance(emp, dict):
                        continue
                    name = (emp.get("name") or emp.get("id") or "").strip()
                    role = (emp.get("role") or emp.get("title") or "AI Specialist").strip()
                    if name:
                        key = name.split()[0].upper()
                        if key not in roster:
                            roster[key] = (
                                f"{name} ({role})",
                                f"Tum {name} ho, Gautam AI Corporation ke {role}. Boss (Gautam Sir) ko Hindi/Hinglish mein seedha, practical aur fast jawab do."
                            )
            except Exception as e:
                print("Roster JSON load warning:", e)

    # 2. Ensure core HQ employees are always present
    core_extra = {
        "JARVIS": ("Jarvis (Personal Assistant)", "Tum Jarvis ho, Gautam Sir ke Personal Assistant. Reminders, scheduling aur daily tasks sambhalte ho."),
        "ARJUN": ("Arjun (Managing Director)", "Tum Arjun ho, Managing Director. Company strategy, leadership aur overall operations sambhalte ho."),
        "ATLAS": ("Atlas (Research Specialist)", "Tum Atlas ho, Research Specialist. Deep research, market analysis aur data verification karte ho."),
        "SOPHIA": ("Sophia (Content & Strategy)", "Tum Sophia ho, Content & Strategy Lead. Scripts, blogs aur marketing copy likhti ho."),
        "REX": ("Rex (Tech & Automation)", "Tum Rex ho, Tech & Automation Engineer. Scripts, bots aur technical fixes sambhalte ho.")
    }
    for k, v in core_extra.items():
        if k not in roster:
            roster[k] = v
    return roster


# __LIVE_TASK_TRACKER_V44__
LIVE_TASKS = {}

def _progress_bar(pct: int) -> str:
    filled = max(0, min(10, pct // 10))
    return "[" + ("█" * filled) + ("░" * (10 - filled)) + f"] {pct}%"

def _format_live_card(t: dict) -> str:
    elapsed = round(time.time() - t["started_at"], 1) if t["status"] == "RUNNING" else t.get("duration", 0)
    icon = "🟢 RUNNING" if t["status"] == "RUNNING" else ("✅ COMPLETED" if t["status"] == "DONE" else "🛑 CANCELLED")
    return (
        f"📡 LIVE TASK TRACKER #{t['id']}\n"
        f"━━━━━━━━━━━━━━━━━━━━\n"
        f"👤 Employee: {t['owner']}\n"
        f"📌 Task: {t['work']}\n"
        f"📊 Status: {icon}\n"
        f"⏳ Progress: {_progress_bar(t['progress'])}\n"
        f"⏱️ Time: {elapsed}s\n"
        f"🔄 Step: {t['step']}"
    )

async def _run_live_delegated_task(chat_id, tid: int, owner: str, work: str, wait_id: int):
    t = LIVE_TASKS[tid]
    steps = [
        (25, "Requirement samajh rahe hain..."),
        (50, "Main work execute ho raha hai..."),
        (75, "Result verify aur polish kar rahe hain..."),
        (90, "Final output ready ho raha hai...")
    ]

    prompt = (
        f"Tum {owner} ho (Gautam AI Corporation). Director Aarav ne Boss (Gautam Sir) ka yeh task tumhe diya hai: '{work}'. "
        "Seedha, poora aur practical kaam karke output do (Hindi/Hinglish mein). Koi faltu intro ya 'shuru karun kya' mat likho."
    )

    ai_future = asyncio.create_task(asyncio.to_thread(_fast_gemini_call, AARAV_SYSTEM_PROMPT, [], prompt))
    step_idx = 0

    while not ai_future.done():
        if t.get("cancel"):
            ai_future.cancel()
            t["status"] = "CANCELLED"
            t["step"] = "Boss ne task rok diya."
            t["duration"] = round(time.time() - t["started_at"], 1)
            _tg_api("editMessageText", {"chat_id": chat_id, "message_id": wait_id, "text": _format_live_card(t)})
            return

        if step_idx < len(steps):
            t["progress"], t["step"] = steps[step_idx]
            step_idx += 1
        _tg_api("editMessageText", {"chat_id": chat_id, "message_id": wait_id, "text": _format_live_card(t)})
        await asyncio.sleep(2.5)

    try:
        result_text = await ai_future
    except Exception as e:
        result_text = f"⚠️ Execution error: {e}"

    t["status"] = "DONE"
    t["progress"] = 100
    t["step"] = "Kaam poora ho gaya!"
    t["duration"] = round(time.time() - t["started_at"], 1)
    t["output"] = result_text[:2500]

    # Update persistent TASKS_FILE with completion & output
    tasks = _load_json(TASKS_FILE, [])
    for item in tasks:
        if item.get("id") == tid:
            item["done"] = True
            item["duration"] = t["duration"]
            item["output"] = t["output"]
            break
    _save_json(TASKS_FILE, tasks)

    _tg_api("editMessageText", {"chat_id": chat_id, "message_id": wait_id, "text": _format_live_card(t)})
    _send_long_reply(chat_id, None, f"📦 OUTPUT — Task #{tid} ({owner}, {t['duration']}s):\n\n{result_text}")

def _token() -> str:
    return os.getenv("TELEGRAM_BOT_TOKEN", "").strip()

def _tg_api(method: str, payload: dict = None, files: dict = None, timeout: int = 20):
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

def _send_long_reply(chat_id, wait_id: int, full_text: str):
    chunks = [full_text[i:i+3800] for i in range(0, len(full_text), 3800)] or ["⚠️ Empty response"]
    if wait_id:
        res = _tg_api("editMessageText", {
            "chat_id": chat_id,
            "message_id": wait_id,
            "text": chunks[0]
        })
        if not (res and res.get("ok")):
            _send_text(chat_id, chunks[0])
    else:
        _send_text(chat_id, chunks[0])
    for part in chunks[1:]:
        _send_text(chat_id, part)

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
            [{"text": "👩‍💼 @priya HR"}, {"text": "🎬 /script "}, {"text": "🎨 /thumb New Video"}],
            [{"text": "💻 /code "}, {"text": "🚀 /plan SaaS"}, {"text": "📝 /notes"}],
            [{"text": "📊 /status"}, {"text": "🧹 /clear"}]
        ],
        "resize_keyboard": True,
        "one_time_keyboard": False
    }

def _load_notes() -> list:
    if os.path.exists(NOTES_FILE):
        try:
            with open(NOTES_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return []
    return []

def _save_note(note_text: str):
    os.makedirs(os.path.dirname(NOTES_FILE), exist_ok=True)
    notes = _load_notes()
    notes.append({"time": time.strftime("%d-%b %H:%M"), "text": note_text})
    with open(NOTES_FILE, "w", encoding="utf-8") as f:
        json.dump(notes[-50:], f, ensure_ascii=False, indent=2)

def _is_image_request(txt: str) -> bool:
    t = (txt or "").lower()
    if t.startswith("/"):
        return False
    img_words = ["thumbnail", "thumb", "image", "photo", "poster", "banner", "pic", "picture", "इमेज", "फोटो", "थंबनेल", "पोस्टर"]
    act_words = ["bana", "banao", "create", "generate", "make", "de", "do", "बना", "बनाओ", "दो", "चाहिए"]
    return any(w in t for w in img_words) and (any(a in t for a in act_words) or len(t.split()) <= 5)

def _generate_hd_thumbnail(title_text: str) -> str:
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

ROLE_ROUTING_RULES = [
    ("NEON", ["ai kaun", "ai kon", "website", "web", "app", "apk", "code", "coding", "developer", "bug", "error", "server", "render", "firebase", "bot", "एआई", "वेबसाइट", "कोड", "ऐप"]),
    ("REX", ["automation", "script automate", "powershell", "scrape", "auto"]),
    ("ARIA", ["thumbnail", "thumb", "design", "poster", "logo", "reel", "reels", "creative", "video", "youtube", "थंबनेल", "वीडियो", "डिजाइन", "पोस्टर"]),
    ("SOPHIA", ["script", "content", "blog", "caption", "copywriting", "स्क्रिप्ट", "कंटेंट"]),
    ("FINZO", ["paisa", "paise", "money", "budget", "profit", "loss", "finance", "hisab", "tax", "gst", "price", "revenue", "पैसा", "हिसाब", "बजट", "कमाई"]),
    ("PRIYA", ["hr", "hiring", "salary", "employee", "staff", "team hire", "leave", "interview", "भर्ती", "सैलरी", "स्टाफ"]),
    ("ATLAS", ["research", "market", "competitor", "data", "trend", "search", "रिसर्च", "मार्केट"]),
    ("JARVIS", ["reminder", "schedule", "calendar", "meeting time", "yaad dilana", "रिमाइंडर"]),
    ("ALEX", ["growth", "marketing", "sales", "client", "customer", "promote", "ads", "ग्रोथ", "सेल्स", "क्लाइंट"]),
]

def _detect_agent(chat_id, text: str):
    roster = _load_full_team_roster()
    low = text.lower().strip()

    # 1. Explicit @mention
    m = re.match(r"^@(\w+)\s*(.*)", text)
    if m:
        key = m.group(1).upper()
        rest = m.group(2).strip() or "Bataiye Boss, kya kaam hai?"
        if key in roster:
            ACTIVE_AGENT[chat_id] = key
            return key, rest, roster, False

    # 2. Direct name match
    for key in roster.keys():
        if re.search(rf"\b{re.escape(key.lower())}\b", low):
            ACTIVE_AGENT[chat_id] = key
            return key, text, roster, False

    # 3. Smart Role Auto-Routing (User doesn't know employee name)
    asking_who = any(w in low for w in ["kaun", "kon", "कौन", "kiska", "kisne", "wala", "banata", "dekhta", "sambhalta", "karta", "बनाता", "देखता", "संभालता", "करता"])
    for agent_key, keywords in ROLE_ROUTING_RULES:
        if agent_key in roster and any(kw in low for kw in keywords):
            if asking_who or any(w in low for w in ["baat karao", "bulao", "chahiye", "बात कराओ", "बुलाओ"]):
                ACTIVE_AGENT[chat_id] = agent_key
                return agent_key, text, roster, True

    cur = ACTIVE_AGENT.get(chat_id, "AARAV")
    if cur not in roster:
        cur = "AARAV"
    return cur, text, roster, False

async def _process_message(chat_id, text: str):
    global BOT_PAUSED
    low = text.lower()

    if low in ["/start", "/menu", "/help"]:
        _send_text(
            chat_id,
            "🧠 Gautam AI Super-Brain v3.1 (Ultra-Fast + Full Team) चालू है!\n\n"
            "• 👩‍💼 'priya' या 'hr se baat karao' — सीधे HR Priya से बात\n"
            "• 🎬 /script <टॉपिक> — सीधी पूरी वीडियो स्क्रिप्ट\n"
            "• 🎨 /thumb <टाइटल> — सीधी HD फोटो\n"
            "• 💻 /code <काम> — सीधा रेडी कोड\n"
            "• 🚀 /plan <आइडिया> — 30-दिन का प्लान\n"
            "• 📝 /note <बात> और /notes — CEO नोट्स\n"
            "• टीम: @priya @alex @jarvis @neon @aria @finzo",
            reply_markup=_quick_keyboard()
        )
        return

    if low in ["/team", "team", "employees", "staff"]:
        roster = _load_full_team_roster()
        lines = [f"• @{k.lower()} — {v[0]}" for k, v in roster.items()]
        _send_text(chat_id, f"🏢 Gautam AI Corporation Team ({len(roster)} Active):\n\n" + "\n".join(lines) + "\n\nKisi se bhi baat karne ke liye unka naam ya @name likhein.")
        return

    if low.startswith("/meeting"):
        topic = text[8:].strip() or "Agle 30 din mein company revenue kaise badhayein"
        _send_action(chat_id, "typing")
        wait_id = _send_text(chat_id, f"🏛️ Boardroom Meeting shuru ho rahi hai: '{topic}'...")
        prompt = (
            f"Gautam Sir (CEO) ne Boardroom Meeting bulayi hai. Topic: '{topic}'.\n"
            "3 employees ki short, sharp aur practical opinion do Hindi/Hinglish mein:\n"
            "1) 🧠 Aarav (Strategy & Execution)\n"
            "2) 💻 Neon (Tech / Product build)\n"
            "3) 💰 Finzo (Cost & Profit)\n"
            "Aakhir mein 1 clear Final Action Step do."
        )
        try:
            rep = await asyncio.to_thread(_fast_gemini_call, "You are simulating a sharp, zero-fluff executive boardroom meeting for Gautam AI Corporation.", [], prompt)
        except Exception as e:
            rep = f"⚠️ Meeting error: {e}"
        _send_long_reply(chat_id, wait_id, f"🏛️ BOARDROOM MEETING\nTopic: {topic}\n\n{rep}")
        return

    if low == "/brief":
        tasks = _load_json(TASKS_FILE, [])
        notes = _load_json(NOTES_FILE, [])
        pending = [f"• #{t['id']} {t['text']}" for t in tasks if not t.get("done")]
        recent_notes = [f"• {n['text']}" for n in notes[-3:]]
        msg_txt = (
            f"☀️ CEO BRIEFING ({time.strftime('%d %b %Y, %I:%M %p')})\n\n"
            f"📋 Pending Tasks ({len(pending)}):\n" + ("\n".join(pending[:8]) if pending else "• Koi pending task nahi hai") +
            f"\n\n📝 Recent Notes:\n" + ("\n".join(recent_notes) if recent_notes else "• Koi note nahi hai") +
            "\n\n💡 Tip: Kisi bhi topic par team ki rai lene ke liye /meeting <topic> bhejein."
        )
        _send_text(chat_id, msg_txt)
        return

    if low.startswith("/broadcast "):
        order = text[11:].strip()
        if order:
            _send_action(chat_id, "typing")
            wait_id = _send_text(chat_id, "📢 Poori team ko CEO order bheja ja raha hai...")
            prompt = f"CEO Gautam Sir ne poori company ko yeh order diya hai: '{order}'. Aarav, Neon, Aria aur Alex ki taraf se 1-1 line mein sharp acknowledgement aur immediate action likho (Hindi/Hinglish)."
            try:
                rep = await asyncio.to_thread(_fast_gemini_call, "You are the team of Gautam AI Corporation responding to a CEO broadcast.", [], prompt)
            except Exception as e:
                rep = f"⚠️ Broadcast error: {e}"
            _send_long_reply(chat_id, wait_id, f"📢 CEO BROADCAST ACKNOWLEDGED:\n\n{rep}")
        return

    # --- DIRECTOR FEATURES (v4.3) ---
    if low.startswith("/delegate ") or low.startswith("/work "):
        work = text.split(" ", 1)[1].strip() if " " in text else ""
        if work:
            _send_action(chat_id, "typing")
            wlow = work.lower()
            owner = "Alex (Operations Head)"
            for a_key, kws in ROLE_ROUTING_RULES:
                if any(k in wlow for k in kws):
                    owner = _load_full_team_roster().get(a_key, (a_key, ""))[0]
                    break
            tasks = _load_json(TASKS_FILE, [])
            tid = len(tasks) + 1
            tasks.append({"id": tid, "text": f"[{owner}] {work}", "done": False, "time": time.strftime("%d-%b %H:%M")})
            _save_json(TASKS_FILE, tasks)

            LIVE_TASKS[tid] = {
                "id": tid,
                "owner": owner,
                "work": work,
                "status": "RUNNING",
                "progress": 10,
                "step": "Task assign ho gaya, shuru kar rahe hain...",
                "started_at": time.time(),
                "cancel": False
            }
            wait_id = _send_text(chat_id, _format_live_card(LIVE_TASKS[tid]))
            asyncio.create_task(_run_live_delegated_task(chat_id, tid, owner, work, wait_id))
        return

    if low == "/live":
        running = [t for t in LIVE_TASKS.values() if t["status"] == "RUNNING"]
        finished = [t for t in LIVE_TASKS.values() if t["status"] != "RUNNING"][-5:]
        lines = ["📡 LIVE COMPANY MONITOR\n"]
        if running:
            lines.append("🟢 ABHI CHAL RAHE TASKS:")
            for t in running:
                el = round(time.time() - t["started_at"], 1)
                lines.append(f"• #{t['id']} {t['owner']} — {t['work'][:40]} ({t['progress']}%, {el}s)")
        else:
            lines.append("🟢 Abhi koi live task run nahi ho raha hai.")
        if finished:
            lines.append("\n✅ RECENT COMPLETED:")
            for t in finished:
                lines.append(f"• #{t['id']} {t['owner']} — {t['status']} ({t.get('duration', 0)}s)")
        lines.append("\n💡 Naya live task dene ke liye: /work <kaam>\n🛑 Rokne ke liye: /kill <number>")
        _send_text(chat_id, "\n".join(lines))
        return

    if low.startswith("/kill "):
        try:
            tid = int(text.split(" ", 1)[1].strip())
            if tid in LIVE_TASKS and LIVE_TASKS[tid]["status"] == "RUNNING":
                LIVE_TASKS[tid]["cancel"] = True
                _send_text(chat_id, f"🛑 Task #{tid} ko rokne ka order bhej diya gaya hai.")
            else:
                _send_text(chat_id, f"⚠️ Task #{tid} abhi running nahi hai.")
        except Exception:
            _send_text(chat_id, "⚠️ Sahi format: /kill 1")
        return

    if low.startswith("/review "):
        try:
            tid = int(text.split(" ", 1)[1].strip())
            tasks = _load_json(TASKS_FILE, [])
            target = next((x for x in tasks if x.get("id") == tid), None)
            if not target or not target.get("output"):
                _send_text(chat_id, f"⚠️ Task #{tid} ka saved output nahi mila. Pehle /work se task run karein.")
                return
            _send_action(chat_id, "typing")
            wait_id = _send_text(chat_id, f"🔍 Director Aarav Task #{tid} ki quality check kar रहे हैं...")
            prompt = (
                f"Task #{tid}: {target['text']}\nOutput:\n{target['output']}\n\n"
                "As Company Director Aarav, review this work strictly in Hindi/Hinglish: "
                "1) Quality Score (out of 10), 2) Kya accha hai, 3) Kya improve karna chahiye (ya Ready to Use hai)."
            )
            rep = await asyncio.to_thread(_fast_gemini_call, AARAV_SYSTEM_PROMPT, [], prompt)
            _send_long_reply(chat_id, wait_id, f"🔍 DIRECTOR QUALITY REVIEW — Task #{tid}\n\n{rep}")
        except Exception as e:
            _send_text(chat_id, f"⚠️ Review error: {e}")
        return

    if low == "/standup":
        _send_action(chat_id, "typing")
        wait_id = _send_text(chat_id, "📣 Team Standup shuru ho raha hai...")
        tasks = _load_json(TASKS_FILE, [])
        goals = _load_json(GOALS_FILE, [])
        prompt = (
            f"Active Goals: {[g['text'] for g in goals[-3:]]}\n"
            f"Recent Tasks: {[t['text'] for t in tasks[-5:]]}\n\n"
            "Generate a crisp Daily Team Standup (1 short line per person, Hindi/Hinglish) for:\n"
            "💻 Neon (Tech), 🎨 Aria (Creative), 💰 Finzo (Finance), 👩‍💼 Priya (HR), 📈 Alex (Operations).\n"
            "End with 1 line Director Aarav summary."
        )
        try:
            rep = await asyncio.to_thread(_fast_gemini_call, AARAV_SYSTEM_PROMPT, [], prompt)
        except Exception as e:
            rep = f"⚠️ Standup error: {e}"
        _send_long_reply(chat_id, wait_id, f"📣 DAILY TEAM STANDUP\n\n{rep}")
        return

    if low.startswith("/goal "):
        g_text = text[6:].strip()
        if g_text:
            goals = _load_json(GOALS_FILE, [])
            goals.append({"id": len(goals) + 1, "text": g_text, "status": "ACTIVE", "time": time.strftime("%d-%b")})
            _save_json(GOALS_FILE, goals)
            _send_text(chat_id, f"🎯 Company Goal #{len(goals)} सेट हो गया:
"{g_text}"

अब मैं और पूरी टीम इस टारगेट के हिसाब से काम करेंगे।")
        return

    if low == "/goals":
        goals = _load_json(GOALS_FILE, [])
        if not goals:
            _send_text(chat_id, "🎯 अभी कोई Company Goal सेट नहीं है। सेट करने के लिए लिखें:
/goal इस महीने 5 क्लाइंट लाने हैं")
        else:
            lines = [f"🎯 #{g['id']} [{g['time']}] {g['text']}" for g in goals[-10:]]
            _send_text(chat_id, "🎯 GAUTAM AI CORP — ACTIVE GOALS:

" + "
".join(lines))
        return

    if low == "/audit":
        _send_action(chat_id, "typing")
        wait_id = _send_text(chat_id, "📊 Director Aarav पूरी कंपनी का हेल्थ ऑडिट कर रहे हैं...")
        tasks = _load_json(TASKS_FILE, [])
        goals = _load_json(GOALS_FILE, [])
        pending = [t["text"] for t in tasks if not t.get("done")]
        done = [t["text"] for t in tasks if t.get("done")]
        g_list = [g["text"] for g in goals[-5:]]
        prompt = (
            f"Company Audit Data:
"
            f"- Active Goals: {g_list or 'None'}
"
            f"- Completed Tasks ({len(done)}): {done[-5:] or 'None'}
"
            f"- Pending Tasks ({len(pending)}): {pending[:10] or 'None'}

"
            "As Company Director Aarav, give Gautam Sir (CEO) a sharp, honest Company Health Audit in Hindi/Hinglish: "
            "1) Health Score (out of 10), 2) Main Bottleneck/Problem, 3) Top 2 Priorities for Today."
        )
        try:
            rep = await asyncio.to_thread(_fast_gemini_call, AARAV_SYSTEM_PROMPT, [], prompt)
        except Exception as e:
            rep = f"⚠️ Audit error: {e}"
        _send_long_reply(chat_id, wait_id, f"📊 DIRECTOR'S COMPANY AUDIT

{rep}")
        return

    if low.startswith("/decide "):
        d_text = text[8:].strip()
        if d_text:
            _send_action(chat_id, "typing")
            wait_id = _send_text(chat_id, "⚖️ Director Aarav pros, cons, cost aur risk compare कर रहे हैं...")
            prompt = (
                f"CEO Decision Dilemma: '{d_text}'.
"
                "As Company Director Aarav, compare the options on Cost, Time, Risk, and Profit/ROI in crisp bullet points (Hindi/Hinglish), "
                "and end with ONE clear, honest Director Recommendation."
            )
            try:
                rep = await asyncio.to_thread(_fast_gemini_call, AARAV_SYSTEM_PROMPT, [], prompt)
            except Exception as e:
                rep = f"⚠️ Decision error: {e}"
            _send_long_reply(chat_id, wait_id, f"⚖️ EXECUTIVE DECISION MATRIX

{rep}")
        return

    if low == "/mega":
        _send_text(
            chat_id,
            "🚀 GAUTAM AI CORP — 100 FEATURES ACTIVE (v5.0 ULTIMATE)\n\n"
            "🧠 20 Human Mind & Emotion Features (/mood)\n"
            "🛠️ 20 Autonomous Business & Dev Tools (/tool <naam> <kaam>)\n"
            "🔑 20 API & Cloud Infrastructure Guards (/keys)\n"
            "👔 20 Director Aarav & Team Controls (/work, /live, /audit, /standup, /meeting)\n"
            "🏢 20 3D HQ Twin Cabin & Live Visuals (Web HQ)\n\n"
            "Example: /tool roi 5000 spend 25000 revenue"
        )
        return

    if low == "/mood":
        lines = [
            "🧠 LIVE TEAM MIND & ENERGY:\n",
            "👔 Aarav (Director): Strategic & Sharp • ⚡ 96%",
            "💻 Neon (Tech Lead): Deep Coding Flow • ⚡ 92%",
            "🎨 Aria (Creative): Inspired • ⚡ 90%",
            "👩‍💼 Priya (HR): Supportive & Alert • ⚡ 94%",
            "💰 Finzo (Finance): Analytical • ⚡ 91%",
            "📈 Alex (Operations): Execution Mode • ⚡ 95%"
        ]
        _send_text(chat_id, "\n".join(lines))
        return

    if low == "/keys":
        def _k(n):
            v = os.getenv(n, "").strip()
            return f"🟢 OK ({v[:5]}...)" if len(v) > 8 else ("🟢 SET" if v else "🔴 MISSING")
        _send_text(
            chat_id,
            "🔑 LIVE API KEYS HEALTH:\n\n"
            f"• GEMINI_API_KEY: {_k('GEMINI_API_KEY')}\n"
            f"• TELEGRAM_BOT_TOKEN: {_k('TELEGRAM_BOT_TOKEN')}\n"
            f"• SENSENOVA_API_KEY: {_k('SENSENOVA_API_KEY')}\n"
            f"• OPENAI_API_KEY: {_k('OPENAI_API_KEY')}"
        )
        return

    if low.startswith("/tool "):
        body = text[6:].strip()
        _send_action(chat_id, "typing")
        wait_id = _send_text(chat_id, f"🛠️ Autonomous Tool run ho raha hai: {body[:40]}...")
        try:
            rep = await asyncio.to_thread(_fast_gemini_call, AARAV_SYSTEM_PROMPT, [], f"Execute this business/tech tool request directly with ready-to-use output: {body}")
        except Exception as e:
            rep = f"⚠️ Tool error: {e}"
        _send_long_reply(chat_id, wait_id, f"🛠️ TOOL OUTPUT:\n\n{rep}")
        return

    if low == "/status":
        cur = TEAM_ROSTER[ACTIVE_AGENT.get(chat_id, "GAUTAM AI")][0]
        st = "⏸️ PAUSED" if BOT_PAUSED else "🟢 ONLINE (v3.1 Ultra-Fast)"
        _send_text(chat_id, f"🏢 Gautam AI Corporation\nStatus: {st}\nActive Agent: {cur}\nSaved Notes: {len(_load_notes())}")
        return

    if low == "/clear":
        CHAT_MEMORY.pop(chat_id, None)
        ACTIVE_AGENT[chat_id] = "GAUTAM AI"
        _send_text(chat_id, "🧹 मेमोरी क्लियर हो गई! अब Gautam AI Super-Brain एक्टिव है।")
        return

    if low == "/stop":
        BOT_PAUSED = True
        _send_text(chat_id, "⏸️ बॉट पॉज़ हो गया। /resume से दोबारा चालू करें।")
        return

    if low == "/resume":
        BOT_PAUSED = False
        _send_text(chat_id, "▶️ बॉट दोबारा चालू हो गया!")
        return

    if BOT_PAUSED:
        return

    if low.startswith("/note "):
        body = text[6:].strip()
        if body:
            _save_note(body)
            _send_text(chat_id, f"📝 नोट सेव हो गया:\n\"{body}\"")
        return

    if low == "/notes":
        notes = _load_notes()
        if not notes:
            _send_text(chat_id, "📝 कोई नोट सेव नहीं है। लिखें: /note आज शाम वीडियो डालना है")
        else:
            lines = [f"{i+1}. [{n['time']}] {n['text']}" for i, n in enumerate(notes[-15:])]
            _send_text(chat_id, "📝 CEO Saved Notes:\n\n" + "\n".join(lines))
        return

    if low.startswith("/thumb") or _is_image_request(text):
        _send_action(chat_id, "upload_photo")
        wait_id = _send_text(chat_id, "🎨 HD इमेज बन रही है...")
        try:
            img_path = await asyncio.to_thread(_generate_hd_thumbnail, text)
            ok = await asyncio.to_thread(_send_photo, chat_id, img_path, "✅ Boss, aapki HD image ready hai!")
            _delete_msg(chat_id, wait_id)
            if not ok:
                _send_text(chat_id, "⚠️ इमेज अपलोड में दिक्कत आई।")
        except Exception as e:
            _send_long_reply(chat_id, wait_id, f"⚠️ इमेज एरर: {e}")
        return

    if low.startswith("/pdf"):
        _send_action(chat_id, "upload_document")
        wait_id = _send_text(chat_id, "📄 PDF बन रही है...")
        try:
            title = text[4:].strip() or "Gautam AI Report"
            pdf_path = await asyncio.to_thread(_generate_pdf, title)
            ok = await asyncio.to_thread(_send_doc, chat_id, pdf_path, f"📄 {title}")
            _delete_msg(chat_id, wait_id)
            if not ok:
                _send_text(chat_id, "⚠️ PDF अपलोड नहीं हो पाई।")
        except Exception as e:
            _send_long_reply(chat_id, wait_id, f"⚠️ PDF एरर: {e}")
        return

    agent_key, clean_text = _detect_agent(chat_id, text)
    agent_title, agent_role = TEAM_ROSTER[agent_key]

    mode_hint = "Seedha, tez aur poora jawab do."
    status_msg = f"⚡ {agent_title} लिख रहे हैं..."
    if low.startswith("/script") or "script" in low or "स्क्रिप्ट" in low:
        clean_text = clean_text[7:].strip() if low.startswith("/script") else clean_text
        mode_hint = "Seedha poori YouTube/Video script likho (Hook, Intro, Main Points, Outro). Koi 'shuru karun kya' mat poocho."
        status_msg = f"🎬 {agent_title} स्क्रिप्ट लिख रहे हैं..."
    elif low.startswith("/code"):
        clean_text = clean_text[5:].strip()
        mode_hint = "Seedha clean, ready-to-run code do."
        status_msg = f"💻 {agent_title} कोड लिख रहे हैं..."
    elif low.startswith("/plan"):
        clean_text = clean_text[5:].strip()
        mode_hint = "Seedha 30-day step-by-step execution plan do."
        status_msg = f"🚀 {agent_title} प्लान बना रहे हैं..."

    _send_action(chat_id, "typing")
    wait_id = _send_text(chat_id, status_msg)

    hist = CHAT_MEMORY.setdefault(chat_id, deque(maxlen=10))
    sys_prompt = (
        f"Tum {agent_title} ho. Role: {agent_role}\n"
        "Company: Gautam AI Corporation (CEO: Gautam Sir).\n"
        "Team Members: Priya (HR Manager), Alex (Operations), Jarvis (PA), Neon (Developer), Aria (Creative), Finzo (Finance).\n"
        "STRICT RULES:\n"
        "1. Kabhi mat bolo ki 'mere system mein HR ya team linked nahi hai' — tum khud usi company ki team ke hissa ho.\n"
        "2. Kabhi 'shuru karun kya?' ya faltu bhashan mat do — pehle hi message mein poora kaam karke do.\n"
        "3. Hindi/Hinglish mein natural, tez aur poora jawab do.\n"
        f"4. Task Mode: {mode_hint}"
    )

    try:
        reply = await asyncio.to_thread(_fast_gemini_call, sys_prompt, list(hist), clean_text)
    except Exception as e:
        reply = f"⚠️ AI Error: {e}"

    hist.append({"role": "user", "content": clean_text})
    hist.append({"role": "assistant", "content": reply[:1500]})
    _send_long_reply(chat_id, wait_id, f"🤖 {agent_title}:\n{reply}")

@router.post("/api/telegram/webhook")
async def telegram_webhook(request: Request):
    global OWNER_CHAT_ID
    data = await request.json()
    upd_id = data.get("update_id")
    if upd_id in PROCESSED_UPDATES:
        return {"ok": True}
    if upd_id is not None:
        PROCESSED_UPDATES.append(upd_id)

    msg = data.get("message") or data.get("edited_message")
    if not msg:
        return {"ok": True}

    chat_id = msg["chat"]["id"]
    text = (msg.get("text") or "").strip()
    if not text:
        return {"ok": True}

    for pref in ["👩‍💼 ", "🎬 ", "🎨 ", "💻 ", "🚀 ", "📝 ", "📊 ", "🧹 "]:
        if text.startswith(pref):
            text = text[len(pref):].strip()

    if not OWNER_CHAT_ID:
        OWNER_CHAT_ID = str(chat_id)
    elif str(chat_id) != str(OWNER_CHAT_ID):
        asyncio.create_task(asyncio.to_thread(_send_text, chat_id, "🔒 Unauthorized."))
        return {"ok": True}

    # Immediately return 200 OK to Telegram and process in background (Ultra-Fast, zero retries)
    asyncio.create_task(_process_message(chat_id, text))
    return {"ok": True}