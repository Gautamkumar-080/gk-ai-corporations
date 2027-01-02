import os
import json
import time
import requests
from fastapi import APIRouter
from pydantic import BaseModel

router = APIRouter(prefix="/api/assistant", tags=["Aarav Chat & Voice Assistant"])

TASKS_FILE = os.path.join("workspace", "aarav_tasks.json")
GOALS_FILE = os.path.join("workspace", "company_goals.json")
NOTES_FILE = os.path.join("workspace", "ceo_notes.json")

def _load_json(path, default):
    if os.path.exists(path):
        try:
            with open(path, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return default
    return default

def _ollama_health():
    url = os.getenv("OLLAMA_URL", "http://127.0.0.1:11434").rstrip("/")
    model = os.getenv("OLLAMA_MODEL", "gemma3:4b").strip()
    try:
        r = requests.get(f"{url}/api/tags", timeout=2)
        if r.status_code == 200:
            models = [m.get("name") for m in r.json().get("models", []) if m.get("name")]
            active = model if model in models else (models[0] if models else model)
            return {"online": True, "url": url, "model": active, "installed_models": models}
    except Exception:
        pass
    return {"online": False, "url": url, "model": model, "installed_models": []}

@router.get("/status")
def assistant_live_status():
    tasks = _load_json(TASKS_FILE, [])
    goals = _load_json(GOALS_FILE, [])
    notes = _load_json(NOTES_FILE, [])
    pending = [t for t in tasks if not t.get("done")]
    done = [t for t in tasks if t.get("done")]
    ol = _ollama_health()
    return {
        "time": time.strftime("%d-%b-%Y %I:%M %p"),
        "active_engine": "OLLAMA (UNLIMITED)" if ol["online"] else "SENSENOVA / GEMINI CLOUD",
        "ollama": ol,
        "pending_tasks": pending[-10:],
        "pending_count": len(pending),
        "completed_count": len(done),
        "active_goals": goals[-5:],
        "notes_count": len(notes)
    }

class ChatReq(BaseModel):
    message: str
    agent: str = "Director Aarav"
    history: list = []

@router.post("/chat")
def assistant_chat(req: ChatReq):
    status = assistant_live_status()
    pending_txt = ", ".join([t.get("text", "") for t in status["pending_tasks"][:6]]) or "Koi pending task nahi hai"
    goals_txt = ", ".join([g.get("text", "") for g in status["active_goals"][:4]]) or "Koi goal set nahi hai"

    sys_prompt = (
        f"Tum {req.agent} ho, Gautam AI Corporation mein Founder & CEO Gautam Sir ke liye kaam karte ho. "
        "Natural Hindi/Hinglish mein seedha, friendly aur honest colleague ki tarah baat karo. "
        f"LIVE COMPANY STATUS ({status['time']}): "
        f"Pending Tasks ({status['pending_count']}): {pending_txt}. "
        f"Completed Tasks: {status['completed_count']}. "
        f"Active Goals: {goals_txt}. "
        "Short, crisp aur practical jawab do."
    )

    msgs = [{"role": "system", "content": sys_prompt}]
    for h in req.history[-8:]:
        msgs.append({"role": h.get("role", "user"), "content": str(h.get("content", ""))[:800]})
    msgs.append({"role": "user", "content": req.message})

    # 1. Try Local Ollama
    ol = status["ollama"]
    if ol["online"]:
        try:
            r = requests.post(
                f"{ol['url']}/api/chat",
                json={"model": ol["model"], "messages": msgs, "stream": False},
                timeout=45
            )
            if r.status_code == 200:
                txt = (r.json().get("message", {}).get("content") or "").strip()
                if txt:
                    return {"ok": True, "engine": f"Ollama ({ol['model']})", "reply": txt, "status": status}
        except Exception:
            pass

    # 2. Try SenseNova (OpenAI-compatible endpoint)
    sn_key = os.getenv("SENSENOVA_API_KEY", "").strip()
    if sn_key:
        try:
            sn_base = os.getenv("SENSENOVA_BASE_URL", "https://api.sensenova.cn/compatible-mode/v1").rstrip("/")
            sn_model = os.getenv("SENSENOVA_MODEL", "SenseNova-V6-Turbo").strip()
            r = requests.post(
                f"{sn_base}/chat/completions",
                headers={"Authorization": f"Bearer {sn_key}", "Content-Type": "application/json"},
                json={"model": sn_model, "messages": msgs, "max_tokens": 800},
                timeout=25
            )
            if r.status_code == 200:
                txt = (r.json().get("choices", [{}])[0].get("message", {}).get("content") or "").strip()
                if txt:
                    return {"ok": True, "engine": f"SenseNova ({sn_model})", "reply": txt, "status": status}
        except Exception:
            pass

    # 3. Try Gemini
    g_key = os.getenv("GEMINI_API_KEY", "").strip()
    if g_key:
        try:
            from google import genai
            from google.genai import types
            client = genai.Client(api_key=g_key)
            resp = client.models.generate_content(
                model="gemini-2.5-flash-lite-lite",
                contents=req.message,
                config=types.GenerateContentConfig(system_instruction=sys_prompt, max_output_tokens=1000)
            )
            txt = (resp.text or "").strip()
            if txt:
                return {"ok": True, "engine": "Gemini 2.5 Flash", "reply": txt, "status": status}
        except Exception:
            pass

    # 4. Zero-Failure Live Company Report Fallback (NEVER returns empty!)
    fallback_reply = (
        f"Boss, main {req.agent} bol raha hoon! Live Status ({status['time']}):\n"
        f"• 📋 Pending Tasks: {status['pending_count']} ({pending_txt})\n"
        f"• ✅ Completed Tasks: {status['completed_count']}\n"
        f"• 🎯 Active Goals: {goals_txt}\n"
        "• ⚡ System: Online hai! Unlimited AI chat ke liye laptop par Ollama app chalu rakhein."
    )
    return {"ok": True, "engine": "Live HQ Core", "reply": fallback_reply, "status": status}