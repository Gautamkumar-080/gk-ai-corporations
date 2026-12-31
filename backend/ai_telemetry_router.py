# -*- coding: utf-8 -*-
from fastapi import APIRouter
from pydantic import BaseModel
import ai_engine

router = APIRouter()

class AiConfigReq(BaseModel):
    primary_provider: str = ""
    sensenova_api_key: str = ""
    sensenova_base_url: str = ""
    sensenova_model: str = ""

@router.get("/api/ai/status")
def api_ai_status():
    return ai_engine.get_active_ai_status()

@router.post("/api/ai/config")
def api_ai_config(req: AiConfigReq):
    if req.primary_provider.strip():
        ai_engine.set_setting("primary_provider", req.primary_provider.strip().lower())
    if req.sensenova_api_key.strip():
        ai_engine.save_api_key("sensenova", req.sensenova_api_key.strip())
    if req.sensenova_base_url.strip():
        ai_engine.set_setting("sensenova_base_url", req.sensenova_base_url.strip())
    if req.sensenova_model.strip():
        ai_engine.set_setting("sensenova_model", req.sensenova_model.strip())
    return ai_engine.get_active_ai_status()

@router.post("/api/ai/test")
async def api_ai_test():
    reply, prov, cost = await ai_engine.generate_agent_reply(
        "ALEX",
        "You are Arjun at Gautam AI Corp.",
        [],
        "Reply in 4 words: API connection working fine.",
        voice_mode=True
    )
    return {
        "ok": prov != "offline",
        "reply": reply,
        "status": ai_engine.get_active_ai_status()
    }
