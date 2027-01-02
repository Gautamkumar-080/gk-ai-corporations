# -*- coding: utf-8 -*-
import json, shutil
from datetime import datetime
from pathlib import Path
from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse, PlainTextResponse
from pydantic import BaseModel
import httpx
from database import get_conn
import ai_engine

router = APIRouter()
ROOT_DIR = Path(__file__).parent.parent
FRONTEND_DIR = ROOT_DIR / "frontend"
WS_DIR = ROOT_DIR / "workspace"
EMP_DIR = WS_DIR / "employees"
CEO_VAULT = WS_DIR / "CEO_MASTER_VAULT"
CEO_VAULT.mkdir(parents=True, exist_ok=True)

def _init_brain_db():
    conn = get_conn()
    conn.execute("""
        CREATE TABLE IF NOT EXISTS human_brain_memory (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            event_type TEXT NOT NULL,
            agents_used TEXT DEFAULT 'BRAIN',
            summary TEXT NOT NULL,
            created_at TEXT NOT NULL
        )
    """)
    conn.commit()
    conn.close()

_init_brain_db()

def _sync_all_to_ceo_vault():
    """Auto-mirror every employee's work into CEO_MASTER_VAULT with employee name tag."""
    synced = 0
    if not EMP_DIR.exists():
        return 0
    for f in EMP_DIR.rglob("*"):
        if not f.is_file() or f.name in ("brain.json", "memory.md"):
            continue
        try:
            rel_parts = f.relative_to(EMP_DIR).parts
            emp_tag = rel_parts[0].upper() if rel_parts else "TEAM"
            dest_name = f"{emp_tag}__{f.name}" if not f.name.upper().startswith(emp_tag) else f.name
            dest = CEO_VAULT / dest_name
            if not dest.exists() or f.stat().st_mtime > dest.stat().st_mtime:
                shutil.copy2(f, dest)
                synced += 1
        except Exception:
            pass
    return synced

class BrainCmdReq(BaseModel):
    command: str
    mode: str = "auto"   # auto (orchestrate team) | direct (brain advice only)

class VaultTgReq(BaseModel):
    filename: str

@router.get("/human-brain")
async def serve_human_brain():
    return FileResponse(FRONTEND_DIR / "human_brain.html")

@router.get("/api/brain/status")
async def brain_status():
    newly_synced = _sync_all_to_ceo_vault()
    vault_files = [f for f in CEO_VAULT.iterdir() if f.is_file()]
    conn = get_conn()
    mem_count = conn.execute("SELECT COUNT(*) as c FROM human_brain_memory").fetchone()["c"]
    emp_count = conn.execute("SELECT COUNT(*) as c FROM company_employees").fetchone()["c"]
    recent_mem = [dict(r) for r in conn.execute("SELECT * FROM human_brain_memory ORDER BY id DESC LIMIT 15").fetchall()]
    conn.close()
    return {
        "ok": True,
        "status": "ACTIVE — HUMAN CORTEX ONLINE",
        "employees_controlled": emp_count,
        "vault_files_count": len(vault_files),
        "newly_synced": newly_synced,
        "memory_entries": mem_count,
        "recent_memory": recent_mem
    }

@router.post("/api/brain/command")
async def human_brain_command(req: BrainCmdReq):
    """Human Brain thinks, picks the right employees, executes, reviews, and saves to BOTH Employee + CEO Vault."""
    cmd = (req.command or "").strip()
    if not cmd:
        return {"ok": False, "error": "Command khali hai"}

    conn = get_conn()
    emps = [dict(r) for r in conn.execute("SELECT id, name, designation, system_prompt FROM company_employees").fetchall()]
    recent_logs = [r["summary"] for r in conn.execute("SELECT summary FROM human_brain_memory ORDER BY id DESC LIMIT 5").fetchall()]
    conn.close()

    emp_map = {e["id"].upper(): e for e in emps}
    roster_text = "\n".join([f"- {e['id']}: {e['name']} ({e['designation']})" for e in emps])
    mem_context = "\n".join(recent_logs) if recent_logs else "No prior events."

    # Step 1: Human Brain decides which employees to deploy (max 2 for high speed)
    planner_prompt = (
        "You are the CENTRAL HUMAN BRAIN of Gautam AI Corporation. You think like a sharp, calm human CEO & Strategist. "
        "Available Employees:\n" + roster_text + "\n\n"
        "Recent Company Memory:\n" + mem_context + "\n\n"
        "For the user's command, reply ONLY in valid JSON with keys: "
        '{"thinking": "1-2 line human reasoning in Hinglish", "agents": ["ID1", "ID2"], "subtasks": {"ID1": "exact task", "ID2": "exact task"}}. '
        "Pick 1 or 2 most relevant employee IDs from the list above."
    )
    plan_raw, _, _ = await ai_engine.generate_agent_reply("BRAIN", planner_prompt, [], cmd, voice_mode=False)

    chosen_agents = []
    subtasks = {}
    thinking = "कमांड का एनालिसिस करके सही एक्सपर्ट्स को काम सौंपा जा रहा है।"
    try:
        s = plan_raw[plan_raw.find("{"):plan_raw.rfind("}") + 1]
        parsed = json.loads(s)
        thinking = parsed.get("thinking", thinking)
        chosen_agents = [a.upper() for a in parsed.get("agents", []) if a.upper() in emp_map][:2]
        subtasks = {k.upper(): v for k, v in parsed.get("subtasks", {}).items()}
    except Exception:
        chosen_agents = ["ADVISOR"] if "ADVISOR" in emp_map else list(emp_map.keys())[:1]

    if not chosen_agents:
        chosen_agents = list(emp_map.keys())[:1]

    # Step 2: Execute each chosen employee & save to BOTH their folder AND CEO_MASTER_VAULT
    now_tag = datetime.now().strftime("%Y%m%d_%H%M%S")
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M")
    reports = []
    saved_files = []

    for aid in chosen_agents:
        e = emp_map[aid]
        t_text = subtasks.get(aid, cmd)
        e_sys = (e.get("system_prompt") or "") + "\nReply crisp, actionable, and fast in Hindi/Hinglish."
        ans, _, _ = await ai_engine.generate_agent_reply(aid, e_sys, [], t_text, voice_mode=False)
        ans = (ans or "Task completed.").strip()
        reports.append({"id": aid, "name": e["name"], "task": t_text, "output": ans})

        # Save in Employee's own folder
        e_dir = EMP_DIR / aid / "work"
        e_dir.mkdir(parents=True, exist_ok=True)
        fname = f"{aid}_{now_tag}.txt"
        content = f"EMPLOYEE: {e['name']} ({aid})\nTIME: {now_str}\nCEO ORDER: {cmd}\nASSIGNED TASK: {t_text}\n{'='*50}\n\n{ans}\n"
        (e_dir / fname).write_text(content, encoding="utf-8")

        # Mirror immediately into CEO_MASTER_VAULT
        ceo_fname = f"{aid}__{fname}"
        (CEO_VAULT / ceo_fname).write_text(content, encoding="utf-8")
        saved_files.append(ceo_fname)

    # Step 3: Human Brain Final Synthesis & Memory Update
    combined = "\n\n".join([f"[{r['name']} ({r['id']})]:\n{r['output'][:600]}" for r in reports])
    synth_prompt = (
        "You are the CENTRAL HUMAN BRAIN reporting back to CEO Gautam. "
        "Review the team's outputs below, combine the best insights into a crisp executive verdict in Hindi/Hinglish (max 120 words), "
        "and mention any next smart move."
    )
    verdict, _, _ = await ai_engine.generate_agent_reply("BRAIN", synth_prompt, [], f"Order: {cmd}\n\nTeam Work:\n{combined}", voice_mode=False)

    # Save Master Brain Report to CEO Vault too
    master_file = f"HUMAN_BRAIN__{now_tag}.txt"
    master_txt = f"🧠 CENTRAL HUMAN BRAIN — EXECUTIVE REPORT\nTIME: {now_str}\nCEO ORDER: {cmd}\nAGENTS USED: {', '.join(chosen_agents)}\n\nTHINKING:\n{thinking}\n\nFINAL VERDICT:\n{verdict}\n\nTEAM DETAILS:\n{combined}\n"
    (CEO_VAULT / master_file).write_text(master_txt, encoding="utf-8")

    # Log into Long-Term Brain Memory
    conn = get_conn()
    conn.execute(
        "INSERT INTO human_brain_memory (event_type, agents_used, summary, created_at) VALUES (?, ?, ?, ?)",
        ("ORCHESTRATION", ",".join(chosen_agents), f"Order: {cmd[:80]} -> Handled by {', '.join(chosen_agents)} & saved to CEO Vault.", now_str)
    )
    conn.commit()
    conn.close()

    return {
        "ok": True,
        "thinking": thinking,
        "agents_used": chosen_agents,
        "reports": reports,
        "verdict": verdict,
        "ceo_vault_file": master_file
    }

@router.get("/api/brain/vault")
async def list_ceo_vault():
    _sync_all_to_ceo_vault()
    files = sorted([f for f in CEO_VAULT.iterdir() if f.is_file()], key=lambda x: x.stat().st_mtime, reverse=True)
    items = []
    for f in files[:50]:
        emp_tag = f.name.split("__")[0] if "__" in f.name else "TEAM"
        preview = ""
        try:
            if f.suffix.lower() in (".txt", ".md", ".json", ".py", ".html", ".csv"):
                preview = f.read_text(encoding="utf-8", errors="ignore")[:180].strip()
        except Exception:
            pass
        items.append({
            "filename": f.name,
            "employee": emp_tag,
            "time": datetime.fromtimestamp(f.stat().st_mtime).strftime("%d %b, %I:%M %p"),
            "size_kb": round(f.stat().st_size / 1024, 1),
            "preview": preview
        })
    return {"ok": True, "files": items}

@router.get("/api/brain/vault/read")
async def read_ceo_vault_file(filename: str):
    target = (CEO_VAULT / filename).resolve()
    if not str(target).startswith(str(CEO_VAULT.resolve())) or not target.is_file():
        raise HTTPException(status_code=404, detail="File not found")
    return PlainTextResponse(target.read_text(encoding="utf-8", errors="ignore"))

@router.post("/api/brain/vault/telegram")
async def send_vault_to_tg(req: VaultTgReq):
    target = (CEO_VAULT / req.filename).resolve()
    if not str(target).startswith(str(CEO_VAULT.resolve())) or not target.is_file():
        return {"ok": False, "error": "File nahi mili"}
    tok = (ai_engine.get_api_key("telegram_bot_token") or "").strip()
    cid = (ai_engine.get_setting("telegram_chat_id", "") or "").strip()
    if not tok or not cid:
        return {"ok": False, "error": "Telegram set nahi hai"}
    async with httpx.AsyncClient(timeout=30.0) as client:
        with open(target, "rb") as f:
            r = await client.post(
                f"https://api.telegram.org/bot{tok}/sendDocument",
                data={"chat_id": cid, "caption": f"🔐 CEO Master Vault: {target.name}"},
                files={"document": (target.name, f)}
            )
    return {"ok": r.status_code == 200}