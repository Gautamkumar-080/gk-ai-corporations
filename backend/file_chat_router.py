# -*- coding: utf-8 -*-
from pathlib import Path
from datetime import datetime
from fastapi import APIRouter
from pydantic import BaseModel
import ai_engine

router = APIRouter()
ROOT_DIR = Path(__file__).resolve().parent.parent
WS_DIR = ROOT_DIR / "workspace"

class FileChatReq(BaseModel):
    filename: str
    employee: str = "JARVIS"
    question: str
    modify: bool = False

def _find_workspace_file(filename: str):
    name = (filename or "").strip()
    if not name:
        return None
    for p in WS_DIR.rglob("*"):
        if p.is_file() and p.name.lower() == name.lower():
            return p
    return None

@router.post("/api/file-chat/ask")
async def file_chat_ask(req: FileChatReq):
    target = _find_workspace_file(req.filename)
    if not target:
        return {"ok": False, "error": f"फाइल '{req.filename}' workspace में नहीं मिली।"}

    is_text = target.suffix.lower() in (".txt", ".md", ".html", ".css", ".js", ".py", ".json", ".csv")
    content = target.read_text(encoding="utf-8", errors="ignore")[:4000] if is_text else f"[Binary Media File: {target.name}, Size: {round(target.stat().st_size/1024, 1)} KB]"

    emp = (req.employee or "JARVIS").strip().upper()

    if req.modify and is_text:
        sys_p = (
            f"You are {emp} at Gautam AI Corporation. CEO Gautam wants you to MODIFY the file '{target.name}'. "
            "Return ONLY the complete updated file content without markdown fences or extra chatter."
        )
        prompt = f"CURRENT FILE CONTENT:\n{content}\n\nCEO MODIFICATION REQUEST:\n{req.question}"
        new_text, prov, _ = await ai_engine.generate_agent_reply(emp, sys_p, [], prompt, voice_mode=False)
        if prov == "fast-fallback" or not new_text or len(new_text.strip()) < 5:
            return {"ok": False, "error": "AI API अभी जवाब नहीं दे रही (Timeout), इसलिए फाइल नहीं बदली गई।"}

        # Save .bak backup before overwriting
        bak = target.with_suffix(target.suffix + f".bak_{datetime.now().strftime('%H%M%S')}")
        bak.write_text(content, encoding="utf-8")
        target.write_text(new_text.strip(), encoding="utf-8")
        return {
            "ok": True,
            "modified": True,
            "backup": bak.name,
            "reply": f"✅ फाइल '{target.name}' को आपके हिसाब से मॉडिफाई करके सेव कर दिया गया है! (बैकअप: {bak.name})",
            "new_content": new_text.strip()
        }

    sys_p = (
        f"You are {emp} at Gautam AI Corporation. CEO Gautam is asking you about the file '{target.name}' that was created. "
        "Explain clearly in friendly Hindi/Hinglish: what this file is, why it was created, and if there is any issue in it."
    )
    prompt = f"FILE NAME: {target.name}\nFILE CONTENT:\n{content}\n\nCEO QUESTION:\n{req.question}"
    reply, prov, _ = await ai_engine.generate_agent_reply(emp, sys_p, [], prompt, voice_mode=False)
    return {
        "ok": True,
        "modified": False,
        "provider": prov,
        "reply": (reply or "जी सर, इस फाइल के बारे में बताइए क्या बदलना है?").strip()
    }