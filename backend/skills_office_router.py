# -*- coding: utf-8 -*-
from datetime import datetime
from pathlib import Path
from fastapi import APIRouter
from fastapi.responses import FileResponse
from pydantic import BaseModel
from database import get_conn
import ai_engine

router = APIRouter()
FRONTEND_DIR = Path(__file__).parent.parent / "frontend"

def _init_tables():
    conn = get_conn()
    conn.execute("""
        CREATE TABLE IF NOT EXISTS agent_skills (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            agent_id TEXT NOT NULL,
            skill_name TEXT NOT NULL,
            skill_prompt TEXT NOT NULL,
            created_at TEXT NOT NULL
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS crm_customers (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            platform TEXT DEFAULT 'Instagram',
            issue TEXT NOT NULL,
            assigned_agent TEXT DEFAULT 'REPLY',
            status TEXT DEFAULT 'Open',
            created_at TEXT NOT NULL
        )
    """)
    conn.commit()
    conn.close()

_init_tables()

class SkillGenReq(BaseModel):
    agent_id: str = "ALL"
    skill_idea: str

class QuickTaskReq(BaseModel):
    agent_id: str
    task: str

class CustomerReq(BaseModel):
    name: str
    platform: str = "Instagram"
    issue: str
    assigned_agent: str = "REPLY"

@router.get("/office-pro")
async def serve_office_pro():
    return FileResponse(FRONTEND_DIR / "office_pro.html")

@router.get("/api/skills/list")
async def list_skills():
    conn = get_conn()
    rows = [dict(r) for r in conn.execute("SELECT * FROM agent_skills ORDER BY id DESC").fetchall()]
    conn.close()
    return {"ok": True, "skills": rows}

@router.post("/api/skills/generate")
async def generate_skill(req: SkillGenReq):
    idea = (req.skill_idea or "").strip()
    if not idea:
        return {"ok": False, "error": "Skill idea khali hai"}

    sys_p = (
        "You are an AI Skill Architect. Convert the user's short skill idea into a crisp, "
        "world-class, high-speed operational instruction (4-6 bullet rules) that an AI employee "
        "can immediately execute. Keep it under 120 words, practical, and sharp."
    )
    gen_prompt, _, _ = await ai_engine.generate_agent_reply(
        "ADVISOR", sys_p, [], f"Create a pro AI skill for: {idea}", voice_mode=False
    )
    skill_prompt = (gen_prompt or f"Expert skill in {idea}. Execute fast with high accuracy.").strip()
    now = datetime.now().strftime("%Y-%m-%d %H:%M")

    conn = get_conn()
    conn.execute(
        "INSERT INTO agent_skills (agent_id, skill_name, skill_prompt, created_at) VALUES (?, ?, ?, ?)",
        (req.agent_id.upper(), idea[:60], skill_prompt, now)
    )
    # Also append skill directly into the target employee(s) system_prompt
    addon = f"\n[SKILL: {idea[:60]}] {skill_prompt[:250]}"
    if req.agent_id.upper() == "ALL":
        conn.execute("UPDATE company_employees SET system_prompt = system_prompt || ?", (addon,))
    else:
        conn.execute("UPDATE company_employees SET system_prompt = system_prompt || ? WHERE id = ?", (addon, req.agent_id.upper()))
    conn.commit()
    conn.close()
    return {"ok": True, "skill_name": idea[:60], "skill_prompt": skill_prompt, "agent_id": req.agent_id.upper()}

@router.delete("/api/skills/{skill_id}")
async def delete_skill(skill_id: int):
    conn = get_conn()
    conn.execute("DELETE FROM agent_skills WHERE id = ?", (skill_id,))
    conn.commit()
    conn.close()
    return {"ok": True}

@router.post("/api/office/quick-task")
async def quick_task(req: QuickTaskReq):
    conn = get_conn()
    emp = conn.execute("SELECT * FROM company_employees WHERE id = ?", (req.agent_id.upper(),)).fetchone()
    conn.close()
    ename = emp["name"] if emp else req.agent_id
    sys_p = (emp["system_prompt"] if emp else "You are a pro AI employee.") + "\nReply fast and clearly in Hindi/Hinglish."
    reply, prov, cost = await ai_engine.generate_agent_reply(req.agent_id.upper(), sys_p, [], req.task, voice_mode=False)
    return {"ok": True, "agent": ename, "reply": reply or "Task received!", "provider": prov}

@router.get("/api/crm/customers")
async def list_customers():
    conn = get_conn()
    rows = [dict(r) for r in conn.execute("SELECT * FROM crm_customers ORDER BY id DESC LIMIT 30").fetchall()]
    conn.close()
    return {"ok": True, "customers": rows}

@router.post("/api/crm/customers")
async def add_customer(req: CustomerReq):
    now = datetime.now().strftime("%Y-%m-%d %H:%M")
    conn = get_conn()
    conn.execute(
        "INSERT INTO crm_customers (name, platform, issue, assigned_agent, status, created_at) VALUES (?, ?, ?, ?, 'Open', ?)",
        (req.name.strip(), req.platform, req.issue.strip(), req.assigned_agent.upper(), now)
    )
    conn.commit()
    conn.close()
    return {"ok": True}

@router.get("/api/office/employees")
async def office_employees():
    conn = get_conn()
    emps = [dict(r) for r in conn.execute("SELECT id, name, designation, department, status FROM company_employees").fetchall()]
    conn.close()
    return {"ok": True, "employees": emps}