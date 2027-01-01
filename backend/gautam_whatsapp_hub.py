# -*- coding: utf-8 -*-
import os, json, re, urllib.request
from datetime import datetime
from pathlib import Path
from fastapi import APIRouter, Request, Query
from fastapi.responses import PlainTextResponse
from pydantic import BaseModel
import ai_engine

router = APIRouter()
ROOT_DIR = Path(__file__).resolve().parent.parent
LOG_FILE = ROOT_DIR / "data" / "whatsapp_ceo_logs.json"
LOG_FILE.parent.mkdir(parents=True, exist_ok=True)

CEO_ALLOWED_NUMBERS = {"8999268120", "918999268120", "+918999268120"}

GAUTAM_AI_PROMPT = (
    "तुम Gautam AI हो — Gautam AI Corporation के Chief AI Super-Brain और CEO गौतम पंडित के सबसे भरोसेमंद डिजिटल दिमाग। "
    "तुम हिंदी और हिंग्लिश में साफ, स्मार्ट और प्रैक्टिकल जवाब देते हो। तुम पूरी 19-एम्प्लॉई टीम (Alex, Jarvis, Neon, Aria, Ryan, Finzo आदि) को मैनेज करते हो।"
)

EMP_ALIASES = {
    "gautam": ("GAUTAM_AI", "Gautam AI Super-Brain", GAUTAM_AI_PROMPT),
    "alex":   ("ALEX", "Alex (Managing Director)", "तुम Alex हो, Managing Director। हिंदी/हिंग्लिश में संक्षिप्त और प्रोफेशनल जवाब दो।"),
    "jarvis": ("JARVIS", "Jarvis (Personal Assistant)", "तुम Jarvis हो, CEO के Personal Assistant। हिंदी/हिंग्लिश में तुरंत मदद करो।"),
    "neon":   ("NEON", "Neon (Website Developer)", "तुम Neon हो, Full-Stack Website Developer। कोडिंग और वेबसाइट का जवाब दो।"),
    "lucas":  ("LUCAS", "Lucas (Android Developer)", "तुम Lucas हो, Android App Developer। ऐप और Play Store का जवाब दो।"),
    "aria":   ("ARIA", "Aria (Thumbnail Designer)", "तुम Aria हो, Thumbnail Designer। हाई-CTR थंबनेल और डिज़ाइन की सलाह दो।"),
    "pixel":  ("PIXEL", "Pixel (Graphic Designer)", "तुम Pixel हो, Graphic Designer। पोस्टर, बैनर और लोगो की सलाह दो।"),
    "ryan":   ("RYAN", "Ryan (Video Editor)", "तुम Ryan हो, Video Editor। वीडियो एडिटिंग, रील्स और शॉर्ट्स का जवाब दो।"),
    "finzo":  ("FINZO", "Finzo (Finance & CA)", "तुम Finzo हो, Finance Manager & CA। बजट, GST और खर्चों का हिसाब बताओ।"),
    "nova":   ("NOVA", "Nova (Marketing Manager)", "तुम Nova हो, Marketing Manager। इंस्टाग्राम, मेटा ऐड्स और ग्रोथ बताओ।"),
    "vision": ("VISION", "Vision (YouTube Manager)", "तुम Vision हो, YouTube Manager। यूट्यूब SEO, टाइटल और व्यूज़ ग्रोथ बताओ।"),
    "sophia": ("SOPHIA", "Sophia (HR Manager)", "तुम Sophia हो, HR Manager। टीम मैनेजमेंट और रिपोर्ट्स बताओ।"),
    "cyrus":  ("CYRUS", "Cyrus (Security Engineer)", "तुम Cyrus हो, Security Engineer। सिस्टम और API की सुरक्षा बताओ।"),
    "atlas":  ("ATLAS", "Atlas (Research Head)", "तुम Atlas हो, Research Specialist। मार्केट रिसर्च और डेटा एनालिसिस बताओ।"),
}

def _clean_phone(p: str) -> str:
    return re.sub(r"[^0-9]", "", str(p or ""))

def _is_ceo(phone: str) -> bool:
    c = _clean_phone(phone)
    return c.endswith("8999268120")

def _append_log(entry: dict):
    logs = []
    if LOG_FILE.exists():
        try:
            logs = json.loads(LOG_FILE.read_text(encoding="utf-8"))
        except Exception:
            logs = []
    logs.insert(0, entry)
    LOG_FILE.write_text(json.dumps(logs[:60], indent=2, ensure_ascii=False), encoding="utf-8")

def _send_whatsapp_cloud(to_phone: str, text: str) -> bool:
    token = (os.getenv("WHATSAPP_TOKEN") or "").strip()
    phone_id = (os.getenv("WHATSAPP_PHONE_ID") or "").strip()
    if not token or not phone_id:
        return False
    url = f"https://graph.facebook.com/v20.0/{phone_id}/messages"
    payload = {
        "messaging_product": "whatsapp",
        "to": _clean_phone(to_phone),
        "type": "text",
        "text": {"body": text[:3800]}
    }
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json", "Authorization": f"Bearer {token}"},
        method="POST"
    )
    try:
        with urllib.request.urlopen(req, timeout=8) as r:
            return r.status in (200, 201)
    except Exception:
        return False

async def process_ceo_whatsapp_command(sender: str, text: str) -> dict:
    if not _is_ceo(sender):
        return {"ok": False, "reply": "🔒 Access Denied: यह कंट्रोल सिर्फ़ CEO नंबर 8999268120 के लिए लॉक है।"}

    msg = (text or "").strip()
    low = msg.lower()
    reply = ""
    handled_by = "Gautam AI Super-Brain"

    # Import real tools engine if available
    try:
        import employee_tools_engine as ete
    except Exception:
        ete = None

    if low in ("/help", "help", "menu"):
        reply = (
            "🤖 *GAUTAM AI CORPORATION — WHATSAPP CONTROL*\n"
            "• `@alex <मैसेज>` / `@neon` / `@aria` / `@ryan` / `@finzo` / `@gautam` — किसी भी एम्प्लॉई से सीधी बात\n"
            "• `/thumb <टाइटल>` — असली 1280x720 Thumbnail बनाओ\n"
            "• `/pdf <टाइटल>` — असली PDF रिपोर्ट बनाओ\n"
            "• `/web <टाइटल>` — असली HTML वेबसाइट बनाओ\n"
            "• `/status` — कंपनी की लाइव स्थिति\n"
            "• `/mode manual` या `/mode auto` — ऑपरेटिंग मोड बदलें\n"
            "• `/stop` या `/resume` — इमरजेंसी स्टॉप / चालू"
        )
    elif low == "/status":
        st = ete._load_state() if ete else {}
        reply = (
            f"📊 *GAUTAM AI CORP — LIVE STATUS*\n"
            f"• Mode: `{st.get('operating_mode', 'MANUAL')}`\n"
            f"• Emergency Stop: `{st.get('emergency_stopped', False)}`\n"
            f"• Monthly API Budget: ₹{st.get('monthly_api_budget_inr', 1000)}\n"
            f"• Active Team: 19 Employees + Gautam AI Super-Brain\n"
            f"• CEO WhatsApp: +91 8999268120 (Connected)"
        )
    elif low.startswith("/mode ") and ete:
        m = msg.split(" ", 1)[1].strip().upper()
        if m == "AUTO": m = "AUTONOMOUS"
        st = ete._load_state()
        if m in ("MANUAL", "ASSISTED", "AUTONOMOUS"):
            st["operating_mode"] = m
            ete._save_state(st)
            reply = f"✅ कंपनी का मोड बदलकर *{m}* कर दिया गया है।"
        else:
            reply = "⚠️ सही मोड लिखें: `/mode manual`, `/mode assisted`, या `/mode auto`"
    elif low in ("/stop", "/resume") and ete:
        st = ete._load_state()
        st["emergency_stopped"] = (low == "/stop")
        ete._save_state(st)
        reply = "🛑 *EMERGENCY STOP ACTIVE* — सभी बैकग्राउंड टास्क रोक दिए गए हैं।" if low == "/stop" else "✅ *COMPANY RESUMED* — सभी एम्प्लॉई फिर से तैयार हैं।"
    elif low.startswith("/thumb ") and ete:
        title = msg[7:].strip() or "Gautam AI Corp"
        res = ete.tool_create_thumbnail(title, "Created via WhatsApp CEO Control", "ARIA")
        handled_by = "Aria (Thumbnail Designer)"
        reply = f"🎨 *Thumbnail तैयार है!*\nफ़ाइल: `{res.get('rel_path')}`" if res.get("ok") else f"❌ Error: {res.get('error')}"
    elif low.startswith("/pdf ") and ete:
        title = msg[5:].strip() or "CEO Report"
        res = ete.tool_generate_pdf(title, f"Generated by FINZO on CEO WhatsApp command: {title}", "FINZO")
        handled_by = "Finzo (Finance & CA)"
        reply = f"📄 *PDF डॉक्यूमेंट तैयार है!*\nफ़ाइल: `{res.get('rel_path')}`" if res.get("ok") else f"❌ Error: {res.get('error')}"
    elif low.startswith("/web ") and ete:
        title = msg[5:].strip() or "Gautam Web"
        res = ete.tool_build_website(title, "Built by NEON via WhatsApp CEO Control", "NEON")
        handled_by = "Neon (Website Developer)"
        reply = f"🌐 *वेबसाइट तैयार है!*\nफ़ाइल: `{res.get('rel_path')}`" if res.get("ok") else f"❌ Error: {res.get('error')}"
    else:
        # Check @employee mention or default to Gautam AI Super-Brain
        emp_id, emp_name, sys_p = "GAUTAM_AI", "Gautam AI Super-Brain", GAUTAM_AI_PROMPT
        clean_msg = msg
        m = re.match(r"^@([a-zA-Z_]+)\s*(.*)$", msg)
        if m:
            alias = m.group(1).lower()
            if alias in EMP_ALIASES:
                emp_id, emp_name, sys_p = EMP_ALIASES[alias]
                clean_msg = m.group(2).strip() or "अपना स्टेटस बताओ"
        handled_by = emp_name
        ai_reply, prov, _ = await ai_engine.generate_agent_reply(emp_id, sys_p, [], clean_msg, voice_mode=False)
        reply = f"*{emp_name}:*\n{(ai_reply or 'जी सर, आदेश मिल गया है।').strip()}"

    _append_log({
        "time": datetime.now().strftime("%d-%b %H:%M:%S"),
        "from": sender,
        "command": msg,
        "handled_by": handled_by,
        "reply": reply
    })
    return {"ok": True, "handled_by": handled_by, "reply": reply}

class WaCmdReq(BaseModel):
    sender: str = "918999268120"
    message: str

class WaConfigReq(BaseModel):
    whatsapp_token: str = ""
    whatsapp_phone_id: str = ""
    verify_token: str = "gautam_ai_ceo_8999268120"

@router.post("/api/whatsapp/command")
async def wa_direct_command(req: WaCmdReq):
    return await process_ceo_whatsapp_command(req.sender, req.message)

@router.get("/api/whatsapp/logs")
async def wa_get_logs():
    logs = json.loads(LOG_FILE.read_text(encoding="utf-8")) if LOG_FILE.exists() else []
    return {
        "ok": True,
        "ceo_number": "+91 8999268120",
        "cloud_api_configured": bool((os.getenv("WHATSAPP_TOKEN") or "").strip()),
        "logs": logs
    }

@router.post("/api/whatsapp/config")
async def wa_save_config(req: WaConfigReq):
    env_path = ROOT_DIR / ".env"
    lines = env_path.read_text(encoding="utf-8", errors="ignore").splitlines() if env_path.exists() else []
    kv = {}
    for ln in lines:
        if "=" in ln and not ln.strip().startswith("#"):
            k, v = ln.split("=", 1)
            kv[k.strip()] = v.strip()
    if req.whatsapp_token.strip():
        kv["WHATSAPP_TOKEN"] = req.whatsapp_token.strip()
        os.environ["WHATSAPP_TOKEN"] = req.whatsapp_token.strip()
    if req.whatsapp_phone_id.strip():
        kv["WHATSAPP_PHONE_ID"] = req.whatsapp_phone_id.strip()
        os.environ["WHATSAPP_PHONE_ID"] = req.whatsapp_phone_id.strip()
    kv["WHATSAPP_VERIFY_TOKEN"] = req.verify_token.strip() or "gautam_ai_ceo_8999268120"
    os.environ["WHATSAPP_VERIFY_TOKEN"] = kv["WHATSAPP_VERIFY_TOKEN"]
    env_path.write_text("\n".join(f"{k}={v}" for k, v in kv.items()) + "\n", encoding="utf-8")
    return {"ok": True, "message": "WhatsApp Cloud API सेटिंग्स सुरक्षित सेव हो गईं!"}

# Meta WhatsApp Cloud API Webhook (GET verify + POST receive)
@router.get("/api/whatsapp/webhook")
async def wa_webhook_verify(
    hub_mode: str = Query(default="", alias="hub.mode"),
    hub_token: str = Query(default="", alias="hub.verify_token"),
    hub_challenge: str = Query(default="", alias="hub.challenge"),
):
    expected = os.getenv("WHATSAPP_VERIFY_TOKEN", "gautam_ai_ceo_8999268120")
    if hub_mode == "subscribe" and hub_token == expected:
        return PlainTextResponse(hub_challenge)
    return PlainTextResponse("Verification failed", status_code=403)

@router.post("/api/whatsapp/webhook")
async def wa_webhook_receive(request: Request):
    body = await request.json()
    try:
        for entry in body.get("entry", []):
            for change in entry.get("changes", []):
                val = change.get("value", {})
                for msg in val.get("messages", []):
                    sender = msg.get("from", "")
                    txt = (msg.get("text") or {}).get("body", "")
                    if sender and txt:
                        res = await process_ceo_whatsapp_command(sender, txt)
                        _send_whatsapp_cloud(sender, res.get("reply", ""))
    except Exception:
        pass
    return {"status": "ok"}