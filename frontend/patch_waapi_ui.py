# -*- coding: utf-8 -*-
from pathlib import Path

p = Path("frontend/control.html")
html = p.read_text(encoding="utf-8")

if "waStatus" not in html:
    anchor_state = 'const [wa, setWa] = useState({ phone: "", message: "" });'
    new_state = '''const [wa, setWa] = useState({ phone: "", message: "" });
      const [waStatus, setWaStatus] = useState({ token_set: false, instance_id: "" });
      const [waInstInput, setWaInstInput] = useState("");
      const [waNotice, setWaNotice] = useState("");
      const [waBusy, setWaBusy] = useState(false);'''
    if anchor_state not in html:
        raise RuntimeError("control.html mein wa state nahi mili!")
    html = html.replace(anchor_state, new_state, 1)

    anchor_load = 'fetch(`${API}/api/youtube/status`).then(r => r.json())'
    if anchor_load in html:
        html = html.replace(
            anchor_load + '\n          ]);\n          setSys(s); setEmployees(e); setSocialStatus(st); setYtStatus(ys);',
            anchor_load + ',\n            fetch(`${API}/api/whatsapp/status`).then(r => r.json())\n          ]);\n          setSys(s); setEmployees(e); setSocialStatus(st); setYtStatus(ys);\n          if (ws) { setWaStatus(ws); if (!waInstInput && ws.instance_id) setWaInstInput(ws.instance_id); }'
        )
        html = html.replace('const [s, e, st, ys] = await Promise.all([', 'const [s, e, st, ys, ws] = await Promise.all([', 1)

    anchor_fn = '''      const sendWhatsApp = async () => {
        if (!wa.phone) return;
        await fetch(`${API}/api/pc/whatsapp`, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(wa) });
      };'''
    new_fn = '''      const sendWhatsApp = async () => {
        if (!wa.phone) return;
        await fetch(`${API}/api/pc/whatsapp`, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(wa) });
      };
      const sendWhatsAppApi = async () => {
        if (!wa.phone || !wa.message.trim()) return;
        setWaBusy(true); setWaNotice("WaAPI se send ho raha hai...");
        const r = await fetch(`${API}/api/whatsapp/send-api`, {
          method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(wa)
        }).then(x => x.json());
        setWaNotice((r.ok ? "OK: " : "Error: ") + (r.detail || ""));
        if (r.ok) setWa(prev => ({ ...prev, message: "" }));
        setWaBusy(false);
      };
      const detectWaInstance = async () => {
        setWaBusy(true); setWaNotice("Instance check ho raha hai...");
        const r = await fetch(`${API}/api/whatsapp/detect`, { method: "POST" }).then(x => x.json());
        setWaNotice((r.ok ? "OK: " : "Error: ") + (r.detail || ""));
        if (r.instance_id) setWaInstInput(r.instance_id);
        loadSystem();
        setWaBusy(false);
      };
      const saveWaInstance = async () => {
        if (!waInstInput.trim()) return;
        await fetch(`${API}/api/whatsapp/config`, {
          method: "POST", headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ instance_id: waInstInput.trim() })
        });
        setWaNotice("Instance ID save ho gaya!");
        loadSystem();
      };'''
    html = html.replace(anchor_fn, new_fn, 1)

    old_box = '''              <div className="bg-[#0a0f1f] p-5 rounded-2xl border border-slate-800 space-y-3">
                <div className="font-bold text-sm text-emerald-400">WhatsApp Direct Message</div>
                <div className="flex gap-2">
                  <input value={wa.phone} onChange={e => setWa({...wa, phone: e.target.value})} placeholder="Mobile Number" className="w-44 px-3 py-2 rounded-xl bg-slate-900 border border-slate-700 text-xs" />
                  <input value={wa.message} onChange={e => setWa({...wa, message: e.target.value})} placeholder="Message likhein..." className="flex-1 px-3 py-2 rounded-xl bg-slate-900 border border-slate-700 text-xs" />
                  <button onClick={sendWhatsApp} className="px-4 py-2 rounded-xl bg-emerald-600 text-xs font-bold">Send</button>
                </div>
              </div>'''
    new_box = '''              <div className="bg-[#0a0f1f] p-5 rounded-2xl border border-emerald-500/40 space-y-3">
                <div className="flex flex-wrap justify-between items-center gap-2">
                  <div className="font-bold text-sm text-emerald-400">WhatsApp Automation (WaAPI + Direct)</div>
                  <span className="text-[10px] text-slate-400">
                    Token: {waStatus.token_set ? <b className="text-emerald-400">Saved</b> : <b className="text-amber-400">Not Set</b>}
                    {" | "}Instance: <b className="text-indigo-300">{waStatus.instance_id || "None"}</b>
                  </span>
                </div>
                <div className="flex gap-2">
                  <input value={waInstInput} onChange={e => setWaInstInput(e.target.value)} placeholder="WaAPI Instance ID (auto-detect ya paste karein)" className="flex-1 px-3 py-1.5 rounded-xl bg-slate-900 border border-slate-700 text-xs" />
                  <button disabled={waBusy} onClick={detectWaInstance} className="px-3 py-1.5 rounded-xl bg-indigo-600 hover:bg-indigo-500 text-xs font-bold">Auto-Detect</button>
                  <button onClick={saveWaInstance} className="px-3 py-1.5 rounded-xl bg-slate-800 hover:bg-slate-700 text-xs font-bold">Save ID</button>
                </div>
                <div className="flex gap-2">
                  <input value={wa.phone} onChange={e => setWa({...wa, phone: e.target.value})} placeholder="Mobile Number" className="w-40 px-3 py-2 rounded-xl bg-slate-900 border border-slate-700 text-xs" />
                  <input value={wa.message} onChange={e => setWa({...wa, message: e.target.value})} placeholder="Message likhein..." className="flex-1 px-3 py-2 rounded-xl bg-slate-900 border border-slate-700 text-xs" />
                  <button disabled={waBusy} onClick={sendWhatsAppApi} className="px-3.5 py-2 rounded-xl bg-emerald-600 hover:bg-emerald-500 text-xs font-bold">API Send</button>
                  <button onClick={sendWhatsApp} className="px-3 py-2 rounded-xl bg-slate-800 hover:bg-slate-700 text-xs font-bold" title="Open in WhatsApp Web">Web</button>
                </div>
                {waNotice && <div className="text-[11px] text-amber-300 bg-slate-900 px-3 py-1.5 rounded-lg border border-slate-800">{waNotice}</div>}
              </div>'''
    if old_box not in html:
        raise RuntimeError("control.html mein WhatsApp box match nahi hua!")
    html = html.replace(old_box, new_box, 1)
    p.write_text(html, encoding="utf-8")
    print("control.html WaAPI UI update complete!")
