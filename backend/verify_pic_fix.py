# -*- coding: utf-8 -*-
import sys, asyncio, py_compile
sys.path.append("backend")
for f in ["backend/ai_engine.py", "backend/live_chat_router.py", "backend/main.py"]:
    py_compile.compile(f, doraise=True)
print("Backend syntax PASSED!")

import ai_engine
async def probe():
    k = ai_engine.get_api_key("gemini")
    if not k:
        print("Gemini API key missing!")
        return
    try:
        txt, prov, mod, cost = await ai_engine.call_gemini([{"role": "user", "content": "Say OK"}], k, max_tokens=15)
        print(f"LOCKED WORKING GEMINI MODEL: {mod} | Test Reply: {txt}")
    except Exception as e:
        print("Gemini Probe Error:", e)
asyncio.run(probe())
