# -*- coding: utf-8 -*-
import py_compile
from pathlib import Path

p = Path("backend/main.py")
code = p.read_text(encoding="utf-8")
if "command_hq_router" not in code:
    code = code + "\nimport command_hq_router as _chq\napp.include_router(_chq.router)\n"
    p.write_text(code, encoding="utf-8")

py_compile.compile("backend/command_hq_router.py", doraise=True)
py_compile.compile(str(p), doraise=True)
print("Backend command_hq_router mounted & PASSED syntax check!")
