# -*- coding: utf-8 -*-
import re, py_compile
from pathlib import Path

# Mount workspace_studio_router in backend/main.py
mp = Path("backend/main.py")
mcode = mp.read_text(encoding="utf-8-sig").replace("\ufeff", "")
if "workspace_studio_router" not in mcode:
    mcode += "\nimport workspace_studio_router as _wsr\napp.include_router(_wsr.router)\n"
mp.write_text(mcode, encoding="utf-8")

py_compile.compile("backend/workspace_studio_router.py", doraise=True)
py_compile.compile("backend/main.py", doraise=True)

# Upgrade Workspace Files Tab in frontend/index.html
idx = Path("frontend/index.html")
html = idx.read_text(encoding="utf-8-sig")

ws_comp = r'''    // === WORKSPACE_STUDIO_V2_START ===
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

      // Chat & Voice inside Workspace Files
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

      const flash = (m) => { setToast(m); setTimeout(() => setToast(""), 2800); };
      React.useEffect(() => { chatEndRef.current?.scrollIntoView({ behavior: "smooth" }); }, [chatLog]);

      const loadFiles = async (keepRel = null) => {
        try {
          const r = await fetch(`${API}/api/ws-studio/files`).then(x => x.json());
          const list = r.files || [];
          setFiles(list);
          setWsPath(r.workspace_path || "");
          if (keepRel) {
            const found = list.find(x => x.rel_path === keepRel);
            if (found) { setSelected(found); setEditText(found.preview || ""); return; }
          }
          if (!selected && list.length) { setSelected(list[0]); setEditText(list[0].preview || ""); }
        } catch {}
      };
      React.useEffect(() => { loadFiles(); }, []);

      const openFile = (f) => {
        setSelected(f);
        setEditing(false);
        setEditText(f.preview || "");
      };

      const saveEdit = async () => {
        if (!selected) return;
        await fetch(`${API}/api/ws-studio/save`, {
          method: "POST", headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ rel_path: selected.rel_path, content: editText })
        });
        setEditing(false);
        flash("File saved!");
        loadFiles(selected.rel_path);
      };

      const createNewFile = async () => {
        const fname = prompt("Nayi file ka naam likhein (e.g. script.txt, title.md):");
        if (!fname || !fname.trim()) return;
        const clean = fname.trim();
        await fetch(`${API}/api/ws-studio/save`, {
          method: "POST", headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ rel_path: clean, content: "" })
        });
        flash(`Created ${clean}`);
        loadFiles(clean);
      };

      const uploadFile = async (e) => {
        const f = e.target.files?.[0];
        if (!f) return;
        const fd = new FormData();
        fd.append("file", f);
        fd.append("agent_id", empFilter !== "ALL" ? empFilter : chatEmp);
        const r = await fetch(`${API}/api/ws-studio/upload`, { method: "POST", body: fd }).then(x => x.json());
        e.target.value = "";
        if (r.ok) { flash(`Uploaded: ${r.name}`); loadFiles(r.rel_path); }
      };

      const deleteFile = async (f) => {
        if (!f || !confirm(`Delete ${f.name}?`)) return;
        await fetch(`${API}/api/ws-studio/delete`, {
          method: "POST", headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ rel_path: f.rel_path })
        });
        setSelected(null);
        flash("Deleted!");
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
          else if (matched.length > 0) openFile(matched[0]);

          setChatBusy(false);
          speakText(r.reply, r.voice);
        } catch {
          setChatBusy(false);
          flash("Chat error");
        }
      };

      const startMic = () => {
        const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
        if (!SR) { flash("Mic Chrome/Edge mein chalta hai"); return; }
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

      return (
        <div className="flex-1 flex flex-col bg-[#050814] overflow-hidden text-xs relative">
          {toast && <div className="fixed top-14 right-5 z-50 px-3.5 py-2 rounded-xl bg-emerald-600 text-white font-bold shadow-xl">{toast}</div>}
          <input ref={fileUpRef} type="file" onChange={uploadFile} className="hidden" />

          {/* TOP STUDIO CONTROLLER BAR */}
          <div className="px-4 py-2.5 bg-[#080e20] border-b border-slate-800 flex flex-wrap items-center justify-between gap-2 shrink-0">
            <div>
              <div className="text-sm font-black text-white">Workspace Files & AI Media Studio ({files.length})</div>
              <div className="text-[10px] text-slate-400 truncate max-w-md">{wsPath} · Videos, Audio, Images & Scripts</div>
            </div>
            <div className="flex items-center gap-1.5 flex-wrap">
              <button onClick={() => loadFiles(selected?.rel_path)} className="px-3 py-1.5 rounded-xl bg-indigo-600 hover:bg-indigo-500 text-white font-bold">↻ Refresh</button>
              <button onClick={() => fileUpRef.current?.click()} className="px-3 py-1.5 rounded-xl bg-cyan-600 hover:bg-cyan-500 text-white font-bold">⬆ Upload Media</button>
              <button onClick={createNewFile} className="px-3 py-1.5 rounded-xl bg-emerald-600 hover:bg-emerald-500 text-white font-bold">+ New File</button>
              <button onClick={() => fetch(`${API}/api/ws-studio/open-pc`, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ rel_path: "" }) })} className="px-3 py-1.5 rounded-xl bg-slate-800 hover:bg-slate-700 font-bold">📂 PC Folder</button>
              <button onClick={() => setShowChat(s => !s)} className={`px-3 py-1.5 rounded-xl font-bold ${showChat ? "bg-red-600 text-white" : "bg-slate-800 text-slate-300"}`}>
                💬 {showChat ? "Hide Chat" : "Ask Employee"}
              </button>
            </div>
          </div>

          {/* 3-PANEL BODY: EXPLORER | UNIVERSAL VIEWER | LIVE EMPLOYEE CHAT */}
          <div className="flex-1 flex overflow-hidden">
            {/* LEFT: FILE LIST & FILTERS */}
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
                  <div className="text-center text-slate-500 py-8 text-[11px]">Koi file nahi mili.</div>
                ) : filtered.map(f => (
                  <button key={f.rel_path} onClick={() => openFile(f)}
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

            {/* CENTER: UNIVERSAL VIDEO / AUDIO / IMAGE / DOC VIEWER */}
            <div className="flex-1 flex flex-col p-4 overflow-hidden bg-[#040712]">
              {!selected ? (
                <div className="flex-1 flex items-center justify-center text-slate-500">Koi file select karein ya right panel se employee ko "दिखाओ" bolein.</div>
              ) : (
                <div className="flex-1 flex flex-col rounded-2xl bg-[#090f22] border border-slate-800 overflow-hidden">
                  <div className="px-4 py-3 bg-[#0d152e] border-b border-slate-800 flex flex-wrap items-center justify-between gap-2">
                    <div className="min-w-0">
                      <div className="font-bold text-sm text-white truncate">{iconFor(selected.kind)} {selected.name}</div>
                      <div className="text-[10px] text-slate-400">{selected.agent_name} · {selected.size_kb} KB · {selected.modified}</div>
                    </div>
                    <div className="flex gap-1.5 flex-wrap text-[11px] font-bold">
                      {(selected.kind === "docs" || selected.kind === "code") && (
                        editing ? (
                          <button onClick={saveEdit} className="px-3 py-1 rounded-lg bg-emerald-600 text-white">Save</button>
                        ) : (
                          <button onClick={() => setEditing(true)} className="px-3 py-1 rounded-lg bg-amber-500 text-black">Edit</button>
                        )
                      )}
                      {(selected.kind === "docs" || selected.kind === "code") && (
                        <button onClick={() => { navigator.clipboard?.writeText(selected.preview || ""); flash("Copied!"); }} className="px-3 py-1 rounded-lg bg-slate-800 hover:bg-slate-700">Copy</button>
                      )}
                      <a href={`${API}${selected.url}`} download={selected.name} className="px-3 py-1 rounded-lg bg-indigo-600 hover:bg-indigo-500 text-white">Download</a>
                      <button onClick={() => fetch(`${API}/api/ws-studio/open-pc`, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ rel_path: selected.rel_path }) })} className="px-3 py-1 rounded-lg bg-slate-800 hover:bg-slate-700">Open PC</button>
                      <button onClick={() => deleteFile(selected)} className="px-3 py-1 rounded-lg bg-red-600/80 hover:bg-red-600 text-white">Delete</button>
                    </div>
                  </div>

                  <div className="flex-1 overflow-y-auto p-4 flex flex-col">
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
                      <img src={`${API}${selected.url}`} alt={selected.name} className="max-h-[68vh] object-contain rounded-xl bg-black border border-slate-800 mx-auto my-auto" />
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

            {/* RIGHT: LIVE FILE-AWARE EMPLOYEE CHAT & VOICE */}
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

                {/* Chat Messages */}
                <div className="flex-1 overflow-y-auto p-3 space-y-2.5">
                  {chatLog.length === 0 && (
                    <div className="text-center text-slate-400 py-6 space-y-1 text-[11px]">
                      <div className="text-white font-bold">पूछें और लाइव फाइल देखें!</div>
                      <div>"क्या तुमने टाइटल बनाया? मुझे दिखाओ" या "वीडियो / गाना दिखाओ"</div>
                    </div>
                  )}
                  {chatLog.map((m, i) => (
                    <div key={i} className={`p-2.5 rounded-2xl text-[11px] space-y-1.5 ${m.who === "you" ? "bg-red-600/25 border border-red-500/30 text-rose-100 ml-6" : "bg-slate-900 border border-slate-800 text-slate-200 mr-4"}`}>
                      <div className="flex justify-between text-[9px] text-slate-400"><b>{m.who === "you" ? "आप (CEO)" : m.name}</b><span>{m.time}</span></div>
                      <div className="leading-relaxed select-text">{m.text}</div>
                      {m.files && m.files.length > 0 && (
                        <div className="space-y-1 pt-1">
                          {m.files.map((mf, j) => (
                            <button key={j} onClick={() => openFile(mf)} className="w-full text-left px-2 py-1.5 rounded-lg bg-[#050814] hover:bg-indigo-600/40 border border-indigo-500/40 text-cyan-300 font-bold truncate">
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

                {/* Quick Ask Chips */}
                <div className="px-3 pb-1.5 flex gap-1 overflow-x-auto whitespace-nowrap">
                  {["क्या तुमने टाइटल बनाया? दिखाओ", "स्क्रिप्ट दिखाओ", "वीडियो दिखाओ", "गाना दिखाओ", "नया टाइटल और स्क्रिप्ट लिखकर सेव करो"].map(q => (
                    <button key={q} onClick={() => sendChat(q)} className="px-2.5 py-1 rounded-full bg-slate-800 hover:bg-emerald-600 text-[10px] font-semibold text-slate-200 shrink-0">{q}</button>
                  ))}
                </div>

                {/* Mic + Send Input */}
                <div className="p-2.5 border-t border-slate-800 flex items-center gap-1.5">
                  <button onClick={startMic} className={`px-2.5 py-2 rounded-xl font-bold shrink-0 ${listening ? "bg-amber-500 text-black animate-pulse" : "bg-emerald-600 hover:bg-emerald-500 text-white"}`}>🎤</button>
                  <input value={chatInput} onChange={e => setChatInput(e.target.value)} onKeyDown={e => e.key === "Enter" && sendChat()}
                    placeholder="पूछें या काम दें..." className="flex-1 px-2.5 py-2 rounded-xl bg-slate-900 border border-slate-700 outline-none" />
                  <button disabled={chatBusy || !chatInput.trim()} onClick={() => sendChat()} className="px-3 py-2 rounded-xl bg-red-600 hover:bg-red-500 text-white font-bold disabled:opacity-40 shrink-0">Send</button>
                </div>
              </div>
            )}
          </div>
        </div>
      );
    }
    // === WORKSPACE_STUDIO_V2_END ===
'''

if "// === WORKSPACE_STUDIO_V2_START ===" in html:
    html = re.sub(r'// === WORKSPACE_STUDIO_V2_START ===[\s\S]*?// === WORKSPACE_STUDIO_V2_END ===', ws_comp.strip(), html, count=1)
else:
    html = html.replace("    function App() {", ws_comp + "\n    function App() {", 1)

# Safely replace the exact `{tab === "files" && ...}` JSX block using brace balancing
marker = '{tab === "files" &&'
start = html.find(marker)
if start != -1:
    depth = 0
    end = start
    in_str = None
    esc = False
    for i in range(start, len(html)):
        ch = html[i]
        if esc:
            esc = False
            continue
        if ch == "\\" and in_str:
            esc = True
            continue
        if in_str:
            if ch == in_str:
                in_str = None
            continue
        if ch in ('"', "'", "`"):
            in_str = ch
            continue
        if ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                end = i + 1
                break
    html = html[:start] + '{tab === "files" && <WorkspaceFilesStudio employees={employees} />}' + html[end:]
else:
    raise RuntimeError("Workspace Files tab block nahi mila!")

idx.write_text(html, encoding="utf-8")
print("DONE! Workspace Files & AI Media Studio + Live Chat successfully upgraded!")