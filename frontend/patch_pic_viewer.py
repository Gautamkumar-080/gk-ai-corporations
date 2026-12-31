# -*- coding: utf-8 -*-
from pathlib import Path

p = Path("frontend/index.html")
html = p.read_text(encoding="utf-8")

# A. Replace FolderBrowserCard + add PhotoGalleryCard right after it
fb_start = "    function FolderBrowserCard({ initialData }) {"
yt_start = "    function YouTubeTrendingCard({ items }) {"
if fb_start not in html or yt_start not in html:
    raise RuntimeError("FolderBrowserCard ya YouTubeTrendingCard frontend/index.html mein nahi mila!")

new_cards = r'''    function FolderBrowserCard({ initialData, onPreviewImage }) {
      const [data, setData] = useState(initialData);
      const [loading, setLoading] = useState(false);
      const [collapsed, setCollapsed] = useState(false);
      const [filterTxt, setFilterTxt] = useState("");
      const [statusMsg, setStatusMsg] = useState("");

      const openOnPc = async (targetPath, label) => {
        try {
          await fetch(`${API}/api/pc/open`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ path: targetPath })
          });
          setStatusMsg(`Opened: ${label}`);
          setTimeout(() => setStatusMsg(""), 2000);
        } catch {
          setStatusMsg("Open fail hua");
        }
      };

      const browseDir = async (dirPath, titleName) => {
        setLoading(true);
        try {
          const res = await fetch(`${API}/api/pc/files?folder=${encodeURIComponent(dirPath)}`).then(r => r.json());
          const mapped = (res.items || []).map(it => {
            const ext = (it.name || "").toLowerCase().slice((it.name || "").lastIndexOf("."));
            const isImg = !it.is_dir && [".png", ".jpg", ".jpeg", ".webp", ".gif", ".bmp"].includes(ext);
            return { ...it, is_image: isImg, media_url: isImg ? `/api/pc/media?path=${encodeURIComponent(it.path)}` : null };
          });
          setData({
            folder_name: titleName || dirPath,
            current_path: res.current_path || dirPath,
            total_count: mapped.length,
            items: mapped
          });
        } catch {}
        setLoading(false);
      };

      const shown = (data.items || []).filter(it =>
        it.name.toLowerCase().includes(filterTxt.toLowerCase())
      );

      return (
        <div className="mt-2 rounded-xl bg-[#070c1b] border border-indigo-500/40 overflow-hidden">
          <div className="px-3 py-2 bg-[#0b132b] border-b border-slate-800 flex flex-wrap items-center justify-between gap-2">
            <div className="min-w-0">
              <div className="text-xs font-bold text-indigo-300 truncate">{data.folder_name} ({data.total_count ?? shown.length} items)</div>
              <div className="text-[10px] text-slate-400 truncate max-w-md">{data.current_path}</div>
            </div>
            <div className="flex items-center gap-1.5">
              {statusMsg && <span className="text-[10px] text-emerald-400 font-semibold">{statusMsg}</span>}
              <button onClick={() => setCollapsed(c => !c)} className="px-2 py-1 rounded-lg bg-slate-800 hover:bg-slate-700 text-[10px] font-bold text-slate-200">{collapsed ? "Show" : "Hide"}</button>
              <button onClick={() => openOnPc(data.current_path, data.folder_name)} className="px-2.5 py-1 rounded-lg bg-emerald-600 hover:bg-emerald-500 text-white text-[10px] font-bold">Open Explorer</button>
              <button onClick={() => browseDir(data.current_path, data.folder_name)} className="px-2 py-1 rounded-lg bg-slate-800 text-[10px] font-bold text-slate-200">{loading ? "..." : "Refresh"}</button>
            </div>
          </div>
          {!collapsed && (
            <>
              <div className="p-2 border-b border-slate-800/80 flex items-center gap-1.5 flex-wrap">
                {["Downloads", "Desktop", "Documents", "Videos", "Pictures", "Workspace"].map(f => (
                  <button key={f} onClick={() => browseDir(f, f)} className={`px-2 py-0.5 rounded text-[10px] font-semibold ${data.folder_name === f ? "bg-red-600 text-white" : "bg-slate-800 text-slate-300"}`}>{f}</button>
                ))}
                <input value={filterTxt} onChange={e => setFilterTxt(e.target.value)} placeholder="Filter..." className="ml-auto px-2 py-0.5 rounded bg-slate-900 border border-slate-700 text-[10px] text-white outline-none w-28" />
              </div>
              <div className="max-h-52 overflow-y-auto divide-y divide-slate-800/60">
                {shown.map((it, i) => (
                  <div key={i} className="px-3 py-1.5 flex items-center justify-between gap-2 hover:bg-slate-800/40 text-[11px]">
                    <div className="flex items-center gap-2 min-w-0">
                      {it.is_image && it.media_url && (
                        <img
                          src={`${API}${it.media_url}`}
                          alt={it.name}
                          onClick={() => onPreviewImage && onPreviewImage({ name: it.name, path: it.path, url: it.media_url, size_mb: it.size_mb })}
                          className="w-8 h-8 rounded object-cover border border-slate-700 cursor-pointer shrink-0"
                        />
                      )}
                      <span className="truncate text-slate-100">{it.is_dir ? "[DIR] " : ""}{it.name}</span>
                    </div>
                    <div className="flex items-center gap-1.5 shrink-0">
                      {!it.is_dir && <span className="text-[10px] text-slate-400">{it.size_mb} MB</span>}
                      {it.is_image && it.media_url && (
                        <button
                          onClick={() => onPreviewImage && onPreviewImage({ name: it.name, path: it.path, url: it.media_url, size_mb: it.size_mb })}
                          className="px-2 py-0.5 rounded bg-pink-600 hover:bg-pink-500 text-[10px] font-bold text-white"
                        >View</button>
                      )}
                      {it.is_dir ? (
                        <button onClick={() => browseDir(it.path, it.name)} className="px-2 py-0.5 rounded bg-indigo-600 text-[10px] font-bold text-white">Browse</button>
                      ) : (
                        <button onClick={() => openOnPc(it.path, it.name)} className="px-2 py-0.5 rounded bg-emerald-600/80 text-[10px] font-bold text-white">Open</button>
                      )}
                    </div>
                  </div>
                ))}
              </div>
            </>
          )}
        </div>
      );
    }

    function PhotoGalleryCard({ initialData, onPreviewImage }) {
      const [data, setData] = useState(initialData);
      const [curIdx, setCurIdx] = useState(0);
      const [showStrip, setShowStrip] = useState(!initialData.single_mode);
      const [loading, setLoading] = useState(false);
      const [note, setNote] = useState("");

      const items = data.items || [];
      const active = items[curIdx] || items[0] || null;

      const switchFolder = async (folderName) => {
        setLoading(true);
        try {
          const res = await fetch(`${API}/api/pc/images?folder=${encodeURIComponent(folderName)}&limit=24`).then(r => r.json());
          setData({ ...data, folder_name: folderName, total_count: res.total_count || 0, items: res.items || [] });
          setCurIdx(0);
        } catch {}
        setLoading(false);
      };

      const openOnPc = async (filePath) => {
        await fetch(`${API}/api/pc/open`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ path: filePath })
        });
        setNote("PC mein khol diya!");
        setTimeout(() => setNote(""), 1800);
      };

      return (
        <div className="mt-2 rounded-2xl bg-[#070c1b] border border-pink-500/40 overflow-hidden">
          <div className="px-3 py-2 bg-[#160b24] border-b border-slate-800 flex flex-wrap items-center justify-between gap-2 text-[11px]">
            <div className="font-bold text-pink-300 truncate">
              {data.folder_name} Photos ({items.length})
            </div>
            <div className="flex items-center gap-1 flex-wrap">
              {["Downloads", "Pictures", "Screenshots", "Desktop", "Workspace"].map(f => (
                <button key={f} onClick={() => switchFolder(f)}
                  className={`px-2 py-0.5 rounded text-[10px] font-semibold ${data.folder_name === f ? "bg-pink-600 text-white" : "bg-slate-800 text-slate-300 hover:bg-slate-700"}`}>
                  {f}
                </button>
              ))}
            </div>
          </div>

          {loading ? (
            <div className="p-6 text-center text-xs text-slate-400">Photos load ho rahi hain...</div>
          ) : !active ? (
            <div className="p-5 text-center text-xs text-slate-400">Is folder mein koi image nahi mili. Upar se doosra folder select karein.</div>
          ) : (
            <div className="p-3 space-y-2.5">
              <div className="relative rounded-xl bg-black/70 border border-slate-800 flex items-center justify-center overflow-hidden">
                <img
                  src={`${API}${active.url}`}
                  alt={active.name}
                  onClick={() => onPreviewImage && onPreviewImage(active)}
                  className="max-h-72 w-auto object-contain cursor-zoom-in"
                />
                {items.length > 1 && (
                  <>
                    <button onClick={() => setCurIdx(i => (i - 1 + items.length) % items.length)}
                      className="absolute left-2 top-1/2 -translate-y-1/2 px-2.5 py-1.5 rounded-full bg-black/75 hover:bg-pink-600 text-white text-xs font-bold">
                      &lt;
                    </button>
                    <button onClick={() => setCurIdx(i => (i + 1) % items.length)}
                      className="absolute right-2 top-1/2 -translate-y-1/2 px-2.5 py-1.5 rounded-full bg-black/75 hover:bg-pink-600 text-white text-xs font-bold">
                      &gt;
                    </button>
                  </>
                )}
              </div>

              <div className="flex flex-wrap items-center justify-between gap-2 text-[11px]">
                <div className="min-w-0">
                  <div className="font-bold text-white truncate max-w-xs" title={active.name}>{active.name}</div>
                  <div className="text-[10px] text-slate-400">{active.size_mb} MB · {active.modified} · ({curIdx + 1}/{items.length})</div>
                </div>
                <div className="flex items-center gap-1.5 flex-wrap">
                  {note && <span className="text-[10px] text-emerald-400 font-semibold">{note}</span>}
                  <button onClick={() => onPreviewImage && onPreviewImage(active)} className="px-2.5 py-1 rounded-lg bg-indigo-600 hover:bg-indigo-500 text-white text-[10px] font-bold">Zoom</button>
                  <button onClick={() => openOnPc(active.path)} className="px-2.5 py-1 rounded-lg bg-emerald-600 hover:bg-emerald-500 text-white text-[10px] font-bold">Open PC</button>
                  {items.length > 1 && (
                    <button onClick={() => setShowStrip(s => !s)} className="px-2.5 py-1 rounded-lg bg-slate-800 hover:bg-slate-700 text-slate-200 text-[10px] font-bold">
                      {showStrip ? "Hide Strip" : `All (${items.length})`}
                    </button>
                  )}
                </div>
              </div>

              {showStrip && items.length > 1 && (
                <div className="flex gap-2 overflow-x-auto pb-1">
                  {items.map((img, i) => (
                    <img
                      key={i}
                      src={`${API}${img.url}`}
                      alt={img.name}
                      onClick={() => setCurIdx(i)}
                      className={`w-14 h-14 rounded-lg object-cover cursor-pointer shrink-0 border-2 ${i === curIdx ? "border-pink-500" : "border-slate-800 opacity-70 hover:opacity-100"}`}
                    />
                  ))}
                </div>
              )}
            </div>
          )}
        </div>
      );
    }

'''

html = html[:html.index(fb_start)] + new_cards + html[html.index(yt_start):]

# B. Add lightboxImg state in CabinChatView
if "const [lightboxImg, setLightboxImg]" not in html:
    html = html.replace(
        'const [toast, setToast] = useState("");',
        'const [toast, setToast] = useState("");\n      const [lightboxImg, setLightboxImg] = useState(null);',
        1
    )

# C. Store image_view in messages from /api/chat/live (both normal chat and live call)
html = html.replace(
    'folder_view: res.folder_view || null,\n            youtube_view: res.youtube_view || null,',
    'folder_view: res.folder_view || null,\n            youtube_view: res.youtube_view || null,\n            image_view: res.image_view || null,'
)

# D. Render PhotoGalleryCard, pass onPreviewImage to FolderBrowserCard, and adjust bubble width + badge
html = html.replace(
    'const quickChips = [\n        "Downloads folder dikhao",\n        "Desktop folder dikhao",\n        "YouTube trending batao",\n        "Aaj ka status batao",\n        "Honest review do"\n      ];',
    'const quickChips = [\n        "Latest pic dikhao",\n        "Downloads folder dikhao",\n        "Desktop folder dikhao",\n        "YouTube trending batao",\n        "Aaj ka status batao"\n      ];',
    1
)

html = html.replace(
    '<button onClick={() => setShowFoldersBar(v => !v)} className={`px-2.5 py-1 rounded-lg font-bold ${showFoldersBar ? "bg-indigo-600 text-white" : "bg-indigo-600/20 text-indigo-300 hover:bg-indigo-600 hover:text-white"}`}>Folders</button>',
    '<button onClick={() => setShowFoldersBar(v => !v)} className={`px-2.5 py-1 rounded-lg font-bold ${showFoldersBar ? "bg-indigo-600 text-white" : "bg-indigo-600/20 text-indigo-300 hover:bg-indigo-600 hover:text-white"}`}>Folders</button>\n                <button onClick={() => sendMsg("Latest pic dikhao")} className="px-2.5 py-1 rounded-lg font-bold bg-pink-600/20 text-pink-300 hover:bg-pink-600 hover:text-white">Pics</button>',
    1
)

html = html.replace(
    '(m.folder_view || m.youtube_view) ? "w-full max-w-2xl" : "max-w-[82%]"',
    '(m.folder_view || m.youtube_view || m.image_view) ? "w-full max-w-2xl" : "max-w-[82%]"',
    1
)

html = html.replace(
    '{m.folder_view && <FolderBrowserCard initialData={m.folder_view} />}\n                      {m.youtube_view && <YouTubeTrendingCard items={m.youtube_view} />}',
    '{m.folder_view && <FolderBrowserCard initialData={m.folder_view} onPreviewImage={setLightboxImg} />}\n                      {m.image_view && <PhotoGalleryCard initialData={m.image_view} onPreviewImage={setLightboxImg} />}\n                      {m.youtube_view && <YouTubeTrendingCard items={m.youtube_view} />}',
    1
)

html = html.replace(
    'm.provider === "pc-live" || m.provider === "yt-live"',
    'm.provider === "pc-live" || m.provider === "yt-live" || m.provider === "pc-photo"',
    1
)

# E. Add Full-Screen Lightbox Modal right at the top of CabinChatView return
lightbox_jsx = '''          {/* FULLSCREEN IMAGE LIGHTBOX */}
          {lightboxImg && (
            <div onClick={() => setLightboxImg(null)} className="fixed inset-0 z-50 bg-black/95 backdrop-blur-md flex items-center justify-center p-4">
              <div onClick={e => e.stopPropagation()} className="max-w-4xl w-full bg-[#0b1224] border border-pink-500/40 rounded-3xl overflow-hidden shadow-2xl flex flex-col max-h-[92vh]">
                <div className="px-4 py-3 bg-[#0f172a] border-b border-slate-800 flex items-center justify-between gap-2 text-xs">
                  <div className="min-w-0">
                    <div className="font-bold text-white truncate">{lightboxImg.name}</div>
                    {lightboxImg.path && <div className="text-[10px] text-slate-400 truncate">{lightboxImg.path}</div>}
                  </div>
                  <div className="flex items-center gap-2 shrink-0">
                    {lightboxImg.path && (
                      <button
                        onClick={async () => {
                          await fetch(`${API}/api/pc/open`, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ path: lightboxImg.path }) });
                          flash("PC mein khol diya!");
                        }}
                        className="px-3 py-1.5 rounded-lg bg-emerald-600 hover:bg-emerald-500 text-white font-bold"
                      >Open in PC</button>
                    )}
                    <button onClick={() => setLightboxImg(null)} className="px-3 py-1.5 rounded-lg bg-red-600 hover:bg-red-500 text-white font-bold">Close</button>
                  </div>
                </div>
                <div className="flex-1 bg-black flex items-center justify-center p-4 overflow-auto">
                  <img src={`${API}${lightboxImg.url}`} alt={lightboxImg.name} className="max-h-[76vh] max-w-full object-contain rounded-xl" />
                </div>
              </div>
            </div>
          )}

'''

if "FULLSCREEN IMAGE LIGHTBOX" not in html:
    html = html.replace(
        "          {/* REAL HUMAN HANDS-FREE LIVE VOICE CALL OVERLAY */}",
        lightbox_jsx + "          {/* REAL HUMAN HANDS-FREE LIVE VOICE CALL OVERLAY */}",
        1
    )

p.write_text(html, encoding="utf-8")
print("Frontend Photo Viewer, Lightbox & Pics button successfully added!")
