# -*- coding: utf-8 -*-
import re, json, platform, psutil
from datetime import datetime
from pathlib import Path
from fastapi import APIRouter, HTTPException
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from database import get_conn
import ai_engine

router = APIRouter()
ROOT_DIR = Path(__file__).parent.parent

PERSONALITY_DEFAULTS = {
    "ALEX":     ("Confident, responsible, strategic, direct and calm", "hi-IN-MadhurNeural", 1.0),
    "JARVIS":   ("Friendly, attentive, helpful and conversational", "hi-IN-MadhurNeural", 1.05),
    "SOPHIA":   ("Professional, organized, understanding and diplomatic", "hi-IN-SwaraNeural", 0.98),
    "NEON":     ("Technical, logical, focused and solution-oriented", "hi-IN-MadhurNeural", 1.05),
    "ATLAS":    ("Curious, analytical, evidence-based and detail-oriented", "hi-IN-MadhurNeural", 0.96),
    "REX":      ("Confident, persuasive, energetic and practical", "hi-IN-MadhurNeural", 1.08),
    "FINZO":    ("Careful, financially disciplined and risk-aware", "hi-IN-MadhurNeural", 0.95),
    "PIXEL":    ("Creative, imaginative and visually focused", "hi-IN-SwaraNeural", 1.02),
    "SENTINEL": ("Critical, precise and quality-oriented", "hi-IN-MadhurNeural", 0.97),
    "VISION":   ("Trend-aware, energetic YouTube strategist", "hi-IN-MadhurNeural", 1.04),
    "NOVA":     ("Creative, data-driven marketing lead", "hi-IN-SwaraNeural", 1.02)
}

def _init_v2_db():
    conn = get_conn()
    conn.executescript("""
        CREATE TABLE IF NOT EXISTS v2_personalities (
            agent_id TEXT PRIMARY KEY,
            traits TEXT,
            voice_name TEXT DEFAULT 'hi-IN-MadhurNeural',
            speech_rate REAL DEFAULT 1.0,
            avatar_seed TEXT DEFAULT '',
            status TEXT DEFAULT 'ACTIVE',
            updated_at TEXT
        );
        CREATE TABLE IF NOT EXISTS v2_memory (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            scope TEXT DEFAULT 'long_term',
            agent_id TEXT DEFAULT 'COMPANY',
            project_tag TEXT DEFAULT '',
            content TEXT NOT NULL,
            source TEXT DEFAULT 'conversation',
            created_at TEXT
        );
        CREATE TABLE IF NOT EXISTS v2_hr_candidates (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            requested_role TEXT,
            proposed_id TEXT,
            name TEXT,
            designation TEXT,
            department TEXT,
            traits TEXT,
            voice_name TEXT,
            skills_json TEXT,
            integrations TEXT,
            est_monthly_inr INTEGER DEFAULT 60,
            status TEXT DEFAULT 'PROPOSED',
            created_at TEXT
        );
        CREATE TABLE IF NOT EXISTS v2_security_settings (
            key TEXT PRIMARY KEY,
            value TEXT
        );
    """)
    for k, v in [("emergency_stop", "0"), ("dnd_enabled", "0"), ("graphics_quality", "Auto"), ("performance_mode", "Balanced")]:
        conn.execute("INSERT OR IGNORE INTO v2_security_settings (key, value) VALUES (?, ?)", (k, v))

    emps = conn.execute("SELECT id, name, voice, department FROM company_employees").fetchall()
    now = datetime.now().strftime("%d-%b-%Y %I:%M %p")
    for e in emps:
        eid = e["id"]
        if not conn.execute("SELECT agent_id FROM v2_personalities WHERE agent_id=?", (eid,)).fetchone():
            pdef = PERSONALITY_DEFAULTS.get(eid)
            traits = pdef[0] if pdef else f"Professional, accountable {e['department']} specialist"
            vname = pdef[1] if pdef else (e["voice"] or "hi-IN-MadhurNeural")
            rate = pdef[2] if pdef else 1.0
            conn.execute(
                "INSERT INTO v2_personalities (agent_id, traits, voice_name, speech_rate, avatar_seed, status, updated_at) VALUES (?, ?, ?, ?, ?, 'ACTIVE', ?)",
                (eid, traits, vname, rate, eid, now)
            )
    conn.commit()
    conn.close()

_init_v2_db()

def _get_sec_map(conn) -> dict:
    return {r["key"]: r["value"] for r in conn.execute("SELECT key, value FROM v2_security_settings").fetchall()}

def _retrieve_relevant_memory(conn, agent_id: str, query: str) -> str:
    words = [w for w in re.findall(r"[a-zA-Z0-9\u0900-\u097F]{3,}", (query or "").lower()) if w not in ("kya", "hai", "hua", "karo", "mera", "mere", "bhai")]
    rows = conn.execute(
        "SELECT scope, project_tag, content, created_at FROM v2_memory WHERE agent_id=? OR agent_id='COMPANY' ORDER BY id DESC LIMIT 35",
        (agent_id,)
    ).fetchall()
    scored = []
    for r in rows:
        txt = f"{r['project_tag']} {r['content']}".lower()
        hits = sum(1 for w in words if w in txt)
        if hits > 0 or len(scored) < 5:
            scored.append((hits, dict(r)))
    scored.sort(key=lambda x: x[0], reverse=True)
    top = [x[1] for x in scored[:6]]
    if not top:
        return "No prior matching memory records."
    return "\n".join([f"- [{m['scope']}] ({m['created_at']}) {m['project_tag']}: {m['content']}" for m in top])

def _build_real_proactive_events(conn) -> list:
    events = []
    budget = ai_engine.get_budget_status()
    if budget["percent"] >= 75:
        events.append({
            "id": "evt_budget", "agent_id": "FINZO", "agent_name": "Amit (FINZO)", "priority": "HIGH",
            "title": f"Monthly Cloud Budget {budget['percent']}% used",
            "message": f"Gautam, is mahine ka spend ₹{budget['spent_inr']} / ₹{budget['limit_inr']} pahunch gaya hai."
        })
    try:
        pend = conn.execute("SELECT COUNT(*) FROM hq_approvals WHERE status='PENDING'").fetchone()[0]
        if pend > 0:
            events.append({
                "id": "evt_approvals", "agent_id": "ALEX", "agent_name": "Arjun (ALEX)", "priority": "MEDIUM",
                "title": f"{pend} drafts awaiting CEO approval",
                "message": f"Gautam, {pend} team drafts Approvals queue mein ready hain (AUTO-SEND locked OFF hai)."
            })
    except Exception:
        pass
    return events

@router.get("/api/v2/bootstrap")
def api_v2_bootstrap():
    _init_v2_db()
    conn = get_conn()
    sec = _get_sec_map(conn)
    cands = [dict(r) for r in conn.execute("SELECT * FROM v2_hr_candidates ORDER BY id DESC LIMIT 15").fetchall()]
    proactive = _build_real_proactive_events(conn)
    mem_count = conn.execute("SELECT COUNT(*) FROM v2_memory").fetchone()[0]
    conn.close()
    return {"security": sec, "proactive_events": proactive, "hr_candidates": cands, "memory_count": mem_count}

class MemoryAddReq(BaseModel):
    scope: str = "long_term"
    agent_id: str = "COMPANY"
    project_tag: str = ""
    content: str

@router.get("/api/v2/memory")
def api_v2_list_memory(agent_id: str = "", q: str = ""):
    _init_v2_db()
    conn = get_conn()
    rows = [dict(r) for r in conn.execute("SELECT * FROM v2_memory ORDER BY id DESC LIMIT 80").fetchall()]
    conn.close()
    return {"items": rows}

@router.post("/api/v2/memory")
def api_v2_add_memory(req: MemoryAddReq):
    _init_v2_db()
    conn = get_conn()
    conn.execute(
        "INSERT INTO v2_memory (scope, agent_id, project_tag, content, source, created_at) VALUES (?, ?, ?, ?, 'ceo_manual', ?)",
        (req.scope, req.agent_id, req.project_tag.strip(), req.content.strip(), datetime.now().strftime("%d-%b-%Y %I:%M %p"))
    )
    conn.commit()
    conn.close()
    return {"ok": True}

@router.delete("/api/v2/memory/{mem_id}")
def api_v2_del_memory(mem_id: int):
    conn = get_conn()
    conn.execute("DELETE FROM v2_memory WHERE id=?", (mem_id,))
    conn.commit()
    conn.close()
    return {"ok": True}

class HrProposeReq(BaseModel):
    request_text: str

@router.post("/api/v2/hr/propose")
async def api_v2_hr_propose(req: HrProposeReq):
    _init_v2_db()
    txt = req.request_text.strip()
    if not txt:
        raise HTTPException(400, "Role requirement likhein")
    prop_id = "EMP_" + datetime.now().strftime("%H%M%S")
    cand = {"proposed_id": prop_id, "name": "Aarav (आरव)", "designation": "AI Specialist", "department": "Creative", "traits": "Proactive, analytical and clear", "voice_name": "hi-IN-MadhurNeural", "skills": ["Strategy", "Reporting"], "integrations": "Workspace Files", "est_monthly_inr": 65}
    low = txt.lower()
    if "youtube" in low:
        cand.update({"name": "Raghav (राघव)", "designation": "YouTube Growth Specialist", "department": "Creative", "skills": ["YouTube SEO", "Thumbnails"], "integrations": "YouTube OAuth"})
    elif "sales" in low or "client" in low:
        cand.update({"name": "Kabir Verma (कबीर)", "designation": "Client Acquisition Executive", "department": "Business", "skills": ["WhatsApp Pitching", "CRM"], "integrations": "WaAPI"})
    elif "code" in low or "dev" in low or "app" in low:
        cand.update({"name": "Ishaan (ईशान)", "designation": "Full-Stack AI Engineer", "department": "Tech", "skills": ["FastAPI", "React"], "integrations": "Workspace"})
    conn = get_conn()
    conn.execute(
        "INSERT INTO v2_hr_candidates (requested_role, proposed_id, name, designation, department, traits, voice_name, skills_json, integrations, est_monthly_inr, status, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'PROPOSED', ?)",
        (txt, cand["proposed_id"], cand["name"], cand["designation"], cand["department"], cand["traits"], cand["voice_name"], json.dumps(cand["skills"]), cand["integrations"], cand["est_monthly_inr"], datetime.now().strftime("%d-%b-%Y %I:%M %p"))
    )
    conn.commit()
    conn.close()
    return {"ok": True, "candidate": cand}

@router.post("/api/v2/hr/hire/{cand_id}")
def api_v2_hr_hire(cand_id: int):
    _init_v2_db()
    conn = get_conn()
    c = conn.execute("SELECT * FROM v2_hr_candidates WHERE id=?", (cand_id,)).fetchone()
    if not c:
        conn.close()
        raise HTTPException(404, "Candidate nahi mila")
    cols = [r[1] for r in conn.execute("PRAGMA table_info(company_employees)").fetchall()]
    row_data = {
        "id": c["proposed_id"], "name": c["name"], "designation": c["designation"], "department": c["department"],
        "voice": c["voice_name"], "system_prompt": f"You are {c['name']}, {c['designation']} at Gautam AI Corp. Traits: {c['traits']}.",
        "education": "MBA / B.Tech AI", "salary_inr": f"₹{c['est_monthly_inr']}/mo est", "shift_timing": "24x7 Virtual HQ",
        "does_work": c["requested_role"], "does_not_work": "No unapproved external publishing", "performance": "New Hire", "hired_at": datetime.now().strftime("%b %Y")
    }
    use_cols = [k for k in row_data if k in cols]
    conn.execute(f"INSERT OR REPLACE INTO company_employees ({', '.join(use_cols)}) VALUES ({', '.join(['?']*len(use_cols))})", [row_data[k] for k in use_cols])
    conn.execute("INSERT OR REPLACE INTO v2_personalities (agent_id, traits, voice_name, speech_rate, avatar_seed, status, updated_at) VALUES (?, ?, ?, 1.0, ?, 'ACTIVE', ?)", (c["proposed_id"], c["traits"], c["voice_name"], c["proposed_id"], datetime.now().strftime("%d-%b-%Y %I:%M %p")))
    conn.execute("UPDATE v2_hr_candidates SET status='HIRED' WHERE id=?", (cand_id,))
    conn.commit()
    conn.close()
    return {"ok": True, "name": c["name"]}

@router.get("/api/v2/briefing/{period}")
def api_v2_briefing(period: str):
    _init_v2_db()
    conn = get_conn()
    today = datetime.now().strftime("%Y-%m-%d")
    budget = ai_engine.get_budget_status()
    t_row = conn.execute("SELECT COUNT(*) as calls, COALESCE(SUM(cost_inr),0) as cost FROM usage_logs WHERE created_at LIKE ?", (f"{today}%",)).fetchone()
    try:
        pend = conn.execute("SELECT COUNT(*) FROM hq_approvals WHERE status='PENDING'").fetchone()[0]
    except Exception:
        pend = 0
    conn.close()
    if period.lower() == "morning":
        speech = f"Good morning Gautam. Abhi {pend} drafts Approvals queue mein pending hain. Is mahine ka cloud spend ₹{budget['spent_inr']} hai ₹{budget['limit_inr']} limit mein. Pehle kis kaam par focus karein?"
    else:
        speech = f"Evening briefing Gautam. Aaj total {t_row['calls']} API calls hui aur aaj ka kharch ₹{round(float(t_row['cost']), 4)} raha. {pend} drafts pending hain."
    return {"period": period, "speech_text": speech}

class SecurityUpdateReq(BaseModel):
    updates: dict

@router.post("/api/v2/security")
def api_v2_update_security(req: SecurityUpdateReq):
    _init_v2_db()
    conn = get_conn()
    for k, v in req.updates.items():
        conn.execute("INSERT OR REPLACE INTO v2_security_settings (key, value) VALUES (?, ?)", (str(k), str(v)))
    conn.commit()
    sec = _get_sec_map(conn)
    conn.close()
    return {"ok": True, "security": sec}