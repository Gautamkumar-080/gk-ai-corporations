# -*- coding: utf-8 -*-
import sys, asyncio, py_compile
sys.path.append("backend")
py_compile.compile("backend/ai_engine.py", doraise=True)
import ai_engine

async def main():
    k = ai_engine.get_api_key("gemini")
    if not k:
        print("WARNING: Gemini API key saved nahi hai!")
        return
    mods = ai_engine._discover_models_sync(k, "v1beta")
    print("Discovered top Gemini models:", mods[:8])
    try:
        txt, prov, mod, cost = await ai_engine.call_gemini([{"role": "user", "content": "Reply only OK"}], k, max_tokens=20)
        print(f"SUCCESS! Live Working Model: {mod} | Reply: {txt}")
    except Exception as e:
        print("Gemini Live Test Error:", e)

asyncio.run(main())
