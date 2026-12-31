# -*- coding: utf-8 -*-
import py_compile
from pathlib import Path

p = Path("backend/command_hq_router.py")
code = p.read_text(encoding="utf-8")

# 1) Add voice & active_app fields to hq_get_state agents payload if not present
if '"voice": ed.get("voice"' not in code:
    code = code.replace(
        '"salary_inr": ed.get("salary_inr", "API Share"),',
        '"salary_inr": ed.get("salary_inr", "API Share"),\n            "voice": ed.get("voice", "hi-IN-MadhurNeural"),',
        1
    )

# 2) Append /api/hq/agent/{agent_id}/talk endpoint for natural human-like 2-way conversation
talk_block = '''

# === REAL HUMAN LIVE CONVERSATION ROUTE (3D HQ v3) ===
_HQ_TALK_HISTORY = {}

class _HqTalkReq(BaseModel):
    message: str
    active_app: str = ""
    current_task: str = ""

@router.post("/api/hq/agent/{agent_id}/talk")
async def hq_human_talk(agent_id: str, req: _HqTalkReq):
    from ai_engine import generate_agent_reply
    _init_hq_tables()
    msg = req.message.strip()
    if not msg:
        raise HTTPException(400, "Message khali hai")

    conn = get_conn()
    emp = conn.execute("SELECT * FROM company_employees WHERE id=?", (agent_id,)).fetchone()
    prof = conn.execute("SELECT * FROM hq_agent_profiles WHERE agent_id=?", (agent_id,)).fetchone()
    conn.close()
    if not emp:
        raise HTTPException(404, "Employee nahi mila")

    hist = _HQ_TALK_HISTORY.get(agent_id, [])
    app_info = req.active_app or emp["designation"]
    task_info = req.current_task or (prof["last_output"][:120] if prof and prof["last_output"] else emp["designation"])

    human_prompt = (
        f"Tum {emp['name']} ho, Gautam AI Corp mein {emp['designation']} ho. "
        f"Abhi tum apne 3D office desk par baithe ho aur tumhare computer par '{app_info}' khula hai. "
        f"Tumhara current kaam: {task_info}. "
        "Gautam Sir (tumhare boss/bhai) abhi tumhare desk par aakar real insaan ki tarah baat kar rahe hain. "
        "Bilkul natural Indian office teammate ki tarah warm, friendly Hindi/Hinglish mein baat karo — "
        "jaise 'Haan sir, abhi kaam chal raha hai...' ya 'Theek hai sir, jaldi complete karke aapko dikhata hoon'. "
        "Kabhi-kabhi unse chhota sa relevant sawal bhi pooch sakte ho (jaise confirmation ya priority ke baare mein). "
        "Sirf 1 se 2 chhoti natural lines bolo (max 35 words). Koi bullet, asterisk, markdown ya robotic tone bilkul mat use karna."
    )

    try:
        reply, prov, cost = await generate_agent_reply(agent_id, human_prompt, hist[-6:], msg, voice_mode=True)
        if prov == "offline" or "dikkat" in reply.lower():
            raise RuntimeError("offline")
    except Exception:
        low = msg.lower()
        first = emp["name"].split(" ")[0]
        if any(w in low for w in ["kya kar", "क्या कर", "chal raha", "चल रहा", "status"]):
            reply = f"Haan Gautam Sir, abhi {app_info} par kaam kar raha hoon. Aap bataiye koi urgent cheez pehle kar doon kya?"
        elif any(w in low for w in ["jaldi", "जल्दी", "theek", "ठीक", "karo", "करो", "good", "badhiya"]):
            reply = f"Bilkul sir, main {first} abhi fast finish karke aapko turant update deta hoon!"
        else:
            reply = f"Ji Gautam Sir, samajh gaya! Abhi {app_info} par isko priority mein lekar complete karta hoon."
        prov, cost = "hq-human", 0.0

    hist.append({"role": "user", "content": msg})
    hist.append({"role": "assistant", "content": reply})
    _HQ_TALK_HISTORY[agent_id] = hist[-10:]

    return {
        "reply": reply,
        "provider": prov,
        "cost_inr": cost,
        "voice": emp["voice"] or "hi-IN-MadhurNeural",
        "agent_name": emp["name"]
    }
'''

if "def hq_human_talk" not in code:
    code = code + "\n" + talk_block

p.write_text(code, encoding="utf-8")
py_compile.compile(str(p), doraise=True)
py_compile.compile("backend/main.py", doraise=True)
print("Backend Real Human Talk route PASSED syntax check!")
