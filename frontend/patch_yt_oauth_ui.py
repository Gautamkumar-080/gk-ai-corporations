# -*- coding: utf-8 -*-
from pathlib import Path

p = Path("frontend/control.html")
html = p.read_text(encoding="utf-8")

if "ytOauth" not in html:
    st_anchor = 'const [ytErr, setYtErr] = useState("");'
    st_add = '''const [ytErr, setYtErr] = useState("");
      const [ytOauth, setYtOauth] = useState({ secret_ready: false, connected: false, channel: null });
      const [ytOauthMsg, setYtOauthMsg] = useState("");
      const [ytOauthBusy, setYtOauthBusy] = useState(false);
      const [pcVideos, setPcVideos] = useState([]);
      const [ytUp, setYtUp] = useState({ file_path: "", title: "", description: "", tags: "", privacy: "private" });'''
    if st_anchor not in html:
        raise RuntimeError("control.html mein ytErr state nahi mili!")
    html = html.replace(st_anchor, st_add, 1)

    fn_anchor = 'const fmtNum = (n) => Number(n || 0).toLocaleString("en-IN");'
    fn_add = '''const loadYtOauth = async () => {
        try {
          const [st, vids] = await Promise.all([
            fetch(`${API}/api/youtube/oauth/status`).then(r => r.json()),
            fetch(`${API}/api/youtube/local-videos`).then(r => r.json())
          ]);
          setYtOauth(st);
          setPcVideos(vids.items || []);
        } catch {}
      };
      useEffect(() => { loadYtOauth(); }, []);

      const connectMyYt = async () => {
        setYtOauthBusy(true);
        setYtOauthMsg("Browser mein Google login khul raha hai — apna YouTube account choose karke Allow dabayein...");
        try {
          const r = await fetch(`${API}/api/youtube/oauth/connect`, { method: "POST" }).then(x => x.json());
          setYtOauthMsg((r.ok ? "OK: " : "Error: ") + (r.detail || ""));
          await loadYtOauth();
          loadSystem();
        } catch (err) {
          setYtOauthMsg("Error: " + err.message);
        }
        setYtOauthBusy(false);
      };

      const disconnectMyYt = async () => {
        await fetch(`${API}/api/youtube/oauth/disconnect`, { method: "POST" });
        setYtOauthMsg("Channel disconnect ho gaya.");
        loadYtOauth();
      };

      const uploadToYt = async () => {
        if (!ytUp.file_path.trim() || !ytUp.title.trim()) {
          setYtOauthMsg("Video file aur Title dono zaroori hain.");
          return;
        }
        setYtOauthBusy(true);
        setYtOauthMsg("Video YouTube par upload ho raha hai, thoda wait karein...");
        try {
          const r = await fetch(`${API}/api/youtube/oauth/upload`, {
            method: "POST", headers: { "Content-Type": "application/json" },
            body: JSON.stringify(ytUp)
          }).then(x => x.json());
          setYtOauthMsg((r.ok ? "SUCCESS: " : "Error: ") + (r.detail || ""));
          if (r.ok) { setYtUp(prev => ({ ...prev, title: "", description: "", tags: "" })); loadYtOauth(); }
        } catch (err) {
          setYtOauthMsg("Upload error: " + err.message);
        }
        setYtOauthBusy(false);
      };

      const fmtNum = (n) => Number(n || 0).toLocaleString("en-IN");'''
    if fn_anchor not in html:
        raise RuntimeError("control.html mein fmtNum anchor nahi mila!")
    html = html.replace(fn_anchor, fn_add, 1)

    ui_anchor = '{ytErr && <div className="p-2.5 rounded-xl text-xs bg-red-600/10 border border-red-500/40 text-red-300">{ytErr}</div>}'
    ui_add = ui_anchor + '''

            {/* MY CONNECTED YOUTUBE CHANNEL + DIRECT VIDEO UPLOAD */}
            <div className="p-4 rounded-xl bg-[#050814] border border-emerald-500/40 space-y-3">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div>
                  <div className="text-xs font-bold text-emerald-400">My YouTube Channel OAuth & Direct Video Upload</div>
                  <div className="text-[11px] text-slate-400">
                    client_secret.json: {ytOauth.secret_ready ? <b className="text-emerald-400">Ready</b> : <b className="text-amber-400">Missing (Download JSON dabakar retry karein)</b>}
                    {" | "}
                    Channel: {ytOauth.connected && ytOauth.channel ? <b className="text-white">{ytOauth.channel.title} ({fmtNum(ytOauth.channel.subscribers)} subs)</b> : <b className="text-amber-400">Not Connected</b>}
                  </div>
                </div>
                <div className="flex gap-2">
                  {!ytOauth.connected ? (
                    <button disabled={ytOauthBusy} onClick={connectMyYt} className="px-3.5 py-1.5 rounded-xl bg-emerald-600 hover:bg-emerald-500 text-xs font-bold">
                      {ytOauthBusy ? "Waiting for Google Login..." : "Connect My YouTube Channel"}
                    </button>
                  ) : (
                    <>
                      <button onClick={loadYtOauth} className="px-3 py-1.5 rounded-xl bg-slate-800 hover:bg-slate-700 text-xs font-bold">Refresh</button>
                      <button onClick={disconnectMyYt} className="px-3 py-1.5 rounded-xl bg-red-600/80 hover:bg-red-600 text-xs font-bold">Disconnect</button>
                    </>
                  )}
                </div>
              </div>

              {ytOauthMsg && (
                <div className="p-2.5 rounded-lg bg-slate-900 border border-slate-800 text-xs text-amber-300 break-all">{ytOauthMsg}</div>
              )}

              {ytOauth.connected && (
                <div className="pt-2 border-t border-slate-800 space-y-2">
                  <div className="flex flex-wrap gap-2">
                    <select
                      value={ytUp.file_path}
                      onChange={e => setYtUp({ ...ytUp, file_path: e.target.value })}
                      className="flex-1 min-w-[200px] px-3 py-2 rounded-xl bg-slate-900 border border-slate-700 text-xs"
                    >
                      <option value="">PC se video select karein (Videos / Downloads / Desktop)...</option>
                      {pcVideos.map(v => (
                        <option key={v.path} value={v.path}>[{v.folder}] {v.name} ({v.size_mb} MB)</option>
                      ))}
                    </select>
                    <select
                      value={ytUp.privacy}
                      onChange={e => setYtUp({ ...ytUp, privacy: e.target.value })}
                      className="px-3 py-2 rounded-xl bg-slate-900 border border-slate-700 text-xs"
                    >
                      <option value="private">Private (Safe Test)</option>
                      <option value="unlisted">Unlisted</option>
                      <option value="public">Public</option>
                    </select>
                  </div>
                  <input value={ytUp.file_path} onChange={e => setYtUp({ ...ytUp, file_path: e.target.value })} placeholder="Ya video ka full path paste karein (C:\\Users\\...\\video.mp4)" className="w-full px-3 py-1.5 rounded-xl bg-slate-900 border border-slate-700 text-xs" />
                  <div className="grid grid-cols-1 md:grid-cols-2 gap-2">
                    <input value={ytUp.title} onChange={e => setYtUp({ ...ytUp, title: e.target.value })} placeholder="YouTube Video Title..." className="px-3 py-2 rounded-xl bg-slate-900 border border-slate-700 text-xs" />
                    <input value={ytUp.tags} onChange={e => setYtUp({ ...ytUp, tags: e.target.value })} placeholder="Tags (comma se alag: bhojpuri, dj remix, viral)" className="px-3 py-2 rounded-xl bg-slate-900 border border-slate-700 text-xs" />
                  </div>
                  <div className="flex gap-2">
                    <input value={ytUp.description} onChange={e => setYtUp({ ...ytUp, description: e.target.value })} placeholder="Video Description..." className="flex-1 px-3 py-2 rounded-xl bg-slate-900 border border-slate-700 text-xs" />
                    <button disabled={ytOauthBusy} onClick={uploadToYt} className="px-5 py-2 rounded-xl bg-red-600 hover:bg-red-500 text-xs font-bold shrink-0">
                      {ytOauthBusy ? "Uploading..." : "Upload Video"}
                    </button>
                  </div>
                </div>
              )}
            </div>'''
    if ui_anchor not in html:
        raise RuntimeError("control.html mein ytErr UI anchor nahi mila!")
    html = html.replace(ui_anchor, ui_add, 1)
    p.write_text(html, encoding="utf-8")
    print("control.html YouTube OAuth & Upload UI ready!")
