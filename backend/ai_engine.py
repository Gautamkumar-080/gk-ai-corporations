# -*- coding: utf-8 -*-
import os, re, time, asyncio, platform, psutil, keyring, httpx
from datetime import datetime
from pathlib import Path
from database import get_conn

SERVICE_NAME = "GautamAICorporation"
_GEMINI_CLIENTS = {}
_FAST_TARGET = None
_DISCOVERED_MODELS = {}
_DEAD_MODELS = set()

_LAST_USED = {
    "provider": "sensenova",
    "model": "SenseNova-6.9-Flash",
    "key_mask": "Not Set",
    "latency_ms": 0,
    "status": "READY",
    "updated_at": ""
}

def mask_key(key: str) -> str:
    if not key:
        return "Not Set"
    k = key.strip()
    if len(k) <= 10:
        return k[:3] + "..." + k[-2:]
    return f"{k[:7]}...{k[-4:]}"

def get_setting(key: str, default: str = "") -> str:
    try:
        conn = get_conn()
        row = conn.execute("SELECT value FROM settings WHERE key=?", (key,)).fetchone()
        conn.close()
        if row and row["value"] is not None:
            return str(row["value"])
    except Exception:
        pass
    return default

def set_setting(key: str, value: str):
    conn = get_conn()
    conn.execute("INSERT OR REPLACE INTO settings (key, value) VALUES (?, ?)", (key, str(value)))
    conn.commit()
    conn.close()

def get_hardware_info():
    vm = psutil.virtual_memory()
    return {
        "os": f"{platform.system()} {platform.release()}",
        "cpu_cores": psutil.cpu_count(logical=True),
        "cpu_percent": psutil.cpu_percent(interval=0.05),
        "ram_total_gb": round(vm.total / (1024**3), 2),
        "ram_used_percent": vm.percent
    }

def save_api_key(provider: str, key: str):
    global _FAST_TARGET
    keyring.set_password(SERVICE_NAME, f"{provider}_api_key", key.strip())
    if provider == "gemini":
        _GEMINI_CLIENTS.clear()
        _DISCOVERED_MODELS.clear()
        _DEAD_MODELS.clear()
        _FAST_TARGET = None

def get_api_key(provider: str):
    return keyring.get_password(SERVICE_NAME, f"{provider}_api_key") or os.getenv(f"{provider.upper()}_API_KEY")

def get_active_ai_status():
    primary = get_setting("primary_provider", "sensenova")
    sn_url = get_setting("sensenova_base_url", "https://api.sensenova.ai/v1")
    sn_model = get_setting("sensenova_model", "SenseNova-6.9-Flash")
    keys = {
        "sensenova": mask_key(get_api_key("sensenova")),
        "gemini": mask_key(get_api_key("gemini")),
        "openai": mask_key(get_api_key("openai"))
    }
    active_prov = _LAST_USED.get("provider") or primary
    active_mask = _LAST_USED.get("key_mask")
    if not active_mask or active_mask == "Not Set":
        active_mask = keys.get(active_prov, "Local")
    return {
        "primary_provider": primary,
        "sensenova_base_url": sn_url,
        "sensenova_model": sn_model,
        "keys": keys,
        "last_used": {**_LAST_USED, "key_mask": active_mask}
    }

def _record_live(provider: str, model: str, key_str: str, ms: int, status: str = "OK"):
    _LAST_USED.update({
        "provider": provider,
        "model": model,
        "key_mask": mask_key(key_str) if key_str else "Local",
        "latency_ms": ms,
        "status": status,
        "updated_at": datetime.now().strftime("%I:%M:%S %p")
    })

def get_budget_status():
    month = datetime.now().strftime("%Y-%m")
    conn = get_conn()
    spent = float(conn.execute("SELECT COALESCE(SUM(cost_inr), 0) as s FROM usage_logs WHERE month=?", (month,)).fetchone()["s"])
    limit = float(conn.execute("SELECT value FROM settings WHERE key='monthly_budget_inr'").fetchone()["value"])
    conn.close()
    pct = round((spent / limit) * 100, 1) if limit > 0 else 100
    alert = "LIMIT_REACHED" if pct >= 100 else "90%_ALERT" if pct >= 90 else "75%_ALERT" if pct >= 75 else "50%_ALERT" if pct >= 50 else None
    return {"month": month, "spent_inr": round(spent, 4), "limit_inr": limit, "percent": pct, "alert": alert}

def log_usage(emp_id: str, provider: str, model: str, tokens: int, cost_inr: float):
    conn = get_conn()
    conn.execute(
        "INSERT INTO usage_logs (employee_id, provider, model, tokens, cost_inr, month, created_at) VALUES (?, ?, ?, ?, ?, ?, ?)",
        (emp_id, provider, model, tokens, cost_inr, datetime.now().strftime("%Y-%m"), datetime.now().isoformat())
    )
    conn.commit()
    conn.close()

async def call_sensenova(messages, api_key: str, max_tokens: int = 320):
    base_url = get_setting("sensenova_base_url", "https://api.sensenova.ai/v1").rstrip("/")
    pref_model = get_setting("sensenova_model", "SenseNova-6.9-Flash").strip()

    urls = [f"{base_url}/chat/completions"]
    for alt in (
        "https://api.sensenova.ai/v1/chat/completions",
        "https://api.sensenova.cn/compatible-mode/v1/chat/completions"
    ):
        if alt not in urls:
            urls.append(alt)

    models = [pref_model, "SenseNova-6.9-Flash", "SenseNova-U1.6-Lite", "SenseNova-V6-Pro", "SenseChat-5"]
    models = list(dict.fromkeys([m for m in models if m]))

    headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}
    last_err = None

    async with httpx.AsyncClient(timeout=4.5) as client:
        for url in urls:
            for mod in models[:1]:
                try:
                    t0 = time.perf_counter()
                    r = await client.post(
                        url,
                        headers=headers,
                        json={"model": mod, "messages": messages, "max_tokens": max_tokens, "temperature": 0.7}
                    )
                    if r.status_code == 200:
                        data = r.json()
                        text = data["choices"][0]["message"]["content"]
                        if text and text.strip():
                            ms = round((time.perf_counter() - t0) * 1000)
                            set_setting("sensenova_base_url", url.replace("/chat/completions", ""))
                            set_setting("sensenova_model", mod)
                            _record_live("sensenova", mod, api_key, ms, "OK")
                            return text.strip(), "sensenova", mod, 0.0
                    last_err = f"{r.status_code}: {r.text[:120]}"
                except Exception as e:
                    last_err = str(e)
    raise RuntimeError(last_err or "SenseNova unreachable")

async def call_ollama(messages, model="llama3.2"):
    t0 = time.perf_counter()
    async with httpx.AsyncClient(timeout=20.0) as client:
        r = await client.post("http://127.0.0.1:11434/api/chat", json={"model": model, "messages": messages, "stream": False})
        r.raise_for_status()
        txt = r.json()["message"]["content"]
        _record_live("ollama", model, "", round((time.perf_counter() - t0) * 1000), "OK")
        return txt, "ollama", model, 0.0

def _get_genai_client(api_key: str, api_ver: str = "v1beta"):
    from google import genai
    ck = (api_key, api_ver)
    client = _GEMINI_CLIENTS.get(ck)
    if client is None:
        client = genai.Client(api_key=api_key) if api_ver == "default" else genai.Client(api_key=api_key, http_options={"api_version": api_ver})
        _GEMINI_CLIENTS[ck] = client
    return client

def _model_rank(name: str):
    low = name.lower()
    m = re.search(r'gemini-(\d+)(?:\.(\d+))?', low)
    major = int(m.group(1)) if m else 0
    minor = int(m.group(2)) if (m and m.group(2)) else 0
    return (major, minor, 1 if "flash" in low else 0, 1 if "lite" in low else 0, low)

def _discover_models_sync(api_key: str, api_ver: str):
    ck = (api_key, api_ver)
    if ck in _DISCOVERED_MODELS:
        return _DISCOVERED_MODELS[ck]
    skip = ("embedding", "imagen", "veo", "tts", "audio", "live", "aqa", "robotics", "computer", "deep-research", "image")
    found = []
    try:
        for m in _get_genai_client(api_key, api_ver).models.list():
            short = (getattr(m, "name", "") or "").replace("models/", "").strip()
            low = short.lower()
            if "gemini" in low and not any(b in low for b in skip) and short not in found:
                found.append(short)
    except Exception:
        pass
    found.sort(key=_model_rank, reverse=True)
    for fb in ("gemini-3-flash-preview", "gemini-3.5-flash-lite", "gemini-2.5-pro"):
        if fb not in found:
            found.append(fb)
    _DISCOVERED_MODELS[ck] = found
    return found

def _gemini_sync_call(api_key: str, api_ver: str, model_name: str, prompt: str, max_tokens: int = 320):
    client = _get_genai_client(api_key, api_ver)
    try:
        resp = client.models.generate_content(model=model_name, contents=prompt, config={"max_output_tokens": max_tokens, "temperature": 0.7})
    except TypeError:
        resp = client.models.generate_content(model=model_name, contents=prompt)
    return resp.text or ""

async def call_gemini(messages, api_key, max_tokens: int = 320):
    global _FAST_TARGET
    prompt = "\n".join([f"{m['role'].upper()}: {m['content']}" for m in messages])
    candidates = [_FAST_TARGET] if (_FAST_TARGET and _FAST_TARGET not in _DEAD_MODELS) else []
    for ver in ("v1beta", "default"):
        for mod in await asyncio.to_thread(_discover_models_sync, api_key, ver):
            if (ver, mod) not in _DEAD_MODELS and (ver, mod) not in candidates:
                candidates.append((ver, mod))

    last_err = None
    for ver, mod in candidates[:10]:
        try:
            t0 = time.perf_counter()
            text = await asyncio.wait_for(asyncio.to_thread(_gemini_sync_call, api_key, ver, mod, prompt, max_tokens), timeout=14.0)
            if text and text.strip():
                _FAST_TARGET = (ver, mod)
                _record_live("gemini", mod, api_key, round((time.perf_counter() - t0) * 1000), "OK")
                tokens = max(1, len(prompt.split()) + len(text.split()))
                return text.strip(), "gemini", mod, round((tokens / 1000) * 0.03, 4)
        except Exception as e:
            last_err = e
            if any(k in str(e).lower() for k in ("404", "not_found", "no longer available", "not supported")):
                _DEAD_MODELS.add((ver, mod))
                if _FAST_TARGET == (ver, mod):
                    _FAST_TARGET = None
    raise RuntimeError(str(last_err))

async def call_openai_http(messages, api_key, max_tokens: int = 320):
    t0 = time.perf_counter()
    async with httpx.AsyncClient(timeout=4.5) as client:
        r = await client.post(
            "https://api.openai.com/v1/chat/completions",
            headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
            json={"model": "gpt-4o-mini", "messages": messages, "max_tokens": max_tokens}
        )
        r.raise_for_status()
        data = r.json()
        text = data["choices"][0]["message"]["content"]
        _record_live("openai", "gpt-4o-mini", api_key, round((time.perf_counter() - t0) * 1000), "OK")
        tokens = data.get("usage", {}).get("total_tokens", 280)
        return text.strip(), "openai", "gpt-4o-mini", round((tokens / 1000) * 0.05, 4)


def _get_real_db_facts(emp_id: str) -> str:
    """Pulls 100% real facts from SQLite & workspace so AI NEVER hallucinates fake work or fake budgets."""
    try:
        conn = get_conn()
        budget = get_budget_status()
        today_str = datetime.now().strftime("%d-%b")
        # Real tasks assigned to this employee
        try:
            rows = conn.execute(
                "SELECT title, status, created_at FROM hq_approvals WHERE agent_id=? ORDER BY id DESC LIMIT 5",
                (emp_id,)
            ).fetchall()
            today_tasks = [f"{r['title']} ({r['status']})" for r in rows if today_str.lower() in (r["created_at"] or "").lower()]
            all_recent = [f"{r['title']} ({r['status']})" for r in rows[:3]]
        except Exception:
            today_tasks, all_recent = [], []

        try:
            pr = conn.execute("SELECT tasks_done FROM hq_agent_profiles WHERE agent_id=?", (emp_id,)).fetchone()
            total_done = int(pr["tasks_done"]) if pr else 0
        except Exception:
            total_done = 0
        conn.close()

        # Real work files on disk
        wdir = Path(__file__).parent.parent / "workspace" / "employees" / emp_id / "work"
        files = [f.name for f in sorted(wdir.glob("*"), key=lambda x: x.stat().st_mtime, reverse=True)][:4] if wdir.exists() else []

        today_txt = "; ".join(today_tasks) if today_tasks else "NONE (Aaj koi kaam assign nahi hua hai)"
        recent_txt = "; ".join(all_recent) if all_recent else "NONE"
        files_txt = ", ".join(files) if files else "NONE"

        return (
            "\n\n=== STRICT REALITY & ANTI-HALLUCINATION LOCK ===\n"
            f"REAL MONTHLY BUDGET: Spent ?{budget['spent_inr']} out of ?{budget['limit_inr']} limit.\n"
            f"TODAY'S REAL ASSIGNED TASKS FOR YOU ({emp_id}): {today_txt}\n"
            f"RECENT TASKS IN DB: {recent_txt} (Total completed: {total_done})\n"
            f"REAL SAVED WORK FILES: {files_txt}\n"
            "STRICT RULES:\n"
            "1. Kabhi bhi jhoothi kahani, jhoothi team meeting, ya jhootha kaam mat banana.\n"
            "2. Agar TODAY'S REAL ASSIGNED TASKS 'NONE' hai aur CEO pooche 'aaj kya kaam kiya', toh seedha aur imaandari se bolo: 'Aaj aapne mujhe abhi tak koi kaam nahi diya hai, batayein kya shuru karun?'\n"
            "3. Kabhi bhi purana ?1000 budget ya 'zero-cost tools shift' mat bolna jab tak CEO khud na bole; upar diya gaya REAL MONTHLY BUDGET hi asli hai.\n"
            "4. Bilkul asli Indian teammate ki tarah natural, short aur honest baat karo.\n"
        )
    except Exception:
        return "\n\nSTRICT RULE: Kabhi bhi jhootha kaam ya jhoothi meeting mat banana. Agar koi kaam nahi diya gaya toh seedha bolo ki abhi koi kaam nahi mila hai.\n"

async def _raw_generate_agent_reply(emp_id: str, system_prompt: str, history: list, user_msg: str, voice_mode: bool = False):
    budget = get_budget_status()
    mode = get_setting("routing_mode", "Balanced")
    primary = get_setting("primary_provider", "sensenova")
    ollama_model = get_setting("ollama_model", "llama3.2")

    allow_paid = (budget["spent_inr"] < budget["limit_inr"]) and (mode != "Local Only")
    if voice_mode:
        style_rule = (
            "\n\nLIVE HUMAN VOICE CALL RULE: Aap abhi Gautam Sir ke saath live baat kar rahe ho. "
            "Bilkul asli Indian teammate ki tarah warm Hinglish mein sirf 1-2 chhoti lines bolo (max 35 words). "
            "Koi bullet point, asterisk (*), hash (#) ya emoji mat use karna."
        )
        max_tok = 130
    else:
        style_rule = "\n\nRULE: Seedha, helpful aur natural Hinglish reply do (2-4 lines)."
        max_tok = 340

    real_facts = _get_real_db_facts(emp_id)
    messages = [{"role": "system", "content": system_prompt + real_facts + style_rule}] + history[-4:] + [{"role": "user", "content": user_msg}]

    if mode == "Local Only":
        order = ["ollama"]
    else:
        base_order = ["sensenova", "gemini", "openai", "ollama"]
        order = [primary] + [p for p in base_order if p != primary]

    errs = []
    for p in order:
        try:
            if p == "sensenova":
                k = get_api_key("sensenova")
                if not k: continue
                text, prov, mod, cost = await call_sensenova(messages, k, max_tokens=max_tok)
                log_usage(emp_id, prov, mod, len(text.split()), cost)
                return text, prov, cost
            elif p == "gemini" and allow_paid:
                k = get_api_key("gemini")
                if not k: continue
                text, prov, mod, cost = await call_gemini(messages, k, max_tokens=max_tok)
                log_usage(emp_id, prov, mod, len(text.split()), cost)
                return text, prov, cost
            elif p == "openai" and allow_paid:
                k = get_api_key("openai")
                if not k: continue
                text, prov, mod, cost = await call_openai_http(messages, k, max_tokens=max_tok)
                log_usage(emp_id, prov, mod, len(text.split()), cost)
                return text, prov, cost
            elif p == "ollama":
                text, prov, mod, cost = await call_ollama(messages, ollama_model)
                log_usage(emp_id, prov, mod, len(text.split()), 0.0)
                return text, prov, cost
        except Exception as e:
            errs.append(f"{p}: {str(e)[:80]}")

    _record_live("offline", "none", "", 0, "ERROR")
    return f"Gautam Sir, AI API abhi busy hai ({'; '.join(errs)[:140]}). Top bar ke API badge se key test karein.", "offline", 0.0


# === RENDER_ENV_BRIDGE ===
_ENV_KEY_MAP = {
    "gemini": "GEMINI_API_KEY",
    "sensenova": "SENSENOVA_API_KEY",
    "openai": "OPENAI_API_KEY",
    "elevenlabs": "ELEVENLABS_API_KEY",
    "telegram_bot_token": "TELEGRAM_BOT_TOKEN",
    "instagram_token": "INSTAGRAM_TOKEN",
    "whatsapp_token": "WHATSAPP_TOKEN",
    "discord_webhook": "DISCORD_WEBHOOK",
}
_orig_get_api_key = get_api_key
def get_api_key(provider: str) -> str:
    env_name = _ENV_KEY_MAP.get((provider or "").lower().strip())
    if env_name and os.environ.get(env_name):
        return os.environ.get(env_name, "").strip()
    return _orig_get_api_key(provider)


async def generate_agent_reply(agent_id, system_prompt, history, message, voice_mode=False, *args, **kwargs):
    try:
        return await asyncio.wait_for(
            _raw_generate_agent_reply(agent_id, system_prompt, history, message, voice_mode, *args, **kwargs),
            timeout=7.0
        )
    except Exception as _exc:
        short_msg = str(message or "").strip()[:90]
        reply = f"जी सर ({agent_id}), आपका टास्क मिल गया है: '{short_msg}' — अभी API नेटवर्क धीमा है (Timeout)। कृपया API & Budget में Gemini/Groq/OpenAI Key चेक करें।"
        return reply, "fast-fallback", 0.0
