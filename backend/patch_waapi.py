# -*- coding: utf-8 -*-
import py_compile
from pathlib import Path

main_path = Path("backend/main.py")
code = main_path.read_text(encoding="utf-8")

wa_routes = '''

# === WAAPI BACKGROUND WHATSAPP ROUTES ===
import whatsapp_engine as _wa_eng
from pydantic import BaseModel as _WaBaseModel

class _WaConfigReq(_WaBaseModel):
    instance_id: str = ""
    token: str = ""

class _WaSendApiReq(_WaBaseModel):
    phone: str
    message: str

@app.get("/api/whatsapp/status")
def waapi_status_api():
    tok = _wa_eng.get_waapi_token()
    iid = _wa_eng.get_waapi_instance()
    masked = (tok[:6] + "..." + tok[-4:]) if tok and len(tok) > 10 else None
    return {"token_set": bool(tok), "masked_token": masked, "instance_id": iid or ""}

@app.post("/api/whatsapp/config")
def waapi_config_api(req: _WaConfigReq):
    if req.token.strip():
        _wa_eng.save_waapi_token(req.token.strip())
    if req.instance_id.strip():
        _wa_eng.save_waapi_instance(req.instance_id.strip())
    return {"status": "saved", "instance_id": _wa_eng.get_waapi_instance() or ""}

@app.post("/api/whatsapp/detect")
def waapi_detect_api():
    return _wa_eng.detect_instances()

@app.post("/api/whatsapp/send-api")
def waapi_send_api(req: _WaSendApiReq):
    return _wa_eng.send_waapi_message(req.phone, req.message)
'''

if "def waapi_status_api" not in code:
    code = code + "\n" + wa_routes
    main_path.write_text(code, encoding="utf-8")

py_compile.compile("backend/whatsapp_engine.py", doraise=True)
py_compile.compile(str(main_path), doraise=True)
print("Backend WaAPI routes PASSED syntax check!")
