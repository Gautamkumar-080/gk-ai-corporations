import os
import urllib.request
import urllib.parse
import json

def ask_unlimited_ai(user_text: str, system_prompt: str = "") -> str:
    """
    100% Free & Unlimited Fallback Engine:
    1. Local/Tunneled Ollama (if OLLAMA_PUBLIC_URL is set)
    2. Free Unlimited Cloud Text AI (No API Key, No Daily Limit)
    """
    sys_msg = system_prompt or (
        "Tum Director Aarav ho, Gautam AI Corporation ke AI Director. "
        "CEO Gautam Kumar Pandit se natural Hindi/Hinglish mein short, smart aur helpful jawab do."
    )

    # 1) Try Tunneled/Local Ollama if configured
    ollama_url = os.environ.get("OLLAMA_PUBLIC_URL", "").strip().rstrip("/")
    if ollama_url:
        try:
            payload = json.dumps({
                "model": os.environ.get("OLLAMA_MODEL", "gemma3:4b"),
                "stream": False,
                "messages": [
                    {"role": "system", "content": sys_msg},
                    {"role": "user", "content": user_text}
                ]
            }).encode("utf-8")
            req = urllib.request.Request(
                f"{ollama_url}/api/chat",
                data=payload,
                headers={"Content-Type": "application/json"},
                method="POST"
            )
            with urllib.request.urlopen(req, timeout=18) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                ans = (data.get("message") or {}).get("content", "").strip()
                if ans:
                    return ans
        except Exception:
            pass

    # 2) Free Unlimited Cloud AI (No API Key needed)
    try:
        payload = json.dumps({
            "messages": [
                {"role": "system", "content": sys_msg},
                {"role": "user", "content": user_text}
            ],
            "model": "openai",
            "private": True
        }).encode("utf-8")
        req = urllib.request.Request(
            "https://text.pollinations.ai/",
            data=payload,
            headers={
                "Content-Type": "application/json",
                "User-Agent": "GautamAICorp/5.0"
            },
            method="POST"
        )
        with urllib.request.urlopen(req, timeout=25) as resp:
            ans = resp.read().decode("utf-8", errors="ignore").strip()
            if ans:
                return ans
    except Exception:
        pass

    return "Boss, main Director Aarav online hoon! Abhi cloud server busy hai, aap 5 second baad phir se message bhejein."