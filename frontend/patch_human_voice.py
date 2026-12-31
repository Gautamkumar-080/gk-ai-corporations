# -*- coding: utf-8 -*-
from pathlib import Path

p = Path("frontend/index.html")
html = p.read_text(encoding="utf-8")

start_marker = "    function FolderBrowserCard({" if "    function FolderBrowserCard({" in html else "    function CabinChatView({"
end_marker = "    function ApiBudgetView({"

if start_marker not in html or end_marker not in html:
    raise RuntimeError("CabinChatView / ApiBudgetView markers nahi mile frontend/index.html mein!")

s_idx = html.index(start_marker)
e_idx = html.index(end_marker)

new_cabin_block = r'''    function FolderBrowserCard({ initialData }) {
      const [data, setData] = useState(initialData);
      const [loading, setLoading] = useState(false);
      const [filterTxt, setFilterTxt] = useState("");
      const [statusMsg, setStatusMsg] = useState("");

      const openOnPc = async (targetPath, label) => {
        try {
          await fetch(`${API}/api/pc/open`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ path: targetPath })
          });
          setStatusMsg(`Opened: ${label}`);
          setTimeout(() => setStatusMsg(""), 2000);
        } catch {
          setStatusMsg("Open fail hua");
        }
      };

      const browseDir = async (dirPath, titleName) => {
        setLoading(true);
        try {
          const res = await fetch(`${API}/api/pc/files?folder=${encodeURIComponent(dirPath)}`).then(r => r.json());
          setData({
            folder_name: titleName || dirPath,
            current_path: res.current_path || dirPath,
            total_count: (res.items || []).length,
            items: res.items || []
          });
        } catch {}
        setLoading(false);
      };

      const shown = (data.items || []).filter(it =>
        it.name.toLowerCase().includes(filterTxt.toLowerCase())
      );

      return (
        <div className="mt-2 rounded-xl bg-[#070c1b] border border-indigo-500/40 overflow-hidden">
          <div className="px-3 py-2 bg-[#0b132b] border-b border-slate-800 flex flex-wrap items-center justify-between gap-2">
            <div className="min-w-0">
              <div className="text-xs font-bold text-indigo-300 truncate">{data.folder_name} ({data.total_count ?? shown.length} items)</div>
              <div className="text-[10px] text-slate-400 truncate max-w-md">{data.current_path}</div>
            </div>
            <div className="flex items-center gap-1.5">
              {statusMsg && <span className="text-[10px] text-emerald-400 font-semibold">{statusMsg}</span>}
              <button onClick={() => openOnPc(data.current_path, data.folder_name)} className="px-2.5 py-1 rounded-lg bg-emerald-600 hover:bg-emerald-500 text-white text-[10px] font-bold">Open Explorer</button>
              <button onClick={() => browseDir(data.current_path, data.folder_name)} className="px-2 py-1 rounded-lg bg-slate-800 text-[10px] font-bold text-slate-200">{loading ? "..." : "Refresh"}</button>
            </div>
          </div>
          <div className="p-2 border-b border-slate-800/80 flex items-center gap-1.5 flex-wrap">
            {["Downloads", "Desktop", "Documents", "Videos", "Pictures", "Workspace"].map(f => (
              <button key={f} onClick={() => browseDir(f, f)} className={`px-2 py-0.5 rounded text-[10px] font-semibold ${data.folder_name === f ? "bg-red-600 text-white" : "bg-slate-800 text-slate-300"}`}>{f}</button>
            ))}
            <input value={filterTxt} onChange={e => setFilterTxt(e.target.value)} placeholder="Filter..." className="ml-auto px-2 py-0.5 rounded bg-slate-900 border border-slate-700 text-[10px] text-white outline-none w-28" />
          </div>
          <div className="max-h-52 overflow-y-auto divide-y divide-slate-800/60">
            {shown.map((it, i) => (
              <div key={i} className="px-3 py-1.5 flex items-center justify-between gap-2 hover:bg-slate-800/40 text-[11px]">
                <span className="truncate text-slate-100">{it.is_dir ? "[DIR] " : ""}{it.name}</span>
                <div className="flex items-center gap-2 shrink-0">
                  {!it.is_dir && <span className="text-[10px] text-slate-400">{it.size_mb} MB</span>}
                  {it.is_dir ? (
                    <button onClick={() => browseDir(it.path, it.name)} className="px-2 py-0.5 rounded bg-indigo-600 text-[10px] font-bold text-white">Browse</button>
                  ) : (
                    <button onClick={() => openOnPc(it.path, it.name)} className="px-2 py-0.5 rounded bg-emerald-600/80 text-[10px] font-bold text-white">Open</button>
                  )}
                </div>
              </div>
            ))}
          </div>
        </div>
      );
    }

    function YouTubeTrendingCard({ items }) {
      return (
        <div className="mt-2 rounded-xl bg-[#070c1b] border border-red-500/40 overflow-hidden">
          <div className="px-3 py-2 bg-[#1a0b12] border-b border-slate-800 text-xs font-bold text-red-400">
            YouTube India Trending (Live)
          </div>
          <div className="divide-y divide-slate-800/70 max-h-56 overflow-y-auto">
            {items.map((v, idx) => (
              <div key={v.id || idx} className="px-3 py-2 flex items-center justify-between gap-2 text-[11px] hover:bg-slate-800/40">
                <div className="min-w-0">
                  <div className="font-semibold text-white truncate">#{idx + 1} {v.title}</div>
                  <div className="text-[10px] text-slate-400">{v.channel} · {Number(v.views || 0).toLocaleString("en-IN")} views</div>
                </div>
                <a href={v.url} target="_blank" className="px-2.5 py-1 rounded-lg bg-red-600 hover:bg-red-500 text-white text-[10px] font-bold shrink-0">Watch</a>
              </div>
            ))}
          </div>
        </div>
      );
    }

    function CabinChatView({
      employees, selectedEmp, setSelectedEmp, getEmp,
      speakAsync, stopVoice, startListening, finishAndSendSpeech,
      voiceState, activeTalker, liveHeard, micError, ceoMicMuted, refresh
    }) {
      const [messages, setMessages] = useState([]);
      const [input, setInput] = useState("");
      const [busy, setBusy] = useState(false);
      const [autoVoice, setAutoVoice] = useState(false);
      const [sidebarOpen, setSidebarOpen] = useState(true);
      const [empFilter, setEmpFilter] = useState("");
      const [deptFilter, setDeptFilter] = useState("All");
      const [pinnedIds, setPinnedIds] = useState(() => {
        try { return JSON.parse(localStorage.getItem("gautam_pinned_emps") || '["ALEX","NOVA","NEON"]'); }
        catch { return ["ALEX", "NOVA", "NEON"]; }
      });
      const [toneMode, setToneMode] = useState("normal");
      const [msgSearch, setMsgSearch] = useState("");
      const [showSearch, setShowSearch] = useState(false);
      const [showInfo, setShowInfo] = useState(false);
      const [showTaskBox, setShowTaskBox] = useState(false);
      const [showFoldersBar, setShowFoldersBar] = useState(false);
      const [taskInput, setTaskInput] = useState("");
      const [taskBusy, setTaskBusy] = useState(false);
      const [wsFiles, setWsFiles] = useState([]);
      const [showFilePicker, setShowFilePicker] = useState(false);
      const [attachedFile, setAttachedFile] = useState(null);
      const [delegateIdx, setDelegateIdx] = useState(null);
      const [copiedIdx, setCopiedIdx] = useState(null);
      const [toast, setToast] = useState("");

      // REAL HUMAN HANDS-FREE LIVE VOICE CALL STATE
      const [liveCall, setLiveCall] = useState(false);
      const [handsFree, setHandsFree] = useState(true);
      const [callPhase, setCallPhase] = useState("idle"); // listening | thinking | speaking | idle
      const [callHeard, setCallHeard] = useState("");
      const [callReply, setCallReply] = useState("");
      const [callSpeed, setCallSpeed] = useState(1.0);
      const [callSeconds, setCallSeconds] = useState(0);

      const endRef = useRef(null);
      const abortRef = useRef(null);
      const inputRef = useRef(null);
      const liveCallRef = useRef(false);
      const handsFreeRef = useRef(true);
      const callRecRef = useRef(null);
      const callAudioRef = useRef(null);
      const silenceTimerRef = useRef(null);
      const callBufRef = useRef("");

      useEffect(() => { liveCallRef.current = liveCall; }, [liveCall]);
      useEffect(() => { handsFreeRef.current = handsFree; }, [handsFree]);

      useEffect(() => {
        if (!liveCall) { setCallSeconds(0); return; }
        const iv = setInterval(() => setCallSeconds(s => s + 1), 1000);
        return () => clearInterval(iv);
      }, [liveCall]);

      const emp = getEmp(selectedEmp);
      const isTalking = (activeTalker === selectedEmp && voiceState === "speaking") || (liveCall && callPhase === "speaking");
      const flash = (t) => { setToast(t); setTimeout(() => setToast(""), 2200); };
      const fmtDur = (s) => `${String(Math.floor(s / 60)).padStart(2, "0")}:${String(s % 60).padStart(2, "0")}`;

      const loadChat = async (id) => {
        try {
          const data = await fetch(`${API}/api/chat/${id}`).then(r => r.json());
          setMessages(Array.isArray(data) ? data : []);
        } catch {
          setMessages([]);
        }
      };

      const loadWsFiles = async () => {
        try {
          const fl = await fetch(`${API}/api/workspace/files`).then(r => r.json());
          setWsFiles(Array.isArray(fl) ? fl : []);
        } catch {}
      };

      useEffect(() => { loadChat(selectedEmp); setShowTaskBox(false); setDelegateIdx(null); }, [selectedEmp]);
      useEffect(() => { loadWsFiles(); }, []);
      useEffect(() => { endRef.current?.scrollIntoView({ behavior: "smooth" }); }, [messages, busy]);

      // Stop all live call mic/audio cleanly
      const stopCallMedia = () => {
        if (silenceTimerRef.current) { clearTimeout(silenceTimerRef.current); silenceTimerRef.current = null; }
        if (callRecRef.current) { try { callRecRef.current.onend = null; callRecRef.current.stop(); } catch {} callRecRef.current = null; }
        if (callAudioRef.current) { try { callAudioRef.current.pause(); } catch {} callAudioRef.current = null; }
      };

      // Speak inside Live Human Call (with speed control + auto-listen after finishing)
      const speakInCall = (text, voice) => new Promise(async (resolve) => {
        if (!liveCallRef.current || !text) return resolve();
        setCallPhase("speaking");
        try {
          const fd = new FormData();
          fd.append("text", text);
          fd.append("voice", voice || emp.voice || "hi-IN-MadhurNeural");
          const blob = await fetch(`${API}/api/voice/tts`, { method: "POST", body: fd }).then(r => r.blob());
          if (!liveCallRef.current) return resolve();
          const audio = new Audio(URL.createObjectURL(blob));
          audio.playbackRate = callSpeed;
          callAudioRef.current = audio;
          audio.onended = () => {
            callAudioRef.current = null;
            setCallPhase("idle");
            resolve();
            if (liveCallRef.current && handsFreeRef.current) {
              setTimeout(() => startCallListening(), 280);
            }
          };
          audio.onerror = () => { callAudioRef.current = null; setCallPhase("idle"); resolve(); };
          await audio.play();
        } catch {
          setCallPhase("idle");
          resolve();
        }
      });

      // Handle spoken sentence in Live Human Call
      const handleCallUtterance = async (spokenText) => {
        const clean = (spokenText || "").trim();
        if (!clean || !liveCallRef.current) return;
        stopCallMedia();
        setCallHeard("");
        setCallPhase("thinking");
        setMessages(prev => [...prev, { sender: "owner", message: clean, raw: clean, created_at: new Date().toISOString() }]);
        try {
          const res = await fetch(`${API}/api/chat/live`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ employee_id: selectedEmp, message: clean, voice_mode: true })
          }).then(r => r.json());
          const replyText = res.reply || "Ji Gautam Sir, boliye.";
          setCallReply(replyText);
          setMessages(prev => [...prev, {
            sender: "employee",
            message: replyText,
            provider: res.provider || "gemini",
            cost_inr: res.cost_inr || 0,
            latency_ms: res.latency_ms || null,
            folder_view: res.folder_view || null,
            youtube_view: res.youtube_view || null,
            created_at: new Date().toISOString()
          }]);
          refresh();
          await speakInCall(replyText, res.voice || emp.voice);
        } catch (err) {
          setCallReply("Network mein thodi dikkat aayi, ek baar phir bolein.");
          setCallPhase("idle");
        }
      };

      // Hands-Free Auto-Pause Listener (detects 2.0s pause and replies like a real human!)
      const startCallListening = async () => {
        if (!liveCallRef.current) return;
        stopCallMedia();
        const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
        if (!SR) { setCallReply("Live mic sirf Chrome/Edge mein chalta hai."); return; }
        try {
          const s = await navigator.mediaDevices.getUserMedia({ audio: true });
          s.getTracks().forEach(t => t.stop());
        } catch {
          setCallReply("Mic permission allow karein."); return;
        }
        const rec = new SR();
        rec.lang = "hi-IN";
        rec.continuous = true;
        rec.interimResults = true;
        callBufRef.current = "";
        setCallHeard("");
        setCallPhase("listening");

        rec.onresult = (e) => {
          let full = "";
          for (let i = 0; i < e.results.length; i++) {
            full += e.results[i][0].transcript + " ";
          }
          const trimmed = full.trim();
          callBufRef.current = trimmed;
          setCallHeard(trimmed);

          if (silenceTimerRef.current) clearTimeout(silenceTimerRef.current);
          if (handsFreeRef.current && trimmed.length >= 2) {
            silenceTimerRef.current = setTimeout(() => {
              const toSend = callBufRef.current.trim();
              if (toSend && liveCallRef.current) {
                handleCallUtterance(toSend);
              }
            }, 1900);
          }
        };
        rec.onerror = (e) => {
          if (e.error === "no-speech" && liveCallRef.current && handsFreeRef.current) {
            setTimeout(() => startCallListening(), 400);
          }
        };
        rec.onend = () => {
          if (liveCallRef.current && handsFreeRef.current && callPhase === "listening" && !callBufRef.current.trim()) {
            setTimeout(() => startCallListening(), 350);
          }
        };
        callRecRef.current = rec;
        rec.start();
      };

      const startCabinCall = async () => {
        stopVoice();
        stopCallMedia();
        setLiveCall(true);
        liveCallRef.current = true;
        const firstName = emp.name.split(" ")[0];
        const greet = `Haan Gautam Sir, ${firstName} bol ${["SOPHIA","ARIA","PIXEL","NOVA","EMMA"].includes(selectedEmp) ? "rahi hoon" : "raha hoon"}. Boliye sir, kya chal raha hai?`;
        setCallReply(greet);
        await speakInCall(greet, emp.voice);
      };

      const endCabinCall = () => {
        liveCallRef.current = false;
        stopCallMedia();
        stopVoice();
        setLiveCall(false);
        setCallPhase("idle");
        setCallHeard("");
      };

      const interruptAndListen = () => {
        stopCallMedia();
        startCallListening();
      };

      // Spacebar shortcut inside Live Call to interrupt/talk immediately
      useEffect(() => {
        if (!liveCall) return;
        const onKey = (ev) => {
          if (ev.code === "Space" && document.activeElement?.tagName !== "INPUT" && document.activeElement?.tagName !== "TEXTAREA") {
            ev.preventDefault();
            if (callPhase === "listening" && callBufRef.current.trim()) {
              handleCallUtterance(callBufRef.current);
            } else {
              interruptAndListen();
            }
          }
        };
        window.addEventListener("keydown", onKey);
        return () => window.removeEventListener("keydown", onKey);
      }, [liveCall, callPhase]);

      const togglePin = (id, ev) => {
        ev.stopPropagation();
        setPinnedIds(prev => {
          const next = prev.includes(id) ? prev.filter(x => x !== id) : [id, ...prev];
          try { localStorage.setItem("gautam_pinned_emps", JSON.stringify(next)); } catch {}
          return next;
        });
      };

      const attachWorkspaceFile = async (name) => {
        try {
          const content = await fetch(`${API}/api/workspace/read/${encodeURIComponent(name)}`).then(r => r.text());
          setAttachedFile({ name, content: content.slice(0, 3500) });
          setShowFilePicker(false);
          flash(`Attached: ${name}`);
        } catch {
          flash("File read nahi ho payi");
        }
      };

      const buildPayloadMessage = (rawText) => {
        const modeHints = {
          normal: "",
          short: "[Reply in 2 short Hinglish lines only] ",
          critic: "[Honest Critic Mode: seedha risks, mistakes aur better alternative batao] ",
          plan: "[Step-by-step Action Plan Mode: numbered steps aur timeline do] "
        };
        let out = (modeHints[toneMode] || "") + rawText;
        if (attachedFile) out += `\n\n[ATTACHED WORKSPACE FILE: ${attachedFile.name}]\n${attachedFile.content}`;
        return out;
      };

      const cancelRequest = () => {
        if (abortRef.current) { try { abortRef.current.abort(); } catch {} abortRef.current = null; }
        setBusy(false);
        flash("Cancel ho gaya");
      };

      const sendMsg = async (customText, forceVoice = false) => {
        const text = (customText !== undefined ? customText : input).trim();
        if (!text || busy) return;
        stopVoice();
        const payloadText = buildPayloadMessage(text);
        const displayMsg = attachedFile ? `${text}\n[File: ${attachedFile.name}]` : text;
        setInput("");
        if (inputRef.current) inputRef.current.style.height = "42px";
        setAttachedFile(null);
        setBusy(true);
        setMessages(prev => [...prev, { sender: "owner", message: displayMsg, raw: text, created_at: new Date().toISOString() }]);

        const ctrl = new AbortController();
        abortRef.current = ctrl;
        try {
          const res = await fetch(`${API}/api/chat/live`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ employee_id: selectedEmp, message: payloadText, voice_mode: autoVoice || forceVoice }),
            signal: ctrl.signal
          }).then(r => r.json());
          setMessages(prev => [...prev, {
            sender: "employee",
            message: res.reply || "Koi response nahi mila.",
            provider: res.provider || "unknown",
            cost_inr: res.cost_inr || 0,
            latency_ms: res.latency_ms || null,
            folder_view: res.folder_view || null,
            youtube_view: res.youtube_view || null,
            created_at: new Date().toISOString()
          }]);
          refresh();
          if ((autoVoice || forceVoice) && res.reply) {
            await speakAsync(res.reply, res.voice || emp.voice, selectedEmp);
          }
        } catch (err) {
          if (err.name !== "AbortError") {
            setMessages(prev => [...prev, { sender: "employee", message: "Connection error: " + err.message, provider: "offline", created_at: new Date().toISOString() }]);
          }
        } finally {
          abortRef.current = null;
          setBusy(false);
        }
      };

      const regenerateLast = async () => {
        const lastOwner = [...messages].reverse().find(m => m.sender === "owner");
        if (!lastOwner || busy) return;
        await sendMsg(lastOwner.raw || lastOwner.message);
      };

      const delegateMessage = async (targetId, msgText) => {
        const target = getEmp(targetId);
        setDelegateIdx(null);
        flash(`${target.name.split(" ")[0]} ko forward kiya ja raha hai...`);
        const forwarded = `[CEO ne ${emp.name.split(" ")[0]} ki chat se yeh kaam aapko delegate kiya hai]:\n${msgText}`;
        setSelectedEmp(targetId);
        try {
          await fetch(`${API}/api/chat/live`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ employee_id: targetId, message: forwarded, voice_mode: false })
          });
          loadChat(targetId);
          refresh();
        } catch { flash("Delegate failed"); }
      };

      const clearChat = async () => {
        if (!window.confirm(`${emp.name} ki poori chat clear karein?`)) return;
        await fetch(`${API}/api/chat/${selectedEmp}`, { method: "DELETE" });
        setMessages([]);
        flash("Chat clear ho gayi");
      };

      const exportChat = () => {
        if (!messages.length) return;
        const txt = messages.map(m => `[${m.created_at ? m.created_at.slice(11, 16) : "--:--"}] ${m.sender === "owner" ? "Gautam Sir (CEO)" : emp.name}: ${m.message}`).join("\n\n");
        const a = document.createElement("a");
        a.href = URL.createObjectURL(new Blob([txt], { type: "text/plain;charset=utf-8" }));
        a.download = `CabinChat_${selectedEmp}_${Date.now()}.txt`;
        a.click();
      };

      const saveReplyFile = (text, idx) => {
        const a = document.createElement("a");
        a.href = URL.createObjectURL(new Blob([text], { type: "text/plain;charset=utf-8" }));
        a.download = `${selectedEmp}_reply_${idx + 1}.txt`;
        a.click();
        flash("File download ho gayi");
      };

      const copyMsg = (text, idx) => {
        try { navigator.clipboard.writeText(text); setCopiedIdx(idx); setTimeout(() => setCopiedIdx(null), 1500); } catch {}
      };

      const assignRealTask = async () => {
        if (!taskInput.trim() || taskBusy) return;
        setTaskBusy(true);
        try {
          const res = await fetch(`${API}/api/work/execute`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ employee_id: selectedEmp, task_title: taskInput.trim(), file_name: "" })
          }).then(r => r.json());
          setMessages(prev => [...prev,
            { sender: "owner", message: `[REAL TASK] ${taskInput.trim()}`, created_at: new Date().toISOString() },
            { sender: "employee", message: `Task complete! File saved: workspace/${res.file}\n\n${(res.output || "").slice(0, 500)}`, provider: res.provider, created_at: new Date().toISOString() }
          ]);
          setTaskInput(""); setShowTaskBox(false); loadWsFiles(); refresh(); flash(`Saved: ${res.file}`);
        } catch { flash("Task failed"); }
        setTaskBusy(false);
      };

      const fmtClock = (iso) => {
        if (!iso) return "";
        try { return new Date(iso).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" }); } catch { return ""; }
      };

      const deptRank = { "Executive Management": 1, "Technology": 2, "Creative": 3, "Business": 4 };
      const idRank = { ALEX: 1, JARVIS: 2, SOPHIA: 3, NEON: 4, NOVA: 5, FINZO: 6, VISION: 7 };

      const sortedEmps = [...employees]
        .filter(e => deptFilter === "All" || e.department === deptFilter)
        .filter(e => `${e.name} ${e.designation} ${e.department}`.toLowerCase().includes(empFilter.toLowerCase()))
        .sort((a, b) => {
          const pa = pinnedIds.includes(a.id) ? 0 : 1;
          const pb = pinnedIds.includes(b.id) ? 0 : 1;
          if (pa !== pb) return pa - pb;
          const da = deptRank[a.department] || 9;
          const db = deptRank[b.department] || 9;
          if (da !== db) return da - db;
          return (idRank[a.id] || 99) - (idRank[b.id] || 99);
        });

      const shownMsgs = msgSearch.trim()
        ? messages.filter(m => (m.message || "").toLowerCase().includes(msgSearch.toLowerCase()))
        : messages;

      const quickChips = [
        "Downloads folder dikhao",
        "Desktop folder dikhao",
        "YouTube trending batao",
        "Aaj ka status batao",
        "Honest review do"
      ];

      return (
        <div className="flex-1 flex overflow-hidden bg-[#050814] relative">
          {/* REAL HUMAN HANDS-FREE LIVE VOICE CALL OVERLAY */}
          {liveCall && (
            <div className="fixed inset-0 z-50 bg-black/92 backdrop-blur-md flex items-center justify-center p-4">
              <div className="w-full max-w-md bg-[#0b1224] border border-emerald-500/50 rounded-3xl overflow-hidden shadow-2xl text-center">
                <div className="h-64 relative">
                  <FullBodyCharacter empId={selectedEmp} talking={callPhase === "speaking"} />
                  <div className="absolute top-3 left-3 px-2.5 py-1 rounded-full bg-black/80 text-[10px] font-bold flex items-center gap-1.5">
                    <span className={`w-2 h-2 rounded-full ${callPhase === "listening" ? "bg-amber-400 animate-ping" : callPhase === "speaking" ? "bg-emerald-400 animate-pulse" : "bg-indigo-400"}`}></span>
                    <span className="text-white uppercase">{callPhase === "listening" ? "Sun raha hoon..." : callPhase === "thinking" ? "Soch raha hai..." : callPhase === "speaking" ? "Bol raha hai..." : "Live Call"}</span>
                  </div>
                  <div className="absolute top-3 right-3 px-2.5 py-1 rounded-full bg-black/80 text-[10px] font-mono text-emerald-400 font-bold">
                    {fmtDur(callSeconds)}
                  </div>
                  {(callPhase === "speaking" || callPhase === "listening") && (
                    <div className="absolute bottom-3 left-1/2 -translate-x-1/2 flex gap-1 items-end bg-black/70 px-3 py-1.5 rounded-full">
                      {[1,2,3,4,5,6].map(i => (
                        <div key={i} className={`w-1 rounded-full wave-bar ${callPhase === "listening" ? "bg-amber-400" : "bg-emerald-400"}`} style={{ animationDelay: `${i * 0.08}s` }}></div>
                      ))}
                    </div>
                  )}
                </div>

                <div className="p-5 space-y-3">
                  <div>
                    <div className="text-lg font-bold text-white">{emp.name}</div>
                    <div className="text-xs text-slate-400">{emp.designation} · Real Human Live Voice</div>
                  </div>

                  {callHeard && (
                    <div className="p-2 rounded-xl bg-amber-500/15 border border-amber-500/40 text-xs text-amber-300 font-semibold">
                      You: "{callHeard}"
                    </div>
                  )}

                  <div className="p-3 rounded-xl bg-black/50 border border-slate-800 text-xs text-slate-200 max-h-24 overflow-y-auto leading-relaxed">
                    {callReply || "Connected — boliye Gautam Sir!"}
                  </div>

                  <div className="flex items-center justify-center gap-2 text-[11px]">
                    <button
                      onClick={() => setHandsFree(h => !h)}
                      className={`px-3 py-1 rounded-full font-bold ${handsFree ? "bg-emerald-600/30 text-emerald-300 border border-emerald-500/40" : "bg-slate-800 text-slate-400"}`}
                    >{handsFree ? "Hands-Free: ON" : "Hands-Free: OFF"}</button>
                    <select
                      value={callSpeed}
                      onChange={e => setCallSpeed(parseFloat(e.target.value))}
                      className="px-2.5 py-1 rounded-full bg-slate-900 border border-slate-700 text-slate-200 outline-none"
                    >
                      <option value="0.9">Speed 0.9x</option>
                      <option value="1">Speed 1.0x</option>
                      <option value="1.15">Speed 1.15x</option>
                    </select>
                  </div>

                  <div className="flex justify-center gap-2.5 pt-1">
                    {callPhase === "listening" ? (
                      <button onClick={() => handleCallUtterance(callBufRef.current)} className="px-5 py-2.5 rounded-full bg-amber-500 hover:bg-amber-400 text-black text-xs font-bold">
                        Send Now
                      </button>
                    ) : (
                      <button onClick={interruptAndListen} className="px-5 py-2.5 rounded-full bg-emerald-600 hover:bg-emerald-500 text-white text-xs font-bold">
                        {callPhase === "speaking" ? "Interrupt & Bolें" : "Bolein"}
                      </button>
                    )}
                    <button onClick={endCabinCall} className="px-5 py-2.5 rounded-full bg-red-600 hover:bg-red-500 text-white text-xs font-bold">
                      End Call
                    </button>
                  </div>
                  <div className="text-[10px] text-slate-500">Tip: Spacebar dabakar kabhi bhi beech mein tok sakte hain</div>
                </div>
              </div>
            </div>
          )}

          {/* Collapsible Left Cabins Panel */}
          {sidebarOpen && (
            <div className="w-56 bg-[#080d1d] border-r border-slate-800 flex flex-col shrink-0">
              <div className="p-2.5 border-b border-slate-800 space-y-2">
                <div className="flex justify-between items-center text-xs">
                  <span className="font-bold text-slate-200">Cabins ({sortedEmps.length})</span>
                  <button onClick={() => setSidebarOpen(false)} className="px-2 py-0.5 rounded bg-slate-800 hover:bg-slate-700 text-[10px] font-bold text-slate-300">Hide</button>
                </div>
                <input value={empFilter} onChange={e => setEmpFilter(e.target.value)} placeholder="Search name / role..." className="w-full px-2.5 py-1.5 rounded-lg bg-slate-900 border border-slate-800 text-xs outline-none focus:border-red-500" />
                <div className="flex gap-1 flex-wrap">
                  {[["All","All"],["Executive Management","Exec"],["Technology","Tech"],["Creative","Creative"],["Business","Biz"]].map(([val, lbl]) => (
                    <button key={val} onClick={() => setDeptFilter(val)} className={`px-2 py-0.5 rounded-md text-[10px] font-semibold ${deptFilter === val ? "bg-red-600 text-white" : "bg-slate-800/80 text-slate-400 hover:text-white"}`}>{lbl}</button>
                  ))}
                </div>
              </div>
              <div className="flex-1 overflow-y-auto p-1.5 space-y-1">
                {sortedEmps.map(e => {
                  const pinned = pinnedIds.includes(e.id);
                  return (
                    <div key={e.id} onClick={() => setSelectedEmp(e.id)}
                      className={`w-full flex items-center gap-2 p-1.5 rounded-xl cursor-pointer transition ${selectedEmp === e.id ? "bg-red-600/20 border border-red-500/60" : "hover:bg-slate-800/70 border border-transparent"}`}>
                      <div className="relative shrink-0">
                        <div className="w-9 h-9 rounded-lg overflow-hidden border border-slate-700 bg-slate-900">
                          <FullBodyCharacter empId={e.id} talking={activeTalker === e.id && voiceState === "speaking"} size="small" />
                        </div>
                        <span className="absolute -bottom-0.5 -right-0.5 w-2.5 h-2.5 rounded-full bg-emerald-400 border-2 border-[#080d1d]"></span>
                      </div>
                      <div className="min-w-0 flex-1">
                        <div className="text-xs font-bold text-white truncate">{e.name}</div>
                        <div className="text-[10px] text-slate-400 truncate">{e.designation}</div>
                      </div>
                      <button onClick={(ev) => togglePin(e.id, ev)} className={`text-xs px-1 ${pinned ? "text-amber-400" : "text-slate-600 hover:text-slate-300"}`}>{pinned ? "★" : "☆"}</button>
                    </div>
                  );
                })}
              </div>
            </div>
          )}

          {/* Main Chat Column */}
          <div className="flex-1 flex flex-col overflow-hidden relative min-w-0">
            {toast && <div className="absolute top-14 right-5 z-20 px-3 py-1.5 rounded-lg bg-emerald-600 text-white text-xs font-bold shadow-lg">{toast}</div>}

            {/* Clean 2-Row Header */}
            <div className="px-4 py-2 bg-[#0d1428] border-b border-slate-800 space-y-2">
              <div className="flex items-center justify-between gap-2">
                <div className="flex items-center gap-2.5 min-w-0">
                  {!sidebarOpen && <button onClick={() => setSidebarOpen(true)} className="px-2.5 py-1 rounded-lg bg-slate-800 hover:bg-red-600 text-xs font-bold shrink-0">Team</button>}
                  <div className={`w-10 h-10 rounded-xl overflow-hidden border-2 shrink-0 ${isTalking ? "border-emerald-400" : "border-slate-700"}`}>
                    <FullBodyCharacter empId={selectedEmp} talking={isTalking} size="small" />
                  </div>
                  <div className="min-w-0">
                    <div className="font-bold text-sm text-white flex items-center gap-2">
                      <span className="truncate">{emp.name}</span>
                      <span className="text-[10px] px-1.5 py-0.5 rounded-full bg-emerald-600/20 text-emerald-400 font-semibold shrink-0">Online</span>
                    </div>
                    <div className="text-[11px] text-slate-400 truncate">{emp.designation} - {emp.department}</div>
                  </div>
                </div>
                <div className="flex items-center gap-1.5 text-[11px] shrink-0">
                  <button onClick={startCabinCall} className="px-3.5 py-1.5 rounded-lg bg-emerald-600 hover:bg-emerald-500 text-white font-bold shadow shadow-emerald-600/30">Live Voice Call</button>
                  <button onClick={() => setAutoVoice(v => !v)} className={`px-2.5 py-1.5 rounded-lg font-semibold ${autoVoice ? "bg-indigo-600 text-white" : "bg-slate-800 text-slate-300 hover:bg-slate-700"}`}>{autoVoice ? "Voice: ON" : "Voice: OFF"}</button>
                </div>
              </div>

              <div className="flex items-center gap-1.5 flex-wrap text-[11px]">
                <button onClick={() => setShowFoldersBar(v => !v)} className={`px-2.5 py-1 rounded-lg font-bold ${showFoldersBar ? "bg-indigo-600 text-white" : "bg-indigo-600/20 text-indigo-300 hover:bg-indigo-600 hover:text-white"}`}>Folders</button>
                <select value={toneMode} onChange={e => setToneMode(e.target.value)} className="px-2 py-1 rounded-lg bg-slate-900 border border-slate-700 text-[11px] text-slate-200 outline-none">
                  <option value="normal">Normal</option>
                  <option value="short">Short</option>
                  <option value="critic">Honest Critic</option>
                  <option value="plan">Action Plan</option>
                </select>
                <button onClick={() => setShowInfo(v => !v)} className={`px-2 py-1 rounded-lg font-semibold ${showInfo ? "bg-purple-600" : "bg-slate-800 hover:bg-slate-700"}`}>Info</button>
                <button onClick={() => setShowTaskBox(v => !v)} className={`px-2 py-1 rounded-lg font-semibold ${showTaskBox ? "bg-amber-500 text-black" : "bg-slate-800 hover:bg-slate-700"}`}>Task</button>
                <button onClick={() => setShowSearch(v => !v)} className="px-2 py-1 rounded-lg bg-slate-800 hover:bg-slate-700">Find</button>
                <button onClick={exportChat} className="px-2 py-1 rounded-lg bg-slate-800 hover:bg-indigo-600">Export</button>
                <button onClick={clearChat} className="px-2 py-1 rounded-lg bg-slate-800 hover:bg-red-600">Clear</button>
              </div>
            </div>

            {showFoldersBar && (
              <div className="px-4 py-2 bg-[#0a1024] border-b border-indigo-500/30 flex items-center gap-1.5 flex-wrap text-[11px]">
                <span className="text-indigo-300 font-bold mr-1">Instant Open:</span>
                {["Downloads", "Desktop", "Documents", "Videos", "Pictures", "Workspace"].map(f => (
                  <button key={f} onClick={() => { setShowFoldersBar(false); sendMsg(`${f} folder dikhao`); }} className="px-2.5 py-1 rounded-lg bg-slate-800 hover:bg-indigo-600 text-slate-100 font-semibold">{f}</button>
                ))}
              </div>
            )}

            {showInfo && (
              <div className="px-4 py-2.5 bg-[#0a1022] border-b border-purple-500/30 grid grid-cols-2 md:grid-cols-4 gap-2 text-[11px]">
                <div><span className="text-slate-400">Edu:</span> <b className="text-white">{emp.education || "MBA/B.Tech"}</b></div>
                <div><span className="text-slate-400">Hired:</span> <b className="text-white">{emp.hired_at || "Dec 2026"}</b></div>
                <div><span className="text-slate-400">Shift:</span> <b className="text-white">{emp.shift_timing || "24x7"}</b></div>
                <div><span className="text-slate-400">Share:</span> <b className="text-emerald-400">{emp.salary_inr || "API"}</b></div>
                <div className="col-span-2 text-slate-300"><b className="text-emerald-400">Does:</b> {emp.does_work || emp.designation}</div>
                <div className="col-span-2 text-slate-300"><b className="text-rose-400">Limit:</b> {emp.does_not_work || "Role tasks only"}</div>
              </div>
            )}

            {showTaskBox && (
              <div className="px-4 py-2.5 bg-[#111528] border-b border-amber-500/40 flex gap-2 items-center">
                <input value={taskInput} onChange={e => setTaskInput(e.target.value)} onKeyDown={e => e.key === "Enter" && assignRealTask()} placeholder={`Assign real file task to ${emp.name.split(" ")[0]}...`} className="flex-1 px-3 py-1.5 rounded-lg bg-slate-900 border border-slate-700 text-xs outline-none focus:border-amber-500" />
                <button disabled={taskBusy} onClick={assignRealTask} className="px-3.5 py-1.5 rounded-lg bg-amber-500 hover:bg-amber-400 text-black text-xs font-bold">{taskBusy ? "Working..." : "Run Task"}</button>
              </div>
            )}

            {showSearch && (
              <div className="px-4 py-2 bg-[#0a0f1f] border-b border-slate-800 flex items-center gap-2">
                <input value={msgSearch} onChange={e => setMsgSearch(e.target.value)} placeholder="Is chat mein search karein..." className="flex-1 px-3 py-1.5 rounded-lg bg-slate-900 border border-slate-700 text-xs outline-none" />
                {msgSearch && <button onClick={() => setMsgSearch("")} className="text-xs text-slate-400 hover:text-white">Reset</button>}
              </div>
            )}

            {/* Messages Area */}
            <div className="flex-1 overflow-y-auto px-5 py-4 space-y-3.5">
              {shownMsgs.length === 0 && (
                <div className="max-w-md mx-auto mt-8 p-5 rounded-3xl bg-[#0b1224] border border-slate-800 text-center space-y-3">
                  <div className="w-20 h-24 mx-auto rounded-2xl overflow-hidden border border-slate-700"><FullBodyCharacter empId={selectedEmp} talking={false} /></div>
                  <div>
                    <div className="font-bold text-sm text-white">{emp.name} — Private Cabin</div>
                    <div className="text-[11px] text-slate-400 mt-0.5">{emp.does_work || emp.designation}</div>
                  </div>
                  <button onClick={startCabinCall} className="px-4 py-2 rounded-xl bg-emerald-600 hover:bg-emerald-500 text-xs font-bold text-white">Start Real Human Voice Call</button>
                </div>
              )}

              {shownMsgs.map((m, idx) => {
                const isOwner = m.sender === "owner";
                return (
                  <div key={idx} className={`flex gap-2.5 ${isOwner ? "justify-end" : "justify-start"}`}>
                    {!isOwner && (
                      <div className="w-8 h-8 rounded-lg overflow-hidden border border-slate-700 shrink-0 mt-1 bg-slate-900">
                        <FullBodyCharacter empId={selectedEmp} talking={false} size="small" />
                      </div>
                    )}
                    <div className={`${(m.folder_view || m.youtube_view) ? "w-full max-w-2xl" : "max-w-[82%]"} rounded-2xl px-4 py-2.5 text-sm space-y-1.5 ${isOwner ? "bg-gradient-to-br from-red-600 to-rose-700 text-white" : "bg-[#0e1529] border border-slate-800 text-slate-100"}`}>
                      <div className="whitespace-pre-wrap leading-relaxed select-text text-[13px]">{m.message}</div>
                      {m.folder_view && <FolderBrowserCard initialData={m.folder_view} />}
                      {m.youtube_view && <YouTubeTrendingCard items={m.youtube_view} />}
                      <div className={`flex items-center justify-between gap-3 text-[10px] pt-1 border-t ${isOwner ? "border-white/15 text-rose-100" : "border-slate-800 text-slate-400"}`}>
                        <div className="flex items-center gap-2">
                          <span>{isOwner ? "You" : emp.name.split(" ")[0]}</span>
                          {m.created_at && <span>{fmtClock(m.created_at)}</span>}
                          {!isOwner && m.provider && (
                            <span className={`px-1.5 py-0.5 rounded font-semibold uppercase ${m.provider === "pc-live" || m.provider === "yt-live" ? "bg-emerald-600/20 text-emerald-400" : m.provider === "offline" ? "bg-red-600/20 text-red-400" : "bg-indigo-600/20 text-indigo-300"}`}>
                              {m.provider}
                            </span>
                          )}
                          {!isOwner && m.latency_ms !== null && m.latency_ms !== undefined && <span className="text-amber-300">{(m.latency_ms / 1000).toFixed(2)}s</span>}
                          {!isOwner && Number(m.cost_inr) > 0 && <span className="text-emerald-400">₹{Number(m.cost_inr).toFixed(4)}</span>}
                        </div>
                        <div className="flex items-center gap-2">
                          {!isOwner && <button onClick={() => speakAsync(m.message, emp.voice, selectedEmp)} className="hover:text-emerald-400 font-semibold">Play</button>}
                          <button onClick={() => copyMsg(m.message, idx)} className="hover:text-white font-semibold">{copiedIdx === idx ? "Copied" : "Copy"}</button>
                          <button onClick={() => setDelegateIdx(delegateIdx === idx ? null : idx)} className="hover:text-indigo-300 font-semibold">Delegate</button>
                          {!isOwner && <button onClick={() => saveReplyFile(m.message, idx)} className="hover:text-amber-400 font-semibold">Save</button>}
                        </div>
                      </div>
                      {delegateIdx === idx && (
                        <div className="pt-1.5 flex items-center gap-2">
                          <span className="text-[10px] text-slate-300">Send to:</span>
                          <select defaultValue="" onChange={e => { if (e.target.value) delegateMessage(e.target.value, m.message); }} className="flex-1 px-2 py-1 rounded bg-slate-950 border border-slate-700 text-[11px] text-white outline-none">
                            <option value="">Select employee...</option>
                            {employees.filter(x => x.id !== selectedEmp).map(x => <option key={x.id} value={x.id}>{x.name} ({x.designation})</option>)}
                          </select>
                        </div>
                      )}
                    </div>
                  </div>
                );
              })}

              {busy && (
                <div className="flex gap-2.5 justify-start items-center">
                  <div className="w-8 h-8 rounded-lg overflow-hidden border border-slate-700 shrink-0 bg-slate-900">
                    <FullBodyCharacter empId={selectedEmp} talking={true} size="small" />
                  </div>
                  <div className="px-3.5 py-2.5 rounded-2xl bg-[#0e1529] border border-slate-800 text-xs text-slate-300 flex items-center gap-2.5">
                    <span className="w-2 h-2 rounded-full bg-emerald-400 animate-bounce"></span>
                    <span>{emp.name.split(" ")[0]} reply likh raha hai...</span>
                    <button onClick={cancelRequest} className="ml-2 px-2 py-0.5 rounded bg-red-600/30 hover:bg-red-600 text-red-200 text-[10px] font-bold">Cancel</button>
                  </div>
                </div>
              )}
              <div ref={endRef} />
            </div>

            {/* Quick Prompts + Retry */}
            <div className="px-4 pt-2 pb-1 bg-[#080d1d] border-t border-slate-800 flex items-center gap-1.5 overflow-x-auto whitespace-nowrap">
              {quickChips.map(q => (
                <button key={q} onClick={() => sendMsg(q)} className="px-2.5 py-1 rounded-full bg-slate-800/90 hover:bg-red-600 text-[10px] text-slate-200 shrink-0 transition">{q}</button>
              ))}
              {messages.some(m => m.sender === "owner") && !busy && (
                <button onClick={regenerateLast} className="ml-auto px-2.5 py-1 rounded-full bg-indigo-600/30 hover:bg-indigo-600 text-[10px] text-indigo-200 font-bold shrink-0">Retry Last</button>
              )}
            </div>

            {(attachedFile || showFilePicker || liveHeard || micError) && (
              <div className="px-4 py-1.5 bg-[#080d1d] flex flex-wrap items-center gap-2 text-[11px]">
                {attachedFile && (
                  <span className="px-2.5 py-1 rounded-lg bg-indigo-600/20 border border-indigo-500/40 text-indigo-300 flex items-center gap-2">
                    File: <b>{attachedFile.name}</b>
                    <button onClick={() => setAttachedFile(null)} className="text-red-400 font-bold">x</button>
                  </span>
                )}
                {showFilePicker && (
                  <div className="flex items-center gap-1.5 flex-wrap">
                    <span className="text-slate-400">Pick file:</span>
                    {wsFiles.slice(0, 8).map(f => <button key={f.name} onClick={() => attachWorkspaceFile(f.name)} className="px-2 py-0.5 rounded bg-slate-800 hover:bg-indigo-600 text-slate-200">{f.name}</button>)}
                  </div>
                )}
                {liveHeard && <span className="text-amber-400 font-semibold">Sun raha hoon: "{liveHeard}"</span>}
                {micError && <span className="text-red-400 font-semibold">{micError}</span>}
              </div>
            )}

            {/* Composer */}
            <div className="px-4 py-2.5 bg-[#080d1d] flex items-center gap-2">
              {voiceState === "listening" ? (
                <button onClick={finishAndSendSpeech} className="px-3.5 py-2.5 rounded-xl bg-amber-500 text-black text-xs font-bold animate-pulse shrink-0">Done</button>
              ) : (
                <button onClick={() => startListening(t => sendMsg(t, true))} className={`px-3.5 py-2.5 rounded-xl text-xs font-bold shrink-0 ${ceoMicMuted ? "bg-red-900 text-red-300" : "bg-emerald-600 hover:bg-emerald-500 text-white"}`}>{ceoMicMuted ? "Muted" : "Bolein"}</button>
              )}
              <button onClick={() => { loadWsFiles(); setShowFilePicker(v => !v); }} className={`px-3 py-2.5 rounded-xl text-xs font-bold shrink-0 ${showFilePicker || attachedFile ? "bg-indigo-600 text-white" : "bg-slate-800 hover:bg-slate-700 text-slate-300"}`}>+ File</button>
              <textarea
                ref={inputRef}
                rows="1"
                value={input}
                onChange={e => { setInput(e.target.value); e.target.style.height = "42px"; e.target.style.height = Math.min(110, e.target.scrollHeight) + "px"; }}
                onKeyDown={e => { if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); sendMsg(); } }}
                placeholder={`Message ${emp.name.split(" ")[0]}...`}
                style={{ height: "42px" }}
                className="flex-1 px-3.5 py-2.5 rounded-xl bg-slate-900 border border-slate-700 focus:border-red-500 text-sm outline-none resize-none leading-snug overflow-y-auto"
              />
              <button disabled={busy || !input.trim()} onClick={() => sendMsg()} className="px-5 py-2.5 rounded-xl bg-red-600 hover:bg-red-500 text-xs font-bold disabled:opacity-40 shrink-0">Send</button>
            </div>
          </div>
        </div>
      );
    }

'''

updated = html[:s_idx] + new_cabin_block + html[e_idx:]
p.write_text(updated, encoding="utf-8")
print("CabinChatView upgraded with Real Human Live Voice Call & YT Trending Cards!")
