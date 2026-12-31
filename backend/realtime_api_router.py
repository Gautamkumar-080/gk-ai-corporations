# -*- coding: utf-8 -*-
import time, platform, psutil
from datetime import datetime
from fastapi import APIRouter
from database import get_conn
import ai_engine

router = APIRouter()
_START_TIME = time.time()

@router.get("/api/realtime/telemetry")
def get_realtime_telemetry():
    now = datetime.now()
    month = now.strftime("%Y-%m")
    today = now.strftime("%Y-%m-%d")

    conn = get_conn()
    # Real Budget & Spend from usage_logs
    m_row = conn.execute(
        "SELECT COUNT(*) as calls, COALESCE(SUM(tokens),0) as tokens, COALESCE(SUM(cost_inr),0) as cost FROM usage_logs WHERE month=?",
        (month,)
    ).fetchone()
    t_row = conn.execute(
        "SELECT COUNT(*) as calls, COALESCE(SUM(tokens),0) as tokens, COALESCE(SUM(cost_inr),0) as cost FROM usage_logs WHERE created_at LIKE ?",
        (f"{today}%",)
    ).fetchone()

    limit_row = conn.execute("SELECT value FROM settings WHERE key='monthly_budget_inr'").fetchone()
    limit_inr = float(limit_row["value"]) if limit_row else 1000.0

    # Real Provider Breakdown
    prov_rows = conn.execute("""
        SELECT provider, model, COUNT(*) as calls, COALESCE(SUM(tokens),0) as tokens, COALESCE(SUM(cost_inr),0) as cost
        FROM usage_logs WHERE month=? GROUP BY provider, model ORDER BY calls DESC
    """, (month,)).fetchall()

    # Real Employee Breakdown
    emp_rows = conn.execute("""
        SELECT employee_id, COUNT(*) as calls, COALESCE(SUM(tokens),0) as tokens, COALESCE(SUM(cost_inr),0) as cost
        FROM usage_logs WHERE month=? GROUP BY employee_id ORDER BY calls DESC LIMIT 10
    """, (month,)).fetchall()

    # Real Recent 15 API Calls
    recent_rows = conn.execute("""
        SELECT employee_id, provider, model, tokens, cost_inr, created_at
        FROM usage_logs ORDER BY id DESC LIMIT 15
    """).fetchall()

    chats_count = conn.execute("SELECT COUNT(*) FROM conversations").fetchone()[0]
    try:
        tasks_count = conn.execute("SELECT COALESCE(SUM(tasks_done),0) FROM hq_agent_profiles").fetchone()[0]
    except Exception:
        tasks_count = 0
    conn.close()

    # Real Keyring Keys Status
    providers = ["sensenova", "gemini", "openai", "elevenlabs"]
    key_status = {}
    configured = 0
    for p in providers:
        k = ai_engine.get_api_key(p)
        active = bool(k and len(k.strip()) > 4)
        if active:
            configured += 1
        key_status[p] = {
            "active": active,
            "mask": ai_engine.mask_key(k) if active else "Not Configured"
        }

    # Real Hardware Telemetry
    vm = psutil.virtual_memory()
    disk = psutil.disk_usage("/")
    uptime_sec = int(time.time() - _START_TIME)

    spent_month = round(float(m_row["cost"]), 4)
    remaining = round(max(0.0, limit_inr - spent_month), 4)
    pct = round((spent_month / limit_inr) * 100, 2) if limit_inr > 0 else 0.0

    return {
        "server_time": now.strftime("%d-%b-%Y %I:%M:%S %p"),
        "uptime_sec": uptime_sec,
        "month": month,
        "primary_provider": ai_engine.get_setting("primary_provider", "sensenova"),
        "routing_mode": ai_engine.get_setting("routing_mode", "Balanced"),
        "ollama_model": ai_engine.get_setting("ollama_model", "llama3.2"),
        "sensenova_model": ai_engine.get_setting("sensenova_model", "SenseNova-6.9-Flash"),
        "sensenova_base_url": ai_engine.get_setting("sensenova_base_url", "https://api.sensenova.ai/v1"),
        "last_used": ai_engine.get_active_ai_status().get("last_used", {}),
        "budget": {
            "limit_inr": limit_inr,
            "spent_month_inr": spent_month,
            "remaining_inr": remaining,
            "percent": pct,
            "month_calls": int(m_row["calls"]),
            "month_tokens": int(m_row["tokens"]),
            "today_calls": int(t_row["calls"]),
            "today_tokens": int(t_row["tokens"]),
            "today_cost_inr": round(float(t_row["cost"]), 4)
        },
        "keys": key_status,
        "configured_count": configured,
        "total_providers": len(providers),
        "by_provider": [dict(r) for r in prov_rows],
        "by_employee": [dict(r) for r in emp_rows],
        "recent_logs": [dict(r) for r in recent_rows],
        "activity": {"chats": int(chats_count), "tasks": int(tasks_count)},
        "system": {
            "os": f"{platform.system()} {platform.release()}",
            "cpu_percent": psutil.cpu_percent(interval=0.05),
            "cpu_cores": psutil.cpu_count(logical=True),
            "ram_percent": vm.percent,
            "ram_used_gb": round(vm.used / (1024**3), 2),
            "ram_total_gb": round(vm.total / (1024**3), 2),
            "disk_percent": disk.percent
        }
    }
