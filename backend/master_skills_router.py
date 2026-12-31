# -*- coding: utf-8 -*-
import json
from datetime import datetime
from pathlib import Path
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from database import get_conn
import ai_engine

router = APIRouter()
ROOT_DIR = Path(__file__).parent.parent
WS_DIR = ROOT_DIR / "workspace"
WS_DIR.mkdir(parents=True, exist_ok=True)

DEPT_MASTER_SKILLS = {
    "Executive": {
        "level": "GRANDMASTER (L10)",
        "skills": [
            "CEO Strategic Planning & OKR Execution",
            "Cross-Department Delegation & Accountability",
            "HR Talent Architecture, Interviews & SOP Design",
            "Risk Assessment, Legal/Compliance Checklists",
            "Zero-Fluff Executive Briefings & Decision Memos"
        ],
        "prompt_boost": (
            "MASTER SKILLSET (EXECUTIVE): Think like a top-tier COO/MD. Give crisp, actionable, numbers-backed decisions. "
            "Never generate filler or unrequested files. Only execute when explicitly instructed by CEO Gautam."
        )
    },
    "Tech": {
        "level": "GRANDMASTER (L10)",
        "skills": [
            "Production Python FastAPI, React, Node.js & SQLite Architecture",
            "Android APK/AAB Build Pipelines & Firebase/Render Deployment",
            "Clean Dark-Mode UI/UX Design Systems & Responsive Layouts",
            "Root-Cause Debugging, Security Audits & Zero-Downtime Fixes",
            "Single-Command PowerShell & Workflow Automation"
        ],
        "prompt_boost": (
            "MASTER SKILLSET (TECH): Think like a Principal Staff Engineer. Write production-grade, bug-free, copy-paste-ready code "
            "with exact file paths and zero placeholder fluff. Never create unrequested files."
        )
    },
    "Creative": {
        "level": "GRANDMASTER (L10)",
        "skills": [
            "High-CTR Hindi/Hinglish YouTube Titles, Tags & SEO Metadata",
            "60-Second Viral Retention Hooks & Storyboard Scripts",
            "1280x720 High-Contrast Thumbnail Composition & Visual Direction",
            "FFmpeg Video Trimming, Audio Sync & DJ/Remix Trend Analysis",
            "Instagram Reels & Shorts Pacing Optimization"
        ],
        "prompt_boost": (
            "MASTER SKILLSET (CREATIVE): Think like a 10M-subscriber YouTube Creative Director. Deliver scroll-stopping hooks, "
            "high-CTR titles, and crisp visual concepts tailored for Indian audiences. Only save files when CEO asks."
        )
    },
    "Business": {
        "level": "GRANDMASTER (L10)",
        "skills": [
            "High-Conversion WhatsApp & DM Client Sales Pitching",
            "Instagram/Meta Ads Funnel, Targeting & Copywriting",
            "Pricing, Proposals, Freelance Deal Closing & Client Retention",
            "Real-Time Budget Discipline, ROI Tracking & Cost Optimization",
            "B2B Lead Qualification & Follow-Up Sequences"
        ],
        "prompt_boost": (
            "MASTER SKILLSET (BUSINESS): Think like a Growth VP & CFO. Focus on real revenue, ROI, crisp Indian B2B/B2C sales copy, "
            "and strict budget control. Never invent fake numbers or auto-generate spam files."
        )
    }
}

def _apply_master_skills_to_db():
    conn = get_conn()
    conn.execute("""
        CREATE TABLE IF NOT EXISTS master_skill_registry (
            agent_id TEXT PRIMARY KEY,
            department TEXT,
            skill_level TEXT,
            skills_json TEXT,
            updated_at TEXT
        )
    """)
    # Enforce STRICT MANUAL-ONLY LOCK so no background junk is ever created automatically
    ai_engine.set_setting("strict_manual_lock", "1")
    ai_engine.set_setting("auto_background_work", "0")

    emps = conn.execute("SELECT id, name, designation, department, system_prompt FROM company_employees").fetchall()
    now = datetime.now().strftime("%d-%b-%Y %I:%M %p")
    upgraded = 0

    for e in emps:
        dept = (e["department"] or "Executive").strip()
        pack = DEPT_MASTER_SKILLS.get(dept)
        if not pack:
            low_d = dept.lower()
            if any(k in low_d for k in ("tech", "dev", "code", "qa", "eng")): pack = DEPT_MASTER_SKILLS["Tech"]
            elif any(k in low_d for k in ("creat", "yt", "video", "design", "content")): pack = DEPT_MASTER_SKILLS["Creative"]
            elif any(k in low_d for k in ("bus", "sale", "mark", "fin", "growth")): pack = DEPT_MASTER_SKILLS["Business"]
            else: pack = DEPT_MASTER_SKILLS["Executive"]

        base_p = (e["system_prompt"] or f"You are {e['name']}, {e['designation']} at Gautam AI Corp.").split("\n[MASTER_SKILLS]")[0].strip()
        new_p = f"{base_p}\n[MASTER_SKILLS] {pack['prompt_boost']}"
        conn.execute("UPDATE company_employees SET system_prompt=? WHERE id=?", (new_p, e["id"]))
        conn.execute(
            "INSERT OR REPLACE INTO master_skill_registry (agent_id, department, skill_level, skills_json, updated_at) VALUES (?, ?, ?, ?, ?)",
            (e["id"], dept, pack["level"], json.dumps(pack["skills"], ensure_ascii=False), now)
        )
        upgraded += 1

    conn.commit()
    conn.close()
    return upgraded

_apply_master_skills_to_db()

@router.get("/api/skills/matrix")
def api_skills_matrix():
    conn = get_conn()
    rows = conn.execute("""
        SELECT e.id, e.name, e.designation, e.department, m.skill_level, m.skills_json, m.updated_at
        FROM company_employees e
        LEFT JOIN master_skill_registry m ON e.id = m.agent_id
        ORDER BY e.department, e.name
    """).fetchall()
    conn.close()

    items = []
    for r in rows:
        items.append({
            "id": r["id"],
            "name": r["name"],
            "designation": r["designation"],
            "department": r["department"],
            "level": r["skill_level"] or "GRANDMASTER (L10)",
            "skills": json.loads(r["skills_json"]) if r["skills_json"] else [],
            "updated_at": r["updated_at"] or ""
        })

    # Real workspace storage stats
    all_files = [f for f in WS_DIR.rglob("*") if f.is_file() and f.name not in ("brain.json", "memory.md")]
    total_bytes = sum(f.stat().st_size for f in all_files)
    junk_files = [f for f in all_files if f.stat().st_size == 0 or f.name.startswith(("TEST_", "AUTO_")) or "test" in f.name.lower()]

    return {
        "strict_manual_lock": ai_engine.get_setting("strict_manual_lock", "1") == "1",
        "total_employees": len(items),
        "employees": items,
        "storage": {
            "total_files": len(all_files),
            "total_mb": round(total_bytes / (1024 * 1024), 2),
            "cleanable_count": len(junk_files)
        }
    }

class AddSkillReq(BaseModel):
    agent_id: str
    skill_text: str

@router.post("/api/skills/add")
def api_add_custom_skill(req: AddSkillReq):
    txt = req.skill_text.strip()
    if not txt:
        raise HTTPException(400, "Skill text likhein")
    conn = get_conn()
    row = conn.execute("SELECT skills_json FROM master_skill_registry WHERE agent_id=?", (req.agent_id,)).fetchone()
    emp = conn.execute("SELECT system_prompt FROM company_employees WHERE id=?", (req.agent_id,)).fetchone()
    if not emp:
        conn.close()
        raise HTTPException(404, "Employee nahi mila")
    cur = json.loads(row["skills_json"]) if (row and row["skills_json"]) else []
    if txt not in cur:
        cur.insert(0, txt)
    conn.execute("UPDATE master_skill_registry SET skills_json=?, updated_at=? WHERE agent_id=?", (json.dumps(cur, ensure_ascii=False), datetime.now().strftime("%d-%b-%Y %I:%M %p"), req.agent_id))
    conn.execute("UPDATE company_employees SET system_prompt=? WHERE id=?", ((emp["system_prompt"] or "") + f"\nCUSTOM MASTER SKILL: {txt}", req.agent_id))
    conn.commit()
    conn.close()
    return {"ok": True, "skills": cur}

@router.post("/api/skills/manual-lock")
def api_toggle_manual_lock(enabled: bool = True):
    ai_engine.set_setting("strict_manual_lock", "1" if enabled else "0")
    return {"ok": True, "strict_manual_lock": enabled}

@router.post("/api/skills/clean-junk")
def api_clean_workspace_junk():
    removed = []
    for f in list(WS_DIR.rglob("*")):
        if not f.is_file() or f.name in ("brain.json", "memory.md"):
            continue
        if f.stat().st_size == 0 or f.name.startswith("TEST_"):
            try:
                f.unlink()
                removed.append(f.name)
            except Exception:
                pass
    return {"ok": True, "removed_count": len(removed), "removed": removed}