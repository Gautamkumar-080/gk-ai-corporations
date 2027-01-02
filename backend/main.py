import os, json, tempfile
from datetime import datetime
from typing import List
from fastapi import FastAPI, UploadFile, File, Form, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from pydantic import BaseModel
from database import init_db, get_conn
from ai_engine import generate_agent_reply, get_budget_status, get_hardware_info, save_api_key, get_api_key
from voice_engine import transcribe_audio, synthesize_speech

init_db()
app = FastAPI(title="Gautam AI Corporation OS")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

class ChatReq(BaseModel):
    employee_id: str = "ALEX"
    message: str

class MeetingStartReq(BaseModel):
    title: str
    meeting_type: str = "Project Planning"
    participants: List[str] = ["ALEX", "NEON", "NOVA", "FINZO"]

class MeetingSpeakReq(BaseModel):
    meeting_id: int
    speaker: str = "GAUTAM_CEO"
    message: str
    next_employee_id: str = "ALEX"

class HireReq(BaseModel):
    id: str
    name: str
    designation: str
    department: str
    manager_id: str = "ALEX"
    voice: str = "hi-IN-SwaraNeural"
    system_prompt: str

class TaskReq(BaseModel):
    title: str
    department: str = "Technology"
    assigned_to: str = "NEON"
    priority: str = "medium"

class MemoryReq(BaseModel):
    employee_id: str = "ALEX"
    content: str

class KeyReq(BaseModel):
    provider: str
    api_key: str

@app.get("/api/overview")
def overview():
    conn = get_conn()
    emps = conn.execute("SELECT COUNT(*) as c FROM company_employees").fetchone()["c"]
    tasks_total = conn.execute("SELECT COUNT(*) as c FROM company_tasks").fetchone()["c"]
    tasks_done = conn.execute("SELECT COUNT(*) as c FROM company_tasks WHERE status='Completed'").fetchone()["c"]
    mode = conn.execute("SELECT value FROM settings WHERE key='routing_mode'").fetchone()["value"]
    conn.close()
    return {
        "employees_total": emps,
        "tasks_total": tasks_total,
        "tasks_completed": tasks_done,
        "routing_mode": mode,
        "hardware": get_hardware_info(),
        "budget": get_budget_status(),
        "keys": {"gemini": bool(get_api_key("gemini")), "openai": bool(get_api_key("openai"))}
    }

@app.get("/api/employees")
def list_employees():
    conn = get_conn()
    rows = [dict(r) for r in conn.execute("SELECT * FROM company_employees ORDER BY department, id").fetchall()]
    conn.close()
    return rows

@app.post("/api/hr/hire")
def hire_employee(req: HireReq):
    conn = get_conn()
    conn.execute("""
        INSERT OR REPLACE INTO company_employees (id, name, designation, department, manager_id, voice, system_prompt, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    """, (req.id.upper(), req.name, req.designation, req.department, req.manager_id, req.voice, req.system_prompt, datetime.now().isoformat()))
    conn.commit()
    conn.close()
    return {"status": "hired", "id": req.id.upper()}

@app.get("/api/chat/{emp_id}")
def get_chat(emp_id: str):
    conn = get_conn()
    rows = [dict(r) for r in conn.execute("SELECT * FROM conversations WHERE employee_id=? ORDER BY id ASC LIMIT 50", (emp_id,)).fetchall()]
    conn.close()
    return rows

@app.post("/api/chat")
async def chat(req: ChatReq):
    conn = get_conn()
    emp = conn.execute("SELECT * FROM company_employees WHERE id=?", (req.employee_id,)).fetchone()
    if not emp:
        conn.close()
        raise HTTPException(404, "Employee not found")
    hist = [{"role": "user" if r["sender"]=="owner" else "assistant", "content": r["message"]}
            for r in conn.execute("SELECT sender, message FROM conversations WHERE employee_id=? ORDER BY id DESC LIMIT 8", (req.employee_id,)).fetchall()[::-1]]
    pc_ctx = (get_live_laptop_context(req.message) + "\n" + get_live_hr_context(req.message)).strip()
    sys_p = emp["system_prompt"] + (f"\n\n[REAL-TIME LAPTOP ACCESS DATA - USE THIS DIRECTLY]:\n{pc_ctx}" if pc_ctx else "")
    reply, prov, cost = await generate_agent_reply(req.employee_id, sys_p, hist, req.message)
    now = datetime.now().isoformat()
    conn.execute("INSERT INTO conversations (employee_id, sender, message, provider, cost_inr, created_at) VALUES (?, 'owner', ?, ?, 0, ?)", (req.employee_id, req.message, prov, now))
    conn.execute("INSERT INTO conversations (employee_id, sender, message, provider, cost_inr, created_at) VALUES (?, 'employee', ?, ?, ?, ?)", (req.employee_id, reply, prov, cost, now))
    conn.commit()
    conn.close()
    return {"reply": reply, "provider": prov, "cost_inr": cost, "voice": emp["voice"]}

@app.post("/api/meetings/start")
def start_meeting(req: MeetingStartReq):
    conn = get_conn()
    cur = conn.execute(
        "INSERT INTO meetings (title, meeting_type, participants, status, transcript, started_at) VALUES (?, ?, ?, 'active', '[]', ?)",
        (req.title, req.meeting_type, json.dumps(req.participants), datetime.now().isoformat())
    )
    mid = cur.lastrowid
    conn.commit()
    conn.close()
    return {"meeting_id": mid, "title": req.title, "participants": req.participants}

@app.post("/api/meetings/speak")
async def meeting_speak(req: MeetingSpeakReq):
    conn = get_conn()
    m = conn.execute("SELECT * FROM meetings WHERE id=?", (req.meeting_id,)).fetchone()
    emp = conn.execute("SELECT * FROM company_employees WHERE id=?", (req.next_employee_id,)).fetchone()
    if not m or not emp:
        conn.close()
        raise HTTPException(404, "Meeting or employee not found")
    transcript = json.loads(m["transcript"])
    transcript.append({"speaker": req.speaker, "text": req.message, "time": datetime.now().strftime("%H:%M")})
    ctx = "\n".join([f"{t['speaker']}: {t['text']}" for t in transcript[-10:]])
    prompt = f"{emp['system_prompt']}\nAap '{m['title']}' live meeting mein hain. Short, practical aur natural bolein.\nTranscript:\n{ctx}"
    pc_ctx = (get_live_laptop_context(req.message) + "\n" + get_live_hr_context(req.message)).strip()
    if pc_ctx: prompt += f"\n\n[REAL-TIME LAPTOP ACCESS DATA - TELL GAUTAM SIR EXACT FILE NAMES FROM THIS]:\n{pc_ctx}"
    reply, prov, cost = await generate_agent_reply(emp["id"], prompt, [], req.message)
    transcript.append({"speaker": emp["name"], "text": reply, "time": datetime.now().strftime("%H:%M")})
    conn.execute("UPDATE meetings SET transcript=? WHERE id=?", (json.dumps(transcript), req.meeting_id))
    conn.commit()
    conn.close()
    return {"speaker": emp["name"], "reply": reply, "voice": emp["voice"], "transcript": transcript}

@app.get("/api/tasks")
def list_tasks():
    conn = get_conn()
    rows = [dict(r) for r in conn.execute("SELECT * FROM company_tasks ORDER BY id DESC").fetchall()]
    conn.close()
    return rows

@app.post("/api/tasks")
def add_task(req: TaskReq):
    now = datetime.now().isoformat()
    conn = get_conn()
    conn.execute("INSERT INTO company_tasks (title, department, assigned_to, priority, status, created_at, updated_at) VALUES (?, ?, ?, ?, 'Pending', ?, ?)", (req.title, req.department, req.assigned_to, req.priority, now, now))
    conn.commit()
    conn.close()
    return {"status": "created"}

@app.post("/api/tasks/{task_id}/status")
def update_task_status(task_id: int, status: str):
    conn = get_conn()
    conn.execute("UPDATE company_tasks SET status=?, updated_at=? WHERE id=?", (status, datetime.now().isoformat(), task_id))
    conn.commit()
    conn.close()
    return {"status": status}

@app.get("/api/memories")
def list_memories():
    conn = get_conn()
    rows = [dict(r) for r in conn.execute("SELECT * FROM memories ORDER BY id DESC").fetchall()]
    conn.close()
    return rows

@app.post("/api/memories")
def add_memory(req: MemoryReq):
    conn = get_conn()
    conn.execute("INSERT INTO memories (category, employee_id, content, created_at) VALUES ('general', ?, ?, ?)", (req.employee_id, req.content, datetime.now().isoformat()))
    conn.commit()
    conn.close()
    return {"status": "saved"}

@app.delete("/api/memories/{mid}")
def del_memory(mid: int):
    conn = get_conn()
    conn.execute("DELETE FROM memories WHERE id=?", (mid,))
    conn.commit()
    conn.close()
    return {"status": "deleted"}

@app.post("/api/voice/stt")
async def stt(audio: UploadFile = File(...)):
    tmp = tempfile.NamedTemporaryFile(delete=False, suffix=".webm")
    tmp.write(await audio.read())
    tmp.close()
    try:
        return transcribe_audio(tmp.name)
    finally:
        if os.path.exists(tmp.name): os.remove(tmp.name)

@app.post("/api/voice/tts")
async def tts(text: str = Form(...), voice: str = Form("hi-IN-MadhurNeural"), rate: str = Form("+0%")):
    p = await synthesize_speech(text, voice, rate)
    return FileResponse(p, media_type="audio/mpeg", filename="speech.mp3")

@app.post("/api/settings/key")
def set_key(req: KeyReq):
    save_api_key(req.provider, req.api_key)
    return {"status": "saved"}

@app.post("/api/settings/mode")
def set_mode(mode: str):
    conn = get_conn()
    conn.execute("UPDATE settings SET value=? WHERE key='routing_mode'", (mode,))
    conn.commit()
    conn.close()
    return {"routing_mode": mode}

from fastapi.responses import HTMLResponse
from pathlib import Path

@app.get("/", response_class=HTMLResponse)
def serve_dashboard():
    html_file = Path(__file__).parent.parent / "frontend" / "index.html"
    return html_file.read_text(encoding="utf-8")

class BroadcastReq(BaseModel):
    message: str
    targets: List[str] = ["ALEX", "NEON", "NOVA", "FINZO"]

@app.post("/api/broadcast")
async def ceo_broadcast(req: BroadcastReq):
    conn = get_conn()
    results = []
    for emp_id in req.targets:
        emp = conn.execute("SELECT * FROM company_employees WHERE id=?", (emp_id,)).fetchone()
        if not emp: continue
        reply, prov, cost = await generate_agent_reply(emp_id, emp["system_prompt"], [], f"[CEO BROADCAST ORDER]: {req.message}")
        now = datetime.now().isoformat()
        conn.execute("INSERT INTO conversations (employee_id, sender, message, provider, cost_inr, created_at) VALUES (?, 'owner', ?, ?, 0, ?)", (emp_id, f"[BROADCAST] {req.message}", prov, now))
        conn.execute("INSERT INTO conversations (employee_id, sender, message, provider, cost_inr, created_at) VALUES (?, 'employee', ?, ?, ?, ?)", (emp_id, reply, prov, cost, now))
        results.append({"employee": emp_id, "reply": reply, "provider": prov})
    conn.commit()
    conn.close()
    return {"results": results}

from fastapi.responses import PlainTextResponse

WORKSPACE_DIR = Path(__file__).parent.parent / "workspace"
WORKSPACE_DIR.mkdir(parents=True, exist_ok=True)

class WorkOrderReq(BaseModel):
    employee_id: str
    task_title: str
    file_name: str = ""

@app.get("/api/work/logs")
def get_work_logs(employee_id: str = ""):
    conn = get_conn()
    conn.execute("""
        CREATE TABLE IF NOT EXISTS work_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            employee_id TEXT,
            task_title TEXT,
            status TEXT,
            output_file TEXT,
            summary TEXT,
            created_at TEXT
        )
    """)
    if employee_id:
        rows = [dict(r) for r in conn.execute("SELECT * FROM work_logs WHERE employee_id=? ORDER BY id DESC LIMIT 20", (employee_id,)).fetchall()]
    else:
        rows = [dict(r) for r in conn.execute("SELECT * FROM work_logs ORDER BY id DESC LIMIT 30").fetchall()]
    conn.close()
    return rows

@app.post("/api/work/execute")
async def run_real_work(req: WorkOrderReq):
    conn = get_conn()
    conn.execute("""
        CREATE TABLE IF NOT EXISTS work_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            employee_id TEXT,
            task_title TEXT,
            status TEXT,
            output_file TEXT,
            summary TEXT,
            created_at TEXT
        )
    """)
    emp = conn.execute("SELECT * FROM company_employees WHERE id=?", (req.employee_id,)).fetchone()
    if not emp:
        conn.close()
        raise HTTPException(404, "Employee not found")

    now = datetime.now().isoformat()
    conn.execute("UPDATE company_employees SET status='working' WHERE id=?", (req.employee_id,))
    cur = conn.execute(
        "INSERT INTO work_logs (employee_id, task_title, status, output_file, summary, created_at) VALUES (?, ?, 'working', '', 'Task shuru kiya ja raha hai...', ?)",
        (req.employee_id, req.task_title, now)
    )
    log_id = cur.lastrowid
    conn.commit()

    prompt = f"""{emp['system_prompt']}
Aapko CEO Gautam Sir ne yeh REAL WORK TASK diya hai:
Task: {req.task_title}
Iska poora, ready-to-use output (code, script, plan ya report) likhein. Faltu baat nahi, seedha complete kaam dein."""

    reply, prov, cost = await generate_agent_reply(req.employee_id, prompt, [], req.task_title)

    safe_name = req.file_name.strip() or f"{req.employee_id}_{datetime.now().strftime('%H%M%S')}.txt"
    safe_name = "".join(c for c in safe_name if c.isalnum() or c in "._-")
    out_path = WORKSPACE_DIR / safe_name
    out_path.write_text(reply, encoding="utf-8")

    status = "failed" if prov == "offline" else "completed"
    conn.execute("UPDATE company_employees SET status='available' WHERE id=?", (req.employee_id,))
    conn.execute(
        "UPDATE work_logs SET status=?, output_file=?, summary=? WHERE id=?",
        (status, safe_name, reply[:220], log_id)
    )
    conn.commit()
    conn.close()
    return {"status": status, "file": safe_name, "output": reply, "provider": prov}

@app.get("/api/workspace/files")
def list_workspace_files():
    files = []
    for f in sorted(WORKSPACE_DIR.iterdir(), key=lambda x: x.stat().st_mtime, reverse=True):
        if f.is_file():
            files.append({"name": f.name, "size_kb": round(f.stat().st_size / 1024, 2)})
    return files

@app.get("/api/workspace/read/{filename}", response_class=PlainTextResponse)
def read_workspace_file(filename: str):
    target = (WORKSPACE_DIR / filename).resolve()
    if not str(target).startswith(str(WORKSPACE_DIR.resolve())) or not target.exists():
        raise HTTPException(404, "File not found")
    return target.read_text(encoding="utf-8", errors="ignore")

class RoundtableReq(BaseModel):
    meeting_id: int
    message: str
    speakers: List[str] = ["ALEX", "NEON", "NOVA", "FINZO"]

@app.post("/api/meetings/roundtable")
async def meeting_roundtable(req: RoundtableReq):
    conn = get_conn()
    m = conn.execute("SELECT * FROM meetings WHERE id=?", (req.meeting_id,)).fetchone()
    if not m:
        conn.close()
        raise HTTPException(404, "Meeting not found")
    transcript = json.loads(m["transcript"])
    transcript.append({"speaker": "GAUTAM SIR (CEO)", "text": req.message, "time": datetime.now().strftime("%H:%M")})
    turns = []

    for emp_id in req.speakers:
        emp = conn.execute("SELECT * FROM company_employees WHERE id=?", (emp_id,)).fetchone()
        if not emp: continue
        ctx = "\n".join([f"{t['speaker']}: {t['text']}" for t in transcript[-8:]])
        prompt = f"""{emp['system_prompt']}
Aap abhi '{m['title']}' live video meeting mein hain.
STRICT RULE: Sirf 1 ya 2 chhoti, natural Hindi/Hinglish lines mein apna point rakhein. Pehle jo bola gaya hai us par react karein (agree ya respectfully disagree karein).
Meeting so far:
{ctx}"""
        pc_ctx = (get_live_laptop_context(req.message) + "\n" + get_live_hr_context(req.message)).strip()
        if pc_ctx: prompt += f"\n\n[REAL-TIME LAPTOP ACCESS DATA - TELL GAUTAM SIR EXACT FILE NAMES FROM THIS]:\n{pc_ctx}"
        reply, prov, cost = await generate_agent_reply(emp["id"], prompt, [], req.message)
        display_name = emp["name"].split(" ")[0]
        transcript.append({"speaker": display_name, "emp_id": emp["id"], "text": reply, "time": datetime.now().strftime("%H:%M")})
        turns.append({"emp_id": emp["id"], "name": display_name, "reply": reply, "voice": emp["voice"]})

    conn.execute("UPDATE meetings SET transcript=? WHERE id=?", (json.dumps(transcript), req.meeting_id))
    conn.commit()
    conn.close()
    return {"turns": turns, "transcript": transcript}

import subprocess, webbrowser, urllib.parse, psutil

class PathReq(BaseModel):
    path: str

class AppReq(BaseModel):
    app_name: str

class WhatsAppReq(BaseModel):
    phone: str
    message: str

class SocialConfigReq(BaseModel):
    platform: str
    account_id: str
    token: str

@app.get("/control", response_class=HTMLResponse)
def serve_control_center():
    return (Path(__file__).parent.parent / "frontend" / "control.html").read_text(encoding="utf-8")

@app.get("/api/pc/system")
def pc_system_health():
    bat = psutil.sensors_battery()
    return {
        "battery_percent": round(bat.percent) if bat else None,
        "plugged_in": bat.power_plugged if bat else None,
        "cpu_percent": psutil.cpu_percent(interval=0.1),
        "ram_percent": psutil.virtual_memory().percent
    }

@app.get("/api/pc/files")
def pc_list_files(folder: str = "Desktop"):
    home = Path.home()
    allowed_roots = {
        "Desktop": home / "Desktop",
        "Downloads": home / "Downloads",
        "Documents": home / "Documents",
        "Videos": home / "Videos",
        "Pictures": home / "Pictures",
        "Workspace": Path(__file__).parent.parent / "workspace"
    }
    target = allowed_roots.get(folder, Path(folder))
    if not target.exists() or not target.is_dir():
        raise HTTPException(404, "Folder nahi mila")
    items = []
    for p in sorted(target.iterdir(), key=lambda x: (not x.is_dir(), x.name.lower()))[:120]:
        try:
            items.append({
                "name": p.name,
                "path": str(p),
                "is_dir": p.is_dir(),
                "ext": p.suffix.lower(),
                "size_mb": round(p.stat().st_size / (1024*1024), 2) if p.is_file() else 0
            })
        except Exception:
            pass
    return {"current_path": str(target), "items": items}

@app.post("/api/pc/open")
def pc_open_file(req: PathReq):
    p = Path(req.path)
    if not p.exists():
        raise HTTPException(404, "File nahi mili")
    os.startfile(str(p))
    return {"status": "opened", "path": str(p)}

@app.post("/api/pc/app")
def pc_launch_app(req: AppReq):
    apps = {
        "chrome": "chrome",
        "vscode": "code",
        "notepad": "notepad",
        "explorer": "explorer",
        "calc": "calc",
        "whatsapp": "https://web.whatsapp.com",
        "yt_studio": "https://studio.youtube.com",
        "instagram": "https://www.instagram.com"
    }
    cmd = apps.get(req.app_name)
    if not cmd:
        raise HTTPException(400, "Unknown app")
    if cmd.startswith("http"):
        webbrowser.open(cmd)
    else:
        subprocess.Popen(cmd, shell=True)
    return {"status": "launched", "app": req.app_name}

@app.post("/api/pc/whatsapp")
def pc_whatsapp_send(req: WhatsAppReq):
    num = "".join(c for c in req.phone if c.isdigit())
    if len(num) == 10:
        num = "91" + num
    url = f"https://wa.me/{num}?text={urllib.parse.quote(req.message)}"
    webbrowser.open(url)
    return {"status": "opened_whatsapp", "number": num}

@app.post("/api/automation/config")
def save_social_config(req: SocialConfigReq):
    import keyring
    keyring.set_password("GautamAICorporation", f"{req.platform}_token", req.token.strip())
    conn = get_conn()
    conn.execute("INSERT OR REPLACE INTO settings (key, value) VALUES (?, ?)", (f"{req.platform}_account_id", req.account_id.strip()))
    conn.commit()
    conn.close()
    return {"status": "saved", "platform": req.platform}

@app.get("/api/automation/status")
def get_social_status():
    import keyring
    yt_secret = (Path(__file__).parent.parent / "data" / "client_secret.json").exists()
    ig_token = bool(keyring.get_password("GautamAICorporation", "instagram_token"))
    return {"youtube_oauth_file": yt_secret, "instagram_connected": ig_token}



def get_live_laptop_context(msg: str) -> str:
    low = msg.lower()
    home = Path.home()
    folder_map = {
        "Downloads": (home / "Downloads", ["download", "???????"]),
        "Desktop":   (home / "Desktop",   ["desktop", "????????"]),
        "Documents": (home / "Documents", ["document", "??????????"]),
        "Videos":    (home / "Videos",    ["video", "??????"]),
        "Pictures":  (home / "Pictures",  ["picture", "photo", "????"]),
        "Workspace": (Path(__file__).parent.parent / "workspace", ["workspace", "?????????"])
    }
    lines = []
    matched_any = False
    for label, (fpath, keys) in folder_map.items():
        if any(k in low for k in keys):
            matched_any = True
            if fpath.exists():
                items = sorted(fpath.iterdir(), key=lambda x: x.stat().st_mtime, reverse=True)[:10]
                names = [f"{i+1}. {p.name} ({'Folder' if p.is_dir() else 'File'})" for i, p in enumerate(items)]
                lines.append(f"LIVE {label} FOLDER ({fpath}) ? Newest files first:\n" + ("\n".join(names) if names else "Folder is empty."))

    if not matched_any and any(k in low for k in ["folder", "??????", "file", "????", "laptop", "??????"]):
        dl = home / "Downloads"
        if dl.exists():
            items = sorted(dl.iterdir(), key=lambda x: x.stat().st_mtime, reverse=True)[:6]
            names = [f"{i+1}. {p.name}" for i, p in enumerate(items)]
            lines.append("LIVE Downloads Folder (Newest):\n" + ("\n".join(names) if names else "Empty"))

    if any(k in low for k in ["battery", "?????", "ram", "cpu", "laptop", "??????"]):
        import psutil
        bat = psutil.sensors_battery()
        b_txt = f"{round(bat.percent)}% ({'Charging' if bat.power_plugged else 'On Battery'})" if bat else "N/A"
        lines.append(f"LIVE LAPTOP STATUS: Battery={b_txt}, CPU={psutil.cpu_percent()}%, RAM={psutil.virtual_memory().percent}%")

    return "\n\n".join(lines)

@app.get("/office", response_class=HTMLResponse)
def serve_live_office():
    return (Path(__file__).parent.parent / "frontend" / "live_office.html").read_text(encoding="utf-8")


def get_live_hr_context(msg: str) -> str:
    low = msg.lower()
    if any(k in low for k in ["hire", "????", "employee", "????????", "list", "?????", "salary", "?????", "income", "????", "team", "???", "staff", "?????"]):
        conn = get_conn()
        rows = conn.execute("SELECT name, designation, department, education, hired_at, salary_inr, does_work FROM company_employees").fetchall()
        conn.close()
        summary = f"REAL COMPANY HR DATA (Total Hired: {len(rows)} AI Employees, Total Monthly API Budget Limit: ?1000):\n"
        for r in rows:
            summary += f"- {r['name']} | {r['designation']} ({r['department']}) | Edu: {r['education']} | Hired: {r['hired_at']} | Cost: {r['salary_inr']} | Work: {r['does_work']}\n"
        return summary + "\nSTRICT RULE: Never say 'shaam tak bhejungi' or 'compile ho raha hai'. Give exact count (19 employees) and real details from above!"
    return ""



# === UPGRADED CABIN CHAT + API & BUDGET PRO ENDPOINTS ===
import time as _time
from pydantic import BaseModel as _BaseModel

class _KeySaveV2Req(_BaseModel):
    provider: str
    api_key: str

class _BudgetUpdateReq(_BaseModel):
    monthly_budget_inr: float

class _OllamaUpdateReq(_BaseModel):
    ollama_model: str

class _TestProviderReq(_BaseModel):
    provider: str

@app.delete("/api/chat/{employee_id}")
def clear_employee_chat(employee_id: str):
    conn = get_conn()
    conn.execute("DELETE FROM conversations WHERE employee_id=?", (employee_id,))
    conn.commit()
    conn.close()
    return {"status": "cleared", "employee_id": employee_id}

@app.post("/api/settings/key-save")
def save_api_key_v2(req: _KeySaveV2Req):
    import keyring
    p = req.provider.lower().strip()
    if p not in ("gemini", "openai", "elevenlabs"):
        raise HTTPException(400, "Unsupported provider")
    if not req.api_key.strip():
        raise HTTPException(400, "API key khali hai")
    keyring.set_password("GautamAICorporation", f"{p}_api_key", req.api_key.strip())
    return {"status": "saved", "provider": p}

@app.delete("/api/settings/key/{provider}")
def delete_api_key_v2(provider: str):
    import keyring
    p = provider.lower().strip()
    if p not in ("gemini", "openai", "elevenlabs"):
        raise HTTPException(400, "Unsupported provider")
    try:
        keyring.delete_password("GautamAICorporation", f"{p}_api_key")
    except Exception:
        pass
    return {"status": "deleted", "provider": p}

@app.get("/api/settings/status")
def get_settings_status():
    import keyring
    from ai_engine import get_hardware_info, get_budget_status
    svc = "GautamAICorporation"
    conn = get_conn()
    smap = {r["key"]: r["value"] for r in conn.execute("SELECT key, value FROM settings").fetchall()}

    total_msgs = 0
    total_tasks = 0
    total_work = 0
    try:
        total_msgs = conn.execute("SELECT COUNT(*) as c FROM conversations").fetchone()["c"]
    except Exception:
        pass
    for tname in ("company_tasks", "tasks"):
        try:
            total_tasks = conn.execute(f"SELECT COUNT(*) as c FROM {tname}").fetchone()["c"]
            break
        except Exception:
            pass
    try:
        total_work = conn.execute("SELECT COUNT(*) as c FROM work_logs").fetchone()["c"]
    except Exception:
        pass
    conn.close()

    def _mask(val):
        if not val:
            return None
        v = val.strip()
        if len(v) <= 8:
            return "****"
        return v[:4] + "..." + v[-4:]

    g_key = keyring.get_password(svc, "gemini_api_key")
    o_key = keyring.get_password(svc, "openai_api_key")
    e_key = keyring.get_password(svc, "elevenlabs_api_key")

    return {
        "routing_mode": smap.get("routing_mode", "Balanced"),
        "ollama_model": smap.get("ollama_model", "llama3.2"),
        "budget": get_budget_status(),
        "hardware": get_hardware_info(),
        "stats": {
            "messages": total_msgs,
            "tasks": total_tasks,
            "work_logs": total_work
        },
        "keys": {
            "gemini": {"set": bool(g_key), "masked": _mask(g_key)},
            "openai": {"set": bool(o_key), "masked": _mask(o_key)},
            "elevenlabs": {"set": bool(e_key), "masked": _mask(e_key)}
        }
    }

@app.post("/api/settings/budget")
def update_monthly_budget(req: _BudgetUpdateReq):
    val = max(10.0, float(req.monthly_budget_inr))
    conn = get_conn()
    conn.execute("INSERT OR REPLACE INTO settings (key, value) VALUES ('monthly_budget_inr', ?)", (str(round(val, 2)),))
    conn.commit()
    conn.close()
    from ai_engine import get_budget_status
    return {"status": "saved", "budget": get_budget_status()}

@app.post("/api/settings/ollama")
def update_ollama_model(req: _OllamaUpdateReq):
    mod = req.ollama_model.strip() or "llama3.2"
    conn = get_conn()
    conn.execute("INSERT OR REPLACE INTO settings (key, value) VALUES ('ollama_model', ?)", (mod,))
    conn.commit()
    conn.close()
    return {"status": "saved", "ollama_model": mod}

@app.get("/api/budget/logs")
def get_budget_logs():
    conn = get_conn()
    logs = []
    by_provider = []
    by_employee = []
    try:
        logs = [dict(r) for r in conn.execute("SELECT * FROM usage_logs ORDER BY id DESC LIMIT 60").fetchall()]
        by_provider = [dict(r) for r in conn.execute("SELECT provider, COUNT(*) as calls, ROUND(COALESCE(SUM(cost_inr),0), 4) as spend, COALESCE(SUM(tokens),0) as tokens FROM usage_logs GROUP BY provider ORDER BY spend DESC").fetchall()]
        by_employee = [dict(r) for r in conn.execute("SELECT employee_id, COUNT(*) as calls, ROUND(COALESCE(SUM(cost_inr),0), 4) as spend FROM usage_logs GROUP BY employee_id ORDER BY spend DESC LIMIT 10").fetchall()]
    except Exception:
        pass
    conn.close()
    return {"logs": logs, "by_provider": by_provider, "by_employee": by_employee}

@app.post("/api/settings/test")
async def test_api_provider(req: _TestProviderReq):
    import httpx
    from ai_engine import get_api_key, call_gemini
    p = req.provider.lower().strip()
    t0 = _time.perf_counter()
    try:
        if p == "gemini":
            k = get_api_key("gemini")
            if not k:
                return {"ok": False, "provider": p, "detail": "Key set nahi hai."}
            txt, prov, mod, cost = await call_gemini([{"role": "user", "content": "Reply only OK"}], k)
            ms = round((_time.perf_counter() - t0) * 1000)
            return {"ok": True, "provider": p, "detail": f"Connected ({mod}) - {ms} ms"}
        elif p == "openai":
            k = get_api_key("openai")
            if not k:
                return {"ok": False, "provider": p, "detail": "Key set nahi hai."}
            async with httpx.AsyncClient(timeout=15.0) as client:
                r = await client.get("https://api.openai.com/v1/models", headers={"Authorization": f"Bearer {k}"})
            ms = round((_time.perf_counter() - t0) * 1000)
            if r.status_code == 200:
                return {"ok": True, "provider": p, "detail": f"Connected - {ms} ms"}
            return {"ok": False, "provider": p, "detail": f"HTTP {r.status_code}: {r.text[:100]}"}
        elif p == "elevenlabs":
            k = get_api_key("elevenlabs")
            if not k:
                return {"ok": False, "provider": p, "detail": "Key set nahi hai."}
            async with httpx.AsyncClient(timeout=15.0) as client:
                r = await client.get("https://api.elevenlabs.io/v1/user/subscription", headers={"xi-api-key": k})
            ms = round((_time.perf_counter() - t0) * 1000)
            if r.status_code == 200:
                d = r.json()
                used = d.get("character_count", 0)
                lim = d.get("character_limit", 0)
                return {"ok": True, "provider": p, "detail": f"Connected - {ms} ms - Left: {lim - used}/{lim} chars"}
            return {"ok": False, "provider": p, "detail": f"HTTP {r.status_code}: {r.text[:100]}"}
        elif p == "ollama":
            async with httpx.AsyncClient(timeout=5.0) as client:
                r = await client.get("http://127.0.0.1:11434/api/tags")
            ms = round((_time.perf_counter() - t0) * 1000)
            if r.status_code == 200:
                models = [m.get("name") for m in r.json().get("models", [])]
                return {"ok": True, "provider": p, "detail": f"Running - {ms} ms - Models: {', '.join(models[:4]) or 'none'}"}
            return {"ok": False, "provider": p, "detail": f"HTTP {r.status_code}"}
        return {"ok": False, "provider": p, "detail": "Unknown provider"}
    except Exception as e:
        return {"ok": False, "provider": p, "detail": str(e)[:140]}



# === YOUTUBE DATA API V3 LIVE ENGINE ROUTES ===
import youtube_engine as _yt_eng
from pydantic import BaseModel as _YtBaseModel

class _YtKeyReq(_YtBaseModel):
    api_key: str

@app.get("/api/youtube/status")
def yt_api_status():
    k = _yt_eng.get_yt_key()
    oauth_ok = (Path(__file__).parent.parent / "data" / "client_secret.json").exists()
    masked = (k[:6] + "..." + k[-4:]) if k and len(k) > 10 else None
    return {"api_key_set": bool(k), "masked_key": masked, "oauth_upload_ready": oauth_ok}

@app.post("/api/youtube/key")
def yt_save_key_api(req: _YtKeyReq):
    if not req.api_key.strip():
        raise HTTPException(400, "Key khali hai")
    _yt_eng.save_yt_key(req.api_key.strip())
    return {"status": "saved"}

@app.post("/api/youtube/test")
def yt_test_api():
    return _yt_eng.yt_test()

@app.get("/api/youtube/trending")
def yt_trending_api(region: str = "IN"):
    return _yt_eng.yt_trending(region=region, limit=8)

@app.get("/api/youtube/search")
def yt_search_api(q: str):
    return _yt_eng.yt_search(q, limit=8)

@app.get("/api/youtube/channel")
def yt_channel_api(q: str):
    return _yt_eng.yt_channel(q)

_prev_laptop_ctx = globals().get("get_live_laptop_context")
if _prev_laptop_ctx:
    def get_live_laptop_context(msg: str) -> str:
        base = _prev_laptop_ctx(msg) or ""
        try:
            yt_ctx = _yt_eng.get_live_youtube_context(msg)
            if yt_ctx:
                return (base + "\n\n" + yt_ctx).strip()
        except Exception:
            pass
        return base



# === FAST PRO CHAT + INSTANT REAL FOLDER VIEWER ===
import time as _chat_t
from pydantic import BaseModel as _ProChatBase

_LAST_DISCUSSED_FOLDER = {}

class _ProChatReq(_ProChatBase):
    employee_id: str
    message: str

def _save_conv_safe(conn, emp_id: str, sender: str, message: str, provider: str = "", cost_inr: float = 0.0):
    try:
        cols = [r[1] for r in conn.execute("PRAGMA table_info(conversations)").fetchall()]
        data = {
            "employee_id": emp_id,
            "sender": sender,
            "message": message,
            "provider": provider,
            "cost_inr": cost_inr,
            "created_at": datetime.now().isoformat()
        }
        use_cols = [c for c in data if c in cols]
        q = f"INSERT INTO conversations ({', '.join(use_cols)}) VALUES ({', '.join(['?']*len(use_cols))})"
        conn.execute(q, [data[c] for c in use_cols])
        conn.commit()
    except Exception:
        pass

def _read_folder_payload(folder_label: str):
    home = Path.home()
    roots = {
        "Downloads": home / "Downloads",
        "Desktop": home / "Desktop",
        "Documents": home / "Documents",
        "Videos": home / "Videos",
        "Pictures": home / "Pictures",
        "Workspace": Path(__file__).parent.parent / "workspace"
    }
    target = roots.get(folder_label, Path(folder_label))
    if not target.exists() or not target.is_dir():
        return None
    raw = []
    for p in target.iterdir():
        try:
            st = p.stat()
            raw.append((st.st_mtime, {
                "name": p.name,
                "path": str(p),
                "is_dir": p.is_dir(),
                "ext": p.suffix.lower(),
                "size_mb": round(st.st_size / (1024 * 1024), 2) if p.is_file() else 0,
                "modified": datetime.fromtimestamp(st.st_mtime).strftime("%d-%b %I:%M %p")
            }))
        except Exception:
            pass
    raw.sort(key=lambda x: x[0], reverse=True)
    return {
        "folder_name": folder_label,
        "current_path": str(target),
        "total_count": len(raw),
        "items": [x[1] for x in raw[:35]]
    }

def _detect_folder_command(emp_id: str, msg: str):
    low = msg.lower().strip()
    folder_keys = {
        "Downloads": ["download", "downloads", "downlod"],
        "Desktop": ["desktop", "desctop"],
        "Documents": ["document", "documents", "docs"],
        "Videos": ["video", "videos"],
        "Pictures": ["picture", "pictures", "photo", "photos", "screenshot", "screenshots"],
        "Workspace": ["workspace", "work space"]
    }
    matched_folder = None
    for label, kws in folder_keys.items():
        if any(k in low for k in kws):
            matched_folder = label
            break

    show_words = ["dikhao", "dikao", "dikha", "dekho", "check", "show", "list", "kholo", "khol", "open", "folder", "files", "kya hai", "kya pada", "batao"]
    open_pc_words = ["kholo", "khol", "open", "explorer", "pc mein", "laptop mein"]

    is_show_intent = any(w in low for w in show_words)
    is_followup_show = any(w in low for w in ["muje dikao", "mujhe dikhao", "dikao", "dikhao", "folder dikha", "file dikha", "kholo", "open karo"])

    if matched_folder and is_show_intent:
        _LAST_DISCUSSED_FOLDER[emp_id] = matched_folder
        return matched_folder, any(w in low for w in open_pc_words)
    if is_followup_show and len(low) <= 45:
        last_f = _LAST_DISCUSSED_FOLDER.get(emp_id, "Downloads")
        return last_f, any(w in low for w in open_pc_words)
    return None, False

@app.post("/api/chat/pro")
async def pro_cabin_chat(req: _ProChatReq):
    t0 = _chat_t.perf_counter()
    conn = get_conn()
    emp = conn.execute("SELECT * FROM company_employees WHERE id=?", (req.employee_id,)).fetchone()
    if not emp:
        conn.close()
        raise HTTPException(404, "Employee nahi mila")

    # 1. Instant Fast-Path for Folder Check / Show / Open (0.05 sec, zero AI delay!)
    folder_label, should_open_pc = _detect_folder_command(req.employee_id, req.message)
    if folder_label:
        fv = _read_folder_payload(folder_label)
        if fv:
            opened_pc = False
            if should_open_pc:
                try:
                    os.startfile(fv["current_path"])
                    opened_pc = True
                except Exception:
                    pass
            top_names = ", ".join([it["name"] for it in fv["items"][:3]]) if fv["items"] else "Folder khali hai"
            extra = " Maine Windows Explorer bhi khol diya hai." if opened_pc else ""
            reply = f"Ji Gautam Sir, aapka {folder_label} folder ({fv['total_count']} items) neeche live dikh raha hai. Sabse nayi files: {top_names}.{extra} Kisi bhi file par click karke seedha open kar sakte hain."
            _save_conv_safe(conn, req.employee_id, "owner", req.message, "", 0.0)
            _save_conv_safe(conn, req.employee_id, "employee", reply, "pc-live", 0.0)
            conn.close()
            return {
                "reply": reply,
                "provider": "pc-live",
                "cost_inr": 0.0,
                "voice": emp["voice"],
                "latency_ms": round((_chat_t.perf_counter() - t0) * 1000),
                "folder_view": fv
            }

    # 2. Fast Normal AI Reply (with short history & live context)
    hist_rows = conn.execute(
        "SELECT sender, message FROM conversations WHERE employee_id=? ORDER BY id DESC LIMIT 4",
        (req.employee_id,)
    ).fetchall()
    hist = [{"role": "user" if r["sender"] == "owner" else "assistant", "content": r["message"]} for r in reversed(hist_rows)]

    pc_ctx = ""
    try:
        pc_ctx = (get_live_laptop_context(req.message) + chr(10) + get_live_hr_context(req.message)).strip()
    except Exception:
        pass
    sys_p = emp["system_prompt"] + (chr(10)*2 + "[REAL-TIME DATA]:" + chr(10) + pc_ctx if pc_ctx else "")

    reply, prov, cost = await generate_agent_reply(req.employee_id, sys_p, hist, req.message)
    _save_conv_safe(conn, req.employee_id, "owner", req.message, "", 0.0)
    _save_conv_safe(conn, req.employee_id, "employee", reply, prov, cost)
    conn.close()

    return {
        "reply": reply,
        "provider": prov,
        "cost_inr": cost,
        "voice": emp["voice"],
        "latency_ms": round((_chat_t.perf_counter() - t0) * 1000),
        "folder_view": None
    }



# === WAAPI BACKGROUND WHATSAPP ROUTES ===
import whatsapp_engine as _wa_eng
from pydantic import BaseModel as _WaBaseModel

class _WaConfigReq(_WaBaseModel):
    instance_id: str = ""
    token: str = ""

class _WaSendApiReq(_WaBaseModel):
    phone: str
    message: str

@app.get("/api/whatsapp/status")
def waapi_status_api():
    tok = _wa_eng.get_waapi_token()
    iid = _wa_eng.get_waapi_instance()
    masked = (tok[:6] + "..." + tok[-4:]) if tok and len(tok) > 10 else None
    return {"token_set": bool(tok), "masked_token": masked, "instance_id": iid or ""}

@app.post("/api/whatsapp/config")
def waapi_config_api(req: _WaConfigReq):
    if req.token.strip():
        _wa_eng.save_waapi_token(req.token.strip())
    if req.instance_id.strip():
        _wa_eng.save_waapi_instance(req.instance_id.strip())
    return {"status": "saved", "instance_id": _wa_eng.get_waapi_instance() or ""}

@app.post("/api/whatsapp/detect")
def waapi_detect_api():
    return _wa_eng.detect_instances()

@app.post("/api/whatsapp/send-api")
def waapi_send_api(req: _WaSendApiReq):
    return _wa_eng.send_waapi_message(req.phone, req.message)



# === YOUTUBE OAUTH CHANNEL CONNECT & DIRECT UPLOAD ROUTES ===
import asyncio as _yt_asyncio
import youtube_oauth as _yt_oauth
from pydantic import BaseModel as _YtUploadBase

class _YtUploadReq(_YtUploadBase):
    file_path: str
    title: str
    description: str = ""
    tags: str = ""
    privacy: str = "private"

@app.get("/api/youtube/oauth/status")
def yt_oauth_status_api():
    return _yt_oauth.get_oauth_status()

@app.post("/api/youtube/oauth/connect")
async def yt_oauth_connect_api():
    return await _yt_asyncio.to_thread(_yt_oauth.connect_channel)

@app.post("/api/youtube/oauth/disconnect")
def yt_oauth_disconnect_api():
    return _yt_oauth.disconnect_channel()

@app.get("/api/youtube/local-videos")
def yt_local_videos_api():
    return {"items": _yt_oauth.list_local_videos()}

@app.post("/api/youtube/oauth/upload")
async def yt_oauth_upload_api(req: _YtUploadReq):
    return await _yt_asyncio.to_thread(
        _yt_oauth.upload_video, req.file_path, req.title, req.description, req.tags, req.privacy
    )

import live_chat_router as _lcr
app.include_router(_lcr.router)

import workspace_hr_router as _whr
app.include_router(_whr.router)

import command_hq_router as _chq
app.include_router(_chq.router)

import ai_telemetry_router as _atr
app.include_router(_atr.router)

import employee_brain_router as _ebr
app.include_router(_ebr.router)

import realtime_api_router as _rtr
app.include_router(_rtr.router)

import v2_corp_engine as _v2ce
app.include_router(_v2ce.router)

import natural_voice_router as _nvr
app.include_router(_nvr.router)

import work_vault_router as _wvr
app.include_router(_wvr.router)

import workspace_studio_router as _wsr
app.include_router(_wsr.router)

import master_suite_router as _msr
app.include_router(_msr.router)

import youtube_oauth_router as _yor
app.include_router(_yor.router)

import telegram_bot_router as _tbr
app.include_router(_tbr.router)

import connect_hub_router as _chr
app.include_router(_chr.router)

import master_skills_router as _mskr
app.include_router(_mskr.router)


# === SKILLS_OFFICE_MOUNT ===
try:
    import skills_office_router as _sor
    app.include_router(_sor.router)
except Exception as _e:
    print("Skills/Office router mount warning:", _e)


# === EMPLOYEE_WORK_HUD_MOUNT ===
try:
    import employee_work_hud_router as _ewhr
    app.include_router(_ewhr.router)
except Exception as _e:
    print("Work HUD router mount warning:", _e)


# === CREATIVE_STUDIO_MOUNT ===
try:
    import creative_studio_router as _csr
    app.include_router(_csr.router)
except Exception as _e:
    print("Creative Studio mount warning:", _e)


# === HUMAN_BRAIN_MOUNT ===
try:
    import human_brain_router as _hbr
    app.include_router(_hbr.router)
except Exception as _e:
    print("Human Brain mount warning:", _e)


# === SMART_CHAT_MOUNT ===
try:
    import smart_chat_router as _scr
    app.include_router(_scr.router)
except Exception as _e:
    print("Smart Chat mount warning:", _e)


# === EMPLOYEE_TOOLS_ENGINE_MOUNT ===
try:
    import employee_tools_engine as _ete
    app.include_router(_ete.router)
except Exception as _e:
    print("Employee Tools Engine mount warning:", _e)


# === FILE_CHAT_MOUNT ===
try:
    import file_chat_router as _fcr
    app.include_router(_fcr.router)
except Exception as _e:
    print("File Chat mount warning:", _e)


# === GAUTAM_WHATSAPP_HUB_MOUNT ===
try:
    import gautam_whatsapp_hub as _gwh
    app.include_router(_gwh.router)
except Exception as _e:
    print("Gautam WhatsApp Hub mount warning:", _e)


# === TELEGRAM_CEO_BOT_MOUNT ===
try:
    import telegram_ceo_bot as _tgb
    app.include_router(_tgb.router)
except Exception as _e:
    print("Telegram Bot mount warning:", _e)


# __GAUTAM_TG_ROUTER_WIRE_V1__
try:
    try:
        from backend.telegram_ceo_bot import router as _gk_tg_router
    except Exception:
        from telegram_ceo_bot import router as _gk_tg_router
    app.include_router(_gk_tg_router)
    print("[OK] Telegram CEO Webhook Router (/api/telegram/webhook) mounted!")
except Exception as _tg_e:
    print("[WARN] Telegram Router mount failed:", _tg_e)


# __GAUTAM_MEGA_100_WIRE__
try:
    try:
        from backend.mega_100_brain import router as _gk_mega_router
    except Exception:
        from mega_100_brain import router as _gk_mega_router
    app.include_router(_gk_mega_router)
    print("[OK] Mega 100 Brain Router (/api/mega/*) mounted!")
except Exception as _me:
    print("[WARN] Mega 100 Router mount failed:", _me)


# __GAUTAM_ASSISTANT_OLLAMA_WIRE__
try:
    try:
        from backend.assistant_ollama_router import router as _gk_asst_router
    except Exception:
        from assistant_ollama_router import router as _gk_asst_router
    app.include_router(_gk_asst_router)
    print("[OK] Aarav Ollama Chat & Voice Assistant Router (/api/assistant/*) mounted!")
except Exception as _ae:
    print("[WARN] Assistant Router mount failed:", _ae)
