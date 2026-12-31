# -*- coding: utf-8 -*-
import re, py_compile
from pathlib import Path

mp = Path("backend/main.py")
mcode = mp.read_text(encoding="utf-8-sig").replace("\ufeff", "")
for mod, alias in [("telegram_bot_router", "_tbr"), ("connect_hub_router", "_chr")]:
    if mod not in mcode:
        mcode += f"\nimport {mod} as {alias}\napp.include_router({alias}.router)\n"
mp.write_text(mcode, encoding="utf-8")

for f in ["backend/telegram_bot_router.py", "backend/connect_hub_router.py", "backend/main.py"]:
    py_compile.compile(f, doraise=True)

idx = Path("frontend/index.html")
html = idx.read_text(encoding="utf-8-sig")

main_hub_comp = r'''    // === MAIN_CONNECT_HUB_START ===
    function MainConnectHubView() {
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
      const [xTok, setXTok] = React.useState("");
      const [liTok, setLiTok] = React.useState("");
      const [cloudUrl, setCloudUrl] = React.useState("");
      const [msg, setMsg] = React.useState("");
      const [busy, setBusy] = React.useState(false);

      const flash = (m) => { setMsg(m); setTimeout(() => setMsg(""), 3500); };

      const loadHub = async () => {
        try {
          const s = await fetch(`${API}/api/hub/status`).then(r => r.json());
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
          const r = await fetch(`${API}/api/hub/save`, {
            method: "POST", headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ channel, data })
          }).then(x => x.json());
          if (r.status) setHub(r.status);
          flash(okMsg || "✅ सेव हो गया!");
        } catch { flash("सेव करने में दिक्कत आई"); }
        setBusy(false);
      };

      const testTg = async () => {
        const r = await fetch(`${API}/api/hub/test/telegram`, { method: "POST" }).then(x => x.json());
        if (r.ok) { flash(`✅ Telegram Super Bot Live: @${r.username}`); loadHub(); }
        else flash(r.detail || "Telegram Token चेक करें");
      };

      const connectYt = async () => {
        flash("ब्राउज़र खुल रहा है — YouTube Google अकाउंट Allow करें...");
        const r = await fetch(`${API}/api/yt/connect`, { method: "POST" }).then(x => x.json());
        if (r.ok) { flash(`✅ YouTube Connected: ${r.status?.channel_title || "OK"}`); loadHub(); }
        else flash(r.detail || "YouTube OAuth fail hua");
      };

      const testDiscord = async () => {
        const r = await fetch(`${API}/api/hub/test/discord`, { method: "POST" }).then(x => x.json());
        flash(r.ok ? "✅ Discord पर टेस्ट मैसेज चला गया!" : (r.detail || "Discord error"));
      };

      if (!hub) return <div className="flex-1 flex items-center justify-center text-xs text-slate-400">Connect Hub लोड हो रहा है...</div>;

      const mobUrl = hub.mobile_remote?.cloud_url || hub.mobile_remote?.url;
      const qrSrc = `https://api.qrserver.com/v1/create-qr-code/?size=150x150&data=${encodeURIComponent(mobUrl)}`;

      return (
        <div className="flex-1 overflow-y-auto p-5 bg-[#050814] space-y-5 text-xs relative">
          {msg && <div className="fixed top-14 right-6 z-50 px-4 py-2 rounded-xl bg-emerald-600 text-white font-bold shadow-2xl">{msg}</div>}

          {/* HERO: DIRECT MOBILE REMOTE + QR */}
          <div className="p-5 rounded-3xl bg-gradient-to-r from-[#0b1530] via-[#101c3d] to-[#0a1329] border border-cyan-500/50 flex flex-wrap items-center justify-between gap-4 shadow-xl">
            <div className="space-y-2 max-w-2xl">
              <div className="flex items-center gap-2 flex-wrap">
                <span className="text-lg font-black text-white">🔗 Connect Hub & Mobile CEO Remote</span>
                <span className="px-2.5 py-0.5 rounded-full bg-emerald-600/25 border border-emerald-400/40 text-emerald-300 text-[10px] font-bold">● {hub.connected_count}/{hub.total_channels} Connected</span>
              </div>
              <div className="text-slate-300 leading-relaxed">
                अपने फोन से यह <b>QR Code</b> स्कैन करें — तुरंत मोबाइल ब्राउज़र पर पूरा <b>Gautam AI Remote</b> खुल जाएगा, या नीचे <b>Telegram Super Bot</b> कनेक्ट करके कहीं से भी पूरी कंपनी ऑपरेट करें।
              </div>
              <div className="flex flex-wrap items-center gap-2 pt-1">
                <code className="px-3 py-1.5 rounded-xl bg-black/60 border border-slate-700 text-cyan-300 font-mono text-[11px]">{mobUrl}</code>
                <button onClick={() => { navigator.clipboard?.writeText(mobUrl); flash("मोबाइल लिंक कॉपी हो गया!"); }} className="px-3 py-1.5 rounded-xl bg-cyan-600 hover:bg-cyan-500 text-white font-bold">Copy Link</button>
                <a href={mobUrl} target="_blank" className="px-3 py-1.5 rounded-xl bg-slate-800 hover:bg-slate-700 text-white font-bold">Open Preview</a>
              </div>
            </div>
            <div className="p-2.5 rounded-2xl bg-white shadow-lg shrink-0">
              <img src={qrSrc} alt="Mobile Remote QR" className="w-32 h-32 rounded-lg" />
            </div>
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
            {/* 1. TELEGRAM FULL-COMPANY SUPER BOT */}
            <div className="p-5 rounded-3xl bg-[#0a0f1f] border border-sky-500/50 space-y-3">
              <div className="flex justify-between items-center">
                <div className="text-sm font-black text-white">🤖 Telegram Full-Company Super Bot (100% Free)</div>
                <span className={`px-2.5 py-0.5 rounded-full text-[10px] font-bold ${hub.telegram.connected ? "bg-emerald-600/20 text-emerald-400" : "bg-amber-500/20 text-amber-300"}`}>
                  {hub.telegram.connected ? (hub.telegram.bot_username ? `@${hub.telegram.bot_username} ✓` : "Live ✓") : "Not Connected"}
                </span>
              </div>
              <div className="p-3 rounded-2xl bg-slate-950 border border-slate-800 text-[11px] text-slate-300 space-y-1">
                <div><b>1.</b> नीचे <b>Open @BotFather</b> दबाएं → <code>/newbot</code> भेजें → Bot Token कॉपी करें।</div>
                <div><b>2.</b> टोकन पेस्ट करके <b>Connect & Verify</b> दबाएं।</div>
                <div><b>3.</b> बॉट में <code>/start</code> भेजें — क्लिकेबल मेन्यू, <code>/voice</code>, <code>/thumb</code>, <code>/files</code>, <code>/broadcast</code> सब मोबाइल पर चलेंगे!</div>
              </div>
              <div className="flex gap-2">
                <input value={tgTok} onChange={e => setTgTok(e.target.value)} placeholder={`Telegram Bot Token (${hub.telegram.token_mask || "यहाँ पेस्ट करें"})`} className="flex-1 px-3 py-2 rounded-xl bg-slate-900 border border-slate-700 font-mono outline-none" />
                <input value={tgChat} onChange={e => setTgChat(e.target.value)} placeholder="Chat ID (ऑटो)" className="w-32 px-3 py-2 rounded-xl bg-slate-900 border border-slate-700 font-mono outline-none" />
              </div>
              <div className="flex flex-wrap gap-2">
                <a href="https://t.me/BotFather" target="_blank" className="px-3 py-2 rounded-xl bg-slate-800 hover:bg-slate-700 text-sky-300 font-bold">1. Open @BotFather ↗</a>
                <button disabled={busy} onClick={() => { saveCh("telegram", { token: tgTok, chat_id: tgChat }, "✅ Telegram Super Bot लाइव हो गया!"); setTgTok(""); }} className="px-3.5 py-2 rounded-xl bg-sky-600 hover:bg-sky-500 text-white font-bold">2. Connect & Verify</button>
                <button onClick={testTg} className="px-3 py-2 rounded-xl bg-emerald-600/25 border border-emerald-500/40 text-emerald-300 font-bold">Test</button>
                {hub.telegram.bot_link && <a href={hub.telegram.bot_link} target="_blank" className="px-3 py-2 rounded-xl bg-emerald-600 text-white font-bold">3. Open Bot ↗</a>}
              </div>
            </div>

            {/* 2. YOUTUBE STUDIO */}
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

            {/* 3. INSTAGRAM */}
            <div className="p-5 rounded-3xl bg-[#0a0f1f] border border-purple-500/40 space-y-3">
              <div className="flex justify-between items-center">
                <div className="text-sm font-black text-white">📸 Instagram Graph API</div>
                <span className={`px-2.5 py-0.5 rounded-full text-[10px] font-bold ${hub.instagram.connected ? "bg-emerald-600/20 text-emerald-400" : "bg-amber-500/20 text-amber-300"}`}>{hub.instagram.connected ? "Connected ✓" : "Not Connected"}</span>
              </div>
              <div className="grid grid-cols-2 gap-2">
                <input value={igUid} onChange={e => setIgUid(e.target.value)} placeholder="Instagram Business ID" className="px-3 py-2 rounded-xl bg-slate-900 border border-slate-700 outline-none" />
                <input value={igTok} onChange={e => setIgTok(e.target.value)} placeholder={`Access Token (${hub.instagram.token_mask || "Not Set"})`} className="px-3 py-2 rounded-xl bg-slate-900 border border-slate-700 font-mono outline-none" />
              </div>
              <button disabled={busy} onClick={() => { saveCh("instagram", { user_id: igUid, token: igTok }, "✅ Instagram सेव हो गया!"); setIgTok(""); }} className="px-4 py-2 rounded-xl bg-purple-600 hover:bg-purple-500 text-white font-bold">Save Instagram</button>
            </div>

            {/* 4. WHATSAPP */}
            <div className="p-5 rounded-3xl bg-[#0a0f1f] border border-emerald-500/40 space-y-3">
              <div className="flex justify-between items-center">
                <div className="text-sm font-black text-white">💬 WhatsApp (Free Direct + Cloud API)</div>
                <span className={`px-2.5 py-0.5 rounded-full text-[10px] font-bold ${(hub.whatsapp.direct_number || hub.whatsapp.cloud_connected) ? "bg-emerald-600/20 text-emerald-400" : "bg-slate-800 text-slate-400"}`}>
                  {hub.whatsapp.cloud_connected ? "Cloud API ✓" : hub.whatsapp.direct_number ? "Direct Ready ✓" : "Not Set"}
                </span>
              </div>
              <div className="flex gap-2">
                <input value={waDirect} onChange={e => setWaDirect(e.target.value)} placeholder="WhatsApp नंबर (91XXXXXXXXXX)" className="flex-1 px-3 py-2 rounded-xl bg-slate-900 border border-slate-700 font-mono outline-none" />
                {waDirect && <a href={`https://wa.me/${waDirect.replace(/[^0-9]/g, "")}?text=${encodeURIComponent("Gautam AI Corp Ready!")}`} target="_blank" className="px-3 py-2 rounded-xl bg-emerald-600 text-white font-bold">Test ↗</a>}
              </div>
              <div className="grid grid-cols-2 gap-2">
                <input value={waPid} onChange={e => setWaPid(e.target.value)} placeholder="Phone Number ID (Optional)" className="px-3 py-2 rounded-xl bg-slate-900 border border-slate-700 font-mono outline-none" />
                <input value={waTok} onChange={e => setWaTok(e.target.value)} placeholder="Cloud Token (Optional)" className="px-3 py-2 rounded-xl bg-slate-900 border border-slate-700 font-mono outline-none" />
              </div>
              <button disabled={busy} onClick={() => { saveCh("whatsapp", { direct_number: waDirect, phone_id: waPid, token: waTok }, "✅ WhatsApp सेव हो गया!"); setWaTok(""); }} className="px-4 py-2 rounded-xl bg-emerald-600 hover:bg-emerald-500 text-white font-bold">Save WhatsApp</button>
            </div>

            {/* 5. FACEBOOK & DISCORD */}
            <div className="p-5 rounded-3xl bg-[#0a0f1f] border border-blue-500/40 space-y-3">
              <div className="text-sm font-black text-white">📘 Facebook Page & 🎮 Discord Webhook</div>
              <div className="grid grid-cols-2 gap-2">
                <input value={fbPid} onChange={e => setFbPid(e.target.value)} placeholder="Facebook Page ID" className="px-3 py-2 rounded-xl bg-slate-900 border border-slate-700 outline-none" />
                <input value={fbTok} onChange={e => setFbTok(e.target.value)} placeholder="Facebook Page Token" className="px-3 py-2 rounded-xl bg-slate-900 border border-slate-700 font-mono outline-none" />
              </div>
              <input value={dcHook} onChange={e => setDcHook(e.target.value)} placeholder={`Discord Webhook URL (${hub.discord.mask || "Optional"})`} className="w-full px-3 py-2 rounded-xl bg-slate-900 border border-slate-700 font-mono outline-none" />
              <div className="flex flex-wrap gap-2">
                <button onClick={() => { saveCh("facebook", { page_id: fbPid, token: fbTok }, "✅ Facebook सेव!"); setFbTok(""); }} className="px-3.5 py-2 rounded-xl bg-blue-600 text-white font-bold">Save Facebook</button>
                <button onClick={() => { saveCh("discord", { webhook: dcHook }, "✅ Discord सेव!"); setDcHook(""); }} className="px-3.5 py-2 rounded-xl bg-indigo-600 text-white font-bold">Save Discord</button>
                <button onClick={testDiscord} className="px-3 py-2 rounded-xl bg-slate-800 hover:bg-slate-700 font-bold">Test Discord</button>
              </div>
            </div>

            {/* 6. GMAIL, X/TWITTER, LINKEDIN & 24x7 CLOUD URL */}
            <div className="p-5 rounded-3xl bg-[#0a0f1f] border border-slate-700 space-y-3">
              <div className="text-sm font-black text-white">📧 Gmail, 🐦 X, 💼 LinkedIn & ☁ 24×7 Cloud URL</div>
              <div className="grid grid-cols-2 gap-2">
                <input value={gmAddr} onChange={e => setGmAddr(e.target.value)} placeholder="Gmail Address" className="px-3 py-2 rounded-xl bg-slate-900 border border-slate-700 outline-none" />
                <input value={gmPass} onChange={e => setGmPass(e.target.value)} type="password" placeholder="Gmail App Password" className="px-3 py-2 rounded-xl bg-slate-900 border border-slate-700 outline-none" />
              </div>
              <div className="grid grid-cols-2 gap-2">
                <input value={xTok} onChange={e => setXTok(e.target.value)} placeholder={`X / Twitter Bearer Token (${hub.social_extra?.x_connected ? "Saved ✓" : "Optional"})`} className="px-3 py-2 rounded-xl bg-slate-900 border border-slate-700 font-mono outline-none" />
                <input value={liTok} onChange={e => setLiTok(e.target.value)} placeholder={`LinkedIn Token (${hub.social_extra?.li_connected ? "Saved ✓" : "Optional"})`} className="px-3 py-2 rounded-xl bg-slate-900 border border-slate-700 font-mono outline-none" />
              </div>
              <input value={cloudUrl} onChange={e => setCloudUrl(e.target.value)} placeholder="24×7 Cloud URL (Render / VPS URL — Optional)" className="w-full px-3 py-2 rounded-xl bg-slate-900 border border-slate-700 font-mono outline-none" />
              <div className="flex flex-wrap gap-2">
                <button onClick={() => { saveCh("gmail", { address: gmAddr, app_password: gmPass }, "✅ Gmail सेव!"); setGmPass(""); }} className="px-3 py-1.5 rounded-xl bg-amber-500 text-black font-bold">Save Gmail</button>
                <button onClick={() => { saveCh("social_extra", { x_token: xTok, li_token: liTok }, "✅ X / LinkedIn सेव!"); setXTok(""); setLiTok(""); }} className="px-3 py-1.5 rounded-xl bg-sky-700 text-white font-bold">Save X/LI</button>
                <button onClick={() => saveCh("cloud", { cloud_url: cloudUrl }, "✅ 24×7 Cloud URL सेव!")} className="px-3 py-1.5 rounded-xl bg-emerald-600 text-white font-bold">Save Cloud</button>
              </div>
            </div>
          </div>
        </div>
      );
    }
    // === MAIN_CONNECT_HUB_END ==='''

if "// === MAIN_CONNECT_HUB_START ===" in html:
    html = re.sub(r'// === MAIN_CONNECT_HUB_START ===[\s\S]*?// === MAIN_CONNECT_HUB_END ===', lambda m: main_hub_comp.strip(), html, count=1)
else:
    html = html.replace("    function App() {", main_hub_comp + "\n\n    function App() {", 1)

# Add "🔗 Connect & Mobile" directly into the MAIN LEFT SIDEBAR
if '["connecthub"' not in html:
    html = html.replace(
        '["settings","⚙", "API & Budget"]',
        '["connecthub","🔗", "Connect & Mobile"],\n                ["settings","⚙", "API & Budget"]',
        1
    )

# Render MainConnectHubView when tab === "connecthub"
if 'tab === "connecthub"' not in html:
    html = html.replace(
        '{tab === "settings" &&',
        '{tab === "connecthub" && <MainConnectHubView />}\n            {tab === "settings" &&',
        1
    )

idx.write_text(html, encoding="utf-8")
print("DONE! Main Sidebar '🔗 Connect & Mobile' + Full Telegram Super Bot installed!")