import os, re, json, hashlib, requests
from playwright.sync_api import sync_playwright

URL = os.environ["SITE_URL"]
TOKEN = os.environ["TELEGRAM_TOKEN"]
CHAT = os.environ["TELEGRAM_CHAT_ID"]
UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
      "AppleWebKit/537.36 (KHTML, like Gecko) "
      "Chrome/124.0 Safari/537.36")

def h(s):
    return hashlib.sha256(s.encode()).hexdigest()[:16]

def tg(msg):
    r = requests.post(
        f"https://api.telegram.org/bot{TOKEN}/sendMessage",
        data={"chat_id": CHAT, "text": msg})
    print("telegram:", r.status_code, r.text)

def cookies():
    out = []
    for part in os.environ["SITE_COOKIE"].split(";"):
        if "=" in part:
            n, v = part.strip().split("=", 1)
            out.append({"name": n, "value": v, "url": URL})
    return out

try:
    state = json.load(open("state.json"))
except Exception:
    state = {"rounds": None, "logged_out": False}

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(user_agent=UA,
                        viewport={"width": 1366, "height": 900})
    ctx.add_cookies(cookies())
    page = ctx.new_page()
    page.goto(URL, wait_until="networkidle")
    page.wait_for_timeout(3000)
    text = page.inner_text("body")
    b.close()

rounds = sorted(set(re.findall(r"Round \d+\s*[—-]\s*[^\n]+", text)))
print("rounds found:", len(rounds))

if not rounds:
    if not state["logged_out"]:
        tg("Check_rounds_bot: no rounds found. "
           "Login may have expired, refresh the cookie.")
    state["logged_out"] = True
else:
    state["logged_out"] = False
    if state["rounds"] is None:
        tg(f"Monitor started. Watching {len(rounds)} rounds.")
    else:
        new = [r for r in rounds if h(r) not in state["rounds"]]
        if new:
            tg("New round(s):\n" + "\n".join(new))
    state["rounds"] = [h(r) for r in rounds]

json.dump(state, open("state.json", "w"))
