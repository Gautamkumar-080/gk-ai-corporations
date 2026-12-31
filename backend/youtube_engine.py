# -*- coding: utf-8 -*-
import os, httpx, keyring

SERVICE = "GautamAICorporation"
YT_BASE = "https://www.googleapis.com/youtube/v3"

def save_yt_key(api_key: str):
    keyring.set_password(SERVICE, "youtube_api_key", api_key.strip())

def get_yt_key():
    return keyring.get_password(SERVICE, "youtube_api_key") or os.getenv("YOUTUBE_API_KEY")

def _err_msg(resp):
    try:
        data = resp.json()
        return data.get("error", {}).get("message", resp.text[:160])
    except Exception:
        return resp.text[:160]

def yt_test():
    key = get_yt_key()
    if not key:
        return {"ok": False, "detail": "YouTube API Key set nahi hai."}
    try:
        r = httpx.get(f"{YT_BASE}/videos", params={"part": "snippet", "chart": "mostPopular", "regionCode": "IN", "maxResults": 1, "key": key}, timeout=12.0)
        if r.status_code == 200:
            items = r.json().get("items", [])
            title = items[0]["snippet"]["title"] if items else "OK"
            return {"ok": True, "detail": f"Connected! Top India Trending: {title[:60]}"}
        return {"ok": False, "detail": f"HTTP {r.status_code}: {_err_msg(r)}"}
    except Exception as e:
        return {"ok": False, "detail": str(e)[:150]}

def yt_trending(region: str = "IN", limit: int = 8):
    key = get_yt_key()
    if not key:
        return {"ok": False, "error": "YouTube API Key set nahi hai.", "items": []}
    r = httpx.get(f"{YT_BASE}/videos", params={
        "part": "snippet,statistics", "chart": "mostPopular",
        "regionCode": region, "maxResults": limit, "key": key
    }, timeout=15.0)
    if r.status_code != 200:
        return {"ok": False, "error": _err_msg(r), "items": []}
    out = []
    for it in r.json().get("items", []):
        sn = it.get("snippet", {})
        st = it.get("statistics", {})
        out.append({
            "id": it.get("id"),
            "title": sn.get("title", ""),
            "channel": sn.get("channelTitle", ""),
            "views": int(st.get("viewCount", 0) or 0),
            "likes": int(st.get("likeCount", 0) or 0),
            "url": f"https://www.youtube.com/watch?v={it.get('id')}"
        })
    return {"ok": True, "items": out}

def yt_search(query: str, limit: int = 8):
    key = get_yt_key()
    if not key:
        return {"ok": False, "error": "YouTube API Key set nahi hai.", "items": []}
    r = httpx.get(f"{YT_BASE}/search", params={
        "part": "snippet", "type": "video", "q": query,
        "maxResults": limit, "order": "viewCount", "key": key
    }, timeout=15.0)
    if r.status_code != 200:
        return {"ok": False, "error": _err_msg(r), "items": []}
    raw = r.json().get("items", [])
    ids = [x["id"]["videoId"] for x in raw if x.get("id", {}).get("videoId")]
    stats_map = {}
    if ids:
        sr = httpx.get(f"{YT_BASE}/videos", params={"part": "statistics", "id": ",".join(ids), "key": key}, timeout=15.0)
        if sr.status_code == 200:
            for v in sr.json().get("items", []):
                stats_map[v["id"]] = v.get("statistics", {})
    out = []
    for x in raw:
        vid = x.get("id", {}).get("videoId")
        if not vid:
            continue
        sn = x.get("snippet", {})
        st = stats_map.get(vid, {})
        out.append({
            "id": vid,
            "title": sn.get("title", ""),
            "channel": sn.get("channelTitle", ""),
            "views": int(st.get("viewCount", 0) or 0),
            "likes": int(st.get("likeCount", 0) or 0),
            "url": f"https://www.youtube.com/watch?v={vid}"
        })
    return {"ok": True, "items": out}

def yt_channel(query: str):
    key = get_yt_key()
    if not key:
        return {"ok": False, "error": "YouTube API Key set nahi hai."}
    q = query.strip()
    ch = None
    if q.startswith("@"):
        r = httpx.get(f"{YT_BASE}/channels", params={"part": "snippet,statistics", "forHandle": q.lstrip("@"), "key": key}, timeout=15.0)
        if r.status_code == 200 and r.json().get("items"):
            ch = r.json()["items"][0]
    if not ch and q.startswith("UC") and len(q) >= 20:
        r = httpx.get(f"{YT_BASE}/channels", params={"part": "snippet,statistics", "id": q, "key": key}, timeout=15.0)
        if r.status_code == 200 and r.json().get("items"):
            ch = r.json()["items"][0]
    if not ch:
        sr = httpx.get(f"{YT_BASE}/search", params={"part": "snippet", "type": "channel", "q": q, "maxResults": 1, "key": key}, timeout=15.0)
        if sr.status_code != 200:
            return {"ok": False, "error": _err_msg(sr)}
        sitems = sr.json().get("items", [])
        if not sitems:
            return {"ok": False, "error": f"'{q}' naam ka koi YouTube channel nahi mila."}
        cid = sitems[0]["id"]["channelId"]
        r = httpx.get(f"{YT_BASE}/channels", params={"part": "snippet,statistics", "id": cid, "key": key}, timeout=15.0)
        if r.status_code == 200 and r.json().get("items"):
            ch = r.json()["items"][0]
    if not ch:
        return {"ok": False, "error": "Channel details fetch nahi ho payi."}

    cid = ch["id"]
    sn = ch.get("snippet", {})
    st = ch.get("statistics", {})

    # Latest 5 videos
    vids = []
    vr = httpx.get(f"{YT_BASE}/search", params={"part": "snippet", "channelId": cid, "order": "date", "type": "video", "maxResults": 5, "key": key}, timeout=15.0)
    if vr.status_code == 200:
        for v in vr.json().get("items", []):
            vid = v.get("id", {}).get("videoId")
            if vid:
                vids.append({
                    "id": vid,
                    "title": v["snippet"].get("title", ""),
                    "published": (v["snippet"].get("publishedAt", "") or "")[:10],
                    "url": f"https://www.youtube.com/watch?v={vid}"
                })

    return {
        "ok": True,
        "channel": {
            "id": cid,
            "title": sn.get("title", ""),
            "handle": sn.get("customUrl", ""),
            "subscribers": int(st.get("subscriberCount", 0) or 0),
            "views": int(st.get("viewCount", 0) or 0),
            "videos": int(st.get("videoCount", 0) or 0),
            "latest_videos": vids
        }
    }

def get_live_youtube_context(msg: str) -> str:
    low = msg.lower()
    if not any(k in low for k in ["youtube", "yt", "trending", "subscriber", "channel"]):
        return ""
    if not get_yt_key():
        return ""
    try:
        if "trending" in low:
            res = yt_trending("IN", 5)
            if res.get("ok") and res["items"]:
                lines = [f"{i+1}. {v['title']} ({v['channel']}) - {v['views']:,} views" for i, v in enumerate(res["items"])]
                return "LIVE YOUTUBE INDIA TRENDING VIDEOS:\n" + "\n".join(lines)
        elif any(k in low for k in ["search", "viral", "topic", "idea"]):
            res = yt_search(msg, 5)
            if res.get("ok") and res["items"]:
                lines = [f"{i+1}. {v['title']} ({v['channel']}) - {v['views']:,} views" for i, v in enumerate(res["items"])]
                return "LIVE YOUTUBE TOP VIDEOS FOR THIS TOPIC:\n" + "\n".join(lines)
    except Exception:
        pass
    return ""
