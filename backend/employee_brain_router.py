# -*- coding: utf-8 -*-
import os, re, json
from datetime import datetime
from pathlib import Path
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from database import get_conn

router = APIRouter()
ROOT_DIR = Path(__file__).parent.parent
EMP_ROOT = ROOT_DIR / "workspace" / "employees"
EMP_ROOT.mkdir(parents=True, exist_ok=True)

def ensure_agent_workspace(agent_id: str, agent_name: str = "", designation: str = "") -> Path:
    aid = re.sub(r"[^A-Za-z0-9_-]", "", agent_id or "AGENT").upper()
    folder = EMP_ROOT / aid
    work_dir = folder / "work"
    work_dir.mkdir(parents=True, exist_ok=True)

    brain_file = folder / "brain.json"
    if not brain_file.exists():
        init_brain = {
            "agent_id": aid,
            "name": agent_name or aid,
            "designation": designation or "AI Employee",
            "learned_skills": [],
            "custom_rules": [],
            "total_work_files": 0,
            "updated_at": datetime.now().strftime("%d-%b-%Y %I:%M %p")
        }
        brain_file.write_text(json.dumps(init_brain, ensure_ascii=False, indent=2), encoding="utf-8")

    mem_file = folder / "memory.md"
    if not mem_file.exists():
        mem_file.write_text(
            f"# {agent_name or aid} — Personal AI Memory Log\n"
            f"- Created: {datetime.now().strftime('%d-%b-%Y %I:%M %p')}\n"
            f"- Role: {designation or 'AI Employee'}\n\n",
            encoding="utf-8"
        )
    return folder

def read_agent_brain(agent_id: str, agent_name: str = "", designation: str = "") -> dict:
    folder = ensure_agent_workspace(agent_id, agent_name, designation)
    brain_file = folder / "brain.json"
    mem_file = folder / "memory.md"
    work_dir = folder / "work"

    try:
        brain = json.loads(brain_file.read_text(encoding="utf-8"))
    except Exception:
        brain = {"agent_id": agent_id, "learned_skills": [], "custom_rules": []}

    work_files = []
    for f in sorted(work_dir.glob("*"), key=lambda x: x.stat().st_mtime, reverse=True):
        if f.is_file():
            st = f.stat()
            work_files.append({
                "name": f.name,
                "size_kb": round(st.st_size / 1024, 1),
                "modified": datetime.fromtimestamp(st.st_mtime).strftime("%d-%b %I:%M %p")
            })

    brain["total_work_files"] = len(work_files)
    memory_text = mem_file.read_text(encoding="utf-8") if mem_file.exists() else ""

    return {
        "folder_path": str(folder),
        "work_folder": str(work_dir),
        "brain": brain,
        "memory_text": memory_text[-4000:],
        "work_files": work_files[:30]
    }

def append_agent_memory(agent_id: str, entry: str, agent_name: str = "", designation: str = ""):
    folder = ensure_agent_workspace(agent_id, agent_name, designation)
    mem_file = folder / "memory.md"
    ts = datetime.now().strftime("%d-%b %I:%M %p")
    with mem_file.open("a", encoding="utf-8") as f:
        f.write(f"- [{ts}] {entry}\n")

def save_agent_work_file(agent_id: str, title: str, output_text: str, agent_name: str = "", designation: str = "") -> str:
    folder = ensure_agent_workspace(agent_id, agent_name, designation)
    work_dir = folder / "work"
    slug = re.sub(r"[^A-Za-z0-9]+", "_", (title or "task")[:35]).strip("_") or "task"
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    fname = f"{ts}_{slug}.txt"
    fpath = work_dir / fname
    content = (
        f"EMPLOYEE: {agent_name or agent_id} ({designation})\n"
        f"DATE: {datetime.now().strftime('%d-%b-%Y %I:%M %p')}\n"
        f"TASK: {title}\n"
        f"{'='*60}\n\n"
        f"{output_text}\n"
    )
    fpath.write_text(content, encoding="utf-8")
    append_agent_memory(agent_id, f"WORK SAVED ({fname}): {title[:90]}", agent_name, designation)

    # Update count in brain.json
    brain_file = folder / "brain.json"
    try:
        brain = json.loads(brain_file.read_text(encoding="utf-8"))
        brain["total_work_files"] = len(list(work_dir.glob("*.txt")))
        brain["updated_at"] = datetime.now().strftime("%d-%b-%Y %I:%M %p")
        brain_file.write_text(json.dumps(brain, ensure_ascii=False, indent=2), encoding="utf-8")
    except Exception:
        pass
    return fname

def build_brain_context_prompt(agent_id: str, agent_name: str = "", designation: str = "") -> str:
    info = read_agent_brain(agent_id, agent_name, designation)
    brain = info["brain"]
    learned = brain.get("learned_skills", [])
    files = info["work_files"]

    parts = []
    if learned:
        sk_lines = [f"- {s.get('name')}: {s.get('playbook', '')}" for s in learned[-8:]]
        parts.append("PERSONAL LEARNED BRAIN SKILLS:\n" + "\n".join(sk_lines))
    parts.append(f"PERSONAL WORK FOLDER STATS: Total {len(files)} work files saved in your folder.")
    if files:
        recent_f = ", ".join([f["name"] for f in files[:4]])
        parts.append(f"RECENT SAVED WORK FILES: {recent_f}")
    mem_tail = "\n".join(info["memory_text"].splitlines()[-8:])
    if mem_tail.strip():
        parts.append("RECENT MEMORY:\n" + mem_tail)
    return "\n\n".join(parts)

class TeachPromptReq(BaseModel):
    prompt: str

@router.get("/api/hq/agent/{agent_id}/brain")
def api_get_agent_brain(agent_id: str):
    conn = get_conn()
    emp = conn.execute("SELECT name, designation FROM company_employees WHERE id=?", (agent_id,)).fetchone()
    conn.close()
    name = emp["name"] if emp else agent_id
    desig = emp["designation"] if emp else "AI Employee"
    return read_agent_brain(agent_id, name, desig)

@router.post("/api/hq/agent/{agent_id}/open-folder")
def api_open_agent_folder(agent_id: str):
    folder = ensure_agent_workspace(agent_id)
    os.startfile(str(folder))
    return {"status": "opened", "path": str(folder)}

@router.get("/api/hq/agent/{agent_id}/work/{filename}")
def api_read_agent_work_file(agent_id: str, filename: str):
    folder = ensure_agent_workspace(agent_id)
    clean = Path(filename).name
    target = folder / "work" / clean
    if not target.exists():
        raise HTTPException(404, "File nahi mili")
    return {"name": clean, "content": target.read_text(encoding="utf-8")}

@router.post("/api/hq/agent/{agent_id}/teach-prompt")
async def api_teach_from_prompt(agent_id: str, req: TeachPromptReq):
    from ai_engine import generate_agent_reply
    prompt_txt = (req.prompt or "").strip()
    if not prompt_txt:
        raise HTTPException(400, "Skill prompt khali nahi ho sakta")

    conn = get_conn()
    emp = conn.execute("SELECT name, designation FROM company_employees WHERE id=?", (agent_id,)).fetchone()
    prof = conn.execute("SELECT level, xp, skills_json FROM hq_agent_profiles WHERE agent_id=?", (agent_id,)).fetchone()
    if not emp:
        conn.close()
        raise HTTPException(404, "Employee nahi mila")

    # Ask AI to distill Skill Name + Actionable Playbook from user's natural prompt
    extract_prompt = (
        f"CEO ne apne employee ({emp['name']}, {emp['designation']}) ko yeh naya skill sikhane ka prompt diya hai:\n"
        f"\"{prompt_txt}\"\n\n"
        "Isse ek short Skill Name (2-4 words) aur 2-line clear Playbook/Rule banao. "
        "Format EXACTLY aise rakho:\n"
        "SKILL: <short skill name>\n"
        "PLAYBOOK: <2 short actionable lines>"
    )
    skill_name = " ".join(prompt_txt.split()[:4]).strip(".,!?") or "Custom AI Skill"
    playbook = prompt_txt

    try:
        rep, prov, _ = await generate_agent_reply(agent_id, "You are a skill-training extractor.", [], extract_prompt, voice_mode=False)
        if prov != "offline" and "SKILL:" in rep:
            m1 = re.search(r"SKILL:\s*(.+)", rep)
            m2 = re.search(r"PLAYBOOK:\s*([\s\S]+)", rep)
            if m1: skill_name = m1.group(1).strip()[:42]
            if m2: playbook = m2.group(1).strip()[:280]
    except Exception:
        pass

    # Save into dedicated brain.json + memory.md
    folder = ensure_agent_workspace(agent_id, emp["name"], emp["designation"])
    brain_file = folder / "brain.json"
    brain = json.loads(brain_file.read_text(encoding="utf-8"))
    brain.setdefault("learned_skills", []).append({
        "name": skill_name,
        "playbook": playbook,
        "raw_prompt": prompt_txt,
        "learned_at": datetime.now().strftime("%d-%b %I:%M %p")
    })
    brain["updated_at"] = datetime.now().strftime("%d-%b-%Y %I:%M %p")
    brain_file.write_text(json.dumps(brain, ensure_ascii=False, indent=2), encoding="utf-8")
    append_agent_memory(agent_id, f"NEW SKILL TAUGHT BY CEO: {skill_name} -> {playbook[:120]}", emp["name"], emp["designation"])

    # Also sync into hq_agent_profiles skills + award +35 XP
    if prof:
        try:
            skills = json.loads(prof["skills_json"] or "[]")
        except Exception:
            skills = []
        existing = next((s for s in skills if s.get("name", "").lower() == skill_name.lower()), None)
        if existing:
            existing["level"] = min(10, int(existing.get("level", 1)) + 1)
        else:
            skills.append({"name": skill_name, "level": 1, "source": "prompt"})
        xp = int(prof["xp"] or 0) + 35
        lvl = int(prof["level"] or 1)
        while xp >= 100:
            xp -= 100
            lvl += 1
        conn.execute(
            "UPDATE hq_agent_profiles SET level=?, xp=?, skills_json=?, updated_at=? WHERE agent_id=?",
            (lvl, xp, json.dumps(skills, ensure_ascii=False), datetime.now().strftime("%d-%b %I:%M %p"), agent_id)
        )
        conn.commit()
    conn.close()

    return {
        "ok": True,
        "skill_name": skill_name,
        "playbook": playbook,
        "brain_data": read_agent_brain(agent_id, emp["name"], emp["designation"])
    }
