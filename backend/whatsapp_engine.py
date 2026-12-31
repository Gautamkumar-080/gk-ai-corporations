# -*- coding: utf-8 -*-
import os, httpx, keyring

SERVICE = "GautamAICorporation"
WAAPI_BASE = "https://waapi.app/api/v1"

def save_waapi_token(token: str):
    keyring.set_password(SERVICE, "waapi_token", token.strip())

def get_waapi_token():
    return keyring.get_password(SERVICE, "waapi_token") or os.getenv("WAAPI_TOKEN")

def save_waapi_instance(instance_id: str):
    keyring.set_password(SERVICE, "waapi_instance_id", str(instance_id).strip())

def get_waapi_instance():
    return keyring.get_password(SERVICE, "waapi_instance_id") or os.getenv("WAAPI_INSTANCE_ID")

def _headers(token: str):
    return {
        "Authorization": f"Bearer {token}",
        "Accept": "application/json",
        "Content-Type": "application/json"
    }

def detect_instances():
    token = get_waapi_token()
    if not token:
        return {"ok": False, "detail": "WaAPI Token set nahi hai."}
    try:
        r = httpx.get(f"{WAAPI_BASE}/instances", headers=_headers(token), timeout=15.0)
        if r.status_code != 200:
            return {"ok": False, "detail": f"HTTP {r.status_code}: {r.text[:160]}"}
        body = r.json()
        insts = body.get("instances") or body.get("data") or []
        if isinstance(insts, list) and len(insts) > 0:
            first = insts[0]
            iid = str(first.get("id") or first.get("instanceId") or "")
            if iid:
                save_waapi_instance(iid)
                return {"ok": True, "instance_id": iid, "count": len(insts), "detail": f"Instance auto-detect ho gaya: ID {iid}"}
        return {"ok": False, "detail": "Token valid hai par WaAPI dashboard mein koi active instance nahi mila. Pehle WaAPI par QR scan karein."}
    except Exception as e:
        return {"ok": False, "detail": str(e)[:150]}

def send_waapi_message(phone: str, message: str):
    token = get_waapi_token()
    iid = get_waapi_instance()
    if not token:
        return {"ok": False, "detail": "WaAPI Token missing hai."}
    if not iid:
        det = detect_instances()
        if det.get("ok"):
            iid = det["instance_id"]
        else:
            return {"ok": False, "detail": det.get("detail", "Instance ID set nahi hai.")}

    num = "".join(c for c in phone if c.isdigit())
    if len(num) == 10:
        num = "91" + num
    if len(num) < 10:
        return {"ok": False, "detail": "Valid mobile number daalein."}

    chat_id = f"{num}@c.us"
    try:
        r = httpx.post(
            f"{WAAPI_BASE}/instances/{iid}/client/action/send-message",
            headers=_headers(token),
            json={"chatId": chat_id, "message": message},
            timeout=20.0
        )
        if r.status_code in (200, 201):
            return {"ok": True, "instance_id": iid, "to": num, "detail": f"WhatsApp message {num} par background mein send ho gaya!"}
        return {"ok": False, "detail": f"HTTP {r.status_code}: {r.text[:180]}"}
    except Exception as e:
        return {"ok": False, "detail": str(e)[:160]}
