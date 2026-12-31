# -*- coding: utf-8 -*-
import os, json, asyncio, httpx
from pathlib import Path
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload
import ai_engine

router = APIRouter()
ROOT_DIR = Path(__file__).parent.parent
DATA_DIR = ROOT_DIR / "data"
WS_DIR = ROOT_DIR / "workspace"
DATA_DIR.mkdir(parents=True, exist_ok=True)

TOKEN_FILE = DATA_DIR / "yt_token.json"
SCOPES = [
    "https://www.googleapis.com/auth/youtube.upload",
    "https://www.googleapis.com/auth/youtube.readonly"
]

def _secret_path() -> Path:
    p = ai_engine.get_setting("yt_client_secret_path", str(DATA_DIR / "client_secret.json"))
    return Path(p) if p else (DATA_DIR / "client_secret.json")

def _get_valid_creds():
    creds = None
    if TOKEN_FILE.exists():
        try:
            creds = Credentials.from_authorized_user_file(str(TOKEN_FILE), SCOPES)
        except Exception:
            creds = None
    if creds and creds.expired and creds.refresh_token:
        try:
            creds.refresh(Request())
            TOKEN_FILE.write_text(creds.to_json(), encoding="utf-8")
        except Exception:
            creds = None
    return creds if (creds and creds.valid) else None

@router.get("/api/yt/status")
def api_yt_status():
    sec = _secret_path()
    creds = _get_valid_creds()
    info = {
        "secret_exists": sec.exists(),
        "secret_path": str(sec),
        "connected": False,
        "channel_title": "",
        "subscribers": ""
    }
    if creds:
        try:
            yt = build("youtube", "v3", credentials=creds)
            res = yt.channels().list(part="snippet,statistics", mine=True).execute()
            items = res.get("items", [])
            if items:
                info["connected"] = True
                info["channel_title"] = items[0]["snippet"].get("title", "Connected Channel")
                info["subscribers"] = items[0]["statistics"].get("subscriberCount", "0")
        except Exception:
            info["connected"] = True
            info["channel_title"] = "YouTube Connected"
    return info

def _run_oauth_flow(sec_path: str):
    raw = json.loads(Path(sec_path).read_text(encoding="utf-8-sig"))
    if "installed" not in raw and "web" in raw:
        raise ValueError("Aapki client_secret.json 'Web application' wali hai. Google Cloud Console se 'Desktop app' wali OAuth JSON download karke replace karein.")
    flow = InstalledAppFlow.from_client_secrets_file(sec_path, SCOPES)
    # Fixed port 8090 + force Windows browser open
    creds = flow.run_local_server(port=8090, prompt="consent", open_browser=True, timeout_seconds=120)
    TOKEN_FILE.write_text(creds.to_json(), encoding="utf-8")
    return True

@router.post("/api/yt/connect")
async def api_yt_connect():
    sec = _secret_path()
    if not sec.exists():
        raise HTTPException(400, f"client_secret.json nahi mila: {sec}")
    if _get_valid_creds():
        return {"ok": True, "message": "YouTube already connected!", "status": api_yt_status()}

    loop = asyncio.get_event_loop()
    try:
        await loop.run_in_executor(None, _run_oauth_flow, str(sec))
    except Exception as e:
        raise HTTPException(400, f"YouTube Connect Error: {str(e)[:240]}")
    return {"ok": True, "message": "YouTube Studio Auto-Connected!", "status": api_yt_status()}

@router.post("/api/yt/disconnect")
def api_yt_disconnect():
    if TOKEN_FILE.exists():
        TOKEN_FILE.unlink()
    return {"ok": True, "status": api_yt_status()}

class YtUploadReq(BaseModel):
    video_rel_path: str
    title: str
    description: str = "Uploaded via Gautam AI Corporation"
    tags: list[str] = ["GautamAI", "Shorts"]
    privacy: str = "private"

@router.post("/api/yt/upload")
def api_yt_upload(req: YtUploadReq):
    creds = _get_valid_creds()
    if not creds:
        raise HTTPException(401, "YouTube connected nahi hai. Pehle 'Auto Connect YouTube' dabayein.")
    src = (WS_DIR / req.video_rel_path).resolve()
    if not str(src).startswith(str(WS_DIR.resolve())) or not src.exists():
        raise HTTPException(404, "Video file workspace mein nahi mili")
    yt = build("youtube", "v3", credentials=creds)
    body = {
        "snippet": {"title": req.title.strip()[:95], "description": req.description.strip(), "tags": req.tags, "categoryId": "22"},
        "status": {"privacyStatus": req.privacy if req.privacy in ("private", "unlisted", "public") else "private"}
    }
    media = MediaFileUpload(str(src), chunksize=-1, resumable=True)
    resp = yt.videos().insert(part="snippet,status", body=body, media_body=media).execute()
    vid_id = resp.get("id", "")
    return {"ok": True, "video_id": vid_id, "url": f"https://youtu.be/{vid_id}" if vid_id else ""}

# --- INSTAGRAM 1-CLICK AUTO-LINK (Auto-fetches Business ID & Username from Token!) ---
class IgAutoReq(BaseModel):
    access_token: str

@router.post("/api/ig/auto-link")
async def api_ig_auto_link(req: IgAutoReq):
    tok = (req.access_token or "").strip()
    if len(tok) < 20:
        raise HTTPException(400, "Valid Instagram/Meta Access Token paste karein.")
    async with httpx.AsyncClient(timeout=15.0) as client:
        r = await client.get(
            "https://graph.facebook.com/v20.0/me/accounts",
            params={"fields": "name,instagram_business_account{id,username}", "access_token": tok}
        )
        js = r.json()
    if "error" in js:
        raise HTTPException(400, f"Meta Token Error: {js['error'].get('message', 'Invalid token')}")

    ig_id, ig_user = "", ""
    for page in js.get("data", []):
        ig = page.get("instagram_business_account")
        if ig and ig.get("id"):
            ig_id = ig["id"]
            ig_user = ig.get("username", page.get("name", "Instagram"))
            break

    if not ig_id:
        raise HTTPException(400, "Is token ke saath koi linked Instagram Business/Creator account nahi mila. Pehle Insta ko Facebook Page se link karein.")

    ai_engine.set_setting("instagram_user_id", ig_id)
    ai_engine.set_setting("instagram_username", ig_user)
    ai_engine.save_api_key("instagram_token", tok)
    return {"ok": True, "user_id": ig_id, "username": ig_user}