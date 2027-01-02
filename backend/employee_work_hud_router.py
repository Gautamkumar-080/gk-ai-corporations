# -*- coding: utf-8 -*-
from datetime import datetime
from pathlib import Path
from fastapi import APIRouter, HTTPException
from fastapi.responses import PlainTextResponse, FileResponse
from pydantic import BaseModel
import httpx
import ai_engine

router = APIRouter()
ROOT_DIR = Path(__file__).parent.parent
WS_DIR = ROOT_DIR / "workspace"
EMP_DIR = WS_DIR / "employees"

class SendTgReq(BaseModel):
    rel_path: str
    emp_name: str = "AI"

def _collect_employee_files(emp_key: str):
    key = (emp_key or "").strip().upper()
    if not key:
        return []
    found = []
    seen = set()

    # 1. Dedicated employee folder: workspace/employees/<EMP>/work
    for sub in [EMP_DIR / key / "work", EMP_DIR / key]:
        if sub.exists():
            for f in sub.rglob("*"):
                if f.is_file() and f.name not in ("brain.json", "memory.md") and str(f) not in seen:
                    seen.add(str(f))
                    found.append(f)

    # 2. Any file in workspace containing employee name/id
    if WS_DIR.exists():
        for f in WS_DIR.rglob("*"):
            if f.is_file() and f.name not in ("brain.json", "memory.md") and str(f) not in seen:
                if key in f.name.upper() or key in str(f.parent).upper():
                    seen.add(str(f))
                    found.append(f)

    found.sort(key=lambda x: x.stat().st_mtime, reverse=True)
    items = []
    for f in found[:25]:
        rel = str(f.relative_to(WS_DIR)).replace("\\", "/")
        mtime = datetime.fromtimestamp(f.stat().st_mtime).strftime("%d %b, %I:%M %p")
        preview = ""
        try:
            if f.suffix.lower() in (".txt", ".md", ".json", ".py", ".html", ".csv"):
                preview = f.read_text(encoding="utf-8", errors="ignore")[:180].strip()
        except Exception:
            pass
        items.append({
            "name": f.name,
            "rel_path": rel,
            "time": mtime,
            "size_kb": round(f.stat().st_size / 1024, 1),
            "preview": preview
        })
    return items

@router.get("/api/hud/employee-work/{emp_key}")
async def get_employee_work(emp_key: str):
    return {"ok": True, "emp": emp_key.upper(), "files": _collect_employee_files(emp_key)}

@router.get("/api/hud/read-file")
async def read_work_file(rel_path: str):
    target = (WS_DIR / rel_path).resolve()
    if not str(target).startswith(str(WS_DIR.resolve())) or not target.is_file():
        raise HTTPException(status_code=404, detail="File not found")
    return PlainTextResponse(target.read_text(encoding="utf-8", errors="ignore"))

@router.post("/api/hud/send-to-telegram")
async def send_work_to_tg(req: SendTgReq):
    target = (WS_DIR / req.rel_path).resolve()
    if not str(target).startswith(str(WS_DIR.resolve())) or not target.is_file():
        return {"ok": False, "error": "File nahi mili"}
    tok = (ai_engine.get_api_key("telegram_bot_token") or "").strip()
    cid = (ai_engine.get_setting("telegram_chat_id", "") or "").strip()
    if not tok or not cid:
        return {"ok": False, "error": "Telegram token ya Chat ID set nahi hai"}
    async with httpx.AsyncClient(timeout=30.0) as client:
        with open(target, "rb") as f:
            r = await client.post(
                f"https://api.telegram.org/bot{tok}/sendDocument",
                data={"chat_id": cid, "caption": f"📂 {req.emp_name} ka Saved Work: {target.name}"},
                files={"document": (target.name, f)}
            )
    return {"ok": r.status_code == 200, "file": target.name}
@router.get("/work_hud_addon.js")
async def serve_work_hud_js():
    return FileResponse(ROOT_DIR / "frontend" / "work_hud_addon.js", media_type="application/javascript", headers={"Cache-Control": "no-store"})

@router.get("/ceo_dock_clean.js")
async def serve_clean_dock_js():
    return FileResponse(ROOT_DIR / "frontend" / "ceo_dock_clean.js", media_type="application/javascript", headers={"Cache-Control": "no-store"})
