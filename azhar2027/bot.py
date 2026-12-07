#!/usr/bin/env python3
"""Bot for the Telegram channel «اولي ثانوي مراجعات ازهر-عام 2027».

/start -> subscription gate (channel membership via getChatMember) -> subjects
subject -> lessons ; lesson -> PDF + video + quick quiz (10 MCQs)
quiz -> instant feedback per question, score at the end, progress per user
Any other message -> confirmation reply.
Content: content.json (lessons) and quizzes.json (questions) next to this file.
This bot never posts to the channel.
"""
import datetime
import json
import math
import os
import re
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request

try:
    from zoneinfo import ZoneInfo

    TZ = ZoneInfo("Africa/Cairo")
except Exception:  # pragma: no cover
    TZ = datetime.timezone(datetime.timedelta(hours=2))

TOKEN = os.environ.get("BOT_TOKEN", "").strip()
API = "https://api.telegram.org/bot" + TOKEN
CHANNEL_URL = "https://t.me/AzharGoo2027"
CHANNEL_ID = "@AzharGoo2027"
SHARE_URL = (
    "https://t.me/share/url?url=" + urllib.parse.quote(CHANNEL_URL, safe="")
    + "&text=" + urllib.parse.quote("قناة مراجعات أولى ثانوي أزهر (عام) 2026/2027", safe="")
)
MEMBERSHIP_TTL = 24 * 3600
MEMBER_STATUSES = ("creator", "administrator", "member")

HERE = os.path.dirname(os.path.abspath(__file__))
CONTENT_PATH = os.path.join(HERE, "content.json")
QUIZ_PATH = os.path.join(HERE, "quizzes.json")
DATA_DIR = os.environ.get("DATA_DIR", "/tmp/azhar-data")
PROGRESS_PATH = os.path.join(DATA_DIR, "progress.json")
REMINDERS_PATH = os.path.join(DATA_DIR, "reminders.json")

PASS_RATIO = 0.6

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
    "اختار المادة، وبعدها الدرس: ملزمة + فيديو + امتحان سريع.\n\n"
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
NO_QUIZ = "امتحان الدرس ده لسه بيتجهز."

SUBJECTS = []
QUIZZES = {}
QUIZ_MTIME = [0.0]
_member_cache = {}
_quiz_state = {}
PROGRESS = {}
REMINDERS = {}
_await = {}
ADMIN_IDS = {int(x) for x in (os.environ.get("ADMIN_IDS") or "").replace(" ", "").split(",")
             if x.isdigit()}


# ---------------------------------------------------------------- data loading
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


def load_quizzes():
    global QUIZZES
    try:
        mtime = os.path.getmtime(QUIZ_PATH)
        if mtime == QUIZ_MTIME[0]:
            return
        with open(QUIZ_PATH, encoding="utf-8") as fh:
            QUIZZES = json.load(fh)
        QUIZ_MTIME[0] = mtime
        total = sum(len(v) for v in QUIZZES.values() if isinstance(v, list))
        print("quizzes loaded: %d lessons, %d questions" % (len(QUIZZES), total), flush=True)
    except Exception as exc:
        print("quiz load failed: %s" % type(exc).__name__, flush=True)


def load_progress():
    global PROGRESS
    try:
        os.makedirs(DATA_DIR, exist_ok=True)
        with open(PROGRESS_PATH, encoding="utf-8") as fh:
            PROGRESS = json.load(fh)
        print("progress loaded: %d users" % len(PROGRESS), flush=True)
    except Exception:
        PROGRESS = {}
        print("progress: starting empty", flush=True)


def save_progress():
    try:
        os.makedirs(DATA_DIR, exist_ok=True)
        tmp = PROGRESS_PATH + ".tmp"
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump(PROGRESS, fh, ensure_ascii=False)
        os.replace(tmp, PROGRESS_PATH)
    except Exception as exc:
        print("progress save failed: %s" % type(exc).__name__, flush=True)


def user_record(user_id):
    key = str(user_id)
    record = PROGRESS.get(key)
    if not isinstance(record, dict):
        record = {"lessons": {}}
        PROGRESS[key] = record
    record.setdefault("lessons", {})
    return record


def record_result(user_id, subject, lesson, score, total):
    record = user_record(user_id)
    entry = record["lessons"].get(lesson["id"]) or {}
    best = max(int(entry.get("best", 0)), score)
    record["lessons"][lesson["id"]] = {
        "best": best,
        "total": total,
        "title": lesson.get("title", ""),
        "subject": subject.get("id", ""),
        "done": best >= math.ceil(total * PASS_RATIO),
        "ts": int(time.time()),
    }
    record["updated"] = int(time.time())
    save_progress()


def progress_text(user_id):
    record = user_record(user_id)
    lessons_done = record.get("lessons", {})
    lines = ["📊 تقدمك:"]
    any_row = False
    for subject in SUBJECTS:
        lessons = subject.get("lessons") or []
        if not lessons:
            continue
        done = sum(1 for lesson in lessons
                   if (lessons_done.get(lesson["id"]) or {}).get("done"))
        pct = int(round(done * 100.0 / len(lessons)))
        name = subject.get("name", "")
        if subject.get("emoji"):
            name = subject["emoji"] + " " + name
        lines.append("%s: %d من %d (%d%%)" % (name, done, len(lessons), pct))
        any_row = True
    if not any_row:
        return "مفيش مواد متاحة لحد دلوقتي."
    best_rows = []
    for lesson_id, entry in sorted(lessons_done.items()):
        if entry.get("best"):
            best_rows.append("%s — %d/%d" % (entry.get("title") or lesson_id,
                                             entry["best"], entry.get("total") or 10))
    if best_rows:
        lines.append("")
        lines.append("آخر نتايجك:")
        lines.extend(best_rows[-5:])
    else:
        lines.append("")
        lines.append("لسه مخلصتش أي امتحان. ابدأ من أي درس 📝")
    return "\n".join(lines)


# ---------------------------------------------------------------------- api io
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


# ------------------------------------------------------------------ membership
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


# -------------------------------------------------------------------- keyboards
def find_lesson(lesson_id):
    for subject in SUBJECTS:
        for index, lesson in enumerate(subject.get("lessons") or []):
            if lesson.get("id") == lesson_id:
                return subject, index, lesson
    return None


def admin_notify(chat_id, user_id, text, msg):
    if user_id not in ADMIN_IDS:
        send(chat_id, "الأمر ده لصاحب القناة بس.", reply_to=msg.get("message_id"))
        return
    parts = text.split(None, 1)
    if len(parts) < 2:
        send(chat_id, "اكتب: /notify <كود الدرس>\nمثال: /notify feqh-01",
             reply_to=msg.get("message_id"))
        return
    found = find_lesson(parts[1].strip())
    if not found:
        send(chat_id, "مفيش درس بالكود ده.", reply_to=msg.get("message_id"))
        return
    subject, index, lesson = found
    video = (lesson.get("video") or "").strip()
    if not video:
        send(chat_id, "الدرس ده مفيهوش لينك فيديو لسه. لازم يتحط في content.json الأول.",
             reply_to=msg.get("message_id"))
        return
    body = "🎬 نزل فيديو جديد\n\n" + lesson.get("title", "") + "\n" + video
    keyboard = {"inline_keyboard": [[
        {"text": "📚 افتح الدرس", "callback_data": "l:%s:%d" % (subject["id"], index)}]]}
    sent = failed = 0
    for uid in list(PROGRESS.keys()):
        try:
            if send(int(uid), body, keyboard):
                sent += 1
            else:
                failed += 1
        except Exception:
            failed += 1
    print("notify %s: sent=%d failed=%d" % (lesson.get("id"), sent, failed), flush=True)
    send(chat_id, "تم إرسال إشعار الفيديو لـ %d مستخدم (فشل %d)." % (sent, failed),
         reply_to=msg.get("message_id"))


def find_subject(subject_id):
    for subject in SUBJECTS:
        if subject.get("id") == subject_id:
            return subject
    return None


def subjects_keyboard():
    rows = []
    for subject in SUBJECTS:
        label = subject.get("name", "")
        if subject.get("emoji"):
            label = subject["emoji"] + " " + label
        rows.append([{"text": label, "callback_data": "s:" + subject["id"]}])
    rows.append([{"text": "🔎 بحث", "callback_data": "search"},
                 {"text": "📊 تقدمي", "callback_data": "prog"}])
    rows.append([{"text": "⏰ تذكير يومي", "callback_data": "rem"},
                 {"text": "📣 شارك القناة", "url": SHARE_URL}])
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
    load_quizzes()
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
    index = None
    for position, item in enumerate(subject.get("lessons") or []):
        if item.get("id") == lesson.get("id"):
            index = position
            break
    if QUIZZES.get(lesson.get("id")):
        if index is not None:
            buttons.append([{"text": "📝 امتحان سريع (١٠ أسئلة)",
                             "callback_data": "q:%s:%d" % (subject["id"], index)}])
    else:
        lines.append("")
        lines.append(NO_QUIZ)
    if index is not None:
        buttons.append([{"text": "🔙 الدروس", "callback_data": "s:" + subject["id"]}])
    return "\n".join(lines), {"inline_keyboard": buttons}


# ------------------------------------------------------------------------ quiz
def quiz_start(chat_id, user_id, subject, index):
    load_quizzes()
    lessons = subject.get("lessons") or []
    if index < 0 or index >= len(lessons):
        send(chat_id, NO_LESSON)
        return
    lesson = lessons[index]
    questions = QUIZZES.get(lesson.get("id")) or []
    if not questions:
        send(chat_id, NO_QUIZ)
        return
    _quiz_state[user_id] = {
        "subject": subject["id"],
        "lesson": lesson["id"],
        "title": lesson.get("title", ""),
        "questions": questions,
        "i": 0,
        "score": 0,
        "chat": chat_id,
    }
    send(chat_id, "📝 امتحان: %s\n%d أسئلة، والتصحيح فوري بعد كل سؤال."
         % (lesson.get("title", ""), len(questions)))
    send_question(chat_id, user_id)


def send_question(chat_id, user_id):
    state = _quiz_state.get(user_id)
    if not state:
        return
    index = state["i"]
    questions = state["questions"]
    if index >= len(questions):
        finish_quiz(chat_id, user_id)
        return
    question = questions[index]
    lines = ["سؤال %d من %d" % (index + 1, len(questions)), "", question.get("q", "")]
    keyboard = []
    for position, option in enumerate(question.get("o") or []):
        keyboard.append([{"text": option, "callback_data": "a:%d" % position}])
    send(chat_id, "\n".join(lines), {"inline_keyboard": keyboard})


def answer_question(cb, chat_id, message_id, user_id, choice):
    state = _quiz_state.get(user_id)
    if not state:
        answer_cb(cb.get("id"), "ابدأ الامتحان من الدرس من جديد")
        return
    questions = state["questions"]
    index = state["i"]
    if index >= len(questions):
        answer_cb(cb.get("id"))
        return
    question = questions[index]
    correct = int(question.get("a", 0))
    options = question.get("o") or []
    if choice == correct:
        state["score"] += 1
        answer_cb(cb.get("id"), "✅ إجابة صحيحة")
    else:
        right = options[correct] if correct < len(options) else ""
        answer_cb(cb.get("id"), "❌ الصح: " + right)
    # close the answered question so the buttons can't be pressed twice
    edit(chat_id, message_id,
         "سؤال %d من %d — %s\n\nإجابتك: %s"
         % (index + 1, len(questions), question.get("q", ""),
            options[choice] if choice < len(options) else ""))
    state["i"] = index + 1
    send_question(chat_id, user_id)


def finish_quiz(chat_id, user_id):
    state = _quiz_state.pop(user_id, None)
    if not state:
        return
    subject = find_subject(state["subject"])
    lessons = (subject or {}).get("lessons") or []
    lesson = next((item for item in lessons if item.get("id") == state["lesson"]), None)
    total = len(state["questions"])
    score = state["score"]
    if subject and lesson:
        record_result(user_id, subject, lesson, score, total)
    passed = score >= math.ceil(total * PASS_RATIO)
    lines = [
        "خلصت الامتحان 🎉",
        "",
        "نتيجتك: %d من %d" % (score, total),
        ("عديت ✅ الدرس اتحسب في تقدمك." if passed
         else "لسه محتاج %d صح عشان الدرس يتحسب. راجع الملزمة وجرب تاني."
         % math.ceil(total * PASS_RATIO)),
    ]
    keyboard = {"inline_keyboard": []}
    if subject and lesson:
        index = lessons.index(lesson)
        keyboard["inline_keyboard"].append(
            [{"text": "🔁 أعد الامتحان", "callback_data": "q:%s:%d" % (subject["id"], index)}])
        keyboard["inline_keyboard"].append(
            [{"text": "🔙 الدروس", "callback_data": "s:" + subject["id"]}])
    keyboard["inline_keyboard"].append([{"text": "📊 تقدمي", "callback_data": "prog"}])
    send(chat_id, "\n".join(lines), keyboard)


# ----------------------------------------------------------------------- menus
# ------------------------------------------------------------------- reminders
def load_reminders():
    global REMINDERS
    try:
        os.makedirs(DATA_DIR, exist_ok=True)
        with open(REMINDERS_PATH, encoding="utf-8") as fh:
            REMINDERS = json.load(fh)
        print("reminders loaded: %d" % len(REMINDERS), flush=True)
    except Exception:
        REMINDERS = {}
        print("reminders: starting empty", flush=True)


def save_reminders():
    try:
        os.makedirs(DATA_DIR, exist_ok=True)
        tmp = REMINDERS_PATH + ".tmp"
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump(REMINDERS, fh, ensure_ascii=False)
        os.replace(tmp, REMINDERS_PATH)
    except Exception as exc:
        print("reminders save failed: %s" % type(exc).__name__, flush=True)


def reminder_label(rem):
    subject = find_subject(rem.get("subject", ""))
    name = (subject or {}).get("name", rem.get("subject", ""))
    if subject and subject.get("emoji"):
        name = subject["emoji"] + " " + name
    return name


def reminder_keyboard():
    rows = []
    for subject in SUBJECTS:
        label = subject.get("name", "")
        if subject.get("emoji"):
            label = subject["emoji"] + " " + label
        rows.append([{"text": label, "callback_data": "rsub:" + subject["id"]}])
    rows.append([{"text": "❌ إلغاء التذكير", "callback_data": "rstop"}])
    rows.append([{"text": "🔙 المواد", "callback_data": "home"}])
    return {"inline_keyboard": rows}


def hours_keyboard(subject_id):
    rows, row = [], []
    for hour in range(14, 24):
        row.append({"text": "%02d:00" % hour,
                    "callback_data": "rhour:%s:%d" % (subject_id, hour)})
        if len(row) == 4:
            rows.append(row)
            row = []
    if row:
        rows.append(row)
    rows.append([{"text": "🔙 المواد", "callback_data": "home"}])
    return {"inline_keyboard": rows}


def reminder_loop():
    while True:
        try:
            now = datetime.datetime.now(TZ)
            today = now.strftime("%Y-%m-%d")
            for uid, rem in list(REMINDERS.items()):
                if rem.get("hour") != now.hour or rem.get("last") == today:
                    continue
                subject = find_subject(rem.get("subject", ""))
                keyboard = None
                if subject:
                    keyboard = {"inline_keyboard": [[
                        {"text": "📚 افتح " + subject.get("name", ""),
                         "callback_data": "s:" + subject["id"]}]]}
                send(int(uid), "⏰ تذكير مذاكرة\n\nوقت مراجعة " + reminder_label(rem)
                     + " النهاردة. ابدأ بدرس واحد بس 💪", keyboard)
                rem["last"] = today
                save_reminders()
                print("reminder sent to %s" % uid, flush=True)
        except Exception as exc:
            print("reminder loop error: %s" % type(exc).__name__, flush=True)
        time.sleep(45)


# ---------------------------------------------------------------------- search
_TASHKEEL = re.compile(r"[\u0617-\u061A\u064B-\u0652\u0670\u0640]")


def norm(text):
    text = _TASHKEEL.sub("", text or "")
    for a, b in (("أ", "ا"), ("إ", "ا"), ("آ", "ا"), ("ى", "ي"), ("ة", "ه"),
                 ("ؤ", "و"), ("ئ", "ي")):
        text = text.replace(a, b)
    return " ".join(text.split()).strip()


def search_lessons(query):
    q = norm(query)
    if len(q) < 2:
        return []
    hits = []
    for subject in SUBJECTS:
        for index, lesson in enumerate(subject.get("lessons") or []):
            hay = norm("%s %s %s" % (lesson.get("title", ""), lesson.get("section", ""),
                                     subject.get("name", "")))
            if q in hay:
                hits.append((subject, index, lesson))
    return hits[:12]


def do_search(chat_id, message_id, query):
    hits = search_lessons(query)
    if not hits:
        text = ("مفيش نتايج لـ «%s».\nجرب كلمة تانية زي: وضوء، تيمم، أذان، جمعة، جنائز."
                % query)
        if message_id:
            edit(chat_id, message_id, text, back_keyboard())
        else:
            send(chat_id, text, back_keyboard())
        return
    rows = []
    for subject, index, lesson in hits:
        rows.append([{"text": lesson.get("title", ""),
                      "callback_data": "l:%s:%d" % (subject["id"], index)}])
    rows.append([{"text": "🔙 المواد", "callback_data": "home"}])
    text = "نتايج البحث عن «%s» — %d درس:" % (query, len(hits))
    keyboard = {"inline_keyboard": rows}
    if message_id:
        edit(chat_id, message_id, text, keyboard)
    else:
        send(chat_id, text, keyboard)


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
    member, error = check_membership(user_id)
    if error:
        answer_cb(cb.get("id"))
        show_gate_error(chat_id, message_id)
        return
    if not member:
        answer_cb(cb.get("id"))
        show_gate(chat_id, message_id)
        return
    if data != "search":
        _await.pop(user_id, None)
    if data.startswith("a:"):
        try:
            choice = int(data[2:])
        except ValueError:
            answer_cb(cb.get("id"))
            return
        answer_question(cb, chat_id, message_id, user_id, choice)
        return
    answer_cb(cb.get("id"))
    if data in ("home", "b:home", ""):
        render_menu(chat_id, message_id)
        return
    if data == "prog":
        edit(chat_id, message_id, progress_text(user_id), back_keyboard())
        return
    if data == "search":
        _await[user_id] = time.time()
        edit(chat_id, message_id, "🔎 اكتب كلمة أو اسم درس وأنا أدور لك.", back_keyboard())
        return
    if data == "rem":
        current = REMINDERS.get(str(user_id))
        extra = ""
        if current:
            extra = "\n\nتذكيرك الحالي: %s الساعة %02d:00" % (
                reminder_label(current), int(current.get("hour", 0)))
        edit(chat_id, message_id,
             "⏰ اختار المادة اللي تحب تتفكر بيها كل يوم:" + extra, reminder_keyboard())
        return
    if data.startswith("rsub:"):
        subject = find_subject(data[5:])
        if not subject:
            render_menu(chat_id, message_id)
            return
        edit(chat_id, message_id, "⏰ اختار وقت التذكير كل يوم (بتوقيت القاهرة):",
             hours_keyboard(subject["id"]))
        return
    if data.startswith("rhour:"):
        parts = data.split(":")
        subject = find_subject(parts[1]) if len(parts) > 2 else None
        if not subject:
            render_menu(chat_id, message_id)
            return
        try:
            hour = int(parts[2])
        except ValueError:
            render_menu(chat_id, message_id)
            return
        REMINDERS[str(user_id)] = {"subject": subject["id"], "hour": hour,
                                   "last": "", "ts": int(time.time())}
        save_reminders()
        edit(chat_id, message_id,
             "⏰ تمام. هفكرك كل يوم الساعة %02d:00 بـ%s.\n\nتقدر تلغيه من «⏰ تذكير يومي» في أي وقت."
             % (hour, subject.get("name", "")), back_keyboard())
        return
    if data == "rstop":
        if REMINDERS.pop(str(user_id), None):
            save_reminders()
            edit(chat_id, message_id, "تم إلغاء التذكير اليومي ✅", back_keyboard())
        else:
            edit(chat_id, message_id, "مفيش تذكير محفوظ أصلاً.", back_keyboard())
        return
    if data.startswith("q:"):
        parts = data.split(":")
        subject = find_subject(parts[1]) if len(parts) > 2 else None
        if not subject:
            render_menu(chat_id, message_id)
            return
        try:
            index = int(parts[2])
        except ValueError:
            send(chat_id, NO_LESSON)
            return
        quiz_start(chat_id, user_id, subject, index)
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
        print("cmd %s from user %s" % (command, user_id), flush=True)
        open_menu(chat_id, user_id, reply_to=msg.get("message_id"))
        return
    if command in ("/notify", "/broadcast"):
        admin_notify(chat_id, user_id, text, msg)
        return
    member, error = check_membership(user_id)
    if error:
        show_gate_error(chat_id, reply_to=msg.get("message_id"))
        return
    if not member:
        show_gate(chat_id, reply_to=msg.get("message_id"))
        return
    record = user_record(user_id)
    if not record.get("seen"):
        record["seen"] = int(time.time())
        save_progress()
    awaiting = _await.get(user_id)
    if awaiting and time.time() - awaiting < 600:
        do_search(chat_id, None, text)
        return
    _await.pop(user_id, None)
    if command in ("/search", "/find"):
        _await[user_id] = time.time()
        send(chat_id, "🔎 اكتب كلمة أو اسم درس وأنا أدور لك.",
             back_keyboard(), reply_to=msg.get("message_id"))
        return
    if command in ("/reminder", "/remind"):
        current = REMINDERS.get(str(user_id))
        extra = ""
        if current:
            extra = "\n\nتذكيرك الحالي: %s الساعة %02d:00" % (
                reminder_label(current), int(current.get("hour", 0)))
        send(chat_id, "⏰ اختار المادة اللي تحب تتفكر بيها كل يوم:" + extra,
             reminder_keyboard(), reply_to=msg.get("message_id"))
        return
    if command == "/progress":
        send(chat_id, progress_text(user_id), back_keyboard(), reply_to=msg.get("message_id"))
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
    load_quizzes()
    load_progress()
    load_reminders()
    threading.Thread(target=reminder_loop, daemon=True).start()
    print("reminder thread started", flush=True)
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
