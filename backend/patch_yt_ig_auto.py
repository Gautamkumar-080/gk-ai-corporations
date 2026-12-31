# -*- coding: utf-8 -*-
import py_compile
from pathlib import Path

py_compile.compile("backend/youtube_oauth_router.py", doraise=True)

o3d = Path("frontend/office3d.html")
html = o3d.read_text(encoding="utf-8-sig")

old_ig_btn = 'className="px-4 py-2 rounded-xl bg-purple-600 hover:bg-purple-500 text-white font-bold">Save Instagram Connection</button>'
new_ig_btn = '''className="px-4 py-2 rounded-xl bg-slate-800 hover:bg-slate-700 text-white font-bold">Save Manual</button>
                  <button onClick={async () => {
                    if (!igTok.trim()) {
                      window.open("https://developers.facebook.com/tools/explorer/", "_blank");
                      flash("Meta Explorer khul gaya — Token generate karke upar Access Token box mein paste karein, phir dobara dabayein!");
                      return;
                    }
                    flash("Instagram account auto-link ho raha hai...");
                    const r = await fetch(`${API}/api/ig/auto-link`, {
                      method: "POST", headers: { "Content-Type": "application/json" },
                      body: JSON.stringify({ access_token: igTok })
                    }).then(x => x.json());
                    if (r.ok) { setIgUid(r.user_id); setIgTok(""); flash(`Instagram Auto-Linked: @${r.username} (${r.user_id})`); loadSocial(); }
                    else { flash(r.detail || "Auto-link fail hua"); }
                  }} className="px-4 py-2 rounded-xl bg-purple-600 hover:bg-purple-500 text-white font-bold">Auto Connect Instagram</button>'''

if "Auto Connect Instagram" not in html and old_ig_btn in html:
    html = html.replace(old_ig_btn, new_ig_btn, 1)

o3d.write_text(html, encoding="utf-8")
print("UI Updated!")