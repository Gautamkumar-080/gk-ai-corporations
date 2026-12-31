import employee_brain_router as _brain
# -*- coding: utf-8 -*-
import json, re
from datetime import datetime
from pathlib import Path
from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel
from database import get_conn

router = APIRouter()
ROOT_DIR = Path(__file__).parent.parent

DEFAULT_PRESETS = {
    "ALEX": {
        "zone": "Executive",
        "tasks": [
            "सभी 4 डिपार्टमेंट की आज की प्रोग्रेस समरी और प्रायोरिटी लिस्ट बनाओ",
            "कंपनी के अगले 7 दिन का ग्रोथ और रेवेन्यू रोडमैप तैयार करो",
            "पेंडिंग क्लाइंट्स के लिए व्हाट्सऐप फॉलो-अप मैसेज ड्राफ्ट करो"
        ],
        "skills": [
            {"name": "Team Coordination", "level": 3, "source": "core"},
            {"name": "Business Strategy", "level": 3, "source": "core"},
            {"name": "CEO Briefing", "level": 2, "source": "core"}
        ]
    },
    "JARVIS": {
        "zone": "Executive",
        "tasks": [
            "आज के ज़रूरी टास्क और टाइम-ब्लॉक शेड्यूल तैयार करो",
            "लैपटॉप के Downloads और Workspace की ज़रूरी फाइलों का स्टेटस नोट बनाओ"
        ],
        "skills": [
            {"name": "Daily Scheduling", "level": 3, "source": "core"},
            {"name": "Fast Research", "level": 2, "source": "core"}
        ]
    },
    "SOPHIA": {
        "zone": "Executive",
        "tasks": [
            "सभी 19 एम्प्लॉई के परफॉर्मेंस और स्किल गैप की रिपोर्ट तैयार करो",
            "नई टीम ट्रेनिंग और डेली डिसिप्लिन चेकलिस्ट बनाओ"
        ],
        "skills": [
            {"name": "HR Management", "level": 3, "source": "core"},
            {"name": "Skill Coaching", "level": 2, "source": "core"}
        ]
    },
    "VICTOR": {
        "zone": "Executive",
        "tasks": [
            "ऑफिस वर्कफ्लो की रुकावटें ढूंढकर ऑटोमेशन प्लान बनाओ",
            "डेली ऑपरेशंस SOP चेकलिस्ट अपडेट करो"
        ],
        "skills": [
            {"name": "Operations SOP", "level": 3, "source": "core"},
            {"name": "Workflow Automation", "level": 2, "source": "core"}
        ]
    },
    "ETHAN": {
        "zone": "Executive",
        "tasks": [
            "KaamNear और Gautam AI Corp के माइलस्टोन ट्रैकर का अपडेट बनाओ",
            "इस हफ्ते की डेडलाइन और रिस्क रिपोर्ट तैयार करो"
        ],
        "skills": [
            {"name": "Project Tracking", "level": 3, "source": "core"},
            {"name": "Sprint Planning", "level": 2, "source": "core"}
        ]
    },
    "NEON": {
        "zone": "Tech",
        "tasks": [
            "FastAPI और React ऐप की स्पीड व एरर हैंडलिंग सुधारने का कोड प्लान लिखो",
            "नए फीचर के लिए क्लीन API एंडपॉइंट और डेटाबेस स्कीमा ड्राफ्ट करो"
        ],
        "skills": [
            {"name": "Python FastAPI", "level": 4, "source": "core"},
            {"name": "React & Tailwind", "level": 3, "source": "core"},
            {"name": "Debugging", "level": 3, "source": "core"}
        ]
    },
    "LUCAS": {
        "zone": "Tech",
        "tasks": [
            "Android APK/AAB बिल्ड और Play Store क्लोज़्ड टेस्टिंग चेकलिस्ट बनाओ",
            "मोबाइल ऐप की परफॉर्मेंस और क्रैश-फ्री टिप्स तैयार करो"
        ],
        "skills": [
            {"name": "Android APK/AAB", "level": 3, "source": "core"},
            {"name": "Mobile UI Perf", "level": 2, "source": "core"}
        ]
    },
    "ARIA": {
        "zone": "Tech",
        "tasks": [
            "डार्क-मोड ग्लास UI के लिए कलर पैलेट और लेआउट गाइड बनाओ",
            "यूज़र एक्सपीरियंस सुधारने के 5 हाई-इम्पैक्ट UI बदलाव सुझाओ"
        ],
        "skills": [
            {"name": "UI/UX Systems", "level": 3, "source": "core"},
            {"name": "Dark Mode Design", "level": 3, "source": "core"}
        ]
    },
    "SENTINEL": {
        "zone": "Tech",
        "tasks": [
            "सभी लाइव API रूट्स और बटन के लिए QA टेस्ट केस लिस्ट बनाओ",
            "बग रिपोर्ट टेम्पलेट और एज-केस चेकलिस्ट तैयार करो"
        ],
        "skills": [
            {"name": "Automated QA", "level": 3, "source": "core"},
            {"name": "Bug Hunting", "level": 2, "source": "core"}
        ]
    },
    "CYRUS": {
        "zone": "Tech",
        "tasks": [
            "API Keys, OAuth JSON और WaAPI टोकन सुरक्षा ऑडिट चेकलिस्ट बनाओ",
            "बैकएंड सिक्योरिटी और रेट-लिमिटिंग सुझाव लिखो"
        ],
        "skills": [
            {"name": "API Security", "level": 3, "source": "core"},
            {"name": "Secrets Audit", "level": 3, "source": "core"}
        ]
    },
    "VISION": {
        "zone": "Creative",
        "tasks": [
            "नए DJ Remix वीडियो के लिए 3 क्लिकी हिंदी टाइटल, डिस्क्रिप्शन और 15 SEO टैग्स लिखो",
            "यूट्यूब शॉर्ट्स के लिए पहले 5 सेकंड का वायरल हुक स्क्रिप्ट बनाओ"
        ],
        "skills": [
            {"name": "YouTube SEO", "level": 4, "source": "core"},
            {"name": "Viral Hooks", "level": 3, "source": "core"},
            {"name": "Retention Analysis", "level": 2, "source": "core"}
        ]
    },
    "PIXEL": {
        "zone": "Creative",
        "tasks": [
            "हाई-CTR यूट्यूब थंबनेल के 3 विजुअल कॉन्सेप्ट और हिंदी टेक्स्ट आइडिया लिखो",
            "ब्रांड पोस्टर और सोशल मीडिया बैनर के लिए डिज़ाइन ब्रीफ तैयार करो"
        ],
        "skills": [
            {"name": "Thumbnail Design", "level": 3, "source": "core"},
            {"name": "Brand Visuals", "level": 3, "source": "core"}
        ]
    },
    "RYAN": {
        "zone": "Creative",
        "tasks": [
            "30 सेकंड के हाई-रिटेंशन रील के लिए कट, बीट-ड्रॉप और टेक्स्ट पॉपअप टाइमलाइन बनाओ",
            "लॉन्ग वीडियो से 3 वायरल शॉर्ट्स निकालने की एडिटिंग गाइड लिखो"
        ],
        "skills": [
            {"name": "Reel Pacing", "level": 3, "source": "core"},
            {"name": "Beat Sync Editing", "level": 3, "source": "core"}
        ]
    },
    "ATLAS": {
        "zone": "Creative",
        "tasks": [
            "भारत में अभी ट्रेंड कर रहे टॉप 5 कंटेंट निश और कीवर्ड्स की रिसर्च करो",
            "कॉम्पिटिटर चैनल्स की ग्रोथ स्ट्रैटेजी का शॉर्ट एनालिसिस बनाओ"
        ],
        "skills": [
            {"name": "Trend Research", "level": 3, "source": "core"},
            {"name": "Competitor Analysis", "level": 2, "source": "core"}
        ]
    },
    "NOVA": {
        "zone": "Business",
        "tasks": [
            "इंस्टाग्राम रील के लिए 3 सेव-योग्य हिंग्लिश कैप्शन और हैशटैग सेट बनाओ",
            "Gautam.Dev के लिए कम बजट वाला इंस्टाग्राम प्रमोशन प्लान लिखो"
        ],
        "skills": [
            {"name": "Instagram Growth", "level": 3, "source": "core"},
            {"name": "Ad Copywriting", "level": 3, "source": "core"}
        ]
    },
    "REX": {
        "zone": "Business",
        "tasks": [
            "वेब और ऐप डेवलपमेंट क्लाइंट्स के लिए शॉर्ट व्हाट्सऐप पिच ड्राफ्ट करो",
            "लीड कन्वर्जन बढ़ाने के लिए 3 फॉलो-अप मैसेज सीक्वेंस बनाओ"
        ],
        "skills": [
            {"name": "Client Pitching", "level": 3, "source": "core"},
            {"name": "Sales Closing", "level": 2, "source": "core"}
        ]
    },
    "LEO": {
        "zone": "Business",
        "tasks": [
            "लोकल बिज़नेस पार्टनरशिप और नए रेवेन्यू आइडियाज की लिस्ट बनाओ",
            "क्लाइंट रिटेंशन और रेफरल ऑफर प्लान तैयार करो"
        ],
        "skills": [
            {"name": "B2B Partnerships", "level": 3, "source": "core"},
            {"name": "Lead Generation", "level": 2, "source": "core"}
        ]
    },
    "EMMA": {
        "zone": "Business",
        "tasks": [
            "कस्टमर सपोर्ट के टॉप 5 सवालों के लिए फ्रेंडली हिंदी-इंग्लिश रिप्लाई टेम्पलेट्स बनाओ",
            "फीडबैक कलेक्शन मैसेज ड्राफ्ट तैयार करो"
        ],
        "skills": [
            {"name": "Customer Support", "level": 3, "source": "core"},
            {"name": "WhatsApp Etiquette", "level": 2, "source": "core"}
        ]
    },
    "FINZO": {
        "zone": "Business",
        "tasks": [
            "मंथली API बजट और कॉस्ट-सेविंग ऑडिट नोट तैयार करो",
            "फ्रीलांस प्रोजेक्ट प्राइसिंग और प्रॉफिट मार्जिन कैलकुलेशन गाइड लिखो"
        ],
        "skills": [
            {"name": "Budget Control", "level": 3, "source": "core"},
            {"name": "ROI Analytics", "level": 3, "source": "core"}
        ]
    }
}

def _dept_to_zone(dept: str) -> str:
    d = (dept or "").lower()
    if "exec" in d: return "Executive"
    if "tech" in d: return "Tech"
    if "creat" in d: return "Creative"
    return "Business"

def _zone_to_channel(zone: str, emp_id: str) -> str:
    if emp_id == "VISION": return "YouTube"
    if emp_id == "NOVA": return "Instagram"
    if emp_id in ("ALEX", "EMMA", "REX"): return "WhatsApp"
    if zone == "Tech": return "Tech/Code"
    if zone == "Creative": return "Creative"
    if zone == "Business": return "Business"
    return "HQ Ops"

def _infer_auto_skill(command_text: str, zone: str) -> str:
    low = (command_text or "").lower()
    rules = [
        (["youtube", "yt", "video", "title", "tag", "seo", "thumbnail", "shorts"], "YouTube Growth Mastery"),
        (["instagram", "insta", "reel", "caption", "hashtag", "ad"], "Instagram Viral Marketing"),
        (["whatsapp", "waapi", "broadcast", "message", "reply"], "WhatsApp Automation"),
        (["code", "python", "react", "api", "html", "bug", "fix", "android", "apk"], "Full-Stack Engineering"),
        (["design", "logo", "poster", "ui", "ux", "color"], "Visual Design Craft"),
        (["sales", "client", "pitch", "lead", "deal", "price"], "Client Conversion"),
        (["budget", "finance", "cost", "profit", "roi", "tax"], "Financial Optimization"),
        (["research", "trend", "competitor", "audit", "plan", "strategy"], "Strategic Analysis")
    ]
    for kws, skill_name in rules:
        if any(k in low for k in kws):
            return skill_name
    fallback = {
        "Executive": "Executive Leadership",
        "Tech": "Systems Architecture",
        "Creative": "Content Direction",
        "Business": "Growth Execution"
    }
    return fallback.get(zone, "AI Task Execution")

def _init_hq_tables():
    conn = get_conn()
    conn.execute("""
        CREATE TABLE IF NOT EXISTS hq_approvals (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            agent_id TEXT,
            agent_name TEXT,
            channel TEXT,
            title TEXT,
            draft_text TEXT,
            grade TEXT,
            score INTEGER,
            status TEXT DEFAULT 'PENDING',
            created_at TEXT
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS hq_audits (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            category TEXT,
            title TEXT,
            impact TEXT,
            points INTEGER DEFAULT 8,
            fixed INTEGER DEFAULT 0
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS hq_campaigns (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT,
            platform TEXT,
            owner TEXT,
            goal TEXT,
            status TEXT DEFAULT 'ACTIVE',
            progress INTEGER DEFAULT 40,
            created_at TEXT
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS hq_agent_profiles (
            agent_id TEXT PRIMARY KEY,
            zone TEXT,
            level INTEGER DEFAULT 1,
            xp INTEGER DEFAULT 0,
            tasks_done INTEGER DEFAULT 0,
            preset_tasks_json TEXT,
            skills_json TEXT,
            last_output TEXT DEFAULT '',
            updated_at TEXT
        )
    """)
    conn.commit()

    # Seed Audits if empty
    if conn.execute("SELECT COUNT(*) FROM hq_audits").fetchone()[0] == 0:
        conn.executemany(
            "INSERT INTO hq_audits (category, title, impact, points, fixed) VALUES (?, ?, ?, ?, ?)",
            [
                ("YouTube", "वीडियो के पहले 15 सेकंड में हुक और टेक्स्ट कैप्शन जोड़ें", "High", 12, 0),
                ("YouTube", "टॉप 5 वीडियो के थंबनेल में हाई-कॉन्ट्रास्ट हिंदी टाइटल लगाएं", "High", 10, 0),
                ("YouTube", "डिस्क्रिप्शन में प्लेलिस्ट और सब्सक्राइब लिंक फिक्स करें", "Medium", 6, 1),
                ("Instagram", "रील्स में सेव करने लायक चेकलिस्ट स्लाइड्स जोड़ें", "High", 10, 0),
                ("WhatsApp", "WaAPI इंस्टेंस और ऑटो-रिप्लाई टेम्पलेट्स वेरिफाई करें", "Medium", 8, 1),
                ("SEO", "टॉप कीवर्ड्स और हैशटैग्स को लोकल ऑडियंस के लिए अपडेट करें", "Medium", 7, 0)
            ]
        )

    # Seed Campaigns if empty
    if conn.execute("SELECT COUNT(*) FROM hq_campaigns").fetchone()[0] == 0:
        now = datetime.now().strftime("%d-%b %I:%M %p")
        conn.executemany(
            "INSERT INTO hq_campaigns (name, platform, owner, goal, status, progress, created_at) VALUES (?, ?, ?, ?, ?, ?, ?)",
            [
                ("YouTube Viral Remix Push", "YouTube", "Aryan (YouTube Manager)", "4x Views & High Retention", "ACTIVE", 65, now),
                ("Instagram Reels Growth Sprint", "Instagram", "Neha (Marketing Manager)", "10x Saves & Shares", "ACTIVE", 45, now),
                ("WhatsApp Broadcast Funnel", "WhatsApp", "Arjun (Managing Director)", "Direct Lead Follow-ups", "DRAFT", 30, now)
            ]
        )

    # Ensure all company_employees have an hq_agent_profiles row
    emps = conn.execute("SELECT id, name, designation, department FROM company_employees").fetchall()
    now = datetime.now().strftime("%d-%b %I:%M %p")
    for e in emps:
        eid = e["id"]
        exists = conn.execute("SELECT agent_id FROM hq_agent_profiles WHERE agent_id=?", (eid,)).fetchone()
        if not exists:
            preset = DEFAULT_PRESETS.get(eid)
            zone = preset["zone"] if preset else _dept_to_zone(e["department"])
            tasks = preset["tasks"] if preset else [
                f"{e['designation']} से जुड़ा आज का मुख्य प्लान तैयार करो",
                f"{e['department']} के लिए 3 नए सुधार के आइडिया लिखो"
            ]
            skills = preset["skills"] if preset else [
                {"name": e["designation"], "level": 2, "source": "core"},
                {"name": "AI Productivity", "level": 2, "source": "core"}
            ]
            conn.execute(
                """INSERT INTO hq_agent_profiles
                   (agent_id, zone, level, xp, tasks_done, preset_tasks_json, skills_json, last_output, updated_at)
                   VALUES (?, ?, 1, 20, 0, ?, ?, ?, ?)""",
                (eid, zone, json.dumps(tasks, ensure_ascii=False), json.dumps(skills, ensure_ascii=False),
                 f"{e['name']} अपने {zone} ज़ोन में तैयार हैं। कोई भी प्री-सेट काम या नया कमांड दें।", now)
            )

    conn.commit()
    conn.close()

_init_hq_tables()

class ApprovalActionReq(BaseModel):
    status: str

class CampaignAddReq(BaseModel):
    name: str
    platform: str = "YouTube"
    owner: str = "Aryan (YouTube Manager)"
    goal: str = ""

class RunAgentReq(BaseModel):
    agent_id: str = "ALL"
    zone: str = ""
    topic: str = "YouTube growth, Instagram reels aur business automation"

class AgentCommandReq(BaseModel):
    command: str

class AgentTasksReq(BaseModel):
    tasks: list[str]

class TeachSkillReq(BaseModel):
    skill_name: str
    action: str = "teach"  # teach | upgrade

def _calc_grade(score: int) -> str:
    if score >= 90: return "A"
    if score >= 82: return "A-"
    if score >= 75: return "B+"
    if score >= 68: return "B"
    if score >= 58: return "C"
    return "D"

def _award_xp_and_skill(conn, agent_id: str, zone: str, command_text: str, output_text: str):
    row = conn.execute("SELECT * FROM hq_agent_profiles WHERE agent_id=?", (agent_id,)).fetchone()
    if not row:
        return {"xp_gained": 0, "leveled_up": False, "new_level": 1, "skill_event": ""}

    old_level = int(row["level"] or 1)
    xp = int(row["xp"] or 0) + 40
    tasks_done = int(row["tasks_done"] or 0) + 1
    new_level = old_level
    leveled_up = False
    while xp >= 100:
        xp -= 100
        new_level += 1
        leveled_up = True

    try:
        skills = json.loads(row["skills_json"] or "[]")
    except Exception:
        skills = []

    auto_skill = _infer_auto_skill(command_text, zone)
    found = None
    for sk in skills:
        if sk.get("name", "").lower() == auto_skill.lower():
            found = sk
            break

    if found:
        found["level"] = min(10, int(found.get("level", 1)) + 1)
        skill_event = f"Skill Upgraded: {found['name']} -> Lv.{found['level']}"
    else:
        skills.append({"name": auto_skill, "level": 1, "source": "auto"})
        skill_event = f"New Auto-Skill Unlocked: {auto_skill} (Lv.1)"

    now = datetime.now().strftime("%d-%b %I:%M %p")
    conn.execute(
        """UPDATE hq_agent_profiles
           SET level=?, xp=?, tasks_done=?, skills_json=?, last_output=?, updated_at=?
           WHERE agent_id=?""",
        (new_level, xp, tasks_done, json.dumps(skills, ensure_ascii=False), output_text[:600], now, agent_id)
    )
    return {
        "xp_gained": 40,
        "leveled_up": leveled_up,
        "new_level": new_level,
        "skill_event": skill_event
    }

@router.get("/office3d")
def serve_office3d_page():
    f = ROOT_DIR / "frontend" / "office3d.html"
    if not f.exists():
        raise HTTPException(404, "office3d.html nahi mila")
    return FileResponse(str(f))

@router.get("/api/hq/state")
def hq_get_state():
    _init_hq_tables()
    conn = get_conn()
    approvals = [dict(r) for r in conn.execute("SELECT * FROM hq_approvals ORDER BY id DESC LIMIT 40").fetchall()]
    audits = [dict(r) for r in conn.execute("SELECT * FROM hq_audits ORDER BY id ASC").fetchall()]
    campaigns = [dict(r) for r in conn.execute("SELECT * FROM hq_campaigns ORDER BY id DESC").fetchall()]

    emp_rows = conn.execute("SELECT * FROM company_employees").fetchall()
    prof_rows = {r["agent_id"]: dict(r) for r in conn.execute("SELECT * FROM hq_agent_profiles").fetchall()}
    conn.close()

    zone_order = {"Executive": 1, "Tech": 2, "Creative": 3, "Business": 4}
    agents = []
    for e in emp_rows:
        ed = dict(e)
        pr = prof_rows.get(ed["id"], {})
        try:
            preset_tasks = json.loads(pr.get("preset_tasks_json") or "[]")
        except Exception:
            preset_tasks = []
        try:
            skills = json.loads(pr.get("skills_json") or "[]")
        except Exception:
            skills = []
        zone = pr.get("zone") or _dept_to_zone(ed.get("department", ""))
        agents.append({
            "id": ed["id"],
            "name": ed["name"],
            "designation": ed["designation"],
            "department": ed["department"],
            "education": ed.get("education", ""),
            "shift_timing": ed.get("shift_timing", "24x7"),
            "salary_inr": ed.get("salary_inr", "API Share"),
            "voice": ed.get("voice", "hi-IN-MadhurNeural"),
            "does_work": ed.get("does_work", ""),
            "does_not_work": ed.get("does_not_work", ""),
            "zone": zone,
            "level": int(pr.get("level", 1)),
            "xp": int(pr.get("xp", 0)),
            "tasks_done": int(pr.get("tasks_done", 0)),
            "preset_tasks": preset_tasks,
            "skills": skills,
            "last_output": pr.get("last_output", ""),
            "updated_at": pr.get("updated_at", "")
        })

    agents.sort(key=lambda a: (zone_order.get(a["zone"], 9), -a["level"], a["name"]))

    total_pts = sum(a["points"] for a in audits) or 1
    earned_pts = sum(a["points"] for a in audits if a["fixed"])
    audit_score = min(100, 52 + round((earned_pts / total_pts) * 48))

    return {
        "auto_send_locked": True,
        "audit_score": audit_score,
        "audit_grade": _calc_grade(audit_score),
        "pending_count": sum(1 for x in approvals if x["status"] == "PENDING"),
        "approved_count": sum(1 for x in approvals if x["status"] == "APPROVED"),
        "agents": agents,
        "approvals": approvals,
        "audits": audits,
        "campaigns": campaigns
    }

@router.post("/api/hq/agent/{agent_id}/tasks")
def hq_update_agent_tasks(agent_id: str, req: AgentTasksReq):
    _init_hq_tables()
    clean_tasks = [t.strip() for t in req.tasks if t and t.strip()][:12]
    conn = get_conn()
    conn.execute(
        "UPDATE hq_agent_profiles SET preset_tasks_json=?, updated_at=? WHERE agent_id=?",
        (json.dumps(clean_tasks, ensure_ascii=False), datetime.now().strftime("%d-%b %I:%M %p"), agent_id)
    )
    conn.commit()
    conn.close()
    return hq_get_state()

@router.post("/api/hq/agent/{agent_id}/skill")
def hq_teach_or_upgrade_skill(agent_id: str, req: TeachSkillReq):
    _init_hq_tables()
    sname = req.skill_name.strip()
    if not sname:
        raise HTTPException(400, "Skill ka naam likhein")
    conn = get_conn()
    row = conn.execute("SELECT level, xp, skills_json FROM hq_agent_profiles WHERE agent_id=?", (agent_id,)).fetchone()
    if not row:
        conn.close()
        raise HTTPException(404, "Agent nahi mila")
    try:
        skills = json.loads(row["skills_json"] or "[]")
    except Exception:
        skills = []

    found = None
    for sk in skills:
        if sk.get("name", "").lower() == sname.lower():
            found = sk
            break

    if found:
        found["level"] = min(10, int(found.get("level", 1)) + 1)
        msg = f"{found['name']} upgraded to Lv.{found['level']}!"
    else:
        skills.append({"name": sname, "level": 1, "source": "taught"})
        msg = f"New skill taught: {sname} (Lv.1)!"

    xp = int(row["xp"] or 0) + 25
    lvl = int(row["level"] or 1)
    while xp >= 100:
        xp -= 100
        lvl += 1

    conn.execute(
        "UPDATE hq_agent_profiles SET level=?, xp=?, skills_json=?, updated_at=? WHERE agent_id=?",
        (lvl, xp, json.dumps(skills, ensure_ascii=False), datetime.now().strftime("%d-%b %I:%M %p"), agent_id)
    )
    conn.commit()
    conn.close()
    st = hq_get_state()
    st["message"] = msg
    return st

@router.post("/api/hq/agent/{agent_id}/command")
async def hq_run_agent_command(agent_id: str, req: AgentCommandReq):
    from ai_engine import generate_agent_reply
    _init_hq_tables()
    cmd = req.command.strip()
    if not cmd:
        raise HTTPException(400, "Command khali nahi ho sakta")

    conn = get_conn()
    emp = conn.execute("SELECT * FROM company_employees WHERE id=?", (agent_id,)).fetchone()
    prof = conn.execute("SELECT * FROM hq_agent_profiles WHERE agent_id=?", (agent_id,)).fetchone()
    if not emp or not prof:
        conn.close()
        raise HTTPException(404, "Employee nahi mila")

    try:
        skills = json.loads(prof["skills_json"] or "[]")
    except Exception:
        skills = []
    skill_str = ", ".join([f"{s['name']} (Lv.{s['level']})" for s in skills[:10]])

    zone = prof["zone"] or _dept_to_zone(emp["department"])
    chan = _zone_to_channel(zone, agent_id)
    brain_ctx = _brain.build_brain_context_prompt(agent_id, emp["name"], emp["designation"])
    sys_p = (emp["system_prompt"] or f"You are {emp['name']}.") + f"\n\nYOUR LEARNED SKILLS: {skill_str}.\n{brain_ctx}\nUse your learned skills & memory to deliver sharp output in Hinglish/Hindi (3-5 concise lines)."

    try:
        reply, prov, _ = await generate_agent_reply(agent_id, sys_p, [], cmd, voice_mode=False)
        if prov == "offline" or "dikkat" in reply.lower():
            raise RuntimeError("offline")
        output = reply
    except Exception:
        output = f"[{emp['name']} · {zone} Draft]\nCommand: {cmd}\n1) आपके निर्देश के अनुसार मुख्य एक्शन पॉइंट्स तैयार हैं।\n2) अगले स्टेप के लिए Approvals टैब में चेक करके Approve करें।"

    now = datetime.now().strftime("%d-%b %I:%M %p")
    score = min(98, 84 + int(prof["level"] or 1) * 2)
    conn.execute(
        """INSERT INTO hq_approvals (agent_id, agent_name, channel, title, draft_text, grade, score, status, created_at)
           VALUES (?, ?, ?, ?, ?, ?, ?, 'PENDING', ?)""",
        (agent_id, emp["name"], chan, cmd[:75], output, _calc_grade(score), score, now)
    )
    saved_fname = _brain.save_agent_work_file(agent_id, cmd, output, emp["name"], emp["designation"])
    prog = _award_xp_and_skill(conn, agent_id, zone, cmd, output)
    prog["saved_file"] = saved_fname
    conn.commit()
    conn.close()

    st = hq_get_state()
    st["command_result"] = {
        "agent_id": agent_id,
        "output": output,
        **prog
    }
    return st

@router.post("/api/hq/audits/{audit_id}/toggle")
def hq_toggle_audit(audit_id: int):
    conn = get_conn()
    row = conn.execute("SELECT fixed FROM hq_audits WHERE id=?", (audit_id,)).fetchone()
    if not row:
        conn.close()
        raise HTTPException(404, "Audit item nahi mila")
    conn.execute("UPDATE hq_audits SET fixed=? WHERE id=?", (0 if row["fixed"] else 1, audit_id))
    conn.commit()
    conn.close()
    return hq_get_state()

@router.post("/api/hq/approvals/{item_id}/action")
def hq_approval_action(item_id: int, req: ApprovalActionReq):
    st = req.status.upper()
    if st not in ("APPROVED", "HELD", "PENDING"):
        raise HTTPException(400, "Invalid status")
    conn = get_conn()
    conn.execute("UPDATE hq_approvals SET status=? WHERE id=?", (st, item_id))
    conn.commit()
    conn.close()
    return hq_get_state()

@router.post("/api/hq/campaigns/add")
def hq_add_campaign(req: CampaignAddReq):
    if not req.name.strip():
        raise HTTPException(400, "Campaign name zaroori hai")
    conn = get_conn()
    conn.execute(
        "INSERT INTO hq_campaigns (name, platform, owner, goal, status, progress, created_at) VALUES (?, ?, ?, ?, 'ACTIVE', 25, ?)",
        (req.name.strip(), req.platform.strip(), req.owner.strip(), req.goal.strip(), datetime.now().strftime("%d-%b %I:%M %p"))
    )
    conn.commit()
    conn.close()
    return hq_get_state()

@router.post("/api/hq/run-all")
async def hq_run_all(req: RunAgentReq):
    from ai_engine import generate_agent_reply
    _init_hq_tables()
    conn = get_conn()
    emps = [dict(r) for r in conn.execute("SELECT * FROM company_employees").fetchall()]
    profs = {r["agent_id"]: dict(r) for r in conn.execute("SELECT * FROM hq_agent_profiles").fetchall()}

    if req.agent_id and req.agent_id != "ALL":
        targets = [e for e in emps if e["id"] == req.agent_id]
    elif req.zone and req.zone != "ALL":
        targets = [e for e in emps if (profs.get(e["id"], {}).get("zone") == req.zone)]
    else:
        # Run 1 top lead from each zone (or up to 6) for fast execution
        lead_ids = ["ALEX", "NEON", "VISION", "NOVA", "FINZO", "SOPHIA"]
        targets = [e for e in emps if e["id"] in lead_ids] or emps[:6]

    now = datetime.now().strftime("%d-%b %I:%M %p")
    created = 0

    for e in targets:
        aid = e["id"]
        pr = profs.get(aid, {})
        zone = pr.get("zone") or _dept_to_zone(e["department"])
        chan = _zone_to_channel(zone, aid)
        try:
            ptasks = json.loads(pr.get("preset_tasks_json") or "[]")
        except Exception:
            ptasks = []
        task_prompt = ptasks[0] if ptasks else req.topic
        try:
            skills = json.loads(pr.get("skills_json") or "[]")
        except Exception:
            skills = []
        skill_str = ", ".join([f"{s['name']} (Lv.{s['level']})" for s in skills[:8]])
        sys_p = (e.get("system_prompt") or f"You are {e['name']}.") + f"\nSkills: {skill_str}. Reply in 3 crisp lines."

        try:
            reply, prov, _ = await generate_agent_reply(aid, sys_p, [], task_prompt, voice_mode=False)
            if prov == "offline" or "dikkat" in reply.lower():
                raise RuntimeError("offline")
            draft = reply
        except Exception:
            draft = f"[{chan} Auto-Draft]\nTask: {task_prompt}\n1) हाई-इम्पैक्ट एक्शन प्लान तैयार है।\n2) Approvals टैब में रिव्यू करके Approve करें।"

        score = min(98, 85 + int(pr.get("level", 1)) * 2)
        conn.execute(
            """INSERT INTO hq_approvals (agent_id, agent_name, channel, title, draft_text, grade, score, status, created_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, 'PENDING', ?)""",
            (aid, e["name"], chan, task_prompt[:75], draft, _calc_grade(score), score, now)
        )
        _award_xp_and_skill(conn, aid, zone, task_prompt, draft)
        created += 1

    conn.commit()
    conn.close()
    st = hq_get_state()
    st["created"] = created
    return st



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

    brain_ctx = _brain.build_brain_context_prompt(agent_id, emp["name"], emp["designation"])
    human_prompt = (
        f"{brain_ctx}\n\n" +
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
    _brain.append_agent_memory(agent_id, f"CEO asked: {msg[:60]} | Replied: {reply[:70]}", emp["name"], emp["designation"])

    return {
        "reply": reply,
        "provider": prov,
        "cost_inr": cost,
        "voice": emp["voice"] or "hi-IN-MadhurNeural",
        "agent_name": emp["name"]
    }
