(function () {
  // NEVER run inside 3D iframe — ONLY run once in the main top window!
  if (window.self !== window.top) return;
  if (window.__GAUTAM_CLEAN_SUITE_V10__) return;
  window.__GAUTAM_CLEAN_SUITE_V10__ = true;

  // Kill any legacy elements if present
  document.querySelectorAll("#gk-chair-board, #gk-hud-bar, #gk-radar, #gk-side-dock").forEach(e => e.remove());

  const API = (window.location.hostname.includes("web.app") || window.location.hostname.includes("firebaseapp.com"))
    ? "https://gk-ai-corporations.onrender.com"
    : window.location.origin;

  const EMP_META = {
    ADVISOR: { name: "Chanakya", role: "CEO Advisor", color: "#a855f7", icon: "👑" },
    CA:      { name: "Raghav (CA)", role: "Chartered Accountant", color: "#10b981", icon: "📊" },
    HR:      { name: "Priya", role: "HR & System Head", color: "#ec4899", icon: "👩‍💼" },
    MANAGER: { name: "Arjun", role: "Operations Manager", color: "#3b82f6", icon: "📋" },
    AUDIT:   { name: "Vikram", role: "Audit & Performance", color: "#f59e0b", icon: "🛡️" },
    RESEARCH:{ name: "Aryan", role: "Deep Research Head", color: "#06b6d4", icon: "🔍" },
    SCRIPT:  { name: "Kabir", role: "Viral Scriptwriter", color: "#f97316", icon: "✍️" },
    EDITOR:  { name: "Rohan", role: "Video Editor & VFX", color: "#ef4444", icon: "🎬" },
    DESIGN:  { name: "Maya", role: "Photo & Thumbnail", color: "#d946ef", icon: "🎨" },
    INSTA:   { name: "Riya", role: "Instagram Growth", color: "#e11d48", icon: "📱" },
    YT:      { name: "Dev", role: "YouTube SEO Head", color: "#dc2626", icon: "▶️" },
    FB:      { name: "Samir", role: "Facebook & Meta Ads", color: "#2563eb", icon: "📣" },
    REPLY:   { name: "Neha", role: "Omni-Channel Reply", color: "#14b8a6", icon: "💬" }
  };

  const style = document.createElement("style");
  style.textContent = `
    /* SLEEK LEFT-SIDEBAR MENU (Fits cleanly in empty space below API & Budget) */
    #gk-clean-menu {
      position: fixed;
      top: 318px;
      left: 10px;
      width: 186px;
      background: rgba(11, 17, 32, 0.92);
      border: 1px solid #1e293b;
      border-radius: 12px;
      padding: 8px;
      z-index: 9990;
      font-family: 'Segoe UI', system-ui, sans-serif;
      color: #e2e8f0;
      display: flex;
      flex-direction: column;
      gap: 5px;
    }
    .gk-cm-title {
      font-size: 10px; font-weight: 800; color: #64748b;
      letter-spacing: .7px; padding: 2px 6px 4px;
      display: flex; justify-content: space-between; align-items: center;
    }
    .gk-cm-btn {
      width: 100%; background: transparent; border: 1px solid transparent;
      color: #cbd5e1; border-radius: 8px; padding: 7px 9px;
      font-size: 12px; font-weight: 600; cursor: pointer;
      display: flex; align-items: center; justify-content: space-between;
      text-align: left; transition: all .15s;
    }
    .gk-cm-btn:hover { background: #16223d; border-color: #2c4170; color: #fff; }
    .gk-cm-btn.primary { background: linear-gradient(90deg, rgba(147,51,234,.25), rgba(37,99,235,.25)); border-color: #3b82f6; color: #fff; }
    .gk-badge { background: #f59e0b; color: #040712; font-size: 10px; font-weight: 900; padding: 1px 6px; border-radius: 99px; display: none; }

    /* CLEAN MODALS & DRAWERS */
    .gk-bg { position:fixed; inset:0; background:rgba(2,6,23,.82); z-index:100010; display:none; align-items:center; justify-content:center; padding:16px; backdrop-filter:blur(6px); font-family:'Segoe UI',system-ui,sans-serif; }
    .gk-box { width:600px; max-width:96vw; max-height:88vh; overflow-y:auto; background:#0b1224; border:1px solid #334155; border-radius:16px; padding:18px; color:#f1f5f9; box-shadow:0 24px 70px rgba(0,0,0,.9); }
    .gk-box textarea, .gk-box select, .gk-box input[type="text"] { width:100%; background:#060b18; color:#fff; border:1px solid #2b3d63; border-radius:10px; padding:9px 12px; font-size:13px; margin:5px 0 10px; outline:none; }
    .gk-up-box { background:#060b18; border:1px dashed #38bdf8; border-radius:12px; padding:11px; margin:8px 0 12px; }
    .gk-up-row { display:grid; grid-template-columns:1fr 1fr; gap:8px; margin-top:6px; }
    .gk-file-inp { width:100%; font-size:11px; color:#cbd5e1; background:#0f1b38; border:1px solid #24365c; border-radius:8px; padding:6px; }
    .gk-fx-opts { display:none; grid-template-columns:1fr 1fr; gap:8px; margin-top:8px; padding-top:8px; border-top:1px solid #1e293b; }
    .gk-act-btn { border:none; border-radius:9px; padding:9px 14px; font-size:12px; font-weight:700; cursor:pointer; color:#fff; background:linear-gradient(90deg,#9333ea,#2563eb); }
    .gk-preview { width:100%; max-height:240px; border-radius:10px; margin-top:10px; border:1px solid #38bdf8; object-fit:contain; background:#000; }

    /* CHAT & VIDEO CALL */
    .gk-ctabs { display:flex; gap:8px; margin-bottom:10px; }
    .gk-ctab { flex:1; padding:8px; border-radius:9px; border:1px solid #24365c; background:#0f1b38; color:#cbd5e1; font-weight:700; font-size:12px; cursor:pointer; }
    .gk-ctab.active { background:#38bdf8; color:#040712; border-color:#38bdf8; }
    #gk-chat-feed { height:260px; overflow-y:auto; background:#060b18; border:1px solid #1e293b; border-radius:12px; padding:12px; margin-bottom:10px; display:flex; flex-direction:column; gap:8px; }
    .gk-msg { max-width:85%; padding:8px 12px; border-radius:12px; font-size:12px; line-height:1.5; }
    .gk-msg.user { align-self:flex-end; background:#1d4ed8; color:#fff; }
    .gk-msg.ai { align-self:flex-start; background:#111c36; border:1px solid #263861; color:#f1f5f9; }
    .gk-handoff { align-self:center; font-size:11px; color:#fde68a; background:rgba(245,158,11,.15); border:1px solid #f59e0b; padding:3px 10px; border-radius:99px; }
    #gk-vcall-stage { display:none; }
    .gk-vc-grid { display:grid; grid-template-columns:1.3fr 1fr; gap:10px; margin-bottom:12px; }
    .gk-vc-ai { background:radial-gradient(circle at center,#172554,#060b18); border:1px solid #38bdf8; border-radius:14px; height:200px; display:flex; flex-direction:column; align-items:center; justify-content:center; text-align:center; padding:10px; }
    .gk-vc-av { width:72px; height:72px; border-radius:50%; background:linear-gradient(135deg,#38bdf8,#a855f7); display:flex; align-items:center; justify-content:center; font-size:26px; font-weight:900; color:#fff; margin-bottom:8px; }
    .gk-vc-me { background:#060b18; border:1px solid #1e293b; border-radius:14px; height:200px; overflow:hidden; position:relative; display:flex; align-items:center; justify-content:center; }
    #gk-my-cam { width:100%; height:100%; object-fit:cover; transform:scaleX(-1); }

    /* RIGHT-SIDE LIVE MONITOR & SAVED DRAWER */
    #gk-mon-drawer { position:fixed; top:56px; right:14px; width:385px; max-width:94vw; height:82vh; background:#091022; border:1px solid #10b981; border-radius:16px; z-index:100015; display:none; flex-direction:column; box-shadow:0 24px 70px rgba(0,0,0,.9); color:#f1f5f9; font-family:'Segoe UI',system-ui,sans-serif; overflow:hidden; }
    .gk-mh { padding:12px 15px; background:#0f1a36; border-bottom:1px solid #1e293b; display:flex; justify-content:space-between; align-items:center; }
    .gk-mtabs { display:flex; gap:6px; padding:8px 12px; background:#070c1a; border-bottom:1px solid #1e293b; }
    .gk-mtab { flex:1; padding:6px; font-size:11px; font-weight:700; border-radius:8px; border:1px solid #1e293b; background:#0f1b38; color:#94a3b8; cursor:pointer; }
    .gk-mtab.active { background:#10b981; color:#040712; border-color:#10b981; }
    .gk-mb { padding:12px; overflow-y:auto; flex:1; }
    .gk-jcard { background:#060c1a; border:1px solid #1e3a5f; border-left:3px solid #f59e0b; border-radius:12px; padding:10px; margin-bottom:10px; font-size:12px; }
    .gk-jcard.done { border-left-color:#10b981; }
    .gk-bar { width:100%; height:5px; background:#1e293b; border-radius:99px; overflow:hidden; margin:6px 0; }
    .gk-bar-in { height:100%; background:linear-gradient(90deg,#f59e0b,#38bdf8,#10b981); transition:width .4s; }
    .gk-fbtn { border:none; border-radius:6px; padding:5px 9px; font-size:11px; font-weight:700; cursor:pointer; margin-top:6px; margin-right:5px; text-decoration:none; display:inline-block; }
  `;
  document.head.appendChild(style);

  // 1. SLEEK LEFT SIDEBAR MENU
  const menu = document.createElement("div");
  menu.id = "gk-clean-menu";
  menu.innerHTML = `
    <div class="gk-cm-title"><span>CEO STUDIO</span><span id="gk-cm-min" style="cursor:pointer" title="Minimize">−</span></div>
    <div id="gk-cm-items" style="display:flex;flex-direction:column;gap:4px">
      <button id="gk-b-task" class="gk-cm-btn primary"><span>🚀 Task & Media</span><span>+</span></button>
      <button id="gk-b-chat" class="gk-cm-btn"><span>💬 Chat & Video Call</span><span>📹</span></button>
      <button id="gk-b-mon"  class="gk-cm-btn"><span>📡 Live Monitor</span><span id="gk-mon-badge" class="gk-badge">0</span></button>
      <button id="gk-b-brain" class="gk-cm-btn" onclick="window.open('/human-brain','_blank')"><span>🧠 Human Brain</span><span>↗</span></button>
      <button id="gk-b-office" class="gk-cm-btn" onclick="window.open('/office-pro','_blank')"><span>🏢 4-Room Office</span><span>↗</span></button>
    </div>
  `;
  document.body.appendChild(menu);

  document.getElementById("gk-cm-min").onclick = () => {
    const it = document.getElementById("gk-cm-items"), m = document.getElementById("gk-cm-min");
    const hide = it.style.display !== "none";
    it.style.display = hide ? "none" : "flex";
    m.textContent = hide ? "+" : "−";
  };

  // 2. TASK & MEDIA UPLOAD MODAL
  const arBg = document.createElement("div");
  arBg.className = "gk-bg";
  arBg.innerHTML = `
    <div class="gk-box">
      <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:8px">
        <h3 style="color:#38bdf8;font-size:15px">🚀 All-Rounder Task & Media Studio</h3>
        <button id="gk-ar-close" style="background:#1e293b;color:#fff;border:none;border-radius:8px;padding:5px 10px;cursor:pointer">✕</button>
      </div>
      <div class="gk-up-box">
        <div style="font-size:12px;font-weight:700;color:#38bdf8">📤 Video या Photo अपलोड करें (Real Editing के लिए)</div>
        <div class="gk-up-row">
          <div><small style="color:#94a3b8">🎬 Video / 🖼 Photo:</small><input type="file" id="gk-media-file" class="gk-file-inp" accept="video/*,image/*" /></div>
          <div><small style="color:#94a3b8">🎵 Music / BGM (Optional):</small><input type="file" id="gk-music-file" class="gk-file-inp" accept="audio/*" /></div>
        </div>
        <div id="gk-vid-opts" class="gk-fx-opts">
          <div><small style="color:#94a3b8">Slow Motion:</small><select id="gk-slow-mo" style="margin:2px 0;padding:5px"><option value="0.5">0.5x Smooth Slow-Mo</option><option value="0.75">0.75x Cinematic</option><option value="1.0">1.0x Normal</option></select></div>
          <div style="display:flex;align-items:center;gap:6px;padding-top:14px"><input type="checkbox" id="gk-mblur" checked /> <label for="gk-mblur" style="font-size:12px">✨ Motion Blur</label></div>
        </div>
        <div id="gk-img-opts" class="gk-fx-opts">
          <div style="grid-column:1/-1"><small style="color:#94a3b8">Snapseed / Photoshop Preset:</small><select id="gk-img-preset" style="margin:2px 0;padding:5px"><option value="snapseed_hdr">🔥 Snapseed HDR Pro</option><option value="cinematic">🎬 Cinematic Grade</option><option value="vibrant">🌈 Vibrant Pop</option></select></div>
        </div>
      </div>
      <textarea id="gk-ar-inp" rows="2" placeholder="यहाँ कोई भी टास्क लिखें (4K Photo, Thumbnail, Script, Research, CA) या ऊपर Video/Photo अपलोड करें..."></textarea>
      <button id="gk-ar-run" class="gk-act-btn" style="width:100%">⚡ Start Real Work Now</button>
      <div id="gk-ar-out" style="background:#060b18;border:1px solid #1e293b;border-radius:10px;padding:12px;margin-top:10px;font-size:12px;white-space:pre-wrap;display:none"></div>
    </div>
  `;
  document.body.appendChild(arBg);

  // 3. SMART CHAT & VIDEO CALL MODAL
  const chatBg = document.createElement("div");
  chatBg.className = "gk-bg";
  chatBg.innerHTML = `
    <div class="gk-box">
      <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:8px">
        <div><h3 style="color:#38bdf8;font-size:15px">💬 Auto-Routing Chat & 📹 Video Call</h3><small id="gk-speaker" style="color:#10b981">🤖 Active: Auto-Detect</small></div>
        <button id="gk-chat-close" style="background:#1e293b;color:#fff;border:none;border-radius:8px;padding:5px 10px;cursor:pointer">✕</button>
      </div>
      <div class="gk-ctabs">
        <button id="gk-tc" class="gk-ctab active">💬 Smart Auto-Chat</button>
        <button id="gk-tv" class="gk-ctab">📹 Live Video Call</button>
      </div>
      <div id="gk-c-view">
        <div id="gk-chat-feed"><div class="gk-msg ai"><b>🤖 Gautam AI Team</b><br>नमस्ते सर! किसी भी टॉपिक पर बात करें — सही एक्सपर्ट खुद आकर जवाब देगा!</div></div>
        <div style="display:flex;gap:6px"><input type="text" id="gk-c-inp" style="margin:0;flex:1" placeholder="लिखें या माइक दबाएं..." /><button id="gk-c-mic" class="gk-act-btn" style="background:#be185d">🎤</button><button id="gk-c-send" class="gk-act-btn" style="background:#0284c7">Send</button></div>
      </div>
      <div id="gk-vcall-stage">
        <div class="gk-vc-grid">
          <div class="gk-vc-ai"><div id="gk-vc-av" class="gk-vc-av">AI</div><b id="gk-vc-name" style="color:#38bdf8">Chanakya</b><small id="gk-vc-role" style="color:#94a3b8;font-size:11px">Auto-Switches on Topic</small><div id="gk-vc-sub" style="font-size:11px;margin-top:6px">🎤 बोलें दबाकर बात करें...</div></div>
          <div class="gk-vc-me"><video id="gk-my-cam" autoplay playsinline muted></video><span id="gk-cam-lbl" style="position:absolute;font-size:11px;color:#94a3b8">📷 Camera Off</span></div>
        </div>
        <div style="display:flex;gap:8px;justify-content:center">
          <button id="gk-vc-speak" class="gk-act-btn" style="background:#e11d48">🎤 बोलें (Live Talk)</button>
          <button id="gk-vc-cam" class="gk-act-btn" style="background:#1e293b">📷 Cam</button>
          <button id="gk-vc-end" class="gk-act-btn" style="background:#7f1d1d">📞 End</button>
        </div>
      </div>
    </div>
  `;
  document.body.appendChild(chatBg);

  // 4. RIGHT-SIDE LIVE MONITOR & VAULT DRAWER
  const mon = document.createElement("div");
  mon.id = "gk-mon-drawer";
  mon.innerHTML = `
    <div class="gk-mh"><b style="color:#34d399;font-size:14px">📡 Live Monitor & CEO Vault</b><button onclick="document.getElementById('gk-mon-drawer').style.display='none'" style="background:#1e293b;color:#fff;border:none;border-radius:8px;padding:4px 9px;cursor:pointer">✕</button></div>
    <div class="gk-mtabs">
      <button id="gk-mt-live" class="gk-mtab active">⚡ Live Work</button>
      <button id="gk-mt-team" class="gk-mtab">👥 Team (13)</button>
      <button id="gk-mt-vault" class="gk-mtab">🔐 Saved Vault</button>
    </div>
    <div class="gk-mb" id="gk-mon-body"></div>
  `;
  document.body.appendChild(mon);

  // --- LOGIC ---
  let monTab = "live", jobs = [], curAgent = "", hist = [], camStream = null;
  function fmtT(d) { return d.toLocaleTimeString("en-IN", { hour: "2-digit", minute: "2-digit", second: "2-digit" }); }

  function addJob(empId, task, est) {
    const k = (empId || "ADVISOR").toUpperCase(), m = EMP_META[k] || { name: k, role: "AI Expert", color: "#38bdf8", icon: "🤖" };
    const j = { empId: k, name: m.name, role: m.role, color: m.color, icon: m.icon, task: task.slice(0, 100), start: new Date(), est: est || 18, status: "WORKING" };
    jobs.unshift(j); renderMon(); return j;
  }

  async function renderMon() {
    const active = jobs.filter(j => j.status === "WORKING").length;
    const bdg = document.getElementById("gk-mon-badge");
    bdg.style.display = active > 0 ? "inline-block" : "none"; bdg.textContent = active;
    if (mon.style.display === "none") return;
    const body = document.getElementById("gk-mon-body");

    if (monTab === "team") {
      const busySet = new Set(jobs.filter(j => j.status === "WORKING").map(j => j.empId));
      body.innerHTML = Object.entries(EMP_META).map(([id, m]) => `
        <div style="display:flex;align-items:center;justify-content:space-between;background:#060c1a;border:1px solid #1e293b;border-radius:10px;padding:8px 10px;margin-bottom:7px;font-size:12px">
          <div style="display:flex;align-items:center;gap:8px"><div style="width:30px;height:30px;border-radius:50%;background:${m.color};display:flex;align-items:center;justify-content:center">${m.icon}</div><div><b>${m.name}</b><div style="font-size:10px;color:#94a3b8">${m.role}</div></div></div>
          <span style="font-size:10px;font-weight:800;padding:2px 8px;border-radius:99px;background:${busySet.has(id) ? "#f59e0b" : "#064e3b"};color:${busySet.has(id) ? "#040712" : "#6ee7b7"}">${busySet.has(id) ? "⚡ WORKING" : "● READY"}</span>
        </div>`).join("");
      return;
    }
    if (monTab === "vault") {
      body.innerHTML = "⏳ लोड हो रहा है...";
      const r = await fetch(`${API}/api/brain/vault`).then(x => x.json());
      body.innerHTML = (r.files || []).map(f => `<div class="gk-jcard done"><b>📄 ${f.filename}</b><div style="font-size:10px;color:#94a3b8">👤 ${f.employee} • ${f.time}</div><div><button class="gk-fbtn" style="background:#38bdf8;color:#040712" onclick="window.__gkRV('${f.filename}')">👁 देखें</button><button class="gk-fbtn" style="background:#10b981;color:#fff" onclick="window.__gkTV('${f.filename}')">✈ Telegram</button></div></div>`).join("") || "<small style='color:#94a3b8'>खाली है</small>";
      return;
    }
    if (!jobs.length) { body.innerHTML = "<div style='text-align:center;padding:30px;color:#94a3b8;font-size:12px'>📡 अभी कोई लाइव काम नहीं चल रहा। बाईं तरफ से <b>🚀 Task & Media</b> दें!</div>"; return; }
    body.innerHTML = jobs.map(j => {
      const done = j.status === "DONE";
      const el = done ? Math.max(1, Math.floor((j.doneAt - j.start) / 1000)) : Math.floor((Date.now() - j.start) / 1000);
      const left = done ? 0 : Math.max(1, j.est - el);
      const pct = done ? 100 : Math.min(95, Math.round((el / j.est) * 100));
      return `<div class="gk-jcard ${done ? "done" : ""}">
        <div style="display:flex;align-items:center;gap:8px;margin-bottom:6px"><div style="width:34px;height:34px;border-radius:50%;background:${j.color};display:flex;align-items:center;justify-content:center">${j.icon}</div><div style="flex:1"><b style="color:#38bdf8">${j.name}</b><div style="font-size:10px;color:#94a3b8">${j.role}</div></div><span style="font-size:10px;font-weight:800;padding:2px 7px;border-radius:99px;background:${done ? "#10b981" : "#f59e0b"};color:${done ? "#fff" : "#040712"}">${done ? "✅ DONE" : "⚡ WORKING"}</span></div>
        <div>📝 ${j.task}</div>
        <div style="font-size:11px;color:#fde68a;margin-top:4px">🕒 शुरू: ${fmtT(j.start)} (${el}s) • ⏱ बाकी: ${done ? "0s" : "~" + left + "s"}</div>
        <div class="gk-bar"><div class="gk-bar-in" style="width:${pct}%"></div></div>
      </div>`;
    }).join("");
  }
  setInterval(() => { if (monTab === "live") renderMon(); }, 1000);

  // Media Upload + Task Run
  document.getElementById("gk-media-file").onchange = (e) => {
    const f = e.target.files[0];
    document.getElementById("gk-vid-opts").style.display = (f && f.type.startsWith("video/")) ? "grid" : "none";
    document.getElementById("gk-img-opts").style.display = (f && f.type.startsWith("image/")) ? "grid" : "none";
  };
  async function upFile(file) { const fd = new FormData(); fd.append("file", file); const r = await fetch(API + "/api/creative/upload", { method: "POST", body: fd }).then(x => x.json()); return r.rel_path; }

  document.getElementById("gk-ar-run").onclick = async () => {
    const mf = document.getElementById("gk-media-file").files[0], af = document.getElementById("gk-music-file").files[0], task = document.getElementById("gk-ar-inp").value.trim();
    const out = document.getElementById("gk-ar-out"); out.style.display = "block";
    try {
      if (mf && mf.type.startsWith("video/")) {
        const j = addJob("EDITOR", "Video Editing (Slow-Mo + Motion Blur)", 25);
        out.innerHTML = "📤 वीडियो अपलोड और एडिट हो रहा है...";
        const vRel = await upFile(mf), mRel = af ? await upFile(af) : "";
        const r = await fetch(API + "/api/creative/video-fx", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ input_rel_path: vRel, slow_mo: parseFloat(document.getElementById("gk-slow-mo").value), motion_blur: document.getElementById("gk-mblur").checked, music_rel_path: mRel }) }).then(x => x.json());
        j.status = "DONE"; j.doneAt = new Date(); renderMon();
        if (!r.ok) { out.textContent = "❌ " + r.error; return; }
        const u = `${API}/api/creative/file?rel_path=${encodeURIComponent(r.rel_path)}`;
        out.innerHTML = `✅ वीडियो तैयार है!<video class="gk-preview" controls src="${u}"></video><div><a class="gk-fbtn" style="background:#38bdf8;color:#040712" href="${u}" download="${r.file}">⬇ Download</a><button class="gk-fbtn" style="background:#10b981;color:#fff" onclick="window.__gkTg('${r.rel_path}','EDITOR')">✈ Telegram</button></div>`;
      } else if (mf && mf.type.startsWith("image/")) {
        const j = addJob("DESIGN", "Snapseed Photo Color Grading", 10);
        out.innerHTML = "📤 फोटो एडिट हो रही है...";
        const iRel = await upFile(mf);
        const r = await fetch(API + "/api/creative/photo-grade", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ input_rel_path: iRel, preset: document.getElementById("gk-img-preset").value }) }).then(x => x.json());
        j.status = "DONE"; j.doneAt = new Date(); renderMon();
        if (!r.ok) { out.textContent = "❌ " + r.error; return; }
        const u = `${API}/api/creative/file?rel_path=${encodeURIComponent(r.rel_path)}`;
        out.innerHTML = `✅ फोटो तैयार है!<img class="gk-preview" src="${u}" /><div><a class="gk-fbtn" style="background:#38bdf8;color:#040712" href="${u}" download="${r.file}">⬇ Download</a><button class="gk-fbtn" style="background:#10b981;color:#fff" onclick="window.__gkTg('${r.rel_path}','DESIGN')">✈ Telegram</button></div>`;
      } else if (task) {
        if (/(photo|फोटो|image|thumbnail|थंबनेल|poster|logo)/i.test(task)) {
          const j = addJob("DESIGN", task, 15); out.innerHTML = "🎨 Maya 4K फोटो बना रही है...";
          const r = await fetch(API + "/api/creative/ai-photo", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ prompt: task, width: 1280, height: 720 }) }).then(x => x.json());
          j.status = "DONE"; j.doneAt = new Date(); renderMon();
          const u = `${API}/api/creative/file?rel_path=${encodeURIComponent(r.rel_path)}`;
          out.innerHTML = r.ok ? `✅ 4K फोटो तैयार!<img class="gk-preview" src="${u}" /><div><a class="gk-fbtn" style="background:#38bdf8;color:#040712" href="${u}" download="${r.file}">⬇ Download</a><button class="gk-fbtn" style="background:#10b981;color:#fff" onclick="window.__gkTg('${r.rel_path}','DESIGN')">✈ Telegram</button></div>` : "❌ Failed";
        } else {
          const j = addJob("ADVISOR", task, 18); out.textContent = "🧠 Human Brain सही एम्प्लॉई चुनकर काम करवा रहा है...";
          const r = await fetch(API + "/api/brain/command", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ command: task }) }).then(x => x.json());
          j.status = "DONE"; j.doneAt = new Date(); renderMon();
          out.textContent = `🤖 AUTO-ASSIGNED: ${(r.agents_used || []).join(", ")}\n\n${r.verdict || "Done!"}\n\n🔐 Saved: ${r.ceo_vault_file || ""}`;
        }
      }
    } catch (e) { out.textContent = "❌ " + e.message; }
  };

  // Chat & Video Call Logic
  function speak(t) { if (!window.speechSynthesis) return; window.speechSynthesis.cancel(); const u = new SpeechSynthesisUtterance(t.slice(0, 320)); u.lang = "hi-IN"; window.speechSynthesis.speak(u); }
  async function toggleCam(off) {
    const v = document.getElementById("gk-my-cam"), l = document.getElementById("gk-cam-lbl");
    if (camStream || off) { if (camStream) { camStream.getTracks().forEach(t => t.stop()); camStream = null; } v.srcObject = null; l.style.display = "block"; return; }
    try { camStream = await navigator.mediaDevices.getUserMedia({ video: true, audio: false }); v.srcObject = camStream; l.style.display = "none"; } catch (e) {}
  }
  async function sendChat(txt) {
    const m = (txt || "").trim(); if (!m) return;
    const f = document.getElementById("gk-chat-feed"); f.innerHTML += `<div class="gk-msg user">${m.replace(/</g, "&lt;")}</div>`; f.scrollTop = f.scrollHeight;
    const r = await fetch(API + "/api/smart-chat/reply", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ message: m, current_agent: curAgent, history: hist }) }).then(x => x.json());
    if (r.handoff_note) f.innerHTML += `<div class="gk-handoff">${r.handoff_note}</div>`;
    curAgent = r.agent_id || curAgent; hist.push({ role: "user", content: m }, { role: "assistant", content: r.reply });
    document.getElementById("gk-speaker").textContent = `🤖 Active: ${r.agent_name} (${r.designation})`;
    document.getElementById("gk-vc-av").textContent = (r.agent_name || "AI").slice(0, 2).toUpperCase();
    document.getElementById("gk-vc-name").textContent = r.agent_name; document.getElementById("gk-vc-role").textContent = r.designation; document.getElementById("gk-vc-sub").textContent = r.reply;
    f.innerHTML += `<div class="gk-msg ai"><b style="color:#38bdf8">${r.agent_name}</b><br>${(r.reply || "").replace(/</g, "&lt;")}</div>`; f.scrollTop = f.scrollHeight;
    speak(r.reply || "");
  }
  function startMic(btn) {
    const SR = window.SpeechRecognition || window.webkitSpeechRecognition; if (!SR) return alert("Mic not supported");
    const rec = new SR(); rec.lang = "hi-IN"; const old = btn.textContent; btn.textContent = "🎙...";
    rec.onresult = (e) => { btn.textContent = old; sendChat(e.results[0][0].transcript); };
    rec.onerror = rec.onend = () => { btn.textContent = old; }; rec.start();
  }

  // Button Events
  document.getElementById("gk-b-task").onclick = () => { arBg.style.display = "flex"; };
  document.getElementById("gk-ar-close").onclick = () => { arBg.style.display = "none"; };
  document.getElementById("gk-b-chat").onclick = () => { chatBg.style.display = "flex"; };
  document.getElementById("gk-chat-close").onclick = document.getElementById("gk-vc-end").onclick = () => { chatBg.style.display = "none"; toggleCam(true); if (window.speechSynthesis) window.speechSynthesis.cancel(); };
  document.getElementById("gk-tc").onclick = () => { document.getElementById("gk-c-view").style.display = "block"; document.getElementById("gk-vcall-stage").style.display = "none"; document.getElementById("gk-tc").classList.add("active"); document.getElementById("gk-tv").classList.remove("active"); };
  document.getElementById("gk-tv").onclick = () => { document.getElementById("gk-c-view").style.display = "none"; document.getElementById("gk-vcall-stage").style.display = "block"; document.getElementById("gk-tv").classList.add("active"); document.getElementById("gk-tc").classList.remove("active"); if (!camStream) toggleCam(false); };
  document.getElementById("gk-c-send").onclick = () => { const i = document.getElementById("gk-c-inp"); sendChat(i.value); i.value = ""; };
  document.getElementById("gk-c-inp").addEventListener("keydown", e => { if (e.key === "Enter") { sendChat(e.target.value); e.target.value = ""; } });
  document.getElementById("gk-c-mic").onclick = function () { startMic(this); };
  document.getElementById("gk-vc-speak").onclick = function () { startMic(this); };
  document.getElementById("gk-vc-cam").onclick = () => toggleCam(false);
  document.getElementById("gk-b-mon").onclick = () => { mon.style.display = "flex"; renderMon(); };
  document.getElementById("gk-mt-live").onclick = function () { monTab = "live"; document.querySelectorAll(".gk-mtab").forEach(x => x.classList.remove("active")); this.classList.add("active"); renderMon(); };
  document.getElementById("gk-mt-team").onclick = function () { monTab = "team"; document.querySelectorAll(".gk-mtab").forEach(x => x.classList.remove("active")); this.classList.add("active"); renderMon(); };
  document.getElementById("gk-mt-vault").onclick = function () { monTab = "vault"; document.querySelectorAll(".gk-mtab").forEach(x => x.classList.remove("active")); this.classList.add("active"); renderMon(); };

  window.__gkRV = async (fn) => { const t = await fetch(`${API}/api/brain/vault/read?filename=${encodeURIComponent(fn)}`).then(r => r.text()); alert(`🔐 ${fn}\n\n` + t.slice(0, 1400)); };
  window.__gkTV = async (fn) => { const r = await fetch(`${API}/api/brain/vault/telegram`, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ filename: fn }) }).then(x => x.json()); alert(r.ok ? "✅ Telegram पर भेज दिया गया!" : "⚠ Error"); };
  window.__gkTg = async (p, emp) => { const r = await fetch(`${API}/api/hud/send-to-telegram`, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ rel_path: p, emp_name: emp || "AI" }) }).then(x => x.json()); alert(r.ok ? "✅ Telegram पर भेज दिया गया!" : "⚠ Error"); };
})();

/* === __GAUTAM_FILE_CHAT_V11__ === */
(function () {
  if (window.self !== window.top) return;
  if (window.__GAUTAM_FILE_CHAT_V11__) return;
  window.__GAUTAM_FILE_CHAT_V11__ = true;

  const API = (window.location.hostname.includes("web.app") || window.location.hostname.includes("firebaseapp.com"))
    ? "https://gk-ai-corporations.onrender.com"
    : window.location.origin;

  // Add "📝 File Chat & Modify" button to CEO STUDIO sidebar
  const menuItems = document.getElementById("gk-cm-items");
  if (menuItems && !document.getElementById("gk-b-fchat")) {
    const btn = document.createElement("button");
    btn.id = "gk-b-fchat";
    btn.className = "gk-cm-btn";
    btn.innerHTML = `<span>📝 File Chat & Modify</span><span>✏️</span>`;
    menuItems.insertBefore(btn, menuItems.children[1] || null);
  }

  const fcBg = document.createElement("div");
  fcBg.className = "gk-bg";
  fcBg.id = "gk-fc-bg";
  fcBg.innerHTML = `
    <div class="gk-box">
      <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:8px">
        <div>
          <h3 style="color:#38bdf8;font-size:15px">📝 File Chat & Auto-Modify</h3>
          <small id="gk-fc-file-lbl" style="color:#10b981">फाइल ऑटो-डिटेक्ट हो रही है...</small>
        </div>
        <button id="gk-fc-close" style="background:#1e293b;color:#fff;border:none;border-radius:8px;padding:5px 10px;cursor:pointer">✕</button>
      </div>

      <div style="display:grid;grid-template-columns:1.5fr 1fr;gap:8px;margin-bottom:6px">
        <input type="text" id="gk-fc-fname" placeholder="फाइल का नाम (जैसे 20270101_082706_task.txt)" style="margin:0" />
        <input type="text" id="gk-fc-emp" placeholder="Employee (जैसे JARVIS)" value="JARVIS" style="margin:0" />
      </div>

      <div style="display:flex;gap:6px;flex-wrap:wrap;margin:8px 0">
        <button class="gk-fbtn" style="background:#1e293b;color:#e2e8f0" onclick="window.__gkFcAsk('भाई तुम यह क्या बनाए हो और क्यों बनाए हो?', false)">❓ यह क्या बनाए हो?</button>
        <button class="gk-fbtn" style="background:#1e293b;color:#fde68a" onclick="window.__gkFcAsk('इस फाइल में क्या प्रॉब्लम या कमी है?', false)">🔍 क्या प्रॉब्लम है?</button>
        <button class="gk-fbtn" style="background:#059669;color:#fff" onclick="window.__gkFcAsk('इस फाइल को पूरा ठीक करो, साफ हिंदी में प्रोफेशनल बनाकर सेव करो।', true)">✨ Auto-Fix & Save</button>
      </div>

      <div id="gk-fc-feed" style="height:230px;overflow-y:auto;background:#060b18;border:1px solid #1e293b;border-radius:12px;padding:12px;margin-bottom:10px;display:flex;flex-direction:column;gap:8px">
        <div class="gk-msg ai"><b>🤖 File Assistant</b><br>किसी भी फाइल पर क्लिक करके यह पैनल खोलें — आप पूछ सकते हैं <i>"यह क्या बनाए हो?"</i> या सीधे <b>Modify & Save</b> करवा सकते हैं!</div>
      </div>

      <div style="display:flex;gap:6px">
        <input type="text" id="gk-fc-inp" style="margin:0;flex:1" placeholder="सवाल पूछें या बदलाव लिखें..." />
        <button id="gk-fc-ask-btn" class="gk-act-btn" style="background:#0284c7">💬 पूछें</button>
        <button id="gk-fc-mod-btn" class="gk-act-btn" style="background:#059669">✏️ Modify & Save</button>
      </div>
    </div>
  `;
  document.body.appendChild(fcBg);

  function detectOpenFile() {
    const txt = document.body.innerText || "";
    const m = txt.match(/([A-Za-z0-9_\-]+\.(?:txt|html|pdf|png|jpg|mp4|json|md|csv))/i);
    if (m && m[1]) {
      document.getElementById("gk-fc-fname").value = m[1];
      document.getElementById("gk-fc-file-lbl").textContent = "📄 Selected File: " + m[1];
    }
    const em = txt.match(/EMPLOYEE:\s*([A-Za-z]+)/i);
    if (em && em[1]) document.getElementById("gk-fc-emp").value = em[1].toUpperCase();
  }

  window.__gkFcAsk = async (q, modify) => {
    const fname = document.getElementById("gk-fc-fname").value.trim();
    const emp = document.getElementById("gk-fc-emp").value.trim() || "JARVIS";
    if (!fname) return alert("कृपया पहले फाइल का नाम लिखें या Workspace में फाइल खोलें!");
    const feed = document.getElementById("gk-fc-feed");
    feed.innerHTML += `<div class="gk-msg user">${modify ? "✏️ [MODIFY] " : ""}${q.replace(/</g, "&lt;")}</div>`;
    feed.scrollTop = feed.scrollHeight;

    try {
      const r = await fetch(API + "/api/file-chat/ask", {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ filename: fname, employee: emp, question: q, modify: !!modify })
      }).then(x => x.json());
      const msg = r.ok ? r.reply : ("❌ " + (r.error || "Error"));
      feed.innerHTML += `<div class="gk-msg ai"><b style="color:#38bdf8">${emp}</b><br>${msg.replace(/</g, "&lt;").replace(/\n/g, "<br>")}</div>`;
      feed.scrollTop = feed.scrollHeight;
    } catch (e) {
      feed.innerHTML += `<div class="gk-msg ai" style="color:#f87171">❌ ${e.message}</div>`;
    }
  };

  const openBtn = document.getElementById("gk-b-fchat");
  if (openBtn) openBtn.onclick = () => { detectOpenFile(); fcBg.style.display = "flex"; document.getElementById("gk-fc-inp").focus(); };
  document.getElementById("gk-fc-close").onclick = () => { fcBg.style.display = "none"; };
  document.getElementById("gk-fc-ask-btn").onclick = () => { const i = document.getElementById("gk-fc-inp"); if (i.value.trim()) { window.__gkFcAsk(i.value.trim(), false); i.value = ""; } };
  document.getElementById("gk-fc-mod-btn").onclick = () => { const i = document.getElementById("gk-fc-inp"); if (i.value.trim()) { window.__gkFcAsk(i.value.trim(), true); i.value = ""; } };
  document.getElementById("gk-fc-inp").addEventListener("keydown", e => { if (e.key === "Enter" && e.target.value.trim()) { window.__gkFcAsk(e.target.value.trim(), false); e.target.value = ""; } });
})();

/* === __GAUTAM_WORKSPACE_UI_V12__ === */
(function () {
  if (window.self !== window.top) return;
  if (window.__GAUTAM_WORKSPACE_UI_V12__) return;
  window.__GAUTAM_WORKSPACE_UI_V12__ = true;

  const API = (window.location.hostname.includes("web.app") || window.location.hostname.includes("firebaseapp.com"))
    ? "https://gk-ai-corporations.onrender.com"
    : window.location.origin;

  // 1. Sleek Modern UI Polish CSS
  const st = document.createElement("style");
  st.textContent = `
    /* Smooth scrollbars & modern glass polish */
    ::-webkit-scrollbar { width: 6px; height: 6px; }
    ::-webkit-scrollbar-track { background: #070d1d; }
    ::-webkit-scrollbar-thumb { background: #1e3a5f; border-radius: 99px; }
    ::-webkit-scrollbar-thumb:hover { background: #38bdf8; }

    video {
      border-radius: 14px !important;
      box-shadow: 0 12px 36px rgba(0, 0, 0, 0.65) !important;
      border: 1px solid rgba(56, 189, 248, 0.25) !important;
    }

    /* Inline Smart File-Chat Bar docked cleanly at bottom-right inside Workspace view */
    #gk-inline-fchat {
      position: fixed;
      right: 12px;
      bottom: 68px;
      width: 318px;
      background: rgba(9, 16, 34, 0.96);
      border: 1px solid #1e3a5f;
      border-radius: 14px;
      padding: 10px;
      z-index: 9980;
      font-family: 'Segoe UI', system-ui, sans-serif;
      color: #f1f5f9;
      box-shadow: 0 12px 34px rgba(0, 0, 0, 0.75);
      backdrop-filter: blur(10px);
      display: none;
      flex-direction: column;
      gap: 7px;
    }
    .gk-ifc-top {
      display: flex; justify-content: space-between; align-items: center;
      font-size: 11px; color: #38bdf8; font-weight: 700;
      border-bottom: 1px solid #1e293b; padding-bottom: 6px;
    }
    .gk-ifc-chips { display: flex; gap: 5px; flex-wrap: wrap; }
    .gk-ifc-chip {
      background: #0f1b38; border: 1px solid #24365c; color: #cbd5e1;
      border-radius: 99px; padding: 4px 8px; font-size: 10px; font-weight: 700;
      cursor: pointer; transition: all .15s;
    }
    .gk-ifc-chip:hover { border-color: #38bdf8; color: #fff; background: #162a54; }
    .gk-ifc-chip.mod { background: rgba(16,185,129,0.16); border-color: #10b981; color: #6ee7b7; }
    #gk-ifc-log {
      max-height: 185px; overflow-y: auto; display: flex; flex-direction: column; gap: 6px;
      font-size: 11.5px; line-height: 1.45;
    }
    .gk-ifc-msg { padding: 7px 9px; border-radius: 10px; word-break: break-word; }
    .gk-ifc-msg.u { background: #1d4ed8; color: #fff; align-self: flex-end; max-width: 88%; }
    .gk-ifc-msg.a { background: #0f1a33; border: 1px solid #1e3a5f; color: #e2e8f0; align-self: flex-start; max-width: 94%; }
    .gk-ifc-row { display: flex; gap: 5px; }
    #gk-ifc-in {
      flex: 1; background: #060b18; border: 1px solid #2b3d63; color: #fff;
      border-radius: 8px; padding: 7px 9px; font-size: 12px; outline: none;
    }
    #gk-ifc-in:focus { border-color: #38bdf8; }
    .gk-ifc-send {
      background: linear-gradient(90deg, #0284c7, #2563eb); border: none; color: #fff;
      border-radius: 8px; padding: 0 11px; font-size: 11px; font-weight: 700; cursor: pointer;
    }
  `;
  document.head.appendChild(st);

  // 2. Inline Right-Side Smart File Chat Widget (Auto-shows only in Workspace Files view)
  const box = document.createElement("div");
  box.id = "gk-inline-fchat";
  box.innerHTML = `
    <div class="gk-ifc-top">
      <span id="gk-ifc-fname">📄 File Auto-Detect</span>
      <span id="gk-ifc-min" style="cursor:pointer;color:#94a3b8" title="Hide/Show">−</span>
    </div>
    <div id="gk-ifc-body" style="display:flex;flex-direction:column;gap:7px">
      <div class="gk-ifc-chips">
        <button class="gk-ifc-chip" onclick="window.__gkIfcSend('भाई तुम यह क्या बनाए हो और क्यों बनाए हो?', false)">❓ ये क्या बनाए हो?</button>
        <button class="gk-ifc-chip" onclick="window.__gkIfcSend('इस फाइल में क्या कमी या प्रॉब्लम है?', false)">🔍 क्या कमी है?</button>
        <button class="gk-ifc-chip mod" onclick="window.__gkIfcSend('इस फाइल को बेहतर और प्रोफेशनल बनाकर सेव करो।', true)">✨ Modify & Save</button>
      </div>
      <div id="gk-ifc-log"></div>
      <div class="gk-ifc-row">
        <input id="gk-ifc-in" placeholder="इस फाइल के बारे में पूछें या बदलवाएं..." />
        <button id="gk-ifc-go" class="gk-ifc-send">Send</button>
      </div>
    </div>
  `;
  document.body.appendChild(box);

  let activeFile = "";
  let activeEmp = "JARVIS";

  document.getElementById("gk-ifc-min").onclick = () => {
    const b = document.getElementById("gk-ifc-body"), t = document.getElementById("gk-ifc-min");
    const hide = b.style.display !== "none";
    b.style.display = hide ? "none" : "flex";
    t.textContent = hide ? "+" : "−";
  };

  window.__gkIfcSend = async (q, modify) => {
    const text = (q || "").trim();
    if (!text) return;
    if (!activeFile) return alert("कृपया पहले बाईं लिस्ट से किसी फाइल पर क्लिक करें!");
    const log = document.getElementById("gk-ifc-log");
    log.innerHTML += `<div class="gk-ifc-msg u">${modify ? "✏️ " : ""}${text.replace(/</g, "&lt;")}</div>`;
    log.scrollTop = log.scrollHeight;

    try {
      const r = await fetch(API + "/api/file-chat/ask", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ filename: activeFile, employee: activeEmp, question: text, modify: !!modify })
      }).then(x => x.json());
      const ans = r.ok ? r.reply : ("❌ " + (r.error || "Error"));
      log.innerHTML += `<div class="gk-ifc-msg a"><b style="color:#38bdf8">${activeEmp}</b><br>${ans.replace(/</g, "&lt;").replace(/\n/g, "<br>")}</div>`;
      log.scrollTop = log.scrollHeight;
    } catch (e) {
      log.innerHTML += `<div class="gk-ifc-msg a" style="color:#f87171">❌ ${e.message}</div>`;
    }
  };

  document.getElementById("gk-ifc-go").onclick = () => {
    const i = document.getElementById("gk-ifc-in");
    if (i.value.trim()) { window.__gkIfcSend(i.value.trim(), false); i.value = ""; }
  };
  document.getElementById("gk-ifc-in").addEventListener("keydown", (e) => {
    if (e.key === "Enter" && e.target.value.trim()) {
      window.__gkIfcSend(e.target.value.trim(), false);
      e.target.value = "";
    }
  });

  // Auto-detect when user is in Workspace Files & which file is currently open
  setInterval(() => {
    const txt = document.body.innerText || "";
    const inWorkspace = txt.includes("Workspace Files & AI Media Studio") || txt.includes("Ask Employee About Files");
    box.style.display = inWorkspace ? "flex" : "none";
    if (!inWorkspace) return;

    // Detect open file near Rename/Download bar
    const m = txt.match(/([A-Za-z0-9_\-]+\.(?:mp4|png|jpg|jpeg|pdf|html|txt|md|csv|json))\s*(?:\n|\s)*(?:Team Workspace|Jarvis|Rohan|Maya|Vikram|Aria|Finzo|Neon)/i)
           || txt.match(/([A-Za-z0-9_\-]+\.(?:mp4|png|jpg|jpeg|pdf|html|txt|md|csv|json))/i);
    if (m && m[1] && m[1] !== activeFile) {
      activeFile = m[1];
      document.getElementById("gk-ifc-fname").textContent = "📄 " + activeFile.slice(0, 28);
    }
    const em = txt.match(/EMPLOYEE:\s*([A-Za-z]+)/i);
    if (em && em[1]) activeEmp = em[1].toUpperCase();
  }, 900);
})();

/* === __GAUTAM_3D_HUMAN_PRO_V13__ === */
(function () {
  if (window.self !== window.top) return;
  if (window.__GAUTAM_3D_HUMAN_PRO_V13__) return;
  window.__GAUTAM_3D_HUMAN_PRO_V13__ = true;

  const API = (window.location.hostname.includes("web.app") || window.location.hostname.includes("firebaseapp.com"))
    ? "https://gk-ai-corporations.onrender.com"
    : window.location.origin;

  // Realistic 3D-rendered human portrait avatars (DiceBear 3D / studio photorealistic style with crisp fallback)
  const HUMAN_3D = {
    ALEX:     "https://images.unsplash.com/photo-1560250097-0b93528c311a?w=240&h=240&fit=crop&crop=faces",
    NEON:     "https://images.unsplash.com/photo-1506794778202-cad84cf45f1d?w=240&h=240&fit=crop&crop=faces",
    NOVA:     "https://images.unsplash.com/photo-1573496359142-b8d87734a5a2?w=240&h=240&fit=crop&crop=faces",
    JARVIS:   "https://images.unsplash.com/photo-1507003211169-0a1dd7228f2d?w=240&h=240&fit=crop&crop=faces",
    SOPHIA:   "https://images.unsplash.com/photo-1580489944761-15a19d654956?w=240&h=240&fit=crop&crop=faces",
    VISION:   "https://images.unsplash.com/photo-1519085360753-af0119f7cbe7?w=240&h=240&fit=crop&crop=faces",
    FINZO:    "https://images.unsplash.com/photo-1472099645785-5658abf4ff4e?w=240&h=240&fit=crop&crop=faces",
    LUCAS:    "https://images.unsplash.com/photo-1539571696357-5a69c17a67c6?w=240&h=240&fit=crop&crop=faces",
    ARIA:     "https://images.unsplash.com/photo-1534528741775-53994a69daeb?w=240&h=240&fit=crop&crop=faces",
    PIXEL:    "https://images.unsplash.com/photo-1544005313-94ddf0286df2?w=240&h=240&fit=crop&crop=faces",
    RYAN:     "https://images.unsplash.com/photo-1500648767791-00dcc994a43e?w=240&h=240&fit=crop&crop=faces",
    CYRUS:    "https://images.unsplash.com/photo-1531427186611-ecfd6d936c79?w=240&h=240&fit=crop&crop=faces",
    CHANAKYA: "https://images.unsplash.com/photo-1556157382-97eda2d62296?w=240&h=240&fit=crop&crop=faces",
    RAGHAV:   "https://images.unsplash.com/photo-1566492031773-4f4e44671857?w=240&h=240&fit=crop&crop=faces",
    PRIYA:    "https://images.unsplash.com/photo-1573497019940-1c28c88b4f3e?w=240&h=240&fit=crop&crop=faces",
    ARJUN:    "https://images.unsplash.com/photo-1519345182560-3f2917c472ef?w=240&h=240&fit=crop&crop=faces",
    KABIR:    "https://images.unsplash.com/photo-1504257432389-52343af06ae3?w=240&h=240&fit=crop&crop=faces",
    ROHAN:    "https://images.unsplash.com/photo-1522075469751-3a6694fb2f61?w=240&h=240&fit=crop&crop=faces",
    MAYA:     "https://images.unsplash.com/photo-1544717305-2782549b5136?w=240&h=240&fit=crop&crop=faces",
    RIYA:     "https://images.unsplash.com/photo-1517841905240-472988babdf9?w=240&h=240&fit=crop&crop=faces",
    DEV:      "https://images.unsplash.com/photo-1492562080023-ab3db95bfbce?w=240&h=240&fit=crop&crop=faces",
    SAMIR:    "https://images.unsplash.com/photo-1527980965255-d3b416303d12?w=240&h=240&fit=crop&crop=faces",
    NEHA:     "https://images.unsplash.com/photo-1524504388940-b1c1722653e1?w=240&h=240&fit=crop&crop=faces",
    ARYAN:    "https://images.unsplash.com/photo-1506794778202-cad84cf45f1d?w=240&h=240&fit=crop&crop=faces",
    VIKRAM:   "https://images.unsplash.com/photo-1560250097-0b93528c311a?w=240&h=240&fit=crop&crop=faces"
  };

  // 1. GLOBAL 3D GLASSMORPHISM + REALISTIC HUMAN AVATAR + THEME CSS
  const st = document.createElement("style");
  st.textContent = `
    body.gk-theme-cyber { filter: saturate(1.18) contrast(1.04); }
    body.gk-theme-gold  { filter: sepia(0.14) saturate(1.15) contrast(1.05); }

    /* Realistic 3D Human Avatar Ring */
    .gk-3d-human-wrap {
      position: relative;
      display: inline-flex;
      align-items: center;
      justify-content: center;
      border-radius: 50%;
      padding: 3px;
      background: linear-gradient(135deg, #38bdf8, #a855f7, #10b981);
      box-shadow: 0 10px 28px rgba(56, 189, 248, 0.35), inset 0 2px 6px rgba(255,255,255,0.4);
      transform-style: preserve-3d;
      transition: transform 0.25s ease, box-shadow 0.25s ease;
      animation: gkBreathe 3.2s ease-in-out infinite;
    }
    .gk-3d-human-wrap:hover {
      transform: perspective(600px) rotateY(10deg) rotateX(6deg) scale(1.08);
      box-shadow: 0 16px 36px rgba(168, 85, 247, 0.55);
    }
    .gk-3d-human-img {
      width: 66px; height: 66px; border-radius: 50%;
      object-fit: cover; border: 2px solid #0b1224;
      display: block;
    }
    .gk-3d-live-dot {
      position: absolute; bottom: 2px; right: 2px;
      width: 13px; height: 13px; border-radius: 50%;
      background: #10b981; border: 2px solid #0b1224;
      box-shadow: 0 0 10px #10b981;
    }
    @keyframes gkBreathe {
      0%, 100% { transform: translateY(0px); }
      50% { transform: translateY(-3px); }
    }

    /* PRO CONTROLLER DOCK (Top-Right Sleek Pill + Expandable Panel) */
    #gk-pro-ctrl-btn {
      position: fixed; bottom: 16px; left: 215px; z-index: 9995;
      background: linear-gradient(90deg, #0f172a, #1e293b);
      border: 1px solid #38bdf8; color: #f8fafc;
      border-radius: 99px; padding: 7px 14px;
      font-family: 'Segoe UI', system-ui, sans-serif;
      font-size: 11.5px; font-weight: 700; cursor: pointer;
      display: flex; align-items: center; gap: 7px;
      box-shadow: 0 8px 24px rgba(0,0,0,0.6);
      transition: all .18s;
    }
    #gk-pro-ctrl-btn:hover { background: #1e3a5f; transform: translateY(-1px); }

    #gk-pro-ctrl-panel {
      position: fixed; bottom: 58px; left: 215px; width: 320px; max-width: 92vw;
      background: rgba(8, 14, 30, 0.97); border: 1px solid #38bdf8;
      border-radius: 16px; padding: 14px; z-index: 100020;
      font-family: 'Segoe UI', system-ui, sans-serif; color: #f1f5f9;
      box-shadow: 0 22px 60px rgba(0,0,0,0.88); backdrop-filter: blur(12px);
      display: none; flex-direction: column; gap: 10px;
    }
    .gk-pc-sec { font-size: 10px; font-weight: 800; color: #94a3b8; letter-spacing: .6px; margin-bottom: 4px; }
    .gk-pc-row { display: flex; gap: 6px; flex-wrap: wrap; }
    .gk-pc-btn {
      flex: 1; min-width: 72px; background: #0f1b38; border: 1px solid #24365c;
      color: #cbd5e1; border-radius: 8px; padding: 6px 8px;
      font-size: 11px; font-weight: 700; cursor: pointer; text-align: center;
    }
    .gk-pc-btn:hover, .gk-pc-btn.on { background: #2563eb; border-color: #38bdf8; color: #fff; }
    .gk-pc-btn.stop { background: #7f1d1d; border-color: #ef4444; color: #fecaca; }

    /* CTRL+K QUICK COMMAND PALETTE */
    #gk-cmd-bg {
      position: fixed; inset: 0; background: rgba(2,6,23,0.78); z-index: 100030;
      display: none; align-items: flex-start; justify-content: center; padding-top: 12vh;
      backdrop-filter: blur(6px); font-family: 'Segoe UI', system-ui, sans-serif;
    }
    #gk-cmd-box {
      width: 540px; max-width: 94vw; background: #0b1224;
      border: 1px solid #38bdf8; border-radius: 16px; padding: 14px;
      box-shadow: 0 24px 70px rgba(0,0,0,0.9); color: #f8fafc;
    }
    #gk-cmd-in {
      width: 100%; background: #060b18; border: 1px solid #2b3d63;
      color: #fff; border-radius: 10px; padding: 11px 14px;
      font-size: 14px; outline: none; margin-bottom: 10px;
    }
    .gk-cmd-item {
      padding: 8px 10px; border-radius: 8px; font-size: 12px; cursor: pointer;
      display: flex; justify-content: space-between; align-items: center;
    }
    .gk-cmd-item:hover { background: #16223d; color: #38bdf8; }
  `;
  document.head.appendChild(st);

  // 2. PRO CONTROLLER BUTTON & PANEL
  const ctrlBtn = document.createElement("button");
  ctrlBtn.id = "gk-pro-ctrl-btn";
  ctrlBtn.innerHTML = `<span>🎮 Pro Controller</span><span style="color:#38bdf8;font-size:10px">Ctrl+K</span>`;
  document.body.appendChild(ctrlBtn);

  const ctrlPanel = document.createElement("div");
  ctrlPanel.id = "gk-pro-ctrl-panel";
  ctrlPanel.innerHTML = `
    <div style="display:flex;justify-content:space-between;align-items:center;border-bottom:1px solid #1e293b;padding-bottom:6px">
      <b style="color:#38bdf8;font-size:13px">🎮 CEO Pro Controller</b>
      <button id="gk-pc-close" style="background:#1e293b;color:#fff;border:none;border-radius:6px;padding:3px 8px;cursor:pointer">✕</button>
    </div>

    <div>
      <div class="gk-pc-sec">⚙️ COMPANY OPERATING MODE</div>
      <div class="gk-pc-row">
        <button class="gk-pc-btn on" data-mode="MANUAL">Manual</button>
        <button class="gk-pc-btn" data-mode="ASSISTED">Assisted</button>
        <button class="gk-pc-btn" data-mode="AUTONOMOUS">Auto</button>
      </div>
    </div>

    <div>
      <div class="gk-pc-sec">🎨 STUDIO LIGHTING / THEME</div>
      <div class="gk-pc-row">
        <button class="gk-pc-btn on" data-theme="default">Studio Dark</button>
        <button class="gk-pc-btn" data-theme="cyber">Cyber Neon</button>
        <button class="gk-pc-btn" data-theme="gold">Exec Gold</button>
      </div>
    </div>

    <div>
      <div class="gk-pc-sec">⚡ EXTRA CONTROLS</div>
      <div class="gk-pc-row">
        <button id="gk-pc-cmd" class="gk-pc-btn">🔍 Quick Cmd</button>
        <button id="gk-pc-3d" class="gk-pc-btn">🧑 Refresh 3D</button>
        <button id="gk-pc-stop" class="gk-pc-btn stop">🛑 E-Stop</button>
      </div>
    </div>
  `;
  document.body.appendChild(ctrlPanel);

  ctrlBtn.onclick = () => { ctrlPanel.style.display = ctrlPanel.style.display === "flex" ? "none" : "flex"; };
  document.getElementById("gk-pc-close").onclick = () => { ctrlPanel.style.display = "none"; };

  // Mode Switcher
  ctrlPanel.querySelectorAll("[data-mode]").forEach(b => {
    b.onclick = async () => {
      ctrlPanel.querySelectorAll("[data-mode]").forEach(x => x.classList.remove("on"));
      b.classList.add("on");
      await fetch(API + "/api/company/mode", {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ operating_mode: b.dataset.mode, monthly_api_budget_inr: 1000, emergency_stopped: false })
      }).catch(() => {});
    };
  });

  // Theme Switcher
  ctrlPanel.querySelectorAll("[data-theme]").forEach(b => {
    b.onclick = () => {
      ctrlPanel.querySelectorAll("[data-theme]").forEach(x => x.classList.remove("on"));
      b.classList.add("on");
      document.body.classList.remove("gk-theme-cyber", "gk-theme-gold");
      if (b.dataset.theme === "cyber") document.body.classList.add("gk-theme-cyber");
      if (b.dataset.theme === "gold")  document.body.classList.add("gk-theme-gold");
    };
  });

  // Emergency Stop
  let estopped = false;
  document.getElementById("gk-pc-stop").onclick = async function () {
    estopped = !estopped;
    this.textContent = estopped ? "▶ Resume" : "🛑 E-Stop";
    await fetch(API + "/api/company/mode", {
      method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ operating_mode: "MANUAL", monthly_api_budget_inr: 1000, emergency_stopped: estopped })
    }).catch(() => {});
    alert(estopped ? "🛑 Emergency Stop Active — सभी बैकग्राउंड टास्क रोक दिए गए हैं।" : "✅ Company Resumed!");
  };

  // 3. CTRL+K QUICK COMMAND PALETTE
  const cmdBg = document.createElement("div");
  cmdBg.id = "gk-cmd-bg";
  cmdBg.innerHTML = `
    <div id="gk-cmd-box">
      <input id="gk-cmd-in" placeholder="⚡ कोई भी कमांड लिखें (जैसे: '1280x720 Thumbnail बनाओ', 'PDF रिपोर्ट बनाओ', या Enter दबाएं)..." />
      <div class="gk-cmd-item" onclick="document.getElementById('gk-b-task')?.click();document.getElementById('gk-cmd-bg').style.display='none'"><span>🚀 Open Task & Media Studio</span><small>Video / Photo / AI</small></div>
      <div class="gk-cmd-item" onclick="document.getElementById('gk-b-chat')?.click();document.getElementById('gk-cmd-bg').style.display='none'"><span>💬 Open Smart Auto-Chat & Video Call</span><small>Live Talk</small></div>
      <div class="gk-cmd-item" onclick="document.getElementById('gk-b-mon')?.click();document.getElementById('gk-cmd-bg').style.display='none'"><span>📡 Open Live Employee Monitor</span><small>19 Staff</small></div>
      <div class="gk-cmd-item" onclick="window.open('/office-pro','_blank');document.getElementById('gk-cmd-bg').style.display='none'"><span>🏢 Open 4-Room Virtual Office Pro</span><small>New Tab</small></div>
    </div>
  `;
  document.body.appendChild(cmdBg);

  function openCmd() { cmdBg.style.display = "flex"; document.getElementById("gk-cmd-in").focus(); }
  document.getElementById("gk-pc-cmd").onclick = () => { ctrlPanel.style.display = "none"; openCmd(); };
  cmdBg.onclick = (e) => { if (e.target === cmdBg) cmdBg.style.display = "none"; };
  document.addEventListener("keydown", (e) => {
    if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "k") { e.preventDefault(); openCmd(); }
    if (e.key === "Escape") cmdBg.style.display = "none";
  });
  document.getElementById("gk-cmd-in").addEventListener("keydown", async (e) => {
    if (e.key === "Enter" && e.target.value.trim()) {
      const q = e.target.value.trim();
      e.target.value = "";
      cmdBg.style.display = "none";
      const tt = /thumb|poster|photo/i.test(q) ? "thumbnail" : (/pdf|report/i.test(q) ? "pdf" : (/web|site/i.test(q) ? "website" : "thumbnail"));
      const r = await fetch(API + "/api/company/run-tool-task", {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ employee: "AUTO", task_type: tt, title: q, details: q })
      }).then(x => x.json()).catch(err => ({ ok: false, error: err.message }));
      alert(r.ok ? `✅ असली फाइल बन गई: ${r.rel_path}` : `❌ ${r.error}`);
    }
  });

  // 4. AUTO-UPGRADE 2D CARTOON AVATARS TO REALISTIC 3D HUMAN PORTRAITS
  function upgradeAvatarsTo3DHuman() {
    // Upgrade SVG cartoon avatars inside Live Virtual Office & Boardroom cards
    document.querySelectorAll("svg").forEach(svg => {
      if (svg.dataset.gk3dDone) return;
      const box = svg.closest("div");
      if (!box) return;
      const rect = svg.getBoundingClientRect();
      if (rect.width < 45 || rect.height < 45 || rect.width > 240) return;

      const cardText = (box.parentElement?.innerText || box.innerText || "").toUpperCase();
      let matchedKey = null;
      for (const k of Object.keys(HUMAN_3D)) {
        if (cardText.includes(k)) { matchedKey = k; break; }
      }
      if (!matchedKey && (cardText.includes("EXECUTIVE VIDEO BOARDROOM") || cardText.includes("WORKING"))) {
        const keys = Object.keys(HUMAN_3D);
        matchedKey = keys[Math.floor(Math.random() * keys.length)];
      }
      if (!matchedKey) return;

      svg.dataset.gk3dDone = "1";
      const wrap = document.createElement("div");
      wrap.className = "gk-3d-human-wrap";
      wrap.innerHTML = `<img class="gk-3d-human-img" src="${HUMAN_3D[matchedKey]}" alt="${matchedKey}" /><span class="gk-3d-live-dot"></span>`;
      svg.replaceWith(wrap);
    });
  }

  document.getElementById("gk-pc-3d").onclick = upgradeAvatarsTo3DHuman;
  setInterval(upgradeAvatarsTo3DHuman, 1200);
})();

/* === __GAUTAM_WHATSAPP_CEO_V14__ === */
(function () {
  if (window.self !== window.top) return;
  if (window.__GAUTAM_WHATSAPP_CEO_V14__) return;
  window.__GAUTAM_WHATSAPP_CEO_V14__ = true;

  const API = (window.location.hostname.includes("web.app") || window.location.hostname.includes("firebaseapp.com"))
    ? "https://gk-ai-corporations.onrender.com"
    : window.location.origin;

  // Add green WhatsApp Control button in CEO STUDIO sidebar
  const menuItems = document.getElementById("gk-cm-items");
  if (menuItems && !document.getElementById("gk-b-wa")) {
    const btn = document.createElement("button");
    btn.id = "gk-b-wa";
    btn.className = "gk-cm-btn";
    btn.style.borderColor = "#10b981";
    btn.style.background = "rgba(16,185,129,0.14)";
    btn.innerHTML = `<span>📱 WhatsApp Control</span><span style="color:#34d399;font-size:10px">LIVE</span>`;
    menuItems.insertBefore(btn, menuItems.firstChild);
  }

  const waBg = document.createElement("div");
  waBg.className = "gk-bg";
  waBg.id = "gk-wa-bg";
  waBg.innerHTML = `
    <div class="gk-box" style="width:650px">
      <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:8px">
        <div>
          <h3 style="color:#34d399;font-size:15px">📱 WhatsApp CEO Control & 🧠 Gautam AI Super-Brain</h3>
          <small style="color:#94a3b8">Authorized CEO Number: <b style="color:#fde68a">+91 8999268120</b> • किसी भी एम्प्लॉई को @नाम से कंट्रोल करें</small>
        </div>
        <button id="gk-wa-close" style="background:#1e293b;color:#fff;border:none;border-radius:8px;padding:5px 10px;cursor:pointer">✕</button>
      </div>

      <div style="display:flex;gap:6px;flex-wrap:wrap;margin-bottom:8px">
        <button class="gk-fbtn" style="background:#064e3b;color:#6ee7b7" onclick="window.__gkWaSend('/status')">📊 /status</button>
        <button class="gk-fbtn" style="background:#1e293b;color:#38bdf8" onclick="window.__gkWaSend('@gautam आज कंपनी के लिए सबसे ज़रूरी 3 काम बताओ')">🧠 @gautam</button>
        <button class="gk-fbtn" style="background:#1e293b;color:#e2e8f0" onclick="window.__gkWaSend('@alex पूरी टीम का स्टेटस बताओ')">👔 @alex</button>
        <button class="gk-fbtn" style="background:#1e293b;color:#f472b6" onclick="window.__gkWaSend('/thumb Gautam AI Live')">🎨 /thumb</button>
        <button class="gk-fbtn" style="background:#1e293b;color:#fbbf24" onclick="window.__gkWaSend('/pdf Daily CEO Report')">📄 /pdf</button>
        <button class="gk-fbtn" style="background:#1e293b;color:#a78bfa" onclick="window.__gkWaSend('/help')">❓ /help</button>
      </div>

      <div id="gk-wa-feed" style="height:240px;overflow-y:auto;background:#060b18;border:1px solid #1e293b;border-radius:12px;padding:12px;margin-bottom:10px;display:flex;flex-direction:column;gap:8px">
        <div class="gk-msg ai"><b style="color:#34d399">🧠 Gautam AI Super-Brain (WhatsApp Hub)</b><br>नमस्ते सर! आपका नंबर <b>8999268120</b> वेरिफाइड है। ऊपर के बटन दबाएं या नीचे <code>@alex</code>, <code>@neon</code>, <code>@aria</code>, <code>@ryan</code>, <code>@finzo</code> लिखकर किसी से भी बात करें!</div>
      </div>

      <div style="display:flex;gap:6px;margin-bottom:12px">
        <input type="text" id="gk-wa-inp" style="margin:0;flex:1" placeholder="WhatsApp कमांड लिखें (जैसे: @neon एक वेबसाइट बनाओ या /thumb ...)" />
        <button id="gk-wa-go" class="gk-act-btn" style="background:#10b981">Send ✈</button>
      </div>

      <details style="background:#060b18;border:1px solid #1e293b;border-radius:10px;padding:8px 10px;font-size:11.5px">
        <summary style="cursor:pointer;color:#38bdf8;font-weight:700">⚙️ Real WhatsApp Cloud API Connect (Meta Webhook Setup)</summary>
        <div style="margin-top:8px;color:#94a3b8;line-height:1.5">
          Webhook URL: <code style="color:#fde68a">/api/whatsapp/webhook</code> • Verify Token: <code style="color:#fde68a">gautam_ai_ceo_8999268120</code>
          <div style="display:grid;grid-template-columns:1fr 1fr;gap:6px;margin-top:6px">
            <input type="text" id="gk-wa-tok" placeholder="Meta WhatsApp Access Token" style="margin:0;font-size:11px" />
            <input type="text" id="gk-wa-pid" placeholder="WhatsApp Phone Number ID" style="margin:0;font-size:11px" />
          </div>
          <button id="gk-wa-savecfg" class="gk-act-btn" style="margin-top:6px;padding:6px 12px;font-size:11px">💾 Save WhatsApp API Keys</button>
        </div>
      </details>
    </div>
  `;
  document.body.appendChild(waBg);

  window.__gkWaSend = async (txt) => {
    const m = (txt || "").trim();
    if (!m) return;
    const feed = document.getElementById("gk-wa-feed");
    feed.innerHTML += `<div class="gk-msg user">📱 [8999268120]<br>${m.replace(/</g, "&lt;")}</div>`;
    feed.scrollTop = feed.scrollHeight;
    try {
      const r = await fetch(API + "/api/whatsapp/command", {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ sender: "918999268120", message: m })
      }).then(x => x.json());
      const rep = (r.reply || "Done").replace(/</g, "&lt;").replace(/\n/g, "<br>");
      feed.innerHTML += `<div class="gk-msg ai">${rep}</div>`;
      feed.scrollTop = feed.scrollHeight;
    } catch (e) {
      feed.innerHTML += `<div class="gk-msg ai" style="color:#f87171">❌ ${e.message}</div>`;
    }
  };

  const openWa = document.getElementById("gk-b-wa");
  if (openWa) openWa.onclick = () => { waBg.style.display = "flex"; document.getElementById("gk-wa-inp").focus(); };
  document.getElementById("gk-wa-close").onclick = () => { waBg.style.display = "none"; };
  document.getElementById("gk-wa-go").onclick = () => { const i = document.getElementById("gk-wa-inp"); if (i.value.trim()) { window.__gkWaSend(i.value.trim()); i.value = ""; } };
  document.getElementById("gk-wa-inp").addEventListener("keydown", e => { if (e.key === "Enter" && e.target.value.trim()) { window.__gkWaSend(e.target.value.trim()); e.target.value = ""; } });
  document.getElementById("gk-wa-savecfg").onclick = async () => {
    const r = await fetch(API + "/api/whatsapp/config", {
      method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        whatsapp_token: document.getElementById("gk-wa-tok").value.trim(),
        whatsapp_phone_id: document.getElementById("gk-wa-pid").value.trim()
      })
    }).then(x => x.json());
    alert(r.ok ? "✅ " + r.message : "❌ Error");
  };
})();

/* === __GAUTAM_MOBILE_VIEW_V15__ === */
(function () {
  if (window.__GAUTAM_MOBILE_VIEW_V15__) return;
  window.__GAUTAM_MOBILE_VIEW_V15__ = true;

  const st = document.createElement("style");
  st.textContent = `
    #gk-mob-menu-btn {
      display: none;
      position: fixed; bottom: 16px; right: 16px; z-index: 100050;
      background: linear-gradient(135deg, #2563eb, #10b981);
      color: #fff; border: none; border-radius: 50%;
      width: 50px; height: 50px; font-size: 20px; font-weight: 800;
      box-shadow: 0 8px 24px rgba(37,99,235,0.55); cursor: pointer;
    }

    @media (max-width: 820px) {
      html, body { overflow-x: hidden !important; max-width: 100vw !important; }
      #gk-mob-menu-btn { display: flex; align-items: center; justify-content: center; }

      /* Sidebar को मोबाइल में स्लाइड-ड्रॉअर बनाएं */
      aside, nav, .sidebar, [class*="sidebar"] {
        position: fixed !important;
        top: 0; left: -290px; bottom: 0;
        width: 265px !important; max-width: 82vw !important;
        z-index: 100040 !important;
        transition: left 0.25s ease !important;
        overflow-y: auto !important;
        box-shadow: 8px 0 30px rgba(0,0,0,0.85);
      }
      body.gk-mob-open aside,
      body.gk-mob-open nav,
      body.gk-mob-open .sidebar,
      body.gk-mob-open [class*="sidebar"] {
        left: 0 !important;
      }

      /* Main content को फुल-विड्थ और 1-कॉलम ग्रिड बनाएं */
      main, .main, .content, [class*="main-content"] {
        margin-left: 0 !important;
        width: 100% !important;
        padding: 10px !important;
      }
      [style*="grid-template-columns"] {
        grid-template-columns: 1fr !important;
      }

      /* Popups & Modals को मोबाइल स्क्रीन में फिट करें */
      .gk-box, #gk-cmd-box {
        width: 95vw !important;
        max-height: 88vh !important;
        overflow-y: auto !important;
        padding: 12px !important;
      }
      #gk-pro-ctrl-btn {
        left: 14px !important;
        bottom: 18px !important;
        padding: 8px 12px !important;
        font-size: 11px !important;
      }
      #gk-pro-ctrl-panel {
        left: 4vw !important;
        width: 92vw !important;
        bottom: 66px !important;
      }
    }
  `;
  document.head.appendChild(st);

  const mobBtn = document.createElement("button");
  mobBtn.id = "gk-mob-menu-btn";
  mobBtn.title = "Menu";
  mobBtn.innerHTML = "☰";
  mobBtn.onclick = () => {
    document.body.classList.toggle("gk-mob-open");
    mobBtn.innerHTML = document.body.classList.contains("gk-mob-open") ? "✕" : "☰";
  };
  document.body.appendChild(mobBtn);
})();