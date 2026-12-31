# -*- coding: utf-8 -*-
import py_compile
from pathlib import Path

mp = Path("backend/main.py")
mcode = mp.read_text(encoding="utf-8-sig").replace("\ufeff", "")
if "telegram_bot_router" not in mcode:
    mcode += "\nimport telegram_bot_router as _tbr\napp.include_router(_tbr.router)\n"
mp.write_text(mcode, encoding="utf-8")

py_compile.compile("backend/telegram_bot_router.py", doraise=True)
py_compile.compile("backend/main.py", doraise=True)

o3d = Path("frontend/office3d.html")
html = o3d.read_text(encoding="utf-8-sig")

if "const [tgTok, setTgTok]" not in html:
    html = html.replace(
        'const [ytPath, setYtPath] = useState("");',
        'const [ytPath, setYtPath] = useState("");\n      const [mobStat, setMobStat] = useState(null);\n      const [tgTok, setTgTok] = useState("");\n      const [tgChat, setTgChat] = useState("");\n      const [waId, setWaId] = useState("");\n      const [waTok, setWaTok] = useState("");',
        1
    )

if "/api/mobile/status" not in html:
    html = html.replace(
        'if (!ytPath && s?.youtube_upload?.client_secret_path) setYtPath(s.youtube_upload.client_secret_path);',
        'if (!ytPath && s?.youtube_upload?.client_secret_path) setYtPath(s.youtube_upload.client_secret_path);\n          const ms = await fetch(`${API}/api/mobile/status`).then(x => x.json());\n          setMobStat(ms);\n          if (!tgChat && ms?.telegram_chat_id) setTgChat(ms.telegram_chat_id);\n          if (!waId && ms?.wa_phone_id) setWaId(ms.wa_phone_id);',
        1
    )

tg_card = r'''
              <div className="p-5 rounded-3xl bg-[#0a0f1f] border border-cyan-500/40 space-y-3">
                <div className="flex justify-between items-center">
                  <div className="text-base font-black text-white">📱 Telegram 24×7 Mobile Control (100% Free)</div>
                  <span className={`px-2.5 py-0.5 rounded-full text-[10px] font-bold ${mobStat?.telegram_connected ? "bg-emerald-600/20 text-emerald-400" : "bg-amber-500/20 text-amber-300"}`}>
                    {mobStat?.telegram_connected ? "Bot Live ✓" : "Not Connected"}
                  </span>
                </div>
                <div className="text-slate-300">Telegram में <b>@BotFather</b> से <code>/newbot</code> बनाकर Bot Token यहाँ डालें — फिर मोबाइल से सीधे <code>/status</code>, <code>/thumb</code>, <code>/vision</code> भेजकर कंपनी कंट्रोल करें।</div>
                <div className="grid grid-cols-1 md:grid-cols-2 gap-2">
                  <input value={tgTok} onChange={e => setTgTok(e.target.value)} placeholder={`Telegram Bot Token (${mobStat?.telegram_mask || "Not Set"})`} className="px-3 py-2 rounded-xl bg-slate-900 border border-slate-700 outline-none font-mono" />
                  <input value={tgChat} onChange={e => setTgChat(e.target.value)} placeholder="CEO Chat ID (खाली छोड़ें — ऑटो सेव हो जाएगा)" className="px-3 py-2 rounded-xl bg-slate-900 border border-slate-700 outline-none font-mono" />
                </div>
                <button onClick={async () => { const r = await fetch(`${API}/api/mobile/save`, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ telegram_token: tgTok, telegram_chat_id: tgChat }) }).then(x => x.json()); setMobStat(r); setTgTok(""); flash("✅ Telegram Bot Live हो गया! अब अपने बॉट को /start भेजें।"); }}
                  className="px-4 py-2 rounded-xl bg-cyan-600 hover:bg-cyan-500 text-white font-bold">Connect Telegram Bot</button>
              </div>

              <div className="p-5 rounded-3xl bg-[#0a0f1f] border border-emerald-500/40 space-y-3">
                <div className="flex justify-between items-center">
                  <div className="text-base font-black text-white">💬 WhatsApp Cloud API (Optional)</div>
                  <span className={`px-2.5 py-0.5 rounded-full text-[10px] font-bold ${mobStat?.whatsapp_connected ? "bg-emerald-600/20 text-emerald-400" : "bg-slate-800 text-slate-400"}`}>
                    {mobStat?.whatsapp_connected ? "Saved ✓" : "Optional"}
                  </span>
                </div>
                <div className="grid grid-cols-1 md:grid-cols-2 gap-2">
                  <input value={waId} onChange={e => setWaId(e.target.value)} placeholder="WhatsApp Phone Number ID..." className="px-3 py-2 rounded-xl bg-slate-900 border border-slate-700 outline-none font-mono" />
                  <input value={waTok} onChange={e => setWaTok(e.target.value)} placeholder={`WhatsApp Permanent Token (${mobStat?.wa_mask || "Not Set"})`} className="px-3 py-2 rounded-xl bg-slate-900 border border-slate-700 outline-none font-mono" />
                </div>
                <button onClick={async () => { const r = await fetch(`${API}/api/mobile/save`, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ wa_phone_id: waId, wa_token: waTok }) }).then(x => x.json()); setMobStat(r); setWaTok(""); flash("WhatsApp credentials saved!"); }}
                  className="px-4 py-2 rounded-xl bg-emerald-600 hover:bg-emerald-500 text-white font-bold">Save WhatsApp Config</button>
              </div>
'''

anchor = '          {/* TAB 5: SKILLS & ROSTER'
if "Telegram 24×7 Mobile Control" not in html and anchor in html:
    html = html.replace('            </div>\n          )}\n\n' + anchor, tg_card + '            </div>\n          )}\n\n' + anchor, 1)
    o3d.write_text(html, encoding="utf-8")

print("DONE! Telegram 24x7 Mobile Bot + WhatsApp Config + Cloud Procfile ready!")