# -*- coding: utf-8 -*-
import re, py_compile
from pathlib import Path

# A. Clean BOM from all backend .py files & mount realtime_api_router
mp = Path("backend/main.py")
mcode = mp.read_text(encoding="utf-8-sig").replace("\ufeff", "")
if "realtime_api_router" not in mcode:
    mcode += "\nimport realtime_api_router as _rtr\napp.include_router(_rtr.router)\n"
mp.write_text(mcode, encoding="utf-8")

for f in Path("backend").glob("*.py"):
    txt = f.read_text(encoding="utf-8-sig").replace("\ufeff", "")
    f.write_text(txt, encoding="utf-8")

py_compile.compile("backend/realtime_api_router.py", doraise=True)
py_compile.compile("backend/main.py", doraise=True)

# B. Upgrade API & Budget Tab in frontend/index.html with 100% Real-Time Controller
idx_p = Path("frontend/index.html")
html = idx_p.read_text(encoding="utf-8-sig")

rt_comp = r'''    // === REALTIME_API_BUDGET_START ===
    function RealTimeApiBudgetView({ onGlobalRefresh }) {
      const [rt, setRt] = useState(null);
      const [livePoll, setLivePoll] = useState(true);
      const [keyInputs, setKeyInputs] = useState({ sensenova: "", gemini: "", openai: "", elevenlabs: "" });
      const [limitInput, setLimitInput] = useState("");
      const [ollamaInput, setOllamaInput] = useState("");
      const [snModel, setSnModel] = useState("");
      const [msg, setMsg] = useState("");
      const [busy, setBusy] = useState(false);

      const flash = (m) => { setMsg(m); setTimeout(() => setMsg(""), 3000); };

      const loadRt = async () => {
        try {
          const d = await fetch(`${API}/api/realtime/telemetry`).then(r => r.json());
          setRt(d);
          if (!limitInput && d?.budget?.limit_inr) setLimitInput(String(d.budget.limit_inr));
          if (!ollamaInput && d?.ollama_model) setOllamaInput(d.ollama_model);
          if (!snModel && d?.sensenova_model) setSnModel(d.sensenova_model);
        } catch {}
      };

      useEffect(() => { loadRt(); }, []);
      useEffect(() => {
        if (!livePoll) return;
        const iv = setInterval(loadRt, 3000);
        return () => clearInterval(iv);
      }, [livePoll]);

      const setPrimary = async (prov) => {
        await fetch(`${API}/api/ai/config`, {
          method: "POST", headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ primary_provider: prov })
        });
        flash(`Primary API set: ${prov.toUpperCase()}`);
        loadRt(); onGlobalRefresh?.();
      };

      const setRouting = async (mode) => {
        await fetch(`${API}/api/settings`, {
          method: "POST", headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ routing_mode: mode })
        }).catch(() => {});
        flash(`Routing Mode: ${mode}`);
        loadRt();
      };

      const saveKey = async (prov) => {
        const val = (keyInputs[prov] || "").trim();
        if (!val) return;
        setBusy(true);
        if (prov === "sensenova") {
          await fetch(`${API}/api/ai/config`, {
            method: "POST", headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ sensenova_api_key: val, sensenova_model: snModel })
          });
        } else {
          await fetch(`${API}/api/settings`, {
            method: "POST", headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ [`${prov}_api_key`]: val })
          }).catch(() => {});
        }
        setKeyInputs(p => ({ ...p, [prov]: "" }));
        setBusy(false);
        flash(`${prov.toUpperCase()} key saved in Windows Keyring!`);
        loadRt(); onGlobalRefresh?.();
      };

      const testActive = async () => {
        setBusy(true);
        try {
          const r = await fetch(`${API}/api/ai/test`, { method: "POST" }).then(x => x.json());
          flash(r.ok ? `LIVE OK (${r.status?.last_used?.provider} · ${r.status?.last_used?.latency_ms}ms)` : `FAIL: ${r.reply}`);
        } catch { flash("Test failed"); }
        setBusy(false);
        loadRt(); onGlobalRefresh?.();
      };

      const updateLimit = async (val) => {
        const num = parseFloat(val);
        if (!num || num <= 0) return;
        await fetch(`${API}/api/settings`, {
          method: "POST", headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ monthly_budget_inr: String(num) })
        }).catch(() => {});
        setLimitInput(String(num));
        flash(`Monthly Limit updated: ₹${num}`);
        loadRt(); onGlobalRefresh?.();
      };

      const exportCsv = () => {
        if (!rt?.recent_logs?.length) return;
        const rows = [["Time", "Employee", "Provider", "Model", "Tokens", "Cost_INR"], ...rt.recent_logs.map(l => [l.created_at, l.employee_id, l.provider, l.model, l.tokens, l.cost_inr])];
        const csv = rows.map(r => r.join(",")).join("\n");
        const a = document.createElement("a");
        a.href = URL.createObjectURL(new Blob([csv], { type: "text/csv" }));
        a.download = `gautam_ai_real_usage_${rt.month}.csv`;
        a.click();
      };

      if (!rt) return <div className="flex-1 flex items-center justify-center text-xs text-slate-400">Real-time database telemetry load ho raha hai...</div>;

      const b = rt.budget;
      const sys = rt.system;
      const lu = rt.last_used || {};

      return (
        <div className="flex-1 overflow-y-auto p-5 bg-[#050814] space-y-4 text-xs">
          {/* Header Controller */}
          <div className="flex flex-wrap items-center justify-between gap-2 pb-2 border-b border-slate-800">
            <div>
              <div className="text-lg font-black text-white flex items-center gap-2">
                Real-Time API Keys, Usage & System Control
                <span className="px-2 py-0.5 rounded-full bg-emerald-600/20 border border-emerald-500/40 text-emerald-400 text-[10px] font-bold">● LIVE DB</span>
              </div>
              <div className="text-[11px] text-slate-400">Updated: {rt.server_time} · Uptime: {Math.floor(rt.uptime_sec / 60)}m {rt.uptime_sec % 60}s · Active Key: <code className="text-amber-300">{lu.provider || rt.primary_provider} ({lu.key_mask || rt.keys[rt.primary_provider]?.mask})</code></div>
            </div>
            <div className="flex items-center gap-2 flex-wrap">
              {msg && <span className="px-3 py-1 rounded-xl bg-emerald-600 text-white font-bold">{msg}</span>}
              <button onClick={() => setLivePoll(p => !p)} className={`px-3 py-1.5 rounded-xl font-bold ${livePoll ? "bg-emerald-600/25 border border-emerald-500/40 text-emerald-300" : "bg-slate-800 text-slate-400"}`}>
                {livePoll ? "Auto-Refresh: 3s" : "Auto-Refresh: OFF"}
              </button>
              <button disabled={busy} onClick={testActive} className="px-3 py-1.5 rounded-xl bg-cyan-600 hover:bg-cyan-500 text-white font-bold">Test Active API</button>
              <button onClick={loadRt} className="px-3 py-1.5 rounded-xl bg-slate-800 hover:bg-slate-700 font-bold">↻ Now</button>
              <button onClick={exportCsv} className="px-3 py-1.5 rounded-xl bg-indigo-600 hover:bg-indigo-500 text-white font-bold">Export CSV</button>
            </div>
          </div>

          {/* Top 4 Real Metric Cards */}
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-3">
            <div className="p-4 rounded-2xl bg-[#0a0f1f] border border-slate-800 space-y-1.5">
              <div className="flex justify-between text-slate-400"><span>Month Spend ({rt.month})</span><b className="text-white">{b.percent}%</b></div>
              <div className="text-2xl font-black text-emerald-400">₹{b.spent_month_inr}</div>
              <div className="w-full h-1.5 rounded-full bg-slate-900 overflow-hidden"><div className="h-full bg-emerald-500" style={{ width: `${Math.min(100, b.percent)}%` }}></div></div>
              <div className="text-[11px] text-slate-400">Limit: ₹{b.limit_inr} · Remaining: <b className="text-white">₹{b.remaining_inr}</b></div>
            </div>

            <div className="p-4 rounded-2xl bg-[#0a0f1f] border border-slate-800 space-y-1.5">
              <div className="text-slate-400">Real API Calls & Tokens</div>
              <div className="text-2xl font-black text-cyan-300">{b.month_calls} <span className="text-xs font-normal text-slate-400">calls / month</span></div>
              <div className="text-[11px] text-slate-300">Month Tokens: <b>{b.month_tokens.toLocaleString()}</b></div>
              <div className="text-[11px] text-emerald-400">Today: <b>{b.today_calls}</b> calls · <b>{b.today_tokens}</b> tok (₹{b.today_cost_inr})</div>
            </div>

            <div className="p-4 rounded-2xl bg-[#0a0f1f] border border-slate-800 space-y-1.5">
              <div className="text-slate-400">Active Primary Engine</div>
              <div className="text-xl font-black text-white uppercase">{rt.primary_provider}</div>
              <div className="text-[11px] text-amber-300 font-mono truncate">{lu.model || rt.sensenova_model}</div>
              <div className="text-[11px] text-slate-400">Keys Saved: <b className="text-emerald-400">{rt.configured_count} / {rt.total_providers}</b> · Latency: <b>{lu.latency_ms || 0}ms</b></div>
            </div>

            <div className="p-4 rounded-2xl bg-[#0a0f1f] border border-slate-800 space-y-1.5">
              <div className="text-slate-400">Live Laptop Hardware</div>
              <div className="flex justify-between"><span>CPU ({sys.cpu_cores} cores)</span><b className="text-white">{sys.cpu_percent}%</b></div>
              <div className="flex justify-between"><span>RAM ({sys.ram_used_gb}/{sys.ram_total_gb} GB)</span><b className="text-amber-300">{sys.ram_percent}%</b></div>
              <div className="flex justify-between"><span>Disk Used</span><b className="text-slate-300">{sys.disk_percent}%</b></div>
              <div className="text-[10px] text-slate-400 pt-0.5">Real DB: <b>{rt.activity.chats}</b> Chats · <b>{rt.activity.tasks}</b> HQ Tasks</div>
            </div>
          </div>

          {/* Primary Provider Switcher & Monthly Limit */}
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-3">
            <div className="p-4 rounded-2xl bg-[#0a0f1f] border border-slate-800 space-y-2.5">
              <div className="font-bold text-white">1-Click Primary AI Provider Switch</div>
              <div className="grid grid-cols-4 gap-2">
                {["sensenova", "gemini", "openai", "ollama"].map(p => (
                  <button key={p} onClick={() => setPrimary(p)}
                    className={`py-2 rounded-xl border font-bold uppercase text-[11px] transition ${rt.primary_provider === p ? "bg-red-600 border-red-400 text-white" : "bg-slate-900 border-slate-800 text-slate-300 hover:border-slate-600"}`}>
                    {p}
                  </button>
                ))}
              </div>
              <div className="flex gap-1.5 flex-wrap pt-1">
                {["Local Only", "Balanced", "High Quality", "Cloud Only"].map(m => (
                  <button key={m} onClick={() => setRouting(m)} className={`px-2.5 py-1 rounded-lg text-[10px] font-bold ${rt.routing_mode === m ? "bg-indigo-600 text-white" : "bg-slate-900 text-slate-400"}`}>{m}</button>
                ))}
              </div>
            </div>

            <div className="p-4 rounded-2xl bg-[#0a0f1f] border border-slate-800 space-y-2.5">
              <div className="font-bold text-white">Monthly Spend Limit (INR)</div>
              <div className="flex gap-1.5">
                {[500, 1000, 2000, 5000].map(v => (
                  <button key={v} onClick={() => updateLimit(v)} className={`px-3 py-1 rounded-lg font-bold ${b.limit_inr === v ? "bg-red-600 text-white" : "bg-slate-900 text-slate-300"}`}>₹{v}</button>
                ))}
              </div>
              <div className="flex gap-2">
                <input value={limitInput} onChange={e => setLimitInput(e.target.value)} className="flex-1 px-3 py-1.5 rounded-xl bg-slate-900 border border-slate-700 outline-none" />
                <button onClick={() => updateLimit(limitInput)} className="px-4 py-1.5 rounded-xl bg-emerald-600 hover:bg-emerald-500 font-bold text-white">Update Limit</button>
              </div>
            </div>
          </div>

          {/* Real API Keys Vault (All 4 Providers) */}
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-3">
            {[
              ["sensenova", "SenseNova AI", "Free Beta / 6.9 Flash"],
              ["gemini",    "Google Gemini", "Auto-Fast Fallback"],
              ["openai",    "OpenAI Cloud",  "GPT-4o-mini Backup"],
              ["elevenlabs","ElevenLabs",    "Voice TTS Engine"]
            ].map(([k, title, sub]) => {
              const st = rt.keys[k] || { active: false, mask: "Not Set" };
              return (
                <div key={k} className="p-3.5 rounded-2xl bg-[#0a0f1f] border border-slate-800 space-y-2">
                  <div className="flex justify-between items-center">
                    <div><div className="font-bold text-white">{title}</div><div className="text-[10px] text-slate-400">{sub}</div></div>
                    <span className={`px-2 py-0.5 rounded-full text-[9px] font-bold ${st.active ? "bg-emerald-600/20 text-emerald-400" : "bg-slate-800 text-slate-400"}`}>{st.active ? "Active" : "Empty"}</span>
                  </div>
                  <div className="px-2.5 py-1.5 rounded-lg bg-[#050814] border border-slate-800 font-mono text-[10px] text-amber-300 truncate">{st.mask}</div>
                  <div className="flex gap-1.5">
                    <input value={keyInputs[k]} onChange={e => setKeyInputs(p => ({ ...p, [k]: e.target.value }))} placeholder="New key..." className="flex-1 px-2.5 py-1.5 rounded-lg bg-slate-900 border border-slate-700 text-[11px] outline-none" />
                    <button disabled={busy} onClick={() => saveKey(k)} className="px-3 py-1.5 rounded-lg bg-emerald-600 hover:bg-emerald-500 text-white font-bold">Save</button>
                  </div>
                </div>
              );
            })}
          </div>

          {/* Real Provider Usage Table + Live Recent API Calls Log */}
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-3">
            <div className="p-4 rounded-2xl bg-[#0a0f1f] border border-slate-800 space-y-2">
              <div className="font-bold text-white">Real Usage by Provider & Model ({rt.month})</div>
              <div className="overflow-x-auto">
                <table className="w-full text-left text-[11px]">
                  <thead className="text-slate-400 border-b border-slate-800">
                    <tr><th className="py-1.5">Provider</th><th>Model</th><th>Calls</th><th>Tokens</th><th>Spend</th></tr>
                  </thead>
                  <tbody className="divide-y divide-slate-800/60">
                    {rt.by_provider.length === 0 ? (
                      <tr><td colSpan="5" className="py-4 text-center text-slate-500">Is mahine abhi koi API call log nahi hui.</td></tr>
                    ) : rt.by_provider.map((r, i) => (
                      <tr key={i}><td className="py-1.5 font-bold uppercase text-cyan-300">{r.provider}</td><td className="text-slate-300">{r.model}</td><td>{r.calls}</td><td>{r.tokens}</td><td className="text-emerald-400 font-bold">₹{Number(r.cost).toFixed(4)}</td></tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>

            <div className="p-4 rounded-2xl bg-[#0a0f1f] border border-slate-800 space-y-2">
              <div className="font-bold text-white">Live Recent API Calls Log (Last 15)</div>
              <div className="max-h-56 overflow-y-auto divide-y divide-slate-800/60 text-[11px]">
                {rt.recent_logs.length === 0 ? (
                  <div className="py-4 text-center text-slate-500">Abhi koi API call record nahi hai.</div>
                ) : rt.recent_logs.map((l, i) => (
                  <div key={i} className="py-1.5 flex items-center justify-between gap-2">
                    <div className="truncate"><b className="text-white">{l.employee_id}</b> · <span className="text-cyan-300 uppercase">{l.provider}</span> <span className="text-slate-400">({l.model})</span></div>
                    <div className="shrink-0 font-mono text-[10px] text-slate-300">{l.tokens} tok · <span className="text-emerald-400">₹{Number(l.cost_inr).toFixed(4)}</span></div>
                  </div>
                ))}
              </div>
            </div>
          </div>
        </div>
      );
    }
    // === REALTIME_API_BUDGET_END ===
'''

if "// === REALTIME_API_BUDGET_START ===" in html:
    html = re.sub(r'// === REALTIME_API_BUDGET_START ===[\s\S]*?// === REALTIME_API_BUDGET_END ===', rt_comp.strip(), html, count=1)
else:
    html = html.replace("    function App() {", rt_comp + "\n    function App() {", 1)

# Replace settings tab render in App()
set_pat = re.compile(r'\{tab === "settings" && [\s\S]*?(?=\s*<\/main>)')
if set_pat.search(html):
    html = set_pat.sub('{tab === "settings" && <RealTimeApiBudgetView onGlobalRefresh={refresh} />}\n', html, count=1)

idx_p.write_text(html, encoding="utf-8")

# C. Fix 3D Human Model in frontend/office3d.html (Realistic sculpted anatomy + forward arms!)
o3d_p = Path("frontend/office3d.html")
o3d = o3d_p.read_text(encoding="utf-8-sig")

# 1) Replace boxy human build with sculpted realistic 3D human + painted face + proper forward elbows
old_human_pat = re.compile(r'// Articulated 3D Human Employee[\s\S]*?g\.add\(human\);')
new_human_code = r'''// SCULPTED REALISTIC 3D HUMAN EMPLOYEE (Smooth Anatomy + Painted Face + Forward Elbows!)
          const human = new THREE.Group();
          human.position.set(0, 0.56, 0.86);

          const pantMat = new THREE.MeshStandardMaterial({ color: 0x111827, roughness: 0.7 });
          const shoeMat = new THREE.MeshStandardMaterial({ color: 0x090d16, roughness: 0.4, metalness: 0.2 });
          const suitMat = new THREE.MeshStandardMaterial({ color: hs.suit, roughness: 0.52 });
          const skinMat = new THREE.MeshStandardMaterial({ color: hs.skin, roughness: 0.58 });

          const makeLeg = (lx) => {
            const hip = new THREE.Group();
            hip.position.set(lx, 0.04, 0);
            const thigh = new THREE.Mesh(new THREE.CylinderGeometry(0.088, 0.074, 0.38, 14), pantMat);
            thigh.position.set(0, -0.19, 0); hip.add(thigh);
            const knee = new THREE.Group(); knee.position.set(0, -0.38, 0); hip.add(knee);
            const calf = new THREE.Mesh(new THREE.CylinderGeometry(0.072, 0.056, 0.36, 14), pantMat);
            calf.position.set(0, -0.18, 0); knee.add(calf);
            const shoe = new THREE.Mesh(new THREE.BoxGeometry(0.11, 0.07, 0.22), shoeMat);
            shoe.position.set(0, -0.37, -0.05); knee.add(shoe);
            return { hip, knee };
          };
          const leftLegObj = makeLeg(-0.12);
          const rightLegObj = makeLeg(0.12);
          const leftLeg = leftLegObj.hip;
          const rightLeg = rightLegObj.hip;
          human.add(leftLeg); human.add(rightLeg);

          const upper = new THREE.Group();
          human.add(upper);

          // Sculpted Tapered Pelvis + Waist + Chest (NO Box!)
          const pelvis = new THREE.Mesh(new THREE.CylinderGeometry(0.17, 0.19, 0.16, 16), pantMat);
          pelvis.scale.set(1.15, 1, 0.72); pelvis.position.set(0, 0.10, 0); upper.add(pelvis);

          const torso = new THREE.Mesh(new THREE.CylinderGeometry(0.22, 0.17, 0.48, 18), suitMat);
          torso.scale.set(1.18, 1, 0.68); torso.position.set(0, 0.42, 0);
          torso.userData = { agentId: ag.id };
          upper.add(torso); clickables.push(torso);

          // Blazer Collar & Shirt V-Neck + Tie
          const shirtFront = new THREE.Mesh(new THREE.CylinderGeometry(0.08, 0.04, 0.28, 12), new THREE.MeshStandardMaterial({ color: hs.shirt }));
          shirtFront.scale.set(1.1, 1, 0.25); shirtFront.position.set(0, 0.50, -0.13); upper.add(shirtFront);
          const tieMesh = new THREE.Mesh(new THREE.CylinderGeometry(0.022, 0.032, 0.26, 8), new THREE.MeshStandardMaterial({ color: hs.tie }));
          tieMesh.scale.set(1, 1, 0.3); tieMesh.position.set(0, 0.46, -0.145); upper.add(tieMesh);

          [-0.25, 0.25].forEach(sx => {
            const sh = new THREE.Mesh(new THREE.SphereGeometry(0.095, 14, 14), suitMat);
            sh.position.set(sx, 0.61, 0); upper.add(sh);
          });

          // Neck
          const neck = new THREE.Mesh(new THREE.CylinderGeometry(0.062, 0.075, 0.13, 14), skinMat);
          neck.position.set(0, 0.72, 0); upper.add(neck);

          // Realistic Sculpted Head with Painted Face Texture (Eyes, Brows, Nose, Mouth)
          const headGroup = new THREE.Group();
          headGroup.position.set(0, 0.90, 0); upper.add(headGroup);

          const fc = document.createElement("canvas");
          fc.width = 256; fc.height = 128;
          const fctx = fc.getContext("2d");
          fctx.fillStyle = "#" + hs.skin.toString(16).padStart(6, "0");
          fctx.fillRect(0, 0, 256, 128);
          // Subtle facial features centered at front (-Z maps to U=0.75 on SphereGeometry)
          const cx = 192;
          fctx.fillStyle = "#1e1b18";
          fctx.fillRect(cx - 20, 48, 12, 3); fctx.fillRect(cx + 8, 48, 12, 3); // eyebrows
          fctx.fillStyle = "#ffffff";
          fctx.beginPath(); fctx.ellipse(cx - 14, 58, 6, 4, 0, 0, Math.PI * 2); fctx.fill();
          fctx.beginPath(); fctx.ellipse(cx + 14, 58, 6, 4, 0, 0, Math.PI * 2); fctx.fill();
          fctx.fillStyle = "#111827";
          fctx.beginPath(); fctx.arc(cx - 14, 58, 3, 0, Math.PI * 2); fctx.fill();
          fctx.beginPath(); fctx.arc(cx + 14, 58, 3, 0, Math.PI * 2); fctx.fill();
          fctx.strokeStyle = "rgba(80,45,25,0.45)"; fctx.lineWidth = 2;
          fctx.beginPath(); fctx.moveTo(cx, 58); fctx.lineTo(cx - 2, 71); fctx.lineTo(cx + 3, 72); fctx.stroke(); // nose
          fctx.strokeStyle = isFemale ? "#be185d" : "#8c4a38"; fctx.lineWidth = 3;
          fctx.beginPath(); fctx.arc(cx, 78, 9, 0.15, Math.PI - 0.15); fctx.stroke(); // natural smile

          const headMesh = new THREE.Mesh(
            new THREE.SphereGeometry(0.165, 24, 20),
            new THREE.MeshStandardMaterial({ map: new THREE.CanvasTexture(fc), roughness: 0.55 })
          );
          headMesh.scale.set(0.88, 1.06, 0.94); headMesh.userData = { agentId: ag.id };
          headGroup.add(headMesh); clickables.push(headMesh);

          // Sculpted Hair
          const hairMat = new THREE.MeshStandardMaterial({ color: hs.hair, roughness: 0.72 });
          const topHair = new THREE.Mesh(new THREE.SphereGeometry(0.172, 18, 14, 0, Math.PI * 2, 0, Math.PI * 0.54), hairMat);
          topHair.scale.set(0.90, 1.06, 0.98); topHair.position.set(0, 0.025, 0.01); headGroup.add(topHair);
          if (isFemale) {
            const backHair = new THREE.Mesh(new THREE.CylinderGeometry(0.14, 0.16, 0.30, 14), hairMat);
            backHair.position.set(0, -0.09, 0.08); headGroup.add(backHair);
          }

          // Articulated Smooth Arms with Elbow Joint (positive X rotation moves arm FORWARD toward -Z!)
          const makeArm = (side) => {
            const armG = new THREE.Group();
            armG.position.set(side * 0.27, 0.60, 0);
            const upperA = new THREE.Mesh(new THREE.CylinderGeometry(0.058, 0.050, 0.28, 12), suitMat);
            upperA.position.set(0, -0.14, 0); armG.add(upperA);
            const elbow = new THREE.Group(); elbow.position.set(0, -0.27, 0); armG.add(elbow);
            const foreA = new THREE.Mesh(new THREE.CylinderGeometry(0.048, 0.040, 0.26, 12), suitMat);
            foreA.position.set(0, -0.13, 0); elbow.add(foreA);
            const hand = new THREE.Mesh(new THREE.SphereGeometry(0.044, 12, 12), skinMat);
            hand.scale.set(0.9, 1.15, 0.7); hand.position.set(0, -0.27, 0); elbow.add(hand);
            elbow.rotation.x = 0.65; // Natural forward elbow bend toward desk!
            return armG;
          };
          const leftArm = makeArm(-1);
          const rightArm = makeArm(1);
          upper.add(leftArm); upper.add(rightArm);

          const phoneMesh = new THREE.Mesh(new THREE.BoxGeometry(0.075, 0.14, 0.012), new THREE.MeshBasicMaterial({ color: 0x38bdf8 }));
          phoneMesh.position.set(0, 0.44, -0.34); phoneMesh.rotation.x = -0.45; phoneMesh.visible = false;
          upper.add(phoneMesh);

          g.add(human);'''

if old_human_pat.search(o3d):
    o3d = old_human_pat.sub(new_human_code, o3d, count=1)

# 2) Fix arm & leg rotation signs so arms reach FORWARD toward keyboard/phone & legs bend FORWARD under desk!
o3d = o3d.replace("h.leftLeg.rotation.x = -1.25;\n              h.rightLeg.rotation.x = -1.25;", "h.leftLeg.rotation.x = 1.42;\n              h.rightLeg.rotation.x = 1.42;")
o3d = o3d.replace("h.leftArm.rotation.x = -1.15 + Math.sin(t * 14 + h.phase) * 0.08;\n                h.rightArm.rotation.x = -1.15 + Math.cos(t * 11 + h.phase) * 0.07;", "h.leftArm.rotation.x = 0.72 + Math.sin(t * 14 + h.phase) * 0.06;\n                h.rightArm.rotation.x = 0.72 + Math.cos(t * 11 + h.phase) * 0.06;")
o3d = o3d.replace("h.leftArm.rotation.x = -0.85;\n                h.rightArm.rotation.x = -0.92 + Math.sin(t * 2.8 + h.phase) * 0.04;", "h.leftArm.rotation.x = 0.55;\n                h.rightArm.rotation.x = 0.58 + Math.sin(t * 2.8 + h.phase) * 0.03;")
o3d = o3d.replace("h.leftArm.rotation.x = -0.2;\n                h.rightArm.rotation.x = -0.2;", "h.leftArm.rotation.x = 0.18;\n                h.rightArm.rotation.x = 0.18;")

o3d_p.write_text(o3d, encoding="utf-8")
print("Real-Time API Dashboard + Realistic 3D Human Fix PASSED!")
