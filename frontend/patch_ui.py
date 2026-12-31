# -*- coding: utf-8 -*-
import re
from pathlib import Path

p = Path("frontend/index.html")
html = p.read_text(encoding="utf-8")

components = r'''    // === CABIN_API_START ===
    function CabinChatView({
      employees, selectedEmp, setSelectedEmp, getEmp,
      speakAsync, stopVoice, startListening, finishAndSendSpeech,
      voiceState, activeTalker, liveHeard, micError, ceoMicMuted, refresh
    }) {
      const [messages, setMessages] = useState([]);
      const [input, setInput] = useState("");
      const [busy, setBusy] = useState(false);
      const [autoVoice, setAutoVoice] = useState(false);
      const [empFilter, setEmpFilter] = useState("");
      const [msgSearch, setMsgSearch] = useState("");
      const [showSearch, setShowSearch] = useState(false);
      const [showInfo, setShowInfo] = useState(false);
      const [showTaskBox, setShowTaskBox] = useState(false);
      const [taskInput, setTaskInput] = useState("");
      const [taskBusy, setTaskBusy] = useState(false);
      const [copiedIdx, setCopiedIdx] = useState(null);
      const [toast, setToast] = useState("");
      const endRef = useRef(null);

      const emp = getEmp(selectedEmp);
      const isTalking = activeTalker === selectedEmp && voiceState === "speaking";

      const flash = (t) => { setToast(t); setTimeout(() => setToast(""), 2000); };

      const loadChat = async (id) => {
        try {
          const data = await fetch(`${API}/api/chat/${id}`).then(r => r.json());
          setMessages(Array.isArray(data) ? data : []);
        } catch {
          setMessages([]);
        }
      };

      useEffect(() => { loadChat(selectedEmp); setShowTaskBox(false); }, [selectedEmp]);
      useEffect(() => { endRef.current?.scrollIntoView({ behavior: "smooth" }); }, [messages, busy]);

      const sendMsg = async (customText) => {
        const text = (customText !== undefined ? customText : input).trim();
        if (!text || busy) return;
        stopVoice();
        setInput("");
        setBusy(true);
        const nowStr = new Date().toISOString();
        setMessages(prev => [...prev, { sender: "owner", message: text, created_at: nowStr }]);
        try {
          const res = await fetch(`${API}/api/chat`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ employee_id: selectedEmp, message: text })
          }).then(r => r.json());
          const replyObj = {
            sender: "employee",
            message: res.reply || "Koi response nahi mila.",
            provider: res.provider || "unknown",
            cost_inr: res.cost_inr || 0,
            created_at: new Date().toISOString()
          };
          setMessages(prev => [...prev, replyObj]);
          refresh();
          if (autoVoice && res.reply) {
            await speakAsync(res.reply, res.voice || emp.voice, selectedEmp);
          }
        } catch (err) {
          setMessages(prev => [...prev, { sender: "employee", message: "Server connection error: " + err.message, provider: "offline", created_at: new Date().toISOString() }]);
        }
        setBusy(false);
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
        try {
          navigator.clipboard.writeText(text);
          setCopiedIdx(idx);
          setTimeout(() => setCopiedIdx(null), 1500);
        } catch {}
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
          setTaskInput("");
          setShowTaskBox(false);
          refresh();
          flash(`Saved: ${res.file}`);
        } catch {
          flash("Task failed");
        }
        setTaskBusy(false);
      };

      const fmtClock = (iso) => {
        if (!iso) return "";
        try { return new Date(iso).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" }); } catch { return ""; }
      };

      const filteredEmps = employees.filter(e =>
        `${e.name} ${e.designation} ${e.department}`.toLowerCase().includes(empFilter.toLowerCase())
      );

      const shownMsgs = msgSearch.trim()
        ? messages.filter(m => (m.message || "").toLowerCase().includes(msgSearch.toLowerCase()))
        : messages;

      const quickChips = [
        "Aaj ka status aur next plan batao",
        "Mera Downloads folder check karo",
        "Honest review do: abhi kya improve karna chahiye?",
        "Is mahine ka budget aur spend check karo"
      ];

      return (
        <div className="flex-1 flex overflow-hidden bg-[#050814]">
          {/* Left Employee List */}
          <div className="w-64 bg-[#080d1d] border-r border-slate-800 flex flex-col shrink-0">
            <div className="p-3 border-b border-slate-800 space-y-2">
              <div className="flex justify-between items-center text-xs">
                <span className="font-bold text-slate-200">Team Cabins ({employees.length})</span>
                <span className="text-[10px] px-2 py-0.5 rounded-full bg-emerald-600/20 text-emerald-400">Live</span>
              </div>
              <input
                value={empFilter}
                onChange={e => setEmpFilter(e.target.value)}
                placeholder="Search employee..."
                className="w-full px-3 py-1.5 rounded-lg bg-slate-900 border border-slate-800 text-xs outline-none focus:border-red-500"
              />
            </div>
            <div className="flex-1 overflow-y-auto p-2 space-y-1">
              {filteredEmps.map(e => (
                <button
                  key={e.id}
                  onClick={() => setSelectedEmp(e.id)}
                  className={`w-full flex items-center gap-2.5 p-2 rounded-xl text-left transition ${selectedEmp === e.id ? "bg-red-600/20 border border-red-500/50" : "hover:bg-slate-800/70 border border-transparent"}`}
                >
                  <div className="relative shrink-0">
                    <div className="w-10 h-10 rounded-lg overflow-hidden border border-slate-700 bg-slate-900">
                      <FullBodyCharacter empId={e.id} talking={activeTalker === e.id && voiceState === "speaking"} size="small" />
                    </div>
                    <span className="absolute -bottom-0.5 -right-0.5 w-2.5 h-2.5 rounded-full bg-emerald-400 border-2 border-[#080d1d]"></span>
                  </div>
                  <div className="min-w-0 flex-1">
                    <div className="text-xs font-bold text-white truncate">{e.name}</div>
                    <div className="text-[10px] text-slate-400 truncate">{e.designation}</div>
                  </div>
                </button>
              ))}
            </div>
          </div>

          {/* Right Chat Window */}
          <div className="flex-1 flex flex-col overflow-hidden relative">
            {toast && (
              <div className="absolute top-16 right-6 z-20 px-3 py-1.5 rounded-lg bg-emerald-600 text-white text-xs font-bold shadow-lg">{toast}</div>
            )}

            {/* Header */}
            <div className="px-5 py-3 bg-[#0d1428] border-b border-slate-800 flex flex-wrap items-center justify-between gap-3">
              <div className="flex items-center gap-3 min-w-0">
                <div className={`w-12 h-12 rounded-xl overflow-hidden border-2 shrink-0 ${isTalking ? "border-emerald-400" : "border-slate-700"}`}>
                  <FullBodyCharacter empId={selectedEmp} talking={isTalking} size="small" />
                </div>
                <div className="min-w-0">
                  <div className="font-bold text-sm text-white flex items-center gap-2">
                    <span className="truncate">{emp.name}</span>
                    <span className="text-[10px] px-2 py-0.5 rounded-full bg-emerald-600/20 text-emerald-400 font-semibold">Online</span>
                  </div>
                  <div className="text-[11px] text-slate-400 truncate">{emp.designation} - {emp.department}</div>
                </div>
              </div>
              <div className="flex items-center gap-1.5 flex-wrap text-xs">
                <button
                  onClick={() => setAutoVoice(v => !v)}
                  className={`px-2.5 py-1.5 rounded-lg font-semibold ${autoVoice ? "bg-emerald-600 text-white" : "bg-slate-800 text-slate-300 hover:bg-slate-700"}`}
                  title="Auto speak replies"
                >{autoVoice ? "Auto Voice: ON" : "Auto Voice: OFF"}</button>
                <button onClick={() => setShowInfo(v => !v)} className={`px-2.5 py-1.5 rounded-lg font-semibold ${showInfo ? "bg-purple-600" : "bg-slate-800 hover:bg-slate-700"}`}>Profile</button>
                <button onClick={() => setShowTaskBox(v => !v)} className={`px-2.5 py-1.5 rounded-lg font-semibold ${showTaskBox ? "bg-amber-500 text-black" : "bg-slate-800 hover:bg-slate-700"}`}>Real Task</button>
                <button onClick={() => setShowSearch(v => !v)} className="px-2.5 py-1.5 rounded-lg bg-slate-800 hover:bg-slate-700">Search</button>
                <button onClick={exportChat} className="px-2.5 py-1.5 rounded-lg bg-slate-800 hover:bg-indigo-600">Export</button>
                <button onClick={clearChat} className="px-2.5 py-1.5 rounded-lg bg-slate-800 hover:bg-red-600">Clear</button>
              </div>
            </div>

            {/* Collapsible Employee Profile Strip */}
            {showInfo && (
              <div className="px-5 py-3 bg-[#0a1022] border-b border-purple-500/30 grid grid-cols-2 md:grid-cols-4 gap-3 text-[11px]">
                <div><span className="text-slate-400">Education:</span> <b className="text-white">{emp.education || "MBA/B.Tech"}</b></div>
                <div><span className="text-slate-400">Hired:</span> <b className="text-white">{emp.hired_at || "Dec 2026"}</b></div>
                <div><span className="text-slate-400">Shift:</span> <b className="text-white">{emp.shift_timing || "24x7 Active"}</b></div>
                <div><span className="text-slate-400">Cost Share:</span> <b className="text-emerald-400">{emp.salary_inr || "API share"}</b></div>
                <div className="col-span-2 text-slate-300"><b className="text-emerald-400">Does:</b> {emp.does_work || emp.designation}</div>
                <div className="col-span-2 text-slate-300"><b className="text-rose-400">Limit:</b> {emp.does_not_work || "Role-based tasks only"}</div>
              </div>
            )}

            {/* Collapsible Real Work Task Bar */}
            {showTaskBox && (
              <div className="px-5 py-3 bg-[#111528] border-b border-amber-500/40 flex gap-2 items-center">
                <input
                  value={taskInput}
                  onChange={e => setTaskInput(e.target.value)}
                  onKeyDown={e => e.key === "Enter" && assignRealTask()}
                  placeholder={`Give ${emp.name} a real task (auto-saves file in workspace/)...`}
                  className="flex-1 px-3 py-2 rounded-xl bg-slate-900 border border-slate-700 text-xs outline-none focus:border-amber-500"
                />
                <button disabled={taskBusy} onClick={assignRealTask} className="px-4 py-2 rounded-xl bg-amber-500 hover:bg-amber-400 text-black text-xs font-bold disabled:opacity-50">
                  {taskBusy ? "Working..." : "Run & Save File"}
                </button>
              </div>
            )}

            {/* Optional Message Search Bar */}
            {showSearch && (
              <div className="px-5 py-2 bg-[#0a0f1f] border-b border-slate-800 flex items-center gap-2">
                <input
                  value={msgSearch}
                  onChange={e => setMsgSearch(e.target.value)}
                  placeholder="Is chat mein message search karein..."
                  className="flex-1 px-3 py-1.5 rounded-lg bg-slate-900 border border-slate-700 text-xs outline-none"
                />
                {msgSearch && <button onClick={() => setMsgSearch("")} className="text-xs text-slate-400 hover:text-white">Clear</button>}
              </div>
            )}

            {/* Messages Area */}
            <div className="flex-1 overflow-y-auto px-6 py-5 space-y-4">
              {shownMsgs.length === 0 && (
                <div className="max-w-lg mx-auto mt-10 p-6 rounded-3xl bg-[#0b1224] border border-slate-800 text-center space-y-4">
                  <div className="w-24 h-24 mx-auto rounded-2xl overflow-hidden border border-slate-700">
                    <FullBodyCharacter empId={selectedEmp} talking={false} />
                  </div>
                  <div>
                    <div className="font-bold text-base text-white">{emp.name} se private cabin chat</div>
                    <div className="text-xs text-slate-400 mt-1">{emp.does_work || emp.designation}</div>
                  </div>
                  <div className="grid grid-cols-2 gap-2">
                    {quickChips.map(q => (
                      <button key={q} onClick={() => sendMsg(q)} className="p-2.5 rounded-xl bg-slate-900 hover:bg-red-600/20 border border-slate-800 hover:border-red-500/40 text-[11px] text-slate-200 text-left transition">
                        {q}
                      </button>
                    ))}
                  </div>
                </div>
              )}

              {shownMsgs.map((m, idx) => {
                const isOwner = m.sender === "owner";
                return (
                  <div key={idx} className={`flex gap-3 ${isOwner ? "justify-end" : "justify-start"}`}>
                    {!isOwner && (
                      <div className="w-9 h-9 rounded-lg overflow-hidden border border-slate-700 shrink-0 mt-1 bg-slate-900">
                        <FullBodyCharacter empId={selectedEmp} talking={false} size="small" />
                      </div>
                    )}
                    <div className={`max-w-2xl rounded-2xl px-4 py-3 text-sm space-y-2 ${isOwner ? "bg-gradient-to-br from-red-600 to-rose-700 text-white" : "bg-[#0e1529] border border-slate-800 text-slate-100"}`}>
                      <div className="whitespace-pre-wrap leading-relaxed select-text">{m.message}</div>
                      <div className={`flex items-center justify-between gap-4 text-[10px] pt-1 border-t ${isOwner ? "border-white/15 text-rose-100" : "border-slate-800 text-slate-400"}`}>
                        <div className="flex items-center gap-2">
                          <span>{isOwner ? "You" : emp.name.split(" ")[0]}</span>
                          {m.created_at && <span>{fmtClock(m.created_at)}</span>}
                          {!isOwner && m.provider && (
                            <span className={`px-1.5 py-0.5 rounded font-semibold uppercase ${m.provider === "offline" ? "bg-red-600/20 text-red-400" : "bg-indigo-600/20 text-indigo-300"}`}>
                              {m.provider}
                            </span>
                          )}
                          {!isOwner && Number(m.cost_inr) > 0 && (
                            <span className="text-emerald-400">₹{Number(m.cost_inr).toFixed(4)}</span>
                          )}
                        </div>
                        <div className="flex items-center gap-2">
                          {!isOwner && (
                            <button onClick={() => speakAsync(m.message, emp.voice, selectedEmp)} className="hover:text-emerald-400 font-semibold">Play</button>
                          )}
                          <button onClick={() => copyMsg(m.message, idx)} className="hover:text-white font-semibold">{copiedIdx === idx ? "Copied" : "Copy"}</button>
                          {!isOwner && (
                            <button onClick={() => saveReplyFile(m.message, idx)} className="hover:text-amber-400 font-semibold">Save</button>
                          )}
                        </div>
                      </div>
                    </div>
                  </div>
                );
              })}

              {busy && (
                <div className="flex gap-3 justify-start">
                  <div className="w-9 h-9 rounded-lg overflow-hidden border border-slate-700 shrink-0 bg-slate-900">
                    <FullBodyCharacter empId={selectedEmp} talking={true} size="small" />
                  </div>
                  <div className="px-4 py-3 rounded-2xl bg-[#0e1529] border border-slate-800 text-xs text-slate-300 flex items-center gap-2">
                    <span className="w-2 h-2 rounded-full bg-emerald-400 animate-bounce"></span>
                    <span className="w-2 h-2 rounded-full bg-emerald-400 animate-bounce" style={{ animationDelay: "0.15s" }}></span>
                    <span className="w-2 h-2 rounded-full bg-emerald-400 animate-bounce" style={{ animationDelay: "0.3s" }}></span>
                    <span>{emp.name.split(" ")[0]} reply likh raha hai...</span>
                  </div>
                </div>
              )}
              <div ref={endRef} />
            </div>

            {/* Quick Chips + Live Heard */}
            <div className="px-5 pt-2 pb-1 bg-[#080d1d] border-t border-slate-800 flex items-center gap-2 flex-wrap">
              {quickChips.map(q => (
                <button key={q} onClick={() => sendMsg(q)} className="px-2.5 py-1 rounded-full bg-slate-800/90 hover:bg-red-600/80 text-[10px] text-slate-200 transition">
                  {q}
                </button>
              ))}
              {liveHeard && <span className="ml-auto text-[11px] text-amber-400 font-semibold truncate max-w-sm">Sun raha hoon: "{liveHeard}"</span>}
              {micError && <span className="ml-auto text-[11px] text-red-400 font-semibold">{micError}</span>}
            </div>

            {/* Composer */}
            <div className="px-5 py-3 bg-[#080d1d] flex items-end gap-2">
              {voiceState === "listening" ? (
                <button onClick={finishAndSendSpeech} className="px-4 py-3 rounded-xl bg-amber-500 hover:bg-amber-400 text-black text-xs font-bold animate-pulse shrink-0">
                  Done - Bhejein
                </button>
              ) : (
                <button
                  onClick={() => startListening(t => sendMsg(t))}
                  className={`px-3.5 py-3 rounded-xl text-xs font-bold shrink-0 ${ceoMicMuted ? "bg-red-900 text-red-300" : "bg-emerald-600 hover:bg-emerald-500 text-white"}`}
                >
                  {ceoMicMuted ? "Mic Muted" : "Bolein"}
                </button>
              )}
              <textarea
                rows="1"
                value={input}
                onChange={e => setInput(e.target.value)}
                onKeyDown={e => { if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); sendMsg(); } }}
                placeholder={`${emp.name} se baat karein ya command dein... (Enter = Send, Shift+Enter = New Line)`}
                className="flex-1 px-4 py-3 rounded-xl bg-slate-900 border border-slate-700 focus:border-red-500 text-sm outline-none resize-none"
              />
              <button
                disabled={busy || !input.trim()}
                onClick={() => sendMsg()}
                className="px-6 py-3 rounded-xl bg-red-600 hover:bg-red-500 text-xs font-bold disabled:opacity-40 shrink-0"
              >
                Send
              </button>
            </div>
          </div>
        </div>
      );
    }

    function ApiBudgetView({ overview, refresh }) {
      const [status, setStatus] = useState(null);
      const [logsData, setLogsData] = useState({ logs: [], by_provider: [], by_employee: [] });
      const [keyInputs, setKeyInputs] = useState({ gemini: "", openai: "", elevenlabs: "" });
      const [showKey, setShowKey] = useState({ gemini: false, openai: false, elevenlabs: false });
      const [testRes, setTestRes] = useState({});
      const [testing, setTesting] = useState({});
      const [budgetVal, setBudgetVal] = useState("");
      const [ollamaVal, setOllamaVal] = useState("");
      const [notice, setNotice] = useState("");

      const flash = (m) => { setNotice(m); setTimeout(() => setNotice(""), 2800); };

      const loadAll = async () => {
        try {
          const [st, lg] = await Promise.all([
            fetch(`${API}/api/settings/status`).then(r => r.json()),
            fetch(`${API}/api/budget/logs`).then(r => r.json())
          ]);
          setStatus(st);
          setLogsData(lg || { logs: [], by_provider: [], by_employee: [] });
          if (budgetVal === "" && st?.budget?.limit_inr) setBudgetVal(String(st.budget.limit_inr));
          if (ollamaVal === "" && st?.ollama_model) setOllamaVal(st.ollama_model);
        } catch {}
      };

      useEffect(() => { loadAll(); }, []);

      const saveKey = async (prov) => {
        const val = (keyInputs[prov] || "").trim();
        if (!val) return;
        const r = await fetch(`${API}/api/settings/key-save`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ provider: prov, api_key: val })
        });
        if (r.ok) {
          setKeyInputs(p => ({ ...p, [prov]: "" }));
          flash(`${prov.toUpperCase()} key Windows Credential Manager mein save ho gayi`);
          loadAll();
          refresh();
        } else {
          flash(`${prov.toUpperCase()} key save karne mein error`);
        }
      };

      const deleteKey = async (prov) => {
        if (!window.confirm(`${prov.toUpperCase()} ki saved key remove karein?`)) return;
        await fetch(`${API}/api/settings/key/${prov}`, { method: "DELETE" });
        setTestRes(p => ({ ...p, [prov]: null }));
        flash(`${prov.toUpperCase()} key remove ho gayi`);
        loadAll();
        refresh();
      };

      const testProvider = async (prov) => {
        setTesting(p => ({ ...p, [prov]: true }));
        try {
          const r = await fetch(`${API}/api/settings/test`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ provider: prov })
          }).then(x => x.json());
          setTestRes(p => ({ ...p, [prov]: r }));
        } catch (err) {
          setTestRes(p => ({ ...p, [prov]: { ok: false, detail: err.message } }));
        }
        setTesting(p => ({ ...p, [prov]: false }));
      };

      const setMode = async (mode) => {
        await fetch(`${API}/api/settings/mode?mode=${encodeURIComponent(mode)}`, { method: "POST" });
        flash(`Routing Mode: ${mode}`);
        loadAll();
        refresh();
      };

      const saveBudget = async (amount) => {
        const num = parseFloat(amount !== undefined ? amount : budgetVal);
        if (isNaN(num) || num < 10) return;
        await fetch(`${API}/api/settings/budget`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ monthly_budget_inr: num })
        });
        setBudgetVal(String(num));
        flash(`Monthly limit updated: ₹${num}`);
        loadAll();
        refresh();
      };

      const saveOllama = async () => {
        if (!ollamaVal.trim()) return;
        await fetch(`${API}/api/settings/ollama`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ ollama_model: ollamaVal.trim() })
        });
        flash(`Ollama model saved: ${ollamaVal.trim()}`);
        loadAll();
      };

      const exportCsv = () => {
        const rows = [["Time", "Employee", "Provider", "Model", "Tokens", "Cost INR"]];
        (logsData.logs || []).forEach(l => {
          rows.push([l.created_at || "", l.employee_id || "", l.provider || "", l.model || "", l.tokens || 0, l.cost_inr || 0]);
        });
        const csv = rows.map(r => r.map(v => `"${String(v).replace(/"/g, '""')}"`).join(",")).join("\n");
        const a = document.createElement("a");
        a.href = URL.createObjectURL(new Blob([csv], { type: "text/csv;charset=utf-8" }));
        a.download = `GautamAI_Usage_${Date.now()}.csv`;
        a.click();
      };

      const budget = status?.budget || overview?.budget || { spent_inr: 0, limit_inr: 1000, percent: 0, alert: null };
      const hw = status?.hardware || overview?.hardware || {};
      const keys = status?.keys || {};
      const spentPct = Math.min(100, Number(budget.percent || 0));
      const remaining = Math.max(0, Number(budget.limit_inr || 1000) - Number(budget.spent_inr || 0));
      const barColor = spentPct >= 90 ? "bg-red-500" : spentPct >= 50 ? "bg-amber-400" : "bg-emerald-500";
      const keysSetCount = ["gemini", "openai", "elevenlabs"].filter(k => keys[k]?.set).length;

      const providersMeta = [
        { id: "gemini", title: "Google Gemini API", desc: "Main AI brain (3.5 Flash-Lite / auto fallback)" },
        { id: "openai", title: "OpenAI / Cloud API", desc: "Direct HTTP backup (DLL-free gpt-4o-mini)" },
        { id: "elevenlabs", title: "ElevenLabs Voice API", desc: "Ultra-fast Flash v2.5 realistic Hindi voice" }
      ];

      const modeMeta = [
        { id: "Local Only", desc: "Sirf local Ollama (₹0 spend)" },
        { id: "Balanced", desc: "Gemini -> Ollama -> OpenAI" },
        { id: "High Quality", desc: "Cloud priority with local fallback" },
        { id: "Cloud Only", desc: "Gemini -> OpenAI direct cloud" }
      ];

      const maxProvSpend = Math.max(0.01, ...(logsData.by_provider || []).map(x => Number(x.spend || 0)));

      return (
        <div className="flex-1 overflow-y-auto p-6 space-y-6 bg-[#050814]">
          {/* Header */}
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div>
              <h1 className="text-xl font-bold text-white">API Keys, Budget & System Control</h1>
              <p className="text-xs text-slate-400 mt-0.5">Windows Credential Manager vault, live connection tests, monthly spend cap aur usage logs</p>
            </div>
            <div className="flex items-center gap-2">
              {notice && <span className="px-3 py-1.5 rounded-xl bg-emerald-600/20 border border-emerald-500/40 text-emerald-300 text-xs font-semibold">{notice}</span>}
              <button onClick={() => { loadAll(); refresh(); }} className="px-3 py-1.5 rounded-xl bg-slate-800 hover:bg-slate-700 text-xs font-bold">Refresh</button>
              <button onClick={exportCsv} className="px-3 py-1.5 rounded-xl bg-indigo-600 hover:bg-indigo-500 text-xs font-bold">Export CSV</button>
            </div>
          </div>

          {/* 4 KPI Cards */}
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
            <div className="p-4 rounded-2xl bg-[#0c1326] border border-slate-800 space-y-2">
              <div className="flex justify-between text-[11px] text-slate-400">
                <span>Monthly Spend ({budget.month || "Current"})</span>
                <span className="font-bold text-white">{spentPct}%</span>
              </div>
              <div className="text-2xl font-black text-emerald-400">₹{Number(budget.spent_inr || 0).toFixed(4)}</div>
              <div className="w-full h-2 rounded-full bg-slate-900 overflow-hidden">
                <div className={`h-full transition-all ${barColor}`} style={{ width: `${Math.max(2, spentPct)}%` }}></div>
              </div>
              <div className="text-[11px] text-slate-400">Limit: ₹{budget.limit_inr || 1000} {budget.alert ? `(${budget.alert})` : ""}</div>
            </div>

            <div className="p-4 rounded-2xl bg-[#0c1326] border border-slate-800 space-y-1">
              <div className="text-[11px] text-slate-400">Remaining Budget</div>
              <div className="text-2xl font-black text-white">₹{remaining.toFixed(2)}</div>
              <div className="text-[11px] text-slate-400 pt-1">Active Mode: <b className="text-red-400">{status?.routing_mode || "Balanced"}</b></div>
            </div>

            <div className="p-4 rounded-2xl bg-[#0c1326] border border-slate-800 space-y-1.5">
              <div className="text-[11px] text-slate-400">Configured API Keys</div>
              <div className="text-2xl font-black text-indigo-400">{keysSetCount} / 3</div>
              <div className="flex gap-1.5 pt-1 text-[10px]">
                <span className={`px-1.5 py-0.5 rounded ${keys.gemini?.set ? "bg-emerald-600/20 text-emerald-400" : "bg-slate-800 text-slate-500"}`}>Gemini</span>
                <span className={`px-1.5 py-0.5 rounded ${keys.openai?.set ? "bg-emerald-600/20 text-emerald-400" : "bg-slate-800 text-slate-500"}`}>OpenAI</span>
                <span className={`px-1.5 py-0.5 rounded ${keys.elevenlabs?.set ? "bg-emerald-600/20 text-emerald-400" : "bg-slate-800 text-slate-500"}`}>Voice</span>
              </div>
            </div>

            <div className="p-4 rounded-2xl bg-[#0c1326] border border-slate-800 space-y-1.5">
              <div className="text-[11px] text-slate-400">Laptop Health & Activity</div>
              <div className="text-xs text-slate-200 flex justify-between"><span>CPU</span><b>{hw.cpu_percent ?? "--"}% ({hw.cpu_cores ?? "--"} cores)</b></div>
              <div className="text-xs text-slate-200 flex justify-between"><span>RAM</span><b>{hw.ram_used_percent ?? "--"}% of {hw.ram_total_gb ?? "--"} GB</b></div>
              <div className="text-[11px] text-slate-400 pt-1">Chats: <b className="text-white">{status?.stats?.messages ?? 0}</b> | Tasks: <b className="text-white">{status?.stats?.tasks ?? 0}</b></div>
            </div>
          </div>

          {/* Routing Mode Selector */}
          <div className="p-5 rounded-2xl bg-[#0c1326] border border-slate-800 space-y-3">
            <div className="font-bold text-sm text-white">AI Routing Mode</div>
            <div className="grid grid-cols-2 lg:grid-cols-4 gap-3">
              {modeMeta.map(m => {
                const active = (status?.routing_mode || "Balanced") === m.id;
                return (
                  <button key={m.id} onClick={() => setMode(m.id)}
                    className={`p-3 rounded-xl border text-left transition ${active ? "bg-red-600/20 border-red-500 text-white" : "bg-[#060a17] border-slate-800 text-slate-300 hover:border-slate-600"}`}>
                    <div className="font-bold text-xs">{m.id}</div>
                    <div className="text-[11px] text-slate-400 mt-1">{m.desc}</div>
                  </button>
                );
              })}
            </div>
          </div>

          {/* API Key Vault Cards */}
          <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
            {providersMeta.map(pm => {
              const info = keys[pm.id] || { set: false, masked: null };
              const tr = testRes[pm.id];
              return (
                <div key={pm.id} className="p-5 rounded-2xl bg-[#0c1326] border border-slate-800 flex flex-col gap-3">
                  <div className="flex justify-between items-start gap-2">
                    <div>
                      <div className="font-bold text-sm text-white">{pm.title}</div>
                      <div className="text-[11px] text-slate-400">{pm.desc}</div>
                    </div>
                    <span className={`px-2 py-0.5 rounded-full text-[10px] font-bold shrink-0 ${info.set ? "bg-emerald-600/20 text-emerald-400" : "bg-amber-500/20 text-amber-400"}`}>
                      {info.set ? "Active" : "Not Set"}
                    </span>
                  </div>

                  {info.set && (
                    <div className="px-3 py-1.5 rounded-lg bg-[#060a17] border border-slate-800 text-[11px] font-mono text-slate-300 flex justify-between items-center">
                      <span>Key: {info.masked}</span>
                      <button onClick={() => deleteKey(pm.id)} className="text-rose-400 hover:text-rose-300 font-sans font-semibold">Remove</button>
                    </div>
                  )}

                  <div className="flex gap-1.5">
                    <input
                      type={showKey[pm.id] ? "text" : "password"}
                      value={keyInputs[pm.id]}
                      onChange={e => setKeyInputs(p => ({ ...p, [pm.id]: e.target.value }))}
                      placeholder={info.set ? "Replace key..." : "Paste API key..."}
                      className="flex-1 min-w-0 px-3 py-2 rounded-xl bg-slate-900 border border-slate-700 text-xs outline-none focus:border-indigo-500"
                    />
                    <button onClick={() => setShowKey(p => ({ ...p, [pm.id]: !p[pm.id] }))} className="px-2.5 py-2 rounded-xl bg-slate-800 text-[11px] font-bold">
                      {showKey[pm.id] ? "Hide" : "Show"}
                    </button>
                  </div>

                  <div className="flex gap-2">
                    <button onClick={() => saveKey(pm.id)} className="flex-1 py-2 rounded-xl bg-emerald-600 hover:bg-emerald-500 text-xs font-bold">Save Key</button>
                    <button disabled={!!testing[pm.id]} onClick={() => testProvider(pm.id)} className="px-4 py-2 rounded-xl bg-indigo-600 hover:bg-indigo-500 text-xs font-bold disabled:opacity-50">
                      {testing[pm.id] ? "Testing..." : "Test"}
                    </button>
                  </div>

                  {tr && (
                    <div className={`p-2.5 rounded-xl text-[11px] border ${tr.ok ? "bg-emerald-600/10 border-emerald-500/40 text-emerald-300" : "bg-red-600/10 border-red-500/40 text-red-300"}`}>
                      {tr.ok ? "OK: " : "Fail: "}{tr.detail}
                    </div>
                  )}
                </div>
              );
            })}
          </div>

          {/* Budget Editor & Local Ollama Settings */}
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
            <div className="p-5 rounded-2xl bg-[#0c1326] border border-slate-800 space-y-3">
              <div className="font-bold text-sm text-white">Monthly Budget Limit (INR)</div>
              <div className="flex gap-2 flex-wrap">
                {[500, 1000, 2000, 5000].map(amt => (
                  <button key={amt} onClick={() => saveBudget(amt)} className={`px-3 py-1.5 rounded-lg text-xs font-bold ${Number(budget.limit_inr) === amt ? "bg-red-600" : "bg-slate-800 hover:bg-slate-700"}`}>
                    ₹{amt}
                  </button>
                ))}
              </div>
              <div className="flex gap-2">
                <input type="number" min="10" value={budgetVal} onChange={e => setBudgetVal(e.target.value)} className="flex-1 px-3 py-2 rounded-xl bg-slate-900 border border-slate-700 text-xs outline-none" placeholder="Custom limit (₹)" />
                <button onClick={() => saveBudget()} className="px-4 py-2 rounded-xl bg-emerald-600 hover:bg-emerald-500 text-xs font-bold">Update Limit</button>
              </div>
            </div>

            <div className="p-5 rounded-2xl bg-[#0c1326] border border-slate-800 space-y-3">
              <div className="flex justify-between items-center">
                <span className="font-bold text-sm text-white">Local Ollama Model (₹0 Offline AI)</span>
                <button disabled={!!testing.ollama} onClick={() => testProvider("ollama")} className="px-3 py-1 rounded-lg bg-indigo-600 hover:bg-indigo-500 text-[11px] font-bold">
                  {testing.ollama ? "Checking..." : "Check Ollama"}
                </button>
              </div>
              <div className="flex gap-2">
                <input value={ollamaVal} onChange={e => setOllamaVal(e.target.value)} className="flex-1 px-3 py-2 rounded-xl bg-slate-900 border border-slate-700 text-xs outline-none" placeholder="e.g. llama3.2" />
                <button onClick={saveOllama} className="px-4 py-2 rounded-xl bg-slate-800 hover:bg-emerald-600 text-xs font-bold">Save Model</button>
              </div>
              {testRes.ollama && (
                <div className={`p-2 rounded-lg text-[11px] border ${testRes.ollama.ok ? "bg-emerald-600/10 border-emerald-500/40 text-emerald-300" : "bg-amber-500/10 border-amber-500/40 text-amber-300"}`}>
                  {testRes.ollama.detail}
                </div>
              )}
            </div>
          </div>

          {/* Spend Breakdown */}
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
            <div className="p-5 rounded-2xl bg-[#0c1326] border border-slate-800 space-y-3">
              <div className="font-bold text-sm text-white">Spend by Provider</div>
              {(logsData.by_provider || []).length === 0 ? (
                <div className="text-xs text-slate-500">Abhi koi API usage record nahi hai.</div>
              ) : (
                logsData.by_provider.map(pr => (
                  <div key={pr.provider} className="space-y-1 text-xs">
                    <div className="flex justify-between">
                      <span className="uppercase font-bold text-slate-200">{pr.provider} <span className="text-slate-400 font-normal">({pr.calls} calls)</span></span>
                      <span className="text-emerald-400 font-bold">₹{Number(pr.spend).toFixed(4)}</span>
                    </div>
                    <div className="w-full h-2 rounded-full bg-slate-900 overflow-hidden">
                      <div className="h-full bg-indigo-500" style={{ width: `${Math.max(4, (Number(pr.spend) / maxProvSpend) * 100)}%` }}></div>
                    </div>
                  </div>
                ))
              )}
            </div>

            <div className="p-5 rounded-2xl bg-[#0c1326] border border-slate-800 space-y-3">
              <div className="font-bold text-sm text-white">Top Employees by API Usage</div>
              {(logsData.by_employee || []).length === 0 ? (
                <div className="text-xs text-slate-500">Abhi koi employee usage log nahi hai.</div>
              ) : (
                <div className="space-y-2 text-xs">
                  {logsData.by_employee.map(em => (
                    <div key={em.employee_id} className="flex justify-between items-center px-3 py-2 rounded-xl bg-[#060a17] border border-slate-800">
                      <span className="font-bold text-slate-200">{em.employee_id} <span className="text-slate-400 font-normal">({em.calls} calls)</span></span>
                      <span className="text-emerald-400 font-bold">₹{Number(em.spend).toFixed(4)}</span>
                    </div>
                  ))}
                </div>
              )}
            </div>
          </div>

          {/* Recent API Usage Logs Table */}
          <div className="p-5 rounded-2xl bg-[#0c1326] border border-slate-800 space-y-3">
            <div className="font-bold text-sm text-white">Recent API Usage Logs (Latest 60)</div>
            <div className="overflow-x-auto max-h-72 overflow-y-auto">
              <table className="w-full text-xs text-left">
                <thead className="text-[11px] text-slate-400 border-b border-slate-800 sticky top-0 bg-[#0c1326]">
                  <tr>
                    <th className="py-2 pr-3">Time</th>
                    <th className="py-2 pr-3">Employee</th>
                    <th className="py-2 pr-3">Provider</th>
                    <th className="py-2 pr-3">Model</th>
                    <th className="py-2 pr-3">Tokens</th>
                    <th className="py-2">Cost (₹)</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-800/60">
                  {(logsData.logs || []).length === 0 ? (
                    <tr><td colSpan="6" className="py-4 text-center text-slate-500">Koi log available nahi hai.</td></tr>
                  ) : (
                    logsData.logs.map((l, i) => (
                      <tr key={i} className="hover:bg-slate-800/40">
                        <td className="py-2 pr-3 text-slate-400 font-mono text-[11px]">{(l.created_at || "").replace("T", " ").slice(0, 16)}</td>
                        <td className="py-2 pr-3 font-bold text-white">{l.employee_id}</td>
                        <td className="py-2 pr-3 uppercase text-indigo-300">{l.provider}</td>
                        <td className="py-2 pr-3 text-slate-300">{l.model}</td>
                        <td className="py-2 pr-3 text-slate-300">{l.tokens}</td>
                        <td className="py-2 text-emerald-400 font-bold">₹{Number(l.cost_inr || 0).toFixed(4)}</td>
                      </tr>
                    ))
                  )}
                </tbody>
              </table>
            </div>
          </div>
        </div>
      );
    }
    // === CABIN_API_END ===
'''

# Insert or update components before function App()
if "// === CABIN_API_START ===" in html and "// === CABIN_API_END ===" in html:
    html = re.sub(
        r'// === CABIN_API_START ===[\s\S]*?// === CABIN_API_END ===',
        components.strip(),
        html,
        count=1
    )
elif "function App() {" in html:
    html = html.replace("    function App() {", components + "\n    function App() {", 1)
else:
    raise RuntimeError("function App() nahi mila frontend/index.html mein!")

new_tabs = '''{tab === "chat" && (
              <CabinChatView
                employees={employees}
                selectedEmp={selectedEmp}
                setSelectedEmp={setSelectedEmp}
                getEmp={getEmp}
                speakAsync={speakAsync}
                stopVoice={stopVoice}
                startListening={startListening}
                finishAndSendSpeech={finishAndSendSpeech}
                voiceState={voiceState}
                activeTalker={activeTalker}
                liveHeard={liveHeard}
                micError={micError}
                ceoMicMuted={ceoMicMuted}
                refresh={refresh}
              />
            )}

            {tab === "settings" && (
              <ApiBudgetView overview={overview} refresh={refresh} />
            )}'''

pat = re.compile(r'\{tab === "chat" && \([\s\S]*?(?=\s*</main>)')
if not pat.search(html):
    raise RuntimeError("Cabin Chat / Settings block match nahi hua!")

html = pat.sub(new_tabs, html, count=1)
p.write_text(html, encoding="utf-8")
print("frontend/index.html upgraded cleanly!")
