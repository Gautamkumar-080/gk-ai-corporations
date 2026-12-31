# -*- coding: utf-8 -*-
import socket, httpx, asyncio
from pathlib import Path
from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel
import ai_engine

router = APIRouter()
ROOT_DIR = Path(__file__).parent.parent

def _get_lan_ip() -> str:
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except Exception:
        return "127.0.0.1"

@router.get("/mobile")
def serve_mobile_remote():
    f = ROOT_DIR / "frontend" / "mobile_remote.html"
    if not f.exists():
        raise HTTPException(404, "mobile_remote.html nahi mila")
    return FileResponse(str(f))

@router.get("/api/hub/status")
def api_hub_status():
    lan_ip = _get_lan_ip()
    mobile_url = f"http://{lan_ip}:8000/mobile"

    ig_tok = ai_engine.get_api_key("instagram_token")
    ig_uid = ai_engine.get_setting("instagram_user_id", "")
    yt_sec = ai_engine.get_setting("yt_client_secret_path", str(ROOT_DIR / "data" / "client_secret.json"))
    yt_tok_exists = (ROOT_DIR / "data" / "yt_token.json").exists()
    tg_tok = ai_engine.get_api_key("telegram_bot_token")
    tg_user = ai_engine.get_setting("telegram_bot_username", "")
    tg_chat = ai_engine.get_setting("telegram_chat_id", "")
    wa_direct = ai_engine.get_setting("wa_direct_number", "")
    wa_pid = ai_engine.get_setting("wa_phone_id", "")
    wa_tok = ai_engine.get_api_key("whatsapp_token")
    fb_pid = ai_engine.get_setting("fb_page_id", "")
    fb_tok = ai_engine.get_api_key("fb_page_token")
    dc_hook = ai_engine.get_api_key("discord_webhook")
    gmail_addr = ai_engine.get_setting("gmail_address", "")
    gmail_pass = ai_engine.get_api_key("gmail_app_password")
    x_tok = ai_engine.get_api_key("x_bearer_token")
    li_tok = ai_engine.get_api_key("linkedin_token")
    cloud_url = ai_engine.get_setting("cloud_host_url", "")

    connected_count = sum([
        1,
        1 if yt_tok_exists else 0,
        1 if (ig_tok and ig_uid) else 0,
        1 if tg_tok else 0,
        1 if (wa_direct or wa_tok) else 0,
        1 if (fb_pid and fb_tok) else 0,
        1 if dc_hook else 0,
        1 if (gmail_addr and gmail_pass) else 0,
        1 if x_tok else 0,
        1 if li_tok else 0,
        1 if cloud_url else 0
    ])

    return {
        "connected_count": connected_count,
        "total_channels": 11,
        "mobile_remote": {"lan_ip": lan_ip, "url": mobile_url, "cloud_url": cloud_url},
        "youtube": {"secret_exists": Path(yt_sec).exists() if yt_sec else False, "secret_path": yt_sec, "connected": yt_tok_exists},
        "instagram": {"connected": bool(ig_tok and ig_uid), "user_id": ig_uid, "token_mask": ai_engine.mask_key(ig_tok) if ig_tok else ""},
        "telegram": {"connected": bool(tg_tok), "bot_username": tg_user, "bot_link": f"https://t.me/{tg_user}" if tg_user else "", "chat_id": tg_chat, "token_mask": ai_engine.mask_key(tg_tok) if tg_tok else ""},
        "whatsapp": {"direct_number": wa_direct, "cloud_connected": bool(wa_pid and wa_tok), "phone_id": wa_pid, "token_mask": ai_engine.mask_key(wa_tok) if wa_tok else ""},
        "facebook": {"connected": bool(fb_pid and fb_tok), "page_id": fb_pid, "token_mask": ai_engine.mask_key(fb_tok) if fb_tok else ""},
        "discord": {"connected": bool(dc_hook), "mask": ai_engine.mask_key(dc_hook) if dc_hook else ""},
        "gmail": {"connected": bool(gmail_addr and gmail_pass), "address": gmail_addr},
        "social_extra": {"x_connected": bool(x_tok), "li_connected": bool(li_tok)}
    }

class HubSaveReq(BaseModel):
    channel: str
    data: dict

@router.post("/api/hub/save")
async def api_hub_save(req: HubSaveReq):
    c = req.channel.lower().strip()
    d = req.data or {}
    if c == "instagram":
        if d.get("user_id", "").strip(): ai_engine.set_setting("instagram_user_id", d["user_id"].strip())
        if d.get("token", "").strip(): ai_engine.save_api_key("instagram_token", d["token"].strip())
    elif c == "youtube":
        if d.get("secret_path", "").strip(): ai_engine.set_setting("yt_client_secret_path", d["secret_path"].strip())
    elif c == "telegram":
        tok = d.get("token", "").strip()
        if tok: ai_engine.save_api_key("telegram_bot_token", tok)
        if d.get("chat_id", "").strip(): ai_engine.set_setting("telegram_chat_id", d["chat_id"].strip())
        active_tok = tok or ai_engine.get_api_key("telegram_bot_token")
        if active_tok:
            try:
                async with httpx.AsyncClient(timeout=10.0) as client:
                    res = await client.get(f"https://api.telegram.org/bot{active_tok.strip()}/getMe")
                    js = res.json()
                    if js.get("ok") and js.get("result", {}).get("username"):
                        ai_engine.set_setting("telegram_bot_username", js["result"]["username"])
            except Exception:
                pass
            try:
                import telegram_bot_router as _tbr
                if _tbr._BOT_TASK is None or _tbr._BOT_TASK.done():
                    _tbr._BOT_TASK = asyncio.create_task(_tbr._polling_loop())
            except Exception:
                pass
    elif c == "whatsapp":
        if d.get("direct_number", "").strip(): ai_engine.set_setting("wa_direct_number", d["direct_number"].strip())
        if d.get("phone_id", "").strip(): ai_engine.set_setting("wa_phone_id", d["phone_id"].strip())
        if d.get("token", "").strip(): ai_engine.save_api_key("whatsapp_token", d["token"].strip())
    elif c == "facebook":
        if d.get("page_id", "").strip(): ai_engine.set_setting("fb_page_id", d["page_id"].strip())
        if d.get("token", "").strip(): ai_engine.save_api_key("fb_page_token", d["token"].strip())
    elif c == "discord":
        if d.get("webhook", "").strip(): ai_engine.save_api_key("discord_webhook", d["webhook"].strip())
    elif c == "gmail":
        if d.get("address", "").strip(): ai_engine.set_setting("gmail_address", d["address"].strip())
        if d.get("app_password", "").strip(): ai_engine.save_api_key("gmail_app_password", d["app_password"].strip())
    elif c == "social_extra":
        if d.get("x_token", "").strip(): ai_engine.save_api_key("x_bearer_token", d["x_token"].strip())
        if d.get("li_token", "").strip(): ai_engine.save_api_key("linkedin_token", d["li_token"].strip())
    elif c == "cloud":
        ai_engine.set_setting("cloud_host_url", d.get("cloud_url", "").strip())
    return {"ok": True, "status": api_hub_status()}

@router.post("/api/hub/test/telegram")
async def api_test_telegram():
    tok = ai_engine.get_api_key("telegram_bot_token")
    if not tok: raise HTTPException(400, "पहले Telegram Bot Token सेव करें।")
    async with httpx.AsyncClient(timeout=10.0) as client:
        js = (await client.get(f"https://api.telegram.org/bot{tok.strip()}/getMe")).json()
    if not js.get("ok"): raise HTTPException(400, f"Invalid Token: {js.get('description', 'Error')}")
    uname = js["result"].get("username", "")
    if uname: ai_engine.set_setting("telegram_bot_username", uname)
    return {"ok": True, "username": uname, "link": f"https://t.me/{uname}"}

@router.post("/api/hub/test/discord")
async def api_test_discord():
    hook = ai_engine.get_api_key("discord_webhook")
    if not hook: raise HTTPException(400, "पहले Discord Webhook URL सेव करें।")
    async with httpx.AsyncClient(timeout=10.0) as client:
        r = await client.post(hook.strip(), json={"content": "✅ **Gautam AI Corporation** Discord से कनेक्ट हो गया है!"})
    if r.status_code not in (200, 204): raise HTTPException(400, f"Discord error ({r.status_code})")
    return {"ok": True}