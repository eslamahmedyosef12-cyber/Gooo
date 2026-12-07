#!/usr/bin/env python3
"""Reply bot for the Telegram channel «اولي ثانوي مراجعات ازهر-عام 2027».

Behaviour:
  /start, /help, /channel -> send the channel link
  any other message       -> confirmation reply
This bot never posts to the channel; publishing is a manual, approved action.
"""
import json
import os
import sys
import time
import urllib.error
import urllib.request

TOKEN = os.environ.get("BOT_TOKEN", "").strip()
API = "https://api.telegram.org/bot" + TOKEN
CHANNEL_URL = "https://t.me/AzharGoo2027"

WELCOME = (
    "أهلاً بيك في بوت «مراجعات ازهر Goo» 📚\n\n"
    "قناة أولى ثانوي أزهر (عام) للعام الدراسي 2026/2027:\n"
    + CHANNEL_URL + "\n\n"
    "ابعت أي سؤال أو طلب وهنرد عليك في أقرب وقت."
)

CONFIRM = (
    "وصلتنا رسالتك ✅\n"
    "هنراجعها ونرد عليك في أقرب وقت.\n\n"
    "وتقدر تتابع القناة من هنا: " + CHANNEL_URL
)


def api(method, params=None, timeout=65):
    data = json.dumps(params or {}).encode("utf-8")
    req = urllib.request.Request(
        API + "/" + method,
        data=data,
        headers={"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def send(chat_id, text, reply_to=None):
    params = {"chat_id": chat_id, "text": text}
    if reply_to:
        params["reply_parameters"] = {
            "message_id": reply_to,
            "allow_sending_without_reply": True,
        }
    try:
        api("sendMessage", params)
    except urllib.error.HTTPError as exc:
        print("sendMessage failed: HTTP %s" % exc.code, flush=True)
    except Exception as exc:
        print("sendMessage failed: %s" % type(exc).__name__, flush=True)


def handle(update):
    msg = update.get("message") or update.get("edited_message")
    if not msg:
        return
    chat_id = (msg.get("chat") or {}).get("id")
    if not chat_id:
        return
    text = (msg.get("text") or "").strip()
    cmd = text.split()[0].lower().split("@")[0] if text else ""
    if cmd in ("/start", "/help", "/channel"):
        send(chat_id, WELCOME, msg.get("message_id"))
    else:
        send(chat_id, CONFIRM, msg.get("message_id"))


def main():
    if not TOKEN:
        print("BOT_TOKEN missing", flush=True)
        return 1
    try:
        me = api("getMe", timeout=20)["result"]
        print("getMe ok: @%s id=%s" % (me.get("username"), me.get("id")), flush=True)
    except Exception as exc:
        print("getMe failed: %s" % type(exc).__name__, flush=True)
        return 1
    print("polling started", flush=True)
    offset = 0
    backoff = 3
    while True:
        try:
            res = api(
                "getUpdates",
                {
                    "offset": offset,
                    "timeout": 50,
                    "allowed_updates": ["message", "edited_message"],
                },
                timeout=65,
            )
            backoff = 3
            for upd in res.get("result", []):
                offset = upd["update_id"] + 1
                try:
                    handle(upd)
                except Exception as exc:
                    print("handler error: %s" % type(exc).__name__, flush=True)
        except urllib.error.HTTPError as exc:
            print("getUpdates HTTP %s" % exc.code, flush=True)
            time.sleep(backoff)
            backoff = min(backoff * 2, 60)
        except Exception as exc:
            print("getUpdates error: %s" % type(exc).__name__, flush=True)
            time.sleep(backoff)
            backoff = min(backoff * 2, 60)


if __name__ == "__main__":
    sys.exit(main())
