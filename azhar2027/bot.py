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
import random
import re
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET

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
TYPES_PATH = os.path.join(HERE, "types.json")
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
    "📚 المكتبة: كل مواد الترم — ملازم PDF وفيديوهات شرح.\n"
    "📝 دروس الفقه: ملزمة + فيديو + امتحان سريع.\n\n"
    "اختار من القايمة تحت 👇"
)

CONFIRM = (
    "وصلتنا رسالتك ✅\n"
    "هنراجعها ونرد عليك في أقرب وقت.\n\n"
    "وللمراجعات: /start"
)

EMPTY_SUBJECT = "محتوى المادة دي لسه بيتجهز، جرب تاني بعد شوية."
NO_LESSON = "الدرس ده لسه مش جاهز، جرب تاني بعد شوية."
NO_QUIZ = "امتحان الدرس ده لسه بيتجهز."

CONTENT = {}
SUBJECTS = []
QUIZZES = {}
QUIZ_MTIME = [0.0]
TYPES = {}
TYPES_MTIME = [0.0]
_member_cache = {}
_quiz_state = {}
SB_URL = (os.environ.get("SB_URL") or "https://dinlporwlqeoyvllhapo.supabase.co").rstrip("/")
SB_KEY = os.environ.get("SB_SERVICE") or ""
DB_MODE = bool(SB_KEY)

PROGRESS = {}
REMINDERS = {}
_await = {}
ADMIN_IDS = {int(x) for x in (os.environ.get("ADMIN_IDS") or "").replace(" ", "").split(",")
             if x.isdigit()}

GOO = {
    "telegram": "https://t.me/Gx_o5",
    "whatsapp": "https://wa.me/201144864084",
    "facebook": "https://www.facebook.com/profile.php?id=61597513671526",
    "hub": "https://goo-hub.surge.sh",
    "channel": CHANNEL_URL,
    "bot": "https://t.me/AzharGoo2027Bot",
}
LINKS = [
    ("👤 تليجرام — المصري Goo", GOO["telegram"]),
    ("💬 واتساب", GOO["whatsapp"]),
    ("📘 فيسبوك — Yosef Eslam", GOO["facebook"]),
    ("🌐 GOO Hub", GOO["hub"]),
    ("📣 قناة المراجعات", GOO["channel"]),
    ("🤖 البوت", GOO["bot"]),
]
YOUTUBE_HANDLE = "ElMasryGoo"
ASSETS = os.path.join(HERE, "assets")
RSS_PATH = os.path.join(DATA_DIR, "youtube.json")
FILE_IDS_PATH = os.path.join(DATA_DIR, "fileids.json")
VIDEOS_PATH = os.path.join(DATA_DIR, "videos.json")
FILE_IDS = {}
VIDEO_MAP = {}
VIDEO_LIB_PATH = os.path.join(HERE, "videos_map.json")
VIDEO_LIB = {}
VIDEO_EXTRA = []
FOOTER = "📣 t.me/AzharGoo2027  •  🌐 goo-hub.surge.sh"
POINTS_MIN = 6
FEATURES = (
    "المميزات مستنياك 👇\n"
    "📚 ملزمة كل درس PDF + فيديو شرح\n"
    "📝 امتحان بعد كل درس، وشرح «ليه؟» لكل سؤال من الملزمة\n"
    "🎴 فلاش كاردز ونوتة أخطاء ومفضلة\n"
    "🗓️ خطة أسبوع على نتايجك + تذكير مذاكرة يومي\n"
    "📊 تقدمك ونقاطك وستريك ولوحة شرف\n"
    "🔎 بحث سريع + ✍️ بلّغ عن أي خطأ"
)
BADGES = {
    "first_exam": "🎖️ أول امتحان",
    "ten_lessons": "📚 ١٠ دروس",
    "streak7": "🔥 ستريك ٧ أيام",
    "invite3": "🤝 دعوة ٣ أصحاب",
    "week_top": "🏁 بطل الأسبوع",
}
_ask_name = {}
_cards = {}
_redo = {}
_fb = {}
_note_await = {}
_date_await = {}
_memo_await = {}
_memo_subject = {}


# ---------------------------------------------------------------- data loading
def load_content():
    global SUBJECTS, CONTENT
    try:
        with open(CONTENT_PATH, encoding="utf-8") as fh:
            data = json.load(fh)
        CONTENT = data if isinstance(data, dict) else {}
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
        with_why = sum(1 for v in QUIZZES.values() if isinstance(v, list)
                       for x in v if (x.get("why") or "").strip())
        print("quizzes loaded: %d lessons, %d questions, %d with why"
              % (len(QUIZZES), total, with_why), flush=True)
    except Exception as exc:
        print("quiz load failed: %s" % type(exc).__name__, flush=True)


def load_types():
    global TYPES
    try:
        mtime = os.path.getmtime(TYPES_PATH)
        if mtime == TYPES_MTIME[0]:
            return
        with open(TYPES_PATH, encoding="utf-8") as fh:
            TYPES = json.load(fh)
        TYPES_MTIME[0] = mtime
        tf = sum(len(v.get("tf") or []) for v in TYPES.values())
        fl = sum(len(v.get("fill") or []) for v in TYPES.values())
        mt = sum(len(v.get("match") or []) for v in TYPES.values())
        print("types loaded: %d lessons, %d tf, %d fill, %d match sets"
              % (len(TYPES), tf, fl, mt), flush=True)
    except Exception as exc:
        print("types load failed: %s" % type(exc).__name__, flush=True)


def typed_pool(subject, kind):
    """اسئلة صح/غلط او اكمل المكتوبة من نص الملزمة، مرتبة (الدرس، السؤال)."""
    pool = []
    for lesson in (subject or {}).get("lessons") or []:
        lid = lesson.get("id") or ""
        for item in (TYPES.get(lid) or {}).get(kind) or []:
            if not isinstance(item, list) or len(item) < 2:
                continue
            pool.append((lid, item))
    return pool


def sb_request(method, path, body=None, prefer=None):
    if not DB_MODE:
        return None
    url = SB_URL + "/rest/v1/" + path
    data = None
    headers = {"apikey": SB_KEY, "Authorization": "Bearer " + SB_KEY,
               "Content-Type": "application/json"}
    if prefer:
        headers["Prefer"] = prefer
    if body is not None:
        data = json.dumps(body, ensure_ascii=False).encode("utf-8")
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            raw = resp.read().decode("utf-8")
            return json.loads(raw) if raw.strip() else []
    except Exception as exc:
        detail = ""
        try:
            detail = exc.read().decode("utf-8")[:200]
        except Exception:
            detail = str(exc)[:200]
        print("db %s %s failed: %s" % (method, path.split("?")[0], detail), flush=True)
        return None


def db_row(user_id, record):
    data = {k: v for k, v in record.items() if k != "lessons"}
    return {"user_id": int(user_id),
            "name": record.get("name") or "",
            "name_set": bool(record.get("name_set")),
            "seen": int(record.get("seen") or 0) or None,
            "invited_by": int(record.get("invited_by") or 0) or None,
            "invited": int(record.get("invited") or 0),
            "points": int(record.get("points") or 0),
            "streak": int(record.get("streak") or 0),
            "last_day": record.get("last_day") or None,
            "flags": {"errors": record.get("errors") or []},
            "data": data}


def db_load():
    rows = sb_request("GET", "azhar_users?select=*&limit=5000")
    if rows is None:
        return None
    lessons = sb_request("GET", "azhar_progress?select=user_id,done&limit=5000") or []
    done = {str(r.get("user_id")): (r.get("done") or {}) for r in lessons}
    out = {}
    for row in rows:
        key = str(row.get("user_id"))
        record = row.get("data") if isinstance(row.get("data"), dict) else {}
        record = dict(record)
        record["lessons"] = done.get(key) or {}
        record["name"] = row.get("name") or record.get("name") or ""
        record["name_set"] = bool(row.get("name_set") or record.get("name_set"))
        record["seen"] = row.get("seen") or record.get("seen") or 0
        record["invited"] = int(row.get("invited") or record.get("invited") or 0)
        record["points"] = int(row.get("points") or record.get("points") or 0)
        record["streak"] = int(row.get("streak") or record.get("streak") or 0)
        record["last_day"] = row.get("last_day") or record.get("last_day")
        record["errors"] = ((row.get("flags") or {}).get("errors")
                            or record.get("errors") or [])
        if row.get("invited_by"):
            record["invited_by"] = row["invited_by"]
        out[key] = record
    print("db: loaded %d users, %d progress rows" % (len(out), len(lessons)), flush=True)
    return out


def load_progress():
    global PROGRESS, DB_MODE
    if DB_MODE:
        loaded = db_load()
        if loaded is not None:
            PROGRESS = loaded
            print("progress loaded from db: %d users" % len(PROGRESS), flush=True)
            return
        # مفيش جداول على السيرفر: نكمل بالملف بدل ما كل حفظ يفشل
        DB_MODE = False
        print("db: load failed, file mode from now on", flush=True)
    try:
        os.makedirs(DATA_DIR, exist_ok=True)
        with open(PROGRESS_PATH, encoding="utf-8") as fh:
            PROGRESS = json.load(fh)
        print("progress loaded: %d users" % len(PROGRESS), flush=True)
    except Exception:
        PROGRESS = {}
        print("progress: starting empty", flush=True)


def save_progress(full=False):
    if not full:
        _SAVE_EVENT.set()
        return
    if DB_MODE:
        users, progress = [], []
        for key, record in PROGRESS.items():
            if not isinstance(record, dict):
                continue
            try:
                users.append(db_row(key, record))
            except Exception:
                continue
            progress.append({"user_id": int(key), "done": record.get("lessons") or {}})
        if users:
            ok_users = sb_request("POST", "azhar_users", users,
                                  "resolution=merge-duplicates,return=minimal")
            ok_prog = sb_request("POST", "azhar_progress", progress,
                                 "resolution=merge-duplicates,return=minimal")
            if ok_users is not None and ok_prog is not None:
                print("db: upserted %d users + %d progress rows" % (len(users), len(progress)),
                      flush=True)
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
    mark_dirty(user_id)
    return record


def touch_streak(record):
    today = datetime.datetime.now(TZ).date()
    last = record.get("last_day")
    streak = int(record.get("streak") or 0)
    if last == today.isoformat():
        pass
    elif last:
        try:
            prev = datetime.date.fromisoformat(str(last))
        except Exception:
            prev = None
        gap = (today - prev).days if prev else 99
        if gap == 1:
            streak += 1
        elif 1 < gap <= 3 and freeze_count(record) > 0:
            record["freeze"] = freeze_count(record) - 1
            streak += 1
        else:
            streak = 1
    else:
        streak = 1
    record["last_day"] = today.isoformat()
    record["streak"] = streak
    record["best_streak"] = max(int(record.get("best_streak") or 0), streak)
    return streak


def remember_name(user_id, frm):
    if not isinstance(frm, dict):
        return
    name = (frm.get("first_name") or "").strip()
    if not name:
        return
    record = user_record(user_id)
    if not record.get("name_set") and record.get("name") != name:
        record["name"] = name
        save_progress()


def leaderboard_text(user_id):
    rows = []
    for uid, rec in PROGRESS.items():
        if not isinstance(rec, dict):
            continue
        points = int(rec.get("points") or 0)
        if points <= 0:
            continue
        rows.append((points, int(rec.get("streak") or 0), rec.get("name") or "طالب"))
    rows.sort(key=lambda r: (-r[0], -r[1]))
    key = week_key()
    week_rows = []
    for uid, rec in PROGRESS.items():
        if not isinstance(rec, dict):
            continue
        weekly = rec.get("weekly") or {}
        if weekly.get("key") == key and int(weekly.get("points") or 0) > 0:
            week_rows.append((int(weekly["points"]), rec.get("name") or "طالب"))
    week_rows.sort(reverse=True)
    if not rows:
        return "🏆 لوحة الشرف\n\nفاضية لحد دلوقتي. أول امتحان بـ٦ صح أو أكتر يحطك فيها."
    medals = ["🥇", "🥈", "🥉"]
    lines = ["🏆 لوحة الشرف — أعلى ١٠", ""]
    for i, (points, streak, name) in enumerate(rows[:10]):
        rank = medals[i] if i < 3 else "%d." % (i + 1)
        tail = (" • 🔥 %d" % streak) if streak else ""
        lines.append("%s %s — %d نقطة%s" % (rank, name, points, tail))
    if week_rows:
        lines += ["", "🏁 مسابقة الأسبوع (%s):" % key]
        medals = ["🥇", "🥈", "🥉"]
        for i, (points, name) in enumerate(week_rows[:5]):
            lines.append("%s %s — %d" % (medals[i] if i < 3 else "%d." % (i + 1), name, points))
    me = PROGRESS.get(str(user_id)) or {}
    mine = int(me.get("points") or 0)
    if mine:
        weekly = me.get("weekly") or {}
        lines += ["", "نقطك: %d • ستريكك: 🔥 %d يوم" % (mine, int(me.get("streak") or 0))]
        if weekly.get("key") == key:
            lines.append("نقط الأسبوع: %d" % int(weekly.get("points") or 0))
    return "\n".join(lines)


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
    if score >= POINTS_MIN:
        record["points"] = int(record.get("points") or 0) + score
        add_weekly_points(record, score)
    gained = 6 + int(score)
    add_xp(record, gained, subject.get("id"))
    bump_day(record, xp=gained, quizzes=1)
    history = record.get("history") or []
    history.append({"t": int(time.time()), "title": lesson.get("title", ""),
                    "score": score, "total": total})
    record["history"] = history[-12:]
    record["last"] = int(time.time())
    touch_streak(record)
    record["updated"] = int(time.time())
    save_progress()


def dict_menu():
    """فهرس قاموس المصطلحات: كل درس فيه مصطلحات وتعريفات."""
    rows = []
    for subject in SUBJECTS:
        for index, lesson in enumerate(subject.get("lessons") or []):
            pairs = sum(len(block) for block in
                        ((TYPES.get(lesson.get("id")) or {}).get("match") or []))
            if pairs:
                rows.append([{"text": "%s (%d مصطلح)" % (lesson.get("title", ""), pairs),
                              "callback_data": "dict:%s:%d" % (subject["id"], index)}])
    rows.append([{"text": "🏠 الرئيسية", "callback_data": "home"}])
    return ("📖 قاموس المصطلحات\nاختار الدرس اللي عايز تشوف مصطلحاته وتعريفاتها:",
            {"inline_keyboard": rows})


def videos_menu():
    """كل الدروس اللي ليها فيديو شرح، بالترتيب."""
    rows, lines = [], ["🎬 فيديوهات الشرح", ""]
    for subject in SUBJECTS:
        for lesson in subject.get("lessons") or []:
            url = lesson_video(lesson)
            if not url:
                continue
            title = (lesson.get("title") or "").strip()
            short = title if len(title) <= 34 else title[:34].rsplit(" ", 1)[0] + "…"
            rows.append([{"text": "▶️ " + short, "url": url}])
            duration = (lesson_video_entry(lesson).get("duration") or "").strip()
            lines.append("• " + title + ((" (" + duration + ")") if duration else ""))
    if not rows:
        return ("🎬 فيديوهات الشرح\n\nلسه مفيش فيديو مربوط بدروس. "
                "أول ما ينزل فيديو على القناة هيتضاف هنا لوحده.",
                {"inline_keyboard": [[{"text": "🏠 الرئيسية", "callback_data": "home"}]]})
    lines.append("")
    for item in VIDEO_EXTRA:
        title = (item.get("title") or "").strip()
        duration = (item.get("duration") or "").strip()
        short = title if len(title) <= 34 else title[:34].rsplit(" ", 1)[0] + "…"
        rows.append([{"text": "▶️ " + short + ((" — " + duration) if duration else ""),
                     "url": item["url"]}])
        lines.append("• " + title + ((" (" + duration + ")") if duration else ""))
    lines += ["", "دوس على أي فيديو يتشغّل على طول."]
    rows.append([{"text": "🏠 الرئيسية", "callback_data": "home"}])
    return "\n".join(lines), {"inline_keyboard": rows}


def dict_text(subject, lesson):
    blocks = (TYPES.get(lesson.get("id")) or {}).get("match") or []
    lines = ["📖 مصطلحات: %s" % lesson.get("title", ""), ""]
    count = 0
    for pairs in blocks:
        for term, definition in pairs:
            count += 1
            lines.append("%d) %s" % (count, term))
            lines.append("   %s" % definition)
    lines.append("")
    lines.append("تقدر تجرب توصيلها بنفسك من 🧪 اختبرني في الدرس ده.")
    return "\n".join(lines)


MEMORY_STEPS = [3, 7, 14, 30]


def memory_state(record):
    mem = record.get("memorized")
    if not isinstance(mem, dict):
        mem = {}
        record["memorized"] = mem
    return mem


def mark_memorized(user_id, subject, lesson):
    """يسجل إن الطالب حفظ الدرس، ويحدد ميعاد المراجعة الجاي."""
    record = user_record(user_id)
    mem = memory_state(record)
    lesson_id = lesson.get("id") or ""
    now = int(time.time())
    entry = mem.get(lesson_id) or {}
    stage = 0 if not entry else min(int(entry.get("stage") or 0) + 1,
                                    len(MEMORY_STEPS) - 1)
    days = MEMORY_STEPS[stage]
    mem[lesson_id] = {
        "stage": stage,
        "ts": now,
        "next": now + days * 86400,
        "title": lesson.get("title", ""),
        "subject": (subject or {}).get("id", ""),
    }
    record["updated"] = now
    save_progress()
    return days, bool(entry)


def memory_rows(user_id, due_only=True):
    record = user_record(user_id)
    mem = memory_state(record)
    now = int(time.time())
    rows = []
    for lesson_id, entry in mem.items():
        if not isinstance(entry, dict):
            continue
        if due_only and int(entry.get("next") or 0) > now:
            continue
        rows.append((int(entry.get("next") or 0), lesson_id, entry))
    rows.sort()
    return rows


def _ar_days(count):
    digits = "٠١٢٣٤٥٦٧٨٩"
    number = "".join(digits[int(ch)] for ch in str(int(count)))
    if int(count) == 1:
        return "يوم واحد"
    if int(count) == 2:
        return "يومين"
    if 3 <= int(count) <= 10:
        return number + " أيام"
    return number + " يومًا"


def _days_left(ts):
    left = int(ts) - int(time.time())
    if left <= 0:
        return 0
    return int(math.ceil(left / 86400.0))


def _lesson_index(entry, lesson_id):
    subject = find_subject(entry.get("subject") or "")
    lessons = (subject or {}).get("lessons") or []
    index = next((i for i, item in enumerate(lessons)
                  if item.get("id") == lesson_id), None)
    if subject is None or index is None:
        return None, None
    return subject, index


def memory_screen(user_id):
    due = memory_rows(user_id, due_only=True)
    if not due:
        upcoming = memory_rows(user_id, due_only=False)
        if not upcoming:
            return ("\U0001F501 مراجعة الحفظ\n\n"
                    "لسه مسجلتش أي درس حفظته. افتح أي درس واضغط «\u2705 حفظت الدرس ده» "
                    "وأنا هفكرك تراجعه بعد ٣ أيام، وبعدها ٧ ثم ١٤ ثم ٣٠.",
                    {"inline_keyboard": [[{"text": "\U0001F3E0 الرئيسية",
                                           "callback_data": "home"}]]})
        next_ts, lesson_id, entry = upcoming[0]
        subject, index = _lesson_index(entry, lesson_id)
        buttons = []
        if subject is not None:
            buttons.append([{"text": "\U0001F4DA افتح الدرس",
                             "callback_data": "l:%s:%d" % (subject["id"], index)}])
        buttons.append([{"text": "\U0001F3E0 الرئيسية", "callback_data": "home"}])
        return ("\U0001F501 مراجعة الحفظ\n\nمفيش حاجة مستحقة النهاردة \U0001F44C\n"
                "أقرب مراجعة: %s بعد %s." % (entry.get("title") or lesson_id,
                                             _ar_days(_days_left(next_ts))),
                {"inline_keyboard": buttons})
    lines = ["\U0001F501 مراجعة الحفظ — مستحق النهاردة:", ""]
    keyboard = []
    for next_ts, lesson_id, entry in due:
        lines.append("• %s" % (entry.get("title") or lesson_id))
        subject, index = _lesson_index(entry, lesson_id)
        if subject is not None:
            keyboard.append([
                {"text": "\U0001F4DA افتح: " + (entry.get("title") or "")[:18],
                 "callback_data": "l:%s:%d" % (subject["id"], index)},
                {"text": "\u2705 راجعته",
                 "callback_data": "mrevd:%s:%d" % (subject["id"], index)}])
    keyboard.append([{"text": "\U0001F3E0 الرئيسية", "callback_data": "home"}])
    return "\n".join(lines), {"inline_keyboard": keyboard}


def today_plan(user_id):
    """خطة النهاردة: مستحق الحفظ، وأضعف درس، والدرس الجاي، وعدّاد الامتحان."""
    lines = ["📌 خطة النهاردة", ""]
    rows = []
    step = 1
    due = memory_rows(user_id, due_only=True)
    if due:
        lines.append("%d) راجع حفظك: %d درس مستحق للمراجعة." % (step, len(due)))
        rows.append([{"text": "🔁 مراجعة الحفظ (%d)" % len(due), "callback_data": "mrev"}])
        step += 1
    weak = weak_lessons(user_id, limit=1)
    if weak:
        row = weak[0]
        subject = find_subject(row["subject"])
        lessons = (subject or {}).get("lessons") or []
        index = next((i for i, item in enumerate(lessons)
                      if item.get("id") == row["id"]), None)
        if subject is not None and index is not None:
            lines.append("%d) أضعف درس عندك: %s — %d من %d. اعمله امتحان."
                         % (step, row["title"], row["best"], row["total"]))
            rows.append([{"text": "📝 امتحن أضعف درس",
                          "callback_data": "q:%s:%d" % (subject["id"], index)}])
            step += 1
    found = next_lesson(user_id)
    if found and weak and (found[2].get("id") == weak[0]["id"]):
        found = None
    if found:
        subject, index, lesson = found
        lines.append("%d) الدرس الجاي: %s." % (step, lesson.get("title", "")))
        rows.append([{"text": "📚 افتح الدرس الجاي",
                      "callback_data": "l:%s:%d" % (subject["id"], index)}])
        next_video = lesson_video(lesson)
        if next_video:
            rows.append([{"text": "▶️ فيديو الدرس الجاي", "url": next_video}])
        step += 1
    countdown = countdown_text(user_id)
    if countdown:
        head = [line for line in countdown.splitlines() if line.strip()][:2]
        if head:
            lines.append("")
            lines.extend(head)
    if step == 1:
        lines.append("ابدأ بأول درس من 📚 المواد، وأنا هبني الخطة على نتايجك.")
        rows.append([{"text": "📚 المواد", "callback_data": "home"}])
    rows.append([{"text": "🏠 الرئيسية", "callback_data": "home"}])
    return "\n".join(lines), {"inline_keyboard": rows}


AR_DAYS = ["الاثنين", "الثلاثاء", "الأربعاء", "الخميس", "الجمعة", "السبت", "الأحد"]


def week_plan(user_id):
    """خطة ٧ أيام مبنية على نتايج الطالب نفسه: أضعف الدروس الأول وبعدها اللي لسه ماامتحنهاش."""
    record = user_record(user_id)
    done = record.get("lessons") or {}
    candidates = []
    for row in weak_lessons(user_id, limit=30):
        candidates.append((row["subject"], row["id"], row["title"], "أضعف نتيجة عندك"))
    for subject in SUBJECTS:
        for lesson in subject.get("lessons") or []:
            lid = lesson.get("id")
            if lid in done:
                continue
            candidates.append((subject["id"], lid, lesson.get("title") or lid, "لسه ماامتحنتوش"))
    plan, seen = [], set()
    for subj, lid, title, why in candidates:
        if lid in seen:
            continue
        seen.add(lid)
        plan.append((subj, lid, title, why))
    plan = plan[:7]
    today = datetime.datetime.now(TZ).date()
    lines = ["🗓️ خطة الأسبوع", ""]
    rows = []
    for i, (subj, lid, title, why) in enumerate(plan):
        day = today + datetime.timedelta(days=i)
        name = AR_DAYS[day.weekday()]
        lines.append("%s %d/%d — %s (%s)" % (name, day.day, day.month, title, why))
        subject = find_subject(subj)
        index = next((k for k, item in enumerate((subject or {}).get("lessons") or [])
                      if item.get("id") == lid), None)
        if subject is not None and index is not None:
            rows.append([{"text": "%s %d/%d — %s" % (name, day.day, day.month, title[:20]),
                          "callback_data": "l:%s:%d" % (subj, index)}])
    if not plan:
        lines.append("كل الدروس ليها نتيجة عندك 👏 راجع أضعفها من «📉 أضعف دروسك».")
        rows.append([{"text": "📉 أضعف دروسك", "callback_data": "weak"}])
    due = memory_rows(user_id, due_only=True)
    if due:
        lines.append("")
        lines.append("وفيه %d درس حفظ مستحق للمراجعة النهاردة." % len(due))
        rows.insert(0, [{"text": "🔁 مراجعة الحفظ (%d)" % len(due), "callback_data": "mrev"}])
    rows.append([{"text": "🏠 الرئيسية", "callback_data": "home"}])
    return "\n".join(lines), {"inline_keyboard": rows}


def feedback_start(chat_id, message_id, user_id):
    _fb[user_id] = time.time()
    edit(chat_id, message_id,
         "✍️ اكتب رسالتك في رد واحد: أي خطأ في سؤال أو إجابة، أو اقتراح تحبه.\n"
         "هتوصل لصاحب القناة على طول.", back_keyboard())


def weak_lessons(user_id, limit=5):
    """اقل دروس الطالب نتيجة، عشان يعرف يبدا منين."""
    record = user_record(user_id)
    rows = []
    for lesson_id, entry in (record.get("lessons") or {}).items():
        total = int(entry.get("total") or 0)
        best = int(entry.get("best") or 0)
        if total and best < total:
            rows.append({
                "pct": best * 100.0 / total,
                "best": best,
                "total": total,
                "title": entry.get("title") or lesson_id,
                "subject": entry.get("subject") or "",
                "id": lesson_id,
            })
    rows.sort(key=lambda row: (row["pct"], row["best"]))
    return rows[:limit]


def weak_screen(user_id):
    rows = weak_lessons(user_id)
    if not rows:
        return ("مفيش دروس ضعيفة مسجلة لحد دلوقتي \U0001F44C\n"
                "امتحن دروسك الأول، وأنا هجمعلك اللي محتاج مراجعة هنا.",
                {"inline_keyboard": [[{"text": "\U0001F4DA المواد", "callback_data": "home"}]]})
    lines = ["\U0001F4C9 أضعف دروسك — ابدأ من هنا:", ""]
    keyboard = []
    for row in rows:
        lines.append("• %s — %d/%d (%d%%)" % (row["title"], row["best"], row["total"],
                                               int(round(row["pct"]))))
        subject = find_subject(row["subject"])
        lessons = (subject or {}).get("lessons") or []
        index = next((i for i, item in enumerate(lessons)
                      if item.get("id") == row["id"]), None)
        if subject and index is not None:
            short = row["title"]
            if len(short) > 22:
                short = short[:22].rsplit(" ", 1)[0] + "…"
            keyboard.append([
                {"text": "\U0001F4DD امتحن: " + short,
                 "callback_data": "q:%s:%d" % (subject["id"], index)},
                {"text": "\U0001F4DA الدرس",
                 "callback_data": "l:%s:%d" % (subject["id"], index)}])
    keyboard.append([{"text": "🎯 امتحان على أضعف دروسك", "callback_data": "weakq"}])
    keyboard.append([{"text": "\U0001F4CA تقدمي", "callback_data": "prog"},
                     {"text": "\U0001F3E0 الرئيسية", "callback_data": "home"}])
    return "\n".join(lines), {"inline_keyboard": keyboard}


def progress_text(user_id):
    record = user_record(user_id)
    lessons_done = record.get("lessons", {})
    lines = ["📊 تقدمك:"]
    points = int(record.get("points") or 0)
    streak = int(record.get("streak") or 0)
    if points or streak:
        lines.append("🏅 نقاطك: %d • ستريكك: 🔥 %d يوم" % (points, streak))
        lines.append("")
    any_row = False
    total_done, total_all = 0, 0
    weakest = None
    for subject in SUBJECTS:
        lessons = subject.get("lessons") or []
        if not lessons:
            continue
        done = sum(1 for lesson in lessons
                   if (lessons_done.get(lesson["id"]) or {}).get("done"))
        pct = int(round(done * 100.0 / len(lessons)))
        total_done += done
        total_all += len(lessons)
        if weakest is None or pct < weakest[1]:
            weakest = (subject.get("name", ""), pct)
        name = subject.get("name", "")
        if subject.get("emoji"):
            name = subject["emoji"] + " " + name
        tried = [entry for entry in (lessons_done.get(l["id"]) or {} for l in lessons)
                 if entry.get("best")]
        avg = ""
        if tried:
            avg = " • متوسطك %d%%" % int(round(
                sum(entry["best"] for entry in tried) * 100.0 /
                sum(entry.get("total") or 10 for entry in tried)))
        lines.append("%s: %d من %d (%d%%)%s" % (name, done, len(lessons), pct, avg))
        any_row = True
    if not any_row:
        return "مفيش مواد متاحة لحد دلوقتي."
    best_rows = []
    for lesson_id, entry in sorted(lessons_done.items()):
        if entry.get("best"):
            best_rows.append("%s — %d/%d" % (entry.get("title") or lesson_id,
                                             entry["best"], entry.get("total") or 10))
    if total_all:
        overall = int(round(total_done * 100.0 / total_all))
        lines.append("")
        lines.append("الإجمالي: %d من %d درس (%d%%)" % (total_done, total_all, overall))
        if weakest and weakest[1] < 100:
            lines.append("أضعف مادة عندك: %s (%d%%)" % (weakest[0], weakest[1]))
    mock = record.get("mock") or {}
    if mock.get("total"):
        lines.append("🎓 أحسن محاكاة: %d من %d (المحاولة رقم %d)"
                     % (int(mock.get("best") or 0), int(mock["total"]),
                        int(mock.get("attempts") or 1)))
    history = record.get("history") or []
    if history:
        lines.append("")
        lines.append("🕘 آخر امتحاناتك:")
        for item in history[-5:][::-1]:
            when = ""
            if item.get("t"):
                when = datetime.datetime.fromtimestamp(item["t"], TZ).strftime("%m-%d")
            lines.append("• %s — %d/%d%s" % ((item.get("title") or "").split(":", 1)[-1].strip()[:28],
                                             int(item.get("score") or 0),
                                             int(item.get("total") or 10),
                                             ("  (" + when + ")") if when else ""))
    elif best_rows:
        lines.append("")
        lines.append("آخر نتايجك:")
        lines.extend(best_rows[-5:])
    else:
        lines.append("")
        lines.append("لسه مخلصتش أي امتحان. ابدأ من أي درس 📝")
    weak_count = len(weak_lessons(user_id, limit=50))
    if weak_count:
        lines.append("")
        lines.append("📉 عندك %d درس محتاج مراجعة." % weak_count)
    lib_total = sum(section["nf"] for section in LIB["sections"])
    if lib_total:
        lib_done = sum(1 for section in LIB["sections"]
                       for item in section["items"] if lib_item_done(record, item))
        lines.append("")
        lines.append("📚 المكتبة: خلصت %d من %d ملف." % (lib_done, lib_total))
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


def with_footer(text):
    return text + "\n\n" + FOOTER


def typing(chat_id):
    call("sendChatAction", {"chat_id": chat_id, "action": "typing"}, "sendChatAction")


def load_videos():
    global VIDEO_MAP
    try:
        with open(VIDEOS_PATH, encoding="utf-8") as fh:
            data = json.load(fh)
        if isinstance(data, dict):
            VIDEO_MAP = {str(k): v for k, v in data.items() if isinstance(v, dict)}
            print("videos loaded: %d lessons" % len(VIDEO_MAP), flush=True)
    except Exception:
        VIDEO_MAP = {}


def save_videos():
    try:
        os.makedirs(DATA_DIR, exist_ok=True)
        tmp = VIDEOS_PATH + ".tmp"
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump(VIDEO_MAP, fh, ensure_ascii=False)
        os.replace(tmp, VIDEOS_PATH)
    except Exception as exc:
        print("videos save failed: %s" % type(exc).__name__, flush=True)


LESSON_PDF_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                              "yosefbot", "assets")


def lesson_pdf_path(lesson):
    """مسار ملف الملزمة لو موجود معانا في الريبو."""
    lid = (lesson.get("id") or "").strip()
    if not lid:
        return None
    if lid.startswith("feqh-"):
        try:
            number = int(lid.split("-")[1])
        except (IndexError, ValueError):
            return None
        path = os.path.join(LESSON_PDF_DIR, "fiqh-L%02d.pdf" % number)
        return path if os.path.exists(path) else None
    path = os.path.join(ASSETS, "pdfs", lid + ".pdf")
    return path if os.path.exists(path) else None


def load_video_library():
    """فيديوهات الشرح المباشرة من كتالوج مكتبة Goo (روابط mp4)."""
    global VIDEO_LIB, VIDEO_EXTRA
    try:
        with open(VIDEO_LIB_PATH, encoding="utf-8") as fh:
            data = json.load(fh)
        lessons = data.get("lessons") if isinstance(data, dict) else None
        VIDEO_LIB = {str(k): v for k, v in (lessons or {}).items()
                     if isinstance(v, dict) and v.get("url")}
        VIDEO_EXTRA = [v for v in (data.get("extra") or [])
                       if isinstance(v, dict) and v.get("url")]
        print("video library loaded: %d lessons + %d extra"
              % (len(VIDEO_LIB), len(VIDEO_EXTRA)), flush=True)
    except Exception:
        VIDEO_LIB, VIDEO_EXTRA = {}, []


def lesson_video_entry(lesson):
    return VIDEO_LIB.get((lesson.get("id") or "").strip()) or {}


def lesson_video_label(lesson):
    """اسم زرار الفيديو، ومعاه مدة الفيديو لو معروفة."""
    duration = (lesson_video_entry(lesson).get("duration") or "").strip()
    return "▶️ فيديو الشرح" + ((" — " + duration) if duration else "")


def lesson_video(lesson):
    """لينك فيديو الدرس: كتالوج المكتبة، وإلا content.json، وإلا فيديوهات القناة."""
    entry = lesson_video_entry(lesson)
    if entry.get("url"):
        return entry["url"]
    direct = (lesson.get("video") or "").strip()
    if direct:
        return direct
    entry = VIDEO_MAP.get(lesson.get("id") or "")
    if entry and entry.get("id"):
        return "https://youtu.be/" + str(entry["id"])
    return ""


# --------------------------------------------------------------------- library
# كل محتوى المكتبة بيتقرا من كتالوج الموقع الحي، ويتحدث لوحده لما الكتالوج يتغير.
CATALOG_URL = os.environ.get("CATALOG_URL") or "https://goo-library.surge.sh/app/catalog.json"
CATALOG_REFRESH = int(os.environ.get("CATALOG_REFRESH") or "1800")
CATALOG_CACHE = os.path.join(DATA_DIR, "catalog_cache.json")
SITE_URL = "https://goo-library.surge.sh/"
LIB_EMOJI = {
    "fiqh": "📘", "tafsir": "📖", "hadith": "📗", "adab": "📜", "science": "🔬",
    "geometry": "📐", "culture": "🕌", "algebra": "🧮", "trig": "📏", "history": "🏛️",
    "tawhid": "☝️", "mantiq": "🧠", "nahw": "✍️", "sarf": "🔠", "balagha": "🎭",
    "mutalaa": "📰", "english": "🔤",
}
LIB = {"sections": [], "updated": "", "counts": {}, "fetched_at": 0.0, "source": "none"}
LIB_LESSON = {}
_AR_DIGITS = str.maketrans("٠١٢٣٤٥٦٧٨٩", "0123456789")


def lib_log(msg):
    print(msg, flush=True)


def _int_of(value):
    """الكتالوج بيبعت الأرقام مرة رقم ومرة نص زي «6:39» — بنحوّلها لثواني بأمان."""
    if isinstance(value, bool):
        return 0
    if isinstance(value, (int, float)):
        return int(value)
    text = str(value or "").strip()
    if not text:
        return 0
    if ":" in text:
        total = 0
        for part in text.split(":"):
            part = part.strip()
            if not part.isdigit():
                return 0
            total = total * 60 + int(part)
        return total
    digits = "".join(ch for ch in text if ch.isdigit())
    return int(digits) if digits else 0


def ar_int(text):
    try:
        return int(str(text).translate(_AR_DIGITS))
    except Exception:
        return 0


def fmt_duration(seconds):
    seconds = int(seconds or 0)
    if seconds <= 0:
        return ""
    hours, rest = divmod(seconds, 3600)
    minutes, secs = divmod(rest, 60)
    if hours:
        return "%d:%02d:%02d" % (hours, minutes, secs)
    return "%d:%02d" % (minutes, secs)


def _clip(text, limit=64):
    text = (text or "").strip()
    return text if len(text) <= limit else text[:limit - 1] + "…"


def find_section(key):
    for section in LIB["sections"]:
        if section["k"] == key:
            return section
    return None


def fetch_catalog():
    req = urllib.request.Request(CATALOG_URL, headers={"Cache-Control": "no-cache"})
    with urllib.request.urlopen(req, timeout=20) as resp:
        return json.loads(resp.read().decode("utf-8"))


def load_catalog_cache():
    try:
        with open(CATALOG_CACHE, encoding="utf-8") as fh:
            return json.load(fh)
    except Exception:
        return None


def save_catalog_cache(raw):
    try:
        os.makedirs(DATA_DIR, exist_ok=True)
        tmp = CATALOG_CACHE + ".tmp"
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump(raw, fh, ensure_ascii=False)
        os.replace(tmp, CATALOG_CACHE)
    except Exception as exc:
        lib_log("catalog cache save failed: %s" % type(exc).__name__)


def build_library(raw):
    """كتالوج الموقع -> مواد، كل مادة فيها ملفاتها بترتيبها."""
    base = (raw.get("base") or SITE_URL).rstrip("/") + "/"
    sections = []
    for subject in raw.get("subjects") or []:
        items = []
        for group in subject.get("groups") or []:
            group_name = group.get("n") or ""
            for entry in group.get("items") or []:
                pdf = (entry.get("pdf") or "").strip()
                if pdf and not pdf.startswith("http"):
                    pdf = base + pdf.lstrip("/")
                video = entry.get("v") or {}
                items.append({
                    "id": entry.get("id") or "",
                    "t": entry.get("t") or "ملف",
                    "p": _int_of(entry.get("p")),
                    "pdf": pdf,
                    "video": (video.get("src") or "").strip(),
                    "fallback": (video.get("fallback") or "").strip(),
                    "dur": _int_of(video.get("dur")),
                    "size": _int_of(video.get("size")),
                    "group": group_name,
                    "d": entry.get("d") or "",
                })
        if not items:
            continue
        key = subject.get("k") or ("s%d" % len(sections))
        sections.append({
            "k": key,
            "n": subject.get("n") or "مادة",
            "note": subject.get("note") or "",
            "emoji": LIB_EMOJI.get(key, "📚"),
            "items": items,
            "nf": sum(1 for item in items if item["pdf"]),
            "nv": sum(1 for item in items if item["video"]),
            "np": sum(item["p"] for item in items),
        })
    return sections


def sync_exam_lessons():
    """يربط دروس الامتحانات بملفات المكتبة عشان المحتوى يفضل من مصدر واحد."""
    global LIB_LESSON
    LIB_LESSON = {}
    section = find_section("fiqh")
    if not section:
        return
    lesson_items = [item for item in section["items"]
                    if re.search(r"الدرس\s", item["t"])]
    for subject in SUBJECTS:
        if subject.get("id") != "feqh":
            continue
        for index, lesson in enumerate(subject.get("lessons") or []):
            item = lesson_items[index] if index < len(lesson_items) else None
            if not item:
                continue
            if item["pdf"]:
                lesson["pdf"] = item["pdf"]
            if item["video"]:
                lesson["video"] = item["video"]
                VIDEO_LIB[lesson.get("id") or ""] = {
                    "url": item["video"],
                    "duration": fmt_duration(item["dur"]),
                    "title": item["t"],
                }
            if item["p"]:
                lesson["pages"] = "%d صفحة" % item["p"]
            if item["id"]:
                LIB_LESSON[item["id"]] = (subject["id"], index, lesson.get("id") or "")
    VIDEO_EXTRA[:] = []


PREV_IDS = {}


def catalog_new_items(sections):
    fresh = {}
    for section in sections:
        old = PREV_IDS.get(section["k"])
        if old is None:
            continue
        for item in section["items"]:
            item_id = item["id"] or ""
            if item_id and item_id not in old:
                fresh.setdefault(section["k"], []).append(item["t"])
    return fresh


def apply_catalog(raw, source):
    sections = build_library(raw)
    if not sections:
        raise ValueError("empty catalog")
    previous = LIB.get("updated") or ""
    LIB["sections"] = sections
    LIB["updated"] = raw.get("updated") or ""
    LIB["fetched_at"] = time.time()
    LIB["source"] = source
    counts = raw.get("count") or {}
    LIB["counts"] = {
        "subjects": len(sections),
        "files": sum(section["nf"] for section in sections),
        "videos": sum(section["nv"] for section in sections),
        "pages": int(counts.get("pages") or 0),
    }
    sync_exam_lessons()
    fresh = catalog_new_items(sections)
    PREV_IDS.clear()
    for section in sections:
        PREV_IDS[section["k"]] = {item["id"] or "" for item in section["items"]}
    if fresh and source == "live":
        try:
            notify_new_content(fresh)
        except Exception as exc:
            lib_log("new content notify failed: %s" % type(exc).__name__)
    lib_log("library loaded from %s: %d subjects, %d files, %d videos"
            % (source, LIB["counts"]["subjects"], LIB["counts"]["files"],
               LIB["counts"]["videos"]))
    return bool(previous) and previous != LIB["updated"]


def refresh_library(force=False):
    if (not force and LIB["sections"]
            and (time.time() - LIB["fetched_at"]) < CATALOG_REFRESH):
        return LIB["source"]
    try:
        raw = fetch_catalog()
        changed = apply_catalog(raw, "live")
        save_catalog_cache(raw)
        if changed:
            for admin in ADMIN_IDS:
                send(admin, "📚 المكتبة اتحدّثت: %d مادة · %d ملف · %d فيديو."
                     % (LIB["counts"]["subjects"], LIB["counts"]["files"],
                        LIB["counts"]["videos"]))
        return "live"
    except Exception as exc:
        lib_log("catalog fetch failed: %s" % type(exc).__name__)
        if LIB["sections"]:
            LIB["fetched_at"] = time.time()
    cached = load_catalog_cache()
    if cached:
        try:
            apply_catalog(cached, "cache")
            return "cache"
        except Exception as exc:
            lib_log("catalog cache unusable: %s" % type(exc).__name__)
    if LIB["sections"]:
        LIB["source"] = "memory"
        return "memory"
    LIB["source"] = "none"
    return "none"


def load_library():
    cached = load_catalog_cache()
    if cached:
        try:
            apply_catalog(cached, "cache")
        except Exception:
            pass
    refresh_library(force=True)


def library_loop():
    while True:
        time.sleep(60)
        try:
            refresh_library()
        except Exception as exc:
            lib_log("library loop error: %s" % type(exc).__name__)


def library_menu(user_id=None):
    counts = LIB.get("counts") or {}
    lines = ["📚 مكتبة Goo — كل المواد", ""]
    if not LIB["sections"]:
        return ("📚 مكتبة Goo\n\nالمكتبة مش متاحة دلوقتي، جرب تاني بعد شوية.",
                {"inline_keyboard": [[{"text": "🏠 الرئيسية", "callback_data": "home"}]]})
    if counts:
        lines.append("%d مادة · %d ملف · %d فيديو · %d صفحة"
                     % (counts.get("subjects", 0), counts.get("files", 0),
                        counts.get("videos", 0), counts.get("pages", 0)))
    stamp = (LIB.get("updated") or "")[:16].replace("T", " ")
    if stamp:
        lines.append("آخر تحديث: %s" % stamp)
    lines += ["", "اختار المادة:"]
    rows = []
    sections = visible_sections(user_record(user_id)) if user_id else LIB["sections"]
    for section in sections:
        label = "%s %s — %d ملف" % (section["emoji"], section["n"], section["nf"])
        if section["nv"]:
            label += " · %d فيديو" % section["nv"]
        rows.append([{"text": _clip(label, 64), "callback_data": "lb:" + section["k"]}])
    rows.append([{"text": "🏠 الرئيسية", "callback_data": "home"}])
    return "\n".join(lines), {"inline_keyboard": rows}


def lib_item_done(record, item):
    lessons = (record or {}).get("lessons") or {}
    if (lessons.get(item["id"]) or {}).get("done"):
        return True
    mapped = LIB_LESSON.get(item["id"])
    if mapped and mapped[2] and (lessons.get(mapped[2]) or {}).get("done"):
        return True
    return False


def library_section_view(key, user_id):
    section = find_section(key)
    if not section:
        return None, None
    record = user_record(user_id) if user_id else {}
    done = sum(1 for item in section["items"] if lib_item_done(record, item))
    lines = ["%s %s" % (section["emoji"], section["n"])]
    if section.get("note"):
        lines.append(section["note"])
    lines.append("%d ملف · %d فيديو · %d صفحة"
                 % (section["nf"], section["nv"], section["np"]))
    if done:
        lines.append("خلصت %d من %d" % (done, section["nf"]))
    lines += ["", "▶️ يعني فيه فيديو شرح. اختار الملف:"]
    rows = []
    if section["nv"]:
        rows.append([{"text": "▶️ فيديوهات المادة (%d)" % section["nv"],
                      "callback_data": "lbv:" + key}])
    rows.append([{"text": "⚙️ تخصيص المادة", "callback_data": "cust:" + key}])
    many_groups = len({item["group"] for item in section["items"] if item["group"]}) > 1
    shown = ordered_items(section, record) if user_id else section["items"]
    for item in shown:
        index = section["items"].index(item)
        label = ("▶️ " if item["video"] else "")
        if many_groups and item["group"]:
            label += item["group"] + " — "
        label += item["t"]
        if item["p"]:
            label += " (%dص)" % item["p"]
        rows.append([{"text": _clip(label, 64), "callback_data": "lbi:%s:%d" % (key, index)}])
    rows.append([{"text": "🔎 دوّر في ملازم المادة", "callback_data": "msrch:" + key}])
    rows.append([{"text": "📊 لوحة المادة", "callback_data": "sd:" + key}])
    rows.append([{"text": "🔙 المكتبة", "callback_data": "lib"},
                 {"text": "🏠 الرئيسية", "callback_data": "home"}])
    return "\n".join(lines), {"inline_keyboard": rows}


def library_item_view(key, index, user_id):
    section = find_section(key)
    items = (section or {}).get("items") or []
    if index < 0 or index >= len(items):
        return None, None
    item = items[index]
    record = user_record(user_id) if user_id else {}
    done = lib_item_done(record, item)
    lines = ["%s %s" % (section["emoji"], item["t"]), "المادة: %s" % section["n"]]
    if item["group"]:
        lines.append("القسم: %s" % item["group"])
    if item["p"]:
        lines.append("الصفحات: %d" % item["p"])
    duration = fmt_duration(item["dur"])
    if duration:
        lines.append("مدة الفيديو: %s" % duration)
    if item["d"]:
        lines.append("تاريخ الإضافة: %s" % item["d"])
    lines += ["", "✅ محفوظ عندك كملف خلصته" if done else "دوس «خلصته» بعد ما تخلصه"]
    rows = []
    if item["pdf"]:
        rows.append([{"text": "📄 الملزمة PDF", "url": item["pdf"]}])
    if item["video"]:
        rows.append([{"text": "▶️ فيديو الشرح" + ((" — " + duration) if duration else ""),
                      "url": item["video"]}])
    mapped = LIB_LESSON.get(item["id"])
    if mapped and QUIZZES.get(mapped[2] or ""):
        rows.append([{"text": "📝 امتحان الدرس (١٠ أسئلة)",
                      "callback_data": "q:%s:%d" % (mapped[0], mapped[1])}])
    if item["pdf"]:
        rows.append([{"text": "📥 ابعتلي الملزمة هنا",
                      "callback_data": "lbpdf:%s:%d" % (key, index)}])
    rows.append([{"text": "📖 اقرأ الصفحة هنا", "callback_data": "mpg:%s:%d:1" % (key, index)}])
    rows.append([{"text": "📝 اكتب ملاحظة", "callback_data": "ln:%s:%d" % (key, index)}])
    rows.append([{"text": ("↩️ شيل علامة الخلاص" if done else "✅ خلصته"),
                  "callback_data": "lbd:%s:%d" % (key, index)}])
    rows.append([{"text": "🔙 " + section["n"], "callback_data": "lb:" + key},
                 {"text": "🏠 الرئيسية", "callback_data": "home"}])
    return "\n".join(lines), {"inline_keyboard": rows}


def library_toggle_done(user_id, key, index):
    section = find_section(key)
    items = (section or {}).get("items") or []
    if index < 0 or index >= len(items):
        return None
    item = items[index]
    record = user_record(user_id)
    lesson_id = item["id"] or ("lib-%s-%d" % (key, index))
    entry = record["lessons"].get(lesson_id) or {}
    entry["done"] = not entry.get("done")
    entry["title"] = item["t"]
    entry["subject"] = key
    entry["ts"] = int(time.time())
    record["lessons"][lesson_id] = entry
    if entry["done"]:
        add_xp(record, 10, key)
        bump_day(record, xp=10, files=1)
        schedule_review(record, item, key, index)
    save_progress()
    return entry["done"]


def library_section_videos(key):
    section = find_section(key)
    if not section:
        return None, None
    rows = []
    lines = ["▶️ فيديوهات %s" % section["n"], ""]
    for item in section["items"]:
        if not item["video"]:
            continue
        duration = fmt_duration(item["dur"])
        label = "▶️ " + item["t"] + ((" — " + duration) if duration else "")
        rows.append([{"text": _clip(label, 64), "url": item["video"]}])
        lines.append("• " + item["t"] + ((" (" + duration + ")") if duration else ""))
    if not rows:
        return None, None
    rows.append([{"text": "🔙 " + section["n"], "callback_data": "lb:" + key},
                 {"text": "🏠 الرئيسية", "callback_data": "home"}])
    return "\n".join(lines), {"inline_keyboard": rows}


def library_search(query, limit=6):
    q = norm(query)
    if len(q) < 2:
        return []
    hits = []
    for section in LIB["sections"]:
        for index, item in enumerate(section["items"]):
            if item["id"] and item["id"] in LIB_LESSON:
                continue
            if q in norm(item["t"]) or (item["group"] and q in norm(item["group"])):
                hits.append((section, index, item))
    return hits[:limit]


def send_document_url(chat_id, url, caption, reply_markup=None):
    params = {"chat_id": chat_id, "document": url, "caption": caption[:1000]}
    if reply_markup:
        params["reply_markup"] = reply_markup
    return call("sendDocument", params, "sendDocument")


def remember_video(video, hit):
    """يحفظ فيديو القناة على الدرس اللي اتطابق معاه."""
    if not hit:
        return
    _, subject, index, lesson = hit
    lid = lesson.get("id") or ""
    if not lid:
        return
    old = VIDEO_MAP.get(lid) or {}
    if old.get("id") == video["id"]:
        return
    VIDEO_MAP[lid] = {"id": video["id"], "title": video.get("title", ""),
                      "ts": int(time.time())}
    save_videos()
    print("video mapped: %s -> %s" % (lid, video["id"]), flush=True)


def load_file_ids():
    global FILE_IDS
    try:
        with open(FILE_IDS_PATH, encoding="utf-8") as fh:
            FILE_IDS = json.load(fh)
        print("file ids loaded: %d" % len(FILE_IDS), flush=True)
    except Exception:
        FILE_IDS = {}
        print("file ids: starting empty", flush=True)


def save_file_ids():
    try:
        os.makedirs(DATA_DIR, exist_ok=True)
        tmp = FILE_IDS_PATH + ".tmp"
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump(FILE_IDS, fh, ensure_ascii=False)
        os.replace(tmp, FILE_IDS_PATH)
    except Exception as exc:
        print("fileids save failed: %s" % type(exc).__name__, flush=True)


def _multipart(fields, files):
    boundary = "----azhar%s" % int(time.time() * 1000)
    body = []
    for key, value in fields.items():
        if isinstance(value, (dict, list)):
            value = json.dumps(value, ensure_ascii=False)
        body.append(("--%s\r\nContent-Disposition: form-data; name=\"%s\"\r\n\r\n%s\r\n"
                     % (boundary, key, value)).encode("utf-8"))
    for key, (filename, payload) in files.items():
        body.append(("--%s\r\nContent-Disposition: form-data; name=\"%s\"; filename=\"%s\"\r\n"
                     "Content-Type: application/octet-stream\r\n\r\n"
                     % (boundary, key, filename)).encode("utf-8"))
        body.append(payload)
        body.append(b"\r\n")
    body.append(("--%s--\r\n" % boundary).encode("utf-8"))
    return b"".join(body), "multipart/form-data; boundary=" + boundary


def upload(method, fields, files, what):
    payload, ctype = _multipart(fields, files)
    req = urllib.request.Request(API + "/" + method, data=payload,
                                 headers={"Content-Type": ctype})
    try:
        with urllib.request.urlopen(req, timeout=120) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        print("%s failed: HTTP %s" % (what, exc.code), flush=True)
    except Exception as exc:
        print("%s failed: %s" % (what, type(exc).__name__), flush=True)
    return None


def send_photo(chat_id, path, caption, reply_markup=None, cache_key=None):
    fields = {"chat_id": chat_id, "caption": caption}
    if reply_markup:
        fields["reply_markup"] = reply_markup
    fid = FILE_IDS.get(cache_key) if cache_key else None
    if fid:
        fields["photo"] = fid
        resp = call("sendPhoto", fields, "sendPhoto")
        if resp and resp.get("ok"):
            return resp
        fields.pop("photo", None)
    if not path or not os.path.exists(path):
        return None
    try:
        with open(path, "rb") as fh:
            data = fh.read()
    except Exception:
        return None
    resp = upload("sendPhoto", fields, {"photo": (os.path.basename(path), data)}, "sendPhoto")
    if resp and resp.get("ok") and cache_key:
        try:
            FILE_IDS[cache_key] = resp["result"]["photo"][-1]["file_id"]
            save_file_ids()
        except Exception:
            pass
    return resp


def send_document(chat_id, path, caption, reply_markup=None, thumb_path=None):
    fields = {"chat_id": chat_id, "caption": caption}
    if reply_markup:
        fields["reply_markup"] = reply_markup
    try:
        with open(path, "rb") as fh:
            payload = fh.read()
    except Exception:
        return None
    files = {"document": (os.path.basename(path), payload)}
    if thumb_path and os.path.exists(thumb_path):
        try:
            with open(thumb_path, "rb") as fh:
                files["thumbnail"] = (os.path.basename(thumb_path), fh.read())
        except Exception:
            pass
    return upload("sendDocument", fields, files, "sendDocument")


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
            [{"text": "📣 اشترك في القناة", "url": CHANNEL_URL},
             {"text": "📤 شارك القناة", "url": SHARE_URL}],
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
    text = FEATURES + "\n\nالمميزات دي لأعضاء القناة بس. اشترك وبعدين اضغط «✅ تحققت»."
    if message_id:
        edit(chat_id, message_id, text, gate_keyboard())
        return
    photo = os.path.join(ASSETS, "welcome.png")
    if os.path.exists(photo):
        resp = send_photo(chat_id, photo, text, gate_keyboard(), cache_key="welcome")
        if resp and resp.get("ok"):
            return
    send(chat_id, text, gate_keyboard(), reply_to=reply_to)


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
    rows = [[{"text": "📚 المكتبة — كل المواد (%d)" % len(LIB["sections"]),
             "callback_data": "lib"}]]
    for subject in SUBJECTS:
        label = subject.get("name", "")
        if subject.get("emoji"):
            label = subject["emoji"] + " " + label
        rows.append([{"text": label, "callback_data": "s:" + subject["id"]}])
    first = SUBJECTS[0]["id"] if SUBJECTS else ""
    rows.append([{"text": "📌 خطة النهاردة", "callback_data": "today"}])
    rows.append([{"text": "▶️ كمّل من حيث وقفت", "callback_data": "resume"}])
    rows.append([{"text": "📝 امتحان شامل", "callback_data": "ex:" + first},
                 {"text": "⏱️ امتحان بوقت", "callback_data": "ext:" + first}])
    rows.append([{"text": "⚡ امتحان سريع (٥ أسئلة)", "callback_data": "fast"},
                 {"text": "🎓 محاكاة الامتحان", "callback_data": "mock"}])
    rows.append([{"text": "🌍 امتحان المنهج كله (٢٠ سؤال)", "callback_data": "bigx"}])
    rows.append([{"text": "🏆 لوحة الشرف", "callback_data": "board"},
                 {"text": "📊 تقدمي", "callback_data": "prog"}])
    rows.append([{"text": "🎯 رشّحلي أذاكر إيه", "callback_data": "rec"},
                 {"text": "🎮 مركز التقدم", "callback_data": "hub"}])
    rows.append([{"text": "🧭 كل الأدوات", "callback_data": "tools"}])
    rows.append([{"text": "🎴 فلاش كاردز", "callback_data": "cards:" + first},
                 {"text": "📕 نوتة الأخطاء", "callback_data": "errors"}])
    rows.append([{"text": "🗓️ عدّاد الامتحان", "callback_data": "count"},
                 {"text": "📅 جدول المذاكرة", "callback_data": "plan"}])
    rows.append([{"text": "➕ المزيد", "callback_data": "more"},
                 {"text": "⚙️ الإعدادات", "callback_data": "settings"}])
    rows.append([{"text": "📣 قناة المراجعات", "url": CHANNEL_URL}])
    return {"inline_keyboard": rows}


def more_keyboard():
    first = SUBJECTS[0]["id"] if SUBJECTS else ""
    return {"inline_keyboard": [
        [{"text": "📝 صح/غلط", "callback_data": "tf:" + first},
         {"text": "✍️ أكمل", "callback_data": "fill:" + first}],
        [{"text": "🔗 توصيل", "callback_data": "match:" + first}],
        [{"text": "🌙 خطة ليلة الامتحان", "callback_data": "night"},
         {"text": "🎯 تحديد المستوى", "callback_data": "level:" + first}],
        [{"text": "🎯 تحدي اليوم", "callback_data": "daily"},
         {"text": "🗓️ خطة الأسبوع", "callback_data": "week"}],
        [{"text": "✍️ بلّغ عن خطأ", "callback_data": "fb"}],
        [{"text": "📉 أضعف دروسك", "callback_data": "weak"},
         {"text": "🔁 مراجعة الحفظ", "callback_data": "mrev"}],
        [{"text": "📖 قاموس المصطلحات", "callback_data": "dict"},
         {"text": "🔎 بحث", "callback_data": "search"}],
        [{"text": "📑 دوّر جوه الملازم", "callback_data": "msearch"}],
        [{"text": "🎬 فيديوهات الشرح", "callback_data": "vids"},
         {"text": "📚 المكتبة (كل المواد)", "callback_data": "lib"}],
        [{"text": "👤 المصري Goo", "callback_data": "links"},
         {"text": "⏰ تذكير يومي", "callback_data": "rem"}],
        [{"text": "📤 تقرير ولي أمري", "callback_data": "wrep"},
         {"text": "📌 المفضلة", "callback_data": "favs"}],
        [{"text": "📣 شارك القناة", "url": SHARE_URL},
         {"text": "🔙 رجوع", "callback_data": "home"}],
        [{"text": "🏠 الرئيسية", "callback_data": "home"}]]}


def back_keyboard(target="home"):
    if target == "home":
        return {"inline_keyboard": [[{"text": "🔙 رجوع", "callback_data": "home"}]]}
    return {"inline_keyboard": [[{"text": "🏠 الرئيسية", "callback_data": "home"},
                                 {"text": "🔙 رجوع", "callback_data": target}]]}


def lessons_keyboard(subject):
    load_quizzes()
    rows = []
    for index, lesson in enumerate(subject.get("lessons") or []):
        title = lesson.get("title") or ("الدرس %d" % (index + 1))
        rows.append([{"text": title, "callback_data": "l:%s:%d" % (subject["id"], index)}])
    has_quiz = any(QUIZZES.get(lesson.get("id")) for lesson in (subject.get("lessons") or []))
    if has_quiz:
        rows.append([{"text": "📝 امتحان شامل للمادة", "callback_data": "ex:" + subject["id"]},
                     {"text": "🧩 امتحان متنوع", "callback_data": "smix:" + subject["id"]}])
        rows.append([{"text": "🔙 رجوع", "callback_data": "home"}])
    else:
        rows.append([{"text": "🔙 رجوع", "callback_data": "home"}])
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


def exam_date():
    raw = (CONTENT or {}).get("exam_date")
    if not raw:
        return None
    try:
        return datetime.date.fromisoformat(str(raw))
    except Exception:
        return None


def days_left():
    date = exam_date()
    if not date:
        return None
    return (date - datetime.datetime.now(TZ).date()).days


def exam_end_date():
    raw = (CONTENT or {}).get("exam_end")
    try:
        return datetime.date.fromisoformat(str(raw)) if raw else None
    except Exception:
        return None


def week_key():
    iso = datetime.datetime.now(TZ).isocalendar()
    return "%d-W%02d" % (iso[0], iso[1])


def next_lesson(user_id):
    done = user_record(user_id).get("lessons") or {}
    for subject in SUBJECTS:
        for index, lesson in enumerate(subject.get("lessons") or []):
            if not (done.get(lesson["id"]) or {}).get("done"):
                return subject, index, lesson
    return None


def stats_text():
    from collections import Counter
    users = {u: r for u, r in PROGRESS.items() if isinstance(r, dict)}
    today = datetime.datetime.now(TZ).date()
    active_today = sum(1 for r in users.values() if r.get("last_day") == today.isoformat())
    opens = Counter()
    for r in users.values():
        for lid, n in (r.get("opens") or {}).items():
            opens[lid] += int(n or 0)
    titles = {l["id"]: l.get("title", "") for s in SUBJECTS for l in (s.get("lessons") or [])}
    lines = ["📈 إحصائيات البوت", "",
             "👥 المستخدمين: %d" % len(users),
             "🔥 نشطين النهاردة: %d" % active_today,
             "🏁 أسبوع المسابقة: %s" % week_key()]
    top = opens.most_common(3)
    if top:
        lines += ["", "أكتر دروس بتتفتح:"]
        for lid, n in top:
            lines.append("• %s — %d مرة" % (titles.get(lid, lid), n))
    missed = Counter()
    for r in users.values():
        for item in (r.get("errors") or []):
            q = (item.get("q") or "").strip()
            if q:
                missed[q] += 1
    if missed:
        lines += ["", "🎯 أصعب الأسئلة (أكتر غلط عند الطلبة):"]
        for q, n in missed.most_common(5):
            lines.append("• %s — %d غلطة" % (q[:70], n))
    xps = [xp_of(r) for r in users.values()]
    levels = [level_info(x) for x in xps]
    mins_today = sum(int((r.get("days") or {}).get(today.isoformat(), {}).get("mins") or 0)
                     for r in users.values())
    goals = sum(1 for r in users.values() if goal_target(r))
    goals_hit = sum(1 for r in users.values() if r.get("goal_paid") == today.isoformat())
    invites = sum(int(r.get("invited") or 0) for r in users.values())
    with_timer = sum(1 for r in users.values() if timer_state(r))
    lines += ["", "⭐ XP الإجمالي: %d · متوسط المستوى: %.1f"
              % (sum(xps), (sum(l[0] for l in levels) / max(len(levels), 1))),
              "🎯 عندهم هدف يومي: %d · حققوه النهاردة: %d" % (goals, goals_hit),
              "⏱️ دقايق مذاكرة النهاردة: %d · جلسات شغالة: %d" % (mins_today, with_timer),
              "🤝 إجمالي الدعوات: %d" % invites,
              "📒 ملاحظات متسجلة: %d"
              % sum(note_count(r) for r in users.values())]
    top_xp = sorted(((xp_of(r), r.get("name") or u) for u, r in users.items()), reverse=True)[:3]
    if top_xp and top_xp[0][0]:
        lines += ["", "🏆 أعلى XP:"]
        for xp, name in top_xp:
            lines.append("• %s — %d XP (مستوى %d)" % (name, xp, level_info(xp)[0]))
    recent = sorted(((r.get("last") or 0), (r.get("name") or u)) for u, r in users.items())[-5:][::-1]
    if recent and recent[0][0]:
        lines += ["", "آخر نشطين:"]
        for ts, name in recent:
            when = datetime.datetime.fromtimestamp(ts, TZ).strftime("%m-%d %H:%M") if ts else "-"
            lines.append("• %s — %s" % (name, when))
    done_idx, total_idx = memo_index_progress()
    lines += ["", "📑 فهرس الملازم: %d من %d ملزمة" % (done_idx, total_idx)]
    lines += owner_funnel(users)
    lines += ["", "🎯 مهام اتحققت النهاردة: %d مستخدم"
              % sum(1 for r in users.values()
                    if isinstance(r.get("quest_flags"), dict)
                    and r["quest_flags"].get("date") == today.isoformat()
                    and r["quest_flags"].get("claimed"))]
    return "\n".join(lines)


def badges_for(record):
    out = []
    done = sum(1 for e in (record.get("lessons") or {}).values() if e.get("done"))
    if done >= 1:
        out.append("first_exam")
    if done >= 10:
        out.append("ten_lessons")
    if int(record.get("best_streak") or 0) >= 7:
        out.append("streak7")
    if int(record.get("invited") or 0) >= 3:
        out.append("invite3")
    return out


def grant_badges(record):
    owned = set(record.get("badges") or [])
    new = [b for b in badges_for(record) if b not in owned]
    if new:
        record["badges"] = sorted(owned | set(new))
        save_progress()
    return [BADGES[b] for b in new]


def add_weekly_points(record, points):
    key = week_key()
    weekly = record.get("weekly") or {}
    if weekly.get("key") != key:
        weekly = {"key": key, "points": 0}
    weekly["points"] = int(weekly.get("points") or 0) + points
    record["weekly"] = weekly


def countdown_text(user_id):
    left = days_left()
    if left is None:
        return ("🗓️ عدّاد الامتحان\n\nمحتاجين تاريخ الامتحان الرسمي عشان العدّاد يشتغل،"
                " وأول ما يوصل هيتظبط هنا.")
    lines = ["🗓️ عدّاد الامتحان", ""]
    end = exam_end_date()
    if left > 0:
        lines.append("فاضل %d يوم على أول امتحان (%s)" % (left, exam_date().isoformat()))
        if end:
            lines.append("آخر امتحان: %s" % end.isoformat())
    elif left == 0:
        lines.append("امتحاناتك بدأت النهاردة! ربنا معاك 🤲")
    elif end and (end - datetime.datetime.now(TZ).date()).days >= 0:
        lines.append("الامتحانات شغالة — فاضل %d يوم على آخر امتحان (%s)"
                     % ((end - datetime.datetime.now(TZ).date()).days, end.isoformat()))
    else:
        lines.append("الامتحانات خلصت، عقبال النتيجة 🎉")
    done = user_record(user_id).get("lessons") or {}
    pending = 0
    for subject in SUBJECTS:
        rest = [l for l in (subject.get("lessons") or [])
                if not (done.get(l["id"]) or {}).get("done")]
        if rest:
            lines.append("• %s: فاضل %d درس" % (subject.get("name", ""), len(rest)))
        pending += len(rest)
    if left > 0 and pending:
        lines += ["", "عشان تخلص كل حاجة: %d درس على %d يوم — يعني %.1f درس كل يوم."
                  % (pending, left, pending / float(left))]
    elif pending == 0:
        lines += ["", "خلصت كل الدروس 👏"]
    return "\n".join(lines)


def schedule_text(user_id, days_limit=12):
    today = datetime.datetime.now(TZ).date()
    end = exam_date() or datetime.date(today.year, 12, 31)
    total_days = max(1, (end - today).days + 1)
    done = user_record(user_id).get("lessons") or {}
    pending = []
    for subject in SUBJECTS:
        for lesson in subject.get("lessons") or []:
            if not (done.get(lesson["id"]) or {}).get("done"):
                pending.append(lesson)
    if not pending:
        return "📅 جدول المذاكرة\n\nخلّصت كل الدروس 👏 راجع بالامتحان الشامل."
    per_day = max(1, int(math.ceil(len(pending) / float(total_days))))
    lines = ["📅 جدول المذاكرة", "",
             "من النهاردة لحد %s: %d درس على %d يوم (%.0f في اليوم)."
             % (end.isoformat(), len(pending), total_days, per_day), ""]
    idx = 0
    for offset in range(min(days_limit, total_days)):
        day = today + datetime.timedelta(days=offset)
        chunk = pending[idx:idx + per_day]
        if not chunk:
            break
        idx += per_day
        label = "النهاردة" if offset == 0 else day.strftime("%Y-%m-%d")
        names = " + ".join((l.get("title") or "").split(":", 1)[-1].strip() for l in chunk)
        lines.append("%s: %s" % (label, names))
    if idx < len(pending):
        lines.append("... وفاضل %d درس بعد كده." % (len(pending) - idx))
    return "\n".join(lines)


def all_pdfs_zip():
    import zipfile
    zip_path = os.path.join("/tmp", "azhar-melazem-all.zip")
    pdf_dir = os.path.join(ASSETS, "pdfs")
    try:
        if os.path.exists(zip_path) and os.path.getmtime(zip_path) >= os.path.getmtime(pdf_dir):
            return zip_path
    except Exception:
        pass
    try:
        with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zf:
            for subject in SUBJECTS:
                for lesson in subject.get("lessons") or []:
                    path = os.path.join(pdf_dir, "%s.pdf" % lesson.get("id"))
                    if os.path.exists(path):
                        zf.write(path, "azhar2027-%s.pdf" % lesson.get("id"))
        return zip_path
    except Exception as exc:
        print("zip failed: %s" % type(exc).__name__, flush=True)
    return None


def send_all_pdfs(chat_id):
    path = all_pdfs_zip()
    if not path:
        send(chat_id, "حصلت مشكلة، جرب تاني بعد شوية.", back_keyboard())
        return
    total = sum(len(s.get("lessons") or []) for s in SUBJECTS)
    caption = with_footer("📥 كل الملازم\n\n%d ملزمة في ملف واحد (PDF)." % total)
    resp = send_document(chat_id, path, caption, back_keyboard())
    if not (resp and resp.get("ok")):
        send(chat_id, caption, back_keyboard())


def quiz_start_comprehensive(chat_id, user_id, subject, timed=False):
    load_quizzes()
    pool = []
    for lesson in subject.get("lessons") or []:
        for question in QUIZZES.get(lesson.get("id")) or []:
            pool.append(question)
    if len(pool) < 5:
        send(chat_id, NO_QUIZ)
        return
    random.shuffle(pool)
    questions = pool[:20]
    _quiz_state[user_id] = {"subject": subject["id"], "lesson": "__all__",
                            "title": "امتحان بوقت" if timed else "امتحان شامل",
                            "questions": questions, "i": 0, "score": 0, "chat": chat_id}
    if timed:
        _quiz_state[user_id]["deadline"] = time.time() + 15 * 60
        send(chat_id, "⏱️ امتحان بوقت: %s\n%d سؤال — عندك ١٥ دقيقة. لما الوقت يخلص الامتحان بيقف لوحده."
             % (subject.get("name", ""), len(questions)))
    else:
        send(chat_id, "📝 امتحان شامل: %s\n%d سؤال عشوائي من كل الدروس، والتصحيح فوري."
             % (subject.get("name", ""), len(questions)))
    send_question(chat_id, user_id)


def cards_start(chat_id, user_id, subject):
    load_quizzes()
    items = []
    for lesson in (subject or {}).get("lessons") or []:
        for q in QUIZZES.get(lesson.get("id")) or []:
            opts = q.get("o") or []
            a = int(q.get("a", 0))
            if opts and 0 <= a < len(opts):
                items.append((q.get("q", ""), opts[a]))
    if not items:
        send(chat_id, NO_QUIZ)
        return
    random.shuffle(items)
    _cards[user_id] = {"items": items[:15], "i": 0}
    send_card(chat_id, user_id)


def send_card(chat_id, user_id):
    state = _cards.get(user_id)
    if not state or state["i"] >= len(state["items"]):
        _cards.pop(user_id, None)
        send(chat_id, "خلصت الكروت 🎴",
             {"inline_keyboard": [[{"text": "🎴 كروت تانية", "callback_data": "cards:feqh"}],
                                  [{"text": "🏠 الرئيسية", "callback_data": "home"}]]})
        return
    question, _ = state["items"][state["i"]]
    send(chat_id, "🎴 كارت %d من %d\n\n%s" % (state["i"] + 1, len(state["items"]), question),
         {"inline_keyboard": [[{"text": "👁️ اظهر الإجابة", "callback_data": "reveal"}]]})


def reveal_card(chat_id, message_id, user_id):
    state = _cards.get(user_id)
    if not state:
        edit(chat_id, message_id, "ابدأ الكروت من جديد من القايمة.", back_keyboard())
        return
    question, answer = state["items"][state["i"]]
    state["i"] += 1
    edit(chat_id, message_id, "🎴 %s\n\n✅ %s" % (question, answer),
         {"inline_keyboard": [[{"text": "التالي ➡️", "callback_data": "nextcard"}]]})


def errors_text(user_id):
    record = user_record(user_id)
    errors = record.get("errors") or []
    if not errors:
        return "📕 نوتة الأخطاء\n\nفاضية — مفيش أسئلة غلط فيها. كمل كده 💪"
    lines = ["📕 نوتة الأخطاء — %d سؤال" % len(errors), ""]
    for item in errors[-10:]:
        lines.append("❌ %s" % item.get("q", ""))
        lines.append("✅ %s" % item.get("answer", ""))
        lines.append("")
    return "\n".join(lines).strip()


def errors_keyboard(user_id):
    record = user_record(user_id)
    rows = []
    if record.get("errors"):
        rows.append([{"text": "📝 اختبرني فيهم", "callback_data": "errquiz"}])
    rows.append([{"text": "🏠 الرئيسية", "callback_data": "home"},
                 {"text": "🔙 رجوع", "callback_data": "home"}])
    return {"inline_keyboard": rows}


def quiz_start_whole(chat_id, user_id, limit=20, header=None):
    """امتحان من كل المنهج: اسئلة عشوائية من كل المواد."""
    load_quizzes()
    pool = []
    for subject in SUBJECTS:
        for lesson in subject.get("lessons") or []:
            for quiz in QUIZZES.get(lesson.get("id")) or []:
                if quiz.get("o"):
                    pool.append((subject, lesson, quiz))
    if len(pool) < 10:
        send(chat_id, NO_QUIZ)
        return
    random.shuffle(pool)
    picked, seen_lessons = [], set()
    for subject, lesson, quiz in pool:
        lesson_id = lesson.get("id") or ""
        if lesson_id in seen_lessons:
            continue
        seen_lessons.add(lesson_id)
        item = dict(quiz)
        item["lesson"] = lesson_id
        item["where"] = "%s — %s" % (subject.get("name", ""), lesson.get("title", ""))
        picked.append(item)
        if len(picked) >= limit:
            break
    if len(picked) < 5:
        picked = [dict(quiz, lesson=(lesson.get("id") or ""),
                       where="%s — %s" % (subject.get("name", ""), lesson.get("title", "")))
                  for subject, lesson, quiz in pool[:limit]]
    _quiz_state[user_id] = {"subject": (SUBJECTS[0]["id"] if SUBJECTS else ""),
                            "lesson": "__whole__", "title": "المنهج كله", "started": int(time.time()),
                            "questions": picked, "i": 0, "score": 0, "chat": chat_id}
    send(chat_id, header or
         ("\U0001F30D امتحان المنهج كله: %d سؤال من كل المواد، سؤال من كل درس."
          % len(picked)))
    send_question(chat_id, user_id)


def daily_key():
    return datetime.datetime.now(TZ).strftime("%Y-%m-%d")


def daily_questions():
    """نفس الـ٥ أسئلة لكل الطلبة طول اليوم، وبتتغير كل يوم."""
    load_quizzes()
    pool = []
    for subject in SUBJECTS:
        for lesson in subject.get("lessons") or []:
            lid = lesson.get("id")
            for quiz in QUIZZES.get(lid) or []:
                if quiz.get("o"):
                    pool.append((subject, lesson, quiz))
    if not pool:
        return []
    rnd = random.Random(daily_key())
    picked = rnd.sample(pool, min(5, len(pool)))
    out = []
    for subject, lesson, quiz in picked:
        item = dict(quiz)
        item["lesson"] = lesson.get("id")
        item["where"] = "%s — %s" % (subject.get("name", ""), lesson.get("title", ""))
        out.append(item)
    return out


def quiz_start_daily(chat_id, user_id):
    """تحدي اليوم: ٥ أسئلة ثابتة طول اليوم."""
    picked = daily_questions()
    if len(picked) < 3:
        send(chat_id, NO_QUIZ)
        return
    record = user_record(user_id)
    today = record.get("daily") or {}
    played = today.get("date") == daily_key()
    _quiz_state[user_id] = {"subject": (SUBJECTS[0]["id"] if SUBJECTS else ""),
                            "lesson": "__daily__", "title": "تحدي اليوم",
                            "questions": picked, "i": 0, "score": 0, "chat": chat_id}
    header = "\U0001F3AF تحدي النهاردة: ٥ أسئلة من المنهج، نفس الأسئلة لكل الطلبة لحد نص الليل."
    if played:
        header += "\nأحسن نتيجة ليك النهاردة: %d من %d — التحدي بيتحسب مرة واحدة في اليوم." % (
            int(today.get("score") or 0), int(today.get("total") or 5))
    send(chat_id, header)
    send_question(chat_id, user_id)


def quiz_start_mock(chat_id, user_id, count=30, minutes=30):
    """محاكاة امتحان: أسئلة من كل المواد، بوقت، زي الامتحان الحقيقي."""
    load_quizzes()
    pool = []
    for subject in SUBJECTS:
        for lesson in subject.get("lessons") or []:
            for quiz in QUIZZES.get(lesson.get("id")) or []:
                if quiz.get("o"):
                    pool.append(dict(quiz, lesson=lesson.get("id"),
                                     where="%s — %s" % (subject.get("name", ""),
                                                        lesson.get("title", ""))))
    if len(pool) < 10:
        send(chat_id, NO_QUIZ)
        return
    random.shuffle(pool)
    picked = pool[:count]
    _quiz_state[user_id] = {"subject": (SUBJECTS[0]["id"] if SUBJECTS else ""),
                            "lesson": "__mock__", "title": "محاكاة الامتحان",
                            "questions": picked, "i": 0, "score": 0,
                            "chat": chat_id, "deadline": time.time() + minutes * 60}
    send(chat_id, "🎓 محاكاة الامتحان: %d سؤال من كل المواد — عندك %d دقيقة.\n"
                  "زي الامتحان بالظبط: العداد فوق كل سؤال، ولما الوقت يخلص بيقف لوحده."
         % (len(picked), minutes))
    send_question(chat_id, user_id)


def quiz_start_subject_mixed(chat_id, user_id, subject, limit=None):
    """امتحان متنوع على المادة كلها بكل أنواع الأسئلة."""
    load_quizzes()
    load_types()
    mcq, tf, fill, match = [], [], [], []
    for lesson in subject.get("lessons") or []:
        lid = lesson.get("id")
        mcq += [dict(q, lesson=lid) for q in (QUIZZES.get(lid) or []) if q.get("o")]
        block = TYPES.get(lid) or {}
        tf += [{"type": "tf", "q": item[0], "o": ["صح", "غل"],
                "a": 0 if item[1] else 1, "lesson": lid}
               for item in (block.get("tf") or []) if item and item[0]]
        fill += [{"type": "fill", "q": item[0], "answers": [item[1]], "lesson": lid}
                 for item in (block.get("fill") or []) if item and item[0]]
        match += [{"type": "match", "pairs": [tuple(pair) for pair in pairs], "q": "",
                   "lesson": lid}
                  for pairs in (block.get("match") or []) if len(pairs) == 3]
    random.shuffle(mcq)
    random.shuffle(tf)
    random.shuffle(fill)
    random.shuffle(match)
    questions = mcq[:8] + tf[:4] + fill[:4] + match[:2]
    if len(questions) < 5:
        send(chat_id, NO_QUIZ)
        return
    random.shuffle(questions)
    total = sum(3 if q.get("type") == "match" else 1 for q in questions)
    _quiz_state[user_id] = {"subject": subject["id"], "lesson": "__all__",
                            "title": subject.get("name", ""), "questions": questions,
                            "i": 0, "score": 0, "total": total, "chat": chat_id}
    send(chat_id, "🧩 امتحان متنوع على %s: %d سؤال (اختيار + صح/غلط + أكمل + توصيل)."
         % (subject.get("name", ""), total))
    send_question(chat_id, user_id)


def quiz_start_lesson_mixed(chat_id, user_id, subject, index):
    """امتحان متنوع على درس واحد: اختيار + صح/غلط + أكمل + توصيل."""
    load_quizzes()
    load_types()
    lessons = subject.get("lessons") or []
    if index < 0 or index >= len(lessons):
        send(chat_id, NO_LESSON)
        return
    lesson = lessons[index]
    lid = lesson.get("id")
    mcq = [dict(q, lesson=lid) for q in (QUIZZES.get(lid) or []) if q.get("o")]
    block = TYPES.get(lid) or {}
    tf = [{"type": "tf", "q": item[0], "o": ["صح", "غل"],
           "a": 0 if item[1] else 1, "lesson": lid}
          for item in (block.get("tf") or []) if item and item[0]]
    fill = [{"type": "fill", "q": item[0], "answers": [item[1]], "lesson": lid}
            for item in (block.get("fill") or []) if item and item[0]]
    match = [{"type": "match", "pairs": [tuple(pair) for pair in pairs], "q": "",
              "lesson": lid}
             for pairs in (block.get("match") or []) if len(pairs) == 3]
    random.shuffle(mcq)
    random.shuffle(tf)
    random.shuffle(fill)
    random.shuffle(match)
    questions = mcq[:4] + tf[:2] + fill[:2] + match[:1]
    if len(questions) < 3:
        send(chat_id, NO_QUIZ)
        return
    random.shuffle(questions)
    total = sum(3 if q.get("type") == "match" else 1 for q in questions)
    _quiz_state[user_id] = {"subject": subject["id"], "lesson": lid,
                            "title": lesson.get("title", ""), "questions": questions,
                            "i": 0, "score": 0, "total": total, "chat": chat_id}
    send(chat_id, "🧩 امتحان متنوع: %s\n%d سؤال بأنواع مختلفة (اختيار + صح/غلط + أكمل + توصيل)."
         % (lesson.get("title", ""), total))
    send_question(chat_id, user_id)


def quiz_start_weak(chat_id, user_id, limit=10):
    """امتحان على أضعف ٣ دروس عند الطالب."""
    load_quizzes()
    rows = weak_lessons(user_id, limit=3)
    if not rows:
        send(chat_id, "مفيش دروس محتاجة مراجعة 👌 جرّب «🎓 محاكاة الامتحان».")
        return
    pool = []
    for row in rows:
        for quiz in QUIZZES.get(row["id"]) or []:
            if quiz.get("o"):
                pool.append(dict(quiz, lesson=row["id"]))
    if not pool:
        send(chat_id, NO_QUIZ)
        return
    random.shuffle(pool)
    picked = pool[:limit]
    subject = rows[0].get("subject") or (SUBJECTS[0]["id"] if SUBJECTS else "")
    _quiz_state[user_id] = {"subject": subject, "lesson": "__weak__",
                            "title": "أضعف دروسك", "questions": picked,
                            "i": 0, "score": 0, "chat": chat_id}
    send(chat_id, "🎯 امتحان على أضعف ٣ دروس عندك: %d سؤال.\n%s"
         % (len(picked), " + ".join(row["title"] for row in rows)))
    send_question(chat_id, user_id)


def quiz_start_from_errors(chat_id, user_id):
    record = user_record(user_id)
    items = record.get("errors") or []
    if not items:
        send(chat_id, "مفيش أخطاء تتدرب عليها 👌")
        return
    questions = [{"q": it.get("q", ""), "o": it.get("o") or [], "a": int(it.get("a", 0))}
                 for it in items if it.get("o")]
    if not questions:
        send(chat_id, "مفيش أسئلة كاملة في النوتة.")
        return
    random.shuffle(questions)
    _quiz_state[user_id] = {"subject": (items[0].get("subject") or ""), "lesson": "__errors__",
                            "title": "تدريب على الأخطاء", "questions": questions[:10],
                            "i": 0, "score": 0, "chat": chat_id}
    send(chat_id, "📝 تدريب على أخطائك: %d سؤال" % len(questions[:10]))
    send_question(chat_id, user_id)


def night_plan_text(user_id):
    record = user_record(user_id)
    done = record.get("lessons") or {}
    pool = []
    for subject in SUBJECTS:
        for index, lesson in enumerate(subject.get("lessons") or []):
            entry = done.get(lesson["id"]) or {}
            if not entry.get("done"):
                pool.append((int(entry.get("best") or 0), subject, index, lesson))
    if not pool:
        return "🌙 خطة ليلة الامتحان\n\nخلّصت كل الدروس 👏 راجع بالامتحان الشامل."
    pool.sort(key=lambda item: item[0])
    lines = ["🌙 خطة ليلة الامتحان (٣ أيام)", "",
             "أهم الدروس اللي محتاجة مراجعة، موزّعة على ٣ أيام:", ""]
    for day in range(3):
        chunk = pool[day * 5:(day + 1) * 5]
        if not chunk:
            break
        lines.append("اليوم %d:" % (day + 1))
        for _, subject, index, lesson in chunk:
            lines.append("• %s" % (lesson.get("title", "")))
        lines.append("")
    lines.append("كل يوم: افتح الدرس → راجع الملزمة → امتحان الدرس → شوف الفيديو.")
    return "\n".join(lines)


MATCH_LETTERS = ["أ", "ب", "ج", "د"]
MATCH_INDEX = {"ا": 0, "أ": 0, "ب": 1, "ج": 2, "د": 3, "a": 0, "b": 1, "c": 2, "d": 3}
AR_DIGITS = str.maketrans("١٢٣٤", "1234")


def quiz_start_match(chat_id, user_id, subject, only_lesson=None):
    load_quizzes()
    load_types()
    sets = []
    for lesson in (subject or {}).get("lessons") or []:
        lid = lesson.get("id") or ""
        if only_lesson and lid != only_lesson:
            continue
        for pairs in (TYPES.get(lid) or {}).get("match") or []:
            if len(pairs) == 3:
                sets.append([tuple(pair) for pair in pairs])
    needed = 1 if only_lesson else 2
    if len(sets) >= needed:
        random.shuffle(sets)
        rounds = [{"type": "match", "pairs": pairs, "q": ""} for pairs in sets[:needed]]
        _quiz_state[user_id] = {"subject": (subject or {}).get("id", ""),
                                "lesson": "__match__", "title": "توصيل",
                                "questions": rounds, "i": 0, "score": 0,
                                "total": 3 * needed, "chat": chat_id}
        send(chat_id, "🔗 توصيل: %s، كل مجموعة ٣ أسئلة و٣ إجابات.\n"
                      "اقرأ الأسئلة، وشوف الحرف اللي جنب الإجابة الصح، وابعتهالي."
             % ("مجموعة واحدة" if needed == 1 else "مجموعتان"))
        send_question(chat_id, user_id)
        return
    pool = []
    for lesson in (subject or {}).get("lessons") or []:
        for q in QUIZZES.get(lesson.get("id")) or []:
            opts = q.get("o") or []
            a = int(q.get("a", 0))
            qtext = (q.get("q") or "").strip()
            if opts and 0 <= a < len(opts) and 12 <= len(qtext) <= 80:
                pool.append((qtext, opts[a]))
    random.shuffle(pool)
    seen, pairs = set(), []
    for qtext, answer in pool:
        key = norm(answer)
        if not key or key in seen:
            continue
        seen.add(key)
        pairs.append((qtext, answer))
        if len(pairs) == 6:
            break
    if len(pairs) < 6:
        send(chat_id, NO_QUIZ)
        return
    rounds = [{"type": "match", "pairs": pairs[i:i + 3], "q": ""} for i in range(0, 6, 3)]
    _quiz_state[user_id] = {"subject": (subject or {}).get("id", ""), "lesson": "__match__",
                            "title": "توصيل", "questions": rounds, "i": 0,
                            "score": 0, "total": len(pairs), "chat": chat_id}
    send(chat_id, "🔗 توصيل: %d مجموعات، كل مجموعة ٣ أسئلة و٣ إجابات.\n"
                  "اقرأ الأسئلة، وشوف الحرف اللي جنب الإجابة الصح، وابعتهالي." % len(rounds))
    send_question(chat_id, user_id)


def check_match_answer(chat_id, user_id, text):
    state = _quiz_state.get(user_id)
    if not state:
        return
    index = state["i"]
    if index >= len(state["questions"]):
        finish_quiz(chat_id, user_id)
        return
    question = state["questions"][index]
    pairs = question.get("pairs") or []
    order = question.get("order") or list(range(len(pairs)))
    got = {}
    for match in re.finditer(r"([1-4])\s*[-–—:.]?\s*([أ-يa-dA-D])",
                             (text or "").translate(AR_DIGITS)):
        number = int(match.group(1)) - 1
        letter = MATCH_INDEX.get(match.group(2).lower())
        if letter is not None and 0 <= number < len(pairs):
            got[number] = letter
    correct, lines = 0, []
    for position, (qtext, answer) in enumerate(pairs):
        right = order.index(position)
        if got.get(position) == right:
            correct += 1
            lines.append("✅ %d صح" % (position + 1))
        else:
            lines.append("❌ %d الصح: %s — %s" % (position + 1, MATCH_LETTERS[right], answer))
            state.setdefault("wrong", []).append({"q": qtext, "right": answer})
    if correct < len(pairs):
        state.setdefault("wrong_q", []).append(dict(question))
        record = user_record(user_id)
        kinds = record.get("kinds") if isinstance(record.get("kinds"), dict) else {}
        kinds["match"] = int(kinds.get("match") or 0) + 1
        record["kinds"] = kinds
        save_progress()
    state["score"] += correct
    send(chat_id, "\n".join(lines))
    state["i"] = index + 1
    send_question(chat_id, user_id)


def quiz_start_typed(chat_id, user_id, subject, kind, only_lesson=None):
    load_quizzes()
    load_types()
    curated = typed_pool(subject, kind)
    if only_lesson:
        curated = [(lid, item) for lid, item in curated if lid == only_lesson]
    random.shuffle(curated)
    typed, seen_lessons = [], set()
    for lid, item in curated:
        if not only_lesson:
            if lid in seen_lessons:
                continue
            seen_lessons.add(lid)
        if kind == "tf":
            typed.append({"type": "tf", "q": item[0], "o": ["صح", "غل"],
                          "a": 0 if item[1] else 1, "lesson": lid})
        else:
            typed.append({"type": "fill", "q": item[0], "answers": [item[1]],
                          "lesson": lid})
        if len(typed) >= 10:
            break
    if typed:
        title = "صح/غلط" if kind == "tf" else "أكمل"
        _quiz_state[user_id] = {"subject": (subject or {}).get("id", ""),
                                "lesson": "__typed__", "title": title,
                                "questions": typed, "i": 0, "score": 0, "chat": chat_id}
        hint = ("اضغط صح أو غل." if kind == "tf"
                else "✍️ اكتب الكلمة الناقصة في رسالة.")
        send(chat_id, "📝 أسئلة %s: %d سؤال\n%s" % (title, len(typed), hint))
        send_question(chat_id, user_id)
        return
    pool = []
    for lesson in (subject or {}).get("lessons") or []:
        for q in QUIZZES.get(lesson.get("id")) or []:
            pool.append((lesson, q))
    if len(pool) < 5:
        send(chat_id, NO_QUIZ)
        return
    random.shuffle(pool)
    questions = []
    for lesson, q in pool:
        opts = q.get("o") or []
        a = int(q.get("a", 0))
        if not opts or not (0 <= a < len(opts)):
            continue
        correct = opts[a]
        if kind == "tf":
            if random.random() < 0.5:
                shown, answer = correct, 0
            else:
                wrong = [o for i, o in enumerate(opts) if i != a]
                if not wrong:
                    continue
                shown, answer = random.choice(wrong), 1
            questions.append({"type": "tf",
                              "q": "%s\n\n«%s»" % (q.get("q", ""), shown),
                              "o": ["صح", "غل"], "a": answer,
                              "lesson": lesson.get("id", "")})
        else:
            questions.append({"type": "fill", "q": q.get("q", ""),
                              "answers": [correct], "lesson": lesson.get("id", "")})
        if len(questions) >= 10:
            break
    if not questions:
        send(chat_id, NO_QUIZ)
        return
    title = "صح/غلط" if kind == "tf" else "أكمل"
    _quiz_state[user_id] = {"subject": (subject or {}).get("id", ""), "lesson": "__typed__",
                            "title": title, "questions": questions, "i": 0,
                            "score": 0, "chat": chat_id}
    hint = ("اضغط صح أو غل." if kind == "tf" else "✍️ اكتب الإجابة في رسالة.")
    send(chat_id, "📝 أسئلة %s: %d سؤال\n%s" % (title, len(questions), hint))
    send_question(chat_id, user_id)


def _strip_al(text):
    words = []
    for word in (text or "").split():
        if word.startswith("ال") and len(word) > 4:
            word = word[2:]
        words.append(word)
    return " ".join(words)


def check_fill_answer(chat_id, user_id, text):
    state = _quiz_state.get(user_id)
    if not state:
        return
    index = state["i"]
    if index >= len(state["questions"]):
        finish_quiz(chat_id, user_id)
        return
    question = state["questions"][index]
    answers = [norm(a) for a in (question.get("answers") or []) if a]
    guess = norm(text)
    short_guess, ok = _strip_al(guess), False
    for a in answers:
        short_answer = _strip_al(a)
        if guess == a or (short_guess and short_guess == short_answer):
            ok = True
            break
        if len(short_guess) >= 4 and short_answer and (
                short_guess in short_answer or short_answer in short_guess):
            ok = True
            break
    if ok:
        state["score"] += 1
        send(chat_id, "✅ صح")
    else:
        record = user_record(user_id)
        errors = [e for e in (record.get("errors") or []) if e.get("q") != question.get("q")]
        errors.append({"q": question.get("q", ""), "o": [answers[0] if answers else ""],
                       "a": 0, "answer": question.get("answers", [""])[0],
                       "subject": state.get("subject", "")})
        record["errors"] = errors[-40:]
        kinds = record.get("kinds") if isinstance(record.get("kinds"), dict) else {}
        kinds["fill"] = int(kinds.get("fill") or 0) + 1
        record["kinds"] = kinds
        save_progress()
        send(chat_id, "❌ الصح: " + (question.get("answers") or [""])[0])
        state.setdefault("wrong", []).append(
            {"q": question.get("q", ""),
             "right": (question.get("answers") or [""])[0]})
        state.setdefault("wrong_q", []).append(dict(question))
    state["i"] = index + 1
    send_question(chat_id, user_id)


def quiz_start_level(chat_id, user_id, subject):
    load_quizzes()
    pool = []
    for lesson in (subject or {}).get("lessons") or []:
        for q in QUIZZES.get(lesson.get("id")) or []:
            pool.append(q)
    if len(pool) < 5:
        send(chat_id, NO_QUIZ)
        return
    random.shuffle(pool)
    questions = pool[:10]
    _quiz_state[user_id] = {"subject": (subject or {}).get("id", ""), "lesson": "__level__",
                            "title": "تحديد المستوى", "questions": questions,
                            "i": 0, "score": 0, "chat": chat_id}
    send(chat_id, "🎯 تحديد المستوى: ١٠ أسئلة سريعة من المادة كلها.")
    send_question(chat_id, user_id)


def lesson_caption(subject, lesson):
    lines = [lesson.get("title") or "درس"]
    if lesson.get("section"):
        lines.append("📖 " + lesson["section"])
    if lesson.get("pages"):
        lines.append("📄 الصفحات: " + lesson["pages"])
    summary = [str(x).strip() for x in (lesson.get("summary") or []) if str(x).strip()]
    if summary:
        lines.append("")
        lines.append("⚡ أهم النقاط في المراجعة:" if lesson.get("kind") == "review"
                     else "⚡ ملخص سريع من الملزمة:")
        for item in summary[:5]:
            lines.append("• " + item)
    if lesson.get("kind") == "review":
        lines.append("📥 الملف كامل في الرسالة اللي تحت — نزّله وذاكره")
    elif lesson_video(lesson):
        lines.append("▶️ الفيديو: " + lesson_video(lesson))
    else:
        lines.append("▶️ الفيديو: لسه هينزل قريب")
    return "\n".join(lines)


def favorite_ids(record):
    """الدروس اللي الطالب حافظها في المفضلة."""
    return [item for item in (record.get("favs") or []) if isinstance(item, str)]


def favs_menu(chat_id, message_id, user_id):
    """شاشة المفضلة: الدروس اللي الطالب حطها عنده عشان يرجع لها."""
    record = user_record(user_id)
    rows, lines = [], []
    for lesson_id in favorite_ids(record):
        found = find_lesson(lesson_id)
        if not found:
            continue
        subject, index, lesson = found
        title = (lesson.get("title") or "").strip()
        short = title if len(title) <= 34 else title[:34].rsplit(" ", 1)[0] + "…"
        rows.append([{"text": "📖 " + short,
                      "callback_data": "l:%s:%d" % (subject["id"], index)}])
        label = (subject.get("emoji") or "") + " " + (subject.get("name") or "")
        lines.append("• %s — %s" % (title, label.strip()))
    if not rows:
        text = ("📌 المفضلة\n\nلسه مفيش دروس محفوظة.\n"
                "افتح أي درس ودوس «📌 ضيف للمفضلة» وهتلاقيه هنا.")
    else:
        text = "📌 المفضلة\n\n" + "\n".join(lines) + "\n\nدوس على أي درس يفتح تاني."
    rows.append([{"text": "🏠 الرئيسية", "callback_data": "home"},
                 {"text": "🔙 رجوع", "callback_data": "more"}])
    edit(chat_id, message_id, with_footer(text), {"inline_keyboard": rows})


def lesson_buttons(subject, lesson, index, user_id=None):
    load_types()
    rows = []
    if QUIZZES.get(lesson.get("id")):
        rows.append([{"text": "📝 امتحان الدرس (١٠ أسئلة)",
                      "callback_data": "q:%s:%d" % (subject["id"], index)}])
        rows.append([{"text": "⏱️ امتحان الدرس بوقت (١٠ دقايق)",
                      "callback_data": "lqt:%s:%d" % (subject["id"], index)}])
    block_mix = TYPES.get(lesson.get("id")) or {}
    if block_mix.get("tf") or block_mix.get("fill") or block_mix.get("match"):
        rows.append([{"text": "🧩 امتحان متنوع (كل الأنواع)",
                      "callback_data": "lmix:%s:%d" % (subject["id"], index)}])
    block = TYPES.get(lesson.get("id")) or {}
    if block.get("tf") or block.get("fill") or block.get("match"):
        rows.append([{"text": "🧪 اختبرني في الدرس ده",
                      "callback_data": "lq:%s:%d" % (subject["id"], index)}])
    rows.append([{"text": "✅ حفظت الدرس ده",
                  "callback_data": "mem:%s:%d" % (subject["id"], index)}])
    saved = (user_id is not None
             and (lesson.get("id") or "") in favorite_ids(user_record(user_id)))
    rows.append([{"text": ("📌 في المفضلة — شيله" if saved else "📌 ضيف للمفضلة"),
                  "callback_data": "fav:%s:%d" % (subject["id"], index)}])
    if lesson_pdf_path(lesson):
        rows.append([{"text": "📥 ابعتلي الملزمة PDF",
                      "callback_data": "lpdf:%s:%d" % (subject["id"], index)}])
    video_url = lesson_video(lesson)
    if video_url:
        rows.append([{"text": lesson_video_label(lesson), "url": video_url},
                     {"text": "📤 ابعت لأصحابك", "url": SHARE_URL}])
    else:
        rows.append([{"text": "📤 ابعت لأصحابك", "url": SHARE_URL}])
    rows.append([{"text": "🏠 الرئيسية", "callback_data": "home"},
                 {"text": "🔙 رجوع", "callback_data": "s:" + subject["id"]}])
    return {"inline_keyboard": rows}


def send_lesson(chat_id, subject, index, user_id):
    load_quizzes()
    lessons = subject.get("lessons") or []
    if index < 0 or index >= len(lessons):
        send(chat_id, NO_LESSON, back_keyboard())
        return
    lesson = lessons[index]
    caption = lesson_caption(subject, lesson)
    keyboard = lesson_buttons(subject, lesson, index, user_id)
    record = user_record(user_id)
    touch_streak(record)
    opens = record.get("opens") or {}
    opens[lesson.get("id", "")] = int(opens.get(lesson.get("id", "")) or 0) + 1
    record["opens"] = opens
    record["last"] = int(time.time())
    save_progress()
    cover = os.path.join(ASSETS, "lessons", "%s.png" % lesson.get("id", ""))
    pdf = os.path.join(ASSETS, "pdfs", "%s.pdf" % lesson.get("id", ""))
    has_cover = os.path.exists(cover)
    if os.path.exists(pdf):
        resp = send_document(chat_id, pdf, caption, keyboard,
                             thumb_path=cover if has_cover else None)
        if resp and resp.get("ok"):
            return
    if has_cover:
        resp = send_photo(chat_id, cover, caption, keyboard,
                          cache_key="cover-" + str(lesson.get("id", "")))
        if resp and resp.get("ok"):
            return
    send(chat_id, caption, keyboard)


# ------------------------------------------------------------------------ quiz
def quiz_start(chat_id, user_id, subject, index, timed=False):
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
    if timed:
        _quiz_state[user_id]["deadline"] = time.time() + 10 * 60
        send(chat_id, "⏱️ امتحان بوقت: %s\n%d أسئلة — عندك ١٠ دقايق. لما الوقت يخلص الامتحان بيقف لوحده."
             % (lesson.get("title", ""), len(questions)))
    else:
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
    deadline = state.get("deadline")
    if deadline and time.time() > deadline:
        state["expired"] = True
        finish_quiz(chat_id, user_id)
        return
    question = questions[index]
    lines = ["سؤال %d من %d" % (index + 1, len(questions)), "", question.get("q", "")]
    if deadline:
        left = max(0, int(deadline - time.time()))
        lines.insert(0, "⏱️ فاضل %d:%02d" % (left // 60, left % 60))
    if question.get("type") == "match":
        pairs = question.get("pairs") or []
        order = list(range(len(pairs)))
        random.shuffle(order)
        question["order"] = order
        body = ["🔗 وصّل كل سؤال بإجابته:", ""]
        for position, (qtext, _answer) in enumerate(pairs):
            body.append("%d) %s" % (position + 1, qtext))
        body.append("")
        body.append("الإجابات:")
        for position, source in enumerate(order):
            body.append("%s) %s" % (MATCH_LETTERS[position], pairs[source][1]))
        body.append("")
        body.append("اكتب كل رقم والحرف اللي جنبه، مثال: 1-ب 2-أ 3-ج")
        state["await_text"] = True
        send(chat_id, "\n".join(body))
        return
    if question.get("type") == "fill":
        state["await_text"] = True
        send(chat_id, "\n".join(lines) + "\n\n✍️ اكتب الإجابة في رسالة.",
             {"inline_keyboard": [[{"text": "🤷 مش عارف", "callback_data": "skip"}]]})
        return
    keyboard = []
    for position, option in enumerate(question.get("o") or []):
        keyboard.append([{"text": option, "callback_data": "a:%d" % position}])
    send(chat_id, "\n".join(lines), {"inline_keyboard": keyboard})


_EXPLAIN_STOP = {"على", "إلى", "عن", "أن", "هو", "هي", "التي", "الذي", "مع", "أو",
                 "ثم", "قد", "كل", "بين", "عند", "فيه", "فيها", "هذا", "هذه", "ذلك",
                 "مما", "لأن", "حتى", "لكن", "وهو", "وهي", "ولا", "وما", "كما"}


def _explain_words(text):
    return {word for word in norm(text).split()
            if len(word) >= 4 and word not in _EXPLAIN_STOP}


def explain_answer(lesson_id, question, right):
    """سبب الإجابة الصح من نصوص الملزمة نفسها بس، ومن غير تأليف."""
    lesson = None
    for subject in SUBJECTS:
        for item in subject.get("lessons") or []:
            if lesson_id and item.get("id") == lesson_id:
                lesson = item
                break
        if lesson:
            break
    text = "%s %s" % (question.get("q") or "", right or "")
    qnorm = norm(question.get("q") or "")
    qwords = _explain_words(text)
    for pairs in (TYPES.get(lesson_id) or {}).get("match") or []:
        for pair in pairs:
            term, definition = pair[0], pair[1]
            tkey = norm(term)
            if len(tkey) >= 3 and tkey in qnorm:
                return "«%s»: %s" % (term, definition)
    entry = TYPES.get(lesson_id) or {}
    statements = [item[0] for item in (entry.get("tf") or []) if item and item[0]]
    statements += [item[0].replace("___", (item[1] if len(item) > 1 else ""))
                   for item in (entry.get("fill") or []) if item and item[0]]
    terms = [norm(pair[0]) for pairs in (entry.get("match") or [])
             for pair in pairs if pair and pair[0] and len(norm(pair[0])) >= 3]
    asked = {term for term in terms if term in qnorm}
    qonly = _explain_words(question.get("q") or "")
    best, best_score = "", 0
    for line in statements:
        lwords = _explain_words(line)
        score = len(lwords & qwords)
        if score <= best_score:
            continue
        lkey = norm(line)
        # لو السطر بيتكلم عن مصطلح تاني غير اللي السؤال بيسأل عنه، منعرضهوش
        if asked and any(term in lkey for term in terms if term not in asked):
            continue
        # لازم السؤال نفسه يكون متغطي في السطر، مش كلمة أو اتنين بس
        if qonly:
            covered = sum(1 for word in qonly
                          if word in lwords
                          or any(word.startswith(other) or other.startswith(word)
                                 for other in lwords if len(other) >= 4))
            if covered < 2 or covered < 0.75 * len(qonly):
                continue
        best, best_score = line, score
    if best and best_score >= 2:
        return "من الملزمة: %s" % best
    if lesson:
        best, best_score = "", 0
        for line in lesson.get("summary") or []:
            score = len(_explain_words(line) & qwords)
            if score > best_score:
                best, best_score = line, score
        if best and best_score >= 2:
            return "من خريطة الدرس: %s" % best
    return ""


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
        state.setdefault("wrong", []).append({"q": question.get("q", ""),
                                              "right": right})
        state.setdefault("wrong_q", []).append(dict(question))
        record = user_record(user_id)
        errors = [e for e in (record.get("errors") or []) if e.get("q") != question.get("q")]
        errors.append({"q": question.get("q", ""), "o": options, "a": correct,
                       "answer": right, "subject": state.get("subject", "")})
        record["errors"] = errors[-40:]
        kinds = record.get("kinds") if isinstance(record.get("kinds"), dict) else {}
        kinds["mcq"] = int(kinds.get("mcq") or 0) + 1
        record["kinds"] = kinds
        save_progress()
    # close the answered question so the buttons can't be pressed twice
    closed = ("سؤال %d من %d — %s\n\nإجابتك: %s"
              % (index + 1, len(questions), question.get("q", ""),
                 options[choice] if choice < len(options) else ""))
    note = (question.get("why") or "").strip() or explain_answer(
        question.get("lesson") or state.get("lesson") or "",
        question, options[correct] if correct < len(options) else "")
    markup = None
    if note:
        closed += "\n\n💡 ليه؟ " + note
    else:
        found = find_lesson(question.get("lesson") or state.get("lesson") or "")
        if found and (found[2].get("pdf") or "").strip():
            label = "📄 الملزمة"
            if found[2].get("pages"):
                pages = str(found[2]["pages"]).strip()
                label += " — " + (pages if pages.startswith("ص") else "صفحة " + pages)
            markup = {"inline_keyboard": [[{"text": label,
                                            "url": found[2]["pdf"].strip()}]]}
    edit(chat_id, message_id, closed, markup)
    if state.get("adaptive"):
        if choice == correct:
            state["right_streak"] = int(state.get("right_streak") or 0) + 1
            state["wrong_streak"] = 0
        else:
            state["wrong_streak"] = int(state.get("wrong_streak") or 0) + 1
            state["right_streak"] = 0
        if state["wrong_streak"] >= 3:
            state["questions"] = state["questions"][:index + 1]
        elif state.get("pool"):
            state["questions"].append(state["pool"].pop(0))
    state["i"] = index + 1
    send_question(chat_id, user_id)


def finish_quiz(chat_id, user_id):
    state = _quiz_state.pop(user_id, None)
    if not state:
        return
    subject = find_subject(state["subject"])
    lessons = (subject or {}).get("lessons") or []
    lesson = next((item for item in lessons if item.get("id") == state["lesson"]), None)
    total = state.get("total") or len(state["questions"])
    score = state["score"]
    if subject and lesson:
        record_result(user_id, subject, lesson, score, total)
    elif subject:
        record = user_record(user_id)
        if score >= POINTS_MIN and state.get("lesson") != "__daily__":
            record["points"] = int(record.get("points") or 0) + score
        touch_streak(record)
        save_progress()
    passed = score >= math.ceil(total * PASS_RATIO)
    if state.get("lesson") == "__mock__":
        record = user_record(user_id)
        prev = record.get("mock") or {}
        record["mock"] = {"best": max(int(prev.get("best") or 0), score),
                          "total": total,
                          "attempts": int(prev.get("attempts") or 0) + 1,
                          "last": int(time.time())}
        save_progress()
    lines = [
        "خلصت الامتحان 🎉" if not state.get("expired") else "خلص الوقت ⏱️",
        "",
        "نتيجتك: %d من %d" % (score, total),
        (("عديت ✅" if lesson is None else "عديت ✅ الدرس اتحسب في تقدمك.") if passed
         else "لسه محتاج %d صح عشان تعدي. راجع الملزمة وجرب تاني."
         % math.ceil(total * PASS_RATIO)),
    ]
    if state.get("lesson") == "__mock__":
        mock = user_record(user_id).get("mock") or {}
        lines.append("")
        lines.append("🎓 أحسن محاكاة عندك: %d من %d (المحاولة رقم %d)."
                     % (int(mock.get("best") or 0), int(mock.get("total") or total),
                        int(mock.get("attempts") or 1)))
    if state.get("lesson") == "__daily__":
        record = user_record(user_id)
        prev = record.get("daily") or {}
        key = daily_key()
        first_today = prev.get("date") != key
        best = max(int(prev.get("score") or 0), score) if not first_today else score
        record["daily"] = {"date": key, "score": best, "total": total,
                           "plays": (0 if first_today else int(prev.get("plays") or 0)) + 1}
        if first_today and score >= 3:
            record["points"] = int(record.get("points") or 0) + 3
        save_progress()
        lines.append("")
        lines.append("\U0001F3AF تحدي النهاردة: %d من %d — %s" % (
            score, total, "كمّل كده" if passed else "جرّبه تاني، التحدي بيتحسب مرة واحدة"))
        lines.append("أحسن نتيجة ليك النهاردة: %d من %d." % (best, total))
    if state.get("lesson") in ("__whole__", "__mock__", "__adaptive__"):
        lines += quiz_breakdown(state)
    wrong = state.get("wrong") or []
    if wrong:
        lines.append("")
        lines.append("❌ راجع دول:")
        for item in wrong[:5]:
            lines.append("• %s" % (item.get("q") or "")[:70])
            lines.append("   الصح: %s" % (item.get("right") or ""))
        if len(wrong) > 5:
            lines.append("• وفيه %d كمان في نوتة الأخطاء 📕" % (len(wrong) - 5))
    record = user_record(user_id)
    if state.get("lesson") == "__level__":
        lines.append("مستواك: %s" % ("ممتاز 🎯 ابدأ بالامتحانات الشاملة"
                                     if score >= 8 else "كويس، ابدأ بأول درس وامشي بالترتيب 📚"))
    bump_day(record, quizzes=1)
    started = int(state.get("started") or 0)
    if started and score:
        spent = max(1, int(time.time()) - started)
        per_q = max(1, int(round(spent / max(score, 1))))
        speeds = record.get("speeds") if isinstance(record.get("speeds"), list) else []
        speeds.append(per_q)
        record["speeds"] = speeds[-30:]
    check_quests(record, chat_id)
    if state.get("lesson") == "__whole__":
        mine = record.get("challenge_mine") or {}
        record["challenge_mine"] = {"best": max(int(mine.get("best") or 0), score),
                                    "total": total}
        report_challenge(user_id, score, total)
    new_badges = grant_badges(record)
    lines += ["", "🏅 نقاطك: %d • ستريكك: 🔥 %d يوم"
              % (int(record.get("points") or 0), int(record.get("streak") or 0)),
              level_line(record)]
    check_goal(record, chat_id)
    if new_badges:
        lines += ["", "🎖️ شارات جديدة: " + " ".join(new_badges)]
    keyboard = {"inline_keyboard": []}
    wrong_q = state.get("wrong_q") or []
    if wrong_q:
        _redo[user_id] = wrong_q
        keyboard["inline_keyboard"].append(
            [{"text": "🔁 عيد اللي غلطت فيه (%d)" % len(wrong_q), "callback_data": "redo"}])
    if subject and lesson:
        index = lessons.index(lesson)
        keyboard["inline_keyboard"].append(
            [{"text": "🔁 أعد الامتحان", "callback_data": "q:%s:%d" % (subject["id"], index)},
             {"text": "📚 الدروس", "callback_data": "s:" + subject["id"]}])
        video_url = lesson_video(lesson)
        if video_url and not passed:
            keyboard["inline_keyboard"].append(
                [{"text": "▶️ اتفرج على شرح الدرس", "url": video_url}])
    elif subject:
        keyboard["inline_keyboard"].append(
            [{"text": "🔁 أعد الشامل", "callback_data": "ex:" + subject["id"]},
             {"text": "📚 الدروس", "callback_data": "s:" + subject["id"]}])
    keyboard["inline_keyboard"].append(
        [{"text": "🏆 لوحة الشرف", "callback_data": "board"},
         {"text": "📊 تقدمي", "callback_data": "prog"}])
    share_text = "خلصت %d من %d في «%s» على بوت مراجعات ازهر Goo" % (
        score, total, state.get("title") or "المراجعة")
    keyboard["inline_keyboard"].append(
        [{"text": "📤 شارك نتيجتك",
          "url": "https://t.me/share/url?url=" + urllib.parse.quote(CHANNEL_URL, safe="")
                 + "&text=" + urllib.parse.quote(share_text, safe="")}])
    keyboard["inline_keyboard"].append([{"text": "🏠 الرئيسية", "callback_data": "home"}])
    typing(chat_id)
    send(chat_id, "\n".join(lines), keyboard)


# ------------------------------------------------------------- growth system
# نظام XP ومستويات + هدف يومي + ملاحظات + تجميد ستريك + مؤقت مذاكرة + تحدي صديق
LEVEL_TITLES = ["مبتدئ", "مجتهد", "مذاكر", "شاطر", "متمكن",
                "متفوق", "نجم", "بطل", "عبقري", "أسطورة"]


def xp_of(record):
    return int(record.get("xp") or 0)


def level_info(xp):
    level, floor, need = 1, 0, 100
    while xp >= need and level < 99:
        level += 1
        floor = need
        need = floor + 100 + 50 * (level - 1)
    return level, floor, need


def level_title(level):
    return LEVEL_TITLES[min(max(level - 1, 0), len(LEVEL_TITLES) - 1)]


def level_line(record):
    xp = xp_of(record)
    level, floor, need = level_info(xp)
    span = max(need - floor, 1)
    filled = max(0, min(10, int(round((xp - floor) * 10.0 / span))))
    bar = "▰" * filled + "▱" * (10 - filled)
    return "⭐ المستوى %d — %s %s (%d/%d XP)" % (level, level_title(level), bar, xp, need)


def add_xp(record, amount, subject=None):
    amount = int(amount or 0)
    if amount <= 0:
        return xp_of(record), False
    before = level_info(xp_of(record))[0]
    record["xp"] = xp_of(record) + amount
    if subject:
        subj = record.get("subj_xp")
        if not isinstance(subj, dict):
            subj = {}
        subj[subject] = int(subj.get(subject) or 0) + amount
        record["subj_xp"] = subj
    after = level_info(record["xp"])[0]
    return record["xp"], after > before


def today_str():
    return datetime.datetime.now(TZ).date().isoformat()


def day_bucket(record):
    days = record.get("days")
    if not isinstance(days, dict):
        days = {}
    today = today_str()
    bucket = days.get(today)
    if not isinstance(bucket, dict):
        bucket = {}
    for key in ("xp", "files", "quizzes", "mins"):
        bucket[key] = int(bucket.get(key) or 0)
    days[today] = bucket
    if len(days) > 40:
        for old in sorted(days)[:-40]:
            days.pop(old, None)
    record["days"] = days
    return bucket


def bump_day(record, xp=0, files=0, quizzes=0, mins=0):
    bucket = day_bucket(record)
    bucket["xp"] += int(xp)
    bucket["files"] += int(files)
    bucket["quizzes"] += int(quizzes)
    bucket["mins"] += int(mins)
    return bucket


def goal_target(record):
    return max(0, int(record.get("goal") or 0))


def goal_line(record):
    target = goal_target(record)
    bucket = day_bucket(record)
    if not target:
        return "🎯 هدف اليوم: مش محدد — حدد هدف XP يومي وأنا أحاسبك عليه."
    pct = min(100, int(round(bucket["xp"] * 100.0 / max(target, 1))))
    return "🎯 هدف اليوم: %d/%d XP (%d%%)%s" % (
        bucket["xp"], target, pct, " ✅ خلصته" if bucket["xp"] >= target else "")


def check_goal(record, chat_id=None):
    """بيرجع True لو الهدف خلص دلوقتي (بونص مرة واحدة في اليوم)."""
    target = goal_target(record)
    if not target or chat_id is None:
        return False
    bucket = day_bucket(record)
    if bucket["xp"] < target or record.get("goal_paid") == today_str():
        return False
    record["goal_paid"] = today_str()
    record["goal_days"] = int(record.get("goal_days") or 0) + 1
    add_xp(record, 25)
    bucket["xp"] += 25
    save_progress()
    try:
        send(chat_id, "🎯 هدف النهاردة خلص! خد ٢٥ XP بونص.\n%s" % level_line(record))
    except Exception:
        pass
    return True


FREEZE_COST = 150
FREEZE_MAX = 3


def freeze_count(record):
    return max(0, int(record.get("freeze") or 0))


def buy_freeze(record):
    if freeze_count(record) >= FREEZE_MAX:
        return False, "عندك %d تجميد بالفعل (الحد الأقصى %d)." % (FREEZE_MAX, FREEZE_MAX)
    if xp_of(record) < FREEZE_COST:
        return False, "محتاج %d XP، عندك %d بس." % (FREEZE_COST, xp_of(record))
    record["xp"] = xp_of(record) - FREEZE_COST
    record["freeze"] = freeze_count(record) + 1
    save_progress()
    return True, "اتعمل تجميد للستريك ❄️ (عندك %d)." % freeze_count(record)


def notes_of(record):
    notes = record.get("notes")
    if not isinstance(notes, dict):
        notes = {}
    return notes


def note_count(record):
    return len(notes_of(record))


def timer_state(record):
    timer = record.get("timer")
    if not isinstance(timer, dict) or not timer.get("end"):
        return None
    return timer


def timer_text(record):
    timer = timer_state(record)
    if not timer:
        return "⏱️ مفيش جلسة مذاكرة شغالة."
    left = int(timer.get("end") or 0) - int(time.time())
    if left <= 0:
        return "⏱️ الجلسة خلصت — استلم مكافأتك."
    return "⏱️ فاضل %d دقيقة و%d ثانية في جلسة %d دقيقة." % (
        left // 60, left % 60, int(timer.get("mins") or 25))


def start_timer(record, minutes):
    record["timer"] = {"end": int(time.time()) + minutes * 60,
                       "mins": int(minutes),
                       "start": int(time.time())}
    save_progress()


def finish_timer(record, chat_id=None):
    timer = timer_state(record)
    if not timer:
        return False
    minutes = int(timer.get("mins") or 25)
    record.pop("timer", None)
    add_xp(record, 10 + minutes // 5)
    bump_day(record, mins=minutes, xp=10 + minutes // 5)
    record["timer_done"] = int(record.get("timer_done") or 0) + 1
    log_session(record, "جلسة مؤقت", minutes)
    check_quests(record, chat_id)
    save_progress()
    if chat_id:
        try:
            send(chat_id, "⏱️ خلصت جلسة %d دقيقة مذاكرة! خد %d XP.\n%s"
                 % (minutes, 10 + minutes // 5, level_line(record)))
        except Exception:
            pass
    return True


def timer_tick():
    while True:
        time.sleep(30)
        try:
            now = int(time.time())
            changed = False
            for key, record in list(PROGRESS.items()):
                if not isinstance(record, dict):
                    continue
                timer = timer_state(record)
                if not timer or int(timer.get("end") or 0) > now:
                    continue
                minutes = int(timer.get("mins") or 25)
                record.pop("timer", None)
                add_xp(record, 10 + minutes // 5)
                bump_day(record, mins=minutes, xp=10 + minutes // 5)
                record["timer_done"] = int(record.get("timer_done") or 0) + 1
                changed = True
                try:
                    send(int(key), "⏱️ خلصت جلسة %d دقيقة مذاكرة! خد %d XP.\n%s"
                         % (minutes, 10 + minutes // 5, level_line(record)))
                except Exception:
                    pass
            if changed:
                save_progress(full=True)
        except Exception as exc:
            print("timer loop error: %s" % type(exc).__name__, flush=True)


def weekly_recap_text(record):
    days = record.get("days") if isinstance(record.get("days"), dict) else {}
    today = datetime.datetime.now(TZ).date()
    this_week, last_week = [], []
    for offset in range(14):
        day = today - datetime.timedelta(days=offset)
        bucket = days.get(day.isoformat()) or {}
        row = (day, int(bucket.get("xp") or 0), int(bucket.get("files") or 0),
               int(bucket.get("quizzes") or 0), int(bucket.get("mins") or 0))
        if offset < 7:
            this_week.append(row)
        else:
            last_week.append(row)
    tw_xp = sum(row[1] for row in this_week)
    lw_xp = sum(row[1] for row in last_week)
    lines = ["📆 تقرير أسبوعك", "",
             "⭐ XP: %d" % tw_xp,
             "📚 ملفات خلصتها: %d" % sum(row[2] for row in this_week),
             "📝 امتحانات: %d" % sum(row[3] for row in this_week),
             "⏱️ دقايق مذاكرة: %d" % sum(row[4] for row in this_week)]
    best = max(this_week, key=lambda row: row[1]) if this_week else None
    if best and best[1]:
        lines.append("🏅 أحسن يوم: %s (%d XP)" % (best[0].strftime("%m-%d"), best[1]))
    diff = tw_xp - lw_xp
    if lw_xp:
        lines.append("📈 مقارنة بالأسبوع اللي فات: %s%d XP" % ("+" if diff >= 0 else "", diff))
    else:
        lines.append("📈 أول أسبوع ليك بأرقام — كمّل.")
    lines += ["", level_line(record), "🔥 الستريك: %d يوم" % int(record.get("streak") or 0)]
    return "\n".join(lines)


def subject_stats(key, user_id):
    section = find_section(key)
    if not section:
        return None
    record = user_record(user_id)
    done = [item for item in section["items"] if lib_item_done(record, item)]
    total = section["nf"] or len(section["items"])
    notes = [n for n in notes_of(record).values()
             if isinstance(n, dict) and n.get("subject") == key]
    subj_xp = (record.get("subj_xp") or {}).get(key) or 0
    nxt = next((item for item in section["items"] if not lib_item_done(record, item)), None)
    return {"section": section, "done": len(done), "total": total,
            "notes": len(notes), "xp": int(subj_xp), "next": nxt}


def subject_dash_text(key, user_id):
    stats = subject_stats(key, user_id)
    if not stats:
        return None, None
    section = stats["section"]
    pct = int(round(stats["done"] * 100.0 / max(stats["total"], 1)))
    lines = ["📊 لوحة %s" % section["n"], "",
             "📚 خلصت %d من %d ملف (%d%%)" % (stats["done"], stats["total"], pct),
             "▶️ فيديوهات المادة: %d" % section["nv"],
             "📄 صفحات: %d" % section["np"],
             "⭐ XP من المادة: %d" % stats["xp"],
             "📝 ملاحظاتك: %d" % stats["notes"]]
    if stats["next"]:
        lines += ["", "➡️ اللي بعده: %s" % stats["next"]["t"]]
    else:
        lines += ["", "🎉 خلصت كل ملفات المادة."]
    rows = [[{"text": "📚 ملفات المادة", "callback_data": "lb:" + key},
             {"text": "▶️ الفيديوهات", "callback_data": "lbv:" + key}]]
    if stats["next"]:
        index = section["items"].index(stats["next"])
        rows.insert(0, [{"text": "➡️ افتح اللي بعده",
                         "callback_data": "lbi:%s:%d" % (key, index)}])
    rows.append([{"text": "🎮 مركز التقدم", "callback_data": "hub"},
                 {"text": "🏠 الرئيسية", "callback_data": "home"}])
    return "\n".join(lines), {"inline_keyboard": rows}


def invite_link(user_id):
    return ("https://t.me/AzharGoo2027Bot?start=ref_%s" % user_id)


def reward_invite(inviter, friend_id, friend_name):
    record = user_record(inviter)
    record["invited"] = int(record.get("invited") or 0) + 1
    add_xp(record, 50)
    record["points"] = int(record.get("points") or 0) + 10
    ids = record.get("invited_ids")
    if not isinstance(ids, list):
        ids = []
    if friend_id not in ids:
        ids.append(friend_id)
    record["invited_ids"] = ids[-200:]
    save_progress()
    try:
        send(int(inviter), "🤝 %s دخل البوت بلينك! خد ٥٠ XP و١٠ نقاط.\n%s"
             % (friend_name or "صاحبك", level_line(record)))
    except Exception:
        pass


def refs_board(limit=10):
    rows = []
    for key, record in PROGRESS.items():
        if not isinstance(record, dict):
            continue
        count = int(record.get("invited") or 0)
        if count:
            rows.append((count, record.get("name") or key))
    rows.sort(reverse=True)
    return rows[:limit]


BADGES2 = {
    "xp1000": ("⭐ ١٠٠٠ XP", lambda r: xp_of(r), 1000),
    "lvl5": ("🎖️ المستوى ٥", lambda r: level_info(xp_of(r))[0], 5),
    "files30": ("📚 ٣٠ ملف", lambda r: sum(1 for e in (r.get("lessons") or {}).values()
                                          if e.get("done")), 30),
    "quiz50": ("📝 ٥٠ امتحان", lambda r: len(r.get("history") or []), 50),
    "notes5": ("📒 ٥ ملاحظات", lambda r: note_count(r), 5),
    "timer10": ("⏱️ ١٠ جلسات مذاكرة", lambda r: int(r.get("timer_done") or 0), 10),
    "goal7": ("🎯 ٧ أيام هدف", lambda r: int(r.get("goal_days") or 0), 7),
    "invite10": ("🤝 ١٠ أصحاب", lambda r: int(r.get("invited") or 0), 10),
}


def hub_screen(chat_id, message_id, user_id):
    record = user_record(user_id)
    bucket = day_bucket(record)
    lines = ["🎮 مركز التقدم", "", level_line(record),
             "🏅 النقاط: %d · 🔥 الستريك: %d يوم (أحسن %d)"
             % (int(record.get("points") or 0), int(record.get("streak") or 0),
                int(record.get("best_streak") or 0)),
             goal_line(record),
             "⏱️ دقايق النهاردة: %d · 📚 ملفات: %d · 📝 امتحانات: %d"
             % (bucket["mins"], bucket["files"], bucket["quizzes"]),
             "❄️ تجميدات الستريك: %d · 📒 ملاحظات: %d · 🤝 أصحاب: %d"
             % (freeze_count(record), note_count(record), int(record.get("invited") or 0))]
    timer = timer_state(record)
    if timer:
        lines += ["", timer_text(record)]
    rows = [
        [{"text": "🎯 هدف اليوم", "callback_data": "goal"},
         {"text": "⏱️ مؤقت مذاكرة", "callback_data": "tmr"}],
        [{"text": "📒 ملاحظاتي", "callback_data": "nlist"},
         {"text": "❄️ تجميد الستريك", "callback_data": "frz"}],
        [{"text": "📆 تقرير أسبوعي", "callback_data": "recap"},
         {"text": "🏅 خزنة الشارات", "callback_data": "bgx"}],
        [{"text": "🎯 مهام النهاردة", "callback_data": "quests"},
         {"text": "🧠 امتحان تكيفي", "callback_data": "adq"}],
        [{"text": "🏁 خطة آخر ٣ أيام", "callback_data": "spr"},
         {"text": "🎯 رشّحلي أذاكر إيه", "callback_data": "rec"}],
        [{"text": "🔬 تشخيصي", "callback_data": "diag"}],
        [{"text": "🗓️ خطتي الذكية", "callback_data": "splan"},
         {"text": "📅 تواريخ الامتحانات", "callback_data": "xdates"}],
        [{"text": "📈 أرقامي", "callback_data": "records"},
         {"text": "🏅 مكانك بين الطلبة", "callback_data": "cmp"}],
        [{"text": "🔔 الإشعارات", "callback_data": "nt"},
         {"text": "🤝 تحدياتك", "callback_data": "chboard"}],
        [{"text": "👥 غرفة مذاكرة", "callback_data": "room"},
         {"text": "🗂️ أرشيف جلساتي", "callback_data": "sess"}],
        [{"text": "🔁 مراجعاتي", "callback_data": "rv"}],
        [{"text": "🏆 متصدرو المواد", "callback_data": "sb"}],
        [{"text": "🤝 تحدي صديق", "callback_data": "chal"},
         {"text": "🏆 متصدري الدعوات", "callback_data": "refs"}],
        [{"text": "📊 تقدمي", "callback_data": "prog"},
         {"text": "🏠 الرئيسية", "callback_data": "home"}],
    ]
    edit(chat_id, message_id, with_footer("\n".join(lines)), {"inline_keyboard": rows})


def goal_screen(chat_id, message_id, user_id):
    record = user_record(user_id)
    lines = ["🎯 هدف اليوم", "", goal_line(record),
             "هدفك بيتحسب بـXP: كل ملف بتخلصه ١٠ XP، وكل امتحان ٦ + درجتك، والجلسة ١٠ + دقايق/٥.",
             "لما توصل للهدف: +٢٥ XP بونص وبيتحسب في شارات الهدف."]
    rows = [[{"text": "٢٥ XP", "callback_data": "gset:25"},
             {"text": "٥٠ XP", "callback_data": "gset:50"}],
            [{"text": "١٠٠ XP", "callback_data": "gset:100"},
             {"text": "١٥٠ XP", "callback_data": "gset:150"}],
            [{"text": "🔕 من غير هدف", "callback_data": "gset:0"}],
            [{"text": "🎮 مركز التقدم", "callback_data": "hub"},
             {"text": "🏠 الرئيسية", "callback_data": "home"}]]
    edit(chat_id, message_id, with_footer("\n".join(lines)), {"inline_keyboard": rows})


def timer_screen(chat_id, message_id, user_id):
    record = user_record(user_id)
    lines = ["⏱️ مؤقت مذاكرة", "", timer_text(record),
             "اختار مدة الجلسة، وأنا هبعتلك رسالة أول ما تخلص وأحسب الدقايق في تقريرك."]
    rows = []
    if timer_state(record):
        rows.append([{"text": "✅ خلصتها", "callback_data": "tmrdone"}])
    rows += [[{"text": "٢٥ دقيقة", "callback_data": "tms:25"},
              {"text": "٤٥ دقيقة", "callback_data": "tms:45"}],
             [{"text": "٦٠ دقيقة", "callback_data": "tms:60"},
              {"text": "٩٠ دقيقة", "callback_data": "tms:90"}],
             [{"text": "🎮 مركز التقدم", "callback_data": "hub"},
              {"text": "🏠 الرئيسية", "callback_data": "home"}]]
    edit(chat_id, message_id, with_footer("\n".join(lines)), {"inline_keyboard": rows})


def notes_list(chat_id, message_id, user_id):
    record = user_record(user_id)
    notes = notes_of(record)
    if not notes:
        edit(chat_id, message_id, with_footer(
            "📒 ملاحظاتي\n\nلسه مفيش ملاحظات. افتح أي ملف في المكتبة ودوس «📝 اكتب ملاحظة»."),
            {"inline_keyboard": [[{"text": "📚 المكتبة", "callback_data": "lib"}],
                                 [{"text": "🎮 مركز التقدم", "callback_data": "hub"}]]})
        return
    lines = ["📒 ملاحظاتي (%d)" % len(notes), ""]
    rows = []
    ordered = sorted(notes.items(), key=lambda pair: int((pair[1] or {}).get("ts") or 0),
                     reverse=True)
    for item_id, note in ordered[:12]:
        note = note or {}
        lines.append("• %s\n   %s" % ((note.get("title") or item_id)[:50],
                                      (note.get("text") or "")[:90]))
        if note.get("key") is not None and note.get("index") is not None:
            rows.append([{"text": "📄 " + _clip(note.get("title") or item_id, 55),
                          "callback_data": "lbi:%s:%d" % (note["key"], note["index"])}])
    rows.append([{"text": "🎮 مركز التقدم", "callback_data": "hub"},
                 {"text": "🏠 الرئيسية", "callback_data": "home"}])
    edit(chat_id, message_id, with_footer("\n".join(lines)), {"inline_keyboard": rows})


def note_prompt(chat_id, user_id, key, index):
    section = find_section(key)
    items = (section or {}).get("items") or []
    if index < 0 or index >= len(items):
        return
    item = items[index]
    record = user_record(user_id)
    existing = notes_of(record).get(item["id"] or "lib-%s-%d" % (key, index)) or {}
    _note_await[user_id] = {"key": key, "index": index,
                            "id": item["id"] or "lib-%s-%d" % (key, index),
                            "title": item["t"]}
    hint = ("\n\nملاحظتك الحالية:\n" + existing.get("text", "")) if existing.get("text") else ""
    send(chat_id, "📝 اكتب ملاحظتك على «%s» في رسالة واحدة، وأنا أحفظها.%s"
         % (item["t"][:60], hint), back_keyboard("hub"))


def save_note(user_id, text):
    target = _note_await.pop(user_id, None)
    if not target:
        return None
    record = user_record(user_id)
    notes = notes_of(record)
    notes[target["id"]] = {"text": text[:600], "ts": int(time.time()),
                           "title": target["title"], "key": target["key"],
                           "index": target["index"], "subject": target["key"]}
    record["notes"] = notes
    add_xp(record, 3)
    bump_day(record, xp=3)
    save_progress()
    return target


def badges_screen(chat_id, message_id, user_id):
    record = user_record(user_id)
    lines = ["🏅 خزنة الشارات", ""]
    owned = record.get("badges") or []
    lines.append("عندك %d شارة." % len(owned))
    lines.append("")
    for code, (label, fn, target) in BADGES2.items():
        try:
            value = int(fn(record) or 0)
        except Exception:
            value = 0
        pct = min(100, int(round(value * 100.0 / max(target, 1))))
        mark = "✅" if value >= target else "▫️"
        lines.append("%s %s — %d/%d (%d%%)" % (mark, label, min(value, target), target, pct))
    rows = [[{"text": "🎮 مركز التقدم", "callback_data": "hub"},
             {"text": "🏠 الرئيسية", "callback_data": "home"}]]
    edit(chat_id, message_id, with_footer("\n".join(lines)), {"inline_keyboard": rows})


def refs_screen(chat_id, message_id, user_id):
    record = user_record(user_id)
    rows_data = refs_board()
    lines = ["🤝 متصدري الدعوات", "",
             "لينكك: %s" % invite_link(user_id),
             "أصحابك اللي دخلوا بلينك: %d" % int(record.get("invited") or 0),
             "كل صاحب يدخل بلينك = ٥٠ XP و١٠ نقاط ليك.", ""]
    if rows_data:
        for i, (count, name) in enumerate(rows_data, 1):
            lines.append("%d. %s — %d صاحب" % (i, name, count))
    else:
        lines.append("لسه محدش دعا أصحابه — كن الأول.")
    share = ("https://t.me/share/url?url=" + urllib.parse.quote(invite_link(user_id), safe="")
             + "&text=" + urllib.parse.quote("بوت مراجعات أولى ثانوي أزهر (عام)", safe=""))
    edit(chat_id, message_id, with_footer("\n".join(lines)),
         {"inline_keyboard": [[{"text": "📣 ابعت اللينك لأصحابك", "url": share}],
                              [{"text": "🎮 مركز التقدم", "callback_data": "hub"},
                               {"text": "🏠 الرئيسية", "callback_data": "home"}]]})


def challenge_screen(chat_id, message_id, user_id):
    link = "https://t.me/AzharGoo2027Bot?start=ch_%s" % user_id
    share = ("https://t.me/share/url?url=" + urllib.parse.quote(link, safe="")
             + "&text=" + urllib.parse.quote("بتحداك في امتحان ١٠ أسئلة على بوت مراجعات ازهر Goo — يلا وريني", safe=""))
    text = ("🤝 تحدي صديق\n\nابعت اللينك ده لصاحبك. أول ما يفتحه هيلعب امتحان ١٠ أسئلة "
            "من المنهج كله، وأنا هبعتلك نتيجته على طول.\n\n%s" % link)
    edit(chat_id, message_id, with_footer(text),
         {"inline_keyboard": [[{"text": "📣 ابعت التحدي", "url": share}],
                              [{"text": "🎮 مركز التقدم", "callback_data": "hub"},
                               {"text": "🏠 الرئيسية", "callback_data": "home"}]]})


def start_challenge(chat_id, user_id, inviter):
    record = user_record(user_id)
    record["challenge"] = {"from": int(inviter), "ts": int(time.time())}
    save_progress()
    send(chat_id, "🤝 صاحبك بيتحداك في امتحان ١٠ أسئلة من المنهج كله. جاهز؟")
    quiz_start_whole(chat_id, user_id, limit=10,
                     header="🎯 تحدي صديق: ١٠ أسئلة، ونتيجتك هتوصل لصاحبك.")


def report_challenge(user_id, score, total):
    record = user_record(user_id)
    challenge = record.get("challenge")
    if not isinstance(challenge, dict) or challenge.get("done"):
        return
    inviter = int(challenge.get("from") or 0)
    challenge["done"] = True
    challenge["score"] = score
    challenge["total"] = total
    record["challenge"] = challenge
    save_progress()
    inviter_record_pre = user_record(int(challenge.get("from") or 0))
    results = inviter_record_pre.get("challenge_results")
    if not isinstance(results, list):
        results = []
    results.append({"name": record.get("name") or "صاحبك", "score": score,
                    "total": total, "ts": int(time.time())})
    inviter_record_pre["challenge_results"] = results[-20:]
    if not inviter:
        return
    name = record.get("name") or "صاحبك"
    inviter_record = user_record(inviter)
    mine = (inviter_record.get("challenge_mine") or {}).get("best") or 0
    try:
        send(inviter, "🤝 %s خلّص التحدي وجاب %d من %d.\n%s"
             % (name, score, total,
                ("نتيجتك اللي مسجلها: %d — جرب تكسبه." % mine) if mine
                else "اعمل انت كمان امتحان المنهج كله واعرف مين أحسن."))
    except Exception:
        pass



# ------------------------------------------------------- smart study engine 2
SMART_DEFAULT_MINUTES = 45


def exam_dates(record):
    dates = record.get("exam_dates")
    if not isinstance(dates, dict):
        dates = {}
    return dates


def subject_exam_date(record, key):
    raw = exam_dates(record).get(key)
    if raw:
        try:
            return datetime.date.fromisoformat(str(raw))
        except Exception:
            pass
    return exam_date()


def days_to_exam(record, key):
    date = subject_exam_date(record, key)
    if not date:
        return None
    return (date - datetime.datetime.now(TZ).date()).days


def subject_accuracy(record, key):
    """متوسط درجات الطالب في دروس المادة (٪) أو None لو ماامتحنش."""
    lessons = record.get("lessons") or {}
    rows = [entry for entry in lessons.values()
            if isinstance(entry, dict) and entry.get("subject") == key and entry.get("best")]
    if not rows:
        return None
    total = sum(int(entry.get("total") or 10) for entry in rows)
    got = sum(int(entry.get("best") or 0) for entry in rows)
    return int(round(got * 100.0 / max(total, 1)))


def section_progress(record, section):
    done = sum(1 for item in section["items"] if lib_item_done(record, item))
    return done, max(section["nf"] or len(section["items"]), 1)


def item_minutes(item):
    mins = int(item.get("p") or 0) * 2
    if item.get("dur"):
        mins += max(1, int(item["dur"]) // 60)
    return max(5, min(90, mins or 10))


def urgency_score(record, section):
    """درجة استحقاق المادة للمذاكرة: الامتحان القريب + ضعف النتايج + اللي فاضل."""
    key = section["k"]
    left = days_to_exam(record, key)
    urgency = 0 if left is None else max(0, 30 - left) * 2
    accuracy = subject_accuracy(record, key)
    weakness = (100 - accuracy) if accuracy is not None else 55
    done, total = section_progress(record, section)
    remaining = (total - done) * 100.0 / total
    return urgency + weakness * 1.5 + remaining * 0.8, left, accuracy, done, total


def recommend_tasks(record, limit=3):
    ranked = []
    for section in LIB["sections"]:
        score, left, accuracy, done, total = urgency_score(record, section)
        ranked.append((score, section, left, accuracy, done, total))
    ranked.sort(key=lambda row: -row[0])
    tasks = []
    for score, section, left, accuracy, done, total in ranked:
        if len(tasks) >= limit:
            break
        nxt = next((item for item in section["items"] if not lib_item_done(record, item)), None)
        if not nxt:
            continue
        reasons = []
        if left is not None and left >= 0:
            reasons.append("فاضل %d يوم للامتحان" % left)
        if accuracy is not None and accuracy < 75:
            reasons.append("متوسطك %d%% في المادة" % accuracy)
        if done == 0:
            reasons.append("لسه مفتحتش المادة")
        if not reasons:
            reasons.append("فاضل %d من %d ملف" % (total - done, total))
        tasks.append({"section": section, "item": nxt, "why": " · ".join(reasons),
                      "mins": item_minutes(nxt)})
    weak = weak_lessons(record, limit=1)
    if weak:
        row = weak[0]
        subject = find_subject(row["subject"])
        lessons = (subject or {}).get("lessons") or []
        index = next((i for i, item in enumerate(lessons) if item.get("id") == row["id"]), None)
        if subject is not None and index is not None and len(tasks) < limit + 1:
            tasks.append({"lesson": (subject, index), "row": row,
                          "why": "أضعف نتيجة عندك: %d من %d" % (row["best"], row["total"]),
                          "mins": 15})
    return tasks[:limit]


def recommend_screen(chat_id, message_id, user_id):
    record = user_record(user_id)
    tasks = recommend_tasks(record, limit=3)
    lines = ["🎯 رشّحلي أذاكر إيه", ""]
    rows = []
    if not tasks:
        lines.append("مفيش حاجة مطلوبة منك دلوقتي — المكتبة كلها خلصتها 👏")
    for i, task in enumerate(tasks, 1):
        if "section" in task:
            section, item = task["section"], task["item"]
            lines.append("%d) %s — %s" % (i, section["n"], item["t"][:60]))
            lines.append("   %s · حوالي %d دقيقة" % (task["why"], task["mins"]))
            index = section["items"].index(item)
            rows.append([{"text": "%d) افتح: %s" % (i, _clip(item["t"], 45)),
                          "callback_data": "lbi:%s:%d" % (section["k"], index)}])
        else:
            subject, index = task["lesson"]
            row = task["row"]
            lines.append("%d) امتحان سريع: %s" % (i, row["title"][:50]))
            lines.append("   %s · ١٠ أسئلة" % task["why"])
            rows.append([{"text": "%d) امتحن: %s" % (i, _clip(row["title"], 40)),
                          "callback_data": "q:%s:%d" % (subject["id"], index)}])
    total_mins = sum(task["mins"] for task in tasks)
    if tasks:
        lines += ["", "الوقت المتوقع: حوالي %d دقيقة." % total_mins]
    rows.append([{"text": "🔬 تشخيصي", "callback_data": "diag"},
                 {"text": "🗓️ خطتي الذكية", "callback_data": "splan"}])
    rows.append([{"text": "🎮 مركز التقدم", "callback_data": "hub"},
                 {"text": "🏠 الرئيسية", "callback_data": "home"}])
    edit(chat_id, message_id, with_footer("\n".join(lines)), {"inline_keyboard": rows})


def diagnosis_text(record):
    lines = ["🔬 تشخيص مستواك", ""]
    rows = []
    for section in LIB["sections"]:
        done, total = section_progress(record, section)
        accuracy = subject_accuracy(record, section["k"])
        left = days_to_exam(record, section["k"])
        if not done and accuracy is None and left is None:
            continue
        bits = ["%d/%d ملف" % (done, total)]
        if accuracy is not None:
            bits.append("متوسط %d%%" % accuracy)
        if left is not None:
            bits.append("فاضل %d يوم" % left if left >= 0 else "الامتحان عدّى")
        verdict = "ممتاز" if (accuracy or 0) >= 85 else (
            "محتاج مراجعة" if accuracy is not None else "لسه ماامتحنتش")
        lines.append("%s %s — %s (%s)" % (section["emoji"], section["n"],
                                           " · ".join(bits), verdict))
        rows.append([{"text": "📊 " + _clip(section["n"], 28),
                      "callback_data": "sd:" + section["k"]}])
    weak = weak_lessons(record, limit=3)
    if weak:
        lines += ["", "أضعف ٣ دروس:"]
        for row in weak:
            lines.append("• %s — %d/%d" % (row["title"][:45], row["best"], row["total"]))
    kinds = record.get("kinds") or {}
    if kinds:
        names = {"mcq": "اختيار من متعدد", "tf": "صح/غلط", "fill": "أكمل", "match": "توصيل"}
        top = sorted(((int(v), k) for k, v in kinds.items()), reverse=True)[:2]
        lines += ["", "أكتر أنواع أسئلة بتغلط فيها:"]
        for count, kind in top:
            lines.append("• %s — %d غلطة" % (names.get(kind, kind), count))
    if len(lines) == 2:
        lines.append("لسه مفيش بيانات كفاية — ابدأ بملف أو امتحان وأنا هحللك.")
    rows.append([{"text": "🎯 رشّحلي", "callback_data": "rec"},
                 {"text": "🏠 الرئيسية", "callback_data": "home"}])
    return "\n".join(lines), {"inline_keyboard": rows}


def plan_minutes(record):
    return max(10, min(240, int(record.get("minutes") or SMART_DEFAULT_MINUTES)))


def build_smart_plan(record):
    """خطة ٧ أيام من تواريخ الامتحانات + الملفات الفاضلة + الوقت المتاح يوميًا."""
    budget = plan_minutes(record)
    pool = []
    for section in LIB["sections"]:
        score, left, accuracy, done, total = urgency_score(record, section)
        for item in section["items"]:
            if lib_item_done(record, item):
                continue
            pool.append((score, section, item))
    pool.sort(key=lambda row: -row[0])
    days = []
    today = datetime.datetime.now(TZ).date()
    cursor = 0
    for offset in range(7):
        day = today + datetime.timedelta(days=offset)
        items, used, per_subject = [], 0, {}
        while cursor < len(pool) and used < budget:
            score, section, item = pool[cursor]
            mins = item_minutes(item)
            if per_subject.get(section["k"], 0) >= 2:
                cursor += 1
                continue
            if items and used + mins > budget + 15:
                break
            items.append({"day": day.isoformat(), "key": section["k"], "name": section["n"],
                          "index": section["items"].index(item), "title": item["t"],
                          "mins": mins, "done": False})
            per_subject[section["k"]] = per_subject.get(section["k"], 0) + 1
            used += mins
            cursor += 1
        if items:
            days.append({"date": day.isoformat(), "items": items, "mins": used})
    record["plan2"] = {"built": today_str(), "budget": budget, "days": days}
    save_progress()
    return record["plan2"]


def plan_screen(chat_id, message_id, user_id):
    record = user_record(user_id)
    plan = record.get("plan2")
    if not isinstance(plan, dict) or plan.get("built") != today_str() or not plan.get("days"):
        plan = build_smart_plan(record)
    lines = ["🗓️ خطتي الذكية", "",
             "الوقت المتاح يوميًا: %d دقيقة." % plan_minutes(record), ""]
    rows = []
    today = today_str()
    for day in plan.get("days", [])[:7]:
        try:
            date = datetime.date.fromisoformat(day["date"])
            label = "%s %d/%d" % (AR_DAYS[date.weekday()], date.day, date.month)
        except Exception:
            label = day["date"]
        lines.append("%s — %d دقيقة" % (label, day["mins"]))
        for item in day["items"]:
            lines.append("  • %s — %s (%d د)" % (item["name"], item["title"][:40], item["mins"]))
            if day["date"] == today:
                rows.append([{"text": "▶️ " + _clip(item["title"], 45),
                              "callback_data": "lbi:%s:%d" % (item["key"], item["index"])}])
    if not rows:
        lines.append("")
        lines.append("مفيش مهام النهاردة — كمّل من خطة بكرة أو رشحلي.")
    rows.append([{"text": "🔄 اعمل خطة جديدة", "callback_data": "splannew"},
                 {"text": "⏱️ عدّل وقتي", "callback_data": "splanmin"}])
    rows.append([{"text": "🎯 رشّحلي", "callback_data": "rec"},
                 {"text": "🏠 الرئيسية", "callback_data": "home"}])
    edit(chat_id, message_id, with_footer("\n".join(lines)), {"inline_keyboard": rows})


def minutes_screen(chat_id, message_id, user_id):
    record = user_record(user_id)
    lines = ["⏱️ وقتك اليومي", "",
             "بتحسب الخطة على %d دقيقة مذاكرة في اليوم." % plan_minutes(record),
             "اختار الأنسب ليك:"]
    rows = [[{"text": "٣٠ دقيقة", "callback_data": "smin:30"},
             {"text": "٤٥ دقيقة", "callback_data": "smin:45"}],
            [{"text": "٦٠ دقيقة", "callback_data": "smin:60"},
             {"text": "٩٠ دقيقة", "callback_data": "smin:90"}],
            [{"text": "١٢٠ دقيقة", "callback_data": "smin:120"}],
            [{"text": "🗓️ خطتي الذكية", "callback_data": "splan"},
             {"text": "🏠 الرئيسية", "callback_data": "home"}]]
    edit(chat_id, message_id, with_footer("\n".join(lines)), {"inline_keyboard": rows})


def exam_dates_screen(chat_id, message_id, user_id):
    record = user_record(user_id)
    dates = exam_dates(record)
    lines = ["📅 تواريخ امتحاناتك", ""]
    if not dates:
        lines.append("لسه مفيش تواريخ. حدد تاريخ كل مادة وأنا أبني الخطة على أساسه.")
    rows = []
    for section in LIB["sections"][:12]:
        raw = dates.get(section["k"])
        lines.append("%s %s — %s" % (section["emoji"], section["n"],
                                     raw or "مش محدد"))
        rows.append([{"text": "%s: %s" % (_clip(section["n"], 22), raw or "حدد"),
                      "callback_data": "xdate:" + section["k"]}])
    rows.append([{"text": "🗓️ خطتي الذكية", "callback_data": "splan"},
                 {"text": "🏠 الرئيسية", "callback_data": "home"}])
    edit(chat_id, message_id, with_footer("\n".join(lines)), {"inline_keyboard": rows})


def records_text(record):
    days = record.get("days") if isinstance(record.get("days"), dict) else {}
    total_minutes = sum(int((b or {}).get("mins") or 0) for b in days.values())
    best_day = max(((int((b or {}).get("xp") or 0), d) for d, b in days.items()),
                   default=(0, ""))
    lessons = record.get("lessons") or {}
    done = sum(1 for entry in lessons.values() if entry.get("done"))
    best_score = 0
    best_title = ""
    for entry in lessons.values():
        if int(entry.get("best") or 0) > best_score:
            best_score = int(entry.get("best") or 0)
            best_title = entry.get("title") or ""
    subj_minutes = record.get("subj_minutes") or {}
    top_subject = ""
    if subj_minutes:
        key, mins = max(subj_minutes.items(), key=lambda pair: int(pair[1] or 0))
        section = find_section(key)
        top_subject = "%s — %d دقيقة" % ((section or {}).get("n", key), int(mins))
    lines = ["📈 أرقامي", "",
             level_line(record),
             "🔥 أطول ستريك: %d يوم · الحالي: %d" % (int(record.get("best_streak") or 0),
                                                     int(record.get("streak") or 0)),
             "📚 ملفات خلصتها: %d · 📝 امتحانات: %d" % (done, len(record.get("history") or [])),
             "⏱️ إجمالي دقايق المذاكرة: %d" % total_minutes,
             "🏅 أحسن نتيجة درس: %d/%d%s" % (best_score,
                                              int(next((e.get("total") for e in lessons.values()
                                                        if int(e.get("best") or 0) == best_score), 10) or 10),
                                              (" — " + best_title[:35]) if best_title else "")]
    if best_day[0]:
        lines.append("⭐ أحسن يوم: %s (%d XP)" % (best_day[1], best_day[0]))
    if top_subject:
        lines.append("📘 أكتر مادة بتذاكرها: %s" % top_subject)
    speeds = record.get("speeds") if isinstance(record.get("speeds"), list) else []
    if speeds:
        lines.append("⚡ متوسط سرعتك: %d ثانية للسؤال" % int(sum(speeds) / len(speeds)))
    lines.append(trend_line(record))
    lines.append("🤝 أصحاب جابهم: %d" % int(record.get("invited") or 0))
    return "\n".join(lines)


INTENT_MAP = [
    (("ذاكر", "رشح", "مذاكره"), "rec"),
    (("ضعف", "ضعيف", "تشخيص", "مستوا"), "diag"),
    (("خطه", "خطتي", "جدول", "نظم"), "splan"),
    (("امتي", "باقي", "عداد"), "count"),
    (("ارقام", "ريكورد"), "records"),
    (("تقدمي", "نتايجي"), "prog"),
    (("كمل", "اكمل", "فين وقفت"), "resume"),
    (("تواريخ", "تاريخ الامتحان"), "xdates"),
]


def route_text(text):
    """يفهم كلام الطالب العادي ويوديه للشاشة المناسبة."""
    low = norm(text or "")
    if not low:
        return None
    for words, target in INTENT_MAP:
        if any(norm(word) in low for word in words):
            return INTENT_ROUTES.get(target)
    return None


def _open_screen(data):
    def handler(chat_id, user_id):
        handle_callback({"id": "route", "data": data,
                         "message": {"chat": {"id": chat_id}, "message_id": None},
                         "from": {"id": user_id}})
    return handler


INTENT_ROUTES = {key: _open_screen(key) for key in
                 ("rec", "diag", "splan", "count", "records", "prog", "resume", "xdates")}

def _recommend_body(user_id):
    record = user_record(user_id)
    tasks = recommend_tasks(record, limit=3)
    lines = ["🎯 رشّحلي أذاكر إيه", ""]
    rows = []
    for i, task in enumerate(tasks, 1):
        if "section" in task:
            section, item = task["section"], task["item"]
            lines.append("%d) %s — %s" % (i, section["n"], item["t"][:60]))
            lines.append("   %s · حوالي %d دقيقة" % (task["why"], task["mins"]))
            index = section["items"].index(item)
            rows.append([{"text": "%d) افتح: %s" % (i, _clip(item["t"], 45)),
                          "callback_data": "lbi:%s:%d" % (section["k"], index)}])
        else:
            subject, index = task["lesson"]
            row = task["row"]
            lines.append("%d) امتحان سريع: %s" % (i, row["title"][:50]))
            lines.append("   %s" % task["why"])
            rows.append([{"text": "%d) امتحن: %s" % (i, _clip(row["title"], 40)),
                          "callback_data": "q:%s:%d" % (subject["id"], index)}])
    if not tasks:
        lines.append("مفيش حاجة مطلوبة — خلصت المكتبة كلها 👏")
    rows.append([{"text": "🔬 تشخيصي", "callback_data": "diag"},
                 {"text": "🗓️ خطتي الذكية", "callback_data": "splan"}])
    rows.append([{"text": "🏠 الرئيسية", "callback_data": "home"}])
    return "\n".join(lines), {"inline_keyboard": rows}


def _plan_body(user_id):
    record = user_record(user_id)
    plan = record.get("plan2")
    if not isinstance(plan, dict) or plan.get("built") != today_str() or not plan.get("days"):
        plan = build_smart_plan(record)
    lines = ["🗓️ خطتي الذكية", "", "الوقت المتاح يوميًا: %d دقيقة." % plan_minutes(record), ""]
    rows = []
    today = today_str()
    for day in plan.get("days", [])[:7]:
        try:
            date = datetime.date.fromisoformat(day["date"])
            label = "%s %d/%d" % (AR_DAYS[date.weekday()], date.day, date.month)
        except Exception:
            label = day["date"]
        lines.append("%s — %d دقيقة" % (label, day["mins"]))
        for item in day["items"]:
            lines.append("  • %s — %s (%d د)" % (item["name"], item["title"][:40], item["mins"]))
            if day["date"] == today:
                rows.append([{"text": "▶️ " + _clip(item["title"], 45),
                              "callback_data": "lbi:%s:%d" % (item["key"], item["index"])}])
    if not rows:
        lines.append("")
        lines.append("مفيش مهام النهاردة — اعمل خطة جديدة.")
    rows.append([{"text": "🔄 خطة جديدة", "callback_data": "splannew"},
                 {"text": "⏱️ عدّل وقتي", "callback_data": "splanmin"}])
    rows.append([{"text": "🏠 الرئيسية", "callback_data": "home"}])
    return "\n".join(lines), {"inline_keyboard": rows}


def _dates_body(user_id):
    record = user_record(user_id)
    dates = exam_dates(record)
    lines = ["📅 تواريخ امتحاناتك", ""]
    rows = []
    for section in LIB["sections"][:12]:
        raw = dates.get(section["k"])
        lines.append("%s %s — %s" % (section["emoji"], section["n"], raw or "مش محدد"))
        rows.append([{"text": "%s: %s" % (_clip(section["n"], 22), raw or "حدد"),
                      "callback_data": "xdate:" + section["k"]}])
    rows.append([{"text": "🏠 الرئيسية", "callback_data": "home"}])
    return "\n".join(lines), {"inline_keyboard": rows}


def parse_date_text(text):
    raw = (text or "").strip().replace("/", "-").replace(".", "-")
    raw = raw.translate(str.maketrans("٠١٢٣٤٥٦٧٨٩", "0123456789"))
    parts = raw.split("-")
    try:
        if len(parts) == 3 and len(parts[0]) == 4:
            return datetime.date(int(parts[0]), int(parts[1]), int(parts[2]))
        if len(parts) == 3:
            return datetime.date(int(parts[2]), int(parts[1]), int(parts[0]))
        if len(parts) == 2:
            year = datetime.datetime.now(TZ).year
            return datetime.date(year, int(parts[1]), int(parts[0]))
    except Exception:
        return None
    return None


def smart_nudges_tick():
    """تنبيهات ذكية: رجوع بعد غياب، وستريك على وشك ينكسر. لكل طالب لوحده."""
    while True:
        time.sleep(300)
        try:
            now = datetime.datetime.now(TZ)
            today = now.date().isoformat()
            changed = False
            for key, record in list(PROGRESS.items()):
                if not isinstance(record, dict):
                    continue
                last = int(record.get("last") or record.get("seen") or 0)
                if not last:
                    continue
                gap_days = (now - datetime.datetime.fromtimestamp(last, TZ)).days
                prefs = notify_prefs(record)
                if (gap_days >= 2 and record.get("nudge_comeback") != today
                        and prefs.get("comeback")):
                    record["nudge_comeback"] = today
                    changed = True
                    try:
                        tasks = recommend_tasks(record, limit=1)
                        hint = ""
                        if tasks:
                            task = tasks[0]
                            if "section" in task:
                                hint = "\nابدأ بـ: %s — %s" % (task["section"]["n"],
                                                              task["item"]["t"][:50])
                        send(int(key), "وحشتنا يا %s 👋\nفاضل %d يوم على الامتحان، "
                                       "وتلاقي خطة سريعة جاهزة.%s"
                             % (record.get("name") or "صاحبي", max(days_left() or 0, 0), hint),
                             {"inline_keyboard": [[{"text": "🎯 رشّحلي", "callback_data": "rec"}],
                                                  [{"text": "📌 خطة النهاردة",
                                                    "callback_data": "today"}]]})
                    except Exception:
                        pass
                streak = int(record.get("streak") or 0)
                if (streak >= 2 and record.get("last_day") != today
                        and now.hour >= 20 and record.get("nudge_streak") != today
                        and prefs.get("streak")):
                    record["nudge_streak"] = today
                    changed = True
                    try:
                        send(int(key), "🔥 ستريكك %d يوم على وشك ينكسر! اعمل أي حاجة صغيرة "
                                       "النهاردة (امتحان سريع أو ملف) وسيبه شغال."
                             % streak,
                             {"inline_keyboard": [[{"text": "⚡ امتحان سريع (٥ أسئلة)",
                                                    "callback_data": "fast"}],
                                                  [{"text": "🎯 رشّحلي", "callback_data": "rec"}]]})
                    except Exception:
                        pass
            if changed:
                save_progress(full=True)
        except Exception as exc:
            print("nudge loop error: %s" % type(exc).__name__, flush=True)



# ------------------------------------------------------------ adaptive + quests
QUESTS = [
    ("file", "خلّص ملف واحد من المكتبة", 1, 15),
    ("quiz", "امتحن امتحان واحد", 1, 15),
    ("mins", "ذاكر ٢٥ دقيقة", 25, 20),
    ("errors", "راجع نوتة الأخطاء", 1, 10),
]


def quest_progress(record):
    bucket = day_bucket(record)
    flags = record.get("quest_flags") if isinstance(record.get("quest_flags"), dict) else {}
    today = today_str()
    if flags.get("date") != today:
        flags = {"date": today}
    values = {"file": bucket["files"], "quiz": bucket["quizzes"],
              "mins": bucket["mins"], "errors": 1 if flags.get("errors") else 0}
    return values, flags


def set_quest_flag(record, name):
    values, flags = quest_progress(record)
    flags[name] = True
    flags["date"] = today_str()
    record["quest_flags"] = flags


def check_quests(record, chat_id=None):
    values, flags = quest_progress(record)
    claimed = flags.get("claimed") if isinstance(flags.get("claimed"), list) else []
    gained = 0
    for key, label, target, reward in QUESTS:
        if key in claimed:
            continue
        if values.get(key, 0) >= target:
            claimed.append(key)
            gained += reward
    if gained:
        add_xp(record, gained)
        if all(key in claimed for key, _, _, _ in QUESTS) and "all" not in claimed:
            claimed.append("all")
            gained += 25
            add_xp(record, 25)
        flags["claimed"] = claimed
        flags["date"] = today_str()
        record["quest_flags"] = flags
        if chat_id:
            try:
                send(chat_id, "🎯 مهام اتحققت! خد %d XP.\n%s" % (gained, level_line(record)))
            except Exception:
                pass
        save_progress()
    return gained


def quests_screen(chat_id, message_id, user_id):
    record = user_record(user_id)
    check_quests(record, chat_id)
    values, flags = quest_progress(record)
    claimed = flags.get("claimed") or []
    lines = ["🎯 مهام النهاردة", ""]
    rows = []
    for key, label, target, reward in QUESTS:
        got = min(values.get(key, 0), target)
        mark = "✅" if key in claimed else ("🟡" if got >= target else "▫️")
        lines.append("%s %s — %d/%d (+%d XP)" % (mark, label, got, target, reward))
    lines += ["", "كمّل الأربعة وخد ٢٥ XP زيادة."]
    rows.append([{"text": "📚 المكتبة", "callback_data": "lib"},
                 {"text": "📕 نوتة الأخطاء", "callback_data": "errors"}])
    rows.append([{"text": "🎮 مركز التقدم", "callback_data": "hub"},
                 {"text": "🏠 الرئيسية", "callback_data": "home"}])
    edit(chat_id, message_id, with_footer("\n".join(lines)), {"inline_keyboard": rows})


def adaptive_pool(user_id, limit=15):
    """أسئلة الامتحان التكيفي: أضعف الدروس الأول وبعدين الباقي."""
    load_quizzes()
    record = user_record(user_id)
    weak_ids = [row["id"] for row in weak_lessons(user_id, limit=20)]
    weak_pool, rest = [], []
    for subject in SUBJECTS:
        for lesson in subject.get("lessons") or []:
            for quiz in QUIZZES.get(lesson.get("id")) or []:
                if not quiz.get("o"):
                    continue
                item = dict(quiz)
                item["lesson"] = lesson.get("id") or ""
                item["where"] = "%s — %s" % (subject.get("name", ""),
                                             lesson.get("title", ""))
                (weak_pool if lesson.get("id") in weak_ids else rest).append(item)
    random.shuffle(weak_pool)
    random.shuffle(rest)
    pool = weak_pool + rest
    if len(pool) < 5:
        return []
    return pool[:limit]


def quiz_start_adaptive(chat_id, user_id):
    pool = adaptive_pool(user_id)
    if not pool:
        send(chat_id, NO_QUIZ)
        return
    first = pool[:3]
    _quiz_state[user_id] = {"subject": (SUBJECTS[0]["id"] if SUBJECTS else ""),
                            "lesson": "__adaptive__", "title": "امتحان تكيفي",
                            "questions": first, "i": 0, "score": 0, "chat": chat_id,
                            "adaptive": True, "pool": pool[3:], "wrong_streak": 0,
                            "right_streak": 0, "asked": 0}
    send(chat_id, "🧠 امتحان تكيفي: بيبدأ من أضعف دروسك، ولو غلطت ٣ غلطات بيقف.\n"
                  "كل ما تجاوب صح بيصعب عليك شوية.")
    send_question(chat_id, user_id)


def sprint_screen(chat_id, message_id, user_id, key=None):
    record = user_record(user_id)
    if not key:
        key = LIB["sections"][0]["k"] if LIB["sections"] else ""
    section = find_section(key)
    if not section:
        render_menu(chat_id, message_id)
        return
    left = days_to_exam(record, key)
    done, total = section_progress(record, section)
    remaining = [item for item in section["items"] if not lib_item_done(record, item)]
    lines = ["🏁 خطة آخر ٣ أيام — %s" % section["n"], ""]
    if left is not None:
        lines.append("فاضل %d يوم على امتحان المادة." % left if left >= 0
                     else "تاريخ الامتحان عدّى — حدّثه من «📅 تواريخ الامتحانات».")
    lines.append("فاضل %d من %d ملف." % (len(remaining), total))
    lines.append("")
    groups = [("اليوم الأول: الملزمة الشاملة", remaining[:3]),
              ("اليوم التاني: الدروس + الفيديوهات", remaining[3:7]),
              ("اليوم التالت: امتحانات ومراجعة الأخطاء", remaining[7:10])]
    rows = []
    for label, items in groups:
        lines.append(label)
        if not items:
            lines.append("  • مفيش ملفات فاضلة — اعمل امتحان شامل.")
            continue
        for item in items:
            lines.append("  • %s" % item["t"][:55])
            index = section["items"].index(item)
            rows.append([{"text": "▶️ " + _clip(item["t"], 45),
                          "callback_data": "lbi:%s:%d" % (key, index)}])
    rows.append([{"text": "🧠 امتحان تكيفي", "callback_data": "adq"},
                 {"text": "📕 نوتة الأخطاء", "callback_data": "errors"}])
    rows.append([{"text": "📊 لوحة المادة", "callback_data": "sd:" + key},
                 {"text": "🏠 الرئيسية", "callback_data": "home"}])
    edit(chat_id, message_id, with_footer("\n".join(lines)), {"inline_keyboard": rows})


def sprint_picker(chat_id, message_id, user_id):
    rows = []
    for section in LIB["sections"][:12]:
        left = days_to_exam(user_record(user_id), section["k"])
        label = "%s %s%s" % (section["emoji"], _clip(section["n"], 24),
                             (" — فاضل %d يوم" % left) if left is not None and left >= 0 else "")
        rows.append([{"text": label, "callback_data": "spr:" + section["k"]}])
    rows.append([{"text": "🏠 الرئيسية", "callback_data": "home"}])
    edit(chat_id, message_id, with_footer(
        "🏁 خطة آخر ٣ أيام\n\nاختار المادة اللي عايز خطة قبل امتحانها:"),
        {"inline_keyboard": rows})


def owner_funnel(users):
    started = len(users)
    named = sum(1 for r in users.values() if r.get("name_set"))
    opened_lib = sum(1 for r in users.values()
                     if any(k.startswith(("fiqh", "culture", "geometry", "algebra", "nahw"))
                            for k in (r.get("lessons") or {})))
    quizzed = sum(1 for r in users.values() if r.get("history"))
    used_timer = sum(1 for r in users.values() if int(r.get("timer_done") or 0))
    used_rec = sum(1 for r in users.values() if r.get("plan2") or r.get("exam_dates"))
    today = datetime.datetime.now(TZ).date()
    week_ago = (today - datetime.timedelta(days=7)).isoformat()
    retained = sum(1 for r in users.values()
                   if str(r.get("last_day") or "") >= week_ago)
    lines = ["", "🧭 مسار المستخدمين:",
             "• بدأوا: %d" % started,
             "• سجلوا اسمهم: %d" % named,
             "• فتحوا المكتبة: %d" % opened_lib,
             "• امتحنوا: %d" % quizzed,
             "• استخدموا المؤقت: %d" % used_timer,
             "• عملوا خطة/حددوا تواريخ: %d" % used_rec,
             "• نشطين آخر ٧ أيام: %d" % retained]
    return lines



# ------------------------------------------------- notifications + comparison
DEFAULT_NOTIFY = {"streak": True, "comeback": True, "new": False, "week": True}


def notify_prefs(record):
    prefs = record.get("notify")
    if not isinstance(prefs, dict):
        prefs = {}
    out = dict(DEFAULT_NOTIFY)
    out.update({key: bool(value) for key, value in prefs.items() if key in out})
    return out


def notify_screen(chat_id, message_id, user_id):
    record = user_record(user_id)
    prefs = notify_prefs(record)
    remind = record.get("remind") is not False
    lines = ["🔔 الإشعارات", "",
             "التذكير اليومي: %s" % ("شغال" if remind else "مقفول"),
             "تنبيه الستريك آخر اليوم: %s" % ("شغال" if prefs["streak"] else "مقفول"),
             "تنبيه الرجوع بعد غياب: %s" % ("شغال" if prefs["comeback"] else "مقفول"),
             "محتوى جديد في المكتبة: %s" % ("شغال" if prefs["new"] else "مقفول"),
             "الملخص الأسبوعي (الأحد ٨ ص): %s" % ("شغال" if prefs["week"] else "مقفول"),
             "",
             "الإشعارات دي بتوصل ليك انت بس، وبتتحسب على تقدمك."]
    rows = [[{"text": ("🔔 التذكير اليومي: " + ("شغال" if remind else "مقفول")),
              "callback_data": "ntg:remind"}],
            [{"text": ("🔥 تنبيه الستريك: " + ("شغال" if prefs["streak"] else "مقفول")),
              "callback_data": "ntg:streak"}],
            [{"text": ("👋 تنبيه الرجوع: " + ("شغال" if prefs["comeback"] else "مقفول")),
              "callback_data": "ntg:comeback"}],
            [{"text": ("📚 محتوى جديد: " + ("شغال" if prefs["new"] else "مقفول")),
              "callback_data": "ntg:new"}],
            [{"text": ("📆 الملخص الأسبوعي: " + ("شغال" if prefs["week"] else "مقفول")),
              "callback_data": "ntg:week"}],
            [{"text": "🎮 مركز التقدم", "callback_data": "hub"},
             {"text": "🏠 الرئيسية", "callback_data": "home"}]]
    edit(chat_id, message_id, with_footer("\n".join(lines)), {"inline_keyboard": rows})


def toggle_notify(record, key):
    if key == "remind":
        record["remind"] = not (record.get("remind") is not False)
        return "التذكير اليومي", record.get("remind") is not False
    prefs = notify_prefs(record)
    if key not in prefs:
        return None, None
    prefs[key] = not prefs[key]
    record["notify"] = prefs
    return key, prefs[key]


def xp_rank(user_id):
    rows = [(xp_of(record), key) for key, record in PROGRESS.items()
            if isinstance(record, dict)]
    rows.sort(reverse=True)
    if not rows:
        return None
    mine = xp_of(user_record(user_id))
    better = sum(1 for value, _ in rows if value > mine)
    total = len(rows)
    pct = int(round((total - better) * 100.0 / max(total, 1)))
    return better + 1, total, pct


def compare_text(user_id):
    record = user_record(user_id)
    info = xp_rank(user_id)
    lines = ["🏅 مكانك بين الطلبة", ""]
    if info:
        rank, total, pct = info
        lines.append("ترتيبك: %d من %d" % (rank, total))
        lines.append("أنت أعلى من %d%% من الطلبة في النقاط." % pct)
    lines.append(level_line(record))
    streak = int(record.get("streak") or 0)
    if streak:
        lines.append("🔥 ستريكك %d يوم — %s" % (
            streak, "كمّل كده" if streak < 7 else "ده رقم جامد"))
    done = sum(1 for entry in (record.get("lessons") or {}).values() if entry.get("done"))
    lines.append("📚 خلصت %d درس و%d ملف." % (done,
                sum(1 for section in LIB["sections"] for item in section["items"]
                    if lib_item_done(record, item))))
    return "\n".join(lines)


def trend_line(record, days=7):
    buckets = record.get("days") if isinstance(record.get("days"), dict) else {}
    today = datetime.datetime.now(TZ).date()
    values = []
    for offset in range(days - 1, -1, -1):
        day = (today - datetime.timedelta(days=offset)).isoformat()
        values.append(int((buckets.get(day) or {}).get("xp") or 0))
    top = max(values) or 1
    bars = "".join("▁▂▃▄▅▆▇█"[min(7, int(round(value * 7.0 / top)))] for value in values)
    return "📈 XP آخر ٧ أيام: %s  (المجموع %d)" % (bars, sum(values))


def notify_new_content(sections_new):
    """إشعار اختياري للمستخدمين اللي فعّلوا «محتوى جديد» — رسالة واحدة في اليوم."""
    if not sections_new:
        return 0
    today = today_str()
    sent = 0
    for key, record in list(PROGRESS.items()):
        if not isinstance(record, dict):
            continue
        prefs = notify_prefs(record)
        if not prefs.get("new"):
            continue
        if record.get("notified_day") == today:
            continue
        touched = set()
        for entry in (record.get("lessons") or {}).values():
            if isinstance(entry, dict) and entry.get("subject"):
                touched.add(entry["subject"])
        lines = []
        for section_key, titles in sections_new.items():
            section = find_section(section_key)
            if not section:
                continue
            if touched and section_key not in touched:
                continue
            lines.append("%s %s:" % (section["emoji"], section["n"]))
            for title in titles[:3]:
                lines.append("• %s" % title[:60])
        if not lines:
            continue
        record["notified_day"] = today
        sent += 1
        try:
            send(int(key), "📚 نزل جديد في المكتبة:\n\n" + "\n".join(lines[:12]),
                 {"inline_keyboard": [[{"text": "📚 افتح المكتبة", "callback_data": "lib"}],
                                      [{"text": "🔕 اقفل الإشعار ده",
                                        "callback_data": "ntg:new"}]]})
        except Exception:
            pass
    if sent:
        save_progress(full=True)
    return sent


def challenges_board(chat_id, message_id, user_id):
    record = user_record(user_id)
    results = record.get("challenge_results") if isinstance(record.get("challenge_results"), list) else []
    lines = ["🤝 تحدياتك", ""]
    if not results:
        lines.append("لسه محدش خلّص تحديك. ابعت اللينك من «🤝 تحدي صديق».")
    else:
        lines.append("نتايج اللي قبلوا تحديك:")
        for row in results[-10:][::-1]:
            lines.append("• %s — %d/%d" % (row.get("name") or "صاحبك",
                                            int(row.get("score") or 0),
                                            int(row.get("total") or 10)))
    rows = [[{"text": "🤝 ابعت تحدي جديد", "callback_data": "chal"}],
            [{"text": "🎮 مركز التقدم", "callback_data": "hub"},
             {"text": "🏠 الرئيسية", "callback_data": "home"}]]
    edit(chat_id, message_id, with_footer("\n".join(lines)), {"inline_keyboard": rows})



# ------------------------------------------------------- study room + sessions
ROOM = {"end": 0, "mins": 0, "members": {}}


def room_status():
    left = int(ROOM.get("end") or 0) - int(time.time())
    return left, int(ROOM.get("mins") or 0), dict(ROOM.get("members") or {})


def room_screen(chat_id, message_id, user_id):
    left, mins, members = room_status()
    lines = ["👥 غرفة مذاكرة جماعية", ""]
    if left > 0:
        lines.append("الجلسة شغالة — %d دقيقة، فاضل %d:%02d." % (mins, left // 60, left % 60))
        lines.append("اللي جوه: %d" % len(members))
        names = list(members.values())[:8]
        if names:
            lines.append(" · ".join(names))
        rows = [[{"text": "🚪 اخرج من الغرفة", "callback_data": "rmleave"}]]
        if user_id not in members:
            rows.insert(0, [{"text": "✅ ادخل الجلسة", "callback_data": "rmjoin"}])
    else:
        lines.append("مفيش جلسة شغالة. ابدأ واحدة وخلّي اللي معاك يذاكروا معاك في نفس الوقت.")
        rows = [[{"text": "▶️ ابدأ ٢٥ دقيقة", "callback_data": "rmnew:25"},
                 {"text": "▶️ ابدأ ٤٥ دقيقة", "callback_data": "rmnew:45"}]]
    rows.append([{"text": "🎮 مركز التقدم", "callback_data": "hub"},
                 {"text": "🏠 الرئيسية", "callback_data": "home"}])
    edit(chat_id, message_id, with_footer("\n".join(lines)), {"inline_keyboard": rows})


def room_join(record, user_id):
    left, mins, members = room_status()
    if left <= 0:
        return False, "مفيش جلسة شغالة — ابدأ واحدة."
    members[str(user_id)] = record.get("name") or "طالب"
    ROOM["members"] = members
    return True, "دخلت الغرفة 👥"


def room_leave(user_id):
    members = dict(ROOM.get("members") or {})
    members.pop(str(user_id), None)
    ROOM["members"] = members
    return True, "خرجت من الغرفة"


def room_start(minutes):
    ROOM["end"] = int(time.time()) + int(minutes) * 60
    ROOM["mins"] = int(minutes)
    ROOM["members"] = {}
    return True


def room_tick():
    while True:
        time.sleep(30)
        try:
            left = int(ROOM.get("end") or 0) - int(time.time())
            if ROOM.get("end") and left <= 0:
                minutes = int(ROOM.get("mins") or 25)
                members = dict(ROOM.get("members") or {})
                ROOM["end"] = 0
                ROOM["mins"] = 0
                ROOM["members"] = {}
                if not members:
                    continue
                gained = 12 + minutes // 5
                for key in members:
                    try:
                        record = user_record(int(key))
                        add_xp(record, gained)
                        bump_day(record, mins=minutes, xp=gained)
                        record["timer_done"] = int(record.get("timer_done") or 0) + 1
                        log_session(record, "غرفة جماعية", minutes)
                        check_quests(record)
                        send(int(key), "👥 خلصت جلسة الغرفة (%d دقيقة)! خد %d XP.\n%s"
                             % (minutes, gained, level_line(record)))
                    except Exception:
                        pass
                save_progress(full=True)
        except Exception as exc:
            print("room loop error: %s" % type(exc).__name__, flush=True)


def log_session(record, label, minutes):
    sessions = record.get("sessions")
    if not isinstance(sessions, list):
        sessions = []
    sessions.append({"t": int(time.time()), "label": label, "m": int(minutes)})
    record["sessions"] = sessions[-40:]


def sessions_screen(chat_id, message_id, user_id):
    record = user_record(user_id)
    sessions = record.get("sessions") if isinstance(record.get("sessions"), list) else []
    lines = ["🗂️ أرشيف جلساتك", ""]
    if not sessions:
        lines.append("لسه مفيش جلسات مسجلة. ابدأ من ⏱️ مؤقت المذاكرة أو 👥 الغرفة.")
    else:
        total = sum(int(row.get("m") or 0) for row in sessions)
        lines.append("إجمالي %d دقيقة في %d جلسة." % (total, len(sessions)))
        lines.append("")
        for row in sessions[-10:][::-1]:
            when = datetime.datetime.fromtimestamp(int(row.get("t") or 0), TZ)
            lines.append("• %s — %s (%d د)" % (when.strftime("%m-%d %H:%M"),
                                               row.get("label") or "مذاكرة",
                                               int(row.get("m") or 0)))
    rows = [[{"text": "⏱️ مؤقت مذاكرة", "callback_data": "tmr"},
             {"text": "👥 غرفة جماعية", "callback_data": "room"}],
            [{"text": "🎮 مركز التقدم", "callback_data": "hub"},
             {"text": "🏠 الرئيسية", "callback_data": "home"}]]
    edit(chat_id, message_id, with_footer("\n".join(lines)), {"inline_keyboard": rows})


def subject_leaders(key, limit=3):
    rows = []
    for user_key, record in PROGRESS.items():
        if not isinstance(record, dict):
            continue
        score = int((record.get("subj_xp") or {}).get(key) or 0)
        if score:
            rows.append((score, record.get("name") or user_key))
    rows.sort(reverse=True)
    return rows[:limit]


def subject_board_screen(chat_id, message_id, user_id, key=None):
    if not key:
        key = LIB["sections"][0]["k"] if LIB["sections"] else ""
    section = find_section(key)
    if not section:
        render_menu(chat_id, message_id)
        return
    rows_data = subject_leaders(key)
    lines = ["🏆 متصدرو %s" % section["n"], ""]
    if rows_data:
        for i, (xp, name) in enumerate(rows_data, 1):
            lines.append("%d. %s — %d XP" % (i, name, xp))
    else:
        lines.append("لسه محدش جمع XP في المادة دي. كن الأول 💪")
    mine = int((user_record(user_id).get("subj_xp") or {}).get(key) or 0)
    lines += ["", "XP بتاعك في المادة: %d" % mine]
    rows = [[{"text": "📚 افتح المادة", "callback_data": "lb:" + key},
             {"text": "📊 لوحة المادة", "callback_data": "sd:" + key}]]
    others = [s for s in LIB["sections"] if s["k"] != key][:6]
    for section_other in others:
        rows.append([{"text": "🏆 " + _clip(section_other["n"], 30),
                      "callback_data": "sb:" + section_other["k"]}])
    rows.append([{"text": "🎮 مركز التقدم", "callback_data": "hub"},
                 {"text": "🏠 الرئيسية", "callback_data": "home"}])
    edit(chat_id, message_id, with_footer("\n".join(lines)), {"inline_keyboard": rows})


def weekly_digest_tick():
    """ملخص أسبوعي تلقائي: كل يوم أحد ٨ م، للي مفعّل عنده الإشعار."""
    while True:
        time.sleep(600)
        try:
            now = datetime.datetime.now(TZ)
            if now.weekday() != 6 or now.hour < 8:
                continue
            today = now.date().isoformat()
            changed = False
            for key, record in list(PROGRESS.items()):
                if not isinstance(record, dict):
                    continue
                prefs = notify_prefs(record)
                if not prefs.get("week") or record.get("digest_day") == today:
                    continue
                if not record.get("last"):
                    continue
                record["digest_day"] = today
                changed = True
                try:
                    send(int(key), "📆 " + weekly_recap_text(record),
                         {"inline_keyboard": [[{"text": "🎯 رشّحلي", "callback_data": "rec"}],
                                              [{"text": "🗓️ خطتي الذكية",
                                                "callback_data": "splan"}]]})
                except Exception:
                    pass
            if changed:
                save_progress(full=True)
        except Exception as exc:
            print("digest loop error: %s" % type(exc).__name__, flush=True)



# ------------------------------------------------------- subject customisation
SUBJ_DEFAULTS = {"goal": 0, "level": "normal", "remind": True, "order": "default",
                 "hidden": False}
LEVEL_LABELS = {"easy": "سهل (٥ أسئلة)", "normal": "متوسط (١٠ أسئلة)", "hard": "صعب (١٥ سؤال)"}
ORDER_LABELS = {"default": "ترتيب المكتبة", "short": "الأقصر الأول", "undone": "اللي لسه فاضل"}


def subj_cfg(record, key):
    all_cfg = record.get("subj_cfg")
    if not isinstance(all_cfg, dict):
        all_cfg = {}
    cfg = dict(SUBJ_DEFAULTS)
    stored = all_cfg.get(key)
    if isinstance(stored, dict):
        cfg.update({k: stored[k] for k in SUBJ_DEFAULTS if k in stored})
    return cfg


def set_subj_cfg(record, key, **changes):
    all_cfg = record.get("subj_cfg")
    if not isinstance(all_cfg, dict):
        all_cfg = {}
    cfg = subj_cfg(record, key)
    cfg.update(changes)
    all_cfg[key] = cfg
    record["subj_cfg"] = all_cfg
    save_progress()
    return cfg


def visible_sections(record):
    return [section for section in LIB["sections"]
            if not subj_cfg(record, section["k"]).get("hidden")]


def ordered_items(section, record):
    items = list(section["items"])
    order = subj_cfg(record, section["k"]).get("order")
    if order == "short":
        items.sort(key=lambda item: int(item.get("p") or 999))
    elif order == "undone":
        items.sort(key=lambda item: lib_item_done(record, item))
    return items


def subj_quiz_count(record, key):
    level = subj_cfg(record, key).get("level")
    return {"easy": 5, "normal": 10, "hard": 15}.get(level, 10)


def customize_screen(chat_id, message_id, user_id, key):
    section = find_section(key)
    if not section:
        render_menu(chat_id, message_id)
        return
    record = user_record(user_id)
    cfg = subj_cfg(record, key)
    lines = ["⚙️ تخصيص %s" % section["n"], "",
             "🎯 هدف المادة اليومي: %s" % ("%d XP" % int(cfg["goal"]) if cfg["goal"]
                                            else "من غير هدف خاص"),
             "📊 مستوى الصعوبة: %s" % LEVEL_LABELS.get(cfg["level"], cfg["level"]),
             "🔔 تذكير المادة: %s" % ("شغال" if cfg["remind"] else "مقفول"),
             "📑 ترتيب الملفات: %s" % ORDER_LABELS.get(cfg["order"], cfg["order"]),
             "👁️ ظهورها في المكتبة: %s" % ("مخفية" if cfg["hidden"] else "ظاهرة")]
    rows = [[{"text": "🎯 هدف المادة", "callback_data": "sg:" + key}],
            [{"text": "📊 الصعوبة: " + cfg["level"].replace("easy", "سهل")
                      .replace("normal", "متوسط").replace("hard", "صعب"),
              "callback_data": "sl:" + key}],
            [{"text": "🔔 التذكير: " + ("شغال" if cfg["remind"] else "مقفول"),
              "callback_data": "sr:" + key}],
            [{"text": "📑 الترتيب: " + ORDER_LABELS.get(cfg["order"], ""),
              "callback_data": "so:" + key}],
            [{"text": ("👁️ إظهار المادة" if cfg["hidden"] else "🙈 إخفاء المادة"),
              "callback_data": "sh:" + key}],
            [{"text": "📊 لوحة المادة", "callback_data": "sd:" + key},
             {"text": "🏠 الرئيسية", "callback_data": "home"}]]
    edit(chat_id, message_id, with_footer("\n".join(lines)), {"inline_keyboard": rows})


def subj_goal_screen(chat_id, message_id, user_id, key):
    section = find_section(key)
    cfg = subj_cfg(user_record(user_id), key)
    lines = ["🎯 هدف %s" % ((section or {}).get("n", "")), "",
             "الهدف الحالي: %s" % ("%d XP" % int(cfg["goal"]) if cfg["goal"] else "من غير هدف"),
             "",
             "الهدف بيتحسب من XP اللي بتكسبه في المادة دي (ملفاتها وامتحاناتها)."]
    rows = [[{"text": "٢٠ XP", "callback_data": "sgv:%s:20" % key},
             {"text": "٤٠ XP", "callback_data": "sgv:%s:40" % key}],
            [{"text": "٦٠ XP", "callback_data": "sgv:%s:60" % key},
             {"text": "١٠٠ XP", "callback_data": "sgv:%s:100" % key}],
            [{"text": "🔕 من غير هدف", "callback_data": "sgv:%s:0" % key}],
            [{"text": "🔙 تخصيص المادة", "callback_data": "cust:" + key}]]
    edit(chat_id, message_id, with_footer("\n".join(lines)), {"inline_keyboard": rows})



# ------------------------------------------------------ report + owner digest
DIGEST_PATH = os.path.join(DATA_DIR, "digest.json")


def quiz_breakdown(state):
    """تقرير مفصّل بعد الامتحانات الكبيرة: نوع الأسئلة وأضعف المواضيع."""
    questions = state.get("questions") or []
    if not questions:
        return []
    wrong = {item.get("q") for item in (state.get("wrong_q") or []) if item.get("q")}
    types = {"mcq": ("اختيار من متعدد", 0, 0), "tf": ("صح/غلط", 0, 0),
             "fill": ("أكمل", 0, 0), "match": ("توصيل", 0, 0)}
    topics = {}
    for question in questions:
        kind = question.get("type") or "mcq"
        label, right, total = types.get(kind, ("أسئلة", 0, 0))
        missed = question.get("q") in wrong
        types[kind] = (label, right + (0 if missed else 1), total + 1)
        where = question.get("where") or ""
        if where:
            got, allq = topics.get(where, (0, 0))
            topics[where] = (got + (0 if missed else 1), allq + 1)
    lines = ["", "🧾 تفصيل النتيجة:"]
    for kind, (label, right, total) in types.items():
        if total:
            lines.append("• %s: %d/%d" % (label, right, total))
    weak_topics = sorted(((got, allq, where) for where, (got, allq) in topics.items()
                          if got < allq), key=lambda row: (row[0] / max(row[1], 1), -row[1]))
    if weak_topics:
        lines.append("")
        lines.append("📉 راجع الأول:")
        for got, allq, where in weak_topics[:3]:
            lines.append("• %s — %d/%d" % (where[:55], got, allq))
    return lines


def load_digest_state():
    try:
        with open(DIGEST_PATH, encoding="utf-8") as fh:
            return json.load(fh)
    except Exception:
        return {}


def save_digest_state(state):
    try:
        os.makedirs(DATA_DIR, exist_ok=True)
        with open(DIGEST_PATH, "w", encoding="utf-8") as fh:
            json.dump(state, fh)
    except Exception:
        pass


def owner_digest_text():
    from collections import Counter
    users = {k: v for k, v in PROGRESS.items() if isinstance(v, dict)}
    today = datetime.datetime.now(TZ).date().isoformat()
    active = sum(1 for r in users.values() if r.get("last_day") == today)
    quests = sum(1 for r in users.values()
                 if isinstance(r.get("quest_flags"), dict)
                 and r["quest_flags"].get("date") == today
                 and r["quest_flags"].get("claimed"))
    mins = sum(int((r.get("days") or {}).get(today, {}).get("mins") or 0)
               for r in users.values())
    top = sorted(((xp_of(r), r.get("name") or k) for k, r in users.items()),
                 reverse=True)[:3]
    lines = ["🗒️ تقرير البوت النهاردة", "",
             "👥 المستخدمين: %d · نشطين النهاردة: %d" % (len(users), active),
             "🎯 خلّصوا مهامهم: %d · ⏱️ دقايق مذاكرة: %d" % (quests, mins),
             "📚 المكتبة: %d مادة · %d ملف · %d فيديو"
             % (LIB["counts"].get("subjects", 0), LIB["counts"].get("files", 0),
                LIB["counts"].get("videos", 0))]
    if top and top[0][0]:
        lines.append("🏆 أعلى XP: " + " · ".join("%s (%d)" % (name, xp)
                                                for xp, name in top))
    return "\n".join(lines)


def owner_digest_tick():
    while True:
        time.sleep(600)
        try:
            now = datetime.datetime.now(TZ)
            if now.hour < 22 or not ADMIN_IDS:
                continue
            state = load_digest_state()
            today = now.date().isoformat()
            if state.get("sent") == today:
                continue
            state["sent"] = today
            save_digest_state(state)
            for admin in ADMIN_IDS:
                try:
                    send(admin, owner_digest_text())
                except Exception:
                    pass
        except Exception as exc:
            print("digest owner loop error: %s" % type(exc).__name__, flush=True)


def tools_index(chat_id, message_id, user_id):
    text = ("🧭 كل الأدوات\n\n"
            "📚 المذاكرة: المكتبة، خطة النهاردة، خطتي الذكية، رشّحلي، خطة آخر ٣ أيام\n"
            "📝 الامتحانات: شامل، بوقت، سريع، محاكاة، تكيفي، تحدي اليوم\n"
            "📈 تقدمك: تقدمي، أرقامي، مكانك بين الطلبة، خريطة الشارات، مهام النهاردة\n"
            "⏱️ التركيز: مؤقت مذاكرة، غرفة جماعية، أرشيف جلساتي\n"
            "🤝 الاجتماعي: تحدي صديق، متصدري الدعوات، متصدرو المواد\n"
            "🔔 إشعاراتك: تحكم كامل في كل تنبيه")
    rows = [[{"text": "📚 المكتبة", "callback_data": "lib"},
             {"text": "📌 خطة النهاردة", "callback_data": "today"}],
            [{"text": "🎯 رشّحلي", "callback_data": "rec"},
             {"text": "🗓️ خطتي الذكية", "callback_data": "splan"}],
            [{"text": "🧠 امتحان تكيفي", "callback_data": "adq"},
             {"text": "🎓 محاكاة الامتحان", "callback_data": "mock"}],
            [{"text": "🎯 مهام النهاردة", "callback_data": "quests"},
             {"text": "🎮 مركز التقدم", "callback_data": "hub"}],
            [{"text": "⏱️ مؤقت مذاكرة", "callback_data": "tmr"},
             {"text": "👥 غرفة جماعية", "callback_data": "room"}],
            [{"text": "🏅 مكانك بين الطلبة", "callback_data": "cmp"},
             {"text": "📈 أرقامي", "callback_data": "records"}],
            [{"text": "📑 دوّر جوه الملازم", "callback_data": "msearch"},
             {"text": "🔔 الإشعارات", "callback_data": "nt"}],
            [{"text": "🔗 روابطي", "callback_data": "links"}],
            [{"text": "🏠 الرئيسية", "callback_data": "home"}]]
    edit(chat_id, message_id, with_footer(text), {"inline_keyboard": rows})



# ------------------------------------------------------- search inside memos
MEMO_INDEX_PATH = os.path.join(DATA_DIR, "memo_index.json")
MEMO_INDEX = {"items": {}, "cursor": 0, "built_at": ""}
_MEMO_READY = {"ok": False}


def memo_norm(text):
    s = unicodedata.normalize("NFKC", text or "")
    s = re.sub(r"[ـ]+", "", s)
    for a, b in (("أ", "ا"), ("إ", "ا"), ("آ", "ا"), ("ى", "ي"), ("ة", "ه"),
                 ("ؤ", "و"), ("ئ", "ي")):
        s = s.replace(a, b)
    s = " ".join(reversed(s.split()))
    return " ".join(s.split())


def load_memo_index():
    global MEMO_INDEX
    try:
        with open(MEMO_INDEX_PATH, encoding="utf-8") as fh:
            data = json.load(fh)
        if isinstance(data, dict) and isinstance(data.get("items"), dict):
            MEMO_INDEX = data
    except Exception:
        MEMO_INDEX = {"items": {}, "cursor": 0, "built_at": ""}
    return MEMO_INDEX


def save_memo_index():
    try:
        os.makedirs(DATA_DIR, exist_ok=True)
        tmp = MEMO_INDEX_PATH + ".tmp"
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump(MEMO_INDEX, fh, ensure_ascii=False)
        os.replace(tmp, MEMO_INDEX_PATH)
    except Exception as exc:
        print("memo index save failed: %s" % type(exc).__name__, flush=True)


def pdf_pages_text(url, max_pages=30):
    try:
        from pypdf import PdfReader
    except Exception:
        return None
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=45) as resp:
            blob = resp.read()
    except Exception:
        return None
    try:
        import io
        reader = PdfReader(io.BytesIO(blob))
        pages = []
        for page in reader.pages[:max_pages]:
            try:
                raw = page.extract_text() or ""
            except Exception:
                raw = ""
            lines = [memo_norm(line) for line in raw.splitlines()]
            text = " ".join(line for line in lines if len(line) > 3)
            pages.append(text[:1500])
        return pages
    except Exception:
        return None


def live_item_ids():
    ids = set()
    for section in LIB["sections"]:
        for item in section["items"]:
            if item["id"]:
                ids.add(item["id"])
    return ids


def prune_memo_index():
    """يشيل من الفهرس أي ملف اتشال من الكتالوج عشان النتايج ما تفتحش لينكات ميتة."""
    live = live_item_ids()
    if not live:
        return 0
    items = MEMO_INDEX.get("items") or {}
    gone = [key for key in items if key not in live]
    for key in gone:
        items.pop(key, None)
    return len(gone)


def memo_index_progress():
    total = sum(section["nf"] for section in LIB["sections"])
    done = len(MEMO_INDEX.get("items") or {})
    return done, total


def index_next_memos(count=3):
    try:
        import pypdf  # noqa: F401
    except Exception:
        return 0
    if not _MEMO_READY["ok"]:
        load_memo_index()
        _MEMO_READY["ok"] = True
    items = MEMO_INDEX.setdefault("items", {})
    removed = prune_memo_index()
    if removed:
        print("memo index pruned: %d stale entries" % removed, flush=True)
        save_memo_index()
    flat = []
    for section in LIB["sections"]:
        for item in section["items"]:
            if item["pdf"]:
                flat.append((section, item))
    if not flat:
        return 0
    cursor = int(MEMO_INDEX.get("cursor") or 0) % max(len(flat), 1)
    added = 0
    scanned = 0
    while scanned < len(flat) and added < count:
        section, item = flat[cursor % len(flat)]
        cursor += 1
        scanned += 1
        key = item["id"] or ("%s-%d" % (section["k"], flat.index((section, item))))
        if key in items:
            continue
        pages = pdf_pages_text(item["pdf"])
        if pages is None:
            continue
        if True:
            items[key] = {"t": item["t"], "pdf": item["pdf"], "n": section["n"],
                          "pages": pages}
        added += 1
    MEMO_INDEX["cursor"] = cursor
    MEMO_INDEX["built_at"] = today_str()
    if added:
        save_memo_index()
    return added


def memo_index_loop():
    while True:
        time.sleep(40)
        try:
            done, total = memo_index_progress()
            if done >= total:
                time.sleep(1800)
                continue
            index_next_memos(3)
        except Exception as exc:
            print("memo index loop error: %s" % type(exc).__name__, flush=True)


def memo_search(query, limit=5, subject=None):
    if not _MEMO_READY["ok"]:
        load_memo_index()
        _MEMO_READY["ok"] = True
    needle = memo_norm(query)
    if len(needle) < 3:
        return []
    hits = []
    live = live_item_ids()
    for key, entry in (MEMO_INDEX.get("items") or {}).items():
        if not isinstance(entry, dict):
            continue
        if live and key not in live:
            continue
        if subject and (entry.get("n") or "") != subject:
            continue
        pages = entry.get("pages") or []
        found = []
        for number, text in enumerate(pages, 1):
            if needle and needle in text:
                pos = text.find(needle)
                snippet = text[max(0, pos - 40):pos + 90]
                found.append((number, snippet))
        if found:
            hits.append({"key": key, "title": entry.get("t") or key,
                         "pdf": entry.get("pdf") or "", "n": entry.get("n") or "",
                         "hits": found})
    hits.sort(key=lambda row: -len(row["hits"]))
    return hits[:limit]


def memo_search_screen(chat_id, user_id, query, subject=None):
    hits = memo_search(query, limit=5, subject=subject)
    done, total = memo_index_progress()
    if not hits:
        text = ("🔎 بحثت جوه %d ملزمة من %d ومفيش نتيجة لـ «%s».\n\n"
                "جرّب كلمة أقصر، أو استنى شوية لو الفهرس لسه بيتعمل." % (done, total, query))
        send(chat_id, with_footer(text),
             {"inline_keyboard": [[{"text": "🔎 بحث تاني", "callback_data": "msearch"}],
                                  [{"text": "🏠 الرئيسية", "callback_data": "home"}]]})
        return
    lines = ["🔎 نتايج جوه الملازم لـ «%s»" % query, ""]
    rows = []
    for hit in hits[:4]:
        pages = ", ".join(str(page) for page, _ in hit["hits"][:4])
        lines.append("📄 %s" % hit["title"][:55])
        lines.append("   صفحة %s%s" % (pages, (" · " + hit["n"]) if hit["n"] else ""))
        snippet = hit["hits"][0][1].strip()
        if snippet:
            lines.append("   …%s…" % snippet[:90])
        page = hit["hits"][0][0]
        url = hit["pdf"] + ("#page=%d" % page if page else "")
        rows.append([{"text": "📄 " + _clip(hit["title"], 40), "url": url}])
    lines += ["", "من %d ملزمة مفهرسة." % done]
    rows.append([{"text": "🔎 بحث تاني", "callback_data": "msearch"},
                 {"text": "🏠 الرئيسية", "callback_data": "home"}])
    send(chat_id, with_footer("\n".join(lines)), {"inline_keyboard": rows})



# ------------------------------------------------------- scale + safety layer
MAX_TEXT = 4000
RATE_WINDOW = 60
RATE_MAX = 30
_DIRTY = set()
_DIRTY_LOCK = threading.Lock()
_SAVE_EVENT = threading.Event()
_USER_LOCKS = {}
_USER_LOCKS_LOCK = threading.Lock()
_RATE = {}
_RATE_LOCK = threading.Lock()
_API_SLOTS = threading.BoundedSemaphore(32)
_RATE_NOTICE = {}


def user_lock(user_id):
    with _USER_LOCKS_LOCK:
        lock = _USER_LOCKS.get(user_id)
        if lock is None:
            lock = threading.Lock()
            _USER_LOCKS[user_id] = lock
        if len(_USER_LOCKS) > 5000:
            for key in list(_USER_LOCKS)[:1000]:
                if not _USER_LOCKS[key].locked():
                    _USER_LOCKS.pop(key, None)
        return lock


def mark_dirty(user_id):
    with _DIRTY_LOCK:
        _DIRTY.add(str(user_id))


def rate_limited(user_id):
    """حد بسيط لكل مستخدم: ٣٠ فعل في الدقيقة."""
    now = time.time()
    with _RATE_LOCK:
        stamps = _RATE.get(user_id) or []
        stamps = [stamp for stamp in stamps if now - stamp < RATE_WINDOW]
        if len(stamps) >= RATE_MAX:
            _RATE[user_id] = stamps
            return True
        stamps.append(now)
        _RATE[user_id] = stamps
        if len(_RATE) > 20000:
            for key in [k for k, v in _RATE.items() if not v][:5000]:
                _RATE.pop(key, None)
        return False


def rate_notice(chat_id, user_id):
    now = time.time()
    if now - float(_RATE_NOTICE.get(user_id) or 0) < 15:
        return
    _RATE_NOTICE[user_id] = now
    try:
        send(chat_id, "⏳ استنى شوية — بعت أوامر كتير في وقت قصير. جرّب تاني بعد دقيقة.")
    except Exception:
        pass


def valid_callback(data):
    if not isinstance(data, str) or not data:
        return False
    if len(data) > 64:
        return False
    return bool(re.fullmatch(r"[A-Za-z0-9_:.\-]+", data))


def save_flusher():
    """بيكتب بس المستخدمين اللي اتغيروا، على دفعات، بعيد عن مسار الرد."""
    while True:
        _SAVE_EVENT.wait(timeout=2.0)
        _SAVE_EVENT.clear()
        time.sleep(0.5)
        flush_dirty()


def flush_dirty():
    with _DIRTY_LOCK:
        pending = list(_DIRTY)
        _DIRTY.clear()
    if not pending:
        return 0
    if DB_MODE:
        chunk = []
        for key in pending:
            record = PROGRESS.get(key)
            if not isinstance(record, dict):
                continue
            try:
                chunk.append((db_row(key, record), {"user_id": int(key),
                                                    "done": record.get("lessons") or {}}))
            except Exception:
                continue
        for start in range(0, len(chunk), 100):
            part = chunk[start:start + 100]
            sb_request("POST", "azhar_users", [row for row, _ in part],
                       "resolution=merge-duplicates,return=minimal")
            sb_request("POST", "azhar_progress", [row for _, row in part],
                       "resolution=merge-duplicates,return=minimal")
    try:
        os.makedirs(DATA_DIR, exist_ok=True)
        tmp = PROGRESS_PATH + ".tmp"
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump(PROGRESS, fh, ensure_ascii=False)
        os.replace(tmp, PROGRESS_PATH)
    except Exception as exc:
        print("progress save failed: %s" % type(exc).__name__, flush=True)
    print("db: flushed %d users" % len(pending), flush=True)
    return len(pending)


def api_retry(method, params=None, timeout=30, attempts=3):
    """نداء تيليجرام مع إعادة محاولة واحترام 429، وبحد أقصى للنداءات المتزامنة."""
    delay = 1.0
    last = None
    for attempt in range(attempts):
        with _API_SLOTS:
            try:
                return api(method, params, timeout=timeout)
            except urllib.error.HTTPError as exc:
                last = exc
                if exc.code == 429:
                    wait = delay
                    try:
                        payload = json.loads(exc.read().decode("utf-8", "ignore"))
                        wait = float((payload.get("parameters") or {}).get("retry_after") or delay)
                    except Exception:
                        pass
                    time.sleep(min(wait, 10))
                elif 500 <= exc.code < 600:
                    time.sleep(delay)
                else:
                    raise
            except Exception as exc:
                last = exc
                time.sleep(delay)
        delay = min(delay * 2, 8)
    if last:
        raise last
    return None


def safe_handle(update):
    try:
        if not isinstance(update, dict):
            return
        payload = update.get("callback_query") or update.get("message") or {}
        sender = (payload.get("from") or {}).get("id")
        if sender:
            with user_lock(sender):
                handle(update)
        else:
            handle(update)
    except Exception as exc:
        print("handler error: %s" % type(exc).__name__, flush=True)



# ------------------------------------------------------- spaced review + reader
REVIEW_STEPS = [1, 3, 7, 21, 45]


def reviews_of(record):
    data = record.get("reviews")
    if not isinstance(data, dict):
        data = {}
    return data


def schedule_review(record, item, key, index):
    item_id = item["id"] or ("lib-%s-%d" % (key, index))
    reviews = reviews_of(record)
    entry = reviews.get(item_id)
    if not isinstance(entry, dict):
        entry = {"step": 0, "title": item["t"], "key": key, "index": index}
    step = min(int(entry.get("step") or 0), len(REVIEW_STEPS) - 1)
    due = datetime.datetime.now(TZ).date() + datetime.timedelta(days=REVIEW_STEPS[step])
    entry.update({"due": due.isoformat(), "step": step, "title": item["t"],
                  "key": key, "index": index, "done_at": int(time.time())})
    reviews[item_id] = entry
    record["reviews"] = reviews
    return entry


def advance_review(record, item_id):
    reviews = reviews_of(record)
    entry = reviews.get(item_id)
    if not isinstance(entry, dict):
        return None
    step = int(entry.get("step") or 0) + 1
    if step >= len(REVIEW_STEPS):
        reviews.pop(item_id, None)
        record["reviews"] = reviews
        return "finished"
    due = datetime.datetime.now(TZ).date() + datetime.timedelta(days=REVIEW_STEPS[step])
    entry["step"] = step
    entry["due"] = due.isoformat()
    reviews[item_id] = entry
    record["reviews"] = reviews
    return entry


def due_reviews(record):
    today = datetime.datetime.now(TZ).date().isoformat()
    rows = []
    for item_id, entry in reviews_of(record).items():
        if not isinstance(entry, dict):
            continue
        due = str(entry.get("due") or "")
        if due and due <= today:
            rows.append((due, item_id, entry))
    rows.sort()
    return rows


def reviews_screen(chat_id, message_id, user_id):
    record = user_record(user_id)
    rows = due_reviews(record)
    lines = ["🔁 مراجعاتي", ""]
    if not rows:
        upcoming = sorted((entry.get("due") or "", entry.get("title") or "")
                          for entry in reviews_of(record).values()
                          if isinstance(entry, dict))
        lines.append("مفيش مراجعات مستحقة النهاردة ✅")
        if upcoming:
            lines.append("")
            lines.append("الجاي: %s — %s" % (upcoming[0][0], upcoming[0][1][:45]))
        else:
            lines.append("علّم أي ملف «✅ خلصته» وأنا أظبطلك مراجعات ١/٣/٧/٢١/٤٥ يوم.")
    else:
        lines.append("%d ملف مستحق للمراجعة:" % len(rows))
        for due, item_id, entry in rows[:8]:
            late = ""
            try:
                days = (datetime.datetime.now(TZ).date()
                        - datetime.date.fromisoformat(due)).days
                late = " — متأخر %d يوم" % days if days > 0 else ""
            except Exception:
                late = ""
            lines.append("• %s%s" % ((entry.get("title") or "")[:50], late))
    kb = []
    for due, item_id, entry in rows[:5]:
        kb.append([{"text": "✅ راجعته: " + _clip(entry.get("title") or "", 32),
                    "callback_data": "rvd:" + item_id},
                   {"text": "📄", "callback_data": "lbi:%s:%d" % (entry.get("key") or "",
                                                                  int(entry.get("index") or 0))}])
    kb.append([{"text": "🎮 مركز التقدم", "callback_data": "hub"},
               {"text": "🏠 الرئيسية", "callback_data": "home"}])
    edit(chat_id, message_id, with_footer("\n".join(lines)), {"inline_keyboard": kb})


def memo_page_view(chat_id, message_id, user_id, key, index, page):
    section = find_section(key)
    items = (section or {}).get("items") or []
    if index < 0 or index >= len(items):
        render_menu(chat_id, message_id)
        return
    item = items[index]
    if not _MEMO_READY["ok"]:
        load_memo_index()
        _MEMO_READY["ok"] = True
    entry = (MEMO_INDEX.get("items") or {}).get(item["id"] or "")
    pages = (entry or {}).get("pages") or []
    if not pages:
        done, total = memo_index_progress()
        edit(chat_id, message_id, with_footer(
            "📖 نص الملزمة لسه بيتفهرس (%d من %d).\nجرّب تاني بعد شوية، أو افتح الـPDF."
            % (done, total)),
            {"inline_keyboard": [[{"text": "📄 الملزمة PDF", "url": item["pdf"]}],
                                 [{"text": "🏠 الرئيسية", "callback_data": "home"}]]})
        return
    page = max(1, min(len(pages), page))
    text = pages[page - 1] or "الصفحة دي فيها صور/رسومات — افتح الـPDF تشوفها."
    body = ("📖 %s\nصفحة %d من %d\n\n%s"
            % (item["t"][:60], page, len(pages), text[:1800]))
    rows = []
    nav = []
    if page > 1:
        nav.append({"text": "◀️ السابقة", "callback_data": "mpg:%s:%d:%d" % (key, index, page - 1)})
    if page < len(pages):
        nav.append({"text": "التالية ▶️", "callback_data": "mpg:%s:%d:%d" % (key, index, page + 1)})
    if nav:
        rows.append(nav)
    rows.append([{"text": "📄 الملزمة PDF", "url": item["pdf"]},
                 {"text": "🔙 الملف", "callback_data": "lbi:%s:%d" % (key, index)}])
    edit(chat_id, message_id, with_footer(body), {"inline_keyboard": rows})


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


def weekly_report_text(user_id):
    """تقرير الأسبوع من بيانات الطالب المحفوظة نفسها، عشان يبعته لأهله."""
    record = user_record(user_id)
    now = datetime.datetime.now(TZ)
    since = now.timestamp() - 7 * 86400
    start = (now.date() - datetime.timedelta(days=6)).isoformat()
    name = (record.get("name") or "").strip()
    lines = ["📋 تقرير الأسبوع" + ((" — " + name) if name else ""),
             "من %s لـ %s" % (start, now.date().isoformat()), ""]
    lessons_done = record.get("lessons") or {}
    total_all, total_done = 0, 0
    subject_rows = []
    for subject in SUBJECTS:
        lessons = subject.get("lessons") or []
        if not lessons:
            continue
        done = sum(1 for lesson in lessons
                   if (lessons_done.get(lesson["id"]) or {}).get("done"))
        total_all += len(lessons)
        total_done += done
        subject_rows.append((int(round(done * 100.0 / len(lessons))),
                             subject.get("name", "")))
    fresh = [entry for entry in lessons_done.values()
             if entry.get("done") and int(entry.get("ts") or 0) >= since]
    lines.append("📚 الدروس:")
    lines.append("• خلّصت الأسبوع ده: %d درس" % len(fresh))
    if total_all:
        lines.append("• الإجمالي: %d من %d درس (%d%%)"
                     % (total_done, total_all,
                        int(round(total_done * 100.0 / total_all))))
    if subject_rows:
        best = max(subject_rows)
        worst = min(subject_rows)
        if best[1]:
            lines.append("• أقوى مادة: %s (%d%%)" % (best[1], best[0]))
        if worst[1] and worst[0] < 100 and worst[1] != best[1]:
            lines.append("• أضعف مادة: %s (%d%%)" % (worst[1], worst[0]))
    history = [item for item in (record.get("history") or [])
               if int(item.get("t") or 0) >= since]
    lines.append("")
    lines.append("📝 الامتحانات:")
    if history:
        marks = sum(int(item.get("total") or 10) for item in history)
        scored = sum(int(item.get("score") or 0) for item in history)
        avg = int(round(scored * 100.0 / marks)) if marks else 0
        top = max(history, key=lambda item: (int(item.get("score") or 0) * 100.0
                                             / max(1, int(item.get("total") or 10))))
        lines.append("• عددها: %d امتحان • متوسطك: %d%%" % (len(history), avg))
        lines.append("• أحسن نتيجة: %s — %d/%d"
                     % ((top.get("title") or "").split(":", 1)[-1].strip()[:30],
                        int(top.get("score") or 0), int(top.get("total") or 10)))
    else:
        lines.append("• مفيش امتحانات الأسبوع ده — نبدأ بواحد النهاردة 💪")
    streak = int(record.get("streak") or 0)
    line = "🔥 ستريك: %d يوم • 🏅 نقاطك: %d" % (streak, int(record.get("points") or 0))
    weekly = record.get("weekly") or {}
    if weekly.get("key") == week_key():
        line += " (نقط الأسبوع: %d)" % int(weekly.get("points") or 0)
    lines.append("")
    lines.append(line)
    weak = weak_lessons(user_id, limit=3)
    if weak:
        lines.append("")
        lines.append("📉 محتاج مراجعة:")
        for row in weak:
            lines.append("• %s — %d/%d" % (row["title"], row["best"], row["total"]))
    pending = []
    for subject in SUBJECTS:
        for lesson in subject.get("lessons") or []:
            if not (lessons_done.get(lesson["id"]) or {}).get("done"):
                pending.append((subject.get("name", ""), lesson.get("title", "")))
    lines.append("")
    if pending:
        lines.append("📅 خطة الأسبوع الجاي (أول ٣ دروس):")
        for subject_name, title in pending[:3]:
            lines.append("• %s — %s" % (subject_name, title))
    else:
        lines.append("🎉 خلّصت كل الدروس — الأسبوع الجاي مراجعة وامتحانات شاملة.")
    return "\n".join(lines)


def weekly_report_keyboard(user_id):
    """تقرير الأسبوع + زرار يبعته لولي الأمر على واتساب أو تليجرام."""
    text = weekly_report_text(user_id)
    if len(text) > 900:
        text = text[:900].rsplit("\n", 1)[0]
    share = ("https://t.me/share/url?url=" + urllib.parse.quote(CHANNEL_URL, safe="")
             + "&text=" + urllib.parse.quote(text, safe=""))
    return {"inline_keyboard": [[{"text": "📤 ابعت التقرير لولي أمرك", "url": share}],
                                [{"text": "📊 تقدمي", "callback_data": "prog"},
                                 {"text": "🏠 الرئيسية", "callback_data": "home"}]]}


def reminder_keyboard():
    rows = []
    for subject in SUBJECTS:
        label = subject.get("name", "")
        if subject.get("emoji"):
            label = subject["emoji"] + " " + label
        rows.append([{"text": label, "callback_data": "rsub:" + subject["id"]}])
    rows.append([{"text": "❌ إلغاء التذكير", "callback_data": "rstop"}])
    rows.append([{"text": "🔙 رجوع", "callback_data": "home"}])
    return {"inline_keyboard": rows}


def hours_keyboard(subject_id):
    rows, row = [], []
    for hour in range(14, 24):
        row.append({"text": "%02d:00" % hour,
                    "callback_data": "rhour:%s:%d" % (subject_id, hour)})
        if len(row) == 2:
            rows.append(row)
            row = []
    if row:
        rows.append(row)
    rows.append([{"text": "🔙 رجوع", "callback_data": "home"}])
    return {"inline_keyboard": rows}


def reminder_subject_note(user_id):
    record = PROGRESS.get(str(user_id)) or {}
    names = []
    for section in LIB["sections"]:
        if subj_cfg(record, section["k"]).get("remind") and not subj_cfg(record, section["k"]).get("hidden"):
            left = days_to_exam(record, section["k"])
            if left is not None and 0 <= left <= 10:
                names.append("%s (فاضل %d يوم)" % (section["n"], left))
    if not names:
        return ""
    return "\n⏳ قريب: " + " · ".join(names[:3])


def reminder_tick():
    try:
        now = datetime.datetime.now(TZ)
        today = now.strftime("%Y-%m-%d")
        for uid, rem in list(REMINDERS.items()):
            if rem.get("hour") != now.hour or rem.get("last") == today:
                continue
            if (PROGRESS.get(str(uid)) or {}).get("remind") is False:
                continue
            subject = find_subject(rem.get("subject", ""))
            keyboard = None
            if subject:
                keyboard = {"inline_keyboard": [[
                    {"text": "\U0001F4DA افتح " + subject.get("name", ""),
                     "callback_data": "s:" + subject["id"]}]]}
            body = ("\u23F0 تذكير مذاكرة\n\nوقت مراجعة " + reminder_label(rem)
                    + " النهاردة. ابدأ بدرس واحد بس \U0001F4AA")
            due = len(memory_rows(int(uid), due_only=True))
            if due:
                body += "\n\n\U0001F501 وعندك %d درس حفظ مستحق للمراجعة النهاردة." % due
                rows = list((keyboard or {}).get("inline_keyboard") or [])
                rows.append([{"text": "\U0001F501 مراجعة الحفظ",
                              "callback_data": "mrev"}])
                keyboard = {"inline_keyboard": rows}
            left = days_left()
            if left is not None and 0 <= left <= 30:
                body += "\n\n🗓️ فاضل %d يوم للامتحان." % left
            weak = weak_lessons(int(uid), limit=1)
            if weak:
                body += ("\n📉 أضعف درس عندك: %s (%d من %d) — ابدأ بيه."
                         % (weak[0]["title"], weak[0]["best"], weak[0]["total"]))
            send(int(uid), body, keyboard)
            rem["last"] = today
            save_reminders()
            print("reminder sent to %s" % uid, flush=True)
        for uid, record in list(PROGRESS.items()):
            if not isinstance(record, dict) or not record.get("name_set"):
                continue
            if (record.get("remind") is not False and now.weekday() == 6
                    and now.hour >= 18 and record.get("wrep") != week_key()):
                send(int(uid), weekly_report_text(int(uid)))
                record["wrep"] = week_key()
                save_progress()
                print("weekly report sent to %s" % uid, flush=True)
            if record.get("nudge") == today or record.get("remind") is False:
                continue
            last = record.get("last_day")
            if not last:
                continue
            try:
                gap = (now.date() - datetime.date.fromisoformat(str(last))).days
            except Exception:
                continue
            if gap >= 2:
                send(int(uid), "وحشتني يا %s \U0001F44B\nبقالك %d يوم مفتحتش البوت. "
                     "تعالى نكمل درس واحد بس النهاردة \U0001F4AA"
                     % (record.get("name") or "", gap),
                     {"inline_keyboard": [[{"text": "\u25B6\uFE0F كمّل من حيث وقفت",
                                            "callback_data": "resume"}]]})
                record["nudge"] = today
                save_progress()
                print("nudge sent to %s (gap %d)" % (uid, gap), flush=True)
    except Exception as exc:
        print("reminder loop error: %s" % type(exc).__name__, flush=True)


def reminder_loop():
    while True:
        reminder_tick()
        time.sleep(45)


# ------------------------------------------------------------ youtube rss feed
def http_get(url, timeout=30):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (azhar-bot)"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read().decode("utf-8", "replace")


def load_rss_state():
    try:
        with open(RSS_PATH, encoding="utf-8") as fh:
            state = json.load(fh)
            if isinstance(state, dict):
                state.setdefault("seen", [])
                return state
    except Exception:
        pass
    return {"seen": [], "baseline_done": False}


def save_rss_state(state):
    try:
        os.makedirs(DATA_DIR, exist_ok=True)
        tmp = RSS_PATH + ".tmp"
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump(state, fh, ensure_ascii=False)
        os.replace(tmp, RSS_PATH)
    except Exception as exc:
        print("rss save failed: %s" % type(exc).__name__, flush=True)


def resolve_channel_id(state):
    cid = state.get("channel_id")
    if cid:
        return cid
    try:
        html = http_get("https://www.youtube.com/@" + YOUTUBE_HANDLE)
        match = (re.search(r'"channelId":"(UC[0-9A-Za-z_-]{20,24})"', html)
                 or re.search(r'"externalId":"(UC[0-9A-Za-z_-]{20,24})"', html))
        if match:
            return match.group(1)
    except Exception as exc:
        print("rss channel id failed: %s" % type(exc).__name__, flush=True)
    return None


def fetch_videos(channel_id):
    xml = http_get("https://www.youtube.com/feeds/videos.xml?channel_id=" + channel_id)
    ns = {"a": "http://www.w3.org/2005/Atom", "yt": "http://www.youtube.com/xml/schemas/2015"}
    root = ET.fromstring(xml)
    out = []
    for entry in root.findall("a:entry", ns):
        vid = entry.findtext("yt:videoId", default="", namespaces=ns)
        title = entry.findtext("a:title", default="", namespaces=ns)
        published = entry.findtext("a:published", default="", namespaces=ns)
        if vid:
            out.append({"id": vid, "title": title, "published": published})
    return out


def match_lesson(video_title):
    hay = norm(video_title)
    best = None
    for subject in SUBJECTS:
        for index, lesson in enumerate(subject.get("lessons") or []):
            title = lesson.get("title", "")
            name = title.split(":", 1)[1].strip() if ":" in title else title
            words = [w for w in norm(name).split() if len(w) >= 3]
            if not words:
                continue
            hits = sum(1 for w in words if w in hay)
            if hits >= max(2, len(words) - 1):
                ratio = hits / float(len(words))
                if not best or ratio > best[0]:
                    best = (ratio, subject, index, lesson)
    return best


def notify_video(video, hit=None):
    url = "https://youtu.be/" + video["id"]
    lines = ["🎬 فيديو جديد على يوتيوب", "", video.get("title", ""), url]
    buttons = []
    if hit:
        _, subject, index, lesson = hit
        lines += ["", "الفيديو ده لدرس: " + (lesson.get("title") or "")]
        buttons.append([{"text": "📚 افتح الدرس",
                         "callback_data": "l:%s:%d" % (subject["id"], index)}])
    buttons.append([{"text": "▶️ اتفرج على الفيديو", "url": url}])
    sent = failed = 0
    for uid in list(PROGRESS.keys()):
        try:
            if send(int(uid), "\n".join(lines), {"inline_keyboard": buttons}):
                sent += 1
            else:
                failed += 1
        except Exception:
            failed += 1
    print("rss notify %s: sent=%d failed=%d lesson=%s"
          % (video["id"], sent, failed, (hit[3].get("id") if hit else "none")), flush=True)


def rss_loop():
    state = load_rss_state()
    seen = state.setdefault("seen", [])
    channel_id = resolve_channel_id(state)
    print("rss poller started (channel %s)" % (channel_id or "pending"), flush=True)
    while True:
        try:
            if not channel_id:
                channel_id = resolve_channel_id(state)
            if channel_id:
                if state.get("channel_id") != channel_id:
                    state["channel_id"] = channel_id
                    save_rss_state(state)
                videos = fetch_videos(channel_id)
                if not state.get("video_map_backfill"):
                    for video in videos:
                        remember_video(video, match_lesson(video.get("title", "")))
                    state["video_map_backfill"] = True
                    save_rss_state(state)
                if not state.get("baseline_done"):
                    for video in videos:
                        if video["id"] not in seen:
                            seen.append(video["id"])
                        remember_video(video, match_lesson(video.get("title", "")))
                    state["baseline_done"] = True
                    save_rss_state(state)
                    print("rss baseline: %d videos" % len(seen), flush=True)
                else:
                    fresh = [v for v in videos if v["id"] not in seen]
                    for video in reversed(fresh):
                        hit = match_lesson(video.get("title", ""))
                        notify_video(video, hit)
                        remember_video(video, hit)
                        seen.append(video["id"])
                    if fresh:
                        save_rss_state(state)
                if len(seen) > 200:
                    del seen[:-200]
        except Exception as exc:
            print("rss loop error: %s" % type(exc).__name__, flush=True)
        time.sleep(300)


# ---------------------------------------------------------------------- search
_TASHKEEL = re.compile(r"[\u0617-\u061A\u064B-\u0652\u0670\u0640]")


def norm(text):
    text = _TASHKEEL.sub("", text or "")
    for a, b in (("أ", "ا"), ("إ", "ا"), ("آ", "ا"), ("ى", "ي"), ("ة", "ه"),
                 ("ؤ", "و"), ("ئ", "ي")):
        text = text.replace(a, b)
    return " ".join(text.split()).strip()


_SEARCH_INDEX = {}


def _lesson_fragments(subject, lesson):
    """كل نص الدرس المتاح للبحث: العنوان والملخص والأسئلة والمصطلحات."""
    key = lesson.get("id") or ""
    cached = _SEARCH_INDEX.get(key)
    if cached:
        return cached
    frags = []
    if lesson.get("title"):
        frags.append(lesson["title"])
    if lesson.get("section"):
        frags.append(lesson["section"])
    for line in lesson.get("summary") or []:
        frags.append(str(line))
    for quiz in QUIZZES.get(key) or []:
        if quiz.get("q"):
            frags.append(str(quiz["q"]))
        for option in quiz.get("o") or []:
            frags.append(str(option))
    block = TYPES.get(key) or {}
    for item in block.get("tf") or []:
        frags.append(str(item[0]))
    for item in block.get("fill") or []:
        frags.append(str(item[0]))
    for pairs in block.get("match") or []:
        for term, definition in pairs:
            frags.append("%s: %s" % (term, definition))
    entry = {"norm": norm(" ".join(frags)), "frags": frags}
    _SEARCH_INDEX[key] = entry
    return entry


def search_lessons(query):
    load_quizzes()
    load_types()
    q = norm(query)
    if len(q) < 2:
        return []
    hits = []
    for subject in SUBJECTS:
        for index, lesson in enumerate(subject.get("lessons") or []):
            entry = _lesson_fragments(subject, lesson)
            if q not in entry["norm"]:
                continue
            in_title = q in norm(lesson.get("title", ""))
            reason = ""
            for frag in entry["frags"]:
                if q in norm(frag):
                    reason = frag
                    break
            hits.append((0 if in_title else 1, subject, index, lesson, reason))
    hits.sort(key=lambda row: row[0])
    return [(subject, index, lesson, reason)
            for rank, subject, index, lesson, reason in hits][:12]


def do_search(chat_id, message_id, query):
    hits = search_lessons(query)
    lib_hits = library_search(query, limit=6)
    if not hits and not lib_hits:
        text = ("مفيش نتايج لـ «%s» .\n"
                "البحث بيدور في عناوين الدروس والملفات وأسئلتها ومصطلحاتها.\n"
                "جرب كلمة تانية زي: وضوء، تيمم، تشابه، أعداد مركبة." % query)
        if message_id:
            edit(chat_id, message_id, text, back_keyboard())
        else:
            send(chat_id, text, back_keyboard())
        return
    lines = ["🔎 نتايج البحث عن «%s»:" % query, ""]
    rows = []
    for subject, index, lesson, reason in hits:
        title = lesson.get("title", "")
        lines.append("• %s" % title)
        if reason and norm(reason) != norm(title):
            lines.append("   ↳ %s" % reason[:110])
        rows.append([{"text": _clip(title, 44),
                      "callback_data": "l:%s:%d" % (subject["id"], index)}])
    for section, index, item in lib_hits:
        lines.append("• %s — %s" % (item["t"], section["n"]))
        rows.append([{"text": _clip(item["t"], 44),
                      "callback_data": "lbi:%s:%d" % (section["k"], index)}])
    rows.append([{"text": "🔎 دوّر جوه الملازم", "callback_data": "msearch"}])
    rows.append([{"text": "🏠 الرئيسية", "callback_data": "home"},
                 {"text": "🔙 رجوع", "callback_data": "home"}])
    text = with_footer("\n".join(lines))
    keyboard = {"inline_keyboard": rows}
    if message_id:
        edit(chat_id, message_id, text, keyboard)
    else:
        send(chat_id, text, keyboard)


def welcome_text(user_id):
    record = PROGRESS.get(str(user_id)) or {}
    name = (record.get("name") or "").strip()
    base = WELCOME
    if name:
        base = "أهلًا يا %s 👋\n\n" % name + WELCOME
    if not SUBJECTS:
        base += "\n\n" + EMPTY_SUBJECT
    return base


def render_menu(chat_id, message_id=None, reply_to=None, user_id=None):
    text = with_footer(welcome_text(user_id) if user_id else
                       (WELCOME if SUBJECTS else WELCOME + "\n\n" + EMPTY_SUBJECT))
    keyboard = subjects_keyboard() if SUBJECTS else None
    if message_id:
        edit(chat_id, message_id, text, keyboard)
        return
    photo = os.path.join(ASSETS, "welcome.png")
    if os.path.exists(photo):
        resp = send_photo(chat_id, photo, text, keyboard, cache_key="welcome")
        if resp and resp.get("ok"):
            return
    send(chat_id, text, keyboard, reply_to=reply_to)


def open_menu(chat_id, user_id, message_id=None, reply_to=None, fresh=True):
    member, error = check_membership(user_id, fresh=fresh)
    if error:
        show_gate_error(chat_id, message_id, reply_to)
        return
    if not member:
        show_gate(chat_id, message_id, reply_to)
        return
    record = user_record(user_id)
    if not record.get("name_set"):
        _ask_name[user_id] = time.time()
        ask_name(chat_id, reply_to=reply_to)
        return
    render_menu(chat_id, message_id, reply_to, user_id=user_id)


def ask_name(chat_id, reply_to=None):
    send(chat_id, "آخر حاجة: اسمك إيه؟ اكتبه وأنا هفتكره بعد كده 👇", reply_to=reply_to)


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
        open_menu(chat_id, user_id, message_id=message_id)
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
    if not data.startswith("ln:"):
        _note_await.pop(user_id, None)
    if not data.startswith("xdate:"):
        _date_await.pop(user_id, None)
    if data != "msearch":
        _memo_await.pop(user_id, None)
    if data != "fb":
        _fb.pop(user_id, None)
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
    if data == "favs":
        favs_menu(chat_id, message_id, user_id)
        return
    if data.startswith("fav:"):
        parts = data.split(":")
        subject = find_subject(parts[1]) if len(parts) > 2 else None
        try:
            index = int(parts[2])
        except (IndexError, ValueError):
            index = -1
        lessons = (subject or {}).get("lessons") or []
        if not subject or index < 0 or index >= len(lessons):
            render_menu(chat_id, message_id)
            return
        lesson = lessons[index]
        lesson_id = lesson.get("id") or ""
        record = user_record(user_id)
        favs = favorite_ids(record)
        if lesson_id in favs:
            favs.remove(lesson_id)
            toast = "شيلناه من المفضلة"
        else:
            favs.append(lesson_id)
            toast = "اتحفظ في المفضلة 📌"
        record["favs"] = favs
        save_progress()
        answer_cb(cb.get("id"), toast)
        typing(chat_id)
        send_lesson(chat_id, subject, index, user_id)
        return
    if data == "hub":
        hub_screen(chat_id, message_id, user_id)
        return
    if data == "adq":
        quiz_start_adaptive(chat_id, user_id)
        return
    if data == "quests":
        quests_screen(chat_id, message_id, user_id)
        return
    if data == "nt":
        notify_screen(chat_id, message_id, user_id)
        return
    if data.startswith("ntg:"):
        record = user_record(user_id)
        label, value = toggle_notify(record, data.split(":", 1)[1])
        save_progress()
        answer_cb(cb.get("id"), ("%s: %s" % (label, "شغال" if value else "مقفول"))
                  if label else "مش متاح")
        notify_screen(chat_id, message_id, user_id)
        return
    if data == "cmp":
        body = compare_text(user_id) + "\n" + trend_line(user_record(user_id))
        edit(chat_id, message_id, with_footer(body),
             {"inline_keyboard": [[{"text": "🏆 لوحة الشرف", "callback_data": "board"},
                                   {"text": "🎮 مركز التقدم", "callback_data": "hub"}],
                                  [{"text": "🏠 الرئيسية", "callback_data": "home"}]]})
        return
    if data == "chboard":
        challenges_board(chat_id, message_id, user_id)
        return
    if data.startswith("cust:"):
        customize_screen(chat_id, message_id, user_id, data.split(":", 1)[1])
        return
    if data.startswith("sg:"):
        subj_goal_screen(chat_id, message_id, user_id, data.split(":", 1)[1])
        return
    if data.startswith("sgv:"):
        _, key, value = data.split(":")
        set_subj_cfg(user_record(user_id), key, goal=int(value))
        answer_cb(cb.get("id"), "الهدف اتظبط")
        customize_screen(chat_id, message_id, user_id, key)
        return
    if data.startswith("sl:"):
        key = data.split(":", 1)[1]
        record = user_record(user_id)
        order = ["easy", "normal", "hard"]
        current = subj_cfg(record, key).get("level")
        nxt = order[(order.index(current) + 1) % 3] if current in order else "normal"
        set_subj_cfg(record, key, level=nxt)
        answer_cb(cb.get("id"), "الصعوبة: " + LEVEL_LABELS.get(nxt, nxt))
        customize_screen(chat_id, message_id, user_id, key)
        return
    if data.startswith("sr:"):
        key = data.split(":", 1)[1]
        record = user_record(user_id)
        cfg = set_subj_cfg(record, key, remind=not subj_cfg(record, key)["remind"])
        answer_cb(cb.get("id"), "التذكير: " + ("شغال" if cfg["remind"] else "مقفول"))
        customize_screen(chat_id, message_id, user_id, key)
        return
    if data.startswith("so:"):
        key = data.split(":", 1)[1]
        record = user_record(user_id)
        order_list = ["default", "short", "undone"]
        current = subj_cfg(record, key).get("order")
        nxt = order_list[(order_list.index(current) + 1) % 3] if current in order_list else "default"
        set_subj_cfg(record, key, order=nxt)
        answer_cb(cb.get("id"), ORDER_LABELS.get(nxt, nxt))
        customize_screen(chat_id, message_id, user_id, key)
        return
    if data.startswith("sh:"):
        key = data.split(":", 1)[1]
        record = user_record(user_id)
        cfg = set_subj_cfg(record, key, hidden=not subj_cfg(record, key)["hidden"])
        answer_cb(cb.get("id"), "المادة اتخفت" if cfg["hidden"] else "المادة رجعت")
        if cfg["hidden"]:
            data_lib = library_menu(user_id)
            edit(chat_id, message_id, with_footer(data_lib[0]), data_lib[1])
        else:
            customize_screen(chat_id, message_id, user_id, key)
        return
    if data == "msearch":
        _memo_await[user_id] = time.time()
        edit(chat_id, message_id,
             with_footer("🔎 اكتب كلمة أو جملة وأنا أدوّر جوه كل الملازم وأقولك الصفحة."),
             {"inline_keyboard": [[{"text": "🏠 الرئيسية", "callback_data": "home"}]]})
        return
    if data == "rv":
        reviews_screen(chat_id, message_id, user_id)
        return
    if data.startswith("rvd:"):
        item_id = data.split(":", 1)[1]
        record = user_record(user_id)
        result = advance_review(record, item_id)
        save_progress()
        answer_cb(cb.get("id"), "تمام ✅ اتجدولت المراجعة الجاية" if isinstance(result, dict)
                  else "خلصت مراجعة الملف ده 🎉")
        reviews_screen(chat_id, message_id, user_id)
        return
    if data.startswith("mpg:"):
        parts = data.split(":")
        if len(parts) < 4 or not parts[2].isdigit() or not parts[3].isdigit():
            render_menu(chat_id, message_id)
            return
        memo_page_view(chat_id, message_id, user_id, parts[1], int(parts[2]), int(parts[3]))
        return
    if data.startswith("msrch:"):
        key = data.split(":", 1)[1]
        _memo_await[user_id] = time.time()
        section = find_section(key)
        _memo_subject[user_id] = (section or {}).get("n") or ""
        edit(chat_id, message_id, with_footer(
            "🔎 اكتب كلمة وأنا أدوّر جوه ملازم «%s» بس." % ((section or {}).get("n") or "")),
            {"inline_keyboard": [[{"text": "🏠 الرئيسية", "callback_data": "home"}]]})
        return
    if data == "tools":
        tools_index(chat_id, message_id, user_id)
        return
    if data == "room":
        room_screen(chat_id, message_id, user_id)
        return
    if data == "rmjoin":
        ok, msg_text = room_join(user_record(user_id), user_id)
        answer_cb(cb.get("id"), msg_text)
        room_screen(chat_id, message_id, user_id)
        return
    if data == "rmleave":
        ok, msg_text = room_leave(user_id)
        answer_cb(cb.get("id"), msg_text)
        room_screen(chat_id, message_id, user_id)
        return
    if data.startswith("rmnew:"):
        try:
            minutes = int(data.split(":", 1)[1])
        except ValueError:
            minutes = 25
        room_start(minutes)
        room_join(user_record(user_id), user_id)
        answer_cb(cb.get("id"), "الجلسة بدأت 👥")
        room_screen(chat_id, message_id, user_id)
        return
    if data == "sess":
        sessions_screen(chat_id, message_id, user_id)
        return
    if data == "sb":
        subject_board_screen(chat_id, message_id, user_id)
        return
    if data.startswith("sb:"):
        subject_board_screen(chat_id, message_id, user_id, data.split(":", 1)[1])
        return
    if data == "spr":
        sprint_picker(chat_id, message_id, user_id)
        return
    if data.startswith("spr:"):
        sprint_screen(chat_id, message_id, user_id, data.split(":", 1)[1])
        return
    if data == "rec":
        if message_id:
            recommend_screen(chat_id, message_id, user_id)
        else:
            body, keyboard = _recommend_body(user_id)
            send(chat_id, with_footer(body), keyboard)
        return
    if data == "diag":
        body, keyboard = diagnosis_text(user_record(user_id))
        if message_id:
            edit(chat_id, message_id, with_footer(body), keyboard)
        else:
            send(chat_id, with_footer(body), keyboard)
        return
    if data == "splan":
        if message_id:
            plan_screen(chat_id, message_id, user_id)
        else:
            body, keyboard = _plan_body(user_id)
            send(chat_id, with_footer(body), keyboard)
        return
    if data == "splannew":
        build_smart_plan(user_record(user_id))
        answer_cb(cb.get("id"), "عملت خطة جديدة 🗓️")
        plan_screen(chat_id, message_id, user_id)
        return
    if data == "splanmin":
        minutes_screen(chat_id, message_id, user_id)
        return
    if data.startswith("smin:"):
        try:
            mins = int(data.split(":", 1)[1])
        except ValueError:
            mins = SMART_DEFAULT_MINUTES
        record = user_record(user_id)
        record["minutes"] = max(10, min(240, mins))
        build_smart_plan(record)
        answer_cb(cb.get("id"), "تمام، الخطة اتظبطت")
        plan_screen(chat_id, message_id, user_id)
        return
    if data == "xdates":
        if message_id:
            exam_dates_screen(chat_id, message_id, user_id)
        else:
            body, keyboard = _dates_body(user_id)
            send(chat_id, with_footer(body), keyboard)
        return
    if data.startswith("xdate:"):
        record = user_record(user_id)
        _date_await[user_id] = {"key": data.split(":", 1)[1], "ts": time.time()}
        section = find_section(data.split(":", 1)[1])
        send(chat_id, "📅 اكتب تاريخ امتحان «%s» بالشكل ده: 2026-01-05"
             % (section or {}).get("n", ""), back_keyboard("hub"))
        return
    if data == "records":
        body = records_text(user_record(user_id))
        if message_id:
            edit(chat_id, message_id, with_footer(body),
                 {"inline_keyboard": [[{"text": "🎯 رشّحلي", "callback_data": "rec"},
                                       {"text": "🏠 الرئيسية", "callback_data": "home"}]]})
        else:
            send(chat_id, with_footer(body),
                 {"inline_keyboard": [[{"text": "🎯 رشّحلي", "callback_data": "rec"},
                                       {"text": "🏠 الرئيسية", "callback_data": "home"}]]})
        return
    if data == "goal":
        goal_screen(chat_id, message_id, user_id)
        return
    if data.startswith("gset:"):
        try:
            target = int(data.split(":", 1)[1])
        except ValueError:
            target = 0
        record = user_record(user_id)
        record["goal"] = max(0, min(1000, target))
        save_progress()
        answer_cb(cb.get("id"), "الهدف اتظبط" if target else "شلت الهدف")
        goal_screen(chat_id, message_id, user_id)
        return
    if data == "tmr":
        timer_screen(chat_id, message_id, user_id)
        return
    if data.startswith("tms:"):
        try:
            minutes = int(data.split(":", 1)[1])
        except ValueError:
            minutes = 25
        record = user_record(user_id)
        start_timer(record, max(5, min(180, minutes)))
        answer_cb(cb.get("id"), "الجلسة بدأت ⏱️")
        timer_screen(chat_id, message_id, user_id)
        return
    if data == "tmrdone":
        record = user_record(user_id)
        ok = finish_timer(record, chat_id)
        answer_cb(cb.get("id"), "تم ✅" if ok else "مفيش جلسة شغالة")
        timer_screen(chat_id, message_id, user_id)
        return
    if data == "nlist":
        notes_list(chat_id, message_id, user_id)
        return
    if data.startswith("ln:"):
        parts = data.split(":")
        if len(parts) < 3 or not parts[-1].isdigit():
            render_menu(chat_id, message_id)
            return
        note_prompt(chat_id, user_id, parts[1], int(parts[-1]))
        return
    if data == "frz":
        record = user_record(user_id)
        ok, msg = buy_freeze(record)
        answer_cb(cb.get("id"), msg)
        hub_screen(chat_id, message_id, user_id)
        return
    if data == "recap":
        record = user_record(user_id)
        edit(chat_id, message_id, with_footer(weekly_recap_text(record)),
             {"inline_keyboard": [[{"text": "🎮 مركز التقدم", "callback_data": "hub"},
                                   {"text": "🏠 الرئيسية", "callback_data": "home"}]]})
        return
    if data == "bgx":
        badges_screen(chat_id, message_id, user_id)
        return
    if data == "refs":
        refs_screen(chat_id, message_id, user_id)
        return
    if data == "chal":
        challenge_screen(chat_id, message_id, user_id)
        return
    if data.startswith("sd:"):
        body, keyboard = subject_dash_text(data[3:], user_id)
        if not body:
            render_menu(chat_id, message_id)
            return
        edit(chat_id, message_id, with_footer(body), keyboard)
        return
    if data == "more":
        edit(chat_id, message_id, with_footer("➕ أدوات زيادة:"), more_keyboard())
        return
    if data == "remind":
        record = user_record(user_id)
        record["remind"] = not (record.get("remind") is not False)
        save_progress()
        answer_cb(cb.get("id"), "التذكير اليومي اتقفل 🔕" if record["remind"] is False
                  else "التذكير اليومي اشتغل 🔔")
        data = "settings"  # يعرض الإعدادات تاني بالحالة الجديدة
    if data == "settings":
        record = user_record(user_id)
        badges = " ".join(BADGES[b] for b in (record.get("badges") or []) if b in BADGES) or "لسه مفيش"
        invite = ("https://t.me/share/url?url=" +
                  urllib.parse.quote("https://t.me/AzharGoo2027Bot?start=ref_%s" % user_id, safe="") +
                  "&text=" + urllib.parse.quote("بوت مراجعات أولى ثانوي أزهر (عام)", safe=""))
        text = ("⚙️ الإعدادات\n\n👤 الاسم: %s\n🏅 النقاط: %d\n🔥 الستريك: %d يوم\n🎖️ الشارات: %s"
                % (record.get("name") or "مش متسجل", int(record.get("points") or 0),
                   int(record.get("streak") or 0), badges))
        edit(chat_id, message_id, with_footer(text), {"inline_keyboard": [
            [{"text": "✏️ غيّر اسمي", "callback_data": "rename"}],
            [{"text": ("🔕 التذكير اليومي: مقفول" if record.get("remind") is False
                       else "🔔 التذكير اليومي: شغال"), "callback_data": "remind"}],
            [{"text": "🤝 اعزم صاحبك", "url": invite}],
            [{"text": "🏠 الرئيسية", "callback_data": "home"}],
            [{"text": "🔙 رجوع", "callback_data": "home"}]]})
        return
    if data == "rename":
        _ask_name[user_id] = time.time()
        edit(chat_id, message_id, "اكتب اسمك الجديد 👇", back_keyboard())
        return
    if data.startswith("cards:"):
        typing(chat_id)
        cards_start(chat_id, user_id, find_subject(data[6:]))
        return
    if data == "reveal":
        reveal_card(chat_id, message_id, user_id)
        return
    if data == "nextcard":
        send_card(chat_id, user_id)
        return
    if data == "errors":
        typing(chat_id)
        edit(chat_id, message_id, with_footer(errors_text(user_id)), errors_keyboard(user_id))
        return
    if data == "errquiz":
        set_quest_flag(user_record(user_id), "errors")
        check_quests(user_record(user_id), chat_id)
        typing(chat_id)
        quiz_start_from_errors(chat_id, user_id)
        return
    if data == "night":
        typing(chat_id)
        edit(chat_id, message_id, with_footer(night_plan_text(user_id)), back_keyboard())
        return
    if data == "skip":
        state = _quiz_state.get(user_id)
        if state:
            state["await_text"] = False
            index = state["i"]
            if index < len(state["questions"]):
                question = state["questions"][index]
                if question.get("type") == "match":
                    answer_cb(cb.get("id"))
                    check_match_answer(chat_id, user_id, "")
                    return
                answer_cb(cb.get("id"), "الصح: " + (question.get("answers") or [""])[0])
                state["i"] = index + 1
                send_question(chat_id, user_id)
                return
        answer_cb(cb.get("id"))
        return
    if data.startswith("match:"):
        typing(chat_id)
        quiz_start_match(chat_id, user_id, find_subject(data[6:]))
        return
    if data.startswith("tf:"):
        typing(chat_id)
        quiz_start_typed(chat_id, user_id, find_subject(data[3:]), "tf")
        return
    if data.startswith("fill:"):
        typing(chat_id)
        quiz_start_typed(chat_id, user_id, find_subject(data[5:]), "fill")
        return
    if data.startswith("lq:"):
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
        load_types()
        block = TYPES.get(lesson.get("id") or "") or {}
        rows = []
        if block.get("tf"):
            rows.append([{"text": "📝 صح/غلط (%d سؤال)" % len(block["tf"]),
                          "callback_data": "ltf:%s:%d" % (subject["id"], index)}])
        if block.get("fill"):
            rows.append([{"text": "✍️ أكمل (%d سؤال)" % len(block["fill"]),
                          "callback_data": "lfill:%s:%d" % (subject["id"], index)}])
        if block.get("match"):
            rows.append([{"text": "🔗 توصيل (٣ أسئلة)",
                          "callback_data": "lmatch:%s:%d" % (subject["id"], index)}])
        rows.append([{"text": "🔙 رجوع للدرس",
                      "callback_data": "l:%s:%d" % (subject["id"], index)}])
        edit(chat_id, message_id,
             "🧪 اختبر نفسك في: %s\nاختار نوع الأسئلة:" % lesson.get("title", ""),
             {"inline_keyboard": rows})
        return
    if data.startswith("ltf:") or data.startswith("lfill:") or data.startswith("lmatch:"):
        kind = ("tf" if data.startswith("ltf:")
                else ("fill" if data.startswith("lfill:") else "match"))
        parts = data.split(":")
        subject = find_subject(parts[1]) if len(parts) > 2 else None
        if not subject or not parts[-1].isdigit():
            render_menu(chat_id, message_id)
            return
        index = int(parts[-1])
        lessons = subject.get("lessons") or []
        if index < 0 or index >= len(lessons):
            send(chat_id, NO_LESSON, back_keyboard())
            return
        lid = lessons[index].get("id") or ""
        typing(chat_id)
        if kind == "match":
            quiz_start_match(chat_id, user_id, subject, only_lesson=lid)
        else:
            quiz_start_typed(chat_id, user_id, subject, kind, only_lesson=lid)
        return
    if data.startswith("level:"):
        typing(chat_id)
        quiz_start_level(chat_id, user_id, find_subject(data[6:]))
        return
    if data.startswith("ext:"):
        typing(chat_id)
        quiz_start_comprehensive(chat_id, user_id, find_subject(data[4:]), timed=True)
        return
    if data == "vids":
        body, keyboard = videos_menu()
        edit(chat_id, message_id, with_footer(body), keyboard)
        return
    if data == "dict":
        load_types()
        body, keyboard = dict_menu()
        edit(chat_id, message_id, with_footer(body), keyboard)
        return
    if data.startswith("dict:"):
        load_types()
        parts = data.split(":")
        subject = find_subject(parts[1]) if len(parts) > 2 else None
        if not subject or not parts[-1].isdigit():
            render_menu(chat_id, message_id)
            return
        index = int(parts[-1])
        lessons = subject.get("lessons") or []
        if index < 0 or index >= len(lessons):
            send(chat_id, NO_LESSON, back_keyboard())
            return
        lesson = lessons[index]
        edit(chat_id, message_id, with_footer(dict_text(subject, lesson)),
             {"inline_keyboard": [
                 [{"text": "🧪 اختبرني في الدرس ده",
                   "callback_data": "lq:%s:%d" % (subject["id"], index)}],
                 [{"text": "🔙 القاموس", "callback_data": "dict"},
                  {"text": "🏠 الرئيسية", "callback_data": "home"}]]})
        return
    if data == "mrev":
        typing(chat_id)
        body, keyboard = memory_screen(user_id)
        edit(chat_id, message_id, with_footer(body), keyboard)
        return
    if data.startswith("mem:") or data.startswith("mrevd:"):
        advancing = data.startswith("mrevd:")
        parts = data.split(":")
        subject = find_subject(parts[1]) if len(parts) > 2 else None
        if not subject or not parts[-1].isdigit():
            render_menu(chat_id, message_id)
            return
        index = int(parts[-1])
        lessons = subject.get("lessons") or []
        if index < 0 or index >= len(lessons):
            send(chat_id, NO_LESSON, back_keyboard())
            return
        lesson = lessons[index]
        days, again = mark_memorized(user_id, subject, lesson)
        if advancing:
            body, keyboard = memory_screen(user_id)
            edit(chat_id, message_id, with_footer(body), keyboard)
            return
        edit(chat_id, message_id,
             with_footer("✅ تمام، سجلت إنك حفظت: %s\n\n"
                         "المراجعة الجاية بعد %s، وبعدها ٧ ثم ١٤ ثم ٣٠ يومًا. "
                         "هتلاقيها في «🔁 مراجعة الحفظ»، ولو مفعّل التذكير اليومي هتوصلك في رسالته."
                         % (lesson.get("title", ""), _ar_days(days))),
             {"inline_keyboard": [
                 [{"text": "🔁 مراجعة الحفظ", "callback_data": "mrev"}],
                 [{"text": "📚 رجوع للدرس", "callback_data": "l:%s:%d" % (subject["id"], index)}],
                 [{"text": "🏠 الرئيسية", "callback_data": "home"}]]})
        return
    if data == "redo":
        questions = _redo.pop(user_id, None)
        if not questions:
            answer_cb(cb.get("id"), "مفيش أسئلة غلط محفوظة")
            return
        answer_cb(cb.get("id"))
        total = sum(3 if q.get("type") == "match" else 1 for q in questions)
        _quiz_state[user_id] = {"subject": "", "lesson": "__redo__",
                                "title": "اللي غلطت فيه", "questions": questions,
                                "i": 0, "score": 0, "total": total, "chat": chat_id}
        send(chat_id, "🔁 عيد اللي غلطت فيه: %d سؤال، نفس الأسئلة اللي غلطت فيها."
             % len(questions))
        send_question(chat_id, user_id)
        return
    if data == "weakq":
        answer_cb(cb.get("id"))
        typing(chat_id)
        quiz_start_weak(chat_id, user_id)
        return
    if data == "mock":
        answer_cb(cb.get("id"))
        typing(chat_id)
        quiz_start_mock(chat_id, user_id)
        return
    if data == "fast":
        answer_cb(cb.get("id"))
        quiz_start_whole(chat_id, user_id, limit=5,
                         header="⚡ امتحان سريع: ٥ أسئلة من كل المنهج، سؤال من كل درس.")
        return
    if data == "bigx":
        typing(chat_id)
        quiz_start_whole(chat_id, user_id)
        return
    if data == "today":
        typing(chat_id)
        body, keyboard = today_plan(user_id)
        edit(chat_id, message_id, with_footer(body), keyboard)
        return
    if data == "weak":
        typing(chat_id)
        body, keyboard = weak_screen(user_id)
        edit(chat_id, message_id, with_footer(body), keyboard)
        return
    if data == "week":
        typing(chat_id)
        body, keyboard = week_plan(user_id)
        edit(chat_id, message_id, with_footer(body), keyboard)
        return
    if data == "daily":
        typing(chat_id)
        quiz_start_daily(chat_id, user_id)
        return
    if data == "fb":
        feedback_start(chat_id, message_id, user_id)
        return
    if data == "prog":
        typing(chat_id)
        edit(chat_id, message_id, with_footer(progress_text(user_id)),
             {"inline_keyboard": [
                 [{"text": "📉 أضعف دروسك", "callback_data": "weak"},
                  {"text": "📌 خطة النهاردة", "callback_data": "today"}],
                 [{"text": "🏠 الرئيسية", "callback_data": "home"}]]})
        return
    if data == "board":
        typing(chat_id)
        edit(chat_id, message_id, with_footer(leaderboard_text(user_id)), back_keyboard())
        return
    if data == "resume":
        found = next_lesson(user_id)
        if not found:
            edit(chat_id, message_id,
                 with_footer("🎉 خلّصت كل الدروس المتاحة!\nجرّب الامتحان الشامل."), back_keyboard())
            return
        subject, index, lesson = found
        typing(chat_id)
        send_lesson(chat_id, subject, index, user_id)
        return
    if data == "count":
        typing(chat_id)
        edit(chat_id, message_id, with_footer(countdown_text(user_id)), back_keyboard())
        return
    if data == "plan":
        typing(chat_id)
        edit(chat_id, message_id, with_footer(schedule_text(user_id)), back_keyboard())
        return
    if data == "wrep":
        typing(chat_id)
        edit(chat_id, message_id, with_footer(weekly_report_text(user_id)),
             weekly_report_keyboard(user_id))
        return
    if data == "allpdf":
        typing(chat_id)
        send_all_pdfs(chat_id)
        return
    if data.startswith("ex:"):
        subject = find_subject(data[3:])
        if not subject:
            render_menu(chat_id, message_id)
            return
        typing(chat_id)
        quiz_start_comprehensive(chat_id, user_id, subject)
        return
    if data == "links":
        rows = []
        for i in range(0, len(LINKS), 2):
            pair = LINKS[i:i + 2]
            rows.append([{"text": label, "url": url} for label, url in pair])
        rows.append([{"text": "🏠 الرئيسية", "callback_data": "home"}])
        edit(chat_id, message_id,
             with_footer("👤 المصري Goo — يوسف إسلام\n\nكل اللينكات الرسمية هنا 👇"),
             {"inline_keyboard": rows})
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
    if data.startswith("smix:"):
        subject = find_subject(data[5:])
        if not subject:
            render_menu(chat_id, message_id)
            return
        typing(chat_id)
        quiz_start_subject_mixed(chat_id, user_id, subject)
        return
    if data.startswith("lpdf:"):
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
        lessons = subject.get("lessons") or []
        if not (0 <= index < len(lessons)):
            send(chat_id, NO_LESSON)
            return
        lesson = lessons[index]
        caption = with_footer("📄 %s\n%s" % (lesson.get("title", ""),
                                              ("الصفحات: " + lesson["pages"])
                                              if lesson.get("pages") else ""))
        cache_key = "doc-" + (lesson.get("id") or "")
        cached = FILE_IDS.get(cache_key)
        if cached:
            resp = api("sendDocument", {"chat_id": chat_id, "document": cached,
                                        "caption": caption})
            if resp and resp.get("ok"):
                return
        path = lesson_pdf_path(lesson)
        if not path:
            send(chat_id, "الملزمة دي مش متاحة كملف عندي — افتحها من لينك الدرس.",
                 back_keyboard())
            return
        typing(chat_id)
        resp = send_document(chat_id, path, caption, back_keyboard())
        if resp and resp.get("ok"):
            try:
                FILE_IDS[cache_key] = resp["result"]["document"]["file_id"]
                save_file_ids()
            except Exception:
                pass
        elif resp is not None:
            send(chat_id, "مقدرتش أبعت الملف، جرب تاني.", back_keyboard())
        return
    if data.startswith("lmix:"):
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
        typing(chat_id)
        quiz_start_lesson_mixed(chat_id, user_id, subject, index)
        return
    if data.startswith("lqt:"):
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
        typing(chat_id)
        quiz_start(chat_id, user_id, subject, index, timed=True)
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
    if data == "lib":
        refresh_library()
        body, keyboard = library_menu(user_id)
        edit(chat_id, message_id, with_footer(body), keyboard)
        return
    if data.startswith("lbi:"):
        parts = data.split(":")
        if len(parts) < 3 or not parts[-1].isdigit():
            render_menu(chat_id, message_id)
            return
        body, keyboard = library_item_view(parts[1], int(parts[-1]), user_id)
        if not body:
            render_menu(chat_id, message_id)
            return
        typing(chat_id)
        edit(chat_id, message_id, with_footer(body), keyboard)
        return
    if data.startswith("lbd:"):
        parts = data.split(":")
        if len(parts) < 3 or not parts[-1].isdigit():
            render_menu(chat_id, message_id)
            return
        done = library_toggle_done(user_id, parts[1], int(parts[-1]))
        if done is None:
            render_menu(chat_id, message_id)
            return
        answer_cb(cb.get("id"), "تمام ✅ سجلت إنك خلصته" if done else "شيلت العلامة")
        body, keyboard = library_item_view(parts[1], int(parts[-1]), user_id)
        if body:
            edit(chat_id, message_id, with_footer(body), keyboard)
        return
    if data.startswith("lbpdf:"):
        parts = data.split(":")
        if len(parts) < 3 or not parts[-1].isdigit():
            render_menu(chat_id, message_id)
            return
        section = find_section(parts[1])
        items = (section or {}).get("items") or []
        index = int(parts[-1])
        if index >= len(items) or not items[index]["pdf"]:
            send(chat_id, "الملف ده مش متاح، جرب تاني.", back_keyboard())
            return
        item = items[index]
        typing(chat_id)
        caption = with_footer("📄 %s\n%s" % (item["t"],
                                              ("%d صفحة" % item["p"]) if item["p"] else ""))
        resp = send_document_url(chat_id, item["pdf"], caption)
        if not (resp and resp.get("ok")):
            send(chat_id, "مقدرتش أبعت الملف، افتحه من لينك الدرس.", back_keyboard())
        return
    if data.startswith("lbv:"):
        refresh_library()
        body, keyboard = library_section_videos(data[4:])
        if not body:
            body, keyboard = videos_menu()
        edit(chat_id, message_id, with_footer(body), keyboard)
        return
    if data.startswith("lb:"):
        refresh_library()
        body, keyboard = library_section_view(data[3:], user_id)
        if not body:
            render_menu(chat_id, message_id)
            return
        edit(chat_id, message_id, with_footer(body), keyboard)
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
            edit(chat_id, message_id, with_footer(name + "\n\n" + EMPTY_SUBJECT), back_keyboard())
            return
        typing(chat_id)
        record = user_record(user_id)
        done_map = record.get("lessons") or {}
        done = sum(1 for lesson in lessons
                   if (done_map.get(lesson.get("id")) or {}).get("done"))
        tried = [entry for entry in (done_map.get(lesson.get("id")) or {}
                                     for lesson in lessons) if entry.get("best")]
        head = name + "\n\n"
        if done or tried:
            line = "خلصت %d من %d" % (done, len(lessons))
            if tried:
                line += " • متوسطك %d%%" % int(round(
                    sum(entry["best"] for entry in tried) * 100.0 /
                    sum(entry.get("total") or 10 for entry in tried)))
            head += line + "\n\n"
        caption = with_footer(head + "اختار الدرس:")
        icon = os.path.join(ASSETS, "subject-%s.png" % subject["id"])
        if os.path.exists(icon):
            resp = send_photo(chat_id, icon, caption, lessons_keyboard(subject),
                              cache_key="subject-" + subject["id"])
            if resp and resp.get("ok"):
                return
        edit(chat_id, message_id, caption, lessons_keyboard(subject))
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
        typing(chat_id)
        send_lesson(chat_id, subject, index, user_id)
        return
    render_menu(chat_id, message_id)


def handle_message(msg):
    chat_id = (msg.get("chat") or {}).get("id")
    if not chat_id:
        return
    user_id = (msg.get("from") or {}).get("id")
    remember_name(user_id, msg.get("from"))
    text = (msg.get("text") or "").strip()
    command = text.split()[0].lower().split("@")[0] if text else ""
    quiz_state = _quiz_state.get(user_id)
    if quiz_state and quiz_state.get("await_text") and text and not text.startswith("/"):
        quiz_state["await_text"] = False
        index = quiz_state["i"]
        current = (quiz_state["questions"][index]
                   if index < len(quiz_state["questions"]) else {})
        if current.get("type") == "match":
            check_match_answer(chat_id, user_id, text)
        else:
            check_fill_answer(chat_id, user_id, text)
        return
    if _fb.pop(user_id, None):
        if text and not text.startswith("/"):
            record = user_record(user_id)
            name = (record.get("name") or (msg.get("from") or {}).get("first_name") or "")
            body = "📨 رسالة من %s (%s)\n%s" % (name, user_id, text[:1500])
            for admin in ADMIN_IDS:
                send(admin, body)
            record["feedback"] = ((record.get("feedback") or []) +
                                  [{"text": text[:1500], "ts": int(time.time())}])[-20:]
            save_progress()
            send(chat_id, "وصلت ✅ شكرًا يا %s، هراجعها وأرد عليك." % (name or "صاحبي"),
                 reply_to=msg.get("message_id"))
            return
        send(chat_id, "اكتب الرسالة في رد واحد، أو «🏠 الرئيسية» عشان تخرج.",
             reply_to=msg.get("message_id"))
        return
    if _ask_name.pop(user_id, None) and text and not text.startswith("/"):
        record = user_record(user_id)
        name = " ".join(text.split())[:40]
        if len(name) >= 2:
            record["name"] = name
            record["name_set"] = True
            save_progress()
            send(chat_id, "تمام يا %s ✅\nمن دلوقتي هفتكرك بالاسم ده، وتقدر تغيّره من «⚙️ الإعدادات»."
                 % name, reply_to=msg.get("message_id"))
            render_menu(chat_id, reply_to=msg.get("message_id"), user_id=user_id)
            return
    if command in ("/stats", "/admin"):
        if user_id not in ADMIN_IDS:
            send(chat_id, "الأمر ده لصاحب القناة بس.", reply_to=msg.get("message_id"))
            return
        typing(chat_id)
        send(chat_id, stats_text(), reply_to=msg.get("message_id"))
        return
    if command in ("/start", "/menu", "/help", "/channel"):
        print("cmd %s from user %s" % (command, user_id), flush=True)
        parts = text.split()
        if len(parts) > 1 and parts[1].startswith("ref_"):
            try:
                inviter = int(parts[1][4:])
            except ValueError:
                inviter = None
            record = user_record(user_id)
            if inviter and inviter != user_id and not record.get("invited_by"):
                record["invited_by"] = inviter
                inviter_record = user_record(inviter)
                inviter_record["invited"] = int(inviter_record.get("invited") or 0) + 1
                save_progress()
                print("invite: %s -> %s" % (user_id, inviter), flush=True)
                reward_invite(inviter, user_id,
                              (msg.get("from") or {}).get("first_name") or "")
        if len(parts) > 1 and parts[1].startswith("ch_"):
            try:
                challenger = int(parts[1][3:])
            except ValueError:
                challenger = None
            if challenger and challenger != user_id:
                start_challenge(chat_id, user_id, challenger)
                return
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
    if _date_await.get(user_id) and text and not text.startswith("/"):
        target = _date_await.pop(user_id)
        date = parse_date_text(text)
        record = user_record(user_id)
        if date:
            dates = exam_dates(record)
            dates[target["key"]] = date.isoformat()
            record["exam_dates"] = dates
            build_smart_plan(record)
            left = (date - datetime.datetime.now(TZ).date()).days
            send(chat_id, "📅 اتسجل: %s — فاضل %d يوم. عملتلك خطة جديدة على الأساس ده."
                 % (date.isoformat(), left),
                 {"inline_keyboard": [[{"text": "🗓️ خطتي الذكية", "callback_data": "splan"}],
                                      [{"text": "🏠 الرئيسية", "callback_data": "home"}]]},
                 reply_to=msg.get("message_id"))
            return
        send(chat_id, "مش فاهم التاريخ. اكتبه بالشكل ده: 2026-01-05",
             reply_to=msg.get("message_id"))
        return
    if _note_await.get(user_id) and text and not text.startswith("/"):
        saved = save_note(user_id, text)
        if saved:
            send(chat_id, "📒 اتحفظت ملاحظتك على «%s» ✅" % saved["title"][:50],
                 {"inline_keyboard": [[{"text": "📄 افتح الملف", "callback_data":
                                        "lbi:%s:%d" % (saved["key"], saved["index"])}],
                                      [{"text": "📒 ملاحظاتي", "callback_data": "nlist"},
                                       {"text": "🏠 الرئيسية", "callback_data": "home"}]]},
                 reply_to=msg.get("message_id"))
            return
    if _memo_await.get(user_id) and text and not text.startswith("/"):
        _memo_await.pop(user_id, None)
        typing(chat_id)
        memo_search_screen(chat_id, user_id, text[:120],
                           subject=_memo_subject.pop(user_id, None))
        return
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
    routed = route_text(text)
    if routed and chat_id:
        typing(chat_id)
        routed(chat_id, user_id)
        return
    send(chat_id, with_footer(CONFIRM), reply_to=msg.get("message_id"))


def handle(update):
    if not isinstance(update, dict):
        return
    if update.get("callback_query"):
        cb = update["callback_query"]
        user_id = (cb.get("from") or {}).get("id")
        chat_id = ((cb.get("message") or {}).get("chat") or {}).get("id")
        if not valid_callback(cb.get("data") or ""):
            answer_cb(cb.get("id"))
            return
        if user_id and rate_limited(user_id):
            if chat_id:
                rate_notice(chat_id, user_id)
            answer_cb(cb.get("id"), "استنى شوية ⏳")
            return
        handle_callback(cb)
        return
    msg = update.get("message") or update.get("edited_message")
    if not isinstance(msg, dict):
        return
    text = msg.get("text") or ""
    if isinstance(text, str) and len(text) > MAX_TEXT:
        msg["text"] = text[:MAX_TEXT]
    user_id = (msg.get("from") or {}).get("id")
    chat_id = (msg.get("chat") or {}).get("id")
    if user_id and rate_limited(user_id):
        if chat_id:
            rate_notice(chat_id, user_id)
        return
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
    load_types()
    load_progress()
    load_reminders()
    load_file_ids()
    load_videos()
    load_video_library()
    load_library()
    threading.Thread(target=library_loop, daemon=True).start()
    print("library thread started", flush=True)
    threading.Thread(target=reminder_loop, daemon=True).start()
    print("reminder thread started", flush=True)
    threading.Thread(target=timer_tick, daemon=True).start()
    print("timer thread started", flush=True)
    threading.Thread(target=smart_nudges_tick, daemon=True).start()
    print("nudge thread started", flush=True)
    threading.Thread(target=room_tick, daemon=True).start()
    print("room thread started", flush=True)
    threading.Thread(target=weekly_digest_tick, daemon=True).start()
    print("digest thread started", flush=True)
    threading.Thread(target=owner_digest_tick, daemon=True).start()
    print("owner digest thread started", flush=True)
    threading.Thread(target=memo_index_loop, daemon=True).start()
    print("memo index thread started", flush=True)
    # RSS بتاع يوتيوب اتوقف: القناة القديمة اتقفلت، والإشعار بقى من المكتبة
    print("rss thread skipped (old channel closed)", flush=True)
    pool = ThreadPoolExecutor(max_workers=32)
    threading.Thread(target=save_flusher, daemon=True).start()
    print("save flusher started", flush=True)
    print("polling started (pool=32)", flush=True)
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
                if not isinstance(update, dict):
                    continue
                pool.submit(safe_handle, update)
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




