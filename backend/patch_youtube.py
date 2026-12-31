# -*- coding: utf-8 -*-
import py_compile
from pathlib import Path

main_path = Path("backend/main.py")
code = main_path.read_text(encoding="utf-8")

yt_routes = '''

# === YOUTUBE DATA API V3 LIVE ENGINE ROUTES ===
import youtube_engine as _yt_eng
from pydantic import BaseModel as _YtBaseModel

class _YtKeyReq(_YtBaseModel):
    api_key: str

@app.get("/api/youtube/status")
def yt_api_status():
    k = _yt_eng.get_yt_key()
    oauth_ok = (Path(__file__).parent.parent / "data" / "client_secret.json").exists()
    masked = (k[:6] + "..." + k[-4:]) if k and len(k) > 10 else None
    return {"api_key_set": bool(k), "masked_key": masked, "oauth_upload_ready": oauth_ok}

@app.post("/api/youtube/key")
def yt_save_key_api(req: _YtKeyReq):
    if not req.api_key.strip():
        raise HTTPException(400, "Key khali hai")
    _yt_eng.save_yt_key(req.api_key.strip())
    return {"status": "saved"}

@app.post("/api/youtube/test")
def yt_test_api():
    return _yt_eng.yt_test()

@app.get("/api/youtube/trending")
def yt_trending_api(region: str = "IN"):
    return _yt_eng.yt_trending(region=region, limit=8)

@app.get("/api/youtube/search")
def yt_search_api(q: str):
    return _yt_eng.yt_search(q, limit=8)

@app.get("/api/youtube/channel")
def yt_channel_api(q: str):
    return _yt_eng.yt_channel(q)

_prev_laptop_ctx = globals().get("get_live_laptop_context")
if _prev_laptop_ctx:
    def get_live_laptop_context(msg: str) -> str:
        base = _prev_laptop_ctx(msg) or ""
        try:
            yt_ctx = _yt_eng.get_live_youtube_context(msg)
            if yt_ctx:
                return (base + "\\n\\n" + yt_ctx).strip()
        except Exception:
            pass
        return base
'''

if "def yt_api_status" not in code:
    code = code + "\n" + yt_routes
    main_path.write_text(code, encoding="utf-8")

py_compile.compile("backend/youtube_engine.py", doraise=True)
py_compile.compile(str(main_path), doraise=True)
print("Backend YouTube integration syntax PASSED!")
