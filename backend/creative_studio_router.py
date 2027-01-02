# -*- coding: utf-8 -*-
import shutil, subprocess, urllib.parse
from datetime import datetime
from pathlib import Path
from fastapi import APIRouter, UploadFile, File, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel
import httpx
from PIL import Image, ImageEnhance, ImageFilter

router = APIRouter()
ROOT_DIR = Path(__file__).parent.parent
WS_DIR = ROOT_DIR / "workspace"
EDITOR_WORK = WS_DIR / "employees" / "EDITOR" / "work"
DESIGN_WORK = WS_DIR / "employees" / "DESIGN" / "work"
EDITOR_WORK.mkdir(parents=True, exist_ok=True)
DESIGN_WORK.mkdir(parents=True, exist_ok=True)

class VideoFXReq(BaseModel):
    input_rel_path: str
    slow_mo: float = 0.5          # 0.5 = 2x slow motion
    motion_blur: bool = True
    music_rel_path: str = ""      # Optional BGM mp3 path inside workspace

class PhotoGradeReq(BaseModel):
    input_rel_path: str
    preset: str = "snapseed_hdr"  # snapseed_hdr | cinematic | vibrant | moody

class AIImageReq(BaseModel):
    prompt: str
    width: int = 1280
    height: int = 720

@router.post("/api/creative/video-fx")
async def apply_video_fx(req: VideoFXReq):
    """Rohan (EDITOR): Real FFmpeg Slow-Motion + Motion Blur + Music Merge"""
    src = (WS_DIR / req.input_rel_path).resolve()
    if not src.is_file():
        return {"ok": False, "error": f"Video file nahi mili: {req.input_rel_path}"}
    if not shutil.which("ffmpeg"):
        return {"ok": False, "error": "System mein FFmpeg install nahi hai (winget install Gyan.FFmpeg)"}

    out_name = f"EDITOR_FX_{datetime.now().strftime('%H%M%S')}.mp4"
    out_path = EDITOR_WORK / out_name

    # Build FFmpeg video filter: Slow-Mo + Motion Blur
    vf_parts = []
    if req.slow_mo and req.slow_mo != 1.0:
        pts_mult = round(1.0 / max(0.25, min(2.0, req.slow_mo)), 2)
        vf_parts.append(f"setpts={pts_mult}*PTS")
    if req.motion_blur:
        vf_parts.append("tblend=all_mode=average,framestep=1")
    vf = ",".join(vf_parts) if vf_parts else "null"

    cmd = ["ffmpeg", "-y", "-i", str(src)]
    music_src = (WS_DIR / req.music_rel_path).resolve() if req.music_rel_path else None
    if music_src and music_src.is_file():
        cmd += ["-i", str(music_src), "-vf", vf, "-map", "0:v:0", "-map", "1:a:0", "-shortest", "-c:v", "libx264", "-preset", "fast", str(out_path)]
    else:
        cmd += ["-vf", vf, "-an", "-c:v", "libx264", "-preset", "fast", str(out_path)]

    proc = subprocess.run(cmd, capture_output=True, text=True, timeout=180)
    if proc.returncode != 0:
        return {"ok": False, "error": proc.stderr[-300:]}
    return {"ok": True, "agent": "EDITOR", "file": out_name, "rel_path": f"employees/EDITOR/work/{out_name}"}

@router.post("/api/creative/photo-grade")
async def photo_grade(req: PhotoGradeReq):
    """Maya (DESIGN): Snapseed/Photoshop-style Auto Color Grade & Enhance"""
    src = (WS_DIR / req.input_rel_path).resolve()
    if not src.is_file():
        return {"ok": False, "error": f"Photo nahi mili: {req.input_rel_path}"}

    img = Image.open(src).convert("RGB")
    if req.preset == "snapseed_hdr":
        img = ImageEnhance.Contrast(img).enhance(1.28)
        img = ImageEnhance.Color(img).enhance(1.32)
        img = ImageEnhance.Sharpness(img).enhance(1.45)
    elif req.preset == "cinematic":
        img = ImageEnhance.Contrast(img).enhance(1.35)
        img = ImageEnhance.Color(img).enhance(0.92)
        img = ImageEnhance.Brightness(img).enhance(0.95)
    elif req.preset == "vibrant":
        img = ImageEnhance.Color(img).enhance(1.5)
        img = ImageEnhance.Brightness(img).enhance(1.08)
    else:
        img = img.filter(ImageFilter.DETAIL)

    out_name = f"DESIGN_{req.preset.upper()}_{datetime.now().strftime('%H%M%S')}.jpg"
    out_path = DESIGN_WORK / out_name
    img.save(out_path, "JPEG", quality=95)
    return {"ok": True, "agent": "DESIGN", "file": out_name, "rel_path": f"employees/DESIGN/work/{out_name}"}

@router.post("/api/creative/ai-photo")
async def generate_ai_photo(req: AIImageReq):
    """Maya (DESIGN): 4K AI Photo / Thumbnail Generator saved to DESIGN Saved Work"""
    url = f"https://image.pollinations.ai/prompt/{urllib.parse.quote(req.prompt[:300])}?width={req.width}&height={req.height}&nologo=true"
    async with httpx.AsyncClient(timeout=45.0, follow_redirects=True) as client:
        r = await client.get(url)
        if r.status_code != 200 or len(r.content) < 5000:
            return {"ok": False, "error": "Image generation failed, try again"}
    out_name = f"DESIGN_AI_{datetime.now().strftime('%H%M%S')}.jpg"
    (DESIGN_WORK / out_name).write_bytes(r.content)
    return {"ok": True, "agent": "DESIGN", "file": out_name, "rel_path": f"employees/DESIGN/work/{out_name}"}

UPLOAD_DIR = WS_DIR / "uploads"
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

@router.post("/api/creative/upload")
async def upload_media(file: UploadFile = File(...)):
    safe_name = "".join(c if c.isalnum() or c in "._-" else "_" for c in (file.filename or "media.bin"))
    fname = f"{datetime.now().strftime('%H%M%S')}_{safe_name}"
    dest = UPLOAD_DIR / fname
    data = await file.read()
    dest.write_bytes(data)
    rel = f"uploads/{fname}"
    return {"ok": True, "filename": fname, "rel_path": rel, "url": f"/api/creative/file?rel_path={rel}"}

@router.get("/api/creative/file")
async def serve_creative_file(rel_path: str):
    target = (WS_DIR / rel_path).resolve()
    if not str(target).startswith(str(WS_DIR.resolve())) or not target.is_file():
        raise HTTPException(status_code=404, detail="File not found")
    return FileResponse(target)
