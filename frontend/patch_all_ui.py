# -*- coding: utf-8 -*-
import re
from pathlib import Path

p = Path("frontend/index.html")
html = p.read_text(encoding="utf-8")

# A. Add WorkspaceFilesProView + HrDirectoryProModal components
pro_ui_components = r'''    // === WORKSPACE_HR_PRO_START ===
    function WorkspaceFilesProView({ employees, onChatWithEmployee, reloadSignal }) {
      const [items, setItems] = useState([]);
      const [folderPath, setFolderPath] = useState("");
      const [search, setSearch] = useState("");
      const [cat, setCat] = useState("all");
      const [selected, setSelected] = useState(null);
      const [content, setContent] = useState("");
      const [editMode, setEditMode] = useState(false);
      const [saving, setSaving] = useState(false);
      const [refreshing, setRefreshing] = useState(false);
      const [showNew, setShowNew] = useState(false);
      const [newFile, setNewFile] = useState({ filename: "", content: "" });
      const [toast, setToast] = useState("");

      const flash = (m) => { setToast(m); setTimeout(() => setToast(""), 2200); };

      const loadList = async (manual = false) => {
        if (manual) setRefreshing(true);
        try {
          const r = await fetch(`${API}/api/workspace/files/pro`).then(x => x.json());
          setItems(r.items || []);
          setFolderPath(r.folder || "");
          if (manual) flash("Workspace files refreshed!");
        } catch {
          try {
            const fl = await fetch(`${API}/api/workspace/files`).then(x => x.json());
            setItems((fl || []).map(f => ({ name: f.name, ext: "", size_kb: 0, modified: "", is_image: false })));
          } catch {}
        } finally {
          if (manual) setTimeout(() => setRefreshing(false), 300);
        }
      };

      useEffect(() => { loadList(false); }, []);
      useEffect(() => { if (reloadSignal > 0) loadList(false); }, [reloadSignal]);

      const openFile = async (item) => {
        setSelected(item);
        setEditMode(false);
        if (item.is_image) {
          setContent("");
          return;
        }
        try {
          const txt = await fetch(`${API}/api/workspace/read/${encodeURIComponent(item.name)}`).then(r => r.text());
          setContent(txt);
        } catch {
          setContent("File load nahi ho payi.");
        }
      };

      const saveCurrent = async () => {
        if (!selected || selected.is_image) return;
        setSaving(true);
        try {
          const r = await fetch(`${API}/api/workspace/save`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ filename: selected.name, content })
          });
          if (r.ok) {
            setEditMode(false);
            flash(`Saved: ${selected.name}`);
            loadList(false);
          }
        } catch { flash("Save fail hua"); }
        setSaving(false);
      };

      const createNewFile = async () => {
        if (!newFile.filename.trim()) return;
        setSaving(true);
        try {
          const r = await fetch(`${API}/api/workspace/save`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify(newFile)
          });
          if (r.ok) {
            const createdName = newFile.filename.trim();
            setNewFile({ filename: "", content: "" });
            setShowNew(false);
            await loadList(false);
            flash(`Created: ${createdName}`);
          }
        } catch { flash("Create fail hua"); }
        setSaving(false);
      };

      const deleteFile = async (name) => {
        if (!window.confirm(`"${name}" ko permanently delete karein?`)) return;
        await fetch(`${API}/api/workspace/delete/${encodeURIComponent(name)}`, { method: "DELETE" });
        if (selected?.name === name) { setSelected(null); setContent(""); }
        flash(`Deleted: ${name}`);
        loadList(false);
      };

      const openOnPc = async (name) => {
        await fetch(`${API}/api/workspace/open/${encodeURIComponent(name)}`, { method: "POST" });
        flash(name === "__folder__" ? "Workspace folder opened!" : `Opened: ${name}`);
      };

      const downloadFile = () => {
        if (!selected) return;
        const a = document.createElement("a");
        a.href = selected.is_image ? `${API}${selected.media_url}` : URL.createObjectURL(new Blob([content], { type: "text/plain;charset=utf-8" }));
        a.download = selected.name;
        a.click();
      };

      const matchCat = (it) => {
        if (cat === "all") return true;
        const e = (it.ext || "").toLowerCase();
        if (cat === "code") return [".py", ".js", ".jsx", ".html", ".css", ".ps1", ".json", ".sql"].includes(e);
        if (cat === "docs") return [".txt", ".md", ".csv", ".log"].includes(e);
        if (cat === "media") return it.is_image || [".mp4", ".mp3", ".wav"].includes(e);
        return true;
      };

      const shown = items.filter(it => matchCat(it) && it.name.toLowerCase().includes(search.toLowerCase()));

      return (
        <div className="flex-1 flex flex-col overflow-hidden bg-[#050814] p-4 gap-3 relative">
          {toast && <div className="absolute top-5 right-6 z-30 px-3.5 py-1.5 rounded-xl bg-emerald-600 text-white text-xs font-bold shadow-lg">{toast}</div>}

          {/* Top Workspace Controller Bar */}
          <div className="px-4 py-2.5 rounded-2xl bg-[#0b1224] border border-slate-800 flex flex-wrap items-center justify-between gap-2 text-xs shrink-0">
            <div className="min-w-0">
              <div className="font-bold text-sm text-white">Workspace Files Studio ({items.length})</div>
              <div className="text-[10px] text-slate-400 truncate max-w-md">{folderPath || "workspace/"}</div>
            </div>
            <div className="flex items-center gap-2 flex-wrap">
              <button onClick={() => loadList(true)} className="px-3 py-1.5 rounded-xl bg-indigo-600 hover:bg-indigo-500 text-white font-bold">
                {refreshing ? "Refreshing..." : "↻ Refresh"}
              </button>
              <button onClick={() => setShowNew(v => !v)} className="px-3 py-1.5 rounded-xl bg-emerald-600 hover:bg-emerald-500 text-white font-bold">
                + New File
              </button>
              <button onClick={() => openOnPc("__folder__")} className="px-3 py-1.5 rounded-xl bg-slate-800 hover:bg-slate-700 text-slate-200 font-bold">
                Open PC Folder
              </button>
            </div>
          </div>

          {/* Create New File Drawer */}
          {showNew && (
            <div className="p-3.5 rounded-2xl bg-[#0d152b] border border-emerald-500/40 space-y-2 shrink-0 text-xs">
              <div className="flex gap-2">
                <input value={newFile.filename} onChange={e => setNewFile({ ...newFile, filename: e.target.value })} placeholder="File name (e.g. script.txt, notes.md, app.py)..." className="flex-1 px-3 py-2 rounded-xl bg-slate-900 border border-slate-700 outline-none focus:border-emerald-500" />
                <button disabled={saving} onClick={createNewFile} className="px-4 py-2 rounded-xl bg-emerald-600 hover:bg-emerald-500 font-bold">Create</button>
                <button onClick={() => setShowNew(false)} className="px-3 py-2 rounded-xl bg-slate-800 font-bold">Cancel</button>
              </div>
              <textarea rows="3" value={newFile.content} onChange={e => setNewFile({ ...newFile, content: e.target.value })} placeholder="Initial content likhein (optional)..." className="w-full p-2.5 rounded-xl bg-slate-900 border border-slate-700 outline-none font-mono text-xs" />
            </div>
          )}

          {/* Split File Explorer + Editor/Viewer */}
          <div className="flex-1 flex gap-3 overflow-hidden min-h-0">
            {/* Left File List */}
            <div className="w-72 bg-[#0a0f1f] border border-slate-800 rounded-2xl p-3 flex flex-col gap-2 shrink-0">
              <input value={search} onChange={e => setSearch(e.target.value)} placeholder="Search workspace files..." className="w-full px-3 py-1.5 rounded-xl bg-slate-900 border border-slate-700 text-xs outline-none focus:border-red-500" />
              <div className="flex gap-1 flex-wrap">
                {[["all","All"],["docs","Docs"],["code","Code"],["media","Media"]].map(([k, lbl]) => (
                  <button key={k} onClick={() => setCat(k)} className={`px-2 py-0.5 rounded-lg text-[10px] font-bold ${cat === k ? "bg-red-600 text-white" : "bg-slate-800 text-slate-400 hover:text-white"}`}>{lbl}</button>
                ))}
              </div>
              <div className="flex-1 overflow-y-auto space-y-1.5 pr-0.5">
                {shown.length === 0 && <div className="text-xs text-slate-500 text-center py-6">Koi file nahi mili.</div>}
                {shown.map(it => (
                  <div
                    key={it.name}
                    onClick={() => openFile(it)}
                    className={`p-2.5 rounded-xl cursor-pointer border transition ${selected?.name === it.name ? "bg-red-600/20 border-red-500/60" : "bg-slate-900/80 border-slate-800 hover:border-slate-600"}`}
                  >
                    <div className="text-xs font-bold text-white truncate" title={it.name}>{it.name}</div>
                    <div className="flex justify-between text-[10px] text-slate-400 mt-1">
                      <span>{it.size_kb} KB</span>
                      <span>{it.modified}</span>
                    </div>
                  </div>
                ))}
              </div>
            </div>

            {/* Right Preview / Editor */}
            <div className="flex-1 bg-[#0a0f1f] border border-slate-800 rounded-2xl flex flex-col overflow-hidden min-w-0">
              {!selected ? (
                <div className="m-auto text-center space-y-2 p-6">
                  <div className="text-sm font-bold text-slate-300">Left se koi bhi file select karein</div>
                  <div className="text-xs text-slate-500">Yahan aap file view, edit, save, download ya PC mein open kar sakte hain.</div>
                </div>
              ) : (
                <>
                  <div className="px-4 py-2.5 bg-[#0f172a] border-b border-slate-800 flex flex-wrap items-center justify-between gap-2 text-xs">
                    <div className="min-w-0">
                      <div className="font-bold text-white truncate">{selected.name}</div>
                      <div className="text-[10px] text-slate-400">{selected.size_kb} KB · {selected.modified}</div>
                    </div>
                    <div className="flex items-center gap-1.5 flex-wrap text-[11px]">
                      {!selected.is_image && (
                        editMode ? (
                          <button disabled={saving} onClick={saveCurrent} className="px-3 py-1 rounded-lg bg-emerald-600 hover:bg-emerald-500 text-white font-bold">{saving ? "Saving..." : "Save"}</button>
                        ) : (
                          <button onClick={() => setEditMode(true)} className="px-3 py-1 rounded-lg bg-amber-500 hover:bg-amber-400 text-black font-bold">Edit</button>
                        )
                      )}
                      {!selected.is_image && (
                        <button onClick={() => { navigator.clipboard?.writeText(content); flash("Copied!"); }} className="px-2.5 py-1 rounded-lg bg-slate-800 hover:bg-slate-700 font-bold">Copy</button>
                      )}
                      <button onClick={downloadFile} className="px-2.5 py-1 rounded-lg bg-indigo-600 hover:bg-indigo-500 font-bold">Download</button>
                      <button onClick={() => openOnPc(selected.name)} className="px-2.5 py-1 rounded-lg bg-slate-800 hover:bg-emerald-600 font-bold">Open PC</button>
                      <select
                        defaultValue=""
                        onChange={e => { if (e.target.value) { onChatWithEmployee(e.target.value); e.target.value = ""; } }}
                        className="px-2 py-1 rounded-lg bg-slate-900 border border-slate-700 text-[10px] text-slate-200 outline-none"
                      >
                        <option value="">Open Cabin...</option>
                        {employees.map(e => <option key={e.id} value={e.id}>{e.name}</option>)}
                      </select>
                      <button onClick={() => deleteFile(selected.name)} className="px-2.5 py-1 rounded-lg bg-red-600/80 hover:bg-red-600 font-bold">Delete</button>
                    </div>
                  </div>
                  <div className="flex-1 overflow-auto p-4">
                    {selected.is_image ? (
                      <div className="h-full flex items-center justify-center bg-black/50 rounded-xl p-3">
                        <img src={`${API}${selected.media_url}`} alt={selected.name} className="max-h-full max-w-full object-contain rounded-lg" />
                      </div>
                    ) : editMode ? (
                      <textarea
                        value={content}
                        onChange={e => setContent(e.target.value)}
                        className="w-full h-full min-h-[320px] p-3 rounded-xl bg-slate-950 border border-amber-500/40 text-xs font-mono text-slate-100 outline-none resize-none select-text"
                      />
                    ) : (
                      <pre className="text-xs whitespace-pre-wrap font-mono text-slate-200 leading-relaxed select-text">{content}</pre>
                    )}
                  </div>
                </>
              )}
            </div>
          </div>
        </div>
      );
    }

    function HrDirectoryProModal({ employees, onClose, onRefresh, onOpenChat }) {
      const [search, setSearch] = useState("");
      const [dept, setDept] = useState("All");
      const [editId, setEditId] = useState(null);
      const [form, setForm] = useState({});
      const [saving, setSaving] = useState(false);
      const [refreshing, setRefreshing] = useState(false);
      const [notice, setNotice] = useState("");

      const flash = (m) => { setNotice(m); setTimeout(() => setNotice(""), 2000); };

      const doRefresh = async () => {
        setRefreshing(true);
        await onRefresh();
        flash("HR Directory refreshed!");
        setTimeout(() => setRefreshing(false), 300);
      };

      const startEdit = (emp) => {
        setEditId(emp.id);
        setForm({
          id: emp.id,
          education: emp.education || "",
          shift_timing: emp.shift_timing || "",
          salary_inr: emp.salary_inr || "",
          does_work: emp.does_work || "",
          does_not_work: emp.does_not_work || "",
          performance: emp.performance || "4.8/5"
        });
      };

      const saveEdit = async () => {
        setSaving(true);
        try {
          const r = await fetch(`${API}/api/employees/update`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify(form)
          });
          if (r.ok) {
            setEditId(null);
            await onRefresh();
            flash("Employee profile updated!");
          }
        } catch { flash("Update fail hua"); }
        setSaving(false);
      };

      const shown = employees
        .filter(e => dept === "All" || e.department === dept)
        .filter(e => `${e.name} ${e.designation} ${e.department} ${e.education || ""}`.toLowerCase().includes(search.toLowerCase()));

      return (
        <div className="fixed inset-0 z-50 bg-black/90 backdrop-blur-sm flex items-center justify-center p-4">
          <div className="w-full max-w-5xl bg-[#0b1224] border border-purple-500/50 rounded-3xl overflow-hidden flex flex-col max-h-[90vh] shadow-2xl">
            <div className="p-4 bg-[#0f172a] border-b border-slate-800 space-y-2.5">
              <div className="flex flex-wrap justify-between items-center gap-2">
                <div>
                  <div className="font-bold text-base text-white">Gautam AI Corp — Official HR Directory ({employees.length} Hired)</div>
                  <div className="text-[11px] text-slate-400">Har employee ki profile edit karein, filter karein ya seedha Cabin Chat kholein</div>
                </div>
                <div className="flex items-center gap-2">
                  {notice && <span className="text-xs text-emerald-400 font-bold">{notice}</span>}
                  <button onClick={doRefresh} className="px-3 py-1.5 rounded-xl bg-indigo-600 hover:bg-indigo-500 text-xs font-bold">{refreshing ? "..." : "↻ Refresh"}</button>
                  <button onClick={onClose} className="px-3 py-1.5 rounded-xl bg-red-600 hover:bg-red-500 text-xs font-bold">Close</button>
                </div>
              </div>
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div className="flex gap-1.5 flex-wrap">
                  {[["All","All (19)"],["Executive Management","Executive"],["Technology","Tech"],["Creative","Creative"],["Business","Business"]].map(([v, lbl]) => (
                    <button key={v} onClick={() => setDept(v)} className={`px-2.5 py-1 rounded-lg text-[11px] font-bold ${dept === v ? "bg-purple-600 text-white" : "bg-slate-800 text-slate-300 hover:bg-slate-700"}`}>{lbl}</button>
                  ))}
                </div>
                <input value={search} onChange={e => setSearch(e.target.value)} placeholder="Search name, role, degree..." className="px-3 py-1.5 rounded-xl bg-slate-900 border border-slate-700 text-xs outline-none w-56" />
              </div>
            </div>

            <div className="p-5 overflow-y-auto grid grid-cols-1 md:grid-cols-2 gap-4">
              {shown.map(emp => {
                const isEd = editId === emp.id;
                return (
                  <div key={emp.id} className="p-4 rounded-2xl bg-[#050814] border border-slate-800 hover:border-purple-500/50 flex gap-4">
                    <div className="w-20 h-24 shrink-0 rounded-xl overflow-hidden border border-slate-700">
                      <FullBodyCharacter empId={emp.id} talking={false} />
                    </div>
                    <div className="flex-1 text-xs space-y-1.5 min-w-0">
                      <div className="flex justify-between items-start gap-2">
                        <div className="min-w-0">
                          <div className="font-bold text-sm text-white truncate">{emp.name}</div>
                          <div className="text-purple-400 font-semibold truncate">{emp.designation} · {emp.department}</div>
                        </div>
                        <span className="px-2 py-0.5 rounded-full bg-emerald-600/20 text-emerald-400 text-[10px] font-bold shrink-0">{emp.performance || "4.8/5"}</span>
                      </div>

                      {isEd ? (
                        <div className="space-y-1.5 pt-1">
                          <div className="grid grid-cols-2 gap-1.5">
                            <input value={form.education} onChange={e => setForm({...form, education: e.target.value})} placeholder="Education" className="px-2 py-1 rounded bg-slate-900 border border-slate-700 text-[11px]" />
                            <input value={form.salary_inr} onChange={e => setForm({...form, salary_inr: e.target.value})} placeholder="Cost Share" className="px-2 py-1 rounded bg-slate-900 border border-slate-700 text-[11px]" />
                            <input value={form.shift_timing} onChange={e => setForm({...form, shift_timing: e.target.value})} placeholder="Shift Timing" className="px-2 py-1 rounded bg-slate-900 border border-slate-700 text-[11px]" />
                            <input value={form.performance} onChange={e => setForm({...form, performance: e.target.value})} placeholder="Rating" className="px-2 py-1 rounded bg-slate-900 border border-slate-700 text-[11px]" />
                          </div>
                          <input value={form.does_work} onChange={e => setForm({...form, does_work: e.target.value})} placeholder="Kya kaam karta hai" className="w-full px-2 py-1 rounded bg-slate-900 border border-slate-700 text-[11px]" />
                          <input value={form.does_not_work} onChange={e => setForm({...form, does_not_work: e.target.value})} placeholder="Kya nahi karta" className="w-full px-2 py-1 rounded bg-slate-900 border border-slate-700 text-[11px]" />
                          <div className="flex gap-1.5 pt-1">
                            <button disabled={saving} onClick={saveEdit} className="px-3 py-1 rounded-lg bg-emerald-600 text-white text-[10px] font-bold">Save</button>
                            <button onClick={() => setEditId(null)} className="px-3 py-1 rounded-lg bg-slate-800 text-slate-300 text-[10px] font-bold">Cancel</button>
                          </div>
                        </div>
                      ) : (
                        <>
                          <div className="grid grid-cols-2 gap-1 text-[11px] text-slate-300">
                            <div><b>Edu:</b> {emp.education || "MBA/B.Tech"}</div>
                            <div><b>Share:</b> <span className="text-emerald-400">{emp.salary_inr || "₹50/mo"}</span></div>
                            <div><b>Hired:</b> {emp.hired_at || "Dec 2026"}</div>
                            <div><b>Shift:</b> {emp.shift_timing || "24x7"}</div>
                          </div>
                          <div className="text-[11px] text-slate-300"><b className="text-emerald-400">Kaam:</b> {emp.does_work}</div>
                          <div className="text-[11px] text-rose-400"><b>Limit:</b> {emp.does_not_work}</div>
                          <div className="flex gap-2 pt-1.5">
                            <button onClick={() => { onOpenChat(emp.id); onClose(); }} className="px-3 py-1 rounded-lg bg-red-600 hover:bg-red-500 text-white text-[10px] font-bold">Open Cabin Chat</button>
                            <button onClick={() => startEdit(emp)} className="px-3 py-1 rounded-lg bg-slate-800 hover:bg-purple-600 text-slate-200 text-[10px] font-bold">Edit Profile</button>
                          </div>
                        </>
                      )}
                    </div>
                  </div>
                );
              })}
            </div>
          </div>
        </div>
      );
    }
    // === WORKSPACE_HR_PRO_END ===
'''

if "// === WORKSPACE_HR_PRO_START ===" in html and "// === WORKSPACE_HR_PRO_END ===" in html:
    html = re.sub(r'// === WORKSPACE_HR_PRO_START ===[\s\S]*?// === WORKSPACE_HR_PRO_END ===', pro_ui_components.strip(), html, count=1)
elif "// === BOARDROOM_PRO_START ===" in html:
    html = html.replace("// === BOARDROOM_PRO_START ===", pro_ui_components + "\n    // === BOARDROOM_PRO_START ===", 1)
elif "    function App() {" in html:
    html = html.replace("    function App() {", pro_ui_components + "\n    function App() {", 1)
else:
    raise RuntimeError("Insert marker nahi mila frontend/index.html mein!")

# B. Add reloadSignal support + Refresh button inside CabinChatView
if "reloadSignal" not in html:
    html = html.replace(
        "      voiceState, activeTalker, liveHeard, micError, ceoMicMuted, refresh\n    }) {",
        "      voiceState, activeTalker, liveHeard, micError, ceoMicMuted, refresh, reloadSignal\n    }) {",
        1
    )
    html = html.replace(
        "useEffect(() => { loadWsFiles(); }, []);",
        "useEffect(() => { loadWsFiles(); }, []);\n      useEffect(() => { if (reloadSignal > 0) { loadChat(selectedEmp); loadWsFiles(); } }, [reloadSignal]);",
        1
    )
    html = html.replace(
        '<button onClick={clearChat} className="px-2 py-1 rounded-lg bg-slate-800 hover:bg-red-600">Clear</button>',
        '<button onClick={() => { loadChat(selectedEmp); loadWsFiles(); refresh(); flash("Refreshed!"); }} className="px-2 py-1 rounded-lg bg-indigo-600/30 hover:bg-indigo-600 text-indigo-200 font-bold" title="Refresh chat & files">↻ Refresh</button>\n                <button onClick={clearChat} className="px-2 py-1 rounded-lg bg-slate-800 hover:bg-red-600">Clear</button>',
        1
    )

# C. Add Global Shell states & handleGlobalRefresh inside App()
if "const [navOpen, setNavOpen]" not in html:
    html = html.replace(
        'const [showHrDir, setShowHrDir] = useState(false);',
        'const [showHrDir, setShowHrDir] = useState(false);\n      const [navOpen, setNavOpen] = useState(true);\n      const [globalRefreshing, setGlobalRefreshing] = useState(false);\n      const [reloadSignal, setReloadSignal] = useState(0);\n      const [serverOnline, setServerOnline] = useState(true);',
        1
    )

if "const handleGlobalRefresh" not in html:
    old_refresh = '''      const refresh = async () => {
        try {
          const [ov, em, fl] = await Promise.all([
            fetch(`${API}/api/overview`).then(r => r.json()),
            fetch(`${API}/api/employees`).then(r => r.json()),
            fetch(`${API}/api/workspace/files`).then(r => r.json())
          ]);
          setOverview(ov); setEmployees(em); setFiles(fl);
        } catch {}
      };'''
    new_refresh = '''      const refresh = async () => {
        try {
          const [ov, em, fl] = await Promise.all([
            fetch(`${API}/api/overview`).then(r => r.json()),
            fetch(`${API}/api/employees`).then(r => r.json()),
            fetch(`${API}/api/workspace/files`).then(r => r.json())
          ]);
          setOverview(ov); setEmployees(em); setFiles(fl);
          setServerOnline(true);
        } catch {
          setServerOnline(false);
        }
      };

      const handleGlobalRefresh = async () => {
        setGlobalRefreshing(true);
        await refresh();
        setReloadSignal(s => s + 1);
        setTimeout(() => setGlobalRefreshing(false), 350);
      };

      const toggleFullscreen = () => {
        if (!document.fullscreenElement) document.documentElement.requestFullscreen?.();
        else document.exitFullscreen?.();
      };'''
    if old_refresh in html:
        html = html.replace(old_refresh, new_refresh, 1)

# D. Replace HR Directory Modal in App() with HrDirectoryProModal
hr_pat = re.compile(r'\{\/\* HR EMPLOYEE DIRECTORY MODAL \*\/\}[\s\S]*?(?=\{\/\* AUDIO MIXER MODAL \*\/\})')
new_hr_call = '''{/* HR EMPLOYEE DIRECTORY MODAL */}
          {showHrDir && (
            <HrDirectoryProModal
              employees={employees}
              onClose={() => setShowHrDir(false)}
              onRefresh={refresh}
              onOpenChat={(id) => { setSelectedEmp(id); setTab("chat"); }}
            />
          )}

          '''
if hr_pat.search(html):
    html = hr_pat.sub(new_hr_call, html, count=1)

# E. Replace Sidebar with Collapsible Pro Sidebar
sidebar_pat = re.compile(r'\{\/\* Sidebar \*\/\}[\s\S]*?(?=\{\/\* Main Area \*\/\})')
new_sidebar = '''{/* Sidebar */}
          <aside className={`${navOpen ? "w-56" : "w-16"} bg-[#0a0f1f] border-r border-slate-800 flex flex-col transition-all duration-200 shrink-0`}>
            <div className="p-3 border-b border-slate-800 flex items-center justify-between gap-2">
              <div className="flex items-center gap-2.5 min-w-0">
                <div className="w-9 h-9 rounded-full bg-red-600 flex items-center justify-center font-black text-lg border-2 border-white/80 shrink-0">G</div>
                {navOpen && (
                  <div className="min-w-0">
                    <div className="font-bold text-xs text-white truncate">GAUTAM AI CORP</div>
                    <div className="text-[10px] text-red-400 font-semibold">VIRTUAL HQ</div>
                  </div>
                )}
              </div>
              {navOpen && (
                <button onClick={() => setNavOpen(false)} className="px-1.5 py-1 rounded-lg bg-slate-800 hover:bg-slate-700 text-[10px] text-slate-300 font-bold" title="Compact Sidebar">«</button>
              )}
            </div>
            {!navOpen && (
              <button onClick={() => setNavOpen(true)} className="mx-auto mt-2 px-2 py-1 rounded-lg bg-slate-800 hover:bg-red-600 text-xs font-bold" title="Expand Sidebar">»</button>
            )}
            <nav className="p-2 space-y-1 text-xs font-medium">
              {[
                ["meeting", "📹", "Video Boardroom"],
                ["office",  "🏢", "Live Virtual Office"],
                ["files",   "📁", "Workspace Files"],
                ["chat",    "💬", "Cabin Chat"],
                ["settings","⚙️", "API & Budget"]
              ].map(([k, ic, lbl]) => (
                <button key={k} onClick={() => setTab(k)} title={lbl}
                  className={`w-full flex items-center ${navOpen ? "gap-2.5 px-3" : "justify-center px-1"} py-2.5 rounded-xl transition ${tab===k ? "bg-red-600 text-white shadow shadow-red-600/30" : "hover:bg-slate-800 text-slate-300"}`}>
                  <span>{ic}</span>
                  {navOpen && <span className="truncate">{lbl}</span>}
                </button>
              ))}
            </nav>
            <div className="p-2 mt-auto border-t border-slate-800 space-y-1.5">
              <button onClick={() => setShowHrDir(true)} title="HR Employee List (19)" className="w-full py-2 rounded-xl bg-purple-600 hover:bg-purple-500 text-xs font-bold">
                {navOpen ? `👥 HR List (${employees.length})` : "👥"}
              </button>
              <button onClick={() => setShowMixer(true)} title="Audio & Mic Mixer" className="w-full py-2 rounded-xl bg-indigo-600 hover:bg-indigo-500 text-xs font-bold">
                {navOpen ? "🎛️ Audio & Mic Mixer" : "🎛️"}
              </button>
              <a href="/control" title="PC & Automation" className="block text-center w-full py-2 rounded-xl bg-emerald-600 hover:bg-emerald-500 text-xs font-bold">
                {navOpen ? "💻 PC & Automation" : "💻"}
              </a>
              <button onClick={stopVoice} title="Stop Voice" className="w-full py-2 rounded-xl bg-red-600/20 border border-red-500/40 text-red-400 hover:bg-red-600 hover:text-white text-xs font-bold">
                {navOpen ? "⏹ STOP VOICE" : "⏹"}
              </button>
            </div>
          </aside>

          '''
if sidebar_pat.search(html):
    html = sidebar_pat.sub(new_sidebar, html, count=1)

# F. Replace Top Header with Global Control & Refresh Header
header_pat = re.compile(r'<header[\s\S]*?</header>')
new_header = '''<header className="h-13 px-4 py-2 border-b border-slate-800 bg-[#0a0f1f] flex items-center justify-between gap-2 text-xs shrink-0">
              <div className="flex items-center gap-2 min-w-0">
                <span className="px-2.5 py-1 rounded-full bg-red-600/20 text-red-400 border border-red-500/30 font-bold truncate">CEO: Gautam Kumar Pandit</span>
                <span className={`px-2 py-0.5 rounded-full text-[10px] font-bold flex items-center gap-1 ${serverOnline ? "bg-emerald-600/20 text-emerald-400" : "bg-red-600/20 text-red-400"}`}>
                  <span className={`w-1.5 h-1.5 rounded-full ${serverOnline ? "bg-emerald-400" : "bg-red-400"}`}></span>
                  {serverOnline ? "Online" : "Offline"}
                </span>
                {meeting && <span className="px-2 py-0.5 rounded bg-slate-800 text-emerald-400 font-mono text-[11px]">⏱ {fmtTime(meetSeconds)}</span>}
              </div>

              <div className="flex items-center gap-1.5 shrink-0">
                {voiceState === "listening" && liveHeard && <span className="text-amber-400 font-bold truncate max-w-[160px] hidden lg:inline">"{liveHeard}"</span>}
                <button
                  onClick={handleGlobalRefresh}
                  className="px-2.5 py-1.5 rounded-xl bg-indigo-600 hover:bg-indigo-500 text-white text-[11px] font-bold"
                  title="Refresh entire dashboard, active chat & live office"
                >{globalRefreshing ? "Refreshing..." : "↻ Refresh"}</button>
                <button
                  onClick={() => { setMutedAll(m => !m); stopVoice(); }}
                  className={`px-2.5 py-1.5 rounded-xl text-[11px] font-bold ${mutedAll ? "bg-red-600 text-white" : "bg-slate-800 hover:bg-slate-700 text-slate-200"}`}
                  title="Mute / Unmute all AI voices"
                >{mutedAll ? "🔇 Muted" : "🔊 Audio"}</button>
                <button
                  onClick={toggleFullscreen}
                  className="px-2 py-1.5 rounded-xl bg-slate-800 hover:bg-slate-700 text-slate-300 text-[11px] font-bold"
                  title="Toggle Fullscreen"
                >⛶</button>
                <button
                  onClick={() => setTab("settings")}
                  className="px-2.5 py-1.5 rounded-xl bg-slate-900 border border-slate-800 hover:border-emerald-500/40 text-[11px]"
                  title="Open API & Budget"
                >Spend: <b className="text-emerald-400">₹{overview?.budget?.spent_inr ?? 0}</b> / ₹{overview?.budget?.limit_inr ?? 1000}</button>
              </div>
            </header>'''
if header_pat.search(html):
    html = header_pat.sub(new_header, html, count=1)

# G. Make Live Office iframe refreshable via reloadSignal
html = html.replace(
    '{tab === "office" && <iframe src="/office" allow="microphone; camera" className="w-full h-full border-0" />}',
    '{tab === "office" && <iframe key={reloadSignal} src="/office" allow="microphone; camera" className="w-full h-full border-0" />}',
    1
)

# H. Replace basic Workspace Files tab with WorkspaceFilesProView
files_pat = re.compile(r'\{tab === "files" && \([\s\S]*?(?=\{tab === "chat" &&)')
new_files_call = '''{tab === "files" && (
              <WorkspaceFilesProView
                employees={employees}
                onChatWithEmployee={(id) => { setSelectedEmp(id); setTab("chat"); }}
                reloadSignal={reloadSignal}
              />
            )}

            '''
if files_pat.search(html):
    html = files_pat.sub(new_files_call, html, count=1)

# I. Pass reloadSignal to CabinChatView
if "reloadSignal={reloadSignal}" not in html.split("function App()")[1].split('tab === "settings"')[0]:
    html = html.replace(
        "refresh={refresh}\n              />",
        "refresh={refresh}\n                reloadSignal={reloadSignal}\n              />",
        1
    )

p.write_text(html, encoding="utf-8")
print("ALL interfaces upgraded with Global Refresh, Workspace Studio, HR Pro & Collapsible Shell!")
