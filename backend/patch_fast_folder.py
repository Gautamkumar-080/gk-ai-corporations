# -*- coding: utf-8 -*-
import py_compile
from pathlib import Path

main_path = Path("backend/main.py")
code = main_path.read_text(encoding="utf-8")

pro_chat_code = '''

# === FAST PRO CHAT + INSTANT REAL FOLDER VIEWER ===
import time as _chat_t
from pydantic import BaseModel as _ProChatBase

_LAST_DISCUSSED_FOLDER = {}

class _ProChatReq(_ProChatBase):
    employee_id: str
    message: str

def _save_conv_safe(conn, emp_id: str, sender: str, message: str, provider: str = "", cost_inr: float = 0.0):
    try:
        cols = [r[1] for r in conn.execute("PRAGMA table_info(conversations)").fetchall()]
        data = {
            "employee_id": emp_id,
            "sender": sender,
            "message": message,
            "provider": provider,
            "cost_inr": cost_inr,
            "created_at": datetime.now().isoformat()
        }
        use_cols = [c for c in data if c in cols]
        q = f"INSERT INTO conversations ({', '.join(use_cols)}) VALUES ({', '.join(['?']*len(use_cols))})"
        conn.execute(q, [data[c] for c in use_cols])
        conn.commit()
    except Exception:
        pass

def _read_folder_payload(folder_label: str):
    home = Path.home()
    roots = {
        "Downloads": home / "Downloads",
        "Desktop": home / "Desktop",
        "Documents": home / "Documents",
        "Videos": home / "Videos",
        "Pictures": home / "Pictures",
        "Workspace": Path(__file__).parent.parent / "workspace"
    }
    target = roots.get(folder_label, Path(folder_label))
    if not target.exists() or not target.is_dir():
        return None
    raw = []
    for p in target.iterdir():
        try:
            st = p.stat()
            raw.append((st.st_mtime, {
                "name": p.name,
                "path": str(p),
                "is_dir": p.is_dir(),
                "ext": p.suffix.lower(),
                "size_mb": round(st.st_size / (1024 * 1024), 2) if p.is_file() else 0,
                "modified": datetime.fromtimestamp(st.st_mtime).strftime("%d-%b %I:%M %p")
            }))
        except Exception:
            pass
    raw.sort(key=lambda x: x[0], reverse=True)
    return {
        "folder_name": folder_label,
        "current_path": str(target),
        "total_count": len(raw),
        "items": [x[1] for x in raw[:35]]
    }

def _detect_folder_command(emp_id: str, msg: str):
    low = msg.lower().strip()
    folder_keys = {
        "Downloads": ["download", "downloads", "downlod"],
        "Desktop": ["desktop", "desctop"],
        "Documents": ["document", "documents", "docs"],
        "Videos": ["video", "videos"],
        "Pictures": ["picture", "pictures", "photo", "photos", "screenshot", "screenshots"],
        "Workspace": ["workspace", "work space"]
    }
    matched_folder = None
    for label, kws in folder_keys.items():
        if any(k in low for k in kws):
            matched_folder = label
            break

    show_words = ["dikhao", "dikao", "dikha", "dekho", "check", "show", "list", "kholo", "khol", "open", "folder", "files", "kya hai", "kya pada", "batao"]
    open_pc_words = ["kholo", "khol", "open", "explorer", "pc mein", "laptop mein"]

    is_show_intent = any(w in low for w in show_words)
    is_followup_show = any(w in low for w in ["muje dikao", "mujhe dikhao", "dikao", "dikhao", "folder dikha", "file dikha", "kholo", "open karo"])

    if matched_folder and is_show_intent:
        _LAST_DISCUSSED_FOLDER[emp_id] = matched_folder
        return matched_folder, any(w in low for w in open_pc_words)
    if is_followup_show and len(low) <= 45:
        last_f = _LAST_DISCUSSED_FOLDER.get(emp_id, "Downloads")
        return last_f, any(w in low for w in open_pc_words)
    return None, False

@app.post("/api/chat/pro")
async def pro_cabin_chat(req: _ProChatReq):
    t0 = _chat_t.perf_counter()
    conn = get_conn()
    emp = conn.execute("SELECT * FROM company_employees WHERE id=?", (req.employee_id,)).fetchone()
    if not emp:
        conn.close()
        raise HTTPException(404, "Employee nahi mila")

    # 1. Instant Fast-Path for Folder Check / Show / Open (0.05 sec, zero AI delay!)
    folder_label, should_open_pc = _detect_folder_command(req.employee_id, req.message)
    if folder_label:
        fv = _read_folder_payload(folder_label)
        if fv:
            opened_pc = False
            if should_open_pc:
                try:
                    os.startfile(fv["current_path"])
                    opened_pc = True
                except Exception:
                    pass
            top_names = ", ".join([it["name"] for it in fv["items"][:3]]) if fv["items"] else "Folder khali hai"
            extra = " Maine Windows Explorer bhi khol diya hai." if opened_pc else ""
            reply = f"Ji Gautam Sir, aapka {folder_label} folder ({fv['total_count']} items) neeche live dikh raha hai. Sabse nayi files: {top_names}.{extra} Kisi bhi file par click karke seedha open kar sakte hain."
            _save_conv_safe(conn, req.employee_id, "owner", req.message, "", 0.0)
            _save_conv_safe(conn, req.employee_id, "employee", reply, "pc-live", 0.0)
            conn.close()
            return {
                "reply": reply,
                "provider": "pc-live",
                "cost_inr": 0.0,
                "voice": emp["voice"],
                "latency_ms": round((_chat_t.perf_counter() - t0) * 1000),
                "folder_view": fv
            }

    # 2. Fast Normal AI Reply (with short history & live context)
    hist_rows = conn.execute(
        "SELECT sender, message FROM conversations WHERE employee_id=? ORDER BY id DESC LIMIT 4",
        (req.employee_id,)
    ).fetchall()
    hist = [{"role": "user" if r["sender"] == "owner" else "assistant", "content": r["message"]} for r in reversed(hist_rows)]

    pc_ctx = ""
    try:
        pc_ctx = (get_live_laptop_context(req.message) + "\n" + get_live_hr_context(req.message)).strip()
    except Exception:
        pass
    sys_p = emp["system_prompt"] + (f"\n\n[REAL-TIME DATA]:\n{pc_ctx}" if pc_ctx else "")

    reply, prov, cost = await generate_agent_reply(req.employee_id, sys_p, hist, req.message)
    _save_conv_safe(conn, req.employee_id, "owner", req.message, "", 0.0)
    _save_conv_safe(conn, req.employee_id, "employee", reply, prov, cost)
    conn.close()

    return {
        "reply": reply,
        "provider": prov,
        "cost_inr": cost,
        "voice": emp["voice"],
        "latency_ms": round((_chat_t.perf_counter() - t0) * 1000),
        "folder_view": None
    }
'''

if "def pro_cabin_chat" not in code:
    code = code + "\n" + pro_chat_code
    main_path.write_text(code, encoding="utf-8")

py_compile.compile("backend/ai_engine.py", doraise=True)
py_compile.compile(str(main_path), doraise=True)
print("Backend fast engine & /api/chat/pro PASSED syntax check!")
