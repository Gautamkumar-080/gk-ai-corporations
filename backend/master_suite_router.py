# -*- coding: utf-8 -*-
import shutil, asyncio, subprocess
from datetime import datetime
from pathlib import Path
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from database import get_conn
import ai_engine

router = APIRouter()
ROOT_DIR = Path(__file__).parent.parent
WS_DIR = ROOT_DIR / "workspace"
THUMB_DIR = WS_DIR / "thumbnails"
VIDEO_DIR = WS_DIR / "videos"
THUMB_DIR.mkdir(parents=True, exist_ok=True)
VIDEO_DIR.mkdir(parents=True, exist_ok=True)

_SCHEDULER_STARTED = False

def _init_suite_db():
    conn = get_conn()
    conn.executescript("""
        CREATE TABLE IF NOT EXISTS suite_e2e_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            from_agent TEXT, to_agent TEXT, topic TEXT,
            from_msg TEXT, to_reply TEXT, created_at TEXT
        );
        CREATE TABLE IF NOT EXISTS suite_scheduled_tasks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            agent_id TEXT, task_text TEXT, interval_min INTEGER DEFAULT 0,
            status TEXT DEFAULT 'QUEUED', progress INTEGER DEFAULT 0,
            output_file TEXT DEFAULT '', last_error TEXT DEFAULT '',
            next_run_ts REAL DEFAULT 0, created_at TEXT, updated_at TEXT
        );
    """)
    conn.commit()
    conn.close()

_init_suite_db()

class E2EReq(BaseModel):
    from_agent: str = "ALEX"
    to_agent: str = "VISION"
    topic: str

@router.get("/api/suite/e2e")
def api_list_e2e():
    _init_suite_db()
    conn = get_conn()
    rows = [dict(r) for r in conn.execute("SELECT * FROM suite_e2e_logs ORDER BY id DESC LIMIT 25").fetchall()]
    conn.close()
    return {"items": rows}

@router.post("/api/suite/e2e")
async def api_run_e2e(req: E2EReq):
    _init_suite_db()
    topic = req.topic.strip()
    if not topic:
        raise HTTPException(400, "Topic khali nahi ho sakta")
    conn = get_conn()
    e_from = conn.execute("SELECT * FROM company_employees WHERE id=?", (req.from_agent,)).fetchone()
    e_to = conn.execute("SELECT * FROM company_employees WHERE id=?", (req.to_agent,)).fetchone()
    if not e_from or not e_to:
        conn.close()
        raise HTTPException(404, "Employee ID invalid hai")
    p1 = f"You are {e_from['name']} ({e_from['designation']}). Send a crisp 2-line internal work handoff in Hinglish to {e_to['name']} ({e_to['designation']}) about: {topic}"
    m_from, _, _ = await ai_engine.generate_agent_reply(req.from_agent, p1, [], topic, voice_mode=False)
    p2 = f"You are {e_to['name']} ({e_to['designation']}). Your colleague {e_from['name']} sent: '{m_from}'. Reply in 2-3 practical Hinglish lines."
    m_to, _, _ = await ai_engine.generate_agent_reply(req.to_agent, p2, [], m_from, voice_mode=False)
    now = datetime.now().strftime("%d-%b %I:%M %p")
    conn.execute("INSERT INTO suite_e2e_logs (from_agent, to_agent, topic, from_msg, to_reply, created_at) VALUES (?, ?, ?, ?, ?, ?)", (e_from["name"], e_to["name"], topic, m_from, m_to, now))
    conn.commit()
    conn.close()
    return {"ok": True, "from_agent": e_from["name"], "to_agent": e_to["name"], "from_msg": m_from, "to_reply": m_to, "created_at": now}

class ScheduleTaskReq(BaseModel):
    agent_id: str = "VISION"
    task_text: str
    interval_min: int = 0

async def _execute_task_bg(task_id: int):
    conn = get_conn()
    row = conn.execute("SELECT * FROM suite_scheduled_tasks WHERE id=?", (task_id,)).fetchone()
    if not row:
        conn.close()
        return
    emp = conn.execute("SELECT * FROM company_employees WHERE id=?", (row["agent_id"],)).fetchone()
    now = datetime.now().strftime("%d-%b %I:%M %p")
    conn.execute("UPDATE suite_scheduled_tasks SET status='RUNNING', progress=25, updated_at=? WHERE id=?", (now, task_id))
    conn.commit()
    conn.close()
    try:
        sys_p = (emp["system_prompt"] if emp else f"You are {row['agent_id']}.") + "\nComplete this task cleanly in Hindi/Hinglish."
        out, prov, _ = await ai_engine.generate_agent_reply(row["agent_id"], sys_p, [], row["task_text"], voice_mode=False)
        dest_dir = WS_DIR / "employees" / row["agent_id"] / "work"
        dest_dir.mkdir(parents=True, exist_ok=True)
        fname = f"AUTO_{row['agent_id']}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt"
        fpath = dest_dir / fname
        fpath.write_text(f"TASK: {row['task_text']}\nPROVIDER: {prov}\n{'='*50}\n\n{out}\n", encoding="utf-8")
        rel = fpath.relative_to(WS_DIR).as_posix()
        conn = get_conn()
        next_ts = (datetime.now().timestamp() + row["interval_min"] * 60) if row["interval_min"] > 0 else 0
        st = "SCHEDULED" if row["interval_min"] > 0 else "COMPLETED"
        conn.execute("UPDATE suite_scheduled_tasks SET status=?, progress=100, output_file=?, last_error='', next_run_ts=?, updated_at=? WHERE id=?", (st, rel, next_ts, datetime.now().strftime("%d-%b %I:%M %p"), task_id))
        conn.commit()
        conn.close()
    except Exception as e:
        conn = get_conn()
        conn.execute("UPDATE suite_scheduled_tasks SET status='FAILED', last_error=?, updated_at=? WHERE id=?", (str(e)[:200], datetime.now().strftime("%d-%b %I:%M %p"), task_id))
        conn.commit()
        conn.close()

async def _scheduler_loop():
    while True:
        await asyncio.sleep(20)
        try:
            if ai_engine.get_setting("strict_manual_lock", "1") == "1": continue
            now_ts = datetime.now().timestamp()
            conn = get_conn()
            due = conn.execute("SELECT id FROM suite_scheduled_tasks WHERE status='SCHEDULED' AND next_run_ts > 0 AND next_run_ts <= ?", (now_ts,)).fetchall()
            conn.close()
            for d in due:
                asyncio.create_task(_execute_task_bg(d["id"]))
        except Exception:
            pass

@router.get("/api/suite/tasks")
async def api_list_suite_tasks():
    global _SCHEDULER_STARTED
    _init_suite_db()
    if not _SCHEDULER_STARTED:
        _SCHEDULER_STARTED = True
        asyncio.create_task(_scheduler_loop())
    conn = get_conn()
    rows = [dict(r) for r in conn.execute("SELECT * FROM suite_scheduled_tasks ORDER BY id DESC LIMIT 30").fetchall()]
    conn.close()
    return {"items": rows}

@router.post("/api/suite/tasks")
async def api_add_suite_task(req: ScheduleTaskReq):
    global _SCHEDULER_STARTED
    _init_suite_db()
    if not _SCHEDULER_STARTED:
        _SCHEDULER_STARTED = True
        asyncio.create_task(_scheduler_loop())
    if not req.task_text.strip():
        raise HTTPException(400, "Task text zaroori hai")
    now = datetime.now().strftime("%d-%b %I:%M %p")
    conn = get_conn()
    cur = conn.execute("INSERT INTO suite_scheduled_tasks (agent_id, task_text, interval_min, status, progress, created_at, updated_at) VALUES (?, ?, ?, 'QUEUED', 10, ?, ?)", (req.agent_id, req.task_text.strip(), max(0, req.interval_min), now, now))
    tid = cur.lastrowid
    conn.commit()
    conn.close()
    asyncio.create_task(_execute_task_bg(tid))
    return {"ok": True, "task_id": tid}

class ThumbnailReq(BaseModel):
    title: str
    subtitle: str = "GAUTAM AI CORP"
    accent: str = "#ef4444"

@router.post("/api/suite/thumbnail/create")
def api_create_thumbnail(req: ThumbnailReq):
    from PIL import Image, ImageDraw, ImageFont
    W, H = 1280, 720
    img = Image.new("RGB", (W, H), "#070d1f")
    draw = ImageDraw.Draw(img)
    for y in range(H):
        draw.line([(0, y), (W, y)], fill=(int(7 + (y/H)*18), int(13 + (y/H)*12), int(31 + (y/H)*35)))
    draw.rectangle([0, 0, 26, H], fill=req.accent)
    draw.rectangle([60, 560, 560, 625], fill=req.accent)
    try:
        font_big = ImageFont.truetype("C:/Windows/Fonts/arialbd.ttf", 84)
        font_sub = ImageFont.truetype("C:/Windows/Fonts/arialbd.ttf", 40)
    except Exception:
        font_big = ImageFont.load_default()
        font_sub = ImageFont.load_default()
    words, lines, cur = req.title.strip().split(), [], ""
    for w in words:
        if len(cur + " " + w) <= 18: cur = (cur + " " + w).strip()
        else:
            if cur: lines.append(cur)
            cur = w
    if cur: lines.append(cur)
    y_pos = 150
    for ln in lines[:3]:
        draw.text((86, y_pos + 5), ln, fill="#000000", font=font_big)
        draw.text((80, y_pos), ln, fill="#ffffff", font=font_big)
        y_pos += 110
    draw.text((82, 570), req.subtitle[:24], fill="#ffffff", font=font_sub)
    fname = f"THUMB_{datetime.now().strftime('%Y%m%d_%H%M%S')}.png"
    fpath = THUMB_DIR / fname
    img.save(fpath, "PNG")
    rel = fpath.relative_to(WS_DIR).as_posix()
    return {"ok": True, "file": fname, "rel_path": rel, "url": f"/api/ws-studio/media/{rel}"}

class VideoEditReq(BaseModel):
    source_rel_path: str
    start_sec: float = 0.0
    duration_sec: float = 15.0

@router.get("/api/suite/video/status")
def api_video_tools_status():
    ff = shutil.which("ffmpeg")
    has_mp = False
    try:
        import moviepy  # noqa
        has_mp = True
    except Exception:
        pass
    return {"ffmpeg_installed": bool(ff), "ffmpeg_path": ff or "", "moviepy_installed": has_mp}

@router.post("/api/suite/video/trim")
def api_video_trim(req: VideoEditReq):
    ff = shutil.which("ffmpeg")
    if not ff:
        raise HTTPException(400, "FFmpeg install nahi hai. Run: winget install Gyan.FFmpeg")
    src = (WS_DIR / req.source_rel_path).resolve()
    if not str(src).startswith(str(WS_DIR.resolve())) or not src.exists():
        raise HTTPException(404, "Source video nahi mili")
    out_name = f"EDITED_{datetime.now().strftime('%Y%m%d_%H%M%S')}.mp4"
    out_path = VIDEO_DIR / out_name
    proc = subprocess.run([ff, "-y", "-ss", str(max(0.0, req.start_sec)), "-i", str(src), "-t", str(max(1.0, req.duration_sec)), "-c", "copy", str(out_path)], capture_output=True, text=True, timeout=60)
    if proc.returncode != 0 or not out_path.exists():
        raise HTTPException(500, f"FFmpeg error: {proc.stderr[:220]}")
    rel = out_path.relative_to(WS_DIR).as_posix()
    return {"ok": True, "file": out_name, "rel_path": rel, "url": f"/api/ws-studio/media/{rel}"}