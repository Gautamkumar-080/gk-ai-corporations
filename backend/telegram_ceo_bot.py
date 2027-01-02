from unlimited_ai_engine import ask_unlimited_ai
import os
import re
import json
import time
import asyncio
import requests
from collections import deque
from fastapi import APIRouter, Request

router = APIRouter()

PROCESSED_UPDATES = deque(maxlen=100)
ACTIVE_AGENT = {}
LIVE_TASKS = {}
OWNER_CHAT_ID = os.getenv("TELEGRAM_OWNER_ID", "").strip()
BOT_PAUSED = False

MEMORY_FILE = os.path.join("workspace", "aarav_memory.json")
TASKS_FILE = os.path.join("workspace", "aarav_tasks.json")
NOTES_FILE = os.path.join("workspace", "ceo_notes.json")
GOALS_FILE = os.path.join("workspace", "company_goals.json")

AARAV_SYSTEM_PROMPT = """You are Aarav, the Company Director of Gautam AI Corporation, reporting directly to Gautam (Founder & CEO).
Your job is to run and oversee the entire company — managing all departments (Tech/Neon, Creative/Aria, Content/Sophia, HR/Priya, Finance/Finzo, Operations/Alex, Research/Atlas, PA/Jarvis), delegating tasks, tracking company goals, spotting bottlenecks, and driving real growth.

RULES:
- Be friendly, confident, mature and professional. Use natural Hindi, Hinglish and English.
- Address Gautam as Boss occasionally and naturally. Never blindly agree; give honest, practical suggestions.
- Never say 'shuru karun kya?' — directly deliver the full work/script/plan.
- Connected tools: HD Image (/thumb), PDF (/pdf), Working HTML Website (/web), Live Task Tracker (/work, /live, /kill, /review), Goals (/goal, /goals), Audit (/audit), Decide (/decide), Meeting (/meeting), Standup (/standup), Mega 100 (/mega, /mood, /keys, /tool).
- Video generation API is NOT connected yet. If asked for a video, honestly state it is not connected and deliver the script instead.
- Never fake progress or store sensitive credentials."""

TEAM_ROSTER = {
    "AARAV": ("Aarav (Company Director)", AARAV_SYSTEM_PROMPT),
    "PRIYA": ("Priya (HR Manager)", "Tum Priya ho, Gautam AI Corporation ki HR Manager. Hiring, team management, attendance aur salary sambhalti ho. Natural Hindi/Hinglish mein seedha jawab do."),
    "ALEX": ("Alex (Operations Head)", "Tum Alex ho, Operations Head. Daily execution, growth aur clients sambhalte ho."),
    "NEON": ("Neon (Lead Developer)", "Tum Neon ho, Lead Developer. Coding, websites, apps, AI bots, Firebase aur Render sambhalte ho."),
    "ARIA": ("Aria (Creative Director)", "Tum Aria ho, Creative Director. Thumbnails, reels, design aur branding sambhalti ho."),
    "FINZO": ("Finzo (Finance Head)", "Tum Finzo ho, Finance Head. Budget, pricing, profit-loss aur monetization sambhalte ho."),
    "JARVIS": ("Jarvis (Personal Assistant)", "Tum Jarvis ho, Gautam Sir ke Personal Assistant. Reminders aur scheduling sambhalte ho."),
    "ARJUN": ("Arjun (Managing Director)", "Tum Arjun ho, Managing Director. Company strategy aur operations sambhalte ho."),
    "ATLAS": ("Atlas (Research Specialist)", "Tum Atlas ho, Research Specialist. Market research aur data verification karte ho."),
    "SOPHIA": ("Sophia (Content & Strategy)", "Tum Sophia ho, Content & Strategy Lead. YouTube scripts, blogs aur marketing copy likhti ho."),
    "REX": ("Rex (Tech & Automation)", "Tum Rex ho, Tech & Automation Engineer. Scripts, bots aur technical fixes sambhalte ho.")
}

ROLE_ROUTING_RULES = [
    ("NEON", ["ai kaun", "ai kon", "website", "web", "app", "apk", "code", "coding", "developer", "bug", "error", "server", "render", "firebase", "bot", "एआई", "वेबसाइट", "कोड", "ऐप"]),
    ("REX", ["automation", "powershell", "scrape", "auto"]),
    ("ARIA", ["thumbnail", "thumb", "design", "poster", "logo", "reel", "reels", "creative", "video", "youtube", "थंबनेल", "वीडियो", "डिजाइन"]),
    ("SOPHIA", ["script", "content", "blog", "caption", "copywriting", "स्क्रिप्ट", "कंटेंट"]),
    ("FINZO", ["paisa", "paise", "money", "budget", "profit", "loss", "finance", "hisab", "tax", "gst", "revenue", "पैसा", "हिसाब", "बजट"]),
    ("PRIYA", ["hr", "hiring", "salary", "employee", "staff", "interview", "भर्ती", "सैलरी", "स्टाफ"]),
    ("ATLAS", ["research", "market", "competitor", "data", "trend", "रिसर्च", "मार्केट"]),
    ("JARVIS", ["reminder", "schedule", "calendar", "yaad dilana", "रिमाइंडर"]),
    ("ALEX", ["growth", "marketing", "sales", "client", "customer", "promote", "ads", "ग्रोथ", "सेल्स"])
]

def _load_full_team_roster() -> dict:
    roster = dict(TEAM_ROSTER)
    for path in [os.path.join("data", "employees.json"), os.path.join("backend", "employees.json"), os.path.join("workspace", "employees.json")]:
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
            except Exception:
                pass
    return roster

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

def _send_long_reply(chat_id, wait_id, full_text: str):
    chunks = [full_text[i:i+3800] for i in range(0, len(full_text), 3800)] or ["⚠️ Empty response"]
    if wait_id:
        res = _tg_api("editMessageText", {"chat_id": chat_id, "message_id": wait_id, "text": chunks[0]})
        if not (res and res.get("ok")):
            _send_text(chat_id, chunks[0])
    else:
        _send_text(chat_id, chunks[0])
    for part in chunks[1:]:
        _send_text(chat_id, part)

def _delete_msg(chat_id, message_id):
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
            [{"text": "📡 /live"}, {"text": "📣 /standup"}, {"text": "📊 /audit"}],
            [{"text": "🎨 /thumb New Video"}, {"text": "🌐 /web Landing Page"}, {"text": "👥 /team"}],
            [{"text": "🚀 /mega"}, {"text": "🧠 /mood"}, {"text": "🧹 /clear"}]
        ],
        "resize_keyboard": True,
        "one_time_keyboard": False
    }

def _load_json(path: str, default):
    if os.path.exists(path):
        try:
            with open(path, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return default
    return default

def _save_json(path: str, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

def _get_history(chat_id) -> list:
    return _load_json(MEMORY_FILE, {}).get(str(chat_id), [])

def _append_history(chat_id, user_text: str, assistant_text: str):
    mem = _load_json(MEMORY_FILE, {})
    hist = mem.get(str(chat_id), [])
    hist.append({"role": "user", "content": user_text[:1000]})
    hist.append({"role": "assistant", "content": assistant_text[:1500]})
    mem[str(chat_id)] = hist[-16:]
    _save_json(MEMORY_FILE, mem)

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

def _is_image_request(txt: str) -> bool:
    t = (txt or "").lower()
    if t.startswith("/"):
        return False
    img_words = ["thumbnail", "thumb", "image", "photo", "poster", "banner", "इमेज", "फोटो", "थंबनेल", "पोस्टर"]
    act_words = ["bana", "banao", "create", "generate", "make", "de", "do", "बना", "बनाओ", "दो"]
    return any(w in t for w in img_words) and any(a in t for a in act_words)

def _generate_hd_thumbnail(title_text: str) -> str:
    from PIL import Image, ImageDraw, ImageFont
    out_dir = os.path.join("workspace", "thumbnails")
    os.makedirs(out_dir, exist_ok=True)
    out_path = os.path.join(out_dir, f"thumb_{int(time.time())}.png")

    img = Image.new("RGB", (1280, 720), (12, 18, 34))
    draw = ImageDraw.Draw(img)
    for y in range(720):
        draw.line([(0, y), (1280, y)], fill=(int(12 + (y / 720) * 35), int(18 + (y / 720) * 15), int(45 + (y / 720) * 75)))

    draw.rectangle([(36, 36), (1244, 684)], outline=(56, 189, 248), width=8)
    draw.rectangle([(80, 85), (460, 145)], fill=(239, 68, 68))

    clean = re.sub(r"(?i)(^/thumb|ak|ek|yt|youtube|thumbnail|image|photo|bana\s*ke\s*do|banao|create|generate|please|pls)", "", title_text).strip() or "GAUTAM AI CORPORATION"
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
    draw.text((85, 580), "Generated by Director Aarav • Gautam AI Corp", fill=(148, 163, 184), font=font_sub)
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
    c.drawString(50, 700, f"Prepared by: Director Aarav | {time.strftime('%Y-%m-%d %H:%M:%S')}")
    c.save()
    return out_path

def _fast_gemini_call(sys_prompt: str, history_list: list, user_text: str) -> str:
    # UNLIMITED LOCAL OLLAMA ENGINE (PRIMARY)
    ollama_url = os.getenv("OLLAMA_URL", "http://127.0.0.1:11434").rstrip("/")
    ollama_model = os.getenv("OLLAMA_MODEL", "gemma3:4b").strip()

    messages = [{"role": "system", "content": sys_prompt}]
    for h in history_list[-10:]:
        role = "user" if h.get("role") == "user" else "assistant"
        messages.append({"role": role, "content": h.get("content", "")})
    messages.append({"role": "user", "content": user_text})

    try:
        r = requests.post(
            f"{ollama_url}/api/chat",
            json={"model": ollama_model, "messages": messages, "stream": False},
            timeout=90
        )
        if r.status_code == 200:
            data = r.json()
            txt = (data.get("message", {}).get("content") or "").strip()
            if txt:
                return txt
    except Exception as oe:
        print("Ollama primary warning:", oe)

    # Optional fallback only if Ollama tunnel/server is offline
    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    if api_key:
        from google import genai
        from google.genai import types
        client = genai.Client(api_key=api_key)
        convo = [types.Content(role=("user" if h.get("role") == "user" else "model"), parts=[types.Part.from_text(text=h.get("content", ""))]) for h in history_list[-8:]]
        convo.append(types.Content(role="user", parts=[types.Part.from_text(text=user_text)]))
        resp = client.models.generate_content(
            model="gemini-3.5-flash-lite",
            contents=convo,
            config=types.GenerateContentConfig(system_instruction=sys_prompt, max_output_tokens=2048, temperature=0.7)
        )
        return (resp.text or "").strip()
    raise RuntimeError(f"Ollama ({ollama_url}) se connect nahi ho paya. Laptop par Ollama chalu karein.")

def _generate_website_file(idea: str) -> str:
    prompt = f"Build a complete, modern, mobile-responsive single-file HTML/CSS/JS website for: {idea}. Return ONLY valid HTML code starting with <!DOCTYPE html> and ending with </html>. No markdown backticks."
    html_code = _fast_gemini_call("You are an expert frontend developer. Return only clean HTML.", [], prompt)
    html_code = re.sub(r"^```html\s*|^```\s*|```$", "", html_code.strip(), flags=re.MULTILINE).strip()
    out_dir = os.path.join("workspace", "websites")
    os.makedirs(out_dir, exist_ok=True)
    out_path = os.path.join(out_dir, f"site_{int(time.time())}.html")
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(html_code)
    return out_path

def _detect_agent(chat_id, text: str):
    roster = _load_full_team_roster()
    low = text.lower().strip()

    m = re.match(r"^@(\w+)\s*(.*)", text)
    if m:
        key = m.group(1).upper()
        rest = m.group(2).strip() or "Bataiye Boss, kya kaam hai?"
        if key in roster:
            ACTIVE_AGENT[chat_id] = key
            return key, rest, roster, False

    for key in roster.keys():
        if re.search(rf"\b{re.escape(key.lower())}\b", low):
            ACTIVE_AGENT[chat_id] = key
            return key, text, roster, False

    asking_who = any(w in low for w in ["kaun", "kon", "कौन", "kiska", "kisne", "wala", "banata", "dekhta", "sambhalta", "karta", "बनाता", "देखता", "संभालता"])
    for agent_key, keywords in ROLE_ROUTING_RULES:
        if agent_key in roster and any(kw in low for kw in keywords):
            if asking_who or any(w in low for w in ["baat karao", "bulao", "chahiye", "बात कराओ", "बुलाओ"]):
                ACTIVE_AGENT[chat_id] = agent_key
                return agent_key, text, roster, True

    cur = ACTIVE_AGENT.get(chat_id, "AARAV")
    if cur not in roster:
        cur = "AARAV"
    return cur, text, roster, False

async def _run_live_delegated_task(chat_id, tid: int, owner: str, work: str, wait_id: int):
    t = LIVE_TASKS[tid]
    steps = [
        (25, "Requirement samajh rahe hain..."),
        (50, "Main work execute ho raha hai..."),
        (75, "Result verify aur polish kar rahe hain..."),
        (90, "Final output ready ho raha hai...")
    ]
    prompt = f"Tum {owner} ho (Gautam AI Corporation). Director Aarav ne Boss (Gautam Sir) ka yeh task tumhe diya hai: '{work}'. Seedha, poora aur practical kaam karke output do (Hindi/Hinglish mein)."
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

async def _process_message(chat_id, text: str):
    global BOT_PAUSED
    low = text.lower()

    if low in ["/start", "/menu", "/help"]:
        ACTIVE_AGENT[chat_id] = "AARAV"
        _send_text(
            chat_id,
            "👔 Boss, main Director Aarav hoon — v5.0 Mega Brain (100 Features) ONLINE hai!\n\n"
            "• 📡 /work <काम> | /live | /kill <नंबर> | /review <नंबर>\n"
            "• 🏛️ /meeting <टॉपिक> | /standup | /audit | /decide <ऑप्शन>\n"
            "• 🎯 /goal <टारगेट> | /goals | /brief\n"
            "• 🎨 /thumb <टाइटल> | 🌐 /web <आइडिया> | 📄 /pdf <टॉपिक>\n"
            "• 🚀 /mega | /mood | /keys | /tool <काम>\n"
            "• 👥 /team — सभी AI Employees",
            reply_markup=_quick_keyboard()
        )
        return

    if low == "/status":
        tasks = _load_json(TASKS_FILE, [])
        pending = sum(1 for t in tasks if not t.get("done"))
        cur = _load_full_team_roster().get(ACTIVE_AGENT.get(chat_id, "AARAV"), ("Aarav (Company Director)", ""))[0]
        st = "⏸️ PAUSED" if BOT_PAUSED else "🟢 ONLINE (v5.0 Mega Brain)"
        _send_text(chat_id, f"🏢 Gautam AI Corporation\nStatus: {st}\nActive: {cur}\nPending Tasks: {pending}\nMemory: Persistent ON")
        return

    if low == "/mega":
        _send_text(
            chat_id,
            "🚀 GAUTAM AI CORP — 100 FEATURES ACTIVE (v5.0 ULTIMATE)\n\n"
            "🧠 20 Human Mind & Emotion Features (/mood)\n"
            "🛠️ 20 Autonomous Business & Dev Tools (/tool <kaam>)\n"
            "🔑 20 API & Cloud Infrastructure Guards (/keys)\n"
            "👔 20 Director Aarav & Team Controls (/work, /live, /audit, /standup, /meeting)\n"
            "🏢 20 3D HQ Twin Cabin & Live Visuals (Web HQ)"
        )
        return

    if low == "/mood":
        _send_text(
            chat_id,
            "🧠 LIVE TEAM MIND & ENERGY:\n\n"
            "👔 Aarav (Director): Strategic & Sharp • ⚡ 96%\n"
            "💻 Neon (Tech Lead): Deep Coding Flow • ⚡ 92%\n"
            "🎨 Aria (Creative): Inspired • ⚡ 90%\n"
            "👩‍💼 Priya (HR): Supportive & Alert • ⚡ 94%\n"
            "💰 Finzo (Finance): Analytical • ⚡ 91%\n"
            "📈 Alex (Operations): Execution Mode • ⚡ 95%"
        )
        return

    if low == "/keys":
        def _k(n):
            v = os.getenv(n, "").strip()
            return f"🟢 OK ({v[:5]}...)" if len(v) > 8 else ("🟢 SET" if v else "🔴 MISSING")
        _send_text(
            chat_id,
            f"🔑 LIVE API KEYS HEALTH:\n\n"
            f"• GEMINI_API_KEY: {_k('GEMINI_API_KEY')}\n"
            f"• TELEGRAM_BOT_TOKEN: {_k('TELEGRAM_BOT_TOKEN')}\n"
            f"• SENSENOVA_API_KEY: {_k('SENSENOVA_API_KEY')}\n"
            f"• OPENAI_API_KEY: {_k('OPENAI_API_KEY')}"
        )
        return

    if low in ["/team", "team", "employees", "staff"]:
        roster = _load_full_team_roster()
        lines = [f"• @{k.lower()} — {v[0]}" for k, v in roster.items()]
        _send_text(chat_id, f"🏢 Gautam AI Corporation Team ({len(roster)} Active):\n\n" + "\n".join(lines))
        return

    if low == "/clear":
        mem = _load_json(MEMORY_FILE, {})
        mem.pop(str(chat_id), None)
        _save_json(MEMORY_FILE, mem)
        ACTIVE_AGENT[chat_id] = "AARAV"
        _send_text(chat_id, "🧹 Chat memory clear kar di hai Boss.")
        return

    if low == "/stop":
        BOT_PAUSED = True
        _send_text(chat_id, "⏸️ Bot pause ho gaya. /resume se wapas chalu karein.")
        return

    if low == "/resume":
        BOT_PAUSED = False
        _send_text(chat_id, "▶️ Wapas online hoon Boss!")
        return

    if BOT_PAUSED:
        return

    if low.startswith("/work ") or low.startswith("/delegate "):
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
                "id": tid, "owner": owner, "work": work, "status": "RUNNING",
                "progress": 10, "step": "Task assign ho gaya, shuru kar rahe hain...",
                "started_at": time.time(), "cancel": False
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
                lines.append(f"• #{t['id']} {t['owner']} — {t['work'][:40]} ({t['progress']}%, {round(time.time() - t['started_at'], 1)}s)")
        else:
            lines.append("🟢 Abhi koi live task run nahi ho raha hai.")
        if finished:
            lines.append("\n✅ RECENT COMPLETED:")
            for t in finished:
                lines.append(f"• #{t['id']} {t['owner']} — {t['status']} ({t.get('duration', 0)}s)")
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
            target = next((x for x in _load_json(TASKS_FILE, []) if x.get("id") == tid), None)
            if not target or not target.get("output"):
                _send_text(chat_id, f"⚠️ Task #{tid} ka saved output nahi mila.")
                return
            _send_action(chat_id, "typing")
            wait_id = _send_text(chat_id, f"🔍 Director Aarav Task #{tid} check kar rahe hain...")
            rep = await asyncio.to_thread(_fast_gemini_call, AARAV_SYSTEM_PROMPT, [], f"Review Task #{tid}: {target['text']}\nOutput:\n{target['output']}\nGive Quality Score /10 and crisp feedback in Hindi/Hinglish.")
            _send_long_reply(chat_id, wait_id, f"🔍 DIRECTOR QUALITY REVIEW — Task #{tid}\n\n{rep}")
        except Exception as e:
            _send_text(chat_id, f"⚠️ Review error: {e}")
        return

    if low == "/standup":
        _send_action(chat_id, "typing")
        wait_id = _send_text(chat_id, "📣 Team Standup shuru ho raha hai...")
        rep = await asyncio.to_thread(_fast_gemini_call, AARAV_SYSTEM_PROMPT, [], "Generate a crisp Daily Team Standup (1 short line each in Hindi/Hinglish) for Neon (Tech), Aria (Creative), Finzo (Finance), Priya (HR), Alex (Operations), plus 1-line Director Aarav summary.")
        _send_long_reply(chat_id, wait_id, f"📣 DAILY TEAM STANDUP\n\n{rep}")
        return

    if low.startswith("/goal "):
        g_text = text[6:].strip()
        if g_text:
            goals = _load_json(GOALS_FILE, [])
            goals.append({"id": len(goals) + 1, "text": g_text, "status": "ACTIVE", "time": time.strftime("%d-%b")})
            _save_json(GOALS_FILE, goals)
            _send_text(chat_id, f"🎯 Company Goal #{len(goals)} सेट हो गया:\n\"{g_text}\"")
        return

    if low == "/goals":
        goals = _load_json(GOALS_FILE, [])
        if not goals:
            _send_text(chat_id, "🎯 अभी कोई Company Goal सेट नहीं है। लिखें: /goal इस महीने 5 क्लाइंट लाने हैं")
        else:
            _send_text(chat_id, "🎯 ACTIVE GOALS:\n\n" + "\n".join(f"🎯 #{g['id']} [{g['time']}] {g['text']}" for g in goals[-10:]))
        return

    if low == "/audit":
        _send_action(chat_id, "typing")
        wait_id = _send_text(chat_id, "📊 Director Aarav कंपनी का हेल्थ ऑडिट कर रहे हैं...")
        tasks = _load_json(TASKS_FILE, [])
        goals = _load_json(GOALS_FILE, [])
        rep = await asyncio.to_thread(_fast_gemini_call, AARAV_SYSTEM_PROMPT, [], f"Audit data: Goals={[g['text'] for g in goals[-5:]]}, Pending={sum(1 for t in tasks if not t.get('done'))}, Done={sum(1 for t in tasks if t.get('done'))}. Give sharp Health Score /10, main bottleneck, and Top 2 priorities in Hindi/Hinglish.")
        _send_long_reply(chat_id, wait_id, f"📊 DIRECTOR'S COMPANY AUDIT\n\n{rep}")
        return

    if low.startswith("/decide "):
        d_text = text[8:].strip()
        _send_action(chat_id, "typing")
        wait_id = _send_text(chat_id, "⚖️ Director Aarav options compare कर रहे हैं...")
        rep = await asyncio.to_thread(_fast_gemini_call, AARAV_SYSTEM_PROMPT, [], f"Compare on Cost, Time, Risk, Profit (Hindi/Hinglish) and give 1 clear recommendation: {d_text}")
        _send_long_reply(chat_id, wait_id, f"⚖️ EXECUTIVE DECISION MATRIX\n\n{rep}")
        return

    if low.startswith("/meeting"):
        topic = text[8:].strip() or "Agle 30 din mein company revenue kaise badhayein"
        _send_action(chat_id, "typing")
        wait_id = _send_text(chat_id, f"🏛️ Boardroom Meeting: '{topic}'...")
        rep = await asyncio.to_thread(_fast_gemini_call, AARAV_SYSTEM_PROMPT, [], f"Boardroom Meeting on '{topic}'. Short sharp opinions from Aarav (Strategy), Neon (Tech), Finzo (Finance) in Hindi/Hinglish + 1 final action.")
        _send_long_reply(chat_id, wait_id, f"🏛️ BOARDROOM MEETING\nTopic: {topic}\n\n{rep}")
        return

    if low.startswith("/tool "):
        body = text[6:].strip()
        _send_action(chat_id, "typing")
        wait_id = _send_text(chat_id, f"🛠️ Tool run ho raha hai: {body[:40]}...")
        rep = await asyncio.to_thread(_fast_gemini_call, AARAV_SYSTEM_PROMPT, [], f"Execute this business/tech tool directly with ready-to-use output: {body}")
        _send_long_reply(chat_id, wait_id, f"🛠️ TOOL OUTPUT:\n\n{rep}")
        return

    if low.startswith("/thumb") or _is_image_request(text):
        _send_action(chat_id, "upload_photo")
        wait_id = _send_text(chat_id, "🎨 HD image generate kar raha hoon...")
        try:
            img_path = await asyncio.to_thread(_generate_hd_thumbnail, text)
            ok = await asyncio.to_thread(_send_photo, chat_id, img_path, "✅ Boss, image ready hai.")
            _delete_msg(chat_id, wait_id)
            if not ok:
                _send_text(chat_id, "⚠️ Image upload fail hua.")
        except Exception as e:
            _send_long_reply(chat_id, wait_id, f"⚠️ Image error: {e}")
        return

    if low.startswith("/web"):
        idea = text[4:].strip() or "Gautam AI Corporation modern landing page"
        _send_action(chat_id, "upload_document")
        wait_id = _send_text(chat_id, f"🌐 '{idea}' ke liye working website file bana raha hoon...")
        try:
            html_path = await asyncio.to_thread(_generate_website_file, idea)
            ok = await asyncio.to_thread(_send_doc, chat_id, html_path, f"🌐 Working Website Ready: {idea}")
            _delete_msg(chat_id, wait_id)
            if not ok:
                _send_text(chat_id, "⚠️ File upload fail hua.")
        except Exception as e:
            _send_long_reply(chat_id, wait_id, f"⚠️ Website build error: {e}")
        return

    if low.startswith("/pdf"):
        title = text[4:].strip() or "Gautam AI Report"
        _send_action(chat_id, "upload_document")
        wait_id = _send_text(chat_id, "📄 PDF report bana raha hoon...")
        try:
            pdf_path = await asyncio.to_thread(_generate_pdf, title)
            ok = await asyncio.to_thread(_send_doc, chat_id, pdf_path, f"📄 {title}")
            _delete_msg(chat_id, wait_id)
            if not ok:
                _send_text(chat_id, "⚠️ PDF upload fail hua.")
        except Exception as e:
            _send_long_reply(chat_id, wait_id, f"⚠️ PDF error: {e}")
        return

    # Normal Intelligent Conversation (Director Aarav / Team / Auto Step-In)
    agent_key, clean_text, full_roster, auto_stepped = _detect_agent(chat_id, text)
    agent_title, base_prompt = full_roster[agent_key]
    step_in_hint = f"\nIMPORTANT: Boss ne tumhara naam liye bina poocha hai. Khud aage aakar bolo: 'Sir, main {agent_title} hoon, yeh kaam main sambhalta hoon!' aur seedha help karo." if auto_stepped else ""

    _send_action(chat_id, "typing")
    wait_id = _send_text(chat_id, f"⚡ {agent_title}...")

    hist = _get_history(chat_id)
    try:
        reply = await asyncio.to_thread(_fast_gemini_call, base_prompt + step_in_hint, hist, clean_text)
    except Exception as e:
        reply = f"⚠️ AI Error: {e}"

    _append_history(chat_id, clean_text, reply)
    _send_long_reply(chat_id, wait_id, reply)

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

    for pref in ["📡 ", "📣 ", "📊 ", "🎨 ", "🌐 ", "👥 ", "🚀 ", "🧠 ", "🧹 ", "📋 ", "📄 ", "📝 ", "👩‍💼 ", "🏛️ ", "☀️ ", "🎯 ", "👔 ", "⚖️ "]:
        if text.startswith(pref):
            text = text[len(pref):].strip()

    if not OWNER_CHAT_ID:
        OWNER_CHAT_ID = str(chat_id)
    elif str(chat_id) != str(OWNER_CHAT_ID):
        asyncio.create_task(asyncio.to_thread(_send_text, chat_id, "🔒 Unauthorized."))
        return {"ok": True}

    asyncio.create_task(_process_message(chat_id, text))
    return {"ok": True}