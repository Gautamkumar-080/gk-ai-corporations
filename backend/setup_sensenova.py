# -*- coding: utf-8 -*-
import sys, asyncio, py_compile
from pathlib import Path
sys.path.append("backend")

p = Path("backend/main.py")
code = p.read_text(encoding="utf-8")
if "ai_telemetry_router" not in code:
    code = code + "\nimport ai_telemetry_router as _atr\napp.include_router(_atr.router)\n"
    p.write_text(code, encoding="utf-8")

for f in ["backend/ai_engine.py", "backend/ai_telemetry_router.py", "backend/main.py"]:
    py_compile.compile(f, doraise=True)

import ai_engine
ai_engine.save_api_key("sensenova", "sk-h9QLPLV33NlIzzGn8sC9VIeSQdF6pRWe")
ai_engine.set_setting("primary_provider", "sensenova")
ai_engine.set_setting("sensenova_model", "SenseNova-6.9-Flash")
print("SenseNova API Key saved:", ai_engine.mask_key(ai_engine.get_api_key("sensenova")))

async def test_live():
    rep, prov, _ = await ai_engine.generate_agent_reply("ALEX", "You are Arjun.", [], "Say OK", voice_mode=True)
    st = ai_engine.get_active_ai_status()
    print(f"LIVE TEST -> Provider: {prov} | Model: {st['last_used']['model']} | Key: {st['last_used']['key_mask']} | Reply: {rep[:60]}")

asyncio.run(test_live())
