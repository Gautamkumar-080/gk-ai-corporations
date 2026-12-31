# -*- coding: utf-8 -*-
import re, py_compile
from pathlib import Path

# Mount natural_voice_router in backend/main.py
mp = Path("backend/main.py")
mcode = mp.read_text(encoding="utf-8-sig").replace("\ufeff", "")
if "natural_voice_router" not in mcode:
    mcode += "\nimport natural_voice_router as _nvr\napp.include_router(_nvr.router)\n"
mp.write_text(mcode, encoding="utf-8")

py_compile.compile("backend/natural_voice_router.py", doraise=True)
py_compile.compile("backend/main.py", doraise=True)

# Add Teamily-style Floating Live Call Bar with Real-Time Voice Interruption (Barge-In) to frontend/index.html
idx = Path("frontend/index.html")
html = idx.read_text(encoding="utf-8-sig")

call_bar_comp = r'''    // === TEAMILY_VOICE_CALL_START ===
    function RealHumanCallModal({ employees, onClose }) {
      const [empId, setEmpId] = useState(employees?.[0]?.id || "ALEX");
      const [active, setActive] = useState(false);
      const [status, setStatus] = useState("कॉल शुरू करने के लिए नीचे बटन दबाएं");
      const [seconds, setSeconds] = useState(0);
      const [muted, setMuted] = useState(false);
      const [vol, setVol] = useState(8);
      const [subtitle, setSubtitle] = useState("");
      const [history, setHistory] = useState([]);

      const audioRef = useRef(null);
      const recRef = useRef(null);
      const vadCtxRef = useRef(null);
      const vadRafRef = useRef(0);
      const activeRef = useRef(false);
      const mutedRef = useRef(false);
      const speakingRef = useRef(false);
      const empIdRef = useRef(empId);
      const histRef = useRef([]);

      useEffect(() => { empIdRef.current = empId; }, [empId]);
      useEffect(() => { mutedRef.current = muted; }, [muted]);
      useEffect(() => { histRef.current = history; }, [history]);

      useEffect(() => {
        if (!active) return;
        const iv = setInterval(() => setSeconds(s => s + 1), 1000);
        return () => clearInterval(iv);
      }, [active]);

      const fmtTime = (s) => `${Math.floor(s / 60)}:${String(s % 60).padStart(2, "0")}`;

      const stopAiAudio = () => {
        speakingRef.current = false;
        if (audioRef.current) {
          try { audioRef.current.pause(); audioRef.current.currentTime = 0; } catch {}
          audioRef.current = null;
        }
      };

      const cleanupAll = () => {
        activeRef.current = false;
        setActive(false);
        stopAiAudio();
        if (recRef.current) { try { recRef.current.onend = null; recRef.current.stop(); } catch {} recRef.current = null; }
        if (vadRafRef.current) { cancelAnimationFrame(vadRafRef.current); vadRafRef.current = 0; }
        if (vadCtxRef.current) { try { vadCtxRef.current.close(); } catch {} vadCtxRef.current = null; }
      };

      useEffect(() => () => cleanupAll(), []);

      // Continuous Mic Volume Monitor -> INSTANT BARGE-IN when user speaks ("बस बस" / "रुको")!
      const startBargeInMonitor = async () => {
        const stream = await navigator.mediaDevices.getUserMedia({
          audio: { echoCancellation: true, noiseSuppression: true, autoGainControl: true }
        });
        const ctx = new (window.AudioContext || window.webkitAudioContext)();
        const src = ctx.createMediaStreamSource(stream);
        const analyser = ctx.createAnalyser();
        analyser.fftSize = 512;
        src.connect(analyser);
        vadCtxRef.current = ctx;
        const dataArr = new Uint8Array(analyser.frequencyBinCount);
        let loudFrames = 0;

        const loop = () => {
          if (!activeRef.current) { stream.getTracks().forEach(t => t.stop()); return; }
          analyser.getByteFrequencyData(dataArr);
          let sum = 0;
          for (let i = 0; i < dataArr.length; i++) sum += dataArr[i];
          const avg = sum / dataArr.length;
          setVol(Math.min(100, Math.round(avg * 2.2)));

          // If user speaks loudly while AI is talking -> IMMEDIATE CUTOFF!
          if (speakingRef.current && !mutedRef.current && avg > 26) {
            loudFrames++;
            if (loudFrames >= 3) {
              stopAiAudio();
              setStatus("आप बोल रहे हैं... (सुन रहा हूँ)");
              loudFrames = 0;
            }
          } else {
            loudFrames = 0;
          }
          vadRafRef.current = requestAnimationFrame(loop);
        };
        loop();
      };

      const speakNatural = async (text, voiceName) => {
        stopAiAudio();
        if (!activeRef.current || !text) return;
        speakingRef.current = true;
        setStatus("बोल रहा है... (बीच में बोलकर रोक सकते हैं)");
        setSubtitle(text);
        try {
          const fd = new FormData();
          fd.append("text", text);
          fd.append("voice", voiceName || "hi-IN-SwaraNeural");
          fd.append("rate", "+5%");
          const blob = await fetch(`${API}/api/voice/natural-tts`, { method: "POST", body: fd }).then(r => r.blob());
          if (!activeRef.current || !speakingRef.current) return;
          const a = new Audio(URL.createObjectURL(blob));
          audioRef.current = a;
          a.onended = () => {
            speakingRef.current = false;
            audioRef.current = null;
            if (activeRef.current) setStatus("सुन रहा हूँ... बोलिए");
          };
          await a.play();
        } catch {
          speakingRef.current = false;
          if (activeRef.current) setStatus("सुन रहा हूँ... बोलिए");
        }
      };

      const askEmployee = async (spokenText) => {
        if (!spokenText || !activeRef.current) return;
        stopAiAudio();
        setStatus("सोच रहा है...");
        setSubtitle(`आप: "${spokenText}"`);
        try {
          const r = await fetch(`${API}/api/chat/live`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ employee_id: empIdRef.current, message: spokenText, voice_mode: true })
          }).then(x => x.json());
          const rep = r.reply || "जी, बताइए।";
          setHistory(p => [...p.slice(-6), { u: spokenText, a: rep }]);
          await speakNatural(rep, r.voice);
        } catch {
          setStatus("नेटवर्क दिक्कत — फिर से बोलें");
        }
      };

      const startCall = async () => {
        const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
        if (!SR) { setStatus("वॉइस कॉल Chrome/Edge में चलता है"); return; }
        activeRef.current = true;
        setActive(true);
        setSeconds(0);
        setStatus("कॉल कनेक्ट हो गई — बोलिए...");

        try { await startBargeInMonitor(); } catch { setStatus("माइक परमिशन अलाउ करें"); cleanupAll(); return; }

        const rec = new SR();
        rec.lang = "hi-IN";
        rec.continuous = true;
        rec.interimResults = true;
        let finalBuf = "";
        let silenceTimer = null;

        rec.onresult = (e) => {
          if (mutedRef.current || !activeRef.current) return;
          let interim = "";
          for (let i = e.resultIndex; i < e.results.length; i++) {
            const tr = e.results[i][0].transcript;
            if (e.results[i].isFinal) finalBuf += tr + " ";
            else interim += tr;
          }
          const combined = (finalBuf + interim).trim();
          if (combined.length >= 2) {
            if (speakingRef.current) stopAiAudio(); // Instant text-level barge-in too!
            setSubtitle(`आप: "${combined}"`);
            if (silenceTimer) clearTimeout(silenceTimer);
            silenceTimer = setTimeout(() => {
              const toSend = finalBuf.trim() || combined;
              finalBuf = "";
              if (toSend && activeRef.current) askEmployee(toSend);
            }, 1150);
          }
        };

        rec.onend = () => {
          if (activeRef.current) {
            try { rec.start(); } catch {}
          }
        };
        recRef.current = rec;
        rec.start();
      };

      const curEmp = employees?.find(e => e.id === empId) || { name: empId, designation: "AI Employee" };

      return (
        <div className="fixed inset-0 z-50 bg-black/75 backdrop-blur-sm flex items-center justify-center p-4">
          <div className="w-full max-w-md bg-[#0a1024] border border-emerald-500/50 rounded-3xl overflow-hidden shadow-2xl p-5 space-y-4 text-xs">
            <div className="flex justify-between items-center">
              <div>
                <div className="font-bold text-sm text-white">📞 Real-Time Human Voice Call</div>
                <div className="text-[11px] text-emerald-400">{active ? `कॉल चल रही है · ${fmtTime(seconds)}` : "बीच में 'बस बस' बोलकर कभी भी रोक सकते हैं"}</div>
              </div>
              <button onClick={() => { cleanupAll(); onClose(); }} className="px-2.5 py-1 rounded-xl bg-slate-800 hover:bg-red-600 font-bold">✕</button>
            </div>

            <select disabled={active} value={empId} onChange={e => setEmpId(e.target.value)}
              className="w-full px-3 py-2 rounded-xl bg-slate-900 border border-slate-700 text-white font-bold outline-none">
              {(employees || []).map(e => (
                <option key={e.id} value={e.id}>{e.name} — {e.designation}</option>
              ))}
            </select>

            {/* Teamily-style Live Green Waveform Pill */}
            <div className="p-4 rounded-2xl bg-[#050814] border border-slate-800 space-y-3">
              <div className="flex items-center justify-between gap-3">
                <div className="w-10 h-10 rounded-full bg-emerald-600 flex items-center justify-center text-white font-black text-sm shrink-0">
                  {curEmp.name.slice(0, 1)}
                </div>
                <div className="flex-1 h-2 rounded-full bg-slate-800 overflow-hidden">
                  <div className="h-full bg-emerald-400 transition-all duration-75" style={{ width: `${active ? Math.max(12, vol) : 0}%` }}></div>
                </div>
                <span className="font-mono text-slate-300 font-bold">{fmtTime(seconds)}</span>
              </div>
              <div className="text-center text-[11px] text-amber-300 font-semibold">{status}</div>
              {subtitle && <div className="p-2.5 rounded-xl bg-slate-900/90 text-slate-200 text-center leading-relaxed">{subtitle}</div>}
            </div>

            {/* Call Controls */}
            <div className="flex items-center justify-center gap-3">
              {!active ? (
                <button onClick={startCall} className="flex-1 py-2.5 rounded-2xl bg-emerald-600 hover:bg-emerald-500 text-white font-bold text-sm shadow-lg">
                  📞 कॉल शुरू करें
                </button>
              ) : (
                <>
                  <button onClick={() => setMuted(m => !m)} className={`px-4 py-2.5 rounded-2xl font-bold ${muted ? "bg-amber-500 text-black" : "bg-slate-800 text-white"}`}>
                    {muted ? "🔇 Unmute" : "🎤 Mute"}
                  </button>
                  <button onClick={stopAiAudio} className="px-4 py-2.5 rounded-2xl bg-indigo-600 hover:bg-indigo-500 text-white font-bold">
                    ✋ बस बस
                  </button>
                  <button onClick={cleanupAll} className="px-5 py-2.5 rounded-2xl bg-red-600 hover:bg-red-500 text-white font-bold">
                    ✕ काटें
                  </button>
                </>
              )}
            </div>
          </div>
        </div>
      );
    }
    // === TEAMILY_VOICE_CALL_END ===
'''

if "// === TEAMILY_VOICE_CALL_START ===" in html:
    html = re.sub(r'// === TEAMILY_VOICE_CALL_START ===[\s\S]*?// === TEAMILY_VOICE_CALL_END ===', call_bar_comp.strip(), html, count=1)
else:
    html = html.replace("    function App() {", call_bar_comp + "\n    function App() {", 1)

if "const [showLiveCall, setShowLiveCall]" not in html:
    html = html.replace(
        "const [showAiMonitor, setShowAiMonitor] = useState(false);",
        "const [showAiMonitor, setShowAiMonitor] = useState(false);\n      const [showLiveCall, setShowLiveCall] = useState(false);",
        1
    )

if "<RealHumanCallModal" not in html:
    html = html.replace(
        "{showAiMonitor && <AiKeyMonitorModal",
        "{showLiveCall && <RealHumanCallModal employees={employees} onClose={() => setShowLiveCall(false)} />}\n          {showAiMonitor && <AiKeyMonitorModal",
        1
    )

call_btn = '''                <button onClick={() => setShowLiveCall(true)} className="px-2.5 py-1.5 rounded-xl bg-emerald-600 hover:bg-emerald-500 text-white text-[11px] font-bold shadow" title="Teamily-style Live Human Voice Call">📞 Live Call</button>'''
if "setShowLiveCall(true)" not in html:
    html = html.replace(
        '<button onClick={() => setV2Drawer("briefing")}',
        call_btn + '\n                <button onClick={() => setV2Drawer("briefing")}',
        1
    )

# Also route existing voice TTS calls to /api/voice/natural-tts for smoother Hindi everywhere
html = html.replace("/api/voice/tts", "/api/voice/natural-tts")
idx.write_text(html, encoding="utf-8")

o3d = Path("frontend/office3d.html")
if o3d.exists():
    o3d.write_text(o3d.read_text(encoding="utf-8-sig").replace("/api/voice/tts", "/api/voice/natural-tts"), encoding="utf-8")

print("DONE! Teamily-style Live Voice Call + Instant Barge-In + Natural Hindi TTS installed!")