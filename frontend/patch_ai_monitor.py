# -*- coding: utf-8 -*-
from pathlib import Path

p = Path("frontend/index.html")
html = p.read_text(encoding="utf-8")

modal_comp = r'''    // === AI_STATUS_MODAL_START ===
    function AiKeyMonitorModal({ aiStatus, onClose, onUpdated }) {
      const [primary, setPrimary] = useState(aiStatus?.primary_provider || "sensenova");
      const [snKey, setSnKey] = useState("");
      const [snUrl, setSnUrl] = useState(aiStatus?.sensenova_base_url || "https://api.sensenova.ai/v1");
      const [snModel, setSnModel] = useState(aiStatus?.sensenova_model || "SenseNova-6.9-Flash");
      const [testing, setTesting] = useState(false);
      const [testRes, setTestRes] = useState("");

      const saveConfig = async () => {
        const res = await fetch(`${API}/api/ai/config`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            primary_provider: primary,
            sensenova_api_key: snKey,
            sensenova_base_url: snUrl,
            sensenova_model: snModel
          })
        }).then(r => r.json());
        onUpdated(res);
        setSnKey("");
        setTestRes("Settings saved!");
      };

      const runTest = async () => {
        setTesting(true);
        setTestRes("Testing active API key...");
        try {
          const r = await fetch(`${API}/api/ai/test`, { method: "POST" }).then(x => x.json());
          if (r.status) onUpdated(r.status);
          setTestRes(r.ok ? `SUCCESS (${r.status?.last_used?.provider} · ${r.status?.last_used?.latency_ms}ms): ${r.reply}` : `FAIL: ${r.reply}`);
        } catch (e) {
          setTestRes("Test error: " + e.message);
        }
        setTesting(false);
      };

      const lu = aiStatus?.last_used || {};
      const keys = aiStatus?.keys || {};

      return (
        <div className="fixed inset-0 z-50 bg-black/85 backdrop-blur-sm flex items-center justify-center p-4">
          <div className="w-full max-w-lg bg-[#0b1224] border border-cyan-500/50 rounded-3xl overflow-hidden shadow-2xl">
            <div className="px-5 py-3.5 bg-[#0f172a] border-b border-slate-800 flex justify-between items-center">
              <div>
                <div className="font-bold text-sm text-white">Live API Key & AI Engine Monitor</div>
                <div className="text-[11px] text-slate-400">Abhi konsi API key aur model chal raha hai — yahin se switch ya test karein</div>
              </div>
              <button onClick={onClose} className="px-3 py-1 rounded-xl bg-slate-800 hover:bg-red-600 text-xs font-bold">Close</button>
            </div>

            <div className="p-5 space-y-4 text-xs">
              {/* Currently Active Telemetry */}
              <div className="p-3.5 rounded-2xl bg-[#050814] border border-emerald-500/30 space-y-1.5">
                <div className="flex justify-between items-center">
                  <span className="text-emerald-400 font-bold uppercase text-[10px]">● Currently Active Engine</span>
                  <span className="text-[10px] text-slate-400">{lu.updated_at || "Ready"} · {lu.latency_ms || 0}ms</span>
                </div>
                <div className="text-sm font-bold text-white uppercase">{lu.provider || primary} · <span className="text-cyan-300">{lu.model || snModel}</span></div>
                <div className="text-[11px] text-slate-300">Active Key: <code className="px-2 py-0.5 rounded bg-slate-900 text-amber-300 font-mono">{lu.key_mask || keys[primary] || "Not Set"}</code></div>
              </div>

              {/* Saved Keys Overview */}
              <div className="grid grid-cols-3 gap-2 text-[10px]">
                {[
                  ["sensenova", "SenseNova", keys.sensenova],
                  ["gemini", "Gemini", keys.gemini],
                  ["openai", "OpenAI", keys.openai]
                ].map(([k, lbl, mask]) => (
                  <button key={k} onClick={() => setPrimary(k)}
                    className={`p-2.5 rounded-xl border text-left transition ${primary === k ? "bg-cyan-600/20 border-cyan-400 text-white" : "bg-slate-900 border-slate-800 text-slate-400 hover:border-slate-600"}`}>
                    <div className="font-bold">{lbl} {primary === k ? "✓" : ""}</div>
                    <div className="font-mono text-[9px] mt-0.5 truncate text-amber-300">{mask || "Not Set"}</div>
                  </button>
                ))}
              </div>

              {/* SenseNova Quick Config */}
              <div className="space-y-2 pt-1 border-t border-slate-800">
                <div className="font-bold text-slate-300">SenseNova Settings (Optional Update)</div>
                <div className="grid grid-cols-2 gap-2">
                  <input value={snModel} onChange={e => setSnModel(e.target.value)} placeholder="Model (SenseNova-6.9-Flash)" className="px-3 py-2 rounded-xl bg-slate-900 border border-slate-700 outline-none" />
                  <input value={snUrl} onChange={e => setSnUrl(e.target.value)} placeholder="Base URL" className="px-3 py-2 rounded-xl bg-slate-900 border border-slate-700 outline-none" />
                </div>
                <input value={snKey} onChange={e => setSnKey(e.target.value)} placeholder="Nayi SenseNova API key daalein (optional)..." className="w-full px-3 py-2 rounded-xl bg-slate-900 border border-slate-700 outline-none font-mono" />
              </div>

              {testRes && (
                <div className="p-2.5 rounded-xl bg-slate-900 border border-slate-700 text-[11px] text-cyan-200 select-text">{testRes}</div>
              )}

              <div className="flex gap-2">
                <button onClick={saveConfig} className="flex-1 py-2 rounded-xl bg-emerald-600 hover:bg-emerald-500 text-white font-bold">Save & Apply</button>
                <button disabled={testing} onClick={runTest} className="flex-1 py-2 rounded-xl bg-indigo-600 hover:bg-indigo-500 text-white font-bold disabled:opacity-50">
                  {testing ? "Testing..." : "Test Live Key"}
                </button>
              </div>
            </div>
          </div>
        </div>
      );
    }
    // === AI_STATUS_MODAL_END ===
'''

if "// === AI_STATUS_MODAL_START ===" not in html:
    html = html.replace("    function App() {", modal_comp + "\n    function App() {", 1)

if "const [aiStatus, setAiStatus]" not in html:
    html = html.replace(
        "const [serverOnline, setServerOnline] = useState(true);",
        "const [serverOnline, setServerOnline] = useState(true);\n      const [aiStatus, setAiStatus] = useState(null);\n      const [showAiMonitor, setShowAiMonitor] = useState(false);",
        1
    )

if "fetch(`${API}/api/ai/status`)" not in html:
    html = html.replace(
        "setOverview(ov); setEmployees(em); setFiles(fl);",
        "setOverview(ov); setEmployees(em); setFiles(fl);\n          fetch(`${API}/api/ai/status`).then(r => r.json()).then(setAiStatus).catch(() => {});",
        1
    )

if "<AiKeyMonitorModal" not in html:
    html = html.replace(
        "{/* HR EMPLOYEE DIRECTORY MODAL */}",
        "{showAiMonitor && <AiKeyMonitorModal aiStatus={aiStatus} onClose={() => setShowAiMonitor(false)} onUpdated={setAiStatus} />}\n\n          {/* HR EMPLOYEE DIRECTORY MODAL */}",
        1
    )

# Add Live API Key Pill right inside the top header
badge_jsx = '''                <button
                  onClick={() => setShowAiMonitor(true)}
                  className="px-2.5 py-1.5 rounded-xl bg-cyan-600/20 border border-cyan-500/40 hover:bg-cyan-600/40 text-cyan-200 text-[11px] font-bold flex items-center gap-1.5 max-w-[260px]"
                  title="Click to switch or test API key"
                >
                  <span className="w-2 h-2 rounded-full bg-emerald-400 animate-pulse shrink-0"></span>
                  <span className="truncate uppercase">{aiStatus?.last_used?.provider || aiStatus?.primary_provider || "SENSENOVA"}</span>
                  <span className="text-amber-300 font-mono text-[10px] hidden xl:inline">{aiStatus?.last_used?.key_mask || ""}</span>
                </button>'''

if "setShowAiMonitor(true)" not in html:
    html = html.replace(
        '<button\n                  onClick={handleGlobalRefresh}',
        badge_jsx + '\n                <button\n                  onClick={handleGlobalRefresh}',
        1
    )

p.write_text(html, encoding="utf-8")
print("Frontend Top Bar mein Live API Key Monitor Badge + Switcher Modal jud gaya!")
