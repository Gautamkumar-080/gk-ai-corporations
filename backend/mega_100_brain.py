import os
import time
import random
from fastapi import APIRouter
from pydantic import BaseModel

router = APIRouter(prefix="/api/mega", tags=["Mega 100 Brain"])

CATALOG_100 = {
    "mind_behavior": [
        "1. Live Mood Engine", "2. Energy & Focus Cycle", "3. Empathy & Anger Detector",
        "4. Humor & Hinglish Context Parser", "5. Adaptive Tone Shifter", "6. Honest Pushback Logic",
        "7. Proactive Boss Check-in", "8. Self-Reflection Loop", "9. Confidence Score Meter",
        "10. Priority Memory Decay", "11. Conflict Resolution Mode", "12. Stress-Calm De-escalator",
        "13. Goal-Aligned Thinking", "14. Curiosity Follow-up Engine", "15. Zero-Fluff Direct Filter",
        "16. Mistake Learning Log", "17. Role-Identity Lock", "18. Context Switch Guard",
        "19. Executive Etiquette Filter", "20. Transparent AI Honesty Guard"
    ],
    "tools_execution": [
        "21. HD Thumbnail Generator", "22. Working HTML Website Builder", "23. PDF Executive Report",
        "24. YouTube 10-Min Script Engine", "25. Viral Reels Hook Generator", "26. SEO Title & Tag Optimizer",
        "27. Business ROI Calculator", "28. Pricing Strategy Optimizer", "29. Competitor Matrix Builder",
        "30. Startup Pitch Deck Outline", "31. Client Invoice Drafter", "32. Contract Risk Checklist",
        "33. Cold Email & DM Writer", "34. WhatsApp Sales Copywriter", "35. 30-Day Content Calendar",
        "36. Hashtag Trend Generator", "37. Code Debugger & Refactor", "38. JSON/API Schema Formatter",
        "39. Company SOP Writer", "40. Landing Page Copy Generator"
    ],
    "api_infra": [
        "41. Gemini 2.5 Flash Primary Engine", "42. Multi-Provider Auto-Fallback", "43. Masked API Key Health Check",
        "44. Live Latency Monitor", "45. Token Budget Guard", "46. Rate-Limit Protection",
        "47. Webhook Auto-Healer", "48. Duplicate Update Filter", "49. Async Non-Blocking Queue",
        "50. Long-Message Auto-Splitter", "51. Persistent JSON Memory Vault", "52. Auto-Snapshot Backup",
        "53. Cache-Buster Auto-Deploy", "54. Cross-Origin Bridge V3", "55. FastAPI Dynamic Router",
        "56. Safe Error Self-Reporter", "57. Owner Chat-ID Security Lock", "58. File Upload Retry Guard",
        "59. Cloud-Local Sync Ready", "60. 24x7 Render Keep-Alive Ready"
    ],
    "director_team": [
        "61. Director Aarav Full Authority", "62. Smart Auto-Delegation", "63. Live Task Progress Bar",
        "64. Real-Time Task Timer", "65. Emergency Task Kill Switch", "66. Director Quality Review (1-10)",
        "67. Live Boardroom Meeting", "68. Daily Team Standup", "69. Company Health Audit",
        "70. Executive Decision Matrix", "71. Company Goals Tracker", "72. KPI Performance Scorecard",
        "73. Bottleneck Auto-Detector", "74. Employee XP & Rank System", "75. 19-Employee Dynamic Roster",
        "76. Auto Step-In Role Routing", "77. CEO Personal Notes Vault", "78. Company-Wide Broadcast",
        "79. Spend & Publish Approval Gate", "80. Weekly CEO Briefing"
    ],
    "hq_3d_visuals": [
        "81. VIP Twin Glass Cabins", "82. CEO Gautam 3D Animated Avatar", "83. Director Aarav 3D Avatar",
        "84. Triple Curved Live Monitors", "85. Dual CEO Ultra-Wide Screens", "86. Holographic Growth Ring",
        "87. Director-to-Wing Data Pulses", "88. Golden Live Reporting Beam", "89. CEO Cabin Camera Teleport",
        "90. Director Cabin Camera Teleport", "91. Full HQ Overview Camera", "92. Auto-Management Toggle",
        "93. Live Director Toast Reports", "94. Floating Nameplate Banners", "95. Mega 100 Brain HUD Drawer",
        "96. Live Employee Mood Badges", "97. 1-Click In-HQ Tool Runner", "98. Live API Key Status Pill",
        "99. Auto-Refresh Laptop Launcher", "100. 4-Wing Unified Command Sync"
    ]
}

EMPLOYEE_MINDS = [
    {"name": "Aarav", "role": "Company Director", "mood": "Strategic & Sharp", "energy": 96, "xp": 1450},
    {"name": "Neon", "role": "Lead Developer", "mood": "Deep Coding Flow", "energy": 92, "xp": 1320},
    {"name": "Aria", "role": "Creative Director", "mood": "Inspired", "energy": 90, "xp": 1180},
    {"name": "Priya", "role": "HR Manager", "mood": "Supportive & Alert", "energy": 94, "xp": 1120},
    {"name": "Finzo", "role": "Finance Head", "mood": "Analytical", "energy": 91, "xp": 1090},
    {"name": "Alex", "role": "Operations Head", "mood": "Execution Mode", "energy": 95, "xp": 1240},
    {"name": "Sophia", "role": "Content & Strategy", "mood": "Creative Flow", "energy": 89, "xp": 1050},
    {"name": "Atlas", "role": "Research Specialist", "mood": "Investigating", "energy": 93, "xp": 1110},
    {"name": "Jarvis", "role": "Personal Assistant", "mood": "Ready 24x7", "energy": 98, "xp": 1290}
]

class ToolReq(BaseModel):
    tool: str
    prompt: str

@router.get("/catalog")
def get_catalog():
    total = sum(len(v) for v in CATALOG_100.values())
    return {"version": "5.0 ULTIMATE", "total_features": total, "categories": CATALOG_100}

@router.get("/mind")
def get_mind_status():
    for e in EMPLOYEE_MINDS:
        e["energy"] = max(82, min(99, e["energy"] + random.randint(-1, 1)))
    return {"timestamp": time.strftime("%H:%M:%S"), "team_minds": EMPLOYEE_MINDS}

@router.get("/keys")
def get_keys_health():
    def _chk(env_name):
        val = os.getenv(env_name, "").strip()
        return {"configured": bool(val), "preview": (val[:6] + "..." + val[-3:]) if len(val) > 10 else ("SET" if val else "MISSING")}
    return {
        "GEMINI_API_KEY": _chk("GEMINI_API_KEY"),
        "TELEGRAM_BOT_TOKEN": _chk("TELEGRAM_BOT_TOKEN"),
        "SENSENOVA_API_KEY": _chk("SENSENOVA_API_KEY"),
        "OPENAI_API_KEY": _chk("OPENAI_API_KEY")
    }

@router.post("/tool")
def run_quick_tool(req: ToolReq):
    import requests as _req
    ollama_url = os.getenv("OLLAMA_URL", "http://127.0.0.1:11434").rstrip("/")
    ollama_model = os.getenv("OLLAMA_MODEL", "gemma3:4b").strip()
    prompt = f"Tool: {req.tool}\nUser Input: {req.prompt}\nGive a crisp, ready-to-use output in Hindi/Hinglish with zero fluff."
    try:
        r = _req.post(
            f"{ollama_url}/api/chat",
            json={"model": ollama_model, "messages": [{"role": "user", "content": prompt}], "stream": False},
            timeout=90
        )
        if r.status_code == 200:
            txt = (r.json().get("message", {}).get("content") or "").strip()
            if txt:
                return {"ok": True, "engine": f"Ollama ({ollama_model})", "tool": req.tool, "result": txt}
    except Exception as oe:
        print("Mega tool Ollama error:", oe)
    return {"ok": False, "result": f"Ollama ({ollama_url}) offline hai. Laptop par Ollama chalu karein."}
