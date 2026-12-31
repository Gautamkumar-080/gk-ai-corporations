# -*- coding: utf-8 -*-
import os, mimetypes
from datetime import datetime
from pathlib import Path
from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel
from database import get_conn
import ai_engine

router = APIRouter()
ROOT_DIR = Path(__file__).parent.parent
WS_DIR = ROOT_DIR / "workspace"
EMP_DIR = WS_DIR / "employees"
WS_DIR.mkdir(parents=True, exist_ok=True)
EMP_DIR.mkdir(parents=True, exist_ok=True)

VIDEO_EXT = {".mp4", ".webm", ".mov", ".mkv"}
AUDIO_EXT = {".mp3", ".wav", ".ogg", ".m4a", ".aac"}
IMAGE_EXT = {".png", ".jpg", ".jpeg", ".webp", ".gif"}
TEXT_EXT  = {".txt", ".md", ".json", ".py", ".js", ".html", ".css", ".csv"}

def _file_kind(ext: str) -> str:
    e = ext.lower()
    if e in VIDEO_EXT: return "video"
    if e in AUDIO_EXT: return "audio"
    if e in IMAGE_EXT: return "image"
    return "text"

@router.get("/api/vault/items")
def api_vault_items():
    conn = get_conn()
    emp_map = {r["id"]: r["name"] for r in conn.execute("SELECT id, name FROM company_employees").fetchall()}
    # Also pull saved task outputs from hq_approvals (without any approval workflow)
    try:
        db_works = [dict(r) for r in conn.execute("SELECT id, agent_id, agent_name, channel, title, draft_text, created_at FROM hq_approvals ORDER BY id DESC LIMIT 40").fetchall()]
    except Exception:
        db_works = []
    conn.close()

    items = []

    # 1) Scan all employee personal folders (videos, songs, images, text files)
    if EMP_DIR.exists():
        for agent_folder in EMP_DIR.iterdir():
            if not agent_folder.is_dir(): continue
            aid = agent_folder.name
            aname = emp_map.get(aid, aid)
            work_sub = agent_folder / "work"
            if not work_sub.exists(): continue
            for f in work_sub.rglob("*"):
                if not f.is_file(): continue
                ext = f.suffix.lower()
                kind = _file_kind(ext)
                st = f.stat()
                rel = f.relative_to(WS_DIR).as_posix()
                preview = ""
                if kind == "text" and st.st_size < 60000:
                    try:
                        preview = f.read_text(encoding="utf-8", errors="ignore")[:900]
                    except Exception:
                        preview = ""
                items.append({
                    "id": f"file_{rel}",
                    "source": "file",
                    "agent_id": aid,
                    "agent_name": aname,
                    "title": f.name,
                    "kind": kind,
                    "size_kb": round(st.st_size / 1024, 1),
                    "rel_path": rel,
                    "url": f"/api/vault/media/{rel}",
                    "preview": preview,
                    "mtime": st.st_mtime,
                    "created_at": datetime.fromtimestamp(st.st_mtime).strftime("%d-%b %I:%M %p")
                })

    # 2) Scan root workspace media (any edited videos, songs, thumbnails)
    for f in WS_DIR.iterdir():
        if not f.is_file(): continue
        ext = f.suffix.lower()
        if ext not in VIDEO_EXT and ext not in AUDIO_EXT and ext not in IMAGE_EXT and ext not in TEXT_EXT:
            continue
        kind = _file_kind(ext)
        st = f.stat()
        rel = f.relative_to(WS_DIR).as_posix()
        aid = f.stem.split("_")[0].upper()
        aname = emp_map.get(aid, "Team Workspace")
        preview = ""
        if kind == "text" and st.st_size < 60000:
            try:
                preview = f.read_text(encoding="utf-8", errors="ignore")[:900]
            except Exception:
                preview = ""
        items.append({
            "id": f"file_{rel}",
            "source": "file",
            "agent_id": aid if aid in emp_map else "TEAM",
            "agent_name": aname,
            "title": f.name,
            "kind": kind,
            "size_kb": round(st.st_size / 1024, 1),
            "rel_path": rel,
            "url": f"/api/vault/media/{rel}",
            "preview": preview,
            "mtime": st.st_mtime,
            "created_at": datetime.fromtimestamp(st.st_mtime).strftime("%d-%b %I:%M %p")
        })

    items.sort(key=lambda x: x["mtime"], reverse=True)

    # 3) Append recent DB task notes (auto-saved directly)
    for w in db_works:
        items.append({
            "id": f"db_{w['id']}",
            "source": "db",
            "agent_id": w["agent_id"] or "TEAM",
            "agent_name": w["agent_name"] or w["agent_id"],
            "title": w["title"] or "Saved Work",
            "kind": "text",
            "size_kb": round(len((w["draft_text"] or "").encode("utf-8")) / 1024, 1),
            "rel_path": "",
            "url": "",
            "preview": w["draft_text"] or "",
            "mtime": 0,
            "created_at": w["created_at"] or ""
        })

    return {"total": len(items), "items": items}

@router.get("/api/vault/media/{rel_path:path}")
def api_vault_media(rel_path: str):
    target = (WS_DIR / rel_path).resolve()
    if not str(target).startswith(str(WS_DIR.resolve())) or not target.exists():
        raise HTTPException(404, "File nahi mili")
    mtype, _ = mimetypes.guess_type(str(target))
    return FileResponse(str(target), media_type=mtype or "application/octet-stream")

@router.post("/api/vault/open-folder")
def api_vault_open_folder():
    os.startfile(str(WS_DIR))
    return {"ok": True, "path": str(WS_DIR)}

# --- INSTAGRAM & YOUTUBE UPLOAD PERMISSION STATUS/SAVE ---
class SocialConfigReq(BaseModel):
    ig_user_id: str = ""
    ig_access_token: str = ""
    yt_client_secret_path: str = ""

@router.get("/api/social/status")
def api_social_status():
    ig_tok = ai_engine.get_api_key("instagram_token")
    ig_uid = ai_engine.get_setting("instagram_user_id", "")
    yt_sec = ai_engine.get_setting("yt_client_secret_path", str(ROOT_DIR / "data" / "client_secret.json"))
    yt_exists = Path(yt_sec).exists() if yt_sec else False
    return {
        "instagram": {
            "connected": bool(ig_tok and ig_uid),
            "user_id": ig_uid,
            "token_mask": ai_engine.mask_key(ig_tok) if ig_tok else "Not Set"
        },
        "youtube_upload": {
            "oauth_ready": yt_exists,
            "client_secret_path": yt_sec,
            "required_scope": "https://www.googleapis.com/auth/youtube.upload"
        }
    }

@router.post("/api/social/save")
def api_social_save(req: SocialConfigReq):
    if req.ig_user_id.strip():
        ai_engine.set_setting("instagram_user_id", req.ig_user_id.strip())
    if req.ig_access_token.strip():
        ai_engine.save_api_key("instagram_token", req.ig_access_token.strip())
    if req.yt_client_secret_path.strip():
        ai_engine.set_setting("yt_client_secret_path", req.yt_client_secret_path.strip())
    return api_social_status()