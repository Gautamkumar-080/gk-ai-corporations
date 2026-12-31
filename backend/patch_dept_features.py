# -*- coding: utf-8 -*-
from pathlib import Path

p = Path("frontend/office3d.html")
html = p.read_text(encoding="utf-8-sig")

# 1. Add tourOn & deptMission states
if "const [tourOn, setTourOn]" not in html:
    html = html.replace(
        "const [autoOrbit, setAutoOrbit] = useState(false);",
        "const [autoOrbit, setAutoOrbit] = useState(false);\n      const [tourOn, setTourOn] = useState(false);\n      const [deptBusy, setDeptBusy] = useState(false);",
        1
    )

# 2. Add Auto HQ Tour effect + runDepartmentMission + ceoBroadcast helpers
extra_logic = r'''
      // Auto HQ Tour: smoothly cycles across all 4 departments every 6 seconds
      useEffect(() => {
        if (!tourOn) return;
        const zones = ["Executive", "Tech", "Creative", "Business"];
        let idx = 0;
        setFocusedId(null); setPanelOpen(false); setActiveZone(zones[0]);
        const iv = setInterval(() => {
          idx = (idx + 1) % zones.length;
          setFocusedId(null); setPanelOpen(false); setActiveZone(zones[idx]);
        }, 6000);
        return () => clearInterval(iv);
      }, [tourOn]);

      // 1-Click Department Mission: assigns a focused goal to every employee in the chosen department
      const runDepartmentMission = async (zoneName) => {
        const z = zoneName || activeZone;
        if (!z) { flash("पहले ऊपर से कोई एक डिपार्टमेंट (Executive/Tech/Creative/Business) चुनें!"); return; }
        const goal = prompt(`${z} डिपार्टमेंट की पूरी टीम को क्या मिशन देना है?`, `${z} टीम के लिए आज का टॉप एक्शन प्लान और डिलीवरेबल तैयार करो`);
        if (!goal || !goal.trim() || deptBusy) return;
        const members = data.agents.filter(a => a.zone === z);
        if (!members.length) return;
        setDeptBusy(true);
        flash(`⚡ ${z} के सभी ${members.length} एम्प्लॉई काम पर लग गए!`);
        setBehaviors(prev => {
          const n = { ...prev };
          members.forEach(m => { n[m.id] = "WORKING"; });
          return n;
        });
        setActiveTasks(prev => {
          const n = { ...prev };
          members.forEach(m => { n[m.id] = goal.trim(); });
          return n;
        });
        for (const m of members) {
          try {
            const r = await fetch(`${API}/api/hq/agent/${m.id}/command`, {
              method: "POST", headers: { "Content-Type": "application/json" },
              body: JSON.stringify({ command: `[${z} Team Mission] ${goal.trim()}` })
            }).then(x => x.json());
            setData(r);
          } catch {}
          setBehaviors(prev => ({ ...prev, [m.id]: "RELAX" }));
          setActiveTasks(prev => ({ ...prev, [m.id]: "" }));
        }
        setDeptBusy(false);
        flash(`✅ ${z} डिपार्टमेंट का मिशन पूरा! सभी फाइलें Work Vault में सेव हो गईं।`);
      };

      // CEO Broadcast: sends 1 order to the lead of all 4 departments simultaneously
      const runCeoBroadcast = async () => {
        const msg = prompt("पूरी कंपनी (चारों डिपार्टमेंट हेड) को क्या ब्रॉडकास्ट ऑर्डर देना है?", "आज की प्रायोरिटी: YouTube ग्रोथ और क्लाइंट सेल्स का शॉर्ट प्लान बनाओ");
        if (!msg || !msg.trim() || deptBusy) return;
        const leads = ["Executive", "Tech", "Creative", "Business"]
          .map(z => data.agents.find(a => a.zone === z))
          .filter(Boolean);
        setDeptBusy(true);
        flash(`📢 चारों डिपार्टमेंट हेड (${leads.length}) को ऑर्डर भेज दिया गया!`);
        for (const ld of leads) {
          setBehaviors(p => ({ ...p, [ld.id]: "WORKING" }));
          setActiveTasks(p => ({ ...p, [ld.id]: msg.trim() }));
          try {
            const r = await fetch(`${API}/api/hq/agent/${ld.id}/command`, {
              method: "POST", headers: { "Content-Type": "application/json" },
              body: JSON.stringify({ command: `[CEO Broadcast] ${msg.trim()}` })
            }).then(x => x.json());
            setData(r);
          } catch {}
          setBehaviors(p => ({ ...p, [ld.id]: "RELAX" }));
          setActiveTasks(p => ({ ...p, [ld.id]: "" }));
        }
        setDeptBusy(false);
        flash("✅ चारों डिपार्टमेंट हेड की रिपोर्ट Work Vault में सेव हो गई!");
      };
'''

if "const runDepartmentMission" not in html:
    html = html.replace("      const setAllIdleMode = (mode) => {", extra_logic + "\n      const setAllIdleMode = (mode) => {", 1)

# 3. Add Live Working Count + Dept Mission + HQ Tour + Broadcast buttons to Top-Left Zone Bar
old_zone_btn = '<span>{zm.label.split(" ")[0]}</span>'
new_zone_btn = '<span>{zm.label.split(" ")[0]} ({data.agents.filter(a => a.zone === zk && behaviors[a.id] === "WORKING").length}/{data.agents.filter(a => a.zone === zk).length})</span>'
if new_zone_btn not in html and old_zone_btn in html:
    html = html.replace(old_zone_btn, new_zone_btn, 1)

old_zone_end = '''                  ))}
                </div>
              )}

              {/* FLOATING 360° 3D CONTROLLER HUD'''
new_zone_end = '''                  ))}
                  <button disabled={deptBusy} onClick={() => runDepartmentMission(activeZone)}
                    className="px-2.5 py-1 rounded-xl bg-amber-500 hover:bg-amber-400 text-black font-bold disabled:opacity-40" title="चुने हुए डिपार्टमेंट की पूरी टीम को एक साथ काम दें">
                    ⚡ Dept Mission
                  </button>
                  <button disabled={deptBusy} onClick={runCeoBroadcast}
                    className="px-2.5 py-1 rounded-xl bg-red-600 hover:bg-red-500 text-white font-bold disabled:opacity-40" title="चारों डिपार्टमेंट हेड को एक साथ ऑर्डर दें">
                    📢 Broadcast
                  </button>
                  <button onClick={() => setTourOn(t => !t)}
                    className={`px-2.5 py-1 rounded-xl font-bold ${tourOn ? "bg-emerald-600 text-white" : "bg-slate-800 text-slate-300 hover:bg-slate-700"}`}>
                    {tourOn ? "⏹ Stop Tour" : "🎥 HQ Tour"}
                  </button>
                </div>
              )}

              {/* FLOATING 360° 3D CONTROLLER HUD'''

if "runDepartmentMission(activeZone)" not in html and old_zone_end in html:
    html = html.replace(old_zone_end, new_zone_end, 1)

p.write_text(html, encoding="utf-8")
print("DONE! Dept Mission, CEO Broadcast, Live Working Count aur Auto HQ Tour add ho gaya!")