# -*- coding: utf-8 -*-
import py_compile
from pathlib import Path

main_path = Path("backend/main.py")
code = main_path.read_text(encoding="utf-8")

addon = '''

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
'''

if "def get_settings_status" not in code:
    code = code + "\n" + addon
    main_path.write_text(code, encoding="utf-8")

py_compile.compile(str(main_path), doraise=True)
print("Backend endpoints ready & syntax PASSED!")
