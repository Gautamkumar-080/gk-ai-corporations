# -*- coding: utf-8 -*-
import re
from pathlib import Path

p = Path("frontend/office3d.html")
html = p.read_text(encoding="utf-8")

# A. Add brainData, skillPrompt, teaching, ctrlOpen, viewWorkFile states
if "const [brainData, setBrainData]" not in html:
    html = html.replace(
        'const [newSkillName, setNewSkillName] = useState("");',
        'const [newSkillName, setNewSkillName] = useState("");\n      const [skillPrompt, setSkillPrompt] = useState("");\n      const [teaching, setTeaching] = useState(false);\n      const [brainData, setBrainData] = useState(null);\n      const [viewWorkFile, setViewWorkFile] = useState(null);\n      const [ctrlOpen, setCtrlOpen] = useState(true);',
        1
    )

# B. Add loadBrain, teachFromPrompt, openAgentFolder, readWorkFile helpers
brain_helpers = r'''
      const loadBrain = async (aid) => {
        if (!aid) return;
        try {
          const b = await fetch(`${API}/api/hq/agent/${aid}/brain`).then(r => r.json());
          setBrainData(b);
          setViewWorkFile(null);
        } catch {}
      };

      useEffect(() => {
        if (focusedId) loadBrain(focusedId);
      }, [focusedId, data.approvals.length]);

      const teachFromPrompt = async (aid) => {
        if (!aid || !skillPrompt.trim() || teaching) return;
        setTeaching(true);
        flash("AI प्रॉम्प्ट पढ़कर नया स्किल अपने दिमाग में सेव कर रहा है...");
        try {
          const r = await fetch(`${API}/api/hq/agent/${aid}/teach-prompt`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ prompt: skillPrompt.trim() })
          }).then(x => x.json());
          if (r.ok) {
            setSkillPrompt("");
            setBrainData(r.brain_data);
            await loadState();
            flash(`🧠 नया स्किल सीख लिया: ${r.skill_name} (+35 XP)!`);
          }
        } catch {
          flash("स्किल सिखाने में दिक्कत आई");
        }
        setTeaching(false);
      };

      const openAgentFolder = async (aid) => {
        await fetch(`${API}/api/hq/agent/${aid}/open-folder`, { method: "POST" });
        flash("एम्प्लॉई का पर्सनल फोल्डर PC में खुल गया!");
      };

      const openWorkFilePreview = async (aid, fname) => {
        try {
          const r = await fetch(`${API}/api/hq/agent/${aid}/work/${encodeURIComponent(fname)}`).then(x => x.json());
          setViewWorkFile(r);
        } catch {}
      };
'''

if "const teachFromPrompt" not in html:
    html = html.replace("      const teachOrUpgradeSkill = async", brain_helpers + "\n      const teachOrUpgradeSkill = async", 1)

# C. Upgrade Floating 360° Controller HUD to Sleek Collapsible Pro Controller
ctrl_pat = re.compile(r'\{\/\* FLOATING 360° 3D CONTROLLER HUD[\s\S]*?(?=\{\/\* MINI BAR WHEN POPUP IS CLOSED)')
new_ctrl = r'''{/* FLOATING 360° 3D CONTROLLER HUD (SLEEK COLLAPSIBLE PRO DECK) */}
              {!cleanMode && (
                <div className="absolute bottom-16 left-3 z-20">
                  {!ctrlOpen ? (
                    <button onClick={() => setCtrlOpen(true)}
                      className="px-3.5 py-2 rounded-2xl bg-[#070d1e]/95 backdrop-blur-md border border-indigo-500/50 text-white text-xs font-bold shadow-2xl hover:bg-indigo-600 transition flex items-center gap-2">
                      <span>🎮 3D Controller</span>
                    </button>
                  ) : (
                    <div className="bg-[#070d1e]/92 backdrop-blur-xl border border-slate-700/80 rounded-2xl p-2.5 shadow-2xl space-y-2 text-[10px] w-[205px]">
                      <div className="flex justify-between items-center pb-1 border-b border-slate-800">
                        <span className="text-indigo-300 font-bold uppercase tracking-wider">🎮 Pro Controller</span>
                        <div className="flex items-center gap-1">
                          <button onClick={() => setAutoOrbit(o => !o)} className={`px-1.5 py-0.5 rounded font-bold ${autoOrbit ? "bg-emerald-600 text-white" : "bg-slate-800 text-slate-300"}`}>
                            {autoOrbit ? "Spin ON" : "Spin"}
                          </button>
                          <button onClick={() => setCtrlOpen(false)} className="px-1.5 py-0.5 rounded bg-slate-800 hover:bg-slate-700 text-slate-300 font-bold" title="Minimize Controller">−</button>
                        </div>
                      </div>

                      {/* Sleek Camera D-Pad */}
                      <div className="grid grid-cols-3 gap-1 text-center font-bold">
                        <button onClick={() => fireCam("zoomIn")} className="py-1.5 rounded-xl bg-slate-800/90 hover:bg-indigo-600 text-white" title="Zoom In">🔍＋</button>
                        <button onClick={() => fireCam("tiltUp")} className="py-1.5 rounded-xl bg-slate-800/90 hover:bg-indigo-600 text-white" title="Tilt Up">▲</button>
                        <button onClick={() => fireCam("zoomOut")} className="py-1.5 rounded-xl bg-slate-800/90 hover:bg-indigo-600 text-white" title="Zoom Out">🔍－</button>
                        <button onClick={() => fireCam("rotLeft")} className="py-1.5 rounded-xl bg-slate-800/90 hover:bg-indigo-600 text-white" title="Rotate Left">◀</button>
                        <button onClick={() => { if (focusedId) fireCam("deskBack"); else fireCam("reset"); }} className="py-1.5 rounded-xl bg-slate-900 border border-slate-700 hover:bg-red-600 text-white" title="Reset Angle">◎</button>
                        <button onClick={() => fireCam("rotRight")} className="py-1.5 rounded-xl bg-slate-800/90 hover:bg-indigo-600 text-white" title="Rotate Right">▶</button>
                        <button onClick={() => fireCam("topDown")} className="col-span-2 py-1 rounded-xl bg-slate-800/90 hover:bg-indigo-600 text-slate-200">Top View</button>
                        <button onClick={() => fireCam("tiltDown")} className="py-1 rounded-xl bg-slate-800/90 hover:bg-indigo-600 text-white" title="Tilt Down">▼</button>
                      </div>

                      {/* Focused Employee Camera Presets */}
                      {focusedId && (
                        <div className="grid grid-cols-2 gap-1 pt-1 border-t border-slate-800 font-bold">
                          <button onClick={() => fireCam("frontFace")} className="py-1 rounded-xl bg-cyan-600/80 hover:bg-cyan-500 text-white">Front Face</button>
                          <button onClick={() => fireCam("deskBack")} className="py-1 rounded-xl bg-slate-800 hover:bg-indigo-600 text-white">Desk View</button>
                        </div>
                      )}

                      {/* Agent Stepper + Office Mood */}
                      <div className="grid grid-cols-2 gap-1 pt-1 border-t border-slate-800 font-bold">
                        <button onClick={() => stepAgent(-1)} className="py-1 rounded-xl bg-slate-800 hover:bg-emerald-600 text-white">◀ Prev</button>
                        <button onClick={() => stepAgent(1)} className="py-1 rounded-xl bg-slate-800 hover:bg-emerald-600 text-white">Next ▶</button>
                        <button onClick={() => setAllIdleMode("PHONE")} className="py-1 rounded-xl bg-slate-900 hover:bg-sky-600 text-sky-300 hover:text-white">📱 All Phone</button>
                        <button onClick={() => setAllIdleMode("ROAMING")} className="py-1 rounded-xl bg-slate-900 hover:bg-amber-500 text-amber-300 hover:text-black">🚶 All Walk</button>
                      </div>
                    </div>
                  )}
                </div>
              )}

              '''
if ctrl_pat.search(html):
    html = ctrl_pat.sub(new_ctrl, html, count=1)

# D. Add real-memory interrogation chips in Talk tab
html = html.replace(
    '["क्या कर रहे हो भाई?", "ठीक है चलो काम शुरू करो", "कोई दिक्कत है क्या?", "बढ़िया, जल्दी करना"]',
    '["भाई तुमने इतना काम क्यों किया?", "आज कितनी फाइल बनाई?", "क्या कर रहे हो भाई?", "ठीक है चलो काम शुरू करो"]'
)

# E. Rename Skills tab button to "🧠 Brain"
html = html.replace('>⭐ Skills</button>', '>🧠 Brain</button>')

# F. Replace drawerTab === "skills" with Full Prompt-to-Skill Trainer + Dedicated Folder & Memory Inspector
skills_pat = re.compile(r'\{drawerTab === "skills" && \([\s\S]*?(?=\s*<\/div>\s*\)\}\s*\{\/\* BOTTOM GLOBAL COMMAND BAR)')
new_skills_tab = r'''{drawerTab === "skills" && (
                    <div className="flex-1 overflow-y-auto p-3.5 space-y-3 text-xs">
                      {/* PROMPT-TO-SKILL TRAINER */}
                      <div className="p-3 rounded-2xl bg-gradient-to-br from-indigo-950/60 to-purple-950/40 border border-indigo-500/40 space-y-2">
                        <div className="text-[10px] font-bold text-indigo-300 uppercase">🧠 प्रॉम्प्ट लिखकर नया स्किल सिखाएं (Auto-Learn + Memory)</div>
                        <textarea
                          rows="2"
                          value={skillPrompt}
                          onChange={e => setSkillPrompt(e.target.value)}
                          placeholder="जैसे: तुम्हें अब भोजपुरी DJ वीडियो के लिए 5 सेकंड के वायरल हुक और SEO टैग्स लिखने हैं..."
                          className="w-full p-2 rounded-xl bg-slate-950/90 border border-slate-700 focus:border-indigo-400 text-[11px] outline-none resize-none"
                        />
                        <button disabled={teaching || !skillPrompt.trim()} onClick={() => teachFromPrompt(activeAgent.id)}
                          className="w-full py-1.5 rounded-xl bg-indigo-600 hover:bg-indigo-500 text-white font-bold text-[11px] disabled:opacity-40">
                          {teaching ? "सीख रहा है..." : "✨ प्रॉम्प्ट से स्किल सिखाएं (+35 XP)"}
                        </button>
                      </div>

                      {/* DEDICATED EMPLOYEE FOLDER & SAVED WORK FILES */}
                      <div className="p-3 rounded-2xl bg-slate-900/90 border border-slate-800 space-y-2">
                        <div className="flex items-center justify-between gap-2">
                          <div>
                            <div className="text-[10px] font-bold text-emerald-400 uppercase">📂 Personal Work Folder ({brainData?.work_files?.length || 0} Files)</div>
                            <div className="text-[9px] text-slate-400 truncate max-w-[200px]">workspace/employees/{activeAgent.id}/work/</div>
                          </div>
                          <button onClick={() => openAgentFolder(activeAgent.id)}
                            className="px-2.5 py-1 rounded-lg bg-emerald-600 hover:bg-emerald-500 text-white text-[10px] font-bold shrink-0">
                            Open PC Folder
                          </button>
                        </div>

                        {viewWorkFile ? (
                          <div className="p-2.5 rounded-xl bg-[#040712] border border-cyan-500/40 space-y-1.5">
                            <div className="flex justify-between items-center text-[10px]">
                              <b className="text-cyan-300 truncate">{viewWorkFile.name}</b>
                              <button onClick={() => setViewWorkFile(null)} className="px-1.5 py-0.5 rounded bg-slate-800 text-white">Back</button>
                            </div>
                            <pre className="text-[10px] text-slate-200 whitespace-pre-wrap font-sans max-h-32 overflow-y-auto select-text">{viewWorkFile.content}</pre>
                          </div>
                        ) : (
                          <div className="max-h-28 overflow-y-auto space-y-1">
                            {(brainData?.work_files || []).length === 0 ? (
                              <div className="text-[10px] text-slate-500">अभी कोई फाइल सेव नहीं हुई — कोई टास्क देने पर यहाँ फाइल बनेगी।</div>
                            ) : (
                              (brainData?.work_files || []).slice(0, 6).map((f, i) => (
                                <button key={i} onClick={() => openWorkFilePreview(activeAgent.id, f.name)}
                                  className="w-full text-left px-2.5 py-1.5 rounded-lg bg-slate-950 hover:bg-slate-800 border border-slate-800 flex justify-between items-center gap-2 text-[10px]">
                                  <span className="truncate text-slate-200">📄 {f.name}</span>
                                  <span className="text-slate-500 shrink-0">{f.size_kb} KB</span>
                                </button>
                              ))
                            )}
                          </div>
                        )}
                      </div>

                      {/* LEARNED BRAIN PLAYBOOKS */}
                      {(brainData?.brain?.learned_skills || []).length > 0 && (
                        <div className="space-y-1.5">
                          <div className="text-[10px] font-bold text-purple-300 uppercase">Trained Brain Rules ({brainData.brain.learned_skills.length})</div>
                          {brainData.brain.learned_skills.slice(-4).reverse().map((ls, i) => (
                            <div key={i} className="p-2 rounded-xl bg-[#050918] border border-purple-500/30 space-y-0.5">
                              <div className="font-bold text-white text-[11px]">{ls.name}</div>
                              <div className="text-[10px] text-slate-400 leading-snug">{ls.playbook}</div>
                            </div>
                          ))}
                        </div>
                      )}

                      {/* CORE & UPGRADED SKILLS */}
                      <div className="space-y-1.5">
                        <div className="text-[10px] font-bold text-slate-400 uppercase">Active Skills</div>
                        {(activeAgent.skills || []).map((sk, idx) => (
                          <div key={idx} className="p-2 rounded-xl bg-slate-900 border border-slate-800 flex items-center justify-between gap-2">
                            <span className="font-bold text-white text-[11px] truncate">{sk.name}</span>
                            <button onClick={() => teachOrUpgradeSkill(activeAgent.id, sk.name)} className="px-2 py-0.5 rounded-lg bg-emerald-600/20 hover:bg-emerald-600 text-emerald-300 hover:text-white text-[10px] font-bold shrink-0">Lv.{sk.level} ↑</button>
                          </div>
                        ))}
                      </div>
                    </div>
                  )}'''

if skills_pat.search(html):
    html = skills_pat.sub(new_skills_tab, html, count=1)
else:
    raise RuntimeError("skills tab block match nahi hua!")

p.write_text(html, encoding="utf-8")
print("Frontend Pro Controller + Prompt-to-Skill Brain & Folder UI successfully updated!")
