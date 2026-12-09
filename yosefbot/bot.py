#!/usr/bin/env python3
"""Private bot for one person: exam-ordered sections, PDFs + videos, owner-only."""
import json
import os
import re
import time
import urllib.error
import urllib.parse
import urllib.request

TOKEN = os.environ.get("YOSEF_BOT_TOKEN") or ""
OWNER_ID = int(os.environ.get("OWNER_ID") or "7664967160")
BASE = "https://api.telegram.org/bot" + TOKEN
ROOT = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.environ.get("DATA_DIR") or "/tmp/data"
OFFSET_PATH = os.path.join(DATA_DIR, "yosef_offset.json")
UPLOADS_PATH = os.path.join(DATA_DIR, "yosef_uploads.json")
UPLOAD_DIR = os.path.join(DATA_DIR, "uploads")

CONTENT = {"sections": []}
try:
    with open(os.path.join(ROOT, "content.json"), encoding="utf-8") as fh:
        CONTENT = json.load(fh)
    print("content loaded: %d sections" % len(CONTENT.get("sections") or []), flush=True)
except Exception as exc:
    print("content load failed: %s" % type(exc).__name__, flush=True)


def api(method, params=None, timeout=65):
    url = BASE + "/" + method
    data = None
    headers = {}
    if params is not None:
        data = json.dumps(params, ensure_ascii=False).encode("utf-8")
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        try:
            return json.loads(exc.read().decode("utf-8"))
        except Exception:
            return {"ok": False, "description": "http %s" % exc.code}
    except Exception as exc:
        return {"ok": False, "description": type(exc).__name__}


def send(chat_id, text, keyboard=None, reply_to=None):
    params = {"chat_id": chat_id, "text": text, "disable_web_page_preview": True}
    if keyboard:
        params["reply_markup"] = keyboard
    if reply_to:
        params["reply_to_message_id"] = reply_to
    return api("sendMessage", params)


def edit(chat_id, message_id, text, keyboard=None):
    params = {"chat_id": chat_id, "message_id": message_id, "text": text,
              "disable_web_page_preview": True}
    if keyboard:
        params["reply_markup"] = keyboard
    return api("editMessageText", params)


def answer_cb(cb_id, text=None):
    params = {"callback_query_id": cb_id}
    if text:
        params["text"] = text
    return api("answerCallbackQuery", params)


def upload(method, fields, files):
    boundary = "----yosef%d" % int(time.time() * 1000)
    body = b""
    for key, value in fields.items():
        if isinstance(value, (dict, list)):
            value = json.dumps(value, ensure_ascii=False)
        body += ("--%s\r\nContent-Disposition: form-data; name=\"%s\"\r\n\r\n%s\r\n"
                 % (boundary, key, value)).encode("utf-8")
    for key, (filename, payload) in files.items():
        body += ("--%s\r\nContent-Disposition: form-data; name=\"%s\"; filename=\"%s\"\r\n"
                 "Content-Type: application/octet-stream\r\n\r\n" % (boundary, key, filename)).encode("utf-8")
        body += payload + b"\r\n"
    body += ("--%s--\r\n" % boundary).encode("utf-8")
    req = urllib.request.Request(BASE + "/" + method, data=body,
                                 headers={"Content-Type": "multipart/form-data; boundary=" + boundary})
    try:
        with urllib.request.urlopen(req, timeout=180) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except Exception as exc:
        return {"ok": False, "description": type(exc).__name__}


def send_document(chat_id, path, caption, keyboard=None):
    try:
        with open(path, "rb") as fh:
            payload = fh.read()
    except Exception:
        return {"ok": False, "description": "missing file"}
    fields = {"chat_id": chat_id, "caption": caption}
    if keyboard:
        fields["reply_markup"] = keyboard
    return upload("sendDocument", fields, {"document": (os.path.basename(path), payload)})


def load_uploads():
    try:
        with open(UPLOADS_PATH, encoding="utf-8") as fh:
            return json.load(fh)
    except Exception:
        return {}


def save_uploads(data):
    try:
        os.makedirs(DATA_DIR, exist_ok=True)
        tmp = UPLOADS_PATH + ".tmp"
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump(data, fh, ensure_ascii=False)
        os.replace(tmp, UPLOADS_PATH)
    except Exception as exc:
        print("uploads save failed: %s" % type(exc).__name__, flush=True)


def sections():
    uploads = load_uploads()
    out = []
    for section in CONTENT.get("sections") or []:
        items = []
        for item in section.get("files") or []:
            path = item.get("pdf") or ""
            if path and not os.path.isabs(path):
                path = os.path.join(ROOT, path)
            video = item.get("video") or ""
            if path and os.path.exists(path):
                items.append({"title": item.get("title") or "ملف", "pdf": path,
                              "video": video})
            elif video and not path:
                items.append({"title": item.get("title") or "ملف", "pdf": "",
                              "video": video})
        for item in uploads.get(section["id"]) or []:
            if os.path.exists(item.get("pdf") or ""):
                items.append({"title": item.get("title") or "ملف",
                              "pdf": item["pdf"], "video": item.get("video") or ""})
        entry = dict(section)
        entry["items"] = items
        out.append(entry)
    return out


def find_section(sid):
    for section in sections():
        if section["id"] == sid:
            return section
    return None


def menu_keyboard():
    rows = []
    for section in sections():
        label = (section.get("emoji") or "") + " " + (section.get("name") or "")
        rows.append([{"text": label.strip(), "callback_data": "s:" + section["id"]}])
    return {"inline_keyboard": rows}


MENU_TEXT = ("📚 مكتبة يوسف\n\nالمواد مرتبة بترتيب أيام الامتحان. اختار مادة وذاكر منها.")


def show_menu(chat_id, message_id=None, reply_to=None):
    if message_id:
        edit(chat_id, message_id, MENU_TEXT, menu_keyboard())
    else:
        send(chat_id, MENU_TEXT, menu_keyboard(), reply_to=reply_to)


def show_section(chat_id, message_id, sid):
    section = find_section(sid)
    if not section:
        edit(chat_id, message_id, "المادة مش موجودة.", {"inline_keyboard": [[{"text": "🔙 رجوع", "callback_data": "home"}]]})
        return
    name = (section.get("emoji") or "") + " " + (section.get("name") or "")
    items = section["items"]
    rows = []
    if items:
        for index, item in enumerate(items):
            rows.append([{"text": "📄 " + item["title"], "callback_data": "f:%s:%d" % (sid, index)}])
        text = name + "\n\nاختار الملف اللي عايزه:"
    else:
        text = name + "\n\nالملفات هتنزل هنا أول ما توصل."
    rows.append([{"text": "🔙 رجوع", "callback_data": "home"}])
    edit(chat_id, message_id, text, {"inline_keyboard": rows})


def send_item(chat_id, sid, index):
    section = find_section(sid)
    if not section or index >= len(section["items"]):
        send(chat_id, "الملف مش موجود.")
        return
    item = section["items"][index]
    rows = []
    if item.get("video"):
        rows.append([{"text": "▶️ فيديو الشرح", "url": item["video"]}])
    rows.append([{"text": "🔙 رجوع", "callback_data": "s:" + sid}])
    caption = "%s\n%s" % (section.get("name") or "", item["title"])
    if not item.get("pdf"):
        resp = send(chat_id, caption + "\n\n▶️ فيديو الشرح:", {"inline_keyboard": rows})
        print("video only sent: %s ok=%s" % (item["title"], bool(resp.get("ok"))), flush=True)
        return
    resp = send_document(chat_id, item["pdf"], caption, {"inline_keyboard": rows})
    print("file sent: %s ok=%s" % (item["title"], bool(resp.get("ok"))), flush=True)


def log_reject(user_id, username, name):
    line = "%s reject id=%s username=%s name=%s\n" % (
        time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), user_id, username or "-", name or "-")
    print(line.strip(), flush=True)
    try:
        os.makedirs(DATA_DIR, exist_ok=True)
        with open(os.path.join(DATA_DIR, "yosef_rejects.log"), "a", encoding="utf-8") as fh:
            fh.write(line)
    except Exception:
        pass


def handle_document(msg):
    user = msg.get("from") or {}
    chat_id = (msg.get("chat") or {}).get("id")
    document = msg.get("document") or {}
    caption = (msg.get("caption") or "").strip()
    if "|" not in caption:
        send(chat_id, "اكتب الكابشن كده: معرف_المادة | اسم الملف\nمثال: feqh | مراجعة الفقه كاملة")
        return
    sid, title = [part.strip() for part in caption.split("|", 1)]
    if not find_section(sid):
        send(chat_id, "المادة «%s» مش موجودة. المواد: %s" % (
            sid, ", ".join(s["id"] for s in sections())))
        return
    info = api("getFile", {"file_id": document.get("file_id")})
    path = ((info.get("result") or {}).get("file_path")) if info.get("ok") else None
    if not path:
        send(chat_id, "مقدرتش أنزّل الملف، جرب تبعته تاني.")
        return
    try:
        os.makedirs(UPLOAD_DIR, exist_ok=True)
        target = os.path.join(UPLOAD_DIR, "%s-%d.pdf" % (sid, int(time.time())))
        with urllib.request.urlopen("https://api.telegram.org/file/bot%s/%s" % (TOKEN, path),
                                    timeout=180) as resp, open(target, "wb") as out:
            out.write(resp.read())
    except Exception as exc:
        send(chat_id, "التحميل فشل: %s" % type(exc).__name__)
        return
    uploads = load_uploads()
    uploads.setdefault(sid, []).append({"title": title or "ملف", "pdf": target, "video": ""})
    save_uploads(uploads)
    send(chat_id, "✅ اتضاف في «%s»: %s" % (sid, title or "ملف"))


def handle_message(msg):
    user = msg.get("from") or {}
    chat_id = (msg.get("chat") or {}).get("id")
    user_id = user.get("id")
    text = (msg.get("text") or "").strip()
    if not chat_id:
        return
    if int(user_id or 0) != OWNER_ID:
        log_reject(user_id, user.get("username"), user.get("first_name"))
        send(chat_id, "⛔ البوت ده خاص بصاحبه بس.")
        return
    if msg.get("document"):
        handle_document(msg)
        return
    if text.startswith("/id"):
        send(chat_id, "ID: %s" % user_id)
        return
    show_menu(chat_id, reply_to=msg.get("message_id"))


def handle_callback(cb):
    user = cb.get("from") or {}
    chat_id = ((cb.get("message") or {}).get("chat") or {}).get("id")
    message_id = (cb.get("message") or {}).get("message_id")
    data = cb.get("data") or ""
    if int(user.get("id") or 0) != OWNER_ID:
        log_reject(user.get("id"), user.get("username"), user.get("first_name"))
        answer_cb(cb.get("id"), "البوت ده خاص.")
        return
    answer_cb(cb.get("id"))
    if data == "home":
        show_menu(chat_id, message_id)
    elif data.startswith("s:"):
        show_section(chat_id, message_id, data[2:])
    elif data.startswith("f:"):
        parts = data.split(":")
        try:
            send_item(chat_id, parts[1], int(parts[2]))
        except (IndexError, ValueError):
            send(chat_id, "الملف مش موجود.")


def load_offset():
    try:
        with open(OFFSET_PATH, encoding="utf-8") as fh:
            return int(json.load(fh).get("offset") or 0)
    except Exception:
        return 0


def save_offset(offset):
    try:
        os.makedirs(DATA_DIR, exist_ok=True)
        with open(OFFSET_PATH, "w", encoding="utf-8") as fh:
            json.dump({"offset": offset}, fh)
    except Exception:
        pass


def main():
    me = api("getMe")
    print("getMe ok: @%s id=%s" % ((me.get("result") or {}).get("username"),
                                   (me.get("result") or {}).get("id")), flush=True)
    print("owner-only mode: %s" % OWNER_ID, flush=True)
    offset = load_offset()
    print("polling started", flush=True)
    while True:
        try:
            resp = api("getUpdates", {"offset": offset, "timeout": 30,
                                      "allowed_updates": ["message", "callback_query"]}, timeout=45)
        except Exception as exc:
            print("poll error: %s" % type(exc).__name__, flush=True)
            time.sleep(3)
            continue
        for update in resp.get("result") or []:
            offset = int(update.get("update_id") or 0) + 1
            try:
                if update.get("message"):
                    handle_message(update["message"])
                elif update.get("callback_query"):
                    handle_callback(update["callback_query"])
            except Exception as exc:
                print("handler error: %s" % type(exc).__name__, flush=True)
        save_offset(offset)


if __name__ == "__main__":
    if not TOKEN:
        print("no token: exiting", flush=True)
        raise SystemExit(0)
    main()
