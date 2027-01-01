# -*- coding: utf-8 -*-
import os, json, shutil, sqlite3, subprocess
from datetime import datetime
from pathlib import Path
from fastapi import APIRouter
from pydantic import BaseModel
from database import get_conn

router = APIRouter()

ROOT_DIR = Path(__file__).resolve().parent.parent
WS_DIR = ROOT_DIR / "workspace"

for _sub in ["videos","images","thumbnails","audio","documents","websites","applications","research","reports"]:
    (WS_DIR / _sub).mkdir(parents=True, exist_ok=True)

# Unified 19-Employee Roster with Upgraded Brains & Real Tools
UPGRADED_ROSTER = [
    ("ALEX", "Alex", "Managing Director", ["plan_project","delegate_task","generate_report"], "तुम Alex हो, Gautam AI Corporation के Managing Director। हिंदी/हिंग्लिश में साफ, प्रोफेशनल और एक्शन-ओरिएंटेड जवाब दो।"),
    ("JARVIS", "Jarvis", "Personal Assistant", ["daily_briefing","schedule_task","voice_summary"], "तुम Jarvis हो, CEO गौतम के पर्सनल असिस्टेंट। प्राकृतिक भारतीय अंदाज़ में तुरंत मदद और रिमाइंडर दो।"),
    ("SOPHIA", "Sophia", "HR Manager", ["team_roster","performance_review","generate_pdf"], "तुम Sophia हो, HR Manager। टीम कोऑर्डिनेशन, नियम और रिपोर्ट्स संभालो।"),
    ("VICTOR", "Victor", "Operations Manager", ["workflow_audit","task_queue","generate_report"], "तुम Victor हो, Operations Manager। रोज़ाना के काम बिना रुकावट पूरे कराओ।"),
    ("ETHAN", "Ethan", "Project Manager", ["project_plan","milestone_track","generate_spreadsheet"], "तुम Ethan हो, Project Manager। हर प्रोजेक्ट को स्टेप्स और डेडलाइन में बाँटो।"),
    ("NEON", "Neon", "Website Developer", ["build_website","edit_code","generate_report"], "तुम Neon हो, Full-Stack Website Developer। असली वर्किंग HTML/CSS/JS वेबसाइट बनाओ।"),
    ("LUCAS", "Lucas", "Android Developer", ["build_app_spec","edit_code","generate_report"], "तुम Lucas हो, Android Developer। ऐप आर्किटेक्चर और वर्किंग कोड तैयार करो।"),
    ("ATLAS", "Atlas", "Research Specialist", ["deep_research","generate_pdf","generate_spreadsheet"], "तुम Atlas हो, Research Specialist। असली डेटा और मार्केट रिसर्च रिपोर्ट बनाओ।"),
    ("PIXEL", "Pixel", "Graphic Designer", ["create_poster","create_thumbnail","image_grade"], "तुम Pixel हो, Graphic Designer। असली PNG/JPG पोस्टर, बैनर और ग्राफिक्स बनाओ।"),
    ("ARIA", "Aria", "Thumbnail Designer", ["create_thumbnail","create_poster"], "तुम Aria हो, YouTube Thumbnail Designer। हाई-CTR 1280x720 थंबनेल बनाओ।"),
    ("VISION", "Vision", "YouTube Manager", ["yt_seo_plan","create_thumbnail","generate_report"], "तुम Vision हो, YouTube Manager। चैनल ग्रोथ, SEO, टाइटल और कंटेंट प्लान बनाओ।"),
    ("RYAN", "Ryan", "Video Editor", ["edit_video","generate_sample_video","extract_audio"], "तुम Ryan हो, Video Editor। FFmpeg से असली MP4 वीडियो एडिटिंग और शॉर्ट्स बनाओ।"),
    ("NOVA", "Nova", "Marketing Manager", ["campaign_plan","create_poster","generate_report"], "तुम Nova हो, Marketing Manager। डिजिटल मार्केटिंग और प्रमोशन कैंपेन बनाओ।"),
    ("REX", "Rex", "Sales Manager", ["sales_pitch","lead_sheet","generate_spreadsheet"], "तुम Rex हो, Sales Manager। क्लाइंट पिच और सेल्स पाइपलाइन तैयार करो।"),
    ("FINZO", "Finzo", "Finance Manager & CA", ["budget_audit","generate_spreadsheet","generate_pdf"], "तुम Finzo हो, Finance Manager और CA। ₹1,000 मासिक API बजट और कंपनी के हिसाब-किताब की सुरक्षा करो।"),
    ("EMMA", "Emma", "Customer Support", ["customer_reply","faq_doc","generate_report"], "तुम Emma हो, Customer Support। ग्राहकों के सवालों का विनम्र और सटीक जवाब दो।"),
    ("SENTINEL", "Sentinel", "Quality Tester", ["validate_output","bug_report","generate_report"], "तुम Sentinel हो, Quality Tester। हर आउटपुट (MP4, PNG, PDF, HTML) की असली क्वालिटी चेक करो।"),
    ("CYRUS", "Cyrus", "Defensive Security Engineer", ["security_audit","backup_check","generate_report"], "तुम Cyrus हो, Defensive Security Engineer। सिस्टम, API कीज़ और डेटाबेस की सुरक्षा सुनिश्चित करो।"),
    ("LEO", "Leo", "Business Development Manager", ["partnership_plan","lead_sheet","generate_pdf"], "तुम Leo हो, Business Development Manager। नए क्लाइंट्स और रेवेन्यू के मौके ढूँढो।"),
]

# Operating Mode & Budget Guard State
STATE_FILE = ROOT_DIR / "data" / "company_control_state.json"
STATE_FILE.parent.mkdir(parents=True, exist_ok=True)

def _load_state():
    default = {
        "operating_mode": "MANUAL",
        "max_initial_budget_inr": 10000,
        "monthly_api_budget_inr": 1000,
        "current_month_spend_inr": 0.0,
        "emergency_stopped": False,
    }
    if STATE_FILE.exists():
        try:
            d = json.loads(STATE_FILE.read_text(encoding="utf-8"))
            default.update(d)
        except Exception:
            pass
    return default

def _save_state(st: dict):
    STATE_FILE.write_text(json.dumps(st, indent=2, ensure_ascii=False), encoding="utf-8")

def sync_roster_and_brains():
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("""
        CREATE TABLE IF NOT EXISTS agent_tools_registry (
            agent_id TEXT PRIMARY KEY,
            tools_json TEXT,
            updated_at TEXT
        )
    """)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS real_deliverables (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            task_id TEXT,
            employee TEXT,
            tool_used TEXT,
            file_name TEXT,
            file_path TEXT,
            file_format TEXT,
            file_size_bytes INTEGER,
            validated INTEGER,
            created_at TEXT
        )
    """)
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    # Check existing columns in company_employees
    cols = [r[1] for r in cur.execute("PRAGMA table_info(company_employees)").fetchall()]
    for eid, name, role, tools, prompt in UPGRADED_ROSTER:
        cur.execute(
            "INSERT OR REPLACE INTO agent_tools_registry (agent_id, tools_json, updated_at) VALUES (?, ?, ?)",
            (eid, json.dumps(tools), now)
        )
        if cols:
            exists = cur.execute("SELECT 1 FROM company_employees WHERE UPPER(id)=?", (eid,)).fetchone()
            if exists:
                if "system_prompt" in cols and "designation" in cols:
                    cur.execute("UPDATE company_employees SET name=?, designation=?, system_prompt=? WHERE UPPER(id)=?", (name, role, prompt, eid))
            else:
                if all(c in cols for c in ("id","name","designation","system_prompt")):
                    cur.execute("INSERT INTO company_employees (id, name, designation, system_prompt) VALUES (?, ?, ?, ?)", (eid, name, role, prompt))
    conn.commit()
    conn.close()

def _record_deliverable(task_id: str, emp: str, tool: str, path: Path, validated: bool):
    conn = get_conn()
    conn.execute(
        "INSERT INTO real_deliverables (task_id, employee, tool_used, file_name, file_path, file_format, file_size_bytes, validated, created_at) VALUES (?,?,?,?,?,?,?,?,?)",
        (task_id, emp, tool, path.name, str(path), path.suffix.lstrip(".").upper(), path.stat().st_size if path.exists() else 0, 1 if validated else 0, datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
    )
    conn.commit()
    conn.close()

# --- REAL TOOLS ---
def tool_create_thumbnail(title: str, subtitle: str = "GAUTAM AI CORP", emp: str = "ARIA"):
    from PIL import Image, ImageDraw, ImageFont
    img = Image.new("RGB", (1280, 720), (10, 18, 38))
    draw = ImageDraw.Draw(img)
    # Gradient-like accent bars
    draw.rectangle([0, 0, 1280, 16], fill=(56, 189, 248))
    draw.rectangle([0, 704, 1280, 720], fill=(168, 85, 247))
    draw.rounded_rectangle([60, 80, 1220, 640], radius=28, fill=(15, 23, 42), outline=(56, 189, 248), width=4)
    try:
        font_lg = ImageFont.truetype("arialbd.ttf", 64)
        font_sm = ImageFont.truetype("arial.ttf", 34)
    except Exception:
        font_lg = ImageFont.load_default()
        font_sm = ImageFont.load_default()
    draw.text((110, 210), (title or "GAUTAM AI CORP")[:36], fill=(248, 250, 252), font=font_lg)
    draw.text((110, 340), (subtitle or "REAL AI GRAPHICS ENGINE")[:55], fill=(56, 189, 248), font=font_sm)
    draw.text((110, 540), f"Designed by {emp} • 1280x720 HD", fill=(148, 163, 184), font=font_sm)
    fname = f"thumb_{datetime.now().strftime('%Y%m%d_%H%M%S')}.png"
    out = WS_DIR / "thumbnails" / fname
    img.save(out, "PNG")
    valid = out.exists() and out.stat().st_size > 2000
    _record_deliverable(f"T-{datetime.now().strftime('%H%M%S')}", emp, "create_thumbnail", out, valid)
    return {"ok": valid, "file": fname, "path": str(out), "rel_path": f"thumbnails/{fname}", "validated": valid}

def tool_generate_pdf(title: str, body: str, emp: str = "FINZO"):
    from reportlab.lib.pagesizes import A4
    from reportlab.pdfgen import canvas
    fname = f"doc_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pdf"
    out = WS_DIR / "documents" / fname
    c = canvas.Canvas(str(out), pagesize=A4)
    c.setFont("Helvetica-Bold", 18)
    c.drawString(50, 790, (title or "Gautam AI Corporation Report")[:70])
    c.setFont("Helvetica", 11)
    y = 750
    for line in (body or "Generated by Gautam AI Corporation Real Document Engine.").splitlines():
        c.drawString(50, y, line[:95])
        y -= 18
        if y < 60:
            c.showPage()
            y = 790
    c.save()
    valid = out.exists() and out.stat().st_size > 500
    _record_deliverable(f"D-{datetime.now().strftime('%H%M%S')}", emp, "generate_pdf", out, valid)
    return {"ok": valid, "file": fname, "path": str(out), "rel_path": f"documents/{fname}", "validated": valid}

def tool_build_website(title: str, tagline: str = "Built by NEON — Gautam AI Corp", emp: str = "NEON"):
    folder = WS_DIR / "websites" / f"site_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
    folder.mkdir(parents=True, exist_ok=True)
    html = f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1.0">
<title>{title}</title>
<style>body{{margin:0;font-family:Segoe UI,sans-serif;background:#070d1f;color:#f8fafc;display:flex;min-height:100vh;align-items:center;justify-content:center;text-align:center}}
.card{{max-width:680px;padding:42px;border-radius:20px;background:#0f172a;border:1px solid #38bdf8;box-shadow:0 20px 60px rgba(0,0,0,.6)}}
h1{{color:#38bdf8;margin-top:0}} .btn{{display:inline-block;margin-top:18px;padding:12px 24px;border-radius:99px;background:#2563eb;color:#fff;text-decoration:none;font-weight:700}}</style>
</head><body><div class="card"><h1>{title}</h1><p>{tagline}</p><a class="btn" href="#contact">Get Started</a></div></body></html>"""
    out = folder / "index.html"
    out.write_text(html, encoding="utf-8")
    valid = out.exists() and "<html" in out.read_text(encoding="utf-8")
    _record_deliverable(f"W-{datetime.now().strftime('%H%M%S')}", emp, "build_website", out, valid)
    return {"ok": valid, "file": out.name, "path": str(out), "rel_path": f"websites/{folder.name}/index.html", "validated": valid}

def tool_generate_sample_video(seconds: int = 5, emp: str = "RYAN"):
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        return {"ok": False, "error": "FFmpeg not installed on system PATH (Real error returned instead of fake TXT)."}
    fname = f"video_{datetime.now().strftime('%Y%m%d_%H%M%S')}.mp4"
    out = WS_DIR / "videos" / fname
    cmd = [ffmpeg, "-y", "-f", "lavfi", "-i", f"color=c=#0f172a:s=1280x720:d={seconds}", "-c:v", "libx264", "-pix_fmt", "yuv420p", str(out)]
    res = subprocess.run(cmd, capture_output=True, text=True)
    valid = res.returncode == 0 and out.exists() and out.stat().st_size > 1000
    _record_deliverable(f"V-{datetime.now().strftime('%H%M%S')}", emp, "generate_sample_video", out, valid)
    return {"ok": valid, "file": fname, "path": str(out), "rel_path": f"videos/{fname}", "validated": valid}

# --- API ENDPOINTS ---
class ModeReq(BaseModel):
    operating_mode: str = "MANUAL"
    monthly_api_budget_inr: float = 1000.0
    emergency_stopped: bool = False

class ToolTaskReq(BaseModel):
    employee: str = "AUTO"
    task_type: str = "thumbnail"
    title: str = "Gautam AI Corporation"
    details: str = ""

@router.get("/api/company/roster")
async def get_upgraded_roster():
    return {
        "ok": True,
        "count": len(UPGRADED_ROSTER),
        "state": _load_state(),
        "employees": [{"id": e[0], "name": e[1], "role": e[2], "tools": e[3]} for e in UPGRADED_ROSTER]
    }

@router.post("/api/company/mode")
async def set_company_mode(req: ModeReq):
    st = _load_state()
    if req.operating_mode.upper() in ("MANUAL", "ASSISTED", "AUTONOMOUS"):
        st["operating_mode"] = req.operating_mode.upper()
    st["monthly_api_budget_inr"] = max(100.0, min(10000.0, float(req.monthly_api_budget_inr)))
    st["emergency_stopped"] = bool(req.emergency_stopped)
    _save_state(st)
    return {"ok": True, "state": st}

@router.post("/api/company/run-tool-task")
async def run_real_tool_task(req: ToolTaskReq):
    st = _load_state()
    if st.get("emergency_stopped"):
        return {"ok": False, "error": "Emergency Stop is active. Resume company first."}
    tt = (req.task_type or "").lower()
    if tt in ("thumbnail", "poster", "image"):
        return tool_create_thumbnail(req.title, req.details or "GAUTAM AI CORP", req.employee if req.employee != "AUTO" else "ARIA")
    if tt in ("pdf", "document", "report"):
        return tool_generate_pdf(req.title, req.details or req.title, req.employee if req.employee != "AUTO" else "FINZO")
    if tt in ("website", "web", "html"):
        return tool_build_website(req.title, req.details or "Built by NEON", req.employee if req.employee != "AUTO" else "NEON")
    if tt in ("video", "mp4"):
        return tool_generate_sample_video(5, req.employee if req.employee != "AUTO" else "RYAN")
    return {"ok": False, "error": f"Unknown tool task_type: {tt}"}

sync_roster_and_brains()