# -*- coding: utf-8 -*-
import re, py_compile
from pathlib import Path

mp = Path("backend/main.py")
mcode = mp.read_text(encoding="utf-8-sig").replace("\ufeff", "")
if "master_suite_router" not in mcode:
    mcode += "\nimport master_suite_router as _msr\napp.include_router(_msr.router)\n"
mp.write_text(mcode, encoding="utf-8")

for f in ["backend/workspace_studio_router.py", "backend/master_suite_router.py", "backend/main.py"]:
    py_compile.compile(f, doraise=True)

idx = Path("frontend/index.html")
html = idx.read_text(encoding="utf-8-sig")

# Upgraded WorkspaceFilesStudio with guaranteed live file opening, Drag-Drop, Rename, Word Count & 1-Click Creators
ws_v3 = r'''    // === WORKSPACE_STUDIO_V2_START ===
    function WorkspaceFilesStudio({ employees }) {
      const empList = Array.isArray(employees) && employees.length ? employees : [{ id: "ALEX", name: "Arjun (अर्जुन)", designation: "Managing Director" }];
      const [files, setFiles] = React.useState([]);
      const [wsPath, setWsPath] = React.useState("");
      const [kindFilter, setKindFilter] = React.useState("all");
      const [empFilter, setEmpFilter] = React.useState("ALL");
      const [searchQ, setSearchQ] = React.useState("");
      const [selected, setSelected] = React.useState(null);
      const [editing, setEditing] = React.useState(false);
      const [editText, setEditText] = React.useState("");
      const [showChat, setShowChat] = React.useState(true);
      const [dragOver, setDragOver] = React.useState(false);
      const [pulseOpen, setPulseOpen] = React.useState(false);

      const [chatEmp, setChatEmp] = React.useState(empList[0].id);
      const [chatLog, setChatLog] = React.useState([]);
      const [chatInput, setChatInput] = React.useState("");
      const [chatBusy, setChatBusy] = React.useState(false);
      const [voiceOn, setVoiceOn] = React.useState(true);
      const [listening, setListening] = React.useState(false);
      const [toast, setToast] = React.useState("");

      const fileUpRef = React.useRef(null);
      const audioRef = React.useRef(null);
      const chatEndRef = React.useRef(null);
      const viewerRef = React.useRef(null);

      const flash = (m) => { setToast(m); setTimeout(() => setToast(""), 3000); };
      React.useEffect(() => { chatEndRef.current?.scrollIntoView({ behavior: "smooth" }); }, [chatLog]);

      // ALWAYS fetch fresh file content from disk when opening!
      const openFileFresh = async (fOrRel) => {
        const rel = typeof fOrRel === "string" ? fOrRel : fOrRel?.rel_path;
        if (!rel) return;
        try {
          const fresh = await fetch(`${API}/api/ws-studio/read?rel_path=${encodeURIComponent(rel)}`).then(r => {
            if (!r.ok) throw new Error("not found");
            return r.json();
          });
          setSelected(fresh);
          setEditing(false);
          setEditText(fresh.preview || "");
          setPulseOpen(true);
          setTimeout(() => setPulseOpen(false), 700);
          if (viewerRef.current) viewerRef.current.scrollTop = 0;
          flash(`✅ फाइल खुल गई: ${fresh.name}`);
        } catch {
          if (typeof fOrRel === "object" && fOrRel) {
            setSelected(fOrRel);
            setEditing(false);
            setEditText(fOrRel.preview || "");
          } else {
            flash("फाइल डिस्क पर नहीं मिली — Refresh करें");
          }
        }
      };

      const loadFiles = async (openRel = null) => {
        try {
          const r = await fetch(`${API}/api/ws-studio/files`).then(x => x.json());
          const list = r.files || [];
          setFiles(list);
          setWsPath(r.workspace_path || "");
          if (openRel) { await openFileFresh(openRel); return; }
          if (!selected && list.length) { setSelected(list[0]); setEditText(list[0].preview || ""); }
        } catch {}
      };
      React.useEffect(() => { loadFiles(); }, []);

      const saveEdit = async () => {
        if (!selected) return;
        await fetch(`${API}/api/ws-studio/save`, {
          method: "POST", headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ rel_path: selected.rel_path, content: editText })
        });
        setEditing(false);
        flash("✅ फाइल सेव हो गई!");
        loadFiles(selected.rel_path);
      };

      const renameSelected = async () => {
        if (!selected) return;
        const nn = prompt("फाइल का नया नाम लिखें:", selected.name);
        if (!nn || !nn.trim() || nn.trim() === selected.name) return;
        const r = await fetch(`${API}/api/ws-studio/rename`, {
          method: "POST", headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ rel_path: selected.rel_path, new_name: nn.trim() })
        }).then(x => x.json());
        if (r.ok) { flash(`Renamed -> ${r.name}`); loadFiles(r.rel_path); }
      };

      const createNewFile = async () => {
        const fname = prompt("नई फाइल का नाम लिखें (जैसे: title.txt, script.md):");
        if (!fname || !fname.trim()) return;
        const clean = fname.trim();
        await fetch(`${API}/api/ws-studio/save`, {
          method: "POST", headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ rel_path: clean, content: "" })
        });
        loadFiles(clean);
      };

      const doUploadFile = async (f) => {
        if (!f) return;
        const fd = new FormData();
        fd.append("file", f);
        fd.append("agent_id", empFilter !== "ALL" ? empFilter : chatEmp);
        const r = await fetch(`${API}/api/ws-studio/upload`, { method: "POST", body: fd }).then(x => x.json());
        if (r.ok) { flash(`⬆ अपलोड हो गई: ${r.name}`); loadFiles(r.rel_path); }
      };

      const quickMakeThumbnail = async () => {
        const title = prompt("Thumbnail का बड़ा टाइटल लिखें:", "VIRAL HINDI REMIX 2026");
        if (!title || !title.trim()) return;
        flash("🎨 1280×720 Thumbnail बन रहा है...");
        const r = await fetch(`${API}/api/suite/thumbnail/create`, {
          method: "POST", headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ title: title.trim(), subtitle: "GAUTAM AI CORP" })
        }).then(x => x.json());
        if (r.ok) { await loadFiles(r.rel_path); }
      };

      const deleteFile = async (f) => {
        if (!f || !confirm(`Delete ${f.name}?`)) return;
        await fetch(`${API}/api/ws-studio/delete`, {
          method: "POST", headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ rel_path: f.rel_path })
        });
        setSelected(null);
        flash("फाइल डिलीट हो गई!");
        loadFiles();
      };

      const speakText = async (txt, voice) => {
        if (!voiceOn || !txt) return;
        if (audioRef.current) { try { audioRef.current.pause(); } catch {} }
        try {
          const fd = new FormData();
          fd.append("text", txt);
          fd.append("voice", voice || "hi-IN-MadhurNeural");
          const blob = await fetch(`${API}/api/voice/natural-tts`, { method: "POST", body: fd }).then(r => r.blob());
          const a = new Audio(URL.createObjectURL(blob));
          audioRef.current = a;
          a.play();
        } catch {}
      };

      const sendChat = async (overrideMsg = null) => {
        const msg = (overrideMsg !== null ? overrideMsg : chatInput).trim();
        if (!msg || chatBusy) return;
        if (overrideMsg === null) setChatInput("");
        setChatBusy(true);
        const curEmpObj = empList.find(e => e.id === chatEmp) || empList[0];
        setChatLog(p => [...p, { who: "you", text: msg, time: new Date().toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" }) }]);

        try {
          const r = await fetch(`${API}/api/ws-studio/chat`, {
            method: "POST", headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ agent_id: chatEmp, message: msg, selected_file: selected?.rel_path || "", voice_mode: true })
          }).then(x => x.json());

          const matched = r.matched_files || [];
          setChatLog(p => [...p, {
            who: "ai", name: curEmpObj.name, text: r.reply || "जी, चेक कर लिया।",
            files: matched, time: new Date().toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" })
          }]);

          if (r.created_file) await loadFiles(r.created_file.rel_path);
          else if (matched.length > 0) await openFileFresh(matched[0]);

          setChatBusy(false);
          speakText(r.reply, r.voice);
        } catch {
          setChatBusy(false);
          flash("Chat error — सर्वर चेक करें");
        }
      };

      const startMic = () => {
        const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
        if (!SR) { flash("Mic Chrome/Edge में चलता है"); return; }
        const rec = new SR();
        rec.lang = "hi-IN"; rec.interimResults = false;
        setListening(true);
        rec.onresult = (e) => {
          const txt = e.results[0][0].transcript;
          setListening(false);
          if (txt) sendChat(txt);
        };
        rec.onerror = () => setListening(false);
        rec.onend = () => setListening(false);
        rec.start();
      };

      const filtered = files.filter(f =>
        (kindFilter === "all" || f.kind === kindFilter) &&
        (empFilter === "ALL" || f.agent_id === empFilter) &&
        (!searchQ.trim() || `${f.name} ${f.agent_name} ${f.preview}`.toLowerCase().includes(searchQ.toLowerCase()))
      );

      const iconFor = (k) => k === "video" ? "🎬" : k === "audio" ? "🎵" : k === "image" ? "🖼" : k === "code" ? "💻" : "📄";
      const wordCount = selected && (selected.kind === "docs" || selected.kind === "code")
        ? (selected.preview || "").trim().split(/\s+/).filter(Boolean).length : 0;

      return (
        <div
          onDragOver={e => { e.preventDefault(); setDragOver(true); }}
          onDragLeave={() => setDragOver(false)}
          onDrop={e => { e.preventDefault(); setDragOver(false); if (e.dataTransfer.files?.[0]) doUploadFile(e.dataTransfer.files[0]); }}
          className={`flex-1 flex flex-col bg-[#050814] overflow-hidden text-xs relative ${dragOver ? "ring-2 ring-cyan-400" : ""}`}
        >
          {toast && <div className="fixed top-14 right-5 z-50 px-3.5 py-2 rounded-xl bg-emerald-600 text-white font-bold shadow-xl">{toast}</div>}
          <input ref={fileUpRef} type="file" onChange={e => { if (e.target.files?.[0]) doUploadFile(e.target.files[0]); e.target.value = ""; }} className="hidden" />

          {/* TOP STUDIO CONTROLLER BAR */}
          <div className="px-4 py-2.5 bg-[#080e20] border-b border-slate-800 flex flex-wrap items-center justify-between gap-2 shrink-0">
            <div>
              <div className="text-sm font-black text-white">Workspace Files & AI Media Studio ({files.length})</div>
              <div className="text-[10px] text-slate-400 truncate max-w-md">Drag & Drop Video/Audio/Image here · {wsPath}</div>
            </div>
            <div className="flex items-center gap-1.5 flex-wrap">
              <button onClick={() => sendChat("नया वायरल YouTube टाइटल और SEO टैग्स लिखकर सेव करो")} className="px-2.5 py-1.5 rounded-xl bg-amber-500 hover:bg-amber-400 text-black font-bold">✨ Auto Title</button>
              <button onClick={() => sendChat("एक शानदार 60 सेकंड की YouTube स्क्रिप्ट लिखकर सेव करो")} className="px-2.5 py-1.5 rounded-xl bg-purple-600 hover:bg-purple-500 text-white font-bold">📝 Auto Script</button>
              <button onClick={quickMakeThumbnail} className="px-2.5 py-1.5 rounded-xl bg-pink-600 hover:bg-pink-500 text-white font-bold">🎨 Thumbnail</button>
              <button onClick={() => fileUpRef.current?.click()} className="px-2.5 py-1.5 rounded-xl bg-cyan-600 hover:bg-cyan-500 text-white font-bold">⬆ Upload</button>
              <button onClick={createNewFile} className="px-2.5 py-1.5 rounded-xl bg-emerald-600 hover:bg-emerald-500 text-white font-bold">+ New</button>
              <button onClick={() => loadFiles(selected?.rel_path)} className="px-2.5 py-1.5 rounded-xl bg-indigo-600 hover:bg-indigo-500 text-white font-bold">↻</button>
              <button onClick={() => fetch(`${API}/api/ws-studio/open-pc`, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ rel_path: "" }) })} className="px-2.5 py-1.5 rounded-xl bg-slate-800 hover:bg-slate-700 font-bold">📂 PC</button>
              <button onClick={() => setShowChat(s => !s)} className={`px-2.5 py-1.5 rounded-xl font-bold ${showChat ? "bg-red-600 text-white" : "bg-slate-800 text-slate-300"}`}>💬</button>
            </div>
          </div>

          <div className="flex-1 flex overflow-hidden">
            {/* LEFT: FILE LIST */}
            <div className="w-64 bg-[#070c1b] border-r border-slate-800 p-3 flex flex-col gap-2 shrink-0 overflow-hidden">
              <input value={searchQ} onChange={e => setSearchQ(e.target.value)} placeholder="Search title, script, video..." className="px-3 py-1.5 rounded-xl bg-slate-900 border border-slate-700 outline-none" />
              <select value={empFilter} onChange={e => setEmpFilter(e.target.value)} className="px-2.5 py-1.5 rounded-xl bg-slate-900 border border-slate-700 outline-none text-[11px]">
                <option value="ALL">All Employees</option>
                {empList.map(e => <option key={e.id} value={e.id}>{e.name}</option>)}
              </select>
              <div className="flex gap-1 flex-wrap text-[10px] font-bold">
                {[["all","All"],["video","🎬"],["audio","🎵"],["image","🖼"],["docs","📄"],["code","💻"]].map(([k, lbl]) => (
                  <button key={k} onClick={() => setKindFilter(k)} className={`px-2 py-1 rounded-lg ${kindFilter === k ? "bg-red-600 text-white" : "bg-slate-900 text-slate-400 hover:text-white"}`}>{lbl}</button>
                ))}
              </div>
              <div className="flex-1 overflow-y-auto space-y-1.5 pr-0.5">
                {filtered.length === 0 ? (
                  <div className="text-center text-slate-500 py-8 text-[11px]">कोई फाइल नहीं मिली।</div>
                ) : filtered.map(f => (
                  <button key={f.rel_path} onClick={() => openFileFresh(f)}
                    className={`w-full text-left p-2.5 rounded-xl border transition ${selected?.rel_path === f.rel_path ? "bg-red-600/20 border-red-500" : "bg-slate-900/70 border-slate-800 hover:border-slate-600"}`}>
                    <div className="font-bold text-white truncate">{iconFor(f.kind)} {f.name}</div>
                    <div className="flex justify-between text-[10px] text-slate-400 mt-0.5">
                      <span className="text-cyan-300 truncate max-w-[120px]">{f.agent_name}</span>
                      <span>{f.size_kb} KB</span>
                    </div>
                  </button>
                ))}
              </div>
            </div>

            {/* CENTER: UNIVERSAL VIEWER */}
            <div className="flex-1 flex flex-col p-4 overflow-hidden bg-[#040712]">
              {!selected ? (
                <div className="flex-1 flex items-center justify-center text-slate-500">बाईं तरफ से कोई फाइल चुनें या ऊपर ✨ Auto Title / 📝 Auto Script दबाएं।</div>
              ) : (
                <div className={`flex-1 flex flex-col rounded-2xl bg-[#090f22] border transition-all overflow-hidden ${pulseOpen ? "border-emerald-400 ring-2 ring-emerald-400/40" : "border-slate-800"}`}>
                  <div className="px-4 py-3 bg-[#0d152e] border-b border-slate-800 flex flex-wrap items-center justify-between gap-2">
                    <div className="min-w-0">
                      <div className="font-bold text-sm text-white truncate">{iconFor(selected.kind)} {selected.name}</div>
                      <div className="text-[10px] text-slate-400">{selected.agent_name} · {selected.size_kb} KB {wordCount > 0 ? `· ${wordCount} words` : ""} · {selected.modified}</div>
                    </div>
                    <div className="flex gap-1.5 flex-wrap text-[11px] font-bold">
                      {(selected.kind === "docs" || selected.kind === "code") && (
                        editing ? (
                          <button onClick={saveEdit} className="px-3 py-1 rounded-lg bg-emerald-600 text-white">Save</button>
                        ) : (
                          <button onClick={() => setEditing(true)} className="px-3 py-1 rounded-lg bg-amber-500 text-black">Edit</button>
                        )
                      )}
                      <button onClick={renameSelected} className="px-2.5 py-1 rounded-lg bg-slate-800 hover:bg-slate-700">Rename</button>
                      {(selected.kind === "docs" || selected.kind === "code") && (
                        <button onClick={() => { navigator.clipboard?.writeText(selected.preview || ""); flash("Copied!"); }} className="px-2.5 py-1 rounded-lg bg-slate-800 hover:bg-slate-700">Copy</button>
                      )}
                      <a href={`${API}${selected.url}`} download={selected.name} className="px-2.5 py-1 rounded-lg bg-indigo-600 hover:bg-indigo-500 text-white">Download</a>
                      <button onClick={() => fetch(`${API}/api/ws-studio/open-pc`, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ rel_path: selected.rel_path }) })} className="px-2.5 py-1 rounded-lg bg-slate-800 hover:bg-slate-700">Open PC</button>
                      <button onClick={() => deleteFile(selected)} className="px-2.5 py-1 rounded-lg bg-red-600/80 hover:bg-red-600 text-white">Delete</button>
                    </div>
                  </div>

                  <div ref={viewerRef} className="flex-1 overflow-y-auto p-4 flex flex-col">
                    {selected.kind === "video" && (
                      <video key={selected.url} controls autoPlay src={`${API}${selected.url}`} className="w-full max-h-[65vh] rounded-xl bg-black border border-slate-800 my-auto" />
                    )}
                    {selected.kind === "audio" && (
                      <div className="my-auto p-6 rounded-2xl bg-[#050814] border border-cyan-500/40 space-y-4 text-center">
                        <div className="text-4xl">🎵</div>
                        <div className="font-bold text-base text-white">{selected.name}</div>
                        <audio key={selected.url} controls autoPlay src={`${API}${selected.url}`} className="w-full" />
                      </div>
                    )}
                    {selected.kind === "image" && (
                      <img src={`${API}${selected.url}?t=${Date.now()}`} alt={selected.name} className="max-h-[68vh] object-contain rounded-xl bg-black border border-slate-800 mx-auto my-auto" />
                    )}
                    {(selected.kind === "docs" || selected.kind === "code") && (
                      editing ? (
                        <textarea value={editText} onChange={e => setEditText(e.target.value)} className="flex-1 w-full p-3 rounded-xl bg-[#040712] border border-amber-500/50 text-slate-100 font-mono text-xs outline-none resize-none" />
                      ) : (
                        <pre className="flex-1 whitespace-pre-wrap font-mono text-xs text-slate-200 leading-relaxed select-text">{selected.preview || "(Empty file)"}</pre>
                      )
                    )}
                  </div>
                </div>
              )}
            </div>

            {/* RIGHT: LIVE FILE-AWARE EMPLOYEE CHAT */}
            {showChat && (
              <div className="w-80 bg-[#070c1b] border-l border-slate-800 flex flex-col shrink-0 overflow-hidden">
                <div className="p-3 bg-[#0c142c] border-b border-slate-800 space-y-2">
                  <div className="flex items-center justify-between">
                    <span className="font-bold text-white">💬 Ask Employee About Files</span>
                    <button onClick={() => setVoiceOn(v => !v)} className={`px-2 py-0.5 rounded-lg text-[10px] font-bold ${voiceOn ? "bg-emerald-600/25 text-emerald-300" : "bg-slate-800 text-slate-400"}`}>
                      {voiceOn ? "🔊 Voice ON" : "🔇 Mute"}
                    </button>
                  </div>
                  <select value={chatEmp} onChange={e => setChatEmp(e.target.value)} className="w-full px-2.5 py-1.5 rounded-xl bg-slate-900 border border-slate-700 text-white font-bold outline-none">
                    {empList.map(e => <option key={e.id} value={e.id}>{e.name} — {e.designation}</option>)}
                  </select>
                </div>

                <div className="flex-1 overflow-y-auto p-3 space-y-2.5">
                  {chatLog.length === 0 && (
                    <div className="text-center text-slate-400 py-6 space-y-1 text-[11px]">
                      <div className="text-white font-bold">पूछें या नई फाइल बनवाएं!</div>
                      <div>"नया टाइटल और स्क्रिप्ट लिखकर सेव करो" या "अपनी फाइल दिखाओ"</div>
                    </div>
                  )}
                  {chatLog.map((m, i) => (
                    <div key={i} className={`p-2.5 rounded-2xl text-[11px] space-y-1.5 ${m.who === "you" ? "bg-red-600/25 border border-red-500/30 text-rose-100 ml-6" : "bg-slate-900 border border-slate-800 text-slate-200 mr-4"}`}>
                      <div className="flex justify-between text-[9px] text-slate-400"><b>{m.who === "you" ? "आप (CEO)" : m.name}</b><span>{m.time}</span></div>
                      <div className="leading-relaxed select-text">{m.text}</div>
                      {m.files && m.files.length > 0 && (
                        <div className="space-y-1 pt-1">
                          {m.files.map((mf, j) => (
                            <button key={j} onClick={() => openFileFresh(mf)} className="w-full text-left px-2 py-1.5 rounded-lg bg-[#050814] hover:bg-emerald-600/40 border border-emerald-500/40 text-emerald-300 font-bold truncate">
                              {iconFor(mf.kind)} Open: {mf.name}
                            </button>
                          ))}
                        </div>
                      )}
                    </div>
                  ))}
                  {chatBusy && <div className="text-[11px] text-indigo-300 animate-pulse px-2">फाइल चेक कर रहा है...</div>}
                  <div ref={chatEndRef} />
                </div>

                <div className="px-3 pb-1.5 flex gap-1 overflow-x-auto whitespace-nowrap">
                  {["नया टाइटल लिखकर सेव करो", "स्क्रिप्ट लिखकर सेव करो", "अपनी फाइल दिखाओ", "वीडियो दिखाओ", "गाना दिखाओ"].map(q => (
                    <button key={q} onClick={() => sendChat(q)} className="px-2.5 py-1 rounded-full bg-slate-800 hover:bg-emerald-600 text-[10px] font-semibold text-slate-200 shrink-0">{q}</button>
                  ))}
                </div>

                <div className="p-2.5 border-t border-slate-800 flex items-center gap-1.5">
                  <button onClick={startMic} className={`px-2.5 py-2 rounded-xl font-bold shrink-0 ${listening ? "bg-amber-500 text-black animate-pulse" : "bg-emerald-600 hover:bg-emerald-500 text-white"}`}>🎤</button>
                  <input value={chatInput} onChange={e => setChatInput(e.target.value)} onKeyDown={e => e.key === "Enter" && sendChat()}
                    placeholder="पूछें या फाइल बनवाएं..." className="flex-1 px-2.5 py-2 rounded-xl bg-slate-900 border border-slate-700 outline-none" />
                  <button disabled={chatBusy || !chatInput.trim()} onClick={() => sendChat()} className="px-3 py-2 rounded-xl bg-red-600 hover:bg-red-500 text-white font-bold disabled:opacity-40 shrink-0">Send</button>
                </div>
              </div>
            )}
          </div>
        </div>
      );
    }
    // === WORKSPACE_STUDIO_V2_END ==='''

if "// === WORKSPACE_STUDIO_V2_START ===" in html:
    html = re.sub(r'// === WORKSPACE_STUDIO_V2_START ===[\s\S]*?// === WORKSPACE_STUDIO_V2_END ===', lambda m: ws_v3.strip(), html, count=1)

# Mount MasterSuiteModal if not already present
suite_modal = r'''    // === MASTER_SUITE_MODAL_START ===
    function MasterSuiteModal({ employees, onClose }) {
      const empList = Array.isArray(employees) && employees.length ? employees : [{ id: "ALEX", name: "Arjun" }, { id: "VISION", name: "Aryan" }];
      const [sub, setSub] = React.useState("e2e");
      const [fromId, setFromId] = React.useState(empList[0]?.id || "ALEX");
      const [toId, setToId] = React.useState(empList[1]?.id || "VISION");
      const [e2eTopic, setE2eTopic] = React.useState("");
      const [e2eLogs, setE2eLogs] = React.useState([]);
      const [tAgent, setTAgent] = React.useState(empList[0]?.id || "VISION");
      const [tText, setTText] = React.useState("");
      const [tInt, setTInt] = React.useState(0);
      const [tList, setTList] = React.useState([]);
      const [thTitle, setThTitle] = React.useState("2026 VIRAL REMIX");
      const [thSub, setThSub] = React.useState("GAUTAM AI CORP");
      const [thUrl, setThUrl] = React.useState("");
      const [vidStat, setVidStat] = React.useState(null);
      const [busy, setBusy] = React.useState(false);
      const [msg, setMsg] = React.useState("");

      const flash = (m) => { setMsg(m); setTimeout(() => setMsg(""), 3000); };
      const refreshAll = async () => {
        try {
          const [e, t, v] = await Promise.all([
            fetch(`${API}/api/suite/e2e`).then(r => r.json()),
            fetch(`${API}/api/suite/tasks`).then(r => r.json()),
            fetch(`${API}/api/suite/video/status`).then(r => r.json())
          ]);
          setE2eLogs(e.items || []); setTList(t.items || []); setVidStat(v);
        } catch {}
      };
      React.useEffect(() => { refreshAll(); const iv = setInterval(refreshAll, 5000); return () => clearInterval(iv); }, []);

      return (
        <div className="fixed inset-0 z-50 bg-black/80 backdrop-blur-sm flex items-center justify-center p-4">
          <div className="w-full max-w-3xl bg-[#0a1024] border border-cyan-500/50 rounded-3xl overflow-hidden shadow-2xl max-h-[88vh] flex flex-col text-xs">
            <div className="px-5 py-3.5 bg-[#0f172a] border-b border-slate-800 flex flex-wrap justify-between items-center gap-2">
              <div className="flex gap-1.5 flex-wrap font-bold">
                {[["e2e","🤝 E2E Collab"],["scheduler","⚙ Auto Tasks"],["thumbnail","🎨 Thumbnail"],["video","🎬 Video/FFmpeg"]].map(([k, lbl]) => (
                  <button key={k} onClick={() => setSub(k)} className={`px-3 py-1.5 rounded-xl ${sub === k ? "bg-red-600 text-white" : "bg-slate-800 text-slate-300"}`}>{lbl}</button>
                ))}
              </div>
              <div className="flex items-center gap-2">
                {msg && <span className="text-emerald-400 font-bold">{msg}</span>}
                <button onClick={onClose} className="px-3 py-1 rounded-xl bg-slate-800 hover:bg-red-600 font-bold text-white">Close</button>
              </div>
            </div>
            <div className="p-5 overflow-y-auto space-y-4">
              {sub === "e2e" && (
                <>
                  <div className="grid grid-cols-1 md:grid-cols-4 gap-2">
                    <select value={fromId} onChange={e => setFromId(e.target.value)} className="px-2.5 py-2 rounded-xl bg-slate-900 border border-slate-700">{empList.map(e => <option key={e.id} value={e.id}>From: {e.name}</option>)}</select>
                    <select value={toId} onChange={e => setToId(e.target.value)} className="px-2.5 py-2 rounded-xl bg-slate-900 border border-slate-700">{empList.map(e => <option key={e.id} value={e.id}>To: {e.name}</option>)}</select>
                    <input value={e2eTopic} onChange={e => setE2eTopic(e.target.value)} placeholder="Collab topic..." className="px-3 py-2 rounded-xl bg-slate-900 border border-slate-700" />
                    <button disabled={busy} onClick={async () => { if (!e2eTopic.trim()) return; setBusy(true); await fetch(`${API}/api/suite/e2e`, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ from_agent: fromId, to_agent: toId, topic: e2eTopic }) }); setE2eTopic(""); setBusy(false); flash("Done!"); refreshAll(); }} className="py-2 rounded-xl bg-emerald-600 text-white font-bold">Run E2E</button>
                  </div>
                  <div className="space-y-2">{e2eLogs.map(l => <div key={l.id} className="p-3 rounded-xl bg-slate-950 border border-slate-800 space-y-1"><div className="text-[10px] text-cyan-300 font-bold">{l.from_agent} ➔ {l.to_agent}</div><div className="text-slate-300"><b>{l.from_agent}:</b> {l.from_msg}</div><div className="text-emerald-300"><b>{l.to_agent}:</b> {l.to_reply}</div></div>)}</div>
                </>
              )}
              {sub === "scheduler" && (
                <>
                  <div className="grid grid-cols-1 md:grid-cols-5 gap-2">
                    <select value={tAgent} onChange={e => setTAgent(e.target.value)} className="px-2.5 py-2 rounded-xl bg-slate-900 border border-slate-700">{empList.map(e => <option key={e.id} value={e.id}>{e.name}</option>)}</select>
                    <input value={tText} onChange={e => setTText(e.target.value)} placeholder="Auto task..." className="md:col-span-2 px-3 py-2 rounded-xl bg-slate-900 border border-slate-700" />
                    <select value={tInt} onChange={e => setTInt(e.target.value)} className="px-2.5 py-2 rounded-xl bg-slate-900 border border-slate-700"><option value="0">Run Once</option><option value="30">Every 30m</option><option value="60">Hourly</option></select>
                    <button disabled={busy} onClick={async () => { if (!tText.trim()) return; setBusy(true); await fetch(`${API}/api/suite/tasks`, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ agent_id: tAgent, task_text: tText, interval_min: Number(tInt)||0 }) }); setTText(""); setBusy(false); flash("Started!"); refreshAll(); }} className="py-2 rounded-xl bg-indigo-600 text-white font-bold">Start</button>
                  </div>
                  <div className="space-y-2">{tList.map(t => <div key={t.id} className="p-3 rounded-xl bg-slate-950 border border-slate-800 space-y-1"><div className="flex justify-between"><b className="text-white">{t.agent_id} — {t.task_text}</b><span className="text-emerald-400 font-bold">{t.status} ({t.progress}%)</span></div><div className="w-full h-1.5 rounded-full bg-slate-900"><div className="h-full bg-emerald-500 rounded-full" style={{ width: `${t.progress}%` }}></div></div></div>)}</div>
                </>
              )}
              {sub === "thumbnail" && (
                <div className="space-y-3">
                  <div className="grid grid-cols-1 md:grid-cols-3 gap-2">
                    <input value={thTitle} onChange={e => setThTitle(e.target.value)} className="px-3 py-2 rounded-xl bg-slate-900 border border-slate-700" />
                    <input value={thSub} onChange={e => setThSub(e.target.value)} className="px-3 py-2 rounded-xl bg-slate-900 border border-slate-700" />
                    <button disabled={busy} onClick={async () => { setBusy(true); const r = await fetch(`${API}/api/suite/thumbnail/create`, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ title: thTitle, subtitle: thSub }) }).then(x => x.json()); if (r.url) setThUrl(`${API}${r.url}`); setBusy(false); flash(`Saved: ${r.file}`); }} className="py-2 rounded-xl bg-red-600 text-white font-bold">Generate 1280×720</button>
                  </div>
                  {thUrl && <img src={thUrl} alt="Thumbnail" className="w-full rounded-2xl border border-slate-700" />}
                </div>
              )}
              {sub === "video" && (
                <div className="p-4 rounded-2xl bg-slate-950 border border-slate-800 space-y-2">
                  <div className="font-bold text-white">Local Video Engine (FFmpeg / MoviePy)</div>
                  <div>FFmpeg: <b className={vidStat?.ffmpeg_installed ? "text-emerald-400" : "text-amber-400"}>{vidStat?.ffmpeg_installed ? "Installed ✓" : "Not Installed — Run: winget install Gyan.FFmpeg"}</b></div>
                  <div>MoviePy: <b className={vidStat?.moviepy_installed ? "text-emerald-400" : "text-slate-400"}>{vidStat?.moviepy_installed ? "Installed ✓" : "Optional"}</b></div>
                </div>
              )}
            </div>
          </div>
        </div>
      );
    }
    // === MASTER_SUITE_MODAL_END ==='''

if "// === MASTER_SUITE_MODAL_START ===" in html:
    html = re.sub(r'// === MASTER_SUITE_MODAL_START ===[\s\S]*?// === MASTER_SUITE_MODAL_END ===', lambda m: suite_modal.strip(), html, count=1)
else:
    html = html.replace("    function App() {", suite_modal + "\n    function App() {", 1)

if "const [showSuite, setShowSuite]" not in html:
    html = html.replace("const [showLiveCall, setShowLiveCall] = useState(false);", "const [showLiveCall, setShowLiveCall] = useState(false);\n      const [showSuite, setShowSuite] = useState(false);", 1)
if "<MasterSuiteModal" not in html:
    html = html.replace("{showLiveCall && <RealHumanCallModal", "{showSuite && <MasterSuiteModal employees={employees} onClose={() => setShowSuite(false)} />}\n          {showLiveCall && <RealHumanCallModal", 1)
if "setShowSuite(true)" not in html:
    html = html.replace('<button onClick={() => setShowLiveCall(true)}', '<button onClick={() => setShowSuite(true)} className="px-2.5 py-1.5 rounded-xl bg-indigo-600 hover:bg-indigo-500 text-white text-[11px] font-bold">⚡ Suite</button>\n                <button onClick={() => setShowLiveCall(true)}', 1)

idx.write_text(html, encoding="utf-8")
print("ALL FRONTEND & BACKEND UPDATES PASSED!")