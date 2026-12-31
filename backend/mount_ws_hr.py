# -*- coding: utf-8 -*-
import py_compile
from pathlib import Path

p = Path("backend/main.py")
code = p.read_text(encoding="utf-8")
if "workspace_hr_router" not in code:
    code = code + "\nimport workspace_hr_router as _whr\napp.include_router(_whr.router)\n"
    p.write_text(code, encoding="utf-8")

py_compile.compile("backend/workspace_hr_router.py", doraise=True)
py_compile.compile(str(p), doraise=True)
print("Backend workspace_hr_router mounted & syntax PASSED!")
