#!/usr/bin/env python3
"""Menu bot for the Telegram channel «اولي ثانوي مراجعات ازهر-عام 2027».

Flow:  /start -> subjects -> lessons -> lesson (PDF link + video link)
Any other message -> confirmation reply.
Content lives in content.json next to this file, so it can grow without code changes.
This bot never posts to the channel.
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
HERE = os.path.dirname(os.path.abspath(__file__))
CONTENT_PATH = os.path.join(HERE, "content.json")

CHANNEL_ID = "@AzharGoo2027"
MEMBERSHIP_TTL = 24 * 3600
MEMBER_STATUSES = ("creator", "administrator", "member")
_member_cache = {}

GATE_TEXT = (
    "قبل ما نبدأ 📚\n"
    "البوت ده تابع لقناة «اولي ثانوي مراجعات ازهر-عام 2027».\n"
    "اشترك في القناة الأول، وبعدها اضغط «تحققت، افتحلي».\n\n"
    + CHANNEL_URL
)

GATE_ERROR = (
    "التحقق من الاشتراك مش شغال دلوقتي ⚠️\n"
    "جرب تاني بعد شوية، ولو المشكلة كملت كلم المشرف."
)

NOT_YET = "لسه مش شايفك مشترك في القناة. اشترك الأول وبعدين اضغط «تحققت، افتحلي»."

WELCOME = (
    "أهلاً بيك في بوت «مراجعات ازهر Goo» 📚\n"
    "أولى ثانوي أزهر (عام) — 2026/2027\n\n"
    "اختار المادة من تحت، وبعدها الدرس، وهتلاقي الملزمة والفيديو.\n\n"
    "قناة المراجعات: " + CHANNEL_URL
)

CONFIRM = (
    "وصلتنا رسالتك ✅\n"
    "هنراجعها ونرد عليك في أقرب وقت.\n\n"
    "وللمراجعات: /start\n"
    "قناة المراجعات: " + CHANNEL_URL
)

EMPTY_SUBJECT = "محتوى المادة دي لسه بيتجهز، جرب تاني بعد شوية."
NO_LESSON = "الدرس ده لسه مش جاهز، جرب تاني بعد شوية."

SUBJECTS = []


def load_content():
    global SUBJECTS
    try:
        with open(CONTENT_PATH, encoding="utf-8") as fh:
            data = json.load(fh)
        SUBJECTS = [s for s in data.get("subjects", []) if s.get("id")]
        lessons = sum(len(s.get("lessons") or []) for s in SUBJECTS)
        print("content loaded: %d subjects, %d lessons" % (len(SUBJECTS), lessons), flush=True)
    except Exception as exc:
        SUBJECTS = []
        print("content load failed: %s" % type(exc).__name__, flush=True)


def api(method, params=None, timeout=65):
    data = json.dumps(params or {}).encode("utf-8")
    req = urllib.request.Request(
        API + "/" + method, data=data, headers={"Content-Type": "application/json"}
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def call(method, params, what):
    try:
        return api(method, params)
    except urllib.error.HTTPError as exc:
        print("%s failed: HTTP %s" % (what, exc.code), flush=True)
    except Exception as exc:
        print("%s failed: %s" % (what, type(exc).__name__), flush=True)
    return None


def send(chat_id, text, reply_markup=None, reply_to=None):
    params = {"chat_id": chat_id, "text": text, "disable_web_page_preview": True}
    if reply_markup:
        params["reply_markup"] = reply_markup
    if reply_to:
        params["reply_parameters"] = {
            "message_id": reply_to,
            "allow_sending_without_reply": True,
        }
    return call("sendMessage", params, "sendMessage")


def edit(chat_id, message_id, text, reply_markup=None):
    params = {"chat_id": chat_id, "message_id": message_id, "text": text,
              "disable_web_page_preview": True}
    if reply_markup:
        params["reply_markup"] = reply_markup
    if call("editMessageText", params, "editMessageText") is None:
        send(chat_id, text, reply_markup)


def answer_cb(cb_id, text=None):
    params = {"callback_query_id": cb_id}
    if text:
        params["text"] = text
    call("answerCallbackQuery", params, "answerCallbackQuery")


def find_subject(subject_id):
    for subject in SUBJECTS:
        if subject.get("id") == subject_id:
            return subject
    return None


def gate_keyboard():
    return {
        "inline_keyboard": [
            [{"text": "📣 اشترك في القناة", "url": CHANNEL_URL}],
            [{"text": "✅ تحققت، افتحلي", "callback_data": "check"}],
        ]
    }


def check_membership(user_id, fresh=False):
    """Return (is_member, error). error is None or "api"."""
    now = time.time()
    if not fresh:
        cached = _member_cache.get(user_id)
        if cached and now - cached[1] < MEMBERSHIP_TTL:
            return cached[0], None
    try:
        res = api("getChatMember", {"chat_id": CHANNEL_ID, "user_id": user_id}, timeout=20)
        result = res.get("result") or {}
        status = result.get("status", "")
        if status == "restricted":
            member = bool(result.get("is_member"))
        else:
            member = status in MEMBER_STATUSES
        _member_cache[user_id] = (member, now)
        return member, None
    except urllib.error.HTTPError as exc:
        body = ""
        try:
            body = exc.read().decode("utf-8", "ignore")
        except Exception:
            pass
        if exc.code == 400 and "user not found" in body.lower():
            _member_cache[user_id] = (False, now)
            return False, None
        print("getChatMember failed: HTTP %s" % exc.code, flush=True)
        return None, "api"
    except Exception as exc:
        print("getChatMember failed: %s" % type(exc).__name__, flush=True)
        return None, "api"


def show_gate(chat_id, message_id=None, reply_to=None):
    if message_id:
        edit(chat_id, message_id, GATE_TEXT, gate_keyboard())
    else:
        send(chat_id, GATE_TEXT, gate_keyboard(), reply_to=reply_to)


def show_gate_error(chat_id, message_id=None, reply_to=None):
    if message_id:
        edit(chat_id, message_id, GATE_ERROR, gate_keyboard())
    else:
        send(chat_id, GATE_ERROR, gate_keyboard(), reply_to=reply_to)


def subjects_keyboard():
    rows = []
    for subject in SUBJECTS:
        label = subject.get("name", "")
        if subject.get("emoji"):
            label = subject["emoji"] + " " + label
        rows.append([{"text": label, "callback_data": "s:" + subject["id"]}])
    rows.append([{"text": "📣 قناة المراجعات", "url": CHANNEL_URL}])
    return {"inline_keyboard": rows}


def back_keyboard():
    return {"inline_keyboard": [[{"text": "🔙 المواد", "callback_data": "home"}]]}


def lessons_keyboard(subject):
    rows = []
    for index, lesson in enumerate(subject.get("lessons") or []):
        title = lesson.get("title") or ("الدرس %d" % (index + 1))
        rows.append([{"text": title, "callback_data": "l:%s:%d" % (subject["id"], index)}])
    rows.append([{"text": "🔙 المواد", "callback_data": "home"}])
    return {"inline_keyboard": rows}


def lesson_view(subject, lesson):
    lines = [lesson.get("title") or "درس"]
    if lesson.get("pages"):
        lines.append("الصفحات: %s" % lesson["pages"])
    if subject.get("name"):
        lines.append("المادة: %s" % subject["name"])
    buttons = []
    if lesson.get("pdf"):
        buttons.append([{"text": "📄 الملزمة PDF", "url": lesson["pdf"]}])
    if lesson.get("video"):
        buttons.append([{"text": "▶️ فيديو الشرح", "url": lesson["video"]}])
    if not buttons:
        lines.append("")
        lines.append(NO_LESSON)
    buttons.append([{"text": "🔙 الدروس", "callback_data": "s:" + subject["id"]}])
    return "\n".join(lines), {"inline_keyboard": buttons}


def render_menu(chat_id, message_id=None, reply_to=None):
    if not SUBJECTS:
        text = WELCOME + "\n\n" + EMPTY_SUBJECT
        if message_id:
            edit(chat_id, message_id, text)
        else:
            send(chat_id, text, reply_to=reply_to)
        return
    if message_id:
        edit(chat_id, message_id, WELCOME, subjects_keyboard())
    else:
        send(chat_id, WELCOME, subjects_keyboard(), reply_to=reply_to)


def open_menu(chat_id, user_id, message_id=None, reply_to=None, fresh=True):
    """Check channel membership first, then show the menu."""
    member, error = check_membership(user_id, fresh=fresh)
    if error:
        show_gate_error(chat_id, message_id, reply_to)
        return
    if not member:
        show_gate(chat_id, message_id, reply_to)
        return
    render_menu(chat_id, message_id, reply_to)


def handle_callback(cb):
    data = (cb.get("data") or "").strip()
    msg = cb.get("message") or {}
    chat_id = (msg.get("chat") or {}).get("id")
    message_id = msg.get("message_id")
    user_id = (cb.get("from") or {}).get("id")
    if not chat_id:
        answer_cb(cb.get("id"))
        return
    if data == "check":
        member, error = check_membership(user_id, fresh=True)
        if error:
            answer_cb(cb.get("id"), "مشكلة مؤقتة في التحقق")
            show_gate_error(chat_id, message_id)
            return
        if not member:
            answer_cb(cb.get("id"), NOT_YET)
            show_gate(chat_id, message_id)
            return
        answer_cb(cb.get("id"), "تمام ✅ اتفضل")
        render_menu(chat_id, message_id)
        return
    answer_cb(cb.get("id"))
    member, error = check_membership(user_id)
    if error:
        show_gate_error(chat_id, message_id)
        return
    if not member:
        show_gate(chat_id, message_id)
        return
    if data in ("home", "b:home", ""):
        render_menu(chat_id, message_id)
        return
    if data.startswith("s:"):
        subject = find_subject(data[2:])
        if not subject:
            render_menu(chat_id, message_id)
            return
        lessons = subject.get("lessons") or []
        name = subject.get("name", "")
        if subject.get("emoji"):
            name = subject["emoji"] + " " + name
        if not lessons:
            edit(chat_id, message_id, name + "\n\n" + EMPTY_SUBJECT, back_keyboard())
        else:
            edit(chat_id, message_id, name + "\n\nاختار الدرس:", lessons_keyboard(subject))
        return
    if data.startswith("l:"):
        parts = data.split(":")
        subject = find_subject(parts[1]) if len(parts) > 2 else None
        if not subject:
            render_menu(chat_id, message_id)
            return
        try:
            index = int(parts[2])
            lesson = (subject.get("lessons") or [])[index]
        except Exception:
            edit(chat_id, message_id, NO_LESSON, back_keyboard())
            return
        text, keyboard = lesson_view(subject, lesson)
        edit(chat_id, message_id, text, keyboard)
        return
    render_menu(chat_id, message_id)


def handle_message(msg):
    chat_id = (msg.get("chat") or {}).get("id")
    if not chat_id:
        return
    user_id = (msg.get("from") or {}).get("id")
    text = (msg.get("text") or "").strip()
    command = text.split()[0].lower().split("@")[0] if text else ""
    if command in ("/start", "/menu", "/help", "/channel"):
        open_menu(chat_id, user_id, reply_to=msg.get("message_id"))
        return
    member, error = check_membership(user_id)
    if error:
        show_gate_error(chat_id, reply_to=msg.get("message_id"))
        return
    if not member:
        show_gate(chat_id, reply_to=msg.get("message_id"))
        return
    send(chat_id, CONFIRM, reply_to=msg.get("message_id"))


def handle(update):
    if update.get("callback_query"):
        handle_callback(update["callback_query"])
        return
    msg = update.get("message") or update.get("edited_message")
    if msg:
        handle_message(msg)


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
    try:
        res = api("getChatMember", {"chat_id": CHANNEL_ID, "user_id": me.get("id")}, timeout=20)
        status = (res.get("result") or {}).get("status", "")
        print("channel admin status: %s" % status, flush=True)
        if status not in ("administrator", "creator"):
            print("WARNING: bot is not admin of %s, membership checks will fail" % CHANNEL_ID, flush=True)
    except Exception as exc:
        print("channel admin check failed: %s" % type(exc).__name__, flush=True)
    load_content()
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
                    "allowed_updates": ["message", "edited_message", "callback_query"],
                },
                timeout=65,
            )
            backoff = 3
            for update in res.get("result", []):
                offset = update["update_id"] + 1
                try:
                    handle(update)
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
