# -*- coding: utf-8 -*-
import os
from datetime import datetime
from pathlib import Path
from urllib.parse import quote
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from database import get_conn

router = APIRouter()
WS_DIR = Path(__file__).parent.parent / "workspace"
WS_DIR.mkdir(parents=True, exist_ok=True)
IMG_EXTS = {".png", ".jpg", ".jpeg", ".webp", ".gif", ".bmp"}

class WsSaveReq(BaseModel):
    filename: str
    content: str

class EmpUpdateReq(BaseModel):
    id: str
    education: str = ""
    shift_timing: str = ""
    salary_inr: str = ""
    does_work: str = ""
    does_not_work: str = ""
    performance: str = ""

def _safe_ws_file(name: str) -> Path:
    clean = Path(name).name.strip()
    if not clean or clean in (".", ".."):
        raise HTTPException(400, "Valid file name daalein")
    return WS_DIR / clean

@router.get("/api/workspace/files/pro")
def ws_list_pro():
    WS_DIR.mkdir(parents=True, exist_ok=True)
    items = []
    for p in WS_DIR.iterdir():
        if p.is_file():
            try:
                st = p.stat()
                ext = p.suffix.lower()
                is_img = ext in IMG_EXTS
                items.append((st.st_mtime, {
                    "name": p.name,
                    "path": str(p),
                    "ext": ext,
                    "is_image": is_img,
                    "media_url": f"/api/pc/media?path={quote(str(p))}" if is_img else None,
                    "size_kb": round(st.st_size / 1024, 1),
                    "modified": datetime.fromtimestamp(st.st_mtime).strftime("%d-%b %I:%M %p")
                }))
            except Exception:
                pass
    items.sort(key=lambda x: x[0], reverse=True)
    return {"folder": str(WS_DIR), "total": len(items), "items": [x[1] for x in items]}

@router.post("/api/workspace/save")
def ws_save_file(req: WsSaveReq):
    target = _safe_ws_file(req.filename)
    target.write_text(req.content, encoding="utf-8")
    return {"status": "saved", "name": target.name, "size_kb": round(target.stat().st_size / 1024, 1)}

@router.delete("/api/workspace/delete/{filename}")
def ws_delete_file(filename: str):
    target = _safe_ws_file(filename)
    if not target.exists():
        raise HTTPException(404, "File nahi mili")
    target.unlink()
    return {"status": "deleted", "name": target.name}

@router.post("/api/workspace/open/{filename}")
def ws_open_pc(filename: str):
    if filename == "__folder__":
        os.startfile(str(WS_DIR))
        return {"status": "opened", "target": str(WS_DIR)}
    target = _safe_ws_file(filename)
    if not target.exists():
        raise HTTPException(404, "File nahi mili")
    os.startfile(str(target))
    return {"status": "opened", "target": str(target)}

@router.post("/api/employees/update")
def hr_update_employee(req: EmpUpdateReq):
    conn = get_conn()
    emp = conn.execute("SELECT id FROM company_employees WHERE id=?", (req.id,)).fetchone()
    if not emp:
        conn.close()
        raise HTTPException(404, "Employee nahi mila")
    conn.execute("""
        UPDATE company_employees
        SET education=?, shift_timing=?, salary_inr=?, does_work=?, does_not_work=?, performance=?
        WHERE id=?
    """, (req.education, req.shift_timing, req.salary_inr, req.does_work, req.does_not_work, req.performance, req.id))
    conn.commit()
    conn.close()
    return {"status": "updated", "id": req.id}
