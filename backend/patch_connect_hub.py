# -*- coding: utf-8 -*-
import re, py_compile
from pathlib import Path

mp = Path("backend/main.py")
mcode = mp.read_text(encoding="utf-8-sig").replace("\ufeff", "")
if "connect_hub_router" not in mcode:
    mcode += "\nimport connect_hub_router as _chr\napp.include_router(_chr.router)\n"
mp.write_text(mcode, encoding="utf-8")

py_compile.compile("backend/connect_hub_router.py", doraise=True)
py_compile.compile("backend/main.py", doraise=True)

o3d = Path("frontend/office3d.html")
html = o3d.read_text(encoding="utf-8-sig")

# Rename tab label to "🔗 Connect Hub"
html = html.replace('["social",    "🔗 Insta & YT"],', '["social",    "🔗 Connect Hub"],')

hub_comp = r'''    // === CONNECT_HUB_PANEL_START ===
    function ConnectHubPanel({ apiBase, onFlash }) {
      const [hub, setHub] = React.useState(null);
      const [tgTok, setTgTok] = React.useState("");
      const [tgChat, setTgChat] = React.useState("");
      const [waDirect, setWaDirect] = React.useState("");
      const [waPid, setWaPid] = React.useState("");
      const [waTok, setWaTok] = React.useState("");
      const [igUid, setIgUid] = React.useState("");
      const [igTok, setIgTok] = React.useState("");
      const [ytPath, setYtPath] = React.useState("");
      const [fbPid, setFbPid] = React.useState("");
      const [fbTok, setFbTok] = React.useState("");
      const [dcHook, setDcHook] = React.useState("");
      const [gmAddr, setGmAddr] = React.useState("");
      const [gmPass, setGmPass] = React.useState("");
      const [cloudUrl, setCloudUrl] = React.useState("");
      const [busy, setBusy] = React.useState(false);

      const loadHub = async () => {
        try {
          const s = await fetch(`${apiBase}/api/hub/status`).then(r => r.json());
          setHub(s);
          if (!tgChat && s.telegram?.chat_id) setTgChat(s.telegram.chat_id);
          if (!waDirect && s.whatsapp?.direct_number) setWaDirect(s.whatsapp.direct_number);
          if (!waPid && s.whatsapp?.phone_id) setWaPid(s.whatsapp.phone_id);
          if (!igUid && s.instagram?.user_id) setIgUid(s.instagram.user_id);
          if (!ytPath && s.youtube?.secret_path) setYtPath(s.youtube.secret_path);
          if (!fbPid && s.facebook?.page_id) setFbPid(s.facebook.page_id);
          if (!gmAddr && s.gmail?.address) setGmAddr(s.gmail.address);
          if (!cloudUrl && s.mobile_remote?.cloud_url) setCloudUrl(s.mobile_remote.cloud_url);
        } catch {}
      };
      React.useEffect(() => { loadHub(); }, []);

      const saveCh = async (channel, data, okMsg) => {
        setBusy(true);
        try {
          const r = await fetch(`${apiBase}/api/hub/save`, {
            method: "POST", headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ channel, data })
          }).then(x => x.json());
          if (r.status) setHub(r.status);
          onFlash(okMsg || "सेव हो गया!");
        } catch { onFlash("सेव करने में दिक्कत आई"); }
        setBusy(false);
      };

      const testTg = async () => {
        const r = await fetch(`${apiBase}/api/hub/test/telegram`, { method: "POST" }).then(x => x.json());
        if (r.ok) { onFlash(`✅ Telegram Bot Ready: @${r.username}`); loadHub(); }
        else onFlash(r.detail || "Telegram test fail hua");
      };

      const testDiscord = async () => {
        const r = await fetch(`${apiBase}/api/hub/test/discord`, { method: "POST" }).then(x => x.json());
        onFlash(r.ok ? "✅ Discord पर टेस्ट मैसेज भेज दिया गया!" : (r.detail || "Discord error"));
      };

      const connectYt = async () => {
        onFlash("ब्राउज़र खुल रहा है — YouTube Google अकाउंट Allow करें...");
        const r = await fetch(`${apiBase}/api/yt/connect`, { method: "POST" }).then(x => x.json());
        if (r.ok) { onFlash(`✅ YouTube Connected: ${r.status?.channel_title || "OK"}`); loadHub(); }
        else onFlash(r.detail || "YouTube OAuth fail hua");
      };

      if (!hub) return <div className="flex-1 flex items-center justify-center text-xs text-slate-400">Connect Hub लोड हो रहा है...</div>;

      const mobUrl = hub.mobile_remote?.cloud_url || hub.mobile_remote?.url;
      const qrSrc = `https://api.qrserver.com/v1/create-qr-code/?size=150x150&data=${encodeURIComponent(mobUrl)}`;

      return (
        <div className="flex-1 overflow-y-auto p-5 max-w-6xl mx-auto w-full space-y-5 text-xs">
          {/* HERO: DIRECT MOBILE REMOTE + QR SCAN */}
          <div className="p-5 rounded-3xl bg-gradient-to-r from-[#0b1530] via-[#101c3d] to-[#0a1329] border border-cyan-500/50 flex flex-wrap items-center justify-between gap-4 shadow-xl">
            <div className="space-y-2 max-w-xl">
              <div className="flex items-center gap-2">
                <span className="text-lg font-black text-white">📱 Direct Mobile CEO Remote</span>
                <span className="px-2.5 py-0.5 rounded-full bg-emerald-600/25 border border-emerald-400/40 text-emerald-300 text-[10px] font-bold">● {hub.connected_count}/{hub.total_channels} Connected</span>
              </div>
              <div className="text-slate-300 leading-relaxed">
                अपने मोबाइल के कैमरे से यह <b>QR Code</b> स्कैन करें (लैपटॉप और फोन एक ही Wi-Fi/हॉटस्पॉट पर हों) — तुरंत मोबाइल ब्राउज़र से पूरा ऑफिस, चैट, थंबनेल और फाइलें ऑपरेट करें!
              </div>
              <div className="flex flex-wrap items-center gap-2 pt-1">
                <code className="px-3 py-1.5 rounded-xl bg-black/60 border border-slate-700 text-cyan-300 font-mono text-[11px]">{mobUrl}</code>
                <button onClick={() => { navigator.clipboard?.writeText(mobUrl); onFlash("मोबाइल लिंक कॉपी हो गया!"); }} className="px-3 py-1.5 rounded-xl bg-cyan-600 hover:bg-cyan-500 text-white font-bold">Copy Link</button>
                <a href={mobUrl} target="_blank" className="px-3 py-1.5 rounded-xl bg-slate-800 hover:bg-slate-700 text-white font-bold">Open Preview</a>
              </div>
            </div>
            <div className="p-2.5 rounded-2xl bg-white shadow-lg shrink-0">
              <img src={qrSrc} alt="Mobile Remote QR" className="w-32 h-32 rounded-lg" />
            </div>
          </div>

          {/* 2-COLUMN GRID FOR ALL PLATFORMS */}
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
            {/* 1. TELEGRAM EASY DIRECT BOT */}
            <div className="p-5 rounded-3xl bg-[#0a0f1f] border border-sky-500/40 space-y-3">
              <div className="flex justify-between items-center">
                <div className="text-sm font-black text-white">🤖 Telegram Direct Bot (100% Free · आसान सेटअप)</div>
                <span className={`px-2.5 py-0.5 rounded-full text-[10px] font-bold ${hub.telegram.connected ? "bg-emerald-600/20 text-emerald-400" : "bg-amber-500/20 text-amber-300"}`}>
                  {hub.telegram.connected ? (hub.telegram.bot_username ? `@${hub.telegram.bot_username} ✓` : "Connected ✓") : "Not Connected"}
                </span>
              </div>
              <div className="p-3 rounded-2xl bg-slate-950 border border-slate-800 text-[11px] text-slate-300 space-y-1">
                <div><b>Step 1:</b> नीचे <b>Open @BotFather</b> दबाएं → <code>/newbot</code> भेजें → नाम रखें।</div>
                <div><b>Step 2:</b> मिला हुआ <b>Bot Token</b> नीचे पेस्ट करके <b>Connect & Verify</b> दबाएं।</div>
                <div><b>Step 3:</b> सीधे अपने बॉट लिंक पर क्लिक करके <code>/start</code> या <code>/thumb</code> भेजें!</div>
              </div>
              <div className="flex gap-2">
                <input value={tgTok} onChange={e => setTgTok(e.target.value)} placeholder={`Bot Token (${hub.telegram.token_mask || "यहाँ पेस्ट करें"})`} className="flex-1 px-3 py-2 rounded-xl bg-slate-900 border border-slate-700 font-mono outline-none" />
                <input value={tgChat} onChange={e => setTgChat(e.target.value)} placeholder="Chat ID (ऑटो)" className="w-32 px-3 py-2 rounded-xl bg-slate-900 border border-slate-700 font-mono outline-none" />
              </div>
              <div className="flex flex-wrap gap-2">
                <a href="https://t.me/BotFather" target="_blank" className="px-3 py-2 rounded-xl bg-slate-800 hover:bg-slate-700 text-sky-300 font-bold">1. Open @BotFather ↗</a>
                <button disabled={busy} onClick={() => { saveCh("telegram", { token: tgTok, chat_id: tgChat }, "✅ Telegram Bot कनेक्ट हो गया!"); setTgTok(""); }} className="px-3.5 py-2 rounded-xl bg-sky-600 hover:bg-sky-500 text-white font-bold">2. Connect & Verify</button>
                <button onClick={testTg} className="px-3 py-2 rounded-xl bg-emerald-600/25 border border-emerald-500/40 text-emerald-300 font-bold">Test Bot</button>
                {hub.telegram.bot_link && (
                  <a href={hub.telegram.bot_link} target="_blank" className="px-3 py-2 rounded-xl bg-emerald-600 text-white font-bold">3. Open My Bot ↗</a>
                )}
              </div>
            </div>

            {/* 2. WHATSAPP DUAL MODE (FREE DIRECT + CLOUD API) */}
            <div className="p-5 rounded-3xl bg-[#0a0f1f] border border-emerald-500/40 space-y-3">
              <div className="flex justify-between items-center">
                <div className="text-sm font-black text-white">💬 WhatsApp Connect (Free Direct + Cloud API)</div>
                <span className={`px-2.5 py-0.5 rounded-full text-[10px] font-bold ${(hub.whatsapp.direct_number || hub.whatsapp.cloud_connected) ? "bg-emerald-600/20 text-emerald-400" : "bg-slate-800 text-slate-400"}`}>
                  {hub.whatsapp.cloud_connected ? "Cloud API ✓" : hub.whatsapp.direct_number ? "Direct Ready ✓" : "Not Set"}
                </span>
              </div>
              <div className="flex gap-2">
                <input value={waDirect} onChange={e => setWaDirect(e.target.value)} placeholder="अपना WhatsApp नंबर (जैसे 918999268120) — Free Direct" className="flex-1 px-3 py-2 rounded-xl bg-slate-900 border border-slate-700 font-mono outline-none" />
                {waDirect && (
                  <a href={`https://wa.me/${waDirect.replace(/[^0-9]/g, "")}?text=${encodeURIComponent("Gautam AI Corporation रिपोर्ट रेडी है!")}`} target="_blank" className="px-3 py-2 rounded-xl bg-emerald-600 text-white font-bold shrink-0">Test Chat ↗</a>
                )}
              </div>
              <div className="grid grid-cols-2 gap-2">
                <input value={waPid} onChange={e => setWaPid(e.target.value)} placeholder="Cloud Phone Number ID (Optional)" className="px-3 py-2 rounded-xl bg-slate-900 border border-slate-700 font-mono outline-none" />
                <input value={waTok} onChange={e => setWaTok(e.target.value)} placeholder={`Cloud Token (${hub.whatsapp.token_mask || "Optional"})`} className="px-3 py-2 rounded-xl bg-slate-900 border border-slate-700 font-mono outline-none" />
              </div>
              <button disabled={busy} onClick={() => { saveCh("whatsapp", { direct_number: waDirect, phone_id: waPid, token: waTok }, "✅ WhatsApp सेटिंग सेव हो गई!"); setWaTok(""); }} className="px-4 py-2 rounded-xl bg-emerald-600 hover:bg-emerald-500 text-white font-bold">Save WhatsApp</button>
            </div>

            {/* 3. YOUTUBE STUDIO OAUTH 2.0 */}
            <div className="p-5 rounded-3xl bg-[#0a0f1f] border border-red-500/40 space-y-3">
              <div className="flex justify-between items-center">
                <div className="text-sm font-black text-white">▶ YouTube Studio Direct Upload (OAuth 2.0)</div>
                <span className={`px-2.5 py-0.5 rounded-full text-[10px] font-bold ${hub.youtube.connected ? "bg-emerald-600/20 text-emerald-400" : hub.youtube.secret_exists ? "bg-cyan-600/20 text-cyan-300" : "bg-red-500/20 text-red-300"}`}>
                  {hub.youtube.connected ? "Channel Connected ✓" : hub.youtube.secret_exists ? "client_secret.json Ready ✓" : "JSON Missing"}
                </span>
              </div>
              <input value={ytPath} onChange={e => setYtPath(e.target.value)} className="w-full px-3 py-2 rounded-xl bg-slate-900 border border-slate-700 font-mono outline-none" />
              <div className="flex flex-wrap gap-2">
                <button onClick={() => saveCh("youtube", { secret_path: ytPath }, "YouTube path verified!")} className="px-3.5 py-2 rounded-xl bg-slate-800 hover:bg-slate-700 font-bold">Verify Path</button>
                <button onClick={connectYt} className="px-4 py-2 rounded-xl bg-red-600 hover:bg-red-500 text-white font-bold">▶ Auto Connect YouTube</button>
              </div>
            </div>

            {/* 4. INSTAGRAM GRAPH API */}
            <div className="p-5 rounded-3xl bg-[#0a0f1f] border border-purple-500/40 space-y-3">
              <div className="flex justify-between items-center">
                <div className="text-sm font-black text-white">📸 Instagram Graph API Connect</div>
                <span className={`px-2.5 py-0.5 rounded-full text-[10px] font-bold ${hub.instagram.connected ? "bg-emerald-600/20 text-emerald-400" : "bg-amber-500/20 text-amber-300"}`}>
                  {hub.instagram.connected ? "Connected ✓" : "Not Connected"}
                </span>
              </div>
              <div className="grid grid-cols-2 gap-2">
                <input value={igUid} onChange={e => setIgUid(e.target.value)} placeholder="Instagram Business ID..." className="px-3 py-2 rounded-xl bg-slate-900 border border-slate-700 outline-none" />
                <input value={igTok} onChange={e => setIgTok(e.target.value)} placeholder={`Access Token (${hub.instagram.token_mask || "Not Set"})`} className="px-3 py-2 rounded-xl bg-slate-900 border border-slate-700 font-mono outline-none" />
              </div>
              <button disabled={busy} onClick={() => { saveCh("instagram", { user_id: igUid, token: igTok }, "✅ Instagram सेव हो गया!"); setIgTok(""); }} className="px-4 py-2 rounded-xl bg-purple-600 hover:bg-purple-500 text-white font-bold">Save Instagram</button>
            </div>

            {/* 5. DISCORD WEBHOOK (INSTANT ALERTS) */}
            <div className="p-5 rounded-3xl bg-[#0a0f1f] border border-indigo-500/40 space-y-3">
              <div className="flex justify-between items-center">
                <div className="text-sm font-black text-white">🎮 Discord Instant Alerts (100% Free)</div>
                <span className={`px-2.5 py-0.5 rounded-full text-[10px] font-bold ${hub.discord.connected ? "bg-emerald-600/20 text-emerald-400" : "bg-slate-800 text-slate-400"}`}>{hub.discord.connected ? "Connected ✓" : "Optional"}</span>
              </div>
              <input value={dcHook} onChange={e => setDcHook(e.target.value)} placeholder={`Discord Webhook URL (${hub.discord.mask || "https://discord.com/api/webhooks/..."})`} className="w-full px-3 py-2 rounded-xl bg-slate-900 border border-slate-700 font-mono outline-none" />
              <div className="flex gap-2">
                <button onClick={() => { saveCh("discord", { webhook: dcHook }, "✅ Discord Webhook सेव!"); setDcHook(""); }} className="px-4 py-2 rounded-xl bg-indigo-600 hover:bg-indigo-500 text-white font-bold">Save Webhook</button>
                <button onClick={testDiscord} className="px-3.5 py-2 rounded-xl bg-slate-800 hover:bg-slate-700 font-bold">Send Test Ping</button>
              </div>
            </div>

            {/* 6. FACEBOOK PAGE + GMAIL + 24x7 CLOUD URL */}
            <div className="p-5 rounded-3xl bg-[#0a0f1f] border border-slate-700 space-y-3">
              <div className="text-sm font-black text-white">🌐 Extra: Facebook, Gmail & 24×7 Cloud URL</div>
              <div className="grid grid-cols-2 gap-2">
                <input value={fbPid} onChange={e => setFbPid(e.target.value)} placeholder="Facebook Page ID" className="px-3 py-2 rounded-xl bg-slate-900 border border-slate-700 outline-none" />
                <input value={fbTok} onChange={e => setFbTok(e.target.value)} placeholder="Facebook Page Token" className="px-3 py-2 rounded-xl bg-slate-900 border border-slate-700 font-mono outline-none" />
              </div>
              <div className="grid grid-cols-2 gap-2">
                <input value={gmAddr} onChange={e => setGmAddr(e.target.value)} placeholder="Gmail Address" className="px-3 py-2 rounded-xl bg-slate-900 border border-slate-700 outline-none" />
                <input value={gmPass} onChange={e => setGmPass(e.target.value)} type="password" placeholder="Gmail App Password" className="px-3 py-2 rounded-xl bg-slate-900 border border-slate-700 outline-none" />
              </div>
              <input value={cloudUrl} onChange={e => setCloudUrl(e.target.value)} placeholder="24×7 Cloud URL (Render / Railway URL — Optional)" className="w-full px-3 py-2 rounded-xl bg-slate-900 border border-slate-700 font-mono outline-none" />
              <div className="flex flex-wrap gap-2">
                <button onClick={() => { saveCh("facebook", { page_id: fbPid, token: fbTok }, "✅ Facebook सेव!"); setFbTok(""); }} className="px-3 py-1.5 rounded-xl bg-blue-600 text-white font-bold">Save FB</button>
                <button onClick={() => { saveCh("gmail", { address: gmAddr, app_password: gmPass }, "✅ Gmail सेव!"); setGmPass(""); }} className="px-3 py-1.5 rounded-xl bg-amber-500 text-black font-bold">Save Gmail</button>
                <button onClick={() => saveCh("cloud", { cloud_url: cloudUrl }, "✅ 24×7 Cloud URL सेव!")} className="px-3 py-1.5 rounded-xl bg-emerald-600 text-white font-bold">Save Cloud URL</button>
              </div>
            </div>
          </div>
        </div>
      );
    }
    // === CONNECT_HUB_PANEL_END ==='''

if "// === CONNECT_HUB_PANEL_START ===" in html:
    html = re.sub(r'// === CONNECT_HUB_PANEL_START ===[\s\S]*?// === CONNECT_HUB_PANEL_END ===', lambda m: hub_comp.strip(), html, count=1)
else:
    html = html.replace("    function Office3DApp() {", hub_comp + "\n\n    function Office3DApp() {", 1)

# Replace TAB 6 with <ConnectHubPanel />
tab6_pat = re.compile(r'\{\/\* TAB 6: INSTAGRAM & YOUTUBE UPLOAD CONNECT \*\/\}[\s\S]*?(?=\{\/\* TAB 5: SKILLS & ROSTER)')
if tab6_pat.search(html):
    html = tab6_pat.sub('{/* TAB 6: CONNECT HUB & MOBILE REMOTE */}\n          {tab === "social" && <ConnectHubPanel apiBase={API} onFlash={flash} />}\n\n          ', html, count=1)
else:
    raise RuntimeError("TAB 6 block nahi mila!")

o3d.write_text(html, encoding="utf-8")
print("DONE! Connect Hub + Direct Mobile Remote (QR) + Easy Telegram + Extras Ready!")