# -*- coding: utf-8 -*-
import py_compile
from pathlib import Path

p = Path("backend/main.py")
code = p.read_text(encoding="utf-8")
if "live_chat_router" not in code:
    code = code + "\nimport live_chat_router as _lcr\napp.include_router(_lcr.router)\n"
    p.write_text(code, encoding="utf-8")

for f in ["backend/ai_engine.py", "backend/voice_engine.py", "backend/live_chat_router.py", "backend/main.py"]:
    py_compile.compile(f, doraise=True)
print("All backend modules compiled cleanly with ZERO syntax errors!")
