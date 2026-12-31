# -*- coding: utf-8 -*-
import re
from pathlib import Path

p = Path("frontend/index.html")
html = p.read_text(encoding="utf-8")

# 1. Replace FullBodyCharacter with upgraded clean corporate avatars (Fixes Neha's beard look)
avatar_start = "    function FullBodyCharacter({"
avatar_end = "    const ROLE_ALIASES = {"
if avatar_start not in html or avatar_end not in html:
    raise RuntimeError("FullBodyCharacter ya ROLE_ALIASES frontend/index.html mein nahi mila!")

new_avatar = r'''    function FullBodyCharacter({ empId, talking, size = "full" }) {
      const isFemale = FEMALE_IDS.includes(empId);
      const hasGlasses = ["NEON", "FINZO", "JARVIS", "ATLAS", "CYRUS", "ETHAN"].includes(empId);
      const st = CHAR_STYLE[empId] || { skin: "#dfa57f", hair: "#18181b", suit: "#1e3a8a", pants: "#0f172a", tie: "#ef4444", bg1: "#0f172a", bg2: "#1e293b" };
      const uid = `av_${empId}_${size}`;
      return (
        <svg viewBox="0 0 200 220" className={size === "small" ? "w-14 h-14 rounded-xl" : "w-full h-full char-enter"}>
          <defs>
            <linearGradient id={`${uid}_bg`} x1="0" y1="0" x2="1" y2="1">
              <stop offset="0%" stopColor={st.bg1} />
              <stop offset="100%" stopColor={st.bg2} />
            </linearGradient>
            <radialGradient id={`${uid}_glow`} cx="50%" cy="35%" r="55%">
              <stop offset="0%" stopColor={st.tie} stopOpacity="0.22" />
              <stop offset="100%" stopColor="#020617" stopOpacity="0" />
            </radialGradient>
          </defs>

          {/* Modern Studio Backdrop */}
          <rect width="200" height="220" fill={`url(#${uid}_bg)`} />
          <rect width="200" height="220" fill={`url(#${uid}_glow)`} />
          <circle cx="165" cy="34" r="32" fill={st.tie} opacity="0.08" />
          <circle cx="32" cy="170" r="38" fill="#38bdf8" opacity="0.06" />
          <rect x="0" y="184" width="200" height="36" fill="#020617" opacity="0.55" />
          <line x1="0" y1="184" x2="200" y2="184" stroke="#334155" strokeWidth="1" opacity="0.45" />
          <ellipse cx="100" cy="197" rx="34" ry="6" fill="#000" opacity="0.45" />

          <g className="char-body">
            {/* Legs & Formal Shoes */}
            <rect x="83" y="144" width="13" height="44" rx="6" fill={st.pants} />
            <rect x="104" y="144" width="13" height="44" rx="6" fill={st.pants} />
            <ellipse cx="88" cy="191" rx="9" ry="4.5" fill="#0f172a" stroke="#475569" strokeWidth="1" />
            <ellipse cx="112" cy="191" rx="9" ry="4.5" fill="#0f172a" stroke="#475569" strokeWidth="1" />

            {/* Left & Right Arms */}
            <g className={talking ? "arm-l-talk" : ""}>
              <path d="M 76 94 C 63 106, 59 123, 63 138" fill="none" stroke={st.suit} strokeWidth="12" strokeLinecap="round" />
              <circle cx="63" cy="141" r="6" fill={st.skin} />
            </g>
            <g className={talking ? "arm-r-talk" : ""}>
              <path d="M 124 94 C 137 106, 143 121, 140 135" fill="none" stroke={st.suit} strokeWidth="12" strokeLinecap="round" />
              <circle cx="140" cy="138" r="6" fill={st.skin} />
            </g>

            {/* Female Back Hair (flows behind shoulders, NEVER covers chin/neck) */}
            {isFemale && (
              <path d="M 68 46 C 64 78, 63 104, 72 114 L 84 106 L 84 74 L 116 74 L 116 106 L 128 114 C 137 104, 136 78, 132 46 C 128 18, 72 18, 68 46 Z" fill={st.hair} />
            )}

            {/* Tailored Blazer & Shirt */}
            <path d="M 74 90 C 74 83, 126 83, 126 90 L 122 147 L 78 147 Z" fill={st.suit} />
            <polygon points="89,85 111,85 100,117" fill="#f8fafc" />
            <polygon points="89,85 82,95 95,112" fill="#000" opacity="0.14" />
            <polygon points="111,85 118,95 105,112" fill="#000" opacity="0.14" />
            {!isFemale ? (
              <polygon points="97.5,89 102.5,89 103.5,111 100,118 96.5,111" fill={st.tie} />
            ) : (
              <path d="M 91 91 Q 100 100 109 91" fill="none" stroke={st.tie} strokeWidth="2.8" strokeLinecap="round" />
            )}

            {/* Neck (drawn cleanly over shirt & back hair) */}
            <rect x="93" y="72" width="14" height="16" rx="5" fill={st.skin} />
            <path d="M 93 77 Q 100 82 107 77" fill="none" stroke="#000" strokeOpacity="0.14" strokeWidth="2" />

            {/* Ears (+ subtle earrings for female) */}
            <circle cx="77" cy="56" r="4.5" fill={st.skin} />
            <circle cx="123" cy="56" r="4.5" fill={st.skin} />
            {isFemale && <circle cx="77" cy="61.5" r="2" fill="#fde047" />}
            {isFemale && <circle cx="123" cy="61.5" r="2" fill="#fde047" />}

            {/* Face */}
            <ellipse cx="100" cy="55" rx="22" ry="25" fill={st.skin} />

            {/* Top Hair & Styling */}
            {isFemale ? (
              <g>
                <path d="M 76 50 C 75 24, 125 24, 124 50 C 118 35, 106 32, 96 36 C 88 39, 81 44, 76 50 Z" fill={st.hair} />
                <path d="M 76 47 C 74 56, 75 68, 79 75 C 77 62, 78 52, 81 44 Z" fill={st.hair} />
                <path d="M 124 47 C 126 56, 125 68, 121 75 C 123 62, 122 52, 119 44 Z" fill={st.hair} />
              </g>
            ) : (
              <path d="M 77 48 C 76 22, 124 21, 123 48 C 117 36, 105 32, 92 35 C 85 37, 80 41, 77 48 Z" fill={st.hair} />
            )}

            {/* Eyebrows */}
            <path d="M 86 47 Q 91 45 96 47" fill="none" stroke={st.hair} strokeWidth="1.8" strokeLinecap="round" />
            <path d="M 104 47 Q 109 45 114 47" fill="none" stroke={st.hair} strokeWidth="1.8" strokeLinecap="round" />

            {/* Eyes */}
            <g className="eye-blink">
              <circle cx="91" cy="53" r="3" fill="#0f172a" />
              <circle cx="92" cy="52" r="0.9" fill="#fff" />
              <circle cx="109" cy="53" r="3" fill="#0f172a" />
              <circle cx="110" cy="52" r="0.9" fill="#fff" />
            </g>

            {/* Glasses for Tech/Finance/Research */}
            {hasGlasses && (
              <g fill="none" stroke="#e2e8f0" strokeWidth="1.4" opacity="0.9">
                <rect x="84" y="48.5" width="13.5" height="9" rx="2.5" />
                <rect x="102.5" y="48.5" width="13.5" height="9" rx="2.5" />
                <line x1="97.5" y1="53" x2="102.5" y2="53" />
              </g>
            )}

            {/* Subtle Blush for Female */}
            {isFemale && <ellipse cx="85" cy="60" rx="3.5" ry="2" fill="#f43f5e" opacity="0.18" />}
            {isFemale && <ellipse cx="115" cy="60" rx="3.5" ry="2" fill="#f43f5e" opacity="0.18" />}

            {/* Nose */}
            <path d="M 100 54 L 98.5 60.5 L 101.5 60.5" fill="none" stroke="#9a6b4c" strokeWidth="1.3" strokeLinecap="round" />

            {/* Mouth (Live Lip-Sync) */}
            {talking ? (
              <ellipse cx="100" cy="67.5" rx="6" ry="4.2" fill="#7f1d1d" className="mouth-talk" />
            ) : (
              <path d="M 93.5 66.5 Q 100 71.5 106.5 66.5" fill="none" stroke={isFemale ? "#be123c" : "#7c2d12"} strokeWidth="2" strokeLinecap="round" />
            )}
          </g>
        </svg>
      );
    }

'''

html = html[:html.index(avatar_start)] + new_avatar + html[html.index(avatar_end):]

# 2. Add AudioControllerModal + BoardroomProView right before function App()
pro_components = r'''    // === BOARDROOM_PRO_START ===
    function AudioControllerModal({
      onClose, employees, meeting, getEmp,
      masterVolume, setMasterVolume, mutedAll, setMutedAll,
      ceoMicMuted, setCeoMicMuted, mutedEmps, toggleMuteEmp,
      empVolumes, setEmpVolumes, stopVoice
    }) {
      const [testingMic, setTestingMic] = useState(false);
      const [micLevel, setMicLevel] = useState(0);
      const [micMsg, setMicMsg] = useState("");
      const micRef = useRef(null);

      useEffect(() => {
        return () => {
          if (micRef.current) {
            micRef.current.stream.getTracks().forEach(t => t.stop());
            try { micRef.current.ctx.close(); } catch {}
            cancelAnimationFrame(micRef.current.raf);
          }
        };
      }, []);

      const toggleMicTest = async () => {
        setMicMsg("");
        if (testingMic) {
          if (micRef.current) {
            micRef.current.stream.getTracks().forEach(t => t.stop());
            try { micRef.current.ctx.close(); } catch {}
            cancelAnimationFrame(micRef.current.raf);
            micRef.current = null;
          }
          setTestingMic(false);
          setMicLevel(0);
          return;
        }
        try {
          const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
          const ctx = new (window.AudioContext || window.webkitAudioContext)();
          const src = ctx.createMediaStreamSource(stream);
          const analyser = ctx.createAnalyser();
          analyser.fftSize = 256;
          src.connect(analyser);
          const data = new Uint8Array(analyser.frequencyBinCount);
          setTestingMic(true);
          const tick = () => {
            analyser.getByteFrequencyData(data);
            const avg = data.reduce((a, b) => a + b, 0) / data.length;
            setMicLevel(Math.min(100, Math.round(avg * 1.9)));
            const raf = requestAnimationFrame(tick);
            if (micRef.current) micRef.current.raf = raf;
          };
          micRef.current = { stream, ctx, raf: requestAnimationFrame(tick) };
        } catch {
          setMicMsg("Mic permission blocked hai!");
        }
      };

      const testSpeaker = () => {
        try {
          const ctx = new (window.AudioContext || window.webkitAudioContext)();
          const osc = ctx.createOscillator();
          const gain = ctx.createGain();
          osc.type = "sine";
          osc.frequency.setValueAtTime(580, ctx.currentTime);
          gain.gain.setValueAtTime(0.14 * masterVolume, ctx.currentTime);
          osc.connect(gain);
          gain.connect(ctx.destination);
          osc.start();
          setTimeout(() => { osc.stop(); ctx.close(); }, 300);
        } catch {}
      };

      const listIds = meeting?.participants?.length ? meeting.participants : ["ALEX", "NEON", "NOVA", "FINZO", "SOPHIA", "VISION"];

      return (
        <div className="fixed inset-0 z-50 bg-black/85 backdrop-blur-sm flex items-center justify-center p-4">
          <div className="w-full max-w-xl bg-[#0b1224] border border-indigo-500/40 rounded-3xl overflow-hidden flex flex-col max-h-[88vh] shadow-2xl">
            <div className="p-4 bg-[#0f172a] border-b border-slate-800 flex justify-between items-center">
              <div>
                <div className="font-bold text-sm text-white">Audio, Mic & Volume Controller</div>
                <div className="text-[11px] text-slate-400">Live mic level check, speaker test aur har employee ka alag audio control</div>
              </div>
              <button onClick={onClose} className="px-3 py-1.5 rounded-xl bg-slate-800 hover:bg-red-600 text-xs font-bold">Close</button>
            </div>

            <div className="p-5 space-y-4 overflow-y-auto text-xs">
              <div className="p-4 rounded-2xl bg-[#050814] border border-slate-800 space-y-3">
                <div className="flex flex-wrap justify-between items-center gap-2">
                  <span className="font-bold text-slate-200">Master Speaker Volume: <b className="text-emerald-400">{Math.round(masterVolume * 100)}%</b></span>
                  <div className="flex gap-2">
                    <button onClick={testSpeaker} className="px-3 py-1 rounded-lg bg-indigo-600 hover:bg-indigo-500 font-bold">Test Sound</button>
                    <button onClick={() => { setMutedAll(m => !m); stopVoice(); }} className={`px-3 py-1 rounded-lg font-bold ${mutedAll ? "bg-red-600 text-white" : "bg-slate-800 hover:bg-slate-700"}`}>
                      {mutedAll ? "All Muted" : "Mute All"}
                    </button>
                  </div>
                </div>
                <input type="range" min="0" max="1" step="0.05" value={mutedAll ? 0 : masterVolume}
                  onChange={e => { const v = parseFloat(e.target.value); setMasterVolume(v); if (v > 0 && mutedAll) setMutedAll(false); }}
                  className="w-full accent-red-600" />

                <div className="pt-3 border-t border-slate-800 space-y-2">
                  <div className="flex flex-wrap justify-between items-center gap-2">
                    <span className="font-bold text-slate-200">CEO Microphone Status & Live Check</span>
                    <div className="flex gap-2">
                      <button onClick={() => setCeoMicMuted(m => !m)} className={`px-3 py-1 rounded-lg font-bold ${ceoMicMuted ? "bg-red-600" : "bg-emerald-600"}`}>
                        {ceoMicMuted ? "CEO Mic Muted" : "CEO Mic Active"}
                      </button>
                      <button onClick={toggleMicTest} className={`px-3 py-1 rounded-lg font-bold ${testingMic ? "bg-amber-500 text-black" : "bg-slate-800 hover:bg-slate-700"}`}>
                        {testingMic ? "Stop Check" : "Test Mic"}
                      </button>
                    </div>
                  </div>
                  <div className="w-full h-3 rounded-full bg-slate-900 overflow-hidden border border-slate-800">
                    <div className="h-full bg-gradient-to-r from-emerald-500 via-amber-400 to-red-500 transition-all duration-75" style={{ width: `${micLevel}%` }}></div>
                  </div>
                  {micMsg && <div className="text-red-400 text-[11px]">{micMsg}</div>}
                </div>
              </div>

              <div className="space-y-2">
                <div className="flex justify-between items-center">
                  <span className="font-bold text-slate-300">Individual Employee Volume & Mute</span>
                  <button onClick={() => setEmpVolumes({})} className="text-[11px] text-indigo-400 hover:underline">Reset All 100%</button>
                </div>
                {listIds.map(id => {
                  const emp = getEmp(id);
                  const isM = !!mutedEmps[id] || mutedAll;
                  const v = empVolumes[id] !== undefined ? empVolumes[id] : 1.0;
                  return (
                    <div key={id} className="p-2.5 rounded-xl bg-[#0f172a] border border-slate-800 flex items-center gap-3">
                      <button onClick={() => toggleMuteEmp(id)} className={`px-2.5 py-1 rounded-lg font-bold ${isM ? "bg-red-600 text-white" : "bg-emerald-600/20 text-emerald-400"}`}>
                        {isM ? "Muted" : "On"}
                      </button>
                      <div className="w-32 truncate">
                        <div className="font-bold text-white truncate">{emp.name}</div>
                        <div className="text-[10px] text-slate-400 truncate">{emp.designation}</div>
                      </div>
                      <input type="range" min="0" max="1" step="0.05" value={isM ? 0 : v}
                        onChange={e => { const val = parseFloat(e.target.value); setEmpVolumes(p => ({ ...p, [id]: val })); if (val > 0 && mutedEmps[id]) toggleMuteEmp(id); }}
                        className="flex-1 accent-emerald-500" />
                      <span className="w-9 text-right font-mono text-slate-300">{isM ? "0%" : `${Math.round(v * 100)}%`}</span>
                    </div>
                  );
                })}
              </div>
            </div>
          </div>
        </div>
      );
    }

    function BoardroomProView({
      employees, getEmp, meeting, setMeeting, meetSeconds, fmtTime,
      mutedAll, setMutedAll, mutedEmps, toggleMuteEmp,
      ceoMicMuted, setCeoMicMuted, masterVolume, empVolumes,
      setShowMixer, setShowHrDir, refresh
    }) {
      const [meetTitle, setMeetTitle] = useState("Gautam AI Corp — CEO Live Boardroom");
      const [agenda, setAgenda] = useState("Daily Strategy, YouTube & Product Review");
      const [meetMsg, setMeetMsg] = useState("");
      const [meetSpeaker, setMeetSpeaker] = useState("ALEX");
      const [activeTalker, setActiveTalker] = useState(null);
      const [bState, setBState] = useState("idle"); // idle | listening | thinking | speaking
      const [heardTxt, setHeardTxt] = useState("");
      const [errTxt, setErrTxt] = useState("");
      const [handsFree, setHandsFree] = useState(false);
      const [voiceSpeed, setVoiceSpeed] = useState(1.0);
      const [layoutMode, setLayoutMode] = useState("grid"); // grid | spotlight
      const [pinnedEmp, setPinnedEmp] = useState(null);
      const [camOn, setCamOn] = useState(false);
      const [screenOn, setScreenOn] = useState(false);
      const [floatingEmoji, setFloatingEmoji] = useState("");
      const [showTranscript, setShowTranscript] = useState(true);
      const [copiedIdx, setCopiedIdx] = useState(null);
      const [roundBusy, setRoundBusy] = useState(false);

      const audioRef = useRef(null);
      const recRef = useRef(null);
      const videoRef = useRef(null);
      const camStreamRef = useRef(null);
      const stopRef = useRef(false);
      const handsFreeRef = useRef(false);
      const silenceRef = useRef(null);
      const bufRef = useRef("");
      const txEndRef = useRef(null);

      useEffect(() => { handsFreeRef.current = handsFree; }, [handsFree]);
      useEffect(() => { txEndRef.current?.scrollIntoView({ behavior: "smooth" }); }, [meeting?.transcript]);
      useEffect(() => () => { stopAllAudio(); stopVideoStreams(); }, []);

      const shortName = (emp) => (emp?.name || "").split(" ")[0];
      const cleanSpeakerName = (sp) => {
        if (!sp) return "System";
        if (sp === "GAUTAM_CEO") return "Gautam Sir (CEO)";
        const found = employees.find(e => e.id === sp);
        return found ? found.name : sp;
      };

      const stopVideoStreams = () => {
        if (camStreamRef.current) {
          camStreamRef.current.getTracks().forEach(t => t.stop());
          camStreamRef.current = null;
        }
        setCamOn(false);
        setScreenOn(false);
      };

      const stopAllAudio = () => {
        stopRef.current = true;
        if (silenceRef.current) { clearTimeout(silenceRef.current); silenceRef.current = null; }
        if (audioRef.current) { try { audioRef.current.pause(); } catch {} audioRef.current = null; }
        if (recRef.current) { try { recRef.current.onend = null; recRef.current.stop(); } catch {} recRef.current = null; }
        setBState("idle");
        setActiveTalker(null);
      };

      const speakBoard = (text, voice, empId = null) => new Promise(async (resolve) => {
        if (stopRef.current || mutedAll || !text) return resolve();
        if (empId && mutedEmps[empId]) return resolve();
        const ev = empId && empVolumes[empId] !== undefined ? empVolumes[empId] : 1.0;
        const vol = Math.max(0, Math.min(1, masterVolume * ev));
        if (vol <= 0.01) return resolve();

        setBState("speaking");
        if (empId) setActiveTalker(empId);
        try {
          const fd = new FormData();
          fd.append("text", text);
          fd.append("voice", voice || "hi-IN-MadhurNeural");
          const blob = await fetch(`${API}/api/voice/tts`, { method: "POST", body: fd }).then(r => r.blob());
          if (stopRef.current) return resolve();
          const audio = new Audio(URL.createObjectURL(blob));
          audio.volume = vol;
          audio.playbackRate = voiceSpeed;
          audioRef.current = audio;
          audio.onended = () => {
            audioRef.current = null;
            setBState("idle");
            setActiveTalker(null);
            resolve();
          };
          audio.onerror = () => {
            audioRef.current = null;
            setBState("idle");
            setActiveTalker(null);
            resolve();
          };
          await audio.play();
        } catch {
          setBState("idle");
          setActiveTalker(null);
          resolve();
        }
      });

      const startBoardMic = async () => {
        if (ceoMicMuted) { setErrTxt("CEO Mic muted hai! Pehle unmute karein."); return; }
        setErrTxt("");
        stopAllAudio();
        stopRef.current = false;
        const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
        if (!SR) { setErrTxt("Mic sirf Chrome/Edge mein chalta hai."); return; }
        try {
          const s = await navigator.mediaDevices.getUserMedia({ audio: true });
          s.getTracks().forEach(t => t.stop());
        } catch {
          setErrTxt("Mic permission allow karein.");
          return;
        }
        const rec = new SR();
        rec.lang = "hi-IN";
        rec.continuous = true;
        rec.interimResults = true;
        bufRef.current = "";
        setHeardTxt("");
        setBState("listening");

        rec.onresult = (e) => {
          let full = "";
          for (let i = 0; i < e.results.length; i++) full += e.results[i][0].transcript + " ";
          const cleaned = full.trim();
          bufRef.current = cleaned;
          setHeardTxt(cleaned);
          if (silenceRef.current) clearTimeout(silenceRef.current);
          if (handsFreeRef.current && cleaned.length >= 2) {
            silenceRef.current = setTimeout(() => {
              const toSend = bufRef.current.trim();
              if (toSend) finishMicAndSend(toSend);
            }, 1850);
          }
        };
        rec.onerror = (e) => { if (e.error !== "no-speech") setErrTxt("Mic error: " + e.error); };
        rec.onend = () => { setBState(s => s === "listening" ? "idle" : s); };
        recRef.current = rec;
        rec.start();
      };

      const finishMicAndSend = (overrideTxt = null) => {
        if (silenceRef.current) { clearTimeout(silenceRef.current); silenceRef.current = null; }
        if (recRef.current) { try { recRef.current.onend = null; recRef.current.stop(); } catch {} recRef.current = null; }
        const finalMsg = (overrideTxt ?? bufRef.current ?? heardTxt ?? "").trim();
        bufRef.current = "";
        setHeardTxt("");
        setBState("idle");
        if (finalMsg) handleCommand(finalMsg);
      };

      // Spacebar shortcut inside active boardroom to interrupt & speak
      useEffect(() => {
        if (!meeting) return;
        const onKey = (ev) => {
          if (ev.code === "Space" && !["INPUT", "TEXTAREA", "SELECT"].includes(document.activeElement?.tagName)) {
            ev.preventDefault();
            if (bState === "listening") finishMicAndSend();
            else startBoardMic();
          }
        };
        window.addEventListener("keydown", onKey);
        return () => window.removeEventListener("keydown", onKey);
      }, [meeting, bState, ceoMicMuted]);

      const findEmployeeInText = (text) => {
        const low = text.toLowerCase();
        for (const [id, aliases] of Object.entries(ROLE_ALIASES)) {
          if (aliases.some(a => low.includes(a))) return getEmp(id);
        }
        return null;
      };

      const startMeeting = async () => {
        stopAllAudio();
        stopRef.current = false;
        const parts = ["ALEX", "NEON", "NOVA", "FINZO"];
        const res = await fetch(`${API}/api/meetings/start`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ title: meetTitle, participants: parts })
        }).then(r => r.json());
        setMeeting({
          ...res,
          transcript: [{ time: new Date().toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" }), speaker: "System", text: "Executive Boardroom live hai! Kisi par click karein ya Spacebar dabakar baat shuru karein." }]
        });
      };

      const summonEmployee = async (empId, ceoMsg = null) => {
        stopAllAudio();
        stopRef.current = false;
        const target = getEmp(empId);
        const arrived = FEMALE_IDS.includes(target.id) ? "aa gayi" : "aa gaya";
        const reply = `Ji Gautam Sir, main ${shortName(target)} ${arrived}! Bataiye kya hukm hai?`;
        const t = new Date().toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
        setMeeting(m => {
          if (!m) return m;
          const parts = m.participants.includes(target.id) ? m.participants : [...m.participants, target.id];
          const logs = ceoMsg
            ? [...m.transcript, { time: t, speaker: "Gautam Sir (CEO)", text: ceoMsg }, { time: t, speaker: target.name, text: reply }]
            : [...m.transcript, { time: t, speaker: target.name, text: reply }];
          return { ...m, participants: parts, transcript: logs };
        });
        setMeetSpeaker(target.id);
        await speakBoard(reply, target.voice, target.id);
        if (handsFreeRef.current && !stopRef.current) setTimeout(() => startBoardMic(), 250);
      };

      const summonAll = async (ceoMsg = "Sabko bulao") => {
        stopAllAudio();
        stopRef.current = false;
        const allHeads = ["ALEX", "NEON", "NOVA", "FINZO", "SOPHIA", "VISION", "LUCAS", "REX"];
        const reply = "Ji Gautam Sir, sabhi department heads abhi live boardroom mein aa gaye hain!";
        const t = new Date().toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
        setMeeting(m => m ? {
          ...m,
          participants: allHeads,
          transcript: [...m.transcript, { time: t, speaker: "Gautam Sir (CEO)", text: ceoMsg }, { time: t, speaker: "Arjun (MD)", text: reply }]
        } : null);
        setMeetSpeaker("ALEX");
        await speakBoard(reply, "hi-IN-MadhurNeural", "ALEX");
      };

      const removeFromRoom = (empId, ev) => {
        if (ev) ev.stopPropagation();
        if (!meeting) return;
        if (activeTalker === empId) stopAllAudio();
        if (pinnedEmp === empId) setPinnedEmp(null);
        setMeeting(m => m ? { ...m, participants: m.participants.filter(x => x !== empId) } : null);
      };

      const focusEmployee = async (empId) => {
        stopAllAudio();
        stopRef.current = false;
        setMeetSpeaker(empId);
        const emp = getEmp(empId);
        const ack = "Haan Yes Sir, boliye!";
        const t = new Date().toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
        setMeeting(m => m ? { ...m, transcript: [...m.transcript, { time: t, speaker: emp.name, text: ack }] } : null);
        await speakBoard(ack, emp.voice, empId);
        if (handsFreeRef.current && !stopRef.current) setTimeout(() => startBoardMic(), 250);
      };

      const askRoundtable = async () => {
        if (!meeting || roundBusy) return;
        const topic = meetMsg.trim() || `Boardroom update on: ${agenda}`;
        setMeetMsg("");
        setHeardTxt("");
        stopAllAudio();
        stopRef.current = false;
        setRoundBusy(true);
        const panel = meeting.participants.slice(0, 3);
        const t = new Date().toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
        setMeeting(m => m ? { ...m, transcript: [...m.transcript, { time: t, speaker: "Gautam Sir (CEO)", text: `[ROUNDTABLE] ${topic}` }] } : null);

        for (const pid of panel) {
          if (stopRef.current) break;
          setMeetSpeaker(pid);
          setBState("thinking");
          try {
            const emp = getEmp(pid);
            const res = await fetch(`${API}/api/chat/live`, {
              method: "POST",
              headers: { "Content-Type": "application/json" },
              body: JSON.stringify({ employee_id: pid, message: `[Boardroom Roundtable - 2 short crisp Hinglish lines]: ${topic}`, voice_mode: true })
            }).then(r => r.json());
            const reply = res.reply || "Ji Gautam Sir, sab track par hai.";
            const rt = new Date().toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
            setMeeting(m => m ? { ...m, transcript: [...m.transcript, { time: rt, speaker: emp.name, text: reply }] } : null);
            await speakBoard(reply, res.voice || emp.voice, pid);
          } catch {}
        }
        setRoundBusy(false);
        setBState("idle");
        refresh();
      };

      const handleCommand = async (customText) => {
        const msg = (customText ?? meetMsg).trim();
        if (!msg || !meeting) return;
        stopAllAudio();
        stopRef.current = false;
        setMeetMsg("");
        setHeardTxt("");
        const low = msg.toLowerCase();

        if (/(list|लिस्ट|kitne|कितने|hire|हायर|salary|सैलरी|directory)/.test(low)) setShowHrDir(true);
        if (/(sab\s*ko|सब\s*को|sabhi|सभी|all)/.test(low) && /(bulao|बुलाओ|call|join|lao|लाओ)/.test(low)) {
          await summonAll(msg);
          return;
        }
        if (/(bulao|बुलाओ|call |lao|लाओ|join)/.test(low)) {
          const target = findEmployeeInText(msg);
          if (target) { await summonEmployee(target.id, msg); return; }
        }
        if (/(bahar|बाहर|bhejo|भेजो|hatao|हटाओ|remove)/.test(low)) {
          const target = findEmployeeInText(msg);
          if (target && meeting.participants.includes(target.id)) {
            removeFromRoom(target.id);
            const reply = `Thik hai Gautam Sir, main desk par ja ${FEMALE_IDS.includes(target.id) ? "rahi" : "raha"} hoon.`;
            await speakBoard(reply, target.voice, target.id);
            return;
          }
        }

        const named = findEmployeeInText(msg);
        const speakerId = named ? named.id : meetSpeaker;
        if (named && !meeting.participants.includes(named.id)) {
          setMeeting(m => m ? { ...m, participants: [...m.participants, named.id] } : null);
        }
        setMeetSpeaker(speakerId);
        setBState("thinking");

        const t = new Date().toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
        setMeeting(m => m ? { ...m, transcript: [...m.transcript, { time: t, speaker: "Gautam Sir (CEO)", text: msg }] } : null);

        try {
          const emp = getEmp(speakerId);
          const res = await fetch(`${API}/api/chat/live`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
              employee_id: speakerId,
              message: `[Live Boardroom Meeting | Monthly Company Budget is strictly ₹1,000 INR]: ${msg}`,
              voice_mode: true
            })
          }).then(r => r.json());
          const reply = res.reply || "Ji Gautam Sir, samajh gaya.";
          const rt = new Date().toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
          setMeeting(m => m ? { ...m, transcript: [...m.transcript, { time: rt, speaker: emp.name, text: reply, empId: speakerId, voice: res.voice || emp.voice }] } : null);
          refresh();
          await speakBoard(reply, res.voice || emp.voice, speakerId);
          if (handsFreeRef.current && !stopRef.current) setTimeout(() => startBoardMic(), 250);
        } catch (err) {
          setErrTxt("Reply error: " + err.message);
          setBState("idle");
        }
      };

      const toggleCam = async () => {
        if (camOn) { stopVideoStreams(); return; }
        stopVideoStreams();
        try {
          const s = await navigator.mediaDevices.getUserMedia({ video: true });
          camStreamRef.current = s;
          setCamOn(true);
          setTimeout(() => { if (videoRef.current) videoRef.current.srcObject = s; }, 80);
        } catch { setErrTxt("Camera permission nahi mili."); }
      };

      const toggleScreen = async () => {
        if (screenOn) { stopVideoStreams(); return; }
        stopVideoStreams();
        try {
          const s = await navigator.mediaDevices.getDisplayMedia({ video: true });
          camStreamRef.current = s;
          setScreenOn(true);
          s.getVideoTracks()[0].onended = () => stopVideoStreams();
          setTimeout(() => { if (videoRef.current) videoRef.current.srcObject = s; }, 80);
        } catch { setErrTxt("Screen share cancel ho gaya."); }
      };

      const fireReaction = (em) => {
        setFloatingEmoji(em);
        setTimeout(() => setFloatingEmoji(""), 1800);
      };

      const downloadNotes = () => {
        if (!meeting) return;
        const txt = `GAUTAM AI CORP — BOARDROOM MINUTES\nTitle: ${meetTitle}\nAgenda: ${agenda}\n\n` +
          meeting.transcript.map(x => `[${x.time}] ${cleanSpeakerName(x.speaker)}: ${x.text}`).join("\n\n");
        const a = document.createElement("a");
        a.href = URL.createObjectURL(new Blob([txt], { type: "text/plain;charset=utf-8" }));
        a.download = `Boardroom_Notes_${Date.now()}.txt`;
        a.click();
      };

      const clearTranscript = () => {
        setMeeting(m => m ? { ...m, transcript: [{ time: "Now", speaker: "System", text: "Transcript clear ho gaya." }] } : null);
      };

      const effectiveSpotlight = pinnedEmp || (layoutMode === "spotlight" ? (activeTalker || meetSpeaker) : null);

      if (!meeting) {
        return (
          <div className="flex-1 flex items-center justify-center p-6 bg-[#060a16]">
            <div className="max-w-lg w-full bg-[#0c1326] p-6 rounded-3xl border border-slate-800 shadow-2xl space-y-4 text-center">
              <div className="flex justify-center gap-3">
                {["ALEX", "NEON", "NOVA", "FINZO"].map(id => (
                  <div key={id} className="w-20 h-24 rounded-2xl overflow-hidden border border-slate-700">
                    <FullBodyCharacter empId={id} talking={id === "ALEX"} />
                  </div>
                ))}
              </div>
              <div>
                <h2 className="font-bold text-xl text-white">Executive Video Boardroom Pro</h2>
                <p className="text-xs text-slate-400 mt-1">Hands-free live voice, screen share, roundtable opinion aur full audio controller</p>
              </div>
              <div className="space-y-2 text-left">
                <input value={meetTitle} onChange={e => setMeetTitle(e.target.value)} placeholder="Meeting Title" className="w-full px-3.5 py-2.5 rounded-xl bg-slate-900 border border-slate-700 text-xs outline-none focus:border-red-500" />
                <input value={agenda} onChange={e => setAgenda(e.target.value)} placeholder="Meeting Agenda" className="w-full px-3.5 py-2.5 rounded-xl bg-slate-900 border border-slate-700 text-xs outline-none focus:border-red-500" />
              </div>
              <button onClick={startMeeting} className="w-full py-3 rounded-xl bg-gradient-to-r from-red-600 to-rose-600 hover:from-red-500 hover:to-rose-500 font-bold text-sm shadow-lg shadow-red-600/25">
                Start Live Boardroom
              </button>
            </div>
          </div>
        );
      }

      const gridCols = meeting.participants.length + 1 <= 2 ? "grid-cols-2" : meeting.participants.length + 1 <= 6 ? "grid-cols-3" : "grid-cols-4";

      return (
        <div className="flex-1 flex flex-col overflow-hidden p-3 gap-2.5 bg-[#060a16] relative">
          {floatingEmoji && (
            <div className="fixed top-24 left-1/2 -translate-x-1/2 z-50 text-6xl animate-bounce pointer-events-none">{floatingEmoji}</div>
          )}

          {/* Top Room Info Bar */}
          <div className="px-3.5 py-2 rounded-2xl bg-[#0c1326] border border-slate-800 flex flex-wrap items-center justify-between gap-2 text-xs shrink-0">
            <div className="flex items-center gap-2.5 min-w-0">
              <span className="px-2 py-0.5 rounded-full bg-red-600/20 text-red-400 font-bold text-[10px] animate-pulse">● LIVE</span>
              <span className="font-bold text-white truncate">{meetTitle}</span>
              <span className="text-[11px] text-slate-400 hidden md:inline truncate">· {agenda}</span>
            </div>
            <div className="flex items-center gap-2">
              <span className="px-2 py-0.5 rounded-lg bg-slate-900 text-emerald-400 font-mono text-[11px]">{fmtTime(meetSeconds)}</span>
              <button onClick={() => { setPinnedEmp(null); setLayoutMode(m => m === "grid" ? "spotlight" : "grid"); }}
                className="px-2.5 py-1 rounded-lg bg-slate-800 hover:bg-indigo-600 text-[11px] font-bold">
                {layoutMode === "grid" ? "Spotlight View" : "Grid View"}
              </button>
              <button onClick={() => setShowTranscript(v => !v)}
                className={`px-2.5 py-1 rounded-lg text-[11px] font-bold ${showTranscript ? "bg-indigo-600 text-white" : "bg-slate-800 text-slate-300"}`}>
                Transcript
              </button>
            </div>
          </div>

          {/* Center Stage + Transcript */}
          <div className="flex-1 flex gap-3 overflow-hidden min-h-0">
            <div className="flex-1 flex flex-col gap-2 overflow-hidden min-w-0">
              {/* Video Tiles Grid or Spotlight */}
              <div className={`grid ${effectiveSpotlight ? "grid-cols-1" : gridCols} gap-3 flex-1 overflow-y-auto pr-0.5`}>
                {/* CEO Tile */}
                {!effectiveSpotlight && (
                  <div className={`relative rounded-2xl bg-gradient-to-br from-[#0e1730] to-[#080d1d] border-2 flex items-center justify-center overflow-hidden min-h-[195px] ${bState === "listening" ? "border-amber-400 shadow-lg shadow-amber-500/20" : "border-indigo-500/60"}`}>
                    {(camOn || screenOn) ? (
                      <video ref={videoRef} autoPlay muted className="w-full h-full object-cover" />
                    ) : (
                      <div className="text-center space-y-2">
                        <div className="w-20 h-20 mx-auto rounded-full bg-gradient-to-br from-indigo-500 to-violet-600 flex items-center justify-center text-2xl font-black shadow-lg">GP</div>
                        <div className="text-[11px] text-slate-400">{bState === "listening" ? "Listening..." : "CEO Desk Ready"}</div>
                      </div>
                    )}
                    <button onClick={() => setCeoMicMuted(m => !m)}
                      className={`absolute top-2.5 right-2.5 px-2.5 py-1 rounded-lg text-[10px] font-bold ${ceoMicMuted ? "bg-red-600 text-white" : "bg-black/70 text-emerald-400"}`}>
                      {ceoMicMuted ? "Mic Muted" : "Mic On"}
                    </button>
                    <div className="absolute bottom-2.5 left-2.5 px-2.5 py-1 rounded-lg bg-black/75 backdrop-blur text-[11px] font-bold text-white">
                      Gautam Sir (CEO) {screenOn && <span className="text-emerald-400">· Sharing</span>}
                    </div>
                  </div>
                )}

                {/* Employee Video Tiles */}
                {meeting.participants.filter(p => !effectiveSpotlight || effectiveSpotlight === p).map(p => {
                  const emp = getEmp(p);
                  const talking = activeTalker === p && bState === "speaking";
                  const isSelected = meetSpeaker === p;
                  const isMuted = !!mutedEmps[p] || mutedAll;
                  return (
                    <div key={p} onClick={() => focusEmployee(p)}
                      className={`group relative rounded-2xl overflow-hidden border-2 cursor-pointer min-h-[195px] transition ${talking ? "border-emerald-400 shadow-lg shadow-emerald-500/25" : isSelected ? "border-red-500" : "border-slate-800 hover:border-slate-600"}`}>
                      <FullBodyCharacter empId={p} talking={talking} />

                      {/* Top Right Tile Actions */}
                      <div className="absolute top-2.5 right-2.5 flex gap-1">
                        <button onClick={(e) => toggleMuteEmp(p, e)} title="Mute/Unmute"
                          className={`px-2 py-1 rounded-lg text-[10px] font-bold ${isMuted ? "bg-red-600 text-white" : "bg-black/70 hover:bg-slate-700 text-slate-200"}`}>
                          {isMuted ? "Mute" : "Audio"}
                        </button>
                        <button onClick={(e) => { e.stopPropagation(); setPinnedEmp(pinnedEmp === p ? null : p); }} title="Spotlight"
                          className={`px-2 py-1 rounded-lg text-[10px] font-bold ${pinnedEmp === p ? "bg-indigo-600 text-white" : "bg-black/70 hover:bg-slate-700 text-slate-200"}`}>
                          {pinnedEmp === p ? "Unpin" : "Pin"}
                        </button>
                        <button onClick={(e) => removeFromRoom(p, e)} title="Send back to desk"
                          className="px-2 py-1 rounded-lg text-[10px] font-bold bg-black/70 hover:bg-red-600 text-slate-300 hover:text-white opacity-80 group-hover:opacity-100">
                          x
                        </button>
                      </div>

                      {/* Speaking Wave */}
                      {talking && (
                        <div className="absolute top-2.5 left-2.5 flex gap-0.5 items-end bg-black/75 px-2.5 py-1.5 rounded-full">
                          {[1,2,3,4].map(i => <div key={i} className="w-1 bg-emerald-400 rounded-full wave-bar" style={{ animationDelay: `${i * 0.1}s` }}></div>)}
                        </div>
                      )}

                      {/* Bottom Nameplate with Role */}
                      <div className="absolute bottom-2.5 left-2.5 right-2.5 flex items-center justify-between gap-2">
                        <div className="px-2.5 py-1 rounded-xl bg-black/75 backdrop-blur min-w-0">
                          <div className="text-[11px] font-bold text-white truncate">{emp.name} {isMuted && <span className="text-red-400">(Muted)</span>}</div>
                          <div className="text-[9px] text-slate-300 truncate">{emp.designation}</div>
                        </div>
                        {isSelected && <span className="px-2 py-0.5 rounded-full bg-red-600 text-[9px] font-bold text-white shrink-0">Active</span>}
                      </div>
                    </div>
                  );
                })}
              </div>

              {/* Live Heard / Error Banner */}
              {(heardTxt || errTxt || bState === "thinking") && (
                <div className="px-3.5 py-1.5 rounded-xl bg-[#0e1529] border border-slate-800 flex items-center justify-between gap-2 text-xs shrink-0">
                  {heardTxt && <span className="text-amber-300 font-semibold truncate">Sun raha hoon: "{heardTxt}"</span>}
                  {bState === "thinking" && !heardTxt && <span className="text-indigo-300 font-semibold">{getEmp(meetSpeaker).name.split(" ")[0]} reply taiyar kar raha hai...</span>}
                  {errTxt && <span className="text-red-400 font-semibold">{errTxt}</span>}
                  {bState === "listening" && (
                    <button onClick={() => finishMicAndSend()} className="ml-auto px-2.5 py-0.5 rounded-lg bg-amber-500 text-black text-[10px] font-bold shrink-0">Send Now</button>
                  )}
                </div>
              )}

              {/* PRO FLOATING CONTROLLER DOCK */}
              <div className="p-2.5 rounded-2xl bg-[#0c1326] border border-slate-800 space-y-2 shrink-0">
                {/* Row 1: Team Summon, Roundtable, Reactions & Speed */}
                <div className="flex items-center gap-1.5 flex-wrap text-[11px]">
                  <button onClick={() => summonAll("Sabko bulao")} className="px-2.5 py-1 rounded-lg bg-red-600/90 hover:bg-red-600 font-bold text-white">Sabko Bulao</button>
                  <button onClick={() => summonEmployee("SOPHIA", "HR ko bulao")} className="px-2.5 py-1 rounded-lg bg-slate-800 hover:bg-slate-700 font-semibold">HR (Priya)</button>
                  <button disabled={roundBusy} onClick={askRoundtable} className="px-2.5 py-1 rounded-lg bg-amber-500 hover:bg-amber-400 text-black font-bold disabled:opacity-50">
                    {roundBusy ? "Roundtable..." : "Sabki Rai Lo"}
                  </button>
                  <button onClick={() => setShowHrDir(true)} className="px-2.5 py-1 rounded-lg bg-purple-600/80 hover:bg-purple-600 font-bold">HR List</button>
                  <select onChange={e => { if (e.target.value) { summonEmployee(e.target.value); e.target.value = ""; } }}
                    className="px-2.5 py-1 rounded-lg bg-slate-900 border border-slate-700 text-[11px] outline-none">
                    <option value="">+ Add Employee...</option>
                    {employees.map(e => <option key={e.id} value={e.id}>{e.name} ({e.designation})</option>)}
                  </select>

                  <div className="ml-auto flex items-center gap-1">
                    {["👏", "👍", "🔥", "💡"].map(em => (
                      <button key={em} onClick={() => fireReaction(em)} className="px-2 py-0.5 rounded-lg bg-slate-800 hover:bg-slate-700 text-xs">{em}</button>
                    ))}
                    <select value={voiceSpeed} onChange={e => setVoiceSpeed(parseFloat(e.target.value))}
                      className="px-2 py-1 rounded-lg bg-slate-900 border border-slate-700 text-[10px] outline-none" title="Voice Speed">
                      <option value="0.9">0.9x</option>
                      <option value="1">1.0x</option>
                      <option value="1.15">1.15x</option>
                    </select>
                  </div>
                </div>

                {/* Row 2: Main Meeting Controller Bar */}
                <div className="flex flex-wrap items-center gap-1.5">
                  {bState === "listening" ? (
                    <button onClick={() => finishMicAndSend()} className="px-3.5 py-2 rounded-xl bg-amber-500 hover:bg-amber-400 text-black text-xs font-bold animate-pulse">
                      Done - Send
                    </button>
                  ) : (
                    <button onClick={startBoardMic} className={`px-3.5 py-2 rounded-xl text-xs font-bold ${ceoMicMuted ? "bg-red-900 text-red-300" : "bg-emerald-600 hover:bg-emerald-500 text-white"}`}>
                      {bState === "speaking" ? "Interrupt" : ceoMicMuted ? "Muted" : "Bolein"}
                    </button>
                  )}

                  <button onClick={() => setHandsFree(h => !h)}
                    className={`px-2.5 py-2 rounded-xl text-[11px] font-bold ${handsFree ? "bg-emerald-600/25 border border-emerald-500/50 text-emerald-300" : "bg-slate-800 text-slate-300 hover:bg-slate-700"}`}>
                    {handsFree ? "Hands-Free: ON" : "Hands-Free: OFF"}
                  </button>
                  <button onClick={() => setCeoMicMuted(m => !m)} className={`px-2.5 py-2 rounded-xl text-[11px] font-bold ${ceoMicMuted ? "bg-red-600 text-white" : "bg-slate-800 hover:bg-slate-700"}`}>
                    {ceoMicMuted ? "Unmute Mic" : "Mute Mic"}
                  </button>
                  <button onClick={toggleCam} className={`px-2.5 py-2 rounded-xl text-[11px] font-bold ${camOn ? "bg-indigo-600 text-white" : "bg-slate-800 hover:bg-slate-700"}`}>
                    {camOn ? "Cam On" : "Cam"}
                  </button>
                  <button onClick={toggleScreen} className={`px-2.5 py-2 rounded-xl text-[11px] font-bold ${screenOn ? "bg-emerald-600 text-white" : "bg-slate-800 hover:bg-slate-700"}`}>
                    {screenOn ? "Stop Share" : "Share"}
                  </button>
                  <button onClick={() => setShowMixer(true)} className="px-2.5 py-2 rounded-xl bg-indigo-600/25 border border-indigo-500/40 text-indigo-300 hover:bg-indigo-600 hover:text-white text-[11px] font-bold">
                    Mixer
                  </button>
                  <button onClick={stopAllAudio} className="px-2.5 py-2 rounded-xl bg-slate-800 hover:bg-red-600 text-red-300 hover:text-white text-[11px] font-bold">
                    Stop
                  </button>

                  <input
                    value={meetMsg}
                    onChange={e => setMeetMsg(e.target.value)}
                    onKeyDown={e => e.key === "Enter" && handleCommand()}
                    placeholder={`Ask ${getEmp(meetSpeaker).name.split(" ")[0]} ya command dein (Space = Bolna)...`}
                    className="flex-1 min-w-[160px] px-3 py-2 rounded-xl bg-slate-900 border border-slate-700 focus:border-red-500 text-xs outline-none"
                  />
                  <button onClick={() => handleCommand()} className="px-4 py-2 rounded-xl bg-indigo-600 hover:bg-indigo-500 text-xs font-bold">Send</button>
                  <button onClick={() => { stopAllAudio(); stopVideoStreams(); setPinnedEmp(null); setMeeting(null); }}
                    className="px-3.5 py-2 rounded-xl bg-red-600 hover:bg-red-500 text-xs font-bold">Leave</button>
                </div>
              </div>
            </div>

            {/* Upgraded Live Transcript Sidebar */}
            {showTranscript && (
              <div className="w-76 max-w-[300px] bg-[#0a0f1f] border border-slate-800 rounded-2xl p-3.5 flex flex-col shrink-0">
                <div className="flex justify-between items-center pb-2 mb-2 border-b border-slate-800">
                  <span className="font-bold text-xs text-white">Live Transcript</span>
                  <div className="flex gap-1.5">
                    <button onClick={downloadNotes} className="px-2 py-0.5 rounded bg-slate-800 hover:bg-indigo-600 text-[10px] font-bold">Save</button>
                    <button onClick={clearTranscript} className="px-2 py-0.5 rounded bg-slate-800 hover:bg-red-600 text-[10px] font-bold">Clear</button>
                  </div>
                </div>
                <div className="flex-1 overflow-y-auto space-y-2 text-xs pr-0.5">
                  {meeting.transcript.map((t, i) => {
                    const spName = cleanSpeakerName(t.speaker);
                    const isCeo = spName.includes("Gautam");
                    return (
                      <div key={i} className={`p-2.5 rounded-xl border text-[11px] space-y-1 ${isCeo ? "bg-red-600/15 border-red-500/30" : "bg-slate-900/90 border-slate-800"}`}>
                        <div className="flex justify-between items-center text-[10px]">
                          <b className={isCeo ? "text-red-400" : "text-indigo-300"}>{spName}</b>
                          <span className="text-slate-500">{t.time}</span>
                        </div>
                        <div className="text-slate-200 leading-relaxed select-text">{t.text}</div>
                        <div className="flex gap-2 pt-0.5 text-[10px] text-slate-400">
                          {!isCeo && t.speaker !== "System" && (
                            <button onClick={() => speakBoard(t.text, t.voice || "hi-IN-MadhurNeural", t.empId || null)} className="hover:text-emerald-400 font-semibold">Play</button>
                          )}
                          <button onClick={() => { navigator.clipboard?.writeText(t.text); setCopiedIdx(i); setTimeout(() => setCopiedIdx(null), 1200); }} className="hover:text-white font-semibold">
                            {copiedIdx === i ? "Copied" : "Copy"}
                          </button>
                        </div>
                      </div>
                    );
                  })}
                  <div ref={txEndRef} />
                </div>
              </div>
            )}
          </div>
        </div>
      );
    }
    // === BOARDROOM_PRO_END ===
'''

if "// === BOARDROOM_PRO_START ===" in html and "// === BOARDROOM_PRO_END ===" in html:
    html = re.sub(r'// === BOARDROOM_PRO_START ===[\s\S]*?// === BOARDROOM_PRO_END ===', pro_components.strip(), html, count=1)
elif "    function App() {" in html:
    html = html.replace("    function App() {", pro_components + "\n    function App() {", 1)
else:
    raise RuntimeError("function App() nahi mila!")

# 3. Fix stuck liveHeard in top header (only display while actively listening)
html = html.replace(
    '{liveHeard && <span className="text-amber-400 font-bold truncate max-w-xs">🎤 "{liveHeard}"</span>}',
    '{voiceState === "listening" && liveHeard && <span className="text-amber-400 font-bold truncate max-w-xs">"{liveHeard}"</span>}'
)

# 4. Replace Audio Mixer Modal in App() with upgraded AudioControllerModal
mixer_pat = re.compile(r'\{\/\* AUDIO MIXER MODAL \*\/\}[\s\S]*?(?=\{\/\* Sidebar \*\/\})')
new_mixer_call = '''{/* AUDIO MIXER MODAL */}
          {showMixer && (
            <AudioControllerModal
              onClose={() => setShowMixer(false)}
              employees={employees}
              meeting={meeting}
              getEmp={getEmp}
              masterVolume={masterVolume}
              setMasterVolume={setMasterVolume}
              mutedAll={mutedAll}
              setMutedAll={setMutedAll}
              ceoMicMuted={ceoMicMuted}
              setCeoMicMuted={setCeoMicMuted}
              mutedEmps={mutedEmps}
              toggleMuteEmp={toggleMuteEmp}
              empVolumes={empVolumes}
              setEmpVolumes={setEmpVolumes}
              stopVoice={stopVoice}
            />
          )}

          '''
if mixer_pat.search(html):
    html = mixer_pat.sub(new_mixer_call, html, count=1)

# 5. Replace Boardroom tab in App() with BoardroomProView
meet_pat = re.compile(r'\{tab === "meeting" && \([\s\S]*?(?=\{tab === "office" &&)')
new_meet_call = '''{tab === "meeting" && (
              <BoardroomProView
                employees={employees}
                getEmp={getEmp}
                meeting={meeting}
                setMeeting={setMeeting}
                meetSeconds={meetSeconds}
                fmtTime={fmtTime}
                mutedAll={mutedAll}
                setMutedAll={setMutedAll}
                mutedEmps={mutedEmps}
                toggleMuteEmp={toggleMuteEmp}
                ceoMicMuted={ceoMicMuted}
                setCeoMicMuted={setCeoMicMuted}
                masterVolume={masterVolume}
                empVolumes={empVolumes}
                setShowMixer={setShowMixer}
                setShowHrDir={setShowHrDir}
                refresh={refresh}
              />
            )}

            '''
if not meet_pat.search(html):
    raise RuntimeError("meeting tab block match nahi hua!")
html = meet_pat.sub(new_meet_call, html, count=1)

p.write_text(html, encoding="utf-8")
print("Video Boardroom Pro, Avatars & Audio Controller successfully updated!")
