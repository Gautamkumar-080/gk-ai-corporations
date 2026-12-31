# -*- coding: utf-8 -*-
import py_compile
from pathlib import Path

# Mount employee_brain_router in main.py
mp = Path("backend/main.py")
mcode = mp.read_text(encoding="utf-8")
if "employee_brain_router" not in mcode:
    mcode = mcode + "\nimport employee_brain_router as _ebr\napp.include_router(_ebr.router)\n"
    mp.write_text(mcode, encoding="utf-8")

# Hook into command_hq_router.py (save work file + inject brain/memory in commands & human talk!)
cp = Path("backend/command_hq_router.py")
ccode = cp.read_text(encoding="utf-8")

if "import employee_brain_router as _brain" not in ccode:
    ccode = "import employee_brain_router as _brain\n" + ccode

# Inject brain context + save work file in hq_run_agent_command
old_cmd_sys = 'sys_p = (emp["system_prompt"] or f"You are {emp[\'name\']}.") + f"\\n\\nYOUR LEARNED SKILLS: {skill_str}. Use these skills to deliver sharp, actionable output in Hinglish/Hindi (3-5 concise lines)."'
new_cmd_sys = 'brain_ctx = _brain.build_brain_context_prompt(agent_id, emp["name"], emp["designation"])\n    sys_p = (emp["system_prompt"] or f"You are {emp[\'name\']}.") + f"\\n\\nYOUR LEARNED SKILLS: {skill_str}.\\n{brain_ctx}\\nUse your learned skills & memory to deliver sharp output in Hinglish/Hindi (3-5 concise lines)."'
if old_cmd_sys in ccode:
    ccode = ccode.replace(old_cmd_sys, new_cmd_sys, 1)

old_award = 'prog = _award_xp_and_skill(conn, agent_id, zone, cmd, output)'
new_award = 'saved_fname = _brain.save_agent_work_file(agent_id, cmd, output, emp["name"], emp["designation"])\n    prog = _award_xp_and_skill(conn, agent_id, zone, cmd, output)\n    prog["saved_file"] = saved_fname'
if 'saved_fname = _brain.save_agent_work_file' not in ccode and old_award in ccode:
    ccode = ccode.replace(old_award, new_award, 1)

# Inject real work folder count & memory into hq_human_talk so "भाई तुम इतना काम क्यों किए?" gets a real answer!
old_talk_p = '    human_prompt = ('
new_talk_p = '    brain_ctx = _brain.build_brain_context_prompt(agent_id, emp["name"], emp["designation"])\n    human_prompt = (\n        f"{brain_ctx}\\n\\n" +'
if 'brain_ctx = _brain.build_brain_context_prompt' not in ccode.split("def hq_human_talk")[1]:
    ccode = ccode.replace(old_talk_p, new_talk_p, 1)

old_talk_ret = '    _HQ_TALK_HISTORY[agent_id] = hist[-10:]'
new_talk_ret = '    _HQ_TALK_HISTORY[agent_id] = hist[-10:]\n    _brain.append_agent_memory(agent_id, f"CEO asked: {msg[:60]} | Replied: {reply[:70]}", emp["name"], emp["designation"])'
if '_brain.append_agent_memory(agent_id, f"CEO asked:' not in ccode and old_talk_ret in ccode:
    ccode = ccode.replace(old_talk_ret, new_talk_ret, 1)

cp.write_text(ccode, encoding="utf-8")

for f in ["backend/employee_brain_router.py", "backend/command_hq_router.py", "backend/main.py"]:
    py_compile.compile(f, doraise=True)
print("All backend Brain/Memory modules PASSED syntax check!")
