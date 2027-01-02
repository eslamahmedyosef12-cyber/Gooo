#!/usr/bin/env python3
"""Private bot for one person: builds its menu from the live library catalog.

Content comes from CATALOG_URL (the site's catalog.json). The catalog is
re-read on every /start and at most every REFRESH_SECONDS while the bot runs.
The last good copy is cached in DATA_DIR so a catalog outage never breaks the
bot.
"""
import json
import os
import threading
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor

import plus

TOKEN = os.environ.get("YOSEF_BOT_TOKEN") or ""
OWNER_ID = int(os.environ.get("OWNER_ID") or "7664967160")
BASE = "https://api.telegram.org/bot" + TOKEN
ROOT = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.environ.get("DATA_DIR") or "/tmp/data"
# Menu order the owner asked for, in his own words: "الأول جبر وهندسة ومثلثات وبعده فقه".
# Everything else keeps the order the catalog gives it. Content still comes from the catalog.
SECTION_ORDER = ["algebra", "geometry", "trig", "fiqh"]

CATALOG_URL = os.environ.get("CATALOG_URL") or "https://goo-library.surge.sh/app/catalog.json"
REFRESH_SECONDS = int(os.environ.get("REFRESH_SECONDS") or "1800")
# حمل وحماية: كام تحديث في نفس الوقت، حدود لكل مستخدم، وأقصى حجم لملف الاسترجاع
WORKERS = int(os.getenv("WORKERS") or "8")
RATE_MAX = int(os.getenv("RATE_MAX") or "30")
RATE_WINDOW = float(os.getenv("RATE_WINDOW") or "10")
MAX_TEXT = 4096
MAX_RESTORE_BYTES = 5 * 1024 * 1024
NET_TRIES = 3

_hits = {}
_hits_lock = threading.Lock()
_chat_locks = {}
_chat_locks_lock = threading.Lock()
_pool = ThreadPoolExecutor(max_workers=WORKERS, thread_name_prefix="upd")

OFFSET_PATH = os.path.join(DATA_DIR, "yosef_offset.json")
CACHE_PATH = os.path.join(DATA_DIR, "catalog_cache.json")
UPLOADS_PATH = os.path.join(DATA_DIR, "yosef_uploads.json")
UPLOAD_DIR = os.path.join(DATA_DIR, "uploads")

# Sections that live in this repo, not in the site catalog. They are added
# only when the catalog has no section with the same key.
# Files that live in this repo only, added to a catalog section with the same key.
EXTRA_ITEMS = {
    "fiqh": [
        {"t": "المراجعة الشاملة — الفقه الحنفي — الجزء ١ من ٢ (ص ١–١١)", "p": 11,
         "pdf": "assets/fiqh-review-full-p1.pdf", "local": True},
        {"t": "المراجعة الشاملة — الفقه الحنفي — الجزء ٢ من ٢ (ص ١٢–٢٢)", "p": 11,
         "pdf": "assets/fiqh-review-full-p2.pdf", "local": True},
    ],
}

EXTRA_SECTIONS = [
    {
        "k": "quran",
        "n": "القرآن — سورة النساء (آية وتفسيرها)",
        "emoji": "\U0001F54B",
        "items": [
            {"t": "مراجعة شاملة — القرآن: سورة النساء ٢٤–١٤٧ — ١٩ صفحة",
             "pdf": "assets/quran-review-full.pdf", "p": 19, "local": True},
            {"t": "القرآن ١ — النساء ٢٤–٩٠ — ٢٠ صفحة",
             "pdf": "assets/quran-nisa-1.pdf", "p": 20, "local": True},
            {"t": "القرآن ٢ — النساء ٩١–١٤٧ — ١٧ صفحة",
             "pdf": "assets/quran-nisa-2.pdf", "p": 17, "local": True},
        ],
    },
]

STATE = {"sections": [], "fetched_at": 0, "source": "none", "updated": "", "counts": {}}


START_TS = time.time()
LOG_PATH = os.getenv("LOG_PATH", "/tmp/yosef_bot.log")
LOG_MAX_BYTES = 2_000_000


def log(*parts):
    """يطبع السطر ويكتبه في ملف اللوج (عشان نقدر نشوف أي عطل بعد ما يحصل)."""
    line = " ".join(str(x) for x in parts)
    print(*parts, flush=True)
    try:
        if os.path.exists(LOG_PATH) and os.path.getsize(LOG_PATH) > LOG_MAX_BYTES:
            with open(LOG_PATH, encoding="utf-8", errors="replace") as fh:
                tail = fh.readlines()[-2000:]
            with open(LOG_PATH, "w", encoding="utf-8") as fh:
                fh.writelines(tail)
        with open(LOG_PATH, "a", encoding="utf-8") as fh:
            fh.write("%s %s\n" % (time.strftime("%Y-%m-%d %H:%M:%S"), line))
    except Exception:  # noqa: BLE001
        pass


def api(method, params=None, timeout=65, tries=NET_TRIES):
    url = BASE + "/" + method
    data = None
    headers = {}
    if params is not None:
        data = json.dumps(params, ensure_ascii=False).encode("utf-8")
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, headers=headers)
    for attempt in range(max(1, tries)):
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            try:
                body = json.loads(exc.read().decode("utf-8"))
            except Exception:
                body = {"ok": False, "description": "http %s" % exc.code}
            # 429 و5xx بيستاهلوا محاولة تانية، والباقي رد نهائي
            if exc.code != 429 and exc.code < 500:
                return body
            if attempt + 1 >= tries:
                return body
            time.sleep(0.5 * (attempt + 1))
        except Exception as exc:  # noqa: BLE001
            if attempt + 1 >= tries:
                return {"ok": False, "description": type(exc).__name__}
            time.sleep(0.4 * (attempt + 1))
    return {"ok": False, "description": "network"}


def rate_ok(user_id):
    """حد استخدام لكل مستخدم: RATE_MAX تحديث في RATE_WINDOW ثانية."""
    now = time.time()
    with _hits_lock:
        arr = [t for t in _hits.get(user_id, []) if now - t < RATE_WINDOW]
        arr.append(now)
        _hits[user_id] = arr
        if len(_hits) > 5000:
            for k in list(_hits)[:1000]:
                _hits.pop(k, None)
        return len(arr) <= RATE_MAX


def chat_lock(chat_id):
    with _chat_locks_lock:
        lock = _chat_locks.get(chat_id)
        if lock is None:
            lock = _chat_locks[chat_id] = threading.Lock()
        return lock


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


def upload(method, fields, files, mime="application/pdf"):
    boundary = "----yosef%d" % int(time.time() * 1000)
    body = b""
    for key, value in fields.items():
        if isinstance(value, (dict, list)):
            value = json.dumps(value, ensure_ascii=False)
        body += ("--%s\r\nContent-Disposition: form-data; name=\"%s\"\r\n\r\n%s\r\n"
                 % (boundary, key, value)).encode("utf-8")
    for key, (filename, payload) in files.items():
        body += ("--%s\r\nContent-Disposition: form-data; name=\"%s\"; filename=\"%s\"\r\n"
                 "Content-Type: %s\r\n\r\n" % (boundary, key, filename, mime)).encode("utf-8")
        body += payload + b"\r\n"
    body += ("--%s--\r\n" % boundary).encode("utf-8")
    req = urllib.request.Request(BASE + "/" + method, data=body,
                                 headers={"Content-Type": "multipart/form-data; boundary=" + boundary})
    try:
        with urllib.request.urlopen(req, timeout=180) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except Exception as exc:
        return {"ok": False, "description": type(exc).__name__}


FILEIDS_PATH = os.path.join(DATA_DIR, "fileids.json")


def load_fileids():
    try:
        with open(FILEIDS_PATH, encoding="utf-8") as fh:
            return json.load(fh) or {}
    except Exception:
        return {}


def save_fileids(data):
    try:
        os.makedirs(DATA_DIR, exist_ok=True)
        tmp = FILEIDS_PATH + ".tmp"
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump(data, fh, ensure_ascii=False)
        os.replace(tmp, FILEIDS_PATH)
    except Exception as exc:  # noqa: BLE001
        log("fileids save failed: %s" % type(exc).__name__)


def send_by_file_id(chat_id, file_id, caption, keyboard=None):
    params = {"chat_id": chat_id, "document": file_id, "caption": caption}
    if keyboard:
        params["reply_markup"] = keyboard
    return api("sendDocument", params, timeout=120)


def remember_file_id(key, resp):
    try:
        doc = ((resp or {}).get("result") or {}).get("document") or {}
        fid = doc.get("file_id")
        if not fid:
            return
        data = load_fileids()
        if data.get(key) != fid:
            data[key] = fid
            if len(data) > 400:
                data = dict(list(data.items())[-400:])
            save_fileids(data)
    except Exception as exc:  # noqa: BLE001
        log("remember file id failed: %s" % type(exc).__name__)


def send_document(chat_id, item, caption, keyboard=None):
    """Send the item's PDF. Remote items are handed to Telegram as a URL;
    local items are uploaded from this repo. نفس الملف بعد كده بيتبعت بـfile_id
    (أسرع بكتير من رفع الملف تاني)."""
    key = item.get("pdf") or item.get("t") or ""
    cached = load_fileids().get(key)
    if cached:
        resp = send_by_file_id(chat_id, cached, caption, keyboard)
        if resp.get("ok"):
            return resp
    if item.get("local"):
        path = item["pdf"] if os.path.isabs(item["pdf"]) else os.path.join(ROOT, item["pdf"])
        try:
            with open(path, "rb") as fh:
                payload = fh.read()
        except Exception:
            return {"ok": False, "description": "missing file"}
        fields = {"chat_id": chat_id, "caption": caption}
        if keyboard:
            fields["reply_markup"] = keyboard
        resp = upload("sendDocument", fields,
                      {"document": (os.path.basename(path), payload)})
        remember_file_id(key, resp)
        return resp
    params = {"chat_id": chat_id, "caption": caption, "document": item["pdf"]}
    if keyboard:
        params["reply_markup"] = keyboard
    resp = api("sendDocument", params, timeout=180)
    if resp.get("ok"):
        remember_file_id(key, resp)
        return resp
    # Telegram could not fetch the URL itself: download and upload the bytes.
    try:
        with urllib.request.urlopen(item["pdf"], timeout=120) as remote:
            payload = remote.read()
    except Exception as exc:
        log("download failed: %s" % type(exc).__name__)
        return resp
    fields = {"chat_id": chat_id, "caption": caption}
    if keyboard:
        fields["reply_markup"] = keyboard
    resp = upload("sendDocument", fields,
                  {"document": (item["pdf"].rsplit("/", 1)[-1] or "file.pdf", payload)})
    remember_file_id(key, resp)
    return resp


def load_cache():
    try:
        with open(CACHE_PATH, encoding="utf-8") as fh:
            return json.load(fh)
    except Exception:
        return None


def save_cache(raw):
    try:
        os.makedirs(DATA_DIR, exist_ok=True)
        tmp = CACHE_PATH + ".tmp"
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump(raw, fh, ensure_ascii=False)
        os.replace(tmp, CACHE_PATH)
    except Exception as exc:
        log("cache save failed: %s" % type(exc).__name__)


def fetch_catalog():
    req = urllib.request.Request(CATALOG_URL, headers={"Cache-Control": "no-cache"})
    with urllib.request.urlopen(req, timeout=15) as resp:
        return json.loads(resp.read().decode("utf-8"))


def build_sections(raw):
    base = raw.get("base") or ""
    out = []
    for subject in raw.get("subjects") or []:
        items = []
        for group in subject.get("groups") or []:
            group_name = group.get("n") or ""
            for item in group.get("items") or []:
                # rows the catalog flags hidden are the app's own rule: it filters
                # them out of every list, so the bot must not show them either.
                if item.get("hid"):
                    continue
                pdf = item.get("pdf") or ""
                url = pdf if pdf.startswith("http") else (base + pdf if pdf else "")
                video = (item.get("v") or {}).get("src") or ""
                items.append({
                    "t": item.get("t") or "ملف",
                    "p": item.get("p") or 0,
                    "pdf": url,
                    "video": video,
                    "group": group_name,
                    "local": False,
                })
        if items:
            out.append({"k": subject.get("k") or subject.get("n") or "s%d" % len(out),
                        "n": subject.get("n") or "مادة",
                        "emoji": subject.get("emoji") or "",
                        "items": items})
    out = [s for s in out if not _excluded(s)]
    keys = {s["k"] for s in out}
    for extra in EXTRA_SECTIONS:
        if extra["k"] not in keys:
            items = []
            for item in extra["items"]:
                items.append({"t": item.get("t") or "ملف",
                              "p": item.get("p") or 0,
                              "pdf": item.get("pdf") or "",
                              "video": item.get("video") or "",
                              "group": item.get("group") or "",
                              "local": bool(item.get("local"))})
            out.append({"k": extra["k"], "n": extra["n"], "emoji": extra.get("emoji", ""),
                        "items": items})
    out.sort(key=_rank)
    return out


def _excluded(section):
    blob = ("%s %s" % (section.get("k") or "", section.get("n") or "")).lower()
    return ("برمج" in blob) or ("program" in blob) or ("python" in blob) or ("cod" == blob[:3])


def _rank(section):
    key = section.get("k")
    if key in SECTION_ORDER:
        return (0, SECTION_ORDER.index(key))
    return (1, 0)


def load_uploads():
    try:
        with open(UPLOADS_PATH, encoding="utf-8") as fh:
            return json.load(fh) or {}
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
        log("uploads save failed: %s" % type(exc).__name__)


def merge_local(sections):
    """Repo-only files and the owner's own uploads sit next to the catalog ones."""
    by_key = {s["k"]: s for s in sections}
    for key, items in EXTRA_ITEMS.items():
        target = by_key.get(key)
        if target is None:
            continue
        have = {i["t"] for i in target["items"]}
        for item in items:
            if item["t"] not in have:
                target["items"].append({"t": item["t"], "p": item.get("p") or 0,
                                        "pdf": item.get("pdf") or "", "video": "",
                                        "group": "", "local": True})
    uploads = load_uploads()
    if not uploads:
        return sections
    for key, items in uploads.items():
        target = by_key.get(key)
        if target is None:
            target = {"k": key, "n": "مرفوعات — %s" % key, "emoji": "\U0001F4C1", "items": []}
            sections.append(target)
            by_key[key] = target
        for item in items or []:
            target["items"].append({"t": item.get("title") or "ملف",
                                    "p": int(item.get("p") or 0),
                                    "pdf": item.get("pdf") or "",
                                    "video": item.get("video") or "",
                                    "group": "",
                                    "local": True})
    return sections


def apply_catalog(raw, source):
    sections = merge_local(build_sections(raw))
    if not sections:
        raise ValueError("empty catalog")
    STATE["sections"] = sections
    plus.update_sections(sections)
    STATE["fetched_at"] = time.time()
    STATE["source"] = source
    STATE["updated"] = raw.get("updated") or ""
    counts = raw.get("count") or {}
    STATE["counts"] = {
        "files": sum(len(s["items"]) for s in sections),
        "videos": sum(1 for s in sections for i in s["items"] if i.get("video")),
        "subjects": len(sections),
        "pages": counts.get("pages") or 0,
    }
    log("catalog loaded from %s: %d subjects, %d items, %d videos"
        % (source, STATE["counts"]["subjects"], STATE["counts"]["files"],
           STATE["counts"]["videos"]))


def refresh(force=False):
    """Re-read the catalog. Falls back to the cached copy, then to whatever is
    already in memory."""
    if not force and STATE["sections"] and (time.time() - STATE["fetched_at"]) < REFRESH_SECONDS:
        return STATE["source"]
    try:
        raw = fetch_catalog()
        apply_catalog(raw, "live")
        save_cache(raw)
        return "live"
    except Exception as exc:
        log("catalog fetch failed: %s" % type(exc).__name__)
    cached = load_cache()
    if cached:
        try:
            apply_catalog(cached, "cache")
            return "cache"
        except Exception as exc:
            log("catalog cache unusable: %s" % type(exc).__name__)
    if STATE["sections"]:
        STATE["source"] = "memory"
        return "memory"
    STATE["source"] = "none"
    return "none"


def find_section(sid):
    for section in STATE["sections"]:
        if section["k"] == sid:
            return section
    return None


def menu_text():
    c = STATE["counts"]
    stamp = STATE["updated"][:16].replace("T", " ") if STATE["updated"] else ""
    lines = ["\U0001F4DA مكتبة يوسف", ""]
    lines.append("%d مادة · %d ملف · %d فيديو" % (c.get("subjects", 0), c.get("files", 0), c.get("videos", 0)))
    if stamp:
        lines.append("آخر تحديث للمكتبة: %s" % stamp)
    try:
        st = plus.load()
        done, total, pct = plus.overall(st)
        if total:
            lines.append("إنجازك: %s %d%% (%d/%d) · 🔥 %d يوم" % (
                plus.bar(pct), pct, done, total, int(st.get("streak") or 0)))
    except Exception as exc:  # noqa: BLE001
        log("progress line failed: %s" % type(exc).__name__)
    lines.append("")
    lines.append("اختار مادة:")
    return "\n".join(lines)


def menu_keyboard():
    rows = []
    try:
        rows.extend(plus.menu_rows())
    except Exception as exc:  # noqa: BLE001
        log("plus menu failed: %s" % type(exc).__name__)
    try:
        sections = plus.visible_sections() or STATE["sections"]
    except Exception:  # noqa: BLE001
        sections = STATE["sections"]
    for section in sections:
        label = ((section.get("emoji") or "") + " " + section["n"]).strip()
        rows.append([{"text": label, "callback_data": "s:" + section["k"]},
                     {"text": "ℹ️", "callback_data": "p:subj:" + section["k"]}])
    return {"inline_keyboard": rows}


def show_menu(chat_id, message_id=None, reply_to=None):
    text = menu_text()
    keyboard = menu_keyboard()
    if message_id:
        edit(chat_id, message_id, text, keyboard)
    else:
        send(chat_id, text, keyboard, reply_to=reply_to)


def clip(text, limit=60):
    text = text.strip()
    return text if len(text) <= limit else text[:limit - 1] + "…"


def show_section(chat_id, message_id, sid):
    section = find_section(sid)
    if not section:
        edit(chat_id, message_id, "المادة مش موجودة.",
             {"inline_keyboard": [[{"text": "\U0001F519 رجوع", "callback_data": "home"}]]})
        return
    rows = []
    multi_group = len({i["group"] for i in section["items"]}) > 1
    try:
        st = plus.load()
    except Exception:  # noqa: BLE001
        st = {"items": {}}
    for index, item in enumerate(section["items"]):
        mark = "\u25B6\uFE0F " if item["video"] else ""
        if plus.is_done(sid, item["t"], st):
            mark = "\u2705 " + mark
        pages = (" (%sص)" % item["p"]) if item["p"] else ""
        prefix = (item["group"] + " — ") if multi_group and item["group"] else ""
        label = "%s%s%s%s" % (mark, prefix, item["t"], pages)
        rows.append([{"text": clip(label), "callback_data": "f:%s:%d" % (sid, index)}])
    rows.append([{"text": "\U0001F519 رجوع", "callback_data": "home"}])
    title = ((section.get("emoji") or "") + " " + section["n"]).strip()
    done_n = sum(1 for it in section["items"] if plus.is_done(sid, it["t"], st))
    pct = int(round(100 * done_n / len(section["items"]))) if section["items"] else 0
    text = "%s\n\n%d عنصر · خلصت %d (%d%%). \u2705 خلصته · \u25B6\uFE0F فيه فيديو شرح." % (
        title, len(section["items"]), done_n, pct)
    edit(chat_id, message_id, text, {"inline_keyboard": rows})


def send_item(chat_id, sid, index):
    section = find_section(sid)
    if not section or index >= len(section["items"]):
        send(chat_id, "العنصر مش موجود.")
        return
    item = section["items"][index]
    rows = []
    if item.get("video"):
        rows.append([{"text": "\u25B6\uFE0F فيديو الشرح", "url": item["video"]}])
    try:
        rows.extend(plus.item_rows(sid, index, item))
    except Exception as exc:  # noqa: BLE001
        log("plus item rows failed: %s" % type(exc).__name__)
    rows.append([{"text": "\U0001F519 رجوع", "callback_data": "s:" + sid}])
    caption = "%s\n%s" % (section["n"], item["t"])
    if item["p"]:
        caption += "\n%d صفحة" % item["p"]
    try:
        note = plus.get_note(sid, item["t"])
        if note:
            caption += "\n📝 ملاحظتك: %s" % note
    except Exception:  # noqa: BLE001
        pass
    if not item.get("pdf"):
        send(chat_id, caption + "\n\n\u25B6\uFE0F فيديو الشرح:", {"inline_keyboard": rows})
        return
    resp = send_document(chat_id, item, caption, {"inline_keyboard": rows})
    log("file sent: %s ok=%s" % (item["t"], bool(resp.get("ok"))))


def log_reject(user_id, username, name):
    line = "%s reject id=%s username=%s name=%s\n" % (
        time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), user_id, username or "-", name or "-")
    log(line.strip())
    try:
        os.makedirs(DATA_DIR, exist_ok=True)
        with open(os.path.join(DATA_DIR, "yosef_rejects.log"), "a", encoding="utf-8") as fh:
            fh.write(line)
    except Exception:
        pass


def download_file(remote_path, target):
    os.makedirs(os.path.dirname(target), exist_ok=True)
    url = "https://api.telegram.org/file/bot%s/%s" % (TOKEN, remote_path)
    with urllib.request.urlopen(url, timeout=180) as resp, open(target, "wb") as out:
        out.write(resp.read())


def restore_document(chat_id, document):
    """يرجّع نسخة احتياطية من ملف JSON اللي /backup بيبعته."""
    size = int(document.get("file_size") or 0)
    if size and size > MAX_RESTORE_BYTES:
        send(chat_id, "الملف كبير أوي — النسخة الاحتياطية بتاعتنا أصغر من كده بكتير.")
        return
    info = api("getFile", {"file_id": document.get("file_id")})
    remote = ((info.get("result") or {}).get("file_path")) if info.get("ok") else None
    if not remote:
        send(chat_id, "مقدرتش أنزّل الملف، ابعته تاني.")
        return
    target = os.path.join(UPLOAD_DIR, "restore-%d.json" % int(time.time()))
    try:
        os.makedirs(UPLOAD_DIR, exist_ok=True)
        download_file(remote, target)
        with open(target, "rb") as fh:
            payload = fh.read(MAX_RESTORE_BYTES + 1)
    except Exception as exc:  # noqa: BLE001
        send(chat_id, "التحميل فشل: %s" % type(exc).__name__)
        return
    if len(payload) > MAX_RESTORE_BYTES:
        send(chat_id, "الملف كبير أوي.")
        return
    ok, message = plus.restore_bytes(payload)
    send(chat_id, message, {"inline_keyboard": [[
        {"text": "📊 تقدمي", "callback_data": "p:stats"},
        {"text": "🏠 الرئيسية", "callback_data": "home"}]]} if ok else None)
    refresh(force=True)


def handle_document(msg):
    chat_id = (msg.get("chat") or {}).get("id")
    document = msg.get("document") or {}
    caption = (msg.get("caption") or "").strip()
    name = (document.get("file_name") or "").lower()
    mime = (document.get("mime_type") or "").lower()
    if name.endswith(".json") or mime == "application/json" or caption.startswith("استرجاع"):
        restore_document(chat_id, document)
        return
    if "|" not in caption:
        send(chat_id, "اكتب الكابشن كده: معرف_المادة | اسم الملف\nمثال: fiqh | مراجعة الفقه كاملة")
        return
    sid, title = [part.strip() for part in caption.split("|", 1)]
    if not find_section(sid):
        send(chat_id, "المادة «%s» مش موجودة. المواد: %s" % (
            sid, ", ".join(s["k"] for s in STATE["sections"])))
        return
    info = api("getFile", {"file_id": document.get("file_id")})
    remote = ((info.get("result") or {}).get("file_path")) if info.get("ok") else None
    if not remote:
        send(chat_id, "مقدرتش أنزّل الملف، جرب تبعته تاني.")
        return
    target = os.path.join(UPLOAD_DIR, "%s-%d.pdf" % (sid, int(time.time())))
    try:
        os.makedirs(UPLOAD_DIR, exist_ok=True)
        download_file(remote, target)
    except Exception as exc:
        send(chat_id, "التحميل فشل: %s" % type(exc).__name__)
        return
    uploads = load_uploads()
    uploads.setdefault(sid, []).append({"title": title or "ملف", "pdf": target, "video": ""})
    save_uploads(uploads)
    refresh(force=True)
    send(chat_id, "\u2705 اتضاف في «%s»: %s" % (sid, title or "ملف"))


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
    if not rate_ok(user_id):
        return
    if len(text) > MAX_TEXT:
        send(chat_id, "الرسالة طويلة أوي — اختصرها شوية.")
        return
    if msg.get("document"):
        handle_document(msg)
        return
    if text.startswith("/id"):
        send(chat_id, "ID: %s" % user_id)
        return
    if text.startswith("/cancel"):
        plus.cancel_pending_note()
        send(chat_id, "اتلغت.", reply_to=msg.get("message_id"))
        return
    try:
        pend = plus.pending_note()
    except Exception:  # noqa: BLE001
        pend = None
    if pend and text:
        title = plus.save_pending_note(text)
        if title:
            send(chat_id, "✅ حفظت ملاحظتك على «%s».\nهتظهر مع الملف في المرة الجاية." % title,
                 reply_to=msg.get("message_id"))
            return
    try:
        res = plus.handle_command(text, STATE["sections"])
    except Exception as exc:  # noqa: BLE001
        log("plus command failed: %s" % type(exc).__name__)
        res = None
    if res:
        _send_result(chat_id, res, reply_to=msg.get("message_id"))
        return
    if text.startswith("/start") or text.startswith("/menu") or text.startswith("/update"):
        refresh(force=True)
    else:
        refresh()
    if STATE["source"] == "cache":
        send(chat_id, "الكتالوج مش راضي يفتح دلوقتي، بعرضلك آخر نسخة محفوظة.")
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
    if not rate_ok(user.get("id")):
        answer_cb(cb.get("id"), "استنى شوية.")
        return
    if len(data) > 64:
        answer_cb(cb.get("id"), "الزر غلط.")
        return
    answer_cb(cb.get("id"))
    if data.startswith("p:"):
        try:
            res = plus.handle_callback(data, STATE["sections"])
        except Exception as exc:  # noqa: BLE001
            log("plus callback failed: %s" % type(exc).__name__)
            res = None
        if res:
            _send_result(chat_id, res, message_id=message_id)
        else:
            send(chat_id, "الزر ده مش متاح دلوقتي.")
        return
    if data == "home":
        refresh()
        show_menu(chat_id, message_id)
    elif data.startswith("s:"):
        show_section(chat_id, message_id, data[2:])
    elif data.startswith("f:"):
        parts = data.split(":")
        try:
            send_item(chat_id, parts[1], int(parts[2]))
        except (IndexError, ValueError):
            send(chat_id, "العنصر مش موجود.")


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


def refresh_loop():
    """Keep the catalog fresh on its own timer, whatever the user is doing."""
    last = time.time()
    while True:
        if time.time() - last >= REFRESH_SECONDS:
            refresh(force=True)
            last = time.time()
        time.sleep(1)


def _send_result(chat_id, res, message_id=None, reply_to=None):
    """يبعت/يعدّل نتيجة جاهزة من plus: (نص، كيبورد، ملف)."""
    text, keyboard, doc = res
    if text is None:
        send(chat_id, "مش فاهم الطلب.", None, reply_to)
        return
    if isinstance(doc, tuple) and len(doc) == 2 and doc[0] == "report":
        try:
            with open(doc[1], "rb") as fh:
                payload = fh.read()
        except Exception:  # noqa: BLE001
            send(chat_id, "التقرير اتعمل بس مش قادر أبعته — جرّب تاني.")
            return
        upload("sendPhoto", {"chat_id": chat_id, "caption": (text or "تقريري")[:900]},
               {"photo": ("report.png", payload)}, mime="image/png")
        return
    if doc == "backup":
        try:
            payload = plus.backup_bytes()
        except Exception as exc:  # noqa: BLE001
            send(chat_id, "النسخة الاحتياطية فشلت: %s" % type(exc).__name__)
            return
        upload("sendDocument", {"chat_id": chat_id,
                                "caption": "\U0001F4BE نسخة احتياطية من تقدمك — احتفظ بالملف ده"},
               {"document": ("yosef-backup.json", payload)}, mime="application/json")
        return
    if doc == "subjtimecsv":
        try:
            payload = plus.subj_time_csv()
        except Exception as exc:  # noqa: BLE001
            send(chat_id, "تصدير وقت المواد فشل: %s" % type(exc).__name__)
            return
        upload("sendDocument", {"chat_id": chat_id,
                                "caption": "\u23F1 وقت موادك يوم بيوم"},
               {"document": (plus.subj_time_csv_name(), payload)})
        return
    if doc == "journalcsv":
        try:
            payload = plus.journal_csv()
        except Exception as exc:  # noqa: BLE001
            send(chat_id, "تصدير التأملات فشل: %s" % type(exc).__name__)
            return
        upload("sendDocument", {"chat_id": chat_id,
                                "caption": "\U0001F4DD تأملاتك الأسبوعية في ملف"},
               {"document": ("yosef-journal.csv", payload)})
        return
    if doc == "feelscsv":
        try:
            payload = plus.feels_csv()
        except Exception as exc:  # noqa: BLE001
            send(chat_id, "تصدير الإحساس فشل: %s" % type(exc).__name__)
            return
        upload("sendDocument", {"chat_id": chat_id,
                                "caption": "\U0001F9E0 إحساسك ونتايجك في ملف"},
               {"document": ("yosef-feels.csv", payload)})
        return
    if doc == "kitcsv":
        try:
            payload = plus.kit_csv()
        except Exception as exc:  # noqa: BLE001
            send(chat_id, "تصدير الشنطة فشل: %s" % type(exc).__name__)
            return
        upload("sendDocument", {"chat_id": chat_id,
                                "caption": "\U0001F392 شنطة الامتحان في ملف"},
               {"document": ("yosef-examkit.csv", payload)})
        return
    if doc == "topicscsv":
        try:
            payload = plus.topics_csv()
        except Exception as exc:  # noqa: BLE001
            send(chat_id, "تصدير المواضيع فشل: %s" % type(exc).__name__)
            return
        upload("sendDocument", {"chat_id": chat_id,
                                "caption": "\U0001F5C2 خريطة مواضيعك في ملف"},
               {"document": ("yosef-topics.csv", payload)})
        return
    if doc == "focuscsv":
        try:
            payload = plus.focus_csv()
        except Exception as exc:  # noqa: BLE001
            send(chat_id, "تصدير الجلسات فشل: %s" % type(exc).__name__)
            return
        upload("sendDocument", {"chat_id": chat_id,
                                "caption": "\u23F1 جلسات تركيزك في ملف"},
               {"document": ("yosef-focus.csv", payload)})
        return
    if doc == "sleepcsv":
        try:
            payload = plus.sleep_csv()
        except Exception as exc:  # noqa: BLE001
            send(chat_id, "تصدير النوم فشل: %s" % type(exc).__name__)
            return
        upload("sendDocument", {"chat_id": chat_id,
                                "caption": "\U0001F634 سجل نومك في ملف"},
               {"document": ("yosef-sleep.csv", payload)})
        return
    if doc == "targetscsv":
        try:
            payload = plus.targets_csv()
        except Exception as exc:  # noqa: BLE001
            send(chat_id, "تصدير الأهداف فشل: %s" % type(exc).__name__)
            return
        upload("sendDocument", {"chat_id": chat_id,
                                "caption": "\U0001F3AF أهدافك وتقدمك في ملف"},
               {"document": ("yosef-targets.csv", payload)})
        return
    if doc == "gradeslip":
        try:
            payload = plus.grade_slip_text().encode("utf-8")
        except Exception as exc:  # noqa: BLE001
            send(chat_id, "كشف الدرجات فشل: %s" % type(exc).__name__)
            return
        upload("sendDocument", {"chat_id": chat_id,
                                "caption": "\U0001F4C4 كشف درجاتك جاهز للطباعة"},
               {"document": ("yosef-gradeslip.txt", payload)}, mime="text/plain")
        return
    if doc == "minutesfile":
        try:
            payload = plus.minutes_slip_text().encode("utf-8")
        except Exception as exc:  # noqa: BLE001
            send(chat_id, "ملف الدقايق فشل: %s" % type(exc).__name__)
            return
        upload("sendDocument", {"chat_id": chat_id,
                                "caption": "\u23F1 دقايق تركيزك جاهزة"},
               {"document": ("yosef-minutes.txt", payload)}, mime="text/plain")
        return
    if doc == "examslip":
        try:
            payload = plus.exams_slip_text().encode("utf-8")
        except Exception as exc:  # noqa: BLE001
            send(chat_id, "كشف الامتحانات فشل: %s" % type(exc).__name__)
            return
        upload("sendDocument", {"chat_id": chat_id,
                                "caption": "\U0001F4C5 كشف امتحاناتك جاهز للطباعة"},
               {"document": ("yosef-exams.txt", payload)}, mime="text/plain")
        return
    if doc == "moodslip":
        try:
            payload = plus.mood_slip_text().encode("utf-8")
        except Exception as exc:  # noqa: BLE001
            send(chat_id, "كشف الطاقة فشل: %s" % type(exc).__name__)
            return
        upload("sendDocument", {"chat_id": chat_id,
                                "caption": "\U0001F642 كشف طاقتك جاهز للطباعة"},
               {"document": ("yosef-mood.txt", payload)}, mime="text/plain")
        return
    if doc == "sleepslip":
        try:
            payload = plus.sleep_slip_text().encode("utf-8")
        except Exception as exc:  # noqa: BLE001
            send(chat_id, "كشف النوم فشل: %s" % type(exc).__name__)
            return
        upload("sendDocument", {"chat_id": chat_id,
                                "caption": "\U0001F634 كشف نومك جاهز للطباعة"},
               {"document": ("yosef-sleep.txt", payload)}, mime="text/plain")
        return
    if doc == "mbslip":
        try:
            payload = plus.mb_slip_text().encode("utf-8")
        except Exception as exc:  # noqa: BLE001
            send(chat_id, "كراسة الأخطاء فشلت: %s" % type(exc).__name__)
            return
        upload("sendDocument", {"chat_id": chat_id,
                                "caption": "\U0001F5D2 كراسة أخطائك جاهزة للطباعة"},
               {"document": ("yosef-mistakes.txt", payload)}, mime="text/plain")
        return
    if doc == "doubtslip":
        try:
            payload = plus.doubts_slip_text().encode("utf-8")
        except Exception as exc:  # noqa: BLE001
            send(chat_id, "كشف الأسئلة فشل: %s" % type(exc).__name__)
            return
        upload("sendDocument", {"chat_id": chat_id,
                                "caption": "\u2753 أسئلتك للمدرس جاهزة للطباعة"},
               {"document": ("yosef-doubts.txt", payload)}, mime="text/plain")
        return
    if doc == "journalslip":
        try:
            payload = plus.journal_slip_text().encode("utf-8")
        except Exception as exc:  # noqa: BLE001
            send(chat_id, "كشف التأملات فشل: %s" % type(exc).__name__)
            return
        upload("sendDocument", {"chat_id": chat_id,
                                "caption": "\U0001F4D4 تأملاتك الأسبوعية جاهزة للطباعة"},
               {"document": ("yosef-journal.txt", payload)}, mime="text/plain")
        return
    if doc == "weekfile":
        try:
            payload = plus.week_slip_text().encode("utf-8")
        except Exception as exc:  # noqa: BLE001
            send(chat_id, "تقرير الأسبوع فشل: %s" % type(exc).__name__)
            return
        upload("sendDocument", {"chat_id": chat_id,
                                "caption": "\U0001F4C4 تقرير أسبوعك جاهز للطباعة"},
               {"document": ("yosef-week.txt", payload)}, mime="text/plain")
        return
    if doc == "targetslip":
        try:
            payload = plus.targets_slip_text().encode("utf-8")
        except Exception as exc:  # noqa: BLE001
            send(chat_id, "كشف الأهداف فشل: %s" % type(exc).__name__)
            return
        upload("sendDocument", {"chat_id": chat_id,
                                "caption": "\U0001F3AF أهدافك ودرجاتك جاهزة للطباعة"},
               {"document": ("yosef-targets.txt", payload)}, mime="text/plain")
        return
    if doc == "examkitfile":
        try:
            payload = plus.kit_slip_text().encode("utf-8")
        except Exception as exc:  # noqa: BLE001
            send(chat_id, "ملف الشنطة فشل: %s" % type(exc).__name__)
            return
        upload("sendDocument", {"chat_id": chat_id,
                                "caption": "\U0001F392 شنطة الامتحان جاهزة للطباعة"},
               {"document": ("yosef-examkit.txt", payload)}, mime="text/plain")
        return
    if doc == "planslip":
        try:
            payload = plus.plan_slip_text().encode("utf-8")
        except Exception as exc:  # noqa: BLE001
            send(chat_id, "ملف الخطة فشل: %s" % type(exc).__name__)
            return
        upload("sendDocument", {"chat_id": chat_id,
                                "caption": "\U0001F5D2 خطة الأسبوع جاهزة للطباعة"},
               {"document": ("yosef-plan.txt", payload)}, mime="text/plain")
        return
    if doc == "sessionslip":
        try:
            payload = plus.sessions_slip_text().encode("utf-8")
        except Exception as exc:  # noqa: BLE001
            send(chat_id, "كشف الجلسات فشل: %s" % type(exc).__name__)
            return
        upload("sendDocument", {"chat_id": chat_id,
                                "caption": "\u23F1 كشف جلسات تركيزك جاهز للطباعة"},
               {"document": ("yosef-sessions.txt", payload)}, mime="text/plain")
        return
    if doc == "topicslip":
        try:
            payload = plus.topics_slip_text().encode("utf-8")
        except Exception as exc:  # noqa: BLE001
            send(chat_id, "كشف المواضيع فشل: %s" % type(exc).__name__)
            return
        upload("sendDocument", {"chat_id": chat_id,
                                "caption": "\U0001F5C2 كشف مواضيعك وثقتك جاهز للطباعة"},
               {"document": ("yosef-topics.txt", payload)}, mime="text/plain")
        return
    if doc == "doubts":
        try:
            payload = plus.doubts_csv()
        except Exception as exc:  # noqa: BLE001
            send(chat_id, "تصدير الأسئلة فشل: %s" % type(exc).__name__)
            return
        upload("sendDocument", {"chat_id": chat_id,
                                "caption": "\u2753 أسئلتك للمدرس في ملف"},
               {"document": ("yosef-doubts.csv", payload)})
        return
    if doc == "subjectlog":
        try:
            payload = plus.subject_log_csv()
        except Exception as exc:  # noqa: BLE001
            send(chat_id, "تصدير سجل المواد فشل: %s" % type(exc).__name__)
            return
        upload("sendDocument", {"chat_id": chat_id,
                                "caption": "\U0001F4C4 سجل كل مادة في ملف"},
               {"document": ("yosef-subject-log.csv", payload)})
        return
    if doc == "grades":
        try:
            payload = plus.grades_csv()
        except Exception as exc:  # noqa: BLE001
            send(chat_id, "تصدير الدرجات فشل: %s" % type(exc).__name__)
            return
        upload("sendDocument", {"chat_id": chat_id, "caption": "\U0001F4C4 درجاتك في ملف"},
               {"document": ("yosef-grades.csv", payload)})
        return
    if doc == "notescsv":
        try:
            payload = plus.notes_csv()
            n = plus.notes_count()
        except Exception as exc:  # noqa: BLE001
            send(chat_id, "تصدير الملاحظات فشل: %s" % type(exc).__name__)
            return
        if n == 0:
            send(chat_id, "مفيش ملاحظات متسجلة عندك لحد دلوقتي.\n"
                          "من أي ملف: زرار \"\u0645\u0644\u0627\u062d\u0637\u0629\" أو /note")
            return
        upload("sendDocument", {"chat_id": chat_id,
                                "caption": "\U0001F4C4 ملاحظاتك في ملف — %d ملاحظة" % n},
               {"document": ("yosef-notes.csv", payload)})
        return
    if doc == "zip":
        try:
            payload = plus.bundle_zip()
        except Exception as exc:  # noqa: BLE001
            send(chat_id, "النسخة الكاملة فشلت: %s" % type(exc).__name__)
            return
        upload("sendDocument", {"chat_id": chat_id,
                                "caption": "\U0001F4E6 نسخة كاملة من كل حاجتك — احتفظ بالملف"},
               {"document": ("yosef-bundle.zip", payload)}, mime="application/zip")
        return
    if doc == "ics":
        try:
            payload = plus.week_ics()
        except Exception as exc:  # noqa: BLE001
            send(chat_id, "تصدير التقويم فشل: %s" % type(exc).__name__)
            return
        upload("sendDocument", {"chat_id": chat_id,
                                "caption": "\U0001F4C5 خطة الأسبوع ومواعيد الامتحانات — افتحه في جوجل كالندر"},
               {"document": ("yosef-plan.ics", payload)}, mime="text/calendar")
        return
    if isinstance(doc, str) and doc.startswith("notes:"):
        sid = doc.split(":", 1)[1]
        path = plus.notes_export_path(sid)
        try:
            payload = path.read_bytes()
        except Exception as exc:  # noqa: BLE001
            send(chat_id, "تصدير الملاحظات فشل: %s" % type(exc).__name__)
            return
        upload("sendDocument", {"chat_id": chat_id,
                                "caption": "\U0001F4C4 ملاحظات المادة — للمراجعة قبل الامتحان"},
               {"document": ("notes-%s.txt" % sid, payload)})
        return
    if doc == "plancsv":
        try:
            payload = plus.plan_csv()
        except Exception as exc:  # noqa: BLE001
            send(chat_id, "تصدير الخطة فشل: %s" % type(exc).__name__)
            return
        upload("sendDocument", {"chat_id": chat_id,
                                "caption": "\U0001F4C4 خطتك: اليوم والمادة والملف وحالته"},
               {"document": ("yosef-plan.csv", payload)})
        return
    if doc == "examscsv":
        try:
            payload = plus.exams_csv()
        except Exception as exc:  # noqa: BLE001
            send(chat_id, "تصدير الامتحانات فشل: %s" % type(exc).__name__)
            return
        upload("sendDocument", {"chat_id": chat_id,
                                "caption": "\U0001F4C4 امتحاناتك ومواعيدها"},
               {"document": ("yosef-exams.csv", payload)})
        return
    if doc == "sessions":
        try:
            payload = plus.sessions_csv()
        except Exception as exc:  # noqa: BLE001
            send(chat_id, "تصدير الجلسات فشل: %s" % type(exc).__name__)
            return
        upload("sendDocument", {"chat_id": chat_id,
                                "caption": "\U0001F4C4 سجل جلساتك: الوقت والدقايق والملاحظات"},
               {"document": ("yosef-sessions.csv", payload)})
        return
    if doc == "doubtsheet":
        try:
            payload = plus.doubts_sheet_txt()
        except Exception as exc:  # noqa: BLE001
            send(chat_id, "تصدير الأسئلة فشل: %s" % type(exc).__name__)
            return
        upload("sendDocument", {"chat_id": chat_id,
                                "caption": "\U0001F4C4 أسئلتك للمدرس — اطبعها وخدها معاك"},
               {"document": ("yosef-doubts.txt", payload)})
        return
    if doc == "mbsheet":
        try:
            payload = plus.mb_sheet_txt()
        except Exception as exc:  # noqa: BLE001
            send(chat_id, "تصدير الغلطات فشل: %s" % type(exc).__name__)
            return
        upload("sendDocument", {"chat_id": chat_id,
                                "caption": "\U0001F4C4 بنك غلطاتك المفتوحة"},
               {"document": ("yosef-mistakes.txt", payload)})
        return
    if doc == "tnotesheet":
        try:
            payload = plus.tnotes_sheet_txt()
        except Exception as exc:  # noqa: BLE001
            send(chat_id, "تصدير كلام المدرس فشل: %s" % type(exc).__name__)
            return
        upload("sendDocument", {"chat_id": chat_id,
                                "caption": "\U0001F4C4 كلام المدرس — ملاحظاتي"},
               {"document": ("yosef-teacher-notes.txt", payload)})
        return
    if doc == "plansheet":
        try:
            payload = plus.plan_sheet_txt()
        except Exception as exc:  # noqa: BLE001
            send(chat_id, "تصدير الخطة فشل: %s" % type(exc).__name__)
            return
        upload("sendDocument", {"chat_id": chat_id,
                                "caption": "\U0001F4C4 خطة النهارده — اطبعها وعلّم عليها"},
               {"document": ("yosef-plan.txt", payload)})
        return
    if doc == "booksheet":
        try:
            payload = plus.book_sheet_txt()
        except Exception as exc:  # noqa: BLE001
            send(chat_id, "تصدير الكتب فشل: %s" % type(exc).__name__)
            return
        upload("sendDocument", {"chat_id": chat_id,
                                "caption": "\U0001F4C4 كتبك والصفحات الفاضلة"},
               {"document": ("yosef-books.txt", payload)})
        return
    if doc == "classsheet":
        try:
            payload = plus.class_sheet_txt()
        except Exception as exc:  # noqa: BLE001
            send(chat_id, "تصدير الجدول فشل: %s" % type(exc).__name__)
            return
        upload("sendDocument", {"chat_id": chat_id,
                                "caption": "\U0001F4C4 جدول حصصك الأسبوعي"},
               {"document": ("yosef-timetable.txt", payload)})
        return
    if doc == "export":
        try:
            payload = plus.export_csv()
        except Exception as exc:  # noqa: BLE001
            send(chat_id, "التصدير فشل: %s" % type(exc).__name__)
            return
        upload("sendDocument", {"chat_id": chat_id, "caption": "\U0001F4C4 تقدمك في المكتبة"},
               {"document": ("yosef-progress.csv", payload)})
        return
    if isinstance(doc, tuple) and len(doc) == 2 and doc[0] == "exampack":
        try:
            payload, err = plus.exam_pack_txt(doc[1])
        except Exception as exc:  # noqa: BLE001
            send(chat_id, "ملف التحضير فشل: %s" % type(exc).__name__)
            return
        if payload is None:
            send(chat_id, err)
            return
        upload("sendDocument", {"chat_id": chat_id,
                                "caption": "\U0001F4C4 ملف تحضير الامتحان"},
               {"document": ("yosef-exampack-%s.txt" % doc[1], payload)})
        return
    if isinstance(doc, tuple):
        sid, index = doc
        section = find_section(sid)
        if section and 0 <= index < len(section["items"]):
            send_document(chat_id, section["items"][index], text, keyboard)
            return
    if message_id:
        edit(chat_id, message_id, text, keyboard)
    else:
        send(chat_id, text, keyboard, reply_to)


HEARTBEAT_SECONDS = 60


def heartbeat():
    """بصمة حياة: بتتزامن مع ريبو البيانات عشان نعرف البوت شغال."""
    try:
        path = os.path.join(DATA_DIR, "yosef_alive.txt")
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()) + "\n")
        return True
    except Exception:  # noqa: BLE001
        return False


def heartbeat_loop():
    """خيط مستقل للبصمة — عشان ما يتعلّقش لو أي إرسال أو معالج اتهنج.

    من غير الخيط ده، أي تعليق في plus_loop (إرسال مستني قفل شات مثلًا) بيوقف
    البصمة والبوت بيبان ميت وهو شغال.
    """
    fails = 0
    while True:
        ok = heartbeat()
        if not ok:
            fails += 1
            if fails == 1 or fails % 30 == 0:
                log("heartbeat write failed (%d)" % fails)
        else:
            fails = 0
        time.sleep(HEARTBEAT_SECONDS)


def plus_loop():
    """تذكير المذاكرة اليومي + إشعار نهاية جلسة التركيز."""
    while True:
        try:
            note = plus.reminder_due()
            if note:
                send(OWNER_ID, note, {"inline_keyboard": [[
                    {"text": "\U0001F4C5 خطة النهارده", "callback_data": "p:plan"},
                    {"text": "\U0001F4CA تقدمي", "callback_data": "p:stats"}]]})
            for alert in plus.exam_alerts_pending():
                send(OWNER_ID, alert, {"inline_keyboard": [[
                    {"text": "🔥 مراجعة قبل الامتحان", "callback_data": "p:sprint"},
                    {"text": "📌 النهارده", "callback_data": "p:today"}]]})
            _kitnote = plus.kit_reminder_text()
            if _kitnote:
                send(OWNER_ID, _kitnote, {"inline_keyboard": [[
                    {"text": "\U0001F392 الشنطة", "callback_data": "p:kit"}]]})
            weekly = plus.weekly_due()
            if weekly:
                send(OWNER_ID, weekly[0], weekly[1])
            for note in plus.due_reminders():
                send(OWNER_ID, note, {"inline_keyboard": [[
                    {"text": "\U0001F4CC النهارده", "callback_data": "p:today"},
                    {"text": "\U0001F4CA تقدمي", "callback_data": "p:stats"}]]})
            f = plus.focus_state()
            if f and plus.focus_left() <= 0:
                minutes = plus.focus_finish()
                if minutes:
                    prompt = plus.focus_finished_prompt()
                    if prompt:
                        send(OWNER_ID, prompt, {"inline_keyboard": [[
                            {"text": "\u2705 أيوه خلّصته", "callback_data": "p:fmark"},
                            {"text": "\u23F3 لسه", "callback_data": "p:fskip"}]]})
                    else:
                        send(OWNER_ID, "\u23F1 خلصت %d دقيقة تركيز! عاش \U0001F44F" % minutes,
                             {"inline_keyboard": [[{"text": "\U0001F4CA تقدمي", "callback_data": "p:stats"}]]})
        except Exception as exc:  # noqa: BLE001
            log("plus loop error: %s" % type(exc).__name__)
        time.sleep(30)


def _run_update(update):
    """معالجة تحديث واحد في العامل بتاعه، بترتيب لكل شات."""
    try:
        msg = update.get("message")
        cb = update.get("callback_query")
        chat_id = ((msg or {}).get("chat") or (cb or {}).get("message", {}).get("chat") or {}).get("id")
        with chat_lock(chat_id):
            if msg:
                handle_message(msg)
            elif cb:
                handle_callback(cb)
    except Exception as exc:  # noqa: BLE001
        log("handler error: %s" % type(exc).__name__)


def _dispatch(update):
    """مش بنستنى المعالجة: السحب بيكمل والردود بتتبعت من العمال."""
    try:
        _pool.submit(_run_update, update)
    except Exception as exc:  # noqa: BLE001
        log("dispatch error: %s" % type(exc).__name__)


def main():
    me = api("getMe")
    log("getMe ok: @%s id=%s" % ((me.get("result") or {}).get("username"),
                                 (me.get("result") or {}).get("id")))
    log("owner-only mode: %s" % OWNER_ID)
    log("catalog: %s (refresh every %ds)" % (CATALOG_URL, REFRESH_SECONDS))
    refresh(force=True)
    offset = load_offset()
    log("polling started")
    threading.Thread(target=refresh_loop, daemon=True).start()
    threading.Thread(target=heartbeat_loop, daemon=True).start()
    threading.Thread(target=plus_loop, daemon=True).start()
    while True:
        try:
            resp = api("getUpdates", {"offset": offset, "timeout": 30,
                                      "allowed_updates": ["message", "callback_query"]}, timeout=45)
        except Exception as exc:
            log("poll error: %s" % type(exc).__name__)
            time.sleep(3)
            continue
        for update in resp.get("result") or []:
            if not isinstance(update, dict):
                continue
            offset = int(update.get("update_id") or 0) + 1
            _dispatch(update)
        save_offset(offset)


if __name__ == "__main__":
    if not TOKEN:
        log("no token: exiting")
        raise SystemExit(0)
    main()
