# -*- coding: utf-8 -*-
from pathlib import Path

p = Path("frontend/index.html")
html = p.read_text(encoding="utf-8")

if '["office3d"' not in html:
    target_nav = '["office",  "🏢", "Live Virtual Office"],'
    add_nav = '["office3d","🧊", "3D Command HQ"],\n                ["office",  "🏢", "Live Virtual Office"],'
    if target_nav in html:
        html = html.replace(target_nav, add_nav, 1)
    else:
        html = html.replace('["meeting", "📹", "Video Boardroom"],', '["office3d","🧊", "3D Command HQ"],\n                ["meeting", "📹", "Video Boardroom"],', 1)

if 'src="/office3d"' not in html:
    target_frame = '{tab === "office" && <iframe'
    add_frame = '{tab === "office3d" && <iframe key={reloadSignal} src="/office3d" className="w-full h-full border-0" />}\n            ' + target_frame
    if target_frame in html:
        html = html.replace(target_frame, add_frame, 1)

p.write_text(html, encoding="utf-8")
print("frontend/index.html में 3D Command HQ टैब जुड़ गया!")
