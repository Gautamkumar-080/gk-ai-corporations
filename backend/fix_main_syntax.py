# -*- coding: utf-8 -*-
import re, py_compile
from pathlib import Path

p = Path("backend/main.py")
code = p.read_text(encoding="utf-8")

code = re.sub(
    r'pc_ctx\s*=\s*\(get_live_laptop_context\(req\.message\)\s*\+\s*"[\r\n]+"\s*\+\s*get_live_hr_context\(req\.message\)\)\.strip\(\)',
    'pc_ctx = (get_live_laptop_context(req.message) + chr(10) + get_live_hr_context(req.message)).strip()',
    code
)
code = re.sub(
    r'sys_p\s*=\s*emp\["system_prompt"\]\s*\+\s*\(f"[\s\S]*?\[REAL-TIME DATA\]:[\s\S]*?\{pc_ctx\}"\s*if\s*pc_ctx\s*else\s*""\)',
    'sys_p = emp["system_prompt"] + (chr(10)*2 + "[REAL-TIME DATA]:" + chr(10) + pc_ctx if pc_ctx else "")',
    code
)

p.write_text(code, encoding="utf-8")
py_compile.compile(str(p), doraise=True)
print("SyntaxError fix ho gaya! backend/main.py bilkul OK hai.")
