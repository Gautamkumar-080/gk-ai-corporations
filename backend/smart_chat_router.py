# -*- coding: utf-8 -*-
from fastapi import APIRouter
from pydantic import BaseModel
from database import get_conn
import ai_engine

router = APIRouter()

class SmartChatReq(BaseModel):
    message: str
    current_agent: str = ""
    history: list = []

TOPIC_RULES = [
    ("CA", ["gst", "tax", "टैक्स", "ca", "incometax", "itr", "invoice", "profit", "loss", "balance", "company register", "opc", "pvt ltd", "हिसाब"]),
    ("EDITOR", ["video", "वीडियो", "edit", "एडिट", "capcut", "vn", "filmora", "slow mo", "स्लो मोशन", "motion blur", "मोशन ब्लर", "vfx", "music", "म्यूजिक", "bgm"]),
    ("DESIGN", ["photo", "फोटो", "thumbnail", "थंबनेल", "photoshop", "snapseed", "poster", "पोस्टर", "logo", "लोगो", "design", "डिजाइन", "image"]),
    ("SCRIPT", ["script", "स्क्रिप्ट", "hook", "हुक", "story", "कहानी", "lyrics", "गाना", "dialogue", "reel idea"]),
    ("RESEARCH", ["research", "रिसर्च", "data", "डेटा", "trend", "ट्रेंड", "competitor", "जानकारी", "information", "market"]),
    ("INSTA", ["insta", "instagram", "इंस्टा", "reel", "रील", "hashtag", "followers"]),
    ("YT", ["youtube", "यूट्यूब", "yt", "views", "ctr", "seo", "title", "tags", "subscriber"]),
    ("FB", ["facebook", "फेसबुक", "fb", "meta ads", "ad campaign", "lead"]),
    ("REPLY", ["reply", "रिप्लाई", "comment", "कमेंट", "dm", "customer", "कस्टमर"]),
    ("AUDIT", ["audit", "ऑडिट", "performance", "परफॉर्मेंस", "report", "रिपोर्ट", "गलती", "mistake", "score"]),
    ("HR", ["hr", "team", "टीम", "rule", "नियम", "shift", "discipline", "hire", "system"]),
    ("MANAGER", ["manager", "मैनेजर", "plan", "प्लान", "deadline", "schedule", "task"]),
]

def _pick_best_agent(msg: str, emp_map: dict, current_agent: str):
    low = (msg or "").lower()
    for aid, kws in TOPIC_RULES:
        if aid in emp_map and any(k in low for k in kws):
            return aid
    if current_agent and current_agent.upper() in emp_map:
        return current_agent.upper()
    return "ADVISOR" if "ADVISOR" in emp_map else (list(emp_map.keys())[0] if emp_map else "ADVISOR")

@router.post("/api/smart-chat/reply")
async def smart_chat_reply(req: SmartChatReq):
    msg = (req.message or "").strip()
    if not msg:
        return {"ok": False, "error": "Message khali hai"}

    conn = get_conn()
    emps = [dict(r) for r in conn.execute("SELECT id, name, designation, system_prompt FROM company_employees").fetchall()]
    conn.close()

    emp_map = {e["id"].upper(): e for e in emps}
    prev = (req.current_agent or "").upper()
    best = _pick_best_agent(msg, emp_map, prev)
    emp = emp_map.get(best, {"id": best, "name": best, "designation": "AI Specialist", "system_prompt": ""})

    handoff_note = ""
    if prev and prev != best and prev in emp_map:
        prev_name = emp_map[prev]["name"]
        handoff_note = f"🔄 {prev_name} ने यह टॉपिक {emp['name']} ({emp['designation']}) को ट्रांसफर किया"

    sys_p = (
        (emp.get("system_prompt") or f"You are {emp['name']}.")
        + "\nYou are in a LIVE conversation/video call with CEO Gautam. "
        "Reply naturally, warmly, and concisely (2-4 crisp sentences max) in Hindi/Hinglish so it sounds great when spoken aloud."
    )

    reply, prov, _ = await ai_engine.generate_agent_reply(best, sys_p, req.history[-6:], msg, voice_mode=True)
    return {
        "ok": True,
        "agent_id": best,
        "agent_name": emp["name"],
        "designation": emp.get("designation", "AI Expert"),
        "handoff_note": handoff_note,
        "reply": (reply or "जी सर, बताइए क्या मदद करूँ?").strip()
    }