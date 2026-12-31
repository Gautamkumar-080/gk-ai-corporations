# -*- coding: utf-8 -*-
import os, shutil
from pathlib import Path
from google.oauth2.credentials import Credentials
from google.auth.transport.requests import Request
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload

ROOT_DIR = Path(__file__).parent.parent
DATA_DIR = ROOT_DIR / "data"
SECRET_FILE = DATA_DIR / "client_secret.json"
TOKEN_FILE = DATA_DIR / "yt_token.json"

SCOPES = [
    "https://www.googleapis.com/auth/youtube.upload",
    "https://www.googleapis.com/auth/youtube.readonly"
]

def _ensure_secret_file():
    if SECRET_FILE.exists():
        return True
    dl_dir = Path.home() / "Downloads"
    if dl_dir.exists():
        matches = sorted(dl_dir.glob("client_secret*.json"), key=lambda x: x.stat().st_mtime, reverse=True)
        if matches:
            DATA_DIR.mkdir(parents=True, exist_ok=True)
            shutil.copy2(matches[0], SECRET_FILE)
            return True
    return False

def _load_creds():
    if not TOKEN_FILE.exists():
        return None
    try:
        creds = Credentials.from_authorized_user_file(str(TOKEN_FILE), SCOPES)
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
            TOKEN_FILE.write_text(creds.to_json(), encoding="utf-8")
        return creds if creds and creds.valid else None
    except Exception:
        return None

def get_oauth_status():
    secret_ok = _ensure_secret_file()
    creds = _load_creds()
    if not creds:
        return {"secret_ready": secret_ok, "connected": False, "channel": None}
    try:
        yt = build("youtube", "v3", credentials=creds)
        res = yt.channels().list(part="snippet,statistics", mine=True).execute()
        items = res.get("items", [])
        if items:
            ch = items[0]
            sn = ch.get("snippet", {})
            st = ch.get("statistics", {})
            return {
                "secret_ready": secret_ok,
                "connected": True,
                "channel": {
                    "id": ch.get("id"),
                    "title": sn.get("title", ""),
                    "handle": sn.get("customUrl", ""),
                    "subscribers": int(st.get("subscriberCount", 0) or 0),
                    "views": int(st.get("viewCount", 0) or 0),
                    "videos": int(st.get("videoCount", 0) or 0)
                }
            }
        return {"secret_ready": secret_ok, "connected": True, "channel": {"title": "Connected (No YouTube channel found on this Gmail)"}}
    except Exception as e:
        return {"secret_ready": secret_ok, "connected": False, "channel": None, "error": str(e)[:150]}

def connect_channel():
    if not _ensure_secret_file():
        return {"ok": False, "detail": "data/client_secret.json nahi mila! Pehle Google Cloud mein 'Download JSON' par click karein."}
    try:
        flow = InstalledAppFlow.from_client_secrets_file(str(SECRET_FILE), SCOPES)
        creds = flow.run_local_server(port=0, open_browser=True, prompt="consent")
        DATA_DIR.mkdir(parents=True, exist_ok=True)
        TOKEN_FILE.write_text(creds.to_json(), encoding="utf-8")
        st = get_oauth_status()
        ch_name = (st.get("channel") or {}).get("title", "Your Channel")
        return {"ok": True, "detail": f"YouTube Channel connected: {ch_name}", "status": st}
    except Exception as e:
        return {"ok": False, "detail": f"OAuth Error: {str(e)[:180]}"}

def disconnect_channel():
    if TOKEN_FILE.exists():
        TOKEN_FILE.unlink()
    return {"ok": True, "detail": "YouTube channel disconnect ho gaya."}

def list_local_videos():
    exts = {".mp4", ".mkv", ".mov", ".avi", ".webm"}
    found = []
    for folder in ["Videos", "Downloads", "Desktop"]:
        p = Path.home() / folder
        if p.exists():
            for f in p.iterdir():
                if f.is_file() and f.suffix.lower() in exts:
                    try:
                        found.append((f.stat().st_mtime, {
                            "name": f.name,
                            "folder": folder,
                            "path": str(f),
                            "size_mb": round(f.stat().st_size / (1024 * 1024), 2)
                        }))
                    except Exception:
                        pass
    found.sort(key=lambda x: x[0], reverse=True)
    return [x[1] for x in found[:25]]

def upload_video(file_path: str, title: str, description: str = "", tags: str = "", privacy: str = "private"):
    creds = _load_creds()
    if not creds:
        return {"ok": False, "detail": "Pehle 'Connect My YouTube Channel' dabakar login karein."}
    vp = Path(file_path.strip().strip('"'))
    if not vp.exists() or not vp.is_file():
        return {"ok": False, "detail": f"Video file nahi mili: {vp}"}
    privacy_clean = privacy if privacy in ("private", "unlisted", "public") else "private"
    tag_list = [t.strip() for t in tags.split(",") if t.strip()]
    try:
        yt = build("youtube", "v3", credentials=creds)
        body = {
            "snippet": {
                "title": title.strip()[:100],
                "description": description.strip(),
                "tags": tag_list,
                "categoryId": "22"
            },
            "status": {
                "privacyStatus": privacy_clean,
                "selfDeclaredMadeForKids": False
            }
        }
        media = MediaFileUpload(str(vp), chunksize=-1, resumable=True)
        req = yt.videos().insert(part="snippet,status", body=body, media_body=media)
        resp = None
        while resp is None:
            _, resp = req.next_chunk()
        vid = resp.get("id", "")
        return {
            "ok": True,
            "video_id": vid,
            "url": f"https://www.youtube.com/watch?v={vid}",
            "detail": f"Upload complete ({privacy_clean})! Video URL: https://www.youtube.com/watch?v={vid}"
        }
    except Exception as e:
        return {"ok": False, "detail": f"Upload Error: {str(e)[:200]}"}
