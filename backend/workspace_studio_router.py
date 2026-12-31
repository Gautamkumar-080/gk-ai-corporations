# -*- coding: utf-8 -*-
import os, re, mimetypes
from datetime import datetime
from pathlib import Path
from fastapi import APIRouter, HTTPException, UploadFile, File, Form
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

VIDEO_EXT = {".mp4", ".webm", ".mov", ".mkv", ".avi"}
AUDIO_EXT = {".mp3", ".wav", ".ogg", ".m4a", ".aac", ".flac"}
IMAGE_EXT = {".png", ".jpg", ".jpeg", ".webp", ".gif"}
CODE_EXT  = {".py", ".js", ".jsx", ".ts", ".html", ".css", ".json", ".ps1", ".sql", ".sh"}

def _kind_of(ext: str) -> str:
    e = ext.lower()
    if e in VIDEO_EXT: return "video"
    if e in AUDIO_EXT: return "audio"
    if e in IMAGE_EXT: return "image"
    if e in CODE_EXT:  return "code"
    return "docs"

def _safe_target(rel_path: str) -> Path:
    target = (WS_DIR / rel_path).resolve()
    if not str(target).startswith(str(WS_DIR.resolve())):
        raise HTTPException(400, "Invalid path")
    return target

def _file_obj(f: Path, emp_map: dict) -> dict:
    rel = f.relative_to(WS_DIR).as_posix()
    parts = rel.split("/")
    if len(parts) >= 3 and parts[0] == "employees":
        aid = parts[1].upper()
    else:
        guess = f.stem.split("_")[0].upper()
        aid = guess if guess in emp_map else "TEAM"
    st = f.stat()
    kind = _kind_of(f.suffix)
    preview = ""
    if kind in ("docs", "code") and st.st_size < 150000:
        try:
            preview = f.read_text(encoding="utf-8", errors="ignore")
        except Exception:
            preview = ""
    return {
        "rel_path": rel,
        "name": f.name,
        "agent_id": aid,
        "agent_name": emp_map.get(aid, "Team Workspace"),
        "kind": kind,
        "size_kb": round(st.st_size / 1024, 1),
        "mtime": st.st_mtime,
        "modified": datetime.fromtimestamp(st.st_mtime).strftime("%d-%b %I:%M %p"),
        "url": f"/api/ws-studio/media/{rel}",
        "preview": preview
    }

def _scan_all_files(emp_map: dict) -> list:
    items = []
    for f in WS_DIR.rglob("*"):
        if not f.is_file() or f.name in ("brain.json", "memory.md"):
            continue
        items.append(_file_obj(f, emp_map))
    items.sort(key=lambda x: x["mtime"], reverse=True)
    return items

@router.get("/api/ws-studio/files")
def api_ws_list_files():
    conn = get_conn()
    emp_map = {r["id"]: r["name"] for r in conn.execute("SELECT id, name FROM company_employees").fetchall()}
    conn.close()
    files = _scan_all_files(emp_map)
    return {"workspace_path": str(WS_DIR), "total": len(files), "files": files}

@router.get("/api/ws-studio/read")
def api_ws_read_file(rel_path: str):
    target = _safe_target(rel_path)
    if not target.exists() or not target.is_file():
        raise HTTPException(404, "File disk par nahi mili")
    conn = get_conn()
    emp_map = {r["id"]: r["name"] for r in conn.execute("SELECT id, name FROM company_employees").fetchall()}
    conn.close()
    return _file_obj(target, emp_map)

@router.get("/api/ws-studio/media/{rel_path:path}")
def api_ws_media(rel_path: str):
    target = _safe_target(rel_path)
    if not target.exists() or not target.is_file():
        raise HTTPException(404, "File nahi mili")
    mtype, _ = mimetypes.guess_type(str(target))
    return FileResponse(str(target), media_type=mtype or "application/octet-stream")

class SaveFileReq(BaseModel):
    rel_path: str
    content: str

@router.post("/api/ws-studio/save")
def api_ws_save(req: SaveFileReq):
    target = _safe_target(req.rel_path)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(req.content, encoding="utf-8")
    return {"ok": True, "rel_path": target.relative_to(WS_DIR).as_posix()}

class RenameReq(BaseModel):
    rel_path: str
    new_name: str

@router.post("/api/ws-studio/rename")
def api_ws_rename(req: RenameReq):
    src = _safe_target(req.rel_path)
    if not src.exists():
        raise HTTPException(404, "File nahi mili")
    clean = Path(req.new_name.strip()).name
    if not clean:
        raise HTTPException(400, "Invalid name")
    dst = src.parent / clean
    src.rename(dst)
    return {"ok": True, "rel_path": dst.relative_to(WS_DIR).as_posix(), "name": clean}

@router.post("/api/ws-studio/upload")
async def api_ws_upload(file: UploadFile = File(...), agent_id: str = Form("TEAM")):
    clean_name = Path(file.filename or "upload.bin").name
    if agent_id and agent_id != "TEAM":
        dest_dir = EMP_DIR / re.sub(r"[^A-Za-z0-9_-]", "", agent_id).upper() / "work"
    else:
        dest_dir = WS_DIR
    dest_dir.mkdir(parents=True, exist_ok=True)
    dest = dest_dir / clean_name
    dest.write_bytes(await file.read())
    return {"ok": True, "rel_path": dest.relative_to(WS_DIR).as_posix(), "name": clean_name}

class PathReq(BaseModel):
    rel_path: str = ""

@router.post("/api/ws-studio/delete")
def api_ws_delete(req: PathReq):
    target = _safe_target(req.rel_path)
    if target.exists() and target.is_file():
        target.unlink()
    return {"ok": True}

@router.post("/api/ws-studio/open-pc")
def api_ws_open_pc(req: PathReq):
    target = _safe_target(req.rel_path) if req.rel_path else WS_DIR
    os.startfile(str(target if target.exists() else WS_DIR))
    return {"ok": True}

class WsChatReq(BaseModel):
    agent_id: str
    message: str
    selected_file: str = ""
    voice_mode: bool = True

@router.post("/api/ws-studio/chat")
async def api_ws_chat(req: WsChatReq):
    msg = (req.message or "").strip()
    if not msg:
        raise HTTPException(400, "Message khali hai")

    conn = get_conn()
    emp_rows = conn.execute("SELECT * FROM company_employees").fetchall()
    emp_map = {r["id"]: r["name"] for r in emp_rows}
    emp = next((dict(r) for r in emp_rows if r["id"] == req.agent_id), None)
    conn.close()
    if not emp:
        raise HTTPException(404, "Employee nahi mila")

    all_files = _scan_all_files(emp_map)
    my_files = [f for f in all_files if f["agent_id"] == req.agent_id]
    low = msg.lower()

    wants_create = any(w in low for w in ["बनाओ", "लिखो", "बना दो", "लिख दो", "सेव करो", "banao", "likho", "create", "generate", "save"])
    ask_video  = any(w in low for w in ["वीडियो", "video", "mp4", "reel", "रील"])
    ask_audio  = any(w in low for w in ["ऑडियो", "गाना", "सॉन्ग", "audio", "song", "mp3", "music", "remix", "रीमिक्स"])
    ask_image  = any(w in low for w in ["फोटो", "इमेज", "थंबनेल", "image", "photo", "thumbnail", "poster", "png", "jpg"])
    ask_title  = any(w in low for w in ["टाइटल", "title", "tag", "टैग", "seo"])
    ask_script = any(w in low for w in ["स्क्रिप्ट", "script", "डायलाग", "hook", "हुक"])

    # Create & save real file right now if asked
    if wants_create and not (ask_video or ask_audio or ask_image):
        gen_prompt = (
            f"You are {emp['name']}, {emp['designation']} at Gautam AI Corp. "
            f"CEO asked: {msg}. Write the complete, ready-to-use deliverable cleanly in Hindi/Hinglish."
        )
        content, prov, cost = await ai_engine.generate_agent_reply(req.agent_id, gen_prompt, [], msg, voice_mode=False)
        dest_dir = EMP_DIR / req.agent_id / "work"
        dest_dir.mkdir(parents=True, exist_ok=True)
        tag = "Title_SEO" if ask_title else "Script" if ask_script else "Work"
        fname = f"{req.agent_id}_{tag}_{datetime.now().strftime('%H%M%S')}.txt"
        fpath = dest_dir / fname
        fpath.write_text(content, encoding="utf-8")
        created_obj = _file_obj(fpath, emp_map)
        return {
            "reply": f"जी, मैंने {fname} फाइल बनाकर अपने फोल्डर में सेव कर दी है और स्क्रीन पर खोल दी है — आप देख सकते हैं।",
            "provider": prov, "cost_inr": cost,
            "voice": emp.get("voice") or "hi-IN-MadhurNeural",
            "matched_files": [created_obj], "created_file": created_obj
        }

    # Strict matching: prioritize THIS employee's own files first! Never grab another employee's unrelated file.
    matched_files = []
    if ask_video:
        matched_files = [f for f in all_files if f["kind"] == "video"][:3]
    elif ask_audio:
        matched_files = [f for f in all_files if f["kind"] == "audio"][:3]
    elif ask_image:
        matched_files = [f for f in all_files if f["kind"] == "image"][:3]
    elif ask_title:
        matched_files = [f for f in my_files if any(k in f["name"].lower() for k in ("title", "seo", "tag"))]
    elif ask_script:
        matched_files = [f for f in my_files if any(k in f["name"].lower() for k in ("script", "hook"))]
    elif any(w in low for w in ["दिखाओ", "दिखा", "फाइल", "काम", "show", "file"]):
        matched_files = my_files[:3]

    my_names = [f["name"] for f in my_files[:6]]
    vid_names = [f["name"] for f in all_files if f["kind"] == "video"][:4]
    aud_names = [f["name"] for f in all_files if f["kind"] == "audio"][:4]
    img_names = [f["name"] for f in all_files if f["kind"] == "image"][:4]

    sys_p = (
        f"You are {emp['name']} ({req.agent_id}), {emp['designation']} at Gautam AI Corp inside Workspace Files Studio.\n"
        f"YOUR OWN SAVED FILES: {', '.join(my_names) or 'NONE'}\n"
        f"WORKSPACE VIDEOS: {', '.join(vid_names) or 'NONE'}\n"
        f"WORKSPACE AUDIO/SONGS: {', '.join(aud_names) or 'NONE'}\n"
        f"WORKSPACE IMAGES: {', '.join(img_names) or 'NONE'}\n"
        f"MATCHED FILES OPENED RIGHT NOW: {', '.join([m['name'] for m in matched_files]) or 'NONE'}\n\n"
        f"STRICT HONESTY RULE: Agar MATCHED FILES 'NONE' hai (jaise aapne abhi tak Title/Script/Video file nahi banayi), toh seedha imaandari se bolo: "
        f"'Abhi maine aisi koi file nahi banayi hai — agar aap bolein toh main abhi banakar save kar doon?' Kabhi kisi doosre employee ki file ko apna mat bolna. 1-2 short Hindi/Hinglish lines bolo."
    )
    reply, prov, cost = await ai_engine.generate_agent_reply(req.agent_id, sys_p, [], msg, voice_mode=req.voice_mode)

    return {
        "reply": reply, "provider": prov, "cost_inr": cost,
        "voice": emp.get("voice") or "hi-IN-MadhurNeural",
        "matched_files": matched_files, "created_file": None
    }