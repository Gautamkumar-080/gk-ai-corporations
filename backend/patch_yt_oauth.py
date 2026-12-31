# -*- coding: utf-8 -*-
import py_compile
from pathlib import Path

mp = Path("backend/main.py")
mcode = mp.read_text(encoding="utf-8-sig").replace("\ufeff", "")
if "youtube_oauth_router" not in mcode:
    mcode += "\nimport youtube_oauth_router as _yor\napp.include_router(_yor.router)\n"
mp.write_text(mcode, encoding="utf-8")

py_compile.compile("backend/youtube_oauth_router.py", doraise=True)
py_compile.compile("backend/main.py", doraise=True)

# Add Auto-Connect YouTube button in frontend/office3d.html
o3d = Path("frontend/office3d.html")
html = o3d.read_text(encoding="utf-8-sig")

old_btn = 'className="px-4 py-2 rounded-xl bg-red-600 hover:bg-red-500 text-white font-bold">Verify Path</button>'
new_btn = '''className="px-4 py-2 rounded-xl bg-slate-800 hover:bg-slate-700 text-white font-bold">Verify Path</button>
                  <button onClick={async () => {
                    flash("Browser khul raha hai — apna YouTube Google account approve karein...");
                    const r = await fetch(`${API}/api/yt/connect`, { method: "POST" }).then(x => x.json());
                    if (r.ok) { flash(`✅ Connected: ${r.status?.channel_title || "YouTube"}`); loadSocial(); }
                    else { flash(r.detail || "Connect failed — client_secret.json check karein"); }
                  }} className="px-4 py-2 rounded-xl bg-red-600 hover:bg-red-500 text-white font-bold">▶ Auto Connect YouTube</button>'''

if "Auto Connect YouTube" not in html and old_btn in html:
    html = html.replace(old_btn, new_btn, 1)
    o3d.write_text(html, encoding="utf-8")

print("DONE! YouTube Studio 1-Click Auto-Connect ready!")