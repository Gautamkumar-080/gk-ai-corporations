# -*- coding: utf-8 -*-
from pathlib import Path

p = Path("frontend/index.html")
html = p.read_text(encoding="utf-8")

# A. Upgrade Live Call state & handler block
st_start = "      // REAL HUMAN HANDS-FREE LIVE VOICE CALL STATE"
st_end = "      // Spacebar shortcut inside Live Call to interrupt/talk immediately"
if st_start not in html or st_end not in html:
    raise RuntimeError("Live Voice Call state block nahi mila frontend/index.html mein!")

new_call_logic = r'''      // REAL HUMAN HANDS-FREE LIVE VOICE CALL STATE
      const [liveCall, setLiveCall] = useState(false);
      const [handsFree, setHandsFree] = useState(true);
      const [callPhase, setCallPhase] = useState("idle"); // listening | thinking | speaking | idle
      const [callHeard, setCallHeard] = useState("");
      const [callReply, setCallReply] = useState("");
      const [callError, setCallError] = useState("");
      const [callHistory, setCallHistory] = useState([]);
      const [callMeta, setCallMeta] = useState({ provider: "", ms: null });
      const [callQuickInput, setCallQuickInput] = useState("");
      const [callMicMuted, setCallMicMuted] = useState(false);
      const [callSpeed, setCallSpeed] = useState(1.0);
      const [callSeconds, setCallSeconds] = useState(0);

      const endRef = useRef(null);
      const abortRef = useRef(null);
      const inputRef = useRef(null);
      const liveCallRef = useRef(false);
      const handsFreeRef = useRef(true);
      const callMicMutedRef = useRef(false);
      const selectedEmpRef = useRef(selectedEmp);
      const callRecRef = useRef(null);
      const callAudioRef = useRef(null);
      const silenceTimerRef = useRef(null);
      const callBufRef = useRef("");
      const callLogEndRef = useRef(null);

      useEffect(() => { liveCallRef.current = liveCall; }, [liveCall]);
      useEffect(() => { handsFreeRef.current = handsFree; }, [handsFree]);
      useEffect(() => { callMicMutedRef.current = callMicMuted; }, [callMicMuted]);
      useEffect(() => { selectedEmpRef.current = selectedEmp; }, [selectedEmp]);
      useEffect(() => { callLogEndRef.current?.scrollIntoView({ behavior: "smooth" }); }, [callHistory, callHeard]);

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

      const stopCallMedia = () => {
        if (silenceTimerRef.current) { clearTimeout(silenceTimerRef.current); silenceTimerRef.current = null; }
        if (callRecRef.current) { try { callRecRef.current.onend = null; callRecRef.current.stop(); } catch {} callRecRef.current = null; }
        if (callAudioRef.current) { try { callAudioRef.current.pause(); } catch {} callAudioRef.current = null; }
      };

      const speakInCall = (text, voice) => new Promise(async (resolve) => {
        if (!liveCallRef.current || !text) return resolve();
        setCallPhase("speaking");
        try {
          const fd = new FormData();
          fd.append("text", text);
          fd.append("voice", voice || getEmp(selectedEmpRef.current).voice || "hi-IN-MadhurNeural");
          const blob = await fetch(`${API}/api/voice/tts`, { method: "POST", body: fd }).then(r => r.blob());
          if (!liveCallRef.current) return resolve();
          const audio = new Audio(URL.createObjectURL(blob));
          audio.playbackRate = callSpeed;
          callAudioRef.current = audio;
          audio.onended = () => {
            callAudioRef.current = null;
            setCallPhase("idle");
            resolve();
            if (liveCallRef.current && handsFreeRef.current && !callMicMutedRef.current) {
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

      const handleCallUtterance = async (spokenText) => {
        const clean = (spokenText || "").trim();
        if (!clean || !liveCallRef.current) return;
        const curId = selectedEmpRef.current;
        const curEmp = getEmp(curId);
        stopCallMedia();
        setCallHeard("");
        setCallError("");
        setCallQuickInput("");
        setCallPhase("thinking");
        setCallHistory(prev => [...prev.slice(-6), { who: "You", text: clean }]);
        setMessages(prev => [...prev, { sender: "owner", message: clean, raw: clean, created_at: new Date().toISOString() }]);
        try {
          const res = await fetch(`${API}/api/chat/live`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ employee_id: curId, message: clean, voice_mode: true })
          }).then(r => r.json());
          const replyText = res.reply || "Ji Gautam Sir, boliye.";
          const isOffline = res.provider === "offline";
          setCallMeta({ provider: res.provider || "gemini", ms: res.latency_ms || null });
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
          if (isOffline) {
            setCallError(replyText);
            setCallPhase("idle");
            return;
          }
          setCallReply(replyText);
          setCallHistory(prev => [...prev.slice(-6), { who: curEmp.name.split(" ")[0], text: replyText }]);
          await speakInCall(replyText, res.voice || curEmp.voice);
        } catch (err) {
          setCallError("Connection error: " + err.message);
          setCallPhase("idle");
        }
      };

      const startCallListening = async () => {
        if (!liveCallRef.current || callMicMutedRef.current) return;
        stopCallMedia();
        const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
        if (!SR) { setCallError("Live mic sirf Chrome/Edge mein chalta hai."); return; }
        try {
          const s = await navigator.mediaDevices.getUserMedia({ audio: true });
          s.getTracks().forEach(t => t.stop());
        } catch {
          setCallError("Mic permission allow karein."); return;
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
          for (let i = 0; i < e.results.length; i++) full += e.results[i][0].transcript + " ";
          const trimmed = full.trim();
          callBufRef.current = trimmed;
          setCallHeard(trimmed);

          if (silenceTimerRef.current) clearTimeout(silenceTimerRef.current);
          if (handsFreeRef.current && trimmed.length >= 2) {
            silenceTimerRef.current = setTimeout(() => {
              const toSend = callBufRef.current.trim();
              if (toSend && liveCallRef.current) handleCallUtterance(toSend);
            }, 1850);
          }
        };
        rec.onerror = (e) => {
          if (e.error === "no-speech" && liveCallRef.current && handsFreeRef.current && !callMicMutedRef.current) {
            setTimeout(() => startCallListening(), 400);
          }
        };
        rec.onend = () => {
          if (liveCallRef.current && handsFreeRef.current && !callMicMutedRef.current && callPhase === "listening" && !callBufRef.current.trim()) {
            setTimeout(() => startCallListening(), 350);
          }
        };
        callRecRef.current = rec;
        rec.start();
      };

      const startCabinCall = async (targetId = null) => {
        stopVoice();
        stopCallMedia();
        const useId = targetId || selectedEmp;
        if (targetId) {
          setSelectedEmp(targetId);
          selectedEmpRef.current = targetId;
        }
        const targetEmp = getEmp(useId);
        setLiveCall(true);
        liveCallRef.current = true;
        setCallError("");
        setCallMicMuted(false);
        callMicMutedRef.current = false;
        const firstName = targetEmp.name.split(" ")[0];
        const greet = `Haan Gautam Sir, ${firstName} bol ${FEMALE_IDS.includes(useId) ? "rahi hoon" : "raha hoon"}. Boliye sir, kya chal raha hai?`;
        setCallReply(greet);
        setCallHistory([{ who: firstName, text: greet }]);
        await speakInCall(greet, targetEmp.voice);
      };

      const switchCallEmployee = async (newId) => {
        if (!newId || newId === selectedEmpRef.current) return;
        await startCabinCall(newId);
      };

      const endCabinCall = () => {
        liveCallRef.current = false;
        stopCallMedia();
        stopVoice();
        setLiveCall(false);
        setCallPhase("idle");
        setCallHeard("");
        setCallError("");
      };

      const interruptAndListen = () => {
        setCallMicMuted(false);
        callMicMutedRef.current = false;
        stopCallMedia();
        startCallListening();
      };

'''

html = html[:html.index(st_start)] + new_call_logic + html[html.index(st_end):]

# B. Upgrade Live Voice Call Pro Overlay JSX
ov_start = "          {/* REAL HUMAN HANDS-FREE LIVE VOICE CALL OVERLAY */}"
ov_end = "          {/* Collapsible Left Cabins Panel */}"
if ov_start not in html or ov_end not in html:
    raise RuntimeError("Live Voice Call overlay JSX nahi mila frontend/index.html mein!")

new_call_jsx = r'''          {/* REAL HUMAN HANDS-FREE LIVE VOICE CALL OVERLAY */}
          {liveCall && (
            <div className="fixed inset-0 z-50 bg-black/90 backdrop-blur-md flex items-center justify-center p-4">
              <div className="w-full max-w-2xl bg-[#0b1224] border border-emerald-500/40 rounded-3xl overflow-hidden shadow-2xl flex flex-col max-h-[92vh]">
                {/* Top Studio Call Bar */}
                <div className="px-5 py-3 bg-[#0f172a] border-b border-slate-800 flex flex-wrap items-center justify-between gap-2 text-xs">
                  <div className="flex items-center gap-2">
                    <span className={`w-2.5 h-2.5 rounded-full ${callPhase === "listening" ? "bg-amber-400 animate-ping" : callPhase === "speaking" ? "bg-emerald-400 animate-pulse" : callPhase === "thinking" ? "bg-indigo-400 animate-pulse" : "bg-slate-500"}`}></span>
                    <span className="font-bold text-white uppercase tracking-wide text-[11px]">
                      {callPhase === "listening" ? "Listening..." : callPhase === "thinking" ? "Thinking..." : callPhase === "speaking" ? "Speaking..." : "Live Studio Call"}
                    </span>
                    <span className="px-2 py-0.5 rounded-full bg-slate-900 font-mono text-emerald-400 text-[10px] font-bold">{fmtDur(callSeconds)}</span>
                    {callMeta.provider && (
                      <span className="px-2 py-0.5 rounded-full bg-indigo-600/20 text-indigo-300 text-[10px] font-bold uppercase">
                        {callMeta.provider}{callMeta.ms ? ` · ${(callMeta.ms / 1000).toFixed(1)}s` : ""}
                      </span>
                    )}
                  </div>
                  <div className="flex items-center gap-2">
                    <select
                      value={selectedEmp}
                      onChange={e => switchCallEmployee(e.target.value)}
                      className="px-2.5 py-1 rounded-lg bg-slate-900 border border-slate-700 text-[11px] text-slate-200 outline-none"
                      title="Switch employee mid-call"
                    >
                      {employees.map(e => <option key={e.id} value={e.id}>Switch: {e.name}</option>)}
                    </select>
                    <button onClick={endCabinCall} className="px-2.5 py-1 rounded-lg bg-red-600 hover:bg-red-500 text-white text-[11px] font-bold">End</button>
                  </div>
                </div>

                {/* Middle Split: Character Stage + Live Call Feed */}
                <div className="p-5 grid grid-cols-1 md:grid-cols-5 gap-4 overflow-y-auto">
                  {/* Left: Animated Character */}
                  <div className="md:col-span-2 flex flex-col items-center text-center gap-2.5">
                    <div className={`w-full h-56 rounded-2xl overflow-hidden border-2 relative transition ${callPhase === "speaking" ? "border-emerald-400 shadow-lg shadow-emerald-500/25" : callPhase === "listening" ? "border-amber-400 shadow-lg shadow-amber-500/20" : "border-slate-700"}`}>
                      <FullBodyCharacter empId={selectedEmp} talking={callPhase === "speaking"} />
                      {(callPhase === "speaking" || callPhase === "listening") && (
                        <div className="absolute bottom-2.5 left-1/2 -translate-x-1/2 flex gap-1 items-end bg-black/75 px-3 py-1.5 rounded-full">
                          {[1,2,3,4,5,6].map(i => (
                            <div key={i} className={`w-1 rounded-full wave-bar ${callPhase === "listening" ? "bg-amber-400" : "bg-emerald-400"}`} style={{ animationDelay: `${i * 0.08}s` }}></div>
                          ))}
                        </div>
                      )}
                    </div>
                    <div>
                      <div className="text-base font-bold text-white">{emp.name}</div>
                      <div className="text-[11px] text-slate-400">{emp.designation}</div>
                    </div>
                    <div className="flex flex-wrap justify-center gap-1.5 text-[10px]">
                      <button
                        onClick={() => setHandsFree(h => !h)}
                        className={`px-2.5 py-1 rounded-full font-bold ${handsFree ? "bg-emerald-600/25 text-emerald-300 border border-emerald-500/40" : "bg-slate-800 text-slate-400"}`}
                      >{handsFree ? "Hands-Free: ON" : "Hands-Free: OFF"}</button>
                      <select
                        value={callSpeed}
                        onChange={e => setCallSpeed(parseFloat(e.target.value))}
                        className="px-2 py-1 rounded-full bg-slate-900 border border-slate-700 text-slate-200 outline-none"
                      >
                        <option value="0.9">0.9x</option>
                        <option value="1">1.0x</option>
                        <option value="1.15">1.15x</option>
                      </select>
                    </div>
                  </div>

                  {/* Right: Live Conversation Feed & Quick Actions */}
                  <div className="md:col-span-3 flex flex-col gap-2.5 min-h-[260px]">
                    <div className="flex-1 rounded-2xl bg-[#050814] border border-slate-800 p-3 space-y-2 overflow-y-auto max-h-56 text-xs">
                      {callHistory.map((item, i) => (
                        <div key={i} className={`p-2 rounded-xl ${item.who === "You" ? "bg-red-600/20 border border-red-500/30 text-rose-100 ml-6" : "bg-slate-900 border border-slate-800 text-slate-200 mr-4"}`}>
                          <div className="text-[10px] font-bold text-slate-400 mb-0.5">{item.who}</div>
                          <div className="leading-relaxed select-text">{item.text}</div>
                        </div>
                      ))}
                      {callHeard && (
                        <div className="p-2 rounded-xl bg-amber-500/15 border border-amber-500/40 text-amber-300 font-semibold ml-6">
                          Sun raha hoon: "{callHeard}"
                        </div>
                      )}
                      {callError && (
                        <div className="p-2.5 rounded-xl bg-red-600/15 border border-red-500/40 text-red-300 text-[11px] select-text">
                          {callError}
                        </div>
                      )}
                      <div ref={callLogEndRef} />
                    </div>

                    {/* 1-Tap Voice Quick Chips */}
                    <div className="flex flex-wrap gap-1.5">
                      {["YouTube trending batao", "Downloads folder dikhao", "Aaj ka plan batao", "Short mein batao"].map(q => (
                        <button key={q} onClick={() => handleCallUtterance(q)} className="px-2.5 py-1 rounded-full bg-slate-800 hover:bg-indigo-600 text-[10px] font-semibold text-slate-200 transition">
                          {q}
                        </button>
                      ))}
                    </div>

                    {/* Type inside call if mic is noisy */}
                    <div className="flex gap-1.5">
                      <input
                        value={callQuickInput}
                        onChange={e => setCallQuickInput(e.target.value)}
                        onKeyDown={e => e.key === "Enter" && handleCallUtterance(callQuickInput)}
                        placeholder="Ya yahan type karke poochhein..."
                        className="flex-1 px-3 py-2 rounded-xl bg-slate-900 border border-slate-700 focus:border-emerald-500 text-xs outline-none"
                      />
                      <button onClick={() => handleCallUtterance(callQuickInput)} className="px-3.5 py-2 rounded-xl bg-indigo-600 hover:bg-indigo-500 text-xs font-bold">Ask</button>
                    </div>
                  </div>
                </div>

                {/* Bottom Call Controller Bar */}
                <div className="px-5 py-3 bg-[#0f172a] border-t border-slate-800 flex flex-wrap items-center justify-between gap-2">
                  <div className="flex items-center gap-2">
                    <button
                      onClick={() => {
                        const next = !callMicMuted;
                        setCallMicMuted(next);
                        callMicMutedRef.current = next;
                        if (next && callPhase === "listening") { stopCallMedia(); setCallPhase("idle"); }
                      }}
                      className={`px-3 py-2 rounded-xl text-xs font-bold ${callMicMuted ? "bg-red-600 text-white" : "bg-slate-800 hover:bg-slate-700 text-slate-200"}`}
                    >{callMicMuted ? "Mic Muted" : "Mute Mic"}</button>
                    {callReply && (
                      <button onClick={() => speakInCall(callReply, emp.voice)} className="px-3 py-2 rounded-xl bg-slate-800 hover:bg-indigo-600 text-xs font-bold text-slate-200">
                        Replay
                      </button>
                    )}
                  </div>

                  <div className="flex items-center gap-2">
                    {callPhase === "listening" ? (
                      <button onClick={() => handleCallUtterance(callBufRef.current)} className="px-5 py-2 rounded-full bg-amber-500 hover:bg-amber-400 text-black text-xs font-bold">
                        Send Now
                      </button>
                    ) : (
                      <button onClick={interruptAndListen} className="px-5 py-2 rounded-full bg-emerald-600 hover:bg-emerald-500 text-white text-xs font-bold">
                        {callPhase === "speaking" ? "Interrupt & Bolein" : "Bolein"}
                      </button>
                    )}
                    <button onClick={endCabinCall} className="px-5 py-2 rounded-full bg-red-600 hover:bg-red-500 text-white text-xs font-bold">
                      End Call
                    </button>
                  </div>
                </div>
              </div>
            </div>
          )}

'''

html = html[:html.index(ov_start)] + new_call_jsx + html[html.index(ov_end):]
p.write_text(html, encoding="utf-8")
print("Live Voice Call Pro UI successfully updated!")
