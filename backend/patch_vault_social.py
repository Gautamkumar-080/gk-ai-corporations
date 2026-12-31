# -*- coding: utf-8 -*-
import re, py_compile
from pathlib import Path

# Mount work_vault_router in backend/main.py
mp = Path("backend/main.py")
mcode = mp.read_text(encoding="utf-8-sig").replace("\ufeff", "")
if "work_vault_router" not in mcode:
    mcode += "\nimport work_vault_router as _wvr\napp.include_router(_wvr.router)\n"
mp.write_text(mcode, encoding="utf-8")

py_compile.compile("backend/work_vault_router.py", doraise=True)
py_compile.compile("backend/main.py", doraise=True)

# Update frontend/office3d.html: Replace Approvals with Work Vault + Add Social Connect tab
p = Path("frontend/office3d.html")
html = p.read_text(encoding="utf-8-sig")

# 1) Add vault & social states
if "const [vaultItems, setVaultItems]" not in html:
    html = html.replace(
        'const [newCamp, setNewCamp] = useState({ name: "", platform: "YouTube", owner: "Aryan (YouTube Manager)", goal: "" });',
        'const [newCamp, setNewCamp] = useState({ name: "", platform: "YouTube", owner: "Aryan (YouTube Manager)", goal: "" });\n      const [vaultItems, setVaultItems] = useState([]);\n      const [vaultKind, setVaultKind] = useState("all");\n      const [vaultEmp, setVaultEmp] = useState("ALL");\n      const [vaultQ, setVaultQ] = useState("");\n      const [social, setSocial] = useState(null);\n      const [igUid, setIgUid] = useState("");\n      const [igTok, setIgTok] = useState("");\n      const [ytPath, setYtPath] = useState("");',
        1
    )

# 2) Add loadVault & loadSocial helpers
helpers = r'''
      const loadVault = async () => {
        try {
          const r = await fetch(`${API}/api/vault/items`).then(x => x.json());
          setVaultItems(r.items || []);
        } catch {}
      };
      const loadSocial = async () => {
        try {
          const s = await fetch(`${API}/api/social/status`).then(x => x.json());
          setSocial(s);
          if (!igUid && s?.instagram?.user_id) setIgUid(s.instagram.user_id);
          if (!ytPath && s?.youtube_upload?.client_secret_path) setYtPath(s.youtube_upload.client_secret_path);
        } catch {}
      };
      useEffect(() => { loadVault(); loadSocial(); }, []);
      useEffect(() => { if (tab === "approvals") loadVault(); if (tab === "social") loadSocial(); }, [tab]);
'''
if "const loadVault = async" not in html:
    html = html.replace("      useEffect(() => { loadState(); }, []);", "      useEffect(() => { loadState(); }, []);\n" + helpers, 1)

# 3) Rename Approvals tab button to Work Vault & add Social Connect tab
html = html.replace(
    '["approvals", `Approvals (${data.pending_count})`],',
    '["approvals", `📂 Work Vault (${vaultItems.length})`],\n                ["social",    "🔗 Insta & YT"],'
)

# 4) Replace TAB 4: APPROVALS with Work Vault (Video/Audio/Image/Text Player) + TAB 6: Social Connect
tab4_pat = re.compile(r'\{\/\* TAB 4: APPROVALS[\s\S]*?(?=\{\/\* TAB 5: SKILLS & ROSTER)')
new_tab4 = r'''{/* TAB 4: WORK VAULT (NO APPROVALS — DIRECT SAVED VIDEOS, AUDIO, IMAGES & DOCS) */}
          {tab === "approvals" && (
            <div className="flex-1 overflow-y-auto p-5 max-w-6xl mx-auto w-full space-y-4 text-xs">
              <div className="p-4 rounded-2xl bg-[#0a1024] border border-slate-800 flex flex-wrap items-center justify-between gap-2">
                <div className="flex items-center gap-1.5 flex-wrap">
                  {[
                    ["all",   "All Work"],
                    ["video", "🎬 Videos"],
                    ["audio", "🎵 Songs/Audio"],
                    ["image", "🖼 Images"],
                    ["text",  "📄 Docs/Scripts"]
                  ].map(([k, lbl]) => (
                    <button key={k} onClick={() => setVaultKind(k)}
                      className={`px-3 py-1.5 rounded-xl font-bold ${vaultKind === k ? "bg-indigo-600 text-white" : "bg-slate-900 text-slate-300 hover:bg-slate-800"}`}>
                      {lbl}
                    </button>
                  ))}
                </div>
                <div className="flex items-center gap-2 flex-wrap">
                  <select value={vaultEmp} onChange={e => setVaultEmp(e.target.value)} className="px-2.5 py-1.5 rounded-xl bg-slate-900 border border-slate-700 outline-none">
                    <option value="ALL">All Employees</option>
                    {data.agents.map(a => <option key={a.id} value={a.id}>{a.name}</option>)}
                  </select>
                  <input value={vaultQ} onChange={e => setVaultQ(e.target.value)} placeholder="Search work..." className="px-3 py-1.5 rounded-xl bg-slate-900 border border-slate-700 outline-none w-44" />
                  <button onClick={loadVault} className="px-3 py-1.5 rounded-xl bg-slate-800 hover:bg-slate-700 font-bold">↻</button>
                  <button onClick={() => fetch(`${API}/api/vault/open-folder`, { method: "POST" })} className="px-3 py-1.5 rounded-xl bg-emerald-600 hover:bg-emerald-500 text-white font-bold">📂 Open PC Folder</button>
                </div>
              </div>

              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                {vaultItems
                  .filter(it => (vaultKind === "all" || it.kind === vaultKind) && (vaultEmp === "ALL" || it.agent_id === vaultEmp) && (!vaultQ.trim() || `${it.title} ${it.agent_name} ${it.preview}`.toLowerCase().includes(vaultQ.toLowerCase())))
                  .map(it => (
                  <div key={it.id} className="p-4 rounded-2xl bg-[#0a0f1f] border border-slate-800 space-y-3 flex flex-col">
                    <div className="flex justify-between items-start gap-2">
                      <div className="min-w-0">
                        <div className="font-bold text-white truncate">{it.title}</div>
                        <div className="text-[11px] text-cyan-300 font-semibold">{it.agent_name} · <span className="text-slate-400 font-normal">{it.created_at} · {it.size_kb} KB</span></div>
                      </div>
                      <span className="px-2 py-0.5 rounded-full bg-slate-800 text-indigo-300 text-[10px] font-bold uppercase shrink-0">{it.kind}</span>
                    </div>

                    {it.kind === "video" && it.url && (
                      <video controls src={`${API}${it.url}`} className="w-full max-h-64 rounded-xl bg-black border border-slate-800" />
                    )}
                    {it.kind === "audio" && it.url && (
                      <audio controls src={`${API}${it.url}`} className="w-full" />
                    )}
                    {it.kind === "image" && it.url && (
                      <img src={`${API}${it.url}`} alt={it.title} className="w-full max-h-64 object-contain rounded-xl bg-black border border-slate-800" />
                    )}
                    {it.kind === "text" && (
                      <pre className="flex-1 p-3 rounded-xl bg-[#040712] border border-slate-800 text-xs text-slate-200 whitespace-pre-wrap font-sans select-text max-h-52 overflow-y-auto">{it.preview || "Saved file"}</pre>
                    )}

                    <div className="flex gap-2">
                      {it.kind === "text" && (
                        <button onClick={() => { navigator.clipboard?.writeText(it.preview || ""); flash("Copied!"); }} className="px-3 py-1.5 rounded-xl bg-slate-800 hover:bg-slate-700 font-bold">Copy Text</button>
                      )}
                      {it.url && (
                        <a href={`${API}${it.url}`} download={it.title} className="px-3 py-1.5 rounded-xl bg-indigo-600 hover:bg-indigo-500 text-white font-bold">Download</a>
                      )}
                    </div>
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* TAB 6: INSTAGRAM & YOUTUBE UPLOAD CONNECT */}
          {tab === "social" && (
            <div className="flex-1 overflow-y-auto p-6 max-w-4xl mx-auto w-full space-y-5 text-xs">
              <div className="p-5 rounded-3xl bg-[#0a0f1f] border border-purple-500/40 space-y-3">
                <div className="flex justify-between items-center">
                  <div className="text-base font-black text-white">📸 Instagram Graph API Connect</div>
                  <span className={`px-2.5 py-0.5 rounded-full text-[10px] font-bold ${social?.instagram?.connected ? "bg-emerald-600/20 text-emerald-400" : "bg-amber-500/20 text-amber-300"}`}>
                    {social?.instagram?.connected ? "Connected ✓" : "Not Connected"}
                  </span>
                </div>
                <div className="text-slate-400">Instagram Business/Creator अकाउंट को Facebook Page से लिंक करें, फिर Meta Developers से User ID और Access Token यहाँ सेव करें।</div>
                <div className="grid grid-cols-1 md:grid-cols-2 gap-2">
                  <input value={igUid} onChange={e => setIgUid(e.target.value)} placeholder="Instagram Business Account ID..." className="px-3 py-2 rounded-xl bg-slate-900 border border-slate-700 outline-none" />
                  <input value={igTok} onChange={e => setIgTok(e.target.value)} placeholder={`Access Token (${social?.instagram?.token_mask || "Not Set"})`} className="px-3 py-2 rounded-xl bg-slate-900 border border-slate-700 outline-none font-mono" />
                </div>
                <button onClick={async () => { const s = await fetch(`${API}/api/social/save`, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ ig_user_id: igUid, ig_access_token: igTok }) }).then(r => r.json()); setSocial(s); setIgTok(""); flash("Instagram credentials saved!"); }}
                  className="px-4 py-2 rounded-xl bg-purple-600 hover:bg-purple-500 text-white font-bold">Save Instagram Connection</button>
              </div>

              <div className="p-5 rounded-3xl bg-[#0a0f1f] border border-red-500/40 space-y-3">
                <div className="flex justify-between items-center">
                  <div className="text-base font-black text-white">▶ YouTube Video Upload Permission (OAuth 2.0)</div>
                  <span className={`px-2.5 py-0.5 rounded-full text-[10px] font-bold ${social?.youtube_upload?.oauth_ready ? "bg-emerald-600/20 text-emerald-400" : "bg-red-500/20 text-red-300"}`}>
                    {social?.youtube_upload?.oauth_ready ? "client_secret.json Ready ✓" : "client_secret.json Missing"}
                  </span>
                </div>
                <div className="text-slate-300 leading-relaxed">
                  YouTube पर वीडियो अपलोड करने के लिए API Key काफी नहीं होती — Google Cloud Console → Credentials → <b>Create OAuth Client ID (Desktop App)</b> से <code>client_secret.json</code> डाउनलोड करके नीचे दिए पाथ पर रखें (Scope: <code>youtube.upload</code>)।
                </div>
                <div className="flex gap-2">
                  <input value={ytPath} onChange={e => setYtPath(e.target.value)} className="flex-1 px-3 py-2 rounded-xl bg-slate-900 border border-slate-700 outline-none font-mono" />
                  <button onClick={async () => { const s = await fetch(`${API}/api/social/save`, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ yt_client_secret_path: ytPath }) }).then(r => r.json()); setSocial(s); flash("YouTube OAuth path saved!"); }}
                    className="px-4 py-2 rounded-xl bg-red-600 hover:bg-red-500 text-white font-bold">Verify Path</button>
                </div>
              </div>
            </div>
          )}

          '''

if tab4_pat.search(html):
    html = tab4_pat.sub(new_tab4, html, count=1)
else:
    raise RuntimeError("TAB 4: APPROVALS block match nahi hua!")

p.write_text(html, encoding="utf-8")
print("DONE! Approvals hat gaya -> Work Vault (Video/Audio/Image/Text) + Insta/YT Connect ready!")