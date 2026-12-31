import v2_corp_engine as _v2
# -*- coding: utf-8 -*-
import os, time
from datetime import datetime
from pathlib import Path
from urllib.parse import quote
from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel
from database import get_conn
from ai_engine import generate_agent_reply

router = APIRouter()
_LAST_FOLDER_BY_EMP = {}

IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".webp", ".gif", ".bmp"}
MEDIA_EXTS = IMAGE_EXTS | {".mp4", ".webm", ".mov"}

class LiveChatReq(BaseModel):
    employee_id: str
    message: str
    voice_mode: bool = False

def _folder_map():
    home = Path.home()
    return {
        "Downloads": home / "Downloads",
        "Desktop": home / "Desktop",
        "Documents": home / "Documents",
        "Videos": home / "Videos",
        "Pictures": home / "Pictures",
        "Screenshots": home / "Pictures" / "Screenshots",
        "Workspace": Path(__file__).parent.parent / "workspace"
    }

def _is_safe_path(target: Path) -> bool:
    try:
        res = target.resolve()
        home = Path.home().resolve()
        proj = Path(__file__).parent.parent.resolve()
        return str(res).startswith(str(home)) or str(res).startswith(str(proj))
    except Exception:
        return False

def _save_conv(conn, emp_id: str, sender: str, message: str, provider: str = "", cost_inr: float = 0.0):
    try:
        cols = [r[1] for r in conn.execute("PRAGMA table_info(conversations)").fetchall()]
        data = {
            "employee_id": emp_id,
            "sender": sender,
            "message": message,
            "provider": provider,
            "cost_inr": cost_inr,
            "created_at": datetime.now().isoformat()
        }
        use_cols = [c for c in data if c in cols]
        q = f"INSERT INTO conversations ({', '.join(use_cols)}) VALUES ({', '.join(['?'] * len(use_cols))})"
        conn.execute(q, [data[c] for c in use_cols])
        conn.commit()
    except Exception:
        pass

def _read_folder(folder_label: str):
    roots = _folder_map()
    target = roots.get(folder_label, Path(folder_label))
    if not target.exists() or not target.is_dir():
        return None
    raw = []
    for p in target.iterdir():
        try:
            st = p.stat()
            ext = p.suffix.lower()
            is_img = p.is_file() and ext in IMAGE_EXTS
            raw.append((st.st_mtime, {
                "name": p.name,
                "path": str(p),
                "is_dir": p.is_dir(),
                "is_image": is_img,
                "ext": ext,
                "media_url": f"/api/pc/media?path={quote(str(p))}" if is_img else None,
                "size_mb": round(st.st_size / (1024 * 1024), 2) if p.is_file() else 0
            }))
        except Exception:
            pass
    raw.sort(key=lambda x: x[0], reverse=True)
    return {
        "folder_name": folder_label,
        "current_path": str(target),
        "total_count": len(raw),
        "items": [x[1] for x in raw[:35]]
    }

def _read_images(folder_label: str, limit: int = 24):
    roots = _folder_map()
    target = roots.get(folder_label, Path(folder_label))
    if not target.exists() or not target.is_dir():
        return []
    found = []
    for p in target.iterdir():
        if p.is_file() and p.suffix.lower() in IMAGE_EXTS:
            try:
                st = p.stat()
                found.append((st.st_mtime, {
                    "name": p.name,
                    "path": str(p),
                    "folder": folder_label,
                    "size_mb": round(st.st_size / (1024 * 1024), 2),
                    "modified": datetime.fromtimestamp(st.st_mtime).strftime("%d-%b %I:%M %p"),
                    "url": f"/api/pc/media?path={quote(str(p))}"
                }))
            except Exception:
                pass
    found.sort(key=lambda x: x[0], reverse=True)
    return [x[1] for x in found[:limit]]

def _detect_folder(emp_id: str, msg: str):
    low = msg.lower().strip()
    if any(neg in low for neg in ["mt do", "mat do", "nahi chahiye", "band karo", "band kr", "don't show", "dont show"]):
        return None, False
    fmap = {
        "Downloads": ["download", "downloads", "downlod"],
        "Desktop": ["desktop", "desctop"],
        "Documents": ["document", "documents"],
        "Videos": ["video", "videos"],
        "Pictures": ["picture", "pictures"],
        "Screenshots": ["screenshot", "screenshots"],
        "Workspace": ["workspace"]
    }
    matched = None
    for label, kws in fmap.items():
        if any(k in low for k in kws):
            matched = label
            break
    show_words = ["dikhao", "dikao", "dikha", "dekho", "check", "show", "list", "kholo", "khol", "open", "folder", "files", "kya hai"]
    open_words = ["kholo", "khol", "open", "explorer"]
    if matched and any(w in low for w in show_words):
        _LAST_FOLDER_BY_EMP[emp_id] = matched
        return matched, any(w in low for w in open_words)
    if any(w in low for w in ["muje dikao", "mujhe dikhao", "dikao", "dikhao", "folder dikha"]) and len(low) <= 40:
        return _LAST_FOLDER_BY_EMP.get(emp_id, "Downloads"), any(w in low for w in open_words)
    return None, False

def _detect_image_request(emp_id: str, msg: str):
    low = msg.lower().strip()
    if any(neg in low for neg in ["mt do", "mat do", "nahi chahiye", "band karo", "band kr"]):
        return None
    # Ignore explicit AI creation requests so user can still discuss ideas if needed
    pic_words = ["pic", "pics", "photo", "photos", "image", "images", "img", "poster", "thumbnail", "screenshot", "tasveer"]
    if not any(w in low for w in pic_words):
        return None

    fmap = {
        "Screenshots": ["screenshot", "screenshots"],
        "Pictures": ["picture", "pictures"],
        "Desktop": ["desktop"],
        "Workspace": ["workspace"],
        "Downloads": ["download", "downloads"]
    }
    chosen_folder = None
    for label, kws in fmap.items():
        if any(k in low for k in kws):
            chosen_folder = label
            break

    search_order = [chosen_folder] if chosen_folder else []
    last_f = _LAST_FOLDER_BY_EMP.get(emp_id)
    for f in [last_f, "Downloads", "Pictures", "Screenshots", "Desktop", "Workspace"]:
        if f and f not in search_order:
            search_order.append(f)

    single_mode = any(k in low for k in ["ak", "ek", "1", "bas", "one", "latest", "sirf", "only"])
    for fl in search_order:
        imgs = _read_images(fl, limit=24)
        if imgs:
            _LAST_FOLDER_BY_EMP[emp_id] = fl
            return {
                "folder_name": fl,
                "single_mode": single_mode,
                "total_count": len(imgs),
                "items": imgs
            }
    return None

@router.get("/api/pc/media")
def serve_pc_media(path: str):
    target = Path(path)
    if not target.exists() or not target.is_file():
        raise HTTPException(404, "File nahi mili")
    if target.suffix.lower() not in MEDIA_EXTS or not _is_safe_path(target):
        raise HTTPException(403, "Access allowed nahi hai")
    return FileResponse(str(target))

@router.get("/api/pc/images")
def list_pc_images(folder: str = "Downloads", limit: int = 24):
    imgs = _read_images(folder, limit=limit)
    return {"folder_name": folder, "total_count": len(imgs), "items": imgs}

@router.post("/api/chat/live")
async def live_cabin_chat(req: LiveChatReq):
    t0 = time.perf_counter()
    conn = get_conn()
    emp = conn.execute("SELECT * FROM company_employees WHERE id=?", (req.employee_id,)).fetchone()
    if not emp:
        conn.close()
        raise HTTPException(404, "Employee nahi mila")

    low = req.message.lower().strip()

    # 1. Instant Fast-Path: Live Photo / Picture Viewer (0.03s, zero AI error!)
    img_payload = _detect_image_request(req.employee_id, req.message)
    if img_payload:
        first_pic = img_payload["items"][0]
        if img_payload["single_mode"]:
            reply = f"Ji Gautam Sir, aapke {img_payload['folder_name']} folder se latest pic '{first_pic['name']}' neeche dikh rahi hai. Zoom ya baaki photos dekhne ke liye buttons use kar sakte hain."
        else:
            reply = f"Ji Gautam Sir, aapke {img_payload['folder_name']} folder mein {img_payload['total_count']} photos mili hain. Neeche live preview khol diya hai."
        _save_conv(conn, req.employee_id, "owner", req.message, "", 0.0)
        _save_conv(conn, req.employee_id, "employee", reply, "pc-photo", 0.0)
        conn.close()
        return {
            "reply": reply, "provider": "pc-photo", "cost_inr": 0.0,
            "voice": emp["voice"], "latency_ms": round((time.perf_counter() - t0) * 1000),
            "folder_view": None, "youtube_view": None, "image_view": img_payload
        }

    # 2. Instant Fast-Path: Laptop Folder Viewer (0.05s)
    flabel, should_open = _detect_folder(req.employee_id, req.message)
    if flabel:
        fv = _read_folder(flabel)
        if fv:
            if should_open:
                try:
                    os.startfile(fv["current_path"])
                except Exception:
                    pass
            top = ", ".join([x["name"] for x in fv["items"][:2]]) if fv["items"] else "folder abhi khali hai"
            reply = f"Ji Gautam Sir, aapka {flabel} folder khol diya hai, total {fv['total_count']} items hain. Sabse nayi file {top} hai."
            _save_conv(conn, req.employee_id, "owner", req.message, "", 0.0)
            _save_conv(conn, req.employee_id, "employee", reply, "pc-live", 0.0)
            conn.close()
            return {
                "reply": reply, "provider": "pc-live", "cost_inr": 0.0,
                "voice": emp["voice"], "latency_ms": round((time.perf_counter() - t0) * 1000),
                "folder_view": fv, "youtube_view": None, "image_view": None
            }

    # 3. Instant Fast-Path: Live YouTube India Trending
    if "youtube" in low and "trending" in low:
        try:
            import youtube_engine
            yt = youtube_engine.yt_trending("IN", 6)
            if yt.get("ok") and yt.get("items"):
                top1 = yt["items"][0]
                reply = f"Ji Gautam Sir, abhi India YouTube Trending number 1 par {top1['channel']} ka video chal raha hai. Neeche poori live trending list dikh rahi hai."
                _save_conv(conn, req.employee_id, "owner", req.message, "", 0.0)
                _save_conv(conn, req.employee_id, "employee", reply, "yt-live", 0.0)
                conn.close()
                return {
                    "reply": reply, "provider": "yt-live", "cost_inr": 0.0,
                    "voice": emp["voice"], "latency_ms": round((time.perf_counter() - t0) * 1000),
                    "folder_view": None, "youtube_view": yt["items"], "image_view": None
                }
        except Exception:
            pass

    # 4. Normal / Live Human Voice AI Reply
    hist_rows = conn.execute(
        "SELECT sender, message FROM conversations WHERE employee_id=? ORDER BY id DESC LIMIT 4",
        (req.employee_id,)
    ).fetchall()
    hist = [{"role": "user" if r["sender"] == "owner" else "assistant", "content": r["message"]} for r in reversed(hist_rows)]

    # V2 Direct Integration inside existing Cabin Chat
    sec = _v2._get_sec_map(conn)
    if sec.get("emergency_stop") == "1":
        conn.close()
        return {
            "reply": "Emergency Stop ???? ??? ??? Resume ??? ????? ??? ?? ???? ?????",
            "provider": "stopped", "cost_inr": 0.0, "voice": emp["voice"],
            "latency_ms": 1, "folder_view": None, "youtube_view": None, "image_view": None
        }
    pers = conn.execute("SELECT traits FROM v2_personalities WHERE agent_id=?", (req.employee_id,)).fetchone()
    mem_ctx = _v2._retrieve_relevant_memory(conn, req.employee_id, req.message)
    v2_prompt = (
        (emp["system_prompt"] or "") +
        f"\nPERSONALITY: {pers['traits'] if pers else 'Professional and helpful'}" +
        f"\nRELEVANT MEMORY:\n{mem_ctx}" +
        "\nRULE: Natural Hindi/Hinglish mein baat karo, baar-baar 'Sir' ya 'How can I help you?' mat bolo. Fake files ya fake progress kabhi mat banao."
    )
    reply, prov, cost = await generate_agent_reply(
        req.employee_id, v2_prompt, hist, req.message, voice_mode=req.voice_mode
    )
    try:
        conn.execute(
            "INSERT INTO v2_memory (scope, agent_id, project_tag, content, source, created_at) VALUES ('short_term', ?, ?, ?, 'cabin_chat', ?)",
            (req.employee_id, emp["department"], f"CEO: {req.message[:120]} -> {emp['name']}: {reply[:160]}", datetime.now().strftime("%d-%b-%Y %I:%M %p"))
        )
    except Exception:
        pass
    _save_conv(conn, req.employee_id, "owner", req.message, "", 0.0)
    _save_conv(conn, req.employee_id, "employee", reply, prov, cost)
    conn.close()

    return {
        "reply": reply, "provider": prov, "cost_inr": cost,
        "voice": emp["voice"], "latency_ms": round((time.perf_counter() - t0) * 1000),
        "folder_view": None, "youtube_view": None, "image_view": None
    }
