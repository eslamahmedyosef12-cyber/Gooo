# -*- coding: utf-8 -*-
"""طبقة "النظام القوي" في بوت QUREO: تحدي يومي، امتحان محاكاة بتوقيت،
بطاقات مراجعة بالتكرار المتباعد، حماية السلسلة، شهادات، بطولة أسبوعية،
تقرير أسبوعي، لوحة مالك متقدمة، حدود ومكافحة إساءة، وإشعارات ذكية.

كل حاجة هنا حقيقية: كل زر بيشتغل على بيانات محفوظة في قاعدة البيانات،
والوظائف النقية (توليد النص/الكيبورد) منفصلة عن الإرسال عشان تتختبر.
"""
import datetime as dt
import html
import json
import os
import random
import re
import time
from pathlib import Path

from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.constants import ParseMode
from telegram.error import TelegramError
from telegram.ext import CallbackQueryHandler, CommandHandler, ContextTypes

import content as C
import db
import links as L

ROOT = Path(__file__).resolve().parent
ASSETS = ROOT / "assets"
CERT_DIR = Path(os.getenv("CERT_DIR", "/tmp/qureo_certs"))
TZ_NAME = os.getenv("TZ_NAME", "Africa/Cairo")
OWNER_IDS = {int(x) for x in os.getenv("ADMIN_IDS", "").replace(" ", "").split(",") if x.isdigit()}

# حدود الاستخدام: أكتر من RATE_MAX ضغطة في RATE_WINDOW ثانية = تهدئة
RATE_MAX = 45
RATE_WINDOW = 60
MUTE_SECONDS = 180
STRIKES_TO_BAN = 3
BAN_SECONDS = 3600

_hits = {}


# ------------------------------------------------------------------ وقت وأدوات
def now() -> dt.datetime:
    try:
        from zoneinfo import ZoneInfo

        return dt.datetime.now(ZoneInfo(TZ_NAME))
    except Exception:  # noqa: BLE001
        return dt.datetime.now(dt.timezone.utc).replace(tzinfo=None) + dt.timedelta(hours=2)


def today() -> dt.date:
    return now().date()


def _tz():
    """توقيت القاهرة — بيرجع UTC+2 لو zoneinfo مش متاح."""
    try:
        from zoneinfo import ZoneInfo

        return ZoneInfo(TZ_NAME)
    except Exception:  # noqa: BLE001
        return dt.timezone(dt.timedelta(hours=2))


def _utc_bounds(day, days=1):
    """بداية ونهاية يوم القاهرة بتوقيت UTC — نفس شكل اللي بيتخزن في الداتابيز.

    CURRENT_TIMESTAMP في SQLite UTC، فالمقارنة بـ substr(ts,1,10) كانت بتغلط
    بين ١٢ بالليل و٢ الصبح بتوقيت القاهرة (اليوم بيتحسب غلط).
    """
    tz = _tz()
    start = dt.datetime.combine(day, dt.time(0, 0)).replace(tzinfo=tz)
    end = start + dt.timedelta(days=days)
    fmt = "%Y-%m-%d %H:%M:%S"
    return (start.astimezone(dt.timezone.utc).strftime(fmt),
            end.astimezone(dt.timezone.utc).strftime(fmt))


def day_bounds(day=None):
    return _utc_bounds(day or today())


def range_bounds(start_day, end_day):
    a, _ = _utc_bounds(start_day)
    _, b = _utc_bounds(end_day)
    return a, b


def week_key(day: dt.date = None) -> str:
    day = day or today()
    iso = day.isocalendar()
    return f"{iso[0]}-W{iso[1]:02d}"


def esc(s) -> str:
    return html.escape(str(s or ""), quote=False)


def bar(pct: int, width: int = 10) -> str:
    pct = max(0, min(100, int(pct)))
    filled = int(round(width * pct / 100))
    return "█" * filled + "░" * (width - filled)


def clip(s, n=42) -> str:
    s = str(s or "").strip().replace("\n", " ")
    return s if len(s) <= n else s[: n - 1] + "…"


RANKS = [
    (0, "🌱 مبتدئ"),
    (120, "📗 متعلم"),
    (300, "📘 مبرمج صغير"),
    (600, "🧠 محترف مبتدئ"),
    (1000, "⚡ محترف"),
    (1600, "🔥 خبير"),
    (2400, "💎 أسطورة"),
    (3500, "👑 ماستر"),
]


def rank_of(xp: int):
    """(اسم الرتبة، أقل XP للرتبة الجاية أو None)."""
    xp = int(xp or 0)
    name, nxt = RANKS[0][1], None
    for i, (need, label) in enumerate(RANKS):
        if xp >= need:
            name = label
            nxt = RANKS[i + 1][0] if i + 1 < len(RANKS) else None
    return name, nxt


def is_owner(uid: int) -> bool:
    """مقفولة على الفشل: لو ADMIN_IDS مش متظبط، مفيش حد أدمن (ولا المالك)."""
    return bool(OWNER_IDS) and int(uid) in OWNER_IDS


_REG_CACHE = {}
REG_TTL = 120


def registered(uid: int) -> bool:
    """مسجل ولا لأ. بنكاش النتيجة الموجبة بس (عشان التسجيل الجديد يبان فورًا)."""
    uid = int(uid)
    stamp = _REG_CACHE.get(uid)
    if stamp and time.time() - stamp < REG_TTL:
        return True
    if db.get_registration(uid) is None:
        _REG_CACHE.pop(uid, None)
        return False
    _REG_CACHE[uid] = time.time()
    if len(_REG_CACHE) > 20000:
        for k in list(_REG_CACHE)[:5000]:
            _REG_CACHE.pop(k, None)
    return True


# ------------------------------------------------------------------ قاعدة البيانات
SCHEMA = """
CREATE TABLE IF NOT EXISTS px_daily(
    user_id INTEGER NOT NULL, day TEXT NOT NULL, picked TEXT NOT NULL,
    answers TEXT NOT NULL DEFAULT '[]', xp INTEGER DEFAULT 0, done TEXT,
    PRIMARY KEY(user_id, day));
CREATE TABLE IF NOT EXISTS px_srs(
    user_id INTEGER NOT NULL, level INTEGER NOT NULL, qidx INTEGER NOT NULL,
    ease REAL DEFAULT 2.5, interval_days INTEGER DEFAULT 0, reps INTEGER DEFAULT 0,
    lapses INTEGER DEFAULT 0, due TEXT, last TEXT,
    PRIMARY KEY(user_id, level, qidx));
CREATE TABLE IF NOT EXISTS px_league(
    user_id INTEGER NOT NULL, week TEXT NOT NULL, points INTEGER DEFAULT 0,
    PRIMARY KEY(user_id, week));
CREATE TABLE IF NOT EXISTS px_freeze(
    user_id INTEGER PRIMARY KEY, freezes INTEGER DEFAULT 0,
    used INTEGER DEFAULT 0, last_gift TEXT);
CREATE TABLE IF NOT EXISTS px_events(
    id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER, kind TEXT NOT NULL,
    data TEXT DEFAULT '', ts TEXT DEFAULT CURRENT_TIMESTAMP);
CREATE INDEX IF NOT EXISTS idx_px_events_kind ON px_events(kind, ts);
CREATE TABLE IF NOT EXISTS px_mock(
    id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER NOT NULL,
    picked TEXT NOT NULL, answers TEXT NOT NULL DEFAULT '{}',
    started TEXT NOT NULL, deadline TEXT NOT NULL, state TEXT DEFAULT 'live',
    score INTEGER DEFAULT 0, total INTEGER DEFAULT 0, xp INTEGER DEFAULT 0);
CREATE INDEX IF NOT EXISTS idx_px_mock_user ON px_mock(user_id, state);
CREATE TABLE IF NOT EXISTS mistakes(
    user_id INTEGER NOT NULL, level INTEGER NOT NULL, qidx INTEGER NOT NULL,
    hits INTEGER DEFAULT 1, mastered INTEGER DEFAULT 0, seen_at TEXT,
    PRIMARY KEY(user_id, level, qidx));
CREATE TABLE IF NOT EXISTS px_flags(
    user_id INTEGER PRIMARY KEY, strikes INTEGER DEFAULT 0,
    muted_until TEXT, banned INTEGER DEFAULT 0, reason TEXT DEFAULT '',
    last_nudge TEXT);
CREATE TABLE IF NOT EXISTS px_certs(
    user_id INTEGER NOT NULL, kind TEXT NOT NULL, ref TEXT NOT NULL,
    code TEXT NOT NULL, created TEXT DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY(user_id, kind, ref));
CREATE TABLE IF NOT EXISTS px_meta(key TEXT PRIMARY KEY, value TEXT);
CREATE TABLE IF NOT EXISTS px_ref(
    inviter INTEGER NOT NULL, invited INTEGER PRIMARY KEY, ts TEXT DEFAULT CURRENT_TIMESTAMP);
CREATE TABLE IF NOT EXISTS px_prefs(
    user_id INTEGER NOT NULL, scope TEXT NOT NULL, key TEXT NOT NULL, value TEXT,
    PRIMARY KEY(user_id, scope, key));
CREATE TABLE IF NOT EXISTS px_focus(
    id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER NOT NULL,
    minutes INTEGER NOT NULL, started TEXT NOT NULL, ends TEXT NOT NULL,
    state TEXT DEFAULT 'live', xp INTEGER DEFAULT 0, notified INTEGER DEFAULT 0);
CREATE INDEX IF NOT EXISTS idx_px_focus_live ON px_focus(state, ends);
CREATE TABLE IF NOT EXISTS px_place(
    user_id INTEGER PRIMARY KEY, picked TEXT NOT NULL, answers TEXT DEFAULT '{}',
    state TEXT DEFAULT 'live', result INTEGER DEFAULT 0, ts TEXT DEFAULT CURRENT_TIMESTAMP);
CREATE TABLE IF NOT EXISTS px_feedback(
    id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER NOT NULL,
    body TEXT NOT NULL, ts TEXT DEFAULT CURRENT_TIMESTAMP, seen INTEGER DEFAULT 0);
CREATE INDEX IF NOT EXISTS idx_px_feedback_ts ON px_feedback(seen, id);
CREATE TABLE IF NOT EXISTS px_duel(
    code TEXT PRIMARY KEY, host INTEGER NOT NULL, guest INTEGER DEFAULT 0,
    picked TEXT NOT NULL, host_answers TEXT DEFAULT '{}', guest_answers TEXT DEFAULT '{}',
    state TEXT DEFAULT 'waiting', created TEXT DEFAULT CURRENT_TIMESTAMP,
    host_score INTEGER DEFAULT 0, guest_score INTEGER DEFAULT 0);
CREATE TABLE IF NOT EXISTS px_sprint(
    id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER NOT NULL,
    picked TEXT NOT NULL, answers TEXT NOT NULL DEFAULT '{}',
    started TEXT NOT NULL, deadline TEXT NOT NULL, state TEXT DEFAULT 'live',
    score INTEGER DEFAULT 0, total INTEGER DEFAULT 0, xp INTEGER DEFAULT 0);
CREATE INDEX IF NOT EXISTS idx_px_sprint_live ON px_sprint(user_id, state);
CREATE TABLE IF NOT EXISTS px_notes(
    id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER NOT NULL,
    level INTEGER NOT NULL, body TEXT NOT NULL, ts TEXT DEFAULT CURRENT_TIMESTAMP);
CREATE INDEX IF NOT EXISTS idx_px_notes_user ON px_notes(user_id, level);
CREATE TABLE IF NOT EXISTS px_qotd(
    user_id INTEGER NOT NULL, day TEXT NOT NULL, level INTEGER, qidx INTEGER,
    opt INTEGER, correct INTEGER DEFAULT 0, PRIMARY KEY(user_id, day));
CREATE TABLE IF NOT EXISTS px_remind(
    id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER NOT NULL, level INTEGER,
    note TEXT DEFAULT '', due TEXT NOT NULL, sent INTEGER DEFAULT 0,
    ts TEXT DEFAULT CURRENT_TIMESTAMP);
CREATE TABLE IF NOT EXISTS px_realexam(
    user_id INTEGER NOT NULL, level INTEGER NOT NULL, score REAL NOT NULL,
    total REAL NOT NULL, ts TEXT DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY(user_id, level, ts));
CREATE TABLE IF NOT EXISTS px_saved(
    user_id INTEGER NOT NULL, level INTEGER NOT NULL, qidx INTEGER NOT NULL,
    ts TEXT DEFAULT CURRENT_TIMESTAMP, PRIMARY KEY(user_id, level, qidx));
CREATE TABLE IF NOT EXISTS px_squad(
    user_id INTEGER NOT NULL, week TEXT NOT NULL, team INTEGER NOT NULL,
    PRIMARY KEY(user_id, week));
CREATE TABLE IF NOT EXISTS px_badges(
    user_id INTEGER NOT NULL, code TEXT NOT NULL, ts TEXT DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY(user_id, code));
CREATE TABLE IF NOT EXISTS px_reflect(
    user_id INTEGER NOT NULL, week TEXT NOT NULL, body TEXT NOT NULL,
    ts TEXT DEFAULT CURRENT_TIMESTAMP, PRIMARY KEY(user_id, week));
CREATE TABLE IF NOT EXISTS px_sleep(
    user_id INTEGER NOT NULL, day TEXT NOT NULL, hours REAL NOT NULL,
    ts TEXT DEFAULT CURRENT_TIMESTAMP, PRIMARY KEY(user_id, day));
CREATE TABLE IF NOT EXISTS px_offline(
    id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER NOT NULL,
    level INTEGER NOT NULL, minutes INTEGER NOT NULL, src TEXT DEFAULT '',
    day TEXT NOT NULL, ts TEXT DEFAULT CURRENT_TIMESTAMP);
CREATE INDEX IF NOT EXISTS idx_px_offline_user ON px_offline(user_id, day);
"""


_ENSURED = False


def ensure():
    """ينشئ جداول النظام الجديد (آمن يتكرر)."""
    global _ENSURED
    with db.connection() as c:
        c.executescript(SCHEMA)
    _ENSURED = True


def _ready():
    if not _ENSURED:
        ensure()


def _one(sql, args=()):
    _ready()
    with db.connection() as c:
        row = c.execute(sql, args).fetchone()
    return dict(row) if row is not None else None


def _all(sql, args=()):
    _ready()
    with db.connection() as c:
        return [dict(r) for r in c.execute(sql, args).fetchall()]


def _exec(sql, args=()):
    _ready()
    with db.connection() as c:
        c.execute(sql, args)


def meta_get(key, default=""):
    row = _one("SELECT value FROM px_meta WHERE key=?", (key,))
    return row["value"] if row else default


def meta_set(key, value):
    _exec(
        "INSERT INTO px_meta(key,value) VALUES(?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value",
        (key, str(value)),
    )


def note_event(uid, kind, data=""):
    try:
        _exec(
            "INSERT INTO px_events(user_id,kind,data) VALUES(?,?,?)",
            (int(uid or 0), kind, str(data or "")[:200]),
        )
    except Exception:  # noqa: BLE001
        pass


# ------------------------------------------------------------------ حدود ومكافحة إساءة
def flags(uid) -> dict:
    row = _one("SELECT * FROM px_flags WHERE user_id=?", (int(uid),))
    return row or {"user_id": int(uid), "strikes": 0, "muted_until": None, "banned": 0, "reason": ""}


def blocked_reason(uid):
    """None لو مسموح، أو سبب المنع (نص للمستخدم)."""
    f = flags(uid)
    if f.get("banned"):
        return "🚫 حسابك موقوف. كلّم المشرف لو ده غلط."
    until = f.get("muted_until")
    if until:
        try:
            if dt.datetime.fromisoformat(until) > now():
                left = int((dt.datetime.fromisoformat(until) - now()).total_seconds())
                return f"⏳ استنى {max(1, left)} ثانية — ضغطت أزرار كتير بسرعة."
        except ValueError:
            pass
    return None


def guard(uid) -> bool:
    """حد استخدام: بيرجّع True لو مسموح. بيوقف مؤقتًا عند الإفراط."""
    uid = int(uid)
    if blocked_reason(uid):
        return False
    t = time.time()
    hits = [h for h in _hits.get(uid, []) if t - h < RATE_WINDOW]
    hits.append(t)
    _hits[uid] = hits
    if len(hits) > RATE_MAX:
        strikes = int(flags(uid).get("strikes") or 0) + 1
        until = (now() + dt.timedelta(seconds=MUTE_SECONDS)).isoformat(timespec="seconds")
        ban = 1 if strikes >= STRIKES_TO_BAN else 0
        _exec(
            "INSERT INTO px_flags(user_id,strikes,muted_until,banned,reason) VALUES(?,?,?,?,?) "
            "ON CONFLICT(user_id) DO UPDATE SET strikes=excluded.strikes, "
            "muted_until=excluded.muted_until, banned=MAX(banned, excluded.banned)",
            (uid, strikes, until, ban, "rate"),
        )
        note_event(uid, "abuse", f"rate>{RATE_MAX}/min strikes={strikes}")
        _hits[uid] = []
        return False
    return True


def admit(uid):
    """فحص واحد للفلاجز + حد الاستخدام. يرجّع (مسموح؟، سبب المنع)."""
    uid = int(uid)
    f = flags(uid)
    if f.get("banned"):
        return False, "🚫 حسابك موقوف. كلّم المشرف لو ده غلط."
    until = f.get("muted_until")
    if until:
        try:
            left = int((dt.datetime.fromisoformat(until) - now()).total_seconds())
            if left > 0:
                return False, f"⏳ استنى {max(1, left)} ثانية — ضغطت أزرار كتير بسرعة."
        except ValueError:
            pass
    t = time.time()
    hits = [h for h in _hits.get(uid, []) if t - h < RATE_WINDOW]
    hits.append(t)
    _hits[uid] = hits
    if len(hits) > RATE_MAX:
        strikes = int(f.get("strikes") or 0) + 1
        mute_until = (now() + dt.timedelta(seconds=MUTE_SECONDS)).isoformat(timespec="seconds")
        ban = 1 if strikes >= STRIKES_TO_BAN else 0
        _exec(
            "INSERT INTO px_flags(user_id,strikes,muted_until,banned,reason) VALUES(?,?,?,?,?) "
            "ON CONFLICT(user_id) DO UPDATE SET strikes=excluded.strikes, "
            "muted_until=excluded.muted_until, banned=MAX(banned, excluded.banned)",
            (uid, strikes, mute_until, ban, "rate"),
        )
        note_event(uid, "abuse", f"rate>{RATE_MAX}/min strikes={strikes}")
        _hits[uid] = []
        return False, "⏳ هدوء شوية — جرّب بعد لحظة."
    return True, ""


def set_ban(uid, banned=True, reason="owner"):
    _exec(
        "INSERT INTO px_flags(user_id,banned,reason) VALUES(?,?,?) "
        "ON CONFLICT(user_id) DO UPDATE SET banned=excluded.banned, reason=excluded.reason, muted_until=NULL",
        (int(uid), 1 if banned else 0, reason),
    )
    note_event(uid, "ban" if banned else "unban", reason)


def reset_strikes(uid):
    _exec("UPDATE px_flags SET strikes=0, muted_until=NULL WHERE user_id=?", (int(uid),))


# ------------------------------------------------------------------ نقاط وبطولة
def award(uid, xp, kind, data=""):
    """منح XP مرة واحدة لكل سبب: بيحدّث XP الكلي + نقاط الأسبوع + سجل."""
    uid = int(uid)
    xp = int(xp or 0)
    if xp <= 0:
        return 0
    before = db.xp_of(uid)
    db.add_xp(uid, xp)
    _exec(
        "INSERT INTO px_league(user_id,week,points) VALUES(?,?,?) "
        "ON CONFLICT(user_id,week) DO UPDATE SET points=points+excluded.points",
        (uid, week_key(), xp),
    )
    note_event(uid, "xp", f"{kind}:{xp}")
    after = before + xp
    _HOME_CACHE.pop(int(uid), None)
    if rank_of(before)[0] != rank_of(after)[0]:
        note_event(uid, "rank_up", rank_of(after)[0])
    try:
        badges_check(uid)
    except Exception:  # noqa: BLE001
        pass
    return xp


def league_points(uid, week=None) -> int:
    row = _one(
        "SELECT points FROM px_league WHERE user_id=? AND week=?",
        (int(uid), week or week_key()),
    )
    return int(row["points"]) if row else 0


LEAGUE_TIERS = [(0, "🥉 برونزي"), (60, "🥈 فضي"), (160, "🥇 ذهبي"), (360, "💎 بلاتيني")]


def league_tier(points: int):
    name, nxt = LEAGUE_TIERS[0][1], None
    for i, (need, label) in enumerate(LEAGUE_TIERS):
        if points >= need:
            name = label
            nxt = LEAGUE_TIERS[i + 1][0] if i + 1 < len(LEAGUE_TIERS) else None
    return name, nxt


def league_rows(limit=10):
    return _all(
        "SELECT l.user_id, l.points, r.name FROM px_league l "
        "LEFT JOIN registrations r ON r.user_id=l.user_id "
        "WHERE l.week=? ORDER BY l.points DESC LIMIT ?",
        (week_key(), limit),
    )


def league_rank(uid) -> int:
    pts = league_points(uid)
    row = _one(
        "SELECT COUNT(*) n FROM px_league WHERE week=? AND points>?",
        (week_key(), pts),
    )
    return int(row["n"] if row else 0) + 1


def league_text(uid) -> str:
    pts = league_points(uid)
    tier, nxt = league_tier(pts)
    lines = [
        "🏁 <b>البطولة الأسبوعية</b>",
        f"أسبوع {week_key()} · نقاطك: <b>{pts}</b> · رتبتك: {tier}",
    ]
    if nxt:
        lines.append(f"<i>فاضل {nxt - pts} نقطة تطلع للرتبة اللي بعدها.</i>")
    lines.append(f"ترتيبك: #{league_rank(uid)}")
    lines.append("")
    rows = league_rows(10)
    if rows:
        for i, r in enumerate(rows, 1):
            mark = " ←" if int(r["user_id"]) == int(uid) else ""
            medal = {1: "🥇", 2: "🥈", 3: "🥉"}.get(i, f"{i}.")
            lines.append(f"{medal} {esc(r['name'] or 'طالب')} — {r['points']} نقطة{mark}")
    else:
        lines.append("لسه محدش جمع نقاط الأسبوع ده — ابدأ انت 💪")
    last = meta_get("league_last_winners")
    if last:
        try:
            w = json.loads(last)
            lines.append("")
            lines.append(f"🏆 <b>فايزين الأسبوع اللي فات ({esc(w.get('week', ''))}):</b>")
            for i, name in enumerate(w.get("top", [])[:3], 1):
                lines.append(f"{i}. {esc(name)}")
        except Exception:  # noqa: BLE001
            pass
    lines.append("")
    lines.append("<i>نقاط الأسبوع بتتصفّر كل يوم أحد — اللي يجمع أكتر ياخد لقب الأسبوع.</i>")
    return "\n".join(lines)


# ------------------------------------------------------------------ السلسلة والتجميد
FREEZE_COST = 60
FREEZE_MAX = 2


def freeze_row(uid) -> dict:
    row = _one("SELECT * FROM px_freeze WHERE user_id=?", (int(uid),))
    if not row:
        _exec("INSERT OR IGNORE INTO px_freeze(user_id,freezes,used) VALUES(?,0,0)", (int(uid),))
        row = _one("SELECT * FROM px_freeze WHERE user_id=?", (int(uid),))
    return row or {"freezes": 0, "used": 0}


def grant_freezes(uid, n=1):
    freeze_row(uid)
    _exec(
        "UPDATE px_freeze SET freezes=MIN(?, freezes+?) WHERE user_id=?",
        (FREEZE_MAX, int(n), int(uid)),
    )


def buy_freeze(uid):
    """شراء تجميد سلسلة بـ XP. يرجّع (نجح؟، رسالة)."""
    row = freeze_row(uid)
    if int(row["freezes"] or 0) >= FREEZE_MAX:
        return False, f"معاك {FREEZE_MAX} تجميد بالفعل — ده أقصى حد."
    xp = db.xp_of(uid)
    if xp < FREEZE_COST:
        return False, f"محتاج {FREEZE_COST} XP. معاك {xp} — كمّل شوية وحاول تاني."
    db.add_xp(uid, -FREEZE_COST)
    _exec("UPDATE px_freeze SET freezes=freezes+1 WHERE user_id=?", (int(uid),))
    note_event(uid, "freeze_buy", str(FREEZE_COST))
    return True, f"🧊 اشتريت تجميد سلسلة بـ {FREEZE_COST} XP. عندك {int(row['freezes'] or 0) + 1}."


_CHECKIN_CACHE = {}
CHECKIN_TTL = 60


def checkin(uid):
    """تسجيل حضور اليوم مع استهلاك تجميد تلقائي لو الطالب غاب يوم كامل.

    محدود لكل طالب مرة كل CHECKIN_TTL ثانية عشان الكتابة ما تبقاش على كل ضغطة.
    """
    uid = int(uid)
    stamp = _CHECKIN_CACHE.get(uid)
    if stamp and time.time() - stamp < CHECKIN_TTL:
        return False
    _CHECKIN_CACHE[uid] = time.time()
    if len(_CHECKIN_CACHE) > 5000:
        for k in list(_CHECKIN_CACHE)[:1000]:
            _CHECKIN_CACHE.pop(k, None)
    if not db.get_student(uid):
        db.touch_student(uid)
    st = db.get_student(uid) or {}
    last = st.get("last_active")
    used = False
    if last:
        try:
            prev = dt.date.fromisoformat(str(last))
        except ValueError:
            prev = None
        if prev and (today() - prev).days >= 2:
            row = freeze_row(uid)
            if int(row.get("freezes") or 0) > 0:
                _exec("UPDATE px_freeze SET freezes=freezes-1, used=used+1 WHERE user_id=?", (uid,))
                _exec(
                    "UPDATE students SET last_active=? WHERE user_id=?",
                    ((today() - dt.timedelta(days=1)).isoformat(), uid),
                )
                note_event(uid, "freeze_used", "")
                used = True
    streak = db.touch_activity(uid)
    try:
        settle_pending_ref(uid)
    except Exception:  # noqa: BLE001
        pass
    return int(streak or 0), used


# ------------------------------------------------------------------ أسئلة
def q_of(lv, qidx):
    try:
        data = C.level(int(lv))
    except Exception:  # noqa: BLE001
        return None
    quiz = data.get("quiz") or []
    if not (0 <= int(qidx) < len(quiz)):
        return None
    q = quiz[int(qidx)]
    if q.get("t") != "mcq" or not q.get("options"):
        return None
    return q


def mcq_pool(upto=None):
    upto = min(int(upto or C.levels_count()), C.levels_count())
    pool = []
    for n in range(1, upto + 1):
        try:
            quiz = C.level(n).get("quiz") or []
        except Exception:  # noqa: BLE001
            continue
        for i, q in enumerate(quiz):
            if q.get("t") == "mcq" and q.get("options"):
                pool.append((n, i))
    return pool


def pool_for(uid, need):
    """مجموعة أسئلة كافية، بتحترم صعوبة كل مستوى وإخفاءه في التخصيص."""
    hidden = hidden_levels(uid)
    upto = max(reached_level(uid), 3)
    pool = []
    for lv, qidx in mcq_pool(C.levels_count()):
        if lv in hidden:
            continue
        diff = level_diff(uid, lv)
        if diff == "easy" and lv > upto:
            continue
        if diff == "hard" and lv <= max(1, upto - 3):
            continue
        if diff == "normal" and lv > upto + 1:
            continue
        pool.append((lv, qidx))
    if len(pool) < need:
        pool = mcq_pool(C.levels_count())
    return pool


def reached_level(uid) -> int:
    st = db.get_student(uid) or {}
    try:
        lv = int(st.get("last_level") or 1)
    except (TypeError, ValueError):
        lv = 1
    return max(1, min(lv, C.levels_count()))


# ------------------------------------------------------------------ تحدي اليوم
DAILY_N = 5


def daily_pick(uid, day=None):
    day = day or today().isoformat()
    pool = pool_for(uid, DAILY_N)
    if not pool:
        return []
    rnd = random.Random(f"daily:{int(uid)}:{day}")
    return [list(p) for p in rnd.sample(pool, min(DAILY_N, len(pool)))]


def daily_row(uid, create=True):
    day = today().isoformat()
    row = _one("SELECT * FROM px_daily WHERE user_id=? AND day=?", (int(uid), day))
    if row or not create:
        return row
    picked = daily_pick(uid, day)
    if not picked:
        return None
    _exec(
        "INSERT OR IGNORE INTO px_daily(user_id,day,picked,answers) VALUES(?,?,?, '[]')",
        (int(uid), day, json.dumps(picked)),
    )
    return _one("SELECT * FROM px_daily WHERE user_id=? AND day=?", (int(uid), day))


def _daily_progress(row):
    def _load(raw):
        try:
            val = json.loads(raw or "[]")
        except (ValueError, TypeError):
            return []
        return val if isinstance(val, list) else []

    return _load(row["picked"]), _load(row["answers"])


def daily_status(uid) -> str:
    """نص مختصر لحالة التحدي (لزرار الرئيسية)."""
    row = daily_row(uid, create=False)
    if not row:
        return "🎯 تحدي اليوم"
    picked, answers = _daily_progress(row)
    if len(answers) >= len(picked):
        ok = sum(1 for a in answers if a == 1)
        return f"🎯 تحدي اليوم ✅ {ok}/{len(picked)}"
    return f"🎯 تحدي اليوم ({len(answers)}/{len(picked)})"


def daily_view(uid):
    row = daily_row(uid)
    if not row:
        return "التحدي مش متاح دلوقتي — جرّب تاني بعد شوية.", _home_kb()
    picked, answers = _daily_progress(row)
    i = len(answers)
    if i >= len(picked):
        return daily_result_text(row), _daily_done_kb()
    lv, qidx = picked[i]
    q = q_of(lv, qidx)
    if not q:
        _exec("UPDATE px_daily SET answers=? WHERE user_id=? AND day=?", (json.dumps(answers + [0]), uid, row["day"]))
        return daily_view(uid)
    lines = [
        f"🎯 <b>تحدي اليوم</b> — سؤال {i + 1}/{len(picked)}",
        f"<i>مستوى {lv}</i>",
        "",
        esc(q["q"]),
    ]
    kb = []
    letters = ["أ", "ب", "ج", "د", "هـ"]
    for oi, opt in enumerate(q["options"][:5]):
        kb.append([InlineKeyboardButton(f"{letters[oi]}) {clip(opt, 38)}", callback_data=f"px:da:{i}:{oi}")])
    kb.append([InlineKeyboardButton("🔙 رجوع", callback_data="home")])
    return "\n".join(lines), InlineKeyboardMarkup(kb)


def daily_answer(uid, i, opt):
    row = daily_row(uid)
    if not row:
        return "التحدي مش متاح.", _home_kb()
    picked, answers = _daily_progress(row)
    if i != len(answers):
        return daily_view(uid)
    if not (0 <= i < len(picked)):
        return daily_view(uid)
    lv, qidx = picked[i]
    q = q_of(lv, qidx)
    if not q:
        return daily_view(uid)
    correct = int(q.get("answer", -1)) == int(opt)
    answers.append(1 if correct else 0)
    _exec(
        "UPDATE px_daily SET answers=? WHERE user_id=? AND day=?",
        (json.dumps(answers), int(uid), row["day"]),
    )
    note_event(uid, "daily_answer", f"lv{lv}:{'ok' if correct else 'no'}")
    if len(answers) >= len(picked):
        finish_daily(uid, row["day"])
        return daily_result_text(daily_row(uid, create=False)), _daily_done_kb()
    head = "✅ صح" if correct else "❌ غلط"
    why = f"\n<i>{esc(q.get('why', ''))}</i>" if q.get("why") else ""
    text, kb = daily_view(uid)
    return head + why + "\n\n" + text, kb


def finish_daily(uid, day):
    row = _one("SELECT * FROM px_daily WHERE user_id=? AND day=?", (int(uid), day))
    if not row or row.get("done"):
        return 0
    picked, answers = _daily_progress(row)
    ok = sum(1 for a in answers if a == 1)
    xp = ok * 10 + (30 if ok == len(picked) else 0)
    _exec("UPDATE px_daily SET done=? , xp=? WHERE user_id=? AND day=?",
          (now().isoformat(timespec="seconds"), xp, int(uid), day))
    if xp:
        award(uid, xp, "daily", f"{ok}/{len(picked)}")
    note_event(uid, "daily_done", f"{ok}/{len(picked)}")
    return xp


def daily_review(row) -> list:
    """الأسئلة اللي غلط فيها في تحدي اليوم + الإجابة الصح."""
    picked, answers = _daily_progress(row)
    out = []
    for i, ok in enumerate(answers):
        if ok or i >= len(picked):
            continue
        lv, qidx = picked[i]
        q = q_of(lv, qidx)
        if not q:
            continue
        try:
            right = q["options"][int(q.get("answer", 0))]
        except (IndexError, TypeError, ValueError):
            right = "—"
        out.append((q.get("q", ""), right, q.get("why", "")))
    return out


def daily_result_text(row) -> str:
    picked, answers = _daily_progress(row)
    ok = sum(1 for a in answers if a == 1)
    total = len(picked)
    pct = int(round(100 * ok / total)) if total else 0
    lines = [
        "🎯 <b>نتيجة تحدي اليوم</b>",
        f"<code>{bar(pct)}</code> {ok}/{total} صح",
    ]
    xp = int(row.get("xp") or 0)
    if xp:
        lines.append(f"⚡ كسبت <b>{xp} XP</b>")
    if ok == total:
        lines.append("🏆 كامل! تحدي بكرة هيكون جديد.")
    elif ok >= 3:
        lines.append("كويس — شوف غلطاتك في «راجع أخطائي» وارجع بكرة.")
    else:
        lines.append("مش مشكلة، التحدي بكرة فرصة جديدة 💪")
    wrongs = daily_review(row)
    if wrongs:
        lines.append("")
        lines.append("📝 <b>راجع غلطاتك:</b>")
        for q, right, why in wrongs[:4]:
            lines.append("• " + esc(clip(q, 70)))
            lines.append("  الصح: <b>" + esc(clip(right, 40)) + "</b>")
            if why:
                lines.append("  <i>" + esc(clip(why, 90)) + "</i>")
    lines.append("")
    lines.append("<i>تحدي جديد بكرة الساعة ١٠ صباحاً.</i>")
    return "\n".join(lines)


def _daily_done_kb():
    return InlineKeyboardMarkup(
        [
            [InlineKeyboardButton("🎯 راجع أخطائي", callback_data="review")],
            [InlineKeyboardButton("🏁 البطولة", callback_data="px:league"),
             InlineKeyboardButton("🏠 الرئيسية", callback_data="home")],
        ]
    )


# ------------------------------------------------------------------ امتحان محاكاة بتوقيت
MOCK_N = 10
MOCK_MINUTES = 10


def _parse_ts(s):
    try:
        return dt.datetime.fromisoformat(str(s))
    except (TypeError, ValueError):
        return now()


def mock_live(uid):
    row = _one(
        "SELECT * FROM px_mock WHERE user_id=? AND state='live' ORDER BY id DESC LIMIT 1",
        (int(uid),),
    )
    return row


def mock_pick(uid):
    pool = pool_for(uid, MOCK_N)
    if not pool:
        return []
    rnd = random.Random(f"mock:{int(uid)}:{time.time()}")
    return [list(p) for p in rnd.sample(pool, min(MOCK_N, len(pool)))]


def mock_start(uid):
    uid = int(uid)
    live = mock_live(uid)
    if live:
        if _parse_ts(live["deadline"]) <= now():
            return mock_finish(uid, live)
        return mock_view(uid)
    picked = mock_pick(uid)
    if not picked:
        return "مفيش أسئلة متاحة.", _home_kb()
    started = now()
    deadline = started + dt.timedelta(minutes=MOCK_MINUTES)
    _exec(
        "INSERT INTO px_mock(user_id,picked,answers,started,deadline,state,total) "
        "VALUES(?,?, '{}', ?, ?, 'live', ?)",
        (uid, json.dumps(picked), started.isoformat(timespec="seconds"),
         deadline.isoformat(timespec="seconds"), len(picked)),
    )
    note_event(uid, "mock_start", str(len(picked)))
    return mock_view(uid)


def mock_view(uid):
    uid = int(uid)
    row = mock_live(uid)
    if not row:
        return mock_start(uid)
    if _parse_ts(row["deadline"]) <= now():
        return mock_finish(uid, row)
    picked = json.loads(row["picked"])
    answers = json.loads(row["answers"] or "{}")
    i = len(answers)
    if i >= len(picked):
        return mock_finish(uid, row)
    lv, qidx = picked[i]
    q = q_of(lv, qidx)
    if not q:
        answers[str(i)] = -1
        _exec("UPDATE px_mock SET answers=? WHERE id=?", (json.dumps(answers), row["id"]))
        return mock_view(uid)
    left = int((_parse_ts(row["deadline"]) - now()).total_seconds())
    mins, secs = max(0, left) // 60, max(0, left) % 60
    lines = [
        "⏱ <b>امتحان محاكاة</b>",
        f"سؤال {i + 1}/{len(picked)} · الباقي <b>{mins}:{secs:02d}</b>",
        f"<i>مستوى {lv}</i>",
        "",
        esc(q["q"]),
    ]
    kb = []
    letters = ["أ", "ب", "ج", "د", "هـ"]
    for oi, opt in enumerate(q["options"][:5]):
        kb.append([InlineKeyboardButton(f"{letters[oi]}) {clip(opt, 38)}", callback_data=f"px:ma:{oi}")])
    kb.append([InlineKeyboardButton("🛑 سلّم دلوقتي", callback_data="px:mend")])
    return "\n".join(lines), InlineKeyboardMarkup(kb)


def mock_answer(uid, opt):
    uid = int(uid)
    row = mock_live(uid)
    if not row:
        return "الامتحان خلص.", _home_kb()
    if _parse_ts(row["deadline"]) <= now():
        return mock_finish(uid, row)
    picked = json.loads(row["picked"])
    answers = json.loads(row["answers"] or "{}")
    i = len(answers)
    if i >= len(picked):
        return mock_finish(uid, row)
    answers[str(i)] = int(opt)
    _exec("UPDATE px_mock SET answers=? WHERE id=?", (json.dumps(answers), row["id"]))
    return mock_view(uid)


def mock_finish(uid, row=None):
    uid = int(uid)
    row = row or mock_live(uid)
    if not row:
        return "مفيش امتحان شغال.", _home_kb()
    picked = json.loads(row["picked"])
    answers = json.loads(row["answers"] or "{}")
    ok = 0
    for i, (lv, qidx) in enumerate(picked):
        q = q_of(lv, qidx)
        if not q:
            continue
        chosen = answers.get(str(i))
        if chosen is not None and int(chosen) == int(q.get("answer", -2)):
            ok += 1
    total = len(picked)
    xp = ok * 5
    _exec(
        "UPDATE px_mock SET state='done', score=?, total=?, xp=? WHERE id=?",
        (ok, total, xp, row["id"]),
    )
    db.save_exam(uid, "mock", ok, total)
    if xp:
        award(uid, xp, "mock", f"{ok}/{total}")
    note_event(uid, "mock_done", f"{ok}/{total}")
    pct = int(round(100 * ok / total)) if total else 0
    best = _one(
        "SELECT MAX(score*100.0/total) p FROM exam_results WHERE user_id=? AND kind='mock'",
        (uid,),
    )
    best_pct = int(round(best["p"])) if best and best.get("p") else pct
    lines = [
        "⏱ <b>نتيجة امتحان المحاكاة</b>",
        f"<code>{bar(pct)}</code> {ok}/{total} ({pct}%)",
        f"⚡ كسبت <b>{xp} XP</b> · أفضل نتيجة ليك: {best_pct}%",
    ]
    if pct >= 80:
        lines.append("🔥 جاهز — مستواك ثابت.")
    elif pct >= 50:
        lines.append("👍 نص الطريق، راجع الأخطاء وكرر.")
    else:
        lines.append("📚 راجع الدروس الأول وبعدين عيد الامتحان.")
    lines.append("")
    lines.append("<i>الامتحان ١٠ أسئلة في ١٠ دقايق — كل ما تخلص بدري، الوقت الباقي لصالحك.</i>")
    kb = InlineKeyboardMarkup(
        [
            [InlineKeyboardButton("🎯 راجع أخطائي", callback_data="review")],
            [InlineKeyboardButton("🔁 امتحان جديد", callback_data="px:mock"),
             InlineKeyboardButton("🏠 الرئيسية", callback_data="home")],
        ]
    )
    return "\n".join(lines), kb


# ------------------------------------------------------------------ هدف المحاكاة
def mock_target(uid) -> int:
    try:
        return max(0, min(100, int(meta_get("mocktarget:%d" % int(uid), "0") or 0)))
    except (TypeError, ValueError):
        return 0


def set_mock_target(uid, value):
    raw = str(value or "").strip().replace("%", "")
    try:
        n = int(raw)
    except (TypeError, ValueError):
        return False, "اكتب النسبة: <code>/mocktarget 80</code>"
    if n < 0 or n > 100:
        return False, "النسبة لازم تكون من ٠ لـ ١٠٠."
    meta_set("mocktarget:%d" % int(uid), str(n))
    if n == 0:
        return True, "اتلغى هدف المحاكاة."
    return True, "🎯 هدف المحاكاة: <b>%d%%</b>" % n


# --------------------------------------------------- أسئلة غلطك في البطاقات
def _srs_have(uid):
    return {(_r["level"], _r["qidx"]) for _r in _all(
        "SELECT level,qidx FROM px_srs WHERE user_id=?", (int(uid),))}


def srs_add_pairs(uid, pairs):
    """يضيف أسئلة للبطاقات (مرة واحدة لكل سؤال) وبيرجّع عدد اللي اتضاف."""
    uid = int(uid)
    have = _srs_have(uid)
    added = 0
    for lv, qidx in pairs:
        try:
            lv, qidx = int(lv), int(qidx)
        except (TypeError, ValueError):
            continue
        if (lv, qidx) in have or not q_of(lv, qidx):
            continue
        _exec("INSERT OR IGNORE INTO px_srs(user_id,level,qidx,ease,interval_days,reps,"
              "lapses,due) VALUES(?,?,?,2.5,0,0,0,?)",
              (uid, lv, qidx, today().isoformat()))
        have.add((lv, qidx))
        added += 1
    return added


def srs_add_from(uid, source):
    """يضيف غلطات آخر محاكاة أو أخطاءك المفتوحة لبطاقات المراجعة."""
    uid = int(uid)
    src_name = str(source or "").strip().lower()
    if src_name in ("mock", "محاكاة", "المحاكاة"):
        data, _total = mock_review(uid)
        if data is None:
            return False, "لسه ما خلصتش محاكاة — اعمل <code>/mock</code> الأول."
        pairs = [(r["level"], r["qidx"]) for r in (data.get("wrong") or [])]
        if not pairs:
            return False, "مفيش غلطات في آخر محاكاة — كلها صح ✅"
        n = srs_add_pairs(uid, pairs)
        if not n:
            return False, "أسئلة غلطاتك كلها في البطاقات خلاص."
        return True, "🔁 ضفت <b>%d</b> سؤال من غلطات آخر محاكاة للبطاقات." % n
    if src_name in ("mistakes", "أخطاء", "الاخطاء", "الأخطاء"):
        rows = _all("SELECT level, qidx FROM mistakes WHERE user_id=? AND mastered=0",
                    (uid,))
        if not rows:
            return False, "مفيش أخطاء مفتوحة عندك."
        n = srs_add_pairs(uid, [(r["level"], r["qidx"]) for r in rows])
        if not n:
            return False, "أخطاءك كلها في البطاقات خلاص."
        return True, "🔁 ضفت <b>%d</b> سؤال من أخطاءك للبطاقات." % n
    return False, ("اختار المصدر: <code>/srsadd mock</code> لغلطات المحاكاة، "
                   "أو <code>/srsadd mistakes</code> لأخطائك.")


def srs_add_text(uid):
    uid = int(uid)
    have = len(_srs_have(uid))
    due = srs_count(uid)
    data, total = mock_review(uid)
    wrong = len((data or {}).get("wrong") or [])
    open_m = _scalar("SELECT COUNT(*) FROM mistakes WHERE user_id=? AND mastered=0",
                     (uid,)) or 0
    lines = ["🔁 <b>أسئلة غلطك في البطاقات</b>", ""]
    lines.append("بطاقاتك: <b>%d</b> · مستحقة النهارده: <b>%d</b>" % (have, due))
    lines.append("غلطات آخر محاكاة: <b>%d</b> · أخطاء مفتوحة: <b>%d</b>"
                 % (wrong, int(open_m)))
    lines.append("")
    if not have:
        lines.append("لسه مفيش بطاقات — <code>/cards</code> يبدألك ١٢ بطاقة.")
    if wrong:
        lines.append("ضيف غلطات المحاكاة: <code>/srsadd mock</code>")
    if open_m:
        lines.append("ضيف أخطاءك: <code>/srsadd mistakes</code>")
    if not wrong and not open_m:
        lines.append("مفيش غلطات تتضاف دلوقتي — كمّل أسئلة الأول.")
    return "\n".join(lines)


# --------------------------------------------------- حمولة الأيام الجاية
def workload(uid, days=3):
    """حمولة كل يوم من الأيام الجاية: بطاقات مستحقة + دروس واجبات + أخطاء مفتوحة."""
    uid = int(uid)
    days = max(1, min(7, int(days or 3)))
    _over, by_day = srs_forecast(uid, days)
    cards = {d: n for d, n in by_day}
    lessons = {d: 0 for d in cards}
    for a in list_assignments():
        done, total = assignment_progress(uid, a)
        left = max(0, total - done)
        due = str(a.get("due") or "")[:10]
        if not left or not due:
            continue
        try:
            d0 = dt.date.fromisoformat(due)
        except ValueError:
            continue
        span = (d0 - today()).days
        if span < 0:
            span = 0
        share = -(-left // max(1, span + 1))
        for i in range(0, min(days, span + 1)):
            d = (today() + dt.timedelta(days=i)).isoformat()
            if d in lessons:
                lessons[d] += share
    open_m = int(_scalar("SELECT COUNT(*) FROM mistakes WHERE user_id=? AND mastered=0",
                         (uid,)) or 0)
    out = []
    for d in sorted(cards):
        out.append({"day": d, "cards": int(cards.get(d) or 0),
                    "lessons": int(lessons.get(d) or 0)})
    return {"days": out, "open_mistakes": open_m}


def workload_text(uid, days=3):
    uid = int(uid)
    try:
        days = int(str(days).strip())
    except (TypeError, ValueError):
        days = 3
    w = workload(uid, days)
    lines = ["📦 <b>حمولة الأيام الجاية</b>", ""]
    names = {0: "النهارده", 1: "بكرة", 2: "بعد بكرة"}
    heavy = None
    for i, r in enumerate(w["days"]):
        label = names.get(i, r["day"][5:])
        score = r["cards"] + r["lessons"] * 2
        if heavy is None or score > heavy[1]:
            heavy = (label, score, r)
        lines.append("• <b>%s</b> — %d بطاقة · %d درس" % (label, r["cards"], r["lessons"]))
    lines.append("")
    lines.append("أخطاء مفتوحة: <b>%d</b>" % w["open_mistakes"])
    lines.append("")
    if heavy and heavy[1] == 0:
        lines.append("الأيام فاضية — ابدأ درس جديد: <code>/resume</code>")
    elif heavy and heavy[1] >= 20:
        lines.append("⚠️ <b>%s</b> تقيل — ابدأه بدري: <code>/cards</code> وبعدين الدروس."
                     % heavy[0])
    else:
        lines.append("💡 ابدأ بالبطاقات (%d النهارده) وبعدها الدروس."
                     % (w["days"][0]["cards"] if w["days"] else 0))
    if w["open_mistakes"]:
        lines.append("اقفل غلطة على الأقل: <code>/mistakes</code>")
    return "\n".join(lines)


# --------------------------------------------------- ورقة قبل الامتحان
def del_lesson_note(uid, lv, lesson):
    """يمسح ملاحظة درس (لو اتكتبت في درس غلط أو بقت قديمة)."""
    uid = int(uid)
    _ensure_lesson_notes()
    try:
        lv, lesson = int(str(lv).strip()), int(str(lesson).strip())
    except (TypeError, ValueError):
        return False, "اكتب المستوى ورقم الدرس: <code>/lessonnotedel 3 2</code>"
    row = _one("SELECT note FROM px_lesson_notes WHERE user_id=? AND level=? AND lesson=?",
               (uid, lv, lesson))
    if not row:
        return False, "مفيش ملاحظة على م%d درس %d." % (lv, lesson)
    _exec("DELETE FROM px_lesson_notes WHERE user_id=? AND level=? AND lesson=?",
          (uid, lv, lesson))
    return True, "🗑 اتشالت ملاحظة م%d درس %d." % (lv, lesson)


def exam_day(uid, lv):
    """كل اللي يخص مستوى معيّن قبل الامتحان في مكان واحد."""
    uid = int(uid)
    lv = int(lv)
    _ensure_mistake_note_col()
    open_m = _all("SELECT qidx, hits, note FROM mistakes WHERE user_id=? AND level=? "
                  "AND mastered=0 ORDER BY hits DESC", (uid, lv))
    notes_m = [r for r in open_m if str(r.get("note") or "").strip()]
    lesson_notes = lesson_note_rows(uid, lv=lv)
    try:
        ex_n = len(ex_notes_rows(uid, lv))
    except Exception:  # noqa: BLE001
        ex_n = 0
    due = _one("SELECT COUNT(*) n FROM px_srs WHERE user_id=? AND level=? AND due<=?",
               (uid, lv, today().isoformat())) or {}
    best = _one("SELECT MAX(score*100.0/total) p FROM exam_results "
                "WHERE user_id=? AND kind='mock'", (uid,)) or {}
    return {"lv": lv, "open": len(open_m), "notes": len(notes_m),
            "lesson_notes": len(lesson_notes), "ex_notes": ex_n,
            "due": int(due.get("n") or 0),
            "mock": int(round(best.get("p") or 0)), "target": mock_target(uid),
            "top_hits": [int(r["hits"] or 0) for r in open_m[:3]]}


def exam_day_text(uid, lv):
    try:
        lvn = int(str(lv).strip())
    except (TypeError, ValueError):
        return "اكتب رقم المستوى: <code>/examday 3</code>"
    if lvn < 1 or lvn > C.levels_count():
        return "المستوى لازم يكون من ١ لـ %d." % C.levels_count()
    d = exam_day(uid, lvn)
    lines = ["🎯 <b>قبل امتحان م%d</b>" % lvn, ""]
    _ex = [e for e in level_exams(uid) if e["lv"] == lvn]
    if _ex:
        _days = _ex[0]["days"]
        if _days > 0:
            lines.append("⏳ فاضل <b>%d</b> يوم على الامتحان (%s)." % (_days, _ex[0]["date"][5:]))
        elif _days == 0:
            lines.append("🔥 الامتحان <b>النهارده</b>.")
        lines.append("")
    lines.append("أخطاء مفتوحة: <b>%d</b> · عليها ملاحظات: <b>%d</b>"
                 % (d["open"], d["notes"]))
    lines.append("ملاحظات دروس: <b>%d</b> · ملاحظات تمارين: <b>%d</b> · بطاقات مستحقة: <b>%d</b>"
                 % (d["lesson_notes"], d.get("ex_notes") or 0, d["due"]))
    if d["mock"]:
        line = "أفضل محاكاة: <b>%d%%</b>" % d["mock"]
        if d["target"]:
            line += " · هدفك: <b>%d%%</b>" % d["target"]
        lines.append(line)
    lines.append("")
    steps = []
    if d["due"]:
        steps.append("راجع <b>%d</b> بطاقة مستحقة: <code>/cards</code>" % d["due"])
    if d["open"]:
        steps.append("افتح ورقة أخطاء المستوى: <code>/mistakesheet %d</code>" % lvn)
    if d["lesson_notes"]:
        steps.append("اقرا ملاحظاتك: <code>/lessonnotesheet %d</code>" % lvn)
    if d.get("ex_notes"):
        steps.append("شوف ملاحظات التمارين: <code>/exnotes %d</code>" % lvn)
    if not steps:
        steps.append("المستوى نضيف — جرّب <code>/drill %d</code> واتأكد." % lvn)
    steps.append("اختبر نفسك: <code>/drill %d</code>" % lvn)
    lines.append("خطة سريعة:")
    for i, s in enumerate(steps[:4], 1):
        lines.append("%d. %s" % (i, s))
    lines.append("")
    if d["mock"] and d["target"] and d["mock"] < d["target"]:
        lines.append("فاضل <b>%d</b> نقطة على هدفك — راجع الأخطاء الأول."
                     % (d["target"] - d["mock"]))
    elif d["open"] == 0 and d["lesson_notes"] == 0:
        lines.append("💡 مفيش حاجة متأخرة — راجع سريع وادخل الامتحان.")
    return "\n".join(lines)


# --------------------------------------------------- دوّر في ملاحظاتك
def find_notes(uid, word, limit=12):
    """يدوّر في ملاحظات الدروس وملاحظات الأخطاء."""
    uid = int(uid)
    q = str(word or "").strip().lower()
    if not q:
        return []
    out = []
    for r in lesson_note_rows(uid, limit=200):
        if q in (r["note"] or "").lower() or q in (r["title"] or "").lower():
            out.append({"kind": "درس", "lv": r["lv"], "ref": "م%d · %s" % (r["lv"], r["title"]),
                        "text": r["note"]})
    for r in mistake_note_rows(uid, limit=200):
        if q in (r["note"] or "").lower():
            out.append({"kind": "غلطة", "lv": r["lv"],
                        "ref": "م%d س%d" % (r["lv"], r["qidx"]), "text": r["note"]})
    return out[:int(limit)]


def find_notes_text(uid, word):
    q = str(word or "").strip()
    lines = ["🔍 <b>دوّر في ملاحظاتك</b>", ""]
    if not q:
        lines.append("اكتب كلمة: <code>/notefind كسر</code>")
        return "\n".join(lines)
    rows = find_notes(uid, q)
    if not rows:
        lines.append("مفيش ملاحظة فيها «%s»." % esc(q[:40]))
        lines.append("")
        lines.append("ملاحظاتك: <code>/lessonnote</code> و <code>/mistakenote</code>")
        return "\n".join(lines)
    lines.append("لقيت <b>%d</b> ملاحظة فيها «%s»:" % (len(rows), esc(q[:40])))
    lines.append("")
    for r in rows:
        lines.append("• <b>%s</b> (%s) — %s" % (esc(r["ref"]), r["kind"],
                                                 esc(r["text"][:120])))
    return "\n".join(lines)


# --------------------------------------------------- شيل بطاقة من المراجعة
def remove_srs_card(uid, lv, qidx):
    """يشيل سؤال من بطاقات المراجعة (لو اتحط غلط أو بقى سهل)."""
    uid = int(uid)
    try:
        lv, qidx = int(str(lv).strip()), int(str(qidx).strip())
    except (TypeError, ValueError):
        return False, "اكتب المستوى ورقم السؤال: <code>/srsremove 3 5</code>"
    row = _one("SELECT level, qidx FROM px_srs WHERE user_id=? AND level=? AND qidx=?",
               (uid, lv, qidx))
    if not row:
        return False, "السؤال ده مش في بطاقاتك أصلاً."
    _exec("DELETE FROM px_srs WHERE user_id=? AND level=? AND qidx=?", (uid, lv, qidx))
    return True, "🗑 اتشالت البطاقة م%d س%d — فاضل <b>%d</b> بطاقة." % (
        lv, qidx, len(_srs_have(uid)))


# --------------------------------------------------- حضور الحصة
ATTEND_KEY = "attend_session"
ATTEND_DDL = """CREATE TABLE IF NOT EXISTS px_attend(
    session TEXT NOT NULL, user_id INTEGER NOT NULL, at TEXT,
    PRIMARY KEY(session, user_id))"""


def _ensure_attend():
    try:
        _exec(ATTEND_DDL)
    except Exception:  # noqa: BLE001
        pass


def attend_state():
    raw = meta_get(ATTEND_KEY, "")
    if not raw:
        return None
    try:
        d = json.loads(raw)
    except (TypeError, ValueError):
        return None
    return d if isinstance(d, dict) else None


def attend_save(d):
    meta_set(ATTEND_KEY, json.dumps(d, ensure_ascii=False))


def attend_start(minutes=15):
    """يفتح حضور حصة بكود الطالب بيكتبه."""
    try:
        mins = int(str(minutes).strip())
    except (TypeError, ValueError):
        mins = 15
    mins = max(5, min(60, mins))
    _ensure_attend()
    now_dt = now()
    code = now_dt.strftime("%H%M")
    session = now_dt.strftime("%Y-%m-%d %H:%M:%S") + "." + str(now_dt.microsecond)[:3]
    attend_save({"code": code, "session": session, "open": 1, "mins": mins,
                 "until": (now_dt + dt.timedelta(minutes=mins)).strftime("%Y-%m-%d %H:%M:%S")})
    return True, ("🙋 <b>حضور الحصة بدأ</b>\n\nالطلاب يكتبوا: <code>/here %s</code>\n"
                  "مفتوح <b>%d</b> دقيقة." % (code, mins))


def attend_mark(uid, code):
    """الطالب بيسجل حضوره بالكود."""
    uid = int(uid)
    d = attend_state()
    if not d or not d.get("open"):
        return False, "مفيش حضور شغال دلوقتي."
    if str(code or "").strip() != str(d.get("code")):
        return False, "الكود غلط — خد الكود من المشرف."
    now_s = now().strftime("%Y-%m-%d %H:%M:%S")
    if now_s > str(d.get("until") or now_s):
        return False, "وقت الحضور خلص — كلّم المشرف."
    _ensure_attend()
    row = _one("SELECT at FROM px_attend WHERE session=? AND user_id=?",
               (str(d.get("session")), uid))
    if row:
        return False, "حضورك متسجل خلاص ✅"
    _exec("INSERT OR IGNORE INTO px_attend(session,user_id,at) VALUES(?,?,?)",
          (str(d.get("session")), uid, now().strftime("%Y-%m-%d %H:%M:%S")))
    note_event(uid, "attend", str(d.get("session")))
    return True, "✅ حضورك اتسجل — يعطيك العافية."


def attend_rows(session):
    _ensure_attend()
    rows = _all("SELECT user_id, at FROM px_attend WHERE session=? ORDER BY at",
                (str(session),))
    out = []
    for r in rows:
        st = db.get_student(int(r["user_id"])) or {}
        out.append({"uid": int(r["user_id"]),
                    "name": str(st.get("full_name") or "طالب"),
                    "at": str(r.get("at") or "")[11:16]})
    return out


def attend_text():
    d = attend_state()
    lines = ["🙋 <b>حضور الحصة</b>", ""]
    if not d or not d.get("open"):
        lines.append("مفيش حضور شغال.")
        lines.append("")
        lines.append("ابدأه: <code>/attend 15</code>")
        if d and d.get("session"):
            rows = attend_rows(d.get("session"))
            lines.append("")
            lines.append("آخر حصة (%s): حضر <b>%d</b>." % (str(d.get("session"))[5:16], len(rows)))
        return "\n".join(lines)
    rows = attend_rows(d.get("session"))
    total = len(roster_rows(limit=200))
    lines.append("كود الحضور: <code>%s</code> · مفتوح لحد %s"
                 % (str(d.get("code")), str(d.get("until"))[11:16]))
    lines.append("حضر <b>%d</b> من <b>%d</b> طالب." % (len(rows), max(total, len(rows))))
    lines.append("")
    if rows:
        lines.append("✅ حضروا: " + " · ".join(esc(r["name"]) for r in rows[:15]))
    have = {r["uid"] for r in rows}
    missing = [r["name"] for r in roster_rows(limit=200) if int(r["uid"]) not in have]
    if missing:
        lines.append("")
        lines.append("⏳ لسه: " + " · ".join(esc(str(n)) for n in missing[:15]))
    lines.append("")
    lines.append("اقفل الحضور: <code>/attend end</code>")
    return "\n".join(lines)


def attend_close():
    d = attend_state()
    if not d or not d.get("open"):
        return "مفيش حضور شغال."
    rows = attend_rows(d.get("session"))
    attend_save({"code": d.get("code"), "session": d.get("session"), "open": 0,
                 "mins": d.get("mins"), "until": d.get("until")})
    total = len(roster_rows(limit=200))
    lines = ["🔒 <b>الحضور اتقفل</b> — %s" % str(d.get("session"))[5:16], ""]
    lines.append("حضر <b>%d</b> من <b>%d</b>." % (len(rows), max(total, len(rows))))
    if rows:
        lines.append("✅ " + " · ".join(esc(r["name"]) for r in rows[:15]))
    have = {r["uid"] for r in rows}
    missing = [r["name"] for r in roster_rows(limit=200) if int(r["uid"]) not in have]
    if missing:
        lines.append("")
        lines.append("❌ غابوا: " + " · ".join(esc(str(n)) for n in missing[:15]))
    return "\n".join(lines)


def attend_history(uid=None):
    """سجل الحضور: للطالب نسبته، وللمشرف كل الطلاب."""
    _ensure_attend()
    sessions = [str(r["session"]) for r in _all(
        "SELECT DISTINCT session FROM px_attend ORDER BY session DESC LIMIT 30")]
    total = _scalar("SELECT COUNT(DISTINCT session) FROM px_attend") or 0
    if uid and not is_owner(uid):
        mine = _scalar("SELECT COUNT(*) FROM px_attend WHERE user_id=?", (int(uid),)) or 0
        lines = ["📋 <b>سجل حضورك</b>", ""]
        if not total:
            lines.append("لسه مفيش حصص مسجلة.")
            return "\n".join(lines)
        pct = int(round(100.0 * int(mine) / int(total)))
        lines.append("حضرت <b>%d</b> من <b>%d</b> حصة (%d%%)." % (int(mine), int(total), pct))
        if pct < 70:
            lines.append("")
            lines.append("⚠️ حضورك واطي — الحصة بتفرق في الدرجة.")
        return "\n".join(lines)
    lines = ["📋 <b>سجل الحضور</b>", ""]
    if not total:
        lines.append("لسه مفيش حصص مسجلة — ابدأ <code>/attend 15</code>.")
        return "\n".join(lines)
    lines.append("عدد الحصص المسجلة: <b>%d</b>" % int(total))
    lines.append("")
    per = {int(r["user_id"]): int(r["n"]) for r in _all(
        "SELECT user_id, COUNT(*) n FROM px_attend GROUP BY user_id")}
    rows = []
    for s in roster_rows(limit=200):
        rows.append({"name": s["name"], "n": per.get(int(s["uid"]), 0)})
    rows.sort(key=lambda r: (-r["n"], r["name"]))
    for r in rows[:12]:
        pct = int(round(100.0 * r["n"] / int(total)))
        lines.append("• <b>%s</b> — %d/%d (%d%%)" % (esc(str(r["name"])), r["n"], int(total), pct))
    if sessions:
        lines.append("")
        lines.append("آخر حصة: %s" % sessions[0][5:16])
    return "\n".join(lines)


# --------------------------------------------------- مراجعة الدروس المتباعدة
REV_DDL = """CREATE TABLE IF NOT EXISTS px_lesson_rev(
    user_id INTEGER NOT NULL, level INTEGER NOT NULL, lesson INTEGER NOT NULL,
    last TEXT, reps INTEGER DEFAULT 0, PRIMARY KEY(user_id, level, lesson))"""
REV_GAPS = (3, 7, 14, 30)


def _ensure_lesson_rev():
    try:
        _exec(REV_DDL)
    except Exception:  # noqa: BLE001
        pass


def lesson_review_due(uid, limit=8):
    """دروس اتفتحت ومستحقة مراجعة: ٣ أيام بعد الفتح، وبعدها ٧ ثم ١٤ ثم ٣٠."""
    uid = int(uid)
    _ensure_lesson_rev()
    seen = _all("SELECT level, lesson, seen_at FROM lesson_progress WHERE user_id=?", (uid,))
    revs = {(int(r["level"]), int(r["lesson"])): r for r in _all(
        "SELECT level, lesson, last, reps FROM px_lesson_rev WHERE user_id=?", (uid,))}
    t = today()
    out = []
    for r in seen:
        lv, ls = int(r["level"]), int(r["lesson"])
        rev = revs.get((lv, ls))
        reps = int((rev or {}).get("reps") or 0)
        if reps >= len(REV_GAPS):
            continue
        gap = REV_GAPS[reps]
        base = str((rev or {}).get("last") or str(r.get("seen_at") or "")[:10])[:10]
        try:
            due = dt.date.fromisoformat(base) + dt.timedelta(days=gap)
        except ValueError:
            continue
        days = (t - due).days
        if days < 0:
            continue
        out.append({"lv": lv, "lesson": ls, "reps": reps, "days": days,
                    "title": lesson_title_of(lv, ls) or ("درس %d" % ls)})
    out.sort(key=lambda r: (-r["days"], r["lv"], r["lesson"]))
    return out[:int(limit)]


def lesson_review_done(uid, lv, lesson):
    """يسجل إن الطالب راجع الدرس — الفترة اللي بعدها بتطول."""
    uid = int(uid)
    _ensure_lesson_rev()
    try:
        lv, lesson = int(str(lv).strip()), int(str(lesson).strip())
    except (TypeError, ValueError):
        return False, "اكتب المستوى ورقم الدرس: <code>/lessonreview done 2 3</code>"
    row = _one("SELECT level FROM lesson_progress WHERE user_id=? AND level=? AND lesson=?",
               (uid, lv, lesson))
    if not row:
        return False, "الدرس ده مش من الدروس اللي فتحتها."
    cur = _one("SELECT reps FROM px_lesson_rev WHERE user_id=? AND level=? AND lesson=?",
               (uid, lv, lesson)) or {}
    reps = int(cur.get("reps") or 0) + 1
    _exec("INSERT INTO px_lesson_rev(user_id,level,lesson,last,reps) VALUES(?,?,?,?,?) "
          "ON CONFLICT(user_id,level,lesson) DO UPDATE SET last=excluded.last, "
          "reps=excluded.reps",
          (uid, lv, lesson, today().isoformat(), reps))
    nxt = REV_GAPS[reps] if reps < len(REV_GAPS) else None
    if nxt:
        return True, "✅ راجعت م%d · %s — المراجعة الجاية بعد %d يوم." % (
            lv, lesson_title_of(lv, lesson) or ("درس %d" % lesson), nxt)
    return True, "✅ راجعت م%d · %s — خلصت مراجعاته." % (
        lv, lesson_title_of(lv, lesson) or ("درس %d" % lesson))


def lesson_review_text(uid):
    uid = int(uid)
    rows = lesson_review_due(uid)
    lines = ["🔁 <b>دروس مستحقة المراجعة</b>", ""]
    if not rows:
        lines.append("مفيش دروس مستحقة ✅")
        lines.append("")
        lines.append("كل درس بتفتحه بيدخل جدول مراجعة تلقائي (٣ · ٧ · ١٤ · ٣٠ يوم).")
        return "\n".join(lines)
    lines.append("عندك <b>%d</b> درس محتاج مراجعة:" % len(rows))
    lines.append("")
    for r in rows[:6]:
        when = ("النهارده" if r["days"] == 0 else ("فات %d يوم" % r["days"]))
        lines.append("• م%d · %s — %s (مراجعة %d من ٤)"
                     % (r["lv"], esc(r["title"][:40]), when, r["reps"] + 1))
    first = rows[0]
    lines.append("")
    lines.append("راجع الأول وعلّمه: <code>/lessonreview done %d %d</code>"
                 % (first["lv"], first["lesson"]))
    lines.append("وبعدها ذاكر مستواه: <code>/drill %d</code>" % first["lv"])
    return "\n".join(lines)


# --------------------------------------------------- متابعة الحضور
def attend_risk(threshold=70, limit=10):
    """الطلاب اللي حضورهم أقل من النسبة — محتاجين متابعة."""
    _ensure_attend()
    total = int(_scalar("SELECT COUNT(DISTINCT session) FROM px_attend") or 0)
    if not total:
        return {"total": 0, "rows": []}
    per = {int(r["user_id"]): int(r["n"]) for r in _all(
        "SELECT user_id, COUNT(*) n FROM px_attend GROUP BY user_id")}
    rows = []
    for s in roster_rows(limit=200):
        uid = int(s["uid"])
        n = per.get(uid, 0)
        pct = int(round(100.0 * n / total))
        if pct < int(threshold):
            rows.append({"uid": uid, "name": s["name"], "n": n, "pct": pct})
    rows.sort(key=lambda r: (r["pct"], r["n"], r["name"]))
    return {"total": total, "rows": rows[:int(limit)]}


def attend_risk_text(threshold=70):
    d = attend_risk(threshold)
    lines = ["⚠️ <b>حضور محتاج متابعة</b>", ""]
    if not d["total"]:
        lines.append("لسه مفيش حصص مسجلة — ابدأ <code>/attend 15</code>.")
        return "\n".join(lines)
    if not d["rows"]:
        lines.append("كل الطلاب حضورهم %d%% أو أكتر ✅" % int(threshold))
        lines.append("عدد الحصص: <b>%d</b>" % d["total"])
        return "\n".join(lines)
    lines.append("أقل من <b>%d%%</b> من <b>%d</b> حصة:" % (int(threshold), d["total"]))
    lines.append("")
    for r in d["rows"]:
        lines.append("• <b>%s</b> — %d/%d (%d%%)"
                     % (esc(str(r["name"])), r["n"], d["total"], r["pct"]))
    lines.append("")
    lines.append("💡 ابدأ بواحد: كلّمه قبل الحصة الجاية.")
    return "\n".join(lines)


# --------------------------------------------------- أسئلة للمشرف
Q_DDL = """CREATE TABLE IF NOT EXISTS px_questions(
    id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER NOT NULL,
    text TEXT NOT NULL DEFAULT '', at TEXT, answer TEXT, answered_at TEXT)"""


def _ensure_questions():
    try:
        _exec(Q_DDL)
    except Exception:  # noqa: BLE001
        pass


def ask_teacher(uid, text):
    """الطالب بيسأل المشرف سؤال — بيتحفظ لحد ما يتجاوب."""
    uid = int(uid)
    q = " ".join(str(text or "").split())[:400]
    if not q:
        return False, "اكتب سؤالك: <code>/question إزاي أحسب كذا؟</code>"
    _ensure_questions()
    open_n = int(_scalar("SELECT COUNT(*) FROM px_questions WHERE user_id=? AND "
                         "(answer IS NULL OR answer='')", (uid,)) or 0)
    if open_n >= 5:
        return False, "عندك ٥ أسئلة مستنية رد — استنى المشرف يرد الأول."
    _exec("INSERT INTO px_questions(user_id,text,at) VALUES(?,?,?)",
          (uid, q, now().strftime("%Y-%m-%d %H:%M:%S")))
    note_event(uid, "question", q[:80])
    return True, "📩 سؤالك وصل للمشرف — هنرد عليك هنا."


def open_questions(limit=10):
    _ensure_questions()
    rows = _all("SELECT id, user_id, text, at FROM px_questions "
                "WHERE answer IS NULL OR answer='' ORDER BY id LIMIT ?", (int(limit),))
    out = []
    for r in rows:
        st = db.get_student(int(r["user_id"])) or {}
        out.append({"id": int(r["id"]), "uid": int(r["user_id"]),
                    "name": str(st.get("full_name") or "طالب"),
                    "text": str(r["text"] or ""), "at": str(r.get("at") or "")[5:16]})
    return out


def questions_text():
    rows = open_questions()
    lines = ["📩 <b>أسئلة الطلاب المستنية</b>", ""]
    if not rows:
        lines.append("مفيش أسئلة مفتوحة ✅")
        return "\n".join(lines)
    for r in rows:
        lines.append("#%d · <b>%s</b> (%s)" % (r["id"], esc(r["name"]), r["at"]))
        lines.append("   %s" % esc(r["text"][:200]))
    lines.append("")
    lines.append("رد كده: <code>/answerq %d ردك</code>" % rows[0]["id"])
    return "\n".join(lines)


def answer_question(qid, text):
    """المشرف بيرد على سؤال — بيرجّع (uid, نص الطالب) أو (None, رسالة خطأ)."""
    _ensure_questions()
    try:
        qid = int(str(qid).strip().lstrip("#"))
    except (TypeError, ValueError):
        return None, "اكتب رقم السؤال: <code>/answerq 3 ردك</code>"
    ans = " ".join(str(text or "").split())[:400]
    if not ans:
        return None, "اكتب الرد: <code>/answerq %d ردك</code>" % qid
    row = _one("SELECT * FROM px_questions WHERE id=?", (qid,))
    if not row:
        return None, "مفيش سؤال بالرقم ده."
    if str(row.get("answer") or "").strip():
        return None, "السؤال ده اتجاوب خلاص."
    _exec("UPDATE px_questions SET answer=?, answered_at=? WHERE id=?",
          (ans, now().strftime("%Y-%m-%d %H:%M:%S"), qid))
    return int(row["user_id"]), ans


def my_answers_text(uid):
    uid = int(uid)
    _ensure_questions()
    rows = _all("SELECT text, answer, at FROM px_questions WHERE user_id=? "
                "ORDER BY id DESC LIMIT 8", (uid,))
    lines = ["📬 <b>أسئلتك وردود المشرف</b>", ""]
    if not rows:
        lines.append("لسه ما سألتش حاجة.")
        lines.append("")
        lines.append("اسأل: <code>/question إزاي أحسب كذا؟</code>")
        return "\n".join(lines)
    for r in rows:
        ans = str(r.get("answer") or "").strip()
        lines.append("❓ %s" % esc(str(r.get("text") or "")[:140]))
        if ans:
            lines.append("✅ %s" % esc(ans[:200]))
        else:
            lines.append("⏳ مستني رد المشرف")
        lines.append("")
    return "\n".join(lines).strip()


# --------------------------------------------------- تصدير ملاحظاتك
def notes_export(uid):
    """ملف نصي فيه ملاحظات الدروس وملاحظات الأخطاء — للمراجعة قبل الامتحان."""
    uid = int(uid)
    st = db.get_student(uid) or {}
    name = str(st.get("full_name") or "الطالب")
    lines = ["# ملاحظات %s" % name, "", "## ملاحظات الدروس", ""]
    lessons = lesson_note_rows(uid, limit=300)
    if lessons:
        for r in lessons:
            lines.append("- م%d · %s: %s" % (r["lv"], r["title"], r["note"]))
    else:
        lines.append("(مفيش)")
    lines.append("")
    lines.append("## ملاحظات الأخطاء")
    lines.append("")
    mnotes = mistake_note_rows(uid, limit=300)
    if mnotes:
        for r in mnotes:
            lines.append("- م%d س%d: %s" % (r["lv"], r["qidx"], r["note"]))
    else:
        lines.append("(مفيش)")
    return ("\n".join(lines) + "\n").encode("utf-8")


# --------------------------------------------------- إحصاء الأسئلة وكارت الطالب
def question_stats():
    """حِمل الأسئلة: المفتوح، الأقدم، ونسبة الرد."""
    _ensure_questions()
    total = int(_scalar("SELECT COUNT(*) FROM px_questions") or 0)
    answered = int(_scalar("SELECT COUNT(*) FROM px_questions WHERE answer IS NOT NULL "
                           "AND answer<>''") or 0)
    oldest = _one("SELECT at FROM px_questions WHERE answer IS NULL OR answer='' "
                  "ORDER BY id LIMIT 1") or {}
    wait_h = None
    if oldest.get("at"):
        try:
            when = dt.datetime.strptime(str(oldest["at"]), "%Y-%m-%d %H:%M:%S")
            wait_h = max(0, int((now().replace(tzinfo=None) - when).total_seconds() // 3600))
        except (TypeError, ValueError):
            wait_h = None
    per = _all("SELECT user_id, COUNT(*) n FROM px_questions GROUP BY user_id "
               "ORDER BY n DESC LIMIT 8")
    askers = []
    for r in per:
        st = db.get_student(int(r["user_id"])) or {}
        askers.append({"name": str(st.get("full_name") or "طالب"), "n": int(r["n"] or 0)})
    return {"total": total, "answered": answered, "open": total - answered,
            "wait_h": wait_h, "askers": askers}


def question_stats_text():
    d = question_stats()
    lines = ["📊 <b>أسئلة الطلاب</b>", ""]
    if not d["total"]:
        lines.append("مفيش أسئلة لسه — الطلاب بيسألوا بـ<code>/question</code>.")
        return "\n".join(lines)
    pct = int(round(100.0 * d["answered"] / d["total"]))
    lines.append("إجمالي: <b>%d</b> · اترد عليها: <b>%d</b> (%d%%)" % (
        d["total"], d["answered"], pct))
    lines.append("مستني رد: <b>%d</b>" % d["open"])
    if d["open"] and d["wait_h"] is not None:
        if d["wait_h"] >= 24:
            lines.append("⚠️ أقدم سؤال مستني <b>%d</b> يوم." % (d["wait_h"] // 24))
        else:
            lines.append("أقدم سؤال مستني <b>%d</b> ساعة." % d["wait_h"])
    if d["askers"]:
        lines.append("")
        lines.append("أكتر اللي بيسألوا:")
        for a in d["askers"][:5]:
            lines.append("• %s — %d سؤال" % (esc(a["name"]), a["n"]))
    if d["open"]:
        lines.append("")
        lines.append("رد على اللي مستني: <code>/questions</code>")
    return "\n".join(lines)


def find_student(word):
    """يدور على طالب بالاسم أو بالـ id."""
    raw = str(word or "").strip()
    if not raw:
        return None
    if raw.isdigit():
        st = db.get_student(int(raw))
        return {"uid": int(raw), "name": str((st or {}).get("full_name") or "طالب")} if st else None
    low = raw.lower()
    for s in roster_rows(limit=200):
        if low in str(s["name"]).lower():
            return {"uid": int(s["uid"]), "name": str(s["name"])}
    return None


def student_card_text(word):
    """كارت طالب للمشرف: حضور، أسئلة، مراجعة، دقة، آخر نشاط."""
    s = find_student(word)
    if not s:
        return "مش لاقي طالب بالاسم ده — <code>/roster</code> يشوف القائمة."
    uid = int(s["uid"])
    st = db.get_student(uid) or {}
    wk = week_stats(uid)
    acc = int(round(100.0 * wk["correct"] / wk["answers"])) if wk["answers"] else 0
    _ensure_attend()
    sessions = int(_scalar("SELECT COUNT(DISTINCT session) FROM px_attend") or 0)
    mine = int(_scalar("SELECT COUNT(*) FROM px_attend WHERE user_id=?", (uid,)) or 0)
    _ensure_questions()
    qs = int(_scalar("SELECT COUNT(*) FROM px_questions WHERE user_id=?", (uid,)) or 0)
    q_open = int(_scalar("SELECT COUNT(*) FROM px_questions WHERE user_id=? AND "
                         "(answer IS NULL OR answer='')", (uid,)) or 0)
    due_rev = len(lesson_review_due(uid, limit=50))
    weak = pair_weak_level(uid)
    lines = ["🪪 <b>كارت الطالب</b>", ""]
    lines.append("الاسم: <b>%s</b> · id: <code>%d</code>" % (esc(str(s["name"])), uid))
    lines.append("آخر نشاط: %s" % (str(st.get("last_active") or "")[:10] or "—"))
    lines.append("")
    lines.append("📚 دروس: <b>%d</b> · إجابات الأسبوع: <b>%d</b> (دقة %d%%)"
                 % (int(wk["lessons"]), int(wk["answers"]), acc))
    lines.append("🔥 سلسلة: <b>%d</b> · نقاط الأسبوع: <b>%d</b>"
                 % (int(wk["streak"]), int(wk["xp"])))
    if sessions:
        lines.append("🙋 حضور: <b>%d/%d</b> (%d%%)"
                     % (mine, sessions, int(round(100.0 * mine / sessions))))
    lines.append("📩 أسئلة: <b>%d</b> (مستني رد: %d)" % (qs, q_open))
    lines.append("🔁 دروس مستحقة مراجعة: <b>%d</b>" % due_rev)
    if weak:
        lines.append("🎯 أضعف مستوى: <b>م%d</b>" % weak)
    lines.append("")
    if q_open:
        lines.append("⏳ عنده سؤال مستني — <code>/questions</code>")
    elif sessions and mine * 100 < 70 * sessions:
        lines.append("⚠️ حضوره واطي — كلّمه.")
    elif due_rev >= 3:
        lines.append("💡 عنده مراجعات متأخرة — <code>/studentdrill %d</code>" % uid)
    else:
        lines.append("✅ وضعه ماشي — <code>/studentdrill %d</code> لو عايز تفاصيل." % uid)
    return "\n".join(lines)


# --------------------------------------------------- ملخص الحضور أسبوع بأسبوع
def attend_summary(weeks=4):
    """حضور الفصل أسبوع بأسبوع: عدد الحصص ومتوسط الحضور."""
    _ensure_attend()
    rows = _all("SELECT session, user_id FROM px_attend")
    if not rows:
        return []
    per_session = {}
    for r in rows:
        per_session.setdefault(str(r["session"])[:10], set()).add(int(r["user_id"]))
    roster = len(roster_rows(limit=200))
    buckets = {}
    for day, uids in per_session.items():
        try:
            d = dt.date.fromisoformat(day)
        except ValueError:
            continue
        wk = (d - dt.timedelta(days=(d.weekday() + 2) % 7)).isoformat()
        b = buckets.setdefault(wk, {"sessions": 0, "present": 0})
        b["sessions"] += 1
        b["present"] += len(uids)
    out = []
    for wk in sorted(buckets, reverse=True)[:int(weeks)]:
        b = buckets[wk]
        avg = int(round(float(b["present"]) / max(1, b["sessions"])))
        pct = int(round(100.0 * avg / roster)) if roster else 0
        out.append({"week": wk, "sessions": b["sessions"], "avg": avg, "pct": pct})
    return out


def attend_summary_text(weeks=4):
    rows = attend_summary(weeks)
    lines = ["📅 <b>الحضور أسبوع بأسبوع</b>", ""]
    if not rows:
        lines.append("لسه مفيش حضور مسجل — ابدأ <code>/attend 15</code>.")
        return "\n".join(lines)
    for r in rows:
        lines.append("• أسبوع <b>%s</b> — %d حصة · متوسط حضور <b>%d</b> (%d%%)"
                     % (r["week"][5:], r["sessions"], r["avg"], r["pct"]))
    lines.append("")
    best = max(rows, key=lambda r: r["pct"])
    if best["pct"] >= 70:
        lines.append("✅ أحسن أسبوع: %s بنسبة %d%%." % (best["week"][5:], best["pct"]))
    else:
        lines.append("⚠️ أعلى نسبة %d%% بس — الحضور محتاج شدّة." % best["pct"])
    return "\n".join(lines)


# --------------------------------------------------- تنبيه الأسئلة المعلقة
def questions_pending(hours=6):
    """الأسئلة اللي مستنية رد أكتر من كام ساعة."""
    _ensure_questions()
    cutoff = (now().replace(tzinfo=None) - dt.timedelta(hours=int(hours))).strftime(
        "%Y-%m-%d %H:%M:%S")
    rows = _all("SELECT id, user_id, text, at FROM px_questions "
                "WHERE (answer IS NULL OR answer='') AND at<=? ORDER BY id",
                (cutoff,))
    out = []
    for r in rows:
        st = db.get_student(int(r["user_id"])) or {}
        out.append({"id": int(r["id"]), "name": str(st.get("full_name") or "طالب"),
                    "text": str(r["text"] or ""), "at": str(r.get("at") or "")[5:16]})
    return out


def questions_pending_text(hours=6):
    rows = questions_pending(hours)
    if not rows:
        return ""
    lines = ["📩 <b>%d سؤال مستني ردك</b> من أكتر من %d ساعة:" % (len(rows), int(hours)), ""]
    for r in rows[:6]:
        lines.append("#%d · <b>%s</b> — %s" % (r["id"], esc(r["name"]), esc(r["text"][:90])))
    lines.append("")
    lines.append("رد: <code>/answerq %d ردك</code>" % rows[0]["id"])
    return "\n".join(lines)


# --------------------------------------------------- صحة البوت وتصدير الفصل
def health_stats():
    """أرقام سريعة تطمن إن كل حاجة شغالة."""
    _ensure_attend()
    _ensure_questions()
    _ensure_lesson_rev()
    _ensure_lesson_notes()
    _ensure_mistake_note_col()
    today_iso = today().isoformat()
    out = {
        "students": int(_scalar("SELECT COUNT(*) FROM students") or 0),
        "active_today": int(_scalar("SELECT COUNT(*) FROM students WHERE "
                                    "substr(last_active,1,10)=?", (today_iso,)) or 0),
        "assignments": len(list_assignments()),
        "q_open": int(_scalar("SELECT COUNT(*) FROM px_questions WHERE answer IS NULL "
                              "OR answer=''") or 0),
        "attend_open": bool((attend_state() or {}).get("open")),
        "quiz_open": bool((live_quiz_state() or {}).get("on")),
        "srs_cards": int(_scalar("SELECT COUNT(*) FROM px_srs") or 0),
        "mistakes_open": int(_scalar("SELECT COUNT(*) FROM mistakes WHERE mastered=0") or 0),
        "lesson_notes": int(_scalar("SELECT COUNT(*) FROM px_lesson_notes") or 0),
    }
    return out


def health_text():
    h = health_stats()
    lines = ["🩺 <b>فحص البوت</b>", ""]
    lines.append("الطلاب: <b>%d</b> · نشطين النهارده: <b>%d</b>"
                 % (h["students"], h["active_today"]))
    lines.append("واجبات مفتوحة: <b>%d</b> · بطاقات مراجعة: <b>%d</b>"
                 % (h["assignments"], h["srs_cards"]))
    lines.append("أخطاء مفتوحة عند الفصل: <b>%d</b> · ملاحظات دروس: <b>%d</b>"
                 % (h["mistakes_open"], h["lesson_notes"]))
    lines.append("")
    lines.append("حضور شغال دلوقتي: %s" % ("✅ أيوه" if h["attend_open"] else "لا"))
    lines.append("مسابقة شغالة: %s" % ("✅ أيوه" if h["quiz_open"] else "لا"))
    lines.append("أسئلة مستنية رد: <b>%d</b>" % h["q_open"])
    lines.append("")
    issues = []
    if h["attend_open"]:
        issues.append("حضور مفتوح من زمان؟ اقفله: <code>/attend end</code>")
    if h["quiz_open"]:
        issues.append("مسابقة لسه مفتوحة: <code>/livequiz end</code>")
    if h["q_open"] >= 3:
        issues.append("فيه أسئلة مستنية: <code>/questions</code>")
    if not h["students"]:
        issues.append("مفيش طلاب مسجلين لسه.")
    if issues:
        lines.append("⚠️ محتاج نظرة:")
        for i in issues:
            lines.append("• %s" % i)
    else:
        lines.append("✅ كله تمام.")
    return "\n".join(lines)


def class_export_bytes():
    """ملف JSON فيه بيانات الفصل: الطلاب، الحضور، الأسئلة، الواجبات، أضعف المستويات."""
    _ensure_attend()
    _ensure_questions()
    roster = []
    for s in roster_rows(limit=500):
        uid = int(s["uid"])
        roster.append({"uid": uid, "name": s["name"], "lessons": s["lessons"],
                       "answers": s["answers"], "acc": s["acc"], "streak": s["streak"],
                       "last": s["last"], "weak_level": pair_weak_level(uid)})
    attendance = attend_summary(8)
    questions = [{"id": q["id"], "name": q["name"], "text": q["text"], "at": q["at"]}
                 for q in open_questions(limit=100)]
    assigns = [{"id": int(a["id"]), "level": int(a["level"]),
                "from": int(a["from_lesson"]), "to": int(a["to_lesson"]),
                "due": str(a.get("due") or "")} for a in list_assignments()]
    payload = {"generated": now().strftime("%Y-%m-%d %H:%M:%S"),
               "health": health_stats(), "students": roster,
               "attendance_by_week": attendance, "open_questions": questions,
               "assignments": assigns}
    return json.dumps(payload, ensure_ascii=False, indent=1).encode("utf-8")


# --------------------------------------------------- تقرير الأهل الأسبوعي
def parent_weekly_on(uid) -> bool:
    return str(meta_get("parentweekly:%d" % int(uid), "0")) == "1"


def set_parent_weekly(uid, value):
    """الطالب بيشغّل/يقفل تقرير أهله الأسبوعي."""
    uid = int(uid)
    raw = str(value or "").strip().lower()
    if raw in ("on", "1", "شغل", "تشغيل", "yes"):
        meta_set("parentweekly:%d" % uid, "1")
        return True, ("✅ اتشغّل — هتوصلك رسالة تقرير كل أسبوع تقدر تبعتها لأهلك "
                      "(<code>/parent</code>).")
    if raw in ("off", "0", "قفل", "اطفي", "no"):
        meta_set("parentweekly:%d" % uid, "0")
        return True, "🔕 اتقفل تقرير الأهل الأسبوعي."
    return False, "اكتب <code>/parentweekly on</code> أو <code>off</code>."


def parent_weekly_text(uid):
    uid = int(uid)
    lines = ["👨‍👩‍👦 <b>تقرير الأهل الأسبوعي</b>", ""]
    if parent_weekly_on(uid):
        last = str(meta_get("parentlast:%d" % uid, "") or "")
        lines.append("الحالة: <b>شغال</b> ✅")
        if last:
            lines.append("آخر تقرير اتبعتلك: <b>%s</b>" % last[5:])
        lines.append("")
        lines.append("كل أسبوع هتوصلك رسالة جاهزة تبعتها لأهلك.")
        lines.append("تقفله: <code>/parentweekly off</code>")
    else:
        lines.append("الحالة: <b>مقفول</b>")
        lines.append("")
        lines.append("تشغله: <code>/parentweekly on</code> — تقرير أسبوعي جاهز لأهلك.")
        lines.append("ولو عايزه دلوقتي: <code>/parent</code>")
    return "\n".join(lines)


def parent_weekly_targets():
    """الطلاب اللي شغلوا التقرير الأسبوعي ولسه ما استلموش تقرير الأسبوع ده."""
    wk = week_key()
    out = []
    for row in _all("SELECT user_id FROM students"):
        uid = int(row["user_id"])
        if not parent_weekly_on(uid):
            continue
        if str(meta_get("parentlast:%d" % uid, "") or "") == wk:
            continue
        try:
            text = parent_report_text(uid)
        except Exception:  # noqa: BLE001
            continue
        meta_set("parentlast:%d" % uid, wk)
        out.append((uid, text))
    return out


# --------------------------------------------------- تنبيه الغايبين بعد الحصة
def absent_nudges(session):
    """[(uid, نص)] للطلاب اللي ما حضروش الحصة — باللي فاضلهم."""
    _ensure_attend()
    present = {int(r["user_id"]) for r in _all(
        "SELECT user_id FROM px_attend WHERE session=?", (str(session),))}
    if not present:
        return []
    out = []
    for s in roster_rows(limit=200):
        uid = int(s["uid"])
        if uid in present:
            continue
        rem = len(remaining_lessons(uid))
        lv = reached_level(uid)
        lines = ["🙋 <b>كنت غايب النهارده</b>", ""]
        if rem:
            lines.append("فاضلك <b>%d</b> درس — ابدأ من مستواك (م%d)." % (rem, lv))
            lines.append("<code>/resume</code> يكمّلك من الدرس الجاي.")
        else:
            lines.append("خلّصت المنهج — راجع ببطاقات المراجعة: <code>/cards</code>")
        out.append((uid, "\n".join(lines)))
    return out


# --------------------------------------------------- ملخص الشهر وخريطة الدروس
def class_month(days=30):
    """ملخص الفصل في آخر ٣٠ يوم: نشاط، حضور، أسئلة، وأحسن طالب."""
    since = (today() - dt.timedelta(days=int(days))).isoformat()
    d0, _d1 = day_bounds(dt.date.fromisoformat(since))
    active = int(_scalar("SELECT COUNT(DISTINCT user_id) FROM px_events WHERE ts>=?",
                         (d0,)) or 0)
    lessons = int(_scalar("SELECT COUNT(*) FROM lesson_progress WHERE date(seen_at)>=?",
                          (since,)) or 0)
    answers = int(_scalar("SELECT COUNT(*) FROM attempts WHERE date(created)>=?",
                          (since,)) or 0)
    correct = int(_scalar("SELECT COALESCE(SUM(correct),0) FROM attempts "
                          "WHERE date(created)>=?", (since,)) or 0)
    acc = int(round(100.0 * correct / answers)) if answers else 0
    _ensure_attend()
    sessions = int(_scalar("SELECT COUNT(DISTINCT session) FROM px_attend WHERE "
                           "substr(session,1,10)>=?", (since,)) or 0)
    present = int(_scalar("SELECT COUNT(*) FROM px_attend WHERE substr(session,1,10)>=?",
                          (since,)) or 0)
    _ensure_questions()
    qs = int(_scalar("SELECT COUNT(*) FROM px_questions WHERE substr(at,1,10)>=?",
                     (since,)) or 0)
    qa = int(_scalar("SELECT COUNT(*) FROM px_questions WHERE substr(at,1,10)>=? AND "
                     "answer IS NOT NULL AND answer<>''", (since,)) or 0)
    top = _all("SELECT user_id, SUM(points) p FROM px_league WHERE week>=? "
               "GROUP BY user_id ORDER BY p DESC LIMIT 3", (since[:10],))
    top_rows = []
    for r in top:
        st = db.get_student(int(r["user_id"])) or {}
        top_rows.append({"name": str(st.get("full_name") or "طالب"),
                         "points": int(r["p"] or 0)})
    roster = len(roster_rows(limit=500))
    return {"days": int(days), "active": active, "roster": roster, "lessons": lessons,
            "answers": answers, "acc": acc, "sessions": sessions, "present": present,
            "qs": qs, "qa": qa, "top": top_rows}


def class_month_text(days=30):
    d = class_month(days)
    lines = ["🗓 <b>ملخص الفصل — آخر %d يوم</b>" % d["days"], ""]
    if not d["roster"]:
        lines.append("مفيش طلاب مسجلين لسه.")
        return "\n".join(lines)
    lines.append("طلاب نشطين: <b>%d</b> من <b>%d</b>" % (d["active"], d["roster"]))
    lines.append("دروس جديدة: <b>%d</b> · إجابات: <b>%d</b> (دقة <b>%d%%</b>)"
                 % (d["lessons"], d["answers"], d["acc"]))
    if d["sessions"]:
        avg = int(round(float(d["present"]) / d["sessions"]))
        lines.append("حصص: <b>%d</b> · متوسط حضور <b>%d</b>" % (d["sessions"], avg))
    else:
        lines.append("حصص: مفيش حضور مسجل الشهر ده")
    if d["qs"]:
        pct = int(round(100.0 * d["qa"] / d["qs"]))
        lines.append("أسئلة الطلاب: <b>%d</b> (اترد على %d%%)" % (d["qs"], pct))
    if d["top"]:
        lines.append("")
        lines.append("🏅 أعلى نقاط:")
        for i, r in enumerate(d["top"], 1):
            lines.append("%d. <b>%s</b> — %d نقطة" % (i, esc(r["name"]), r["points"]))
    lines.append("")
    idle = d["roster"] - d["active"]
    if idle > 0:
        lines.append("⚠️ %d طالب ما دخلوش الشهر ده — <code>/classabsent 30</code>" % idle)
    elif d["acc"] and d["acc"] < 60:
        lines.append("💡 الدقة واطية — راجع أضعف المستويات: <code>/classweak</code>")
    else:
        lines.append("✅ الشهر ماشي كويس.")
    return "\n".join(lines)


def lesson_map(uid, lv):
    """خريطة دروس مستوى: اللي خلص واللي فاضل واللي بعده."""
    uid = int(uid)
    try:
        lvn = int(str(lv).strip())
    except (TypeError, ValueError):
        return None
    if lvn < 1 or lvn > C.levels_count():
        return None
    try:
        lessons = C.level(lvn).get("lessons") or []
    except Exception:  # noqa: BLE001
        return []
    seen = {int(r["lesson"]) for r in _all(
        "SELECT lesson FROM lesson_progress WHERE user_id=? AND level=?", (uid, lvn))}
    out = []
    for i, ls in enumerate(lessons, 1):
        out.append({"n": i, "title": str(ls.get("title") or "درس %d" % i),
                    "done": i in seen})
    return out


def lesson_map_text(uid, lv):
    rows = lesson_map(uid, lv)
    if rows is None:
        return "اكتب رقم المستوى: <code>/lessonmap 2</code>"
    lvn = int(str(lv).strip())
    done = len([r for r in rows if r["done"]])
    lines = ["🗺 <b>خريطة دروس م%d</b>" % lvn, ""]
    if not rows:
        lines.append("المستوى ده مفيهوش دروس.")
        return "\n".join(lines)
    lines.append("خلصت <b>%d</b> من <b>%d</b> درس." % (done, len(rows)))
    lines.append(bar(int(round(100.0 * done / len(rows)))))
    lines.append("")
    nxt = [r for r in rows if not r["done"]][:3]
    for r in rows[:12]:
        lines.append("%s %d) %s" % ("✅" if r["done"] else "⬜", r["n"], esc(r["title"][:50])))
    if len(rows) > 12:
        lines.append("<i>… و%d درس كمان</i>" % (len(rows) - 12))
    lines.append("")
    if nxt:
        lines.append("الجاي: <b>%s</b>" % esc(nxt[0]["title"][:50]))
        lines.append("افتحه: <code>/resume</code> · تمارين: <code>/drill %d</code>" % lvn)
    else:
        lines.append("🎉 خلّصت كل دروس المستوى — <code>/levelready %d</code>" % lvn)
    return "\n".join(lines)


# --------------------------------------------------- مواعيد امتحانات المستويات
def level_exams(uid):
    """مواعيد امتحانات المستويات: [{"lv": n, "date": iso, "days": k}]."""
    uid = int(uid)
    raw = meta_get("lvexams:%d" % uid, "")
    data = {}
    if raw:
        try:
            data = json.loads(raw)
        except (TypeError, ValueError):
            data = {}
    if not isinstance(data, dict):
        data = {}
    t = today()
    out = []
    for k, v in data.items():
        try:
            lv = int(k)
            d = dt.date.fromisoformat(str(v)[:10])
        except (TypeError, ValueError):
            continue
        out.append({"lv": lv, "date": d.isoformat(), "days": (d - t).days})
    out.sort(key=lambda r: (0, r["days"]) if r["days"] >= 0 else (1, -r["days"]))
    return out


def set_level_exam(uid, lv, value):
    """يحدد موعد امتحان مستوى معيّن (أو يشيله بـ clear)."""
    uid = int(uid)
    try:
        lvn = int(str(lv).strip())
    except (TypeError, ValueError):
        return False, "اكتب المستوى والتاريخ: <code>/examdate 3 2027-01-10</code>"
    if lvn < 1 or lvn > C.levels_count():
        return False, "المستوى لازم يكون من ١ لـ %d." % C.levels_count()
    raw = meta_get("lvexams:%d" % uid, "")
    try:
        data = json.loads(raw) if raw else {}
    except (TypeError, ValueError):
        data = {}
    if not isinstance(data, dict):
        data = {}
    val = str(value or "").strip().lower()
    if val in ("clear", "شيل", "الغاء", "إلغاء"):
        if str(lvn) not in data:
            return False, "مفيش موعد مسجل للمستوى %d." % lvn
        data.pop(str(lvn), None)
        meta_set("lvexams:%d" % uid, json.dumps(data, ensure_ascii=False))
        return True, "🗑 اتشال موعد امتحان م%d." % lvn
    try:
        d = dt.date.fromisoformat(val.replace("/", "-"))
    except ValueError:
        return False, "اكتب التاريخ كده: <code>2027-01-10</code>"
    data[str(lvn)] = d.isoformat()
    meta_set("lvexams:%d" % uid, json.dumps(data, ensure_ascii=False))
    days = (d - today()).days
    when = ("النهارده" if days == 0 else ("بكرة" if days == 1 else "فاضل %d يوم" % days)) \
        if days >= 0 else ("فات من %d يوم" % abs(days))
    return True, "📅 امتحان م%d يوم <b>%s</b> (%s)." % (lvn, d.isoformat(), when)


def level_exams_text(uid):
    uid = int(uid)
    rows = level_exams(uid)
    lines = ["📅 <b>مواعيد امتحاناتك</b>", ""]
    if not rows:
        lines.append("مفيش مواعيد مسجلة.")
        lines.append("")
        lines.append("حدد: <code>/examdate 3 2027-01-10</code>")
        return "\n".join(lines)
    for r in rows[:8]:
        if r["days"] < 0:
            when = "فات من %d يوم" % abs(r["days"])
        elif r["days"] == 0:
            when = "النهارده 🔥"
        elif r["days"] == 1:
            when = "بكرة"
        else:
            when = "فاضل %d يوم" % r["days"]
        lines.append("• م%d — <b>%s</b> (%s)" % (r["lv"], r["date"][5:], when))
    nxt = [r for r in rows if r["days"] >= 0]
    lines.append("")
    if nxt:
        r = nxt[0]
        lines.append("الأقرب: م%d — <code>/examday %d</code> يجهزك ليه." % (r["lv"], r["lv"]))
    else:
        lines.append("كل المواعيد عدّت — حدد مواعيد جديدة.")
    return "\n".join(lines)


# --------------------------------------------------- قفل الحضور التلقائي
def attend_auto_close():
    """يقفل أي حضور فات وقته — بيرجّع [(session, نص)]."""
    d = attend_state()
    if not d or not d.get("open"):
        return []
    now_s = now().strftime("%Y-%m-%d %H:%M:%S")
    if now_s <= str(d.get("until") or now_s):
        return []
    session = str(d.get("session") or "")
    rows = attend_rows(session) if session else []
    attend_save({"code": d.get("code"), "session": session, "open": 0,
                 "mins": d.get("mins"), "until": d.get("until")})
    text = ("🔒 <b>الحضور اتقفل أوتوماتيك</b> — الوقت خلص.\n"
            "حضر <b>%d</b> طالب." % len(rows))
    return [(session, text)]


# --------------------------------------------------- خطة مستوى قبل امتحانه
def level_plan(uid, lv):
    """خطة مستوى: فاضل كام درس وكام يوم ومحتاج كام في اليوم."""
    uid = int(uid)
    try:
        lvn = int(str(lv).strip())
    except (TypeError, ValueError):
        return None
    if lvn < 1 or lvn > C.levels_count():
        return None
    rows = lesson_map(uid, lvn) or []
    left = [r for r in rows if not r["done"]]
    ex = [e for e in level_exams(uid) if e["lv"] == lvn]
    days = ex[0]["days"] if ex else None
    per_day = None
    if days is not None and days > 0 and left:
        per_day = -(-len(left) // days)
    return {"lv": lvn, "total": len(rows), "left": len(left),
            "done": len(rows) - len(left), "days": days,
            "date": ex[0]["date"] if ex else "", "per_day": per_day,
            "next": left[:3]}


def level_plan_text(uid, lv):
    d = level_plan(uid, lv)
    if d is None:
        return "اكتب رقم المستوى: <code>/levelplan 3</code>"
    lines = ["🗓 <b>خطة م%d قبل الامتحان</b>" % d["lv"], ""]
    if not d["total"]:
        lines.append("المستوى ده مفيهوش دروس.")
        return "\n".join(lines)
    lines.append("خلصت <b>%d</b> من <b>%d</b> · فاضل <b>%d</b> درس."
                 % (d["done"], d["total"], d["left"]))
    if not d["left"]:
        lines.append("")
        lines.append("🎉 المستوى خلص — راجع بس: <code>/examday %d</code>" % d["lv"])
        return "\n".join(lines)
    if d["days"] is None:
        lines.append("")
        lines.append("مفيش موعد امتحان مسجل للمستوى ده.")
        lines.append("حدده: <code>/examdate %d 2027-01-10</code>" % d["lv"])
    elif d["days"] < 0:
        lines.append("")
        lines.append("⚠️ الموعد عدّى من %d يوم — ظبّط الموعد: "
                     "<code>/examdate %d تاريخ</code>" % (abs(d["days"]), d["lv"]))
    elif d["days"] == 0:
        lines.append("")
        lines.append("الامتحان <b>النهارده</b> — ذاكر الأهم: <code>/examday %d</code>" % d["lv"])
    else:
        lines.append("فاضل <b>%d</b> يوم على %s." % (d["days"], d["date"][5:]))
        lines.append("محتاج <b>%d</b> درس في اليوم." % d["per_day"])
        if d["per_day"] and d["per_day"] > 4:
            lines.append("⚠️ المعدل عالي — ابدأ النهارده مش بكرة.")
        else:
            lines.append("معدل معقول — درس كل يوم يكفي.")
    if d["next"]:
        lines.append("")
        lines.append("ابدأ بـ:")
        for r in d["next"]:
            lines.append("• %d) %s" % (r["n"], esc(r["title"][:50])))
        lines.append("افتحه: <code>/resume</code>")
    return "\n".join(lines)


# --------------------------------------------------- تقويم امتحانات الفصل
def class_exams(days=21):
    """امتحانات الفصل الجاية: يوم ← كام طالب ومين."""
    t = today()
    out = {}
    for s in roster_rows(limit=500):
        uid = int(s["uid"])
        for e in level_exams(uid):
            if e["days"] < 0 or e["days"] > int(days):
                continue
            row = out.setdefault(e["date"], {"date": e["date"], "days": e["days"],
                                             "students": [], "levels": {}})
            row["students"].append(s["name"])
            row["levels"][e["lv"]] = row["levels"].get(e["lv"], 0) + 1
    rows = sorted(out.values(), key=lambda r: r["days"])
    return rows


def class_exams_text(days=21):
    rows = class_exams(days)
    lines = ["🗓 <b>امتحانات الفصل الجاية</b>", ""]
    if not rows:
        lines.append("مفيش امتحانات مسجلة في الـ%d يوم الجاية." % int(days))
        lines.append("")
        lines.append("الطلاب يحددوها: <code>/examdate 3 2027-01-10</code>")
        return "\n".join(lines)
    for r in rows[:10]:
        lv_txt = " · ".join("م%d: %d" % (lv, n) for lv, n in sorted(r["levels"].items()))
        lines.append("• <b>%s</b> (%s) — %d طالب · %s"
                     % (r["date"][5:], ("النهارده" if r["days"] == 0 else
                                        "فاضل %d يوم" % r["days"]),
                        len(r["students"]), lv_txt))
    lines.append("")
    first = rows[0]
    if first["days"] <= 3:
        lines.append("⚠️ أقرب امتحان قريب — راجع أضعف مستويات الفصل: <code>/classweak</code>")
    else:
        lines.append("💡 جهّز مراجعة للمستويات اللي عليها امتحان: <code>/classweak</code>")
    return "\n".join(lines)


# --------------------------------------------------- ترتيب الحضور
def attend_board(limit=10):
    """ترتيب الفصل بالحضور: عدد الحصص ونسبة كل طالب."""
    _ensure_attend()
    total = int(_scalar("SELECT COUNT(DISTINCT session) FROM px_attend") or 0)
    if not total:
        return {"total": 0, "rows": []}
    per = {int(r["user_id"]): int(r["n"]) for r in _all(
        "SELECT user_id, COUNT(*) n FROM px_attend GROUP BY user_id")}
    rows = []
    for s in roster_rows(limit=500):
        uid = int(s["uid"])
        n = per.get(uid, 0)
        rows.append({"uid": uid, "name": s["name"], "n": n,
                     "pct": int(round(100.0 * n / total))})
    rows.sort(key=lambda r: (-r["n"], r["name"]))
    return {"total": total, "rows": rows[:int(limit)], "all": rows}


def attend_board_text(uid=None):
    d = attend_board()
    lines = ["🏅 <b>ترتيب الحضور</b>", ""]
    if not d["total"]:
        lines.append("لسه مفيش حصص مسجلة.")
        return "\n".join(lines)
    lines.append("عدد الحصص: <b>%d</b>" % d["total"])
    lines.append("")
    medals = ["🥇", "🥈", "🥉"]
    for i, r in enumerate(d["rows"], 1):
        mark = medals[i - 1] if i <= 3 else "%d." % i
        lines.append("%s <b>%s</b> — %d/%d (%d%%)"
                     % (mark, esc(str(r["name"])), r["n"], d["total"], r["pct"]))
    if uid:
        mine = next((r for r in d["all"] if int(r["uid"]) == int(uid)), None)
        if mine:
            pos = d["all"].index(mine) + 1
            lines.append("")
            lines.append("مكانك: <b>%d</b> من %d — %d/%d (%d%%)"
                         % (pos, len(d["all"]), mine["n"], d["total"], mine["pct"]))
    return "\n".join(lines)


# --------------------------------------------------- تنبيه امتحان يومي
def exam_remind_on(uid) -> bool:
    return str(meta_get("examremind:%d" % int(uid), "0")) == "1"


def set_exam_remind(uid, value):
    uid = int(uid)
    raw = str(value or "").strip().lower()
    if raw in ("on", "1", "شغل", "تشغيل"):
        meta_set("examremind:%d" % uid, "1")
        return True, "🔔 اتشغل — هفكّرك بامتحانك كل يوم قبلها."
    if raw in ("off", "0", "قفل", "اطفي"):
        meta_set("examremind:%d" % uid, "0")
        return True, "🔕 اتقفل تنبيه الامتحان."
    return False, "اكتب <code>/examremind on</code> أو <code>off</code>."


def exam_remind_text(uid):
    uid = int(uid)
    lines = ["🔔 <b>تنبيه الامتحان اليومي</b>", ""]
    lines.append("الحالة: <b>%s</b>" % ("شغال ✅" if exam_remind_on(uid) else "مقفول"))
    ex = [e for e in level_exams(uid) if e["days"] >= 0]
    if ex:
        lines.append("أقرب امتحان: م%d بعد <b>%d</b> يوم (%s)"
                     % (ex[0]["lv"], ex[0]["days"], ex[0]["date"][5:]))
    else:
        lines.append("مفيش موعد امتحان مسجل — <code>/examdate 3 2027-01-10</code>")
    lines.append("")
    if exam_remind_on(uid):
        lines.append("هيوصلك تنبيه كل يوم في آخر ٣ أيام قبل الامتحان.")
        lines.append("تقفله: <code>/examremind off</code>")
    else:
        lines.append("تشغله: <code>/examremind on</code>")
    return "\n".join(lines)


def exam_reminder_targets():
    """[(uid, نص)] — تنبيه لطلاب شغلوا التنبيه وامتحانهم قرب."""
    out = []
    for row in _all("SELECT user_id FROM students"):
        uid = int(row["user_id"])
        if not exam_remind_on(uid):
            continue
        for e in level_exams(uid):
            if e["days"] < 0 or e["days"] > 3:
                continue
            k = "examrem:%d:%d:%s" % (uid, e["lv"], e["date"])
            if meta_get(k, ""):
                continue
            meta_set(k, "1")
            if e["days"] == 0:
                head = "🔥 <b>امتحان م%d النهارده</b>" % e["lv"]
            elif e["days"] == 1:
                head = "⏰ <b>امتحان م%d بكرة</b>" % e["lv"]
            else:
                head = "⏰ <b>فاضل %d يوم على امتحان م%d</b>" % (e["days"], e["lv"])
            text = (head + "\n\n" + "افتح ورقتك: <code>/examday %d</code>\n"
                    "وخطتك: <code>/levelplan %d</code>" % (e["lv"], e["lv"]))
            out.append((uid, text))
    return out


# --------------------------------------------------- ملخصات الدروس
def lesson_points(lv, lesson):
    """نقاط الدرس الأساسية من المحتوى: (العنوان، [نقاط])."""
    try:
        lessons = C.level(int(lv)).get("lessons") or []
        ls = lessons[int(lesson) - 1]
    except (IndexError, KeyError, TypeError, ValueError):
        return "", []
    title = str(ls.get("title") or "")
    pts = []
    for key in ("learn", "summary"):
        for item in (ls.get(key) or []):
            t = str(item).strip()
            if t and t not in pts:
                pts.append(t)
    return title, pts[:5]


def lesson_recap_text(uid, lv, lesson):
    uid = int(uid)
    try:
        lvn, lsn = int(str(lv).strip()), int(str(lesson).strip())
    except (TypeError, ValueError):
        return "اكتب المستوى ورقم الدرس: <code>/lessonrecap 2 3</code>"
    title, pts = lesson_points(lvn, lsn)
    if not title:
        return "مفيش درس بالرقم ده في المستوى %d." % lvn
    seen = _one("SELECT seen_at FROM lesson_progress WHERE user_id=? AND level=? AND lesson=?",
                (uid, lvn, lsn)) or {}
    notes = [r for r in lesson_note_rows(uid, lv=lvn) if r["lesson"] == lsn]
    lines = ["📌 <b>ملخص م%d · %s</b>" % (lvn, esc(title[:60])), ""]
    if pts:
        for p in pts:
            lines.append("• %s" % esc(p[:200]))
    else:
        lines.append("<i>الدرس ده مفيهوش نقاط مكتوبة — افتحه من /resume.</i>")
    if seen.get("seen_at"):
        lines.append("")
        lines.append("✅ فتحته قبل كده (%s)" % str(seen["seen_at"])[:10])
    else:
        lines.append("")
        lines.append("⬜ لسه ما فتحتوش")
    if notes:
        lines.append("📝 ملاحظتك: %s" % esc(notes[0]["note"][:160]))
    lines.append("")
    lines.append("تمارين: <code>/drill %d</code> · خريطة المستوى: <code>/lessonmap %d</code>"
                 % (lvn, lvn))
    return "\n".join(lines)


def recap_queue(uid, days=7, limit=8):
    """الدروس اللي فتحتها في آخر كام يوم — ملخص سريع لكل واحد."""
    uid = int(uid)
    since = (today() - dt.timedelta(days=int(days))).isoformat()
    rows = _all("SELECT level, lesson, seen_at FROM lesson_progress WHERE user_id=? "
                "AND date(seen_at)>=? ORDER BY seen_at DESC LIMIT ?",
                (uid, since, int(limit)))
    out = []
    for r in rows:
        lv, ls = int(r["level"]), int(r["lesson"])
        title, pts = lesson_points(lv, ls)
        out.append({"lv": lv, "lesson": ls, "title": title or ("درس %d" % ls),
                    "points": pts[:1], "seen": str(r.get("seen_at") or "")[:10]})
    return out


def recap_queue_text(uid, days=7):
    rows = recap_queue(uid, days)
    lines = ["🧾 <b>ملخص دروس آخر %d يوم</b>" % int(days), ""]
    if not rows:
        lines.append("ما فتحتش دروس في الفترة دي.")
        lines.append("")
        lines.append("ابدأ: <code>/resume</code>")
        return "\n".join(lines)
    lines.append("عندك <b>%d</b> درس — دي أهم نقطة في كل واحد:" % len(rows))
    lines.append("")
    for r in rows:
        line = "• م%d · <b>%s</b>" % (r["lv"], esc(r["title"][:50]))
        if r["points"]:
            line += "\n   %s" % esc(r["points"][0][:150])
        lines.append(line)
    lines.append("")
    lines.append("افتح أي درس بالتفصيل: <code>/lessonrecap %d %d</code>"
                 % (rows[0]["lv"], rows[0]["lesson"]))
    return "\n".join(lines)


def mock_target_text(uid) -> str:
    uid = int(uid)
    goal = mock_target(uid)
    last = _one(
        "SELECT score, total, created FROM exam_results WHERE user_id=? AND kind='mock' "
        "ORDER BY id DESC LIMIT 1", (uid,))
    lines = ["🎯 <b>هدف المحاكاة</b>", ""]
    if not goal:
        lines.append("مفيش هدف متحدد.")
        lines.append("")
        lines.append("حدده: <code>/mocktarget 80</code>")
        if last and int(last["total"] or 0):
            pct = int(round(100.0 * int(last["score"]) / int(last["total"])))
            lines.append("آخر محاكاة: <b>%d%%</b>." % pct)
        return "\n".join(lines)
    lines.append("هدفك: <b>%d%%</b>" % goal)
    if not last or not int(last["total"] or 0):
        lines.append("لسه ما عملتش محاكاة — <code>/mock</code> ١٠ أسئلة في ١٠ دقايق.")
        return "\n".join(lines)
    pct = int(round(100.0 * int(last["score"]) / int(last["total"])))
    lines.append("آخر محاكاة: <b>%d%%</b> (%d/%d)" % (pct, int(last["score"]), int(last["total"])))
    lines.append("")
    if pct >= goal:
        lines.append("✅ عدّيت الهدف بـ<b>%d</b> نقطة — ارفعه شوية: <code>/mocktarget %d</code>"
                     % (pct - goal, min(100, goal + 5)))
    else:
        lines.append("فاضل <b>%d</b> نقطة على الهدف." % (goal - pct))
        lines.append("أقرب طريق: راجع أخطاءك <code>/mistakes</code> وبعدين "
                     "<code>/weakmock</code> من أضعف مستوياتك.")
    return "\n".join(lines)


# ------------------------------------------------------------------ مسابقة الفصل الحيّة
LIVE_KEY = "livequiz"
LIVE_N = 5
LIVE_XP = 2


def live_quiz_state():
    raw = meta_get(LIVE_KEY, "")
    if not raw:
        return None
    try:
        d = json.loads(raw)
    except (TypeError, ValueError):
        return None
    return d if isinstance(d, dict) else None


def live_quiz_save(d):
    meta_set(LIVE_KEY, json.dumps(d, ensure_ascii=False))


def _live_pick(lv, n=LIVE_N):
    """أسئلة اختيار من متعدد من المستوى ده، وبعده من أقرب المستويات."""
    order = [lv] + [x for x in range(1, C.levels_count() + 1) if x != lv]
    out = []
    for cand in order:
        try:
            quiz = C.level(cand).get("quiz") or []
        except Exception:  # noqa: BLE001
            quiz = []
        for i, q in enumerate(quiz):
            if len(out) >= n:
                break
            if q.get("t") != "mcq" or not q.get("options"):
                continue
            out.append({"lv": cand, "i": i, "q": str(q.get("q") or ""),
                        "o": [str(x) for x in q["options"]][:4],
                        "a": int(q.get("answer") or 0), "w": str(q.get("why") or "")})
        if len(out) >= n:
            break
    return out


def live_quiz_start(level):
    try:
        lv = int(str(level).strip())
    except (TypeError, ValueError):
        return False, "اكتب رقم المستوى: <code>/livequiz 3</code>"
    if lv < 1 or lv > C.levels_count():
        return False, "المستوى لازم يكون من ١ لـ %d." % C.levels_count()
    qs = _live_pick(lv)
    if len(qs) < 2:
        return False, "مفيش أسئلة كفاية في المحتوى للمستوى ده."
    live_quiz_save({"on": 1, "lv": lv, "qs": qs, "ans": {},
                    "st": now().strftime("%Y-%m-%d %H:%M:%S")})
    return True, "🎬 بدأت مسابقة الفصل — مستوى %d · %d أسئلة." % (lv, len(qs))


def live_quiz_answer(uid, qno, letter):
    """طالب بيجاوب سؤال في المسابقة: (ok, نص)."""
    uid = int(uid)
    d = live_quiz_state()
    if not d or not d.get("on"):
        return False, "مفيش مسابقة شغالة دلوقتي."
    try:
        n = int(str(qno).strip())
    except (TypeError, ValueError):
        return False, "اكتب رقم السؤال والحرف: <code>/answer 1 B</code>"
    qs = d.get("qs") or []
    if n < 1 or n > len(qs):
        return False, "مفيش سؤال رقم %d (المسابقة فيها %d سؤال)." % (n, len(qs))
    pick = str(letter or "").strip().upper()[:1]
    idx = "ABCD".find(pick)
    if idx < 0:
        return False, "اختار حرف من A لـ D: <code>/answer %d B</code>" % n
    q = qs[n - 1]
    opts = q.get("o") or []
    if idx >= len(opts):
        return False, "السؤال ده فيه %d اختيارات بس." % len(opts)
    mine = d.setdefault("ans", {}).setdefault(str(uid), {})
    if str(n) in mine:
        return False, "جاوبت السؤال %d خلاص — استنى اللي بعده." % n
    mine[str(n)] = pick
    live_quiz_save(d)
    right = (idx == int(q.get("a") or 0))
    if right:
        award(uid, LIVE_XP, "liveq", "%d:%s" % (n, pick))
        head = "✅ <b>صح</b> — سؤال %d" % n
    else:
        head = "❌ <b>غلط</b> — سؤال %d" % n
    lines = [head]
    if q.get("w"):
        lines.append("<i>%s</i>" % str(q["w"])[:220])
    lines.append("كسبت <b>%d XP</b>." % LIVE_XP if right else "السؤال الجاي جاهز.")
    return True, "\n".join(lines)


def live_quiz_board(d=None):
    d = live_quiz_state() if d is None else d
    if not d:
        return []
    ans = d.get("ans") or {}
    qs = d.get("qs") or []
    rows = []
    for key_uid, picks in ans.items():
        try:
            uid = int(key_uid)
        except (TypeError, ValueError):
            continue
        right = 0
        for n_s, pick in (picks or {}).items():
            try:
                q = qs[int(n_s) - 1]
            except (IndexError, ValueError):
                continue
            if "ABCD".find(str(pick)[:1].upper()) == int(q.get("a") or 0):
                right += 1
        st = db.get_student(uid) or {}
        rows.append({"uid": uid, "name": str(st.get("full_name") or "طالب"),
                     "right": right, "done": len(picks or {})})
    rows.sort(key=lambda r: (-r["right"], -r["done"], r["name"]))
    return rows


def live_quiz_text(uid=None):
    d = live_quiz_state()
    lines = ["🎬 <b>مسابقة الفصل الحيّة</b>", ""]
    if not d or not d.get("on"):
        lines.append("مفيش مسابقة شغالة.")
        lines.append("")
        lines.append("المشرف يبدأها: <code>/livequiz 3</code>")
        if d and d.get("last"):
            lines.append("")
            lines.append("آخر مسابقة — النتايج:")
            for i, r in enumerate(d["last"][:5], 1):
                lines.append("%d. <b>%s</b> — %d صح" % (i, esc(str(r.get("name"))), int(r["right"])))
        return "\n".join(lines)
    qs = d.get("qs") or []
    board = live_quiz_board(d)
    owner = bool(uid) and is_owner(uid)
    lines.append("مستوى <b>%d</b> · <b>%d</b> سؤال · مشاركين: <b>%d</b>"
                 % (int(d.get("lv") or 1), len(qs), len(board)))
    lines.append("")
    if owner:
        for i, q in enumerate(qs, 1):
            lines.append("<b>%d)</b> %s" % (i, esc(str(q.get("q"))[:200])))
            for j, o in enumerate(q.get("o") or []):
                mark = " ✅" if j == int(q.get("a") or 0) else ""
                lines.append("   %s) %s%s" % ("ABCD"[j], esc(str(o)[:80]), mark))
        lines.append("")
    else:
        for i in range(1, len(qs) + 1):
            mine = ((d.get("ans") or {}).get(str(uid)) or {}).get(str(i))
            lines.append("سؤال %d — %s" % (i, ("جاوبت: %s" % mine) if mine else "لسه"))
        lines.append("")
        lines.append("جاوب كده: <code>/answer 1 B</code>")
    if board:
        lines.append("🏅 <b>الترتيب</b>")
        for i, r in enumerate(board[:6], 1):
            lines.append("%d. <b>%s</b> — %d صح من %d" % (i, esc(str(r["name"])),
                                                          int(r["right"]), int(r["done"])))
    if owner:
        lines.append("")
        lines.append("اقفلها: <code>/livequiz end</code>")
    return "\n".join(lines)


def live_quiz_end():
    d = live_quiz_state()
    if not d or not d.get("on"):
        return "مفيش مسابقة شغالة."
    board = live_quiz_board(d)
    live_quiz_save({"on": 0, "lv": d.get("lv"), "last": board})
    lines = ["🏁 <b>خلصت المسابقة</b> — مستوى %s" % d.get("lv"), ""]
    if not board:
        lines.append("محدش جاوب.")
        return "\n".join(lines)
    for i, r in enumerate(board[:8], 1):
        lines.append("%d. <b>%s</b> — %d صح من %d" % (i, esc(str(r["name"])),
                                                      int(r["right"]), int(r["done"])))
    top = board[0]
    lines.append("")
    lines.append("🥇 الأول: <b>%s</b> بـ%d إجابة صح." % (esc(str(top["name"])), int(top["right"])))
    return "\n".join(lines)


def mock_timeout_scan():
    """الامتحانات اللي عدّى وقتها ولسه مفتوحة — بترجّع [(uid, نص, كيبورد)]."""
    out = []
    for row in _all("SELECT * FROM px_mock WHERE state='live'"):
        if _parse_ts(row["deadline"]) > now():
            continue
        text, kb = mock_finish(int(row["user_id"]), row)
        out.append((int(row["user_id"]), text, kb))
    return out


# ------------------------------------------------------------------ بطاقات مراجعة (تكرار متباعد)
SRS_SEED_N = 12


def srs_seed(uid, n=SRS_SEED_N):
    uid = int(uid)
    have = {(_r["level"], _r["qidx"]) for _r in _all(
        "SELECT level,qidx FROM px_srs WHERE user_id=?", (uid,))}
    picks = []
    for lv, qidx in db.wrong_answers(uid, 40):
        if (lv, qidx) not in have and q_of(lv, qidx):
            picks.append((lv, qidx))
        if len(picks) >= n:
            break
    if len(picks) < n:
        pool = [p for p in mcq_pool(reached_level(uid)) if p not in have and p not in picks]
        rnd = random.Random(f"srs:{uid}:{today().isoformat()}")
        rnd.shuffle(pool)
        picks.extend(pool[: n - len(picks)])
    for lv, qidx in picks:
        _exec(
            "INSERT OR IGNORE INTO px_srs(user_id,level,qidx,ease,interval_days,reps,lapses,due) "
            "VALUES(?,?,?,2.5,0,0,0,?)",
            (uid, int(lv), int(qidx), today().isoformat()),
        )
    return len(picks)


def srs_due(uid):
    return _all(
        "SELECT * FROM px_srs WHERE user_id=? AND due<=? ORDER BY due, level, qidx",
        (int(uid), today().isoformat()),
    )


def srs_count(uid) -> int:
    row = _one(
        "SELECT COUNT(*) n FROM px_srs WHERE user_id=? AND due<=?",
        (int(uid), today().isoformat()),
    )
    return int(row["n"]) if row else 0


def srs_card(uid):
    uid = int(uid)
    due = srs_due(uid)
    if not due:
        if srs_count(uid) == 0:
            added = srs_seed(uid)
            due = srs_due(uid)
            if due:
                return _srs_view(uid, due[0], note=f"🗂 جهزتلك {added} بطاقة من الأسئلة اللي محتاجة تثبيت.")
        if not due:
            return _srs_empty(uid)
    return _srs_view(uid, due[0])


def _srs_empty(uid):
    nxt = _one(
        "SELECT MIN(due) d FROM px_srs WHERE user_id=? AND due>?",
        (int(uid), today().isoformat()),
    )
    when = nxt["d"] if nxt and nxt.get("d") else ""
    text = (
        "🃏 <b>بطاقات المراجعة</b>\n\n"
        "مفيش بطاقات مستحقة النهارده ✅\n"
        + (f"أقرب مراجعة: <b>{esc(when)}</b>\n" if when else "")
        + "\n<i>بطاقات المراجعة بتظهر لوحدها على فترات — كل ما تجاوب صح، الفترة تطول.</i>"
    )
    kb = InlineKeyboardMarkup(
        [
            [InlineKeyboardButton("➕ هات بطاقات جديدة", callback_data="px:srsnew")],
            [InlineKeyboardButton("📅 خطة المراجعة", callback_data="px:rvplan")],
            [InlineKeyboardButton("🏠 الرئيسية", callback_data="home")],
        ]
    )
    return text, kb


def _srs_view(uid, row, note=""):
    q = q_of(row["level"], row["qidx"])
    if not q:
        _exec("DELETE FROM px_srs WHERE user_id=? AND level=? AND qidx=?",
              (int(uid), row["level"], row["qidx"]))
        return srs_card(uid)
    due_n = srs_count(uid)
    lines = []
    if note:
        lines.append(note)
        lines.append("")
    lines += [
        "🃏 <b>بطاقة مراجعة</b>",
        f"<i>مستوى {row['level']} · مستحق النهارده: {due_n}</i>",
        "",
        esc(q["q"]),
    ]
    _hint = card_hint(uid, row["level"], row["qidx"])
    if _hint:
        lines.append("")
        lines.append("🔖 تلميحك: <i>%s</i>" % esc(clip(_hint, 120)))
    kb = []
    letters = ["أ", "ب", "ج", "د", "هـ"]
    for oi, opt in enumerate(q["options"][:5]):
        kb.append([InlineKeyboardButton(f"{letters[oi]}) {clip(opt, 38)}",
                                       callback_data=f"px:sa:{row['level']}:{row['qidx']}:{oi}")])
    kb.append([InlineKeyboardButton("⏭ بعدين", callback_data="px:srsskip"),
               InlineKeyboardButton("🏠 الرئيسية", callback_data="home")])
    return "\n".join(lines), InlineKeyboardMarkup(kb)


def srs_answer(uid, lv, qidx, opt):
    q = q_of(lv, qidx)
    if not q:
        return srs_card(uid)
    correct = int(q.get("answer", -1)) == int(opt)
    why = f"\n<i>{esc(q.get('why', ''))}</i>" if q.get("why") else ""
    head = "✅ صح — قيّم صعوبة البطاقة:" if correct else "❌ غلط — قيّم صعوبة البطاقة:"
    text = head + why + "\n\n" + esc(q["q"])
    kb = InlineKeyboardMarkup(
        [
            [
                InlineKeyboardButton("😰 صعب", callback_data=f"px:sg:{lv}:{qidx}:0"),
                InlineKeyboardButton("🙂 كويس", callback_data=f"px:sg:{lv}:{qidx}:1"),
                InlineKeyboardButton("😎 سهل", callback_data=f"px:sg:{lv}:{qidx}:2"),
            ],
            [InlineKeyboardButton("🔖 احفظ السؤال", callback_data=f"px:bm:{lv}:{qidx}")],
        ]
    )
    note_event(uid, "srs_answer", f"{'ok' if correct else 'no'}")
    return text, kb


def srs_grade(uid, lv, qidx, grade):
    """SM-2 مبسط: 0 صعب / 1 كويس / 2 سهل."""
    uid = int(uid)
    row = _one("SELECT * FROM px_srs WHERE user_id=? AND level=? AND qidx=?",
               (uid, int(lv), int(qidx)))
    if not row:
        return srs_card(uid)
    ease = float(row["ease"] or 2.5)
    interval = int(row["interval_days"] or 0)
    reps = int(row["reps"] or 0)
    lapses = int(row["lapses"] or 0)
    grade = int(grade)
    if grade == 0:
        ease = max(1.3, ease - 0.25)
        interval = 0
        lapses += 1
        due = today()
    else:
        if grade == 2:
            ease = min(3.2, ease + 0.1)
        factor = ease * (1.35 if grade == 2 else 1.0)
        interval = 1 if reps == 0 else max(1, int(round(interval * factor)))
        interval = min(interval, 120)
        due = today() + dt.timedelta(days=interval)
    _exec(
        "UPDATE px_srs SET ease=?, interval_days=?, reps=reps+1, lapses=?, due=?, last=? "
        "WHERE user_id=? AND level=? AND qidx=?",
        (ease, interval, lapses, due.isoformat(), today().isoformat(), uid, int(lv), int(qidx)),
    )
    award(uid, 2, "srs", f"g{grade}")
    note_event(uid, "srs_grade", f"g{grade}:{interval}d")
    if interval == 0:
        tail = "😰 تمام، هترجعلك النهارده تاني."
    else:
        tail = f"⏭ البطاقة دي هترجعلك بعد <b>{interval}</b> يوم."
    text, kb = srs_card(uid)
    return f"{tail}\n\n{text}", kb


# ------------------------------------------------------------------ تقرير الأسبوع
def week_stats(uid) -> dict:
    uid = int(uid)
    since = (today() - dt.timedelta(days=6)).isoformat()
    st = db.get_student(uid) or {}
    lessons = _one(
        "SELECT COUNT(*) n FROM lesson_progress WHERE user_id=? AND date(seen_at)>=?",
        (uid, since),
    )
    att = _one(
        "SELECT COUNT(*) n, COALESCE(SUM(correct),0) ok FROM attempts "
        "WHERE user_id=? AND date(created)>=?",
        (uid, since),
    )
    exams = _one(
        "SELECT COUNT(*) n, COALESCE(MAX(score*100.0/total),0) best FROM exam_results "
        "WHERE user_id=? AND date(created)>=?",
        (uid, since),
    )
    daily = _all(
        "SELECT day, answers, xp FROM px_daily WHERE user_id=? AND day>=? ORDER BY day",
        (uid, since),
    )
    daily_done = [d for d in daily if d.get("xp") is not None]
    return {
        "xp": league_points(uid),
        "lessons": int(lessons["n"] if lessons else 0),
        "answers": int(att["n"] if att else 0),
        "correct": int(att["ok"] if att else 0),
        "exams": int(exams["n"] if exams else 0),
        "best_exam": int(round(exams["best"])) if exams and exams.get("best") else 0,
        "daily_days": len(daily_done),
        "streak": int(st.get("streak") or 0),
        "best_streak": int(st.get("best_streak") or 0),
        "due": srs_count(uid),
        "league_rank": league_rank(uid),
    }


def week_text(uid) -> str:
    s = week_stats(uid)
    acc = int(round(100 * s["correct"] / s["answers"])) if s["answers"] else 0
    rank, nxt = rank_of(db.xp_of(uid))
    lines = [
        "📈 <b>تقرير آخر ٧ أيام</b>",
        "",
        f"⚡ نقاط الأسبوع: <b>{s['xp']}</b> · ترتيبك في البطولة: #{s['league_rank']}",
        f"📖 دروس جديدة: <b>{s['lessons']}</b>",
        f"🧠 إجابات: <b>{s['answers']}</b> · دقة: <b>{acc}%</b>",
        f"🎯 تحدي اليوم: <b>{s['daily_days']}/7</b> يوم",
        f"⏱ امتحانات محاكاة: <b>{s['exams']}</b>" + (f" · أفضل {s['best_exam']}%" if s["exams"] else ""),
        f"🔥 السلسلة: <b>{s['streak']}</b> يوم (أفضل {s['best_streak']})",
        f"🃏 بطاقات مستحقة: <b>{s['due']}</b>",
        f"🎯 هدفك الأسبوعي: {s['lessons']}/{week_goal(uid)} درس",
        f"🏅 رتبتك: {rank}" + (f" — فاضل {nxt - db.xp_of(uid)} XP للرتبة اللي بعدها" if nxt else ""),
    ]
    _cgl = card_goal_line(uid)
    if _cgl:
        lines.append(_cgl)
    _sl = sleep_trend(uid, 7)
    if _sl["logged"]:
        lines.append("😴 متوسط نومك: <b>%g</b> ساعة (%d ليلة مسجلة)"
                     % (_sl["avg"], _sl["logged"]))
    _off = offline_stats(uid, 7)
    if _off["total"]:
        lines.append("📚 برّه البوت: <b>%s</b> في <b>%d</b> جلسة" % (
            _mins_hm(_off["total"]), _off["count"]))
    _pend = pending_assignments(uid)
    _total_a = len(list_assignments())
    if _total_a:
        lines.append("📝 واجبات: <b>%d</b> معلق من <b>%d</b>" % (_pend, _total_a))
    lines.append("")
    if s["answers"] and acc < 60:
        lines.append("💡 نصيحة الأسبوع: ابدأ ببطاقات المراجعة قبل الاختبارات — دقتك هتطلع.")
    elif s["due"] > 15:
        lines.append("💡 نصيحة الأسبوع: عندك بطاقات كتير مستحقة — ٥ دقايق وهتخلصهم.")
    elif s["daily_days"] < 3:
        lines.append("💡 نصيحة الأسبوع: تحدي اليوم بياخد دقيقتين — حافظ على السلسلة.")
    else:
        lines.append("💡 نصيحة الأسبوع: جرّب امتحان محاكاة عشان تقيس استعدادك بجد.")
    return "\n".join(lines)


# ------------------------------------------------------------------ شهادات
def level_done(uid, lv) -> bool:
    data = C.level(int(lv))
    seen = db.lessons_seen(uid, int(lv))
    if len(seen) < len(data["lessons"]):
        return False
    n, ok = db.quiz_summary(uid, int(lv))
    need = max(1, round(len(data["quiz"]) * 0.7)) if data["quiz"] else 0
    return ok >= need


def course_done(uid) -> bool:
    return all(level_done(uid, lv) for lv in range(1, C.levels_count() + 1))


def cert_list(uid):
    rows = _all("SELECT kind, ref, code, created FROM px_certs WHERE user_id=? ORDER BY created DESC",
                (int(uid),))
    return rows


def _cert_kb(uid):
    rows = []
    for lv in range(1, C.levels_count() + 1):
        if level_done(uid, lv):
            rows.append([InlineKeyboardButton(f"📜 شهادة المستوى {lv}", callback_data=f"px:cert:lv:{lv}")])
    if course_done(uid):
        rows.append([InlineKeyboardButton("🏆 شهادة الكورس كامل", callback_data="px:cert:all")])
    rows.append([InlineKeyboardButton("🏠 الرئيسية", callback_data="home")])
    return InlineKeyboardMarkup(rows)


def cert_menu(uid):
    done = cert_list(uid)
    lines = ["📜 <b>شهاداتي</b>", ""]
    if done:
        for r in done:
            label = "الكورس كامل" if r["kind"] == "all" else f"المستوى {r['ref']}"
            lines.append(f"• {label} — {esc(r['code'])} ({str(r['created'])[:10]})")
        lines.append("")
    else:
        lines.append("لسه مفيش شهادات — خلّص مستوى (كل دروسه + اختباره) والشهادة تطلع.")
        lines.append("")
    lines.append("<i>اضغط على المستوى اللي خلّصته عشان تنزّل شهادتك PDF-صورة.</i>")
    return "\n".join(lines), _cert_kb(uid)


def _font(name, size):
    """خط بيغطي العربي والإنجليزي. DejaVu موجود في الريبو وفي سيرفرات لينكس."""
    from PIL import ImageFont

    for candidate in (ASSETS / name, Path("/usr/share/fonts/truetype/dejavu") / name):
        try:
            if candidate.exists():
                return ImageFont.truetype(str(candidate), size)
        except Exception:  # noqa: BLE001
            continue
    return ImageFont.load_default()


def _shape(text: str) -> str:
    """لو Pillow مش مبني بـ raqm، نشكّل العربي بإيدنا عشان يطلع متصل صح."""
    try:
        from PIL import features

        if features.check("raqm"):
            return text
    except Exception:  # noqa: BLE001
        pass
    try:
        import arabic_reshaper
        from bidi.algorithm import get_display

        return get_display(arabic_reshaper.reshape(str(text)))
    except Exception:  # noqa: BLE001
        return text


def make_cert_png(name, headline, body, date_str, code, path) -> bool:
    """يرسم شهادة PNG. بيرجّع False لو مكتبة الرسم مش موجودة."""
    try:
        from PIL import Image, ImageDraw
    except Exception:  # noqa: BLE001
        return False
    try:
        W, H = 1400, 990
        img = Image.new("RGB", (W, H), (252, 250, 245))
        d = ImageDraw.Draw(img)
        gold = (176, 138, 52)
        ink = (30, 34, 40)
        soft = (120, 118, 112)
        d.rectangle([0, 0, W, 14], fill=gold)
        d.rectangle([0, H - 14, W, H], fill=gold)
        d.rectangle([56, 56, W - 56, H - 56], outline=gold, width=4)
        d.rectangle([74, 74, W - 74, H - 74], outline=(214, 196, 152), width=1)

        f_title = _font("DejaVuSans-Bold.ttf", 52)
        f_head = _font("DejaVuSans.ttf", 36)
        f_name = _font("DejaVuSans-Bold.ttf", 78)
        f_body = _font("DejaVuSans.ttf", 34)
        f_small = _font("DejaVuSans.ttf", 24)

        def center(text, y, font, fill=ink):
            t = _shape(text)
            w = d.textlength(t, font=font)
            d.text(((W - w) / 2, y), t, font=font, fill=fill)

        center("شهادة إتمام", 130, f_title, gold)
        d.line([W / 2 - 120, 210, W / 2 + 120, 210], fill=gold, width=3)
        center(headline, 240, f_head)
        center(name, 320, f_name)
        center(body, 450, f_body)
        center(date_str, 530, f_body)
        center("بوت كوريو لمذاكرة جافاسكريبت", H - 190, f_small, soft)
        center("رمز الشهادة", H - 150, f_small, soft)
        center(code, H - 118, _font("DejaVuSans-Bold.ttf", 26), gold)
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        img.save(path, "PNG")
        return True
    except Exception:  # noqa: BLE001
        return False


def issue_cert(uid, kind, ref=""):
    """يرجّع (مسار الصورة أو None، كابشن)."""
    uid = int(uid)
    reg = db.get_registration(uid)
    name = (reg["name"] if reg else "طالب").strip() or "طالب"
    if kind == "all":
        if not course_done(uid):
            return {"image": None, "text": "شهادة الكورس محتاجة تخلص الـ17 مستوى (دروس + اختبار كل مستوى).", "caption": ""}
        headline = "لإتمام كورس JavaScript كامل (١٧ مستوى)"
        body = "أتممت جميع مستويات المنهج بنجاح"
        key = ("all", "0")
    else:
        lv = int(ref or 1)
        if not (1 <= lv <= C.levels_count()):
            return {"image": None, "text": "المستوى غير موجود.", "caption": ""}
        if not level_done(uid, lv):
            return {"image": None, "text": f"شهادة المستوى {lv} محتاجة تخلص دروسه وتنجح في اختباره الأول.", "caption": ""}
        headline = f"المستوى {lv} — {C.level_brief(lv)['title']}"
        body = "أتممت دروس المستوى ونجحت في اختباره"
        key = ("level", str(lv))
    row = _one("SELECT * FROM px_certs WHERE user_id=? AND kind=? AND ref=?", (uid, key[0], key[1]))
    if row:
        code = row["code"]
    else:
        code = "QR-%s-%s" % (key[1], "".join(random.choice("ABCDEFGHJKLMNPQRSTUVWXYZ23456789") for _ in range(5)))
        _exec(
            "INSERT INTO px_certs(user_id,kind,ref,code) VALUES(?,?,?,?)",
            (uid, key[0], key[1], code),
        )
        note_event(uid, "cert", f"{key[0]}:{key[1]}")
    date_str = "بتاريخ " + today().strftime("%Y/%m/%d")
    path = CERT_DIR / f"cert_{uid}_{key[0]}_{key[1]}.png"
    ok = make_cert_png(name, headline, body, date_str, code, path)
    caption = f"📜 شهادة {name} — {headline}\nرمز الشهادة: {code}"
    if ok:
        return {"image": str(path), "text": caption, "caption": caption}
    text = (
        "📜 <b>شهادة إتمام</b>\n\n"
        f"الاسم: <b>{esc(name)}</b>\n"
        f"{esc(headline)}\n"
        f"{esc(body)}\n"
        f"{esc(date_str)}\n"
        f"رمز الشهادة: <code>{esc(code)}</code>"
    )
    return {"image": None, "text": text, "caption": caption}


# ------------------------------------------------------------------ أرقامي في رسالة
def mystats_text(uid):
    uid = int(uid)
    st = db.get_student(uid) or {}
    xp = int(st.get("xp") or 0)
    rank, nxt = rank_of(xp)
    seen = db.lessons_seen_all(uid)
    total_lessons = sum(len(lv["lessons"]) for lv in C.index()["levels"])
    lessons = sum(seen.values())
    passed = 0
    for lv in C.index()["levels"]:
        _n, ok = db.quiz_summary(uid, lv["n"])
        if lv["quiz_count"] and ok >= max(1, round(lv["quiz_count"] * 0.7)):
            passed += 1
    due = srs_count(uid)
    daily = daily_row(uid, create=False)
    daily_line = "—"
    if daily:
        picked, answers = _daily_progress(daily)
        if daily.get("done"):
            daily_line = "خلصت ✅ %d XP" % int(daily.get("xp") or 0)
        else:
            daily_line = "%d/%d" % (len(answers), len(picked))
    left = days_left(uid)
    exam_line = "مش محدد (/exam 2026-12-31)" if left is None else (
        "النهارده!" if left == 0 else ("عدّى" if left < 0 else "فاضل %d يوم" % left))
    certs = _scalar("SELECT COUNT(*) FROM px_certs WHERE user_id=?", (uid,))
    fr = freeze_row(uid)
    lines = [
        "📊 <b>أرقامي</b>",
        "",
        f"⚡ XP: <b>{xp}</b> · {rank}" + (f" (فاضل {max(0, nxt - xp)})" if nxt else ""),
        f"🔥 سلسلة: <b>{int(st.get('streak') or 0)}</b> يوم · أفضل {int(st.get('best_streak') or 0)}",
        f"📖 دروس: <b>{lessons}</b>/{total_lessons} · 🧠 مستويات ناجحة: <b>{passed}</b>/{C.levels_count()}",
        f"🎯 تحدي اليوم: {daily_line}",
        f"🃏 بطاقات مستحقة: <b>{due}</b>",
        f"🧊 تجميد: {int(fr.get('freezes') or 0)}",
        f"📜 شهادات: <b>{certs}</b>",
        f"⏳ الامتحان: {exam_line}",
        f"🏁 نقاط الأسبوع: <b>{league_points(uid)}</b> · ترتيب #{league_rank(uid)}",
    ]
    return "\n".join(lines)

# ------------------------------------------------------------------ فاضل درس وتخلص
def almost_levels(uid, max_left=2):
    """مستويات فاضل فيها درس أو درسين وتخلص."""
    seen = db.lessons_seen_all(int(uid))
    out = []
    for lv in C.index()["levels"]:
        n = lv["n"]
        total = len(lv["lessons"])
        done = seen.get(n, 0)
        left = total - done
        if 0 < left <= max_left:
            out.append((n, left, lv["title"], total))
    return out


def almost_text(uid):
    rows = almost_levels(uid)
    lines = ["🏁 <b>قريب تخلص</b>", ""]
    if not rows:
        lines.append("مفيش مستوى قريب من الإكمال دلوقتي — كمّل اللي إنت فيه.")
        return "\n".join(lines)
    for n, left, title, total in rows:
        lines.append("• مستوى %d — %s · فاضل <b>%d</b> من %d درس" % (n, esc(clip(title, 22)), left, total))
    lines.append("")
    lines.append("<i>خلّصهم وتبقى مستوى كامل — وبعدها شهادة المستوى تفتح.</i>")
    return "\n".join(lines)


def almost_kb(uid):
    rows = almost_levels(uid)
    kb = []
    for n, left, title, total in rows:
        seen = db.lessons_seen(int(uid), n)
        nxt = 1
        for i in range(1, total + 1):
            if i not in seen:
                nxt = i
                break
        kb.append([InlineKeyboardButton("📖 كمّل مستوى %d (درس %d)" % (n, nxt),
                                       callback_data="ls:%d:%d:0" % (n, nxt))])
    kb.append([InlineKeyboardButton("📊 تقدمي", callback_data="progress"),
               InlineKeyboardButton("🏠 الرئيسية", callback_data="home")])
    return InlineKeyboardMarkup(kb)


def stalled_students(days=3, limit=8):
    """طلاب مسجلين ما فتحوش البوت من فترة (للمالك)."""
    since = (today() - dt.timedelta(days=days)).isoformat()
    rows = _all(
        "SELECT s.user_id, r.name, s.last_active FROM students s "
        "JOIN registrations r ON r.user_id=s.user_id "
        "WHERE COALESCE(s.last_active,'') < ? ORDER BY COALESCE(s.last_active,'') ASC LIMIT ?",
        (since, int(limit)),
    )
    return rows

# ------------------------------------------------------------------ تنبيهات الامتحان
EXAM_ALERTS = [7, 3, 1, 0]


def exam_alerts_pending():
    """[(uid, days, نص)] — تنبيه لكل عتبة مرة واحدة لكل تاريخ امتحان."""
    out = []
    for row in _all("SELECT user_id FROM registrations"):
        uid = int(row["user_id"])
        d = exam_date(uid)
        if not d:
            continue
        left = (d - today()).days
        if left not in EXAM_ALERTS:
            continue
        key = "examalert:%d:%s:%d" % (uid, d.isoformat(), left)
        if meta_get(key, ""):
            continue
        meta_set(key, "1")
        if left == 0:
            head = "⏳ <b>امتحانك النهارده!</b>"
            tail = "راجع أخطاءك وبطاقات المراجعة، وخد نفس عميق — إنت جاهز 💪"
        elif left == 1:
            head = "⏳ <b>امتحانك بكرة</b>"
            tail = "النهارده مراجعة خفيفة: أخطاء + بطاقات، ومتشغلش حاجة جديدة كتير."
        else:
            head = "⏳ <b>فاضل %d أيام على امتحانك</b>" % left
            tail = "خطتك موجودة في /exam — التزم بالدروس المتبقية."
        rem = remaining_lessons(uid)
        text = "%s\n\n%s\nفاضل %d درس من المنهج." % (head, tail, len(rem))
        if left <= 1:
            _kit = kit_items(uid)
            _kdone = len([it for it in _kit if it["done"]])
            text += "\n\n\U0001F392 شنطة الامتحان: <b>%d</b> من <b>%d</b> جاهز — <code>/examkit</code>" % (
                _kdone, len(_kit))
        out.append((uid, left, text))
    return out

# ------------------------------------------------------------------ بحث في المحتوى
SEARCH_INDEX = {"data": None}


def build_search_index():
    """فهرس نصي خفيف لكل الدروس (مرة واحدة، وبعدها في الذاكرة)."""
    if SEARCH_INDEX["data"] is not None:
        return SEARCH_INDEX["data"]
    rows = []
    for lv in C.index()["levels"]:
        n = lv["n"]
        try:
            data = C.level(n)
        except Exception:  # noqa: BLE001
            continue
        for lesson in data.get("lessons") or []:
            parts = [lesson.get("title") or ""]
            parts.extend(lesson.get("learn") or [])
            parts.extend(lesson.get("summary") or [])
            for b in lesson.get("blocks") or []:
                if b.get("t") == "say" and b.get("text"):
                    parts.append(b["text"])
                elif b.get("t") == "ex":
                    parts.extend(b.get("prompt") or [])
            text = " ".join(str(x) for x in parts)
            rows.append((n, lesson.get("n"), (lesson.get("title") or ""), text.lower()))
    SEARCH_INDEX["data"] = rows
    return rows


def search_content(query, limit=8):
    q = (query or "").strip().lower()
    if len(q) < 2:
        return []
    out = []
    for lv, ls, title, text in build_search_index():
        if q in text or q in (title or "").lower():
            out.append((lv, ls, title))
        if len(out) >= limit:
            break
    return out


def search_text(query):
    q = (query or "").strip()
    rows = search_content(q)
    lines = ["🔎 <b>بحث في الدروس</b>", ""]
    if not rows:
        lines.append("مفيش نتائج لـ «%s»." % esc(q))
        lines.append("جرّب كلمة أقصر أو بالإنجليزي (مثال: while، array).")
        return "\n".join(lines)
    for lv, ls, title in rows:
        lines.append("• مستوى %d · درس %d — %s" % (lv, ls, esc(clip(title, 40))))
    return "\n".join(lines)


def search_kb(query):
    rows = search_content(query)
    kb = [[InlineKeyboardButton("📖 %d.%d — %s" % (lv, ls, clip(title, 28)),
                               callback_data="ls:%d:%d:0" % (lv, ls))] for lv, ls, title in rows]
    kb.append([InlineKeyboardButton("🏠 الرئيسية", callback_data="home")])
    return InlineKeyboardMarkup(kb)


# ------------------------------------------------------------------ لوحة المالك كصورة
def owner_dashboard_png(path) -> bool:
    try:
        from PIL import Image, ImageDraw
    except Exception:  # noqa: BLE001
        return False
    try:
        t = today()
        d7 = (t - dt.timedelta(days=6)).isoformat()
        students = _scalar("SELECT COUNT(*) FROM students")
        regs = _scalar("SELECT COUNT(*) FROM registrations")
        dau = _scalar("SELECT COUNT(*) FROM students WHERE last_active=?", (t.isoformat(),))
        wau = _scalar("SELECT COUNT(*) FROM students WHERE last_active>=?", (d7,))
        new7 = _scalar("SELECT COUNT(*) FROM registrations WHERE date(created)>=?", (d7,))
        xp_week = _scalar("SELECT COALESCE(SUM(points),0) FROM px_league WHERE week=?", (week_key(),))
        answers = _scalar("SELECT COUNT(*) FROM attempts")
        correct = _scalar("SELECT COALESCE(SUM(correct),0) FROM attempts")
        acc = int(round(100 * correct / answers)) if answers else 0
        W, H = 1100, 760
        img = Image.new("RGB", (W, H), (16, 20, 28))
        d = ImageDraw.Draw(img)
        gold = (222, 184, 92)
        white = (240, 242, 248)
        dim = (150, 156, 168)

        def font(name, size):
            for cand in (ASSETS / name, Path("/usr/share/fonts/truetype/dejavu") / name):
                if cand.exists():
                    return _font_file(str(cand), size)
            return _font_file(str(ASSETS / "DejaVuSans.ttf"), size)

        f_title = font("DejaVuSans-Bold.ttf", 40)
        f_num = font("DejaVuSans-Bold.ttf", 54)
        f_mid = font("DejaVuSans.ttf", 28)
        f_small = font("DejaVuSans.ttf", 22)

        d.rectangle([0, 0, W, 10], fill=gold)
        title = "لوحة كوريو — %s" % t.isoformat()
        d.text((40, 30), title, font=f_title, fill=gold)
        cards = [
            ("طلاب", students), ("مسجلين", regs), ("جديد ٧ أيام", new7),
            ("نشطين النهارده", dau), ("نشطين الأسبوع", wau),
            ("نقاط الأسبوع", xp_week), ("دقة الإجابات", "%d%%" % acc),
        ]
        x, y = 40, 110
        for i, (label, value) in enumerate(cards):
            col = i % 4
            row = i // 4
            cx = 40 + col * 265
            cy = 110 + row * 150
            d.rounded_rectangle([cx, cy, cx + 245, cy + 130], 14, fill=(28, 34, 44))
            d.text((cx + 18, cy + 14), label, font=f_small, fill=dim)
            d.text((cx + 18, cy + 50), str(value), font=f_num, fill=white)
        y = 430
        d.text((40, y), "إنجاز المستويات (عدد الطلاب اللي خلّصوا كل مستوى):", font=f_mid, fill=dim)
        y += 45
        maxv = 1
        vals = []
        for lv in range(1, C.levels_count() + 1):
            total = len(C.level(lv)["lessons"])
            n = _scalar("SELECT COUNT(*) FROM (SELECT user_id FROM lesson_progress WHERE level=? "
                        "GROUP BY user_id HAVING COUNT(*)>=?)", (lv, total))
            vals.append((lv, n))
            maxv = max(maxv, n)
        bw = (W - 120) / max(1, len(vals))
        for i, (lv, n) in enumerate(vals):
            h = int(160 * n / maxv)
            x0 = 60 + i * bw
            d.rectangle([x0, 660 - h, x0 + bw * 0.6, 660], fill=gold if n else (40, 46, 58))
            d.text((x0, 668), str(lv), font=f_small, fill=dim)
            if n:
                d.text((x0, 640 - h), str(n), font=f_small, fill=white)
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        img.save(path, "PNG")
        return True
    except Exception as exc:  # noqa: BLE001
        log_soft("dashboard png failed: %s" % type(exc).__name__)
        return False

# ------------------------------------------------------------------ تحليل الضعف + تدريب مركّز
def weak_levels(uid, limit=3):
    rows = _all(
        "SELECT level, COUNT(*) n FROM quiz_answers WHERE user_id=? AND correct=0 "
        "GROUP BY level ORDER BY n DESC LIMIT ?",
        (int(uid), int(limit)),
    )
    return [(int(r["level"]), int(r["n"])) for r in rows]


def weak_text(uid):
    uid = int(uid)
    rows = weak_levels(uid, 3)
    lines = ["🧩 <b>تحليل أخطائك</b>", ""]
    if not rows:
        lines.append("مفيش أخطاء مسجلة 👏 — جرّب تحدي أو امتحان محاكاة عشان نحلل مستواك.")
        return "\n".join(lines)
    total = sum(n for _lv, n in rows)
    lines.append("أكتر مستويات بتغلط فيها:")
    for lv, n in rows:
        try:
            title = C.level_brief(lv).get("title", "")
        except Exception:  # noqa: BLE001
            title = ""
        lines.append("• مستوى %d — %s · <b>%d</b> غلطة" % (lv, esc(clip(title, 24)), n))
    lines.append("")
    lines.append("أضعف مستوى: <b>%d</b> — اضغط «درّبني» وهجيبلك ٥ أسئلة منه." % rows[0][0])
    lines.append("<i>إجمالي الغلطات في القائمة: %d</i>" % total)
    return "\n".join(lines)


def weak_kb(uid):
    rows = weak_levels(uid, 3)
    kb = []
    if rows:
        kb.append([InlineKeyboardButton("🎯 درّبني على مستوى %d" % rows[0][0], callback_data="px:drill")])
        for lv, n in rows[1:]:
            kb.append([InlineKeyboardButton("📖 مستوى %d (%d غلطة)" % (lv, n), callback_data="lv:%d" % lv)])
    kb.append([InlineKeyboardButton("🎯 راجع أخطائي", callback_data="review"),
               InlineKeyboardButton("🏠 الرئيسية", callback_data="home")])
    return InlineKeyboardMarkup(kb)


def drill_start(uid):
    """تدريب مركّز: ٥ أسئلة من أضعف مستوى."""
    uid = int(uid)
    rows = weak_levels(uid, 1)
    if not rows:
        return ("مفيش أخطاء مسجلة — جرّب تحدي أو امتحان الأول.", _home_kb())
    lv = rows[0][0]
    pool = [(l, i) for l, i in mcq_pool(lv) if l == lv]
    if not pool:
        return ("المستوى ده مفيهوش أسئلة اختيار من متعدد.", _home_kb())
    rnd = random.Random("drill:%d:%d" % (uid, time.time()))
    picked = [list(x) for x in rnd.sample(pool, min(5, len(pool)))]
    meta_set("drill:%d" % uid, json.dumps({"picked": picked, "answers": [], "lv": lv}))
    return drill_view(uid)


def _drill_row(uid):
    raw = meta_get("drill:%d" % int(uid), "")
    if not raw:
        return None
    try:
        return json.loads(raw)
    except ValueError:
        return None


def drill_view(uid):
    uid = int(uid)
    row = _drill_row(uid)
    if not row:
        return drill_start(uid)
    picked = row["picked"]
    answers = row["answers"]
    i = len(answers)
    if i >= len(picked):
        ok = sum(1 for a in answers if a)
        meta_set("drill:%d" % uid, "")
        award(uid, ok * 5, "drill", "%d/%d" % (ok, len(picked)))
        note_event(uid, "drill_done", "%d/%d" % (ok, len(picked)))
        text = (
            "🏁 <b>خلص التدريب</b>\n\n"
            "نتيجتك: <b>%d/%d</b> · كسبت %d XP\n\n"
            "%s" % (ok, len(picked), ok * 5,
                    "ممتاز! المستوى ده بقى أحسن." if ok >= 4 else "كرر التدريب شوية وهتلاقيه سهل.")
        )
        kb = InlineKeyboardMarkup(
            [[InlineKeyboardButton("🔁 درّبني تاني", callback_data="px:drill")],
             [InlineKeyboardButton("📊 أرقامي", callback_data="px:mystats"),
         InlineKeyboardButton("🏁 قريب تخلص", callback_data="px:almost"),
         InlineKeyboardButton("🧩 تحليل أخطائي", callback_data="px:weak"),
              InlineKeyboardButton("🏠 الرئيسية", callback_data="home")]]
        )
        return text, kb
    lv, qidx = picked[i]
    q = q_of(lv, qidx)
    if not q:
        answers.append(0)
        meta_set("drill:%d" % uid, json.dumps(row))
        return drill_view(uid)
    lines = [
        "🎯 <b>تدريب مركّز</b> — مستوى %d" % row.get("lv", lv),
        "سؤال %d/%d" % (i + 1, len(picked)),
        "",
        esc(q["q"]),
    ]
    letters = ["أ", "ب", "ج", "د", "هـ"]
    kb = []
    for oi, opt in enumerate(q["options"][:5]):
        kb.append([InlineKeyboardButton("%s) %s" % (letters[oi], clip(opt, 38)),
                                       callback_data="px:dr:%d" % oi)])
    kb.append([InlineKeyboardButton("🛑 وقّف التدريب", callback_data="px:weak")])
    return "\n".join(lines), InlineKeyboardMarkup(kb)


def drill_answer(uid, opt):
    uid = int(uid)
    row = _drill_row(uid)
    if not row:
        return drill_view(uid)
    picked = row["picked"]
    answers = row["answers"]
    i = len(answers)
    if i >= len(picked):
        return drill_view(uid)
    lv, qidx = picked[i]
    q = q_of(lv, qidx)
    correct = bool(q) and int(q.get("answer", -1)) == int(opt)
    answers.append(1 if correct else 0)
    meta_set("drill:%d" % uid, json.dumps(row))
    text, kb = drill_view(uid)
    head = "✅ صح\n\n" if correct else "❌ غلط — " + ("الصح: %s\n\n" % esc(clip(
        q["options"][int(q.get("answer", 0))], 40)) if q else "")
    return head + text, kb


# ------------------------------------------------------------------ ساعات الهدوء
def quiet_range(uid):
    raw = pref(uid, "global", "quiet", "23:00-08:00")
    if not raw or raw == "off":
        return None
    try:
        a, b = raw.split("-")
        return a.strip(), b.strip()
    except ValueError:
        return None


def in_quiet(uid, when=None) -> bool:
    rng = quiet_range(uid)
    if not rng:
        return False
    now_hm = (when or now()).strftime("%H:%M")
    start, end = rng
    if start <= end:
        return start <= now_hm < end
    return now_hm >= start or now_hm < end


def set_quiet(uid, value):
    set_pref(uid, "global", "quiet", value or "off")
    return quiet_range(uid)


def quiet_text(uid) -> str:
    rng = quiet_range(uid)
    if not rng:
        return ("🌙 <b>ساعات الهدوء</b>\n\nمقفولة — الإشعارات بتوصل في أي وقت.\n"
                "شغّلها: /quiet 23:00-08:00")
    return ("🌙 <b>ساعات الهدوء</b>\n\nمن <b>%s</b> لـ <b>%s</b> مفيش إشعارات (تذكيرات/تهاني/تقارير).\n"
            "الحالة دلوقتي: %s\n\nغيّرها: /quiet 22:30-07:00 · اقفلها: /quiet off"
            % (rng[0], rng[1], "🌙 هدوء" if in_quiet(uid) else "☀️ عادي"))

# ------------------------------------------------------------------ بطاقة إنجاز قابلة للمشاركة
EMOJI_RE = re.compile("[\U0001F000-\U0001FAFF\u2600-\u27BF\u2B00-\u2BFF\uFE0F\u2190-\u21FF]")


def _plain(text) -> str:
    """يشيل الإيموجي اللي الخط مش بيرسمه."""
    return EMOJI_RE.sub("", str(text or "")).strip()


def share_card(uid, path) -> bool:
    try:
        from PIL import Image, ImageDraw
    except Exception:  # noqa: BLE001
        return False
    try:
        uid = int(uid)
        st = db.get_student(uid) or {}
        reg = db.get_registration(uid)
        name = (reg["name"] if reg else "طالب") or "طالب"
        seen = db.lessons_seen_all(uid)
        levels = C.index()["levels"]
        total_lessons = sum(len(lv["lessons"]) for lv in levels)
        done_lessons = sum(seen.values())
        passed = 0
        for lv in levels:
            n, ok = db.quiz_summary(uid, lv["n"])
            if lv["quiz_count"] and ok >= max(1, round(lv["quiz_count"] * 0.7)):
                passed += 1
        pct = int(round(100 * (0.7 * done_lessons / max(1, total_lessons) + 0.3 * passed / max(1, C.levels_count()))))
        xp = int(st.get("xp") or 0)
        streak = int(st.get("streak") or 0)
        rank_name, nxt = rank_of(xp)
        W, H = 1000, 1000
        img = Image.new("RGB", (W, H), (16, 20, 28))
        d = ImageDraw.Draw(img)
        gold = (222, 184, 92)
        white = (240, 242, 248)
        dim = (150, 156, 168)

        def font(name, size):
            for cand in (ASSETS / name, Path("/usr/share/fonts/truetype/dejavu") / name):
                if cand.exists():
                    return _font_file(str(cand), size)
            return _font_file(str(ASSETS / "DejaVuSans.ttf"), size)

        f_title = font("DejaVuSans-Bold.ttf", 46)
        f_big = font("DejaVuSans-Bold.ttf", 88)
        f_mid = font("DejaVuSans.ttf", 32)
        f_small = font("DejaVuSans.ttf", 24)

        def center(text, y, f, fill=white):
            t = str(text)
            w = d.textlength(t, font=f)
            d.text(((W - w) / 2, y), t, font=f, fill=fill)

        d.rectangle([0, 0, W, 12], fill=gold)
        center("إنجازي في كوريو", 60, f_title, gold)
        center(name[:28], 130, f_mid, dim)
        center("%d%%" % pct, 190, f_big)
        center("من كورس JavaScript", 300, f_mid, dim)
        # شريط
        bx, by, bw, bh = 110, 360, W - 220, 26
        d.rounded_rectangle([bx, by, bx + bw, by + bh], 13, fill=(38, 44, 56))
        if pct:
            d.rounded_rectangle([bx, by, bx + int(bw * pct / 100), by + bh], 13, fill=gold)
        center("%d XP   |   سلسلة %d يوم   |   %d/%d درس   |   %d/%d مستوى" % (
            xp, streak, done_lessons, total_lessons, passed, C.levels_count()), 420, f_mid)
        center("الرتبة: %s" % _plain(rank_name), 480, f_mid, gold)
        if nxt:
            center("فاضل %d XP للرتبة اللي بعدها" % max(0, nxt - xp), 530, f_small, dim)
        # أعلى المستويات
        y = 600
        d.text((110, y), "أقوى مستوياتي:", font=f_mid, fill=dim)
        y += 52
        best = []
        for lv in levels:
            n = lv["n"]
            done = seen.get(n, 0)
            if not done:
                continue
            total = len(lv["lessons"])
            best.append((int(100 * done / max(1, total)), n, lv["title"], done, total))
        best.sort(reverse=True)
        for pct_l, n, title, done, total in best[:4]:
            d.text((110, y), _plain("%d. %s" % (n, title))[:34], font=f_small, fill=white)
            d.rounded_rectangle([620, y + 6, 860, y + 24], 9, fill=(38, 44, 56))
            if pct_l:
                d.rounded_rectangle([620, y + 6, 620 + int(240 * pct_l / 100), y + 24], 9, fill=gold)
            d.text((880, y), "%d%%" % pct_l, font=f_small, fill=dim)
            y += 44
        d.text((110, H - 60), "QUREO EXAM BOT — t.me/goo_qureo_bot", font=f_small, fill=dim)
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        img.save(path, "PNG")
        return True
    except Exception as exc:  # noqa: BLE001
        log_soft("share card failed: %s" % type(exc).__name__)
        return False


def _font_file(path, size):
    from PIL import ImageFont

    return ImageFont.truetype(path, size)


def log_soft(msg):
    try:
        print(msg, flush=True)
    except Exception:  # noqa: BLE001
        pass

# ------------------------------------------------------------------ وضع الامتحان
def exam_date(uid):
    raw = meta_get("exam:%d" % int(uid), "")
    try:
        return dt.date.fromisoformat(raw) if raw else None
    except ValueError:
        return None


def set_exam_date(uid, value):
    try:
        d = dt.date.fromisoformat(str(value).strip())
    except ValueError:
        return None
    meta_set("exam:%d" % int(uid), d.isoformat())
    note_event(uid, "exam_date", d.isoformat())
    return d


def days_left(uid):
    d = exam_date(uid)
    if not d:
        return None
    return (d - today()).days


def remaining_lessons(uid):
    seen = db.lessons_seen_all(uid)
    out = []
    for lv in C.index()["levels"]:
        n = lv["n"]
        total = len(lv["lessons"])
        done = seen.get(n, 0)
        if done >= total:
            continue
        lessons = C.level(n)["lessons"]
        for i in range(done + 1, total + 1):
            out.append((n, i, lessons[i - 1].get("title", "")))
    return out


def sprint_plan(uid, days=3):
    """خطة الأيام الجاية قبل الامتحان: كل يوم شوية دروس + مراجعة أخطاء."""
    left = days_left(uid)
    rem = remaining_lessons(uid)
    if not rem:
        return []
    horizon = max(1, min(days, left if left and left > 0 else days))
    per_day = max(1, -(-len(rem) // max(1, left if left and left > 0 else horizon)))
    out = []
    cursor = 0
    for d in range(horizon):
        chunk = rem[cursor:cursor + per_day]
        cursor += per_day
        out.append((d + 1, chunk))
    return out


def exam_text(uid):
    d = exam_date(uid)
    if not d:
        return (
            "⏳ <b>وضع الامتحان</b>\n\n"
            "حدّد تاريخ امتحانك وأنا أعملك خطة مكثفة بالأيام الباقية:\n"
            "<code>/exam 2026-12-31</code>"
        )
    left = days_left(uid)
    rem = remaining_lessons(uid)
    lines = [
        "⏳ <b>وضع الامتحان</b>",
        f"امتحانك: <b>{d.isoformat()}</b> — {('فاضل %d يوم' % left) if left > 0 else ('النهارده!' if left == 0 else 'عدّى')}",
        f"فاضل <b>{len(rem)}</b> درس من المنهج.",
    ]
    if left is not None and left <= 0:
        lines.append("")
        lines.append("💡 ركّز على «راجع أخطائي» و«بطاقات المراجعة» النهارده.")
        return "\n".join(lines)
    plan = sprint_plan(uid, 3)
    if plan:
        lines.append("")
        lines.append("🗓 <b>خطة الأيام الجاية:</b>")
        for day, chunk in plan:
            if not chunk:
                continue
            head = ", ".join("م%d درس %d" % (lv, ls) for lv, ls, _t in chunk[:3])
            more = " +%d" % (len(chunk) - 3) if len(chunk) > 3 else ""
            lines.append(f"• اليوم {day}: {head}{more}")
    lines.append("")
    lines.append("كل يوم كمان: تحدي اليوم + ١٠ بطاقات مراجعة.")
    lines.append("غيّر التاريخ: /exam 2026-12-31")
    return "\n".join(lines)


def exam_kb(uid):
    rows = []
    if remaining_lessons(uid):
        rows.append([InlineKeyboardButton("📖 كمّل من حيث وقفت", callback_data="resume")])
    rows.append([InlineKeyboardButton("🗓 خطة المراجعة", callback_data="px:examplan")])
    rows.append([InlineKeyboardButton("🎯 راجع أخطائي", callback_data="review"),
                 InlineKeyboardButton("🃏 بطاقات", callback_data="px:srs")])
    rows.append([InlineKeyboardButton("🏠 الرئيسية", callback_data="home")])
    return InlineKeyboardMarkup(rows)


# ------------------------------------------------------------------ خطة المراجعة للامتحان
EXAMPLAN_PREFIX = "examplan:%d"


def _misses_by_level(uid):
    """عدد الأخطاء غير المتقنة لكل مستوى."""
    out = {}
    try:
        with db.connection() as c:
            rows = c.execute(
                "SELECT level, COUNT(*) n, COALESCE(SUM(hits),0) h FROM mistakes "
                "WHERE user_id=? AND mastered=0 GROUP BY level", (int(uid),)).fetchall()
        for r in rows:
            out[int(r["level"])] = (int(r["n"]), int(r["h"]))
    except Exception:  # noqa: BLE001
        return {}
    return out


def exam_weak_levels(uid, limit=8):
    """المستويات اللي محتاجة مراجعة قبل الامتحان: الأقل دقة الأول."""
    misses = _misses_by_level(uid)
    rows = []
    for lv in C.index()["levels"]:
        n = int(lv["n"])
        qn, ok = db.quiz_summary(uid, n)
        acc = (ok / qn) if qn else None
        m = misses.get(n, (0, 0))[0]
        if qn < 3 and m == 0:
            continue
        if acc is not None and acc >= 0.85 and m == 0:
            continue
        rows.append({"lv": n, "acc": acc, "misses": m})
    rows.sort(key=lambda r: ((r["acc"] if r["acc"] is not None else 1.0), -r["misses"]))
    return rows[:limit]


def exam_plan_build(uid):
    """خطة أيام من النهارده للامتحان: كل يوم مراجعة مستوى ضعيف + شوية دروس جديدة."""
    left = days_left(uid)
    horizon = max(1, min(30, left)) if left and left > 0 else 7
    rem = remaining_lessons(uid)
    per_day = max(1, -(-len(rem) // horizon)) if rem else 0
    weak = exam_weak_levels(uid, limit=horizon)
    start = today()
    days = []
    cursor = 0
    for i in range(horizon):
        d = start + dt.timedelta(days=i)
        items = []
        if i < len(weak):
            w = weak[i]
            if w["acc"] is not None:
                task = "راجع مستوى %d — دقتك %d%%" % (w["lv"], int(round(w["acc"] * 100)))
            else:
                task = "راجع مستوى %d — عندك %d غلطة" % (w["lv"], w["misses"])
            items.append({"k": "review", "lv": w["lv"], "t": task})
        if rem and per_day:
            chunk = rem[cursor:cursor + per_day]
            cursor += per_day
            if chunk:
                a, b = chunk[0], chunk[-1]
                if len(chunk) == 1:
                    task = "درس جديد: م%d درس %d" % (a[0], a[1])
                else:
                    task = "دروس جديدة: م%d درس %d → م%d درس %d" % (a[0], a[1], b[0], b[1])
                items.append({"k": "lessons", "t": task})
        if not items:
            items.append({"k": "drill", "t": "مراجعة سريعة: بطاقات + راجع أخطائي"})
        days.append({"d": d.isoformat(), "items": items})
    ex = exam_date(uid)
    return {"exam": (ex.isoformat() if ex else ""), "built": today().isoformat(),
            "horizon": horizon, "days": days, "done": []}


def exam_plan(uid, rebuild=False):
    """الخطة المحفوظة — بتتبني تاني لو الامتحان اتغيّر أو الخطة بقت قديمة."""
    key = EXAMPLAN_PREFIX % int(uid)
    ex = exam_date(uid)
    exs = ex.isoformat() if ex else ""
    plan = None
    try:
        raw = meta_get(key, "")
        plan = json.loads(raw) if raw else None
    except (TypeError, ValueError):
        plan = None
    if not isinstance(plan, dict):
        plan = None
    stale = (plan is None or rebuild or plan.get("exam", "") != exs
             or plan.get("built") != today().isoformat())
    if stale:
        done = list((plan or {}).get("done") or [])
        plan = exam_plan_build(uid)
        plan["done"] = done
        meta_set(key, json.dumps(plan, ensure_ascii=False))
    return plan


def examplan_progress(uid):
    plan = exam_plan(uid)
    days = plan.get("days") or []
    done = set(plan.get("done") or [])
    pct = int(round(100.0 * len(done) / len(days))) if days else 0
    return len(done), len(days), pct


def examplan_done(uid):
    """تعليم مهام النهارده في خطة المراجعة كإنها خلصت."""
    plan = exam_plan(uid)
    today_s = today().isoformat()
    dates = [d.get("d") for d in (plan.get("days") or [])]
    if today_s not in dates:
        return "النهارده مش داخل في الخطة — <code>/examplan new</code> يبنيها من جديد."
    done = list(plan.get("done") or [])
    if today_s in done:
        return "✅ النهارده متسجل خلاص في خطة المراجعة."
    done.append(today_s)
    plan["done"] = done
    meta_set(EXAMPLAN_PREFIX % int(uid), json.dumps(plan, ensure_ascii=False))
    return examplan_text(uid)


def examplan_text(uid):
    plan = exam_plan(uid)
    days = plan.get("days") or []
    done = set(plan.get("done") or [])
    left = days_left(uid)
    lines = ["🗓 <b>خطة المراجعة للامتحان</b>", ""]
    if left is None:
        lines.append("مفيش تاريخ امتحان متسجل — الخطة معمولة على ٧ أيام.")
        lines.append("سجّل تاريخه: <code>/exam 2027-01-05</code>")
    elif left > 0:
        lines.append("امتحانك بعد <b>%d</b> يوم — الخطة على %d يوم." % (left, len(days)))
    elif left == 0:
        lines.append("امتحانك <b>النهارده</b> — راجع اللي تحت بسرعة.")
    else:
        lines.append("امتحانك عدّى — <code>/examplan new</code> يعمل خطة جديدة.")
    d_count, t_count, pct = examplan_progress(uid)
    lines.append("خلّصت <b>%d</b> من <b>%d</b> يوم (%d%%)." % (d_count, t_count, pct))
    today_s = today().isoformat()
    idx_today = next((i for i, d in enumerate(days) if d.get("d") == today_s), None)
    if idx_today is not None:
        order = [idx_today] + list(range(idx_today + 1, min(idx_today + 3, len(days))))
    else:
        order = list(range(0, min(3, len(days))))
    names = ["النهارده", "بكرة", "بعد بكرة"]
    for rank, j in enumerate(order):
        d = days[j]
        try:
            dd = dt.date.fromisoformat(d.get("d") or "")
        except ValueError:
            continue
        mark = "✅ " if d.get("d") in done else ""
        label = names[rank] if rank < len(names) else ""
        lines.append("")
        lines.append("%s<b>%s</b> — %s %d/%d" % (
            mark, label, WEEKDAYS_AR[dd.weekday()], dd.day, dd.month))
        for k, item in enumerate(d.get("items") or [], 1):
            lines.append("  %d. %s" % (k, esc(item.get("t") or "")))
    rest = len(days) - len(order)
    if rest > 0:
        lines.append("")
        lines.append("… وفاضل <b>%d</b> يوم في الخطة." % rest)
    lines.append("")
    lines.append("✅ خلّصت مهام النهارده: <code>/examplan done</code>")
    lines.append("🔄 خطة جديدة: <code>/examplan new</code>")
    return "\n".join(lines)


def examplan_kb():
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("✅ خلّصت النهارده", callback_data="px:examplan:done"),
         InlineKeyboardButton("🔄 خطة جديدة", callback_data="px:examplan:new")],
        [InlineKeyboardButton("🏠 الرئيسية", callback_data="home")],
    ])

# ------------------------------------------------------------------ الإحالات
BOT_USERNAME = os.getenv("BOT_USERNAME", "goo_qureo_bot")
REF_INVITER_XP = 50
REF_INVITED_XP = 20


def ref_code(uid) -> str:
    return format(int(uid), "x")


def invite_link(uid) -> str:
    return "https://t.me/%s?start=ref_%s" % (BOT_USERNAME, ref_code(uid))


def invite_count(uid) -> int:
    row = _one("SELECT COUNT(*) n FROM px_ref WHERE inviter=?", (int(uid),))
    return int(row["n"]) if row else 0


def invite_text(uid) -> str:
    n = invite_count(uid)
    link = invite_link(uid)
    return (
        "🎁 <b>ادعُ صاحبك</b>\n\n"
        f"لينكك: <code>{esc(link)}</code>\n\n"
        f"دخلوا بيه: <b>{n}</b> صاحب\n"
        f"كل صاحب يسجل بيه: +{REF_INVITER_XP} XP ليك و +{REF_INVITED_XP} XP ليه.\n\n"
        "<i>ابعت اللينك لصحابك اللي بيذاكروا JavaScript.</i>"
    )


def invite_kb(uid):
    link = invite_link(uid)
    share = "https://t.me/share/url?url=%s&text=%s" % (
        link.replace("&", "%26"), "%D8%A7%D8%AF%D8%AE%D9%84%20%D8%B0%D8%A7%D9%83%D8%B1%20%D9%85%D8%B9%D8%A7%D9%8A")
    return InlineKeyboardMarkup(
        [
            [InlineKeyboardButton("📤 شارك اللينك", url=share)],
            [InlineKeyboardButton("🏠 الرئيسية", callback_data="home")],
        ]
    )


def set_pending_ref(uid, code):
    if not code:
        return
    meta_set("ref:%d" % int(uid), str(code)[:16])


def register_referral(new_uid, code) -> bool:
    """يسجل إحالة لو الكود لطالب موجود ومختلف عن الجديد."""
    try:
        inviter = int(str(code), 16)
    except (TypeError, ValueError):
        return False
    new_uid = int(new_uid)
    if inviter == new_uid or not db.get_registration(inviter):
        return False
    if _one("SELECT 1 FROM px_ref WHERE invited=?", (new_uid,)):
        return False
    _exec("INSERT OR IGNORE INTO px_ref(inviter,invited) VALUES(?,?)", (inviter, new_uid))
    award(inviter, REF_INVITER_XP, "ref_inviter", str(new_uid))
    award(new_uid, REF_INVITED_XP, "ref_invited", str(inviter))
    note_event(inviter, "ref_new", str(new_uid))
    return True


def settle_pending_ref(uid) -> bool:
    """لو الطالب جه بلينك دعوة وسجل بعدها — نسجل الإحالة."""
    key = "ref:%d" % int(uid)
    code = meta_get(key, "")
    if not code or not db.get_registration(uid):
        return False
    ok = register_referral(uid, code)
    meta_set(key, "")
    return ok


# ------------------------------------------------------------------ الهدف الأسبوعي
def week_goal(uid) -> int:
    try:
        return int(pref(uid, "global", "week_goal", 3) or 3)
    except (TypeError, ValueError):
        return 3


def set_week_goal(uid, n):
    n = max(1, min(30, int(n)))
    set_pref(uid, "global", "week_goal", n)
    return n


def week_lessons(uid) -> int:
    row = _one(
        "SELECT COUNT(*) n FROM lesson_progress WHERE user_id=? AND date(seen_at)>=?",
        (int(uid), (today() - dt.timedelta(days=6)).isoformat()),
    )
    return int(row["n"]) if row else 0


def goal_text(uid) -> str:
    goal = week_goal(uid)
    done = week_lessons(uid)
    pct = int(round(100 * min(done, goal) / goal)) if goal else 0
    lines = [
        "🎯 <b>هدفك الأسبوعي</b>",
        f"<code>{bar(pct)}</code> {done}/{goal} درس",
    ]
    if done >= goal:
        lines.append("🏆 خلصت هدفك! زوّد الهدف أو خد راحة — إنت تمام.")
    else:
        lines.append(f"فاضل <b>{goal - done}</b> درس وتكون خلصت هدف الأسبوع.")
    lines.append("")
    lines.append("غيّر الهدف: /goal 5")
    return "\n".join(lines)


# ------------------------------------------------------------------ تحدي الكود
def code_questions(upto=None):
    upto = min(int(upto or C.levels_count()), C.levels_count())
    out = []
    for n in range(1, upto + 1):
        try:
            quiz = C.level(n).get("quiz") or []
        except Exception:  # noqa: BLE001
            continue
        for i, q in enumerate(quiz):
            if q.get("t") == "code" and q.get("answer"):
                out.append((n, i))
    return out


def code_challenge(uid):
    """يعرض سؤال كود ويحفظ إن الطالب في وضع إجابة."""
    uid = int(uid)
    hidden = hidden_levels(uid)
    pool = [(lv, qi) for lv, qi in code_questions(reached_level(uid) + 1) if lv not in hidden]
    if not pool:
        pool = code_questions()
    if not pool:
        return "مفيش أسئلة كود متاحة.", _home_kb()
    rnd = random.Random("code:%d:%s" % (uid, today().isoformat()))
    lv, qi = rnd.choice(pool)
    q = C.level(lv)["quiz"][qi]
    meta_set("code:%d" % uid, json.dumps({"lv": lv, "q": qi}))
    text = (
        "⌨️ <b>تحدي الكود</b>\n\n"
        f"<i>مستوى {lv}</i>\n\n{esc(q.get('q', ''))}\n\n"
        "ابعت كودك في رسالة واحدة (نص عادي) وأنا هقارنه بالحل وأقولك أول اختلاف."
    )
    if q.get("hint"):
        text += f"\n\n💡 <i>{esc(q['hint'])}</i>"
    return text, InlineKeyboardMarkup(
        [[InlineKeyboardButton("🙈 هات سؤال تاني", callback_data="px:code")],
         [InlineKeyboardButton("🏠 الرئيسية", callback_data="home")]]
    )


def pending_code(uid):
    raw = meta_get("code:%d" % int(uid), "")
    if not raw:
        return None
    try:
        return json.loads(raw)
    except ValueError:
        return None


def submit_code(uid, text):
    """يقارن كود الطالب بالحل. يرجّع (نص، كيبورد) أو None لو مفيش سؤال مفتوح."""
    uid = int(uid)
    task = pending_code(uid)
    if not task:
        return None
    import codecheck

    q = C.level(task["lv"])["quiz"][task["q"]]
    res = codecheck.compare(text, q.get("answer") or [])
    meta_set("code:%d" % uid, "")
    lines = []
    if res["ok"]:
        xp = award(uid, 20, "code_ok", "lv%s" % task["lv"])
        lines.append("✅ <b>مطابق تمامًا!</b> كسبت %d XP." % xp)
    else:
        lines.append("❌ <b>مش مطابق للحل بعد.</b> (تشابه %d%%)" % res.get("score", 0))
        if res.get("want"):
            lines.append(f"متوقع: <code>{esc(res['want'])}</code>")
        if res.get("got"):
            lines.append(f"انت كتبت: <code>{esc(res['got'])}</code>")
        for n in (res.get("notes") or [])[:3]:
            lines.append("• " + esc(n))
        lines.append("")
        lines.append("عدّل وحاول تاني — أو اطلب سؤال تاني.")
    note_event(uid, "code_submit", "ok" if res["ok"] else "no")
    kb = InlineKeyboardMarkup(
        [[InlineKeyboardButton("⌨️ سؤال تاني", callback_data="px:code")],
         [InlineKeyboardButton("🏠 الرئيسية", callback_data="home")]]
    )
    return "\n".join(lines), kb

# ------------------------------------------------------------------ روابطي
def links_text() -> str:
    """كل الروابط من links.py — مصدر واحد، مفيش لينكات مكتوبة هنا."""
    return "<b>%s</b>\n\nكل حساباتي في مكان واحد — اضغط على أي زر:" % L.OWNER_LABEL


def links_kb():
    rows = [[InlineKeyboardButton(label, url=url)] for label, url in L.all_links()]
    rows.append([InlineKeyboardButton("🏠 الرئيسية", callback_data="home")])
    return InlineKeyboardMarkup(rows)


# ------------------------------------------------------------------ تخصيص لكل مستوى
DIFFS = [("easy", "🟢 سهل"), ("normal", "🟡 عادي"), ("hard", "🔴 تحدي")]
GOALS = [1, 2, 3, 5]


def prefs(uid) -> dict:
    """{scope: {key: value}} لكل تفضيلات الطالب."""
    out = {}
    for row in _all("SELECT scope,key,value FROM px_prefs WHERE user_id=?", (int(uid),)):
        out.setdefault(row["scope"], {})[row["key"]] = row["value"]
    return out


def pref(uid, scope, key, default=None):
    row = _one("SELECT value FROM px_prefs WHERE user_id=? AND scope=? AND key=?",
               (int(uid), str(scope), str(key)))
    return row["value"] if row else default


def set_pref(uid, scope, key, value):
    _exec(
        "INSERT INTO px_prefs(user_id,scope,key,value) VALUES(?,?,?,?) "
        "ON CONFLICT(user_id,scope,key) DO UPDATE SET value=excluded.value",
        (int(uid), str(scope), str(key), str(value)),
    )
    _HOME_CACHE.pop(int(uid), None)
    note_event(uid, "pref", "%s:%s=%s" % (scope, key, value))


def hidden_levels(uid) -> set:
    return {int(r["scope"].split(":")[1]) for r in _all(
        "SELECT scope FROM px_prefs WHERE user_id=? AND key='hidden' AND value='1'", (int(uid),))
        if r["scope"].startswith("lv:")}


def pinned_levels(uid) -> list:
    out = []
    for r in _all("SELECT scope FROM px_prefs WHERE user_id=? AND key='pinned' AND value='1'",
                  (int(uid),)):
        if r["scope"].startswith("lv:"):
            try:
                out.append(int(r["scope"].split(":")[1]))
            except ValueError:
                continue
    return out


def level_goal(uid, lv) -> int:
    try:
        return int(pref(uid, "lv:%d" % int(lv), "goal", 2) or 2)
    except (TypeError, ValueError):
        return 2


def level_diff(uid, lv) -> str:
    return pref(uid, "lv:%d" % int(lv), "diff", "normal") or "normal"


def level_remind(uid, lv) -> bool:
    return pref(uid, "lv:%d" % int(lv), "remind", "1") != "0"


def prefs_menu(uid):
    rows = []
    for lv in C.index()["levels"]:
        n = lv["n"]
        marks = []
        if pref(uid, "lv:%d" % n, "pinned") == "1":
            marks.append("📌")
        if pref(uid, "lv:%d" % n, "hidden") == "1":
            marks.append("🙈")
        if pref(uid, "lv:%d" % n, "remind") == "0":
            marks.append("🔕")
        label = "%s %d — %s" % ("".join(marks), n, clip(lv["title"], 18))
        rows.append([InlineKeyboardButton(label, callback_data="px:pref:%d" % n)])
    rows.append([InlineKeyboardButton(L.OWNER_LABEL, callback_data="px:links"),
                 InlineKeyboardButton("🏠 الرئيسية", callback_data="home")])
    text = (
        "⚙️ <b>تخصيص المستويات</b>\n\n"
        "اختار مستوى وظبطه: هدف يومي، صعوبة الأسئلة اللي تيجي منه، تذكير، تثبيت، أو إخفاء.\n"
        "<i>كل الإعدادات بتتحفظ على حسابك.</i>"
    )
    return text, InlineKeyboardMarkup(rows)


def pref_menu(uid, lv):
    lv = int(lv)
    brief = C.level_brief(lv)
    goal = level_goal(uid, lv)
    diff = level_diff(uid, lv)
    hidden = pref(uid, "lv:%d" % lv, "hidden") == "1"
    pinned = pref(uid, "lv:%d" % lv, "pinned") == "1"
    remind = level_remind(uid, lv)
    diff_label = dict(DIFFS).get(diff, "🟡 عادي")
    text = (
        "⚙️ <b>تخصيص المستوى %d — %s</b>\n\n"
        "🎯 الهدف اليومي: <b>%d</b> درس\n"
        "📊 صعوبة الأسئلة: <b>%s</b>\n"
        "🔔 التذكير: <b>%s</b>\n"
        "📌 التثبيت في أول القائمة: <b>%s</b>\n"
        "🙈 الإخفاء من القائمة: <b>%s</b>"
        % (lv, esc(brief.get("title", "")), goal, diff_label,
           "شغال" if remind else "مقفول", "أيوه" if pinned else "لأ",
           "أيوه" if hidden else "لأ")
    )
    rows = [
        [InlineKeyboardButton(("🎯 %d درس" % g) + (" ✅" if g == goal else ""),
                              callback_data="px:set:lv:%d:goal:%d" % (lv, g)) for g in GOALS[:2]],
        [InlineKeyboardButton(("🎯 %d دروس" % g) + (" ✅" if g == goal else ""),
                              callback_data="px:set:lv:%d:goal:%d" % (lv, g)) for g in GOALS[2:]],
        [InlineKeyboardButton(label + (" ✅" if key == diff else ""),
                              callback_data="px:set:lv:%d:diff:%s" % (lv, key))
         for key, label in DIFFS],
        [InlineKeyboardButton(("🔕 اقفل التذكير" if remind else "🔔 شغّل التذكير"),
                              callback_data="px:set:lv:%d:remind:%s" % (lv, "0" if remind else "1"))],
        [InlineKeyboardButton(("📌 شيل التثبيت" if pinned else "📌 ثبّت في الأول"),
                              callback_data="px:set:lv:%d:pinned:%s" % (lv, "0" if pinned else "1")),
         InlineKeyboardButton(("👁 إظهار" if hidden else "🙈 إخفاء"),
                              callback_data="px:set:lv:%d:hidden:%s" % (lv, "0" if hidden else "1"))],
        [InlineKeyboardButton("⬅️ كل المستويات", callback_data="px:prefs"),
         InlineKeyboardButton("🏠 الرئيسية", callback_data="home")],
    ]
    return text, InlineKeyboardMarkup(rows)

# ------------------------------------------------------------------ لوحة المالك
def _scalar(sql, args=()):
    row = _one(sql, args)
    if not row:
        return 0
    v = list(row.values())[0]
    return v or 0


def owner_panel() -> str:
    t = today()
    d1 = (t - dt.timedelta(days=1)).isoformat()
    d7 = (t - dt.timedelta(days=6)).isoformat()
    d30 = (t - dt.timedelta(days=29)).isoformat()
    students = _scalar("SELECT COUNT(*) FROM students")
    regs = _scalar("SELECT COUNT(*) FROM registrations")
    new_today = _scalar("SELECT COUNT(*) FROM registrations WHERE date(created)=?", (t.isoformat(),))
    new7 = _scalar("SELECT COUNT(*) FROM registrations WHERE date(created)>=?", (d7,))
    dau = _scalar("SELECT COUNT(*) FROM students WHERE last_active=?", (t.isoformat(),))
    wau = _scalar("SELECT COUNT(*) FROM students WHERE last_active>=?", (d7,))
    mau = _scalar("SELECT COUNT(*) FROM students WHERE last_active>=?", (d30,))
    cohort = _scalar("SELECT COUNT(*) FROM registrations WHERE date(created) BETWEEN ? AND ?",
                     ((t - dt.timedelta(days=13)).isoformat(), (t - dt.timedelta(days=7)).isoformat()))
    retained = _scalar(
        "SELECT COUNT(*) FROM students s JOIN registrations r ON r.user_id=s.user_id "
        "WHERE date(r.created) BETWEEN ? AND ? AND s.last_active>=?",
        ((t - dt.timedelta(days=13)).isoformat(), (t - dt.timedelta(days=7)).isoformat(), d7),
    )
    ret = int(round(100 * retained / cohort)) if cohort else 0
    xp_week = _scalar("SELECT COALESCE(SUM(points),0) FROM px_league WHERE week=?", (week_key(),))
    errors = _scalar(
        "SELECT COUNT(*) FROM px_events WHERE kind='error' AND ts>=?",
        ((now() - dt.timedelta(hours=24)).strftime("%Y-%m-%d %H:%M:%S"),),
    )
    live_mocks = _scalar("SELECT COUNT(*) FROM px_mock WHERE state='live'")
    due_all = _scalar("SELECT COUNT(*) FROM px_srs WHERE due<=?", (t.isoformat(),))
    hb = os.environ.get("HEARTBEAT_PATH", "/tmp/bot_alive")
    hb_age = "—"
    try:
        age = int(time.time() - os.path.getmtime(hb))
        hb_age = f"{age // 60} دقيقة"
    except OSError:
        hb_age = "مفيش"
    dbsize = "—"
    try:
        dbsize = f"{db.DB_PATH.stat().st_size / 1024 / 1024:.1f} MB"
    except OSError:
        pass
    lines = [
        "🛠 <b>لوحة المالك</b>",
        f"👥 طلاب: <b>{students}</b> · مسجلين: <b>{regs}</b>",
        f"🆕 جديد: النهارده <b>{new_today}</b> · ٧ أيام <b>{new7}</b>",
        f"📅 نشطين: النهارده <b>{dau}</b> · الأسبوع <b>{wau}</b> · الشهر <b>{mau}</b>",
        f"🔁 احتفاظ الأسبوع (D7): <b>{ret}%</b> ({retained}/{cohort})",
        f"⚡ نقاط الأسبوع: <b>{xp_week}</b> · امتحانات شغالة: <b>{live_mocks}</b>",
        f"🃏 بطاقات مستحقة للكل: <b>{due_all}</b>",
        "",
        "🧩 <b>إنجاز المستويات:</b>",
    ]
    # عدد اللي خلّصوا كل مستوى (كل دروسه)
    done_map = {}
    for lv in range(1, C.levels_count() + 1):
        total = len(C.level(lv)["lessons"])
        done_map[lv] = _scalar(
            "SELECT COUNT(*) FROM (SELECT user_id FROM lesson_progress WHERE level=? "
            "GROUP BY user_id HAVING COUNT(*)>=?)",
            (lv, total),
        )
    top = sorted(done_map.items(), key=lambda kv: -kv[1])[:5]
    for lv, n in top:
        lines.append(f"• مستوى {lv}: <b>{n}</b> طالب خلّصوه")
    lines.append("")
    lines.append("🩺 <b>صحة النظام:</b>")
    lines.append(f"• آخر نبضة: {hb_age} · أخطاء ٢٤ ساعة: <b>{errors}</b> · الداتابيز: {dbsize}")
    stalled = stalled_students(3, 6)
    if stalled:
        lines.append("")
        lines.append("😴 <b>متوقفين ٣ أيام أو أكتر:</b>")
        for r in stalled:
            lines.append("• %s — آخر نشاط: %s" % (esc(r["name"] or "طالب"), (r["last_active"] or "—")))
    weekly = league_rows(5)
    if weekly:
        lines.append("")
        lines.append("🏁 <b>أعلى ٥ في البطولة:</b>")
        for i, r in enumerate(weekly, 1):
            lines.append(f"{i}. {esc(r['name'] or 'طالب')} — {r['points']}")
    lines.append("")
    lines.append("<i>/export ملف CSV · /announce نص للبث · /ban رقم للإيقاف</i>")
    return "\n".join(lines)


import hashlib
import io as _io_mod


def export_csv_bytes() -> bytes:
    """تصدير كل الطلاب وتقدمهم CSV (للمالك)."""
    import csv
    import io as _io

    buf = _io.StringIO()
    w = csv.writer(buf)
    w.writerow(["user_id", "name", "grade", "school", "registered", "xp", "level",
                "league_points", "streak", "best_streak", "lessons_done", "last_active",
                "daily_done", "due_cards", "certs"])
    for r in db.list_registrations(2000):
        uid = int(r["user_id"])
        st = db.get_student(uid) or {}
        lessons = _scalar("SELECT COUNT(*) FROM lesson_progress WHERE user_id=?", (uid,))
        daily = _scalar("SELECT COUNT(*) FROM px_daily WHERE user_id=? AND done IS NOT NULL", (uid,))
        certs = _scalar("SELECT COUNT(*) FROM px_certs WHERE user_id=?", (uid,))
        w.writerow([
            uid, r["name"], r["grade"], r["school"], r["created"], st.get("xp") or 0,
            st.get("last_level") or 1, league_points(uid), st.get("streak") or 0,
            st.get("best_streak") or 0, lessons, st.get("last_active") or "",
            daily, srs_count(uid), certs,
        ])
    return buf.getvalue().encode("utf-8-sig")


def assignments_csv_bytes() -> bytes:
    """تصدير الواجبات وتقدم كل طالب فيها CSV (للمالك)."""
    import csv
    import io as _io

    buf = _io.StringIO()
    w = csv.writer(buf)
    w.writerow(["assignment_id", "level", "from_lesson", "to_lesson", "due", "student_id",
                "student_name", "done", "total", "status"])
    students = _all(
        "SELECT s.user_id, COALESCE(NULLIF(s.full_name,''), s.username, '') AS name "
        "FROM students s")
    t = today().isoformat()
    for a in list_assignments(active_only=False):
        due = str(a["due"] or "")
        for srow in students:
            uid = int(srow["user_id"])
            done, total = assignment_progress(uid, a)
            if total and done >= total:
                status = "done"
            elif due and due < t:
                status = "late"
            elif done:
                status = "started"
            else:
                status = "not_started"
            w.writerow([int(a["id"]), int(a["level"]), int(a["from_lesson"]),
                        int(a["to_lesson"]), due, uid, srow["name"] or "", done, total, status])
    return buf.getvalue().encode("utf-8-sig")


def owner_kb():
    return InlineKeyboardMarkup(
        [
            [InlineKeyboardButton("🔄 تحديث", callback_data="px:owner"),
             InlineKeyboardButton("📄 CSV", callback_data="px:csv")],
            [InlineKeyboardButton("📊 لوحة كصورة", callback_data="px:dash"),
             InlineKeyboardButton("📮 الاقتراحات", callback_data="px:inbox")],
            [InlineKeyboardButton("🆘 محتاجين متابعة", callback_data="px:risk")],
            [InlineKeyboardButton("🐞 الأخطاء", callback_data="px:errors"),
             InlineKeyboardButton("🔍 جودة الأسئلة", callback_data="px:quality")],
            [InlineKeyboardButton("📋 الواجبات", callback_data="px:assigns"),
             InlineKeyboardButton("📄 واجبات CSV", callback_data="px:csvassign")],
            [InlineKeyboardButton("🏠 الرئيسية", callback_data="home")],
        ]
    )








def streak_board(limit=5):
    """أطول سلاسل مذاكرة بين الطلاب — (قائمة، عدد اللي عندهم سلسلة)."""
    rows = _all(
        "SELECT s.user_id, COALESCE(NULLIF(s.full_name,''), s.username, 'طالب') AS name, "
        "s.streak, s.best_streak FROM students s WHERE COALESCE(s.streak,0) > 0 "
        "ORDER BY s.streak DESC, COALESCE(s.best_streak,0) DESC LIMIT ?", (int(limit),))
    total = _scalar("SELECT COUNT(*) FROM students WHERE COALESCE(streak,0) > 0")
    return rows, int(total or 0)


def streak_board_text(uid=0):
    rows, total = streak_board()
    lines = ["🔥 <b>أطول سلاسل المذاكرة</b>", ""]
    if not rows:
        lines.append("مفيش حد عنده سلسلة شغالة دلوقتي — أول واحد يكسر الرقم ياخد الصدارة.")
        return "\n".join(lines)
    for i, r in enumerate(rows, 1):
        medal = ["🥇", "🥈", "🥉"][i - 1] if i <= 3 else "%d." % i
        best = int(r["best_streak"] or 0)
        best_txt = (" · أفضل %d" % best) if best > int(r["streak"] or 0) else ""
        lines.append("%s <b>%s</b> — %d يوم%s" % (
            medal, esc(str(r["name"] or "طالب")), int(r["streak"] or 0), best_txt))
    lines.append("")
    lines.append("عندنا <b>%d</b> طالب عنده سلسلة شغالة." % total)
    if uid:
        mine = _one("SELECT streak, best_streak FROM students WHERE user_id=?", (int(uid),))
        if mine:
            lines.append("🔥 سلسلتك: <b>%d</b> يوم (أفضل %d)" % (
                int(mine["streak"] or 0), int(mine["best_streak"] or 0)))
    lines.append("")
    lines.append("💡 السلسلة بتزيد لو ذاكرت كل يوم — حتى تحدي اليوم دقيقتين.")
    return "\n".join(lines)


def srs_forecast(uid, days=7):
    """(عدد المتأخر، [(تاريخ, عدد بطاقات) لكل يوم من النهارده])"""
    uid = int(uid)
    start = today()
    end = start + dt.timedelta(days=int(days))
    over = _one("SELECT COUNT(*) n FROM px_srs WHERE user_id=? AND due IS NOT NULL AND due<?",
                (uid, start.isoformat())) or {}
    rows = _all("SELECT due, COUNT(*) n FROM px_srs WHERE user_id=? AND due>=? AND due<? "
                "GROUP BY due", (uid, start.isoformat(), end.isoformat()))
    by_day = {str(r["due"]): int(r["n"] or 0) for r in rows}
    out = []
    for i in range(int(days)):
        d = (start + dt.timedelta(days=i)).isoformat()
        out.append((d, by_day.get(d, 0)))
    return int(over.get("n") or 0), out


def review_plan_text(uid, days=7):
    """خطة مراجعة الأسبوع: البطاقات المستحقة كل يوم + أعلى يوم + نصيحة."""
    overdue, week = srs_forecast(uid, days)
    total = overdue + sum(n for _d, n in week)
    lines = ["📅 <b>خطة المراجعة — %d يوم</b>" % int(days), ""]
    if not total:
        lines.append("مفيش بطاقات مستحقة الأسبوع ده ✅")
        lines.append("")
        lines.append("💡 البطاقات بتتكوّن لوحدها أول ما تحل أسئلة — "
                     "ابدأ من «راجع أخطائي» أو تحدي اليوم.")
        return "\n".join(lines)
    if overdue:
        lines.append("⚠️ متأخر عليك: <b>%d</b> بطاقة — ابدأ بيهم النهارده." % overdue)
    peak = max(week, key=lambda kv: kv[1]) if week else ("", 0)
    for i, (d, n) in enumerate(week):
        if i == 0:
            label = "النهارده"
        elif i == 1:
            label = "بكرة"
        else:
            label = WEEKDAYS_AR[dt.date.fromisoformat(d).weekday()]
        bar = ("█" * min(n, 12)) if n else "—"
        lines.append("%s (%s): <b>%d</b> %s" % (label, d[5:], n, bar))
    lines.append("")
    lines.append("الإجمالي: <b>%d</b> بطاقة في %d يوم." % (total, int(days)))
    if peak[1]:
        lines.append("أتقل يوم: <b>%s</b> — %d بطاقة، خليه في وقت فاضي."
                     % (peak[0][5:], peak[1]))
    busiest = peak[1] or 0
    if busiest >= 15:
        lines.append("💡 قسّمهم: %d بطاقة كل يوم كفاية عشان متتعبش." % max(5, busiest // 3))
    else:
        lines.append("💡 المراجعة بتاخد دقايق — بطاقات أقل من ١٥ ما تاخدش ربع ساعة.")
    return "\n".join(lines)


def hard_questions(limit=8, min_students=2):
    """أصعب الأسئلة على الفصل: أعلى نسبة طلاب ما حلوهاش صح."""
    rows = _all(
        "SELECT level, qidx, COUNT(*) n, "
        "SUM(CASE WHEN correct=0 THEN 1 ELSE 0 END) w FROM quiz_answers "
        "GROUP BY level, qidx HAVING n >= ? AND w > 0 "
        "ORDER BY (1.0*w/n) DESC, w DESC LIMIT ?", (int(min_students), int(limit)))
    out = []
    for r in rows:
        lv = int(r["level"] or 0)
        qi = int(r["qidx"] or 0)
        n = int(r["n"] or 0)
        w = int(r["w"] or 0)
        q = q_of(lv, qi)
        out.append({
            "level": lv, "qidx": qi, "n": n, "wrong": w,
            "pct": (100.0 * w / n) if n else 0.0,
            "text": str((q or {}).get("q") or ""),
        })
    return out


def hard_questions_text(limit=8):
    rows = hard_questions(limit)
    lines = ["🎯 <b>أسئلة الفصل الصعبة</b>", ""]
    if not rows:
        lines.append("لسه مفيش بيانات كفاية — محتاج طالبين على الأقل حاولوا نفس السؤال.")
        lines.append("")
        lines.append("💡 كل ما الطلاب يحلوا أكتر، اللوحة دي تبقى أدق.")
        return "\n".join(lines)
    lines.append("<i>مرتبة بنسبة الطلاب اللي لسه ما حلوهاش صح:</i>")
    lines.append("")
    for i, r in enumerate(rows, 1):
        q_txt = clip(r["text"] or "سؤال %d" % (r["qidx"] + 1), 60)
        lines.append("%d. م%d س%d — <b>%d%%</b> غلط (%d من %d)" % (
            i, r["level"], r["qidx"] + 1, int(round(r["pct"])), r["wrong"], r["n"]))
        lines.append("   <i>%s</i>" % esc(q_txt))
    lines.append("")
    lines.append("الأمر <code>/q مستوى سؤال</code> يوريك السؤال وإجابته.")
    return "\n".join(lines)


def focus_board(limit=5, days=7):
    """أكتر طلاب ذاكروا دقايق تركيز في آخر أيام — (صفوف، إجمالي الطلاب)."""
    since = (today() - dt.timedelta(days=int(days) - 1)).isoformat()
    rows = _all(
        "SELECT f.user_id, COALESCE(NULLIF(s.full_name,''), s.username, 'طالب') AS name, "
        "COALESCE(SUM(f.minutes),0) m, COUNT(*) c FROM px_focus f "
        "LEFT JOIN students s ON s.user_id = f.user_id "
        "WHERE f.state='done' AND substr(f.started,1,10) >= ? "
        "GROUP BY f.user_id ORDER BY m DESC, c DESC LIMIT ?", (since, int(limit)))
    total = _scalar("SELECT COUNT(DISTINCT user_id) FROM px_focus "
                    "WHERE state='done' AND substr(started,1,10) >= ?", (since,))
    return rows, int(total or 0)


def focus_board_text(uid=0, days=7):
    rows, total = focus_board(days=days)
    lines = ["⏱ <b>أكتر اللي ذاكروا — آخر %d يوم</b>" % int(days), ""]
    if not rows:
        lines.append("مفيش جلسات تركيز مسجلة الأيام اللي فاتت.")
        lines.append("")
        lines.append("💡 جلسة ٢٥ دقيقة واحدة تكفي تظهر في اللوحة.")
        return "\n".join(lines)
    for i, r in enumerate(rows, 1):
        medal = ["🥇", "🥈", "🥉"][i - 1] if i <= 3 else "%d." % i
        lines.append("%s <b>%s</b> — %d دقيقة في %d جلسة" % (
            medal, esc(str(r["name"] or "طالب")), int(r["m"] or 0), int(r["c"] or 0)))
    lines.append("")
    lines.append("<b>%d</b> طالب سجلوا تركيز الأيام دي." % total)
    if uid:
        mine = _one("SELECT COALESCE(SUM(minutes),0) m, COUNT(*) c FROM px_focus "
                    "WHERE user_id=? AND state='done' AND substr(started,1,10) >= ?",
                    (int(uid), (today() - dt.timedelta(days=int(days) - 1)).isoformat())) or {}
        lines.append("⏱ انت: <b>%d</b> دقيقة في <b>%d</b> جلسة." % (
            int(mine.get("m") or 0), int(mine.get("c") or 0)))
    return "\n".join(lines)


# ------------------------------------------------------------------ أيام التذكير
DAY_NAMES_AR = ["الاثنين", "الثلاثاء", "الأربعاء", "الخميس", "الجمعة", "السبت", "الأحد"]


def remind_days(uid):
    """أيام الأسبوع اللي عايز تذكير فيها (0=الاثنين) — الافتراضي كل الأيام."""
    raw = pref(uid, "global", "remind_days", "")
    if raw == "":
        return set(range(7))          # ما اتحطش تفضيل: كل الأيام
    if raw == "none":
        return set()                   # الطالب قفل الكل
    out = set()
    for part in str(raw).split(","):
        part = part.strip()
        if part.isdigit() and 0 <= int(part) <= 6:
            out.add(int(part))
    return out


def set_remind_days(uid, days):
    days = sorted({int(d) for d in days if 0 <= int(d) <= 6})
    set_pref(uid, "global", "remind_days",
             ",".join(str(d) for d in days) if days else "none")
    return days


def toggle_remind_day(uid, day):
    try:
        day = int(day)
    except (TypeError, ValueError):
        return remind_days(uid)
    days = remind_days(uid)
    if day in days:
        days.discard(day)
    else:
        days.add(day)
    return set_remind_days(uid, days)


def remind_day_ok(uid, day=None):
    """هل النهارده (أو اليوم المطلوب) من أيام التذكير؟"""
    day = day if day is not None else today()
    return day.weekday() in remind_days(uid)


def remind_days_text(uid):
    days = remind_days(uid)
    lines = ["🗓 <b>أيام التذكير</b>", ""]
    if not days:
        lines.append("مفيش أي يوم مفعّل — مش هتوصلك تذكيرات خالص.")
    else:
        lines.append("هيوصلك تذكير المذاكرة في: <b>%s</b>" % "، ".join(
            DAY_NAMES_AR[d] for d in range(7) if d in days))
    lines.append("")
    lines.append("<i>دوس على أي يوم تفعّله أو تقفله. التذكير نفسه بتوقيته من /remindme.</i>")
    return "\n".join(lines)


def remind_days_kb(uid):
    days = remind_days(uid)
    row1 = [InlineKeyboardButton(("✅ " if d in days else "⚪ ") + DAY_NAMES_AR[d][:4],
                                 callback_data=f"px:rd:{d}") for d in range(4)]
    row2 = [InlineKeyboardButton(("✅ " if d in days else "⚪ ") + DAY_NAMES_AR[d][:4],
                                 callback_data=f"px:rd:{d}") for d in range(4, 7)]
    return InlineKeyboardMarkup([
        row1, row2,
        [InlineKeyboardButton("كل الأيام", callback_data="px:rdall"),
         InlineKeyboardButton("🏠 الرئيسية", callback_data="home")],
    ])


# ------------------------------------------------------------------ دروس الطلاب بتقف عندها
def lesson_dropoff(limit=8, min_open=2):
    """دروس فتحها طلاب كتير وقل اللي كمّلوها — (صفوف، إجمالي الدروس المتابعة)."""
    rows = _all(
        "SELECT lp.level, lp.lesson, COUNT(DISTINCT lp.user_id) opened, "
        "COUNT(DISTINCT em.user_id) marked FROM lesson_progress lp "
        "LEFT JOIN exercise_marks em ON em.user_id=lp.user_id "
        "AND em.level=lp.level AND em.lesson=lp.lesson "
        "GROUP BY lp.level, lp.lesson HAVING opened >= ? "
        "ORDER BY (1.0*COUNT(DISTINCT em.user_id)/COUNT(DISTINCT lp.user_id)) ASC, "
        "opened DESC LIMIT ?", (int(min_open), int(limit)))
    total = _scalar("SELECT COUNT(*) FROM (SELECT level, lesson FROM lesson_progress "
                    "GROUP BY level, lesson HAVING COUNT(DISTINCT user_id) >= ?)",
                    (int(min_open),))
    return rows, int(total or 0)


def lesson_title(level, lesson):
    try:
        data = C.level(int(level))
        item = data["lessons"][int(lesson) - 1]
        return str(item.get("title") or "")
    except (KeyError, IndexError, TypeError, AttributeError):
        return ""


def dropoff_text(limit=8):
    rows, total = lesson_dropoff(limit)
    lines = ["🧭 <b>دروس الطلاب بتقف عندها</b>", ""]
    if not rows:
        lines.append("لسه مفيش بيانات كفاية — محتاج طالبين فتحوا نفس الدرس.")
        return "\n".join(lines)
    lines.append("<i>نسبة اللي كمّلوا التمارين من اللي فتحوا الدرس:</i>")
    lines.append("")
    for i, r in enumerate(rows, 1):
        lv = int(r["level"] or 0)
        ls = int(r["lesson"] or 0)
        opened = int(r["opened"] or 0)
        marked = int(r["marked"] or 0)
        pct = int(round(100.0 * marked / opened)) if opened else 0
        title = clip(lesson_title(lv, ls) or ("درس %d" % ls), 44)
        lines.append("%d. م%d درس %d — <b>%d%%</b> كمّلوا (%d من %d)" % (
            i, lv, ls, pct, marked, opened))
        lines.append("   <i>%s</i>" % esc(title))
    lines.append("")
    lines.append("اتابعنا <b>%d</b> درس." % total)
    return "\n".join(lines)


# ------------------------------------------------------------------ صحة بطاقات المراجعة
def srs_health(uid):
    """حالة بطاقاتك: إجمالي، مستحقة، متقنة، عالقة، ومتوسط الفاصل."""
    uid = int(uid)
    t = today().isoformat()
    row = _one("SELECT COUNT(*) n, COALESCE(SUM(CASE WHEN due<=? THEN 1 ELSE 0 END),0) due, "
               "COALESCE(SUM(CASE WHEN interval_days>=21 THEN 1 ELSE 0 END),0) mastered, "
               "COALESCE(SUM(CASE WHEN lapses>=3 THEN 1 ELSE 0 END),0) leech, "
               "COALESCE(AVG(interval_days),0) avg_gap, "
               "COALESCE(SUM(reps),0) reps FROM px_srs WHERE user_id=?", (t, uid)) or {}
    late = _one("SELECT COUNT(*) n FROM px_srs WHERE user_id=? AND due IS NOT NULL AND due<?",
                (uid, t)) or {}
    return {
        "total": int(row.get("n") or 0),
        "due": int(row.get("due") or 0),
        "mastered": int(row.get("mastered") or 0),
        "leech": int(row.get("leech") or 0),
        "avg_gap": float(row.get("avg_gap") or 0),
        "reps": int(row.get("reps") or 0),
        "late": int(late.get("n") or 0),
    }


def srs_health_text(uid):
    h = srs_health(uid)
    lines = ["🃏 <b>صحة بطاقات المراجعة</b>", ""]
    if not h["total"]:
        lines.append("لسه مفيش بطاقات — أول ما تحل أسئلة، البطاقات بتتكوّن لوحدها.")
        lines.append("")
        lines.append("💡 ابدأ من «راجع أخطائي» أو تحدي اليوم.")
        return "\n".join(lines)
    pct = int(round(100.0 * h["mastered"] / h["total"])) if h["total"] else 0
    filled = int(round(10.0 * pct / 100))
    lines.append("%s <b>%d%%</b> متقنة" % ("█" * filled + "░" * (10 - filled), pct))
    lines.append("")
    lines.append("📚 إجمالي البطاقات: <b>%d</b>" % h["total"])
    lines.append("⏰ مستحقة النهارده: <b>%d</b>" % h["due"])
    if h["late"]:
        lines.append("⚠️ متأخرة: <b>%d</b>" % h["late"])
    lines.append("✅ متقنة (فاصل ٢١ يوم أو أكتر): <b>%d</b>" % h["mastered"])
    lines.append("🔁 بطاقات عالقة (غلطت فيها ٣ مرات أو أكتر): <b>%d</b>" % h["leech"])
    lines.append("📈 متوسط الفاصل: <b>%d</b> يوم · إجمالي المراجعات: <b>%d</b>" % (
        int(round(h["avg_gap"])), h["reps"]))
    lines.append("")
    if h["leech"] and h["leech"] * 3 >= max(h["total"], 1):
        lines.append("💡 عندك بطاقات كتير عالقة — افتح الدرس بتاعها واقرا الشرح تاني بدل التخمين.")
    elif h["due"]:
        lines.append("💡 ابدأ بالمستحق النهارده — دقيقتين لكل بطاقة.")
    else:
        lines.append("🎉 مفيش حاجة مستحقة النهارده — جرب أسئلة جديدة عشان تزوّد البطاقات.")
    return "\n".join(lines)


# ------------------------------------------------------------------ طلاب غايبين (للمشرف)
def absent_students(days=7, limit=10):
    """طلاب آخر نشاط ليهم من أكتر من كام يوم — (صفوف، عدد الغايبين)."""
    cut = (today() - dt.timedelta(days=int(days))).isoformat()
    rows = _all(
        "SELECT s.user_id, COALESCE(NULLIF(s.full_name,''), s.username, 'طالب') AS name, "
        "s.last_active, s.streak, s.score FROM students s "
        "WHERE s.last_active IS NOT NULL AND s.last_active <> '' AND s.last_active < ? "
        "ORDER BY s.last_active ASC LIMIT ?", (cut, int(limit)))
    total = _scalar("SELECT COUNT(*) FROM students WHERE last_active IS NOT NULL "
                    "AND last_active <> '' AND last_active < ?", (cut,))
    return rows, int(total or 0)


def absent_text(days=7, limit=10):
    rows, total = absent_students(days, limit)
    lines = ["🕳 <b>طلاب غايبين أكتر من %d يوم</b>" % int(days), ""]
    if not rows:
        lines.append("مفيش حد غايب — كل الطلاب نشطين ✅")
        return "\n".join(lines)
    for r in rows:
        last = str(r["last_active"] or "")[:10]
        try:
            gap = (today() - dt.date.fromisoformat(last)).days
        except ValueError:
            gap = 0
        lines.append("• <b>%s</b> — غايب <b>%d</b> يوم (آخر نشاط %s، سلسلة %d)" % (
            esc(str(r["name"] or "طالب")), gap, last, int(r["streak"] or 0)))
    lines.append("")
    lines.append("إجمالي الغايبين: <b>%d</b>." % total)
    if total > len(rows):
        lines.append("<i>(عرضنا أول %d)</i>" % len(rows))
    lines.append("💡 ابعتلهم رسالة من /nudge أو استخدم /announce.")
    return "\n".join(lines)


# ------------------------------------------------------------------ سجل نشاطك
def _when_label(day):
    """اليوم / امبارح / قبل كام يوم — من تاريخ نصي."""
    day = str(day or "")[:10]
    try:
        d = dt.date.fromisoformat(day)
    except ValueError:
        return ""
    gap = (today() - d).days
    if gap <= 0:
        return "النهارده"
    if gap == 1:
        return "امبارح"
    if gap <= 10:
        return "قبل %d يوم" % gap
    return day


def recent_activity(uid, limit=10):
    """آخر اللي عمله الطالب: دروس، إجابات، تركيز، أوسمة — الأحدث الأول."""
    uid = int(uid)
    out = []
    for r in _all("SELECT level, lesson, seen_at FROM lesson_progress WHERE user_id=? "
                  "ORDER BY seen_at DESC LIMIT ?", (uid, int(limit))):
        title = lesson_title(r["level"], r["lesson"]) or ("درس %d" % int(r["lesson"] or 0))
        out.append((str(r["seen_at"] or "")[:10], "📖 فتحت م%d: %s" % (
            int(r["level"] or 0), clip(title, 40))))
    for r in _all("SELECT level, correct, created FROM attempts WHERE user_id=? "
                  "ORDER BY id DESC LIMIT ?", (uid, int(limit))):
        out.append((str(r["created"] or "")[:10], "%s سؤال في مستوى %d" % (
            "✅ صح" if int(r["correct"] or 0) else "❌ غلط", int(r["level"] or 0))))
    for r in _all("SELECT minutes, started FROM px_focus WHERE user_id=? AND state='done' "
                  "ORDER BY id DESC LIMIT ?", (uid, int(limit))):
        out.append((str(r["started"] or "")[:10], "⏱ جلسة تركيز %d دقيقة" % int(r["minutes"] or 0)))
    for r in _all("SELECT code, ts FROM px_badges WHERE user_id=? ORDER BY ts DESC LIMIT ?",
                  (uid, int(limit))):
        title = dict((c, t) for c, t, _f, _tg in BADGES).get(r["code"], r["code"])
        out.append((str(r["ts"] or "")[:10], "🏅 خدت وسام: %s" % title))
    out.sort(key=lambda x: x[0], reverse=True)
    return out[:int(limit)]


def recent_text(uid, limit=10):
    rows = recent_activity(uid, limit)
    lines = ["🕘 <b>آخر اللي عملته</b>", ""]
    if not rows:
        lines.append("مفيش نشاط مسجل لسه — ابدأ درس أو تحدي وهتلاقيه هنا.")
        return "\n".join(lines)
    for day, what in rows:
        when = _when_label(day)
        lines.append("• %s <i>%s</i>" % (esc(what), when))
    lines.append("")
    lines.append("💡 آخر %d حاجة من دروسك وإجاباتك وجلساتك وأوسمتك." % len(rows))
    return "\n".join(lines)


# ------------------------------------------------------------------ تفاصيل سلسلتك
def streak_detail(uid):
    """(السلسلة، أفضل سلسلة، التجميدات، آخر نشاط، النهارده محسوب؟)"""
    uid = int(uid)
    st = db.get_student(uid) or {}
    fr = freeze_row(uid)
    last = str(st.get("last_active") or "")[:10]
    active_today = last == today().isoformat()
    gap = None
    if last:
        try:
            gap = (today() - dt.date.fromisoformat(last)).days
        except ValueError:
            gap = None
    return {
        "streak": int(st.get("streak") or 0),
        "best": int(st.get("best_streak") or 0),
        "freezes": int(fr.get("freezes") or 0),
        "used": int(fr.get("used") or 0),
        "last": last,
        "gap": gap,
        "today": active_today,
    }


def streak_detail_text(uid):
    d = streak_detail(uid)
    lines = ["🔥 <b>سلسلتك</b>", ""]
    if not d["streak"] and not d["best"]:
        lines.append("لسه مفيش سلسلة — أول يوم تذاكر فيه تبدأ العدّاد.")
    else:
        lines.append("🔥 السلسلة الحالية: <b>%d</b> يوم" % d["streak"])
        lines.append("🏆 أفضل سلسلة: <b>%d</b> يوم" % d["best"])
        if d["best"] > d["streak"]:
            lines.append("فاضل <b>%d</b> يوم تكسر رقمك." % (d["best"] - d["streak"] + 1))
    lines.append("")
    if d["today"]:
        lines.append("✅ النهارده محسوب — السلسلة في أمان.")
    elif d["gap"] == 1:
        lines.append("⚠️ النهارده لسه مش محسوب — سؤال واحد من تحدي اليوم يحافظ عليها.")
    elif d["gap"] and d["gap"] > 1:
        lines.append("💔 آخر نشاط من %d يوم — السلسلة بتتصفّر، ابدأ من جديد النهارده." % d["gap"])
    else:
        lines.append("ابدأ النهارده وسلسلتك تبدأ من ١.")
    lines.append("")
    lines.append("🧊 تجميدات معاك: <b>%d</b> · استخدمت قبل كده: <b>%d</b>" % (
        d["freezes"], d["used"]))
    if d["last"]:
        lines.append("📅 آخر نشاط: <b>%s</b>" % d["last"])
    lines.append("")
    lines.append("💡 السلسلة بتزيد لو دخلت وحليت أي حاجة كل يوم — حتى سؤال واحد.")
    return "\n".join(lines)


# ------------------------------------------------------------------ فريق الأسبوع
SQUAD_SIZE = 3


def squad_of(uid, week=None):
    """رقم فريقك في الأسبوع ده، أو None لو لسه مشتركش."""
    week = week or week_key()
    row = _one("SELECT team FROM px_squad WHERE user_id=? AND week=?", (int(uid), week))
    return int(row["team"]) if row else None


def squad_join(uid):
    """يدخل الطالب فريق الأسبوع (٣ أفراد) — أو يرجّع فريقه لو مشترك."""
    uid = int(uid)
    week = week_key()
    team = squad_of(uid, week)
    if team is not None:
        return team, False
    row = _one("SELECT team, COUNT(*) n FROM px_squad WHERE week=? GROUP BY team "
               "ORDER BY team DESC LIMIT 1", (week,))
    if row and int(row["n"] or 0) < SQUAD_SIZE:
        team = int(row["team"])
    else:
        team = int((row["team"] if row else 0) or 0) + 1
    _exec("INSERT OR REPLACE INTO px_squad(user_id,week,team) VALUES(?,?,?)",
          (uid, week, team))
    return team, True


def squad_leave(uid):
    _exec("DELETE FROM px_squad WHERE user_id=? AND week=?", (int(uid), week_key()))


def squad_members(uid):
    team = squad_of(uid)
    if team is None:
        return []
    rows = list(_all(
        "SELECT q.user_id, COALESCE(NULLIF(s.full_name,''), s.username, 'طالب') AS name, "
        "COALESCE(s.score,0) score, COALESCE(s.streak,0) streak, s.last_active "
        "FROM px_squad q LEFT JOIN students s ON s.user_id=q.user_id "
        "WHERE q.week=? AND q.team=?", (week_key(), int(team))))
    rows.sort(key=lambda r: squad_week_points(r["user_id"]), reverse=True)
    return rows


def squad_week_points(uid):
    """نقاط البطولة (XP الأسبوع) لطالب في الأسبوع الحالي."""
    row = _one("SELECT COALESCE(points,0) p FROM px_league WHERE user_id=? AND week=?",
               (int(uid), week_key())) or {}
    return int(row.get("p") or 0)


def _week_since(days=7):
    return (today() - dt.timedelta(days=int(days) - 1)).isoformat()


def squad_text(uid):
    team = squad_of(uid)
    lines = ["👥 <b>فريق الأسبوع</b>", ""]
    if team is None:
        lines.append("لسه مش في فريق — الفرق بتتكوّن من ٣ طلاب كل أسبوع.")
        lines.append("")
        lines.append("💡 الفريق بيشجع بعض: بتشوفوا نقاط بعض الأسبوع كله.")
        return "\n".join(lines)
    rows = squad_members(uid)
    lines.append("<i>فريق #%d · أسبوع %s · %d من %d</i>" % (
        team, week_key(), len(rows), SQUAD_SIZE))
    lines.append("")
    me = int(uid)
    for i, r in enumerate(rows, 1):
        pts = squad_week_points(r["user_id"])
        mark = " ← أنت" if int(r["user_id"]) == me else ""
        medal = ["🥇", "🥈", "🥉"][i - 1] if i <= 3 else "%d." % i
        fm = _one("SELECT COALESCE(SUM(minutes),0) m FROM px_focus WHERE user_id=? "
                  "AND state='done' AND substr(started,1,10)>=?",
                  (int(r["user_id"]), _week_since())) or {}
        lines.append("%s <b>%s</b> — %d نقطة · %d دقيقة تركيز%s" % (
            medal, esc(str(r["name"] or "طالب")), pts, int(fm.get("m") or 0), mark))
    if len(rows) < SQUAD_SIZE:
        lines.append("")
        lines.append("فاضل <b>%d</b> مكان في الفريق — ابعت لأصحابك يدخلوا." % (
            SQUAD_SIZE - len(rows)))
    lines.append("")
    my_pts = squad_week_points(me)
    top = squad_week_points(rows[0]["user_id"]) if rows else 0
    if rows and int(rows[0]["user_id"]) == me:
        lines.append("🔥 إنت الأول في فريقك النهارده — حافظ على المكان.")
    elif top > my_pts:
        lines.append("💡 فاضل <b>%d</b> نقطة تجيب الأول في فريقك." % (top - my_pts))
    lines.append("💡 النقاط بتزيد من تحدي اليوم والاختبارات — الفريق الأقوى في آخر الأسبوع.")
    return "\n".join(lines)


def squad_kb(uid):
    if squad_of(uid) is None:
        return InlineKeyboardMarkup([[InlineKeyboardButton("👥 ادخل فريق", callback_data="px:squadjoin")],
                                     [InlineKeyboardButton("🏠 الرئيسية", callback_data="home")]])
    return InlineKeyboardMarkup([[InlineKeyboardButton("🔄 تحديث", callback_data="px:squad"),
                                  InlineKeyboardButton("🚪 خروج من الفريق", callback_data="px:squadout")],
                                 [InlineKeyboardButton("🏠 الرئيسية", callback_data="home")]])


# ------------------------------------------------------------------ هدف التركيز اليومي
FOCUS_GOALS = [15, 25, 45, 60]


def focus_goal(uid) -> int:
    try:
        return int(pref(uid, "global", "focus_goal", "0") or 0)
    except (TypeError, ValueError):
        return 0


def set_focus_goal(uid, minutes):
    try:
        minutes = int(minutes)
    except (TypeError, ValueError):
        return False, "اكتب رقم: /fgoal 25"
    if minutes < 5 or minutes > 480:
        return False, "الهدف لازم يكون بين ٥ و٤٨٠ دقيقة."
    set_pref(uid, "global", "focus_goal", str(minutes))
    return True, "🎯 هدف التركيز اليومي بقى <b>%d</b> دقيقة." % minutes


def focus_today(uid) -> int:
    row = _one("SELECT COALESCE(SUM(minutes),0) m FROM px_focus WHERE user_id=? "
               "AND state='done' AND substr(started,1,10)=?", (int(uid), today().isoformat())) or {}
    return int(row.get("m") or 0)


def focus_goal_hits(uid, days=7):
    """كام يوم في آخر أسبوع وصل فيه هدف التركيز."""
    goal = focus_goal(uid)
    if not goal:
        return 0, 0
    since = (today() - dt.timedelta(days=int(days) - 1)).isoformat()
    rows = _all("SELECT substr(started,1,10) d, SUM(minutes) m FROM px_focus "
                "WHERE user_id=? AND state='done' AND substr(started,1,10)>=? "
                "GROUP BY d", (int(uid), since))
    hits = sum(1 for r in rows if int(r["m"] or 0) >= goal)
    return hits, len(rows)


def focus_goal_text(uid):
    goal = focus_goal(uid)
    done = focus_today(uid)
    lines = ["🎯 <b>هدف التركيز اليومي</b>", ""]
    if not goal:
        lines.append("لسه محددتش هدف.")
        lines.append("")
        lines.append("اختار: <code>/fgoal 25</code> — أو من الأزرار تحت.")
        return "\n".join(lines)
    pct = min(100, int(round(100.0 * done / goal)))
    filled = int(round(10.0 * pct / 100))
    lines.append("%s <b>%d%%</b>" % ("█" * filled + "░" * (10 - filled), pct))
    lines.append("النهارده: <b>%d</b> من <b>%d</b> دقيقة." % (done, goal))
    if done >= goal:
        lines.append("")
        lines.append("🎉 وصلت هدفك النهارده — أي تركيز زيادة بونص.")
    else:
        lines.append("فاضل <b>%d</b> دقيقة." % (goal - done))
        if goal - done <= 15:
            lines.append("💡 جلسة قصيرة وتخلصه.")
    hits, active = focus_goal_hits(uid)
    if active:
        lines.append("")
        lines.append("📅 وصلت هدفك <b>%d</b> من <b>%d</b> يوم في آخر أسبوع." % (hits, active))
    return "\n".join(lines)


def focus_goal_kb(uid):
    goal = focus_goal(uid)
    row = [InlineKeyboardButton(("✅ " if g == goal else "") + "%d د" % g,
                                callback_data=f"px:fg:{g}") for g in FOCUS_GOALS]
    return InlineKeyboardMarkup([row,
                                 [InlineKeyboardButton("⏱ ابدأ جلسة", callback_data="px:focus"),
                                  InlineKeyboardButton("🏠 الرئيسية", callback_data="home")]])


# ------------------------------------------------------------------ أسئلة محفوظة
def bm_add(uid, lv, qidx):
    if not q_of(lv, qidx):
        return False
    _exec("INSERT OR IGNORE INTO px_saved(user_id,level,qidx) VALUES(?,?,?)",
          (int(uid), int(lv), int(qidx)))
    return True


def bm_del(uid, lv, qidx):
    _exec("DELETE FROM px_saved WHERE user_id=? AND level=? AND qidx=?",
          (int(uid), int(lv), int(qidx)))


def bm_saved(uid, lv, qidx):
    row = _one("SELECT 1 x FROM px_saved WHERE user_id=? AND level=? AND qidx=?",
               (int(uid), int(lv), int(qidx)))
    return bool(row)


def bm_list(uid, limit=10):
    rows = _all("SELECT level, qidx, ts FROM px_saved WHERE user_id=? ORDER BY ts DESC LIMIT ?",
                (int(uid), int(limit)))
    out = []
    for r in rows:
        q = q_of(r["level"], r["qidx"]) or {}
        out.append({"level": int(r["level"]), "qidx": int(r["qidx"]),
                    "ts": str(r["ts"] or "")[:10],
                    "text": str(q.get("q") or ""), "why": str(q.get("why") or ""),
                    "answer": int(q.get("answer", -1) or 0),
                    "options": q.get("options") or []})
    return out


def saved_text(uid):
    rows = bm_list(uid)
    total = _scalar("SELECT COUNT(*) FROM px_saved WHERE user_id=?", (int(uid),))
    lines = ["🔖 <b>أسئلتك المحفوظة</b>", ""]
    if not rows:
        lines.append("مفيش أسئلة محفوظة — من أي سؤال في المراجعة اضغط «🔖 احفظ».")
        lines.append("")
        lines.append("💡 أو <code>/save 2 3</code> (مستوى ٢ سؤال ٣).")
        return "\n".join(lines)
    for r in rows:
        answer = ""
        if 0 <= r["answer"] < len(r["options"]):
            answer = str(r["options"][r["answer"]])
        lines.append("• م%d س%d: <i>%s</i>" % (r["level"], r["qidx"] + 1, clip(r["text"], 70)))
        if answer:
            lines.append("   ✅ <b>%s</b>" % esc(clip(answer, 60)))
        if r["why"]:
            lines.append("   💡 %s" % esc(clip(r["why"], 90)))
    lines.append("")
    lines.append("محفوظ عندك <b>%d</b> سؤال." % int(total or 0))
    return "\n".join(lines)


def saved_kb(uid):
    kb = []
    for r in bm_list(uid, 6):
        kb.append([InlineKeyboardButton("🗑 امسح م%d س%d" % (r["level"], r["qidx"] + 1),
                                       callback_data=f"px:bmx:{r['level']}:{r['qidx']}")])
    kb.append([InlineKeyboardButton("🏠 الرئيسية", callback_data="home")])
    return InlineKeyboardMarkup(kb)


# ------------------------------------------------------------------ أفضل أرقامك
def my_best(uid):
    """أفضل أرقام الطالب: تركيز، نقاط، دقة، سلسلة، إجابات."""
    uid = int(uid)
    st = db.get_student(uid) or {}
    focus = _one("SELECT COALESCE(MAX(minutes),0) m, COUNT(*) n FROM px_focus "
                 "WHERE user_id=? AND state='done'", (uid,)) or {}
    day_focus = _one("SELECT substr(started,1,10) d, SUM(minutes) m FROM px_focus "
                     "WHERE user_id=? AND state='done' GROUP BY d ORDER BY m DESC LIMIT 1",
                     (uid,)) or {}
    pts = _one("SELECT COALESCE(MAX(points),0) p, week FROM px_league WHERE user_id=? "
               "GROUP BY week ORDER BY p DESC LIMIT 1", (uid,)) or {}
    best_day_q = _one("SELECT substr(created,1,10) d, COUNT(*) n FROM attempts "
                      "WHERE user_id=? GROUP BY d ORDER BY n DESC LIMIT 1", (uid,)) or {}
    ans = _one("SELECT COUNT(*) n, COALESCE(SUM(correct),0) c FROM quiz_answers "
               "WHERE user_id=?", (uid,)) or {}
    lessons = _scalar("SELECT COUNT(*) FROM lesson_progress WHERE user_id=?", (uid,))
    return {
        "focus_max": int(focus.get("m") or 0),
        "focus_n": int(focus.get("n") or 0),
        "focus_day": str(day_focus.get("d") or ""),
        "focus_day_m": int(day_focus.get("m") or 0),
        "pts": int(pts.get("p") or 0),
        "pts_week": str(pts.get("week") or ""),
        "best_q_day": str(best_day_q.get("d") or ""),
        "best_q_n": int(best_day_q.get("n") or 0),
        "answered": int(ans.get("n") or 0),
        "correct": int(ans.get("c") or 0),
        "lessons": int(lessons or 0),
        "streak": int(st.get("streak") or 0),
        "best": int(st.get("best_streak") or 0),
    }


def my_best_text(uid):
    b = my_best(uid)
    lines = ["🏅 <b>أفضل أرقامك في كوريو</b>", ""]
    if not (b["focus_max"] or b["answered"] or b["lessons"] or b["streak"]):
        lines.append("لسه مفيش أرقام — ابدأ درس أو تحدي وهتلاقي أرقامك هنا.")
        return "\n".join(lines)
    if b["focus_max"]:
        lines.append("⏱ أطول جلسة تركيز: <b>%d</b> دقيقة" % b["focus_max"])
    if b["focus_day_m"]:
        lines.append("🔥 أكثر يوم تركيز: <b>%s</b> — <b>%d</b> دقيقة" % (
            b["focus_day"], b["focus_day_m"]))
    if b["pts"]:
        lines.append("⚡ أعلى نقاط أسبوعية: <b>%d</b>%s" % (
            b["pts"], (" (أسبوع %s)" % b["pts_week"]) if b["pts_week"] else ""))
    if b["best_q_n"]:
        lines.append("📝 أكثر يوم أسئلة: <b>%s</b> — <b>%d</b> سؤال" % (
            b["best_q_day"], b["best_q_n"]))
    if b["answered"]:
        acc = int(round(100.0 * b["correct"] / b["answered"])) if b["answered"] else 0
        lines.append("🎯 أسئلة حلتها: <b>%d</b> — صح <b>%d</b> (<b>%d%%</b>)" % (
            b["answered"], b["correct"], acc))
    if b["lessons"]:
        lines.append("📖 دروس فتحتها: <b>%d</b>" % b["lessons"])
    if b["best"]:
        lines.append("🔥 أفضل سلسلة: <b>%d</b> يوم (الحالية %d)" % (b["best"], b["streak"]))
    lines.append("")
    lines.append("💡 حاول تكسر رقم واحد منهم الأسبوع ده.")
    return "\n".join(lines)


# ------------------------------------------------------------------ درجة الامتحان الحقيقي
def real_exam_add(uid, level, score, total):
    try:
        level = int(level)
        score = float(score)
        total = float(total)
    except (TypeError, ValueError):
        return False, "اكتب كده: <code>/realexam 2 17/20</code> (مستوى ودرجتك)"
    if level < 1 or total <= 0 or score < 0 or score > total:
        return False, "الدرجة لازم تكون بين ٠ والمجموع."
    try:
        C.level(level)
    except Exception:  # noqa: BLE001
        return False, "مفيش مستوى %d." % level
    _exec("INSERT OR REPLACE INTO px_realexam(user_id,level,score,total) VALUES(?,?,?,?)",
          (int(uid), level, score, total))
    pct = int(round(100.0 * score / total))
    return True, "📝 سجلت %d%% في امتحان مستوى %d." % (pct, level)


def real_exams(uid):
    return _all("SELECT level, score, total, ts FROM px_realexam WHERE user_id=? "
                "ORDER BY ts DESC LIMIT 12", (int(uid),))


def practice_accuracy(uid, level=None):
    """دقة التمرين (من quiz_answers) — لمستوى معين أو لكل المستويات."""
    if level:
        row = _one("SELECT COUNT(*) n, COALESCE(SUM(correct),0) c FROM quiz_answers "
                   "WHERE user_id=? AND level=?", (int(uid), int(level))) or {}
    else:
        row = _one("SELECT COUNT(*) n, COALESCE(SUM(correct),0) c FROM quiz_answers "
                   "WHERE user_id=?", (int(uid),)) or {}
    n = int(row.get("n") or 0)
    c = int(row.get("c") or 0)
    return (100.0 * c / n) if n else None


def realexam_text(uid):
    rows = real_exams(uid)
    lines = ["🎓 <b>درجات امتحاناتك</b>", ""]
    if not rows:
        lines.append("مسجلتش درجة امتحان حقيقي لسه.")
        lines.append("")
        lines.append("سجّلها: <code>/realexam 2 17/20</code> — وأنا أقارنها بتمرينك.")
        return "\n".join(lines)
    for r in rows:
        pct = int(round(100.0 * float(r["score"]) / float(r["total"] or 1)))
        acc = practice_accuracy(uid, r["level"])
        extra = ""
        if acc is not None:
            diff = pct - int(round(acc))
            if diff >= 10:
                extra = " — أحسن من تمرينك بـ%d نقطة 👏" % diff
            elif diff <= -10:
                extra = " — أقل من تمرينك بـ%d نقطة، راجع التوتر والوقت" % (-diff)
        lines.append("• مستوى %d: <b>%d%%</b> (%s/%s)%s" % (
            int(r["level"]), pct, _num(r["score"]), _num(r["total"]), extra))
    lines.append("")
    pcts = [100.0 * float(r["score"]) / float(r["total"] or 1) for r in rows]
    avg = sum(pcts) / len(pcts)
    lines.append("متوسطك في الامتحانات الحقيقية: <b>%d%%</b>" % int(round(avg)))
    overall = practice_accuracy(uid)
    if overall is not None:
        lines.append("دقتك في التمرين: <b>%d%%</b>" % int(round(overall)))
        gap = int(round(avg)) - int(round(overall))
        if abs(gap) >= 10:
            lines.append("⚠️ فرق كبير بين الامتحان والتمرين — جرب تحل بوقت محدد من /mock.")
        else:
            lines.append("👌 مستواك في الامتحان قريب من تمرينك — ده مؤشر كويس.")
    return "\n".join(lines)


def _num(x):
    try:
        x = float(x)
    except (TypeError, ValueError):
        return str(x)
    return str(int(x)) if x == int(x) else ("%.1f" % x)


# ------------------------------------------------------------------ أخطاؤك لكل مستوى
def mistakes_by_level(uid):
    """عدد الأخطاء المفتوحة لكل مستوى، الأكتر الأول."""
    rows = _all("SELECT level, COUNT(*) n FROM mistakes WHERE user_id=? AND mastered=0 "
                "GROUP BY level ORDER BY n DESC", (int(uid),))
    return [(int(r["level"] or 0), int(r["n"] or 0)) for r in rows]


def mistakes_level_text(uid):
    rows = mistakes_by_level(uid)
    total = sum(n for _l, n in rows)
    lines = ["📊 <b>أخطاؤك لكل مستوى</b>", ""]
    if not rows:
        lines.append("مفيش أخطاء مفتوحة — كل حاجة متظبطة ✅")
        return "\n".join(lines)
    worst = rows[0]
    for lv, n in rows:
        filled = int(round(10.0 * n / max(total, 1)))
        lines.append("مستوى %d: <b>%d</b> خطأ %s" % (lv, n, "█" * max(1, filled)))
    lines.append("")
    lines.append("إجمالي الأخطاء المفتوحة: <b>%d</b>" % total)
    lines.append("⚠️ أكتر مستوى بتغلط فيه: <b>%d</b> (%d خطأ)." % (worst[0], worst[1]))
    lines.append("💡 افتح /mistakes وراجع من المستوى ده الأول.")
    return "\n".join(lines)


# ------------------------------------------------------------------ تذكير بمستوى معين
def add_level_remind(uid, level, days=1, note=""):
    try:
        level = int(level)
        days = int(days)
    except (TypeError, ValueError):
        return False, "اكتب كده: <code>/remind 3</code> أو <code>/remind 3 2</code> (بعد يومين)"
    if not (1 <= level <= C.levels_count()):
        return False, "المستوى لازم يكون من ١ لـ %d." % C.levels_count()
    if days < 0 or days > 60:
        return False, "المدة من ٠ لـ ٦٠ يوم."
    due = (today() + dt.timedelta(days=days)).isoformat()
    pending = _one("SELECT COUNT(*) n FROM px_remind WHERE user_id=? AND sent=0", (int(uid),)) or {}
    if int(pending.get("n") or 0) >= 10:
        return False, "عندك ١٠ تذكيرات مفتوحة — امسح شوية الأول من /reminds."
    _exec("INSERT INTO px_remind(user_id,level,note,due) VALUES(?,?,?,?)",
          (int(uid), level, (note or "")[:200], due))
    when = "النهارده" if days == 0 else ("بكرة" if days == 1 else "بعد %d يوم" % days)
    return True, "⏰ هفكّرك تراجع مستوى <b>%d</b> %s." % (level, when)


def my_reminds(uid, pending_only=True):
    sql = ("SELECT id, level, note, due, sent FROM px_remind WHERE user_id=?"
           + (" AND sent=0" if pending_only else "") + " ORDER BY due, id")
    return _all(sql, (int(uid),))


def cancel_remind(uid, rid):
    try:
        rid = int(rid)
    except (TypeError, ValueError):
        return False
    row = _one("SELECT id FROM px_remind WHERE id=? AND user_id=?", (rid, int(uid)))
    if not row:
        return False
    _exec("DELETE FROM px_remind WHERE id=? AND user_id=?", (rid, int(uid)))
    return True


def reminds_text(uid):
    rows = my_reminds(uid)
    lines = ["⏰ <b>تذكيراتي</b>", ""]
    if not rows:
        lines.append("مفيش تذكيرات مفتوحة.")
        lines.append("")
        lines.append("سجّل واحد: <code>/remind 3</code> — هفكّرك تراجع المستوى ٣ بكره.")
        return "\n".join(lines)
    for r in rows:
        when = "النهارده" if str(r["due"])[:10] <= today().isoformat() else str(r["due"])[:10]
        note = (" — %s" % esc(clip(str(r["note"]), 40))) if r["note"] else ""
        lines.append("• مستوى <b>%d</b> — %s%s" % (int(r["level"]), when, note))
    lines.append("")
    lines.append("امسح واحد من الأزرار تحت.")
    return "\n".join(lines)


def reminds_kb(uid):
    kb = []
    for r in my_reminds(uid)[:6]:
        kb.append([InlineKeyboardButton(
            "🗑 امسح م%d (%s)" % (int(r["level"]), str(r["due"])[5:]),
            callback_data="px:rmx:%d" % int(r["id"]))])
    kb.append([InlineKeyboardButton("🏠 الرئيسية", callback_data="home")])
    return InlineKeyboardMarkup(kb)


def due_reminds():
    """[(uid, نص, كيبورد)] — تذكيرات المستويات اللي معادها جه ولسه ما اتبعتتش."""
    rows = _all("SELECT id, user_id, level, note FROM px_remind "
                "WHERE sent=0 AND due<=? ORDER BY due, id LIMIT 100", (today().isoformat(),))
    out = []
    for r in rows:
        uid = int(r["user_id"])
        if in_quiet(uid) or blocked_reason(uid):
            continue
        lv = int(r["level"])
        note = ("\n<i>%s</i>" % esc(clip(str(r["note"]), 80))) if r["note"] else ""
        text = ("⏰ <b>تذكير مراجعة</b>\n\nفكرتني أراجع مستوى <b>%d</b>.%s\n"
                "دقيقتين مراجعة تكفي." % (lv, note))
        kb = InlineKeyboardMarkup([[InlineKeyboardButton("📖 افتح المستوى",
                                                        callback_data="lv:%d" % lv)],
                                   [InlineKeyboardButton("🏠 الرئيسية", callback_data="home")]])
        out.append((uid, text, kb))
        _exec("UPDATE px_remind SET sent=1 WHERE id=?", (int(r["id"]),))
    return out


# ------------------------------------------------------------------ تفصيل تقدمك لكل مستوى
def level_breakdown(uid):
    """لكل مستوى: دروس فتحتها، دقة أسئلتك، وأخطاؤك المفتوحة."""
    uid = int(uid)
    seen = db.lessons_seen_all(uid) or {}
    out = []
    for lv in C.index()["levels"]:
        n = int(lv["n"])
        total = len(lv["lessons"]) or 1
        done = int(seen.get(n, 0) or 0)
        ans = _one("SELECT COUNT(*) a, COALESCE(SUM(correct),0) c FROM quiz_answers "
                   "WHERE user_id=? AND level=?", (uid, n)) or {}
        a = int(ans.get("a") or 0)
        c = int(ans.get("c") or 0)
        mis = _scalar("SELECT COUNT(*) FROM mistakes WHERE user_id=? AND level=? AND mastered=0",
                      (uid, n))
        out.append({"level": n, "title": str(lv.get("title") or ""),
                    "lessons": done, "total": total,
                    "pct": int(round(100.0 * min(done, total) / total)),
                    "answers": a, "correct": c,
                    "acc": (int(round(100.0 * c / a)) if a else None),
                    "mistakes": int(mis or 0)})
    return out


def progress_detail_text(uid):
    rows = level_breakdown(uid)
    started = [r for r in rows if r["lessons"] or r["answers"]]
    lines = ["📊 <b>تفصيل تقدمك لكل مستوى</b>", ""]
    if not started:
        lines.append("لسه ما بدأتش أي مستوى — افتح المستوى الأول من «📚 المستويات».")
        return "\n".join(lines)
    shown = started[:6]
    for r in shown:
        filled = int(round(10.0 * r["pct"] / 100))
        line = "م%d %s %d%% (%d/%d درس)" % (
            r["level"], "█" * filled + "░" * (10 - filled), r["pct"], r["lessons"], r["total"])
        if r["acc"] is not None:
            line += " · دقة %d%%" % r["acc"]
        if r["mistakes"]:
            line += " · ❌ %d" % r["mistakes"]
        lines.append(line)
    if len(started) > len(shown):
        lines.append("<i>و%d مستوى كمان بدأته.</i>" % (len(started) - len(shown)))
    with_acc = [r for r in started if r["acc"] is not None]
    lines.append("")
    if with_acc:
        best = max(with_acc, key=lambda r: r["acc"])
        worst = min(with_acc, key=lambda r: r["acc"])
        lines.append("💪 أقوى مستوى: <b>م%d</b> (%d%%)" % (best["level"], best["acc"]))
        if worst["level"] != best["level"]:
            lines.append("🎯 محتاج شغل: <b>م%d</b> (%d%%)" % (worst["level"], worst["acc"]))
    total_mis = sum(r["mistakes"] for r in rows)
    if total_mis:
        lines.append("📕 أخطاء مفتوحة: <b>%d</b> — شوفها من /mistakelevels" % total_mis)
    lines.append("")
    lines.append("اختار مستوى: /levels · تدريب سريع: /drill · مراجعة: /quick")
    return "\n".join(lines)


# ------------------------------------------------------------------ سجل مبارزاتك
def duel_record(uid):
    """فوز/خسارة/تعادل في المبارزات + أقرب خصم."""
    uid = int(uid)
    rows = _all("SELECT host, guest, host_score, guest_score FROM px_duel "
                "WHERE (host=? OR guest=?) AND state NOT IN ('waiting','live')", (uid, uid))
    wins = losses = draws = 0
    best = 0
    for r in rows:
        mine = int(r["host_score"] or 0) if int(r["host"]) == uid else int(r["guest_score"] or 0)
        theirs = int(r["guest_score"] or 0) if int(r["host"]) == uid else int(r["host_score"] or 0)
        if mine > theirs:
            wins += 1
            best = max(best, mine - theirs)
        elif mine < theirs:
            losses += 1
        else:
            draws += 1
    return {"games": len(rows), "wins": wins, "losses": losses, "draws": draws, "best": best}


def duel_record_text(uid):
    d = duel_record(uid)
    lines = ["⚔️ <b>سجل مبارزاتك</b>", ""]
    if not d["games"]:
        lines.append("لسه ما خلصتش أي مبارزة.")
        lines.append("")
        lines.append("ابدأ واحدة من /duel — تحدى صاحبك على أسئلة سريعة.")
        return "\n".join(lines)
    pct = int(round(100.0 * d["wins"] / d["games"]))
    lines.append("🎮 مبارزات خلصتها: <b>%d</b>" % d["games"])
    lines.append("✅ فوز: <b>%d</b> · ❌ خسارة: <b>%d</b> · 🤝 تعادل: <b>%d</b>" % (
        d["wins"], d["losses"], d["draws"]))
    lines.append("نسبة الفوز: <b>%d%%</b>" % pct)
    if d["best"]:
        lines.append("أكبر فرق كسبت بيه: <b>%d</b> سؤال" % d["best"])
    lines.append("")
    if pct >= 60:
        lines.append("💪 إنت كسبان أكتر من نص مبارزاتك — جرّب حد أصعب.")
    elif pct >= 40:
        lines.append("👌 متوازن — مبارزة كمان تحسم النسبة.")
    else:
        lines.append("💡 راجع أخطاءك قبل المبارزة الجاية، وارجع أقوى.")
    return "\n".join(lines)


# ------------------------------------------------------------------ أنت مقابل الفصل
def class_averages():
    """متوسطات الفصل: إجابات، دقة، تركيز أسبوعي، دروس."""
    ans = _one("SELECT COUNT(*) n, COALESCE(SUM(correct),0) c FROM quiz_answers") or {}
    n = int(ans.get("n") or 0)
    c = int(ans.get("c") or 0)
    students = int(_scalar("SELECT COUNT(*) FROM students") or 0)
    since = (today() - dt.timedelta(days=6)).isoformat()
    focus = _one("SELECT COALESCE(SUM(minutes),0) m FROM px_focus WHERE state='done' "
                 "AND substr(started,1,10)>=?", (since,)) or {}
    lessons = int(_scalar("SELECT COUNT(*) FROM lesson_progress") or 0)
    return {
        "students": students,
        "answers": (n / students) if students else 0.0,
        "acc": (100.0 * c / n) if n else None,
        "focus": (int(focus.get("m") or 0) / students) if students else 0.0,
        "lessons": (lessons / students) if students else 0.0,
    }


def vsclass_text(uid):
    uid = int(uid)
    avg = class_averages()
    lines = ["⚖️ <b>أنت مقابل الفصل</b>", ""]
    if not avg["students"]:
        lines.append("مفيش بيانات كفاية لسه.")
        return "\n".join(lines)

    def row(label, mine, cls, unit="", higher=True):
        if cls is None:
            return "%s: <b>%s%s</b>" % (label, mine, unit)
        mark = "🟢" if (mine > cls if higher else mine < cls) else ("🟡" if abs(mine - cls) < 1 else "🔴")
        return "%s %s — أنت <b>%s%s</b> · الفصل <b>%s%s</b>" % (
            mark, label, mine, unit, cls, unit)

    mine_ans = int(_scalar("SELECT COUNT(*) FROM quiz_answers WHERE user_id=?", (uid,)) or 0)
    lines.append(row("📝 أسئلة حلتها", mine_ans, int(round(avg["answers"]))))
    my_acc = practice_accuracy(uid)
    if my_acc is not None:
        cls_acc = avg["acc"]
        lines.append(row("🎯 دقتك", int(round(my_acc)), int(round(cls_acc)) if cls_acc is not None else None, "%"))
    else:
        lines.append("🎯 دقتك — لسه مفيش إجابات كفاية.")
    since = (today() - dt.timedelta(days=6)).isoformat()
    my_focus = int(_one("SELECT COALESCE(SUM(minutes),0) m FROM px_focus WHERE user_id=? "
                        "AND state='done' AND substr(started,1,10)>=?",
                        (uid, since)).get("m") or 0)
    lines.append(row("⏱ تركيزك آخر ٧ أيام", my_focus, int(round(avg["focus"])), " دقيقة"))
    my_lessons = int(_scalar("SELECT COUNT(*) FROM lesson_progress WHERE user_id=?", (uid,)) or 0)
    lines.append(row("📖 دروس فتحتها", my_lessons, int(round(avg["lessons"]))))
    lines.append("")
    lines.append("<i>الفصل كله: %d طالب.</i>" % avg["students"])
    behind = []
    if avg["acc"] is not None and my_acc is not None and my_acc + 5 < avg["acc"]:
        behind.append("دقتك أقل من الفصل")
    if my_focus + 10 < avg["focus"]:
        behind.append("تركيزك أقل من متوسط الفصل")
    if behind:
        lines.append("💡 %s — ابدأ بجلسة تركيز أو مراجعة أخطائك." % "، و".join(behind))
    else:
        lines.append("💪 إنت في المقدمة أو قريب من متوسط الفصل — كمّل.")
    return "\n".join(lines)


# ------------------------------------------------------------------ هدف دقة لكل مستوى
def acc_goal(uid, level):
    try:
        level = int(level)
    except (TypeError, ValueError):
        return 0
    return int(pref(uid, "level:%d" % level, "goal", "0") or 0)


def set_acc_goal(uid, level, pct):
    try:
        level = int(level)
        pct = int(pct)
    except (TypeError, ValueError):
        return False, "اكتب كده: <code>/levelgoal 2 80</code>"
    if not (1 <= level <= C.levels_count()):
        return False, "المستوى لازم يكون من ١ لـ %d." % C.levels_count()
    if pct < 30 or pct > 100:
        return False, "الهدف من ٣٠ لـ ١٠٠٪."
    set_pref(uid, "level:%d" % level, "goal", str(pct))
    return True, "🎯 هدف دقتك في مستوى %d بقى <b>%d%%</b>." % (level, pct)


def acc_goal_text(uid):
    uid = int(uid)
    rows = [r for r in level_breakdown(uid) if acc_goal(uid, r["level"]) or r["acc"] is not None]
    lines = ["🎯 <b>أهداف الدقة لكل مستوى</b>", ""]
    if not rows:
        lines.append("لسه مفيش أهداف ولا إجابات.")
        lines.append("")
        lines.append("حدد هدف: <code>/levelgoal 2 80</code> — دقة ٨٠٪ في المستوى ٢.")
        return "\n".join(lines)
    for r in rows[:8]:
        goal = acc_goal(uid, r["level"])
        acc = r["acc"]
        if acc is None:
            acc_txt = "لسه مفيش إجابات"
        else:
            acc_txt = "دقتك %d%%" % acc
        if not goal:
            lines.append("• م%d — %s <i>(مفيش هدف)</i>" % (r["level"], acc_txt))
            continue
        if acc is None:
            lines.append("• م%d — هدف %d%% · %s" % (r["level"], goal, acc_txt))
            continue
        gap = goal - acc
        if gap <= 0:
            lines.append("✅ م%d — %s (هدفك %d%%)" % (r["level"], acc_txt, goal))
        else:
            need = int(round(gap * max(r["answers"], 4) / 100.0 + 0.49))
            lines.append("🎯 م%d — %s، فاضل <b>%d%%</b> (تقريبًا %d إجابة صح كمان)" % (
                r["level"], acc_txt, gap, max(1, need)))
    lines.append("")
    lines.append("غيّر هدف: <code>/levelgoal 2 90</code> · شوف التفصيل: /progressdetail")
    return "\n".join(lines)


# ------------------------------------------------------------------ سجل الامتحانات المحاكاة
def mock_history(uid, limit=8):
    """امتحانات المحاكاة اللي خلصتها — الأحدث الأول."""
    return _all("SELECT score, total, xp, started FROM px_mock WHERE user_id=? "
                "AND state='done' ORDER BY id DESC LIMIT ?", (int(uid), int(limit)))


def mock_history_text(uid):
    rows = list(reversed(mock_history(uid)))   # الأقدم الأول عشان الاتجاه يبان صح
    lines = ["⏱ <b>سجل الامتحانات المحاكاة</b>", ""]
    if not rows:
        lines.append("لسه ما خلصتش امتحان محاكاة.")
        lines.append("")
        lines.append("ابدأ واحد من /mock — ١٠ أسئلة بوقت، وبعدها تشوف نتيجتك هنا.")
        return "\n".join(lines)
    pcts = []
    for i, r in enumerate(rows):
        total = int(r["total"] or 0)
        if total <= 0:
            continue
        pct = int(round(100.0 * int(r["score"] or 0) / total))
        pcts.append(pct)
        arrow = ""
        if pcts and len(pcts) > 1:
            diff = pct - pcts[-2]
            arrow = " ⬆️" if diff > 3 else (" ⬇️" if diff < -3 else " =")
        lines.append("• %s — <b>%d%%</b> (%d/%d)%s" % (
            str(r["started"])[:10], pct, int(r["score"] or 0), total, arrow))
    if not pcts:
        return "\n".join(lines)
    avg = sum(pcts) / len(pcts)
    lines.append("")
    lines.append("المتوسط: <b>%d%%</b> · أحسن نتيجة: <b>%d%%</b>" % (
        int(round(avg)), max(pcts)))
    if len(pcts) >= 2:
        trend = pcts[-1] - pcts[0]
        if trend >= 5:
            lines.append("📈 بتتحسن (+%d نقطة من أول محاكاة)." % trend)
        elif trend <= -5:
            lines.append("📉 نازل %d نقطة — راجع أخطاءك قبل المحاكاة الجاية." % (-trend))
        else:
            lines.append("👌 مستواك ثابت في المحاكاة.")
    return "\n".join(lines)


def top_mocks(limit=5, min_total=1):
    """أعلى نتايج المحاكاة في الفصل."""
    rows = _all(
        "SELECT m.user_id, COALESCE(NULLIF(s.full_name,''), s.username, 'طالب') AS name, "
        "MAX(CAST(m.score AS REAL) / m.total) best, COUNT(*) tries, MAX(m.total) total "
        "FROM px_mock m LEFT JOIN students s ON s.user_id = m.user_id "
        "WHERE m.state='done' AND m.total >= ? "
        "GROUP BY m.user_id ORDER BY best DESC, tries DESC LIMIT ?",
        (int(min_total), int(limit)))
    total = _scalar("SELECT COUNT(DISTINCT user_id) FROM px_mock WHERE state='done'")
    return rows, int(total or 0)


def top_mocks_text(uid=0):
    rows, total = top_mocks()
    lines = ["🏆 <b>أحسن نتايج المحاكاة</b>", ""]
    if not rows:
        lines.append("لسه مفيش حد خلّص امتحان محاكاة.")
        lines.append("")
        lines.append("خد الأول: /mock")
        return "\n".join(lines)
    for i, r in enumerate(rows, 1):
        medal = ["🥇", "🥈", "🥉"][i - 1] if i <= 3 else "%d." % i
        mark = " ← أنت" if uid and int(r["user_id"]) == int(uid) else ""
        lines.append("%s <b>%s</b> — %d%% (%d محاولة)%s" % (
            medal, esc(str(r["name"] or "طالب")),
            int(round(100.0 * float(r["best"] or 0))), int(r["tries"] or 0), mark))
    lines.append("")
    lines.append("<b>%d</b> طالب خلّصوا محاكاة." % total)
    if uid:
        mine = _one("SELECT MAX(CAST(score AS REAL)/total) b FROM px_mock WHERE user_id=? "
                    "AND state='done' AND total>0", (int(uid),)) or {}
        if mine.get("b"):
            lines.append("أحسن نتيجة ليك: <b>%d%%</b>" % int(round(100.0 * float(mine["b"]))))
        else:
            lines.append("لسه معملتش محاكاة — /mock")
    return "\n".join(lines)


# ------------------------------------------------------------------ أطول سلسلة إجابات صح
def best_run(uid):
    """أطول سلسلة إجابات صح متتالية + عدد الإجابات الكلي."""
    rows = _all("SELECT correct FROM attempts WHERE user_id=? ORDER BY id", (int(uid),))
    best = cur = 0
    for r in rows:
        if int(r["correct"] or 0):
            cur += 1
            best = max(best, cur)
        else:
            cur = 0
    return best, len(rows), cur


def bestrun_text(uid):
    best, total, current = best_run(uid)
    lines = ["🎯 <b>أطول سلسلة إجابات صح</b>", ""]
    if not total:
        lines.append("لسه ما جاوبتش أي سؤال — ابدأ من تحدي اليوم.")
        return "\n".join(lines)
    lines.append("🏆 أطول سلسلة صح متتالية: <b>%d</b> سؤال" % best)
    if current:
        lines.append("🔥 سلسلتك الحالية: <b>%d</b> صح ورا بعض" % current)
    else:
        lines.append("سلسلتك الحالية اتقطعت — سؤال صح يبدأ واحدة جديدة.")
    lines.append("📝 إجمالي إجاباتك: <b>%d</b>" % total)
    lines.append("")
    if current and best and current >= best:
        lines.append("👑 إنت في أحسن سلسلة ليك دلوقتي — كمّل!")
    elif best:
        lines.append("💡 فاضل <b>%d</b> صح متتاليين تكسر رقمك." % (best - current + 1))
    lines.append("💡 السلسلة بتتحسب على أي سؤال: تحدي، مراجعة، أو امتحان.")
    return "\n".join(lines)


# ------------------------------------------------------------------ مستويات بتلخبط الطلاب
def confusion_levels(limit=6):
    """أكتر المستويات اللي الطلاب بيكتبوا عليها ملاحظات — (صفوف، إجمالي الملاحظات)."""
    rows = _all("SELECT level, COUNT(*) n, COUNT(DISTINCT user_id) u FROM px_notes "
                "GROUP BY level ORDER BY n DESC, u DESC LIMIT ?", (int(limit),))
    total = _scalar("SELECT COUNT(*) FROM px_notes")
    return rows, int(total or 0)


def confusion_text(limit=6):
    rows, total = confusion_levels(limit)
    lines = ["🧩 <b>مستويات بتلخبط الطلاب</b>", ""]
    if not rows:
        lines.append("لسه مفيش ملاحظات من الطلاب.")
        lines.append("")
        lines.append("💡 الملاحظات على المستويات بتوريك الدروس اللي محتاجة شرح زيادة.")
        return "\n".join(lines)
    lines.append("<i>مرتبة بعدد الملاحظات اللي الطلاب كتبوها:</i>")
    lines.append("")
    for i, r in enumerate(rows, 1):
        lv = int(r["level"] or 0)
        try:
            title = C.level_brief(lv).get("title", "")
        except Exception:  # noqa: BLE001
            title = ""
        lines.append("%d. م%d — <b>%d</b> ملاحظة من <b>%d</b> طالب" % (
            i, lv, int(r["n"] or 0), int(r["u"] or 0)))
        if title:
            lines.append("   <i>%s</i>" % esc(clip(title, 44)))
        sample = _one("SELECT body FROM px_notes WHERE level=? ORDER BY id DESC LIMIT 1", (lv,)) or {}
        if sample.get("body"):
            lines.append("   💬 %s" % esc(clip(str(sample["body"]), 70)))
    lines.append("")
    lines.append("إجمالي الملاحظات: <b>%d</b>." % total)
    lines.append("💡 لو مستوى معين متكرر، جرّب تبسّط الشرح فيه أو تعمل مراجعة جماعية.")
    return "\n".join(lines)


# ------------------------------------------------------------------ قائمة الطلاب (للمشرف)
def roster_rows(limit=15):
    """كل طالب وتقدمه: دروس، دقة، سلسلة، آخر نشاط — الأحدث نشاطًا الأول."""
    rows = _all(
        "SELECT s.user_id, COALESCE(NULLIF(s.full_name,''), s.username, 'طالب') AS name, "
        "s.score, s.streak, s.last_active, "
        "(SELECT COUNT(*) FROM lesson_progress p WHERE p.user_id=s.user_id) AS lessons, "
        "(SELECT COUNT(*) FROM quiz_answers q WHERE q.user_id=s.user_id) AS answers, "
        "(SELECT COALESCE(SUM(q.correct),0) FROM quiz_answers q WHERE q.user_id=s.user_id) AS correct "
        "FROM students s ORDER BY COALESCE(s.last_active,'') DESC, s.user_id LIMIT ?",
        (int(limit),))
    out = []
    for r in rows:
        a = int(r["answers"] or 0)
        c = int(r["correct"] or 0)
        out.append({"uid": int(r["user_id"]), "name": str(r["name"] or "طالب"),
                    "lessons": int(r["lessons"] or 0), "answers": a,
                    "acc": (int(round(100.0 * c / a)) if a else None),
                    "streak": int(r["streak"] or 0),
                    "last": str(r["last_active"] or "")[:10]})
    return out


def roster_text(limit=15):
    rows = roster_rows(limit)
    total = int(_scalar("SELECT COUNT(*) FROM students") or 0)
    lines = ["👥 <b>طلاب كوريو</b>", ""]
    if not rows:
        lines.append("مفيش طلاب مسجلين لسه.")
        return "\n".join(lines)
    for r in rows:
        acc = ("%d%%" % r["acc"]) if r["acc"] is not None else "—"
        last = r["last"] or "لسه"
        lines.append("• <b>%s</b> — %d درس · دقة %s · 🔥%d · %s" % (
            esc(r["name"]), r["lessons"], acc, r["streak"], last))
    lines.append("")
    lines.append("إجمالي الطلاب: <b>%d</b>." % total)
    if total > len(rows):
        lines.append("<i>(أول %d بالأحدث نشاطًا)</i>" % len(rows))
    return "\n".join(lines)


# ------------------------------------------------------------------ سؤال اليوم للفصل
def qotd_pick(day=None):
    """سؤال مشترك لكل الفصل كل يوم — (مستوى، فهرس، السؤال)."""
    day = day or today().isoformat()
    pairs = []
    for lv in C.index()["levels"]:
        n = int(lv["n"])
        try:
            quiz = C.level(n)["quiz"]
        except Exception:  # noqa: BLE001
            continue
        for qi, q in enumerate(quiz):
            if q.get("t") == "mcq" and q.get("options"):
                pairs.append((n, qi))
    if not pairs:
        return None, None, None
    h = int(hashlib.md5(str(day).encode()).hexdigest(), 16)
    lv, qi = pairs[h % len(pairs)]
    return lv, qi, q_of(lv, qi)


def qotd_answer_of(uid, day=None):
    day = day or today().isoformat()
    return _one("SELECT opt, correct, level, qidx FROM px_qotd WHERE user_id=? AND day=?",
                (int(uid), day))


def qotd_view(uid):
    lv, qi, q = qotd_pick()
    if not q:
        return "سؤال اليوم مش جاهز — جرّب تاني بعد شوية.", _home_kb()
    mine = qotd_answer_of(uid)
    if mine:
        return qotd_result_text(uid, lv, qi, q, int(mine["opt"]))
    lines = ["❓ <b>سؤال اليوم</b>", "",
             "<i>نفس السؤال لكل الفصل النهارده — جاوب وشوف الفصل جاوب إيه.</i>", "",
             esc(q["q"])]
    letters = ["أ", "ب", "ج", "د", "هـ"]
    kb = []
    for oi, opt in enumerate((q.get("options") or [])[:5]):
        kb.append([InlineKeyboardButton("%s) %s" % (letters[oi], clip(str(opt), 40)),
                                       callback_data="px:qotd:%d" % oi)])
    kb.append([InlineKeyboardButton("🏠 الرئيسية", callback_data="home")])
    return "\n".join(lines), InlineKeyboardMarkup(kb)


def qotd_submit(uid, opt):
    lv, qi, q = qotd_pick()
    if not q:
        return "سؤال اليوم مش جاهز.", _home_kb()
    if qotd_answer_of(uid):
        return qotd_result_text(uid, lv, qi, q, int(qotd_answer_of(uid)["opt"]))
    opt = int(opt)
    correct = int(q.get("answer", -1)) == opt
    _exec("INSERT OR REPLACE INTO px_qotd(user_id,day,level,qidx,opt,correct) "
          "VALUES(?,?,?,?,?,?)",
          (int(uid), today().isoformat(), int(lv), int(qi), opt, int(bool(correct))))
    if correct:
        award(uid, 5, "qotd", today().isoformat())
    note_event(uid, "qotd", "ok" if correct else "no")
    return qotd_result_text(uid, lv, qi, q, opt)


def qotd_result_text(uid, lv, qi, q, opt):
    answer = int(q.get("answer", -1) or 0)
    lines = []
    if opt == answer:
        lines.append("✅ <b>صح!</b> سؤال اليوم")
    else:
        letters = ["أ", "ب", "ج", "د", "هـ"]
        right = letters[answer] if 0 <= answer < len(letters) else "?"
        lines.append("❌ <b>غلط</b> — الصح (%s)" % right)
    why = str(q.get("why") or "")
    if why:
        lines.append("")
        lines.append("<i>%s</i>" % esc(clip(why, 220)))
    lines.append("")
    lines.append(esc(clip(str(q.get("q") or ""), 120)))
    rows = _all("SELECT opt, COUNT(*) n FROM px_qotd WHERE day=? GROUP BY opt",
                (today().isoformat(),))
    total = sum(int(r["n"] or 0) for r in rows)
    if total:
        letters = ["أ", "ب", "ج", "د", "هـ"]
        lines.append("")
        lines.append("<b>الفصل جاوب إيه النهارده (%d طالب):</b>" % total)
        for r in sorted(rows, key=lambda x: -int(x["n"] or 0)):
            o = int(r["opt"] or 0)
            n = int(r["n"] or 0)
            pct = int(round(100.0 * n / total))
            mark = " ✅" if o == answer else ""
            lines.append("• %s: %d (%d%%)%s" % (
                letters[o] if 0 <= o < len(letters) else str(o), n, pct, mark))
    lines.append("")
    lines.append("💡 سؤال جديد كل يوم — /qotd")
    return "\n".join(lines), _home_kb()


# ------------------------------------------------------------------ مراجعة آخر محاكاة
def mock_review(uid):
    """(الأسئلة اللي غلطت فيها، الإجمالي) من آخر امتحان محاكاة خلصته."""
    row = _one("SELECT picked, answers, score, total, started FROM px_mock "
               "WHERE user_id=? AND state='done' ORDER BY id DESC LIMIT 1", (int(uid),))
    if not row:
        return None, 0
    try:
        picked = json.loads(row["picked"] or "[]")
        answers = json.loads(row["answers"] or "{}")
    except (ValueError, TypeError):
        return None, 0
    wrong = []
    for i, pair in enumerate(picked):
        try:
            lv, qi = int(pair[0]), int(pair[1])
        except (TypeError, ValueError, IndexError):
            continue
        q = q_of(lv, qi)
        if not q:
            continue
        try:
            opt = int(answers.get(str(i), -1))
        except (TypeError, ValueError):
            opt = -1
        answer = int(q.get("answer", -1) or 0)
        if opt != answer:
            wrong.append({"level": lv, "qidx": qi, "opt": opt, "answer": answer,
                          "q": str(q.get("q") or ""), "why": str(q.get("why") or ""),
                          "options": q.get("options") or []})
    return {"wrong": wrong, "score": int(row["score"] or 0), "total": int(row["total"] or 0),
            "started": str(row["started"] or "")[:10]}, len(picked)


def mock_review_text(uid, limit=5):
    data, total = mock_review(uid)
    lines = ["🔍 <b>مراجعة آخر محاكاة</b>", ""]
    if data is None:
        lines.append("لسه ما خلصتش امتحان محاكاة — ابدأ من /mock.")
        return "\n".join(lines)
    lines.append("<i>%s · النتيجة %d/%d</i>" % (
        data["started"], data["score"], data["total"]))
    lines.append("")
    _mr = last_done_mock(uid)
    _mnote = str(_mr["note"] or "").strip() if _mr else ""
    if _mnote:
        lines.append("📝 ملاحظتك: <i>%s</i>" % esc(clip(_mnote, 120)))
        lines.append("")
    if not data["wrong"]:
        lines.append("🎉 كل الأسئلة صح — نتيجة كاملة!")
        lines.append("💡 جرّب محاكاة تانية، أو صعّب على نفسك بمستوى أعلى.")
        return "\n".join(lines)
    lines.append("غلطت في <b>%d</b> سؤال من <b>%d</b>:" % (len(data["wrong"]), total))
    lines.append("")
    letters = ["أ", "ب", "ج", "د", "هـ"]
    for r in data["wrong"][:int(limit)]:
        lines.append("❓ م%d س%d: <i>%s</i>" % (
            r["level"], r["qidx"] + 1, clip(r["q"], 70)))
        if 0 <= r["answer"] < len(r["options"]):
            lines.append("   ✅ الصح: <b>%s</b>" % esc(clip(str(r["options"][r["answer"]]), 50)))
        if r["why"]:
            lines.append("   💡 %s" % esc(clip(r["why"], 90)))
    if len(data["wrong"]) > limit:
        lines.append("<i>و%d سؤال كمان.</i>" % (len(data["wrong"]) - limit))
    lines.append("")
    lines.append("💡 الأسئلة دي اتضافت لكراسة أخطائك — راجعها من /mistakes.")
    return "\n".join(lines)


# ------------------------------------------------------------------ أكتر الأوسمة في الفصل
def badge_board(limit=6):
    rows = _all(
        "SELECT b.user_id, COALESCE(NULLIF(s.full_name,''), s.username, 'طالب') AS name, "
        "COUNT(*) n FROM px_badges b LEFT JOIN students s ON s.user_id = b.user_id "
        "GROUP BY b.user_id ORDER BY n DESC, b.user_id LIMIT ?", (int(limit),))
    total = _scalar("SELECT COUNT(*) FROM px_badges")
    holders = _scalar("SELECT COUNT(DISTINCT user_id) FROM px_badges")
    return rows, int(total or 0), int(holders or 0)


def badge_board_text(uid=0):
    rows, total, holders = badge_board()
    lines = ["🏅 <b>أكتر الأوسمة في الفصل</b>", ""]
    if not rows:
        lines.append("لسه مفيش حد خد وسام — أول درس يكفي تبدأ.")
        return "\n".join(lines)
    for i, r in enumerate(rows, 1):
        medal = ["🥇", "🥈", "🥉"][i - 1] if i <= 3 else "%d." % i
        mark = " ← أنت" if uid and int(r["user_id"]) == int(uid) else ""
        lines.append("%s <b>%s</b> — %d وسام%s" % (
            medal, esc(str(r["name"] or "طالب")), int(r["n"] or 0), mark))
    lines.append("")
    lines.append("إجمالي الأوسمة: <b>%d</b> · %d طالب عندهم أوسمة." % (total, holders))
    if uid:
        mine = _scalar("SELECT COUNT(*) FROM px_badges WHERE user_id=?", (int(uid),))
        lines.append("أوسمتك: <b>%d</b> — شوفها من /badges" % int(mine or 0))
    return "\n".join(lines)

# ------------------------------------------------------------------ فحص المحتوى وكارت الطالب
def content_audit(limit=40):
    """يفحص محتوى المستويات: دروس فاضية، أسئلة ناقصة، إجابة بره الاختيارات."""
    problems = []
    for lv in C.index()["levels"]:
        n = int(lv["n"])
        try:
            data = C.level(n)
        except Exception:  # noqa: BLE001
            problems.append("مستوى %d مش بيتحمّل" % n)
            continue
        lessons = data.get("lessons") or []
        if not lessons:
            problems.append("مستوى %d مفيهوش دروس" % n)
        for i, ls in enumerate(lessons, 1):
            if not str(ls.get("title") or "").strip():
                problems.append("م%d درس %d من غير عنوان" % (n, i))
            has_body = bool(ls.get("summary") or ls.get("blocks") or ls.get("learn"))
            if not has_body:
                problems.append("م%d درس %d مفيهوش محتوى" % (n, i))
        quiz = data.get("quiz") or []
        if not quiz:
            problems.append("مستوى %d مفيهوش أسئلة" % n)
        for qi, q in enumerate(quiz, 1):
            if not str(q.get("q") or "").strip():
                problems.append("م%d س%d: نص السؤال فاضي" % (n, qi))
            opts = q.get("options") or []
            if q.get("t") == "mcq":
                if len(opts) < 2:
                    problems.append("م%d س%d: اختيارات أقل من ٢" % (n, qi))
                ans = q.get("answer")
                if not isinstance(ans, int) or not (0 <= ans < max(1, len(opts))):
                    problems.append("م%d س%d: الإجابة مش جوه الاختيارات" % (n, qi))
            if not str(q.get("why") or "").strip():
                problems.append("م%d س%d: مفيش شرح للإجابة" % (n, qi))
    return problems[:limit], len(problems)


def content_check_text():
    problems, total = content_audit()
    lines = ["🧾 <b>فحص محتوى المنهج</b>", ""]
    lines.append("المستويات: <b>%d</b>" % len(C.index()["levels"]))
    if not total:
        lines.append("")
        lines.append("✅ كل حاجة تمام — كل الدروس فيها محتوى وكل الأسئلة ليها إجابة وشرح.")
        return "\n".join(lines)
    lines.append("مشاكل: <b>%d</b>" % total)
    lines.append("")
    for p in problems:
        lines.append("• " + esc(p))
    if total > len(problems):
        lines.append("<i>و%d مشكلة كمان.</i>" % (total - len(problems)))
    lines.append("")
    lines.append("افتح أي سؤال: <code>/q مستوى سؤال</code>")
    return "\n".join(lines)


def student_report_text(uid):
    """كارت طالب واحد للمشرف: تقدّم، دقة، واجبات، آخر نشاط."""
    uid = int(uid)
    reg = _one("SELECT name, grade, school, created FROM registrations WHERE user_id=?", (uid,))
    if not reg:
        return "مفيش طالب مسجل بالرقم ده."
    st = db.get_student(uid) or {}
    seen = db.lessons_seen_all(uid)
    lessons = sum(int(v or 0) for v in seen.values()) if isinstance(seen, dict) else 0
    _row = _one("SELECT COUNT(*) n, COALESCE(SUM(correct),0) c FROM quiz_answers WHERE user_id=?",
                (uid,)) or {}
    qn = int(_row.get("n") or 0) if hasattr(_row, "get") else 0
    ok = int(_row.get("c") or 0) if hasattr(_row, "get") else 0
    acc = int(round(100.0 * ok / qn)) if qn else 0
    miss = mistakes_count(uid)
    pend = pending_assignments(uid)
    ex = exam_date(uid)
    left = days_left(uid)
    lines = ["🧾 <b>كارت الطالب</b>", ""]
    lines.append("👤 <b>%s</b> — %s" % (esc(reg["name"] or "طالب"), esc(reg["grade"] or "")))
    if reg["school"]:
        lines.append("🏫 %s" % esc(reg["school"]))
    lines.append("📅 معانا من: %s" % str(reg["created"] or "")[:10])
    lines.append("🕒 آخر نشاط: %s" % (str(st.get("last_active") or "لسه مابدأش")))
    lines.append("")
    lines.append("📖 دروس خلّصها: <b>%d</b> · المستوى الحالي: <b>%d</b>" % (
        lessons, int(st.get("last_level") or 1)))
    lines.append("🧠 دقة الأسئلة: <b>%d%%</b> من %d سؤال" % (acc, qn))
    lines.append("⚡ النقاط: <b>%d</b> · 🔥 السلسلة: <b>%d</b>" % (
        int(st.get("xp") or 0), int(st.get("streak") or 0)))
    if miss:
        lines.append("📕 أخطاء لسه مفتوحة: <b>%d</b>" % miss)
    if pend:
        lines.append("📝 واجبات معلقة: <b>%d</b>" % pend)
    if ex:
        if left and left > 0:
            lines.append("⏳ امتحانه بعد <b>%d</b> يوم (%s)" % (left, ex.isoformat()))
        else:
            lines.append("⏳ تاريخ الامتحان: %s" % ex.isoformat())
    lines.append("")
    lines.append("ابعتله تشجيع: <code>/nudge %d</code>" % uid)
    return "\n".join(lines)

# ------------------------------------------------------------------ ترتيب الدقة والتحسن
def _attempt_window(days, offset=0):
    """نطاق N يوم بتوقيت UTC ينتهي عند (النهارده - offset)."""
    end_day = today() - dt.timedelta(days=offset)
    start_day = end_day - dt.timedelta(days=days - 1)
    a, _ = day_bounds(start_day)
    _, b = day_bounds(end_day)
    return a, b


def _attempt_stats(rng):
    out = {}
    for r in _all(
            "SELECT user_id, COUNT(*) n, COALESCE(SUM(correct),0) c FROM attempts "
            "WHERE created>=? AND created<? GROUP BY user_id", rng):
        uid = int(r["user_id"] or 0)
        n = int(r["n"] or 0)
        if uid <= 0 or n <= 0:
            continue
        out[uid] = (n, int(r["c"] or 0))
    return out


def accuracy_board(days=7, min_answers=10, limit=5):
    """(أعلى دقة, أكتر تحسن) في آخر N يوم."""
    cur = _attempt_stats(_attempt_window(days))
    prev = _attempt_stats(_attempt_window(days, days))
    board = []
    for uid, (n, c) in cur.items():
        if n < min_answers:
            continue
        acc = 100.0 * c / n
        prev_acc = None
        if uid in prev and prev[uid][0] >= min_answers:
            prev_acc = 100.0 * prev[uid][1] / prev[uid][0]
        board.append({"uid": uid, "acc": acc, "n": n, "prev": prev_acc,
                      "diff": (acc - prev_acc) if prev_acc is not None else None})
    board.sort(key=lambda r: (-r["acc"], r["uid"]))
    improved = [b for b in board if b["diff"] is not None and b["diff"] > 0]
    improved.sort(key=lambda r: (-r["diff"], r["uid"]))
    return board[:limit], improved[:3]


def _name_of(uid):
    row = _one("SELECT name FROM registrations WHERE user_id=?", (int(uid),))
    return (row["name"] if row and row["name"] else "طالب")


def accuracy_board_text(uid=0, days=7, min_answers=10):
    top, improved = accuracy_board(days, min_answers)
    lines = ["🏆 <b>ترتيب الدقة</b> — آخر %d يوم" % days, ""]
    if not top:
        lines.append("مفيش حد جاوب %d سؤال على الأقل في الفترة دي." % min_answers)
        lines.append("حلّ شوية أسئلة وهتلاقي اسمك هنا.")
        return "\n".join(lines)
    for i, r in enumerate(top, 1):
        medal = ["🥇", "🥈", "🥉"][i - 1] if i <= 3 else "%d." % i
        lines.append("%s <b>%s</b> — %d%% (%d سؤال)" % (
            medal, esc(_name_of(r["uid"])), int(round(r["acc"])), r["n"]))
    if improved:
        lines.append("")
        lines.append("<b>أكتر واحد اتحسن:</b>")
        for r in improved:
            lines.append("• %s +%d نقطة (%d%% ← %d%%)" % (
                esc(_name_of(r["uid"])), int(round(r["diff"])),
                int(round(r["prev"])), int(round(r["acc"]))))
    if uid:
        mine = None
        for r in top:
            if r["uid"] == int(uid):
                mine = r
                break
        lines.append("")
        if mine:
            lines.append("👤 دقتك: <b>%d%%</b> — إنت في القايمة." % int(round(mine["acc"])))
        else:
            cur = _attempt_stats(_attempt_window(days)).get(int(uid))
            if cur and cur[0]:
                lines.append("👤 دقتك: <b>%d%%</b> من %d سؤال — محتاج %d سؤال عشان تدخل الترتيب." % (
                    int(round(100.0 * cur[1] / cur[0])), cur[0], min_answers))
            else:
                lines.append("👤 لسه مفيش إجابات منك الفترة دي.")
    return "\n".join(lines)


def my_accuracy_text(uid, days=7, min_answers=5):
    """دقتك الأسبوع ده مقابل اللي فات + أفضل مستوياتك وأضعفها."""
    cur_n, cur_c = _attempt_stats(_attempt_window(days)).get(int(uid), (0, 0))
    prev_n, prev_c = _attempt_stats(_attempt_window(days, days)).get(int(uid), (0, 0))
    lines = ["📊 <b>دقتك</b> — آخر %d يوم" % days, ""]
    if not cur_n:
        lines.append("مفيش إجابات مسجلة الأسبوع ده.")
        lines.append("ابدأ من تحدي اليوم أو أي مستوى.")
        return "\n".join(lines)
    cur = 100.0 * cur_c / cur_n
    lines.append("الأسئلة: <b>%d</b> · صح: <b>%d</b> · دقة: <b>%d%%</b>" % (
        cur_n, cur_c, int(round(cur))))
    if prev_n:
        prev = 100.0 * prev_c / prev_n
        diff = cur - prev
        arrow = "⬆️" if diff > 0 else ("⬇️" if diff < 0 else "➡️")
        lines.append("الأسبوع اللي فات: %d%% — %s %+d نقطة" % (int(round(prev)), arrow, int(round(diff))))
    _wa, _wb = _attempt_window(days)
    rows = _all(
        "SELECT level, COUNT(*) n, COALESCE(SUM(correct),0) c FROM attempts "
        "WHERE user_id=? AND created>=? AND created<? GROUP BY level ORDER BY level",
        (int(uid), _wa, _wb))
    rated = [(int(r["level"]), int(r["n"]), 100.0 * int(r["c"] or 0) / int(r["n"]))
             for r in rows if int(r["n"] or 0) >= 3]
    if rated:
        best = max(rated, key=lambda x: x[2])
        worst = min(rated, key=lambda x: x[2])
        lines.append("")
        lines.append("أقوى مستوى: <b>م%d</b> (%d%%)" % (best[0], int(round(best[2]))))
        if worst[0] != best[0]:
            lines.append("أضعف مستوى: <b>م%d</b> (%d%%) — ابدأ بيه." % (
                worst[0], int(round(worst[2]))))
    return "\n".join(lines)

# ------------------------------------------------------------------ واجبات المشرف
ASSIGN_DDL = """CREATE TABLE IF NOT EXISTS px_assignments(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    level INTEGER NOT NULL,
    from_lesson INTEGER NOT NULL,
    to_lesson INTEGER NOT NULL,
    due TEXT DEFAULT '',
    note TEXT DEFAULT '',
    created TEXT DEFAULT CURRENT_TIMESTAMP)"""


def assign_table():
    _exec(ASSIGN_DDL)


def create_assignment(level, from_lesson, to_lesson, due="", note=""):
    assign_table()
    level, from_lesson, to_lesson = int(level), int(from_lesson), int(to_lesson)
    if from_lesson > to_lesson:
        from_lesson, to_lesson = to_lesson, from_lesson
    if level < 1 or from_lesson < 1:
        return None, "اكتب المستوى والدروس صح: /assign 3 1-5"
    _exec("INSERT INTO px_assignments(level, from_lesson, to_lesson, due, note) "
          "VALUES(?,?,?,?,?)", (level, from_lesson, to_lesson, str(due or "")[:10], str(note or "")[:120]))
    row = _one("SELECT id FROM px_assignments ORDER BY id DESC LIMIT 1")
    return int(row["id"]) if row else None, "تمام"


def list_assignments(active_only=True):
    assign_table()
    rows = _all("SELECT id, level, from_lesson, to_lesson, due, note, created "
                "FROM px_assignments ORDER BY id DESC")
    if not active_only:
        return rows
    t = today().isoformat()
    return [r for r in rows if not (r["due"] or "") or str(r["due"]) >= t]


def assignment_lessons(a):
    return max(0, int(a["to_lesson"]) - int(a["from_lesson"]) + 1)


def assignment_progress(uid, a):
    """كام درس خلصهم الطالب من نطاق الواجب (الدروس بترتيبها)."""
    try:
        seen = db.lessons_seen_all(int(uid)).get(int(a["level"]), 0)
    except Exception:  # noqa: BLE001
        seen = 0
    done = max(0, min(int(a["to_lesson"]), int(seen)) - int(a["from_lesson"]) + 1)
    total = assignment_lessons(a)
    return max(0, min(done, total)), total


def homework_text(uid):
    rows = list_assignments()
    lines = ["📝 <b>واجباتك</b>", ""]
    if not rows:
        lines.append("مفيش واجب مطلوب منك دلوقتي — ذاكر براحتك.")
        lines.append("ابدأ من: /next")
        return "\n".join(lines)
    pending = 0
    for a in rows:
        done, total = assignment_progress(uid, a)
        bar_txt = "█" * int(round(8 * done / total)) + "░" * (8 - int(round(8 * done / total))) if total else ""
        head = "مستوى %d — دروس %d→%d" % (a["level"], a["from_lesson"], a["to_lesson"])
        if a["due"]:
            head += " · تسليم %s" % str(a["due"])[5:]
        mark = "✅" if done >= total else ("🟡" if done else "⚪")
        lines.append("%s <b>%s</b>" % (mark, head))
        lines.append("   %s %d/%d" % (bar_txt, done, total))
        if a["note"]:
            lines.append("   <i>%s</i>" % esc(str(a["note"])[:90]))
        if done < total:
            pending += 1
    lines.append("")
    if pending:
        lines.append("فاضل <b>%d</b> واجب — ابدأ من «كمّل من حيث وقفت»." % pending)
    else:
        lines.append("✅ خلّصت كل الواجبات — تحفة.")
    return "\n".join(lines)


def assign_report_text():
    """تقرير المشرف: كل واجب وكام طالب خلّصه."""
    rows = list_assignments()
    lines = ["📋 <b>تقرير الواجبات</b>", ""]
    if not rows:
        lines.append("مفيش واجبات. اعمل واحد: <code>/assign 3 1-5</code>")
        return "\n".join(lines)
    students = _all("SELECT user_id FROM students")
    total_students = len(students)
    for a in rows:
        finished = 0
        started = 0
        for st_row in students:
            done, total = assignment_progress(int(st_row["user_id"]), a)
            if total and done >= total:
                finished += 1
            elif done:
                started += 1
        head = "مستوى %d — دروس %d→%d" % (a["level"], a["from_lesson"], a["to_lesson"])
        if a["due"]:
            head += " · تسليم %s" % str(a["due"])[5:]
        lines.append("• <b>%s</b>" % head)
        lines.append("   خلّصوا: <b>%d</b> · بدأوا: %d · لسه: %d (من %d طالب)" % (
            finished, started, max(0, total_students - finished - started), total_students))
    lines.append("")
    lines.append("واجب جديد: <code>/assign 3 1-5 2027-01-02</code>")
    return "\n".join(lines)


def close_assignment(aid):
    assign_table()
    _exec("DELETE FROM px_assignments WHERE id=?", (int(aid),))
    return "اتمسح الواجب %d." % int(aid)

# ------------------------------------------------------------------ سجل الأخطاء وجودة الأسئلة
def error_rows(days=7, limit=60):
    since = (now() - dt.timedelta(days=days)).strftime("%Y-%m-%d %H:%M:%S")
    return _all("SELECT data, ts, user_id FROM px_events WHERE kind='error' AND ts>=? "
                "ORDER BY id DESC LIMIT ?", (since, limit))


def errors_text(days=7):
    """آخر أخطاء البوت مجمّعة بالنوع — للمشرف عشان يعرف فيه إيه بايظ."""
    rows = error_rows(days)
    lines = ["🐞 <b>سجل أخطاء البوت</b> — آخر %d يوم" % days, ""]
    if not rows:
        lines.append("✅ مفيش أخطاء مسجلة.")
        return "\n".join(lines)
    counts = {}
    last_ts = {}
    for r in rows:
        key = str(r["data"] or "?")
        counts[key] = counts.get(key, 0) + 1
        if key not in last_ts:
            last_ts[key] = str(r["ts"] or "")
    lines.append("إجمالي: <b>%d</b> خطأ في <b>%d</b> نوع." % (len(rows), len(counts)))
    lines.append("")
    for key, n in sorted(counts.items(), key=lambda kv: -kv[1])[:8]:
        lines.append("• <code>%s</code> — <b>%d</b> مرة · آخرها %s" % (
            esc(key[:60]), n, (last_ts.get(key) or "")[5:16]))
    lines.append("")
    lines.append("مسح السجل: <code>/errors clear</code>")
    return "\n".join(lines)


def clear_errors():
    _exec("DELETE FROM px_events WHERE kind='error'")
    return "🧹 اتمسح سجل الأخطاء."


def quality_text(limit=7):
    """أصعب الأسئلة على الطلاب والمستويات اللي فيها أخطاء متراكمة — لمراجعة المحتوى."""
    rows = _all(
        "SELECT level, qidx, COUNT(*) n, COALESCE(SUM(hits),0) h FROM mistakes "
        "WHERE mastered=0 GROUP BY level, qidx ORDER BY h DESC, n DESC LIMIT ?", (limit,))
    lines = ["🔍 <b>جودة الأسئلة</b>", ""]
    if not rows:
        lines.append("مفيش أخطاء مسجلة على أسئلة معينة لسه.")
    else:
        lines.append("<b>أصعب الأسئلة (أكتر غلطات):</b>")
        lines.append("<i>افتح أي سؤال: /q مستوى سؤال</i>")
        for r in rows:
            lines.append("• م%d سؤال %d — %d طالب · %d غلطة" % (
                int(r["level"]), int(r["qidx"]), int(r["n"]), int(r["h"])))
    reps = question_reports()
    if reps:
        lines.append("")
        lines.append("<b>بلاغات الطلاب عن أسئلة:</b>")
        for r in reps:
            key = str(r["data"] or "")
            lines.append("• سؤال <code>%s</code> — %d بلاغ من %d طالب · <code>/q %s</code>" % (
                esc(key), int(r["n"]), int(r["u"]), esc(key.replace(":", " "))))
    lv = _all(
        "SELECT level, COUNT(DISTINCT user_id) u, COALESCE(SUM(hits),0) h FROM mistakes "
        "WHERE mastered=0 GROUP BY level ORDER BY h DESC LIMIT 5")
    if lv:
        lines.append("")
        lines.append("<b>مستويات محتاجة مراجعة في المحتوى:</b>")
        for r in lv:
            lines.append("• مستوى %d — %d طالب · %d غلطة" % (
                int(r["level"]), int(r["u"]), int(r["h"])))
    return "\n".join(lines)


def assignment_reminders():
    """[(uid, نص)] — تذكير بالواجب قبل التسليم بيوم، يوم التسليم، وبعد ما يعدّي."""
    out = []
    rows = list_assignments(active_only=False)
    if not rows:
        return out
    t = today()
    for a in rows:
        due = str(a["due"] or "")
        if not due:
            continue
        try:
            d = dt.date.fromisoformat(due)
        except ValueError:
            continue
        left = (d - t).days
        if left not in (1, 0, -1):
            continue
        key = "assignrem:%d:%s:%d" % (int(a["id"]), due, left)
        if meta_get(key, ""):
            continue
        meta_set(key, "1")
        if left > 0:
            head = "⏳ <b>فاضل يوم على تسليم الواجب</b>"
        elif left == 0:
            head = "⏳ <b>النهارده آخر يوم في الواجب</b>"
        else:
            head = "⚠️ <b>واجبك عدّى معاده</b> — كمّله عشان متتأخرش"
        for srow in _all("SELECT user_id FROM students"):
            uid = int(srow["user_id"])
            done, total = assignment_progress(uid, a)
            if total and done >= total:
                continue
            text = ("%s\n\nمستوى %d — دروس %d→%d\nعملت <b>%d</b> من <b>%d</b>.\n\n"
                    "افتح /homework وتعالى نخلّصه." % (
                        head, int(a["level"]), int(a["from_lesson"]), int(a["to_lesson"]),
                        done, total))
            out.append((uid, text))
    return out


def next_pending_assignment(uid):
    """أقرب واجب لسه فيه شغل: (الواجب, الدرس الجاي, عمل كام, الإجمالي) أو None."""
    best = None
    for a in list_assignments():
        done, total = assignment_progress(uid, a)
        if not total or done >= total:
            continue
        try:
            seen = db.lessons_seen_all(int(uid)).get(int(a["level"]), 0)
        except Exception:  # noqa: BLE001
            seen = 0
        nxt = max(int(a["from_lesson"]), int(seen) + 1)
        if nxt > int(a["to_lesson"]):
            nxt = int(a["to_lesson"])
        cand = (a, nxt, done, total)
        if best is None:
            best = cand
            continue
        b = best[0]
        if (a["due"] or "9999") < (b["due"] or "9999"):
            best = cand
    return best


def report_question(uid, level, qidx):
    """بلاغ طالب إن سؤال فيه مشكلة — بيتسجل ويتعرض للمشرف في /quality."""
    try:
        level = int(level)
        qidx = int(qidx)
    except (TypeError, ValueError):
        return "حصلت مشكلة — جرّب تاني."
    note_event(int(uid), "qreport", "%d:%d" % (level, qidx))
    return "✅ وصلني — شكرًا! المشرف هيراجع السؤال ده."


def question_reports(limit=6):
    """أكتر الأسئلة اللي الطلاب بلّغوا عنها."""
    return _all(
        "SELECT data, COUNT(*) n, COUNT(DISTINCT user_id) u FROM px_events "
        "WHERE kind='qreport' GROUP BY data ORDER BY n DESC, data LIMIT ?", (int(limit),))


def question_text(level, qidx):
    """تفاصيل سؤال من المحتوى + إحصائيات الطلاب عليه (للمشرف)."""
    try:
        level = int(level)
        qidx = int(qidx)
    except (TypeError, ValueError):
        return "اكتب كده: <code>/q 2 3</code> (مستوى ٢ سؤال ٣)"
    try:
        quiz = C.level(level)["quiz"]
        q = quiz[qidx - 1]
    except (KeyError, IndexError, TypeError):
        return "مفيش سؤال رقم %d في المستوى %d." % (qidx, level)
    lines = ["❓ <b>م%d — سؤال %d</b>" % (level, qidx), ""]
    lines.append(esc(str(q.get("q") or "")))
    lines.append("")
    answer = int(q.get("answer", -1) or 0)
    for i, opt in enumerate(q.get("options") or [], 1):
        mark = "✅" if (i - 1) == answer else "•"
        lines.append("%s %s" % (mark, esc(str(opt)[:120])))
    why = str(q.get("why") or "")
    if why:
        lines.append("")
        lines.append("<i>%s</i>" % esc(why[:300]))
    wrong = _one("SELECT COUNT(*) n, COALESCE(SUM(hits),0) h FROM mistakes "
                 "WHERE level=? AND qidx=?", (level, qidx - 1)) or {}
    ans = _one("SELECT COUNT(*) n, COALESCE(SUM(correct),0) c FROM quiz_answers "
               "WHERE level=? AND qidx=?", (level, qidx - 1)) or {}
    lines.append("")
    lines.append("غلطوا فيها: <b>%d</b> طالب (%d غلطة) · جاوبوها صح: <b>%d</b>" % (
        int(wrong.get("n") or 0), int(wrong.get("h") or 0), int(ans.get("c") or 0)))
    return "\n".join(lines)


def pending_assignments(uid):
    """عدد الواجبات اللي لسه فيها شغل للطالب."""
    n = 0
    for a in list_assignments():
        done, total = assignment_progress(uid, a)
        if total and done < total:
            n += 1
    return n


def assignment_summary_line():
    """سطر مختصر عن الواجبات لتقرير المشرف."""
    rows = list_assignments()
    if not rows:
        return ""
    students = _all("SELECT user_id FROM students")
    total_students = len(students)
    finished = 0
    for a in rows:
        for srow in students:
            done, total = assignment_progress(int(srow["user_id"]), a)
            if total and done >= total:
                finished += 1
    possible = len(rows) * total_students
    return "📋 واجبات شغالة: <b>%d</b> — اتسلم <b>%d</b> من %d استحقاق." % (
        len(rows), finished, possible)


def assignment_completion_awards():
    """[(uid, نص)] — واجبات خلصت جديدة: XP + تهنئة (مرة واحدة لكل طالب وواجب)."""
    out = []
    t = today().isoformat()
    for a in list_assignments(active_only=False):
        for srow in _all("SELECT user_id FROM students"):
            uid = int(srow["user_id"])
            done, total = assignment_progress(uid, a)
            if not total or done < total:
                continue
            key = "assigndone:%d:%d" % (int(a["id"]), uid)
            if meta_get(key, ""):
                continue
            meta_set(key, t)
            try:
                db.add_xp(uid, 30)
            except Exception:  # noqa: BLE001
                pass
            out.append((uid, "🎉 <b>خلّصت واجب مستوى %d</b> (دروس %d→%d)\n+30 XP — كده تمام!" % (
                int(a["level"]), int(a["from_lesson"]), int(a["to_lesson"]))))
    return out


def assignment_detail_text(aid):
    """تفاصيل واجب واحد: كل طالب وعمل كام من كام."""
    rows = [r for r in list_assignments(active_only=False) if int(r["id"]) == int(aid)]
    if not rows:
        return "مفيش واجب بالرقم ده — /assign يعرض كل الواجبات."
    a = rows[0]
    lines = ["📋 <b>واجب #%d</b> — مستوى %d دروس %d→%d" % (
        int(a["id"]), int(a["level"]), int(a["from_lesson"]), int(a["to_lesson"])), ""]
    if a["due"]:
        lines.append("التسليم: <b>%s</b>" % a["due"])
    if a["note"]:
        lines.append("ملاحظة: <i>%s</i>" % esc(str(a["note"])[:90]))
    students = _all(
        "SELECT s.user_id, COALESCE(NULLIF(s.full_name,''), s.username, 'طالب') AS name "
        "FROM students s")
    data = []
    for srow in students:
        done, total = assignment_progress(int(srow["user_id"]), a)
        data.append((done, total, str(srow["name"] or "طالب"), int(srow["user_id"])))
    if not data:
        lines.append("")
        lines.append("مفيش طلاب مسجلين لسه.")
        return "\n".join(lines)
    data.sort(key=lambda x: (x[0] - x[1], x[2]))
    finished = sum(1 for d in data if d[1] and d[0] >= d[1])
    late = 0
    try:
        due_passed = bool(a["due"]) and str(a["due"]) < today().isoformat()
    except (TypeError, ValueError):
        due_passed = False
    lines.append("")
    lines.append("خلّصوا: <b>%d</b> من <b>%d</b> طالب." % (finished, len(data)))
    lines.append("")
    for done, total, name, _uid in data[:15]:
        if total and done >= total:
            mark = "✅"
        elif due_passed:
            mark = "⏰"
            late += 1
        else:
            mark = "🟡" if done else "⚪"
        lines.append("%s %s — %d/%d" % (mark, esc(name), done, total))
    if late:
        lines.append("")
        lines.append("⏰ <b>%d</b> طالب عدّى عليهم التسليم — <code>/nudge رقم_الطالب</code>" % late)
    if len(data) > 15:
        lines.append("<i>و%d طالب كمان.</i>" % (len(data) - 15))
    lines.append("")
    lines.append("تشجيع لمتأخر: <code>/nudge رقم_الطالب</code>")
    return "\n".join(lines)

# ------------------------------------------------------------------ طلاب محتاجين متابعة
NUDGE_COOLDOWN_H = 12


def at_risk_students(days=3, limit=12):
    """طلاب محتاجين متابعة من المشرف، الأهم الأول: غياب، دقة واطية، أخطاء متراكمة."""
    t = today()
    rows = _all(
        "SELECT s.user_id, COALESCE(NULLIF(s.full_name,''), s.username, 'طالب') AS name, "
        "s.last_active, s.last_level, s.streak, "
        "(SELECT COUNT(*) FROM quiz_answers q WHERE q.user_id=s.user_id) AS qn, "
        "(SELECT COALESCE(SUM(q.correct),0) FROM quiz_answers q WHERE q.user_id=s.user_id) AS ok, "
        "(SELECT COUNT(*) FROM mistakes m WHERE m.user_id=s.user_id AND m.mastered=0) AS miss "
        "FROM students s"
    )
    out = []
    for r in rows:
        uid = int(r["user_id"])
        last = str(r["last_active"] or "")[:10]
        gap = None
        if last:
            try:
                gap = (t - dt.date.fromisoformat(last)).days
            except ValueError:
                gap = None
        qn, ok = int(r["qn"] or 0), int(r["ok"] or 0)
        acc = (ok / qn) if qn else None
        miss = int(r["miss"] or 0)
        reasons = []
        weight = 0
        if gap is None:
            reasons.append("مفيش نشاط مسجل")
            weight += 2
        elif gap >= days:
            reasons.append("غايب %d يوم" % gap)
            weight += min(10, gap)
        if qn == 0 and (gap is None or gap >= 2):
            reasons.append("لسه مابدأش يحل")
            weight += 3
        elif acc is not None and qn >= 8 and acc < 0.5:
            reasons.append("دقته %d%%" % int(round(acc * 100)))
            weight += 4
        if miss >= 5:
            reasons.append("%d غلطة متراكمة" % miss)
            weight += 2
        if not reasons:
            continue
        out.append({"uid": uid, "name": str(r["name"] or "طالب"), "gap": gap, "acc": acc,
                    "miss": miss, "level": int(r["last_level"] or 1),
                    "streak": int(r["streak"] or 0), "reasons": reasons, "weight": weight})
    out.sort(key=lambda x: (-x["weight"], x["uid"]))
    return out[:limit]


def risk_text(limit=8):
    rows = at_risk_students(limit=limit)
    lines = ["🆘 <b>طلاب محتاجين متابعة</b>", ""]
    if not rows:
        lines.append("✅ مفيش حد محتاج متابعة دلوقتي — الكل ماشي.")
        return "\n".join(lines)
    for r in rows:
        lines.append("• <b>%s</b> (<code>%d</code>) — %s" % (
            esc(r["name"]), r["uid"], " · ".join(r["reasons"])))
    lines.append("")
    lines.append("ابعت تشجيع: <code>/nudge 123456789</code>")
    lines.append("برسالة منك: <code>/nudge 123456789 كمّل يا بطل</code>")
    return "\n".join(lines)


def nudge_message(uid, note=""):
    """رسالة تشجيع مخصصة لطالب واحد — None لو الطالب مش موجود."""
    row = _one(
        "SELECT COALESCE(NULLIF(full_name,''), username, 'يا بطل') AS name, last_level, streak "
        "FROM students WHERE user_id=?", (int(uid),))
    if not row:
        return None
    name = str(row["name"] or "يا بطل").split()[0]
    lvl = int(row["last_level"] or 1)
    streak = int(row["streak"] or 0)
    parts = ["👋 أهلاً %s!" % esc(name)]
    if note:
        parts.append(esc(str(note)[:200]))
    else:
        parts.append("وحشتنا في كوريو — لسه فاضل شغل بسيط في مستوى <b>%d</b>." % lvl)
    if streak:
        parts.append("سلسلتك: <b>%d</b> يوم — متكسرهاش 💪" % streak)
    parts.append("اضغط «كمّل» وتعالى نخلّص اللي فاضل.")
    return "\n".join(parts)


def nudge_cooldown_left(uid, hours=NUDGE_COOLDOWN_H):
    """كام دقيقة فاضلة قبل ما ينفع أبعتله تاني."""
    raw = meta_get("nudged:%d" % int(uid), "")
    if not raw:
        return 0
    try:
        when = dt.datetime.fromisoformat(raw)
    except ValueError:
        return 0
    left = (when + dt.timedelta(hours=hours)) - now()
    return max(0, int(left.total_seconds() // 60))


def mark_nudged(uid):
    meta_set("nudged:%d" % int(uid), now().isoformat(timespec="seconds"))

# ------------------------------------------------------------------ إشعارات ذكية
def nudge_targets():
    """[(uid, نص, كيبورد)] — تذكيرات حقيقية مبنية على حالة كل طالب."""
    t = today()
    hour = now().hour
    out = []
    rows = _all(
        "SELECT s.user_id, s.last_active, s.streak, s.reminders, r.name "
        "FROM students s JOIN registrations r ON r.user_id=s.user_id"
    )
    for r in rows:
        uid = int(r["user_id"])
        if int(r.get("reminders") or 0) == 0:
            continue
        if blocked_reason(uid):
            continue
        if in_quiet(uid):
            continue
        last = r.get("last_active") or ""
        gap = None
        if last:
            try:
                gap = (t - dt.date.fromisoformat(str(last))).days
            except ValueError:
                gap = None
        if gap == 1 and hour >= 20:
            out.append((
                uid,
                "🔥 سلسلتك على المحك!\n"
                f"فاتك النهارده لسه — سؤال واحد من تحدي اليوم يكفي تحافظ على {int(r.get('streak') or 0)} يوم.",
                InlineKeyboardMarkup([[InlineKeyboardButton("🎯 ابدأ التحدي", callback_data="px:daily")]]),
            ))
        elif gap is not None and gap >= 3:
            seen = _one(
                "SELECT value FROM px_meta WHERE key=?",
                (f"nudge:{uid}",),
            )
            last_nudge = seen["value"] if seen else ""
            if last_nudge == t.isoformat():
                continue
            meta_set(f"nudge:{uid}", t.isoformat())
            out.append((
                uid,
                f"👋 وحشتنا يا {esc(r['name'] or 'بطل')}!\n"
                f"بقالك {gap} يوم مفتحتش البوت. ٥ دقايق النهارده ترجّعك على الطريق.",
                InlineKeyboardMarkup([[InlineKeyboardButton("▶️ كمّل من حيث وقفت", callback_data="resume")]]),
            ))
        elif gap == 0 and 10 <= hour <= 12:
            row = daily_row(uid, create=False)
            if not row or not row.get("done"):
                out.append((
                    uid,
                    "🎯 تحدي النهارده نزل!\n٥ أسئلة سريعة و XP زيادة لو جاوبت كله صح.",
                    InlineKeyboardMarkup([[InlineKeyboardButton("🎯 العب التحدي", callback_data="px:daily")]]),
                ))
    return out


def weekly_report_targets():
    out = []
    for r in _all(
        "SELECT s.user_id FROM students s JOIN registrations r ON r.user_id=s.user_id "
        "WHERE s.reminders=1 AND s.last_active>=?",
        ((today() - dt.timedelta(days=13)).isoformat(),),
    ):
        uid = int(r["user_id"])
        if blocked_reason(uid):
            continue
        out.append((uid, week_text(uid)))
    return out


def rollover_league():
    """يقفل أسبوع البطولة: يسجّل الفايزين ويمنح تجميد للثلاثة الأوائل."""
    prev = week_key(today() - dt.timedelta(days=7))
    rows = _all(
        "SELECT l.user_id, l.points, r.name FROM px_league l "
        "LEFT JOIN registrations r ON r.user_id=l.user_id "
        "WHERE l.week=? ORDER BY l.points DESC LIMIT 3",
        (prev,),
    )
    if not rows:
        return None
    names = [r["name"] or "طالب" for r in rows]
    meta_set("league_last_winners", json.dumps({"week": prev, "top": names}, ensure_ascii=False))
    for r in rows:
        grant_freezes(int(r["user_id"]), 1)
    note_event(0, "league_rollover", prev)
    return prev, names



# ------------------------------------------------------------------ جلسة مذاكرة (مؤقت)
FOCUS_CHOICES = [25, 45, 60]
FOCUS_XP = {25: 15, 45: 27, 60: 36}


def focus_row(uid):
    return _one(
        "SELECT * FROM px_focus WHERE user_id=? AND state='live' ORDER BY id DESC LIMIT 1",
        (int(uid),),
    )


def focus_left(uid) -> int:
    row = focus_row(uid)
    if not row:
        return 0
    end = _parse_ts(row.get("ends"))
    if not end:
        return 0
    return max(0, int((end - now()).total_seconds() // 60) + 1)


def focus_stats(uid) -> dict:
    uid = int(uid)
    day = today().isoformat()
    week = (today() - dt.timedelta(days=6)).isoformat()
    # px_focus.started بيتكتب بتوقيت القاهرة (now()) مش UTC
    d = _one("SELECT COALESCE(SUM(minutes),0) m, COUNT(*) n FROM px_focus "
             "WHERE user_id=? AND state='done' AND substr(started,1,10)=?", (uid, day)) or {}
    w = _one("SELECT COALESCE(SUM(minutes),0) m FROM px_focus WHERE user_id=? AND state='done' "
             "AND substr(started,1,10)>=?", (uid, week)) or {}
    a = _one("SELECT COALESCE(SUM(minutes),0) m, COUNT(*) n FROM px_focus "
             "WHERE user_id=? AND state='done'", (uid,)) or {}
    return {
        "today": int(d.get("m") or 0),
        "sessions_today": int(d.get("n") or 0),
        "week": int(w.get("m") or 0),
        "total": int(a.get("m") or 0),
        "sessions": int(a.get("n") or 0),
    }


def focus_start(uid, minutes=25):
    uid = int(uid)
    try:
        minutes = int(minutes)
    except (TypeError, ValueError):
        minutes = 25
    if minutes not in FOCUS_CHOICES:
        minutes = 25
    old = focus_row(uid)
    if old:
        _exec("UPDATE px_focus SET state='cancelled' WHERE id=?", (int(old["id"]),))
    start = now()
    end = start + dt.timedelta(minutes=minutes)
    _exec(
        "INSERT INTO px_focus(user_id,minutes,started,ends,state) VALUES(?,?,?,?, 'live')",
        (uid, minutes, start.isoformat(timespec="seconds"), end.isoformat(timespec="seconds")),
    )
    _HOME_CACHE.pop(uid, None)
    note_event(uid, "focus_start", str(minutes))
    text = (
        "⏱ <b>جلسة مذاكرة %d دقيقة بدأت</b>\n\n"
        "سيب الموبايل بعيد وركّز في درس واحد بس.\n"
        "هبعتلك أول ما الوقت يخلص، وتاخد <b>%d XP</b>.\n\n"
        "لو قفلتها بدري مفيش نقاط."
    ) % (minutes, FOCUS_XP[minutes])
    kb = InlineKeyboardMarkup(
        [
            [InlineKeyboardButton("❌ إلغاء الجلسة", callback_data="px:focus:off")],
            [InlineKeyboardButton("🏠 الرئيسية", callback_data="home")],
        ]
    )
    return text, kb


def focus_cancel(uid):
    uid = int(uid)
    row = focus_row(uid)
    if not row:
        return "مفيش جلسة شغالة دلوقتي.", _home_kb()
    _exec("UPDATE px_focus SET state='cancelled' WHERE id=?", (int(row["id"]),))
    note_event(uid, "focus_cancel", str(row.get("minutes")))
    return (
        "❌ قفلت جلسة %d دقيقة من غير نقاط.\nجرّب تاني لما تكون فاضي تمامًا." % int(row["minutes"]),
        InlineKeyboardMarkup(
            [
                [InlineKeyboardButton("⏱ جلسة جديدة", callback_data="px:focus")],
                [InlineKeyboardButton("🏠 الرئيسية", callback_data="home")],
            ]
        ),
    )


def focus_text(uid):
    uid = int(uid)
    s = focus_stats(uid)
    live = focus_row(uid)
    lines = ["⏱ <b>جلسة مذاكرة</b>"]
    if live:
        lines.append(
            "\nشغالة دلوقتي: <b>%d دقيقة</b> — فاضل <b>%d دقيقة</b>."
            % (int(live["minutes"]), focus_left(uid))
        )
    else:
        lines.append("\nاختار المدة، وأنا هحاسبك على التركيز.")
    lines.append("\nالنهارده: <b>%d دقيقة</b> في %d جلسة" % (s["today"], s["sessions_today"]))
    lines.append("الأسبوع: <b>%d دقيقة</b> · الإجمالي: <b>%d دقيقة</b> في %d جلسة"
                 % (s["week"], s["total"], s["sessions"]))
    _fg = focus_goal_line(uid)
    if _fg:
        lines.append(_fg)
    lines.append("\n٢٥ دقيقة = ١٥ XP · ٤٥ = ٢٧ XP · ٦٠ = ٣٦ XP")
    rows = [[
        InlineKeyboardButton("⏱ ٢٥ دقيقة", callback_data="px:focus:25"),
        InlineKeyboardButton("⏱ ٤٥ دقيقة", callback_data="px:focus:45"),
    ], [
        InlineKeyboardButton("⏱ ٦٠ دقيقة", callback_data="px:focus:60"),
        InlineKeyboardButton("🏠 الرئيسية", callback_data="home"),
    ]]
    if live:
        rows.insert(0, [InlineKeyboardButton("❌ إلغاء الجلسة", callback_data="px:focus:off")])
    return "\n".join(lines), InlineKeyboardMarkup(rows)


def focus_scan():
    """بيقفل الجلسات اللي وقتها خلص ويرجّع رسالة لكل طالب (مرة واحدة).

    لو الطالب في ساعات هدوء، النقاط بتتحسب والرسالة بتتأجل لحد ما الهدوء يخلص.
    """
    due = _all(
        "SELECT * FROM px_focus WHERE state='live' AND ends<=? ORDER BY id",
        (now().isoformat(timespec="seconds"),),
    )
    for row in due:
        uid = int(row["user_id"])
        minutes = int(row["minutes"] or 25)
        xp = FOCUS_XP.get(minutes, 15)
        _exec("UPDATE px_focus SET state='done', xp=?, notified=0 WHERE id=?", (xp, int(row["id"])))
        award(uid, xp, "focus", str(minutes))
        badges_check(uid)
        _HOME_CACHE.pop(uid, None)

    out = []
    for row in _all("SELECT * FROM px_focus WHERE state='done' AND notified=0 ORDER BY id LIMIT 50"):
        uid = int(row["user_id"])
        if in_quiet(uid) or blocked_reason(uid):
            continue
        minutes = int(row["minutes"] or 25)
        xp = int(row["xp"] or FOCUS_XP.get(minutes, 15))
        _exec("UPDATE px_focus SET notified=1 WHERE id=?", (int(row["id"]),))
        st = focus_stats(uid)
        text = (
            "✅ <b>خلصت %d دقيقة مذاكرة</b>\n\n+%d XP\n"
            "النهارده: <b>%d دقيقة</b> · الأسبوع: <b>%d دقيقة</b>"
        ) % (minutes, xp, st["today"], st["week"])
        out.append((uid, text, InlineKeyboardMarkup(
            [[InlineKeyboardButton("⏱ جلسة تانية", callback_data="px:focus")],
             [InlineKeyboardButton("🏠 الرئيسية", callback_data="home")]])))
    return out


# ------------------------------------------------------------------ أوسمة
BADGES = [
    ("first_lesson", "🎓 أول درس", lambda d: d["lessons"], 1),
    ("lessons10", "📚 ١٠ دروس", lambda d: d["lessons"], 10),
    ("lessons25", "📚 ٢٥ درس", lambda d: d["lessons"], 25),
    ("streak3", "🔥 سلسلة ٣ أيام", lambda d: d["best"], 3),
    ("streak7", "🔥 سلسلة ٧ أيام", lambda d: d["best"], 7),
    ("streak30", "🔥🔥 سلسلة ٣٠ يوم", lambda d: d["best"], 30),
    ("xp100", "⭐ ١٠٠ XP", lambda d: d["xp"], 100),
    ("xp500", "🌟 ٥٠٠ XP", lambda d: d["xp"], 500),
    ("lvl3", "📘 وصلت مستوى ٣", lambda d: d["level"], 3),
    ("lvl5", "📗 وصلت مستوى ٥", lambda d: d["level"], 5),
    ("srs20", "🃏 ٢٠ مراجعة", lambda d: d["srs"], 20),
    ("mock3", "⏱ ٣ امتحانات محاكاة", lambda d: d["mocks"], 3),
    ("focus60", "🧠 ساعة مذاكرة", lambda d: d["focus"], 60),
    ("daily5", "🎯 ٥ أيام تحدي", lambda d: d["dailies"], 5),
    ("invite1", "🎁 دعوت صاحبك", lambda d: d["invites"], 1),
]


def _badge_data(uid) -> dict:
    uid = int(uid)
    st = db.get_student(uid) or {}
    seen = db.lessons_seen_all(uid) or {}
    srs = _one("SELECT COUNT(*) n FROM px_srs WHERE user_id=? AND reps>0", (uid,)) or {}
    mocks = _one("SELECT COUNT(*) n FROM px_mock WHERE user_id=? AND state='done'", (uid,)) or {}
    dailies = _one("SELECT COUNT(*) n FROM px_daily WHERE user_id=? AND done IS NOT NULL", (uid,)) or {}
    focus = _one("SELECT COALESCE(SUM(minutes),0) n FROM px_focus WHERE user_id=? AND state='done'",
                 (uid,)) or {}
    return {
        "xp": int(db.xp_of(uid) or 0),
        "best": int(st.get("best_streak") or st.get("streak") or 0),
        "streak": int(st.get("streak") or 0),
        "lessons": sum(int(v or 0) for v in seen.values()),
        "level": int(reached_level(uid) or 1),
        "srs": int(srs.get("n") or 0),
        "mocks": int(mocks.get("n") or 0),
        "dailies": int(dailies.get("n") or 0),
        "focus": int(focus.get("n") or 0),
        "invites": int(invite_count(uid) or 0),
    }


def badges_progress(uid) -> list:
    uid = int(uid)
    data = _badge_data(uid)
    got = {r["code"] for r in _all("SELECT code FROM px_badges WHERE user_id=?", (uid,))}
    out = []
    for code, title, fn, target in BADGES:
        try:
            cur = int(fn(data) or 0)
        except Exception:  # noqa: BLE001
            cur = 0
        out.append({
            "code": code, "title": title, "target": int(target),
            "real": cur, "cur": min(cur, int(target)), "got": code in got,
        })
    return out


_BADGE_CACHE = {}
BADGE_TTL = 15


def badges_check(uid, force=False) -> list:
    """بيمنح الأوسمة اللي اتحققت شروطها ويرجّع الجديد (مرة كل BADGE_TTL ثانية)."""
    uid = int(uid)
    stamp = _BADGE_CACHE.get(uid)
    if not force and stamp and time.time() - stamp < BADGE_TTL:
        return []
    _BADGE_CACHE[uid] = time.time()
    if len(_BADGE_CACHE) > 5000:
        for k in list(_BADGE_CACHE)[:1000]:
            _BADGE_CACHE.pop(k, None)
    new = []
    for b in badges_progress(uid):
        if b["got"] or b["cur"] < b["target"]:
            continue
        _exec("INSERT OR IGNORE INTO px_badges(user_id,code) VALUES(?,?)", (uid, b["code"]))
        note_event(uid, "badge", b["code"])
        new.append((b["code"], b["title"]))
    return new


def badges_text(uid):
    rows = badges_progress(uid)
    got = [b for b in rows if b["got"]]
    left = sorted([b for b in rows if not b["got"]], key=lambda b: b["target"] - b["cur"])
    lines = ["🏅 <b>أوسمتي</b> — %d من %d" % (len(got), len(rows))]
    if got:
        lines.append("\n<b>اللي كسبته:</b>")
        lines.extend("• " + b["title"] for b in got)
    if left:
        lines.append("\n<b>اللي جاي:</b>")
        for b in left[:4]:
            pct = int(round(100.0 * b["cur"] / max(1, b["target"])))
            lines.append("• %s — %d/%d %s" % (b["title"], b["cur"], b["target"], bar(pct, 6)))
    lines.append("\nكل وسام بيتفتح لوحده أول ما توصل الرقم.")
    return "\n".join(lines), _home_kb()


def pending_badge_notices():
    last = int(meta_get("badge_seen_id", "0") or 0)
    rows = _all("SELECT id, user_id, data FROM px_events WHERE kind='badge' AND id>? ORDER BY id",
                (last,))
    titles = {code: title for code, title, _fn, _t in BADGES}
    out, order = {}, []
    for r in rows:
        last = max(last, int(r["id"]))
        uid = int(r["user_id"])
        if uid not in out:
            out[uid] = []
            order.append(uid)
        title = titles.get(r["data"], r["data"])
        if title not in out[uid]:
            out[uid].append(title)
    if rows:
        meta_set("badge_seen_id", str(last))
    return [(uid, out[uid]) for uid in order]



# ------------------------------------------------------------------ خطة الأسبوع
WEEKDAYS_AR = ["الاثنين", "الثلاثاء", "الأربعاء", "الخميس", "الجمعة", "السبت", "الأحد"]


def daily_activity(uid, days=7):
    """[(التاريخ، دروس خلصها، XP) لآخر N يوم] — من البيانات المحفوظة."""
    uid = int(uid)
    out = []
    for i in range(days - 1, -1, -1):
        day = today() - dt.timedelta(days=i)
        iso = day.isoformat()
        _d0, _d1 = day_bounds(dt.date.fromisoformat(str(iso)))
        les = _one("SELECT COUNT(*) n FROM lesson_progress WHERE user_id=? AND seen_at>=? AND seen_at<?",
                   (uid, _d0, _d1)) or {}
        xp = 0
        for row in _all("SELECT data FROM px_events WHERE user_id=? AND kind='xp' "
                        "AND ts>=? AND ts<?", (uid, _d0, _d1)):
            raw = str(row.get("data") or "")
            try:
                xp += int(raw.rsplit(":", 1)[-1])
            except ValueError:
                continue
        out.append((day, int(les.get("n") or 0), xp))
    return out


def week_plan_rows(uid, days=7):
    """خطة الأيام الجاية: كل يوم كام درس من الباقي، ومراجعة أخطاء يوم في النص."""
    uid = int(uid)
    rem = remaining_lessons(uid)
    left = days_left(uid)
    horizon = days if left is None else max(1, min(days, left if left > 0 else 1))
    if not rem:
        return []
    per_day = max(1, -(-len(rem) // horizon))
    out = []
    cursor = 0
    for i in range(horizon):
        chunk = rem[cursor:cursor + per_day]
        cursor += per_day
        out.append((today() + dt.timedelta(days=i), chunk))
    return out


def week_plan_text(uid):
    uid = int(uid)
    rows = week_plan_rows(uid, 7)
    rem = remaining_lessons(uid)
    left = days_left(uid)
    lines = ["🗓️ <b>خطة الأسبوع</b>"]
    if left is not None:
        lines.append("فاضل <b>%d يوم</b> للامتحان و<b>%d درس</b> من المنهج." % (max(0, left), len(rem)))
    else:
        lines.append("فاضل <b>%d درس</b> من المنهج." % len(rem))
    if not rows:
        lines.append("\n🎉 خلّصت كل الدروس! راجع ببطاقات المراجعة وتحليل الأخطاء.")
        return "\n".join(lines)
    lines.append("")
    for day, chunk in rows:
        label = WEEKDAYS_AR[day.weekday()]
        if not chunk:
            lines.append("<b>%s</b> %s — يوم مراجعة وراحة" % (label, day.strftime("%d/%m")))
            continue
        levels = {}
        for lv, lesson, _title in chunk:
            levels[lv] = levels.get(lv, 0) + 1
        parts = " · ".join("م%d: %d" % (lv, n) for lv, n in sorted(levels.items()))
        first = chunk[0][2]
        lines.append("<b>%s</b> %s — %d درس (%s)\n   يبدأ من: %s"
                     % (label, day.strftime("%d/%m"), len(chunk), parts, esc(clip(first, 40))))
    lines.append("\n💡 كل يوم خلّص دروسه، وافتح «بطاقات المراجعة» قبل النوم.")
    return "\n".join(lines)


def week_plan_kb(uid):
    rows = []
    rem = remaining_lessons(uid)
    if rem:
        lv = rem[0][0]
        rows.append([InlineKeyboardButton("▶️ ابدأ من المستوى %d" % lv, callback_data="lv:%d" % lv)])
    rows.append([InlineKeyboardButton("🃏 بطاقات المراجعة", callback_data="px:srs"),
                 InlineKeyboardButton("🏠 الرئيسية", callback_data="home")])
    return InlineKeyboardMarkup(rows)


# ------------------------------------------------------------------ تقدمي في صورة
def progress_png(uid, path) -> bool:
    """رسم بياني لآخر ٧ أيام: دروس خلصها + XP. بيرجّع False لو الرسم مش متاح."""
    try:
        from PIL import Image, ImageDraw
    except Exception:  # noqa: BLE001
        return False
    try:
        uid = int(uid)
        data = daily_activity(uid, 7)
        st = db.get_student(uid) or {}
        xp = db.xp_of(uid)
        streak = int(st.get("streak") or 0)
        rank = _plain(rank_of(xp)[0])
        lessons = sum(l for _d, l, _x in data)
        xp_week = sum(x for _d, _l, x in data)

        W, H = 1000, 640
        bg, card = (14, 19, 30), (25, 32, 46)
        ink, dim, green, blue = (238, 242, 250), (146, 158, 178), (52, 199, 123), (86, 156, 255)
        img = Image.new("RGB", (W, H), bg)
        d = ImageDraw.Draw(img)
        d.rounded_rectangle([26, 26, W - 26, H - 26], radius=26, fill=card)

        f_big = _font("DejaVuSans-Bold.ttf", 42)
        f_mid = _font("DejaVuSans-Bold.ttf", 30)
        f_small = _font("DejaVuSans.ttf", 21)

        d.text((W // 2, 74), _shape("تقدمي آخر ٧ أيام"), font=f_big, fill=ink, anchor="mm")

        # أرقام سريعة
        chips = [("XP الأسبوع", "%d" % xp_week), ("دروس", "%d" % lessons),
                 ("سلسلة", "%d يوم" % streak), ("الرتبة", rank)]
        cw = (W - 120) // len(chips)
        for i, (label, value) in enumerate(chips):
            x0 = 60 + i * cw
            d.rounded_rectangle([x0, 112, x0 + cw - 18, 196], radius=16, fill=(34, 43, 60))
            d.text((x0 + (cw - 18) // 2, 140), _shape(label), font=f_small, fill=dim, anchor="mm")
            d.text((x0 + (cw - 18) // 2, 172), _shape(value), font=f_mid, fill=green, anchor="mm")

        # الأعمدة
        base_y, top_y = 520, 240
        max_lessons = max(1, max(l for _d, l, _x in data))
        max_xp = max(1, max(x for _d, _l, x in data))
        slot = (W - 140) / 7.0
        for i, (day, les, xpv) in enumerate(data):
            x = 70 + i * slot
            h = int((base_y - top_y) * les / max_lessons)
            if h:
                d.rounded_rectangle([x + 8, base_y - h, x + slot - 22, base_y], radius=12, fill=green)
            d.text((x + (slot - 14) / 2, base_y - h - 20), "%d" % les, font=f_small, fill=ink, anchor="mm")
            d.text((x + (slot - 14) / 2, base_y + 26), _shape(WEEKDAYS_AR[day.weekday()][:6]),
                   font=f_small, fill=dim, anchor="mm")
            # نقطة XP فوق العمود
            yx = min(base_y - 6, base_y - int((base_y - top_y) * (xpv / max_xp)))
            d.ellipse([x + (slot - 14) / 2 - 5, yx - 5, x + (slot - 14) / 2 + 5, yx + 5], fill=blue)

        d.line([60, base_y + 4, W - 60, base_y + 4], fill=(60, 72, 94), width=2)
        d.text((W // 2, H - 62), _shape("الأخضر: دروس خلصتها · النقطة الزرقاء: XP اليوم"),
               font=f_small, fill=dim, anchor="mm")
        d.text((W - 60, H - 30), "QUREO · t.me/goo_qureo_bot", font=f_small, fill=(90, 100, 120),
               anchor="rm")
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        img.save(path, "PNG")
        return True
    except Exception:  # noqa: BLE001
        return False



# ------------------------------------------------------------------ تذكيري اليومي
REMIND_TIMES = ["18:00", "20:00", "22:00"]


def reminder_at(uid) -> str:
    return pref(uid, "global", "remind_at", "") or ""


def set_reminder_at(uid, value):
    raw = (value or "").strip()
    if not raw or raw == "off":
        set_pref(uid, "global", "remind_at", "off")
        return True
    m = re.match(r"^([01]?\d|2[0-3]):([0-5]\d)$", raw)
    if not m:
        return False
    set_pref(uid, "global", "remind_at", "%02d:%s" % (int(m.group(1)), m.group(2)))
    return True


def reminder_text(uid):
    cur = reminder_at(uid)
    if not cur:
        head = "⏰ <b>تذكيري اليومي</b>\n\nمش متظبط — اختار وقت وأنا أزُكّك كل يوم."
    elif cur == "off":
        head = "⏰ <b>تذكيري اليومي</b>\n\nمقفول دلوقتي."
    else:
        head = "⏰ <b>تذكيري اليومي</b>\n\nهفكّرك كل يوم الساعة <b>%s</b>." % cur
    head += "\n\nساعات الهدوء بتتطبق — لو الوقت جوّه الهدوء، التذكير بيستنى لبعدها."
    rows = [[InlineKeyboardButton("⏰ %s" % t, callback_data="px:remind:%s" % t) for t in REMIND_TIMES[:2]],
            [InlineKeyboardButton("⏰ %s" % REMIND_TIMES[2], callback_data="px:remind:%s" % REMIND_TIMES[2]),
             InlineKeyboardButton("🔕 اقفله", callback_data="px:remind:off")],
            [InlineKeyboardButton("🕐 أحسن وقت ليّا", callback_data="px:besthour")],
            [InlineKeyboardButton("🏠 الرئيسية", callback_data="home")]]
    return head, InlineKeyboardMarkup(rows)


def reminder_targets():
    """الطلاب اللي معاد تذكيرهم جه النهارده ولسه ما اتبعتلهمش."""
    now_hm = now().strftime("%H:%M")
    day = today().isoformat()
    out = []
    rows = _all("SELECT user_id FROM px_prefs WHERE scope='global' AND key='remind_at'")
    for r in rows:
        uid = int(r["user_id"])
        at = reminder_at(uid)
        if not at or at == "off" or at > now_hm:
            continue
        if meta_get("remind_sent:%d" % uid, "") == day:
            continue
        if not remind_day_ok(uid):
            continue
        if in_quiet(uid) or blocked_reason(uid):
            continue
        meta_set("remind_sent:%d" % uid, day)
        out.append((uid, daily_reminder_text(uid),
                    InlineKeyboardMarkup(
                        [[InlineKeyboardButton("🎯 تحدي اليوم", callback_data="px:daily")],
                         [InlineKeyboardButton("🏠 الرئيسية", callback_data="home")]])))
    return out


# ------------------------------------------------- تذكير يومي من بياناتك (دورة ١٦٧)
def daily_reminder_text(uid):
    """رسالة التذكير اليومي: المستحق النهارده والأرقام الحقيقية."""
    uid = int(uid)
    due = srs_count(uid)
    cgl = card_goal_line(uid)
    lines = ["⏰ <b>وقت المذاكرة</b>", ""]
    if due:
        lines.append("🃏 عندك <b>%d</b> بطاقة مستحقة النهارده." % due)
    if cgl:
        lines.append(cgl)
    _ensure_mistake_reason_col()
    open_m = _scalar("SELECT COUNT(*) FROM mistakes WHERE user_id=? AND mastered=0",
                     (uid,))
    if open_m:
        lines.append("❌ أخطاء مفتوحة: <b>%d</b> — واحد منهم بس: <code>/mistakes</code>"
                     % int(open_m or 0))
    ex = exam_date(uid)
    if ex:
        left = days_left(uid)
        if 0 <= left <= 14:
            lines.append("📅 فاضل <b>%d</b> يوم للامتحان." % left)
    sgl = sleep_goal_line(uid)
    if sgl:
        lines.append(sgl)
    if not due and not open_m and not ex:
        lines.append("دقيقتين بس: افتح تحدي اليوم وخد XP.")
    lines.append("")
    lines.append("<i>تحدي اليوم: /daily · بطاقاتك: /cards · خطتك: /next</i>")
    return "\n".join(lines)


# ------------------------------------------------------------------ مقارنة أسبوع بأسبوع
def _period(uid, start, end):
    """أرقام فترة: دروس، XP، أيام نشاط، إجابات ودقة."""
    uid = int(uid)
    a, b = start.isoformat(), end.isoformat()
    _ua, _ub = range_bounds(start, end)
    les = _one("SELECT COUNT(*) n FROM lesson_progress WHERE user_id=? "
               "AND seen_at>=? AND seen_at<?", (uid, _ua, _ub)) or {}
    xp = 0
    days = set()
    for row in _all("SELECT data, ts FROM px_events WHERE user_id=? AND kind='xp' "
                    "AND ts>=? AND ts<?", (uid, _ua, _ub)):
        try:
            xp += int(str(row.get("data") or "").rsplit(":", 1)[-1])
        except ValueError:
            pass
        days.add(str(row.get("ts") or "")[:10])
    ans = _one("SELECT COUNT(*) n, COALESCE(SUM(correct),0) c FROM quiz_answers "
               "WHERE user_id=? AND answered_at>=? AND answered_at<?", (uid, _ua, _ub)) or {}
    answers = int(ans.get("n") or 0)
    return {
        "lessons": int(les.get("n") or 0),
        "xp": xp,
        "days": len(days),
        "answers": answers,
        "acc": int(round(100.0 * int(ans.get("c") or 0) / answers)) if answers else 0,
    }


def compare_rows(uid):
    end = today()
    this = _period(uid, end - dt.timedelta(days=6), end)
    last = _period(uid, end - dt.timedelta(days=13), end - dt.timedelta(days=7))
    return this, last


def compare_text(uid):
    this, last = compare_rows(uid)

    def line(label, key, unit=""):
        now_v, old_v = this[key], last[key]
        diff = now_v - old_v
        if diff > 0:
            arrow = "⬆️ +%d" % diff
        elif diff < 0:
            arrow = "⬇️ %d" % diff
        else:
            arrow = "➖ نفس المستوى"
        return "%s: <b>%d%s</b> (كان %d) — %s" % (label, now_v, unit, old_v, arrow)

    lines = ["⚖️ <b>الأسبوع ده مقابل اللي فات</b>", ""]
    lines.append(line("📖 دروس", "lessons"))
    lines.append(line("⚡ XP", "xp"))
    lines.append(line("📅 أيام نشاط", "days", " يوم"))
    if this["answers"] or last["answers"]:
        lines.append(line("🧠 إجابات", "answers"))
        lines.append("🎯 الدقة: <b>%d%%</b> (كانت %d%%)" % (this["acc"], last["acc"]))
    better = sum(1 for k in ("lessons", "xp", "days") if this[k] > last[k])
    worse = sum(1 for k in ("lessons", "xp", "days") if this[k] < last[k])
    lines.append("")
    if better and not worse:
        lines.append("🏆 أحسنت — كل المؤشرات طلعت. كمّل.")
    elif worse and not better:
        lines.append("💪 الأسبوع ده أهدى من اللي فات — ابدأ بتحدي اليوم النهارده.")
    elif better and worse:
        lines.append("↔️ في حاجات طلعت وحاجات نزلت — ركّز على اللي نزل.")
    else:
        lines.append("➖ نفس المستوى بالظبط — جرّب تزوّد درس واحد النهارده.")
    return "\n".join(lines)



# ------------------------------------------------------------------ تصدير تقدم الطالب
def student_export_bytes(uid) -> bytes:
    """ملف JSON فيه كل تقدم الطالب — بياخده معاه أو يبعته لأهله."""
    uid = int(uid)
    st = dict(db.get_student(uid) or {})
    reg = dict(db.get_registration(uid) or {})
    xp = db.xp_of(uid)
    seen = db.lessons_seen_all(uid) or {}
    payload = {
        "exported_at": now().isoformat(timespec="seconds"),
        "name": reg.get("name") or st.get("full_name") or "",
        "grade": reg.get("grade") or "",
        "xp": xp,
        "rank": rank_of(xp)[0],
        "level": reached_level(uid),
        "streak": int(st.get("streak") or 0),
        "best_streak": int(st.get("best_streak") or 0),
        "lessons_by_level": {str(k): int(v) for k, v in seen.items()},
        "lessons_total": sum(int(v or 0) for v in seen.values()),
        "week": week_stats(uid),
        "focus": focus_stats(uid),
        "badges": [b["code"] for b in badges_progress(uid) if b["got"]],
        "certs": [{"kind": r["kind"], "ref": r["ref"], "code": r["code"]} for r in cert_list(uid)],
        "due_cards": srs_count(uid),
    }
    return json.dumps(payload, ensure_ascii=False, indent=1).encode("utf-8")


# ------------------------------------------------------------------ تقرير لولي الأمر
def parent_report_text(uid) -> str:
    """تقرير قصير الطالب يبعته لأهله — كله من بياناته الحقيقية."""
    uid = int(uid)
    st = dict(db.get_student(uid) or {})
    reg = dict(db.get_registration(uid) or {})
    name = reg.get("name") or st.get("full_name") or "الطالب"
    xp = db.xp_of(uid)
    seen = db.lessons_seen_all(uid) or {}
    done = sum(int(v or 0) for v in seen.values())
    rem = len(remaining_lessons(uid))
    wk = week_stats(uid)
    acc = int(round(100.0 * wk["correct"] / wk["answers"])) if wk["answers"] else 0
    fs = focus_stats(uid)
    lines = [
        "👨‍👩‍👦 <b>تقرير لولي الأمر</b>",
        "",
        "الطالب: <b>%s</b>" % esc(name),
        "المستوى الحالي: <b>%d</b> · الرتبة: <b>%s</b>" % (reached_level(uid), rank_of(xp)[0]),
        "الدروس اللي خلّصها: <b>%d</b> · فاضل: <b>%d</b>" % (done, rem),
        "",
        "<b>آخر ٧ أيام:</b>",
        "• دروس جديدة: <b>%d</b>" % wk["lessons"],
        "• نقاط: <b>%d</b> · أيام تحدي: <b>%d/7</b>" % (wk["xp"], wk["daily_days"]),
        "• إجابات: <b>%d</b> · دقة: <b>%d%%</b>" % (wk["answers"], acc),
        "• دقايق مذاكرة بالتركيز: <b>%d</b>" % fs["week"],
    ]
    _offp = offline_stats(uid, 7)
    if _offp["total"]:
        lines.append("• مذاكرة برّه البوت (كتاب/ورق): <b>%s</b>" % _mins_hm(_offp["total"]))
    lines += [
        "• السلسلة: <b>%d</b> يوم (أفضل %d)" % (wk["streak"], wk["best_streak"]),
    ]
    _ensure_attend()
    _sessions = int(_scalar("SELECT COUNT(DISTINCT session) FROM px_attend") or 0)
    if _sessions:
        _mine = int(_scalar("SELECT COUNT(*) FROM px_attend WHERE user_id=?", (uid,)) or 0)
        lines.append("• الحضور: <b>%d</b> من <b>%d</b> حصة (%d%%)"
                     % (_mine, _sessions, int(round(100.0 * _mine / _sessions))))
    _due_rev = len(lesson_review_due(uid, limit=50))
    if _due_rev:
        lines.append("• دروس مستحقة مراجعة: <b>%d</b>" % _due_rev)
    _ex = [e for e in level_exams(uid) if e["days"] >= 0]
    if _ex:
        lines.append("• أقرب امتحان: م%d بعد <b>%d</b> يوم (%s)"
                     % (_ex[0]["lv"], _ex[0]["days"], _ex[0]["date"][5:]))
    _conf = conf_rows(uid)
    if _conf:
        _avg = sum(r["score"] for r in _conf) / float(len(_conf))
        _weak = [r for r in _conf if int(r["score"]) <= 2]
        lines.append("• ثقته في دروسه: <b>%.1f</b>/5 في %d درس" % (_avg, len(_conf)))
        if _weak:
            lines.append("• دروس محتاجة دعم: <b>%d</b> (أولها م%d درس %d)"
                         % (len(_weak), _weak[0]["lv"], _weak[0]["ls"]))
    lines.append("")
    if rem and wk["lessons"] == 0:
        lines.append("💡 الخطة: يبدأ بدرس واحد النهارده — تحدي اليوم بياخد دقيقتين.")
    elif acc and acc < 60:
        lines.append("💡 الخطة: يبدأ ببطاقات المراجعة قبل الأسئلة الجديدة، دقته هتطلع.")
    elif rem:
        lines.append("💡 الخطة: يكمل درس كل يوم — فاضل %d درس بس." % rem)
    else:
        lines.append("💡 الخطة: خلّص المنهج — يراجع ببطاقات المراجعة وامتحان محاكاة.")
    lines.append("")
    lines.append("<i>التقرير ده معمول أوتوماتيك من نشاطه في بوت QUREO.</i>")
    return "\n".join(lines)


def parent_report_kb(uid):
    share = "https://t.me/share/url?url=%s&text=%s" % (
        "https://t.me/goo_qureo_bot",
        html.escape("تقرير تقدمي في بوت QUREO"),
    )
    return InlineKeyboardMarkup(
        [[InlineKeyboardButton("📤 ابعته لولي أمرك", url=share)],
         [InlineKeyboardButton("📈 تقرير الأسبوع", callback_data="px:week"),
          InlineKeyboardButton("🏠 الرئيسية", callback_data="home")]]
    )



# ------------------------------------------------------------------ تحدي الستين ثانية
SPRINT_SECONDS = 60
SPRINT_POOL = 30
SPRINT_XP = 2


def sprint_live(uid):
    return _one(
        "SELECT * FROM px_sprint WHERE user_id=? AND state='live' ORDER BY id DESC LIMIT 1",
        (int(uid),),
    )


def sprint_best(uid) -> int:
    row = _one("SELECT COALESCE(MAX(score),0) s FROM px_sprint WHERE user_id=? AND state='done'",
               (int(uid),)) or {}
    return int(row.get("s") or 0)


def sprint_start(uid):
    uid = int(uid)
    live = sprint_live(uid)
    if live:
        return sprint_view(uid)
    pool = pool_for(uid, SPRINT_POOL)
    if not pool:
        return "مفيش أسئلة كفاية دلوقتي — جرّب بعدين.", _home_kb()
    rnd = random.Random("sprint:%d:%f" % (uid, time.time()))
    picked = [list(p) for p in rnd.sample(pool, min(SPRINT_POOL, len(pool)))]
    start = now()
    end = start + dt.timedelta(seconds=SPRINT_SECONDS)
    _exec("INSERT INTO px_sprint(user_id,picked,answers,started,deadline,state,total) "
          "VALUES(?,?,?,?,?, 'live', ?)",
          (uid, json.dumps(picked), "{}", start.isoformat(timespec="seconds"),
           end.isoformat(timespec="seconds"), len(picked)))
    note_event(uid, "sprint_start", str(len(picked)))
    return sprint_view(uid)


def sprint_left(uid) -> int:
    row = sprint_live(uid)
    if not row:
        return 0
    return max(0, int((_parse_ts(row["deadline"]) - now()).total_seconds()))


def sprint_view(uid):
    uid = int(uid)
    row = sprint_live(uid)
    if not row:
        return sprint_start(uid)
    if _parse_ts(row["deadline"]) <= now():
        return sprint_finish(uid, row)
    picked = json.loads(row["picked"])
    answers = json.loads(row["answers"] or "{}")
    i = len(answers)
    if i >= len(picked):
        return sprint_finish(uid, row)
    lv, qidx = picked[i]
    q = q_of(lv, qidx)
    if not q:
        answers[str(i)] = -1
        _exec("UPDATE px_sprint SET answers=? WHERE id=?", (json.dumps(answers), row["id"]))
        return sprint_view(uid)
    score = sum(1 for v in answers.values() if v == 1)
    lines = [
        "⚡ <b>تحدي الستين ثانية</b>",
        "الباقي <b>%d</b> ثانية · صح <b>%d</b>" % (sprint_left(uid), score),
        "<i>مستوى %d</i>" % lv,
        "",
        esc(q["q"]),
    ]
    letters = ["أ", "ب", "ج", "د", "هـ"]
    kb = []
    for oi, opt in enumerate(q["options"][:5]):
        kb.append([InlineKeyboardButton("%s) %s" % (letters[oi], clip(opt, 36)),
                                       callback_data="px:sp:%d" % oi)])
    kb.append([InlineKeyboardButton("⏹ وقف", callback_data="px:spstop")])
    return "\n".join(lines), InlineKeyboardMarkup(kb)


def sprint_answer(uid, opt):
    uid = int(uid)
    row = sprint_live(uid)
    if not row:
        return sprint_start(uid)
    if _parse_ts(row["deadline"]) <= now():
        return sprint_finish(uid, row)
    picked = json.loads(row["picked"])
    answers = json.loads(row["answers"] or "{}")
    i = len(answers)
    if i >= len(picked):
        return sprint_finish(uid, row)
    lv, qidx = picked[i]
    q = q_of(lv, qidx)
    ok = bool(q) and int(q.get("answer", -1)) == int(opt)
    answers[str(i)] = 1 if ok else 0
    _exec("UPDATE px_sprint SET answers=? WHERE id=?", (json.dumps(answers), int(row["id"])))
    return sprint_view(uid)


def sprint_finish(uid, row=None):
    uid = int(uid)
    row = row or sprint_live(uid)
    if not row:
        return "مفيش تحدي شغال.", _home_kb()
    answers = json.loads(row["answers"] or "{}")
    score = sum(1 for v in answers.values() if v == 1)
    total = len(answers)
    xp = score * SPRINT_XP
    _exec("UPDATE px_sprint SET state='done', score=?, total=?, xp=? WHERE id=?",
          (score, total, xp, int(row["id"])))
    if xp:
        award(uid, xp, "sprint", str(score))
    best = sprint_best(uid)
    note_event(uid, "sprint_done", "%d/%d" % (score, total))
    lines = [
        "⚡ <b>خلصت التحدي</b>",
        "",
        "صح: <b>%d</b> من %d" % (score, total),
        "نقاط: <b>+%d XP</b>" % xp,
        "أفضل نتيجة ليك: <b>%d</b>" % max(best, score),
    ]
    if score >= 15:
        lines.append("\n🔥 سرعتك وحشية — جرّب امتحان محاكاة كامل.")
    elif score >= 8:
        lines.append("\n👌 كويس — كمّل وكل مرة زوّد واحدة.")
    else:
        lines.append("\n💡 جرّب تراجع بطاقات المراجعة الأول، وبعدها التحدي هيبقى أسهل.")
    kb = InlineKeyboardMarkup(
        [[InlineKeyboardButton("⚡ تحدي تاني", callback_data="px:sprint")],
         [InlineKeyboardButton("🏠 الرئيسية", callback_data="home")]]
    )
    return "\n".join(lines), kb


# ------------------------------------------------------------------ ملاحظاتي على الدروس
def add_level_note(uid, level, body):
    uid = int(uid)
    try:
        level = int(level)
    except (TypeError, ValueError):
        return False, "اكتب رقم المستوى: /note 3 راجع الفصل التاني"
    if not 1 <= level <= C.levels_count():
        return False, "المستوى لازم يكون من ١ لـ %d." % C.levels_count()
    text = (body or "").strip()[:400]
    if not text:
        return False, "اكتب الملاحظة: /note 3 راجع الفصل التاني"
    _exec("INSERT INTO px_notes(user_id,level,body) VALUES(?,?,?)", (uid, level, text))
    note_event(uid, "note", str(level))
    return True, "📌 اتحفظت على المستوى %d" % level


def notes_for(uid, level=None):
    uid = int(uid)
    if level is None:
        return _all("SELECT level, body, ts FROM px_notes WHERE user_id=? ORDER BY id DESC LIMIT 40",
                    (uid,))
    return _all("SELECT level, body, ts FROM px_notes WHERE user_id=? AND level=? "
                "ORDER BY id DESC LIMIT 20", (uid, int(level)))


def notes_text(uid):
    rows = notes_for(uid)
    lines = ["📌 <b>ملاحظاتي</b>"]
    if not rows:
        lines.append("\nمفيش ملاحظات لسه.\nسجّل واحدة كده: <code>/note 3 راجع الفصل التاني</code>")
        return "\n".join(lines)
    lines.append("")
    for r in rows[:15]:
        lines.append("• <b>م%d</b> — %s <i>(%s)</i>" % (
            int(r["level"]), esc(clip(r["body"], 60)), str(r["ts"])[:10]))
    lines.append("\nامسح ملاحظة: <code>/notedel 3</code>")
    return "\n".join(lines)


def delete_level_note(uid, level):
    try:
        level = int(level)
    except (TypeError, ValueError):
        return False, "اكتب رقم المستوى: /notedel 3"
    _exec("DELETE FROM px_notes WHERE user_id=? AND level=?", (int(uid), level))
    return True, "اتمسحت ملاحظات المستوى %d." % level



# ------------------------------------------------------------------ ترتيب النهارده
def day_xp_rows(limit=10):
    """أعلى XP النهارده لكل طالب (من سجل الأحداث الحقيقي)."""
    _d0, _d1 = day_bounds()
    totals = {}
    for row in _all("SELECT user_id, data FROM px_events WHERE kind='xp' AND ts>=? AND ts<?",
                    (_d0, _d1)):
        uid = int(row["user_id"] or 0)
        if uid <= 0:
            continue
        try:
            totals[uid] = totals.get(uid, 0) + int(str(row.get("data") or "").rsplit(":", 1)[-1])
        except ValueError:
            continue
    regs = {int(r["user_id"]): r["name"] for r in db.list_registrations(2000)}
    rows = [(uid, xp, regs.get(uid) or "طالب") for uid, xp in totals.items() if xp > 0]
    rows.sort(key=lambda r: (-r[1], r[0]))
    return rows[:limit]


def day_board_text(uid):
    uid = int(uid)
    rows = day_xp_rows(10)
    mine = None
    for i, (u, xp, name) in enumerate(day_xp_rows(2000), 1):
        if u == uid:
            mine = (i, xp)
            break
    lines = ["🏆 <b>ترتيب النهارده</b>", ""]
    if not rows:
        lines.append("محدش خد نقاط النهارده لسه — كن أول واحد 💪")
        lines.append("\nافتح «🎯 تحدي اليوم» وخد أول نقاط.")
        return "\n".join(lines)
    medals = ["🥇", "🥈", "🥉"]
    for i, (u, xp, name) in enumerate(rows, 1):
        head = medals[i - 1] if i <= 3 else "%d." % i
        me = " ← إنت" if u == uid else ""
        lines.append("%s %s — <b>%d XP</b>%s" % (head, esc(clip(name, 22)), xp, me))
    lines.append("")
    if mine:
        lines.append("مكانك: <b>#%d</b> بـ<b>%d XP</b> النهارده." % mine)
        if mine[0] > 1:
            gap = rows[0][1] - mine[1] + 1
            lines.append("فاضل <b>%d XP</b> تبقى الأول." % max(1, gap))
    else:
        lines.append("إنت مش في القايمة النهارده — خد نقاط وهتلاقي نفسك هنا.")
    lines.append("\nالترتيب بيتصفّر كل يوم الساعة ١٢ بالليل.")
    return "\n".join(lines)


# ------------------------------------------------------------------ كشف نقاطي لكل مستوى
def level_report_rows(uid):
    uid = int(uid)
    rows = _all("SELECT level, COUNT(*) n, COALESCE(SUM(correct),0) c FROM quiz_answers "
                "WHERE user_id=? GROUP BY level ORDER BY level", (uid,))
    out = []
    for r in rows:
        n = int(r["n"] or 0)
        c = int(r["c"] or 0)
        out.append({"level": int(r["level"]), "n": n, "c": c,
                    "acc": int(round(100.0 * c / n)) if n else 0})
    return out


def level_report_text(uid):
    rows = level_report_rows(uid)
    if not rows:
        return ("🧾 <b>كشف نقاطي</b>\n\nلسه مجاوبتش أسئلة — ابدأ بتحدي اليوم "
                "وهتشوف هنا دقتك في كل مستوى.")
    total_n = sum(r["n"] for r in rows)
    total_c = sum(r["c"] for r in rows)
    acc = int(round(100.0 * total_c / total_n)) if total_n else 0
    lines = ["🧾 <b>كشف نقاطي لكل مستوى</b>", ""]
    lines.append("الإجمالي: <b>%d</b> سؤال · صح <b>%d</b> · دقة <b>%d%%</b>"
                 % (total_n, total_c, acc))
    lines.append("")
    for r in rows:
        lines.append("م%d: %s %d%% (%d/%d)" % (r["level"], bar(r["acc"], 8), r["acc"], r["c"], r["n"]))
    weak = sorted([r for r in rows if r["n"] >= 2], key=lambda r: r["acc"])[:2]
    if weak:
        lines.append("")
        lines.append("🔎 أضعف مستوياتك: " + " · ".join("م%d (%d%%)" % (r["level"], r["acc"])
                                                      for r in weak))
        lines.append("افتح «🧩 تحليل أخطائي» وهتلاقي تدريب عليهم.")
    strong = sorted([r for r in rows if r["n"] >= 2], key=lambda r: -r["acc"])[:1]
    if strong:
        lines.append("💪 أقوى مستوى: م%d بدقة %d%%" % (strong[0]["level"], strong[0]["acc"]))
    return "\n".join(lines)



# ------------------------------------------------------------------ هدف اليوم
DAILY_GOALS = [20, 30, 50, 80]


def daily_goal(uid) -> int:
    try:
        return max(5, min(500, int(pref(uid, "global", "daily_goal", 30) or 30)))
    except (TypeError, ValueError):
        return 30


def set_daily_goal(uid, n):
    try:
        n = max(5, min(500, int(n)))
    except (TypeError, ValueError):
        return False
    set_pref(uid, "global", "daily_goal", n)
    return True


def daily_xp(uid) -> int:
    uid = int(uid)
    total = 0
    _d0, _d1 = day_bounds()
    for row in _all("SELECT data FROM px_events WHERE user_id=? AND kind='xp' "
                    "AND ts>=? AND ts<?", (uid, _d0, _d1)):
        try:
            total += int(str(row.get("data") or "").rsplit(":", 1)[-1])
        except ValueError:
            continue
    return total


def goal_state(uid) -> dict:
    xp = daily_xp(uid)
    goal = daily_goal(uid)
    return {"xp": xp, "goal": goal, "pct": min(100, int(round(100.0 * xp / goal))) if goal else 0,
            "done": xp >= goal}


def daily_goal_text(uid):
    g = goal_state(uid)
    lines = ["🎯 <b>هدف اليوم</b>", ""]
    lines.append("%s <b>%d/%d XP</b> (%d%%)" % (bar(g["pct"], 10), g["xp"], g["goal"], g["pct"]))
    if g["done"]:
        lines.append("\n✅ خلّصت هدفك النهارده — عاش! الهدف اللي بعده بكرة.")
    elif g["pct"] >= 50:
        lines.append("\n💪 نص المشوار — فاضل %d XP." % max(0, g["goal"] - g["xp"]))
    else:
        lines.append("\n🎯 فاضل %d XP — تحدي اليوم لوحده بيديك نقاط كويسة." % max(0, g["goal"] - g["xp"]))
    lines.append("\nهدفك الحالي: <b>%d XP</b> في اليوم." % g["goal"])
    rows = [[InlineKeyboardButton("🎯 %d XP" % n, callback_data="px:dgoal:%d" % n)
             for n in DAILY_GOALS[:2]],
            [InlineKeyboardButton("🎯 %d XP" % DAILY_GOALS[2], callback_data="px:dgoal:%d" % DAILY_GOALS[2]),
             InlineKeyboardButton("🎯 %d XP" % DAILY_GOALS[3], callback_data="px:dgoal:%d" % DAILY_GOALS[3])],
            [InlineKeyboardButton("🎯 تحدي اليوم", callback_data="px:daily"),
             InlineKeyboardButton("🏠 الرئيسية", callback_data="home")]]
    return "\n".join(lines), InlineKeyboardMarkup(rows)


# ------------------------------------------------------------------ جاهزيتي للامتحان
def readiness(uid) -> dict:
    """تقدير جاهزية من ١٠٠: دقة الإجابات + تغطية المنهج + أفضل محاكاة."""
    uid = int(uid)
    ans = _one("SELECT COUNT(*) n, COALESCE(SUM(correct),0) c FROM quiz_answers WHERE user_id=?",
               (uid,)) or {}
    n = int(ans.get("n") or 0)
    acc = (100.0 * int(ans.get("c") or 0) / n) if n else 0.0
    rem = len(remaining_lessons(uid))
    seen = db.lessons_seen_all(uid) or {}
    done = sum(int(v or 0) for v in seen.values())
    coverage = (100.0 * done / (done + rem)) if (done + rem) else 0.0
    best = _one("SELECT COALESCE(MAX(score),0) s FROM px_mock WHERE user_id=? AND state='done'",
                (uid,)) or {}
    mock_score = float(best.get("s") or 0)
    confs = [int(r["score"]) for r in conf_rows(uid)]
    conf_pct = (100.0 * sum(confs) / (5.0 * len(confs))) if confs else 0.0
    parts = [(acc, 0.40 if n else 0.0), (coverage, 0.30),
             (mock_score, 0.15 if mock_score else 0.0),
             (conf_pct, 0.15 if confs else 0.0)]
    weight = sum(w for _v, w in parts) or 1.0
    score = int(round(sum(v * w for v, w in parts) / weight))
    left = days_left(uid)
    return {"score": max(0, min(100, score)), "acc": int(round(acc)), "answers": n,
            "coverage": int(round(coverage)), "done": done, "remaining": rem,
            "mock": int(round(mock_score)), "days_left": left,
            "conf": int(round(conf_pct)), "conf_n": len(confs)}


def readiness_text(uid):
    r = readiness(uid)
    lines = ["🎓 <b>جاهزيتي للامتحان</b>", ""]
    lines.append("%s <b>%d%%</b>" % (bar(r["score"], 10), r["score"]))
    if r["days_left"] is not None:
        if r["days_left"] > 0:
            lines.append("فاضل <b>%d يوم</b> على امتحانك." % r["days_left"])
        elif r["days_left"] == 0:
            lines.append("امتحانك <b>النهارده</b> — راجع بس.")
        else:
            lines.append("تاريخ امتحانك عدّى — حدّثه بـ/exam.")
    lines.append("")
    lines.append("📖 تغطية المنهج: <b>%d%%</b> (%d درس خلصتها · %d فاضل)"
                 % (r["coverage"], r["done"], r["remaining"]))
    lines.append("🧠 دقة إجاباتك: <b>%d%%</b> من %d سؤال" % (r["acc"], r["answers"]))
    if r["mock"]:
        lines.append("⏱ أفضل محاكاة: <b>%d%%</b>" % r["mock"])
    else:
        lines.append("⏱ لسه مجرّبتش امتحان محاكاة — جرّبه عشان التقدير يبقى أدق.")
    if r.get("conf_n"):
        lines.append("🎚 ثقتك في دروسك: <b>%d%%</b> (من %d تقييم) — <code>/confidence</code>"
                     % (r["conf"], r["conf_n"]))
    lines.append("")
    if r["score"] >= 75:
        lines.append("💪 جاهز كويس — حافظ على المراجعة اليومية.")
    elif r["score"] >= 50:
        lines.append("👌 في الطريق — ركّز على أضعف مستوياتك وبطاقات المراجعة.")
    else:
        lines.append("🎯 محتاج شغل — ابدأ بدرس واحد النهارده + تحدي اليوم.")
    return "\n".join(lines)



# ------------------------------------------------------------------ مسار الرتب
def ranks_text(uid):
    uid = int(uid)
    xp = db.xp_of(uid)
    name, nxt = rank_of(xp)
    lines = ["🏅 <b>مسار الرتب</b>", ""]
    lines.append("رتبتك دلوقتي: <b>%s</b> · نقاطك: <b>%d XP</b>" % (_plain(name), xp))
    if nxt:
        lines.append("فاضل <b>%d XP</b> للرتبة اللي بعدها." % max(0, nxt - xp))
        span = max(1, nxt - _rank_floor(xp))
        got = max(0, xp - _rank_floor(xp))
        lines.append("%s %d%%" % (bar(int(round(100.0 * got / span)), 10),
                                  int(round(100.0 * got / span))))
    else:
        lines.append("إنت في أعلى رتبة 🎉")
    lines.append("")
    lines.append("<b>كل الرتب:</b>")
    for need, label in RANKS:
        mark = "✅" if xp >= need else "▫️"
        lines.append("%s %s — %d XP" % (mark, _plain(label), need))
    return "\n".join(lines)


def _rank_floor(xp: int) -> int:
    floor = 0
    for need, _label in RANKS:
        if xp >= need:
            floor = need
    return floor


# ------------------------------------------------------------------ خريطة المذاكرة
def activity_map(uid, weeks=4):
    """آخر N أسبوع: لكل يوم عدد الدروس + XP."""
    uid = int(uid)
    days = weeks * 7
    out = []
    for i in range(days - 1, -1, -1):
        day = today() - dt.timedelta(days=i)
        iso = day.isoformat()
        _d0, _d1 = day_bounds(dt.date.fromisoformat(str(iso)))
        les = _one("SELECT COUNT(*) n FROM lesson_progress WHERE user_id=? AND seen_at>=? AND seen_at<?",
                   (uid, _d0, _d1)) or {}
        xp = 0
        for row in _all("SELECT data FROM px_events WHERE user_id=? AND kind='xp' "
                        "AND ts>=? AND ts<?", (uid, _d0, _d1)):
            try:
                xp += int(str(row.get("data") or "").rsplit(":", 1)[-1])
            except ValueError:
                continue
        out.append({"day": day, "lessons": int(les.get("n") or 0), "xp": xp})
    return out


def activity_map_text(uid, weeks=4):
    rows = activity_map(uid, weeks)
    levels = "░▁▂▃▅█"
    active = sum(1 for r in rows if r["lessons"] or r["xp"])
    total_lessons = sum(r["lessons"] for r in rows)
    total_xp = sum(r["xp"] for r in rows)
    lines = ["🗺 <b>خريطة مذاكرتي</b> — آخر %d أسبوع" % weeks, ""]
    # كل صف أسبوع، السبت أول
    for w in range(weeks):
        chunk = rows[w * 7:(w + 1) * 7]
        cells = []
        for r in chunk:
            score = r["lessons"] * 2 + (1 if r["xp"] else 0) + (1 if r["xp"] >= 30 else 0)
            cells.append(levels[min(len(levels) - 1, score)])
        lines.append("<code>%s</code>" % "".join(cells))
    lines.append("")
    lines.append("░ مفيش · ▁▂▃▅█ على قد النشاط")
    lines.append("أيام نشاط: <b>%d/%d</b> · دروس: <b>%d</b> · نقاط: <b>%d XP</b>"
                 % (active, len(rows), total_lessons, total_xp))
    if active == 0:
        lines.append("\n💡 ابدأ بدرس واحد النهارده — أول مربع مش هيبقى فاضي.")
    elif active >= len(rows) * 0.7:
        lines.append("\n🔥 استمرارية حلوة — كمّل بنفس الإيقاع.")
    else:
        lines.append("\n👌 يومين تلاتة كويسين — خليهم عادة.")
    return "\n".join(lines)



# ------------------------------------------------------------------ تحدي صديق
DUEL_N = 5
DUEL_CHARS = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
DUEL_WIN_XP = 20
DUEL_PLAY_XP = 5


def _duel_code():
    for _ in range(30):
        code = "".join(random.choice(DUEL_CHARS) for _ in range(5))
        if not _one("SELECT code FROM px_duel WHERE code=?", (code,)):
            return code
    return ""


def duel_active(uid):
    uid = int(uid)
    return _one("SELECT * FROM px_duel WHERE (host=? OR guest=?) AND state IN ('waiting','live') "
                "ORDER BY created DESC LIMIT 1", (uid, uid))


def _duel_side(row, uid):
    return "host" if int(row["host"]) == int(uid) else "guest"


def duel_create(uid):
    uid = int(uid)
    live = duel_active(uid)
    if live:
        return duel_view(uid, live)
    pool = pool_for(uid, DUEL_N)
    if not pool:
        return "مفيش أسئلة كفاية دلوقتي.", _home_kb()
    rnd = random.Random("duel:%d:%f" % (uid, time.time()))
    picked = [list(p) for p in rnd.sample(pool, min(DUEL_N, len(pool)))]
    code = _duel_code()
    if not code:
        return "مش قادر أعمل كود دلوقتي — جرّب تاني.", _home_kb()
    _exec("INSERT INTO px_duel(code,host,picked) VALUES(?,?,?)",
          (code, uid, json.dumps(picked)))
    note_event(uid, "duel_new", code)
    text = (
        "⚔️ <b>تحدي صديق</b>\n\n"
        "الكود بتاعك: <code>%s</code>\n"
        "ابعت الكود لصاحبك، وهو يكتب: <code>/duel %s</code>\n\n"
        "كل واحد فيكم بيجاوب نفس الـ%d أسئلة، واللي يجيب أكتر يكسب."
        % (code, code, len(picked))
    )
    kb = InlineKeyboardMarkup(
        [[InlineKeyboardButton("▶️ ابدأ الإجابة", callback_data="px:duelgo")],
         [InlineKeyboardButton("🏠 الرئيسية", callback_data="home")]]
    )
    return text, kb


def duel_rematch(uid, code):
    """يعيد نفس التحدي (نفس الأسئلة) بكود جديد."""
    uid = int(uid)
    row = _one("SELECT * FROM px_duel WHERE code=?", (str(code or "").strip().upper(),))
    if not row:
        return False, "مفيش تحدي بالكود ده."
    if int(row["host"]) != uid and int(row["guest"] or 0) != uid:
        return False, "التحدي ده مش بتاعك."
    if str(row["state"]) != "done":
        return False, "التحدي ده لسه ما خلصش — اخلصوه الأول."
    if duel_active(uid):
        return False, "عندك تحدي شغال دلوقتي — اخلصه الأول."
    new_code = _duel_code()
    if not new_code:
        return False, "مش قادر أعمل كود دلوقتي — جرّب تاني."
    _exec("INSERT INTO px_duel(code,host,picked) VALUES(?,?,?)",
          (new_code, uid, row["picked"]))
    note_event(uid, "duel_rematch", new_code)
    return True, ("🔁 <b>إعادة تحدي</b>\n\n"
                  "الكود الجديد: <code>%s</code>\n"
                  "نفس الأسئلة بالظبط — ابعت الكود لصاحبك: <code>/duel %s</code>"
                  % (new_code, new_code))


def duel_join(uid, code):
    uid = int(uid)
    code = (code or "").strip().upper()
    row = _one("SELECT * FROM px_duel WHERE code=?", (code,))
    if not row:
        return "الكود غلط — اسأل صاحبك عن الكود تاني.", _home_kb()
    if int(row["host"]) == uid:
        return "الكود ده بتاعك — ابعتـه لصاحبك.", _home_kb()
    if int(row["guest"] or 0) not in (0, uid):
        return "التحدي ده فيه لاعب تاني خلاص.", _home_kb()
    _exec("UPDATE px_duel SET guest=?, state='live' WHERE code=?", (uid, code))
    note_event(uid, "duel_join", code)
    text = (
        "⚔️ <b>دخلت التحدي %s</b>\n\n"
        "%d أسئلة — اللي يجيب أكتر يكسب <b>%d XP</b>.\n"
        "اضغط «ابدأ» ولما تخلص، صاحبك هيلعب نفس الأسئلة."
        % (code, len(json.loads(row["picked"])), DUEL_WIN_XP)
    )
    kb = InlineKeyboardMarkup(
        [[InlineKeyboardButton("▶️ ابدأ الإجابة", callback_data="px:duelgo")],
         [InlineKeyboardButton("🏠 الرئيسية", callback_data="home")]]
    )
    return text, kb


def duel_view(uid, row=None):
    uid = int(uid)
    row = row or duel_active(uid)
    if not row:
        return duel_create(uid)
    side = _duel_side(row, uid)
    answers = json.loads(row["%s_answers" % side] or "{}")
    picked = json.loads(row["picked"])
    if len(answers) >= len(picked):
        return duel_result(uid, row)
    lv, qidx = picked[len(answers)]
    q = q_of(lv, qidx)
    if not q:
        answers[str(len(answers))] = 0
        _exec("UPDATE px_duel SET %s_answers=? WHERE code=?" % side,
              (json.dumps(answers), row["code"]))
        return duel_view(uid, _one("SELECT * FROM px_duel WHERE code=?", (row["code"],)))
    score = sum(1 for v in answers.values() if v == 1)
    lines = [
        "⚔️ <b>تحدي صديق</b> — كود <code>%s</code>" % row["code"],
        "سؤال %d/%d · صح <b>%d</b>" % (len(answers) + 1, len(picked), score),
        "<i>مستوى %d</i>" % lv,
        "",
        esc(q["q"]),
    ]
    letters = ["أ", "ب", "ج", "د", "هـ"]
    kb = []
    for oi, opt in enumerate(q["options"][:5]):
        kb.append([InlineKeyboardButton("%s) %s" % (letters[oi], clip(opt, 34)),
                                       callback_data="px:du:%d" % oi)])
    kb.append([InlineKeyboardButton("🏠 الرئيسية", callback_data="home")])
    return "\n".join(lines), InlineKeyboardMarkup(kb)


def duel_answer(uid, opt):
    uid = int(uid)
    row = duel_active(uid)
    if not row:
        return duel_create(uid)
    side = _duel_side(row, uid)
    answers = json.loads(row["%s_answers" % side] or "{}")
    picked = json.loads(row["picked"])
    if len(answers) >= len(picked):
        return duel_result(uid, row)
    lv, qidx = picked[len(answers)]
    q = q_of(lv, qidx)
    ok = bool(q) and int(q.get("answer", -1)) == int(opt)
    answers[str(len(answers))] = 1 if ok else 0
    _exec("UPDATE px_duel SET %s_answers=? WHERE code=?" % side,
          (json.dumps(answers), row["code"]))
    return duel_view(uid, _one("SELECT * FROM px_duel WHERE code=?", (row["code"],)))


def duel_result(uid, row=None):
    uid = int(uid)
    row = row or duel_active(uid)
    if not row:
        return "مفيش تحدي شغال.", _home_kb()
    picked = json.loads(row["picked"])
    host_ans = json.loads(row["host_answers"] or "{}")
    guest_ans = json.loads(row["guest_answers"] or "{}")
    host_score = sum(1 for v in host_ans.values() if v == 1)
    guest_score = sum(1 for v in guest_ans.values() if v == 1)
    host_done = len(host_ans) >= len(picked)
    guest_done = len(guest_ans) >= len(picked)
    if not (host_done and guest_done):
        mine = "خلصت" if (_duel_side(row, uid) == "host" and host_done) or (
            _duel_side(row, uid) == "guest" and guest_done) else "لسه"
        text = ("⚔️ <b>تحدي %s</b>\n\nإنت %s. مستنيين صاحبك يخلّص.\n"
                "الكود: <code>%s</code>" % (row["code"], mine, row["code"]))
        return text, InlineKeyboardMarkup([[InlineKeyboardButton("🏠 الرئيسية", callback_data="home")]])
    _exec("UPDATE px_duel SET state='done', host_score=?, guest_score=? WHERE code=?",
          (host_score, guest_score, row["code"]))
    host, guest = int(row["host"]), int(row["guest"] or 0)
    if host_score > guest_score:
        award(host, DUEL_WIN_XP, "duel_win", row["code"])
        award(guest, DUEL_PLAY_XP, "duel_play", row["code"])
        verdict = "كسبت! 🎉" if uid == host else "خسرت التحدي — المرة الجاية 💪"
    elif guest_score > host_score:
        award(guest, DUEL_WIN_XP, "duel_win", row["code"])
        award(host, DUEL_PLAY_XP, "duel_play", row["code"])
        verdict = "كسبت! 🎉" if uid == guest else "خسرت التحدي — المرة الجاية 💪"
    else:
        award(host, DUEL_PLAY_XP, "duel_play", row["code"])
        award(guest, DUEL_PLAY_XP, "duel_play", row["code"])
        verdict = "تعادل! 🤝"
    lines = [
        "⚔️ <b>نتيجة التحدي %s</b>" % row["code"],
        "",
        "إنت: <b>%d</b> من %d" % (host_score if uid == host else guest_score, len(picked)),
        "صاحبك: <b>%d</b> من %d" % (guest_score if uid == host else host_score, len(picked)),
        "",
        verdict,
    ]
    note_event(uid, "duel_done", "%d-%d" % (host_score, guest_score))
    return "\n".join(lines), InlineKeyboardMarkup(
        [[InlineKeyboardButton("⚔️ تحدي جديد", callback_data="px:duelnew")],
         [InlineKeyboardButton("🏠 الرئيسية", callback_data="home")]]
    )


# ------------------------------------------------------------------ فهرس المستويات
def levels_index_text(uid):
    uid = int(uid)
    seen = db.lessons_seen_all(uid) or {}
    hidden = hidden_levels(uid)
    pinned = pinned_levels(uid)
    lines = ["📚 <b>فهرس المستويات</b>", ""]
    done_total = 0
    for lv in C.index()["levels"]:
        n = lv["n"]
        total = len(lv["lessons"])
        done = int(seen.get(n, 0))
        done_total += done
        pct = int(round(100.0 * done / total)) if total else 0
        marks = ""
        if n in pinned:
            marks += "📌"
        if n in hidden:
            marks += "🙈"
        state = "✅" if done >= total else ("🔓" if done or n <= reached_level(uid) else "🔒")
        lines.append("%s%s م%d — %s %d%% (%d/%d) %s" % (
            marks, state, n, bar(pct, 6), pct, done, total, clip(lv.get("title", ""), 24)))
    lines.append("")
    lines.append("إجمالي الدروس اللي خلصتها: <b>%d</b>" % done_total)
    lines.append("اضغط على أي مستوى تبدأ منه على طول.")
    return "\n".join(lines)


def levels_index_kb(uid, per_row=3):
    rows = []
    line = []
    for lv in C.index()["levels"]:
        n = lv["n"]
        line.append(InlineKeyboardButton("م%d" % n, callback_data="lv:%d" % n))
        if len(line) == per_row:
            rows.append(line)
            line = []
    if line:
        rows.append(line)
    rows.append([InlineKeyboardButton("⚙️ تخصيص المستويات", callback_data="px:prefs"),
                 InlineKeyboardButton("🏠 الرئيسية", callback_data="home")])
    return InlineKeyboardMarkup(rows)



# ------------------------------------------------------------------ اقتراحاتي للمشرف
FEEDBACK_MAX = 500
FEEDBACK_PER_DAY = 3


def feedback_today(uid) -> int:
    _d0, _d1 = day_bounds()
    row = _one("SELECT COUNT(*) n FROM px_feedback WHERE user_id=? AND ts>=? AND ts<?",
               (int(uid), _d0, _d1)) or {}
    return int(row.get("n") or 0)


def add_feedback(uid, body):
    uid = int(uid)
    text = (body or "").strip()
    if len(text) < 5:
        return False, "اكتب اقتراحك في ٥ حروف على الأقل."
    if len(text) > FEEDBACK_MAX:
        return False, "الاقتراح طويل أوي — اختصره لـ%d حرف." % FEEDBACK_MAX
    if feedback_today(uid) >= FEEDBACK_PER_DAY:
        return False, "وصلت الحد (%d اقتراحات في اليوم) — ابعت بكرة." % FEEDBACK_PER_DAY
    _exec("INSERT INTO px_feedback(user_id,body) VALUES(?,?)", (uid, text))
    note_event(uid, "feedback", text[:60])
    return True, "📮 وصلني اقتراحك — شكرًا! المشرف هيشوفه."


def feedback_text(uid):
    uid = int(uid)
    rows = _all("SELECT body, ts, seen FROM px_feedback WHERE user_id=? ORDER BY id DESC LIMIT 5",
                (uid,))
    lines = ["📮 <b>اقتراحاتي</b>", ""]
    lines.append("عندك اقتراح أو ملاحظة على البوت؟ اكتب:")
    lines.append("<code>/suggest عايز قسم للمراجعة السريعة</code>")
    lines.append("")
    lines.append("الحد: %d اقتراح في اليوم." % FEEDBACK_PER_DAY)
    if rows:
        lines.append("")
        lines.append("<b>اللي بعته قبل كده:</b>")
        for r in rows:
            mark = "✅" if int(r["seen"] or 0) else "⏳"
            lines.append("%s %s — %s" % (mark, str(r["ts"])[:10], esc(clip(r["body"], 50))))
    return "\n".join(lines)


def feedback_inbox(limit=15):
    rows = _all("SELECT f.id, f.user_id, f.body, f.ts, r.name FROM px_feedback f "
                "LEFT JOIN registrations r ON r.user_id=f.user_id "
                "ORDER BY f.id DESC LIMIT ?", (int(limit),))
    return rows


def feedback_panel():
    rows = feedback_inbox()
    if not rows:
        return "📮 <b>الاقتراحات</b>\n\nمفيش اقتراحات لسه."
    lines = ["📮 <b>الاقتراحات</b> — آخر %d" % len(rows), ""]
    for r in rows:
        lines.append("• <b>%s</b> (%s)\n  %s" % (esc(clip(r.get("name") or "طالب", 20)),
                                                str(r["ts"])[:10], esc(clip(r["body"], 70))))
    _exec("UPDATE px_feedback SET seen=1 WHERE seen=0")
    return "\n".join(lines)



# ------------------------------------------------------------------ اختبار تحديد المستوى
PLACE_N = 10


def place_row(uid):
    return _one("SELECT * FROM px_place WHERE user_id=?", (int(uid),))


def _place_pick(uid):
    """١٠ أسئلة موزعة على المستويات من الأول لآخر مستوى متاح."""
    levels = [lv["n"] for lv in C.index()["levels"]]
    if not levels:
        return []
    pool = mcq_pool(C.levels_count())
    picked = []
    step = max(1, len(levels) // PLACE_N)
    for i, lv in enumerate(levels[::step][:PLACE_N]):
        options = [p for p in pool if p[0] == lv]
        if not options:
            continue
        rnd = random.Random("place:%d:%d:%f" % (int(uid), lv, time.time()))
        picked.append(list(rnd.choice(options)))
    if len(picked) < PLACE_N:
        rnd = random.Random("place-fill:%d:%f" % (int(uid), time.time()))
        for p in rnd.sample(pool, min(len(pool), PLACE_N - len(picked))):
            if list(p) not in picked:
                picked.append(list(p))
    return picked[:PLACE_N]


def place_start(uid):
    uid = int(uid)
    row = place_row(uid)
    if row and row.get("state") == "live":
        return place_view(uid)
    picked = _place_pick(uid)
    if not picked:
        return "مفيش أسئلة كفاية دلوقتي.", _home_kb()
    _exec("INSERT INTO px_place(user_id,picked,answers,state) VALUES(?,?,?, 'live') "
          "ON CONFLICT(user_id) DO UPDATE SET picked=excluded.picked, answers='{}', "
          "state='live', result=0, ts=CURRENT_TIMESTAMP",
          (uid, json.dumps(picked), "{}"))
    note_event(uid, "place_start", str(len(picked)))
    return place_view(uid)


def place_view(uid):
    uid = int(uid)
    row = place_row(uid)
    if not row or row.get("state") != "live":
        return place_start(uid)
    picked = json.loads(row["picked"])
    answers = json.loads(row["answers"] or "{}")
    if len(answers) >= len(picked):
        return place_finish(uid, row)
    lv, qidx = picked[len(answers)]
    q = q_of(lv, qidx)
    if not q:
        answers[str(len(answers))] = 0
        _exec("UPDATE px_place SET answers=? WHERE user_id=?", (json.dumps(answers), uid))
        return place_view(uid)
    lines = [
        "🎯 <b>اختبار تحديد المستوى</b>",
        "سؤال %d/%d" % (len(answers) + 1, len(picked)),
        "",
        esc(q["q"]),
    ]
    letters = ["أ", "ب", "ج", "د", "هـ"]
    kb = []
    for oi, opt in enumerate(q["options"][:5]):
        kb.append([InlineKeyboardButton("%s) %s" % (letters[oi], clip(opt, 34)),
                                       callback_data="px:pa:%d" % oi)])
    kb.append([InlineKeyboardButton("🏠 الرئيسية", callback_data="home")])
    return "\n".join(lines), InlineKeyboardMarkup(kb)


def place_answer(uid, opt):
    uid = int(uid)
    row = place_row(uid)
    if not row or row.get("state") != "live":
        return place_start(uid)
    picked = json.loads(row["picked"])
    answers = json.loads(row["answers"] or "{}")
    if len(answers) >= len(picked):
        return place_finish(uid, row)
    lv, qidx = picked[len(answers)]
    q = q_of(lv, qidx)
    ok = bool(q) and int(q.get("answer", -1)) == int(opt)
    answers[str(len(answers))] = 1 if ok else 0
    _exec("UPDATE px_place SET answers=? WHERE user_id=?", (json.dumps(answers), uid))
    return place_view(uid)


def place_level(uid, row=None):
    """أعلى مستوى جاوبت فيه صح — نقطة البداية المقترحة."""
    row = row or place_row(uid)
    if not row:
        return 1
    picked = json.loads(row["picked"])
    answers = json.loads(row["answers"] or "{}")
    by_level = {}
    for i, (lv, _q) in enumerate(picked):
        if str(i) not in answers:
            continue
        good, total = by_level.get(lv, (0, 0))
        by_level[lv] = (good + (1 if answers[str(i)] else 0), total + 1)
    best = 1
    for lv in sorted(by_level):
        good, total = by_level[lv]
        if total and good / total >= 0.6:
            best = max(best, lv)
    return best


def place_finish(uid, row=None):
    uid = int(uid)
    row = row or place_row(uid)
    if not row:
        return "مفيش اختبار شغال.", _home_kb()
    picked = json.loads(row["picked"])
    answers = json.loads(row["answers"] or "{}")
    score = sum(1 for v in answers.values() if v == 1)
    level = place_level(uid, row)
    _exec("UPDATE px_place SET state='done', result=? WHERE user_id=?", (level, uid))
    db.set_position(uid, level=level, lesson=1)
    _HOME_CACHE.pop(uid, None)
    note_event(uid, "place_done", "%d@%d" % (score, level))
    lines = [
        "🎯 <b>نتيجة تحديد المستوى</b>",
        "",
        "جاوبت صح: <b>%d</b> من %d" % (score, len(picked)),
        "المستوى المقترح للبداية: <b>%d</b>" % level,
        "",
    ]
    if score >= 8:
        lines.append("💪 مستواك عالي — ابدأ من مستوى %d وكمّل." % level)
    elif score >= 5:
        lines.append("👌 نص الطريق — ابدأ من مستوى %d وابنِ عليه." % level)
    else:
        lines.append("🎯 نبدأ من الأول: مستوى %d — درس ورا درس." % level)
    kb = InlineKeyboardMarkup(
        [[InlineKeyboardButton("▶️ ابدأ من مستوى %d" % level, callback_data="lv:%d" % level)],
         [InlineKeyboardButton("🎯 تحدي اليوم", callback_data="px:daily"),
          InlineKeyboardButton("🏠 الرئيسية", callback_data="home")]]
    )
    return "\n".join(lines), kb


# ------------------------------------------------------------------ تقرير الشهر
def month_report(uid):
    uid = int(uid)
    start = today().replace(day=1)
    end = today()
    _ua, _ub = range_bounds(start, end)
    les = _one("SELECT COUNT(*) n FROM lesson_progress WHERE user_id=? "
               "AND seen_at>=? AND seen_at<?",
               (uid, _ua, _ub)) or {}
    xp = 0
    days = set()
    for row in _all("SELECT data, ts FROM px_events WHERE user_id=? AND kind='xp' "
                    "AND ts>=? AND ts<?",
                    (uid, _ua, _ub)):
        try:
            xp += int(str(row.get("data") or "").rsplit(":", 1)[-1])
        except ValueError:
            pass
        days.add(str(row.get("ts") or "")[:10])
    ans = _one("SELECT COUNT(*) n, COALESCE(SUM(correct),0) c FROM quiz_answers WHERE user_id=? "
               "AND answered_at>=? AND answered_at<?",
               (uid, _ua, _ub)) or {}
    mocks = _one("SELECT COUNT(*) n, COALESCE(MAX(score),0) best FROM px_mock WHERE user_id=? "
                 "AND state='done' AND started>=? AND started<?",
                 (uid, _ua, _ub)) or {}
    badges = _one("SELECT COUNT(*) n FROM px_badges WHERE user_id=? "
                  "AND ts>=? AND ts<?",
                  (uid, _ua, _ub)) or {}
    answers = int(ans.get("n") or 0)
    return {
        "lessons": int(les.get("n") or 0), "xp": xp, "days": len(days),
        "answers": answers,
        "acc": int(round(100.0 * int(ans.get("c") or 0) / answers)) if answers else 0,
        "mocks": int(mocks.get("n") or 0), "best_mock": int(mocks.get("best") or 0),
        "badges": int(badges.get("n") or 0),
    }


def month_text(uid):
    m = month_report(uid)
    day_of_month = today().day
    lines = ["📅 <b>تقرير الشهر</b> — لحد النهارده (%d يوم)" % day_of_month, ""]
    lines.append("📖 دروس: <b>%d</b>" % m["lessons"])
    lines.append("⚡ نقاط: <b>%d XP</b>" % m["xp"])
    lines.append("📅 أيام نشاط: <b>%d</b>" % m["days"])
    if m["answers"]:
        lines.append("🧠 إجابات: <b>%d</b> · دقة: <b>%d%%</b>" % (m["answers"], m["acc"]))
    if m["mocks"]:
        lines.append("⏱ امتحانات محاكاة: <b>%d</b> · أفضل %d%%" % (m["mocks"], m["best_mock"]))
    if m["badges"]:
        lines.append("🏅 أوسمة جديدة: <b>%d</b>" % m["badges"])
    lines.append("")
    pace = m["days"] / max(1, day_of_month)
    if pace >= 0.7:
        lines.append("🔥 إنت منتظم — كمّل كده.")
    elif pace >= 0.4:
        lines.append("👌 متوسط — يومين زيادة في الأسبوع هيفرقوا.")
    else:
        lines.append("💡 ابدأ بدرس واحد في اليوم — الباقي بييجي لوحده.")
    return "\n".join(lines)



# ------------------------------------------------------------------ مكاني في الفصل
def class_week_xp(days=7):
    """نقاط كل طالب في آخر N يوم (من سجل الأحداث)."""
    _u0, _ = day_bounds(today() - dt.timedelta(days=days - 1))
    totals = {}
    for row in _all("SELECT user_id, data FROM px_events WHERE kind='xp' AND ts>=?",
                    (_u0,)):
        uid = int(row["user_id"] or 0)
        if uid <= 0:
            continue
        try:
            totals[uid] = totals.get(uid, 0) + int(str(row.get("data") or "").rsplit(":", 1)[-1])
        except ValueError:
            continue
    return totals


def class_position(uid):
    uid = int(uid)
    totals = class_week_xp()
    mine = int(totals.get(uid, 0))
    values = [v for v in totals.values() if v > 0]
    if not values:
        return {"mine": mine, "avg": 0, "rank": None, "players": 0, "top": 0, "better": 0}
    values.sort(reverse=True)
    rank = 1 + sum(1 for v in values if v > mine)
    avg = sum(values) / len(values)
    better = sum(1 for v in values if v > mine)
    return {"mine": mine, "avg": avg, "rank": rank if mine > 0 else None,
            "players": len(values), "top": values[0], "better": better}


def class_text(uid):
    uid = int(uid)
    pos = class_position(uid)
    lines = ["📊 <b>مكاني في الفصل</b> — آخر ٧ أيام", ""]
    if not pos["players"]:
        lines.append("محدش خد نقاط الأسبوع ده لسه — كن أول واحد 💪")
        return "\n".join(lines)
    lines.append("نقاطك: <b>%d XP</b>" % pos["mine"])
    lines.append("متوسط الفصل: <b>%d XP</b>" % int(round(pos["avg"])))
    lines.append("أعلى واحد: <b>%d XP</b>" % pos["top"])
    lines.append("")
    if pos["rank"]:
        lines.append("مكانك: <b>#%d</b> من %d طالب نشط." % (pos["rank"], pos["players"]))
        if pos["mine"] >= pos["avg"]:
            lines.append("✅ فوق المتوسط — كمّل.")
        else:
            need = int(round(pos["avg"])) - pos["mine"] + 1
            lines.append("🎯 محتاج <b>%d XP</b> توصل لمتوسط الفصل." % max(1, need))
        if pos["rank"] > 1:
            lines.append("فاضل <b>%d XP</b> تبقى الأول." % max(1, pos["top"] - pos["mine"] + 1))
    else:
        lines.append("إنت مش في القايمة — خد نقاط الأسبوع ده وهتلاقي نفسك هنا.")
    prog = class_goal_progress()
    lines.append("")
    lines.append("🏆 هدف الفصل: %d/%d XP — <code>%s</code> %d%%"
                 % (prog["total"], prog["target"], bar(prog["pct"]), prog["pct"]))
    lines.append("")
    lines.append("الترتيب بيتحسب من نقاط الأسبوع الحقيقي، مش تقديرات.")
    return "\n".join(lines)


# ------------------------------------------------------------------ هبدأ بإيه دلوقتي؟
def next_step(uid):
    """أفضل خطوة للطالب دلوقتي: (عنوان، شرح، كيبورد)."""
    uid = int(uid)
    due = srs_count(uid)
    rem = remaining_lessons(uid)
    weak = weak_levels(uid, 1)
    daily = daily_row(uid, create=False)
    daily_done = bool(daily and daily.get("done"))
    lines = []
    if due >= 5:
        lines.append("🃏 عندك <b>%d بطاقة مراجعة</b> مستحقة — دي أسرع حاجة تثبّت اللي فات." % due)
        kb = InlineKeyboardMarkup([[InlineKeyboardButton("🃏 راجع البطاقات", callback_data="px:srs")],
                                   [InlineKeyboardButton("🏠 الرئيسية", callback_data="home")]])
        return "\n".join(lines), kb
    pend = next_pending_assignment(uid)
    if pend:
        a, nxt, adone, atotal = pend
        due_txt = (" — تسليم %s" % str(a["due"])[5:]) if a["due"] else ""
        lines.append("📝 عندك واجب مستني: <b>مستوى %d دروس %d→%d</b>%s" % (
            int(a["level"]), int(a["from_lesson"]), int(a["to_lesson"]), due_txt))
        lines.append("عملت <b>%d</b> من <b>%d</b> — الجاي: <b>م%d درس %d</b>." % (
            adone, atotal, int(a["level"]), nxt))
        kb = InlineKeyboardMarkup([
            [InlineKeyboardButton("📖 افتح الدرس", callback_data="lv:%d" % int(a["level"]))],
            [InlineKeyboardButton("📝 تفاصيل الواجب", callback_data="px:homework")],
            [InlineKeyboardButton("🏠 الرئيسية", callback_data="home")]])
        return "\n".join(lines), kb
    if not daily_done:
        lines.append("🎯 تحدي اليوم لسه ما اتعملش — ٥ أسئلة ودقيقتين.")
        kb = InlineKeyboardMarkup([[InlineKeyboardButton("🎯 تحدي اليوم", callback_data="px:daily")],
                                   [InlineKeyboardButton("🏠 الرئيسية", callback_data="home")]])
        return "\n".join(lines), kb
    if weak:
        lv, wrong = weak[0]
        lines.append("🧩 أكتر مستوى بتغلط فيه: <b>م%d</b> — <b>%d</b> غلطة. تدريب مركّز عليه."
                     % (lv, wrong))
        kb = InlineKeyboardMarkup([[InlineKeyboardButton("🧩 ابدأ التدريب", callback_data="px:drill")],
                                   [InlineKeyboardButton("🏠 الرئيسية", callback_data="home")]])
        return "\n".join(lines), kb
    if rem:
        lv, lesson, title = rem[0]
        lines.append("📖 الخطوة الجاية: <b>م%d — الدرس %d</b>" % (lv, lesson))
        lines.append(esc(clip(title, 50)))
        kb = InlineKeyboardMarkup([[InlineKeyboardButton("📖 افتح الدرس", callback_data="lv:%d" % lv)],
                                   [InlineKeyboardButton("🏠 الرئيسية", callback_data="home")]])
        return "\n".join(lines), kb
    lines.append("🎉 خلّصت المنهج! راجع ببطاقات المراجعة أو جرّب امتحان محاكاة.")
    kb = InlineKeyboardMarkup([[InlineKeyboardButton("⏱ امتحان محاكاة", callback_data="px:mock")],
                               [InlineKeyboardButton("🏠 الرئيسية", callback_data="home")]])
    return "\n".join(lines), kb


def next_step_text(uid):
    body, kb = next_step(uid)
    return "💡 <b>هبدأ بإيه؟</b>\n\n" + body, kb



# ------------------------------------------------------------------ كراسة الأخطاء
def mistake_rows(uid, limit=12):
    """أخطاء الطالب اللي لسه ما اتقفلتش، الأكتر تكرارًا الأول."""
    return _all(
        "SELECT level, qidx, hits, seen_at FROM mistakes "
        "WHERE user_id=? AND mastered=0 ORDER BY hits DESC, seen_at DESC LIMIT ?",
        (int(uid), int(limit)),
    )


def mistakes_count(uid) -> int:
    row = _one("SELECT COUNT(*) n FROM mistakes WHERE user_id=? AND mastered=0", (int(uid),))
    return int(row["n"]) if row else 0


def mistakes_total(uid) -> int:
    row = _one("SELECT COUNT(*) n FROM mistakes WHERE user_id=?", (int(uid),))
    return int(row["n"]) if row else 0


def master_mistake(uid, lv, qidx) -> bool:
    """يقفل السؤال بعد ما الطالب يفهمه."""
    try:
        _exec("UPDATE mistakes SET mastered=1 WHERE user_id=? AND level=? AND qidx=?",
              (int(uid), int(lv), int(qidx)))
        note_event(uid, "mistake_fixed", "%s:%s" % (lv, qidx))
        return True
    except Exception:  # noqa: BLE001
        return False


# --------------------------------------------------- ملاحظة على الغلطة
def _ensure_mistake_note_col():
    try:
        _exec("ALTER TABLE mistakes ADD COLUMN note TEXT")
    except Exception:  # noqa: BLE001
        pass


def set_mistake_note(uid, lv, qidx, text):
    """يحفظ سبب الغلطة على السؤال نفسه (مرة واحدة وبتفضل معاه)."""
    uid = int(uid)
    try:
        lv, qidx = int(str(lv).strip()), int(str(qidx).strip())
    except (TypeError, ValueError):
        return False, "اكتب المستوى ورقم السؤال: <code>/mistakenote 3 5 نسيت الترتيب</code>"
    note = " ".join(str(text or "").split())[:200]
    if not note:
        return False, "اكتب الملاحظة: <code>/mistakenote %d %d نسيت الترتيب</code>" % (lv, qidx)
    _ensure_mistake_note_col()
    row = _one("SELECT * FROM mistakes WHERE user_id=? AND level=? AND qidx=?",
               (uid, lv, qidx))
    if not row:
        return False, "السؤال ده مش في أخطاءك — الأخطاء بس اللي تقدر تكتب عليها."
    _exec("UPDATE mistakes SET note=? WHERE user_id=? AND level=? AND qidx=?",
          (note, uid, lv, qidx))
    return True, "📝 اتسجلت ملاحظتك على م%d س%d: «%s»" % (lv, qidx, note[:80])


def mistake_note_rows(uid, limit=20):
    """أخطاء مكتوب عليها ملاحظة، الأحدث الأول."""
    _ensure_mistake_note_col()
    rows = _all(
        "SELECT level, qidx, hits, mastered, note, seen_at FROM mistakes "
        "WHERE user_id=? AND note IS NOT NULL AND note<>'' "
        "ORDER BY COALESCE(seen_at,'') DESC LIMIT ?", (int(uid), int(limit)))
    return [{"lv": int(r["level"]), "qidx": int(r["qidx"]), "hits": int(r["hits"] or 0),
             "mastered": int(r["mastered"] or 0), "note": str(r["note"] or ""),
             "seen": str(r["seen_at"] or "")[:10]} for r in rows]


def mistakenotes_text(uid):
    uid = int(uid)
    rows = mistake_note_rows(uid)
    open_all = _scalar("SELECT COUNT(*) FROM mistakes WHERE user_id=? AND mastered=0", (uid,)) or 0
    lines = ["📝 <b>ملاحظاتك على أخطائك</b>", ""]
    if not rows:
        lines.append("لسه مفيش ملاحظات على أخطاء.")
        lines.append("")
        lines.append("افتح <code>/mistakes</code> واكتب سبب الغلطة: "
                     "<code>/mistakenote 3 5 نسيت الترتيب</code>")
        if open_all:
            lines.append("عندك <b>%d</b> غلطة مفتوحة." % int(open_all))
        return "\n".join(lines)
    for r in rows[:10]:
        mark = "✅" if r["mastered"] else "🔴"
        lines.append("%s م%d س%d — «%s»" % (mark, r["lv"], r["qidx"], esc(r["note"][:70])))
    lines.append("")
    lines.append("ملاحظة على سؤال تاني: <code>/mistakenote المستوى رقم_السؤال النص</code>")
    return "\n".join(lines)


def mistakes_sheet(uid, lv, limit=12):
    """أخطاء مستوى معيّن مع نص السؤال والإجابة الصح وسببها وملاحظتك."""
    uid = int(uid)
    try:
        lv = int(str(lv).strip())
    except (TypeError, ValueError):
        return None
    _ensure_mistake_note_col()
    rows = _all(
        "SELECT qidx, hits, mastered, note FROM mistakes WHERE user_id=? AND level=? "
        "AND mastered=0 ORDER BY hits DESC, qidx LIMIT ?", (uid, lv, int(limit)))
    out = []
    for r in rows:
        q = q_of(lv, int(r["qidx"]))
        if not q:
            continue
        opts = [str(x) for x in (q.get("options") or [])]
        try:
            ans = int(q.get("answer") or 0)
        except (TypeError, ValueError):
            ans = 0
        out.append({"qidx": int(r["qidx"]), "hits": int(r["hits"] or 0),
                    "q": str(q.get("q") or ""), "opts": opts, "ans": ans,
                    "why": str(q.get("why") or ""), "note": str(r["note"] or "")})
    return out


def mistakes_sheet_text(uid, lv):
    uid = int(uid)
    try:
        lvn = int(str(lv).strip())
    except (TypeError, ValueError):
        return "اكتب رقم المستوى: <code>/mistakesheet 3</code>"
    rows = mistakes_sheet(uid, lvn)
    lines = ["📄 <b>ورقة مراجعة أخطاء م%d</b>" % lvn, ""]
    if rows is None:
        return "اكتب رقم المستوى: <code>/mistakesheet 3</code>"
    if not rows:
        lines.append("مفيش أخطاء مفتوحة في المستوى ده ✅")
        lines.append("")
        lines.append("جرّب مستوى تاني، أو شوف كل أخطائك: <code>/mistakes</code>")
        return "\n".join(lines)
    for i, r in enumerate(rows, 1):
        lines.append("<b>%d)</b> %s" % (i, esc(r["q"][:220])))
        if r["opts"]:
            lines.append("   ✅ الإجابة: %s" % esc(r["opts"][r["ans"]][:80]))
        if r["why"]:
            lines.append("   <i>%s</i>" % esc(r["why"][:200]))
        if r["note"]:
            lines.append("   📝 ملاحظتك: %s" % esc(r["note"][:120]))
        lines.append("   غلطت فيها <b>%d</b> مرة · سؤال س%d" % (r["hits"], r["qidx"]))
    lines.append("")
    lines.append("ذاكرها وبعدين اثبتها: <code>/drill %d</code>" % lvn)
    return "\n".join(lines)


# --------------------------------------------------- ملاحظات على الدروس
LESSON_NOTES_DDL = """CREATE TABLE IF NOT EXISTS px_lesson_notes(
    user_id INTEGER NOT NULL, level INTEGER NOT NULL, lesson INTEGER NOT NULL,
    note TEXT NOT NULL DEFAULT '', updated TEXT DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY(user_id, level, lesson))"""


def _ensure_lesson_notes():
    try:
        _exec(LESSON_NOTES_DDL)
    except Exception:  # noqa: BLE001
        pass


def lesson_title_of(lv, lesson):
    try:
        lessons = C.level(int(lv)).get("lessons") or []
        return str(lessons[int(lesson) - 1].get("title") or "")
    except (IndexError, KeyError, TypeError, ValueError):
        return ""


def set_lesson_note(uid, lv, lesson, text):
    """ملاحظة الطالب على درس معيّن — بتفضل معاه وبتتجمع في ورقة المستوى."""
    uid = int(uid)
    _ensure_lesson_notes()
    try:
        lv, lesson = int(str(lv).strip()), int(str(lesson).strip())
    except (TypeError, ValueError):
        return False, "اكتب المستوى ورقم الدرس: <code>/lessonnote 3 2 راجع المثال التاني</code>"
    if lv < 1 or lv > C.levels_count():
        return False, "المستوى لازم يكون من ١ لـ %d." % C.levels_count()
    title = lesson_title_of(lv, lesson)
    if not title:
        return False, "مفيش درس رقم %d في المستوى %d." % (lesson, lv)
    note = " ".join(str(text or "").split())[:240]
    if not note:
        return False, "اكتب الملاحظة: <code>/lessonnote %d %d راجع المثال التاني</code>" % (lv, lesson)
    _exec("INSERT INTO px_lesson_notes(user_id,level,lesson,note,updated) VALUES(?,?,?,?,?) "
          "ON CONFLICT(user_id,level,lesson) DO UPDATE SET note=excluded.note, "
          "updated=excluded.updated",
          (uid, lv, lesson, note, now().strftime("%Y-%m-%d %H:%M:%S")))
    return True, "📝 اتسجلت ملاحظتك على م%d · %s" % (lv, title)


def lesson_note_rows(uid, lv=None, limit=30):
    _ensure_lesson_notes()
    if lv:
        rows = _all("SELECT level, lesson, note, updated FROM px_lesson_notes "
                    "WHERE user_id=? AND level=? ORDER BY lesson LIMIT ?",
                    (int(uid), int(lv), int(limit)))
    else:
        rows = _all("SELECT level, lesson, note, updated FROM px_lesson_notes "
                    "WHERE user_id=? ORDER BY level, lesson LIMIT ?",
                    (int(uid), int(limit)))
    out = []
    for r in rows:
        lv_i, ls = int(r["level"]), int(r["lesson"])
        out.append({"lv": lv_i, "lesson": ls, "note": str(r["note"] or ""),
                    "title": lesson_title_of(lv_i, ls) or ("درس %d" % ls),
                    "updated": str(r["updated"] or "")[:10]})
    return out


def lessonnotes_text(uid):
    uid = int(uid)
    rows = lesson_note_rows(uid)
    lines = ["📝 <b>ملاحظاتك على الدروس</b>", ""]
    if not rows:
        lines.append("لسه مفيش ملاحظات على دروس.")
        lines.append("")
        lines.append("وانت في الدرس اكتب: <code>/lessonnote 1 2 راجع المثال</code>")
        return "\n".join(lines)
    lines.append("عندك <b>%d</b> ملاحظة." % len(rows))
    lines.append("")
    for r in rows[:12]:
        lines.append("• م%d · %s — «%s»" % (r["lv"], esc(r["title"][:40]),
                                            esc(r["note"][:80])))
    lines.append("")
    lines.append("ورقة مستوى كامل: <code>/lessonnotesheet 3</code>")
    return "\n".join(lines)


def lesson_notes_sheet_text(uid, lv):
    uid = int(uid)
    try:
        lvn = int(str(lv).strip())
    except (TypeError, ValueError):
        return "اكتب رقم المستوى: <code>/lessonnotesheet 3</code>"
    rows = lesson_note_rows(uid, lv=lvn)
    lines = ["📄 <b>ملاحظاتك في م%d</b>" % lvn, ""]
    if not rows:
        lines.append("مفيش ملاحظات على دروس المستوى ده.")
        lines.append("")
        lines.append("ابدأ من الدرس اللي محتاجه: <code>/lessonnote %d 1 ملاحظتي</code>" % lvn)
        return "\n".join(lines)
    for r in rows:
        lines.append("<b>%s</b>" % esc(r["title"][:60]))
        lines.append("   %s" % esc(r["note"][:220]))
        lines.append("   <i>آخر تحديث %s</i>" % r["updated"])
    lines.append("")
    lines.append("راجع المستوى: <code>/drill %d</code>" % lvn)
    return "\n".join(lines)


def mistake_detail_text(uid, lv, qidx):
    """السؤال كامل + الصح + ليه + عدد مرات الغلط."""
    q = q_of(lv, qidx)
    if not q:
        return "السؤال ده مش موجود في المنهج الحالي.", _home_kb()
    row = _one("SELECT hits, mastered FROM mistakes WHERE user_id=? AND level=? AND qidx=?",
               (int(uid), int(lv), int(qidx))) or {}
    hits = int(row.get("hits") or 0)
    lines = ["📕 <b>كراسة الأخطاء</b> — مستوى %d" % int(lv), ""]
    lines.append(esc(clip(q.get("q", ""), 400)))
    lines.append("")
    opts = q.get("options") or []
    try:
        right = int(q.get("answer", 0))
    except (TypeError, ValueError):
        right = 0
    for i, opt in enumerate(opts):
        mark = "✅" if i == right else "▫️"
        lines.append("%s %s" % (mark, esc(clip(opt, 90))))
    why = q.get("why") or ""
    if why:
        lines.append("")
        lines.append("💡 " + esc(clip(why, 300)))
    if hits:
        lines.append("")
        lines.append("<i>غلطت فيها %d مرة.</i>" % hits)
    if row.get("mastered"):
        lines.append("✅ السؤال ده متقفل في كراستك.")
        rows = [[InlineKeyboardButton("📕 كراسة الأخطاء", callback_data="px:mistakes")],
                [InlineKeyboardButton("🏠 الرئيسية", callback_data="home")]]
    else:
        rows = [[InlineKeyboardButton("✅ فهمتها — شيلها", callback_data="px:misok:%d:%d" % (int(lv), int(qidx)))],
                [InlineKeyboardButton("📕 كراسة الأخطاء", callback_data="px:mistakes"),
                 InlineKeyboardButton("🏠 الرئيسية", callback_data="home")]]
    return "\n".join(lines), InlineKeyboardMarkup(rows)


def mistakes_text(uid):
    rows = mistake_rows(uid, 10)
    total = mistakes_count(uid)
    fixed = mistakes_total(uid) - total
    lines = ["📕 <b>كراسة أخطائي</b>", ""]
    if not total:
        lines.append("مفيش أخطاء مفتوحة — يا إما لسه ما جاوبتش، يا إما فهمت كل حاجة ✅")
        if fixed:
            lines.append("<i>قفلت %d سؤال قبل كده 👏</i>" % fixed)
        return "\n".join(lines), InlineKeyboardMarkup(
            [[InlineKeyboardButton("🏠 الرئيسية", callback_data="home")]])
    lines.append("عندك <b>%d</b> سؤال غلط لسه محتاج مراجعة." % total)
    if fixed:
        lines.append("<i>قفلت %d قبل كده 👏</i>" % fixed)
    lines.append("")
    _ensure_mistake_reason_col()
    _ensure_mistake_note_col()
    for i, r in enumerate(rows, 1):
        q = q_of(r["level"], r["qidx"]) or {}
        lines.append("%d) م%d — %s" % (i, int(r["level"]), esc(clip(q.get("q", "سؤال"), 60))))
        lines.append("   <i>%d غلطة</i>" % int(r["hits"] or 1))
        _extra = _one("SELECT COALESCE(reason,'') AS reason, COALESCE(note,'') AS note "
                      "FROM mistakes WHERE user_id=? AND level=? AND qidx=?",
                      (int(uid), int(r["level"]), int(r["qidx"])))
        if _extra:
            _why = str(_extra["reason"] or "").strip()
            _note = str(_extra["note"] or "").strip()
            if _why:
                lines.append("   🏷 سببك: <i>%s</i>" % esc(clip(_why, 20)))
            if _note:
                lines.append("   📝 ملاحظتك: <i>%s</i>" % esc(clip(_note, 60)))
    lines.append("")
    lines.append("اضغط على السؤال تشوف الإجابة الصح وتقفله.")
    kb_rows = []
    for r in rows[:6]:
        q = q_of(r["level"], r["qidx"]) or {}
        kb_rows.append([InlineKeyboardButton(
            "📖 م%d · %s" % (int(r["level"]), clip(q.get("q", "سؤال"), 28)),
            callback_data="px:mis:%d:%d" % (int(r["level"]), int(r["qidx"])))])
    kb_rows.append([InlineKeyboardButton("📝 درّبني على أخطائي", callback_data="px:drill"),
                    InlineKeyboardButton("📊 ترتيبي في مستواي", callback_data="px:lvlrank")])
    kb_rows.append([InlineKeyboardButton("📄 نزّل الكراسة CSV", callback_data="px:miscsv")])
    kb_rows.append([InlineKeyboardButton("🏠 الرئيسية", callback_data="home")])
    return "\n".join(lines), InlineKeyboardMarkup(kb_rows)


def mistakes_csv(uid) -> bytes:
    """كل الأخطاء (المفتوحة والمقفولة) في CSV."""
    import csv
    import io as _io

    buf = _io.StringIO()
    w = csv.writer(buf)
    w.writerow(["level", "question", "correct_answer", "why", "hits", "mastered"])
    for r in _all("SELECT level, qidx, hits, mastered FROM mistakes WHERE user_id=? "
                  "ORDER BY mastered ASC, hits DESC", (int(uid),)):
        q = q_of(r["level"], r["qidx"]) or {}
        try:
            right = (q.get("options") or [])[int(q.get("answer", 0))]
        except (IndexError, TypeError, ValueError):
            right = ""
        w.writerow([int(r["level"]), q.get("q", ""), right, q.get("why", ""),
                    int(r["hits"] or 0), "yes" if r["mastered"] else "no"])
    return buf.getvalue().encode("utf-8-sig")


# ------------------------------------------------------------------ أحسن وقت مذاكرة
def hour_histogram(uid, days=21):
    """عدد أنشطة الطالب في كل ساعة من اليوم (بالتوقيت المحلي)."""
    uid = int(uid)
    _u0, _ = day_bounds(today() - dt.timedelta(days=days - 1))
    hist = {h: 0 for h in range(24)}
    tz = now().tzinfo or dt.timezone.utc
    for row in _all("SELECT ts FROM px_events WHERE user_id=? AND ts>=?",
                    (uid, _u0)):
        ts = str(row.get("ts") or "").replace("Z", "")
        try:
            when = dt.datetime.fromisoformat(ts)
        except (ValueError, TypeError):
            continue
        if when.tzinfo is None:
            when = when.replace(tzinfo=dt.timezone.utc)
        hist[when.astimezone(tz).hour] += 1
    return hist


def best_hour(uid):
    """(الساعة، عدد الأنشطة، إجمالي الأنشطة) — أو (None, 0, 0) لو مفيش داتا."""
    hist = hour_histogram(uid)
    total = sum(hist.values())
    if not total:
        return None, 0, 0
    hour = max(hist, key=lambda h: (hist[h], -h))
    return hour, hist[hour], total


def best_hour_text(uid):
    hour, hits, total = best_hour(uid)
    cur = reminder_at(uid)
    lines = ["🕐 <b>أحسن وقت مذاكرة ليك</b>", ""]
    if hour is None:
        lines.append("لسه مفيش نشاط كفاية عشان أعرف وقتك المفضل.")
        lines.append("ذاكر شوية وأنا أحسبهالك من نشاطك الحقيقي.")
        kb = InlineKeyboardMarkup([[InlineKeyboardButton("🏠 الرئيسية", callback_data="home")]])
        return "\n".join(lines), kb
    lines.append("أكتر وقت بتشتغل فيه: <b>%02d:00 — %02d:00</b>" % (hour, (hour + 1) % 24))
    lines.append("ده %d%% من نشاطك في آخر ٢١ يوم (%d نشاط من %d)."
                 % (int(round(100.0 * hits / max(1, total))), hits, total))
    lines.append("")
    if cur and cur != "off":
        lines.append("تذكيرك اليومي دلوقتي الساعة <b>%s</b>." % cur)
    else:
        lines.append("تذكيرك اليومي مش متظبط.")
    lines.append("")
    lines.append("تحب أظبط التذكير على أحسن وقت؟")
    kb = InlineKeyboardMarkup([
        [InlineKeyboardButton("🕐 ظبّطه على %02d:00" % hour, callback_data="px:sethour:%d" % hour)],
        [InlineKeyboardButton("⏰ إعدادات التذكير", callback_data="px:remind"),
         InlineKeyboardButton("🏠 الرئيسية", callback_data="home")],
    ])
    return "\n".join(lines), kb



# ------------------------------------------------------------------ تحدي الفصل الجماعي
def class_week_total():
    """إجمالي نقاط الفصل الأسبوع ده + عدد اللاعبين."""
    totals = class_week_xp()
    active = {u: v for u, v in totals.items() if v > 0}
    return sum(active.values()), len(active)


def class_goal_target(players=None):
    """هدف الفصل: ١٠٠ XP لكل طالب نشط، بحد أدنى ٢٠٠."""
    if players is None:
        _total, players = class_week_total()
    return max(200, int(players) * 100)


def class_goal_progress():
    total, players = class_week_total()
    target = class_goal_target(players)
    pct = int(round(100.0 * total / target)) if target else 0
    return {"total": total, "players": players, "target": target,
            "pct": min(100, pct), "left": max(0, target - total)}


def week_days_left() -> int:
    """كام يوم فاضل في الأسبوع (الجمعة آخر يوم في مصر)."""
    day = today()
    # weekday: الاثنين 0 … الأحد 6 — الأسبوع بيبدأ السبت عندنا
    offset = (day.weekday() + 2) % 7  # السبت = 0
    return 6 - offset


def class_challenge_text(uid=None):
    prog = class_goal_progress()
    lines = ["🏆 <b>تحدي الفصل الجماعي</b>", ""]
    lines.append("هدف الأسبوع: <b>%d XP</b> للفصل كله." % prog["target"])
    lines.append("<code>%s</code> %d%%" % (bar(prog["pct"]), prog["pct"]))
    lines.append("جمعنا <b>%d XP</b> من %d طالب نشط." % (prog["total"], prog["players"]))
    left_days = week_days_left()
    lines.append("فاضل <b>%d يوم</b> على آخر الأسبوع." % left_days)
    lines.append("")
    if prog["left"] == 0:
        lines.append("🎉 الفصل وصل الهدف! كل واحد خد شارة «فصل الشهر».")
    else:
        per = -(-prog["left"] // max(1, prog["players"])) if prog["players"] else prog["left"]
        lines.append("محتاجين <b>%d XP</b> كمان — يعني حوالي <b>%d XP</b> لكل طالب."
                     % (prog["left"], per))
    if uid:
        mine = int(class_week_xp().get(int(uid), 0))
        if mine:
            share = int(round(100.0 * mine / max(1, prog["total"])))
            lines.append("")
            lines.append("نصيبك: <b>%d XP</b> (%d%% من مجهود الفصل)." % (mine, share))
            if share >= 30:
                lines.append("إنت ساند الفصل لوحدك تقريبًا 💪")
        else:
            lines.append("")
            lines.append("إنت لسه ما ساهمتش الأسبوع ده — أول تحدي يخليك في الحسبة.")
    tops = sorted(((u, v) for u, v in class_week_xp().items() if v > 0),
                  key=lambda kv: kv[1], reverse=True)[:3]
    if tops:
        lines.append("")
        lines.append("<b>أكتر ٣ ساهموا:</b>")
        medals = ["🥇", "🥈", "🥉"]
        for i, (u, v) in enumerate(tops):
            st_row = db.get_student(u) or {}
            name = st_row.get("full_name") or st_row.get("username") or ""
            label = name or ("طالب #%d" % int(u))
            if uid and int(u) == int(uid):
                label = "إنت"
            lines.append("%s %s — %d XP" % (medals[i], esc(clip(label, 22)), v))
    rows = [[InlineKeyboardButton("📊 مكاني في الفصل", callback_data="px:class"),
             InlineKeyboardButton("🏠 الرئيسية", callback_data="home")]]
    return "\n".join(lines), InlineKeyboardMarkup(rows)


# ------------------------------------------------------------------ هدف الأسبوع الشخصي
WEEK_GOAL_CHOICES = [100, 200, 300, 500]


def week_xp(uid) -> int:
    return int(class_week_xp().get(int(uid), 0))


def week_goal(uid) -> int:
    try:
        return int(pref(uid, "global", "week_goal", 0) or 0)
    except (TypeError, ValueError):
        return 0


def set_week_goal(uid, value) -> int:
    try:
        value = int(value)
    except (TypeError, ValueError):
        return 0
    value = max(0, min(5000, value))
    set_pref(uid, "global", "week_goal", str(value))
    return value


def week_goal_hit(uid) -> bool:
    """الهدف اتحقق الأسبوع ده؟ (مرة واحدة لكل أسبوع)."""
    goal = week_goal(uid)
    if goal <= 0:
        return False
    if week_xp(uid) < goal:
        return False
    key = "goal_hit:%d:%s" % (int(uid), week_key())
    if meta_get(key, ""):
        return False
    meta_set(key, today().isoformat())
    return True


def week_goal_text(uid):
    goal = week_goal(uid)
    mine = week_xp(uid)
    lines = ["🎯 <b>هدفي الأسبوع</b>", ""]
    if goal <= 0:
        lines.append("لسه ما حددتش هدف. اختار هدف واقعي وأنا أتابعه معاك.")
        lines.append("")
        lines.append("<i>الهدف بيتقاس بنقاط XP الحقيقية اللي كسبتها الأسبوع ده.</i>")
    else:
        pct = int(round(100.0 * mine / goal)) if goal else 0
        pct = min(100, pct)
        lines.append("الهدف: <b>%d XP</b> — عندك <b>%d XP</b>." % (goal, mine))
        lines.append("<code>%s</code> %d%%" % (bar(pct), pct))
        left = max(0, goal - mine)
        days = week_days_left()
        if left == 0:
            lines.append("✅ خلّصت هدف الأسبوع! لو عايز تحدّي أكبر كبّر الهدف.")
        elif days <= 0:
            lines.append("آخر يوم في الأسبوع — فاضل <b>%d XP</b>، شد حيلك." % left)
        else:
            lines.append("فاضل <b>%d XP</b> في <b>%d يوم</b> — يعني <b>%d XP</b> في اليوم."
                         % (left, days, -(-left // max(1, days))))
    rows = []
    row = []
    for n in WEEK_GOAL_CHOICES:
        row.append(InlineKeyboardButton("🎯 %d XP" % n, callback_data="px:wgoal:%d" % n))
        if len(row) == 2:
            rows.append(row)
            row = []
    if row:
        rows.append(row)
    if goal:
        rows.append([InlineKeyboardButton("🔕 شيل الهدف", callback_data="px:wgoal:0")])
    rows.append([InlineKeyboardButton("🏆 تحدي الفصل", callback_data="px:classgoal"),
                 InlineKeyboardButton("🏠 الرئيسية", callback_data="home")])
    return "\n".join(lines), InlineKeyboardMarkup(rows)



# ------------------------------------------------------------------ تدريب على أخطائي
DRILL_SIZE = 5


def drill_meta_key(uid) -> str:
    return "drill:%d" % int(uid)


def drill_state(uid):
    raw = meta_get(drill_meta_key(uid), "")
    if not raw:
        return None
    try:
        data = json.loads(raw)
    except (ValueError, TypeError):
        return None
    if not isinstance(data, dict) or not data.get("q"):
        return None
    return data


def drill_pick(uid, n=DRILL_SIZE):
    """أهم أسئلة الغلط: الأكتر تكرارًا الأول."""
    rows = mistake_rows(uid, n)
    return [[int(r["level"]), int(r["qidx"])] for r in rows]


def drill_question(data):
    """السؤال الحالي: (level, qidx, سؤال) أو None لو خلص."""
    idx = int(data.get("i") or 0)
    qs = data.get("q") or []
    if idx >= len(qs):
        return None
    lv, qi = int(qs[idx][0]), int(qs[idx][1])
    q = q_of(lv, qi)
    if not q:
        return None
    return lv, qi, q


def drill_start(uid):
    uid = int(uid)
    picked = drill_pick(uid)
    if not picked:
        text = ("📝 <b>تدريب على أخطائي</b>" + chr(10) + chr(10)
                + "مفيش أخطاء متسجلة عندك — يعني إما ما جاوبتش لسه، يا إما قفلت كل حاجة ✅")
        kb = InlineKeyboardMarkup([[InlineKeyboardButton("🏠 الرئيسية", callback_data="home")]])
        return text, kb
    meta_set(drill_meta_key(uid), json.dumps({"q": picked, "i": 0, "ok": 0}))
    note_event(uid, "drill_start", str(len(picked)))
    return drill_render(uid)


def drill_render(uid):
    data = drill_state(uid)
    if not data:
        return ("مفيش تدريب شغال. اضغط «📝 درّبني على أخطائي».", _home_kb())
    cur = drill_question(data)
    if cur is None:
        return drill_finish(uid)
    lv, qi, q = cur
    i = int(data.get("i") or 0)
    total = len(data.get("q") or [])
    lines = ["📝 <b>تدريب على أخطائي</b> — سؤال %d من %d" % (i + 1, total), ""]
    lines.append("مستوى %d" % lv)
    lines.append("")
    lines.append(esc(clip(q.get("q", ""), 400)))
    lines.append("")
    rows = []
    for k, opt in enumerate((q.get("options") or [])[:6]):
        rows.append([InlineKeyboardButton(clip(opt, 55), callback_data="px:dr:%d" % k)])
    rows.append([InlineKeyboardButton("❌ وقّف التدريب", callback_data="px:dr:stop")])
    return "\n".join(lines), InlineKeyboardMarkup(rows)


def drill_answer(uid, choice):
    """يجاوب على سؤال التدريب الحالي ويرجّع (نص، كيبورد)."""
    uid = int(uid)
    data = drill_state(uid)
    if not data:
        return "مفيش تدريب شغال.", _home_kb()
    cur = drill_question(data)
    if cur is None:
        return drill_finish(uid)
    lv, qi, q = cur
    try:
        right = int(q.get("answer", 0))
    except (TypeError, ValueError):
        right = 0
    ok = int(choice) == right
    db.record_answer(uid, lv, qi, ok, q.get("q", ""))
    if ok:
        data["ok"] = int(data.get("ok") or 0) + 1
    data["i"] = int(data.get("i") or 0) + 1
    meta_set(drill_meta_key(uid), json.dumps(data))
    note_event(uid, "drill_answer", "1" if ok else "0")
    head = "✅ صح" if ok else "❌ غلط — الصح: %s" % clip(
        (q.get("options") or [""])[right] if (q.get("options") or []) else "", 60)
    body, kb = drill_render(uid)
    if data["i"] >= len(data.get("q") or []):
        return drill_finish(uid)
    return head + chr(10) + chr(10) + body, kb


def drill_finish(uid):
    uid = int(uid)
    data = drill_state(uid) or {}
    total = len(data.get("q") or [])
    ok = int(data.get("ok") or 0)
    meta_set(drill_meta_key(uid), "")
    xp = ok * 10
    if xp:
        award(uid, xp, "drill", "%d/%d" % (ok, total))
    left = mistakes_count(uid)
    lines = ["🏁 <b>خلصت التدريب</b>", ""]
    if total:
        pct = int(round(100.0 * ok / total))
        lines.append("<code>%s</code> %d/%d صح" % (bar(pct), ok, total))
    if xp:
        lines.append("⚡ كسبت <b>%d XP</b>" % xp)
    lines.append("")
    if left:
        lines.append("فاضل <b>%d</b> سؤال في كراسة الأخطاء." % left)
    else:
        lines.append("كراسة أخطائك فاضية — شغل نظيف ✅")
    rows = [[InlineKeyboardButton("📕 كراسة الأخطاء", callback_data="px:mistakes"),
             InlineKeyboardButton("🔁 درّبني تاني", callback_data="px:drill")],
            [InlineKeyboardButton("🏠 الرئيسية", callback_data="home")]]
    return "\n".join(lines), InlineKeyboardMarkup(rows)


# ------------------------------------------------------------------ ترتيبي في مستواي
def level_rank(uid):
    """ترتيبي بين طلاب نفس المستوى بالـXP + الفرق لللي فوقي."""
    uid = int(uid)
    st = db.get_student(uid) or {}
    lv = int(st.get("last_level") or 1)
    rows = _all("SELECT user_id, xp FROM students WHERE last_level=? ORDER BY xp DESC", (lv,))
    my_xp = int(st.get("xp") or 0)
    better = [int(r["xp"] or 0) for r in rows if int(r["user_id"]) != uid and int(r["xp"] or 0) > my_xp]
    total = len(rows)
    rank = len(better) + 1
    gap = (min(better) - my_xp + 1) if better else 0
    return {"level": lv, "rank": rank, "total": total, "xp": my_xp, "gap": gap,
            "top": int(rows[0]["xp"] or 0) if rows else my_xp}


def level_rank_text(uid):
    r = level_rank(uid)
    lines = ["📊 <b>ترتيبي في مستواي</b>", ""]
    lines.append("إنت في المستوى <b>%d</b>." % r["level"])
    lines.append("عندك <b>%d XP</b>." % r["xp"])
    lines.append("")
    if r["total"] <= 1:
        lines.append("إنت أول واحد في المستوى ده — كن قدوة 💪")
    else:
        lines.append("مكانك <b>#%d</b> من <b>%d</b> طالب في نفس المستوى." % (r["rank"], r["total"]))
        if r["rank"] == 1:
            lines.append("🥇 إنت الأول في مستواك!")
        else:
            lines.append("فاضل <b>%d XP</b> تسبق اللي قبلك." % max(1, r["gap"]))
    lines.append("")
    lines.append("<i>الترتيب بين طلاب نفس المستوى بس، بالـXP الحقيقي.</i>")
    rows = [[InlineKeyboardButton("📊 مكاني في الفصل", callback_data="px:class"),
             InlineKeyboardButton("📈 تقدمي", callback_data="px:mystats")],
            [InlineKeyboardButton("🏠 الرئيسية", callback_data="home")]]
    return "\n".join(lines), InlineKeyboardMarkup(rows)



# ------------------------------------------------------------------ صورة دقتي لكل مستوى
def levels_png(uid, path) -> bool:
    """رسم بياني لدقة الطالب في كل مستوى (أشرطة أفقية)."""
    try:
        from PIL import Image, ImageDraw
    except Exception:  # noqa: BLE001
        return False
    try:
        rows = level_report_rows(uid)
        if not rows:
            return False
        rows = rows[:10]
        W = 1000
        row_h = 64
        H = 200 + row_h * len(rows) + 100
        bg, card = (14, 19, 30), (25, 32, 46)
        ink, dim = (238, 242, 250), (146, 158, 178)
        green, amber, red, blue = (52, 199, 123), (240, 180, 60), (232, 90, 90), (86, 156, 255)
        img = Image.new("RGB", (W, H), bg)
        d = ImageDraw.Draw(img)
        d.rounded_rectangle([26, 26, W - 26, H - 26], radius=26, fill=card)
        f_big = _font("DejaVuSans-Bold.ttf", 40)
        f_mid = _font("DejaVuSans-Bold.ttf", 26)
        f_small = _font("DejaVuSans.ttf", 20)
        d.text((W // 2, 76), _shape("دقتي في كل مستوى"), font=f_big, fill=ink, anchor="mm")
        total_n = sum(r["n"] for r in rows)
        total_c = sum(r["c"] for r in rows)
        acc = int(round(100.0 * total_c / total_n)) if total_n else 0
        d.text((W // 2, 122), _shape("إجمالي %d سؤال · دقة %d%%" % (total_n, acc)),
               font=f_small, fill=dim, anchor="mm")

        bar_x0, bar_x1 = 190, W - 250
        y = 170
        for r in rows:
            colour = green if r["acc"] >= 70 else (amber if r["acc"] >= 50 else red)
            d.text((bar_x0 - 24, y + 18), _shape("م%d" % r["level"]), font=f_mid, fill=ink, anchor="rm")
            d.rounded_rectangle([bar_x0, y, bar_x1, y + 36], radius=12, fill=(34, 43, 60))
            fill_w = int((bar_x1 - bar_x0) * max(0, min(100, r["acc"])) / 100.0)
            if fill_w > 4:
                d.rounded_rectangle([bar_x0, y, bar_x0 + fill_w, y + 36], radius=12, fill=colour)
            d.text((bar_x1 + 16, y + 18), "%d%%" % r["acc"], font=f_mid, fill=ink, anchor="lm")
            d.text((bar_x1 + 112, y + 18), "%d/%d" % (r["c"], r["n"]), font=f_small, fill=dim, anchor="lm")
            y += row_h

        d.line([60, y + 10, W - 60, y + 10], fill=(60, 72, 94), width=2)
        d.text((W // 2, y + 46), _shape("أخضر: ٧٠٪+ · أصفر: ٥٠–٦٩٪ · أحمر: أقل من ٥٠٪"),
               font=f_small, fill=dim, anchor="mm")
        d.text((W - 60, H - 26), "QUREO · t.me/goo_qureo_bot", font=f_small,
               fill=(90, 100, 120), anchor="rm")
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        img.save(path, "PNG")
        return True
    except Exception:  # noqa: BLE001
        return False


def levels_chart_text(uid):
    rows = level_report_rows(uid)
    if not rows:
        return ("📊 <b>دقتي في كل مستوى</b>" + chr(10) + chr(10)
                + "لسه مجاوبتش أسئلة — ابدأ بتحدي اليوم والصورة هتتظبط لوحدها.")
    weak = sorted([r for r in rows if r["n"] >= 2], key=lambda r: r["acc"])[:2]
    lines = ["📊 <b>دقتي في كل مستوى</b>", ""]
    for r in rows[:6]:
        lines.append("م%d: %s %d%%" % (r["level"], bar(r["acc"], 8), r["acc"]))
    if weak:
        lines.append("")
        lines.append("🎯 ابدأ بتحسين: " + " · ".join("م%d" % r["level"] for r in weak))
    return "\n".join(lines)


# ------------------------------------------------------------------ ورقة الأهل
def parent_card_png(uid, path) -> bool:
    """ورقة أسبوعية لولي الأمر: الدروس، الدقة، السلسلة، النقاط، أيام الامتحان."""
    try:
        from PIL import Image, ImageDraw
    except Exception:  # noqa: BLE001
        return False
    try:
        uid = int(uid)
        st = db.get_student(uid) or {}
        reg = db.get_registration(uid)
        name = (reg["name"] if reg else "") or (st.get("full_name") or "طالب")
        data = daily_activity(uid, 7)
        lessons = sum(l for _d, l, _x in data)
        xp_week = sum(x for _d, _l, x in data)
        rows = level_report_rows(uid)
        total_n = sum(r["n"] for r in rows)
        total_c = sum(r["c"] for r in rows)
        acc = int(round(100.0 * total_c / total_n)) if total_n else 0
        streak = int(st.get("streak") or 0)
        xp = int(st.get("xp") or 0)
        left = days_left(uid)
        W, H = 1000, 690
        bg, card = (16, 20, 28), (26, 33, 46)
        ink, dim, green, blue, gold = (238, 242, 250), (150, 160, 180), (52, 199, 123), (86, 156, 255), (222, 184, 92)
        img = Image.new("RGB", (W, H), bg)
        d = ImageDraw.Draw(img)
        d.rounded_rectangle([24, 24, W - 24, H - 24], radius=28, fill=card)
        f_title = _font("DejaVuSans-Bold.ttf", 44)
        f_mid = _font("DejaVuSans-Bold.ttf", 30)
        f_small = _font("DejaVuSans.ttf", 22)
        f_num = _font("DejaVuSans-Bold.ttf", 52)

        d.text((W // 2, 82), _shape("تقرير الأسبوع"), font=f_title, fill=gold, anchor="mm")
        d.text((W // 2, 136), _shape(_plain(name)), font=f_mid, fill=ink, anchor="mm")
        d.text((W // 2, 176), _shape("آخر ٧ أيام — من بيانات المنصة الحقيقية"),
               font=f_small, fill=dim, anchor="mm")

        chips = [("دروس", "%d" % lessons), ("دقة", "%d%%" % acc),
                 ("سلسلة", "%d يوم" % streak), ("نقاط", "%d" % xp_week)]
        cw = (W - 120) // len(chips)
        for i, (label, value) in enumerate(chips):
            x0 = 60 + i * cw
            d.rounded_rectangle([x0, 214, x0 + cw - 18, 344], radius=18, fill=(34, 43, 60))
            d.text((x0 + (cw - 18) // 2, 254), _shape(label), font=f_small, fill=dim, anchor="mm")
            d.text((x0 + (cw - 18) // 2, 304), _shape(value), font=f_num, fill=green, anchor="mm")

        d.text((W // 2, 384), _shape("نشاط آخر ٧ أيام"), font=f_small, fill=dim, anchor="mm")
        # أيام الأسبوع
        base_y, top_y = 524, 405
        max_lessons = max(1, max(l for _d, l, _x in data))
        slot = (W - 160) / 7.0
        for i, (day, les, _xp) in enumerate(data):
            x = 80 + i * slot
            h = int((base_y - top_y) * les / max_lessons)
            if h:
                d.rounded_rectangle([x + 6, base_y - h, x + slot - 20, base_y], radius=10, fill=blue)
            d.text((x + (slot - 14) / 2, base_y - h - 18), "%d" % les, font=f_small, fill=ink, anchor="mm")
            d.text((x + (slot - 14) / 2, base_y + 24), _shape(WEEKDAYS_AR[day.weekday()][:6]),
                   font=f_small, fill=dim, anchor="mm")

        d.line([60, base_y + 38, W - 60, base_y + 38], fill=(60, 72, 94), width=2)
        if left is None:
            exam_line = "مفيش امتحان متسجل على المنصة"
        elif left < 0:
            exam_line = "الامتحان كان من %d يوم" % abs(left)
        else:
            exam_line = "فاضل %d يوم على الامتحان" % left
        d.text((W // 2, base_y + 74), _shape(exam_line), font=f_mid, fill=ink, anchor="mm")
        d.text((W // 2, base_y + 112), _shape("إجمالي النقاط %d" % xp), font=f_small,
               fill=dim, anchor="mm")
        d.text((W - 60, H - 26), "QUREO · t.me/goo_qureo_bot", font=f_small,
               fill=(90, 100, 120), anchor="rm")
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        img.save(path, "PNG")
        return True
    except Exception:  # noqa: BLE001
        return False



# ------------------------------------------------------------------ تحدي السرعة
SPEED_SIZE = 8
SPEED_SECONDS = 180


def speed_pool(uid, limit=40):
    """أسئلة اختيار من متعدد من المستويات اللي الطالب فتحها."""
    uid = int(uid)
    st = db.get_student(uid) or {}
    top = max(2, min(int(st.get("last_level") or 1) + 1, C.levels_count()))
    pool = []
    for lv in range(1, top + 1):
        try:
            data = C.level(lv)
        except Exception:  # noqa: BLE001
            continue
        for qi in range(len(data.get("quiz") or [])):
            if q_of(lv, qi):
                pool.append([lv, qi])
        if len(pool) >= limit * 3:
            break
    return pool


def speed_key(uid) -> str:
    return "speed:%d" % int(uid)


def speed_state(uid):
    raw = meta_get(speed_key(uid), "")
    if not raw:
        return None
    try:
        data = json.loads(raw)
    except (ValueError, TypeError):
        return None
    return data if isinstance(data, dict) and data.get("q") else None


def speed_left(uid) -> int:
    data = speed_state(uid)
    if not data:
        return 0
    try:
        end = dt.datetime.fromisoformat(str(data.get("end") or ""))
    except (ValueError, TypeError):
        return 0
    if end.tzinfo is None:
        end = end.replace(tzinfo=now().tzinfo)
    return max(0, int((end - now()).total_seconds()))


def speed_start(uid):
    uid = int(uid)
    pool = speed_pool(uid)
    if len(pool) < 3:
        return ("⏱ <b>تحدي السرعة</b>" + chr(10) + chr(10)
                + "محتاج ٣ أسئلة على الأقل في مستواك — افتح درس الأول.", _home_kb())
    picked = random.sample(pool, min(SPEED_SIZE, len(pool)))
    end = now() + dt.timedelta(seconds=SPEED_SECONDS)
    meta_set(speed_key(uid), json.dumps({"q": picked, "i": 0, "ok": 0,
                                       "end": end.isoformat(timespec="seconds")}))
    note_event(uid, "speed_start", str(len(picked)))
    return speed_render(uid)


def speed_render(uid):
    uid = int(uid)
    data = speed_state(uid)
    if not data:
        return ("مفيش تحدي شغال. اضغط «⏱ تحدي السرعة»", _home_kb())
    left = speed_left(uid)
    idx = int(data.get("i") or 0)
    qs = data.get("q") or []
    if left <= 0:
        return speed_finish(uid, timeout=True)
    if idx >= len(qs):
        return speed_finish(uid)
    lv, qi = int(qs[idx][0]), int(qs[idx][1])
    q = q_of(lv, qi)
    if not q:
        data["i"] = idx + 1
        meta_set(speed_key(uid), json.dumps(data))
        return speed_render(uid)
    lines = ["⏱ <b>تحدي السرعة</b> — سؤال %d من %d" % (idx + 1, len(qs)), ""]
    lines.append("⏳ باقي <b>%d</b> ثانية · ✅ %d صح" % (left, int(data.get("ok") or 0)))
    lines.append("")
    lines.append(esc(clip(q.get("q", ""), 400)))
    lines.append("")
    rows = []
    for k, opt in enumerate((q.get("options") or [])[:6]):
        rows.append([InlineKeyboardButton(clip(opt, 50), callback_data="px:sp:%d" % k)])
    rows.append([InlineKeyboardButton("❌ وقّف", callback_data="px:sp:stop")])
    return "\n".join(lines), InlineKeyboardMarkup(rows)


def speed_answer(uid, choice):
    uid = int(uid)
    data = speed_state(uid)
    if not data:
        return "مفيش تحدي شغال.", _home_kb()
    if speed_left(uid) <= 0:
        return speed_finish(uid, timeout=True)
    idx = int(data.get("i") or 0)
    qs = data.get("q") or []
    if idx >= len(qs):
        return speed_finish(uid)
    lv, qi = int(qs[idx][0]), int(qs[idx][1])
    q = q_of(lv, qi) or {}
    try:
        right = int(q.get("answer", 0))
    except (TypeError, ValueError):
        right = 0
    ok = int(choice) == right
    db.record_answer(uid, lv, qi, ok, q.get("q", ""))
    if ok:
        data["ok"] = int(data.get("ok") or 0) + 1
    data["i"] = idx + 1
    meta_set(speed_key(uid), json.dumps(data))
    if data["i"] >= len(qs):
        return speed_finish(uid)
    return speed_render(uid)


def speed_finish(uid, timeout=False):
    uid = int(uid)
    data = speed_state(uid) or {}
    qs = data.get("q") or []
    ok = int(data.get("ok") or 0)
    answered = int(data.get("i") or 0)
    meta_set(speed_key(uid), "")
    xp = ok * 8 + (30 if (ok and ok == len(qs)) else 0)
    if xp:
        award(uid, xp, "speed", "%d/%d" % (ok, len(qs)))
    lines = ["🏁 <b>خلص تحدي السرعة</b>" + (" (خلص الوقت)" if timeout else ""), ""]
    lines.append("جاوبت <b>%d</b> من %d سؤال · صح <b>%d</b>." % (answered, len(qs), ok))
    if xp:
        lines.append("⚡ كسبت <b>%d XP</b>" % xp)
    if ok == len(qs) and len(qs):
        lines.append("🏆 كامل في الوقت — جرّب تحدي أسرع بعدين.")
    lines.append("")
    lines.append("<i>الأسئلة بتتسجل في حساباتك، والغلط بيروح كراسة الأخطاء.</i>")
    rows = [[InlineKeyboardButton("⏱ تحدي تاني", callback_data="px:speed"),
             InlineKeyboardButton("📕 كراسة أخطائي", callback_data="px:mistakes")],
            [InlineKeyboardButton("🏠 الرئيسية", callback_data="home")]]
    return "\n".join(lines), InlineKeyboardMarkup(rows)


# ------------------------------------------------------------------ ورقة الأهل كل جمعة
def family_weekly_on(uid) -> bool:
    return str(pref(uid, "global", "family_weekly", "") or "") == "1"


def set_family_weekly(uid, on: bool):
    set_pref(uid, "global", "family_weekly", "1" if on else "0")
    return on


def family_weekly_targets():
    """طلاب فعّلوا الورقة الأسبوعية ومحصلهمش إرسال الأسبوع ده."""
    week = week_key()
    out = []
    for row in _all("SELECT user_id FROM px_prefs WHERE scope='global' AND key='family_weekly' "
                    "AND value='1'"):
        uid = int(row["user_id"])
        if meta_get("family_sent:%d" % uid, "") == week:
            continue
        if blocked_reason(uid):
            continue
        meta_set("family_sent:%d" % uid, week)
        out.append(uid)
    return out


# ------------------------------------------------------------------ دقتي مقابل مستواي
def peer_accuracy(uid):
    """دقتي مقابل متوسط دقة طلاب نفس المستوى."""
    uid = int(uid)
    st = db.get_student(uid) or {}
    lv = int(st.get("last_level") or 1)
    rows = _all(
        "SELECT q.user_id uid, COUNT(*) n, COALESCE(SUM(q.correct),0) c "
        "FROM quiz_answers q JOIN students s ON s.user_id=q.user_id "
        "WHERE s.last_level=? GROUP BY q.user_id", (lv,))
    mine = {"n": 0, "c": 0, "acc": 0}
    peers = []
    for r in rows:
        n = int(r["n"] or 0)
        c = int(r["c"] or 0)
        acc = int(round(100.0 * c / n)) if n else 0
        if int(r["uid"]) == uid:
            mine = {"n": n, "c": c, "acc": acc}
        elif n >= 3:
            peers.append(acc)
    avg = int(round(sum(peers) / len(peers))) if peers else 0
    better = sum(1 for a in peers if a > mine["acc"])
    return {"level": lv, "mine": mine, "avg": avg, "peers": len(peers),
            "better": better, "gap": mine["acc"] - avg}


def peer_accuracy_text(uid):
    d = peer_accuracy(uid)
    lines = ["📊 <b>دقتي مقابل مستواي</b>", ""]
    lines.append("إنت في المستوى <b>%d</b>." % d["level"])
    lines.append("")
    if not d["mine"]["n"]:
        lines.append("لسه ما جاوبتش أسئلة — جاوب شوية وأنا أقارنك بزمايلك.")
        return "\n".join(lines), InlineKeyboardMarkup(
            [[InlineKeyboardButton("🎯 تحدي اليوم", callback_data="px:daily")],
             [InlineKeyboardButton("🏠 الرئيسية", callback_data="home")]])
    lines.append("دقتك: <b>%d%%</b> (%d سؤال)." % (d["mine"]["acc"], d["mine"]["n"]))
    if d["peers"] < 1:
        lines.append("مفيش زمايل في مستواك جاوبوا كفاية للمقارنة لسه.")
    else:
        lines.append("متوسط مستواك: <b>%d%%</b> (%d زميل)." % (d["avg"], d["peers"]))
        lines.append("")
        if d["gap"] > 0:
            lines.append("✅ إنت أعلى من متوسط مستواك بـ<b>%d نقطة</b>." % d["gap"])
        elif d["gap"] < 0:
            lines.append("🎯 محتاج <b>%d نقطة</b> توصل لمتوسط مستواك." % abs(d["gap"]))
        else:
            lines.append("👌 إنت على متوسط مستواك بالظبط.")
        if d["better"]:
            lines.append("فيه <b>%d</b> زميل أعلى منك في الدقة — كمّل." % d["better"])
        else:
            lines.append("🥇 أعلى دقة في مستواك.")
    rows = [[InlineKeyboardButton("📝 درّبني على أخطائي", callback_data="px:drill"),
             InlineKeyboardButton("📊 دقتي كصورة", callback_data="px:lvlchart")],
            [InlineKeyboardButton("🏠 الرئيسية", callback_data="home")]]
    return "\n".join(lines), InlineKeyboardMarkup(rows)


# ------------------------------------------------------------------ خطة أسبوعية شخصية
def personal_plan(uid):
    """خطة ٧ أيام من بياناتك: مستحق مراجعة، أضعف مستوى، والدروس الجاية."""
    uid = int(uid)
    due = srs_count(uid)
    weak = weak_levels(uid, 2)
    rem = remaining_lessons(uid)
    mistakes = mistakes_count(uid)
    days = []
    # يوم ١: المراجعة المستحقة
    if due:
        days.append(("راجع %d بطاقة مستحقة" % min(due, 20),
                     "🃏 البطاقات اللي فات ميعادها", "px:srs"))
    elif mistakes:
        days.append(("درّب على %d سؤال غلط" % min(mistakes, 10),
                     "📝 من كراسة أخطائك", "px:drill"))
    else:
        days.append(("تحدي اليوم", "🎯 ٥ أسئلة سريعة", "px:daily"))
    # يوم ٢: أضعف مستوى
    if weak:
        lv, wrong = weak[0]
        days.append(("تدريب مركّز على مستوى %d" % lv,
                     "%d غلطة هناك" % wrong, "px:drill"))
    else:
        days.append(("تحدي اليوم التاني", "🎯 ٥ أسئلة تثبّت اللي فات", "px:daily"))
    # يوم ٣-٤: درسين من الجاي
    for i, (lv, lesson, title) in enumerate(rem[:2]):
        days.append(("الدرس %d — م%d" % (lesson, lv), clip(title, 44), "lv:%d" % lv))
    if len(rem) < 2:
        days.append(("امتحان محاكاة", "⏱ جرّب نفسك", "px:mock"))
    # يوم ٥: تحدي سرعة
    days.append(("تحدي سرعة", "⏱ ٨ أسئلة في ٣ دقايق", "px:speed"))
    # يوم ٦: مراجعة أخطاء أو تحدي
    days.append(("امتحان محاكاة", "⏱ جرّب نفسك", "px:mock"))
    # يوم ٧: راحة/مراجعة
    days.append(("راجع أرقامك", "📊 شوف تقدمك وحدد هدف الأسبوع", "px:wgoal"))
    out = []
    base = today()
    for i, (task, note, cb) in enumerate(days[:7]):
        out.append((base + dt.timedelta(days=i), task, note, cb))
    return out


def personal_plan_text(uid):
    plan = personal_plan(uid)
    lines = ["🗓 <b>خطتي الأسبوع الجاي</b>", ""]
    lines.append("مبنية على بياناتك: مراجعاتك المستحقة، أضعف مستوى، والدروس الجاية.")
    lines.append("")
    names = ["النهارده", "بكرة", "بعد بكرة"]
    for i, (day, task, note, cb) in enumerate(plan):
        label = names[i] if i < len(names) else WEEKDAYS_AR[day.weekday()]
        lines.append("<b>%s</b> — %s" % (label, esc(task)))
        if note:
            lines.append("   <i>%s</i>" % esc(note))
    rows = [[InlineKeyboardButton("💡 هبدأ بإيه دلوقتي؟", callback_data="px:next")],
            [InlineKeyboardButton("🏠 الرئيسية", callback_data="home")]]
    if plan:
        rows.insert(0, [InlineKeyboardButton("▶️ ابدأ مهمة النهارده", callback_data=plan[0][3])])
    return "\n".join(lines), InlineKeyboardMarkup(rows)

# ------------------------------------------------------------------ أزرار الرئيسية
def _home_kb():
    return InlineKeyboardMarkup([[InlineKeyboardButton("🏠 الرئيسية", callback_data="home")]])


def exam_label(uid) -> str:
    left = days_left(uid)
    if left is None:
        return "⏳ وضع الامتحان"
    if left < 0:
        return "⏳ الامتحان عدّى"
    if left == 0:
        return "⏳ الامتحان النهارده!"
    return "⏳ فاضل %d يوم للامتحان" % left


_HOME_CACHE = {}
HOME_TTL = 15


def home_rows(uid=0) -> list:
    uid_i = int(uid or 0)
    if uid_i > 0:
        cached = _HOME_CACHE.get(uid_i)
        if cached and time.time() - cached[0] < HOME_TTL:
            return cached[1]
    rows = _home_rows_build(uid)
    if uid_i > 0:
        _HOME_CACHE[uid_i] = (time.time(), rows)
        if len(_HOME_CACHE) > 500:
            for k in list(_HOME_CACHE)[:100]:
                _HOME_CACHE.pop(k, None)
    return rows


def _home_rows_build(uid=0) -> list:
    """صفوف إضافية تتضاف لقائمة البوت الرئيسية (من غير uid بتظهر بلا أرقام)."""
    uid = int(uid or 0)
    known = uid > 0 and registered(uid)
    due = srs_count(uid) if known else 0
    _pend = pending_assignments(uid) if known else 0
    fr = freeze_row(uid) if known else {"freezes": 0}
    srs_label = f"🃏 بطاقات المراجعة ({due})" if due else "🃏 بطاقات المراجعة"
    day_label = daily_status(uid) if known else "🎯 تحدي اليوم"
    rows = [
        [InlineKeyboardButton(day_label, callback_data="px:daily"), InlineKeyboardButton(srs_label, callback_data="px:srs")],
        [InlineKeyboardButton("⏱ امتحان محاكاة", callback_data="px:mock"),
         InlineKeyboardButton("🏁 البطولة الأسبوعية", callback_data="px:league")],
        [InlineKeyboardButton(f"🧊 حماية السلسلة ({int(fr.get('freezes') or 0)})", callback_data="px:freeze"),
         InlineKeyboardButton("📜 شهاداتي", callback_data="px:cert")],
        [InlineKeyboardButton("📈 تقرير الأسبوع", callback_data="px:week"),
         InlineKeyboardButton(L.OWNER_LABEL, callback_data="px:links")],
        [InlineKeyboardButton("🎯 هدف الأسبوع", callback_data="px:goal"),
         InlineKeyboardButton("⌨️ تحدي الكود", callback_data="px:code")],
        [InlineKeyboardButton(exam_label(uid), callback_data="px:exam"),
         InlineKeyboardButton("🎁 ادعُ صاحبك", callback_data="px:invite")],
        [InlineKeyboardButton("🧩 تحليل أخطائي", callback_data="px:weak"),
         InlineKeyboardButton("🌙 ساعات الهدوء", callback_data="px:quiet")],
        [InlineKeyboardButton("💡 هبدأ بإيه؟", callback_data="px:next"),
         InlineKeyboardButton("📊 مكاني في الفصل", callback_data="px:class")],
        [InlineKeyboardButton("📕 كراسة أخطائي%s" % ((" (%d)" % mistakes_count(uid)) if mistakes_count(uid) else ""),
                              callback_data="px:mistakes"),
         InlineKeyboardButton("🕐 أحسن وقت ليّا", callback_data="px:besthour")],
        [InlineKeyboardButton("🗓 خطتي الأسبوع", callback_data="px:myplan"),
         InlineKeyboardButton("📊 دقتي مقابل مستواي", callback_data="px:peeracc")],
        [InlineKeyboardButton("⏱ تحدي السرعة", callback_data="px:speed"),
         InlineKeyboardButton("👨‍👩‍👦 ورقة الأهل", callback_data="px:family")],
        [InlineKeyboardButton("🎯 هدفي الأسبوع%s" % ((" · %d%%" % min(100, int(round(100.0 * week_xp(uid) / week_goal(uid)))))
                                                     if week_goal(uid) else ""),
                              callback_data="px:wgoal"),
         InlineKeyboardButton("🏆 تحدي الفصل", callback_data="px:classgoal")],
        [InlineKeyboardButton("🎯 تحديد مستواي", callback_data="px:place"),
         InlineKeyboardButton("📅 تقرير الشهر", callback_data="px:month")],
        [InlineKeyboardButton(
            ("📝 واجباتي (%d)" % _pend) if _pend else "📝 واجباتي",
            callback_data="px:homework")],
        [InlineKeyboardButton("📮 اقتراح للمشرف", callback_data="px:feedback")],
        [InlineKeyboardButton("⚔️ تحدي صديق", callback_data="px:duelnew"),
         InlineKeyboardButton("📚 فهرس المستويات", callback_data="px:levels")],
        [InlineKeyboardButton("🗺 خريطة مذاكرتي", callback_data="px:map"),
         InlineKeyboardButton("🏅 مسار الرتب", callback_data="px:ranks")],
        [InlineKeyboardButton("🎯 هدف اليوم", callback_data="px:dgoal"),
         InlineKeyboardButton("🎓 جاهزيتي", callback_data="px:ready")],
        [InlineKeyboardButton("🏆 ترتيب النهارده", callback_data="px:board"),
         InlineKeyboardButton("🧾 كشف نقاطي", callback_data="px:report")],
        [InlineKeyboardButton("⚡ تحدي الستين ثانية", callback_data="px:sprint"),
         InlineKeyboardButton("📌 ملاحظاتي", callback_data="px:notes")],
        [InlineKeyboardButton("👨‍👩‍👦 تقرير لولي الأمر", callback_data="px:parent"),
         InlineKeyboardButton("📤 صدّر تقدمي", callback_data="px:export")],
        [InlineKeyboardButton("⚖️ مقارنة الأسبوع", callback_data="px:compare"),
         InlineKeyboardButton("⏰ تذكيري", callback_data="px:remind")],
        [InlineKeyboardButton("🗓️ خطة الأسبوع", callback_data="px:weekplan"),
         InlineKeyboardButton("📊 تقدمي في صورة", callback_data="px:chart")],
        [InlineKeyboardButton("⏱ جلسة مذاكرة", callback_data="px:focus"),
         InlineKeyboardButton("🏅 أوسمتي", callback_data="px:badges")],
        [InlineKeyboardButton("📤 شارك إنجازك", callback_data="px:share"),
         InlineKeyboardButton("⚙️ تخصيص المستويات", callback_data="px:prefs")],
    ]
    if known and is_owner(uid):
        rows.append([InlineKeyboardButton("🛠 لوحة المالك", callback_data="px:owner")])
    return rows


# ------------------------------------------------------------------ معالجة الأزرار
from telegram.error import BadRequest  # noqa: E402  (بعد تعريف الأدوات عشان الترتيب)


async def _show(q, text, kb=None):
    try:
        await q.edit_message_text(text, reply_markup=kb)
    except BadRequest as exc:
        if "not modified" in str(exc).lower():
            return
        try:
            await q.message.reply_text(text, reply_markup=kb)
        except TelegramError:
            pass


async def on_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    u = q.from_user
    key = q.data or ""
    try:
        await q.answer()
    except TelegramError:
        pass
    if not registered(u.id):
        await _show(q, "سجّل الأول: /register", None)
        return
    allowed, reason = admit(u.id)
    if not allowed:
        await _show(q, reason, _home_kb())
        return
    checkin(u.id)

    try:
        if key.startswith("px:qotd:"):
            try:
                opt_i = int(key.split(":")[2])
            except (IndexError, ValueError):
                opt_i = -1
            text, kb = qotd_submit(u.id, opt_i)
        elif key == "px:qotd":
            text, kb = qotd_view(u.id)
        elif key.startswith("px:rmx:"):
            try:
                cancel_remind(u.id, int(key.split(":")[2]))
            except (IndexError, ValueError):
                pass
            text, kb = reminds_text(u.id), reminds_kb(u.id)
        elif key == "px:reminds":
            text, kb = reminds_text(u.id), reminds_kb(u.id)
        elif key.startswith("px:bm:"):
            parts = key.split(":")
            try:
                bm_add(u.id, int(parts[2]), int(parts[3]))
            except (IndexError, ValueError):
                pass
            text, kb = "🔖 اتحفظ — تلاقيه في /saved", _home_kb()
        elif key.startswith("px:bmx:"):
            parts = key.split(":")
            try:
                bm_del(u.id, int(parts[2]), int(parts[3]))
            except (IndexError, ValueError):
                pass
            text, kb = saved_text(u.id), saved_kb(u.id)
        elif key == "px:saved":
            text, kb = saved_text(u.id), saved_kb(u.id)
        elif key == "px:squad":
            text, kb = squad_text(u.id), squad_kb(u.id)
        elif key == "px:squadjoin":
            squad_join(u.id)
            text, kb = squad_text(u.id), squad_kb(u.id)
        elif key == "px:squadout":
            squad_leave(u.id)
            text, kb = squad_text(u.id), squad_kb(u.id)
        elif key.startswith("px:fg:"):
            try:
                set_focus_goal(u.id, int(key.split(":")[2]))
            except (IndexError, ValueError):
                pass
            text, kb = focus_goal_text(u.id), focus_goal_kb(u.id)
        elif key == "px:rdall":
            set_remind_days(u.id, range(7))
            text, kb = remind_days_text(u.id), remind_days_kb(u.id)
        elif key.startswith("px:rd:"):
            try:
                day_i = int(key.split(":")[2])
            except (IndexError, ValueError):
                day_i = -1
            toggle_remind_day(u.id, day_i)
            text, kb = remind_days_text(u.id), remind_days_kb(u.id)
        elif key == "px:rvplan":
            text, kb = review_plan_text(u.id), _home_kb()
        elif key == "px:daily":
            text, kb = daily_view(u.id)
        elif key.startswith("px:da:"):
            parts = key.split(":")
            try:
                i, opt = int(parts[2]), int(parts[3])
            except (IndexError, ValueError):
                return
            text, kb = daily_answer(u.id, i, opt)
        elif key == "px:mock":
            text, kb = mock_start(u.id)
        elif key.startswith("px:ma:"):
            try:
                opt = int(key.split(":")[2])
            except (IndexError, ValueError):
                return
            text, kb = mock_answer(u.id, opt)
        elif key == "px:mend":
            text, kb = mock_finish(u.id)
        elif key == "px:srs":
            text, kb = srs_card(u.id)
        elif key == "px:srsnew":
            added = srs_seed(u.id)
            text, kb = srs_card(u.id)
            if added:
                text = f"➕ ضفت {added} بطاقة.\n\n{text}"
        elif key == "px:srsskip":
            due = srs_due(u.id)
            if due:
                row = due[0]
                _exec(
                    "UPDATE px_srs SET due=? WHERE user_id=? AND level=? AND qidx=?",
                    ((today() + dt.timedelta(days=1)).isoformat(), u.id, row["level"], row["qidx"]),
                )
            text, kb = srs_card(u.id)
        elif key.startswith("px:sa:"):
            parts = key.split(":")
            try:
                lv, qidx, opt = int(parts[2]), int(parts[3]), int(parts[4])
            except (IndexError, ValueError):
                return
            text, kb = srs_answer(u.id, lv, qidx, opt)
        elif key.startswith("px:sg:"):
            parts = key.split(":")
            try:
                lv, qidx, g = int(parts[2]), int(parts[3]), int(parts[4])
            except (IndexError, ValueError):
                return
            text, kb = srs_grade(u.id, lv, qidx, g)
        elif key == "px:freeze":
            row = freeze_row(u.id)
            streak = int((db.get_student(u.id) or {}).get("streak") or 0)
            text = (
                "🧊 <b>حماية السلسلة</b>\n\n"
                f"سلسلتك الحالية: <b>{streak}</b> يوم\n"
                f"التجميدات معاك: <b>{int(row.get('freezes') or 0)}</b> من {FREEZE_MAX}\n"
                f"اتستهلك قبل كده: {int(row.get('used') or 0)}\n\n"
                "لو غبت يوم كامل، التجميد بيتستهلك لوحده وتحافظ على سلسلتك.\n"
                f"سعر التجميد: <b>{FREEZE_COST} XP</b> · رصيدك: <b>{db.xp_of(u.id)} XP</b>"
            )
            kb = InlineKeyboardMarkup(
                [
                    [InlineKeyboardButton(f"🛒 اشتري تجميد ({FREEZE_COST} XP)", callback_data="px:fbuy")],
                    [InlineKeyboardButton("🏠 الرئيسية", callback_data="home")],
                ]
            )
        elif key == "px:fbuy":
            ok, msg = buy_freeze(u.id)
            text = ("✅ " if ok else "⚠️ ") + msg
            kb = InlineKeyboardMarkup(
                [
                    [InlineKeyboardButton("🧊 حماية السلسلة", callback_data="px:freeze")],
                    [InlineKeyboardButton("🏠 الرئيسية", callback_data="home")],
                ]
            )
        elif key == "px:drill":
            text, kb = drill_start(u.id)
        elif key.startswith("px:dr:"):
            sub = key.split(":")[2]
            if sub == "stop":
                data = drill_state(u.id) or {}
                meta_set(drill_meta_key(u.id), "")
                done_n = int(data.get("i") or 0)
                text, kb = ("❌ وقفت التدريب بعد %d سؤال." % done_n,
                            InlineKeyboardMarkup([[InlineKeyboardButton("📕 كراسة الأخطاء", callback_data="px:mistakes")],
                                                  [InlineKeyboardButton("🏠 الرئيسية", callback_data="home")]]))
            else:
                try:
                    text, kb = drill_answer(u.id, int(sub))
                except (TypeError, ValueError):
                    text, kb = drill_render(u.id)
        elif key == "px:lvlrank":
            text, kb = level_rank_text(u.id)
        elif key == "px:classgoal":
            text, kb = class_challenge_text(u.id)
        elif key == "px:wgoal":
            text, kb = week_goal_text(u.id)
        elif key.startswith("px:wgoal:"):
            try:
                val = int(key.split(":")[2])
            except (IndexError, ValueError):
                val = -1
            if val == 0:
                set_week_goal(u.id, 0)
                text, kb = week_goal_text(u.id)
            elif val > 0:
                set_week_goal(u.id, val)
                text, kb = week_goal_text(u.id)
                if week_goal_hit(u.id):
                    text = "🏅 <b>هدف الأسبوع اتحقق!</b>" + chr(10) + chr(10) + text
                    award(u.id, 50, "week_goal:%s" % week_key())
            else:
                text, kb = week_goal_text(u.id)
        elif key == "px:mistakes":
            text, kb = mistakes_text(u.id)
        elif key.startswith("px:mis:"):
            bits = key.split(":")
            try:
                text, kb = mistake_detail_text(u.id, int(bits[2]), int(bits[3]))
            except (IndexError, ValueError):
                text, kb = "السؤال ده مش متاح.", _home_kb()
        elif key.startswith("px:misok:"):
            bits = key.split(":")
            try:
                lv, qi = int(bits[2]), int(bits[3])
            except (IndexError, ValueError):
                lv, qi = 0, 0
            if lv:
                master_mistake(u.id, lv, qi)
            text, kb = mistakes_text(u.id)
        elif key == "px:miscsv":
            data = mistakes_csv(u.id)
            try:
                await context.bot.send_document(
                    chat_id=u.id, document=_io_mod.BytesIO(data),
                    filename="qureo-mistakes.csv",
                    caption="📄 كراسة أخطائك (%d سؤال)" % mistakes_total(u.id),
                )
                text, kb = "📄 الملف وصل فوق 👆", _home_kb()
            except TelegramError:
                text, kb = "التصدير اتعمل بس الإرسال فشل — جرّب تاني.", _home_kb()
        elif key == "px:besthour":
            text, kb = best_hour_text(u.id)
        elif key.startswith("px:sethour:"):
            try:
                hour = int(key.split(":")[2])
            except (IndexError, ValueError):
                hour = -1
            if 0 <= hour <= 23:
                set_reminder_at(u.id, "%02d:00" % hour)
                text, kb = ("✅ ظبطت تذكيرك اليومي على <b>%02d:00</b> — ده أحسن وقت ليك."
                            % hour, _home_kb())
            else:
                text, kb = "الساعة مش مفهومة.", _home_kb()
        elif key == "px:next":
            text, kb = next_step_text(u.id)
        elif key == "px:class":
            text, kb = class_text(u.id), _home_kb()
        elif key == "px:place":
            text, kb = place_start(u.id)
        elif key.startswith("px:pa:"):
            try:
                text, kb = place_answer(u.id, int(key.split(":")[2]))
            except ValueError:
                return
        elif key == "px:month":
            text, kb = month_text(u.id), _home_kb()
        elif key == "px:feedback":
            text, kb = feedback_text(u.id), _home_kb()
        elif key == "px:homework":
            text, kb = homework_text(u.id), _home_kb()
        elif key == "px:assigns":
            if not is_owner(u.id):
                text, kb = "الأمر ده للمشرف فقط.", _home_kb()
            else:
                text, kb = assign_report_text(), owner_kb()
        elif key == "px:errors":
            if not is_owner(u.id):
                text, kb = "الأمر ده للمشرف فقط.", _home_kb()
            else:
                text, kb = errors_text(), owner_kb()
        elif key == "px:quality":
            if not is_owner(u.id):
                text, kb = "الأمر ده للمشرف فقط.", _home_kb()
            else:
                text, kb = quality_text(), owner_kb()
        elif key == "px:risk":
            if not is_owner(u.id):
                text, kb = "الأمر ده للمشرف فقط.", _home_kb()
            else:
                text, kb = risk_text(), owner_kb()
        elif key == "px:inbox":
            if not is_owner(u.id):
                text, kb = "الأمر ده للمشرف فقط.", _home_kb()
            else:
                text, kb = feedback_panel(), owner_kb()
        elif key == "px:duelnew":
            text, kb = duel_create(u.id)
        elif key == "px:duelgo":
            text, kb = duel_view(u.id)
        elif key.startswith("px:du:"):
            try:
                text, kb = duel_answer(u.id, int(key.split(":")[2]))
            except ValueError:
                return
        elif key == "px:levels":
            text, kb = levels_index_text(u.id), levels_index_kb(u.id)
        elif key == "px:map":
            text, kb = activity_map_text(u.id), _home_kb()
        elif key == "px:ranks":
            text, kb = ranks_text(u.id), _home_kb()
        elif key == "px:dgoal":
            text, kb = daily_goal_text(u.id)
        elif key.startswith("px:dgoal:"):
            try:
                set_daily_goal(u.id, int(key.split(":")[2]))
            except (IndexError, ValueError):
                return
            text, kb = daily_goal_text(u.id)
        elif key == "px:ready":
            text, kb = readiness_text(u.id), _home_kb()
        elif key == "px:board":
            text, kb = day_board_text(u.id), _home_kb()
        elif key == "px:report":
            text, kb = level_report_text(u.id), InlineKeyboardMarkup(
                [[InlineKeyboardButton("📊 دقتي كصورة", callback_data="px:lvlchart")],
                 [InlineKeyboardButton("🏠 الرئيسية", callback_data="home")]])
        elif key == "px:sprint":
            text, kb = sprint_start(u.id)
        elif key == "px:spstop":
            text, kb = sprint_finish(u.id)
        elif key.startswith("px:sp:"):
            arg = key.split(":", 2)[2]
            if arg == "stop":
                text, kb = sprint_finish(u.id)
            else:
                try:
                    text, kb = sprint_answer(u.id, int(arg))
                except ValueError:
                    return
        elif key == "px:notes":
            text, kb = notes_text(u.id), _home_kb()
        elif key == "px:parent":
            text, kb = parent_report_text(u.id), parent_report_kb(u.id)
        elif key == "px:export":
            import io as _io

            data = student_export_bytes(u.id)
            try:
                await context.bot.send_document(
                    chat_id=u.id, document=_io.BytesIO(data),
                    filename="qureo-progress.json",
                    caption="📤 ملف تقدمك كامل — احتفظ بيه",
                )
                text, kb = "📤 الملف وصل فوق 👆", _home_kb()
            except TelegramError:
                text, kb = "التصدير اتعمل بس الإرسال فشل — جرّب تاني.", _home_kb()
        elif key == "px:compare":
            text, kb = compare_text(u.id), _home_kb()
        elif key == "px:remind":
            text, kb = reminder_text(u.id)
        elif key.startswith("px:remind:"):
            arg = key.split(":", 2)[2]
            set_reminder_at(u.id, arg)
            text, kb = reminder_text(u.id)
        elif key == "px:weekplan":
            text, kb = week_plan_text(u.id), week_plan_kb(u.id)
        elif key == "px:lvlchart":
            path = str(CERT_DIR / ("levels_%d.png" % u.id))
            if levels_png(u.id, path):
                try:
                    await context.bot.send_photo(chat_id=u.id, photo=open(path, "rb"),
                                                 caption=levels_chart_text(u.id).replace("<b>", "").replace("</b>", ""))
                    text, kb = "📊 الصورة فوق 👆", _home_kb()
                except TelegramError:
                    text, kb = "الرسم اتعمل بس الإرسال فشل — جرّب تاني.", _home_kb()
            else:
                text, kb = levels_chart_text(u.id), _home_kb()
        elif key.startswith("px:conf:"):
            parts = key.split(":")
            if len(parts) >= 5:
                try:
                    lvn, lsn, sc = int(parts[2]), int(parts[3]), int(parts[4])
                except ValueError:
                    text, kb = conf_text(u.id), conf_kb(u.id)
                else:
                    ok, msg = set_lesson_conf(u.id, lvn, lsn, sc)
                    text = msg + "\n\n" + conf_text(u.id)
                    kb = conf_kb(u.id)
            elif len(parts) >= 4:
                try:
                    lvn, lsn = int(parts[2]), int(parts[3])
                except ValueError:
                    text, kb = conf_text(u.id), conf_kb(u.id)
                else:
                    text, kb = conf_rate_prompt(u.id, lvn, lsn)
            else:
                text, kb = conf_text(u.id), conf_kb(u.id)
        elif key == "px:confoff":
            set_conf_prompt(u.id, "off")
            text, kb = ("\U0001F515 تمام — مش هسألك تقييم تاني. "
                        "تشغله وقت ما تحب: <code>/confprompt on</code>"), _home_kb()
        elif key == "px:confidence":
            text, kb = conf_text(u.id), conf_kb(u.id)
        elif key == "px:confplan":
            text, kb = conf_plan_text(u.id), conf_kb(u.id)
        elif key.startswith("px:examplan"):
            sub = key.split(":")[2] if key.count(":") >= 2 else ""
            if sub == "done":
                text = examplan_done(u.id)
            elif sub == "new":
                exam_plan(u.id, rebuild=True)
                text = examplan_text(u.id)
            else:
                text = examplan_text(u.id)
            kb = examplan_kb()
        elif key == "px:myplan":
            text, kb = personal_plan_text(u.id)
        elif key == "px:peeracc":
            text, kb = peer_accuracy_text(u.id)
        elif key == "px:speed":
            text, kb = speed_start(u.id)
        elif key.startswith("px:sp:"):
            sub = key.split(":")[2]
            if sub == "stop":
                meta_set(speed_key(u.id), "")
                text, kb = ("❌ وقفت تحدي السرعة.", _home_kb())
            else:
                try:
                    text, kb = speed_answer(u.id, int(sub))
                except (TypeError, ValueError):
                    text, kb = speed_render(u.id)
        elif key.startswith("px:famweek:"):
            on = key.endswith(":1")
            set_family_weekly(u.id, on)
            text = ("✅ تمام — هبعتلك ورقة الأهل كل جمعة." if on
                    else "🔕 قفلت الإرسال الأسبوعي لورقة الأهل.")
            kb = InlineKeyboardMarkup([[InlineKeyboardButton("👨‍👩‍👦 ورقة الأهل", callback_data="px:family")],
                                       [InlineKeyboardButton("🏠 الرئيسية", callback_data="home")]])
        elif key == "px:family":
            path = str(CERT_DIR / ("parent_%d.png" % u.id))
            if parent_card_png(u.id, path):
                try:
                    await context.bot.send_photo(
                        chat_id=u.id, photo=open(path, "rb"),
                        caption="👨‍👩‍👦 ورقة الأهل — ابعتها لبيتك عشان يشوفوا تقدمك")
                    on = family_weekly_on(u.id)
                    text = ("📤 الصورة فوق — ابعتها لأهلك 👆" + chr(10) + chr(10)
                            + ("✅ الورقة بتتبعتلك تلقائي كل جمعة." if on
                               else "تحب تبعتلك لوحدها كل جمعة؟"))
                    kb = InlineKeyboardMarkup([
                        [InlineKeyboardButton(("🔕 اقفل الإرسال الأسبوعي" if on
                                               else "📅 ابعتلي ورقة كل جمعة"),
                                              callback_data="px:famweek:%d" % (0 if on else 1))],
                        [InlineKeyboardButton("🏠 الرئيسية", callback_data="home")]])
                except TelegramError:
                    text, kb = "الرسم اتعمل بس الإرسال فشل — جرّب تاني.", _home_kb()
            else:
                text, kb = "مش قادر أعمل الورقة دلوقتي — جرّب تاني بعد ما تحل شوية أسئلة.", _home_kb()
        elif key == "px:chart":
            path = str(CERT_DIR / ("progress_%d.png" % u.id))
            if progress_png(u.id, path):
                try:
                    await context.bot.send_photo(chat_id=u.id, photo=open(path, "rb"),
                                                 caption="📊 تقدمك آخر ٧ أيام — كمّل كده 💪")
                    text, kb = "📊 الصورة فوق 👆", _home_kb()
                except TelegramError:
                    text, kb = "الرسم اتعمل بس الإرسال فشل — جرّب تاني.", _home_kb()
            else:
                text, kb = "مش قادر أرسم دلوقتي.", _home_kb()
        elif key == "px:focus":
            text, kb = focus_text(u.id)
        elif key.startswith("px:focus:"):
            arg = key.split(":", 2)[2]
            if arg == "off":
                text, kb = focus_cancel(u.id)
            else:
                text, kb = focus_start(u.id, arg)
        elif key == "px:badges":
            text, kb = badges_text(u.id)
        elif key == "px:week":
            text, kb = week_text(u.id), _home_kb()
        elif key == "px:league":
            text, kb = league_text(u.id), _home_kb()
        elif key == "px:cert":
            text, kb = cert_menu(u.id)
        elif key.startswith("px:cert:"):
            parts = key.split(":")
            kind = "all" if parts[2] == "all" else "level"
            ref = "" if kind == "all" else parts[3]
            res = issue_cert(u.id, kind, ref)
            if res.get("image"):
                try:
                    await context.bot.send_photo(chat_id=u.id, photo=open(res["image"], "rb"),
                                                 caption=res["caption"])
                    text = "📜 الشهادة وصلت فوق 👆"
                except TelegramError:
                    text = "الشهادة اتعملت بس الإرسال فشل — جرّب تاني."
                kb = _home_kb()
            else:
                text = res.get("text") or "مش قادر أعمل الشهادة دلوقتي."
                kb = _home_kb()
        elif key == "px:dash":
            if not is_owner(u.id):
                text, kb = "الأمر ده للمشرف فقط.", _home_kb()
            else:
                path = str(CERT_DIR / "owner_dash.png")
                if owner_dashboard_png(path):
                    try:
                        await context.bot.send_photo(chat_id=u.id, photo=open(path, "rb"),
                                                     caption="📊 لوحة الإحصائيات — %s" % today().isoformat())
                        text, kb = "📊 اللوحة فوق 👆", owner_kb()
                    except TelegramError:
                        text, kb = "اللوحة اتعملت بس الإرسال فشل.", owner_kb()
                else:
                    text, kb = "مش قادر أرسم اللوحة دلوقتي.", owner_kb()
        elif key == "px:mystats":
            text, kb = mystats_text(u.id), _home_kb()
        elif key == "px:almost":
            text, kb = almost_text(u.id), almost_kb(u.id)
        elif key == "px:weak":
            text, kb = weak_text(u.id), weak_kb(u.id)
        elif key == "px:drill":
            text, kb = drill_start(u.id)
        elif key.startswith("px:dr:"):
            try:
                opt = int(key.split(":")[2])
            except (IndexError, ValueError):
                return
            text, kb = drill_answer(u.id, opt)
        elif key == "px:quiet":
            text, kb = quiet_text(u.id), InlineKeyboardMarkup(
                [[InlineKeyboardButton("🌙 23:00-08:00", callback_data="px:quiet:23:00-08:00"),
                  InlineKeyboardButton("🌙 22:00-07:00", callback_data="px:quiet:22:00-07:00")],
                 [InlineKeyboardButton("☀️ اقفلها", callback_data="px:quiet:off"),
                  InlineKeyboardButton("🏠 الرئيسية", callback_data="home")]])
        elif key.startswith("px:quiet:"):
            set_quiet(u.id, key.split(":", 2)[2])
            text, kb = quiet_text(u.id), _home_kb()
        elif key == "px:share":
            path = str(CERT_DIR / ("share_%d.png" % u.id))
            if share_card(u.id, path):
                try:
                    await context.bot.send_photo(chat_id=u.id, photo=open(path, "rb"),
                                                 caption="📤 بطاقة إنجازك — شاركها مع صحابك!")
                    text, kb = "📤 البطاقة فوق 👆", _home_kb()
                except TelegramError:
                    text, kb = "البطاقة اتعملت بس الإرسال فشل — جرّب تاني.", _home_kb()
            else:
                text, kb = "مش قادر أعمل البطاقة دلوقتي.", _home_kb()
        elif key == "px:exam":
            text, kb = exam_text(u.id), exam_kb(u.id)
        elif key == "px:invite":
            text, kb = invite_text(u.id), invite_kb(u.id)
        elif key == "px:goal":
            text, kb = goal_text(u.id), InlineKeyboardMarkup(
                [[InlineKeyboardButton("🎯 ٣ دروس", callback_data="px:goal:3"),
                  InlineKeyboardButton("🎯 ٥ دروس", callback_data="px:goal:5")],
                 [InlineKeyboardButton("🎯 ٧ دروس", callback_data="px:goal:7"),
                  InlineKeyboardButton("🏠 الرئيسية", callback_data="home")]])
        elif key.startswith("px:goal:"):
            set_week_goal(u.id, int(key.split(":")[2]))
            text, kb = goal_text(u.id), _home_kb()
        elif key == "px:code":
            text, kb = code_challenge(u.id)
        elif key == "px:links":
            text, kb = links_text(), links_kb()
        elif key == "px:prefs":
            text, kb = prefs_menu(u.id)
        elif key.startswith("px:pref:"):
            try:
                lv = int(key.split(":")[2])
            except (IndexError, ValueError):
                return
            text, kb = pref_menu(u.id, lv)
        elif key.startswith("px:set:"):
            parts = key.split(":")
            if len(parts) < 6:
                return
            _, _, scope, num, pkey, pval = parts[:6]
            set_pref(u.id, "%s:%s" % (scope, num), pkey, pval)
            text, kb = pref_menu(u.id, int(num))
        elif key == "px:owner":
            if not is_owner(u.id):
                text, kb = "الأمر ده للمشرف فقط.", _home_kb()
            else:
                text, kb = owner_panel(), owner_kb()
        elif key == "px:csvassign":
            if not is_owner(u.id):
                text, kb = "الأمر ده للمشرف فقط.", _home_kb()
            else:
                import io as _io

                data = assignments_csv_bytes()
                try:
                    await context.bot.send_document(
                        chat_id=u.id, document=_io.BytesIO(data),
                        filename="qureo_assignments_%s.csv" % today().isoformat(),
                        caption="📄 واجباتك وتقدم الطلاب")
                    text, kb = "📄 الملف فوق 👆", owner_kb()
                except TelegramError:
                    text, kb = "مقدرتش أبعت الملف — جرّب تاني.", owner_kb()
        elif key == "px:csv":
            if not is_owner(u.id):
                text, kb = "الأمر ده للمشرف فقط.", _home_kb()
            else:
                import io as _io

                data = export_csv_bytes()
                try:
                    await context.bot.send_document(
                        chat_id=u.id, document=_io.BytesIO(data),
                        filename="qureo_students.csv",
                        caption="📄 كل الطلاب وتقدمهم (%d صف)" % max(0, data.count(b"\n") - 1),
                    )
                    text, kb = "📄 الملف وصل فوق 👆", owner_kb()
                except TelegramError:
                    text, kb = "التصدير اتعمل بس الإرسال فشل — جرّب تاني.", owner_kb()
        elif key.startswith("px:ann:"):
            if not is_owner(u.id):
                text, kb = "الأمر ده للمشرف فقط.", _home_kb()
            else:
                text, kb = await _do_announce(context, key.endswith("go"))
        else:
            return
        await _show(q, text, kb)
    except Exception as exc:  # noqa: BLE001
        log_soft("callback %s: %s" % (key, type(exc).__name__))
        try:
            await _show(q, "حصلت مشكلة صغيرة — جرّب تاني بعد لحظة.", _home_kb())
        except TelegramError:
            pass


async def _do_announce(context, go):
    payload = meta_get("announce_pending", "")
    if not go:
        meta_set("announce_pending", "")
        return "اتلغى.", _home_kb()
    if not payload:
        return "مفيش رسالة معلّقة.", _home_kb()
    meta_set("announce_pending", "")
    sent = 0
    for r in _all("SELECT user_id FROM registrations"):
        uid = int(r["user_id"])
        if blocked_reason(uid):
            continue
        try:
            await context.bot.send_message(uid, "📣 " + payload)
            sent += 1
        except TelegramError:
            continue
        await _sleep(0.05)
    note_event(0, "announce", str(sent))
    return f"📣 اتبعتت لـ {sent} طالب.", owner_kb()


async def _send(bot, chat_id, text, kb=None, tries=2):
    """إرسال مع إعادة محاولة قصيرة — طلب فاشل ما يوقفش باقي الطلاب."""
    for attempt in range(max(1, tries)):
        try:
            await bot.send_message(chat_id, text, reply_markup=kb)
            return True
        except TelegramError:
            if attempt + 1 >= tries:
                return False
            await _sleep(0.6 * (attempt + 1))
    return False


async def _sleep(seconds):
    import asyncio

    await asyncio.sleep(seconds)


# ------------------------------------------------------------------ أوامر
async def _cmd_guard(update, context) -> bool:
    u = update.effective_user
    if not u:
        return False
    db.touch_student(u.id, u.username or "", u.full_name or u.first_name or "")
    if not registered(u.id):
        await update.message.reply_text("سجّل الأول: /register")
        return False
    allowed, reason = admit(u.id)
    if not allowed:
        await update.message.reply_text(reason)
        return False
    checkin(u.id)
    return True


async def cmd_daily(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    text, kb = daily_view(update.effective_user.id)
    await update.message.reply_text(text, reply_markup=kb)


async def cmd_mock(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    text, kb = mock_start(update.effective_user.id)
    await update.message.reply_text(text, reply_markup=kb)


async def cmd_cards(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    text, kb = srs_card(update.effective_user.id)
    await update.message.reply_text(text, reply_markup=kb)


async def cmd_freeze(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    uid = update.effective_user.id
    row = freeze_row(uid)
    await update.message.reply_text(
        f"🧊 التجميدات معاك: <b>{int(row.get('freezes') or 0)}</b>/{FREEZE_MAX} · "
        f"رصيدك {db.xp_of(uid)} XP\nالشراء: /freeze buy",
        reply_markup=_home_kb(),
    )


async def cmd_week(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    await update.message.reply_text(week_text(update.effective_user.id), reply_markup=_home_kb())


async def cmd_league(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    await update.message.reply_text(league_text(update.effective_user.id), reply_markup=_home_kb())


async def cmd_cert(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    text, kb = cert_menu(update.effective_user.id)
    await update.message.reply_text(text, reply_markup=kb)


async def cmd_owner(update: Update, context: ContextTypes.DEFAULT_TYPE):
    u = update.effective_user
    if not is_owner(u.id):
        await update.message.reply_text("الأمر ده للمشرف فقط.")
        return
    await update.message.reply_text(owner_panel(), reply_markup=owner_kb())


async def cmd_contentcheck(update: Update, context: ContextTypes.DEFAULT_TYPE):
    u = update.effective_user
    if not is_owner(u.id):
        await update.message.reply_text("الأمر ده للمشرف فقط.")
        return
    await update.message.reply_text(content_check_text(), reply_markup=owner_kb())


async def cmd_card(update: Update, context: ContextTypes.DEFAULT_TYPE):
    u = update.effective_user
    if not is_owner(u.id):
        await update.message.reply_text("الأمر ده للمشرف فقط.")
        return
    args = getattr(context, "args", None) or []
    if not args or not str(args[0]).lstrip("-").isdigit():
        await update.message.reply_text("اكتب: <code>/card رقم_الطالب</code>")
        return
    await update.message.reply_text(student_report_text(args[0]), reply_markup=owner_kb())


async def cmd_reviewplan(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    await update.message.reply_text(
        review_plan_text(update.effective_user.id), reply_markup=_home_kb())


async def cmd_mockreview(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    await update.message.reply_text(
        mock_review_text(update.effective_user.id), reply_markup=_home_kb())


async def cmd_badgeboard(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    await update.message.reply_text(
        badge_board_text(update.effective_user.id), reply_markup=_home_kb())


async def cmd_myfeedback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    await update.message.reply_text(
        my_feedback_text(update.effective_user.id), reply_markup=_home_kb())


async def cmd_myplace(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    await update.message.reply_text(
        my_place_text(update.effective_user.id), reply_markup=_home_kb())


async def cmd_classquest(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    uid = update.effective_user.id
    args = list(getattr(context, "args", None) or [])
    if args:
        if not is_owner(uid):
            await update.message.reply_text("تحديد هدف التحدي للمشرف فقط.")
            return
        ok, msg = set_class_quest(args[0])
        if not ok:
            await update.message.reply_text(msg, reply_markup=owner_kb())
            return
        await update.message.reply_text(msg + "\n\n" + class_quest_text(uid),
                                        reply_markup=owner_kb())
        return
    await update.message.reply_text(class_quest_text(uid), reply_markup=_home_kb())


async def cmd_homeworkpace(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    await update.message.reply_text(
        homework_pace_text(update.effective_user.id), reply_markup=_home_kb())


async def cmd_classpairs(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    await update.message.reply_text(class_pairs_text(update.effective_user.id),
                                    reply_markup=_home_kb())


async def cmd_pairweek(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    await update.message.reply_text(pair_week_text(update.effective_user.id),
                                    reply_markup=_home_kb())


async def cmd_mocktarget(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    uid = update.effective_user.id
    args = list(getattr(context, "args", None) or [])
    if args:
        ok, msg = set_mock_target(uid, args[0])
        if not ok:
            await update.message.reply_text(msg, reply_markup=_home_kb())
            return
        await update.message.reply_text(msg + "\n\n" + mock_target_text(uid),
                                        reply_markup=_home_kb())
        return
    await update.message.reply_text(mock_target_text(uid), reply_markup=_home_kb())


async def cmd_livequiz(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    uid = update.effective_user.id
    args = list(getattr(context, "args", None) or [])
    if not is_owner(uid):
        await update.message.reply_text(live_quiz_text(uid), reply_markup=_home_kb())
        return
    if args and str(args[0]).strip().lower() in ("end", "stop", "انتهي", "خلص"):
        await update.message.reply_text(live_quiz_end(), reply_markup=owner_kb())
        return
    if args:
        ok, msg = live_quiz_start(args[0])
        if not ok:
            await update.message.reply_text(msg, reply_markup=owner_kb())
            return
        await update.message.reply_text(msg + "\n\n" + live_quiz_text(uid),
                                        reply_markup=owner_kb())
        return
    await update.message.reply_text(live_quiz_text(uid), reply_markup=owner_kb())


async def cmd_answer(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    args = list(getattr(context, "args", None) or [])
    if len(args) < 2:
        await update.message.reply_text("اكتب رقم السؤال والحرف: <code>/answer 1 B</code>",
                                        reply_markup=_home_kb())
        return
    ok, msg = live_quiz_answer(update.effective_user.id, args[0], args[1])
    await update.message.reply_text(msg, reply_markup=_home_kb())


async def cmd_mistakenote(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    uid = update.effective_user.id
    args = list(getattr(context, "args", None) or [])
    if len(args) < 3:
        await update.message.reply_text(mistakenotes_text(uid), reply_markup=_home_kb())
        return
    ok, msg = set_mistake_note(uid, args[0], args[1], " ".join(args[2:]))
    if not ok:
        await update.message.reply_text(msg, reply_markup=_home_kb())
        return
    await update.message.reply_text(msg + "\n\n" + mistakenotes_text(uid),
                                    reply_markup=_home_kb())


async def cmd_mistakesheet(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    args = list(getattr(context, "args", None) or [])
    if not args:
        await update.message.reply_text(
            "اكتب رقم المستوى: <code>/mistakesheet 3</code>", reply_markup=_home_kb())
        return
    await update.message.reply_text(
        mistakes_sheet_text(update.effective_user.id, args[0]), reply_markup=_home_kb())


async def cmd_lessonnote(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    uid = update.effective_user.id
    args = list(getattr(context, "args", None) or [])
    if len(args) < 3:
        await update.message.reply_text(lessonnotes_text(uid), reply_markup=_home_kb())
        return
    ok, msg = set_lesson_note(uid, args[0], args[1], " ".join(args[2:]))
    if not ok:
        await update.message.reply_text(msg, reply_markup=_home_kb())
        return
    await update.message.reply_text(msg + "\n\n" + lessonnotes_text(uid),
                                    reply_markup=_home_kb())


async def cmd_lessonnotesheet(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    args = list(getattr(context, "args", None) or [])
    if not args:
        await update.message.reply_text(
            "اكتب رقم المستوى: <code>/lessonnotesheet 3</code>", reply_markup=_home_kb())
        return
    await update.message.reply_text(
        lesson_notes_sheet_text(update.effective_user.id, args[0]), reply_markup=_home_kb())


async def cmd_srsadd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    uid = update.effective_user.id
    args = list(getattr(context, "args", None) or [])
    if not args:
        await update.message.reply_text(srs_add_text(uid), reply_markup=_home_kb())
        return
    ok, msg = srs_add_from(uid, args[0])
    if not ok:
        await update.message.reply_text(msg, reply_markup=_home_kb())
        return
    await update.message.reply_text(msg + "\n\n" + srs_add_text(uid),
                                    reply_markup=_home_kb())


async def cmd_workload(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    args = list(getattr(context, "args", None) or [])
    await update.message.reply_text(
        workload_text(update.effective_user.id, args[0] if args else 3),
        reply_markup=_home_kb())


async def cmd_examday(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    args = list(getattr(context, "args", None) or [])
    if not args:
        await update.message.reply_text(
            "اكتب رقم المستوى: <code>/examday 3</code>", reply_markup=_home_kb())
        return
    await update.message.reply_text(
        exam_day_text(update.effective_user.id, args[0]), reply_markup=_home_kb())


async def cmd_lessonnotedel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    uid = update.effective_user.id
    args = list(getattr(context, "args", None) or [])
    if len(args) < 2:
        await update.message.reply_text(lessonnotes_text(uid), reply_markup=_home_kb())
        return
    ok, msg = del_lesson_note(uid, args[0], args[1])
    if not ok:
        await update.message.reply_text(msg, reply_markup=_home_kb())
        return
    await update.message.reply_text(msg + "\n\n" + lessonnotes_text(uid),
                                    reply_markup=_home_kb())


async def cmd_notefind(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    args = list(getattr(context, "args", None) or [])
    await update.message.reply_text(
        find_notes_text(update.effective_user.id, " ".join(args)), reply_markup=_home_kb())


async def cmd_srsremove(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    args = list(getattr(context, "args", None) or [])
    if len(args) < 2:
        await update.message.reply_text(
            "اكتب المستوى ورقم السؤال: <code>/srsremove 3 5</code>", reply_markup=_home_kb())
        return
    ok, msg = remove_srs_card(update.effective_user.id, args[0], args[1])
    await update.message.reply_text(msg, reply_markup=_home_kb())


async def cmd_attend(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    uid = update.effective_user.id
    args = list(getattr(context, "args", None) or [])
    if not is_owner(uid):
        await update.message.reply_text(attend_text(), reply_markup=_home_kb())
        return
    if args and str(args[0]).strip().lower() in ("end", "stop", "اقفل"):
        text = attend_close()
        session = (attend_state() or {}).get("session")
        await update.message.reply_text(text, reply_markup=owner_kb())
        sent = 0
        for target, ntext in (absent_nudges(session) if session else []):
            try:
                await context.bot.send_message(target, ntext)
                sent += 1
            except TelegramError:
                continue
            await _sleep(0.05)
        if sent:
            await update.message.reply_text(
                "📤 اتبعت تنبيه لـ %d طالب غايب." % sent)
        return
    if args:
        ok, msg = attend_start(args[0])
        await update.message.reply_text(msg + "\n\n" + attend_text(), reply_markup=owner_kb())
        return
    await update.message.reply_text(attend_text(), reply_markup=owner_kb())


async def cmd_here(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    args = list(getattr(context, "args", None) or [])
    if not args:
        await update.message.reply_text(
            "اكتب كود الحضور: <code>/here 1030</code>", reply_markup=_home_kb())
        return
    ok, msg = attend_mark(update.effective_user.id, args[0])
    await update.message.reply_text(msg, reply_markup=_home_kb())


async def cmd_attendhistory(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    await update.message.reply_text(attend_history(update.effective_user.id),
                                    reply_markup=_home_kb())


async def cmd_lessonreview(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    uid = update.effective_user.id
    args = list(getattr(context, "args", None) or [])
    if args and str(args[0]).strip().lower() in ("done", "خلصت", "تم"):
        if len(args) < 3:
            await update.message.reply_text(
                "اكتب المستوى ورقم الدرس: <code>/lessonreview done 2 3</code>",
                reply_markup=_home_kb())
            return
        ok, msg = lesson_review_done(uid, args[1], args[2])
        if not ok:
            await update.message.reply_text(msg, reply_markup=_home_kb())
            return
        await update.message.reply_text(msg + "\n\n" + lesson_review_text(uid),
                                        reply_markup=_home_kb())
        return
    await update.message.reply_text(lesson_review_text(uid), reply_markup=_home_kb())


async def cmd_attendrisk(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    uid = update.effective_user.id
    if not is_owner(uid):
        await update.message.reply_text(attend_history(uid), reply_markup=_home_kb())
        return
    args = list(getattr(context, "args", None) or [])
    th = 70
    if args:
        try:
            th = int(str(args[0]).strip())
        except (TypeError, ValueError):
            th = 70
    await update.message.reply_text(attend_risk_text(th), reply_markup=owner_kb())


async def cmd_question(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    args = list(getattr(context, "args", None) or [])
    if not args:
        await update.message.reply_text(my_answers_text(update.effective_user.id),
                                        reply_markup=_home_kb())
        return
    ok, msg = ask_teacher(update.effective_user.id, " ".join(args))
    await update.message.reply_text(msg, reply_markup=_home_kb())


async def cmd_questions(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    uid = update.effective_user.id
    if not is_owner(uid):
        await update.message.reply_text(my_answers_text(uid), reply_markup=_home_kb())
        return
    await update.message.reply_text(questions_text(), reply_markup=owner_kb())


async def cmd_answerq(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    uid = update.effective_user.id
    args = list(getattr(context, "args", None) or [])
    if not is_owner(uid):
        await update.message.reply_text(my_answers_text(uid), reply_markup=_home_kb())
        return
    if len(args) < 2:
        await update.message.reply_text(questions_text(), reply_markup=owner_kb())
        return
    target, payload = answer_question(args[0], " ".join(args[1:]))
    if not target:
        await update.message.reply_text(payload, reply_markup=owner_kb())
        return
    try:
        await context.bot.send_message(
            target, "📬 <b>رد المشرف على سؤالك</b>\n\n%s" % esc(payload))
        sent = "اتبعت للطالب ✅"
    except TelegramError:
        sent = "اتحفظ بس الإرسال فشل — الطالب هيشوفه في <code>/question</code>."
    await update.message.reply_text("✅ اترد على السؤال. " + sent + "\n\n" + questions_text(),
                                    reply_markup=owner_kb())


async def cmd_myanswers(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    await update.message.reply_text(my_answers_text(update.effective_user.id),
                                    reply_markup=_home_kb())


async def cmd_notebook(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    import io as _io

    uid = update.effective_user.id
    try:
        await update.message.reply_document(
            document=_io.BytesIO(notes_export(uid)),
            filename="qureo-notes.md",
            caption="📓 ملاحظاتك (دروس + أخطاء) — راجعها قبل الامتحان.",
        )
    except TelegramError:
        await update.message.reply_text("التصدير اتعمل بس الإرسال فشل — جرّب تاني.")


async def cmd_qstats(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    uid = update.effective_user.id
    if not is_owner(uid):
        await update.message.reply_text(my_answers_text(uid), reply_markup=_home_kb())
        return
    await update.message.reply_text(question_stats_text(), reply_markup=owner_kb())


async def cmd_studentcard(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    uid = update.effective_user.id
    args = list(getattr(context, "args", None) or [])
    if not is_owner(uid):
        await update.message.reply_text(
            "الكارت ده للمشرف — انت شوف <code>/progressdetail</code>.", reply_markup=_home_kb())
        return
    if not args:
        await update.message.reply_text(
            "اكتب اسم الطالب أو id: <code>/studentcard ياسمين</code>", reply_markup=owner_kb())
        return
    await update.message.reply_text(student_card_text(" ".join(args)), reply_markup=owner_kb())


async def cmd_attendsummary(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    uid = update.effective_user.id
    if not is_owner(uid):
        await update.message.reply_text(attend_history(uid), reply_markup=_home_kb())
        return
    await update.message.reply_text(attend_summary_text(), reply_markup=owner_kb())


async def cmd_qreminder(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    uid = update.effective_user.id
    if not is_owner(uid):
        await update.message.reply_text(my_answers_text(uid), reply_markup=_home_kb())
        return
    text = questions_pending_text()
    await update.message.reply_text(text or "مفيش أسئلة معلقة ✅", reply_markup=owner_kb())


async def cmd_health(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    uid = update.effective_user.id
    if not is_owner(uid):
        await update.message.reply_text(health_text(), reply_markup=_home_kb())
        return
    await update.message.reply_text(health_text(), reply_markup=owner_kb())


async def cmd_classexport(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    import io as _io

    uid = update.effective_user.id
    if not is_owner(uid):
        await update.message.reply_text(
            "التصدير ده للمشرف — تصديرك انت: <code>/myexport</code>", reply_markup=_home_kb())
        return
    try:
        await update.message.reply_document(
            document=_io.BytesIO(class_export_bytes()),
            filename="qureo-class.json",
            caption="📤 بيانات الفصل كاملة (طلاب · حضور · أسئلة · واجبات).",
        )
    except TelegramError:
        await update.message.reply_text("التصدير اتعمل بس الإرسال فشل — جرّب تاني.")


async def cmd_parentweekly(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    uid = update.effective_user.id
    args = list(getattr(context, "args", None) or [])
    if not args:
        await update.message.reply_text(parent_weekly_text(uid), reply_markup=_home_kb())
        return
    ok, msg = set_parent_weekly(uid, args[0])
    if not ok:
        await update.message.reply_text(msg, reply_markup=_home_kb())
        return
    await update.message.reply_text(msg + "\n\n" + parent_weekly_text(uid),
                                    reply_markup=_home_kb())


async def cmd_classmonth(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    uid = update.effective_user.id
    if not is_owner(uid):
        await update.message.reply_text(week_text(uid), reply_markup=_home_kb())
        return
    args = list(getattr(context, "args", None) or [])
    days = 30
    if args:
        try:
            days = max(7, min(90, int(str(args[0]).strip())))
        except (TypeError, ValueError):
            days = 30
    await update.message.reply_text(class_month_text(days), reply_markup=owner_kb())


async def cmd_lessonmap(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    args = list(getattr(context, "args", None) or [])
    if not args:
        await update.message.reply_text(
            "اكتب رقم المستوى: <code>/lessonmap 2</code>", reply_markup=_home_kb())
        return
    await update.message.reply_text(
        lesson_map_text(update.effective_user.id, args[0]), reply_markup=_home_kb())


async def cmd_examdate(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    uid = update.effective_user.id
    args = list(getattr(context, "args", None) or [])
    if len(args) < 2:
        await update.message.reply_text(level_exams_text(uid), reply_markup=_home_kb())
        return
    ok, msg = set_level_exam(uid, args[0], args[1])
    if not ok:
        await update.message.reply_text(msg, reply_markup=_home_kb())
        return
    await update.message.reply_text(msg + "\n\n" + level_exams_text(uid),
                                    reply_markup=_home_kb())


async def cmd_attendauto(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    uid = update.effective_user.id
    if not is_owner(uid):
        await update.message.reply_text(attend_text(), reply_markup=_home_kb())
        return
    closed = attend_auto_close()
    if not closed:
        await update.message.reply_text(
            "مفيش حضور فات وقته — كله تمام ✅\n\n" + attend_text(), reply_markup=owner_kb())
        return
    await update.message.reply_text(closed[0][1], reply_markup=owner_kb())


async def cmd_levelplan(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    args = list(getattr(context, "args", None) or [])
    if not args:
        await update.message.reply_text(
            "اكتب رقم المستوى: <code>/levelplan 3</code>", reply_markup=_home_kb())
        return
    await update.message.reply_text(
        level_plan_text(update.effective_user.id, args[0]), reply_markup=_home_kb())


async def cmd_classexams(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    uid = update.effective_user.id
    if not is_owner(uid):
        await update.message.reply_text(level_exams_text(uid), reply_markup=_home_kb())
        return
    args = list(getattr(context, "args", None) or [])
    days = 21
    if args:
        try:
            days = max(3, min(60, int(str(args[0]).strip())))
        except (TypeError, ValueError):
            days = 21
    await update.message.reply_text(class_exams_text(days), reply_markup=owner_kb())


async def cmd_attendboard(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    await update.message.reply_text(attend_board_text(update.effective_user.id),
                                    reply_markup=_home_kb())


async def cmd_examremind(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    uid = update.effective_user.id
    args = list(getattr(context, "args", None) or [])
    if not args:
        await update.message.reply_text(exam_remind_text(uid), reply_markup=_home_kb())
        return
    ok, msg = set_exam_remind(uid, args[0])
    if not ok:
        await update.message.reply_text(msg, reply_markup=_home_kb())
        return
    await update.message.reply_text(msg + "\n\n" + exam_remind_text(uid),
                                    reply_markup=_home_kb())


async def cmd_lessonrecap(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    args = list(getattr(context, "args", None) or [])
    if len(args) < 2:
        await update.message.reply_text(
            "اكتب المستوى ورقم الدرس: <code>/lessonrecap 2 3</code>", reply_markup=_home_kb())
        return
    await update.message.reply_text(
        lesson_recap_text(update.effective_user.id, args[0], args[1]),
        reply_markup=_home_kb())


async def cmd_recapqueue(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    args = list(getattr(context, "args", None) or [])
    days = 7
    if args and str(args[0]).isdigit():
        days = max(1, min(60, int(args[0])))
    await update.message.reply_text(recap_queue_text(update.effective_user.id, days),
                                    reply_markup=_home_kb())


async def cmd_tip(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    await update.message.reply_text(
        tip_text(update.effective_user.id), reply_markup=_home_kb())


async def cmd_mockgoal(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    uid = update.effective_user.id
    args = list(getattr(context, "args", None) or [])
    if args:
        ok, msg = set_mock_goal(uid, args[0])
        if not ok:
            await update.message.reply_text(msg, reply_markup=_home_kb())
            return
        await update.message.reply_text(msg + "\n\n" + mock_goal_text(uid),
                                        reply_markup=_home_kb())
        return
    await update.message.reply_text(mock_goal_text(uid), reply_markup=_home_kb())


async def cmd_classconfused(update: Update, context: ContextTypes.DEFAULT_TYPE):
    u = update.effective_user
    if not is_owner(u.id):
        await update.message.reply_text("الأمر ده للمشرف فقط.")
        return
    await update.message.reply_text(class_confused_text(), reply_markup=owner_kb())


async def cmd_studentdrill(update: Update, context: ContextTypes.DEFAULT_TYPE):
    u = update.effective_user
    if not is_owner(u.id):
        await update.message.reply_text("الأمر ده للمشرف فقط.")
        return
    args = list(getattr(context, "args", None) or [])
    if not args:
        await update.message.reply_text("اكتب رقم الطالب: <code>/studentdrill 123456</code>",
                                        reply_markup=owner_kb())
        return
    await update.message.reply_text(student_drill_text(args[0]), reply_markup=owner_kb())


async def cmd_mocklevel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    await update.message.reply_text(
        mock_level_text(update.effective_user.id), reply_markup=_home_kb())


async def cmd_journey(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    await update.message.reply_text(
        journey_text(update.effective_user.id), reply_markup=_home_kb())


async def cmd_sprintstats(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    await update.message.reply_text(
        sprint_stats_text(update.effective_user.id), reply_markup=_home_kb())


async def cmd_xpbreakdown(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    await update.message.reply_text(
        xp_breakdown_text(update.effective_user.id), reply_markup=_home_kb())


async def cmd_challenge(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    uid = update.effective_user.id
    args = list(getattr(context, "args", None) or [])
    if args:
        ok, msg = set_challenge(uid, args[0])
        if not ok:
            await update.message.reply_text(msg, reply_markup=_home_kb())
            return
        await update.message.reply_text(msg + "\n\n" + challenge_text(uid),
                                        reply_markup=_home_kb())
        return
    await update.message.reply_text(challenge_text(uid), reply_markup=_home_kb())


async def cmd_classweak(update: Update, context: ContextTypes.DEFAULT_TYPE):
    u = update.effective_user
    if not is_owner(u.id):
        await update.message.reply_text("الأمر ده للمشرف فقط.")
        return
    await update.message.reply_text(class_weak_text(), reply_markup=owner_kb())


async def cmd_weakmock(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    text, kb = weak_mock_start(update.effective_user.id)
    await update.message.reply_text(text, reply_markup=kb)


async def cmd_mockblank(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    await update.message.reply_text(
        mock_blank_text(update.effective_user.id), reply_markup=_home_kb())


async def cmd_lessonstreak(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    await update.message.reply_text(
        lesson_streak_text(update.effective_user.id), reply_markup=_home_kb())


async def cmd_savedcheck(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    await update.message.reply_text(
        saved_check_text(update.effective_user.id), reply_markup=_home_kb())


async def cmd_duelweek(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    await update.message.reply_text(
        duel_week_text(update.effective_user.id), reply_markup=_home_kb())


async def cmd_focusbest(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    await update.message.reply_text(
        focus_best_text(update.effective_user.id), reply_markup=_home_kb())


async def cmd_qotdweek(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    await update.message.reply_text(
        qotd_week_text(update.effective_user.id), reply_markup=_home_kb())


async def cmd_mistakewin(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    await update.message.reply_text(
        mistake_window_text(update.effective_user.id), reply_markup=_home_kb())


async def cmd_certqueue(update: Update, context: ContextTypes.DEFAULT_TYPE):
    u = update.effective_user
    if not is_owner(u.id):
        await update.message.reply_text("الأمر ده للمشرف فقط.")
        return
    await update.message.reply_text(cert_queue_text(), reply_markup=owner_kb())


async def cmd_goals(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    await update.message.reply_text(
        goals_text(update.effective_user.id), reply_markup=_home_kb())


async def cmd_srsdeck(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    await update.message.reply_text(
        srs_deck_text(update.effective_user.id), reply_markup=_home_kb())


async def cmd_classdigest(update: Update, context: ContextTypes.DEFAULT_TYPE):
    u = update.effective_user
    if not is_owner(u.id):
        await update.message.reply_text("الأمر ده للمشرف فقط.")
        return
    await update.message.reply_text(class_digest_text(), reply_markup=owner_kb())


async def cmd_leaguehistory(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    await update.message.reply_text(
        league_history_text(update.effective_user.id), reply_markup=_home_kb())


async def cmd_referrals(update: Update, context: ContextTypes.DEFAULT_TYPE):
    u = update.effective_user
    if not is_owner(u.id):
        await update.message.reply_text("الأمر ده للمشرف فقط.")
        return
    await update.message.reply_text(referrals_text(), reply_markup=owner_kb())


async def cmd_focusdrop(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    await update.message.reply_text(
        focus_drop_text(update.effective_user.id), reply_markup=_home_kb())


async def cmd_placeboard(update: Update, context: ContextTypes.DEFAULT_TYPE):
    u = update.effective_user
    if not is_owner(u.id):
        await update.message.reply_text("الأمر ده للمشرف فقط.")
        return
    await update.message.reply_text(place_board_text(), reply_markup=owner_kb())


async def cmd_repeatwrong(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    await update.message.reply_text(
        repeat_wrong_text(update.effective_user.id), reply_markup=_home_kb())


async def cmd_newstudents(update: Update, context: ContextTypes.DEFAULT_TYPE):
    u = update.effective_user
    if not is_owner(u.id):
        await update.message.reply_text("الأمر ده للمشرف فقط.")
        return
    await update.message.reply_text(new_students_text(), reply_markup=owner_kb())


async def cmd_srslapses(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    await update.message.reply_text(
        srs_lapses_text(update.effective_user.id), reply_markup=_home_kb())


async def cmd_savestreak(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    await update.message.reply_text(
        save_streak_text(update.effective_user.id), reply_markup=_home_kb())


async def cmd_exreview(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    await update.message.reply_text(
        ex_review_text(update.effective_user.id), reply_markup=_home_kb())


async def cmd_planhealth(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    await update.message.reply_text(
        plan_health_text(update.effective_user.id), reply_markup=_home_kb())


async def cmd_pace(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    await update.message.reply_text(
        pace_text(update.effective_user.id), reply_markup=_home_kb())


async def cmd_fixgoal(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    uid = update.effective_user.id
    args = list(getattr(context, "args", None) or [])
    if args:
        ok, msg = set_fix_goal(uid, args[0])
        if not ok:
            await update.message.reply_text(msg, reply_markup=_home_kb())
            return
        await update.message.reply_text(msg + "\n\n" + fix_goal_text(uid),
                                        reply_markup=_home_kb())
        return
    await update.message.reply_text(fix_goal_text(uid), reply_markup=_home_kb())


async def cmd_weekday(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    await update.message.reply_text(
        weekday_text(update.effective_user.id), reply_markup=_home_kb())


async def cmd_ranketa(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    await update.message.reply_text(
        rank_eta_text(update.effective_user.id), reply_markup=_home_kb())


async def cmd_assignlate(update: Update, context: ContextTypes.DEFAULT_TYPE):
    u = update.effective_user
    if not is_owner(u.id):
        await update.message.reply_text("الأمر ده للمشرف فقط.")
        return
    await update.message.reply_text(assign_late_text(), reply_markup=owner_kb())


async def cmd_leagueweek(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    await update.message.reply_text(
        league_week_text(update.effective_user.id), reply_markup=_home_kb())


async def cmd_classready(update: Update, context: ContextTypes.DEFAULT_TYPE):
    u = update.effective_user
    if not is_owner(u.id):
        await update.message.reply_text("الأمر ده للمشرف فقط.")
        return
    await update.message.reply_text(class_ready_text(), reply_markup=owner_kb())


async def cmd_myxp(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    await update.message.reply_text(
        my_xp_text(update.effective_user.id), reply_markup=_home_kb())


async def cmd_focusdays(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    await update.message.reply_text(
        focus_days_text(update.effective_user.id), reply_markup=_home_kb())


async def cmd_streakgoal(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    args = getattr(context, "args", None) or []
    if args:
        ok, msg = set_streak_goal(update.effective_user.id, args[0])
        if not ok:
            await update.message.reply_text(msg)
            return
        await update.message.reply_text(
            msg + "\n\n" + streak_goal_text(update.effective_user.id), reply_markup=_home_kb())
        return
    await update.message.reply_text(
        streak_goal_text(update.effective_user.id), reply_markup=_home_kb())


async def cmd_mycerts(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    await update.message.reply_text(
        my_certs_text(update.effective_user.id), reply_markup=_home_kb())


async def cmd_srsacc(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    await update.message.reply_text(
        srs_acc_text(update.effective_user.id), reply_markup=_home_kb())


async def cmd_levelstats(update: Update, context: ContextTypes.DEFAULT_TYPE):
    u = update.effective_user
    if not is_owner(u.id):
        await update.message.reply_text("الأمر ده للمشرف فقط.")
        return
    await update.message.reply_text(level_stats_text(), reply_markup=owner_kb())


async def cmd_xpboard(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    await update.message.reply_text(
        xp_board_text(update.effective_user.id), reply_markup=_home_kb())


async def cmd_parentnote(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    await update.message.reply_text(
        parent_note_text(update.effective_user.id), reply_markup=_home_kb())


async def cmd_qotdarchive(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    days = 7
    args = getattr(context, "args", None) or []
    if args and str(args[0]).isdigit():
        days = max(1, min(30, int(args[0])))
    await update.message.reply_text(
        qotd_archive_text(update.effective_user.id, days), reply_markup=_home_kb())


async def cmd_dueltop(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    await update.message.reply_text(
        duel_top_text(update.effective_user.id), reply_markup=_home_kb())


async def cmd_srsdays(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    await update.message.reply_text(
        srs_days_text(update.effective_user.id), reply_markup=_home_kb())


async def cmd_qotdmissed(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    days = 14
    args = getattr(context, "args", None) or []
    if args and str(args[0]).isdigit():
        days = max(1, min(60, int(args[0])))
    await update.message.reply_text(
        qotd_missed_text(update.effective_user.id, days), reply_markup=_home_kb())


async def cmd_duels(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    await update.message.reply_text(
        duels_text(update.effective_user.id), reply_markup=_home_kb())


async def cmd_streakwarn(update: Update, context: ContextTypes.DEFAULT_TYPE):
    u = update.effective_user
    if not is_owner(u.id):
        await update.message.reply_text("الأمر ده للمشرف فقط.")
        return
    await update.message.reply_text(streak_warn_text(), reply_markup=owner_kb())


async def cmd_xpneed(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    await update.message.reply_text(
        xp_need_text(update.effective_user.id), reply_markup=_home_kb())


async def cmd_qotdtop(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    await update.message.reply_text(
        qotd_top_text(update.effective_user.id), reply_markup=_home_kb())


async def cmd_qotdreview(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    await update.message.reply_text(
        qotd_review_text(update.effective_user.id), reply_markup=_home_kb())


async def cmd_certnext(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    await update.message.reply_text(
        cert_next_text(update.effective_user.id), reply_markup=_home_kb())


async def cmd_assignboard(update: Update, context: ContextTypes.DEFAULT_TYPE):
    u = update.effective_user
    if not is_owner(u.id):
        await update.message.reply_text("الأمر ده للمشرف فقط.")
        return
    await update.message.reply_text(assign_board_text(), reply_markup=owner_kb())


async def cmd_mockstreak(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    await update.message.reply_text(
        mock_streak_text(update.effective_user.id), reply_markup=_home_kb())


async def cmd_dailyweek(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    await update.message.reply_text(
        daily_week_text(update.effective_user.id), reply_markup=_home_kb())


async def cmd_certboard(update: Update, context: ContextTypes.DEFAULT_TYPE):
    u = update.effective_user
    if not is_owner(u.id):
        await update.message.reply_text("الأمر ده للمشرف فقط.")
        return
    await update.message.reply_text(cert_board_text(), reply_markup=owner_kb())


async def cmd_studentweek(update: Update, context: ContextTypes.DEFAULT_TYPE):
    u = update.effective_user
    if not is_owner(u.id):
        await update.message.reply_text("الأمر ده للمشرف فقط.")
        return
    days = 7
    args = getattr(context, "args", None) or []
    if args and str(args[0]).isdigit():
        days = max(1, min(60, int(args[0])))
    await update.message.reply_text(student_week_text(days), reply_markup=owner_kb())


async def cmd_classstreak(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    await update.message.reply_text(class_streak_text(), reply_markup=_home_kb())


async def cmd_topmissed(update: Update, context: ContextTypes.DEFAULT_TYPE):
    u = update.effective_user
    if not is_owner(u.id):
        await update.message.reply_text("الأمر ده للمشرف فقط.")
        return
    await update.message.reply_text(top_missed_text(), reply_markup=owner_kb())


async def cmd_levelready(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    args = getattr(context, "args", None) or []
    lvl = args[0] if args and str(args[0]).isdigit() else None
    await update.message.reply_text(
        level_ready_text(update.effective_user.id, lvl), reply_markup=_home_kb())


async def cmd_qotdstreak(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    await update.message.reply_text(
        qotd_streak_text(update.effective_user.id), reply_markup=_home_kb())


async def cmd_hardtopics(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    await update.message.reply_text(
        hardest_questions_text(update.effective_user.id), reply_markup=_home_kb())


async def cmd_qotdboard(update: Update, context: ContextTypes.DEFAULT_TYPE):
    u = update.effective_user
    if not is_owner(u.id):
        await update.message.reply_text("الأمر ده للمشرف فقط.")
        return
    await update.message.reply_text(qotd_board_text(), reply_markup=owner_kb())


async def cmd_mockdiff(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    await update.message.reply_text(
        mock_diff_text(update.effective_user.id), reply_markup=_home_kb())


async def cmd_classhours(update: Update, context: ContextTypes.DEFAULT_TYPE):
    u = update.effective_user
    if not is_owner(u.id):
        await update.message.reply_text("الأمر ده للمشرف فقط.")
        return
    days = 14
    args = getattr(context, "args", None) or []
    if args and str(args[0]).isdigit():
        days = max(1, min(90, int(args[0])))
    await update.message.reply_text(class_hours_text(days), reply_markup=owner_kb())


async def cmd_oldmistakes(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    args = getattr(context, "args", None) or []
    if args and str(args[0]).lower() in ("start", "بدء"):
        out = old_mistakes_mock_start(update.effective_user.id)
        if isinstance(out, tuple):
            await update.message.reply_text(out[0], reply_markup=out[1])
        else:
            await update.message.reply_text(out, reply_markup=_home_kb())
        return
    await update.message.reply_text(
        old_mistakes_text(update.effective_user.id), reply_markup=_home_kb())


async def cmd_levelgap(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    args = getattr(context, "args", None) or []
    lvl = args[0] if args and str(args[0]).isdigit() else None
    kb = _home_kb()
    if lvl:
        kb = InlineKeyboardMarkup([
            [InlineKeyboardButton("▶️ ابدأ المستوى %s" % lvl, callback_data="lv:%s" % lvl)],
            [InlineKeyboardButton("🏠 الرئيسية", callback_data="home")],
        ])
    await update.message.reply_text(
        level_gap_text(update.effective_user.id, lvl), reply_markup=kb)


async def cmd_mistakemock(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    args = getattr(context, "args", None) or []
    if args and str(args[0]).lower() in ("start", "بدء"):
        out = mistake_mock_start(update.effective_user.id)
        if isinstance(out, tuple):
            await update.message.reply_text(out[0], reply_markup=out[1])
        else:
            await update.message.reply_text(out, reply_markup=_home_kb())
        return
    await update.message.reply_text(
        mistake_mock_text(update.effective_user.id), reply_markup=_home_kb())


async def cmd_nightplan(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    await update.message.reply_text(
        night_plan_text(update.effective_user.id), reply_markup=_home_kb())


async def cmd_comeback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    await update.message.reply_text(
        comeback_text(update.effective_user.id), reply_markup=_home_kb())


async def cmd_qotd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    text, kb = qotd_view(update.effective_user.id)
    await update.message.reply_text(text, reply_markup=kb)


async def cmd_roster(update: Update, context: ContextTypes.DEFAULT_TYPE):
    u = update.effective_user
    if not is_owner(u.id):
        await update.message.reply_text("الأمر ده للمشرف فقط.")
        return
    await update.message.reply_text(roster_text(), reply_markup=owner_kb())


async def cmd_bestrun(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    await update.message.reply_text(
        bestrun_text(update.effective_user.id), reply_markup=_home_kb())


async def cmd_confusion(update: Update, context: ContextTypes.DEFAULT_TYPE):
    u = update.effective_user
    if not is_owner(u.id):
        await update.message.reply_text("الأمر ده للمشرف فقط.")
        return
    await update.message.reply_text(confusion_text(), reply_markup=owner_kb())


async def cmd_mockhistory(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    await update.message.reply_text(
        mock_history_text(update.effective_user.id), reply_markup=_home_kb())


async def cmd_topmock(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    await update.message.reply_text(
        top_mocks_text(update.effective_user.id), reply_markup=_home_kb())


async def cmd_vsclass(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    await update.message.reply_text(
        vsclass_text(update.effective_user.id), reply_markup=_home_kb())


async def cmd_levelgoal(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    uid = update.effective_user.id
    args = getattr(context, "args", None) or []
    if len(args) >= 2:
        ok, msg = set_acc_goal(uid, args[0], args[1])
        if not ok:
            await update.message.reply_text(msg)
            return
        await update.message.reply_text(msg + "\n\n" + acc_goal_text(uid),
                                        reply_markup=_home_kb())
        return
    await update.message.reply_text(acc_goal_text(uid), reply_markup=_home_kb())


async def cmd_progressdetail(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    await update.message.reply_text(
        progress_detail_text(update.effective_user.id), reply_markup=_home_kb())


async def cmd_duelrecord(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    await update.message.reply_text(
        duel_record_text(update.effective_user.id), reply_markup=_home_kb())


async def cmd_remind(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    uid = update.effective_user.id
    args = getattr(context, "args", None) or []
    if not args:
        await update.message.reply_text(reminds_text(uid), reply_markup=reminds_kb(uid))
        return
    days = args[1] if len(args) > 1 else 1
    ok, msg = add_level_remind(uid, args[0], days)
    await update.message.reply_text(
        msg if ok else msg, reply_markup=_home_kb() if ok else None)


async def cmd_reminds(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    uid = update.effective_user.id
    await update.message.reply_text(reminds_text(uid), reply_markup=reminds_kb(uid))


async def cmd_realexam(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    uid = update.effective_user.id
    args = getattr(context, "args", None) or []
    if len(args) >= 2 and "/" in str(args[1]):
        score, total = str(args[1]).split("/", 1)
        ok, msg = real_exam_add(uid, args[0], score, total)
        if not ok:
            await update.message.reply_text(msg)
            return
        await update.message.reply_text(msg + "\n\n" + realexam_text(uid),
                                        reply_markup=_home_kb())
        return
    await update.message.reply_text(realexam_text(uid), reply_markup=_home_kb())


async def cmd_mistakelevels(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    await update.message.reply_text(
        mistakes_level_text(update.effective_user.id), reply_markup=_home_kb())


async def cmd_save(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    uid = update.effective_user.id
    args = getattr(context, "args", None) or []
    if len(args) < 2:
        await update.message.reply_text(
            saved_text(uid), reply_markup=saved_kb(uid))
        return
    try:
        lv, qidx = int(args[0]), int(args[1]) - 1
    except ValueError:
        await update.message.reply_text("اكتب كده: <code>/save 2 3</code> — مستوى وسؤال.")
        return
    if not bm_add(uid, lv, qidx):
        await update.message.reply_text("مفيش سؤال بالرقم ده في المستوى ده.")
        return
    await update.message.reply_text(
        "🔖 حفظت السؤال — شوفهم بـ /saved", reply_markup=_home_kb())


async def cmd_saved(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    uid = update.effective_user.id
    await update.message.reply_text(saved_text(uid), reply_markup=saved_kb(uid))


async def cmd_best(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    await update.message.reply_text(
        my_best_text(update.effective_user.id), reply_markup=_home_kb())


async def cmd_squad(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    uid = update.effective_user.id
    await update.message.reply_text(squad_text(uid), reply_markup=squad_kb(uid))


async def cmd_fgoal(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    uid = update.effective_user.id
    args = getattr(context, "args", None) or []
    if args:
        ok, msg = set_focus_goal(uid, args[0])
        if not ok:
            await update.message.reply_text(msg)
            return
        await update.message.reply_text(
            msg + "\n\n" + focus_goal_text(uid), reply_markup=focus_goal_kb(uid))
        return
    await update.message.reply_text(focus_goal_text(uid), reply_markup=focus_goal_kb(uid))


async def cmd_recent(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    await update.message.reply_text(
        recent_text(update.effective_user.id), reply_markup=_home_kb())


async def cmd_mystreak(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    await update.message.reply_text(
        streak_detail_text(update.effective_user.id), reply_markup=_home_kb())


async def cmd_srsstats(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    await update.message.reply_text(
        srs_health_text(update.effective_user.id), reply_markup=_home_kb())


async def cmd_absent(update: Update, context: ContextTypes.DEFAULT_TYPE):
    u = update.effective_user
    if not is_owner(u.id):
        await update.message.reply_text("الأمر ده للمشرف فقط.")
        return
    args = getattr(context, "args", None) or []
    days = 7
    if args and str(args[0]).isdigit():
        days = max(1, min(int(args[0]), 120))
    await update.message.reply_text(absent_text(days), reply_markup=owner_kb())


async def cmd_reminddays(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    uid = update.effective_user.id
    await update.message.reply_text(remind_days_text(uid), reply_markup=remind_days_kb(uid))


async def cmd_lessons(update: Update, context: ContextTypes.DEFAULT_TYPE):
    u = update.effective_user
    if not is_owner(u.id):
        await update.message.reply_text("الأمر ده للمشرف فقط.")
        return
    await update.message.reply_text(dropoff_text(), reply_markup=owner_kb())


async def cmd_hardqs(update: Update, context: ContextTypes.DEFAULT_TYPE):
    u = update.effective_user
    if not is_owner(u.id):
        await update.message.reply_text("الأمر ده للمشرف فقط.")
        return
    await update.message.reply_text(hard_questions_text(), reply_markup=owner_kb())


async def cmd_topfocus(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    await update.message.reply_text(
        focus_board_text(update.effective_user.id), reply_markup=_home_kb())


async def cmd_topstreak(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    await update.message.reply_text(
        streak_board_text(update.effective_user.id), reply_markup=_home_kb())


async def cmd_topacc(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    await update.message.reply_text(
        accuracy_board_text(update.effective_user.id), reply_markup=_home_kb())


async def cmd_myacc(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    await update.message.reply_text(
        my_accuracy_text(update.effective_user.id), reply_markup=_home_kb())


async def cmd_homework(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    await update.message.reply_text(homework_text(update.effective_user.id), reply_markup=_home_kb())


async def cmd_assign(update: Update, context: ContextTypes.DEFAULT_TYPE):
    u = update.effective_user
    if not is_owner(u.id):
        await update.message.reply_text("الأمر ده للمشرف فقط.")
        return
    args = getattr(context, "args", None) or []
    if not args:
        await update.message.reply_text(assign_report_text(), reply_markup=owner_kb())
        return
    if args[0].lower() in ("show", "عرض") and len(args) > 1 and str(args[1]).isdigit():
        await update.message.reply_text(assignment_detail_text(args[1]), reply_markup=owner_kb())
        return
    if args[0].lower() in ("del", "delete", "امسح") and len(args) > 1 and str(args[1]).isdigit():
        await update.message.reply_text(close_assignment(args[1]), reply_markup=owner_kb())
        return
    try:
        level = int(args[0])
        rng = str(args[1]) if len(args) > 1 else ""
        if "-" in rng:
            a, b = rng.split("-", 1)
            from_lesson, to_lesson = int(a), int(b)
        else:
            from_lesson = to_lesson = int(rng)
    except (ValueError, IndexError):
        await update.message.reply_text(
            "اكتب كده: <code>/assign 3 1-5</code> أو <code>/assign 3 1-5 2027-01-02</code>")
        return
    due = ""
    for extra in args[2:]:
        try:
            due = dt.date.fromisoformat(str(extra)).isoformat()
            break
        except ValueError:
            continue
    aid, msg = create_assignment(level, from_lesson, to_lesson, due)
    if not aid:
        await update.message.reply_text(msg)
        return
    sent = 0
    note = ("مستوى %d — دروس %d→%d%s" % (
        level, from_lesson, to_lesson, (" · تسليم %s" % due[5:]) if due else ""))
    for srow in _all("SELECT user_id FROM students"):
        try:
            await context.bot.send_message(
                int(srow["user_id"]),
                "📝 <b>واجب جديد</b>\n\n%s\n\nافتح /homework وتعالى نبدأ." % note)
            sent += 1
        except TelegramError:
            continue
        await _sleep(0.05)
    await update.message.reply_text(
        "✅ واجب جديد (#%d): مستوى %d دروس %d→%d%s\n📣 اتبعت لـ %d طالب." % (
            aid, level, from_lesson, to_lesson, (" — تسليم %s" % due) if due else "", sent),
        reply_markup=owner_kb())


async def cmd_errors(update: Update, context: ContextTypes.DEFAULT_TYPE):
    u = update.effective_user
    if not is_owner(u.id):
        await update.message.reply_text("الأمر ده للمشرف فقط.")
        return
    args = getattr(context, "args", None) or []
    if args and args[0].lower() in ("clear", "امسح"):
        await update.message.reply_text(clear_errors(), reply_markup=owner_kb())
        return
    await update.message.reply_text(errors_text(), reply_markup=owner_kb())


async def cmd_question(update: Update, context: ContextTypes.DEFAULT_TYPE):
    u = update.effective_user
    if not is_owner(u.id):
        await update.message.reply_text("الأمر ده للمشرف فقط.")
        return
    args = getattr(context, "args", None) or []
    if len(args) < 2:
        await update.message.reply_text("اكتب كده: <code>/q 2 3</code> — مستوى وسؤال.")
        return
    await update.message.reply_text(question_text(args[0], args[1]), reply_markup=owner_kb())


async def cmd_quality(update: Update, context: ContextTypes.DEFAULT_TYPE):
    u = update.effective_user
    if not is_owner(u.id):
        await update.message.reply_text("الأمر ده للمشرف فقط.")
        return
    await update.message.reply_text(quality_text(), reply_markup=owner_kb())


async def cmd_nudge(update: Update, context: ContextTypes.DEFAULT_TYPE):
    u = update.effective_user
    if not is_owner(u.id):
        await update.message.reply_text("الأمر ده للمشرف فقط.")
        return
    args = getattr(context, "args", None) or []
    if not args or not str(args[0]).lstrip("-").isdigit():
        await update.message.reply_text(risk_text(), reply_markup=owner_kb())
        return
    target = int(args[0])
    note = " ".join(args[1:]).strip()
    msg = nudge_message(target, note)
    if not msg:
        await update.message.reply_text("مفيش طالب بالرقم ده.")
        return
    left = nudge_cooldown_left(target)
    if left:
        await update.message.reply_text("لسه باعتله قبل شوية — استنى %d دقيقة." % left)
        return
    try:
        await context.bot.send_message(chat_id=target, text=msg)
    except TelegramError:
        await update.message.reply_text("مقدرتش أبعت — غالبًا الطالب قافل البوت.")
        return
    mark_nudged(target)
    await update.message.reply_text("✅ اتبعتت لـ %d." % target)


async def cmd_announce(update: Update, context: ContextTypes.DEFAULT_TYPE):
    u = update.effective_user
    if not is_owner(u.id):
        await update.message.reply_text("الأمر ده للمشرف فقط.")
        return
    text = " ".join(context.args or []).strip()
    if not text:
        await update.message.reply_text("اكتب: /announce نص الرسالة")
        return
    meta_set("announce_pending", text)
    kb = InlineKeyboardMarkup(
        [[InlineKeyboardButton("✅ ابعت للكل", callback_data="px:ann:go"),
          InlineKeyboardButton("❌ إلغاء", callback_data="px:ann:no")]]
    )
    await update.message.reply_text(f"📣 هيتبعت للكل:\n\n{esc(text)}", reply_markup=kb)


async def cmd_ban(update: Update, context: ContextTypes.DEFAULT_TYPE):
    u = update.effective_user
    if not is_owner(u.id):
        await update.message.reply_text("الأمر ده للمشرف فقط.")
        return
    args = context.args or []
    if not args or not args[0].lstrip("-").isdigit():
        await update.message.reply_text("اكتب: /ban رقم_المستخدم [السبب]")
        return
    target = int(args[0])
    reason = " ".join(args[1:])[:80] or "owner"
    set_ban(target, True, reason)
    await update.message.reply_text(f"🚫 اتوقف {target}.")


async def cmd_unban(update: Update, context: ContextTypes.DEFAULT_TYPE):
    u = update.effective_user
    if not is_owner(u.id):
        await update.message.reply_text("الأمر ده للمشرف فقط.")
        return
    args = context.args or []
    if not args or not args[0].lstrip("-").isdigit():
        await update.message.reply_text("اكتب: /unban رقم_المستخدم")
        return
    target = int(args[0])
    set_ban(target, False, "owner")
    reset_strikes(target)
    await update.message.reply_text(f"✅ اتفتح {target}.")


async def cmd_mystats(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    await update.message.reply_text(mystats_text(update.effective_user.id), reply_markup=_home_kb())


async def cmd_duel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    uid = update.effective_user.id
    args = getattr(context, "args", None) or []
    if args:
        text, kb = duel_join(uid, args[0])
    else:
        text, kb = duel_create(uid)
    await update.message.reply_text(text, reply_markup=kb)


async def cmd_myplan(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    text, kb = personal_plan_text(update.effective_user.id)
    await update.message.reply_text(text, reply_markup=kb)


async def cmd_peeracc(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    text, kb = peer_accuracy_text(update.effective_user.id)
    await update.message.reply_text(text, reply_markup=kb)


async def cmd_examplan(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    uid = update.effective_user.id
    args = getattr(context, "args", None) or []
    a = (args[0].lower() if args else "")
    if a in ("done", "خلصت", "تم"):
        text = examplan_done(uid)
    elif a in ("new", "جديد", "جديدة"):
        exam_plan(uid, rebuild=True)
        text = examplan_text(uid)
    else:
        text = examplan_text(uid)
    await update.message.reply_text(text, reply_markup=examplan_kb())


async def cmd_speed(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    text, kb = speed_start(update.effective_user.id)
    await update.message.reply_text(text, reply_markup=kb)


async def cmd_lvlchart(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    uid = update.effective_user.id
    path = str(CERT_DIR / ("levels_%d.png" % uid))
    if levels_png(uid, path):
        try:
            await update.message.reply_photo(photo=open(path, "rb"),
                                             caption="📊 دقتك في كل مستوى")
            return
        except TelegramError:
            pass
    await update.message.reply_text(levels_chart_text(uid), reply_markup=_home_kb())


async def cmd_family(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    uid = update.effective_user.id
    path = str(CERT_DIR / ("parent_%d.png" % uid))
    if parent_card_png(uid, path):
        try:
            await update.message.reply_photo(photo=open(path, "rb"),
                                             caption="👨‍👩‍👦 ورقة الأهل — ابعتها لبيتك")
            return
        except TelegramError:
            pass
    await update.message.reply_text("مش قادر أعمل الورقة دلوقتي — جرّب تاني.",
                                    reply_markup=_home_kb())


async def cmd_drill(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    text, kb = drill_start(update.effective_user.id)
    await update.message.reply_text(text, reply_markup=kb)


async def cmd_lvlrank(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    text, kb = level_rank_text(update.effective_user.id)
    await update.message.reply_text(text, reply_markup=kb)


async def cmd_classgoal(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    text, kb = class_challenge_text(update.effective_user.id)
    await update.message.reply_text(text, reply_markup=kb)


async def cmd_weekgoal(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    text, kb = week_goal_text(update.effective_user.id)
    await update.message.reply_text(text, reply_markup=kb)


async def cmd_mistakes(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    text, kb = mistakes_text(update.effective_user.id)
    await update.message.reply_text(text, reply_markup=kb)


async def cmd_besthour(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    text, kb = best_hour_text(update.effective_user.id)
    await update.message.reply_text(text, reply_markup=kb)


async def cmd_next(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    text, kb = next_step_text(update.effective_user.id)
    await update.message.reply_text(text, reply_markup=kb)


async def cmd_class(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    await update.message.reply_text(class_text(update.effective_user.id), reply_markup=_home_kb())


async def cmd_place(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    text, kb = place_start(update.effective_user.id)
    await update.message.reply_text(text, reply_markup=kb)


async def cmd_month(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    await update.message.reply_text(month_text(update.effective_user.id), reply_markup=_home_kb())


async def cmd_suggest(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    args = getattr(context, "args", None) or []
    if not args:
        await update.message.reply_text(feedback_text(update.effective_user.id), reply_markup=_home_kb())
        return
    ok, msg = add_feedback(update.effective_user.id, " ".join(args))
    await update.message.reply_text(msg, reply_markup=_home_kb())


async def cmd_levels(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    uid = update.effective_user.id
    await update.message.reply_text(levels_index_text(uid), reply_markup=levels_index_kb(uid))


async def cmd_map(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    await update.message.reply_text(activity_map_text(update.effective_user.id), reply_markup=_home_kb())


async def cmd_ranks(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    await update.message.reply_text(ranks_text(update.effective_user.id), reply_markup=_home_kb())


async def cmd_dgoal(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    uid = update.effective_user.id
    args = getattr(context, "args", None) or []
    if args and not set_daily_goal(uid, args[0]):
        await update.message.reply_text("اكتب رقم بين ٥ و٥٠٠: /dgoal 40")
        return
    text, kb = daily_goal_text(uid)
    await update.message.reply_text(text, reply_markup=kb)


async def cmd_ready(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    await update.message.reply_text(readiness_text(update.effective_user.id), reply_markup=_home_kb())


async def cmd_board(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    await update.message.reply_text(day_board_text(update.effective_user.id), reply_markup=_home_kb())


async def cmd_report(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    await update.message.reply_text(level_report_text(update.effective_user.id), reply_markup=_home_kb())


async def cmd_sprint(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    text, kb = sprint_start(update.effective_user.id)
    await update.message.reply_text(text, reply_markup=kb)


async def cmd_note(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    args = getattr(context, "args", None) or []
    if len(args) < 2:
        await update.message.reply_text("اكتب: /note 3 راجع الفصل التاني")
        return
    ok, msg = add_level_note(update.effective_user.id, args[0], " ".join(args[1:]))
    await update.message.reply_text(msg, reply_markup=_home_kb())


async def cmd_notedel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    args = getattr(context, "args", None) or []
    if not args:
        await update.message.reply_text("اكتب: /notedel 3")
        return
    ok, msg = delete_level_note(update.effective_user.id, args[0])
    await update.message.reply_text(msg, reply_markup=_home_kb())


async def cmd_parent(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    uid = update.effective_user.id
    await update.message.reply_text(parent_report_text(uid), reply_markup=parent_report_kb(uid))


async def cmd_myexport(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    import io as _io

    uid = update.effective_user.id
    try:
        await update.message.reply_document(
            document=_io.BytesIO(student_export_bytes(uid)),
            filename="qureo-progress.json",
            caption="📤 ملف تقدمك كامل",
        )
    except TelegramError:
        await update.message.reply_text("التصدير اتعمل بس الإرسال فشل — جرّب تاني.")


async def cmd_compare(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    await update.message.reply_text(compare_text(update.effective_user.id), reply_markup=_home_kb())


async def cmd_remindme(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    uid = update.effective_user.id
    args = getattr(context, "args", None) or []
    if args:
        if not set_reminder_at(uid, args[0]):
            await update.message.reply_text("الوقت لازم يكون كده: /remindme 19:30 أو /remindme off")
            return
    text, kb = reminder_text(uid)
    await update.message.reply_text(text, reply_markup=kb)


async def cmd_weekplan(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    uid = update.effective_user.id
    await update.message.reply_text(week_plan_text(uid), reply_markup=week_plan_kb(uid))


async def cmd_chart(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    uid = update.effective_user.id
    path = str(CERT_DIR / ("progress_%d.png" % uid))
    if not progress_png(uid, path):
        await update.message.reply_text("مش قادر أرسم دلوقتي.")
        return
    try:
        await update.message.reply_photo(photo=open(path, "rb"),
                                         caption="📊 تقدمك آخر ٧ أيام")
    except TelegramError:
        await update.message.reply_text("الرسم اتعمل بس الإرسال فشل — جرّب تاني.")


async def cmd_focus(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    text, kb = focus_text(update.effective_user.id)
    await update.message.reply_text(text, reply_markup=kb)


async def cmd_badges(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    text, kb = badges_text(update.effective_user.id)
    await update.message.reply_text(text, reply_markup=kb)


async def cmd_search(update: Update, context: ContextTypes.DEFAULT_TYPE):
    u = update.effective_user
    db.touch_student(u.id, u.username or "", u.full_name or "")
    if not registered(u.id):
        await update.message.reply_text("سجّل الأول: /register")
        return
    q = " ".join(context.args or []).strip()
    if not q:
        await update.message.reply_text("اكتب كلمة بعد الأمر: /search while")
        return
    await update.message.reply_text(search_text(q), reply_markup=search_kb(q))


async def cmd_weak(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    uid = update.effective_user.id
    await update.message.reply_text(weak_text(uid), reply_markup=weak_kb(uid))


async def cmd_quiet(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    uid = update.effective_user.id
    args = context.args or []
    if args:
        set_quiet(uid, args[0])
    await update.message.reply_text(quiet_text(uid), reply_markup=_home_kb())


async def cmd_exam(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    uid = update.effective_user.id
    args = context.args or []
    if args:
        d = set_exam_date(uid, args[0])
        if not d:
            await update.message.reply_text("التاريخ لازم يكون بالشكل ده: 2026-12-31")
            return
    await update.message.reply_text(exam_text(uid), reply_markup=exam_kb(uid))


async def cmd_invite(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    uid = update.effective_user.id
    await update.message.reply_text(invite_text(uid), reply_markup=invite_kb(uid))


async def cmd_goal(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    uid = update.effective_user.id
    args = context.args or []
    if args and str(args[0]).isdigit():
        set_week_goal(uid, int(args[0]))
    await update.message.reply_text(goal_text(uid), reply_markup=_home_kb())


async def cmd_code(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    text, kb = code_challenge(update.effective_user.id)
    await update.message.reply_text(text, reply_markup=kb)



# ------------------------------------------------------------------ اقتراحاتي ونتيجة تحديد المستوى
def my_feedback(uid, limit=10):
    """الاقتراحات اللي بعتها للمشرف."""
    uid = int(uid)
    return _all("SELECT body, ts FROM px_feedback WHERE user_id=? ORDER BY id DESC LIMIT ?",
                (uid, int(limit)))


def my_feedback_text(uid):
    rows = my_feedback(uid)
    today_n = feedback_today(uid)
    head = "<b>اقتراحاتي</b>"
    lines = [head, ""]
    lines.append("بعتت <b>%d</b> اقتراح · النهارده: <b>%d</b> من %d"
                 % (len(rows), today_n, FEEDBACK_PER_DAY))
    if not rows:
        lines.append("")
        lines.append("لسه ما بعتتش اقتراح. اكتب: <code>/feedback فكرة تحسّن البوت</code>")
        return "\n".join(lines)
    lines.append("")
    for r in rows[:6]:
        when = str(r.get("ts") or "")[:10]
        lines.append("• %s <i>(%s)</i>" % (esc(clip(str(r.get("body") or ""), 70)), when))
    lines.append("")
    lines.append("ابعت كمان: <code>/feedback ...</code>")
    return "\n".join(lines)


def my_place(uid):
    """نتيجة اختبار تحديد المستوى."""
    uid = int(uid)
    row = place_row(uid)
    if not row:
        return None
    try:
        picked = json.loads(row["picked"] or "[]")
        answers = json.loads(row["answers"] or "{}")
    except (ValueError, TypeError):
        picked, answers = [], {}
    score = sum(1 for v in answers.values() if v == 1)
    return {"state": str(row["state"] or ""), "level": int(row["result"] or 0),
            "score": score, "total": len(picked),
            "day": str(row["ts"] or "")[:10]}


def my_place_text(uid):
    d = my_place(uid)
    head = "🎯 <b>تحديد مستواك</b>"
    if not d:
        return (head + "\n\nلسه ما عملتش اختبار تحديد المستوى.\n"
                "اعمله: <code>/place</code>")
    lines = [head, ""]
    lines.append("جاوبت صح: <b>%d</b> من <b>%d</b>" % (d["score"], d["total"]))
    if d["level"]:
        lines.append("المستوى اللي بدأت منه: <b>%d</b>" % d["level"])
    if d["day"]:
        lines.append("التاريخ: %s" % d["day"])
    lines.append("")
    if d["state"] == "live":
        lines.append("⚠️ عندك اختبار لسه مفتوح — كمّله: <code>/place</code>")
    else:
        lines.append("تعيده؟ <code>/place</code> — بيسيب مستواك زي ما هو.")
    return "\n".join(lines)


# ------------------------------------------------------------------ المتأخرين في الواجبات وبطولة الأسبوع
def assign_late(limit=6):
    """لكل واجب: أسماء اللي لسه ما خلصوش (أو خلصوا جزء)."""
    out = []
    rows = list_assignments(active_only=True)
    students = [(int(r["uid"]), str(r.get("name") or "طالب"))
                for r in roster_rows(limit=500)]
    for a in rows:
        total = assignment_lessons(a)
        behind = []
        for uid, name in students:
            try:
                done, _tot = assignment_progress(uid, a)
            except Exception:  # noqa: BLE001
                done = 0
            if total and done < total:
                behind.append({"uid": uid, "name": name, "done": done})
        behind.sort(key=lambda r: r["done"])
        out.append({"id": a.get("id"), "level": a.get("level"),
                    "from": a.get("from_lesson"), "to": a.get("to_lesson"),
                    "total": total, "due": str(a.get("due") or ""),
                    "behind": behind})
        if len(out) >= int(limit):
            break
    return out


def assign_late_text():
    rows = assign_late()
    head = "<b>المتأخرين في الواجبات</b>"
    if not rows:
        return head + "\n\nمفيش واجبات مفتوحة."
    lines = [head]
    for a in rows:
        lines.append("")
        when = (" · تسليم %s" % a["due"]) if a["due"] else ""
        lines.append("<b>واجب #%s</b> — مستوى %s (دروس %s-%s)%s"
                     % (a["id"], a["level"], a["from"], a["to"], when))
        if not a["behind"]:
            lines.append("  ✅ الكل خلّصه")
            continue
        lines.append("  لسه <b>%d</b> طالب:" % len(a["behind"]))
        for r in a["behind"][:6]:
            lines.append("   • %s — %d/%d" % (esc(r["name"]), r["done"], a["total"]))
        if len(a["behind"]) > 6:
            lines.append("   • ... و%d غيرهم" % (len(a["behind"]) - 6))
    return "\n".join(lines)


def league_week(uid):
    """نقاطي في البطولة: الأسبوع ده مقابل اللي فات + الترتيب."""
    uid = int(uid)
    wk = week_key()
    now_pts = league_points(uid, wk)
    prev_pts = league_points(uid, week_key(today() - dt.timedelta(days=7)))
    rows = league_rows(200)
    pos = 0
    for i, r in enumerate(rows, 1):
        if int(r["user_id"]) == uid:
            pos = i
            break
    name, nxt = league_tier(now_pts)
    return {"now": now_pts, "prev": prev_pts, "pos": pos, "total": len(rows),
            "tier": name, "next": nxt}


def league_week_text(uid):
    d = league_week(uid)
    lines = ["🏅 <b>بطولة الأسبوع</b>", ""]
    lines.append("نقاطك الأسبوع ده: <b>%d</b>" % d["now"])
    lines.append("الأسبوع اللي فات: <b>%d</b>" % d["prev"])
    diff = d["now"] - d["prev"]
    if d["prev"]:
        arrow = "🔼" if diff > 0 else ("🔽" if diff < 0 else "➡️")
        lines.append("%s الفرق: <b>%+d</b> نقطة" % (arrow, diff))
    if d["pos"]:
        lines.append("ترتيبك: <b>%d</b> من %d" % (d["pos"], d["total"]))
    lines.append("")
    lines.append("ترتيبك الحالي: <b>%s</b>" % esc(str(d["tier"])))
    if d["next"] is not None:
        lines.append("فاضل <b>%d</b> نقطة للترتيب الأعلى." % max(0, int(d["next"]) - d["now"]))
    else:
        lines.append("إنت في أعلى ترتيب 🎉")
    lines.append("")
    lines.append("اكسب نقاط: <code>/daily</code> + <code>/mock</code>")
    return "\n".join(lines)


# ------------------------------------------------------------------ جاهزية الفصل ونقاطي النهارده
def class_ready(limit=200):
    """جاهزية كل طالب للامتحان — توزيع الفصل."""
    rows = roster_rows(limit=limit)
    out = []
    for r in rows:
        try:
            ready = readiness(r["uid"])
        except Exception:  # noqa: BLE001
            continue
        out.append({"uid": r["uid"], "name": r["name"], "score": ready["score"],
                    "acc": ready["acc"], "coverage": ready["coverage"],
                    "remaining": ready["remaining"]})
    out.sort(key=lambda r: r["score"])
    return out


def class_ready_text():
    rows = class_ready()
    head = "<b>جاهزية الفصل للامتحان</b>"
    if not rows:
        return head + "\n\nمفيش طلاب مسجلين."
    scores = [r["score"] for r in rows]
    avg = sum(scores) / float(len(scores))
    ready = [r for r in rows if r["score"] >= 70]
    risk = [r for r in rows if r["score"] < 40]
    lines = [head, ""]
    lines.append("متوسط الفصل: <b>%d%%</b> من %d طالب" % (int(round(avg)), len(rows)))
    lines.append("جاهزين (٧٠٪+): <b>%d</b> · في خطر (أقل من ٤٠٪): <b>%d</b>"
                 % (len(ready), len(risk)))
    lines.append("")
    lines.append("<b>أقل ٥ جاهزية:</b>")
    for r in rows[:5]:
        lines.append("• %s — <b>%d%%</b> (دقة %d%% · فاضل %d درس)"
                     % (esc(r["name"]), r["score"], r["acc"], r["remaining"]))
    if ready:
        lines.append("")
        lines.append("👏 أعلى واحد: %s — %d%%"
                     % (esc(rows[-1]["name"]), rows[-1]["score"]))
    lines.append("")
    lines.append("💡 ابعت تنبيه للمتعثرين: <code>/nudge</code>")
    return "\n".join(lines)


def my_xp_today(uid):
    """نقاطي النهارده + ترتيبي في الفصل النهارده."""
    uid = int(uid)
    rows = day_xp_rows(200)
    mine = 0
    pos = 0
    for i, (u, xp, _n) in enumerate(rows, 1):
        if int(u) == uid:
            mine = int(xp)
            pos = i
            break
    return {"xp": mine, "pos": pos, "total": len(rows)}


def my_xp_text(uid):
    d = my_xp_today(uid)
    lines = ["⚡ <b>نقاطي النهارده</b>", ""]
    if not d["xp"]:
        lines.append("لسه مفيش نقاط النهارده.")
        lines.append("")
        lines.append("أسرع طريقة: <code>/daily</code> — ٥ أسئلة وبتاخد نقاط.")
        return "\n".join(lines)
    lines.append("نقاطك: <b>%d</b>" % d["xp"])
    if d["pos"]:
        lines.append("ترتيبك النهارده: <b>%d</b> من %d" % (d["pos"], d["total"]))
        if d["pos"] == 1:
            lines.append("🥇 إنت الأول النهارده — حافظ عليه!")
        elif d["pos"] <= 3:
            lines.append("🔥 إنت في التوب ٣ — كمّل.")
        else:
            lines.append("💡 فرقك عن الأول صغير — درس واحد يغيّر الترتيب.")
    lines.append("")
    lines.append("ترتيب الفصل كامل: <code>/board</code>")
    return "\n".join(lines)


# ------------------------------------------------------------------ تركيزك يوم بيوم وهدف السلسلة
def focus_days(uid, days=7):
    """دقايق التركيز لكل يوم في آخر N يوم (بتوقيت القاهرة)."""
    uid = int(uid)
    days = max(1, int(days))
    per_day = {}
    for r in _all("SELECT minutes, started FROM px_focus WHERE user_id=? AND state='done'",
                  (uid,)):
        day = _local_day_of(str(r.get("started") or ""))
        if not day:
            continue
        try:
            per_day[day.isoformat()] = per_day.get(day.isoformat(), 0) + int(r.get("minutes") or 0)
        except (TypeError, ValueError):
            continue
    out = []
    for i in range(days - 1, -1, -1):
        day = (today() - dt.timedelta(days=i)).isoformat()
        out.append({"d": day, "min": per_day.get(day, 0)})
    return out


def focus_days_text(uid, days=7):
    rows = focus_days(uid, days)
    total = sum(r["min"] for r in rows)
    lines = ["⏱ <b>تركيزك يوم بيوم</b> — آخر %d يوم" % int(days), ""]
    if not total:
        lines.append("مفيش جلسات تركيز في الفترة دي.")
        lines.append("")
        lines.append("ابدأ ٢٥ دقيقة: <code>/focus</code>")
        return "\n".join(lines)
    peak = max(r["min"] for r in rows) or 1
    for r in rows:
        bars = int(round(10.0 * r["min"] / peak))
        lines.append("• %s %s <b>%d</b> دقيقة" % (r["d"][5:], "█" * bars or "—", r["min"]))
    active = len([r for r in rows if r["min"]])
    lines.append("")
    lines.append("الإجمالي: <b>%d</b> دقيقة في <b>%d</b> يوم" % (total, active))
    lines.append("💡 هدف تركيز يومي: <code>/fgoal 40</code>")
    return "\n".join(lines)


def streak_goal_key(uid):
    return "streakgoal:%d" % int(uid)


def get_streak_goal(uid):
    raw = str(meta_get(streak_goal_key(uid), "0") or "0")
    try:
        return max(0, int(raw))
    except (TypeError, ValueError):
        return 0


def set_streak_goal(uid, days):
    """هدف سلسلة أيام للطالب نفسه."""
    try:
        days = int(days)
    except (TypeError, ValueError):
        return False, "اكتب رقم: <code>/streakgoal 10</code>"
    if days < 3 or days > 365:
        return False, "الهدف من ٣ لـ ٣٦٥ يوم."
    meta_set(streak_goal_key(uid), days)
    return True, "🔥 هدف سلسلتك بقى <b>%d</b> يوم." % days


def streak_goal_text(uid):
    uid = int(uid)
    goal = get_streak_goal(uid)
    row = _one("SELECT streak, best_streak FROM students WHERE user_id=?", (uid,)) or {}
    cur = int(row.get("streak") or 0)
    best = int(row.get("best_streak") or 0)
    lines = ["🔥 <b>هدف السلسلة</b>", ""]
    if not goal:
        lines.append("لسه محددتش هدف.")
        lines.append("")
        lines.append("حدده: <code>/streakgoal 10</code>")
        if cur:
            lines.append("سلسلتك دلوقتي: <b>%d</b> يوم." % cur)
        return "\n".join(lines)
    pct = min(100, int(round(100.0 * cur / goal)))
    filled = int(round(10.0 * pct / 100))
    lines.append("%s <b>%d%%</b>" % ("█" * filled + "░" * (10 - filled), pct))
    lines.append("سلسلتك: <b>%d</b> من <b>%d</b> يوم." % (cur, goal))
    if cur >= goal:
        lines.append("")
        lines.append("🎉 وصلت هدفك! زوّده: <code>/streakgoal %d</code>" % (goal + 10))
    else:
        lines.append("فاضل <b>%d</b> يوم." % (goal - cur))
        lines.append("💡 أي نشاط في اليوم بيحسب — حتى تحدي اليوم.")
    if best:
        lines.append("")
        lines.append("🏆 أفضل سلسلة ليك: <b>%d</b> يوم" % best)
    return "\n".join(lines)


# ------------------------------------------------------------------ شهاداتي ودقة البطاقات لكل مستوى
def my_certs(uid, limit=12):
    """شهاداتي: النوع والتاريخ والكود."""
    uid = int(uid)
    rows = _all("SELECT kind, ref, code, created FROM px_certs WHERE user_id=? "
                "ORDER BY created DESC LIMIT ?", (uid, int(limit)))
    out = []
    for r in rows:
        kind = str(r["kind"] or "")
        label = {"level": "مستوى", "course": "كورس", "sprint": "سباق"}.get(kind, kind or "شهادة")
        ref = str(r["ref"] or "")
        if kind == "level" and ref.isdigit():
            try:
                ref = "%s — %s" % (ref, str(C.level(int(ref)).get("title") or ""))
            except Exception:  # noqa: BLE001
                pass
        out.append({"kind": kind, "label": label, "ref": ref,
                    "code": str(r["code"] or ""), "created": str(r["created"] or "")[:10]})
    return out


def my_certs_text(uid):
    rows = my_certs(uid)
    head = "🎓 <b>شهاداتي</b>"
    if not rows:
        return (head + "\n\nمفيش شهادات لسه.\n"
                "أول شهادة لما تخلص مستوى: <code>/certnext</code>")
    lines = [head, "عندك <b>%d</b> شهادة:" % len(rows), ""]
    for r in rows:
        lines.append("• %s %s <i>(%s)</i>" % (r["label"], esc(r["ref"]), r["created"]))
        if r["code"]:
            lines.append("   كود: <code>%s</code>" % esc(r["code"]))
    lines.append("")
    lines.append("الجاي: <code>/certnext</code>")
    return "\n".join(lines)


def srs_accuracy(uid):
    """دقة بطاقاتك لكل مستوى: مراجعات ناجحة مقابل تعثّرات."""
    uid = int(uid)
    rows = _all("SELECT level, COALESCE(SUM(reps),0) r, COALESCE(SUM(lapses),0) l, "
                "COUNT(*) n FROM px_srs WHERE user_id=? GROUP BY level", (uid,))
    out = []
    for r in rows:
        reps = int(r["r"] or 0)
        lap = int(r["l"] or 0)
        total = reps + lap
        out.append({"level": int(r["level"] or 0), "reps": reps, "lapses": lap,
                    "cards": int(r["n"] or 0),
                    "acc": (100.0 * reps / total) if total else None})
    out.sort(key=lambda r: (r["acc"] if r["acc"] is not None else 100.0, -r["cards"]))
    return out


def srs_acc_text(uid):
    rows = srs_accuracy(uid)
    head = "🃏 <b>دقة بطاقاتك لكل مستوى</b>"
    if not rows:
        return head + "\n\nلسه ما راجعتش بطاقات.\nجرّب: <code>/cards</code>"
    lines = [head, ""]
    total_reps = sum(r["reps"] for r in rows)
    total = sum(r["reps"] + r["lapses"] for r in rows)
    lines.append("إجمالي: <b>%d</b> مراجعة · صح <b>%d</b> (%d%%)"
                 % (total, total_reps, int(round(100.0 * total_reps / total)) if total else 0))
    lines.append("")
    for r in rows[:6]:
        acc = "—" if r["acc"] is None else "%d%%" % int(round(r["acc"]))
        lines.append("• مستوى %d — <b>%s</b> (%d صح · %d تعثّر · %d بطاقة)"
                     % (r["level"], acc, r["reps"], r["lapses"], r["cards"]))
    worst = [r for r in rows if r["acc"] is not None and r["acc"] < 60]
    if worst:
        lines.append("")
        lines.append("💡 أقل مستوى: %d — راجع درسه: <code>/levelready %d</code>"
                     % (worst[0]["level"], worst[0]["level"]))
    return "\n".join(lines)





# ------------------------------------------------------------------ دقة الفصل لكل مستوى وترتيب نقاط الأسبوع
def level_stats(limit=12):
    """دقة الفصل في كل مستوى: مين جاوب كام وسلامة الإجابات."""
    rows = _all(
        "SELECT level, COUNT(*) n, COALESCE(SUM(correct),0) c, COUNT(DISTINCT user_id) u "
        "FROM quiz_answers GROUP BY level ORDER BY level LIMIT ?", (int(limit),))
    out = []
    for r in rows:
        n = int(r["n"] or 0)
        c = int(r["c"] or 0)
        out.append({"level": int(r["level"] or 0), "answers": n, "correct": c,
                    "students": int(r["u"] or 0),
                    "acc": (100.0 * c / n) if n else None})
    return out


def level_stats_text(limit=12):
    rows = level_stats(limit)
    head = "<b>دقة الفصل لكل مستوى</b>"
    if not rows:
        return head + "\n\nمفيش إجابات مسجلة لسه."
    weak = sorted([r for r in rows if r["acc"] is not None], key=lambda r: r["acc"])[:3]
    lines = [head, ""]
    for r in rows:
        acc = "—" if r["acc"] is None else "%d%%" % int(round(r["acc"]))
        try:
            title = str(C.level(r["level"]).get("title") or "")
        except Exception:  # noqa: BLE001
            title = ""
        lines.append("• مستوى %d%s — <b>%s</b> (%d إجابة · %d طالب)"
                     % (r["level"], (" · " + esc(clip(title, 22))) if title else "",
                        acc, r["answers"], r["students"]))
    if weak:
        lines.append("")
        lines.append("⚠️ أضعف مستويات: " + "، ".join(
            "%d (%d%%)" % (r["level"], int(round(r["acc"]))) for r in weak))
        lines.append("💡 اشرحهم تاني: <code>/topmissed</code>")
    return "\n".join(lines)


def xp_board(limit=8):
    """ترتيب نقاط الأسبوع (XP) — الفصل كله."""
    d0, _d1 = day_bounds(today() - dt.timedelta(days=6))
    agg = {}
    for r in _all("SELECT user_id, data FROM px_events WHERE kind='xp' AND ts>=?", (d0,)):
        uid = int(r["user_id"])
        try:
            agg[uid] = agg.get(uid, 0) + int(str(r.get("data") or "").rsplit(":", 1)[-1])
        except ValueError:
            continue
    out = []
    for uid, xp in agg.items():
        row = _one("SELECT COALESCE(NULLIF(full_name,''), username, 'طالب') AS name "
                   "FROM students WHERE user_id=?", (uid,)) or {}
        out.append({"uid": uid, "name": str(row.get("name") or "طالب"), "xp": xp})
    out.sort(key=lambda r: (-r["xp"], r["uid"]))
    return out[:int(limit)]


def xp_board_text(uid=0):
    rows = xp_board()
    head = "⚡ <b>ترتيب نقاط الأسبوع</b>"
    if not rows:
        return head + "\n\nمفيش نقاط في آخر ٧ أيام — ابدأ: <code>/daily</code>"
    lines = [head, ""]
    for i, r in enumerate(rows, 1):
        mark = " ← إنت" if int(uid) and r["uid"] == int(uid) else ""
        lines.append("%d) %s — <b>%d</b> نقطة%s" % (i, esc(r["name"]), r["xp"], mark))
    lines.append("")
    lines.append("💡 النقاط من الدروس والتحديات: <code>/daily</code> + <code>/mock</code>")
    return "\n".join(lines)


# ------------------------------------------------------------------ رسالة لأهلك وأرشيف سؤال اليوم
def parent_note_text(uid, days=7):
    """رسالة قصيرة جاهزة يبعتها الطالب لأهله بملخص أسبوعه."""
    uid = int(uid)
    d0, _d1 = day_bounds(today() - dt.timedelta(days=max(1, int(days)) - 1))
    lessons = int((_one("SELECT COUNT(*) n FROM lesson_progress WHERE user_id=? AND seen_at>=?",
                        (uid, d0)) or {}).get("n") or 0)
    qn, ok = db.quiz_summary(uid, int((_one("SELECT COALESCE(MAX(level),1) l FROM quiz_answers "
                                              "WHERE user_id=?", (uid,)) or {}).get("l") or 1))
    xp = 0
    for row in _all("SELECT data FROM px_events WHERE user_id=? AND kind='xp' AND ts>=?",
                    (uid, d0)):
        try:
            xp += int(str(row.get("data") or "").rsplit(":", 1)[-1])
        except ValueError:
            continue
    row = _one("SELECT streak FROM students WHERE user_id=?", (uid,)) or {}
    streak = int(row.get("streak") or 0)
    name = str((_one("SELECT COALESCE(NULLIF(full_name,''), username, '') nm FROM students "
                     "WHERE user_id=?", (uid,)) or {}).get("nm") or "")
    left = days_left(uid)
    lines = ["<b>رسالة لأهلك</b>", ""]
    lines.append("انسخ الرسالة دي وابعتها:")
    lines.append("")
    body = ["أهلاً، ده ملخص أسبوعي في كوريو:"]
    if name:
        body.append("أنا %s." % name)
    body.append("خلصت %d درس الأسبوع ده، وجمعت %d نقطة." % (lessons, xp))
    if qn:
        body.append("دقتي في الأسئلة %d%% (%d من %d)." % (int(round(100.0 * ok / qn)), ok, qn))
    if streak:
        body.append("سلسلتي %d يوم ورا بعض." % streak)
    if left is not None and left >= 0:
        body.append("فاضل %d يوم على امتحاني، وبذاكر كل يوم." % left)
    body.append("لو حابب تشوف تقدمي بالتفصيل: /mystats")
    lines.append("<code>%s</code>" % esc("\n".join(body)))
    lines.append("")
    lines.append("💡 أرقامك بالتفصيل: <code>/mystats</code>")
    return "\n".join(lines)


def qotd_archive(uid, days=7):
    """آخر أيام سؤال اليوم: السؤال، الإجابة الصح، وإجابتك."""
    uid = int(uid)
    out = []
    for i in range(max(1, int(days))):
        day = today() - dt.timedelta(days=i)
        lv, qi, q = qotd_pick(day.isoformat())
        if not q:
            continue
        mine = qotd_answer_of(uid, day.isoformat())
        correct = int(q.get("answer", -1) or 0)
        opts = q.get("options") or []
        out.append({"day": day.isoformat(), "q": str(q.get("q") or ""),
                    "answer": correct,
                    "answer_text": str(opts[correct]) if 0 <= correct < len(opts) else "",
                    "mine": int(mine["opt"]) if mine else None,
                    "ok": (int(mine["opt"]) == correct) if mine else None})
    return out


def qotd_archive_text(uid, days=7):
    rows = qotd_archive(uid, days)
    head = "<b>أرشيف سؤال اليوم</b> — آخر %d يوم" % int(days)
    if not rows:
        return head + "\n\nمفيش أسئلة مسجلة."
    answered = [r for r in rows if r["mine"] is not None]
    right = [r for r in answered if r["ok"]]
    lines = [head, "", "جاوبت <b>%d</b> من <b>%d</b> · صح <b>%d</b>"
             % (len(answered), len(rows), len(right)), ""]
    for r in rows[:7]:
        mark = "—" if r["mine"] is None else ("✅" if r["ok"] else "❌")
        lines.append("%s <b>%s</b> — %s" % (mark, r["day"][5:], esc(clip(r["q"], 50))))
        lines.append("   الصح: %s" % esc(clip(r["answer_text"], 40)))
    lines.append("")
    lines.append("مراجعة إمبارح بالتفصيل: <code>/qotdreview</code>")
    return "\n".join(lines)


# ------------------------------------------------------------------ أبطال التحديات ومراجعة البطاقات يوميًا
def duel_top(limit=8):
    """ترتيب الفصل في التحديات: عدد الانتصارات من التحديات المكتملة."""
    rows = _all("SELECT host, guest, host_score, guest_score FROM px_duel "
                "WHERE state='done' AND guest>0")
    wins, played = {}, {}
    for r in rows:
        h, g = int(r["host"]), int(r["guest"])
        hs, gs = int(r["host_score"] or 0), int(r["guest_score"] or 0)
        for uid in (h, g):
            played[uid] = played.get(uid, 0) + 1
        if hs == gs:
            continue
        wins[h if hs > gs else g] = wins.get(h if hs > gs else g, 0) + 1
    out = []
    for uid, n in wins.items():
        row = _one("SELECT COALESCE(NULLIF(full_name,''), username, 'طالب') AS name "
                   "FROM students WHERE user_id=?", (uid,)) or {}
        out.append({"uid": uid, "name": str(row.get("name") or "طالب"),
                    "wins": n, "played": played.get(uid, 0)})
    out.sort(key=lambda r: (-r["wins"], -r["played"], r["uid"]))
    return out[:int(limit)]


def duel_top_text(uid=0):
    rows = duel_top()
    head = "⚔️ <b>أبطال التحديات</b>"
    if not rows:
        return (head + "\n\nمفيش تحديات مكتملة لسه.\n"
                "ابدأ واحد: <code>/duel</code> وابعت الكود لصاحبك.")
    lines = [head, ""]
    for i, r in enumerate(rows, 1):
        mark = " ← إنت" if int(uid) and r["uid"] == int(uid) else ""
        pct = int(round(100.0 * r["wins"] / r["played"])) if r["played"] else 0
        lines.append("%d) %s — <b>%d</b> فوز من %d (%d%%)%s"
                     % (i, esc(r["name"]), r["wins"], r["played"], pct, mark))
    return "\n".join(lines)


def srs_days(uid, days=7):
    """بطاقات المراجعة اللي حللتها كل يوم."""
    uid = int(uid)
    d0, _d1 = day_bounds(today() - dt.timedelta(days=max(1, int(days)) - 1))
    counts = {}
    for r in _all("SELECT ts, kind FROM px_events WHERE user_id=? AND ts>=? "
                  "AND kind IN ('srs_answer','srs_grade')", (uid, d0)):
        day = _local_day_of(str(r.get("ts") or ""))
        if day:
            counts[day.isoformat()] = counts.get(day.isoformat(), 0) + 1
    out = []
    for i in range(max(1, int(days)) - 1, -1, -1):
        day = (today() - dt.timedelta(days=i)).isoformat()
        out.append({"d": day, "n": counts.get(day, 0)})
    return out


def srs_days_text(uid, days=7):
    rows = srs_days(uid, days)
    total = sum(r["n"] for r in rows)
    lines = ["🃏 <b>مراجعة البطاقات يوم بيوم</b> — آخر %d يوم" % int(days), ""]
    if not total:
        lines.append("مفيش مراجعة بطاقات في الفترة دي.")
        lines.append("")
        lines.append("ابدأ: <code>/cards</code>")
        return "\n".join(lines)
    peak = max(r["n"] for r in rows) or 1
    for r in rows:
        bars = int(round(10.0 * r["n"] / peak))
        lines.append("• %s %s <b>%d</b>" % (r["d"][5:], "█" * bars or "—", r["n"]))
    active = len([r for r in rows if r["n"]])
    lines.append("")
    lines.append("الإجمالي: <b>%d</b> مراجعة في <b>%d</b> يوم" % (total, active))
    return "\n".join(lines)


# ------------------------------------------------------------------ أيام فوّتت فيها سؤال اليوم
def qotd_missed(uid, days=14):
    """الأيام اللي فوّتت فيها سؤال اليوم (من غير ما تجاوب)."""
    uid = int(uid)
    start = today() - dt.timedelta(days=max(1, int(days)) - 1)
    answered = set()
    for r in _all("SELECT day FROM px_qotd WHERE user_id=? AND day>=?",
                  (uid, start.isoformat())):
        answered.add(str(r["day"] or "")[:10])
    out = []
    for i in range(int(days)):
        day = start + dt.timedelta(days=i)
        if day.isoformat() not in answered:
            out.append(day.isoformat())
    return out


def qotd_missed_text(uid, days=14):
    uid = int(uid)
    missed = qotd_missed(uid, days)
    total = max(1, int(days))
    answered = total - len(missed)
    head = "<b>سؤال اليوم — الأيام اللي فوّتتها</b>"
    lines = [head, ""]
    lines.append("جاوبت <b>%d</b> من <b>%d</b> يوم (%d%%)"
                 % (answered, total, int(round(100.0 * answered / total))))
    if not missed:
        lines.append("")
        lines.append("مفيش يوم فوّتته 🎉 كمّل كده.")
        return "\n".join(lines)
    lines.append("")
    lines.append("<b>فوّتت %d يوم:</b> %s" % (len(missed), "، ".join(missed[-8:])))
    lines.append("")
    if len(missed) >= 3:
        lines.append("💡 سؤال واحد في اليوم بياخد دقيقة. جرّب تنبيه: <code>/quiet</code> "
                     "تظبط ساعات الهدوء وتفتكر تجاوب.")
    else:
        lines.append("💡 فاضل شوية تكمّل الأسبوع كله: <code>/qotd</code>")
    return "\n".join(lines)


# ------------------------------------------------------------------ تحدي مستني ردك وسلاسل في خطر
def my_duels(uid):
    """التحديات المفتوحة: اللي مستنية ردك، واللي مستنية صاحبك."""
    uid = int(uid)
    rows = _all("SELECT * FROM px_duel WHERE (host=? OR guest=?) "
                "AND state IN ('waiting','live') ORDER BY created DESC LIMIT 10",
                (uid, uid))
    mine, theirs = [], []
    for r in rows:
        side = _duel_side(r, uid)
        info = {"code": str(r["code"]), "side": side, "state": str(r["state"]),
                "host": int(r["host"]), "guest": int(r["guest"] or 0)}
        if info["state"] == "live" and side == "guest":
            mine.append(info)
        elif info["state"] == "live":
            theirs.append(info)
        else:
            theirs.append(info)
    return mine, theirs


def duels_text(uid):
    mine, theirs = my_duels(uid)
    head = "⚔️ <b>تحدياتك المفتوحة</b>"
    if not mine and not theirs:
        return (head + "\n\nمفيش تحديات مفتوحة.\n"
                "اعمل واحد: <code>/duel</code> وابعت الكود لصاحبك.")
    lines = [head]
    if mine:
        lines.append("")
        lines.append("<b>مستنية ردك (%d):</b>" % len(mine))
        for d in mine[:5]:
            lines.append("• <code>%s</code> — جاوب: <code>/duel %s</code>" % (d["code"], d["code"]))
    if theirs:
        lines.append("")
        lines.append("<b>مستنية صاحبك (%d):</b>" % len(theirs))
        for d in theirs[:5]:
            lines.append("• <code>%s</code> — ابعت الكود لصاحبك" % d["code"])
    return "\n".join(lines)


def streak_warn(days=1):
    """طلاب آخر نشاطهم إمبارح — سلسلتهم في خطر النهارده."""
    yday = (today() - dt.timedelta(days=int(days))).isoformat()
    rows = _all(
        "SELECT s.user_id, COALESCE(NULLIF(s.full_name,''), s.username, 'طالب') AS name, "
        "s.last_active, s.streak FROM students s "
        "WHERE substr(COALESCE(s.last_active,''), 1, 10) = ? "
        "ORDER BY s.streak DESC, s.user_id", (yday,))
    return [{"uid": int(r["user_id"]), "name": str(r["name"] or "طالب"),
             "last": str(r["last_active"] or "")[:10],
             "streak": int(r["streak"] or 0)} for r in rows]


def streak_warn_text():
    rows = streak_warn()
    head = "<b>سلاسل في خطر</b>"
    if not rows:
        return head + "\n\nمفيش حد نشاطه كان إمبارح بس — مفيش سلاسل في الخطر ✅"
    lines = [head, "نشاطهم كان إمبارح ولسه ما دخلوش النهارده:", ""]
    for r in rows[:10]:
        tail = (" · سلسلة %d يوم" % r["streak"]) if r["streak"] else ""
        lines.append("• %s%s" % (esc(r["name"]), tail))
    lines.append("")
    lines.append("💡 ابعتلهم تنبيه: <code>/nudge</code>")
    return "\n".join(lines)


# ------------------------------------------------------------------ فاضل كام للترتيب الأعلى وترتيب سؤال اليوم
def xp_need(uid):
    """كام نقطة فاضلة للترتيب الأعلى (بطولة الأسبوع)."""
    uid = int(uid)
    try:
        points = int(league_points(uid) or 0)
    except Exception:  # noqa: BLE001
        points = 0
    name, nxt = league_tier(points)
    return {"points": points, "tier": name, "next": nxt,
            "left": (max(0, int(nxt) - points) if nxt else None)}


def xp_need_text(uid):
    d = xp_need(uid)
    lines = ["🏅 <b>ترتيبك في البطولة</b>", ""]
    lines.append("نقاطك: <b>%d</b> · ترتيبك: <b>%s</b>" % (d["points"], esc(str(d["tier"]))))
    lines.append("")
    if d["next"] is None:
        lines.append("إنت في أعلى ترتيب 🎉 حافظ على الصدارة.")
    else:
        lines.append("فاضل <b>%d</b> نقطة للترتيب اللي بعده." % d["left"])
        lessons = max(1, -(-int(d["left"]) // 10))
        lines.append("يعني حوالي <b>%d</b> درس (١٠ نقاط للدرس) أو تحدي يوم كامل." % lessons)
        lines.append("")
        lines.append("أسرع طريقة: <code>/daily</code> + <code>/mock</code>")
    return "\n".join(lines)


def qotd_top(limit=8):
    """ترتيب الفصل في سؤال اليوم: مين جاوب أكتر أيام."""
    rows = _all(
        "SELECT q.user_id, COALESCE(NULLIF(s.full_name,''), s.username, 'طالب') AS name, "
        "COUNT(*) n, COALESCE(SUM(q.correct),0) ok FROM px_qotd q "
        "LEFT JOIN students s ON s.user_id=q.user_id "
        "GROUP BY q.user_id ORDER BY COUNT(*) DESC, SUM(q.correct) DESC LIMIT ?",
        (int(limit),))
    out = []
    for r in rows:
        n = int(r["n"] or 0)
        ok = int(r["ok"] or 0)
        out.append({"uid": int(r["user_id"]), "name": str(r["name"] or "طالب"),
                    "days": n, "right": ok,
                    "pct": int(round(100.0 * ok / n)) if n else 0})
    return out


def qotd_top_text(uid=0):
    rows = qotd_top()
    head = "<b>ترتيب سؤال اليوم</b>"
    if not rows:
        return head + "\n\nمحدش جاوب سؤال اليوم لسه — ابدأ: <code>/qotd</code>"
    lines = [head, ""]
    for i, r in enumerate(rows, 1):
        mark = " ← إنت" if int(uid) and r["uid"] == int(uid) else ""
        lines.append("%d) %s — <b>%d</b> يوم · دقة %d%%%s"
                     % (i, esc(r["name"]), r["days"], r["pct"], mark))
    return "\n".join(lines)


# ------------------------------------------------------------------ مراجعة سؤال إمبارح وأقرب شهادة
def qotd_review(uid, day=None):
    """سؤال إمبارح: إجابته الصح وليه، وإجابتك إنت."""
    uid = int(uid)
    day = day or (today() - dt.timedelta(days=1))
    lv, qi, q = qotd_pick(day.isoformat() if hasattr(day, "isoformat") else str(day))
    if not q:
        return None
    row = qotd_answer_of(uid, day.isoformat() if hasattr(day, "isoformat") else str(day))
    mine = int(row["opt"]) if row else None
    correct = int(q.get("answer", -1) or 0)
    return {"day": day.isoformat() if hasattr(day, "isoformat") else str(day),
            "level": lv, "q": str(q.get("q") or ""),
            "options": q.get("options") or [], "answer": correct,
            "why": str(q.get("why") or ""), "mine": mine,
            "correct_flag": (mine == correct) if mine is not None else None}


def qotd_review_text(uid):
    d = qotd_review(uid)
    head = "<b>مراجعة سؤال إمبارح</b>"
    if not d:
        return head + "\n\nمفيش سؤال مسجل لإمبارح."
    lines = [head, "<i>%s</i>" % esc(clip(d["q"], 90)), ""]
    opts = d["options"]
    letters = ["أ", "ب", "ج", "د", "هـ"]
    if 0 <= d["answer"] < len(opts):
        lines.append("✅ الإجابة الصح: <b>%s) %s</b>"
                     % (letters[d["answer"]], esc(clip(str(opts[d["answer"]]), 60))))
    if d["mine"] is None:
        lines.append("⚪ إنت ما جاوبتش السؤال ده.")
    elif d["correct_flag"]:
        lines.append("🎉 إجابتك كانت صح — ثبّتها.")
    else:
        mine_txt = ("%s) %s" % (letters[d["mine"]], esc(clip(str(opts[d["mine"]]), 60)))
                    if 0 <= d["mine"] < len(opts) else "—")
        lines.append("❌ إجابتك كانت: %s" % mine_txt)
    if d["why"]:
        lines.append("")
        lines.append("💡 <b>ليه:</b> %s" % esc(clip(d["why"], 220)))
    lines.append("")
    lines.append("سؤال النهارده: <code>/qotd</code>")
    return "\n".join(lines)


def cert_next(uid, limit=3):
    """أقرب المستويات للشهادة — الأعلى جاهزية الأول."""
    rows = []
    try:
        levels = [int(lv["n"]) for lv in C.index()["levels"]]
    except Exception:  # noqa: BLE001
        levels = []
    for n in levels:
        r = level_ready(uid, n)
        if not r:
            continue
        left_lessons = max(0, r["lessons"] - r["seen"])
        rows.append({"level": n, "title": r["title"], "score": r["score"],
                     "left_lessons": left_lessons, "misses": r["misses"],
                     "acc": r["acc"]})
    rows.sort(key=lambda r: -r["score"])
    return rows[:int(limit)]


def cert_next_text(uid):
    rows = cert_next(uid)
    head = "<b>أقرب شهادة ليك</b>"
    if not rows:
        return head + "\n\nمفيش مستويات متاحة."
    lines = [head, ""]
    for r in rows:
        gap = []
        if r["left_lessons"]:
            gap.append("%d درس" % r["left_lessons"])
        if r["misses"]:
            gap.append("%d خطأ" % r["misses"])
        if r["acc"] is not None and r["acc"] < 0.85:
            gap.append("دقة %d%%" % int(round(100 * r["acc"])))
        tail = (" · فاضل " + "، ".join(gap)) if gap else " · جاهز ✅"
        lines.append("• مستوى %d — %s: <b>%d%%</b>%s"
                     % (r["level"], esc(clip(r["title"], 26)), r["score"], tail))
    top = rows[0]
    lines.append("")
    if top["score"] >= 85:
        lines.append("خد شهادتك دلوقتي: <code>/cert</code>")
    else:
        lines.append("أقرب واحد: <code>/levelready %d</code>" % top["level"])
    return "\n".join(lines)


# ------------------------------------------------------------------ لوحة الواجبات وسلسلة المحاكاة
def assign_board(active_only=True):
    """كل واجب وحالته: كام طالب خلّص، كام لسه، وفاضل كام يوم."""
    rows = list_assignments(active_only=active_only)
    t = today()
    students = [int(r["user_id"]) for r in _all("SELECT user_id FROM students")]
    out = []
    for a in rows:
        total = assignment_lessons(a)
        finished = 0
        for uid in students:
            try:
                done, _tot = assignment_progress(uid, a)
            except Exception:  # noqa: BLE001
                done = 0
            if total and done >= total:
                finished += 1
        due = str(a.get("due") or "")
        left = None
        if due:
            try:
                left = (dt.date.fromisoformat(due) - t).days
            except (TypeError, ValueError):
                left = None
        out.append({"id": a.get("id"), "level": a.get("level"),
                    "from": a.get("from_lesson"), "to": a.get("to_lesson"),
                    "lessons": total, "due": due, "left": left,
                    "students": len(students), "finished": finished,
                    "pending": max(0, len(students) - finished)})
    return out


def assign_board_text():
    rows = assign_board()
    head = "<b>لوحة الواجبات</b>"
    if not rows:
        return head + "\n\nمفيش واجبات مفتوحة. اعمل واحد: <code>/assign 3 1-5 2026-12-31</code>"
    lines = [head, ""]
    for a in rows[:6]:
        when = "من غير موعد" if not a["due"] else (
            "فاضل %d يوم" % a["left"] if a["left"] is not None and a["left"] >= 0
            else "الموعد عدّى")
        lines.append("<b>واجب #%s</b> — مستوى %s (دروس %s-%s) · %s"
                     % (a["id"], a["level"], a["from"], a["to"], when))
        if a["students"]:
            pct = int(round(100.0 * a["finished"] / a["students"]))
            lines.append("  خلّص: %d من %d (%d%%) · لسه: %d"
                         % (a["finished"], a["students"], pct, a["pending"]))
        else:
            lines.append("  لسه محدش بدأ")
    lines.append("")
    lines.append("التفاصيل: <code>/assigns</code>")
    return "\n".join(lines)


def mock_streak(uid):
    """سلسلة أيام فيها محاكاة كاملة (نفس فكرة سلسلة النشاط بس للمحاكاة)."""
    uid = int(uid)
    rows = _all("SELECT started FROM px_mock WHERE user_id=? AND state='done' "
                "ORDER BY id DESC LIMIT 200", (uid,))
    days = set()
    for r in rows:
        day = _local_day_of(str(r.get("started") or ""))
        if day:
            days.add(day)
    if not days:
        return {"streak": 0, "best": 0, "days": 0, "today": False}
    today_d = today()
    cur = 0
    probe = today_d
    if probe not in days:
        probe = today_d - dt.timedelta(days=1)
    while probe in days:
        cur += 1
        probe = probe - dt.timedelta(days=1)
    best = run = 0
    prev = None
    for d in sorted(days):
        if prev is not None and (d - prev).days == 1:
            run += 1
        else:
            run = 1
        best = max(best, run)
        prev = d
    return {"streak": cur, "best": max(best, cur), "days": len(days),
            "today": today_d in days}


def mock_streak_text(uid):
    s = mock_streak(uid)
    head = "<b>سلسلة المحاكاة</b>"
    if not s["days"]:
        return head + "\n\nلسه ما خلصتش محاكاة. ابدأ: <code>/mock</code>"
    lines = [head, ""]
    lines.append("🔥 <b>%d</b> يوم ورا بعض بمحاكاة كاملة" % s["streak"])
    lines.append("🏆 أطول سلسلة: <b>%d</b> يوم" % s["best"])
    lines.append("📅 إجمالي الأيام: <b>%d</b>" % s["days"])
    lines.append("")
    if s["today"]:
        lines.append("✅ عملت محاكاة النهارده — تمام.")
    else:
        lines.append("⚠️ النهارده لسه — محاكاة واحدة بتحافظ على السلسلة: <code>/mock</code>")
    return "\n".join(lines)


# ------------------------------------------------------------------ تحدي الأسبوع وشهادات الفصل
def daily_week(uid, days=7):
    """حالة تحدي اليوم في آخر N يوم: كام سؤال وكم صح."""
    uid = int(uid)
    rows = _all("SELECT day, picked, answers FROM px_daily WHERE user_id=? "
                "ORDER BY day DESC LIMIT ?", (uid, max(1, int(days))))
    out = []
    for r in rows:
        try:
            picked = json.loads(r["picked"] or "[]")
            answers = json.loads(r["answers"] or "[]")
        except (ValueError, TypeError):
            picked, answers = [], []
        total = len(picked)
        done = len(answers) >= total and total > 0
        ok = sum(1 for a in answers if a == 1)
        out.append({"day": str(r["day"] or ""), "total": total,
                    "answered": len(answers), "ok": ok, "done": done})
    return out


def daily_week_text(uid, days=7):
    rows = daily_week(uid, days)
    head = "<b>تحدي اليوم — آخر %d يوم</b>" % int(days)
    if not rows:
        return head + "\n\nلسه ما بدأتش تحدي يوم. ابدأ: <code>/daily</code>"
    done = [r for r in rows if r["done"]]
    perfect = [r for r in done if r["total"] and r["ok"] >= r["total"]]
    lines = [head, ""]
    lines.append("خلّصت التحدي <b>%d</b> من <b>%d</b> يوم" % (len(done), len(rows)))
    if done:
        lines.append("منهم <b>%d</b> يوم كامل الدرجة (%d%%)"
                     % (len(perfect), int(round(100.0 * len(perfect) / len(done)))))
    lines.append("")
    for r in rows[:7]:
        if not r["total"]:
            mark = "—"
        elif r["done"]:
            mark = "✅ %d/%d" % (r["ok"], r["total"])
        else:
            mark = "⏳ %d/%d" % (r["answered"], r["total"])
        lines.append("• %s — %s" % (r["day"], mark))
    if not any(r["done"] for r in rows):
        lines.append("")
        lines.append("💡 تحدي اليوم ٥ أسئلة بس — ياخد ٣ دقايق: <code>/daily</code>")
    return "\n".join(lines)


def cert_board(limit=12):
    """شهادات الفصل: مين خد كام شهادة وإيه آخر واحدة."""
    rows = _all(
        "SELECT c.user_id, COALESCE(NULLIF(s.full_name,''), s.username, 'طالب') AS name, "
        "COUNT(*) n, MAX(c.created) last FROM px_certs c "
        "LEFT JOIN students s ON s.user_id=c.user_id "
        "GROUP BY c.user_id ORDER BY n DESC, last DESC LIMIT ?", (int(limit),))
    total = int(_scalar("SELECT COUNT(*) FROM px_certs") or 0)
    out = []
    for r in rows:
        out.append({"uid": int(r["user_id"]), "name": str(r["name"] or "طالب"),
                    "n": int(r["n"] or 0), "last": str(r["last"] or "")[:10]})
    return out, total


def cert_board_text():
    rows, total = cert_board()
    head = "<b>شهادات الفصل</b>"
    if not rows:
        return head + "\n\nمفيش شهادات لسه — أول مستوى كامل بياخد شهادة: <code>/cert</code>"
    lines = [head, "إجمالي الشهادات: <b>%d</b> · طلاب عندهم شهادات: <b>%d</b>"
             % (total, len(rows)), ""]
    for i, r in enumerate(rows, 1):
        lines.append("%d) %s — <b>%d</b> شهادة <i>(آخرها %s)</i>"
                     % (i, esc(r["name"]), r["n"], r["last"]))
    return "\n".join(lines)


# ------------------------------------------------------------------ أسبوع الطلاب وسلسلة الفصل
def student_week(days=7):
    """نشاط كل طالب في آخر N يوم: دروس، أسئلة، دقة، XP، آخر ظهور."""
    days = max(1, int(days))
    d0, _d1 = day_bounds(today() - dt.timedelta(days=days - 1))
    rows = _all(
        "SELECT s.user_id, COALESCE(NULLIF(s.full_name,''), s.username, 'طالب') AS name, "
        "s.last_active, "
        "(SELECT COUNT(*) FROM lesson_progress p WHERE p.user_id=s.user_id AND p.seen_at>=?) AS lessons, "
        "(SELECT COUNT(*) FROM quiz_answers q WHERE q.user_id=s.user_id) AS answers, "
        "(SELECT COALESCE(SUM(q.correct),0) FROM quiz_answers q WHERE q.user_id=s.user_id) AS correct "
        "FROM students s ORDER BY lessons DESC, s.user_id", (d0,))
    xp = {}
    for r in _all("SELECT user_id, data FROM px_events WHERE kind='xp' AND ts>=?", (d0,)):
        uid = int(r["user_id"])
        try:
            xp[uid] = xp.get(uid, 0) + int(str(r.get("data") or "").rsplit(":", 1)[-1])
        except ValueError:
            continue
    out = []
    for r in rows:
        uid = int(r["user_id"])
        a = int(r["answers"] or 0)
        c = int(r["correct"] or 0)
        out.append({"uid": uid, "name": str(r["name"] or "طالب"),
                    "lessons": int(r["lessons"] or 0), "xp": xp.get(uid, 0),
                    "acc": (100.0 * c / a) if a else None,
                    "last": str(r["last_active"] or "")[:10]})
    return out


def student_week_text(days=7):
    rows = student_week(days)
    head = "<b>أسبوع الطلاب</b> — آخر %d يوم" % int(days)
    if not rows:
        return head + "\n\nمفيش طلاب مسجلين."
    active = [r for r in rows if r["lessons"] or r["xp"]]
    idle = [r for r in rows if not (r["lessons"] or r["xp"])]
    lines = [head, "", "نشطوا: <b>%d</b> من <b>%d</b>" % (len(active), len(rows))]
    if active:
        lines.append("")
        for r in active[:10]:
            bits = ["%d درس" % r["lessons"]]
            if r["xp"]:
                bits.append("%d XP" % r["xp"])
            if r["acc"] is not None:
                bits.append("دقة %d%%" % int(round(r["acc"])))
            lines.append("• %s — %s" % (esc(r["name"]), " · ".join(bits)))
    if idle:
        lines.append("")
        names = "، ".join(esc(r["name"]) for r in idle[:8])
        extra = "" if len(idle) <= 8 else " و%d غيرهم" % (len(idle) - 8)
        lines.append("<b>ما اشتغلوش خالص (%d):</b> %s%s" % (len(idle), names, extra))
    return "\n".join(lines)


def class_streak():
    """سلسلة أيام الفصل: كل يوم فيه نشاط لأي طالب."""
    rows = _all("SELECT DISTINCT ts FROM px_events ORDER BY ts DESC LIMIT 4000")
    days = set()
    tz = now().tzinfo or dt.timezone.utc
    for r in rows:
        day = _local_day_of(str(r.get("ts") or ""))
        if day:
            days.add(day)
    if not days:
        return {"streak": 0, "best": 0, "days": 0, "today": False}
    today_d = today()
    cur = 0
    probe = today_d
    if probe not in days:
        probe = today_d - dt.timedelta(days=1)
    while probe in days:
        cur += 1
        probe = probe - dt.timedelta(days=1)
    best = run = 0
    prev = None
    for d in sorted(days):
        if prev is not None and (d - prev).days == 1:
            run += 1
        else:
            run = 1
        best = max(best, run)
        prev = d
    return {"streak": cur, "best": max(best, cur), "days": len(days),
            "today": today_d in days}


def class_streak_text():
    s = class_streak()
    head = "<b>سلسلة الفصل</b>"
    if not s["days"]:
        return head + "\n\nمفيش نشاط مسجل لسه — أول واحد يذاكر يبدأ السلسلة!"
    lines = [head, ""]
    lines.append("🔥 الفصل نشط <b>%d</b> يوم ورا بعض" % s["streak"])
    lines.append("🏆 أطول سلسلة: <b>%d</b> يوم" % s["best"])
    lines.append("📅 إجمالي الأيام النشطة: <b>%d</b>" % s["days"])
    lines.append("")
    if s["today"]:
        lines.append("✅ النهارده فيه نشاط — السلسلة شغالة.")
    else:
        lines.append("⚠️ النهارده لسه مفيش نشاط — أول درس بيحافظ على السلسلة: <code>/daily</code>")
    return "\n".join(lines)


# ------------------------------------------------------------------ أسئلة الفصل الصعبة وجاهزية المستوى
def top_missed_questions(limit=6):
    """أكتر أسئلة الفصل اللي الطلاب بيغلطوا فيها (مش مستوى كامل — السؤال نفسه)."""
    rows = _all(
        "SELECT level, qidx, COUNT(*) n, COUNT(DISTINCT user_id) u, SUM(hits) h "
        "FROM mistakes WHERE mastered=0 GROUP BY level, qidx "
        "ORDER BY COUNT(DISTINCT user_id) DESC, SUM(hits) DESC LIMIT ?", (int(limit),))
    out = []
    for r in rows:
        lv = int(r["level"] or 0)
        qi = int(r["qidx"] or 0)
        q = q_of(lv, qi)
        out.append({"level": lv, "qidx": qi, "students": int(r["u"] or 0),
                    "hits": int(r["h"] or 0),
                    "q": str((q or {}).get("q") or ""),
                    "why": str((q or {}).get("why") or "")})
    return out


def top_missed_text(limit=6):
    rows = top_missed_questions(limit)
    head = "<b>أصعب أسئلة الفصل</b>"
    if not rows:
        return head + "\n\nمفيش أخطاء مفتوحة عند الطلاب ✅"
    lines = [head, "أكتر أسئلة بيغلطوا فيها (لسه مفتوحة):", ""]
    for i, r in enumerate(rows, 1):
        lines.append("%d) مستوى %d — %s" % (i, r["level"], esc(clip(r["q"], 60))))
        lines.append("   %d طالب · %d غلطة" % (r["students"], r["hits"]))
        if r["why"]:
            lines.append("   <i>%s</i>" % esc(clip(r["why"], 90)))
    lines.append("")
    lines.append("💡 اشرح أول سؤال في الحصة، وبعدها شوف: <code>/confusion</code>")
    return "\n".join(lines)


def level_ready(uid, level):
    """جاهزية شهادة مستوى: دروس مفتوحة + دقة الأسئلة + أخطاء مفتوحة."""
    uid = int(uid)
    try:
        data = C.level(int(level))
    except Exception:  # noqa: BLE001
        return None
    n = int(level)
    lessons = len(data.get("lessons") or [])
    seen = 0
    for r in _all("SELECT DISTINCT lesson FROM lesson_progress WHERE user_id=? AND level=?",
                  (uid, n)):
        seen += 1
    try:
        qn, ok = db.quiz_summary(uid, n)
    except Exception:  # noqa: BLE001
        qn, ok = 0, 0
    acc = (float(ok) / qn) if qn else None
    misses = 0
    for lv, cnt in mistakes_by_level(uid):
        if lv == n:
            misses = cnt
            break
    parts = []
    if lessons:
        parts.append(min(1.0, seen / float(lessons)))
    if acc is not None:
        parts.append(min(1.0, acc / 0.85))
    parts.append(1.0 if misses == 0 else max(0.0, 1.0 - 0.25 * misses))
    score = int(round(100.0 * (sum(parts) / len(parts)) if parts else 0))
    return {"level": n, "title": str(data.get("title") or ""), "lessons": lessons,
            "seen": seen, "answers": qn, "correct": ok, "acc": acc, "misses": misses,
            "score": score}


def level_ready_text(uid, level=None):
    try:
        levels = [int(lv["n"]) for lv in C.index()["levels"]]
    except Exception:  # noqa: BLE001
        levels = []
    if level is None:
        rows = []
        for n in levels:
            r = level_ready(uid, n)
            if r:
                rows.append(r)
        if not rows:
            return "مفيش مستويات جاهزة."
        rows.sort(key=lambda r: -r["score"])
        lines = ["<b>جاهزيتك للمستويات</b>", ""]
        for r in rows[:6]:
            lines.append("• مستوى %d — %s · <b>%d%%</b>"
                         % (r["level"], esc(clip(r["title"], 30)), r["score"]))
        lines.append("")
        lines.append("التفاصيل: <code>/levelready %d</code>" % rows[0]["level"])
        return "\n".join(lines)
    r = level_ready(uid, level)
    if not r:
        return "المستوى %s مش موجود." % esc(str(level))
    lines = ["<b>مستوى %d — %s</b>" % (r["level"], esc(r["title"])), ""]
    lines.append("%s <b>%d%%</b> جاهز للشهادة" % (bar(r["score"] / 100.0), r["score"]))
    lines.append("")
    lines.append("📖 دروس: %d من %d" % (r["seen"], r["lessons"]))
    try:
        _exrows = level_ex_rows(uid, r["level"])
        _exdone = sum(x["done"] for x in _exrows)
        _extotal = sum(x["total"] for x in _exrows)
    except Exception:  # noqa: BLE001
        _exdone = _extotal = 0
    if _extotal:
        lines.append("🧩 تمارين: %d من %d%s" % (
            _exdone, _extotal,
            "" if _exdone >= _extotal else " — <code>/exprogress %d</code>" % r["level"]))
    if r["acc"] is not None:
        lines.append("🎯 دقة الأسئلة: %d%% (%d من %d)" % (
            int(round(100 * r["acc"])), r["correct"], r["answers"]))
    else:
        lines.append("🎯 دقة الأسئلة: لسه ما حلتش أسئلة المستوى")
    lines.append("📝 أخطاء مفتوحة: %d" % r["misses"])
    lines.append("")
    if r["score"] >= 85:
        lines.append("✅ جاهز — خد الشهادة: <code>/cert</code>")
    else:
        todo = []
        if r["seen"] < r["lessons"]:
            todo.append("افتح الدروس الباقية (<code>/levelgap %d</code>)" % r["level"])
        if r["misses"]:
            todo.append("اقفل الأخطاء (<code>/mmock</code>)")
        if r["acc"] is not None and r["acc"] < 0.85:
            todo.append("ارفع دقتك (<code>/drill</code>)")
        if not todo:
            todo.append("حل محاكاة واحدة (<code>/mock</code>)")
        for t in todo[:3]:
            lines.append("• " + t)
    return "\n".join(lines)


# ------------------------------------------------------------------ سلسلة سؤال اليوم وأصعب الأسئلة
def qotd_days(uid, limit=120):
    """أيام سؤال اليوم اللي جاوبها الطالب — الأحدث الأول."""
    return _all("SELECT day, correct FROM px_qotd WHERE user_id=? ORDER BY day DESC LIMIT ?",
                (int(uid), int(limit)))


def qotd_streak(uid):
    """سلسلة أيام سؤال اليوم + الدقة."""
    rows = qotd_days(uid)
    if not rows:
        return {"streak": 0, "best": 0, "days": 0, "right": 0, "today": None}
    days = []
    for r in rows:
        try:
            days.append((dt.date.fromisoformat(str(r["day"])), int(r["correct"] or 0)))
        except (ValueError, TypeError):
            continue
    if not days:
        return {"streak": 0, "best": 0, "days": 0, "right": 0, "today": None}
    days.sort(reverse=True)
    dset = {d for d, _c in days}
    today_d = today()
    cur = 0
    probe = today_d
    if probe not in dset:
        probe = today_d - dt.timedelta(days=1)
    while probe in dset:
        cur += 1
        probe = probe - dt.timedelta(days=1)
    best = run = 0
    prev = None
    for d, _c in sorted(days):
        if prev is not None and (d - prev).days == 1:
            run += 1
        else:
            run = 1
        best = max(best, run)
        prev = d
    today_row = None
    for d, c in days:
        if d == today_d:
            today_row = c
            break
    return {"streak": cur, "best": max(best, cur), "days": len(days),
            "right": sum(c for _d, c in days), "today": today_row}


def qotd_streak_text(uid):
    s = qotd_streak(uid)
    head = "<b>سلسلة سؤال اليوم</b>"
    if not s["days"]:
        return (head + "\n\nلسه ما جاوبتش سؤال اليوم ولا مرة.\n"
                "ابعت <code>/qotd</code> وتعالى كل يوم.")
    lines = [head, ""]
    lines.append("🔥 سلسلتك: <b>%d</b> يوم ورا بعض" % s["streak"])
    lines.append("🏆 أطول سلسلة: <b>%d</b> يوم" % s["best"])
    lines.append("📊 جاوبت <b>%d</b> يوم · صح <b>%d</b> (%d%%)"
                 % (s["days"], s["right"], int(round(100.0 * s["right"] / s["days"]))))
    lines.append("")
    if s["today"] is None:
        lines.append("⚠️ سؤال النهارده لسه — جاوب دلوقتي عشان السلسلة متتقطعش: <code>/qotd</code>")
    elif s["today"]:
        lines.append("✅ جاوبت سؤال النهارده صح — كمّل بكرة.")
    else:
        lines.append("جاوبت النهارده بس غلط — السلسلة بتحسب المشاركة، كمّل بكرة.")
    return "\n".join(lines)


def hardest_questions_for(uid, limit=6):
    """أصعب الأسئلة عليك من سجل كل محاولاتك (مش الأخطاء المفتوحة بس)."""
    rows = _all(
        "SELECT level, question, COUNT(*) n, COALESCE(SUM(correct),0) ok FROM attempts "
        "WHERE user_id=? AND question<>'' GROUP BY level, question "
        "HAVING COUNT(*) >= 1 ORDER BY (COUNT(*) - COALESCE(SUM(correct),0)) DESC, COUNT(*) DESC "
        "LIMIT ?", (int(uid), int(limit)))
    out = []
    for r in rows:
        n = int(r["n"] or 0)
        ok = int(r["ok"] or 0)
        wrong = n - ok
        if wrong <= 0:
            continue
        out.append({"level": int(r["level"] or 0), "q": str(r["question"] or ""),
                    "n": n, "ok": ok, "wrong": wrong})
    return out


def hardest_questions_text(uid):
    rows = hardest_questions_for(uid)
    head = "<b>أصعب الأسئلة عليك</b>"
    if not rows:
        return (head + "\n\nمفيش محاولات غلط مسجلة ✅\n"
                "حل شوية أسئلة وارجع: <code>/daily</code>")
    lines = [head, "أكتر أسئلة غلطت فيها عبر كل محاولاتك:", ""]
    for r in rows:
        lines.append("• مستوى %d — %s" % (r["level"], esc(clip(r["q"], 60))))
        lines.append("   غلط %d من %d محاولة" % (r["wrong"], r["n"]))
    lines.append("")
    lines.append("💡 حلهم في تدريب مركّز: <code>/drill</code>")
    return "\n".join(lines)


# ------------------------------------------------------------------ لوحة سؤال اليوم وفرق المحاكاة
def qotd_board(limit=200):
    """مين جاوب سؤال اليوم في الفصل ومين لسه."""
    lv, qi, q = qotd_pick()
    rows = roster_rows(limit=limit)
    answered, missing = [], []
    for r in rows:
        a = qotd_answer_of(r["uid"])
        if a:
            answered.append({"uid": r["uid"], "name": r["name"],
                             "opt": int(a["opt"]), "correct": int(a["correct"] or 0)})
        else:
            missing.append({"uid": r["uid"], "name": r["name"]})
    right = sum(1 for a in answered if a["correct"])
    return {"lv": lv, "qi": qi, "q": q, "answered": answered, "missing": missing,
            "total": len(rows), "right": right}


def qotd_board_text():
    b = qotd_board()
    head = "<b>لوحة سؤال اليوم</b>"
    if not b["total"]:
        return head + "\n\nمفيش طلاب مسجلين لسه."
    lines = [head]
    if b["q"]:
        lines.append("<i>%s</i>" % esc(clip(b["q"].get("q") or "", 70)))
        lines.append("")
    lines.append("جاوبوا <b>%d</b> من <b>%d</b> · صح <b>%d</b>"
                 % (len(b["answered"]), b["total"], b["right"]))
    if b["answered"]:
        lines.append("")
        lines.append("<b>اللي جاوبوا:</b>")
        for a in b["answered"][:10]:
            lines.append("%s %s" % ("✅" if a["correct"] else "❌", esc(a["name"])))
    if b["missing"]:
        lines.append("")
        names = "، ".join(esc(m["name"]) for m in b["missing"][:8])
        extra = "" if len(b["missing"]) <= 8 else " و%d غيرهم" % (len(b["missing"]) - 8)
        lines.append("<b>لسه ما جاوبوش (%d):</b> %s%s" % (len(b["missing"]), names, extra))
    return "\n".join(lines)


def mock_levels_of(row):
    """(level → [صح, إجمالي]) لمحاكاة واحدة."""
    out = {}
    try:
        picked = json.loads(row["picked"] or "[]")
        answers = json.loads(row["answers"] or "{}")
    except (ValueError, TypeError):
        return out
    for i, pair in enumerate(picked):
        try:
            lv, qi = int(pair[0]), int(pair[1])
        except (TypeError, ValueError, IndexError):
            continue
        q = q_of(lv, qi)
        if not q:
            continue
        try:
            opt = int(answers.get(str(i), -1))
        except (TypeError, ValueError):
            opt = -1
        cur = out.setdefault(lv, [0, 0])
        cur[1] += 1
        if opt == int(q.get("answer", -1) or 0):
            cur[0] += 1
    return out


def mock_diff(uid):
    """مقارنة آخر محاكاة باللي قبلها — إجمالي ولكل مستوى."""
    rows = _all("SELECT id, picked, answers, score, total, started FROM px_mock "
                "WHERE user_id=? AND state='done' ORDER BY id DESC LIMIT 2", (int(uid),))
    if len(rows) < 2:
        return None

    def pct(r):
        t = int(r["total"] or 0)
        return (100.0 * int(r["score"] or 0) / t) if t else 0.0

    now_r, prev_r = rows[0], rows[1]
    now_lv, prev_lv = mock_levels_of(now_r), mock_levels_of(prev_r)
    levels = []
    for lv in sorted(set(now_lv) & set(prev_lv)):
        n_ok, n_tot = now_lv[lv]
        p_ok, p_tot = prev_lv[lv]
        levels.append({"lv": lv, "now": (n_ok, n_tot), "prev": (p_ok, p_tot),
                       "delta": n_ok - p_ok})
    levels.sort(key=lambda r: (-r["delta"], r["lv"]))
    return {"now": {"score": int(now_r["score"] or 0), "total": int(now_r["total"] or 0),
                    "pct": pct(now_r)},
            "prev": {"score": int(prev_r["score"] or 0), "total": int(prev_r["total"] or 0),
                     "pct": pct(prev_r)},
            "levels": levels, "diff": pct(now_r) - pct(prev_r)}


def mock_diff_text(uid):
    d = mock_diff(uid)
    head = "<b>آخر محاكاة مقابل اللي قبلها</b>"
    if not d:
        return (head + "\n\nمحتاج محاكاتين مكتملتين على الأقل عشان المقارنة.\n"
                "جرّب <code>/mock</code>")
    lines = [head, ""]
    arrow = "🔼" if d["diff"] > 0 else ("🔽" if d["diff"] < 0 else "➡️")
    lines.append("الأخيرة: <b>%d/%d</b> (%d%%)" % (d["now"]["score"], d["now"]["total"],
                                                   int(round(d["now"]["pct"]))))
    lines.append("اللي قبلها: %d/%d (%d%%)" % (d["prev"]["score"], d["prev"]["total"],
                                               int(round(d["prev"]["pct"]))))
    lines.append("%s الفرق: <b>%+d</b> نقطة" % (arrow, int(round(d["diff"]))))
    if d["levels"]:
        lines.append("")
        lines.append("<b>لكل مستوى:</b>")
        for r in d["levels"][:6]:
            sign = "+" if r["delta"] > 0 else ""
            lines.append("• مستوى %d: %d/%d ← %d/%d (%s%d)"
                         % (r["lv"], r["now"][0], r["now"][1],
                            r["prev"][0], r["prev"][1], sign, r["delta"]))
        worst = [r for r in d["levels"] if r["delta"] < 0]
        if worst:
            lines.append("")
            lines.append("💡 ارجع لمستوى %d قبل المحاكاة الجاية: <code>/drill</code>" % worst[0]["lv"])
    else:
        lines.append("")
        lines.append("الأسئلة كانت من مستويات مختلفة في المحاكاتين — المقارنة الإجمالية هي الأصدق.")
    return "\n".join(lines)


# ------------------------------------------------------------------ ساعات الفصل وأخطاء قديمة وفجوات المستوى
def class_hours(days=14):
    """توزيع نشاط الفصل على ساعات اليوم (بالتوقيت المحلي)."""
    _u0, _ = day_bounds(today() - dt.timedelta(days=max(1, int(days)) - 1))
    hist = {h: 0 for h in range(24)}
    tz = now().tzinfo or dt.timezone.utc
    for row in _all("SELECT ts FROM px_events WHERE ts>=?", (_u0,)):
        ts = str(row.get("ts") or "").replace("Z", "")
        try:
            when = dt.datetime.fromisoformat(ts)
        except (ValueError, TypeError):
            continue
        if when.tzinfo is None:
            when = when.replace(tzinfo=dt.timezone.utc)
        hist[when.astimezone(tz).hour] += 1
    return hist


def class_hours_text(days=14):
    """أحسن أوقات مذاكرة الفصل — للمشرف عشان يوقّت الإشعارات."""
    hist = class_hours(days)
    total = sum(hist.values())
    head = "<b>ساعات مذاكرة الفصل</b> — آخر %d يوم" % int(days)
    if not total:
        return head + "\n\nمفيش نشاط مسجل في الفترة دي."
    lines = [head, "إجمالي الأنشطة: <b>%d</b>" % total, ""]
    peak = max(hist.items(), key=lambda kv: kv[1])
    top = sorted(hist.items(), key=lambda kv: (-kv[1], kv[0]))[:3]
    lines.append("<b>أعلى الساعات:</b>")
    for h, n in top:
        pct = int(round(100.0 * n / total))
        lines.append("• %02d:00 — %d نشاط (%d%%)" % (h, n, pct))
    lines.append("")
    evening = sum(n for h, n in hist.items() if 18 <= h <= 23)
    lines.append("🌙 من ٦ م لـ ١٢ م: <b>%d%%</b> من النشاط" % int(round(100.0 * evening / total)))
    lines.append("")
    lines.append("💡 أحسن وقت لإشعار الفصل: <b>%02d:00</b> (قبل أعلى ساعة بنص ساعة)." % peak[0])
    return "\n".join(lines)


def old_mistakes(uid, days=7, limit=12):
    """أخطاء لسه مفتوحة وعدّى عليها N يوم من غير مراجعة."""
    uid = int(uid)
    cut = now() - dt.timedelta(days=max(1, int(days)))
    out = []
    for r in mistake_rows(uid, limit=60):
        try:
            seen = _parse_ts(str(r.get("seen_at") or ""))
        except (ValueError, TypeError):
            continue
        if seen.tzinfo is None:
            seen = seen.replace(tzinfo=dt.timezone.utc)
        if seen > cut:
            continue
        q = q_of(r["level"], r["qidx"])
        if not q:
            continue
        out.append({"level": int(r["level"]), "qidx": int(r["qidx"]),
                    "hits": int(r.get("hits") or 1), "days": (now() - seen).days,
                    "q": str(q.get("q") or "")})
        if len(out) >= limit:
            break
    out.sort(key=lambda r: (-r["days"], -r["hits"]))
    return out


def old_mistakes_text(uid, days=7):
    uid = int(uid)
    rows = old_mistakes(uid, days)
    head = "<b>أخطاء قديمة</b>"
    if not rows:
        return (head + "\n\nمفيش أخطاء مفتوحة قديمة ✅\n"
                "كل غلطة عدّى عليها أكتر من %d يوم اتقفلت." % int(days))
    lines = [head, "عندك <b>%d</b> غلطة مفتوحة من أكتر من %d يوم:" % (len(rows), int(days)), ""]
    for r in rows[:6]:
        lines.append("• مستوى %d — %s <i>(%d يوم)</i>"
                     % (r["level"], esc(clip(r["q"], 45)), r["days"]))
    if len(rows) > 6:
        lines.append("• ... و%d غيرهم" % (len(rows) - 6))
    lines.append("")
    lines.append("ابعت <code>/oldmistakes start</code> تحلهم كلهم في محاكاة سريعة.")
    return "\n".join(lines)


def old_mistakes_mock_start(uid, days=7):
    """محاكاة من الأخطاء القديمة بس."""
    uid = int(uid)
    live = mock_live(uid)
    if live:
        if _parse_ts(live["deadline"]) <= now():
            return mock_finish(uid, live)
        return mock_view(uid)
    picked = [[r["level"], r["qidx"]] for r in old_mistakes(uid, days, limit=8)]
    if not picked:
        return ("<b>أخطاء قديمة</b>\n\nمفيش أخطاء قديمة مفتوحة — تمام ✅"), _home_kb()
    started = now()
    deadline = started + dt.timedelta(minutes=max(5, len(picked) * 2))
    _exec(
        "INSERT INTO px_mock(user_id,picked,answers,started,deadline,state,total) "
        "VALUES(?,?, '{}', ?, ?, 'live', ?)",
        (uid, json.dumps(picked), started.isoformat(timespec="seconds"),
         deadline.isoformat(timespec="seconds"), len(picked)),
    )
    note_event(uid, "old_mistakes_mock", str(len(picked)))
    return mock_view(uid)


def level_gap_rows(uid, level):
    """دروس المستوى اللي الطالب لسه ما فتحهاش."""
    uid = int(uid)
    try:
        data = C.level(int(level))
    except Exception:  # noqa: BLE001
        return []
    seen = set()
    for r in _all("SELECT lesson FROM lesson_progress WHERE user_id=? AND level=?",
                  (uid, int(level))):
        try:
            seen.add(int(r["lesson"]))
        except (TypeError, ValueError):
            continue
    out = []
    for i, item in enumerate(data.get("lessons") or [], 1):
        if i in seen:
            continue
        out.append({"i": i, "title": str(item.get("title") or "")})
    return out


def level_gap_text(uid, level=None):
    """فجوات المستويات: إيه اللي لسه مفتوح وطريق الإغلاق."""
    uid = int(uid)
    try:
        levels = C.index()["levels"]
    except Exception:  # noqa: BLE001
        levels = []
    if level is not None:
        try:
            n = int(level)
        except (TypeError, ValueError):
            return "اكتب رقم المستوى: <code>/levelgap 3</code>"
        try:
            title = str(C.level(n).get("title") or "")
        except Exception:  # noqa: BLE001
            return "المستوى %d مش موجود." % n
        rows = level_gap_rows(uid, n)
        head = "<b>مستوى %d — %s</b>" % (n, esc(title))
        if not rows:
            return head + "\n\nكل دروس المستوى اتفتحت ✅\nجرّب امتحان المستوى: <code>/mock</code>"
        lines = [head, "فاضل <b>%d</b> درس:" % len(rows), ""]
        for r in rows[:8]:
            lines.append("• %d) %s" % (r["i"], esc(clip(r["title"], 50))))
        if len(rows) > 8:
            lines.append("• ... و%d غيرهم" % (len(rows) - 8))
        lines.append("")
        lines.append("ابدأ من الأول: اضغط «ابدأ المستوى» تحت.")
        return "\n".join(lines)
    gaps = []
    for lv in levels:
        try:
            n = int(lv["n"])
        except (KeyError, TypeError, ValueError):
            continue
        rows = level_gap_rows(uid, n)
        if rows:
            gaps.append((n, str(lv.get("title") or ""), len(rows)))
    head = "<b>فجوات مستوياتك</b>"
    if not gaps:
        return head + "\n\nكل دروس كل المستويات اتفتحت ✅"
    total = sum(g[2] for g in gaps)
    lines = [head, "فاضل <b>%d</b> درس في <b>%d</b> مستوى:" % (total, len(gaps)), ""]
    for n, title, cnt in gaps[:8]:
        lines.append("• مستوى %d — %s · <b>%d</b> درس" % (n, esc(title), cnt))
    if len(gaps) > 8:
        lines.append("• ... و%d مستوى" % (len(gaps) - 8))
    lines.append("")
    lines.append("التفاصيل: <code>/levelgap %d</code>" % gaps[0][0])
    return "\n".join(lines)


# ------------------------------------------------------------------ محاكاة من أخطائي
def mistake_mock_pick(uid, n=5):
    """أسئلة من الأخطاء اللي لسه مفتوحة عند الطالب."""
    seen, out = set(), []
    for r in mistake_rows(uid, limit=40):
        try:
            k = (int(r["level"]), int(r["qidx"]))
        except (KeyError, TypeError, ValueError):
            continue
        if k in seen:
            continue
        if not q_of(k[0], k[1]):
            continue
        seen.add(k)
        out.append([k[0], k[1]])
        if len(out) >= n:
            break
    return out


def mistake_mock_text(uid):
    """معاينة: إيه الأسئلة اللي هتتسألها من أخطائك."""
    uid = int(uid)
    picked = mistake_mock_pick(uid)
    if not picked:
        return ("<b>محاكاة من أخطائي</b>\n\n"
                "مفيش أخطاء مفتوحة عندك — كل حاجة اتقفلت ✅\n"
                "جرّب <code>/mock</code> محاكاة عادية.")
    lines = ["<b>محاكاة من أخطائي</b>",
             "هتجاوب <b>%d</b> أسئلة من الأخطاء اللي لسه مفتوحة:" % len(picked)]
    for lv, qi in picked:
        q = q_of(lv, qi) or {}
        lines.append("• مستوى %d — %s" % (lv, esc(clip(q.get("q") or "", 60))))
    lines.append("")
    lines.append("ابعت <code>/mmock</code> تبدأ.")
    return "\n".join(lines)


def mistake_mock_start(uid):
    """يبدأ محاكاة من الأخطاء (نفس محرك المحاكاة العادي)."""
    uid = int(uid)
    live = mock_live(uid)
    if live:
        if _parse_ts(live["deadline"]) <= now():
            return mock_finish(uid, live)
        return mock_view(uid)
    picked = mistake_mock_pick(uid)
    if not picked:
        return ("<b>محاكاة من أخطائي</b>\n\n"
                "مفيش أخطاء مفتوحة عندك — كل حاجة اتقفلت ✅"), _home_kb()
    started = now()
    deadline = started + dt.timedelta(minutes=max(5, len(picked) * 2))
    _exec(
        "INSERT INTO px_mock(user_id,picked,answers,started,deadline,state,total) "
        "VALUES(?,?, '{}', ?, ?, 'live', ?)",
        (uid, json.dumps(picked), started.isoformat(timespec="seconds"),
         deadline.isoformat(timespec="seconds"), len(picked)),
    )
    note_event(uid, "mistake_mock", str(len(picked)))
    return mock_view(uid)


# ------------------------------------------------------------------ ليلة الامتحان
def night_plan_rows(uid, limit=3):
    """أهم ٣ مستويات تراجعها لو الامتحان قريب."""
    weak = exam_weak_levels(uid, limit=12)
    misses = dict(mistakes_by_level(uid))
    rows = []
    for r in weak:
        try:
            title = str(C.level(int(r["lv"])).get("title") or "")
        except (KeyError, TypeError, ValueError):
            title = ""
        rows.append({"lv": r["lv"], "acc": r.get("acc"), "misses": int(misses.get(r["lv"], 0)),
                     "title": title})
        if len(rows) >= limit:
            break
    return rows


def night_plan_text(uid):
    """خطة ليلة الامتحان: ٤٠ دقيقة على أضعف ٣ حاجات."""
    uid = int(uid)
    left = days_left(uid)
    rows = night_plan_rows(uid)
    if left is None:
        return ("<b>خطة ليلة الامتحان</b>\n\n"
                "مش محدد امتحانك. ابعتها كده: <code>/exam 2026-12-31</code>")
    head = "<b>خطة ليلة الامتحان</b>"
    if left < 0:
        return head + "\n\nالامتحان اللي مسجله عدّى. حدّد الموعد الجديد: <code>/exam 2026-12-31</code>"
    if left > 1:
        return (head + "\n\nفاضل <b>%d</b> يوم — لسه بدري على خطة الليلة.\n"
                "استخدم <code>/examplan</code> لخطة الأيام، وارجع هنا لما يفضل يوم." % left)
    if not rows:
        return head + "\n\nمفيش مستويات ضعيفة واضحة — راجع بطاقاتك: <code>/cards</code>"
    lines = [head,
             ("الامتحان <b>بكرة</b> — خطة ٤٠ دقيقة:" if left == 1 else
              "الامتحان <b>النهارده</b> — خطة ٤٠ دقيقة:"),
             ""]
    step = 40 // max(1, len(rows))
    for i, r in enumerate(rows, 1):
        bits = []
        if r.get("acc") is not None:
            bits.append("دقتك %d%%" % int(round(100 * r["acc"])))
        if r["misses"]:
            bits.append("%d خطأ مفتوح" % r["misses"])
        lines.append("%d) مستوى %d — %s" % (i, r["lv"], esc(r["title"] or "")))
        if bits:
            lines.append("   %s · %d دقيقة" % (" · ".join(bits), step))
    lines.append("")
    lines.append("الترتيب: راجع الدرس بسرعة ← حل تدريب المستوى ← افتح أخطاءك.")
    lines.append("ولو محتاج تدريب مركّز: <code>/weak</code>")
    return "\n".join(lines)


# ------------------------------------------------------------------ خطة الرجوع بعد انقطاع
def last_activity_at(uid):
    """آخر لحظة اشتغل فيها الطالب (درس أو محاكاة)."""
    uid = int(uid)
    best = ""
    row = _one("SELECT MAX(seen_at) t FROM lesson_progress WHERE user_id=?", (uid,)) or {}
    best = str(row.get("t") or "")
    row = _one("SELECT MAX(started) t FROM px_mock WHERE user_id=?", (uid,)) or {}
    v = str(row.get("t") or "")
    if v and (not best or v > best):
        best = v
    row = _one("SELECT MAX(ts) t FROM px_events WHERE user_id=?", (uid,)) or {}
    v = str(row.get("t") or "")
    if v and (not best or v > best):
        best = v
    return best


def _local_day_of(ts_str):
    """تاريخ اليوم المحلي من نص وقت (بيتعامل مع UTC والمحلي مع بعض)."""
    try:
        when = dt.datetime.fromisoformat(str(ts_str).replace("Z", "+00:00"))
    except (TypeError, ValueError):
        return None
    tz = now().tzinfo
    cands = []
    if when.tzinfo is not None:
        cands.append(when.astimezone(tz).date() if tz else when.date())
    else:
        if tz:
            cands.append(when.replace(tzinfo=tz).date())
            cands.append(when.replace(tzinfo=dt.timezone.utc).astimezone(tz).date())
        else:
            cands.append(when.date())
    return max(cands) if cands else None


def comeback_days(uid):
    """كام يوم فاتوا من آخر نشاط (None لو مفيش نشاط خالص)."""
    last = last_activity_at(uid)
    if not last:
        return None
    day = _local_day_of(last)
    if day is None:
        return None
    return max(0, (today() - day).days)


def comeback_text(uid):
    """خطة رجوع صغيرة لو الطالب منقطع."""
    uid = int(uid)
    days = comeback_days(uid)
    head = "<b>خطة الرجوع</b>"
    if days is None:
        return (head + "\n\nمفيش نشاط مسجل لسه. ابدأ بأول درس: <code>/lessons</code>")
    if days == 0:
        today_xp = 0
        d0, d1 = day_bounds(today())
        for row in _all("SELECT data FROM px_events WHERE user_id=? AND kind='xp' "
                        "AND ts>=? AND ts<?", (uid, d0, d1)):
            try:
                today_xp += int(str(row.get("data") or "").rsplit(":", 1)[-1])
            except ValueError:
                continue
        return (head + "\n\nاشتغلت النهارده ✅ (%d XP)\n"
                "لو لسه فيك حيل: بطاقتين مراجعة <code>/cards</code>" % today_xp)
    misses = len(mistake_rows(uid, limit=50))
    lines = [head, "فاضل <b>%d</b> يوم من آخر مذاكرة." % days, "",
             "خطة ٢٠ دقيقة ترجّعك على المسار:"]
    lines.append("١) درس واحد سهل — <code>/lessons</code>")
    lines.append("٢) ٥ بطاقات مراجعة — <code>/cards</code>")
    if misses:
        lines.append("٣) افتح أخطاءك (%d) وحل ٢ — <code>/mistakes</code>" % misses)
    else:
        lines.append("٣) محاكاة سريعة ٥ أسئلة — <code>/sprint</code>")
    lines.append("")
    lines.append("مش لازم تعوّض كل اللي فات — يوم واحد كفاية تبدأ.")
    return "\n".join(lines)


def command_handlers():
    return [
        CommandHandler("daily", cmd_daily),
        CommandHandler("mock", cmd_mock),
        CommandHandler("cards", cmd_cards),
        CommandHandler("freeze", cmd_freeze),
        CommandHandler("week", cmd_week),
        CommandHandler("league", cmd_league),
        CommandHandler("cert", cmd_cert),
        CommandHandler("owner", cmd_owner),
        CommandHandler("announce", cmd_announce),
        CommandHandler("nudge", cmd_nudge),
        CommandHandler("errors", cmd_errors),
        CommandHandler("homework", cmd_homework),
        CommandHandler("topacc", cmd_topacc),
        CommandHandler("topstreak", cmd_topstreak),
        CommandHandler("topfocus", cmd_topfocus),
        CommandHandler("hardqs", cmd_hardqs),
        CommandHandler("lessons", cmd_lessons),
        CommandHandler("reminddays", cmd_reminddays),
        CommandHandler("srsstats", cmd_srsstats),
        CommandHandler("recent", cmd_recent),
        CommandHandler("squad", cmd_squad),
        CommandHandler("save", cmd_save),
        CommandHandler("realexam", cmd_realexam),
        CommandHandler("remind", cmd_remind),
        CommandHandler("progressdetail", cmd_progressdetail),
        CommandHandler("vsclass", cmd_vsclass),
        CommandHandler("mockhistory", cmd_mockhistory),
        CommandHandler("bestrun", cmd_bestrun),
        CommandHandler("myfeedback", cmd_myfeedback),
        CommandHandler("myplace", cmd_myplace),
        CommandHandler("weekday", cmd_weekday),
        CommandHandler("ranketa", cmd_ranketa),
        CommandHandler("pace", cmd_pace),
        CommandHandler("fixgoal", cmd_fixgoal),
        CommandHandler("exreview", cmd_exreview),
        CommandHandler("exreviewdone", cmd_exreviewdone),
        CommandHandler("exreviewclear", cmd_exreviewclear),
        CommandHandler("projectfile", cmd_projectfile),
        CommandHandler("projectdup", cmd_projectdup),
        CommandHandler("classprojects", cmd_classprojects),
        CommandHandler("mocknotes", cmd_mocknotes),
        CommandHandler("reasonclear", cmd_reasonclear),
        CommandHandler("exnotesfile", cmd_exnotesfile),
        CommandHandler("myweek", cmd_myweek),
        CommandHandler("mistakesheetfile", cmd_mistakesheetfile),
        CommandHandler("lessonnotesfile", cmd_lessonnotesfile),
        CommandHandler("projectsfile", cmd_projectsfile),
        CommandHandler("latenight", cmd_latenight),
        CommandHandler("classnotes", cmd_classnotes),
        CommandHandler("cardhint", cmd_cardhint),
        CommandHandler("cardhints", cmd_cardhints),
        CommandHandler("levelnotes", cmd_levelnotes),
        CommandHandler("certname", cmd_certname),
        CommandHandler("mistakenotes", cmd_mistakenotes),
        CommandHandler("offline", cmd_offline),
        CommandHandler("offlinestats", cmd_offlinestats),
        CommandHandler("offlinegoal", cmd_offlinegoal),
        CommandHandler("offlinedel", cmd_offlinedel),
        CommandHandler("sleep", cmd_sleep),
        CommandHandler("remindpreview", cmd_remindpreview),
        CommandHandler("reflectprompt", cmd_reflectprompt),
        CommandHandler("sleepplan", cmd_sleepplan),
        CommandHandler("classsleep", cmd_classsleep),
        CommandHandler("offlinestreak", cmd_offlinestreak),
        CommandHandler("weekstart", cmd_weekstart),
        CommandHandler("classreflect", cmd_classreflect),
        CommandHandler("searchall", cmd_searchall),
        CommandHandler("cardgoal", cmd_cardgoal),
        CommandHandler("classcards", cmd_classcards),
        CommandHandler("duelrematch", cmd_duelrematch),
        CommandHandler("reflect", cmd_reflect),
        CommandHandler("reflections", cmd_reflections),
        CommandHandler("reflectstreak", cmd_reflectstreak),
        CommandHandler("parentmonth", cmd_parentmonth),
        CommandHandler("sleepexam", cmd_sleepexam),
        CommandHandler("offlineadd", cmd_offlineadd),
        CommandHandler("offlinetopics", cmd_offlinetopics),
        CommandHandler("cardsoffline", cmd_cardsoffline),
        CommandHandler("sleepmiss", cmd_sleepmiss),
        CommandHandler("reviewsheet", cmd_reviewsheet),
        CommandHandler("sleepbest", cmd_sleepbest),
        CommandHandler("sleepgoal", cmd_sleepgoal),
        CommandHandler("sleeptrend", cmd_sleeptrend),
        CommandHandler("focusgoal", cmd_focusgoal),
        CommandHandler("exampaper", cmd_exampaper),
        CommandHandler("classoffline", cmd_classoffline),
        CommandHandler("timebalance", cmd_timebalance),
        CommandHandler("offlinesheet", cmd_offlinesheet),
        CommandHandler("planhealth", cmd_planhealth),
        CommandHandler("srslapses", cmd_srslapses),
        CommandHandler("savestreak", cmd_savestreak),
        CommandHandler("repeatwrong", cmd_repeatwrong),
        CommandHandler("newstudents", cmd_newstudents),
        CommandHandler("focusdrop", cmd_focusdrop),
        CommandHandler("placeboard", cmd_placeboard),
        CommandHandler("leaguehistory", cmd_leaguehistory),
        CommandHandler("referrals", cmd_referrals),
        CommandHandler("srsdeck", cmd_srsdeck),
        CommandHandler("classdigest", cmd_classdigest),
        CommandHandler("certqueue", cmd_certqueue),
        CommandHandler("goals", cmd_goals),
        CommandHandler("qotdweek", cmd_qotdweek),
        CommandHandler("mistakewin", cmd_mistakewin),
        CommandHandler("duelweek", cmd_duelweek),
        CommandHandler("focusbest", cmd_focusbest),
        CommandHandler("lessonstreak", cmd_lessonstreak),
        CommandHandler("savedcheck", cmd_savedcheck),
        CommandHandler("weakmock", cmd_weakmock),
        CommandHandler("mockblank", cmd_mockblank),
        CommandHandler("challenge", cmd_challenge),
        CommandHandler("classweak", cmd_classweak),
        CommandHandler("sprintstats", cmd_sprintstats),
        CommandHandler("xpbreakdown", cmd_xpbreakdown),
        CommandHandler("mocklevel", cmd_mocklevel),
        CommandHandler("journey", cmd_journey),
        CommandHandler("classconfused", cmd_classconfused),
        CommandHandler("studentdrill", cmd_studentdrill),
        CommandHandler("tip", cmd_tip),
        CommandHandler("rate", cmd_rate),
        CommandHandler("confidence", cmd_confidence),
        CommandHandler("confboard", cmd_confboard),
        CommandHandler("confplan", cmd_confplan),
        CommandHandler("examconf", cmd_examconf),
        CommandHandler("conftrend", cmd_conftrend),
        CommandHandler("confmiss", cmd_confmiss),
        CommandHandler("confgoal", cmd_confgoal),
        CommandHandler("confnote", cmd_confnote),
        CommandHandler("confalert", cmd_confalert),
        CommandHandler("confclear", cmd_confclear),
        CommandHandler("confprompt", cmd_confprompt),
        CommandHandler("confweek", cmd_confweek),
        CommandHandler("confbest", cmd_confbest),
        CommandHandler("ownererrors", cmd_ownererrors),
        CommandHandler("ops", cmd_ops),
        CommandHandler("examkit", cmd_examkit),
        CommandHandler("classkit", cmd_classkit),
        CommandHandler("kitcheck", cmd_kitcheck),
        CommandHandler("examtime", cmd_examtime),
        CommandHandler("examplace", cmd_examplace),
        CommandHandler("examdone", cmd_examdone),
        CommandHandler("examwarm", cmd_examwarm),
        CommandHandler("examcheck", cmd_examcheck),
        CommandHandler("examretake", cmd_examretake),
        CommandHandler("examrank", cmd_examrank),
        CommandHandler("accdrop", cmd_accdrop),
        CommandHandler("parentfile", cmd_parentfile),
        CommandHandler("mockgoal", cmd_mockgoal),
        CommandHandler("classquest", cmd_classquest),
        CommandHandler("homeworkpace", cmd_homeworkpace),
        CommandHandler("classpairs", cmd_classpairs),
        CommandHandler("pairweek", cmd_pairweek),
        CommandHandler("mocktarget", cmd_mocktarget),
        CommandHandler("livequiz", cmd_livequiz),
        CommandHandler("answer", cmd_answer),
        CommandHandler("mistakenote", cmd_mistakenote),
        CommandHandler("mistakesheet", cmd_mistakesheet),
        CommandHandler("lessonnote", cmd_lessonnote),
        CommandHandler("lessonnotesheet", cmd_lessonnotesheet),
        CommandHandler("srsadd", cmd_srsadd),
        CommandHandler("workload", cmd_workload),
        CommandHandler("examday", cmd_examday),
        CommandHandler("lessonnotedel", cmd_lessonnotedel),
        CommandHandler("notefind", cmd_notefind),
        CommandHandler("srsremove", cmd_srsremove),
        CommandHandler("attend", cmd_attend),
        CommandHandler("here", cmd_here),
        CommandHandler("attendhistory", cmd_attendhistory),
        CommandHandler("lessonreview", cmd_lessonreview),
        CommandHandler("attendrisk", cmd_attendrisk),
        CommandHandler("question", cmd_question),
        CommandHandler("questions", cmd_questions),
        CommandHandler("answerq", cmd_answerq),
        CommandHandler("myanswers", cmd_myanswers),
        CommandHandler("notebook", cmd_notebook),
        CommandHandler("qstats", cmd_qstats),
        CommandHandler("studentcard", cmd_studentcard),
        CommandHandler("attendsummary", cmd_attendsummary),
        CommandHandler("qreminder", cmd_qreminder),
        CommandHandler("health", cmd_health),
        CommandHandler("classexport", cmd_classexport),
        CommandHandler("parentweekly", cmd_parentweekly),
        CommandHandler("classmonth", cmd_classmonth),
        CommandHandler("lessonmap", cmd_lessonmap),
        CommandHandler("examdate", cmd_examdate),
        CommandHandler("attendauto", cmd_attendauto),
        CommandHandler("levelplan", cmd_levelplan),
        CommandHandler("classexams", cmd_classexams),
        CommandHandler("attendboard", cmd_attendboard),
        CommandHandler("examremind", cmd_examremind),
        CommandHandler("lessonrecap", cmd_lessonrecap),
        CommandHandler("recapqueue", cmd_recapqueue),
        CommandHandler("exprogress", cmd_exprogress),
        CommandHandler("exqueue", cmd_exqueue),
        CommandHandler("mistakereason", cmd_mistakereason),
        CommandHandler("reasonstats", cmd_reasonstats),
        CommandHandler("reasonsheet", cmd_reasonsheet),
        CommandHandler("reasonall", cmd_reasonall),
        CommandHandler("answerstreak", cmd_answerstreak),
        CommandHandler("reasonlevel", cmd_reasonlevel),
        CommandHandler("practice", cmd_practice),
        CommandHandler("acctrend", cmd_acctrend),
        CommandHandler("typeacc", cmd_typeacc),
        CommandHandler("coverage", cmd_coverage),
        CommandHandler("hint", cmd_hint),
        CommandHandler("solution", cmd_solution),
        CommandHandler("exercises", cmd_exercises),
        CommandHandler("quizleft", cmd_quizleft),
        CommandHandler("myprojects", cmd_myprojects),
        CommandHandler("projectinfo", cmd_projectinfo),
        CommandHandler("datacheck", cmd_datacheck),
        CommandHandler("dataclean", cmd_dataclean),
        CommandHandler("projectstats", cmd_projectstats),
        CommandHandler("studentdata", cmd_studentdata),
        CommandHandler("projectlast", cmd_projectlast),
        CommandHandler("exhints", cmd_exhints),
        CommandHandler("missfind", cmd_missfind),
        CommandHandler("exfind", cmd_exfind),
        CommandHandler("projectrename", cmd_projectrename),
        CommandHandler("projectdel", cmd_projectdel),
        CommandHandler("projectnew", cmd_projectnew),
        CommandHandler("projectcode", cmd_projectcode),
        CommandHandler("mocknote", cmd_mocknote),
        CommandHandler("mockdel", cmd_mockdel),
        CommandHandler("noteedit", cmd_noteedit),
        CommandHandler("mistakedel", cmd_mistakedel),
        CommandHandler("mockagain", cmd_mockagain),
        CommandHandler("certcheck", cmd_certcheck),
        CommandHandler("certget", cmd_certget),
        CommandHandler("classidle", cmd_classidle),
        CommandHandler("exnote", cmd_exnote),
        CommandHandler("exnotes", cmd_exnotes),
        CommandHandler("exnotedel", cmd_exnotedel),
        CommandHandler("exnotefind", cmd_exnotefind),
        CommandHandler("assignlate", cmd_assignlate),
        CommandHandler("leagueweek", cmd_leagueweek),
        CommandHandler("classready", cmd_classready),
        CommandHandler("myxp", cmd_myxp),
        CommandHandler("focusdays", cmd_focusdays),
        CommandHandler("streakgoal", cmd_streakgoal),
        CommandHandler("mycerts", cmd_mycerts),
        CommandHandler("srsacc", cmd_srsacc),
        CommandHandler("levelstats", cmd_levelstats),
        CommandHandler("xpboard", cmd_xpboard),
        CommandHandler("parentnote", cmd_parentnote),
        CommandHandler("qotdarchive", cmd_qotdarchive),
        CommandHandler("dueltop", cmd_dueltop),
        CommandHandler("srsdays", cmd_srsdays),
        CommandHandler("qotdmissed", cmd_qotdmissed),
        CommandHandler("duels", cmd_duels),
        CommandHandler("streakwarn", cmd_streakwarn),
        CommandHandler("xpneed", cmd_xpneed),
        CommandHandler("qotdtop", cmd_qotdtop),
        CommandHandler("qotdreview", cmd_qotdreview),
        CommandHandler("certnext", cmd_certnext),
        CommandHandler("assignboard", cmd_assignboard),
        CommandHandler("mockstreak", cmd_mockstreak),
        CommandHandler("dailyweek", cmd_dailyweek),
        CommandHandler("certboard", cmd_certboard),
        CommandHandler("studentweek", cmd_studentweek),
        CommandHandler("classstreak", cmd_classstreak),
        CommandHandler("topmissed", cmd_topmissed),
        CommandHandler("levelready", cmd_levelready),
        CommandHandler("qotdstreak", cmd_qotdstreak),
        CommandHandler("hardtopics", cmd_hardtopics),
        CommandHandler("qotdboard", cmd_qotdboard),
        CommandHandler("mockdiff", cmd_mockdiff),
        CommandHandler("classhours", cmd_classhours),
        CommandHandler("oldmistakes", cmd_oldmistakes),
        CommandHandler("levelgap", cmd_levelgap),
        CommandHandler("mmock", cmd_mistakemock),
        CommandHandler("mistakemock", cmd_mistakemock),
        CommandHandler("nightplan", cmd_nightplan),
        CommandHandler("comeback", cmd_comeback),
        CommandHandler("qotd", cmd_qotd),
        CommandHandler("mockreview", cmd_mockreview),
        CommandHandler("badgeboard", cmd_badgeboard),
        CommandHandler("roster", cmd_roster),
        CommandHandler("confusion", cmd_confusion),
        CommandHandler("topmock", cmd_topmock),
        CommandHandler("levelgoal", cmd_levelgoal),
        CommandHandler("duelrecord", cmd_duelrecord),
        CommandHandler("reminds", cmd_reminds),
        CommandHandler("mistakelevels", cmd_mistakelevels),
        CommandHandler("saved", cmd_saved),
        CommandHandler("best", cmd_best),
        CommandHandler("fgoal", cmd_fgoal),
        CommandHandler("mystreak", cmd_mystreak),
        CommandHandler("absent", cmd_absent),
        CommandHandler("reviewplan", cmd_reviewplan),
        CommandHandler("contentcheck", cmd_contentcheck),
        CommandHandler("card", cmd_card),
        CommandHandler("myacc", cmd_myacc),
        CommandHandler("assign", cmd_assign),
        CommandHandler("quality", cmd_quality),
        CommandHandler("q", cmd_question),
        CommandHandler("ban", cmd_ban),
        CommandHandler("unban", cmd_unban),
        CommandHandler("invite", cmd_invite),
        CommandHandler("exam", cmd_exam),
        CommandHandler("weak", cmd_weak),
        CommandHandler("search", cmd_search),
        CommandHandler("mystats", cmd_mystats),
        CommandHandler("focus", cmd_focus),
        CommandHandler("weekplan", cmd_weekplan),
        CommandHandler("compare", cmd_compare),
        CommandHandler("parent", cmd_parent),
        CommandHandler("sprint", cmd_sprint),
        CommandHandler("board", cmd_board),
        CommandHandler("dgoal", cmd_dgoal),
        CommandHandler("map", cmd_map),
        CommandHandler("duel", cmd_duel),
        CommandHandler("levels", cmd_levels),
        CommandHandler("suggest", cmd_suggest),
        CommandHandler("place", cmd_place),
        CommandHandler("next", cmd_next),
        CommandHandler("mistakes", cmd_mistakes),
        CommandHandler("mistake", cmd_mistakes),
        CommandHandler("classgoal", cmd_classgoal),
        CommandHandler("drill", cmd_drill),
        CommandHandler("lvlchart", cmd_lvlchart),
        CommandHandler("speed", cmd_speed),
        CommandHandler("myplan", cmd_myplan),
        CommandHandler("peeracc", cmd_peeracc),
        CommandHandler("examplan", cmd_examplan),
        CommandHandler("family", cmd_family),
        CommandHandler("levelrank", cmd_lvlrank),
        CommandHandler("weekgoal", cmd_weekgoal),
        CommandHandler("besthour", cmd_besthour),
        CommandHandler("besttime", cmd_besthour),
        CommandHandler("class", cmd_class),
        CommandHandler("month", cmd_month),
        CommandHandler("ranks", cmd_ranks),
        CommandHandler("ready", cmd_ready),
        CommandHandler("report", cmd_report),
        CommandHandler("note", cmd_note),
        CommandHandler("notedel", cmd_notedel),
        CommandHandler("myexport", cmd_myexport),
        CommandHandler("remindme", cmd_remindme),
        CommandHandler("chart", cmd_chart),
        CommandHandler("badges", cmd_badges),
        CommandHandler("quiet", cmd_quiet),
        CommandHandler("goal", cmd_goal),
        CommandHandler("code", cmd_code),
    ]


def callback_handler():
    return CallbackQueryHandler(on_callback, pattern=r"^px:")


# ------------------------------------------------------------------ إشعار الترقية
def pending_rank_notices():
    """ترقيات رتب حصلت ولسه مبلّغناش الطالب."""
    last = int(meta_get("rank_seen_id", "0") or 0)
    rows = _all("SELECT id, user_id, data FROM px_events WHERE kind='rank_up' AND id>? ORDER BY id",
                (last,))
    out = []
    for r in rows:
        last = max(last, int(r["id"]))
        out.append((int(r["user_id"]), r["data"]))
    if out:
        meta_set("rank_seen_id", str(last))
    return out


def rank_message(rank_name, uid) -> str:
    nxt = rank_of(db.xp_of(uid))[1]
    lines = [f"🎉 <b>مبروك! وصلت رتبة {esc(rank_name)}</b>"]
    if nxt:
        lines.append(f"فاضل {max(0, nxt - db.xp_of(uid))} XP للرتبة اللي بعدها.")
    lines.append("كمّل بنفس الروح 💪")
    return "\n".join(lines)

# ------------------------------------------------------------------ وظايف مجدولة
def at_utc(hour: int, minute: int = 0) -> dt.time:
    """ساعة محلية (القاهرة) → وقت UTC اللي تيليجرام بيستخدمه."""
    try:
        from zoneinfo import ZoneInfo

        tz = ZoneInfo(TZ_NAME)
        target = now().replace(hour=hour, minute=minute, second=0, microsecond=0)
        return target.astimezone(dt.timezone.utc).time().replace(tzinfo=None)
    except Exception:  # noqa: BLE001
        return dt.time((hour - 2) % 24, minute)


def schedule(app) -> None:
    jq = getattr(app, "job_queue", None)
    if jq is None:
        return

    async def mock_scan(ctx):
        for _session, text in attend_auto_close():
            for owner in OWNER_IDS:
                try:
                    await ctx.bot.send_message(owner, text)
                except TelegramError:
                    continue
                await _sleep(0.05)
        for uid, text, kb in mock_timeout_scan():
            try:
                await ctx.bot.send_message(uid, text, reply_markup=kb)
            except TelegramError:
                continue
            await _sleep(0.05)

    async def conf_prompt_job(ctx):
        for uid, text, kb in conf_prompt_targets():
            await _send(ctx.bot, uid, text, kb)
            await _sleep(0.05)

    async def nudge_job(ctx):
        for uid, text, kb in nudge_targets():
            try:
                await ctx.bot.send_message(uid, text, reply_markup=kb)
            except TelegramError:
                continue
            await _sleep(0.05)

    async def weekly_job(ctx):
        sent = 0
        for uid, text in parent_weekly_targets():
            try:
                await ctx.bot.send_message(uid, text)
            except TelegramError:
                continue
            await _sleep(0.05)
        for uid, text in weekly_report_targets():
            try:
                await ctx.bot.send_message(uid, text)
                sent += 1
            except TelegramError:
                continue
            await _sleep(0.05)
        note_event(0, "weekly_report", str(sent))
        summary = assignment_summary_line()
        for owner in OWNER_IDS:
            try:
                msg = f"📈 تقرير الأسبوع اتبعت لـ {sent} طالب."
                if summary:
                    msg += "\n" + summary
                try:
                    _alert = conf_alert_text()
                    if "مفيش حد نزلت ثقته" not in _alert:
                        msg += "\n\n" + _alert
                except Exception:  # noqa: BLE001
                    pass
                await ctx.bot.send_message(owner, msg)
            except TelegramError:
                continue
            try:
                path = str(CERT_DIR / "owner_weekly.png")
                if owner_dashboard_png(path):
                    await ctx.bot.send_photo(chat_id=owner, photo=open(path, "rb"),
                                             caption="📊 لوحة الأسبوع — %s" % today().isoformat())
            except (TelegramError, OSError):
                continue

    async def assign_job(ctx):
        for uid, text in assignment_completion_awards():
            try:
                await ctx.bot.send_message(uid, text)
            except TelegramError:
                continue
            await _sleep(0.05)
        for uid, text in assignment_reminders():
            try:
                await ctx.bot.send_message(uid, text)
            except TelegramError:
                continue
            await _sleep(0.05)

    async def exam_alert_job(ctx):
        for uid, text in exam_reminder_targets():
            try:
                await ctx.bot.send_message(uid, text)
            except TelegramError:
                continue
            await _sleep(0.05)
        for uid, text in kit_reminder_targets():
            await _send(ctx.bot, uid, text)
            await _sleep(0.05)
        for uid, _left, text in exam_alerts_pending():
            if in_quiet(uid) or blocked_reason(uid):
                continue
            try:
                await ctx.bot.send_message(uid, text, reply_markup=exam_kb(uid))
            except TelegramError:
                continue
            await _sleep(0.05)

    async def rollover_job(ctx):
        res = rollover_league()
        if not res:
            return
        week, names = res
        for owner in OWNER_IDS:
            try:
                await ctx.bot.send_message(
                    owner,
                    f"🏁 قفلنا أسبوع البطولة {week}.\nالفايزين: " + " · ".join(names),
                )
            except TelegramError:
                continue

    async def remind_job(ctx):
        for uid, text, kb in reminder_targets():
            await _send(ctx.bot, uid, text, kb)
            await _sleep(0.05)
        for uid, text, kb in due_reminds():
            await _send(ctx.bot, uid, text, kb)
            await _sleep(0.05)

    async def focus_job(ctx):
        for uid, text, kb in focus_scan():
            await _send(ctx.bot, uid, text, kb)
            await _sleep(0.05)

    async def badge_job(ctx):
        for uid, titles in pending_badge_notices():
            if in_quiet(uid) or blocked_reason(uid):
                continue
            await _send(ctx.bot, uid,
                        "🏅 <b>وسام جديد!</b>\n" + " · ".join(titles) + "\n\nشوف أوسمتك: /badges")
            await _sleep(0.05)

    try:
        jq.run_repeating(mock_scan, interval=120, first=45, name="px_mock_scan")
        jq.run_repeating(focus_job, interval=60, first=70, name="px_focus")
        jq.run_repeating(remind_job, interval=300, first=130, name="px_remind")
        jq.run_repeating(badge_job, interval=300, first=320, name="px_badges")
        jq.run_repeating(nudge_job, interval=3600, first=150, name="px_nudges")
        jq.run_repeating(conf_prompt_job, interval=3600, first=540, name="px_conf_prompt")

        async def rank_job(ctx):
            for uid, rank_name in pending_rank_notices():
                if in_quiet(uid):
                    continue
                try:
                    await ctx.bot.send_message(uid, rank_message(rank_name, uid))
                except TelegramError:
                    continue
                await _sleep(0.05)

        jq.run_repeating(rank_job, interval=900, first=200, name="px_rank")
        jq.run_repeating(exam_alert_job, interval=3600, first=260, name="px_exam_alerts")
        jq.run_repeating(assign_job, interval=3600, first=420, name="px_assign_rem")
        jq.run_daily(weekly_job, time=at_utc(20, 0), days=(6,), name="px_weekly")
        jq.run_daily(rollover_job, time=at_utc(0, 5), days=(0,), name="px_league_roll")
    except Exception:  # noqa: BLE001
        pass


# --------------------------------------------------- ثقة الطالب في الدروس
CONF_PREFIX = "conf:%d"
CONF_FACES = {1: "\U0001F630", 2: "\U0001F615", 3: "\U0001F642", 4: "\U0001F603", 5: "\U0001F929"}


def _conf_map(uid):
    try:
        raw = meta_get(CONF_PREFIX % int(uid), "")
        d = json.loads(raw) if raw else {}
    except (TypeError, ValueError):
        d = {}
    return d if isinstance(d, dict) else {}


def _conf_save(uid, d):
    meta_set(CONF_PREFIX % int(uid), json.dumps(d, ensure_ascii=False))


def set_lesson_conf(uid, lv, lesson, score):
    """الطالب بيقيّم ثقته في درس من ١ لـ ٥."""
    try:
        lvn = int(str(lv).strip())
        lsn = int(str(lesson).strip())
        sc = int(str(score).strip())
    except (TypeError, ValueError):
        return False, ("الصيغة: <code>/rate 3 2 4</code> — مستوى ودرس ودرجة ثقة من ١ لـ ٥.")
    if sc < 1 or sc > 5:
        return False, "درجة الثقة من ١ لـ ٥."
    try:
        title, _pts = lesson_points(lvn, lsn)
    except (OSError, ValueError, KeyError, TypeError):
        title = ""
    if not title:
        return False, "مفيش درس رقم %d في مستوى %d." % (lsn, lvn)
    d = _conf_map(uid)
    d["%d:%d" % (lvn, lsn)] = sc
    _conf_save(uid, d)
    hist = conf_hist(uid)
    hist.append({"d": today().isoformat(), "lv": lvn, "ls": lsn, "s": sc})
    meta_set(CONF_H_PREFIX % int(uid), json.dumps(hist[-400:], ensure_ascii=False))
    return True, "\u2705 سجلت ثقتك في \u00ab%s\u00bb: %d/\u0665" % (title, sc)


def conf_rows(uid):
    """تقييمات الطالب مرتّبة من الأقل ثقة."""
    d = _conf_map(uid)
    rows = []
    for k, v in d.items():
        try:
            lvn, lsn = [int(x) for x in str(k).split(":")[:2]]
            sc = int(v)
        except (TypeError, ValueError):
            continue
        title, _ = lesson_points(lvn, lsn)
        if not title:
            continue
        rows.append({"lv": lvn, "ls": lsn, "score": sc, "t": title})
    rows.sort(key=lambda r: (r["score"], r["lv"], r["ls"]))
    return rows


def conf_text(uid):
    rows = conf_rows(uid)
    lines = ["\U0001F39A <b>ثقتك في الدروس</b>", ""]
    if not rows:
        lines.append("لسه ما قيّمتش دروس.")
        lines.append("")
        lines.append("قيّم درس خلصته: <code>/rate 3 2 4</code> (مستوى ٣، درس ٢، ثقة ٤ من ٥).")
        return "\n".join(lines)
    avg = sum(r["score"] for r in rows) / float(len(rows))
    low = [r for r in rows if r["score"] <= 2]
    lines.append("قيّمت <b>%d</b> درس · متوسط ثقتك <b>%.1f</b>/5" % (len(rows), avg))
    if low:
        lines.append("")
        lines.append("\u26a0\ufe0f دروس محتاجة مراجعة (%d):" % len(low))
        for r in low[:6]:
            lines.append("• %s %s — م%d درس %d · <code>/lessonrecap %d %d</code>" % (
                CONF_FACES.get(r["score"], "\U0001F642"), esc(r["t"]),
                r["lv"], r["ls"], r["lv"], r["ls"]))
        if len(low) > 6:
            lines.append("… وفيه %d كمان." % (len(low) - 6))
    else:
        lines.append("")
        lines.append("مفيش درس ثقتك فيه ضعيفة \U0001F44F")
    lines.append("")
    lines.append("سجّل أو غيّر: <code>/rate 3 2 5</code>")
    return "\n".join(lines)


def class_conf_text(limit=8):
    """متوسط ثقة الفصل في كل درس — أقل الدروس أولاً."""
    agg = {}
    students = 0
    try:
        rows_u = _all("SELECT user_id FROM students")
    except Exception:  # noqa: BLE001
        rows_u = []
    for row in rows_u:
        try:
            uid = int(row["user_id"])
        except (TypeError, ValueError):
            continue
        d = _conf_map(uid)
        if not d:
            continue
        students += 1
        for k, v in d.items():
            try:
                sc = int(v)
                lvn, lsn = [int(x) for x in str(k).split(":")[:2]]
            except (TypeError, ValueError):
                continue
            a = agg.setdefault((lvn, lsn), [0, 0])
            a[0] += sc
            a[1] += 1
    lines = ["\U0001F39A <b>ثقة الفصل في الدروس</b>", ""]
    if not agg:
        lines.append("مفيش تقييمات من الطلاب لسه — الطالب بيكتب /confidence.")
        return "\n".join(lines)
    rows = []
    for (lvn, lsn), (total, n) in agg.items():
        title, _ = lesson_points(lvn, lsn)
        rows.append({"lv": lvn, "ls": lsn, "avg": total / float(n), "n": n,
                     "t": title or ""})
    rows.sort(key=lambda r: (r["avg"], -r["n"]))
    lines.append("من <b>%d</b> طالب قيّموا دروسهم." % students)
    lines.append("")
    lines.append("أقل الدروس ثقة:")
    for r in rows[:limit]:
        lines.append("• م%d درس %d — %s · <b>%.1f</b>/5 من %d" % (
            r["lv"], r["ls"], esc(r["t"]), r["avg"], r["n"]))
    return "\n".join(lines)


async def cmd_rate(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    args = list(getattr(context, "args", None) or [])
    if len(args) < 3:
        await update.message.reply_text(
            "الصيغة: <code>/rate 3 2 4</code> — مستوى، درس، ثقة من ١ لـ ٥.\n"
            "تشوف تقييماتك: /confidence", reply_markup=_home_kb())
        return
    ok, msg = set_lesson_conf(update.effective_user.id, args[0], args[1], args[2])
    if not ok:
        await update.message.reply_text(msg, reply_markup=_home_kb())
        return
    await update.message.reply_text(
        msg + "\n\n" + conf_text(update.effective_user.id), reply_markup=_home_kb())


async def cmd_confidence(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    uid = update.effective_user.id
    await update.message.reply_text(conf_text(uid), reply_markup=conf_kb(uid))


async def cmd_confboard(update: Update, context: ContextTypes.DEFAULT_TYPE):
    u = update.effective_user
    if not is_owner(u.id):
        await update.message.reply_text("الأمر ده للمشرف فقط.")
        return
    await update.message.reply_text(class_conf_text(), reply_markup=owner_kb())


def conf_weak_rows(uid, max_score=2):
    """دروس الطالب اللي ثقته فيها ضعيفة."""
    return [r for r in conf_rows(uid) if int(r["score"]) <= int(max_score)]


def conf_plan_text(uid):
    """خطة ٧ أيام مبنية على الدروس اللي ثقتك فيها ضعيفة."""
    uid = int(uid)
    weak = conf_weak_rows(uid, 2)
    lines = ["\U0001F5D3 <b>خطة الدروس اللي ثقتك فيها ضعيفة</b>", ""]
    if not weak:
        rated = conf_rows(uid)
        if not rated:
            lines.append("لسه ما قيّمتش دروس.")
            lines.append("")
            lines.append("قيّم درس خلصته: <code>/rate 3 2 4</code> — والخطة هتتبني لوحدها.")
        else:
            lines.append("كل الدروس اللي قيّمتها ثقتك فيها ٣ أو أكتر \U0001F44F")
            lines.append("تشوف تقييماتك: /confidence")
        return "\n".join(lines)
    picked = weak[:14]
    per_day = max(1, -(-len(picked) // 7))
    start = today()
    days = [picked[i:i + per_day] for i in range(0, len(picked), per_day)][:7]
    lines.append("عندك <b>%d</b> درس ثقتك فيهم ضعيفة — وزّعتهم على <b>%d</b> يوم."
                 % (len(picked), len(days)))
    done_days = conf_plan_done_days(uid)
    for i, chunk in enumerate(days):
        d = start + dt.timedelta(days=i)
        if i == 0:
            label = "النهارده"
        elif i == 1:
            label = "بكرة"
        else:
            label = WEEKDAYS_AR[d.weekday()]
        mark = "\u2705 " if d.isoformat() in done_days else ""
        lines.append("")
        lines.append("<b>%s%s %d/%d</b>" % (mark, label, d.day, d.month))
        for r in chunk:
            lines.append("  • م%d درس %d — %s %s <code>/lessonrecap %d %d</code>" % (
                r["lv"], r["ls"], CONF_FACES.get(r["score"], "\U0001F642"),
                esc(r["t"]), r["lv"], r["ls"]))
    lines.append("")
    if today().isoformat() in done_days:
        lines.append("\u2705 مهام النهارده متسجلة — شغلك ماشي.")
    else:
        lines.append("\u2705 خلّصت مهام النهارده: <code>/confplan done</code>")
    lines.append("بعد ما تراجع، ارفع تقييمك: <code>/rate 3 2 4</code>")
    return "\n".join(lines)


def exam_conf_text(uid):
    """ورقة قبل الامتحان: مواعيد مستوياتك والدروس اللي ثقتك فيها ضعيفة."""
    uid = int(uid)
    exams = [e for e in level_exams(uid) if int(e.get("days") or 0) >= 0]
    lines = ["\U0001F3AF <b>ثقتك قبل الامتحان</b>", ""]
    if not exams:
        lines.append("مفيش مواعيد امتحانات مستويات متسجلة.")
        lines.append("سجّل: <code>/examdate 3 2027-01-10</code>")
        lines.append("وتشوف تقييماتك: /confidence")
        return "\n".join(lines)
    by_lv = {}
    for r in conf_rows(uid):
        by_lv.setdefault(int(r["lv"]), []).append(r)
    for e in exams[:3]:
        lv = int(e["lv"])
        days = int(e["days"])
        when = "النهارده" if days == 0 else ("بكرة" if days == 1 else "بعد %d يوم" % days)
        lines.append("<b>مستوى %d</b> — %s (%s)" % (lv, when, e["date"]))
        rows = by_lv.get(lv) or []
        low = [r for r in rows if int(r["score"]) <= 2]
        if not rows:
            lines.append("  • لسه ما قيّمتش دروسه — <code>/rate %d 1 3</code>" % lv)
        elif low:
            lines.append("  • راجع الأول: " + " · ".join(
                "درس %d (%s)" % (r["ls"], esc(r["t"])) for r in low[:4]))
        else:
            lines.append("  • كل دروسه ثقتك فيها كويسة \u2705")
        lines.append("  • خطة المستوى: <code>/levelplan %d</code>" % lv)
        lines.append("")
    return "\n".join(lines).rstrip()


async def cmd_confplan(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    uid = update.effective_user.id
    args = list(getattr(context, "args", None) or [])
    if args and args[0].strip().lower() in ("done", "خلصت", "تم"):
        text = conf_plan_done(uid)
        await update.message.reply_text(text, reply_markup=conf_kb(uid))
        return
    await update.message.reply_text(conf_plan_text(uid), reply_markup=conf_kb(uid))


async def cmd_examconf(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    await update.message.reply_text(
        exam_conf_text(update.effective_user.id), reply_markup=_home_kb())


CONF_H_PREFIX = "confh:%d"


def conf_hist(uid):
    """تاريخ تقييمات الثقة (آخر ٤٠٠)."""
    try:
        raw = meta_get(CONF_H_PREFIX % int(uid), "")
        data = json.loads(raw) if raw else []
    except (TypeError, ValueError):
        data = []
    return [x for x in data if isinstance(x, dict)] if isinstance(data, list) else []


def conf_trend_text(uid):
    """متوسط ثقتك أسبوع بأسبوع (آخر ٤ أسابيع)."""
    uid = int(uid)
    rows = conf_hist(uid)
    lines = ["\U0001F4C8 <b>اتجاه ثقتك أسبوع بأسبوع</b>", ""]
    if not rows:
        lines.append("مفيش تاريخ تقييمات لسه.")
        lines.append("قيّم دروسك: <code>/rate 3 2 4</code>")
        return "\n".join(lines)
    t0 = today()
    buckets = {}
    for r in rows:
        try:
            d = dt.date.fromisoformat(str(r.get("d") or "")[:10])
            sc = int(r.get("s"))
        except (TypeError, ValueError):
            continue
        age = (t0 - d).days
        if age < 0 or age >= 28:
            continue
        w = age // 7
        b = buckets.setdefault(w, [0, 0])
        b[0] += sc
        b[1] += 1
    if not buckets:
        lines.append("التقييمات كلها أقدم من ٤ أسابيع.")
        lines.append("قيّم درس من جديد: <code>/rate 3 2 4</code>")
        return "\n".join(lines)
    names = {0: "الأسبوع ده", 1: "الأسبوع اللي فات",
             2: "قبل أسبوعين", 3: "قبل ٣ أسابيع"}
    prev = None
    for w in range(3, -1, -1):
        b = buckets.get(w)
        if not b:
            continue
        avg = b[0] / float(b[1])
        width = int(round(avg * 2))
        bar = "\u2588" * width
        delta = ""
        if prev is not None:
            diff = avg - prev
            if abs(diff) >= 0.3:
                delta = " \u2191" if diff > 0 else " \u2193"
        lines.append("%s %s <b>%.1f</b>/5%s" % (names.get(w, "أسبوع"), bar, avg, delta))
        prev = avg
    low_now = [r for r in conf_rows(uid) if int(r["score"]) <= 2]
    lines.append("")
    if low_now:
        lines.append("لسه عندك <b>%d</b> درس ثقتك فيهم ضعيفة — <code>/confplan</code>" % len(low_now))
    else:
        lines.append("مفيش درس ثقتك فيه ضعيفة دلوقتي \U0001F44F")
    return "\n".join(lines)


def conf_miss_text(uid, limit=6):
    """مستويات فيها ثقة ضعيفة وأخطاء مفتوحة مع بعض — أولوية المراجعة."""
    uid = int(uid)
    lines = ["\U0001F3AF <b>أولوية المراجعة: ثقة ضعيفة + أخطاء</b>", ""]
    try:
        miss = _all("SELECT level, COUNT(*) AS c FROM mistakes "
                    "WHERE user_id=? AND mastered=0 GROUP BY level", (uid,))
    except Exception:  # noqa: BLE001
        miss = []
    counts = {}
    for r in miss:
        try:
            counts[int(r["level"])] = int(r["c"])
        except (TypeError, ValueError, KeyError):
            continue
    weak = {}
    for r in conf_rows(uid):
        if int(r["score"]) <= 2:
            weak.setdefault(int(r["lv"]), []).append(r)
    if not weak:
        lines.append("مفيش دروس ثقتك فيهم ضعيفة.")
        lines.append("قيّم دروسك: <code>/rate 3 2 4</code>")
        return "\n".join(lines)
    rows = []
    for lv, lessons in weak.items():
        rows.append({"lv": lv, "lessons": lessons, "misses": counts.get(lv, 0)})
    rows.sort(key=lambda r: (-r["misses"], len(r["lessons"])))
    shown = 0
    for r in rows:
        if shown >= limit:
            break
        shown += 1
        head = "مستوى %d — %d درس ثقتك فيه ضعيفة" % (r["lv"], len(r["lessons"]))
        if r["misses"]:
            head += " · <b>%d</b> غلطة مفتوحة" % r["misses"]
        lines.append("")
        lines.append(head)
        for lesson in r["lessons"][:3]:
            lines.append("  • درس %d — %s <code>/lessonrecap %d %d</code>" % (
                lesson["ls"], esc(lesson["t"]), r["lv"], lesson["ls"]))
    with_miss = [r for r in rows if r["misses"]]
    lines.append("")
    if with_miss:
        lines.append("ابدأ بالمستويات اللي فوق — الثقة الضعيفة + الأخطاء مع بعض.")
    else:
        lines.append("مفيش أخطاء مفتوحة في المستويات دي — المراجعة هتثبّت بس.")
    return "\n".join(lines)


async def cmd_conftrend(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    await update.message.reply_text(
        conf_trend_text(update.effective_user.id), reply_markup=_home_kb())


async def cmd_confmiss(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    await update.message.reply_text(
        conf_miss_text(update.effective_user.id), reply_markup=_home_kb())


# --------------------------------------------------- هدف الثقة الأسبوعي
CONF_GOAL_PREFIX = "confgoal:%d"


def conf_goal_get(uid):
    try:
        return max(1, min(20, int(meta_get(CONF_GOAL_PREFIX % int(uid), "3") or 3)))
    except (TypeError, ValueError):
        return 3


def set_conf_goal(uid, value):
    """هدف أسبوعي: كام درس ضعيف تحسّن."""
    uid = int(uid)
    try:
        n = int(str(value).strip())
    except (TypeError, ValueError):
        return False, "اكتب رقم: <code>/confgoal 3</code> — عدد الدروس اللي عايز تحسّنها."
    if n < 1 or n > 20:
        return False, "الهدف من 1 لـ 20 درس."
    meta_set(CONF_GOAL_PREFIX % uid, str(n))
    return True, "\u2705 هدفك: تحسّن <b>%d</b> درس في الثقة." % n


def conf_goal_stats(uid):
    """كام درس كان ضعيف في آخر 30 يوم واتحسن، وكام لسه ضعيف."""
    uid = int(uid)
    t0 = today()
    ever_weak = []
    for r in conf_hist(uid):
        try:
            d = dt.date.fromisoformat(str(r.get("d") or "")[:10])
            sc = int(r.get("s"))
            lvn = int(r.get("lv"))
            lsn = int(r.get("ls"))
        except (TypeError, ValueError):
            continue
        if (t0 - d).days > 30 or (t0 - d).days < 0:
            continue
        if sc <= 2:
            k = "%d:%d" % (lvn, lsn)
            if k not in ever_weak:
                ever_weak.append(k)
    now = {"%d:%d" % (r["lv"], r["ls"]): int(r["score"]) for r in conf_rows(uid)}
    improved = [k for k in ever_weak if now.get(k, 0) >= 3]
    still = [k for k in ever_weak if now.get(k, 0) <= 2]
    return {"goal": conf_goal_get(uid), "improved": improved, "still": still}


def conf_goal_text(uid):
    uid = int(uid)
    st = conf_goal_stats(uid)
    goal = st["goal"]
    improved = st["improved"]
    still = st["still"]
    done = len(improved)
    pct = int(round(100.0 * min(done, goal) / goal)) if goal else 0
    lines = ["\U0001F3AF <b>هدف الثقة الأسبوعي</b>", ""]
    lines.append("الهدف: تحسّن <b>%d</b> درس — خلّصت <b>%d</b> (%d%%)" % (goal, done, pct))
    filled = int(round(pct / 10.0))
    lines.append("\u2588" * filled + "\u2591" * (10 - filled))
    if done >= goal:
        lines.append("")
        lines.append("\U0001F389 خلّصت هدفك — <code>/confgoal %d</code> لو عايز ترفعه." % (goal + 1))
    lines.append("")
    if still:
        lines.append("لسه محتاج شغل (%d):" % len(still))
        titles = {"%d:%d" % (r["lv"], r["ls"]): r for r in conf_rows(uid)}
        for k in still[:5]:
            r = titles.get(k)
            if not r:
                continue
            lines.append("• م%d درس %d — %s <code>/lessonrecap %d %d</code>" % (
                r["lv"], r["ls"], esc(r["t"]), r["lv"], r["ls"]))
    else:
        lines.append("مفيش درس ضعيف مسجل في آخر 30 يوم \U0001F44F")
    lines.append("")
    lines.append("غيّر الهدف: <code>/confgoal 5</code> · التقييم: <code>/rate 3 2 4</code>")
    return "\n".join(lines)


async def cmd_confgoal(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    uid = update.effective_user.id
    args = list(getattr(context, "args", None) or [])
    if args:
        ok, msg = set_conf_goal(uid, args[0])
        if not ok:
            await update.message.reply_text(msg, reply_markup=_home_kb())
            return
        await update.message.reply_text(msg + "\n\n" + conf_goal_text(uid),
                                        reply_markup=_home_kb())
        return
    await update.message.reply_text(conf_goal_text(uid), reply_markup=_home_kb())


CONF_N_PREFIX = "confn:%d"


def _conf_notes(uid):
    try:
        raw = meta_get(CONF_N_PREFIX % int(uid), "")
        d = json.loads(raw) if raw else {}
    except (TypeError, ValueError):
        d = {}
    return d if isinstance(d, dict) else {}


def set_conf_lesson_note(uid, lv, lesson, text):
    """الطالب بيكتب سبب إن ثقته في درس ضعيفة."""
    uid = int(uid)
    try:
        lvn = int(str(lv).strip())
        lsn = int(str(lesson).strip())
    except (TypeError, ValueError):
        return False, "الصيغة: <code>/confnote 3 2 مش فاهم الكسور</code>"
    body = " ".join(str(text or "").split())[:200]
    if len(body) < 3:
        return False, "اكتب السبب: <code>/confnote 3 2 مش فاهم الكسور</code>"
    try:
        title, _pts = lesson_points(lvn, lsn)
    except (OSError, ValueError, KeyError, TypeError):
        title = ""
    if not title:
        return False, "مفيش درس رقم %d في مستوى %d." % (lsn, lvn)
    d = _conf_notes(uid)
    d["%d:%d" % (lvn, lsn)] = {"t": body, "d": today().isoformat()}
    meta_set(CONF_N_PREFIX % uid, json.dumps(d, ensure_ascii=False))
    return True, "\u2705 سجلت سبب ضعف ثقتك في \u00ab%s\u00bb." % title


def conf_notes_text(uid):
    uid = int(uid)
    notes = _conf_notes(uid)
    lines = ["\U0001F4DD <b>أسباب ضعف ثقتك</b>", ""]
    if not notes:
        lines.append("لسه ما كتبتش أسباب.")
        lines.append("اكتب: <code>/confnote 3 2 مش فاهم الكسور</code>")
        return "\n".join(lines)
    conf = {"%d:%d" % (r["lv"], r["ls"]): int(r["score"]) for r in conf_rows(uid)}
    shown = 0
    for k, rec in notes.items():
        try:
            lvn, lsn = [int(x) for x in str(k).split(":")[:2]]
        except (TypeError, ValueError):
            continue
        try:
            title, _pts = lesson_points(lvn, lsn)
        except (OSError, ValueError, KeyError, TypeError):
            title = ""
        sc = conf.get(k)
        extra = (" — ثقة %d/5" % sc) if sc else ""
        lines.append("• م%d درس %d — %s%s" % (lvn, lsn, esc(title or ""), extra))
        lines.append("  %s <i>(%s)</i>" % (esc(str((rec or {}).get("t") or "")),
                                          esc(str((rec or {}).get("d") or ""))))
        shown += 1
        if shown >= 12:
            break
    lines.append("")
    lines.append("امسح سبب: <code>/confnote 3 2 -</code>")
    return "\n".join(lines)


def conf_alert_text(limit=10):
    """للمشرف: طلاب ثقتهم نزلت الأسبوع ده أو عندهم دروس ضعيفة كتير."""
    t0 = today()
    rows = []
    try:
        students = _all("SELECT user_id FROM students")
    except Exception:  # noqa: BLE001
        students = []
    for row in students:
        try:
            uid = int(row["user_id"])
        except (TypeError, ValueError):
            continue
        hist = conf_hist(uid)
        if not hist:
            continue
        this_w = []
        last_w = []
        for r in hist:
            try:
                d = dt.date.fromisoformat(str(r.get("d") or "")[:10])
                sc = int(r.get("s"))
            except (TypeError, ValueError):
                continue
            age = (t0 - d).days
            if 0 <= age < 7:
                this_w.append(sc)
            elif 7 <= age < 14:
                last_w.append(sc)
        if not this_w:
            continue
        avg_now = sum(this_w) / float(len(this_w))
        avg_before = (sum(last_w) / float(len(last_w))) if last_w else None
        weak = len([r for r in conf_rows(uid) if int(r["score"]) <= 2])
        drop = (avg_before - avg_now) if avg_before is not None else 0.0
        if drop >= 0.7 or weak >= 4:
            name = str(uid)
            try:
                row_n = _one("SELECT full_name FROM students WHERE user_id=?", (uid,))
                if row_n and row_n["full_name"]:
                    name = str(row_n["full_name"])
            except (KeyError, TypeError, ValueError):
                pass
            rows.append({"uid": uid, "name": name, "now": avg_now,
                         "before": avg_before, "drop": drop, "weak": weak})
    lines = ["\U0001F6A8 <b>ثقة الطلاب — محتاجين متابعة</b>", ""]
    if not rows:
        lines.append("مفيش حد نزلت ثقته الأسبوع ده \U0001F44F")
        return "\n".join(lines)
    rows.sort(key=lambda r: (-r["drop"], -r["weak"]))
    lines.append("طلاب ثقتهم نزلت أو عندهم دروس ضعيفة كتير:")
    lines.append("")
    for r in rows[:limit]:
        bits = []
        if r["before"] is not None:
            bits.append("من %.1f لـ %.1f" % (r["before"], r["now"]))
        else:
            bits.append("%.1f" % r["now"])
        bits.append("%d درس ضعيف" % r["weak"])
        lines.append("• <b>%s</b> — %s · <code>/studentdrill %d</code>"
                     % (esc(str(r["name"])), " · ".join(bits), r["uid"]))
    if len(rows) > limit:
        lines.append("… وفيه %d كمان." % (len(rows) - limit))
    return "\n".join(lines)


async def cmd_confnote(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    uid = update.effective_user.id
    args = list(getattr(context, "args", None) or [])
    kb = _home_kb()
    if len(args) < 2:
        await update.message.reply_text(conf_notes_text(uid), reply_markup=kb)
        return
    lv, lesson = args[0], args[1]
    body = " ".join(args[2:]).strip()
    if body == "-":
        notes = _conf_notes(uid)
        try:
            key = "%d:%d" % (int(lv), int(lesson))
        except (TypeError, ValueError):
            key = None
        if key and key in notes:
            notes.pop(key)
            meta_set(CONF_N_PREFIX % uid, json.dumps(notes, ensure_ascii=False))
            await update.message.reply_text("\U0001F5D1 اتمسح السبب.", reply_markup=kb)
            return
        await update.message.reply_text("مفيش سبب مسجل للدرس ده.", reply_markup=kb)
        return
    ok, msg = set_conf_lesson_note(uid, lv, lesson, body)
    if not ok:
        await update.message.reply_text(msg, reply_markup=kb)
        return
    await update.message.reply_text(msg + "\n\n" + conf_notes_text(uid), reply_markup=kb)


async def cmd_confalert(update: Update, context: ContextTypes.DEFAULT_TYPE):
    u = update.effective_user
    if not is_owner(u.id):
        await update.message.reply_text("الأمر ده للمشرف فقط.")
        return
    await update.message.reply_text(conf_alert_text(), reply_markup=owner_kb())


CONF_PLAN_PREFIX = "confplan_done:%d"


def conf_plan_done_days(uid):
    try:
        raw = meta_get(CONF_PLAN_PREFIX % int(uid), "")
        data = json.loads(raw) if raw else []
    except (TypeError, ValueError):
        data = []
    return [str(x) for x in data] if isinstance(data, list) else []


def conf_plan_done(uid):
    """الطالب بيعلّم مهام النهارده في خطة الثقة كإنها خلصت."""
    uid = int(uid)
    weak = conf_weak_rows(uid, 2)
    if not weak:
        return "مفيش دروس ضعيفة عشان تعلّمها — <code>/confidence</code>"
    done = conf_plan_done_days(uid)
    today_s = today().isoformat()
    if today_s in done:
        return "\u2705 النهارده متسجل خلاص — كمّل بكرة."
    done.append(today_s)
    meta_set(CONF_PLAN_PREFIX % uid, json.dumps(done[-60:], ensure_ascii=False))
    return conf_plan_text(uid)


def conf_kb(uid):
    """أزرار تقييم سريع لأضعف ٣ دروس."""
    rows = []
    for r in conf_weak_rows(uid, 2)[:3]:
        rows.append([InlineKeyboardButton(
            "\U0001F39A م%d درس %d — %s" % (r["lv"], r["ls"], r["t"][:20]),
            callback_data="px:conf:%d:%d" % (r["lv"], r["ls"]))])
    rows.append([InlineKeyboardButton("\U0001F5D3 خطة الثقة", callback_data="px:confplan")])
    rows.append([InlineKeyboardButton("\U0001F3E0 الرئيسية", callback_data="home")])
    return InlineKeyboardMarkup(rows)


def conf_score_kb(lv, ls):
    row1 = [InlineKeyboardButton("%d %s" % (n, CONF_FACES.get(n, "")),
                                 callback_data="px:conf:%d:%d:%d" % (lv, ls, n))
            for n in (1, 2, 3)]
    row2 = [InlineKeyboardButton("%d %s" % (n, CONF_FACES.get(n, "")),
                                 callback_data="px:conf:%d:%d:%d" % (lv, ls, n))
            for n in (4, 5)]
    return InlineKeyboardMarkup([row1, row2,
                                 [InlineKeyboardButton("\U0001F519 رجوع", callback_data="px:confidence")]])


def conf_rate_prompt(uid, lv, ls):
    try:
        title, _pts = lesson_points(int(lv), int(ls))
    except (OSError, ValueError, KeyError, TypeError):
        title = ""
    if not title:
        return conf_text(uid), conf_kb(uid)
    return ("\U0001F39A ثقتك في \u00ab%s\u00bb (م%d درس %d) كام؟" % (esc(title), int(lv), int(ls)),
            conf_score_kb(int(lv), int(ls)))


def conf_clear(uid):
    """يمسح كل تقييمات الثقة (بعد تأكيد)."""
    uid = int(uid)
    rows = conf_rows(uid)
    if not rows:
        return "مفيش تقييمات عشان تمسحها."
    _conf_save(uid, {})
    return ("\U0001F5D1 اتمسحت <b>%d</b> تقييم. ابدأ من جديد: <code>/rate 3 2 4</code>\n"
            "تاريخ تقييماتك لسه محفوظ في <code>/conftrend</code>." % len(rows))


async def cmd_confclear(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    uid = update.effective_user.id
    args = list(getattr(context, "args", None) or [])
    if not args or args[0].strip().lower() not in ("yes", "أكد", "اكد", "تم"):
        await update.message.reply_text(
            "ده هيمسح كل تقييمات الثقة. لو متأكد: <code>/confclear yes</code>",
            reply_markup=_home_kb())
        return
    await update.message.reply_text(conf_clear(uid), reply_markup=conf_kb(uid))


CONF_PROMPT_PREFIX = "confprompt:%d"
CONF_PROMPT_SENT = "confprompt_sent:%d"


def conf_prompt_on(uid):
    return str(meta_get(CONF_PROMPT_PREFIX % int(uid), "1")) != "0"


def set_conf_prompt(uid, value):
    """الطالب بيقفل/يشغّل سؤال التقييم بعد الدرس."""
    uid = int(uid)
    raw = str(value or "").strip().lower()
    if raw in ("on", "1", "شغل", "تشغيل", "yes"):
        meta_set(CONF_PROMPT_PREFIX % uid, "1")
        return True, ("\u2705 اتشغّل — هسألك تقيّم ثقتك بعد الدرس "
                      "(مرة واحدة في اليوم).")
    if raw in ("off", "0", "قفل", "اطفي", "no"):
        meta_set(CONF_PROMPT_PREFIX % uid, "0")
        return True, "\U0001F515 اتقفل سؤال التقييم."
    return False, "اكتب <code>/confprompt on</code> أو <code>off</code>."


def conf_prompt_targets():
    """طلاب خلّصوا درس النهارده ولسه ما قيّموهوش — مرة واحدة في اليوم."""
    day = today().isoformat()
    out = []
    try:
        rows = _all("SELECT user_id, last_level, last_lesson FROM students")
    except Exception:  # noqa: BLE001
        rows = []
    for row in rows:
        try:
            uid = int(row["user_id"])
            lv = int(row["last_level"] or 1)
            ls = int(row["last_lesson"] or 1)
        except (TypeError, ValueError, KeyError):
            continue
        if not conf_prompt_on(uid):
            continue
        if str(meta_get(CONF_PROMPT_SENT % uid, "")) == day:
            continue
        if "%d:%d" % (lv, ls) in _conf_map(uid):
            continue
        if in_quiet(uid) or blocked_reason(uid):
            continue
        try:
            title, _pts = lesson_points(lv, ls)
        except (OSError, ValueError, KeyError, TypeError):
            title = ""
        if not title:
            continue
        meta_set(CONF_PROMPT_SENT % uid, day)
        text = ("\U0001F39A خلّصت \u00ab%s\u00bb (م%d درس %d)؟\n"
                "قيّم ثقتك فيه:" % (esc(title), lv, ls))
        kb = InlineKeyboardMarkup([[
            InlineKeyboardButton("%d %s" % (n, CONF_FACES.get(n, "")),
                                 callback_data="px:conf:%d:%d:%d" % (lv, ls, n))
            for n in (1, 2, 3)],
            [InlineKeyboardButton("%d %s" % (n, CONF_FACES.get(n, "")),
                                  callback_data="px:conf:%d:%d:%d" % (lv, ls, n))
             for n in (4, 5)],
            [InlineKeyboardButton("\U0001F515 بلاش السؤال ده", callback_data="px:confoff")]])
        out.append((uid, text, kb))
    return out


async def cmd_confprompt(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    uid = update.effective_user.id
    args = list(getattr(context, "args", None) or [])
    if args:
        ok, msg = set_conf_prompt(uid, args[0])
        await update.message.reply_text(msg, reply_markup=_home_kb())
        return
    state = "شغال ✅" if conf_prompt_on(uid) else "مقفول \U0001F515"
    await update.message.reply_text(
        "\U0001F39A <b>سؤال التقييم بعد الدرس</b>\n\n"
        "الحالة: <b>%s</b>\n\nهسألك مرة واحدة في اليوم تقيّم ثقتك في الدرس اللي خلّصته.\n"
        "تشغله: <code>/confprompt on</code> · تقفله: <code>/confprompt off</code>" % state,
        reply_markup=_home_kb())


def conf_week_text(uid):
    """حصيلة ثقتك آخر ٧ أيام: كام تقييم، المتوسط، اللي اتحسن واللي نزل."""
    uid = int(uid)
    t0 = today()
    hist = []
    for r in conf_hist(uid):
        try:
            d = dt.date.fromisoformat(str(r.get("d") or "")[:10])
            sc = int(r.get("s"))
            lvn = int(r.get("lv"))
            lsn = int(r.get("ls"))
        except (TypeError, ValueError):
            continue
        age = (t0 - d).days
        if 0 <= age < 7:
            hist.append({"d": d, "s": sc, "lv": lvn, "ls": lsn})
    lines = ["\U0001F4C5 <b>حصيلة ثقتك آخر ٧ أيام</b>", ""]
    if not hist:
        lines.append("مفيش تقييمات الأسبوع ده.")
        lines.append("قيّم درس خلصته: <code>/rate 3 2 4</code>")
        return "\n".join(lines)
    avg = sum(r["s"] for r in hist) / float(len(hist))
    lessons = {"%d:%d" % (r["lv"], r["ls"]) for r in hist}
    lines.append("قيّمت <b>%d</b> مرة على <b>%d</b> درس · متوسط <b>%.1f</b>/5"
                 % (len(hist), len(lessons), avg))
    now = {"%d:%d" % (r["lv"], r["ls"]): int(r["score"]) for r in conf_rows(uid)}
    first = {}
    for r in sorted(hist, key=lambda x: x["d"]):
        k = "%d:%d" % (r["lv"], r["ls"])
        first.setdefault(k, r["s"])
    improved = [k for k, s0 in first.items() if s0 <= 2 and now.get(k, 0) >= 3]
    declined = [k for k, s0 in first.items() if s0 >= 4 and now.get(k, 0) <= 2]
    lines.append("")
    if improved:
        lines.append("\u2b06\ufe0f اتحسن: <b>%d</b> درس" % len(improved))
    if declined:
        lines.append("\u2b07\ufe0f نزل: <b>%d</b> درس — راجعهم الأول" % len(declined))
    if not improved and not declined:
        lines.append("مفيش تغيير كبير — كمّل تقييم بعد كل درس.")
    low = [r for r in conf_rows(uid) if int(r["score"]) <= 2]
    if low:
        lines.append("")
        lines.append("لسه ضعيف: " + " · ".join(
            "م%d درس %d" % (r["lv"], r["ls"]) for r in low[:4]))
        lines.append("خطة: <code>/confplan</code>")
    return "\n".join(lines)


async def cmd_confweek(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    await update.message.reply_text(
        conf_week_text(update.effective_user.id), reply_markup=conf_kb(update.effective_user.id))


def conf_best_rows(uid, days=30):
    """دروس كانت ثقتك فيها ضعيفة وبقت كويسة — نجاحات حقيقية."""
    uid = int(uid)
    t0 = today()
    first = {}
    for r in conf_hist(uid):
        try:
            d = dt.date.fromisoformat(str(r.get("d") or "")[:10])
            sc = int(r.get("s"))
            lvn = int(r.get("lv"))
            lsn = int(r.get("ls"))
        except (TypeError, ValueError):
            continue
        if (t0 - d).days > days or (t0 - d).days < 0:
            continue
        k = "%d:%d" % (lvn, lsn)
        if k not in first or d < first[k][0]:
            first[k] = (d, sc)
    now = {"%d:%d" % (r["lv"], r["ls"]): int(r["score"]) for r in conf_rows(uid)}
    out = []
    for k, (d, sc0) in first.items():
        now_sc = now.get(k)
        if sc0 <= 2 and now_sc is not None and now_sc >= 3:
            try:
                lvn, lsn = [int(x) for x in k.split(":")[:2]]
                title, _pts = lesson_points(lvn, lsn)
            except (OSError, ValueError, KeyError, TypeError):
                continue
            out.append({"lv": lvn, "ls": lsn, "t": title or "", "was": sc0,
                        "now": now_sc, "d": d.isoformat()})
    out.sort(key=lambda r: (r["now"] - r["was"], r["d"]), reverse=True)
    return out


def conf_best_text(uid):
    uid = int(uid)
    rows = conf_best_rows(uid)
    lines = ["\U0001F31F <b>دروس ثقتك اتحسنت</b>", ""]
    if not rows:
        lines.append("لسه مفيش درس اتحسن مسجل.")
        lines.append("قيّم درس ضعيف، راجعه، وبعدين قيّمه تاني — الفرق هيظهر هنا.")
        lines.append("")
        lines.append("<code>/confplan</code> · <code>/rate 3 2 4</code>")
        return "\n".join(lines)
    lines.append("عندك <b>%d</b> درس اتحسن في آخر 30 يوم \U0001F44F" % len(rows))
    lines.append("")
    for r in rows[:8]:
        lines.append("• م%d درس %d — %s · من <b>%d</b>/5 لـ <b>%d</b>/5"
                     % (r["lv"], r["ls"], esc(r["t"]), r["was"], r["now"]))
    if len(rows) > 8:
        lines.append("… وفيه <b>%d</b> كمان." % (len(rows) - 8))
    lines.append("")
    lines.append("كمّل: <code>/confplan</code> · <code>/conftrend</code>")
    return "\n".join(lines)


async def cmd_confbest(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    uid = update.effective_user.id
    await update.message.reply_text(conf_best_text(uid), reply_markup=conf_kb(uid))


def log_path():
    return os.environ.get("LOG_PATH", "/tmp/qureo_bot.log")


def log_tail_text(limit=8):
    """آخر التحذيرات والأخطاء من ملف اللوج — للمشرف."""
    path = log_path()
    lines = ["\U0001F6E0 <b>آخر أخطاء السيرفر</b>", ""]
    if not os.path.exists(path):
        lines.append("مفيش ملف لوج على السيرفر (<code>%s</code>)." % esc(path))
        return "\n".join(lines)
    try:
        size = os.path.getsize(path)
        mtime = dt.datetime.fromtimestamp(os.path.getmtime(path)).strftime("%Y-%m-%d %H:%M")
        with open(path, encoding="utf-8", errors="replace") as fh:
            tail = fh.readlines()[-500:]
    except OSError as exc:
        lines.append("مش قادر أقرا اللوج: <code>%s</code>" % esc(type(exc).__name__))
        return "\n".join(lines)
    errs = [ln.rstrip() for ln in tail if " ERROR " in ln or " CRITICAL " in ln]
    warns = [ln.rstrip() for ln in tail if " WARNING " in ln]
    tb = [ln.rstrip() for ln in tail if ln.lstrip().startswith("Traceback")]
    lines.append("الملف: <b>%d</b> كيلوبايت · آخر تعديل: %s" % (int(size / 1024) + 1, mtime))
    lines.append("أخطاء: <b>%d</b> · تحذيرات: <b>%d</b> · Traceback: <b>%d</b>"
                 % (len(errs), len(warns), len(tb)))
    if not errs and not warns:
        lines.append("")
        lines.append("مفيش أخطاء ولا تحذيرات في آخر 500 سطر \U0001F44F")
        return "\n".join(lines)
    lines.append("")
    if errs:
        lines.append("<b>آخر الأخطاء:</b>")
        for ln in errs[-limit:]:
            lines.append("• <code>%s</code>" % esc(clip(ln, 150)))
    elif warns:
        lines.append("<b>آخر التحذيرات:</b>")
        for ln in warns[-limit:]:
            lines.append("• <code>%s</code>" % esc(clip(ln, 150)))
    return "\n".join(lines)


async def cmd_ownererrors(update: Update, context: ContextTypes.DEFAULT_TYPE):
    u = update.effective_user
    if not is_owner(u.id):
        await update.message.reply_text("الأمر ده للمشرف فقط.")
        return
    await update.message.reply_text(log_tail_text(), reply_markup=owner_kb())


def _file_age_min(path):
    try:
        return int((time.time() - os.path.getmtime(path)) // 60)
    except OSError:
        return None


def _uptime_text(seconds):
    seconds = max(0, int(seconds))
    days, rest = divmod(seconds, 86400)
    hours, rest = divmod(rest, 3600)
    mins = rest // 60
    if days:
        return "%d يوم و%d ساعة" % (days, hours)
    if hours:
        return "%d ساعة و%d دقيقة" % (hours, mins)
    return "%d دقيقة" % max(1, mins)


def ops_text():
    """لوحة تشغيل للمشرف: البوت شغال من إمتى، البصمة، اللوج، الداتابيز."""
    lines = ["\U0001F6E0 <b>حالة التشغيل</b>", ""]
    try:
        import bot as _bot
        start = float(getattr(_bot, "START_TS", 0) or 0)
    except Exception:  # noqa: BLE001
        start = 0.0
    if start:
        lines.append("شغال من: <b>%s</b>" % _uptime_text(time.time() - start))
    hb_age = _file_age_min(os.environ.get("HEARTBEAT_PATH", "/tmp/bot_alive"))
    if hb_age is None:
        lines.append("البصمة: <b>مش موجودة</b> \u26a0\ufe0f")
    elif hb_age <= 5:
        lines.append("البصمة: <b>حديثة</b> (من %d دقيقة) \u2705" % hb_age)
    else:
        lines.append("البصمة: <b>قديمة</b> (من %d دقيقة) \u26a0\ufe0f" % hb_age)
    try:
        db_size = os.path.getsize(str(db.DB_PATH)) if hasattr(db, "DB_PATH") else 0
    except OSError:
        db_size = 0
    lines.append("الداتابيز: <b>%.1f</b> ميجا" % (db_size / 1048576.0))
    logf = log_path()
    if os.path.exists(logf):
        try:
            size = os.path.getsize(logf)
            with open(logf, encoding="utf-8", errors="replace") as fh:
                tail = fh.readlines()[-500:]
            errs = len([ln for ln in tail if " ERROR " in ln or " CRITICAL " in ln])
            lines.append("اللوج: <b>%d</b> كيلو · <b>%d</b> خطأ في آخر 500 سطر"
                         % (int(size / 1024) + 1, errs))
        except OSError:
            lines.append("اللوج: مش قادر أقراه")
    else:
        lines.append("اللوج: مفيش ملف لسه")
    try:
        n_students = int(_scalar("SELECT COUNT(*) FROM students") or 0)
        n_today = int(_scalar("SELECT COUNT(*) FROM students WHERE last_active=?",
                              (today().isoformat(),)) or 0)
        lines.append("الطلاب: <b>%d</b> · نشطين النهارده: <b>%d</b>" % (n_students, n_today))
    except Exception:  # noqa: BLE001
        pass
    lines.append("")
    lines.append("تفاصيل الأخطاء: <code>/ownererrors</code>")
    return "\n".join(lines)


async def cmd_ops(update: Update, context: ContextTypes.DEFAULT_TYPE):
    u = update.effective_user
    if not is_owner(u.id):
        await update.message.reply_text("الأمر ده للمشرف فقط.")
        return
    await update.message.reply_text(ops_text(), reply_markup=owner_kb())


KIT_PREFIX = "examkit:%d"
KIT_DEFAULT = ["كارنيه/بطاقة الامتحان", "أقلام + أستيك", "آلة حاسبة (لو مسموحة)",
               "مياه", "ساعة", "مراجعة سريعة قبل الدخول"]


def kit_items(uid):
    """عناصر شنطة الامتحان: [{"t": نص, "done": bool}]."""
    uid = int(uid)
    try:
        raw = meta_get(KIT_PREFIX % uid, "")
        data = json.loads(raw) if raw else []
    except (TypeError, ValueError):
        data = []
    if not isinstance(data, list) or not data:
        return [{"t": t, "done": False} for t in KIT_DEFAULT]
    out = []
    for it in data:
        if isinstance(it, dict) and str(it.get("t") or "").strip():
            out.append({"t": str(it["t"])[:80], "done": bool(it.get("done"))})
    return out


def kit_save(uid, items):
    meta_set(KIT_PREFIX % int(uid), json.dumps(items[-30:], ensure_ascii=False))


def kit_text(uid):
    uid = int(uid)
    items = kit_items(uid)
    done = len([it for it in items if it["done"]])
    lines = ["\U0001F392 <b>شنطة الامتحان</b>", ""]
    exams = [e for e in level_exams(uid) if int(e.get("days") or 0) >= 0]
    if exams:
        e = exams[0]
        when = ("النهارده" if e["days"] == 0
                else ("بكرة" if e["days"] == 1 else "بعد %d يوم" % e["days"]))
        lines.append("امتحان مستوى %d — %s (%s)" % (e["lv"], when, e["date"]))
        _meta = exam_meta_line(uid, e["lv"])
        if _meta:
            lines.append("\U0001F4CD " + _meta)
    else:
        lines.append("مفيش امتحان متسجل — <code>/examdate 3 2027-01-10</code>")
    lines.append("جاهز: <b>%d</b> من <b>%d</b>" % (done, len(items)))
    bar_filled = int(round(10.0 * done / len(items))) if items else 0
    lines.append("\u2588" * bar_filled + "\u2591" * (10 - bar_filled))
    lines.append("")
    for i, it in enumerate(items, 1):
        mark = "\u2705" if it["done"] else "\u2b1c"
        lines.append("%s %d. %s" % (mark, i, esc(it["t"])))
    lines.append("")
    if done == len(items):
        lines.append("كله جاهز \U0001F44F — نام بدري واصحى بدري.")
    else:
        lines.append("علّم اللي جهزته: <code>/examkit done 1</code>")
    lines.append("زود حاجة: <code>/examkit add كوباية شاي</code> · صفّر: <code>/examkit reset</code>")
    return "\n".join(lines)


def kit_add(uid, text):
    body = " ".join(str(text or "").split())[:80]
    if len(body) < 2:
        return False, "اكتب الحاجة: <code>/examkit add كوباية شاي</code>"
    items = kit_items(uid)
    if any(it["t"] == body for it in items):
        return False, "الحاجة دي موجودة في الشنطة خلاص."
    items.append({"t": body, "done": False})
    kit_save(uid, items)
    return True, "\u2705 اتضافت: %s" % esc(body)


def kit_done(uid, number):
    items = kit_items(uid)
    try:
        idx = int(str(number).strip()) - 1
    except (TypeError, ValueError):
        return False, "اكتب رقم العنصر: <code>/examkit done 2</code>"
    if idx < 0 or idx >= len(items):
        return False, "مفيش عنصر بالرقم ده (عندك %d)." % len(items)
    items[idx]["done"] = not items[idx]["done"]
    kit_save(uid, items)
    state = "اتعلّم ✅" if items[idx]["done"] else "اتشال ⬜"
    return True, "%s — %s" % (state, esc(items[idx]["t"]))


def kit_reset(uid):
    kit_save(uid, [{"t": t, "done": False} for t in KIT_DEFAULT])
    return "\u267b\ufe0f رجّعت شنطة الامتحان للعناصر الافتراضية."


async def cmd_examkit(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    uid = update.effective_user.id
    args = list(getattr(context, "args", None) or [])
    sub = (args[0].strip().lower() if args else "")
    if sub in ("add", "ضيف"):
        ok, msg = kit_add(uid, " ".join(args[1:]))
        await update.message.reply_text(msg if not ok else msg + "\n\n" + kit_text(uid),
                                        reply_markup=_home_kb())
        return
    if sub in ("done", "تم"):
        ok, msg = kit_done(uid, args[1] if len(args) > 1 else "")
        await update.message.reply_text(msg if not ok else msg + "\n\n" + kit_text(uid),
                                        reply_markup=_home_kb())
        return
    if sub in ("reset", "صفّر"):
        await update.message.reply_text(kit_reset(uid) + "\n\n" + kit_text(uid),
                                        reply_markup=_home_kb())
        return
    await update.message.reply_text(kit_text(uid), reply_markup=_home_kb())


def class_kit_text():
    """للمشرف: مين شنطة امتحانه جاهزة قبل أقرب امتحان."""
    rows = []
    try:
        students = _all("SELECT user_id FROM students")
    except Exception:  # noqa: BLE001
        students = []
    for row in students:
        try:
            uid = int(row["user_id"])
        except (TypeError, ValueError):
            continue
        d = exam_date(uid)
        if not d:
            continue
        left = (d - today()).days
        if left < 0 or left > 14:
            continue
        items = kit_items(uid)
        done = len([it for it in items if it["done"]])
        name = str(uid)
        try:
            row_n = _one("SELECT full_name FROM students WHERE user_id=?", (uid,))
            if row_n and row_n["full_name"]:
                name = str(row_n["full_name"])
        except Exception:  # noqa: BLE001
            pass
        rows.append({"uid": uid, "name": name, "left": left, "done": done,
                     "total": len(items)})
    lines = ["\U0001F392 <b>شنطة الامتحان — الفصل</b>", ""]
    if not rows:
        lines.append("مفيش امتحانات خلال أسبوعين.")
        return "\n".join(lines)
    rows.sort(key=lambda r: (r["left"], r["done"] - r["total"]))
    ready = [r for r in rows if r["done"] == r["total"]]
    lines.append("طلاب عندهم امتحان خلال أسبوعين: <b>%d</b> · شنطتهم كاملة: <b>%d</b>"
                 % (len(rows), len(ready)))
    lines.append("")
    for r in rows[:10]:
        when = ("النهارده" if r["left"] == 0
                else ("بكرة" if r["left"] == 1 else "بعد %d يوم" % r["left"]))
        mark = "\u2705" if r["done"] == r["total"] else "\u26a0\ufe0f"
        lines.append("%s <b>%s</b> — %s · %d/%d" % (
            mark, esc(r["name"]), when, r["done"], r["total"]))
    if len(rows) > 10:
        lines.append("… وفيه <b>%d</b> كمان." % (len(rows) - 10))
    lines.append("")
    lines.append("تذكير الطلاب: <code>/examkit</code> عندهم.")
    return "\n".join(lines)


async def cmd_classkit(update: Update, context: ContextTypes.DEFAULT_TYPE):
    u = update.effective_user
    if not is_owner(u.id):
        await update.message.reply_text("الأمر ده للمشرف فقط.")
        return
    await update.message.reply_text(class_kit_text(), reply_markup=owner_kb())


def kit_missing(uid):
    """العناصر اللي لسه ما اتعلّمتش في شنطة الامتحان."""
    return [it["t"] for it in kit_items(uid) if not it["done"]]


def kit_check_text(uid):
    """فحص سريع: الشنطة جاهزة ولا ناقصة إيه."""
    uid = int(uid)
    items = kit_items(uid)
    missing = kit_missing(uid)
    done = len(items) - len(missing)
    lines = ["\U0001F50D <b>فحص شنطة الامتحان</b>", ""]
    lines.append("جاهز: <b>%d</b> من <b>%d</b>" % (done, len(items)))
    if not missing:
        lines.append("")
        lines.append("كل حاجة موجودة \u2705 — <code>/examkit</code> لو عايز تزوّد.")
        return "\n".join(lines)
    lines.append("")
    lines.append("ناقص:")
    for t in missing[:8]:
        lines.append("\u2b1c %s" % esc(t))
    if len(missing) > 8:
        lines.append("… و%d كمان." % (len(missing) - 8))
    lines.append("")
    lines.append("علّم اللي جهزته: <code>/examkit done 1</code>")
    return "\n".join(lines)


def kit_reminder_targets(now=None):
    """تذكير مسائي بالشنطة قبل الامتحان بيوم — مرة واحدة في اليوم."""
    now = now or now_local()
    if now.hour < 18:
        return []
    day = today().isoformat()
    out = []
    try:
        rows = _all("SELECT user_id FROM registrations")
    except Exception:  # noqa: BLE001
        rows = []
    for row in rows:
        try:
            uid = int(row["user_id"])
        except (TypeError, ValueError):
            continue
        d = exam_date(uid)
        if not d:
            continue
        if (d - today()).days != 1:
            continue
        missing = kit_missing(uid)
        if not missing:
            continue
        if str(meta_get("kitremind:%d" % uid, "")) == day:
            continue
        if in_quiet(uid) or blocked_reason(uid):
            continue
        meta_set("kitremind:%d" % uid, day)
        text = ("\U0001F392 <b>امتحانك بكرة</b> — شنطتك ناقصة <b>%d</b> حاجة:\n%s\n\n"
                "<code>/examkit</code> جهّزها الليلة، ومتنمش متأخر."
                % (len(missing), "\n".join("\u2b1c " + esc(t) for t in missing[:6])))
        out.append((uid, text))
    return out


async def cmd_kitcheck(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    await update.message.reply_text(
        kit_check_text(update.effective_user.id), reply_markup=_home_kb())


EXAMMETA_PREFIX = "exammeta:%d"


def exam_meta(uid, lv=None):
    """معلومات امتحان المستوى: {"time": "09:00", "place": "قاعة 3"}."""
    try:
        raw = meta_get(EXAMMETA_PREFIX % int(uid), "")
        data = json.loads(raw) if raw else {}
    except (TypeError, ValueError):
        data = {}
    if not isinstance(data, dict):
        data = {}
    if lv is None:
        return data
    try:
        rec = data.get(str(int(lv))) or {}
    except (TypeError, ValueError):
        return {}
    return rec if isinstance(rec, dict) else {}


def _exam_meta_save(uid, data):
    meta_set(EXAMMETA_PREFIX % int(uid), json.dumps(data, ensure_ascii=False))


def set_exam_time(uid, lv, value):
    uid = int(uid)
    try:
        lvn = int(str(lv).strip())
    except (TypeError, ValueError):
        return False, "اكتب: <code>/examtime 3 09:00</code>"
    raw = str(value or "").strip()
    if raw.lower() in ("clear", "امسح", "-"):
        data = exam_meta(uid)
        rec = data.get(str(lvn)) or {}
        rec.pop("time", None)
        if rec:
            data[str(lvn)] = rec
        else:
            data.pop(str(lvn), None)
        _exam_meta_save(uid, data)
        return True, "\U0001F5D1 اتمسح وقت امتحان مستوى %d." % lvn
    m = re.match(r"^(\d{1,2})[:.](\d{2})$", raw)
    if not m:
        return False, "اكتب الوقت كده: <code>/examtime 3 09:00</code>"
    hh, mm = int(m.group(1)), int(m.group(2))
    if hh > 23 or mm > 59:
        return False, "الوقت غلط — الساعة من 0 لـ 23 والدقايق من 0 لـ 59."
    data = exam_meta(uid)
    rec = data.get(str(lvn)) or {}
    rec["time"] = "%02d:%02d" % (hh, mm)
    data[str(lvn)] = rec
    _exam_meta_save(uid, data)
    return True, "\u2705 وقت امتحان مستوى %d: <b>%02d:%02d</b>" % (lvn, hh, mm)


def set_exam_place(uid, lv, value):
    uid = int(uid)
    try:
        lvn = int(str(lv).strip())
    except (TypeError, ValueError):
        return False, "اكتب: <code>/examplace 3 قاعة 3</code>"
    body = " ".join(str(value or "").split())[:60]
    data = exam_meta(uid)
    if body.lower() in ("clear", "امسح", "-"):
        rec = data.get(str(lvn)) or {}
        rec.pop("place", None)
        if rec:
            data[str(lvn)] = rec
        else:
            data.pop(str(lvn), None)
        _exam_meta_save(uid, data)
        return True, "\U0001F5D1 اتمسح مكان امتحان مستوى %d." % lvn
    if len(body) < 2:
        return False, "اكتب المكان: <code>/examplace 3 قاعة 3</code>"
    rec = data.get(str(lvn)) or {}
    rec["place"] = body
    data[str(lvn)] = rec
    _exam_meta_save(uid, data)
    return True, "\u2705 مكان امتحان مستوى %d: <b>%s</b>" % (lvn, esc(body))


def exam_meta_line(uid, lv):
    """سطر مختصر بوقت ومكان الامتحان (أو فاضي)."""
    rec = exam_meta(uid, lv)
    bits = []
    if rec.get("time"):
        bits.append("الساعة <b>%s</b>" % esc(str(rec["time"])))
    if rec.get("place"):
        bits.append("في <b>%s</b>" % esc(str(rec["place"])))
    return " · ".join(bits)


def exam_meta_text(uid):
    """كل مواعيد وأماكن امتحاناتك المسجلة."""
    data = exam_meta(uid)
    lines = ["📍 <b>مواعيد وأماكن امتحاناتك</b>", ""]
    if not data:
        lines.append("لسه ما سجلتش حاجة.")
        lines.append("")
        lines.append("<code>/examtime 3 09:00</code> · <code>/examplace 3 قاعة 3</code>")
        return "\n".join(lines)
    for k in sorted(data, key=lambda x: int(x) if str(x).isdigit() else 0):
        rec = data.get(k) or {}
        bits = []
        if rec.get("time"):
            bits.append("الساعة <b>%s</b>" % esc(str(rec["time"])))
        if rec.get("place"):
            bits.append("في <b>%s</b>" % esc(str(rec["place"])))
        lines.append("• مستوى %s — %s" % (k, " · ".join(bits) or "مفيش تفاصيل"))
    lines.append("")
    lines.append("غيّر: <code>/examtime 3 10:30</code> · <code>/examplace 3 قاعة 5</code>")
    return "\n".join(lines)


async def cmd_examtime(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    args = list(getattr(context, "args", None) or [])
    if len(args) < 2:
        await update.message.reply_text(exam_meta_text(update.effective_user.id),
                                        reply_markup=_home_kb())
        return
    ok, msg = set_exam_time(update.effective_user.id, args[0], args[1])
    await update.message.reply_text(msg, reply_markup=_home_kb())


async def cmd_examplace(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    args = list(getattr(context, "args", None) or [])
    if len(args) < 2:
        await update.message.reply_text(
            "الصيغة: <code>/examplace 3 قاعة 3</code> — مستوى والمكان.",
            reply_markup=_home_kb())
        return
    ok, msg = set_exam_place(update.effective_user.id, args[0], " ".join(args[1:]))
    await update.message.reply_text(msg, reply_markup=_home_kb())


def exam_done(uid, lv):
    """الطالب خلّص امتحان مستوى: نشيل الموعد، نصفّر الشنطة، ونطلب النتيجة."""
    uid = int(uid)
    try:
        lvn = int(str(lv).strip())
    except (TypeError, ValueError):
        return False, "اكتب: <code>/examdone 3</code> — رقم المستوى اللي امتحنته."
    exams = {int(e["lv"]): e for e in level_exams(uid)}
    if lvn not in exams:
        return False, "مفيش موعد امتحان مسجل لمستوى %d — <code>/examdate %d 2027-01-10</code>" % (
            lvn, lvn)
    set_level_exam(uid, lvn, "clear")
    kit_reset(uid)
    data = exam_meta(uid)
    data.pop(str(lvn), None)
    _exam_meta_save(uid, data)
    return True, (
        "\U0001F389 خلّصت امتحان مستوى %d — شلت الموعد وصفّرت الشنطة.\n\n"
        "سجّل نتيجتك عشان نعرف مستواك: <code>/realexam %d الدرجة المجموع</code>\n"
        "أو شوف جاهزيتك للمستوى اللي بعده: <code>/levelready %d</code>" % (lvn, lvn, lvn + 1))


async def cmd_examdone(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    args = list(getattr(context, "args", None) or [])
    if not args:
        await update.message.reply_text(
            "اكتب رقم المستوى: <code>/examdone 3</code>", reply_markup=_home_kb())
        return
    ok, msg = exam_done(update.effective_user.id, args[0])
    await update.message.reply_text(msg, reply_markup=_home_kb())


def exam_warm(uid, lv):
    """تسخين قبل الامتحان: أهم الأخطاء المفتوحة في المستوى + الأيام الفاضلة."""
    uid = int(uid)
    try:
        lvn = int(str(lv).strip())
    except (TypeError, ValueError):
        return False, "اكتب: <code>/examwarm 3</code> · رقم المستوى."
    days = None
    for e in level_exams(uid):
        if int(e["lv"]) == lvn:
            days = int(e["days"])
            break
    sheet = mistakes_sheet(uid, lvn, limit=5) or []
    lines = ["\U0001F525 <b>تسخين امتحان مستوى %d</b>" % lvn, ""]
    if days is None:
        lines.append("مفيش موعد مسجل · <code>/examdate %d 2027-01-10</code>" % lvn)
    elif days < 0:
        lines.append("الموعد فات من %d يوم · حدد موعد جديد: <code>/examdate %d 2027-01-10</code>"
                     % (abs(days), lvn))
    elif days == 0:
        lines.append("الامتحان النهارده · راجع الأخطاء دي بس وخلاص.")
    elif days == 1:
        lines.append("الامتحان بكرة · جولة سريعة على الأخطاء دي.")
    else:
        lines.append("فاضل <b>%d</b> يوم على الامتحان." % days)
    lines.append("")
    if not sheet:
        lines.append("مفيش أخطاء مفتوحة في المستوى ده · جاهز \u2705")
        lines.append("جرّب امتحان محاكاة: <code>/mocklevel %d</code>" % lvn)
        return True, "\n".join(lines)
    lines.append("<b>أهم %d أخطاء تراجعها:</b>" % len(sheet))
    for i, r in enumerate(sheet, 1):
        q = str(r.get("q") or "").strip()
        if len(q) > 70:
            q = q[:67] + "\u2026"
        lines.append("%d) %s <i>(%d مرة)</i>" % (i, q or ("سؤال %s" % r.get("qidx")),
                                                 int(r.get("hits") or 1)))
    lines.append("")
    lines.append("التفاصيل: <code>/mistakesheet %d</code>" % lvn)
    lines.append("وبعدها محاكاة: <code>/mocklevel %d</code>" % lvn)
    return True, "\n".join(lines)


async def cmd_examwarm(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    args = list(getattr(context, "args", None) or [])
    if not args:
        await update.message.reply_text(
            "اكتب رقم المستوى: <code>/examwarm 3</code>", reply_markup=_home_kb())
        return
    ok, msg = exam_warm(update.effective_user.id, args[0])
    await update.message.reply_text(msg, reply_markup=_home_kb())


def exam_check(uid, lv):
    """تشيك ليست قبل الامتحان: الموعد والوقت والمكان والشنطة والأخطاء والمحاكاة."""
    uid = int(uid)
    try:
        lvn = int(str(lv).strip())
    except (TypeError, ValueError):
        return False, "اكتب: <code>/examcheck 3</code> · رقم المستوى."
    days = None
    for e in level_exams(uid):
        if int(e["lv"]) == lvn:
            days = int(e["days"])
            break
    meta = exam_meta(uid, lvn) or {}
    kit = kit_items(uid)
    kit_missing = [it.get("t") for it in kit if not it.get("done")]
    miss = mistakes_sheet(uid, lvn, limit=50) or []
    mocks = mock_history(uid, limit=20) or []
    rows = [
        ("الموعد محدد", days is not None and days >= 0, "/examdate %d 2027-01-10" % lvn),
        ("الوقت", bool(str(meta.get("time") or "").strip()), "/examtime %d 09:00" % lvn),
        ("المكان", bool(str(meta.get("place") or "").strip()), "/examplace %d قاعة 3" % lvn),
        ("الشنطة كاملة", not kit_missing, "/kitcheck"),
        ("الأخطاء اتقفلت", not miss, "/mistakesheet %d" % lvn),
        ("امتحان محاكاة", bool(mocks), "/mocklevel %d" % lvn),
    ]
    ready = len([r for r in rows if r[1]])
    pct = int(round(100.0 * ready / len(rows)))
    lines = ["\u2705 <b>تشيك ليست امتحان مستوى %d</b> · %d%%" % (lvn, pct), ""]
    if days is not None and days >= 0:
        lines.append("فاضل <b>%d</b> يوم." % days)
        lines.append("")
    for name, ok, fix in rows:
        if ok:
            lines.append("\u2705 %s" % name)
        else:
            lines.append("\u26A0\uFE0F %s · <code>%s</code>" % (name, fix))
    if kit_missing:
        lines.append("")
        lines.append("ناقص في الشنطة: %s" % "، ".join([str(x) for x in kit_missing[:5]]))
    if pct == 100:
        lines.append("")
        lines.append("كله تمام · توكل على الله \U0001F4AA")
    return True, "\n".join(lines)


async def cmd_examcheck(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    args = list(getattr(context, "args", None) or [])
    if not args:
        await update.message.reply_text(
            "اكتب رقم المستوى: <code>/examcheck 3</code>", reply_markup=_home_kb())
        return
    ok, msg = exam_check(update.effective_user.id, args[0])
    await update.message.reply_text(msg, reply_markup=_home_kb())


def exam_retake(uid, lv=None):
    """خطة إعادة امتحان مستوى جبت فيه أقل من ٦٠٪."""
    uid = int(uid)
    rows = real_exams(uid)
    if not rows:
        return False, ("مسجلتش درجة امتحان حقيقي لسه.\n"
                       "سجّلها: <code>/realexam 2 17/20</code>")
    picks = []
    for r in rows:
        try:
            total = float(r["total"] or 0)
            score = float(r["score"] or 0)
        except (TypeError, ValueError):
            continue
        if total <= 0:
            continue
        pct = 100.0 * score / total
        if pct < 60.0:
            picks.append({"lv": int(r["level"]), "pct": pct,
                          "score": score, "total": total})
    if lv is not None:
        try:
            want = int(str(lv).strip())
        except (TypeError, ValueError):
            return False, "اكتب: <code>/examretake 3</code>"
        picks = [p for p in picks if p["lv"] == want]
        if not picks:
            return False, "مفيش نتيجة أقل من ٦٠٪ مسجلة للمستوى %d." % want
    if not picks:
        return True, ("✅ مفيش مستوى محتاج إعادة، كل نتايجك ٦٠٪ أو أكتر.\n"
                      "لو عايز تتمرن: <code>/mocklevel 1</code>")
    picks.sort(key=lambda r: r["pct"])
    dates = {int(e["lv"]): e for e in level_exams(uid)}
    lines = ["\U0001F501 <b>خطة إعادة الامتحان</b>", ""]
    for p in picks[:3]:
        lvn = p["lv"]
        miss = mistakes_sheet(uid, lvn, limit=50) or []
        acc = practice_accuracy(uid, lvn)
        lines.append("<b>مستوى %d</b>: جبت %d%%" % (lvn, int(round(p["pct"]))))
        if acc is not None:
            lines.append("  🎯 دقة تمرينك: %d%%" % int(round(acc)))
        lines.append("  ✏️ أخطاء مفتوحة: <b>%d</b>" % len(miss))
        e = dates.get(lvn)
        if e and int(e["days"]) >= 0:
            lines.append("  📅 موعد الإعادة: %s (فاضل %d يوم)" % (str(e["date"])[:10], int(e["days"])))
        else:
            lines.append("  📅 مفيش موعد إعادة، حدده: <code>/examdate %d 2027-02-01</code>" % lvn)
        lines.append("  ابدأ: <code>/examwarm %d</code> · <code>/examcheck %d</code>" % (lvn, lvn))
        lines.append("")
    lines.append("سجّل درجة الإعادة بـ <code>/realexam</code>.")
    return True, "\n".join(lines)


async def cmd_examretake(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    args = list(getattr(context, "args", None) or [])
    ok, msg = exam_retake(update.effective_user.id, args[0] if args else None)
    await update.message.reply_text(msg, reply_markup=_home_kb())


def parent_report_file(uid):
    """تقرير الأسبوع للأهل كملف نصي جاهز للإرسال."""
    uid = int(uid)
    try:
        body = parent_report_text(uid)
    except Exception:  # noqa: BLE001
        body = ""
    body = str(body or "").strip()
    if not body:
        return None, "معرفتش أجهّز التقرير، جرّب تاني."
    head = "تقرير الأسبوع، %s" % str(today())
    text = head + "\n" + "=" * 26 + "\n\n" + body + "\n"
    name = "parent_week.txt"
    path = CERT_DIR / ("parent_week_%d" % uid)
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    except Exception:  # noqa: BLE001
        return None, "معرفتش أجهّز الملف، جرّب تاني."
    return str(path), name


async def cmd_parentfile(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    path, info = parent_report_file(update.effective_user.id)
    if not path:
        await update.message.reply_text(info, reply_markup=_home_kb())
        return
    try:
        await update.message.reply_document(document=open(path, "rb"), filename=info,
                                           caption="👨‍👩‍👦 تقرير الأسبوع جاهز، ابعته لأهلك.")
        return
    except TelegramError:
        pass
    await update.message.reply_text("مش قادر أبعت الملف دلوقتي، جرّب تاني.",
                                    reply_markup=_home_kb())


def exam_rank(uid, lv):
    """ترتيبك في نتيجة امتحان مستوى بين كل اللي امتحنوه."""
    uid = int(uid)
    try:
        lvn = int(str(lv).strip())
    except (TypeError, ValueError):
        return False, "اكتب: <code>/examrank 3</code> · رقم المستوى."
    rows = _all("SELECT user_id, score, total FROM px_realexam WHERE level=?", (lvn,))
    if not rows:
        return False, "مفيش نتايج مسجلة للمستوى %d لسه." % lvn
    pcts = []
    mine = None
    for r in rows:
        try:
            total = float(r["total"] or 0)
            score = float(r["score"] or 0)
        except (TypeError, ValueError):
            continue
        if total <= 0:
            continue
        pct = 100.0 * score / total
        pcts.append((int(r["user_id"]), pct))
        if int(r["user_id"]) == uid:
            mine = pct
    if mine is None:
        return False, ("مسجلتش نتيجتك في المستوى %d.\n"
                       "سجّلها: <code>/realexam %d 17/20</code>" % (lvn, lvn))
    pcts.sort(key=lambda x: -x[1])
    rank = 0
    for i, (u, _p) in enumerate(pcts, 1):
        if u == uid:
            rank = i
            break
    avg = sum(p for _u, p in pcts) / float(len(pcts))
    best = pcts[0][1]
    lines = ["\U0001F3C1 <b>ترتيبك في امتحان مستوى %d</b>" % lvn, ""]
    lines.append("نتيجتك: <b>%d%%</b>" % int(round(mine)))
    lines.append("ترتيبك: <b>%d</b> من %d" % (rank, len(pcts)))
    lines.append("متوسط اللي امتحنوا: %d%%" % int(round(avg)))
    if rank > 1:
        above = pcts[rank - 2][1]
        lines.append("اللي فوقك فرق <b>%d</b> نقطة." % int(round(above - mine)) if above > mine
                     else "اللي فوقك بنفس نتيجتك.")
    else:
        lines.append("أنت الأول \U0001F947")
    lines.append("أعلى نتيجة: %d%%" % int(round(best)))
    if mine >= avg:
        lines.append("")
        lines.append("فوق المتوسط بـ %d نقطة \u2705" % int(round(mine - avg)))
    else:
        lines.append("")
        lines.append("تحت المتوسط بـ %d نقطة، راجع <code>/examwarm %d</code>"
                     % (int(round(avg - mine)), lvn))
    return True, "\n".join(lines)


async def cmd_examrank(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    args = list(getattr(context, "args", None) or [])
    if not args:
        await update.message.reply_text(
            "اكتب رقم المستوى: <code>/examrank 3</code>", reply_markup=_home_kb())
        return
    ok, msg = exam_rank(update.effective_user.id, args[0])
    await update.message.reply_text(msg, reply_markup=_home_kb())


def acc_drop(uid, days=7):
    """دقة أسئلة لمستها آخر أسبوع مقابل الأقدم، لكل مستوى."""
    uid = int(uid)
    try:
        span = max(1, int(days))
    except (TypeError, ValueError):
        span = 7
    since = (today() - dt.timedelta(days=span)).isoformat()
    rows = _all("SELECT level, correct, answered_at FROM quiz_answers WHERE user_id=?", (uid,))
    recent, old = {}, {}
    for r in rows:
        try:
            lv = int(r["level"])
        except (TypeError, ValueError):
            continue
        c = 1 if int(r["correct"] or 0) else 0
        at = str(r["answered_at"] or "")[:10]
        bucket = recent if at >= since else old
        cell = bucket.setdefault(lv, [0, 0])
        cell[0] += 1
        cell[1] += c
    out = []
    for lv in sorted(set(list(recent) + list(old))):
        rn, rc = recent.get(lv, [0, 0])
        on, oc = old.get(lv, [0, 0])
        rp = (100.0 * rc / rn) if rn else None
        op = (100.0 * oc / on) if on else None
        delta = (rp - op) if (rp is not None and op is not None) else None
        out.append({"lv": lv, "rn": rn, "rp": rp, "on": on, "op": op, "delta": delta})
    out.sort(key=lambda r: (r["delta"] if r["delta"] is not None else 999))
    return out


def acc_drop_text(uid, days=7):
    rows = acc_drop(uid, days)
    lines = ["\U0001F4C9 <b>دقة تمرينك: آخر %d يوم مقابل الأقدم</b>" % int(days), ""]
    live = [r for r in rows if r["delta"] is not None]
    if not live:
        lines.append("محتاج تمرين في آخر %d يوم وتمرين أقدم عشان أقارن." % int(days))
        lines.append("")
        lines.append("ابدأ: <code>/quizleft</code>")
        return "\n".join(lines)
    for r in live:
        arrow = "⬇️" if r["delta"] <= -5 else ("⬆️" if r["delta"] >= 5 else "➖")
        lines.append("%s <b>مستوى %d</b>: %d%% دلوقتي (من %d سؤال) · كان %d%% · %s%d"
                     % (arrow, r["lv"], int(round(r["rp"])), r["rn"],
                        int(round(r["op"])), "" if r["delta"] >= 0 else "-",
                        int(round(abs(r["delta"])))))
    worst = live[0]
    if worst["delta"] <= -10:
        lines.append("")
        lines.append("أكبر نزول في مستوى %d · راجع أخطاءه: <code>/mistakesheet %d</code>"
                     % (worst["lv"], worst["lv"]))
    else:
        lines.append("")
        lines.append("مفيش نزول كبير، كمّل بنفس الوتيرة \u2705")
    return "\n".join(lines)


async def cmd_accdrop(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    args = list(getattr(context, "args", None) or [])
    await update.message.reply_text(
        acc_drop_text(update.effective_user.id, args[0] if args else 7),
        reply_markup=_home_kb())


def help_lines() -> str:
    return (
        "\n<b>الجديد:</b>\n"
        "/daily تحدي اليوم (٥ أسئلة + XP)\n"
        "/mock امتحان محاكاة ١٠ أسئلة في ١٠ دقايق\n"
        "/cards بطاقات مراجعة بالتكرار المتباعد\n"
        "/freeze حماية السلسلة (تجميد)\n"
        "/week تقرير آخر ٧ أيام\n"
        "/league البطولة الأسبوعية\n"
        "/cert شهادات الإتمام\n"
        "/exam 2026-12-31 وضع الامتحان وخطة الأيام الباقية\n"
        "/examplan خطة مراجعة يوم بيوم لحد الامتحان (و done تعلّم النهارده)\n"
        "/homework الواجبات المطلوبة منك وتقدمك فيها\n"
        "/invite لينك دعوة صحابك\n"
        "/goal هدف الأسبوع\n"
        "/code تحدي كود\n"
        "/weak تحليل أخطائك وتدريب مركّز\n"
        "/search كلمة بحث في كل الدروس\n"
        "/mystats كل أرقامك في رسالة واحدة\n"
        "/quiet 23:00-08:00 ساعات هدوء من غير إشعارات\n"
        "/focus جلسة مذاكرة بمؤقت (٢٥/٤٥/٦٠ دقيقة + XP)\n"
        "/badges أوسمتك اللي كسبتها\n"
        "/weekplan خطة الأسبوع بالأيام\n"
        "/chart تقدمك آخر ٧ أيام في صورة\n"
        "/compare الأسبوع ده مقابل اللي فات\n"
        "/sprint تحدي الستين ثانية (أسئلة سريعة)\n"
        "/board ترتيب الطلاب النهارده\n"
        "/dgoal 40 هدفك اليومي من النقاط\n"
        "/ready جاهزيتك للامتحان\n"
        "/map خريطة مذاكرتك آخر ٤ أسابيع\n"        "/mmock محاكاة من أخطائك (و start تبدأ)\n"
        "/nightplan خطة ٤٠ دقيقة لليلة الامتحان\n"
        "/comeback خطة رجوع بعد انقطاع\n"        "/oldmistakes أخطاء مفتوحة من أكتر من ٧ أيام (و start تحلها)\n"
        "/levelgap الدروس اللي لسه ما فتحتهاش في المستويات\n"
        "/classhours (للمشرف) أحسن ساعات مذاكرة الفصل\n"        "/mockdiff آخر محاكاة مقابل اللي قبلها\n"
        "/qotdboard (للمشرف) مين جاوب سؤال اليوم\n"        "/qotdstreak سلسلة سؤال اليوم\n"
        "/hardtopics أصعب الأسئلة عليك\n"        "/levelready جاهزيتك لشهادة كل مستوى\n"
        "/topmissed (للمشرف) أصعب أسئلة الفصل\n"        "/classstreak سلسلة نشاط الفصل\n"
        "/studentweek (للمشرف) نشاط الطلاب آخر أسبوع\n"        "/dailyweek تحدي اليوم آخر ٧ أيام\n"
        "/certboard (للمشرف) شهادات الفصل\n"        "/mockstreak سلسلة المحاكاة اليومية\n"
        "/assignboard (للمشرف) حالة الواجبات\n"        "/qotdreview مراجعة سؤال إمبارح وليه\n"
        "/certnext أقرب شهادة ليك\n"        "/xpneed فاضل كام نقطة للترتيب الأعلى\n"
        "/qotdtop ترتيب الفصل في سؤال اليوم\n"        "/qotdmissed الأيام اللي فوّتت فيها سؤال اليوم\n"        "/dueltop أبطال التحديات في الفصل\n"
        "/srsdays مراجعة بطاقاتك يوم بيوم\n"        "/parentnote رسالة جاهزة لأهلك عن أسبوعك\n"
        "/qotdarchive أسئلة سؤال اليوم وإجاباتها آخر ٧ أيام\n"        "/xpboard ترتيب نقاط الأسبوع\n"
        "/levelstats (للمشرف) دقة الفصل لكل مستوى\n"        "/mycerts شهاداتك وأكوادها\n"
        "/srsacc دقة بطاقات المراجعة لكل مستوى\n"        "/focusdays دقايق تركيزك يوم بيوم\n"
        "/streakgoal هدف سلسلة أيامك\n"        "/myxp نقاطك النهارده وترتيبك\n"
        "/classready (للمشرف) جاهزية الفصل للامتحان\n"        "/leagueweek بطولة الأسبوع: نقاطك دلوقتي وقد إيه الشهر اللي فات\n"
        "/assignlate (للمشرف) مين لسه ما خلّصش كل واجب\n"        "/myfeedback الاقتراحات اللي بعتها\n"
        "/myplace نتيجة اختبار تحديد مستواك\n"        "/weekday دقة إجاباتك في كل يوم من أيام الأسبوع\n"        "/ranketa توقع إمتى توصل الرتبة اللي بعدها\n"        "/pace سرعتك في المنهج وإمتى تخلصه\n"        "/fixgoal هدفك في إصلاح الأخطاء (و /fixgoal 6 تحدده)\n"        "/exreview تمارين علّمت عليها «محتاج مراجعة»\n"        "/exreviewdone خلّصت مراجعة تمرين (مثال: /exreviewdone 3 2 1)\n"        "/exreviewclear امسح كل علامات المراجعة في مستوى (بتأكيد)\n"        "/projectfile نزّل كود مشروع كملف (مثال: /projectfile لعبة٣)\n"        "/projectdup انسخ مشروع باسم جديد (مثال: /projectdup لعبة٣ لعبة٤)\n"        "/classprojects (للمشرف) مين بيكتب كود في المحرر\n"        "/mocknotes ملاحظاتك على المحاكاة السابقة\n"        "/reasonclear امسح سبب غلطة (مثال: /reasonclear 3 5)\n"        "/exnotesfile نزّل ملاحظات التمارين كملف (مثال: /exnotesfile 3)\n"        "/myweek حصيلة أسبوعك: إجابات ومحاكاة وبطاقات\n"        "/mistakesheetfile نزّل ورقة أخطاء مستوى كملف (مثال: /mistakesheetfile 3)\n"        "/lessonnotesfile نزّل ملاحظات الدروس كملف (مثال: /lessonnotesfile 3)\n"        "/projectsfile نزّل كل كود مشاريعك في ملف واحد\n"        "/latenight بتذاكر امتى في اليوم — والسهر بالليل\n"        "/classnotes (للمشرف) ملاحظات الفصل: مين بيكتب ومين لأ\n"        "/cardhint تلميح على بطاقة مراجعة (مثال: /cardhint 3 5 افتكر إن ٢+٢)\n"        "/cardhints تلميحاتك على البطاقات\n"        "/levelnotes كل ملاحظاتك في مستوى (دروس وتمارين وأخطاء)\n"        "/certname غيّر الاسم اللي بيظهر على شهاداتك\n"        "/mistakenotes أسبابك وملاحظاتك على أخطاء مستوى\n"        "/planhealth خطة المراجعة ماشية في وقتها ولا متأخرة\n"        "/srslapses البطاقات اللي بتنساها كل مرة\n"        "/savestreak أنقذ سلسلتك قبل نص الليل\n"        "/repeatwrong الأسئلة اللي غلطت فيها أكتر من مرة\n"        "/newstudents (للمشرف) الطلاب الجدد وتقدمهم\n"        "/focusdrop جلسات التركيز اللي بتلغيها\n"        "/placeboard (للمشرف) نتايج تحديد المستوى للفصل\n"        "/leaguehistory نقاطك أسبوع بأسبوع\n"        "/referrals (للمشرف) مين بيجيب طلاب بالدعوات\n"        "/srsdeck نضج بطاقاتك: جديد ومتعلم ومتقن\n"        "/classdigest (للمشرف) ملخص الفصل الأسبوعي\n"        "/certqueue (للمشرف) مين قريب من شهادة\n"        "/goals كل أهدافك وحالتها\n"        "/qotdweek سؤال اليوم أسبوع بأسبوع\n"        "/mistakewin أخطاء ظهرت مقابل اللي اتصححت\n"        "/duelweek مبارزاتك الأسبوع ده\n"        "/focusbest أحسن ساعة بتذاكر فيها\n"        "/lessonstreak أيام ورا بعض بتفتح فيها دروس جديدة\n"        "/savedcheck المحفوظات اللي لسه بتغلط فيها\n"        "/weakmock محاكاة من أضعف مستوياتك\n"        "/mockblank الأسئلة اللي بتسيبها فاضية في المحاكاة\n"        "/mocknote ملاحظة على آخر محاكاة (إيه اللي ضيّع الدرجة)\n"        "/mockdel امسح آخر محاكاة اتسجلت غلط\n"        "/mockagain أعِد آخر محاكاة بنفس الأسئلة\n"        "/challenge تحدي شخصي ٣ أيام (مثال: /challenge 30)\n"        "/classweak (للمشرف) أضعف مستويات الفصل\n"        "/sprintstats تاريخ تحدي الستين ثانية\n"        "/xpbreakdown نقاطك جاية منين\n"        "/mocklevel دقتك في المحاكاة لكل مستوى\n"        "/journey رحلتك من أول يوم لحد النهارده\n"        "/classconfused (للمشرف) أسئلة الفصل بتغلط فيها\n"        "/studentdrill (للمشرف) أضعف مستويات طالب معين\n"        "/tip خطوتك الجاية دلوقتي\n"        "/mockgoal هدف المحاكاة الأسبوعي (مثال: /mockgoal 3)\n"        "/classquest تحدي الفصل بالإجابات الصح\n"        "/homeworkpace هل هتلحق الواجب في وقته\n"        "/classpairs شركاء المراجعة (شريك بنفس أضعف مستوى)\n"        "/pairweek أسبوعك مقابل أسبوع شريكك\n"        "/mocktarget هدفك في المحاكاة (مثال: /mocktarget 80)\n"        "/livequiz (للمشرف) مسابقة الفصل الحيّة — /livequiz 3 تبدأ، /livequiz end تقفل\n"        "/answer جاوب سؤال في المسابقة: /answer 1 B\n"        "/mistakenote اكتب سبب غلطتك على السؤال نفسه\n"        "/mistakesheet ورقة مراجعة أخطاء مستوى (مثال: /mistakesheet 3)\n"        "/mistakedel امسح غلطة اتسجلت غلط (مثال: /mistakedel 3 5)\n"        "/certcheck اتأكد من شهادة برمزها (مثال: /certcheck QR-3-ABCDE)\n"        "/certget نزّل صورة شهادة من رمزها\n"        "/exnote ملاحظة على تمرين (مثال: /exnote 3 2 1 راجع الخطوة ٢)\n"        "/exnotes ملاحظاتك على تمارين مستوى\n"        "/exnotedel امسح ملاحظة تمرين\n"        "/exnotefind دوّر في ملاحظات التمارين (مثال: /exnotefind كسر)\n"        "/lessonnote ملاحظتك على درس (مثال: /lessonnote 3 2 راجع المثال)\n"        "/lessonnotesheet ورقة ملاحظاتك في مستوى\n"        "/srsadd ضيف غلطاتك لبطاقات المراجعة (mock أو mistakes)\n"        "/workload حمولة الأيام الجاية: بطاقات ودروس\n"        "/examday ورقة قبل امتحان مستوى (مثال: /examday 3)\n"        "/lessonnotedel امسح ملاحظة درس\n"        "/noteedit عدّل ملاحظة درس (مثال: /noteedit 3 2 نص جديد)\n"        "/notefind دوّر في ملاحظاتك (مثال: /notefind كسر)\n"        "/srsremove شيل بطاقة من المراجعة\n"        "/attend (للمشرف) ابدأ حضور الحصة — /attend end تقفله\n"        "/here سجل حضورك بكود الحصة\n"        "/attendhistory سجل الحضور\n"        "/lessonreview دروس مستحقة المراجعة (و /lessonreview done 2 3)\n"        "/attendrisk (للمشرف) حضور أقل من ٧٠٪\n"        "/question اسأل المشرف سؤال (ومن غير كلام تشوف ردودك)\n"        "/questions (للمشرف) أسئلة الطلاب المستنية\n"        "/answerq (للمشرف) ارد على سؤال: /answerq 3 ردك\n"        "/myanswers ردود المشرف على أسئلتك\n"        "/notebook نزّل ملاحظاتك في ملف\n"        "/qstats (للمشرف) حِمل أسئلة الطلاب\n"        "/studentcard (للمشرف) كارت طالب: حضور وأسئلة ومراجعة\n"        "/attendsummary (للمشرف) الحضور أسبوع بأسبوع\n"        "/qreminder (للمشرف) أسئلة مستنية رد من زمان\n"        "/health فحص سريع للبوت\n"        "/classexport (للمشرف) نزّل بيانات الفصل\n"        "/classidle (للمشرف) طلاب مش دخلوا من كذا يوم\n"        "/parentweekly تقرير أهلك الأسبوعي (on/off)\n"        "/classmonth (للمشرف) ملخص الفصل في آخر ٣٠ يوم\n"        "/lessonmap خريطة دروس مستوى (مثال: /lessonmap 2)\n"        "/examdate مواعيد امتحانات المستويات (/examdate 3 2027-01-10)\n"        "/attendauto (للمشرف) اقفل الحضور اللي فات وقته\n"        "/levelplan خطة مستوى قبل امتحانه (مثال: /levelplan 3)\n"        "/classexams (للمشرف) تقويم امتحانات الفصل\n"        "/attendboard ترتيب الفصل في الحضور\n"        "/examremind تنبيه يومي قبل امتحانك (on/off)\n"        "/lessonrecap ملخص درس (مثال: /lessonrecap 2 3)\n"        "/recapqueue ملخص الدروس اللي فتحتها الأسبوع ده\n"        "/exprogress تقدّم تمارين مستوى درس درس (مثال: /exprogress 2)\n"
        "/exqueue الدروس اللي فتحتها وفيها تمارين ناقصة\n"
        "/mistakereason حدد سبب غلطتك (مثال: /mistakereason 3 5 نسيت)\n"
        "/reasonstats أسباب أخطائك وأكترها\n"
        "/reasonsheet ورقة أخطائك مرتّبة بالسبب\n"
        "/rate قيّم ثقتك في درس (/rate 3 2 4)\n"
        "/confidence دروس ثقتك فيها ضعيفة\n"
        "/confboard (للمشرف) ثقة الفصل في الدروس\n"
        "/confplan خطة مراجعة الدروس اللي ثقتك فيها ضعيفة\n"
        "/examconf ثقتك في دروس الامتحان الجاي\n"
        "/conftrend اتجاه ثقتك أسبوع بأسبوع\n"
        "/confmiss أولوية المراجعة: ثقة ضعيفة + أخطاء\n"
        "/confgoal هدف أسبوعي لتحسين ثقتك في الدروس\n"
        "/confnote اكتب سبب ضعف ثقتك في درس (/confnote 3 2 مش فاهم)\n"
        "/confalert (للمشرف) طلاب ثقتهم نزلت الأسبوع ده\n"
        "/confclear امسح كل تقييمات ثقتك (/confclear yes)\n"
        "/confprompt سؤال التقييم بعد الدرس (on/off)\n"
        "/confweek حصيلة ثقتك آخر ٧ أيام\n"
        "/confbest دروس ثقتك اتحسنت\n"
        "/ownererrors (للمشرف) آخر أخطاء السيرفر\n"
        "/ops (للمشرف) حالة التشغيل والبصمة واللوج\n"
        "/examkit شنطة الامتحان (add / done / reset)\n"
        "/classkit (للمشرف) شنطة الامتحان لكل طالب\n"
        "/kitcheck فحص سريع: ناقص إيه في شنطتك\n"
        "/examtime وقت امتحان مستوى (/examtime 3 09:00)\n"
        "/examplace مكان امتحان مستوى (/examplace 3 قاعة 3)\n"
        "/examdone خلّصت امتحان مستوى (/examdone 3)\n"
        "/examwarm تسخين قبل الامتحان (/examwarm 3)\n"
        "/examcheck تشيك ليست قبل الامتحان (/examcheck 3)\n"
        "/examretake خطة إعادة امتحان مستوى (/examretake 3)\n"
        "/examrank ترتيبك في امتحان مستوى (/examrank 3)\n"
        "/accdrop دقة تمرينك آخر أسبوع مقابل الأقدم (/accdrop)\n"
        "/parentfile تقرير الأسبوع للأهل كملف (/parentfile)\n"
        "/reasonall حدد سبب لكل أخطاء مستوى (مثال: /reasonall 2 نسيت)\n"
        "/answerstreak سلسلة إجاباتك الصح\n"
        "/reasonlevel أسباب أخطائك لكل مستوى\n"
        "/practice افتح تمرين درس مباشرة (مثال: /practice 2 3)\n"
        "/acctrend دقتك أسبوع بأسبوع\n"
        "/typeacc دقتك في أسئلة الاختيار مقابل أسئلة الكود\n"
        "/coverage تغطيتك لمستوى: دروس وتمارين وأسئلة\n"
        "/hint تلميح تمرين (مثال: /hint 2 3)\n"
        "/solution الحل المرجعي لتمرين (مثال: /solution 2 3)\n"
        "/exercises تمارين درس بحالتها (مثال: /exercises 2 3)\n"
        "/quizleft أسئلة المستوى اللي لسه ما جاوبتهاش\n"
        "/myprojects مشاريعك في المحرر\n"
        "/projectinfo تفاصيل مشروع (مثال: /projectinfo لعبتي)\n"
        "/datacheck فحص بياناتك من صفوف قديمة\n"
        "/dataclean امسح الصفوف اللي بتشاور على محتوى مش موجود\n"
        "/projectstats حصيلة مشاريعك في المحرر\n"
        "/studentdata (للمشرف) فحص بيانات طالب معيّن\n"
        "/projectlast آخر مشروع شغلت عليه\n"
        "/exhints كل تلميحات تمارين درس (مثال: /exhints 2 3)\n"
        "/missfind دوّر في أخطائك (مثال: /missfind while)\n"
        "/exfind دوّر في تمارين كل المستويات (مثال: /exfind array)\n"
        "/projectrename غيّر اسم مشروع (مثال: /projectrename لعبتي لعبة٢)\n"
        "/projectdel امسح مشروع بالاسم (مثال: /projectdel لعبة٢)\n"
        "/projectnew ابدأ مشروع جديد (مثال: /projectnew لعبة٣ javascript)\n"
        "/projectcode شوف كود مشروع (مثال: /projectcode لعبة٣)\n"
        "/duels تحدياتك المفتوحة\n"
        "/streakwarn (للمشرف) سلاسل الطلاب في الخطر\n"
        "/duel تحدي صديق بكود — /duel ABCDE للانضمام\n"
        "/levels فهرس المستويات وتقدمك\n"
        "/suggest اقتراحك للمشرف\n"
        "/next هبدأ بإيه دلوقتي\n"
        "/class مكانك بين زمايلك\n"
        "/place اختبار تحديد المستوى\n"
        "/month تقرير الشهر\n"
        "/ranks رتبتك ومسار الرتب\n"
        "/report دقتك في كل مستوى\n"
        "/note 3 ملاحظتك — سجّل ملاحظة على مستوى\n"
        "/parent تقرير جاهز تبعته لأهلك\n"
        "/myexport ملف JSON بكل تقدمك\n"
        "/remindme 19:30 تذكير يومي بالوقت اللي تحبه\n"
        "/offline سجّل مذاكرة برّه البوت (مثال: /offline 3 45)\n"
        "/offlinestats وقتك برّه البوت لكل مستوى (مثال: /offlinestats 30)\n"
        "/offlinegoal هدفك الأسبوعي برّه البوت (مثال: /offlinegoal 300)\n"
        "/offlinedel امسح آخر تسجيل مذاكرة برّه البوت\n"
        "/sleep سجّل ساعات نومك (مثال: /sleep 7.5)\n"
        "/remindpreview شوف شكل تذكيرك اليومي\n"
        "/reflectprompt سؤال تأمل الأسبوع\n"
        "/sleepplan وقت النوم المناسب (مثال: /sleepplan 06:30)\n"
        "/classsleep (للمشرف) نوم الفصل\n"
        "/offlinestreak سلسلة أيام مذاكرتك برّه البوت\n"
        "/weekstart حصيلة أسبوعك اللي فات وأهداف الجديد\n"
        "/classreflect (للمشرف) مين كتب تأمل الأسبوع\n"
        "/searchall بحث في الدروس والملاحظات والأخطاء مرة واحدة\n"
        "/cardgoal هدف بطاقاتك اليومي (مثال: /cardgoal 10)\n"
        "/classcards (للمشرف) بطاقات الفصل المتأخرة\n"
        "/duelrematch أعِد تحدي بنفس الأسئلة (مثال: /duelrematch ABCDE)\n"
        "/reflect تأملك الأسبوعي (و /reflections تشوف اللي فات)\n"
        "/reflectstreak سلسلة أسابيع تأملك\n"
        "/parentmonth تقرير أهلك عن آخر ٣٠ يوم\n"
        "/sleepexam نومك قبل الامتحان\n"
        "/offlineadd سجّل كذا جلسة مرة واحدة (مثال: /offlineadd 3:45, 4:30)\n"
        "/offlinetopics أكتر حاجة بتذاكرها برّه البوت\n"
        "/cardsoffline راجعت كام بطاقة برّه البوت (مثال: /cardsoffline 5)\n"
        "/sleepmiss الليالي اللي مسجلتش فيها نوم\n"
        "/reviewsheet نزّل ورقة بطاقاتك المستحقة للمراجعة\n"
        "/sleepbest نومك حسب يوم الأسبوع\n"
        "/sleepgoal هدف ساعات نومك (مثال: /sleepgoal 7.5)\n"
        "/sleeptrend نومك يوم بيوم (مثال: /sleeptrend 14)\n"
        "/focusgoal هدف التركيز اليومي بالدقايق (مثال: /focusgoal 60)\n"
        "/exampaper نزّل ورقة امتحان من أضعف مستوياتك\n"
        "/classoffline (للمشرف) مذاكرة الفصل برّه البوت\n"
        "/timebalance ميزان وقتك جوه البوت وبرّه (مثال: /timebalance 30)\n"
        "/offlinesheet نزّل سجل مذاكرتك برّه البوت كملف\n"
    )


# --------------------------------------------------- دقة إجاباتك حسب يوم الأسبوع
ANSWER_KINDS = ("daily_answer", "srs_answer", "qotd", "drill_answer")


def _answer_ok(kind, data) -> bool:
    """الإجابة صح ولا غلط حسب نوع الحدث المخزّن في px_events."""
    d = str(data or "").strip().lower()
    if str(kind) == "drill_answer":
        return d == "1"
    return d.endswith("ok")


def weekday_stats(uid, days=28):
    """دقة إجاباتك حسب يوم الأسبوع (٠ = الاثنين) — آخر ٢٨ يوم."""
    uid = int(uid)
    span = max(7, int(days))
    start = today() - dt.timedelta(days=span - 1)
    d0, _d1 = day_bounds(start)
    buckets = {}
    for r in _all(
            "SELECT ts, kind, data FROM px_events WHERE user_id=? AND ts>=? "
            "AND kind IN ('daily_answer','srs_answer','qotd','drill_answer')", (uid, d0)):
        day = _local_day_of(str(r.get("ts") or ""))
        if not day:
            continue
        b = buckets.setdefault(day.weekday(), [0, 0])
        b[1] += 1
        if _answer_ok(str(r.get("kind") or ""), r.get("data")):
            b[0] += 1
    out = []
    for wd in range(7):
        ok, n = buckets.get(wd, [0, 0])
        out.append({"wd": wd, "name": WEEKDAYS_AR[wd], "ok": int(ok), "n": int(n),
                    "pct": int(round(100.0 * ok / n)) if n else None})
    return out


def weekday_best(rows, min_answers=5):
    """(أحسن يوم، أضعف يوم) من غير الأيام اللي إجاباتها أقل من الحد."""
    have = [r for r in rows if r["n"] >= int(min_answers) and r["pct"] is not None]
    if not have:
        return None, None
    best = max(have, key=lambda r: (r["pct"], r["n"]))
    worst = min(have, key=lambda r: (r["pct"], -r["n"]))
    return best, worst


def weekday_text(uid, days=28):
    rows = weekday_stats(uid, days)
    total = sum(r["n"] for r in rows)
    lines = ["📅 <b>إجاباتك حسب يوم الأسبوع</b> — آخر %d يوم" % int(days), ""]
    if not total:
        lines.append("مفيش إجابات مسجلة لسه.")
        lines.append("")
        lines.append("ابدأ بـ <code>/daily</code> أو <code>/cards</code> وأنا أحسبلك أحسن يوم فيك.")
        return "\n".join(lines)
    for r in rows:
        if not r["n"]:
            lines.append("• %s — مفيش إجابات" % r["name"])
            continue
        lines.append("• %s — %s <b>%d%%</b> (%d إجابة)"
                     % (r["name"], bar(r["pct"]), r["pct"], r["n"]))
    lines.append("")
    lines.append("إجمالي إجاباتك: <b>%d</b>" % total)
    best, worst = weekday_best(rows)
    if best:
        lines.append("🏆 أحسن يوم: <b>%s</b> بدقة %d%%" % (best["name"], best["pct"]))
        if worst and worst["wd"] != best["wd"] and (best["pct"] - worst["pct"]) >= 10:
            lines.append("⚠️ أضعف يوم: <b>%s</b> بدقة %d%%" % (worst["name"], worst["pct"]))
            lines.append("خطّط المراجعة التقيلة في «%s»، وسيب «%s» للبطاقات السهلة."
                         % (best["name"], worst["name"]))
        else:
            lines.append("💡 أداءك متوازن على أيام الأسبوع — كمّل بنفس النظام.")
    else:
        lines.append("💡 محتاج ٥ إجابات على الأقل في اليوم عشان أحكم — كمّل شوية.")
    return "\n".join(lines)


# --------------------------------------------------- توقع الرتبة من سرعة نقاطك
def xp_per_day(uid, days=14):
    """نقاط XP يوم بيوم من سجل الأحداث."""
    uid = int(uid)
    span = max(1, int(days))
    start = today() - dt.timedelta(days=span - 1)
    d0, _d1 = day_bounds(start)
    per = {}
    for r in _all("SELECT ts, data FROM px_events WHERE user_id=? AND kind='xp' AND ts>=?",
                  (uid, d0)):
        day = _local_day_of(str(r.get("ts") or ""))
        if not day:
            continue
        try:
            v = int(str(r.get("data") or "").rsplit(":", 1)[-1])
        except ValueError:
            continue
        k = day.isoformat()
        per[k] = per.get(k, 0) + v
    total = sum(per.values())
    return {"days": span, "total": total, "active_days": len(per),
            "avg": total / float(span), "per": per}


def rank_eta(uid, days=14):
    """رتبتك الحالية، فاضل كام XP، وبسرعة إيه هتوصل اللي بعدها وإمتى."""
    uid = int(uid)
    row = _one("SELECT xp FROM students WHERE user_id=?", (uid,)) or {}
    xp = int(row.get("xp") or 0)
    name, nxt = rank_of(xp)
    rate = xp_per_day(uid, days)
    left = max(0, int(nxt) - xp) if nxt else 0
    eta = None
    if nxt and rate["avg"] > 0:
        need = int(-(-left // rate["avg"]))
        eta = today() + dt.timedelta(days=max(0, need))
    return {"xp": xp, "rank": name, "next": nxt, "left": left,
            "avg": rate["avg"], "total": rate["total"], "active_days": rate["active_days"],
            "days": rate["days"], "eta": eta}


def rank_eta_text(uid, days=14):
    d = rank_eta(uid, days)
    lines = ["🚀 <b>رتبتك وإمتى توصل اللي بعدها</b>", ""]
    lines.append("رتبتك: <b>%s</b> · نقاطك: <b>%d</b>" % (esc(str(d["rank"])), d["xp"]))
    if d["next"] is None:
        lines.append("")
        lines.append("إنت في أعلى رتبة 🎉 — حافظ على دقتك وسلسلتك.")
        return "\n".join(lines)
    lines.append("فاضل <b>%d</b> XP لرتبة «%s»."
                 % (d["left"], esc(str(rank_of(int(d["next"]))[0]))))
    lines.append("")
    if d["avg"] <= 0:
        lines.append("مفيش نقاط في آخر %d يوم — ابدأ النهارده:" % d["days"])
        lines.append("<code>/daily</code> · <code>/mock</code> · <code>/cards</code>")
        return "\n".join(lines)
    lines.append("متوسطك: <b>%0.1f</b> XP/يوم (%d XP في %d يوم)"
                 % (d["avg"], d["total"], d["days"]))
    if d["eta"] is not None:
        lines.append("بالسرعة دي توصلها حوالي <b>%s</b> (بعد %d يوم)."
                     % (d["eta"].isoformat(), max(0, (d["eta"] - today()).days)))
    lines.append("")
    for target in (7, 14):
        lines.append("عايزها في %d يوم؟ محتاج <b>%d</b> XP/يوم."
                     % (target, int(-(-d["left"] // target))))
    lines.append("أسرع طرق النقاط: <code>/daily</code> · <code>/mock</code> · <code>/sprint</code>")
    return "\n".join(lines)


# --------------------------------------------------- سرعة المنهج وإمتى تخلصه
def lesson_pace(uid, weeks=4):
    """دروسك المخلّصة يوم بيوم من lesson_progress (تاريخ أول فتح لكل درس)."""
    uid = int(uid)
    weeks = max(1, int(weeks))
    start = today() - dt.timedelta(days=7 * weeks - 1)
    d0, _d1 = day_bounds(start)
    per = {}
    for r in _all("SELECT seen_at FROM lesson_progress WHERE user_id=? AND seen_at>=?",
                  (uid, d0)):
        day = _local_day_of(str(r.get("seen_at") or ""))
        if not day:
            continue
        k = day.isoformat()
        per[k] = per.get(k, 0) + 1
    total = sum(per.values())
    return {"weeks": weeks, "total": total, "per": per,
            "per_week": total / float(weeks), "per_day": total / float(7 * weeks)}


def pace_forecast(uid, weeks=4):
    """باقي المنهج، سرعتك الحالية، وإمتى تخلصه — وهل هتخلص قبل الامتحان."""
    uid = int(uid)
    left = len(remaining_lessons(uid))
    p = lesson_pace(uid, weeks)
    rate = p["per_day"]
    eta = None
    if left and rate > 0:
        days = int(-(-left // rate))
        eta = today() + dt.timedelta(days=days)
    out = {"left": left, "done": p["total"], "rate_day": rate,
           "rate_week": p["per_week"], "eta": eta, "weeks": p["weeks"],
           "exam": None, "exam_days": None, "need_day": None, "on_track": None}
    ed = exam_date(uid)
    if ed:
        out["exam"] = ed
        try:
            dl = max(0, (ed - today()).days)
        except TypeError:
            dl = None
        out["exam_days"] = dl
        if dl and left:
            need = left / float(dl)
            out["need_day"] = need
            out["on_track"] = bool(rate > 0 and rate >= need)
    return out


def pace_text(uid, weeks=4):
    d = pace_forecast(uid, weeks)
    lines = ["🏃 <b>سرعتك في المنهج</b> — آخر %d أسبوع" % int(weeks), ""]
    lines.append("باقي <b>%d</b> درس · خلّصت <b>%d</b> درس في الفترة دي"
                 % (d["left"], d["done"]))
    if not d["left"]:
        lines.append("")
        lines.append("🎉 خلّصت المنهج كله — وقت المراجعة والامتحانات التجريبية.")
        lines.append("<code>/examplan</code> · <code>/mock</code>")
        return "\n".join(lines)
    lines.append("")
    if d["rate_day"] <= 0:
        lines.append("مفيش دروس جديدة في آخر %d أسبوع — ابدأ من <code>/resume</code>."
                     % int(weeks))
        return "\n".join(lines)
    lines.append("سرعتك: <b>%0.1f</b> درس/يوم (حوالي %0.1f في الأسبوع)"
                 % (d["rate_day"], d["rate_week"]))
    if d["eta"]:
        lines.append("بالسرعة دي تخلص المنهج حوالي <b>%s</b> (بعد %d يوم)."
                     % (d["eta"].isoformat(), max(0, (d["eta"] - today()).days)))
    if d["exam_days"] is not None and d["need_day"]:
        lines.append("")
        lines.append("امتحانك: <b>%s</b> — فاضل %d يوم."
                     % (d["exam"].isoformat(), d["exam_days"]))
        lines.append("محتاج <b>%0.1f</b> درس/يوم عشان تخلص قبله." % d["need_day"])
        if d["on_track"]:
            lines.append("✅ إنت ماشي أسرع من كده — تمام، كمّل.")
        else:
            lines.append("⚠️ سرعتك الحالية أقل من المطلوب — زوّد درس كل يوم.")
            lines.append("أو ركّز على الأهم: <code>/examplan</code>")
    elif d["exam_days"] == 0:
        lines.append("")
        lines.append("الامتحان النهارده — سيب الجديد وراجع: <code>/examplan</code>")
    return "\n".join(lines)


# --------------------------------------------------- هدف إصلاح الأخطاء
FIX_GOAL_KEY = "fix_goal"


def fixed_recently(uid, days=7):
    """كام خطأ صلحته في آخر كام يوم (من سجل mistake_fixed)."""
    uid = int(uid)
    start = today() - dt.timedelta(days=max(1, int(days)) - 1)
    d0, _d1 = day_bounds(start)
    row = _one("SELECT COUNT(*) n FROM px_events WHERE user_id=? "
               "AND kind='mistake_fixed' AND ts>=?", (uid, d0)) or {}
    return int(row.get("n") or 0)


def open_mistakes(uid) -> int:
    row = _one("SELECT COUNT(*) n FROM mistakes WHERE user_id=? AND mastered=0",
               (int(uid),)) or {}
    return int(row.get("n") or 0)


def fix_goal(uid) -> int:
    try:
        return max(0, int(meta_get("%s:%d" % (FIX_GOAL_KEY, int(uid)), "0") or 0))
    except (TypeError, ValueError):
        return 0


def set_fix_goal(uid, value):
    try:
        n = int(str(value).strip())
    except (TypeError, ValueError):
        return False, "اكتب رقم: <code>/fixgoal 6</code>"
    if n < 0 or n > 100:
        return False, "الهدف لازم يكون بين ٠ و١٠٠ خطأ في الأسبوع."
    meta_set("%s:%d" % (FIX_GOAL_KEY, int(uid)), str(n))
    if n == 0:
        return True, "اتلغى هدف إصلاح الأخطاء."
    return True, "🎯 هدفك: <b>%d</b> خطأ تصلحهم في الأسبوع." % n


def fix_goal_state(uid) -> dict:
    uid = int(uid)
    goal = fix_goal(uid)
    done = fixed_recently(uid, 7)
    op = open_mistakes(uid)
    return {"goal": goal, "done": done, "open": op,
            "pct": min(100, int(round(100.0 * done / goal))) if goal else 0,
            "left": max(0, goal - done) if goal else 0}


def fix_goal_text(uid):
    d = fix_goal_state(uid)
    lines = ["🧹 <b>هدف إصلاح الأخطاء</b> — آخر ٧ أيام", ""]
    lines.append("أخطاء مفتوحة عندك: <b>%d</b>" % d["open"])
    if not d["goal"]:
        lines.append("")
        lines.append("حدد هدف أسبوعي: <code>/fixgoal 6</code>")
        lines.append("وبعدها <code>/mistakes</code> تصلح واحد واحد، وأنا أعدّهم.")
        return "\n".join(lines)
    lines.append("هدفك: <b>%d</b> · صلحت: <b>%d</b>" % (d["goal"], d["done"]))
    lines.append(bar(d["pct"]))
    lines.append("")
    if d["done"] >= d["goal"]:
        lines.append("🎉 خلّصت هدفك — زوّده: <code>/fixgoal %d</code>" % (d["goal"] + 1))
        if d["open"]:
            lines.append("فاضل %d خطأ مفتوح — كمّل عليهم." % d["open"])
        else:
            lines.append("ومفيش أخطاء مفتوحة — نضيف جديد: <code>/daily</code>")
        return "\n".join(lines)
    lines.append("فاضل <b>%d</b> خطأ توصل للهدف." % d["left"])
    if not d["open"]:
        lines.append("بس مفيش أخطاء مفتوحة — حل أسئلة الأول: <code>/daily</code>")
    else:
        lines.append("أسرع طريقة: <code>/mistakes</code> أو <code>/mmock start</code>")
    return "\n".join(lines)


# --------------------------------------------------- تمارين محتاجة مراجعة
def ex_review_rows(uid, limit=30):
    """التمارين اللي علّمت عليها «محتاج مراجعة» ولسه مفتوحة — الأقدم الأول."""
    uid = int(uid)
    out = []
    for r in _all("SELECT level, lesson, ex_index, ts FROM exercise_marks "
                  "WHERE user_id=? AND mark='review' ORDER BY ts ASC, level, lesson, ex_index",
                  (uid,)):
        lv = int(r.get("level") or 0)
        ls = int(r.get("lesson") or 0)
        out.append({"level": lv, "lesson": ls, "ex": int(r.get("ex_index") or 0),
                    "title": lesson_title(lv, ls) or "",
                    "d": str(r.get("ts") or "")[:10]})
        if len(out) >= int(limit):
            break
    return out


def ex_review_count(uid) -> int:
    row = _one("SELECT COUNT(*) n FROM exercise_marks WHERE user_id=? AND mark='review'",
               (int(uid),)) or {}
    return int(row.get("n") or 0)


def ex_review_text(uid, limit=12):
    uid = int(uid)
    total = ex_review_count(uid)
    rows = ex_review_rows(uid, limit)
    lines = ["✏️ <b>تمارين محتاجة مراجعة</b>", ""]
    if not total:
        lines.append("مفيش تمارين مفتوحة محتاجة مراجعة ✅")
        lines.append("")
        lines.append("لما تحل تمرين وتحس إنه محتاج مراجعة، علّم عليه من صفحة الدرس.")
        return "\n".join(lines)
    lines.append("عندك <b>%d</b> تمرين محتاج مراجعة." % total)
    lines.append("")
    today_s = today().isoformat()
    for r in rows:
        try:
            age = (today() - dt.date.fromisoformat(r["d"])).days if r["d"] else 0
        except ValueError:
            age = 0
        age_txt = "النهارده" if age <= 0 else ("امبارح" if age == 1 else "من %d يوم" % age)
        head = "م%d درس %d" % (r["level"], r["lesson"])
        title = (" — " + clip(r["title"], 26)) if r["title"] else ""
        lines.append("• %s · تمرين %d%s (%s)" % (head, r["ex"], title, age_txt))
    if total > len(rows):
        lines.append("و%s كمان." % ("%d تمرين" % (total - len(rows))))
    lines.append("")
    lines.append("أقرب طريق: <code>/drill</code> تدريب على أضعف مستوياتك،")
    lines.append("أو افتح الدرس من <code>/map</code> وحل التمرين تاني.")
    return "\n".join(lines)


# --------------------------------------------------- صحة خطة المراجعة
def plan_health(uid):
    """الخطة: كام يوم عدّى، كام يوم اتعلّم إنه خلص، وهل إنت متأخر ولا ماشي في الوقت."""
    uid = int(uid)
    plan = exam_plan(uid)
    days = plan.get("days") or []
    done = set(str(x) for x in (plan.get("done") or []))
    today_s = today().isoformat()
    past = [d for d in days if str(d.get("d") or "") <= today_s]
    future = [d for d in days if str(d.get("d") or "") > today_s]
    elapsed = len(past)
    finished = len([d for d in past if str(d.get("d") or "") in done])
    total_done = len([d for d in days if str(d.get("d") or "") in done])
    behind = max(0, elapsed - finished)
    out = {"exam": plan.get("exam") or "", "built": plan.get("built") or "",
           "days": len(days), "elapsed": elapsed, "finished": finished,
           "behind": behind, "left": len(future), "done_total": total_done,
           "pct": int(round(100.0 * total_done / len(days))) if days else 0,
           "today_in": today_s in [str(d.get("d") or "") for d in days],
           "today_done": today_s in done,
           "status": ("done" if not future and behind == 0 and days else
                      ("behind" if behind else ("ahead" if finished > elapsed else "ontrack")))}
    return out


def plan_health_text(uid):
    d = plan_health(uid)
    lines = ["🩺 <b>صحة خطة المراجعة</b>", ""]
    if not d["days"]:
        lines.append("مفيش خطة مراجعة مبنية.")
        lines.append("")
        lines.append("حدد امتحانك الأول: <code>/exam 2026-12-31</code>")
        return "\n".join(lines)
    lines.append("الخطة: <b>%d</b> يوم · خلّصت <b>%d</b> (%d%%)"
                 % (d["days"], d["done_total"], d["pct"]))
    if d["exam"]:
        lines.append("امتحانك: <b>%s</b>" % d["exam"])
    lines.append(bar(d["pct"]))
    lines.append("")
    lines.append("عدّى من الخطة: <b>%d</b> يوم · اتعلّم خلاص: <b>%d</b>"
                 % (d["elapsed"], d["finished"]))
    lines.append("")
    if d["status"] == "done":
        lines.append("🎉 خلّصت خطة المراجعة كلها — يوم الامتحان راجع الأخطاء بس:")
        lines.append("<code>/mistakes</code> · <code>/nightplan</code>")
    elif d["status"] == "behind":
        lines.append("⚠️ متأخر <b>%d</b> يوم عن خطتك." % d["behind"])
        lines.append("النهارده خد يومين مع بعض: <code>/examplan</code> يعرضلك المهام.")
        lines.append("ولو الخطة بقت تقيلة: <code>/examplan new</code> يبنيها على الباقي.")
    elif d["status"] == "ahead":
        lines.append("🚀 إنت سابق خطتك بـ%d يوم — كمّل بنفس الإيقاع." % (d["finished"] - d["elapsed"]))
    else:
        lines.append("✅ ماشي في وقتك بالظبط — كمّل.")
    if d["left"]:
        lines.append("")
        lines.append("فاضل <b>%d</b> يوم في الخطة." % d["left"])
    if d["today_in"]:
        lines.append("مهمة النهارده %s — <code>/examplan</code>"
                     % ("متعلّمة خلاص ✅" if d["today_done"] else "لسه مفتوحة"))
    else:
        lines.append("النهارده مش داخل في الخطة — <code>/examplan new</code> لو محتاج.")
    return "\n".join(lines)


# --------------------------------------------------- بطاقات بتنساها
def srs_lapses(uid, limit=10, min_lapses=1):
    """أكتر البطاقات اللي بتنسىها (lapses) — الأصعب الأول."""
    uid = int(uid)
    out = []
    for r in _all("SELECT level, qidx, lapses, reps, interval_days FROM px_srs "
                  "WHERE user_id=? AND lapses>=? ORDER BY lapses DESC, reps ASC, level, qidx",
                  (uid, int(min_lapses))):
        out.append({"level": int(r.get("level") or 0), "qidx": int(r.get("qidx") or 0),
                    "lapses": int(r.get("lapses") or 0), "reps": int(r.get("reps") or 0),
                    "interval": int(r.get("interval_days") or 0)})
        if len(out) >= int(limit):
            break
    return out


def srs_lapse_levels(uid):
    """عدد البطاقات اللي بتنساها لكل مستوى."""
    rows = _all("SELECT level, COUNT(*) n, SUM(lapses) s FROM px_srs "
                "WHERE user_id=? AND lapses>=1 GROUP BY level ORDER BY SUM(lapses) DESC",
                (int(uid),))
    return [{"level": int(r.get("level") or 0), "cards": int(r.get("n") or 0),
             "lapses": int(r.get("s") or 0)} for r in rows]


def srs_lapses_text(uid, limit=10):
    uid = int(uid)
    rows = srs_lapses(uid, limit)
    total = _scalar("SELECT COUNT(*) FROM px_srs WHERE user_id=? AND lapses>=1", (uid,))
    total = int(total or 0)
    lines = ["🔁 <b>البطاقات اللي بتنساها</b>", ""]
    if not total:
        lines.append("مفيش بطاقة بتنساها — ذاكرتك تمام 👌")
        lines.append("")
        lines.append("كمّل بطاقاتك: <code>/cards</code>")
        return "\n".join(lines)
    lines.append("عندك <b>%d</b> بطاقة رجعتلك أكتر من مرة." % total)
    lines.append("")
    for r in rows:
        lines.append("• م%d سؤال %d — نسيتها <b>%d</b> مرة (مراجعات: %d)"
                     % (r["level"], r["qidx"], r["lapses"], r["reps"]))
    lines.append("")
    lv = srs_lapse_levels(uid)
    if lv:
        lines.append("أكتر مستوى بيتعبك: <b>م%d</b> (%d بطاقة · %d نسيان)"
                     % (lv[0]["level"], lv[0]["cards"], lv[0]["lapses"]))
        lines.append("")
    lines.append("💡 البطاقات دي محتاجة تفهمها مش تحفظها — راجع درس المستوى ده الأول.")
    lines.append("<code>/cards</code> للمراجعة · <code>/drill</code> تدريب على المستوى")
    return "\n".join(lines)


# --------------------------------------------------- أنقذ سلسلتك
def streak_guard(uid):
    """حالة سلسلتك النهارده: آمنة ولا محتاجة نشاط قبل نص الليل."""
    uid = int(uid)
    st = db.get_student(uid) or {}
    streak = int(st.get("streak") or 0)
    best = int(st.get("best_streak") or 0)
    last = str(st.get("last_active") or "")[:10]
    today_s = today().isoformat()
    gap = None
    if last:
        try:
            gap = (today() - dt.date.fromisoformat(last)).days
        except ValueError:
            gap = None
    active_today = (last == today_s)
    fr = freeze_row(uid)
    freezes = int(fr.get("freezes") or 0)
    when = now()
    end = dt.datetime.combine(today() + dt.timedelta(days=1),
                              dt.time(0, 0)).replace(tzinfo=when.tzinfo)
    left_min = max(0, int((end - when).total_seconds() // 60))
    return {"streak": streak, "best": best, "last": last, "gap": gap,
            "active_today": active_today, "freezes": freezes, "left_min": left_min,
            "safe": active_today, "broken": (gap is not None and gap >= 2 and freezes == 0)}


def save_streak_text(uid):
    d = streak_guard(uid)
    lines = ["🔥 <b>سلسلتك</b>", ""]
    lines.append("سلسلتك الحالية: <b>%d</b> يوم · أحسن سلسلة: <b>%d</b>"
                 % (d["streak"], d["best"]))
    if d["last"]:
        lines.append("آخر نشاط: <b>%s</b>" % d["last"])
    lines.append("")
    if d["safe"]:
        lines.append("✅ النهارده محسوب خلاص — سلسلتك في أمان.")
        if d["left_min"] >= 120:
            lines.append("عايز تزوّد؟ <code>/daily</code> أو <code>/cards</code>")
        return "\n".join(lines)
    if d["broken"]:
        lines.append("💔 السلسلة اتقطعت — بس مش مشكلة، ابدأ من جديد النهارده:")
        lines.append("<code>/daily</code> وبكرة هتبقى ٢.")
        return "\n".join(lines)
    if d["gap"] is not None and d["gap"] == 1:
        lines.append("⚠️ لسه ما عملتش حاجة النهارده — سلسلتك (%d يوم) هتقع!" % d["streak"])
    else:
        lines.append("ابدأ النهارده عشان تفتح سلسلة جديدة.")
    lines.append("فاضل <b>%d</b> ساعة و<b>%d</b> دقيقة على نص الليل."
                 % (d["left_min"] // 60, d["left_min"] % 60))
    if d["freezes"]:
        lines.append("عندك <b>%d</b> تجميد في الجيب لو غبت يوم." % d["freezes"])
    lines.append("")
    lines.append("أسهل حاجة: <code>/daily</code> — ٥ أسئلة وخلاص.")
    return "\n".join(lines)


# --------------------------------------------------- أسئلة غلطتها أكتر من مرة
def repeat_wrong_rows(uid, limit=12, min_hits=2):
    """أسئلة غلطت فيها أكتر من مرة — الأكتر تكرارًا الأول."""
    out = []
    for r in _all("SELECT level, qidx, hits, mastered FROM mistakes "
                  "WHERE user_id=? AND hits>=? ORDER BY hits DESC, level, qidx",
                  (int(uid), int(min_hits))):
        out.append({"level": int(r.get("level") or 0), "qidx": int(r.get("qidx") or 0),
                    "hits": int(r.get("hits") or 0),
                    "mastered": bool(int(r.get("mastered") or 0))})
        if len(out) >= int(limit):
            break
    return out


def repeat_wrong_total(uid) -> int:
    row = _one("SELECT COUNT(*) n FROM mistakes WHERE user_id=? AND hits>=2",
               (int(uid),)) or {}
    return int(row.get("n") or 0)


def repeat_wrong_text(uid, limit=12):
    uid = int(uid)
    total = repeat_wrong_total(uid)
    rows = repeat_wrong_rows(uid, limit)
    lines = ["🔂 <b>أسئلة غلطت فيها أكتر من مرة</b>", ""]
    if not total:
        lines.append("مفيش سؤال اتكرر غلطك فيه — تمام 👌")
        lines.append("")
        lines.append("كمّل: <code>/daily</code> · <code>/mock</code>")
        return "\n".join(lines)
    open_rows = [r for r in rows if not r["mastered"]]
    lines.append("عندك <b>%d</b> سؤال غلطت فيه مرتين أو أكتر." % total)
    if open_rows:
        lines.append("منهم <b>%d</b> لسه مفتوح في قائمة أخطائك." % len(open_rows))
    lines.append("")
    for r in rows:
        tag = "✅ اتصلح" if r["mastered"] else "مفتوح"
        lines.append("• م%d سؤال %d — غلطتها <b>%d</b> مرة (%s)"
                     % (r["level"], r["qidx"], r["hits"], tag))
    if total > len(rows):
        lines.append("و%d سؤال كمان." % (total - len(rows)))
    lines.append("")
    worst = rows[0]
    lines.append("⚠️ أصعب سؤال عليك: م%d سؤال %d — ابدأ بيه."
                 % (worst["level"], worst["qidx"]))
    lines.append("💡 التكرار معناه إن الحل مش واضح — راجع شرح الدرس مش الإجابة.")
    lines.append("<code>/mistakes</code> تصلحهم · <code>/mmock start</code> تدرب عليهم")
    return "\n".join(lines)


# --------------------------------------------------- الطلاب الجدد (للمشرف)
def new_students(days=7, limit=15):
    """الطلاب اللي سجلوا في آخر كام يوم وتقدمهم."""
    span = max(1, int(days))
    start = today() - dt.timedelta(days=span - 1)
    d0, _d1 = day_bounds(start)
    out = []
    for r in _all("SELECT user_id, name, grade, created FROM registrations "
                  "WHERE created>=? ORDER BY created DESC", (d0,)):
        uid = int(r.get("user_id") or 0)
        if not uid:
            continue
        try:
            lessons = sum(db.lessons_seen_all(uid).values())
        except Exception:  # noqa: BLE001
            lessons = 0
        try:
            xp = int(db.xp_of(uid) or 0)
        except Exception:  # noqa: BLE001
            xp = 0
        created = str(r.get("created") or "")[:10]
        age = None
        try:
            age = (today() - dt.date.fromisoformat(created)).days
        except ValueError:
            age = None
        out.append({"uid": uid, "name": str(r.get("name") or "طالب"),
                    "grade": str(r.get("grade") or ""), "created": created,
                    "age": age, "lessons": lessons, "xp": xp})
        if len(out) >= int(limit):
            break
    return out


def new_students_text(days=7):
    rows = new_students(days)
    lines = ["🆕 <b>الطلاب الجدد</b> — آخر %d يوم" % int(days), ""]
    if not rows:
        lines.append("مفيش تسجيل جديد في الفترة دي.")
        return "\n".join(lines)
    idle = [r for r in rows if r["lessons"] == 0]
    lines.append("سجلوا: <b>%d</b> · لسه ما بدأوش: <b>%d</b>" % (len(rows), len(idle)))
    lines.append("")
    for r in rows:
        age_txt = "النهارده" if r["age"] == 0 else ("امبارح" if r["age"] == 1 else "من %d يوم" % r["age"])
        lines.append("• <b>%s</b> — %s · %s · %d درس · %d XP"
                     % (esc(r["name"]), r["grade"] or "—", age_txt, r["lessons"], r["xp"]))
    lines.append("")
    if idle:
        lines.append("⚠️ %d طالب لسه ما فتحوش أي درس — ابعتلهم: <code>/nudge</code>"
                     % len(idle))
    else:
        lines.append("✅ كل الجدد بدأوا — تمام.")
    return "\n".join(lines)


# --------------------------------------------------- جلسات التركيز الملغية
def focus_drops(uid, days=30):
    """كام جلسة تركيز قفلتها قبل ما تخلص، وإمتى بتلغي أكتر."""
    uid = int(uid)
    span = max(1, int(days))
    start = (today() - dt.timedelta(days=span - 1)).isoformat()
    rows = _all("SELECT minutes, started, state FROM px_focus WHERE user_id=? "
                "AND substr(started,1,10)>=? AND state IN ('done','cancelled')", (uid, start))
    done = [r for r in rows if str(r.get("state")) == "done"]
    canc = [r for r in rows if str(r.get("state")) == "cancelled"]
    hours = {}
    for r in canc:
        try:
            h = int(str(r.get("started") or "")[11:13])
        except ValueError:
            continue
        hours[h] = hours.get(h, 0) + 1
    lost = 0
    for r in canc:
        try:
            lost += int(r.get("minutes") or 0)
        except (TypeError, ValueError):
            continue
    total = len(done) + len(canc)
    top_hour = None
    if hours:
        top_hour = max(sorted(hours.items()), key=lambda kv: kv[1])[0]
    return {"days": span, "done": len(done), "cancelled": len(canc),
            "rate": int(round(100.0 * len(canc) / total)) if total else 0,
            "lost": lost, "top_hour": top_hour, "hours": hours}


def focus_drop_text(uid, days=30):
    d = focus_drops(uid, days)
    lines = ["⏱ <b>جلسات التركيز اللي بتلغيها</b> — آخر %d يوم" % d["days"], ""]
    if not d["done"] and not d["cancelled"]:
        lines.append("مفيش جلسات تركيز مسجلة في الفترة دي.")
        lines.append("")
        lines.append("ابدأ جلسة: <code>/focus</code>")
        return "\n".join(lines)
    lines.append("خلصت: <b>%d</b> جلسة · قفلت: <b>%d</b>" % (d["done"], d["cancelled"]))
    lines.append("نسبة الإلغاء: <b>%d%%</b>" % d["rate"])
    lines.append(bar(100 - d["rate"]))
    lines.append("")
    if d["cancelled"]:
        lines.append("وقت ضاع في جلسات ملغية: <b>%d</b> دقيقة." % d["lost"])
        if d["top_hour"] is not None:
            lines.append("أكتر ساعة بتلغي فيها: <b>%d:00</b> — غالبًا وقت مش مناسب."
                         % d["top_hour"])
        lines.append("")
    if d["rate"] >= 50:
        lines.append("⚠️ نص جلساتك بتتلغي — جرّب جلسة أقصر (١٥ دقيقة) وابدأ بنجاح.")
    elif d["rate"] >= 25:
        lines.append("💡 نسبة الإلغاء معقولة — بس ابعد الموبايل عنك في وقت الجلسة.")
    else:
        lines.append("✅ بتكمل جلساتك — عادة قوية، كمّل.")
    return "\n".join(lines)


# --------------------------------------------------- نتايج تحديد المستوى للفصل
def place_board(limit=200):
    """كل اللي عملوا اختبار تحديد المستوى ونتايجهم — الأعلى الأول."""
    out = []
    for r in _all(
            "SELECT p.user_id, p.result, p.ts, "
            "COALESCE(NULLIF(s.full_name,''), s.username, 'طالب') AS name "
            "FROM px_place p LEFT JOIN students s ON s.user_id=p.user_id "
            "WHERE p.state='done' ORDER BY p.result DESC, p.ts ASC"):
        out.append({"uid": int(r.get("user_id") or 0), "name": str(r.get("name") or "طالب"),
                    "level": int(r.get("result") or 0), "ts": str(r.get("ts") or "")[:10]})
        if len(out) >= int(limit):
            break
    return out


def place_board_text():
    rows = place_board()
    lines = ["🧭 <b>نتايج تحديد المستوى</b>", ""]
    if not rows:
        lines.append("مفيش حد عمل اختبار تحديد المستوى لسه.")
        return "\n".join(lines)
    dist = {}
    for r in rows:
        dist[r["level"]] = dist.get(r["level"], 0) + 1
    avg = sum(r["level"] for r in rows) / float(len(rows))
    lines.append("عملوا الاختبار: <b>%d</b> · متوسط المستوى: <b>%0.1f</b>"
                 % (len(rows), avg))
    lines.append("")
    for lv in sorted(dist):
        lines.append("• مستوى %d — %s %d" % (lv, "█" * min(10, dist[lv]), dist[lv]))
    lines.append("")
    lines.append("<b>أعلى ٥:</b>")
    for r in rows[:5]:
        lines.append("• %s — مستوى %d" % (esc(r["name"]), r["level"]))
    low = [r for r in rows if r["level"] <= 1]
    if low:
        lines.append("")
        lines.append("⚠️ %d طالب في مستوى ١ أو أقل — محتاجين متابعة." % len(low))
    return "\n".join(lines)


# --------------------------------------------------- نقاطك أسبوع بأسبوع
def league_history(uid, weeks=8):
    """نقاط البطولة لكل أسبوع، الأحدث الأول."""
    out = []
    for r in _all("SELECT week, points FROM px_league WHERE user_id=? "
                  "ORDER BY week DESC LIMIT ?", (int(uid), int(weeks))):
        out.append({"week": str(r.get("week") or ""), "points": int(r.get("points") or 0)})
    return out


def league_history_text(uid, weeks=8):
    rows = league_history(uid, weeks)
    lines = ["📈 <b>نقاطك أسبوع بأسبوع</b>", ""]
    if not rows:
        lines.append("مفيش نقاط مسجلة لسه.")
        lines.append("")
        lines.append("ابدأ: <code>/daily</code> · <code>/mock</code>")
        return "\n".join(lines)
    now_pts = league_points(uid)
    tier, nxt = league_tier(now_pts)
    lines.append("الأسبوع الحالي: <b>%d</b> نقطة · رتبتك: <b>%s</b>"
                 % (now_pts, esc(str(tier))))
    if nxt:
        lines.append("<i>فاضل %d نقطة للرتبة اللي بعدها.</i>" % (int(nxt) - int(now_pts)))
    lines.append("")
    for r in rows:
        lines.append("• %s — %s %d" % (r["week"], bar(min(100, r["points"])), r["points"]))
    pts = [r["points"] for r in rows]
    best = max(pts)
    lines.append("")
    lines.append("أحسن أسبوع: <b>%d</b> نقطة · متوسطك: <b>%0.1f</b>"
                 % (best, sum(pts) / float(len(pts))))
    if len(pts) >= 4:
        recent = sum(pts[:3]) / 3.0
        before = sum(pts[3:6]) / float(len(pts[3:6]))
        diff = recent - before
        if diff >= 10:
            lines.append("📈 آخر ٣ أسابيع أحسن من اللي قبلهم بـ%0.0f نقطة." % diff)
        elif diff <= -10:
            lines.append("📉 نقاطك نازلة (%0.0f) — ارجع لـ<code>/daily</code> كل يوم." % abs(diff))
        else:
            lines.append("➖ مستواك ثابت — جرّب تحدي إضافي كل يوم.")
    return "\n".join(lines)


# --------------------------------------------------- الدعوات (للمشرف)
def referral_board(limit=10):
    """مين جاب أكتر طلاب بكود الدعوة."""
    out = []
    for r in _all(
            "SELECT x.inviter, COUNT(*) n, "
            "COALESCE(NULLIF(s.full_name,''), s.username, 'طالب') AS name "
            "FROM px_ref x LEFT JOIN students s ON s.user_id=x.inviter "
            "GROUP BY x.inviter ORDER BY COUNT(*) DESC, x.inviter"):
        out.append({"uid": int(r.get("inviter") or 0), "name": str(r.get("name") or "طالب"),
                    "n": int(r.get("n") or 0)})
        if len(out) >= int(limit):
            break
    return out


def referrals_week(days=7):
    span = max(1, int(days))
    d0, _d1 = day_bounds(today() - dt.timedelta(days=span - 1))
    row = _one("SELECT COUNT(*) n FROM px_ref x JOIN registrations r "
               "ON r.user_id=x.invited WHERE r.created>=?", (d0,)) or {}
    return int(row.get("n") or 0)


def referrals_text(days=7):
    rows = referral_board()
    lines = ["🤝 <b>الدعوات</b>", ""]
    total = _scalar("SELECT COUNT(*) FROM px_ref")
    total = int(total or 0)
    if not total:
        lines.append("مفيش دعوات مسجلة لسه.")
        lines.append("")
        lines.append("كل طالب عنده كود في <code>/invite</code>.")
        return "\n".join(lines)
    lines.append("إجمالي اللي جوّا بالدعوات: <b>%d</b> · آخر %d يوم: <b>%d</b>"
                 % (total, int(days), referrals_week(days)))
    lines.append("")
    lines.append("<b>أكتر الناس بتجيب طلاب:</b>")
    for i, r in enumerate(rows[:5], 1):
        lines.append("%d. %s — %d طالب" % (i, esc(r["name"]), r["n"]))
    lines.append("")
    if rows:
        lines.append("💡 كرّم <b>%s</b> — أكتر واحد بيجيب صحابه." % esc(rows[0]["name"]))
    return "\n".join(lines)


# --------------------------------------------------- نضج بطاقات المراجعة
MATURE_DAYS = 21
YOUNG_DAYS = 7


def srs_deck(uid):
    """توزيع بطاقاتك: جديدة (لسه ما اتذاكرتش) · بتتعلم · متقنة."""
    uid = int(uid)
    new, young, mature = [], [], []
    for r in _all("SELECT level, qidx, reps, interval_days, lapses FROM px_srs WHERE user_id=?",
                  (uid,)):
        reps = int(r.get("reps") or 0)
        iv = int(r.get("interval_days") or 0)
        item = {"level": int(r.get("level") or 0), "qidx": int(r.get("qidx") or 0),
                "reps": reps, "interval": iv, "lapses": int(r.get("lapses") or 0)}
        if reps <= 0:
            new.append(item)
        elif iv >= MATURE_DAYS:
            mature.append(item)
        else:
            young.append(item)
    total = len(new) + len(young) + len(mature)
    return {"new": new, "young": young, "mature": mature, "total": total,
            "pct_mature": int(round(100.0 * len(mature) / total)) if total else 0}


def srs_deck_levels(uid):
    """لكل مستوى: كام بطاقة متقنة من إجمالي بطاقاته."""
    uid = int(uid)
    rows = _all("SELECT level, COUNT(*) n, "
                "SUM(CASE WHEN interval_days>=? THEN 1 ELSE 0 END) m FROM px_srs "
                "WHERE user_id=? GROUP BY level ORDER BY level", (MATURE_DAYS, uid))
    return [{"level": int(r.get("level") or 0), "cards": int(r.get("n") or 0),
             "mature": int(r.get("m") or 0)} for r in rows]


def srs_deck_text(uid):
    d = srs_deck(uid)
    lines = ["🃏 <b>نضج بطاقاتك</b>", ""]
    if not d["total"]:
        lines.append("مفيش بطاقات مراجعة لسه.")
        lines.append("")
        lines.append("ابدأ: <code>/cards</code>")
        return "\n".join(lines)
    lines.append("إجمالي بطاقاتك: <b>%d</b>" % d["total"])
    lines.append("")
    lines.append("🆕 جديدة: <b>%d</b>" % len(d["new"]))
    lines.append("📖 بتتعلم: <b>%d</b>" % len(d["young"]))
    lines.append("✅ متقنة (فاصل %d يوم+): <b>%d</b>" % (MATURE_DAYS, len(d["mature"])))
    lines.append("")
    lines.append(bar(d["pct_mature"]))
    lines.append("نسبة الإتقان: <b>%d%%</b>" % d["pct_mature"])
    lv = srs_deck_levels(uid)
    if lv:
        lines.append("")
        best = max(lv, key=lambda r: (r["mature"], -r["level"]))
        worst = min(lv, key=lambda r: r["mature"])
        lines.append("أقوى مستوى: <b>م%d</b> (%d متقنة من %d)"
                     % (best["level"], best["mature"], best["cards"]))
        if worst["mature"] == 0 and worst["level"] != best["level"]:
            lines.append("أضعف مستوى: <b>م%d</b> — مفيش ولا بطاقة متقنة فيه." % worst["level"])
    lines.append("")
    if d["pct_mature"] >= 60:
        lines.append("💡 نص بطاقاتك تقريبًا متقنة — تمام، ركّز على الجديد.")
    elif len(d["new"]) > len(d["mature"]):
        lines.append("💡 عندك جديد أكتر من المتقن — ابدأ بالجديد شوية كل يوم: <code>/cards</code>")
    else:
        lines.append("💡 كمّل مراجعة يومية — ١٠ بطاقات تكفي.")
    return "\n".join(lines)


# --------------------------------------------------- ملخص الفصل الأسبوعي
def class_digest(days=7):
    span = max(1, int(days))
    start = today() - dt.timedelta(days=span - 1)
    d0, _d1 = day_bounds(start)
    new_row = _one("SELECT COUNT(*) n FROM registrations WHERE created>=?", (d0,)) or {}
    total_row = _one("SELECT COUNT(*) n FROM registrations") or {}
    act_row = _one("SELECT COUNT(DISTINCT user_id) n FROM px_events WHERE ts>=?", (d0,)) or {}
    ans_row = _one("SELECT COUNT(*) n FROM px_events WHERE ts>=? AND kind IN "
                   "('daily_answer','srs_answer','qotd','drill_answer')", (d0,)) or {}
    ok_row = _one("SELECT COUNT(*) n FROM px_events WHERE ts>=? AND "
                  "(kind='qotd' AND data='ok' OR kind='srs_answer' AND data='ok' "
                  "OR kind='daily_answer' AND data LIKE '%:ok' "
                  "OR kind='drill_answer' AND data='1')", (d0,)) or {}
    answers = int(ans_row.get("n") or 0)
    right = int(ok_row.get("n") or 0)
    exams = 0
    for r in _all("SELECT value FROM px_meta WHERE key LIKE 'exam:%'"):
        raw = str(r.get("value") or "")[:10]
        try:
            dd = dt.date.fromisoformat(raw)
        except ValueError:
            continue
        if 0 <= (dd - today()).days <= span:
            exams += 1
    return {"days": span, "new": int(new_row.get("n") or 0),
            "total": int(total_row.get("n") or 0), "active": int(act_row.get("n") or 0),
            "answers": answers, "right": right,
            "acc": int(round(100.0 * right / answers)) if answers else 0,
            "exams": exams}


def class_digest_text(days=7):
    d = class_digest(days)
    lines = ["📊 <b>ملخص الفصل</b> — آخر %d يوم" % d["days"], ""]
    lines.append("طلاب مسجلين: <b>%d</b> · سجلوا جديد: <b>%d</b>"
                 % (d["total"], d["new"]))
    lines.append("نشطوا في الفترة: <b>%d</b>" % d["active"])
    if d["total"]:
        lines.append("نسبة النشاط: <b>%d%%</b>"
                     % int(round(100.0 * d["active"] / d["total"])))
    lines.append("")
    lines.append("إجابات الفصل: <b>%d</b> · دقة الفصل: <b>%d%%</b>"
                 % (d["answers"], d["acc"]))
    if d["answers"]:
        lines.append(bar(d["acc"]))
    if d["exams"]:
        lines.append("")
        lines.append("🎯 امتحانات جاية خلال %d يوم: <b>%d</b> طالب" % (d["days"], d["exams"]))
    lines.append("")
    idle = d["total"] - d["active"]
    if idle > 0:
        lines.append("⚠️ <b>%d</b> طالب مش نشط — ابعتلهم: <code>/nudge</code>" % idle)
    else:
        lines.append("✅ كل الفصل نشط — تمام.")
    if d["acc"] and d["acc"] < 60:
        lines.append("💡 دقة الفصل واطية — راجع أصعب الأسئلة: <code>/topmissed</code>")
    return "\n".join(lines)


# --------------------------------------------------- مين قريب من شهادة (للمشرف)
def cert_queue(max_left=2, limit=20):
    """طلاب فاضلهم مستوى أو مستويين لشهادة — الأقرب الأول."""
    out = []
    for r in _all("SELECT user_id, COALESCE(NULLIF(full_name,''), username, 'طالب') AS name "
                  "FROM students ORDER BY user_id"):
        uid = int(r.get("user_id") or 0)
        if not uid:
            continue
        try:
            seen = db.lessons_seen_all(uid)
        except Exception:  # noqa: BLE001
            continue
        have = set()
        for c in _all("SELECT ref FROM px_certs WHERE user_id=? AND kind='lv'", (uid,)):
            try:
                have.add(int(c.get("ref") or 0))
            except (TypeError, ValueError):
                continue
        for lv in C.index()["levels"]:
            n = int(lv["n"])
            if n in have:
                continue
            total = len(lv["lessons"])
            left = max(0, total - int(seen.get(n, 0)))
            if left > int(max_left):
                continue
            try:
                _n, ok = db.quiz_summary(uid, n)
            except Exception:  # noqa: BLE001
                ok = 0
            need = max(1, round(len(lv.get("quiz") or []) * 0.7)) if lv.get("quiz") else 0
            out.append({"uid": uid, "name": str(r.get("name") or "طالب"), "level": n,
                        "left": left, "ok": int(ok or 0), "need": int(need),
                        "ready": (left == 0 and int(ok or 0) >= int(need))})
        if len(out) >= int(limit):
            break
    out.sort(key=lambda x: (0 if x["ready"] else 1, x["left"], x["name"]))
    return out[:int(limit)]


def cert_queue_text():
    rows = cert_queue()
    lines = ["🎓 <b>مين قريب من شهادة</b>", ""]
    if not rows:
        lines.append("مفيش حد قريب من شهادة دلوقتي.")
        lines.append("")
        lines.append("شوف جاهزية الفصل: <code>/classready</code>")
        return "\n".join(lines)
    ready = [r for r in rows if r["ready"]]
    near = [r for r in rows if not r["ready"]]
    if ready:
        lines.append("✅ <b>جاهزين يستلموا الشهادة:</b>")
        for r in ready[:6]:
            lines.append("• %s — مستوى %d" % (esc(r["name"]), r["level"]))
        lines.append("")
    if near:
        lines.append("⏳ <b>فاضلهم شوية:</b>")
        for r in near[:8]:
            bits = []
            if r["left"]:
                bits.append("فاضل %d درس" % r["left"])
            if r["ok"] < r["need"]:
                bits.append("دقة %d من %d" % (r["ok"], r["need"]))
            lines.append("• %s — مستوى %d · %s"
                         % (esc(r["name"]), r["level"], " · ".join(bits) or "قريب"))
        lines.append("")
    lines.append("💡 ابعتلهم تشجيع: <code>/nudge</code>")
    return "\n".join(lines)


# --------------------------------------------------- كل أهدافك
def all_goals(uid):
    """كل أهدافك في مكان واحد: الأسبوع، اليوم، السلسلة، الأخطاء، التركيز."""
    uid = int(uid)
    out = []
    try:
        wg = int(week_goal(uid) or 0)
        wl = int(week_lessons(uid) or 0)
    except Exception:  # noqa: BLE001
        wg, wl = 0, 0
    if wg:
        out.append({"k": "week", "name": "دروس الأسبوع", "done": wl, "goal": wg})
    try:
        dg = int(daily_goal(uid) or 0)
        dx = int(daily_xp(uid) or 0)
    except Exception:  # noqa: BLE001
        dg, dx = 0, 0
    if dg:
        out.append({"k": "daily", "name": "نقاط النهارده", "done": dx, "goal": dg})
    try:
        fg = int(focus_goal(uid) or 0)
        ft = int(focus_today(uid) or 0)
    except Exception:  # noqa: BLE001
        fg, ft = 0, 0
    if fg:
        out.append({"k": "focus", "name": "دقايق تركيز النهارده", "done": ft, "goal": fg})
    st = fix_goal_state(uid)
    if st["goal"]:
        out.append({"k": "fix", "name": "أخطاء تصلحها الأسبوع ده",
                    "done": st["done"], "goal": st["goal"]})
    try:
        og = int(offline_goal(uid) or 0)
        if og:
            out.append({"k": "offline", "name": "مذاكرة برّه البوت (دقايق)",
                        "done": offline_stats(uid, 7)["total"], "goal": og})
    except Exception:  # noqa: BLE001
        pass
    try:
        cg = int(card_goal(uid) or 0)
        if cg:
            out.append({"k": "cards", "name": "بطاقات النهارده",
                        "done": cards_done_today(uid), "goal": cg})
    except Exception:  # noqa: BLE001
        pass
    try:
        sg2 = float(sleep_goal(uid) or 0)
        sl = sleep_trend(uid, 7)
        if sg2 and sl["logged"]:
            out.append({"k": "sleep", "name": "نومك بالليالي (ساعة)",
                        "done": int(round(sl["avg"] * 10)),
                        "goal": int(round(sg2 * 10))})
    except Exception:  # noqa: BLE001
        pass
    try:
        sg = int(get_streak_goal(uid) or 0)
    except Exception:  # noqa: BLE001
        sg = 0
    if sg:
        row = _one("SELECT streak FROM students WHERE user_id=?", (uid,)) or {}
        out.append({"k": "streak", "name": "أيام السلسلة", "done": int(row.get("streak") or 0),
                    "goal": sg})
    for g in out:
        g["pct"] = min(100, int(round(100.0 * g["done"] / g["goal"]))) if g["goal"] else 0
        g["hit"] = g["done"] >= g["goal"]
    return out


def goals_text(uid):
    rows = all_goals(uid)
    lines = ["🎯 <b>كل أهدافك</b>", ""]
    if not rows:
        lines.append("مفيش أهداف متظبطة.")
        lines.append("")
        lines.append("حدد هدف: <code>/weekgoal 5</code> · <code>/dgoal 40</code> · "
                     "<code>/streakgoal 7</code> · <code>/fixgoal 6</code>")
        return "\n".join(lines)
    hit = [g for g in rows if g["hit"]]
    lines.append("وصلت <b>%d</b> من <b>%d</b> هدف." % (len(hit), len(rows)))
    lines.append("")
    for g in rows:
        mark = "✅" if g["hit"] else ("⚠️" if g["pct"] < 40 else "🟡")
        lines.append("%s %s — <b>%d</b> من <b>%d</b> (%d%%)"
                     % (mark, g["name"], g["done"], g["goal"], g["pct"]))
        lines.append("   " + bar(g["pct"]))
    lines.append("")
    left = [g for g in rows if not g["hit"]]
    if not left:
        lines.append("🎉 خلّصت كل أهدافك — زوّد واحدة: <code>/weekgoal</code>")
    else:
        worst = min(left, key=lambda g: g["pct"])
        lines.append("💡 أضعف هدف عندك: <b>%s</b> — ركّز عليه النهارده."
                     % worst["name"])
    return "\n".join(lines)


# --------------------------------------------------- سؤال اليوم أسبوع بأسبوع
def qotd_week(uid, weeks=2):
    """أيام وأسئلة سؤال اليوم لكل أسبوع (الأحدث الأول)."""
    uid = int(uid)
    td = today()
    out = []
    for w in range(max(1, int(weeks))):
        end = td - dt.timedelta(days=7 * w)
        start = end - dt.timedelta(days=6)
        rows = _all("SELECT day, correct FROM px_qotd WHERE user_id=? AND day>=? AND day<=?",
                    (uid, start.isoformat(), end.isoformat()))
        n = len(rows)
        ok = len([r for r in rows if int(r.get("correct") or 0)])
        out.append({"start": start.isoformat(), "end": end.isoformat(),
                    "days": n, "right": ok,
                    "pct": int(round(100.0 * ok / n)) if n else None})
    return out


def qotd_week_text(uid, weeks=2):
    rows = qotd_week(uid, weeks)
    lines = ["❓ <b>سؤال اليوم أسبوع بأسبوع</b>", ""]
    if not any(r["days"] for r in rows):
        lines.append("مفيش إجابات على سؤال اليوم لسه.")
        lines.append("")
        lines.append("ابدأ من <code>/qotd</code>")
        return "\n".join(lines)
    for r in rows:
        if not r["days"]:
            lines.append("• أسبوع %s — مفيش إجابات" % r["start"])
            continue
        lines.append("• أسبوع %s — <b>%d</b> يوم · <b>%d</b> صح (%d%%)"
                     % (r["start"], r["days"], r["right"], r["pct"]))
    have = [r for r in rows if r["days"]]
    if len(have) >= 2:
        d = (have[0]["pct"] or 0) - (have[1]["pct"] or 0)
        lines.append("")
        if d >= 10:
            lines.append("📈 دقتك أحسن بـ%d نقطة عن الأسبوع اللي فات." % int(d))
        elif d <= -10:
            lines.append("📉 دقتك نزلت %d نقطة — راجع الأسئلة اللي فوّتتها: "
                         "<code>/qotdmissed</code>" % int(abs(d)))
        else:
            lines.append("➖ دقتك ثابتة — جرّب تجاوب كل يوم عشان السلسلة تكبر.")
    lines.append("")
    lines.append("سلسلتك: <code>/qotdstreak</code> · المراجعة: <code>/qotdreview</code>")
    return "\n".join(lines)


# --------------------------------------------------- أخطاء ظهرت مقابل اتصححت
def mistake_window(uid, days=7):
    """في آخر كام يوم: كام خطأ جديد ظهر، وكام خطأ اتصحح."""
    uid = int(uid)
    span = max(1, int(days))
    start = today() - dt.timedelta(days=span - 1)
    d0, _d1 = day_bounds(start)
    new_row = _one("SELECT COUNT(*) n FROM mistakes WHERE user_id=? AND seen_at>=?",
                   (uid, d0)) or {}
    fix_row = _one("SELECT COUNT(*) n FROM px_events WHERE user_id=? "
                   "AND kind='mistake_fixed' AND ts>=?", (uid, d0)) or {}
    new = int(new_row.get("n") or 0)
    fixed = int(fix_row.get("n") or 0)
    return {"days": span, "new": new, "fixed": fixed, "net": new - fixed,
            "open": open_mistakes(uid)}


def mistake_window_text(uid, days=7):
    d = mistake_window(uid, days)
    lines = ["🧾 <b>أخطاء ظهرت مقابل اتصححت</b> — آخر %d يوم" % d["days"], ""]
    if not d["new"] and not d["fixed"] and not d["open"]:
        lines.append("مفيش أخطاء مسجلة — تمام 👌")
        lines.append("")
        lines.append("ابدأ: <code>/daily</code>")
        return "\n".join(lines)
    lines.append("ظهر جديد: <b>%d</b>" % d["new"])
    lines.append("اتصلح: <b>%d</b>" % d["fixed"])
    lines.append("أخطاء مفتوحة دلوقتي: <b>%d</b>" % d["open"])
    lines.append("")
    if d["net"] > 0:
        lines.append("⚠️ الأخطاء بتزيد أسرع من ما بتصلحها (+%d)." % d["net"])
        lines.append("خصص ١٠ دقايق: <code>/mistakes</code> — ٣ أخطاء بس النهارده.")
    elif d["net"] < 0:
        lines.append("✅ بتصلح أكتر من اللي بتغلط فيه (%d)." % abs(d["net"]))
    else:
        lines.append("➖ متعادل — حاول تصلح خطأ زيادة النهارده.")
    if d["fixed"]:
        goal = fix_goal_state(uid)
        if goal["goal"]:
            lines.append("")
            lines.append("هدفك الأسبوعي: %d من %d — <code>/fixgoal</code>"
                         % (goal["done"], goal["goal"]))
    return "\n".join(lines)


# --------------------------------------------------- مبارزاتك الأسبوع ده
def duel_week(uid, days=7):
    """نتايج مبارزاتك في آخر كام يوم + اللي قبله للمقارنة."""
    uid = int(uid)
    span = max(1, int(days))
    cur_start = today() - dt.timedelta(days=span - 1)
    prev_start = cur_start - dt.timedelta(days=span)
    c0, _c1 = day_bounds(cur_start)
    p0, _p1 = day_bounds(prev_start)

    def tally(since, until=None):
        if until:
            rows = _all("SELECT host, guest, host_score, guest_score FROM px_duel "
                        "WHERE (host=? OR guest=?) AND state NOT IN ('waiting','live') "
                        "AND created>=? AND created<?", (uid, uid, since, until))
        else:
            rows = _all("SELECT host, guest, host_score, guest_score FROM px_duel "
                        "WHERE (host=? OR guest=?) AND state NOT IN ('waiting','live') "
                        "AND created>=?", (uid, uid, since))
        w = l = dr = 0
        for r in rows:
            mine = int(r["host_score"] or 0) if int(r["host"]) == uid else int(r["guest_score"] or 0)
            theirs = int(r["guest_score"] or 0) if int(r["host"]) == uid else int(r["host_score"] or 0)
            if mine > theirs:
                w += 1
            elif mine < theirs:
                l += 1
            else:
                dr += 1
        return {"games": len(rows), "wins": w, "losses": l, "draws": dr,
                "pct": int(round(100.0 * w / len(rows))) if rows else None}

    waiting = _scalar("SELECT COUNT(*) FROM px_duel WHERE host=? AND state='waiting'", (uid,))
    return {"days": span, "now": tally(c0), "prev": tally(p0, c0),
            "waiting": int(waiting or 0)}


def duel_week_text(uid, days=7):
    d = duel_week(uid, days)
    cur = d["now"]
    lines = ["⚔️ <b>مبارزاتك</b> — آخر %d يوم" % d["days"], ""]
    if not cur["games"]:
        lines.append("مفيش مبارزات خلصت في الفترة دي.")
        if d["waiting"]:
            lines.append("عندك <b>%d</b> تحدي مستني خصم — <code>/duels</code>"
                         % d["waiting"])
        lines.append("")
        lines.append("ابدأ تحدي: <code>/duel</code>")
        return "\n".join(lines)
    lines.append("لعبت: <b>%d</b> · كسبت <b>%d</b> · خسرت <b>%d</b> · تعادل <b>%d</b>"
                 % (cur["games"], cur["wins"], cur["losses"], cur["draws"]))
    lines.append("نسبة الفوز: <b>%d%%</b>" % (cur["pct"] or 0))
    lines.append(bar(cur["pct"] or 0))
    if d["waiting"]:
        lines.append("")
        lines.append("⏳ <b>%d</b> تحدي مستني خصم — <code>/duels</code>" % d["waiting"])
    prev = d["prev"]
    lines.append("")
    if prev["games"]:
        lines.append("الأسبوع اللي فات: %d مباراة · %d فوز (%d%%)"
                     % (prev["games"], prev["wins"], prev["pct"] or 0))
        diff = (cur["pct"] or 0) - (prev["pct"] or 0)
        if diff >= 15:
            lines.append("📈 مستواك في المبارزات اتحسن بـ%d نقطة." % int(diff))
        elif diff <= -15:
            lines.append("📉 نزلت %d نقطة — العب مع خصم أقرب لمستواك." % int(abs(diff)))
        else:
            lines.append("➖ مستواك ثابت.")
    else:
        lines.append("💡 أول مباراة ليك في الفترة دي — كمّل: <code>/duel</code>")
    return "\n".join(lines)


# --------------------------------------------------- أحسن وقت لجلسات التركيز
def focus_best(uid, days=30):
    """جلسات التركيز المكتملة موزعة على ساعات اليوم."""
    uid = int(uid)
    span = max(1, int(days))
    start = (today() - dt.timedelta(days=span - 1)).isoformat()
    buckets = {}
    total_min = 0
    sessions = 0
    for r in _all("SELECT minutes, started FROM px_focus WHERE user_id=? AND state='done' "
                  "AND substr(started,1,10)>=?", (uid, start)):
        try:
            h = int(str(r.get("started") or "")[11:13])
            m = int(r.get("minutes") or 0)
        except ValueError:
            continue
        b = buckets.setdefault(h, {"n": 0, "m": 0})
        b["n"] += 1
        b["m"] += m
        total_min += m
        sessions += 1
    rows = [{"h": h, "n": v["n"], "m": v["m"]} for h, v in sorted(buckets.items())]
    best = max(rows, key=lambda r: (r["n"], r["m"])) if rows else None
    return {"days": span, "rows": rows, "sessions": sessions, "minutes": total_min,
            "avg": (total_min / float(sessions)) if sessions else 0.0, "best": best}


def focus_best_text(uid, days=30):
    d = focus_best(uid, days)
    lines = ["⏱ <b>أحسن وقت لجلسات التركيز</b> — آخر %d يوم" % d["days"], ""]
    if not d["sessions"]:
        lines.append("مفيش جلسات تركيز مكتملة في الفترة دي.")
        lines.append("")
        lines.append("ابدأ جلسة: <code>/focus</code>")
        return "\n".join(lines)
    lines.append("جلسات مكتملة: <b>%d</b> · إجمالي <b>%d</b> دقيقة"
                 % (d["sessions"], d["minutes"]))
    lines.append("متوسط الجلسة: <b>%d</b> دقيقة" % int(round(d["avg"])))
    lines.append("")
    for r in d["rows"]:
        lines.append("• %d:00 — %s %d جلسة (%d دقيقة)"
                     % (r["h"], "█" * min(10, r["n"]), r["n"], r["m"]))
    best = d["best"]
    lines.append("")
    if best:
        lines.append("🏆 أحسن ساعة ليك: <b>%d:00</b> — %d جلسة كاملة." % (best["h"], best["n"]))
        lines.append("خطّط مذاكرتك التقيلة حوالي الساعة دي، وحط أسهل حاجة في غيرها.")
    return "\n".join(lines)


# --------------------------------------------------- سلسلة الدروس
def lesson_days(uid, days=60):
    """الأيام اللي فتحت فيها درس جديد على الأقل."""
    uid = int(uid)
    span = max(1, int(days))
    start = today() - dt.timedelta(days=span - 1)
    d0, _d1 = day_bounds(start)
    out = set()
    for r in _all("SELECT seen_at FROM lesson_progress WHERE user_id=? AND seen_at>=?",
                  (uid, d0)):
        day = _local_day_of(str(r.get("seen_at") or ""))
        if day:
            out.add(day.isoformat())
    return out


def lesson_streak(uid, days=60):
    """أيام ورا بعض فتحت فيهم دروس + أطول سلسلة في الفترة."""
    had = lesson_days(uid, days)
    td = today()
    probe = td
    if td.isoformat() not in had:
        probe = td - dt.timedelta(days=1)
    streak = 0
    while probe.isoformat() in had and streak < int(days):
        streak += 1
        probe = probe - dt.timedelta(days=1)
    best = 0
    run = 0
    prev = None
    for d in sorted(had):
        try:
            dd = dt.date.fromisoformat(d)
        except ValueError:
            continue
        if prev is not None and (dd - prev).days == 1:
            run += 1
        else:
            run = 1
        best = max(best, run)
        prev = dd
    return {"streak": streak, "best": best, "days": len(had),
            "today": td.isoformat() in had, "span": int(days)}


def lesson_streak_text(uid, days=60):
    d = lesson_streak(uid, days)
    lines = ["📖 <b>سلسلة الدروس</b>", ""]
    if not d["days"]:
        lines.append("لسه ما فتحتش أي درس في آخر %d يوم." % d["span"])
        lines.append("")
        lines.append("ابدأ من <code>/resume</code>")
        return "\n".join(lines)
    lines.append("سلسلتك: <b>%d</b> يوم ورا بعض" % d["streak"])
    lines.append("أطول سلسلة في الفترة: <b>%d</b> يوم" % d["best"])
    lines.append("أيام فتحت فيها دروس: <b>%d</b> من %d" % (d["days"], d["span"]))
    lines.append("")
    if d["today"]:
        lines.append("✅ فتحت درس النهارده — السلسلة مكملة.")
    elif d["streak"]:
        lines.append("⚠️ لسه ما فتحتش درس النهارده — درس واحد بس يكفي عشان تكمل.")
        lines.append("<code>/resume</code>")
    else:
        lines.append("ابدأ سلسلة جديدة النهارده: <code>/resume</code>")
    if d["best"] > d["streak"]:
        lines.append("")
        lines.append("💡 أحسن سلسلة ليك %d يوم — فاضل %d عشان تكسرها."
                     % (d["best"], d["best"] - d["streak"]))
    return "\n".join(lines)


# --------------------------------------------------- المحفوظات اللي لسه بتغلط فيها
def saved_check(uid, limit=20):
    """أسئلتك المحفوظة وحالتها: لسه بتغلط فيها ولا اتقنتها."""
    uid = int(uid)
    out = []
    for r in bm_list(uid, limit):
        lv, qi = r["level"], r["qidx"]
        wrong = _one("SELECT hits, mastered FROM mistakes WHERE user_id=? AND level=? "
                     "AND qidx=?", (uid, lv, qi)) or {}
        srs = _one("SELECT reps, interval_days FROM px_srs WHERE user_id=? AND level=? "
                   "AND qidx=?", (uid, lv, qi)) or {}
        hits = int(wrong.get("hits") or 0)
        mastered = bool(int(wrong.get("mastered") or 0))
        reps = int(srs.get("reps") or 0)
        iv = int(srs.get("interval_days") or 0)
        out.append({"level": lv, "qidx": qi, "hits": hits, "mastered": mastered,
                    "reps": reps, "interval": iv, "saved": r["ts"],
                    "ok": (hits == 0 and reps >= 3 and iv >= 7)})
    return out


def saved_check_text(uid, limit=20):
    rows = saved_check(uid, limit)
    lines = ["🔖 <b>محفوظاتك وحالتها</b>", ""]
    if not rows:
        lines.append("مفيش أسئلة محفوظة.")
        lines.append("")
        lines.append("احفظ سؤال: <code>/save 2 3</code>")
        return "\n".join(lines)
    ok = [r for r in rows if r["ok"]]
    weak = [r for r in rows if not r["ok"]]
    lines.append("محفوظاتك: <b>%d</b> · اتقنتها: <b>%d</b> · لسه محتاجة: <b>%d</b>"
                 % (len(rows), len(ok), len(weak)))
    lines.append("")
    for r in weak[:8]:
        bits = []
        if r["hits"]:
            bits.append("غلطتها %d مرة" % r["hits"])
        if r["reps"]:
            bits.append("مراجعات %d" % r["reps"])
        if not bits:
            bits.append("لسه ما جربتهاش")
        lines.append("• م%d سؤال %d — %s" % (r["level"], r["qidx"], " · ".join(bits)))
    lines.append("")
    if weak:
        w = weak[0]
        lines.append("ابدأ بـ<b>م%d سؤال %d</b> — راجعه في <code>/cards</code>."
                     % (w["level"], w["qidx"]))
    else:
        lines.append("🎉 كل محفوظاتك اتقنتها — احفظ سؤال جديد.")
    return "\n".join(lines)


# --------------------------------------------------- محاكاة من أضعف مستوياتك
def weak_mock_pick(uid, n=None):
    """أسئلة من أضعف مستوياتك — للامتحان القريب."""
    uid = int(uid)
    n = int(n or MOCK_N)
    levels = []
    for w in exam_weak_levels(uid, limit=6):
        try:
            levels.append(int(w.get("lv") or 0))
        except (TypeError, ValueError):
            continue
    pool = [(lv, q) for lv, q in mcq_pool(C.levels_count()) if lv in levels]
    if len(pool) < n:
        extra = [(lv, q) for lv, q in pool_for(uid, n * 2) if (lv, q) not in pool]
        pool += extra
    if not pool:
        return []
    rnd = random.Random("weak:%d:%s" % (uid, week_key()))
    return [list(p) for p in rnd.sample(pool, min(n, len(pool)))]


def weak_mock_start(uid):
    """يبدأ محاكاة من أضعف المستويات (أو يكمل اللي شغالة)."""
    uid = int(uid)
    live = mock_live(uid)
    if live:
        if _parse_ts(live["deadline"]) <= now():
            mock_finish(uid, live)
        else:
            return mock_view(uid)
    picked = weak_mock_pick(uid)
    if not picked:
        return "مفيش أسئلة متاحة.", _home_kb()
    started = now()
    deadline = started + dt.timedelta(minutes=MOCK_MINUTES)
    _exec("INSERT INTO px_mock(user_id,picked,answers,started,deadline,state,total) "
          "VALUES(?,?, '{}', ?, ?, 'live', ?)",
          (uid, json.dumps(picked), started.isoformat(timespec="seconds"),
           deadline.isoformat(timespec="seconds"), len(picked)))
    note_event(uid, "mock_start", "weak:%d" % len(picked))
    return mock_view(uid)


# --------------------------------------------------- الأسئلة اللي بتسيبها فاضية
def mock_blank(uid, limit=20):
    """آخر محاكاة: كام سؤال سيبتهم فاضي، وفي أي مستوى."""
    uid = int(uid)
    out = []
    for r in _all("SELECT picked, answers, score, total, started FROM px_mock "
                  "WHERE user_id=? AND state='done' ORDER BY id DESC LIMIT ?",
                  (uid, int(limit))):
        try:
            picked = json.loads(r.get("picked") or "[]")
            answers = json.loads(r.get("answers") or "{}")
        except (ValueError, TypeError):
            continue
        total = int(r.get("total") or len(picked) or 0)
        answered = 0
        for k in answers.keys():
            try:
                int(k)
                answered += 1
            except (TypeError, ValueError):
                continue
        blank = max(0, total - answered)
        levels = []
        for i, p in enumerate(picked):
            if str(i) in answers:
                continue
            try:
                levels.append(int(p[0]))
            except (TypeError, IndexError, ValueError):
                continue
        out.append({"d": str(r.get("started") or "")[:10], "total": total,
                    "answered": answered, "blank": blank,
                    "score": int(r.get("score") or 0), "levels": levels})
    return out


def mock_blank_text(uid, limit=20):
    rows = mock_blank(uid, limit)
    lines = ["⏳ <b>الأسئلة اللي بتسيبها فاضية</b>", ""]
    if not rows:
        lines.append("مفيش محاكاة مكتملة لسه.")
        lines.append("")
        lines.append("ابدأ: <code>/mock</code>")
        return "\n".join(lines)
    total_q = sum(r["total"] for r in rows)
    total_blank = sum(r["blank"] for r in rows)
    pct = int(round(100.0 * total_blank / total_q)) if total_q else 0
    lines.append("محاكاة: <b>%d</b> · أسئلة: <b>%d</b> · سيبتها فاضية: <b>%d</b> (%d%%)"
                 % (len(rows), total_q, total_blank, pct))
    lines.append(bar(100 - pct))
    lines.append("")
    for r in rows[:5]:
        lines.append("• %s — %d/%d فاضي · نتيجة %d/%d"
                     % (r["d"][5:] or "—", r["blank"], r["total"], r["score"], r["total"]))
    lv_count = {}
    for r in rows:
        for lv in r["levels"]:
            lv_count[lv] = lv_count.get(lv, 0) + 1
    if lv_count:
        worst = max(sorted(lv_count.items()), key=lambda kv: kv[1])
        lines.append("")
        lines.append("أكتر مستوى بتسيبه فاضي: <b>م%d</b> (%d سؤال)."
                     % (worst[0], worst[1]))
    lines.append("")
    if pct >= 20:
        lines.append("⚠️ بتسيب %d%% من الأسئلة فاضية — جاوب حتى بالتخمين، مفيش خصم." % pct)
    elif pct > 0:
        lines.append("💡 سبت شوية فاضية — جرّب تحل بوقت أقل عشان تلحق الكل.")
    else:
        lines.append("✅ بتجاوب كل الأسئلة — تمام.")
    lines.append("محاكاة على أضعف مستوياتك: <code>/weakmock</code>")
    return "\n".join(lines)


# --------------------------------------------------- تحدي شخصي
CHALLENGE_KEY = "challenge"


def challenge_state(uid):
    """حالة تحديك الشخصي: الهدف، الأيام، واللي عملته."""
    uid = int(uid)
    raw = meta_get("%s:%d" % (CHALLENGE_KEY, uid), "")
    data = {}
    if raw:
        try:
            data = json.loads(raw)
        except (ValueError, TypeError):
            data = {}
    goal = int(data.get("goal") or 0)
    days = int(data.get("days") or 3)
    start = str(data.get("start") or "")
    out = {"goal": goal, "days": days, "start": start, "done": 0, "pct": 0,
           "active": False, "end": "", "left": 0, "left_days": 0}
    if not goal or not start:
        return out
    try:
        start_day = dt.date.fromisoformat(start)
    except ValueError:
        return out
    end_day = start_day + dt.timedelta(days=days - 1)
    d0, _d1 = day_bounds(start_day)
    row = _one("SELECT COUNT(*) n FROM px_events WHERE user_id=? AND ts>=? AND kind IN "
               "('daily_answer','srs_answer','qotd','drill_answer')", (uid, d0)) or {}
    done = int(row.get("n") or 0)
    out.update({"done": done, "end": end_day.isoformat(),
                "pct": min(100, int(round(100.0 * done / goal))),
                "left": max(0, goal - done),
                "left_days": max(0, (end_day - today()).days + 1),
                "active": today() <= end_day and done < goal})
    return out


def set_challenge(uid, value, days=3):
    uid = int(uid)
    try:
        goal = int(str(value).strip())
    except (TypeError, ValueError):
        return False, "اكتب رقم الأسئلة: <code>/challenge 30</code>"
    if goal == 0:
        meta_set("%s:%d" % (CHALLENGE_KEY, uid), "")
        return True, "اتلغى التحدي."
    if goal < 5 or goal > 500:
        return False, "الهدف لازم يكون بين ٥ و٥٠٠ سؤال."
    meta_set("%s:%d" % (CHALLENGE_KEY, uid),
             json.dumps({"goal": goal, "days": int(days), "start": today().isoformat()}))
    return True, ("🔥 تحدي جديد: <b>%d</b> سؤال في <b>%d</b> يوم — يبدأ من النهارده."
                  % (goal, int(days)))


def challenge_text(uid):
    d = challenge_state(uid)
    lines = ["🔥 <b>تحديك الشخصي</b>", ""]
    if not d["goal"]:
        lines.append("مفيش تحدي شغال.")
        lines.append("")
        lines.append("ابدأ واحد: <code>/challenge 30</code> — ٣٠ سؤال في ٣ أيام.")
        return "\n".join(lines)
    lines.append("الهدف: <b>%d</b> سؤال في <b>%d</b> أيام (لحد <b>%s</b>)"
                 % (d["goal"], d["days"], d["end"]))
    lines.append("عملت: <b>%d</b> سؤال" % d["done"])
    lines.append(bar(d["pct"]))
    lines.append("")
    if d["done"] >= d["goal"]:
        lines.append("🎉 خلّصت التحدي! اعمل واحد أكبر: <code>/challenge %d</code>"
                     % (d["goal"] * 2))
    elif d["active"]:
        per_day = -(-d["left"] // max(1, d["left_days"]))
        lines.append("فاضل <b>%d</b> سؤال في <b>%d</b> يوم — يعني <b>%d</b> في اليوم."
                     % (d["left"], d["left_days"], per_day))
        lines.append("أسرع طريق: <code>/daily</code> · <code>/cards</code> · <code>/weakmock</code>")
    else:
        lines.append("⏳ التحدي خلص وقته — ابدأ واحد جديد: <code>/challenge %d</code>"
                     % d["goal"])
    return "\n".join(lines)


# --------------------------------------------------- أضعف مستويات الفصل (للمشرف)
def class_weak(limit=6, min_answers=10):
    """مستويات الفصل اللي محتاجة شغل: دقة واطية + طلاب متوقفين فيها."""
    stats = level_stats(60)
    total_row = _one("SELECT COUNT(*) n FROM registrations") or {}
    total = int(total_row.get("n") or 0) or 1
    out = []
    for r in stats:
        lv = int(r["level"] or 0)
        acc = r["acc"]
        if acc is None:
            continue
        try:
            data = C.level(lv)
            need = len(data["lessons"])
        except Exception:  # noqa: BLE001
            continue
        row = _one("SELECT COUNT(*) n FROM (SELECT user_id, COUNT(*) c FROM lesson_progress "
                   "WHERE level=? GROUP BY user_id HAVING c>=?) t", (lv, need)) or {}
        finished = int(row.get("n") or 0)
        stuck = max(0, total - finished)
        out.append({"level": lv, "acc": acc, "answers": int(r["answers"] or 0),
                    "students": int(r["students"] or 0), "finished": finished,
                    "stuck": stuck,
                    "score": (100.0 - acc) + 30.0 * (stuck / float(total))})
    out = [r for r in out if r["answers"] >= int(min_answers)]
    out.sort(key=lambda r: -r["score"])
    return out[:int(limit)]


def class_weak_text(limit=6):
    rows = class_weak(limit)
    lines = ["🎯 <b>أضعف مستويات الفصل</b>", ""]
    if not rows:
        lines.append("مفيش إجابات كفاية للحكم على المستويات لسه.")
        return "\n".join(lines)
    for r in rows:
        lines.append("• مستوى <b>%d</b> — دقة الفصل <b>%d%%</b> · %d طالب جاوب · %d لسه ما خلصوش"
                     % (r["level"], int(round(r["acc"])), r["students"], r["stuck"]))
    lines.append("")
    top = rows[0]
    lines.append("💡 ابدأ بـ<b>مستوى %d</b>: دقته %d%% — اعمل عليه حصة مراجعة."
                 % (top["level"], int(round(top["acc"]))))
    lines.append("شوف الأسئلة الأصعب: <code>/topmissed</code> · "
                 "أصعب سؤال لكل مستوى: <code>/levelstats</code>")
    return "\n".join(lines)


# --------------------------------------------------- تاريخ تحدي الستين ثانية
def sprint_stats(uid, limit=50):
    """جلسات تحدي الستين ثانية المكتملة + أحسن نتيجة + آخر ٧ أيام."""
    uid = int(uid)
    rows = []
    for r in _all("SELECT score, total, started FROM px_sprint WHERE user_id=? "
                  "AND state='done' ORDER BY id DESC LIMIT ?", (uid, int(limit))):
        total = int(r.get("total") or 0)
        score = int(r.get("score") or 0)
        rows.append({"d": str(r.get("started") or "")[:10], "score": score,
                     "total": total,
                     "pct": int(round(100.0 * score / total)) if total else 0})
    week_start = (today() - dt.timedelta(days=6)).isoformat()
    recent = [r for r in rows if r["d"] >= week_start]
    return {"rows": rows, "sessions": len(rows),
            "best": max([r["score"] for r in rows], default=0),
            "avg": (sum(r["pct"] for r in rows) / float(len(rows))) if rows else 0.0,
            "week": len(recent),
            "week_avg": (sum(r["pct"] for r in recent) / float(len(recent))) if recent else 0.0}


def sprint_stats_text(uid):
    d = sprint_stats(uid)
    lines = ["⚡ <b>تحدي الستين ثانية</b>", ""]
    if not d["sessions"]:
        lines.append("مفيش جلسات تحدي مسجلة لسه.")
        lines.append("")
        lines.append("ابدأ: <code>/sprint</code>")
        return "\n".join(lines)
    lines.append("جلسات: <b>%d</b> · أحسن نتيجة: <b>%d</b> سؤال" % (d["sessions"], d["best"]))
    lines.append("متوسط دقتك: <b>%d%%</b>" % int(round(d["avg"])))
    lines.append("")
    if d["week"]:
        lines.append("آخر ٧ أيام: <b>%d</b> جلسة · متوسط <b>%d%%</b>"
                     % (d["week"], int(round(d["week_avg"]))))
        if d["week_avg"] >= d["avg"]:
            lines.append("📈 الأسبوع ده أحسن من متوسطك العام.")
        else:
            lines.append("📉 الأسبوع ده أقل من متوسطك — جرّب جلسة النهارده.")
    else:
        lines.append("⚠️ مفيش جلسة في آخر ٧ أيام — <code>/sprint</code> دقيقة واحدة.")
    lines.append("")
    lines.append("<b>آخر ٥ جلسات:</b>")
    for r in d["rows"][:5]:
        lines.append("• %s — %d/%d (%d%%)"
                     % (r["d"][5:] or "—", r["score"], r["total"], r["pct"]))
    return "\n".join(lines)


# --------------------------------------------------- نقاطك جاية منين
XP_LABELS = {
    "daily": "تحدي اليوم", "mock": "المحاكاة", "card": "بطاقات المراجعة",
    "srs": "بطاقات المراجعة", "focus": "جلسات التركيز", "drill": "التدريب",
    "qotd": "سؤال اليوم", "sprint": "الستين ثانية", "place": "تحديد المستوى",
    "duel": "المبارزات", "cert": "الشهادات", "badge": "الأوسمة",
    "ref_inviter": "دعوة أصحاب", "ref_invited": "دعوة صاحبك", "code": "تحدي الكود",
    "mistake": "إصلاح الأخطاء", "streak": "السلسلة", "goal": "الأهداف",
}


def xp_breakdown(uid, days=30):
    """منين جت نقاطك في آخر كام يوم."""
    uid = int(uid)
    span = max(1, int(days))
    start = today() - dt.timedelta(days=span - 1)
    d0, _d1 = day_bounds(start)
    per = {}
    total = 0
    for r in _all("SELECT data FROM px_events WHERE user_id=? AND kind='xp' AND ts>=?",
                  (uid, d0)):
        data = str(r.get("data") or "")
        kind, _sep, val = data.rpartition(":")
        try:
            v = int(val)
        except ValueError:
            continue
        kind = kind or "غير معروف"
        per[kind] = per.get(kind, 0) + v
        total += v
    rows = [{"k": k, "xp": v, "pct": int(round(100.0 * v / total)) if total else 0}
            for k, v in per.items()]
    rows.sort(key=lambda r: -r["xp"])
    return {"rows": rows, "total": total, "days": span}


def xp_breakdown_text(uid, days=30):
    d = xp_breakdown(uid, days)
    lines = ["🔍 <b>نقاطك جاية منين</b> — آخر %d يوم" % d["days"], ""]
    if not d["total"]:
        lines.append("مفيش نقاط في الفترة دي.")
        lines.append("")
        lines.append("ابدأ: <code>/daily</code>")
        return "\n".join(lines)
    lines.append("إجمالي نقاطك: <b>%d XP</b>" % d["total"])
    lines.append("")
    for r in d["rows"][:6]:
        label = XP_LABELS.get(r["k"], r["k"])
        lines.append("• %s — <b>%d</b> XP (%d%%) %s"
                     % (esc(label), r["xp"], r["pct"], bar(min(100, r["pct"]))))
    lines.append("")
    top = d["rows"][0]
    lines.append("💡 أكتر حاجة بتجيبلك نقاط: <b>%s</b>."
                 % esc(XP_LABELS.get(top["k"], top["k"])))
    if len(d["rows"]) == 1:
        lines.append("جرّب تنوّع: <code>/mock</code> و<code>/cards</code> بيدّوا نقاط أكتر.")
    return "\n".join(lines)


# --------------------------------------------------- دقة المحاكاة لكل مستوى
def mock_level(uid, limit=20):
    """دقتك في أسئلة المحاكاة، مستوى بمستوى (بمقارنة إجاباتك بالإجابة الصح)."""
    uid = int(uid)
    per = {}
    for r in _all("SELECT picked, answers FROM px_mock WHERE user_id=? AND state='done' "
                  "ORDER BY id DESC LIMIT ?", (uid, int(limit))):
        try:
            picked = json.loads(r.get("picked") or "[]")
            answers = json.loads(r.get("answers") or "{}")
        except (ValueError, TypeError):
            continue
        for i, p in enumerate(picked):
            key_s = str(i)
            if key_s not in answers:
                continue
            try:
                lv = int(p[0])
                qi = int(p[1])
            except (TypeError, IndexError, ValueError):
                continue
            q = q_of(lv, qi) or {}
            if not q:
                continue
            try:
                right = int(q.get("answer", -1))
                given = int(answers[key_s])
            except (TypeError, ValueError):
                continue
            b = per.setdefault(lv, {"n": 0, "ok": 0})
            b["n"] += 1
            if given == right:
                b["ok"] += 1
    out = []
    for lv, b in per.items():
        out.append({"level": lv, "n": b["n"], "ok": b["ok"],
                    "pct": int(round(100.0 * b["ok"] / b["n"])) if b["n"] else 0})
    out.sort(key=lambda r: (r["pct"], -r["n"]))
    return out


def mock_level_text(uid):
    rows = mock_level(uid)
    lines = ["🧪 <b>دقتك في المحاكاة لكل مستوى</b>", ""]
    if not rows:
        lines.append("مفيش محاكاة فيها إجابات كفاية.")
        lines.append("")
        lines.append("ابدأ: <code>/mock</code>")
        return "\n".join(lines)
    total_n = sum(r["n"] for r in rows)
    total_ok = sum(r["ok"] for r in rows)
    lines.append("أسئلة محلولة في المحاكاة: <b>%d</b> · دقة <b>%d%%</b>"
                 % (total_n, int(round(100.0 * total_ok / total_n)) if total_n else 0))
    lines.append("")
    for r in rows[:8]:
        lines.append("• مستوى %d — %s <b>%d%%</b> (%d من %d)"
                     % (r["level"], bar(r["pct"]), r["pct"], r["ok"], r["n"]))
    lines.append("")
    weak = [r for r in rows if r["n"] >= 3]
    if weak:
        lines.append("⚠️ أضعف مستوى في المحاكاة: <b>م%d</b> بدقة %d%%."
                     % (weak[0]["level"], weak[0]["pct"]))
        lines.append("محاكاة مركّزة عليه: <code>/weakmock</code>")
    else:
        lines.append("💡 محتاج ٣ أسئلة على الأقل في المستوى عشان الحكم يبان.")
    return "\n".join(lines)


# --------------------------------------------------- رحلتك من أول يوم
def journey(uid):
    """من أول يوم لآخر نشاط: أيام نشاط، سلسلة، وطول الرحلة."""
    uid = int(uid)
    first = _scalar("SELECT MIN(created) FROM registrations WHERE user_id=?", (uid,))
    last = last_activity_at(uid)
    first_day = _local_day_of(str(first or "")) if first else None
    last_day = _local_day_of(last) if last else None
    days = None
    if first_day:
        end = last_day or today()
        days = max(0, (end - first_day).days) + 1
    days_set = set()
    for r in _all("SELECT DISTINCT substr(ts,1,10) d FROM px_events WHERE user_id=?", (uid,)):
        if r.get("d"):
            days_set.add(str(r["d"]))
    for r in _all("SELECT seen_at FROM lesson_progress WHERE user_id=?", (uid,)):
        day = _local_day_of(str(r.get("seen_at") or ""))
        if day:
            days_set.add(day.isoformat())
    for r in _all("SELECT started FROM px_mock WHERE user_id=?", (uid,)):
        day = _local_day_of(str(r.get("started") or ""))
        if day:
            days_set.add(day.isoformat())
    active_days = len(days_set)
    lessons = 0
    try:
        lessons = sum(db.lessons_seen_all(uid).values())
    except Exception:  # noqa: BLE001
        lessons = 0
    row = _one("SELECT streak, best_streak, xp FROM students WHERE user_id=?", (uid,)) or {}
    return {"first": first_day.isoformat() if first_day else "",
            "last": last_day.isoformat() if last_day else "",
            "days": days, "active_days": int(active_days or 0), "lessons": lessons,
            "streak": int(row.get("streak") or 0), "best": int(row.get("best_streak") or 0),
            "xp": int(row.get("xp") or 0)}


def journey_text(uid):
    d = journey(uid)
    lines = ["🧭 <b>رحلتك</b>", ""]
    if not d["first"]:
        lines.append("مفيش تسجيل لسه — سجّل الأول: <code>/start</code>")
        return "\n".join(lines)
    lines.append("بدأت: <b>%s</b>" % d["first"])
    if d["last"]:
        lines.append("آخر نشاط: <b>%s</b>" % d["last"])
    if d["days"] is not None:
        lines.append("طول الرحلة: <b>%d</b> يوم" % d["days"])
    lines.append("")
    lines.append("أيام نشاط: <b>%d</b>" % d["active_days"])
    if d["days"]:
        rate = int(round(100.0 * d["active_days"] / d["days"]))
        lines.append("نسبة الانتظام: <b>%d%%</b>" % min(100, rate))
        lines.append(bar(min(100, rate)))
    lines.append("دروس فتحتها: <b>%d</b>" % d["lessons"])
    lines.append("نقاطك: <b>%d</b> XP" % d["xp"])
    lines.append("سلسلتك: <b>%d</b> · أحسن سلسلة: <b>%d</b>" % (d["streak"], d["best"]))
    lines.append("")
    if d["active_days"] and d["days"] and d["active_days"] >= d["days"] * 0.7:
        lines.append("🔥 إنت منتظم — ده أهم من أي حاجة تانية.")
    elif d["active_days"]:
        lines.append("💡 حاول تذاكر يوم بعد يوم على الأقل: <code>/daily</code>")
    return "\n".join(lines)


# --------------------------------------------------- أسئلة الفصل بتغلط فيها (للمشرف)
def class_confused(limit=8, min_answers=3, max_pct=60):
    """أسئلة إجاباتها غلط عند أغلب الفصل — تستاهل شرح في الحصة."""
    out = []
    for r in _all("SELECT level, qidx, COUNT(*) n, COALESCE(SUM(correct),0) c "
                  "FROM quiz_answers GROUP BY level, qidx HAVING COUNT(*)>=? "
                  "ORDER BY (1.0*COALESCE(SUM(correct),0)/COUNT(*)) ASC, COUNT(*) DESC",
                  (int(min_answers),)):
        n = int(r.get("n") or 0)
        c = int(r.get("c") or 0)
        if not n:
            continue
        pct = int(round(100.0 * c / n))
        if pct > int(max_pct):
            continue
        out.append({"level": int(r.get("level") or 0), "qidx": int(r.get("qidx") or 0),
                    "n": n, "ok": c, "pct": pct,
                    "q": str((q_of(int(r.get("level") or 0), int(r.get("qidx") or 0)) or {})
                             .get("q") or "")})
        if len(out) >= int(limit):
            break
    return out


def class_confused_text(limit=8):
    rows = class_confused(limit)
    lines = ["🧩 <b>أسئلة الفصل بتغلط فيها</b>", ""]
    if not rows:
        lines.append("مفيش سؤال عليه إجابات كفاية لسه.")
        return "\n".join(lines)
    for r in rows:
        head = "• م%d سؤال %d — <b>%d%%</b> صح (%d من %d)" % (
            r["level"], r["qidx"], r["pct"], r["ok"], r["n"])
        lines.append(head)
        if r["q"]:
            lines.append("  <i>%s</i>" % clip(r["q"], 60))
    lines.append("")
    worst = rows[0]
    lines.append("💡 اشرح <b>م%d سؤال %d</b> في الحصة — %d%% بس جاوبوه صح."
                 % (worst["level"], worst["qidx"], worst["pct"]))
    lines.append("تفاصيل الطلاب: <code>/studentdrill رقم_الطالب</code>")
    return "\n".join(lines)


# --------------------------------------------------- أضعف مستويات طالب (للمشرف)
def student_drill(uid, limit=5):
    uid = int(uid)
    reg = _one("SELECT name, grade FROM registrations WHERE user_id=?", (uid,))
    if not reg:
        return None
    rows = []
    for r in _all("SELECT level, COUNT(*) n, COALESCE(SUM(correct),0) c FROM quiz_answers "
                  "WHERE user_id=? GROUP BY level", (uid,)):
        n = int(r.get("n") or 0)
        c = int(r.get("c") or 0)
        if not n:
            continue
        rows.append({"level": int(r.get("level") or 0), "n": n, "ok": c,
                     "pct": int(round(100.0 * c / n)),
                     "mistakes": int(_scalar(
                         "SELECT COUNT(*) FROM mistakes WHERE user_id=? AND level=? AND mastered=0",
                         (uid, int(r.get("level") or 0))) or 0)})
    rows.sort(key=lambda r: (r["pct"], -r["mistakes"]))
    return {"name": str(reg.get("name") or "طالب"), "grade": str(reg.get("grade") or ""),
            "rows": rows[:int(limit)]}


def student_drill_text(uid):
    try:
        uid = int(str(uid).strip())
    except (TypeError, ValueError):
        return "رقم الطالب لازم يكون أرقام: <code>/studentdrill 123456</code>"
    d = student_drill(uid)
    if not d:
        return "مفيش طالب مسجل بالرقم ده."
    lines = ["🔎 <b>أضعف مستويات %s</b>" % esc(d["name"]), ""]
    if not d["rows"]:
        lines.append("مفيش إجابات مسجلة للطالب ده لسه.")
        return "\n".join(lines)
    for r in d["rows"]:
        lines.append("• مستوى <b>%d</b> — دقة <b>%d%%</b> (%d من %d) · أخطاء مفتوحة: %d"
                     % (r["level"], r["pct"], r["ok"], r["n"], r["mistakes"]))
    lines.append("")
    w = d["rows"][0]
    lines.append("💡 ابدأ معاه بـ<b>مستوى %d</b> (%d%%)." % (w["level"], w["pct"]))
    lines.append("كارت الطالب كامل: <code>/student %d</code>" % uid)
    return "\n".join(lines)


# --------------------------------------------------- خطوتك الجاية دلوقتي
def next_tip(uid):
    """أهم خطوة واحدة دلوقتي — من غير تخمين: أعلى إشارة في بياناتك."""
    uid = int(uid)
    tips = []
    try:
        if srs_count(uid):
            tips.append({"k": "cards", "score": 70,
                         "text": "عندك <b>%d</b> بطاقة مستحقة — ٥ دقايق مراجعة: "
                                 "<code>/cards</code>" % srs_count(uid)})
    except Exception:  # noqa: BLE001
        pass
    op = open_mistakes(uid)
    if op:
        tips.append({"k": "mistakes", "score": 60,
                     "text": "عندك <b>%d</b> خطأ مفتوح — ابدأ بواحد: <code>/mistakes</code>"
                             % op})
    g = streak_guard(uid)
    if g["streak"] > 0 and not g["safe"] and not g["broken"]:
        tips.append({"k": "streak", "score": 90,
                     "text": "سلسلتك (%d يوم) هتقع لو ما ذاكرتش النهارده — "
                             "<code>/daily</code> ٥ أسئلة وخلاص." % g["streak"]})
    dl = days_left(uid)
    if dl is not None and 0 <= dl <= 7:
        tips.append({"k": "exam", "score": 85,
                     "text": "فاضل <b>%d</b> يوم على الامتحان — شوف خطة المراجعة: "
                             "<code>/examplan</code>" % dl})
    lv = srs_lapse_levels(uid)
    if lv and lv[0]["lapses"] >= 3:
        tips.append({"k": "lapses", "score": 50,
                     "text": "بطاقات مستوى <b>%d</b> بتنساها كتير — راجع شرحه: "
                             "<code>/drill</code>" % lv[0]["level"]})
    if not tips:
        tips.append({"k": "start", "score": 10,
                     "text": "ابدأ أخف حاجة: <code>/daily</code> — ٥ أسئلة ونقاط."})
    tips.sort(key=lambda t: -t["score"])
    return tips[0]


def tip_text(uid):
    t = next_tip(uid)
    lines = ["🧭 <b>خطوتك الجاية</b>", ""]
    lines.append(t["text"])
    lines.append("")
    lines.append("كل حاجة تانية: <code>/next</code> · <code>/mystats</code>")
    return "\n".join(lines)


# --------------------------------------------------- هدف المحاكاة الأسبوعي
MOCK_GOAL_KEY = "mock_goal"


def mock_goal(uid) -> int:
    try:
        return max(0, int(meta_get("%s:%d" % (MOCK_GOAL_KEY, int(uid)), "0") or 0))
    except (TypeError, ValueError):
        return 0


def set_mock_goal(uid, value):
    try:
        n = int(str(value).strip())
    except (TypeError, ValueError):
        return False, "اكتب رقم: <code>/mockgoal 3</code>"
    if n < 0 or n > 21:
        return False, "الهدف لازم يكون بين ٠ و٢١ محاكاة في الأسبوع."
    meta_set("%s:%d" % (MOCK_GOAL_KEY, int(uid)), str(n))
    if n == 0:
        return True, "اتلغى هدف المحاكاة."
    return True, "🎯 هدفك: <b>%d</b> محاكاة في الأسبوع." % n


def week_start_local():
    """أول الأسبوع (السبت) — نفس تقسيم week_days_left."""
    day = today()
    return day - dt.timedelta(days=(day.weekday() + 2) % 7)


def mock_week(uid):
    """كام محاكاة كاملة عملتها الأسبوع ده (من السبت)."""
    uid = int(uid)
    start = week_start_local()
    d0, _d1 = day_bounds(start)
    row = _one("SELECT COUNT(*) n FROM px_mock WHERE user_id=? AND state='done' AND started>=?",
               (uid, d0)) or {}
    return int(row.get("n") or 0)


def mock_goal_state(uid):
    uid = int(uid)
    goal = mock_goal(uid)
    done = mock_week(uid)
    days = week_days_left()
    return {"goal": goal, "done": done, "pct": min(100, int(round(100.0 * done / goal)))
            if goal else 0, "left": max(0, goal - done), "days": days}


def mock_goal_text(uid):
    d = mock_goal_state(uid)
    lines = ["🧪 <b>هدف المحاكاة الأسبوعي</b>", ""]
    if not d["goal"]:
        lines.append("مفيش هدف متظبط.")
        lines.append("")
        lines.append("حدده: <code>/mockgoal 3</code> — ٣ محاكاة في الأسبوع.")
        if d["done"]:
            lines.append("عملت <b>%d</b> محاكاة الأسبوع ده." % d["done"])
        return "\n".join(lines)
    lines.append("عملت: <b>%d</b> من <b>%d</b> محاكاة الأسبوع ده" % (d["done"], d["goal"]))
    lines.append(bar(d["pct"]))
    lines.append("")
    if d["done"] >= d["goal"]:
        lines.append("🎉 خلّصت هدفك — زوّده: <code>/mockgoal %d</code>" % (d["goal"] + 1))
    else:
        per = -(-d["left"] // max(1, d["days"]))
        lines.append("فاضل <b>%d</b> محاكاة في <b>%d</b> يوم — يعني %d في اليوم."
                     % (d["left"], d["days"], per))
        lines.append("ابدأ واحدة: <code>/mock</code> · أو على أضعف مستوياتك: <code>/weakmock</code>")
    return "\n".join(lines)


# --------------------------------------------------- تحدي الفصل بالإجابات الصح
CLASS_QUEST_KEY = "class_quest"


def class_quest_goal() -> int:
    try:
        return max(0, int(meta_get(CLASS_QUEST_KEY, "0") or 0))
    except (TypeError, ValueError):
        return 0


def set_class_quest(value):
    try:
        n = int(str(value).strip())
    except (TypeError, ValueError):
        return False, "اكتب رقم: <code>/classquest 500</code>"
    if n < 0 or n > 5000:
        return False, "الهدف لازم يكون بين ٠ و٥٠٠٠ إجابة صح."
    meta_set(CLASS_QUEST_KEY, str(n))
    if n == 0:
        return True, "اتلغى تحدي الفصل."
    return True, "🏆 تحدي الفصل: <b>%d</b> إجابة صح الأسبوع ده." % n


def class_quest_progress():
    """إجابات الفصل الصح الأسبوع ده + نصيب كل طالب."""
    start = week_start_local()
    d0, _d1 = day_bounds(start)
    per = {}
    total = 0
    for r in _all("SELECT user_id, COUNT(*) n FROM px_events WHERE ts>=? AND "
                  "(kind='qotd' AND data='ok' OR kind='srs_answer' AND data='ok' "
                  "OR kind='daily_answer' AND data LIKE '%:ok' "
                  "OR kind='drill_answer' AND data='1') GROUP BY user_id", (d0,)):
        uid = int(r.get("user_id") or 0)
        n = int(r.get("n") or 0)
        if uid:
            per[uid] = n
            total += n
    return {"total": total, "per": per, "players": len(per),
            "goal": class_quest_goal(), "days": week_days_left()}


def class_quest_text(uid=None):
    p = class_quest_progress()
    lines = ["🏆 <b>تحدي الفصل بالإجابات الصح</b>", ""]
    if not p["goal"]:
        lines.append("مفيش هدف متحدد للتحدي.")
        lines.append("")
        lines.append("المشرف يحدده: <code>/classquest 500</code>")
        if p["total"]:
            lines.append("الفصل جاوب صح <b>%d</b> إجابة الأسبوع ده." % p["total"])
        return "\n".join(lines)
    pct = min(100, int(round(100.0 * p["total"] / p["goal"])))
    lines.append("الهدف: <b>%d</b> إجابة صح · وصلنا <b>%d</b> (%d%%)"
                 % (p["goal"], p["total"], pct))
    lines.append(bar(pct))
    lines.append("")
    if p["total"] >= p["goal"]:
        lines.append("🎉 الفصل خلّص التحدي — زوّدوا الهدف: <code>/classquest %d</code>"
                     % (p["goal"] * 2))
    else:
        left = p["goal"] - p["total"]
        per = -(-left // max(1, p["players"])) if p["players"] else left
        lines.append("فاضل <b>%d</b> إجابة في <b>%d</b> يوم." % (left, p["days"]))
        if p["players"]:
            lines.append("على %d طالب مشارك = <b>%d</b> إجابة لكل واحد." % (p["players"], per))
    if uid:
        mine = p["per"].get(int(uid), 0)
        lines.append("")
        if mine:
            lines.append("نصيبك: <b>%d</b> إجابة صح (%d%% من مجهود الفصل)."
                         % (mine, int(round(100.0 * mine / max(1, p["total"])))))
        else:
            lines.append("لسه ما ساهمتش — <code>/daily</code> ٥ أسئلة وتبدأ.")
    return "\n".join(lines)


# --------------------------------------------------- هل هتلحق الواجب
def homework_pace(uid):
    """أقرب واجب لسه فيه شغل: فاضل كام درس وكام يوم."""
    uid = int(uid)
    out = []
    for a in list_assignments():
        done, total = assignment_progress(uid, a)
        left = max(0, total - done)
        if not left:
            continue
        days = None
        due = str(a.get("due") or "")[:10]
        if due:
            try:
                days = (dt.date.fromisoformat(due) - today()).days
            except ValueError:
                days = None
        out.append({"id": int(a["id"]), "level": int(a["level"]),
                    "from": int(a["from_lesson"]), "to": int(a["to_lesson"]),
                    "done": done, "total": total, "left": left, "days": days,
                    "need": (left / float(days)) if days and days > 0 else None})
    out.sort(key=lambda r: (r["days"] if r["days"] is not None else 9999))
    return out


def homework_pace_text(uid):
    rows = homework_pace(uid)
    lines = ["📝 <b>هل هتلحق الواجب؟</b>", ""]
    if not rows:
        lines.append("مفيش واجبات فيها شغل لسه ✅")
        lines.append("")
        lines.append("شوف واجباتك: <code>/homework</code>")
        return "\n".join(lines)
    for r in rows[:4]:
        if r["days"] is None:
            when = "من غير موعد"
        elif r["days"] < 0:
            when = "الموعد عدّى من %d يوم" % abs(r["days"])
        elif r["days"] == 0:
            when = "آخر يوم النهارده"
        else:
            when = "فاضل %d يوم" % r["days"]
        lines.append("• واجب #%d (م%d · دروس %d-%d) — خلّصت %d من %d · %s"
                     % (r["id"], r["level"], r["from"], r["to"],
                        r["done"], r["total"], when))
        if r["need"]:
            lines.append("   محتاج <b>%0.1f</b> درس في اليوم عشان تلحق." % r["need"])
    lines.append("")
    soon = rows[0]
    if soon["days"] is not None and soon["days"] <= 2:
        lines.append("⚠️ ابدأ بواجب #%d — الوقت ضيق (فاضل %d درس)."
                     % (soon["id"], soon["left"]))
    else:
        lines.append("💡 كمّل واجب #%d: فاضل %d درس." % (soon["id"], soon["left"]))
    lines.append("الدرس الجاي: <code>/resume</code>")
    return "\n".join(lines)


# --------------------------------------------------- شركاء المراجعة
PAIR_WINDOW_DAYS = 14


def pair_weak_level(uid):
    """أضعف مستوى عند الطالب من بياناته الحقيقية، أو None لو مفيش بيانات كفاية."""
    try:
        rows = exam_weak_levels(int(uid), limit=1)
    except Exception:  # noqa: BLE001
        return None
    return int(rows[0]["lv"]) if rows else None


def class_pairs(days=PAIR_WINDOW_DAYS):
    """شركاء المراجعة: كل طالبين أضعف مستوى عندهم واحد، من نشاط آخر أسبوعين."""
    since = (today() - dt.timedelta(days=int(days))).isoformat()
    active = []
    for r in roster_rows(limit=200):
        uid = int(r.get("uid") or 0)
        if not uid:
            continue
        last = str(r.get("last") or "")[:10]
        if last and last < since:
            continue
        lv = pair_weak_level(uid)
        if not lv:
            continue
        active.append({"uid": uid, "name": str(r.get("name") or "طالب"), "lv": lv,
                       "acc": r.get("acc"), "streak": int(r.get("streak") or 0)})
    by_lv = {}
    for s in active:
        by_lv.setdefault(s["lv"], []).append(s)
    pairs, alone = [], []
    for lv in sorted(by_lv):
        group = sorted(by_lv[lv], key=lambda r: (-(r["acc"] if r["acc"] is not None else -1),
                                                 r["uid"]))
        i = 0
        while i + 1 < len(group):
            pairs.append({"lv": lv, "a": group[i], "b": group[i + 1]})
            i += 2
        if i < len(group):
            alone.append(group[i])
    return {"pairs": pairs, "alone": alone, "students": len(active)}


def pair_partner(uid):
    """شريك المراجعة بتاع الطالب (أو None)."""
    uid = int(uid)
    d = class_pairs()
    for p in d["pairs"]:
        if p["a"]["uid"] == uid:
            return {"lv": p["lv"], "me": p["a"], "partner": p["b"]}
        if p["b"]["uid"] == uid:
            return {"lv": p["lv"], "me": p["b"], "partner": p["a"]}
    return None


def class_pairs_text(uid=None):
    d = class_pairs()
    lines = ["👥 <b>شركاء المراجعة</b>", ""]
    mine = pair_partner(uid) if uid else None
    if uid and not is_owner(uid):
        lines = ["👥 <b>شريك المراجعة بتاعك</b>", ""]
        if not mine:
            lines.append("لسه مفيش شريك مطابق ليك — محتاج تحل كام سؤال الأول.")
            lines.append("حل <code>/daily</code> وبعدها شوف تاني.")
            return "\n".join(lines)
        lines.append("شريكك: <b>%s</b>" % esc(str(mine["partner"]["name"])))
        lines.append("المستوى اللي انتو الاتنين ضعيفين فيه: <b>م%d</b>" % mine["lv"])
        lines.append("")
        lines.append("اتفقوا تذاكروا المستوى ده مع بعض النهارده:")
        lines.append("• تمارينه: <code>/drill %d</code>" % mine["lv"])
        lines.append("• مقارنة الأسبوع: <code>/pairweek</code>")
        return "\n".join(lines)
    if not d["students"]:
        lines.append("لسه مفيش طلاب عندهم إجابات كفاية نحدد منها أضعف مستوى.")
        lines.append("")
        lines.append("كل طالب يعمل <code>/daily</code> كام مرة والميزة هتشتغل.")
        return "\n".join(lines)
    lines.append("الطلاب اللي عندهم بيانات: <b>%d</b> · أزواج: <b>%d</b>"
                 % (d["students"], len(d["pairs"])))
    lines.append("")
    for p in d["pairs"][:8]:
        lines.append("• <b>%s</b> × <b>%s</b> — أضعف مستوى: م%d"
                     % (esc(str(p["a"]["name"])), esc(str(p["b"]["name"])), p["lv"]))
    if d["alone"]:
        lines.append("")
        lines.append("من غير شريك: " + " · ".join(
            "%s (م%d)" % (esc(str(s["name"])), s["lv"]) for s in d["alone"][:6]))
    lines.append("")
    lines.append("💡 الزوج اللي بيذاكر نفس المستوى مع بعض بيغطيه أسرع.")
    return "\n".join(lines)


def pair_week_text(uid):
    """مقارنة أسبوعك مع أسبوع شريكك من نفس البيانات."""
    uid = int(uid)
    mine = pair_partner(uid)
    lines = ["👥 <b>أسبوعك مقابل شريكك</b>", ""]
    if not mine:
        lines.append("مفيش شريك ليك لسه — <code>/classpairs</code> يوريك الوضع.")
        return "\n".join(lines)
    me = week_stats(uid)
    him = week_stats(int(mine["partner"]["uid"]))
    name = esc(str(mine["partner"]["name"]))
    lines.append("انت × <b>%s</b> — مستوى م%d" % (name, mine["lv"]))
    lines.append("")
    rows = [("إجابات", me["answers"], him["answers"]),
            ("دروس جديدة", me["lessons"], him["lessons"]),
            ("نقاط", me["xp"], him["xp"]),
            ("سلسلة", me["streak"], him["streak"])]
    for label, a, b in rows:
        mark = "🟢" if a > b else ("🔴" if a < b else "⚪")
        lines.append("%s %s: <b>%d</b> · %s: <b>%d</b>" % (mark, label, a, name, b))
    my_acc = int(round(100.0 * me["correct"] / me["answers"])) if me["answers"] else 0
    his_acc = int(round(100.0 * him["correct"] / him["answers"])) if him["answers"] else 0
    lines.append("🎯 دقة: <b>%d%%</b> · %s: <b>%d%%</b>" % (my_acc, name, his_acc))
    lines.append("")
    gap = me["answers"] - him["answers"]
    if not me["answers"] and not him["answers"]:
        lines.append("انتو الاتنين ما حلّيتوش حاجة الأسبوع ده — ابدأوا بـ<code>/daily</code>.")
    elif gap > 0:
        lines.append("متقدم عليه بـ<b>%d</b> إجابة — كمّل." % gap)
    elif gap < 0:
        lines.append("هو متقدم عليك بـ<b>%d</b> إجابة — <code>/daily</code> يقلّص الفرق."
                     % abs(gap))
    else:
        lines.append("متعادلين في عدد الإجابات — الدقة هي اللي هتحسم.")
    if my_acc and his_acc and my_acc < his_acc - 10:
        lines.append("دقته أعلى — راجع أخطاءك قبل الأسئلة الجديدة: <code>/mistakes</code>")
    return "\n".join(lines)


# ------------------------------------------------- تمارين المستوى (دورة ١١٤)
def level_ex_rows(uid, lv):
    """صفوف تمارين كل درس في المستوى: total/done/review/opened/next."""
    uid = int(uid)
    lv = int(lv)
    data = C.level(lv)
    marks = {}
    for r in _all("SELECT lesson, ex_index, mark FROM exercise_marks "
                  "WHERE user_id=? AND level=?", (uid, lv)):
        marks.setdefault(int(r["lesson"]), {})[int(r["ex_index"])] = str(r["mark"] or "")
    opened = {int(r["lesson"]) for r in _all(
        "SELECT DISTINCT lesson FROM lesson_progress WHERE user_id=? AND level=?", (uid, lv))}
    rows = []
    for i, lesson in enumerate(data.get("lessons") or [], 1):
        idx = [j for j, b in enumerate(lesson.get("blocks") or []) if b.get("t") == "ex"]
        got = marks.get(i, {})
        done = sum(1 for j in idx if got.get(j) == "done")
        review = sum(1 for j in idx if got.get(j) == "review")
        nxt = None
        for k, j in enumerate(idx):
            if j not in got:
                nxt = k
                break
        rows.append({"n": i, "title": str(lesson.get("title") or ""), "total": len(idx),
                     "done": done, "review": review, "opened": i in opened, "next": nxt})
    return rows


def ex_progress_text(uid, lv=None):
    """تقدّم تمارين مستوى درس درس — (نص، كيبورد)."""
    uid = int(uid)
    if lv is None or not str(lv).strip():
        try:
            lv = int((db.get_student(uid) or {}).get("last_level") or 1)
        except Exception:  # noqa: BLE001
            lv = 1
    try:
        lvn = int(str(lv).strip())
        rows = level_ex_rows(uid, lvn)
    except Exception:  # noqa: BLE001
        return ("المستوى %s مش موجود. اكتب رقم المستوى: <code>/exprogress 2</code>"
                % esc(str(lv)), None)
    total = sum(r["total"] for r in rows)
    done = sum(r["done"] for r in rows)
    review = sum(r["review"] for r in rows)
    lines = ["🧩 <b>تمارين م%d — تقدّمك</b>" % lvn, ""]
    if not total:
        lines.append("المستوى ده مفيهوش تمارين لسه.")
        return ("\n".join(lines), None)
    pct = int(round(100.0 * done / total))
    lines.append("حليت <b>%d</b> من <b>%d</b> تمرين (%d%%)." % (done, total, pct))
    lines.append(bar(pct))
    if review:
        lines.append("⚠️ <b>%d</b> تمرين علّمتهم «محتاج مراجعة»." % review)
    full = [r for r in rows if r["total"] and r["done"] >= r["total"]]
    pending = [r for r in rows if r["total"] and r["done"] < r["total"]]
    if full:
        lines.append("✅ دروس خلّصت تمارينها: <b>%d</b>" % len(full))
    lines.append("")
    for r in rows:
        if not r["total"]:
            continue
        mark = "✅" if r["done"] >= r["total"] else ("🟡" if r["done"] else "⬜")
        lines.append("%s %d) %s — %d/%d" % (mark, r["n"], esc(clip(r["title"], 34)),
                                            r["done"], r["total"]))
    lines.append("")
    if pending:
        r = pending[0]
        lines.append("الجاي: تمرين <b>%d</b> في درس «%s»."
                     % (int(r["next"] or 0) + 1, esc(clip(r["title"], 34))))
        kb = InlineKeyboardMarkup([[
            InlineKeyboardButton("▶️ ابدأ التمرين الناقص",
                                 callback_data="lx:%d:%d:%d"
                                 % (lvn, r["n"], int(r["next"] or 0)))],
            [InlineKeyboardButton("🏠 الرئيسية", callback_data="home")]])
        return ("\n".join(lines), kb)
    lines.append("🎉 كل تمارين المستوى خلصت — <code>/levelready %d</code>" % lvn)
    kb = InlineKeyboardMarkup([[
        InlineKeyboardButton("🧠 اختبار المستوى", callback_data="quiz:%d" % lvn),
        InlineKeyboardButton("🏠 الرئيسية", callback_data="home")]])
    return ("\n".join(lines), kb)


def ex_queue_rows(uid, limit=8):
    """دروس فتحها الطالب ولسه فيها تمارين ناقصة — الأقدم فتحًا الأول."""
    uid = int(uid)
    out = []
    cache = {}
    for r in _all("SELECT level, lesson, MIN(seen_at) opened FROM lesson_progress "
                  "WHERE user_id=? GROUP BY level, lesson ORDER BY opened ASC", (uid,)):
        lv, ls = int(r["level"]), int(r["lesson"])
        if lv not in cache:
            try:
                cache[lv] = level_ex_rows(uid, lv)
            except Exception:  # noqa: BLE001
                cache[lv] = []
        rows = cache[lv]
        if not (1 <= ls <= len(rows)):
            continue
        row = rows[ls - 1]
        if not row["total"] or row["done"] >= row["total"]:
            continue
        out.append({"lv": lv, "ls": ls, "title": row["title"], "total": row["total"],
                    "done": row["done"], "next": int(row["next"] or 0),
                    "opened": str(r["opened"] or "")[:10]})
        if len(out) >= int(limit):
            break
    return out


def ex_queue_text(uid, limit=8):
    """طابور التمارين الناقصة عبر المستويات — (نص، كيبورد)."""
    rows = ex_queue_rows(uid, limit)
    lines = ["🧩 <b>طابور التمارين الناقصة</b>", ""]
    if not rows:
        lines.append("مفيش دروس فتحتها وفيها تمارين ناقصة.")
        lines.append("افتح درس جديد: <code>/resume</code>")
        return ("\n".join(lines), None)
    left = sum(r["total"] - r["done"] for r in rows)
    lines.append("عندك <b>%d</b> درس محتاج تكمل تمارينه (%d تمرين)." % (len(rows), left))
    lines.append("")
    for r in rows:
        lines.append("• م%d · %s — <b>%d/%d</b> <i>(فتحته %s)</i>"
                     % (r["lv"], esc(clip(r["title"], 30)), r["done"], r["total"],
                        esc(r["opened"] or "—")))
    first = rows[0]
    lines.append("")
    lines.append("ابدأ من الأقدم: م%d درس %d." % (first["lv"], first["ls"]))
    kb = InlineKeyboardMarkup([[
        InlineKeyboardButton("▶️ كمّل التمارين",
                             callback_data="lx:%d:%d:%d"
                             % (first["lv"], first["ls"], first["next"]))],
        [InlineKeyboardButton("🏠 الرئيسية", callback_data="home")]])
    return ("\n".join(lines), kb)


async def cmd_exprogress(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    args = list(getattr(context, "args", None) or [])
    text, kb = ex_progress_text(update.effective_user.id, args[0] if args else None)
    await update.message.reply_text(text, reply_markup=kb or _home_kb())


async def cmd_exqueue(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    text, kb = ex_queue_text(update.effective_user.id)
    await update.message.reply_text(text, reply_markup=kb or _home_kb())


# ------------------------------------------------- أسباب الأخطاء (دورة ١١٥)
def _ensure_mistake_reason_col():
    try:
        _exec("ALTER TABLE mistakes ADD COLUMN reason TEXT")
    except Exception:  # noqa: BLE001
        pass


REASON_TIPS = {
    "نسيان": "بطاقات المراجعة هي الحل: <code>/cards</code>",
    "فهم": "ارجع لشرح الدرس الأول: <code>/lessonmap</code>",
    "قراءة": "اقرا السؤال مرتين قبل ما تختار — <code>/repeatwrong</code> يوريك اللي بيتكرر",
    "تخمين": "سيب السؤال فاضي بدل التخمين: <code>/mockblank</code>",
    "حساب": "راجع خطواتك بالورقة قبل ما تختار",
}


def set_mistake_reason(uid, lv, qidx, reason):
    """يحفظ سبب الغلطة على السؤال نفسه."""
    uid = int(uid)
    try:
        lv, qidx = int(str(lv).strip()), int(str(qidx).strip())
    except (TypeError, ValueError):
        return False, ("اكتب المستوى ورقم السؤال والسبب: "
                       "<code>/mistakereason 3 5 نسيت</code>")
    text = " ".join(str(reason or "").split())[:20]
    if not text:
        return False, "اكتب السبب: <code>/mistakereason %d %d نسيت</code>" % (lv, qidx)
    _ensure_mistake_reason_col()
    row = _one("SELECT * FROM mistakes WHERE user_id=? AND level=? AND qidx=?",
               (uid, lv, qidx))
    if not row:
        return False, "السؤال ده مش في أخطاءك — الأخطاء بس اللي تقدر تحدد سببها."
    _exec("UPDATE mistakes SET reason=? WHERE user_id=? AND level=? AND qidx=?",
          (text, uid, lv, qidx))
    return True, "🏷️ اتسجل سبب م%d س%d: «%s»" % (lv, qidx, esc(text))


def reason_tip(reason):
    """نصيحة على حسب نوع السبب — بتفهم المرادفات (نسيت/نسيان)."""
    text = str(reason or "").strip()
    if not text:
        return ""
    if text in REASON_TIPS:
        return REASON_TIPS[text]
    stems = {"نسي": "نسيان", "فهم": "فهم", "قرا": "قراءة",
             "تخم": "تخمين", "حسا": "حساب"}
    for stem, key in stems.items():
        if stem in text:
            return REASON_TIPS.get(key, "")
    return ""


def mistake_reason_rows(uid, open_only=True):
    """أسباب الأخطاء مرتّبة بالعدد — [{"reason", "n"}]."""
    _ensure_mistake_reason_col()
    sql = ("SELECT reason, COUNT(*) n FROM mistakes WHERE user_id=? "
           "AND reason IS NOT NULL AND reason<>''")
    if open_only:
        sql += " AND mastered=0"
    sql += " GROUP BY reason ORDER BY n DESC"
    return [{"reason": str(r["reason"]), "n": int(r["n"] or 0)}
            for r in _all(sql, (int(uid),))]


def reason_stats_text(uid):
    uid = int(uid)
    rows = mistake_reason_rows(uid, open_only=True)
    open_all = int(_scalar("SELECT COUNT(*) FROM mistakes WHERE user_id=? AND mastered=0",
                           (uid,)) or 0)
    lines = ["🏷️ <b>أسباب أخطائك</b>", ""]
    if not rows:
        lines.append("لسه محددتش سبب ولا غلطة.")
        lines.append("من <code>/mistakes</code> اكتب: <code>/mistakereason 2 5 نسيت</code>")
        return "\n".join(lines)
    tagged = sum(r["n"] for r in rows)
    lines.append("محدد سبب لـ<b>%d</b> من <b>%d</b> غلطة مفتوحة." % (tagged, open_all))
    lines.append("")
    for r in rows[:6]:
        pct = int(round(100.0 * r["n"] / tagged)) if tagged else 0
        lines.append("• <b>%s</b> — %d غلطة (%d%%)" % (esc(r["reason"]), r["n"], pct))
    top = rows[0]
    lines.append("")
    lines.append("أكتر سبب: <b>%s</b>" % esc(top["reason"]))
    tip = reason_tip(top["reason"])
    if tip:
        lines.append("علاجه: %s" % tip)
    else:
        lines.append("لو السبب ده بيتكرر، غيّر طريقة مذاكرة المستوى: <code>/levelplan</code>")
    if open_all > tagged:
        lines.append("")
        lines.append("فاضل <b>%d</b> غلطة من غير سبب — <code>/mistakes</code>."
                     % (open_all - tagged))
    return "\n".join(lines)


async def cmd_mistakereason(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    args = list(getattr(context, "args", None) or [])
    if len(args) < 3:
        await update.message.reply_text(
            "اكتب المستوى ورقم السؤال والسبب: <code>/mistakereason 3 5 نسيت</code>\n"
            "أسباب مقترحة: نسيان · فهم · قراءة · تخمين · حساب",
            reply_markup=_home_kb())
        return
    ok, msg = set_mistake_reason(update.effective_user.id, args[0], args[1], " ".join(args[2:]))
    await update.message.reply_text(msg, reply_markup=_home_kb())


async def cmd_reasonstats(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    await update.message.reply_text(reason_stats_text(update.effective_user.id),
                                    reply_markup=_home_kb())


# ------------------------------------------------- ورقة الأسباب (دورة ١١٦)
def q_text_any(lv, qidx):
    """نص السؤال سواء كان اختيار من متعدد أو كود."""
    q = q_of(lv, qidx)
    if q:
        return str(q.get("q") or "")
    try:
        quiz = C.level(int(lv)).get("quiz") or []
        if 0 <= int(qidx) < len(quiz):
            return str(quiz[int(qidx)].get("q") or "")
    except Exception:  # noqa: BLE001
        pass
    return ""


def reason_sheet_rows(uid, limit_per=3):
    """أخطاء مفتوحة عليها سبب، متجمّعة بالسبب — [{"reason","n","qs"}]."""
    _ensure_mistake_reason_col()
    rows = _all("SELECT level, qidx, hits, reason FROM mistakes "
                "WHERE user_id=? AND mastered=0 AND reason IS NOT NULL AND reason<>'' "
                "ORDER BY hits DESC", (int(uid),))
    groups = {}
    for r in rows:
        reason = str(r["reason"])
        g = groups.setdefault(reason, {"reason": reason, "n": 0, "qs": []})
        g["n"] += 1
        if len(g["qs"]) < int(limit_per):
            g["qs"].append({"lv": int(r["level"]), "qidx": int(r["qidx"]),
                            "text": q_text_any(int(r["level"]), int(r["qidx"])) or "سؤال",
                            "hits": int(r["hits"] or 1)})
    out = list(groups.values())
    out.sort(key=lambda g: -g["n"])
    return out


def reason_sheet_text(uid):
    uid = int(uid)
    groups = reason_sheet_rows(uid)
    lines = ["🗂️ <b>ورقة أسباب أخطائك</b>", ""]
    if not groups:
        lines.append("مفيش أخطاء عليها سبب لسه.")
        lines.append("حدد السبب: <code>/mistakereason 3 5 نسيت</code>")
        return "\n".join(lines)
    total = sum(g["n"] for g in groups)
    lines.append("<b>%d</b> غلطة مفتوحة عليها سبب." % total)
    for g in groups[:4]:
        lines.append("")
        lines.append("🏷️ <b>%s</b> — %d غلطة" % (esc(g["reason"]), g["n"]))
        for q in g["qs"]:
            lines.append("• م%d — %s" % (q["lv"], esc(clip(q["text"], 55))))
        tip = reason_tip(g["reason"])
        if tip:
            lines.append("<i>%s</i>" % tip)
    if len(groups) > 4:
        lines.append("")
        lines.append("<i>و%d سبب كمان — <code>/reasonstats</code></i>" % (len(groups) - 4))
    lines.append("")
    lines.append("اقفل اللي فهمته: <code>/mistakes</code>")
    return "\n".join(lines)


def tag_reason_all(uid, lv, reason):
    """يحط سبب واحد على كل الأخطاء المفتوحة من غير سبب في مستوى."""
    uid = int(uid)
    try:
        lv = int(str(lv).strip())
    except (TypeError, ValueError):
        return False, "اكتب المستوى والسبب: <code>/reasonall 2 نسيت</code>"
    text = " ".join(str(reason or "").split())[:20]
    if not text:
        return False, "اكتب السبب: <code>/reasonall %d نسيت</code>" % lv
    _ensure_mistake_reason_col()
    row = _one("SELECT COUNT(*) n FROM mistakes WHERE user_id=? AND level=? AND mastered=0 "
               "AND (reason IS NULL OR reason='')", (uid, lv))
    n = int((row or {}).get("n") or 0)
    if not n:
        return False, "مفيش أخطاء من غير سبب في المستوى %d." % lv
    _exec("UPDATE mistakes SET reason=? WHERE user_id=? AND level=? AND mastered=0 "
          "AND (reason IS NULL OR reason='')", (text, uid, lv))
    return True, "🏷️ اتحط سبب «%s» على <b>%d</b> غلطة في م%d." % (esc(text), n, lv)


async def cmd_reasonsheet(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    await update.message.reply_text(reason_sheet_text(update.effective_user.id),
                                    reply_markup=_home_kb())


async def cmd_reasonall(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    args = list(getattr(context, "args", None) or [])
    if len(args) < 2:
        await update.message.reply_text(
            "اكتب المستوى والسبب: <code>/reasonall 2 نسيت</code>\n"
            "أسباب مقترحة: نسيان · فهم · قراءة · تخمين · حساب",
            reply_markup=_home_kb())
        return
    ok, msg = tag_reason_all(update.effective_user.id, args[0], " ".join(args[1:]))
    await update.message.reply_text(msg, reply_markup=_home_kb())


# ------------------------------------------------- سلسلة إجاباتك الصح (دورة ١١٧)
def answer_streak_stats(uid):
    """سلاسل الإجابات الصح من تاريخ إجابات الطالب."""
    uid = int(uid)
    rows = _all("SELECT correct FROM quiz_answers WHERE user_id=? "
                "ORDER BY answered_at ASC, level ASC, qidx ASC", (uid,))
    flags = [1 if int(r["correct"] or 0) else 0 for r in rows]
    total = len(flags)
    right = sum(flags)
    best = cur = 0
    for f in flags:
        cur = cur + 1 if f else 0
        best = max(best, cur)
    live = 0
    for f in reversed(flags):
        if not f:
            break
        live += 1
    gaps = []
    run = 0
    for f in flags:
        if f:
            run += 1
        else:
            if run:
                gaps.append(run)
            run = 0
    avg_gap = int(round(sum(gaps) / float(len(gaps)))) if gaps else 0
    return {"total": total, "right": right, "best": best, "live": live,
            "avg_gap": avg_gap, "wrong": total - right}


def answer_streak_text(uid):
    d = answer_streak_stats(uid)
    lines = ["🔥 <b>سلسلة إجاباتك الصح</b>", ""]
    if not d["total"]:
        lines.append("لسه مفيش إجابات مسجلة.")
        lines.append("ابدأ: <code>/daily</code>")
        return "\n".join(lines)
    acc = int(round(100.0 * d["right"] / d["total"]))
    lines.append("جاوبت <b>%d</b> سؤال — صح <b>%d</b> (%d%%)."
                 % (d["total"], d["right"], acc))
    lines.append("")
    lines.append("أطول سلسلة صح ورا بعض: <b>%d</b>" % d["best"])
    lines.append("سلسلتك الحالية: <b>%d</b>%s"
                 % (d["live"], "" if d["live"] else " — ابدأ واحدة"))
    if d["avg_gap"]:
        lines.append("بتغلط تقريبًا كل <b>%d</b> إجابة صح." % d["avg_gap"])
    lines.append("")
    if d["live"] and d["live"] >= d["best"] and d["live"] >= 5:
        lines.append("🎉 سلسلتك الحالية أحسن من أي وقت — كمّل.")
    elif d["live"]:
        lines.append("فاضل <b>%d</b> إجابة صح توصل لرقمك القياسي."
                     % max(1, d["best"] - d["live"] + 1))
    else:
        lines.append("راجع آخر غلطة وابدأ سلسلة جديدة: <code>/mistakes</code>")
    return "\n".join(lines)


# ------------------------------------------------- أسباب لكل مستوى (دورة ١١٧)
def reason_level_rows(uid):
    """أسباب الأخطاء لكل مستوى — [{"lv","total","top","top_n","reasons"}]."""
    _ensure_mistake_reason_col()
    rows = _all("SELECT level, reason, COUNT(*) n FROM mistakes "
                "WHERE user_id=? AND mastered=0 AND reason IS NOT NULL AND reason<>'' "
                "GROUP BY level, reason", (int(uid),))
    per = {}
    for r in rows:
        lv = int(r["level"])
        d = per.setdefault(lv, {"lv": lv, "total": 0, "reasons": {}})
        n = int(r["n"] or 0)
        d["total"] += n
        d["reasons"][str(r["reason"])] = n
    out = []
    for lv in sorted(per):
        d = per[lv]
        top = max(d["reasons"].items(), key=lambda kv: kv[1])
        out.append({"lv": lv, "total": d["total"], "top": top[0], "top_n": top[1],
                    "reasons": d["reasons"]})
    out.sort(key=lambda r: -r["total"])
    return out


def reason_level_text(uid):
    rows = reason_level_rows(uid)
    lines = ["📊 <b>أسباب أخطائك لكل مستوى</b>", ""]
    if not rows:
        lines.append("مفيش أخطاء عليها سبب لسه.")
        lines.append("حدد سبب: <code>/mistakereason 2 5 نسيت</code>")
        return "\n".join(lines)
    for r in rows[:6]:
        lines.append("• <b>م%d</b> — %d غلطة · أكتر سبب: <b>%s</b> (%d)"
                     % (r["lv"], r["total"], esc(r["top"]), r["top_n"]))
        others = sorted(((k, v) for k, v in r["reasons"].items() if k != r["top"]),
                        key=lambda kv: -kv[1])[:2]
        if others:
            lines.append("   <i>%s</i>" % " · ".join("%s ×%d" % (esc(k), v) for k, v in others))
    lines.append("")
    worst = rows[0]
    lines.append("ابدأ بمستوى <b>%d</b> — أكبر عدد أخطاء." % worst["lv"])
    tip = reason_tip(worst["top"])
    if tip:
        lines.append("<i>%s</i>" % tip)
    lines.append("")
    lines.append("الورقة الكاملة: <code>/reasonsheet</code>")
    return "\n".join(lines)


async def cmd_answerstreak(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    await update.message.reply_text(answer_streak_text(update.effective_user.id),
                                    reply_markup=_home_kb())


async def cmd_reasonlevel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    await update.message.reply_text(reason_level_text(update.effective_user.id),
                                    reply_markup=_home_kb())


# ------------------------------------------------- فتح تمرين مباشرة (دورة ١١٨)
def ex_list(lv, ls):
    """فهارس بلوكات التمارين في الدرس."""
    data = C.level(int(lv))
    lessons = data.get("lessons") or []
    if not (1 <= int(ls) <= len(lessons)):
        return []
    return [j for j, b in enumerate(lessons[int(ls) - 1].get("blocks") or [])
            if b.get("t") == "ex"]


def practice_entry(uid, lv, ls, n=None):
    """يفتح تمرين درس مباشرة — (نص، كيبورد)."""
    uid = int(uid)
    try:
        lvn, lsn = int(str(lv).strip()), int(str(ls).strip())
    except (TypeError, ValueError):
        return ("اكتب المستوى ورقم الدرس: <code>/practice 2 3</code>", None)
    try:
        data = C.level(lvn)
    except Exception:  # noqa: BLE001
        return ("المستوى %d مش موجود." % lvn, None)
    lessons = data.get("lessons") or []
    if not (1 <= lsn <= len(lessons)):
        return ("الدرس %d مش موجود في المستوى %d." % (lsn, lvn), None)
    lesson = lessons[lsn - 1]
    idx = ex_list(lvn, lsn)
    if not idx:
        return ("الدرس ده مفيهوش تمارين.", None)
    marks = db.exercise_marks(uid, lvn, lsn)
    pos = None
    if n is not None and str(n).strip():
        try:
            want = int(str(n).strip())
        except (TypeError, ValueError):
            want = 0
        if 1 <= want <= len(idx):
            pos = want - 1
    if pos is None:
        for k, j in enumerate(idx):
            if j not in marks:
                pos = k
                break
    if pos is None:
        pos = 0
    block = lesson["blocks"][idx[pos]]
    prompt = block.get("prompt") or []
    lines = ["🧩 <b>م%d · %s — تمرين %d من %d</b>"
             % (lvn, esc(clip(str(lesson.get("title") or ""), 34)), pos + 1, len(idx)), ""]
    for line in prompt[:4]:
        lines.append(esc(clip(str(line), 90)))
    if not prompt:
        lines.append("<i>افتح التمرين تشوف نصه كامل.</i>")
    state = marks.get(idx[pos])
    if state == "done":
        lines.append("")
        lines.append("✅ علّمت التمرين ده إنك حليته.")
    elif state == "review":
        lines.append("")
        lines.append("🔁 علّمت التمرين ده إنه محتاج مراجعة.")
    kb = InlineKeyboardMarkup([[
        InlineKeyboardButton("▶️ افتح التمرين", callback_data="lx:%d:%d:%d" % (lvn, lsn, pos)),
        InlineKeyboardButton("🧩 تقدّم التمارين", callback_data="home")]])
    return ("\n".join(lines), kb)


async def cmd_practice(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    args = list(getattr(context, "args", None) or [])
    if len(args) < 2:
        await update.message.reply_text(
            "اكتب المستوى ورقم الدرس: <code>/practice 2 3</code>\n"
            "أو تمرين معيّن: <code>/practice 2 3 2</code>", reply_markup=_home_kb())
        return
    text, kb = practice_entry(update.effective_user.id, args[0], args[1],
                             args[2] if len(args) > 2 else None)
    await update.message.reply_text(text, reply_markup=kb or _home_kb())


# ------------------------------------------------- دقتك أسبوع بأسبوع (دورة ١١٨)
def accuracy_weeks(uid, weeks=6):
    """دقة إجاباتك أسبوع بأسبوع من سجل المحاولات (الأحدث الأول)."""
    uid = int(uid)
    try:
        weeks = max(1, min(12, int(weeks)))
    except (TypeError, ValueError):
        weeks = 6
    end = today()
    out = []
    for w in range(weeks):
        hi = end - dt.timedelta(days=7 * w)
        lo = hi - dt.timedelta(days=6)
        row = _one("SELECT COUNT(*) n, COALESCE(SUM(correct),0) ok FROM attempts "
                   "WHERE user_id=? AND date(created)>=? AND date(created)<=?",
                   (uid, lo.isoformat(), hi.isoformat()))
        n = int((row or {}).get("n") or 0)
        ok = int((row or {}).get("ok") or 0)
        out.append({"start": lo.isoformat(), "end": hi.isoformat(), "n": n, "ok": ok,
                    "acc": (int(round(100.0 * ok / n)) if n else None)})
    return out


def accuracy_weeks_text(uid, weeks=6):
    rows = accuracy_weeks(uid, weeks)
    lines = ["📈 <b>دقتك أسبوع بأسبوع</b>", ""]
    have = [r for r in rows if r["n"]]
    if not have:
        lines.append("مفيش إجابات مسجلة في آخر %d أسبوع." % int(weeks))
        lines.append("ابدأ: <code>/daily</code>")
        return "\n".join(lines)
    for r in rows:
        if not r["n"]:
            lines.append("• %s → %s — مفيش إجابات" % (r["start"][5:], r["end"][5:]))
            continue
        bars = "█" * max(1, int(round(r["acc"] / 10.0)))
        lines.append("• %s → %s — <b>%d%%</b> (%d من %d) %s"
                     % (r["start"][5:], r["end"][5:], r["acc"], r["ok"], r["n"], bars))
    lines.append("")
    if len(have) >= 2:
        diff = have[0]["acc"] - have[1]["acc"]
        if diff > 0:
            lines.append("🔼 دقتك زادت <b>%d</b> نقطة عن الأسبوع اللي فات." % diff)
        elif diff < 0:
            lines.append("🔽 دقتك قلت <b>%d</b> نقطة عن الأسبوع اللي فات." % abs(diff))
        else:
            lines.append("➡️ دقتك ثابتة زي الأسبوع اللي فات.")
    weak = min(have, key=lambda r: r["acc"])
    if weak["acc"] is not None and weak["acc"] < 70:
        lines.append("أضعف أسبوع: %s → %s (%d%%) — راجع أخطاءه: <code>/mistakes</code>"
                     % (weak["start"][5:], weak["end"][5:], weak["acc"]))
    return "\n".join(lines)


async def cmd_acctrend(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    args = list(getattr(context, "args", None) or [])
    weeks = args[0] if args else 6
    await update.message.reply_text(accuracy_weeks_text(update.effective_user.id, weeks),
                                    reply_markup=_home_kb())


# ------------------------------------------------- دقة حسب نوع السؤال (دورة ١١٩)
def type_accuracy(uid):
    """دقة إجاباتك حسب نوع السؤال — {"mcq": [عدد، صح], "code": [عدد، صح]}."""
    uid = int(uid)
    rows = _all("SELECT level, qidx, correct FROM quiz_answers WHERE user_id=?", (uid,))
    out = {"mcq": [0, 0], "code": [0, 0]}
    for r in rows:
        try:
            quiz = C.level(int(r["level"])).get("quiz") or []
            q = quiz[int(r["qidx"])]
        except Exception:  # noqa: BLE001
            continue
        kind = "code" if str(q.get("t")) == "code" else "mcq"
        out[kind][0] += 1
        if int(r["correct"] or 0):
            out[kind][1] += 1
    return out


def type_accuracy_text(uid):
    d = type_accuracy(uid)
    names = {"mcq": "اختيار من متعدد", "code": "أسئلة كود"}
    lines = ["🧠 <b>دقتك حسب نوع السؤال</b>", ""]
    if not d["mcq"][0] and not d["code"][0]:
        lines.append("لسه مفيش إجابات مسجلة.")
        lines.append("ابدأ: <code>/daily</code>")
        return "\n".join(lines)
    accs = {}
    for kind in ("mcq", "code"):
        n, ok = d[kind]
        if not n:
            lines.append("• <b>%s</b> — لسه ما جاوبتش ولا سؤال" % names[kind])
            continue
        acc = int(round(100.0 * ok / n))
        accs[kind] = acc
        lines.append("• <b>%s</b> — <b>%d%%</b> (%d من %d) %s"
                     % (names[kind], acc, ok, n, "█" * max(1, int(round(acc / 10.0)))))
    lines.append("")
    if len(accs) == 2:
        diff = accs["mcq"] - accs["code"]
        if diff >= 15:
            lines.append("أسئلة الكود أضعف بـ<b>%d</b> نقطة — اتمرن: "
                         "<code>/practice 2 3</code>" % diff)
        elif diff <= -15:
            lines.append("الاختيار أضعف بـ<b>%d</b> نقطة — اقرا السؤال كامل قبل ما تختار."
                         % abs(diff))
        else:
            lines.append("دقتك متقاربة في النوعين — تمام.")
    elif "code" not in accs:
        lines.append("جرّب أسئلة الكود كمان: <code>/coverage</code> بيوريك الناقص.")
    lines.append("")
    lines.append("أسبوع بأسبوع: <code>/acctrend</code>")
    return "\n".join(lines)


async def cmd_typeacc(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    await update.message.reply_text(type_accuracy_text(update.effective_user.id),
                                    reply_markup=_home_kb())


# ------------------------------------------------- تغطية المستوى (دورة ١١٩)
def coverage_stats(uid, lv=None):
    """تغطيتك لمستوى: دروس، تمارين، أسئلة، أسباب أخطاء."""
    uid = int(uid)
    if lv is None or not str(lv).strip():
        try:
            lv = int((db.get_student(uid) or {}).get("last_level") or 1)
        except Exception:  # noqa: BLE001
            lv = 1
    try:
        lvn = int(str(lv).strip())
        rows = level_ex_rows(uid, lvn)
        data = C.level(lvn)
    except Exception:  # noqa: BLE001
        return None
    lessons = len(data.get("lessons") or [])
    opened = len([r for r in rows if r["opened"]])
    ex_total = sum(r["total"] for r in rows)
    ex_done = sum(r["done"] for r in rows)
    quiz = data.get("quiz") or []
    q_total = len(quiz)
    q_answered = int(_scalar("SELECT COUNT(*) FROM quiz_answers WHERE user_id=? AND level=?",
                             (uid, lvn)) or 0)
    open_miss = int(_scalar("SELECT COUNT(*) FROM mistakes WHERE user_id=? AND level=? "
                            "AND mastered=0", (uid, lvn)) or 0)
    tagged = 0
    try:
        _ensure_mistake_reason_col()
        tagged = int(_scalar("SELECT COUNT(*) FROM mistakes WHERE user_id=? AND level=? "
                             "AND mastered=0 AND reason IS NOT NULL AND reason<>''",
                             (uid, lvn)) or 0)
    except Exception:  # noqa: BLE001
        tagged = 0
    parts = []
    if lessons:
        parts.append(min(1.0, opened / float(lessons)))
    if ex_total:
        parts.append(min(1.0, ex_done / float(ex_total)))
    if q_total:
        parts.append(min(1.0, q_answered / float(q_total)))
    if open_miss:
        parts.append(tagged / float(open_miss))
    score = int(round(100.0 * sum(parts) / len(parts))) if parts else 0
    return {"lv": lvn, "lessons": lessons, "opened": opened,
            "ex_total": ex_total, "ex_done": ex_done,
            "q_total": q_total, "q_answered": q_answered,
            "open_miss": open_miss, "tagged": tagged, "score": score}


def coverage_text(uid, lv=None):
    c = coverage_stats(uid, lv)
    if not c:
        return "المستوى %s مش موجود. جرّب: <code>/coverage 2</code>" % esc(str(lv))
    lines = ["🧭 <b>تغطيتك لمستوى %d</b>" % c["lv"], ""]
    lines.append("%s <b>%d%%</b> تغطية" % (bar(c["score"]), c["score"]))
    lines.append("")
    gaps = []
    if c["lessons"]:
        pct = int(round(100.0 * c["opened"] / c["lessons"]))
        lines.append("📖 دروس: <b>%d</b> من %d (%d%%)" % (c["opened"], c["lessons"], pct))
        if c["opened"] < c["lessons"]:
            gaps.append(("دروس", pct, "<code>/lessonmap %d</code>" % c["lv"]))
    if c["ex_total"]:
        pct = int(round(100.0 * c["ex_done"] / c["ex_total"]))
        lines.append("🧩 تمارين: <b>%d</b> من %d (%d%%)" % (c["ex_done"], c["ex_total"], pct))
        if c["ex_done"] < c["ex_total"]:
            gaps.append(("تمارين", pct, "<code>/exprogress %d</code>" % c["lv"]))
    if c["q_total"]:
        pct = int(round(100.0 * c["q_answered"] / c["q_total"]))
        lines.append("🎯 أسئلة: <b>%d</b> من %d (%d%%)" % (c["q_answered"], c["q_total"], pct))
        if c["q_answered"] < c["q_total"]:
            gaps.append(("أسئلة", pct, "<code>/drill</code>"))
    if c["open_miss"]:
        pct = int(round(100.0 * c["tagged"] / c["open_miss"]))
        lines.append("🏷️ أسباب الأخطاء: <b>%d</b> من %d (%d%%)"
                     % (c["tagged"], c["open_miss"], pct))
        if c["tagged"] < c["open_miss"]:
            gaps.append(("أسباب الأخطاء", pct, "<code>/reasonall %d نسيان</code>" % c["lv"]))
    lines.append("")
    if gaps:
        gaps.sort(key=lambda g: g[1])
        name, pct, cmd = gaps[0]
        lines.append("أضعف جزء عندك: <b>%s</b> (%d%%) — %s" % (name, pct, cmd))
    else:
        lines.append("🎉 المستوى ده متغطي بالكامل — <code>/levelready %d</code>" % c["lv"])
    return "\n".join(lines)


async def cmd_coverage(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    args = list(getattr(context, "args", None) or [])
    await update.message.reply_text(
        coverage_text(update.effective_user.id, args[0] if args else None),
        reply_markup=_home_kb())


# ------------------------------------------------- تلميح وحل تمرين (دورة ١٢٠)
def ex_pick(uid, lv, ls, n=None):
    """يختار تمرين من درس — (dict، "") أو (None، رسالة الخطأ)."""
    try:
        lvn, lsn = int(str(lv).strip()), int(str(ls).strip())
    except (TypeError, ValueError):
        return None, "اكتب المستوى ورقم الدرس: <code>/hint 2 3</code>"
    try:
        data = C.level(lvn)
    except Exception:  # noqa: BLE001
        return None, "المستوى %d مش موجود." % lvn
    lessons = data.get("lessons") or []
    if not (1 <= lsn <= len(lessons)):
        return None, "الدرس %d مش موجود في المستوى %d." % (lsn, lvn)
    idx = ex_list(lvn, lsn)
    if not idx:
        return None, "الدرس ده مفيهوش تمارين."
    pos = None
    if n is not None and str(n).strip():
        try:
            want = int(str(n).strip())
        except (TypeError, ValueError):
            want = 0
        if 1 <= want <= len(idx):
            pos = want - 1
    if pos is None:
        marks = db.exercise_marks(int(uid), lvn, lsn)
        for k, j in enumerate(idx):
            if j not in marks:
                pos = k
                break
    if pos is None:
        pos = 0
    lesson = lessons[lsn - 1]
    return {"lv": lvn, "ls": lsn, "pos": pos, "total": len(idx),
            "block": lesson["blocks"][idx[pos]],
            "title": str(lesson.get("title") or "")}, ""


def hint_text(uid, lv, ls, n=None):
    p, err = ex_pick(uid, lv, ls, n)
    if not p:
        return err
    block = p["block"]
    prompt = block.get("prompt") or []
    hint = str(block.get("hint") or "").strip()
    lines = ["💡 <b>تلميح م%d · تمرين %d من %d</b>" % (p["lv"], p["pos"] + 1, p["total"]), ""]
    if prompt:
        lines.append("<i>%s</i>" % esc(clip(str(prompt[0]), 90)))
        lines.append("")
    if hint:
        lines.append("التلميح: %s" % esc(hint))
    else:
        lines.append("التمرين ده مفيهوش تلميح.")
        lines.append("جرّب تشوف الحل: <code>/solution %d %d %d</code>"
                     % (p["lv"], p["ls"], p["pos"] + 1))
    lines.append("")
    lines.append("افتح التمرين: <code>/practice %d %d %d</code>"
                 % (p["lv"], p["ls"], p["pos"] + 1))
    return "\n".join(lines)


def solution_text(uid, lv, ls, n=None):
    p, err = ex_pick(uid, lv, ls, n)
    if not p:
        return err
    block = p["block"]
    sol = block.get("solution") or []
    prompt = block.get("prompt") or []
    lines = ["📘 <b>حل تمرين م%d · تمرين %d من %d</b>"
             % (p["lv"], p["pos"] + 1, p["total"]), ""]
    if prompt:
        lines.append("<i>%s</i>" % esc(clip(str(prompt[0]), 90)))
        lines.append("")
    if sol:
        lines.append("<b>الحل المرجعي:</b>")
        for line in sol[:8]:
            lines.append("<code>%s</code>" % esc(clip(str(line), 120)))
        if len(sol) > 8:
            lines.append("<i>… و%d سطر كمان</i>" % (len(sol) - 8))
    else:
        lines.append("التمرين ده مفيهوش حل مرجعي (تمرين تشغيل).")
    lines.append("")
    lines.append("جرّب تحله بنفسك الأول: <code>/practice %d %d %d</code>"
                 % (p["lv"], p["ls"], p["pos"] + 1))
    return "\n".join(lines)


async def cmd_hint(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    args = list(getattr(context, "args", None) or [])
    if len(args) < 2:
        await update.message.reply_text(
            "اكتب المستوى ورقم الدرس: <code>/hint 2 3</code>\n"
            "أو تمرين معيّن: <code>/hint 2 3 2</code>", reply_markup=_home_kb())
        return
    await update.message.reply_text(
        hint_text(update.effective_user.id, args[0], args[1],
                  args[2] if len(args) > 2 else None),
        reply_markup=_home_kb())


async def cmd_solution(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    args = list(getattr(context, "args", None) or [])
    if len(args) < 2:
        await update.message.reply_text(
            "اكتب المستوى ورقم الدرس: <code>/solution 2 3</code>\n"
            "أو تمرين معيّن: <code>/solution 2 3 2</code>", reply_markup=_home_kb())
        return
    await update.message.reply_text(
        solution_text(update.effective_user.id, args[0], args[1],
                      args[2] if len(args) > 2 else None),
        reply_markup=_home_kb())


# ------------------------------------------------- تمارين الدرس (دورة ١٢١)
def exercises_text(uid, lv, ls):
    """قائمة تمارين درس بحالتها — (نص، كيبورد)."""
    try:
        lvn, lsn = int(str(lv).strip()), int(str(ls).strip())
    except (TypeError, ValueError):
        return ("اكتب المستوى ورقم الدرس: <code>/exercises 2 3</code>", None)
    try:
        data = C.level(lvn)
    except Exception:  # noqa: BLE001
        return ("المستوى %d مش موجود." % lvn, None)
    lessons = data.get("lessons") or []
    if not (1 <= lsn <= len(lessons)):
        return ("الدرس %d مش موجود في المستوى %d." % (lsn, lvn), None)
    idx = ex_list(lvn, lsn)
    if not idx:
        return ("الدرس ده مفيهوش تمارين.", None)
    lesson = lessons[lsn - 1]
    marks = db.exercise_marks(int(uid), lvn, lsn)
    lines = ["🧩 <b>تمارين م%d · %s</b>"
             % (lvn, esc(clip(str(lesson.get("title") or ""), 34))), ""]
    done = 0
    first_pending = None
    for k, j in enumerate(idx):
        state = marks.get(j)
        mark = "✅" if state == "done" else ("🔁" if state == "review" else "⬜")
        if state == "done":
            done += 1
        elif first_pending is None:
            first_pending = k
        prompt = lesson["blocks"][j].get("prompt") or []
        title = clip(str(prompt[0]) if prompt else "تمرين", 50)
        lines.append("%s %d) %s" % (mark, k + 1, esc(title)))
    lines.append("")
    lines.append("خلصت <b>%d</b> من <b>%d</b>." % (done, len(idx)))
    if first_pending is None:
        lines.append("🎉 كل التمارين خلصت — <code>/hint %d %d</code> لو عايز تراجع." % (lvn, lsn))
    else:
        lines.append("افتح الناقص: <code>/practice %d %d %d</code>"
                     % (lvn, lsn, first_pending + 1))
    kb_rows = []
    if first_pending is not None:
        kb_rows.append([InlineKeyboardButton("▶️ التمرين الناقص",
                        callback_data="lx:%d:%d:%d" % (lvn, lsn, first_pending))])
    kb_rows.append([InlineKeyboardButton("🏠 الرئيسية", callback_data="home")])
    return ("\n".join(lines), InlineKeyboardMarkup(kb_rows))


async def cmd_exercises(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    args = list(getattr(context, "args", None) or [])
    if len(args) < 2:
        await update.message.reply_text(
            "اكتب المستوى ورقم الدرس: <code>/exercises 2 3</code>", reply_markup=_home_kb())
        return
    text, kb = exercises_text(update.effective_user.id, args[0], args[1])
    await update.message.reply_text(text, reply_markup=kb or _home_kb())


# ------------------------------------------------- أسئلة لسه ما اتجاوبتش (دورة ١٢١)
def quiz_left(uid, lv=None):
    """أسئلة مستوى لسه ما اتجاوبتش — (المستوى، الإجمالي، المتجاوب، الناقص)."""
    uid = int(uid)
    if lv is None or not str(lv).strip():
        try:
            lv = int((db.get_student(uid) or {}).get("last_level") or 1)
        except Exception:  # noqa: BLE001
            lv = 1
    lvn = int(str(lv).strip())
    quiz = C.level(lvn).get("quiz") or []
    answered = {int(r["qidx"]) for r in _all(
        "SELECT qidx FROM quiz_answers WHERE user_id=? AND level=?", (uid, lvn))}
    missing = [i + 1 for i in range(len(quiz)) if i not in answered]
    return lvn, len(quiz), len(answered), missing


def quiz_left_text(uid, lv=None):
    try:
        lvn, total, got, missing = quiz_left(uid, lv)
    except Exception:  # noqa: BLE001
        return "المستوى %s مش موجود. جرّب: <code>/quizleft 2</code>" % esc(str(lv))
    lines = ["🎯 <b>أسئلة م%d</b>" % lvn, ""]
    if not total:
        lines.append("المستوى ده مفيهوش أسئلة.")
        return "\n".join(lines)
    pct = int(round(100.0 * got / total))
    lines.append("جاوبت <b>%d</b> من <b>%d</b> (%d%%)." % (got, total, pct))
    lines.append(bar(pct))
    lines.append("")
    if not missing:
        lines.append("🎉 جاوبت كل أسئلة المستوى.")
        lines.append("راجع أخطاءك: <code>/mistakes</code>")
        return "\n".join(lines)
    shown = ", ".join(str(m) for m in missing[:12])
    lines.append("الأسئلة الناقصة: <b>%s</b>%s"
                 % (shown, " …" if len(missing) > 12 else ""))
    lines.append("")
    lines.append("ابدأ من أول سؤال ناقص: <code>/drill</code>")
    return "\n".join(lines)


async def cmd_quizleft(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    args = list(getattr(context, "args", None) or [])
    await update.message.reply_text(
        quiz_left_text(update.effective_user.id, args[0] if args else None),
        reply_markup=_home_kb())


# ------------------------------------------------- مشاريع المحرر (دورة ١٢٢)
def editor_url():
    """رابط المحرر لو متظبط، وإلا فاضي."""
    import os as _os
    from pathlib import Path as _Path
    url = (_os.getenv("WEBAPP_URL") or "").strip()
    if not url:
        f = _Path(__file__).resolve().parent / "data" / "webapp_url.txt"
        try:
            if f.exists():
                url = f.read_text(encoding="utf-8").strip()
        except OSError:
            url = ""
    return url if url.startswith("https://") else ""


def my_projects(uid, limit=10):
    """مشاريع الطالب في المحرر — [{"name","lang","chars","updated"}]."""
    uid = int(uid)
    try:
        rows = _all("SELECT name, language, length(code) n, updated FROM projects "
                    "WHERE user_id=? ORDER BY updated DESC LIMIT ?", (uid, int(limit)))
    except Exception:  # noqa: BLE001
        return []
    return [{"name": str(r["name"] or "بدون اسم"), "lang": str(r["language"] or ""),
             "chars": int(r["n"] or 0), "updated": str(r["updated"] or "")[:10]}
            for r in rows]


def my_projects_text(uid):
    rows = my_projects(uid)
    total = int(_scalar("SELECT COUNT(*) FROM projects WHERE user_id=?", (int(uid),)) or 0)
    lines = ["💻 <b>مشاريعك في المحرر</b>", ""]
    if not rows:
        lines.append("لسه مفيش مشاريع محفوظة.")
        url = editor_url()
        if url:
            lines.append("افتح المحرر واكتب أول برنامج: %s" % url)
        else:
            lines.append("افتح المحرر من البوت واكتب أول برنامج.")
        return "\n".join(lines)
    lines.append("عندك <b>%d</b> مشروع." % total)
    lines.append("")
    for r in rows:
        lines.append("• <b>%s</b> — %s · %d حرف · <i>%s</i>"
                     % (esc(clip(r["name"], 30)), esc(r["lang"] or "—"),
                        r["chars"], esc(r["updated"] or "—")))
    lines.append("")
    lines.append("تفاصيل مشروع: <code>/projectinfo %s</code>" % esc(clip(rows[0]["name"], 20)))
    return "\n".join(lines)


def project_info_text(uid, name):
    uid = int(uid)
    want = str(name or "").strip()
    if not want:
        return "اكتب اسم المشروع: <code>/projectinfo لعبتي</code>"
    try:
        rows = _all("SELECT name, language, code, created, updated FROM projects "
                    "WHERE user_id=? ORDER BY updated DESC", (uid,))
    except Exception:  # noqa: BLE001
        rows = []
    if not rows:
        return "لسه مفيش مشاريع محفوظة. ابدأ من المحرر."
    hit = None
    for r in rows:
        if str(r["name"] or "") == want:
            hit = r
            break
    if hit is None:
        for r in rows:
            if want.lower() in str(r["name"] or "").lower():
                hit = r
                break
    if hit is None:
        names = "، ".join(esc(str(r["name"] or "—")) for r in rows[:5])
        return "مفيش مشروع بالاسم ده. عندك: %s" % names
    code = str(hit["code"] or "")
    lines = ["💻 <b>%s</b>" % esc(clip(str(hit["name"] or "بدون اسم"), 40)), ""]
    lines.append("اللغة: <b>%s</b>" % esc(str(hit["language"] or "—")))
    lines.append("الحجم: <b>%d</b> حرف · <b>%d</b> سطر"
                 % (len(code), len([ln for ln in code.split("\n") if ln.strip()])))
    lines.append("آخر تعديل: %s · أول حفظ: %s"
                 % (esc(str(hit["updated"] or "—")[:10]), esc(str(hit["created"] or "—")[:10])))
    url = editor_url()
    if url:
        lines.append("")
        lines.append("افتحه: %s" % url)
    lines.append("")
    lines.append("كل مشاريعك: <code>/myprojects</code>")
    return "\n".join(lines)


async def cmd_myprojects(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    await update.message.reply_text(my_projects_text(update.effective_user.id),
                                    reply_markup=_home_kb())


async def cmd_projectinfo(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    args = list(getattr(context, "args", None) or [])
    if not args:
        await update.message.reply_text(
            "اكتب اسم المشروع: <code>/projectinfo لعبتي</code>\n"
            "أو شوف كلهم: <code>/myprojects</code>", reply_markup=_home_kb())
        return
    await update.message.reply_text(
        project_info_text(update.effective_user.id, " ".join(args)),
        reply_markup=_home_kb())


# ------------------------------------------------- فحص البيانات (دورة ١٢٣)
def data_issues(uid):
    """صفوف بتشاور على محتوى مش موجود (بعد تحديث المنهج مثلًا)."""
    uid = int(uid)
    out = {"mistakes": [], "quiz": [], "lessons": [], "exercise": []}
    quiz_cache = {}
    lesson_cache = {}

    def quiz_len(lv):
        if lv not in quiz_cache:
            try:
                quiz_cache[lv] = len(C.level(lv).get("quiz") or [])
            except Exception:  # noqa: BLE001
                quiz_cache[lv] = None
        return quiz_cache[lv]

    def lessons_len(lv):
        if lv not in lesson_cache:
            try:
                lesson_cache[lv] = len(C.level(lv).get("lessons") or [])
            except Exception:  # noqa: BLE001
                lesson_cache[lv] = None
        return lesson_cache[lv]

    for r in _all("SELECT level, qidx FROM mistakes WHERE user_id=?", (uid,)):
        lv, qi = int(r["level"]), int(r["qidx"])
        n = quiz_len(lv)
        if n is None or not (0 <= qi < n):
            out["mistakes"].append((lv, qi))
    for r in _all("SELECT level, qidx FROM quiz_answers WHERE user_id=?", (uid,)):
        lv, qi = int(r["level"]), int(r["qidx"])
        n = quiz_len(lv)
        if n is None or not (0 <= qi < n):
            out["quiz"].append((lv, qi))
    for r in _all("SELECT level, lesson FROM lesson_progress WHERE user_id=?", (uid,)):
        lv, ls = int(r["level"]), int(r["lesson"])
        n = lessons_len(lv)
        if n is None or not (1 <= ls <= n):
            out["lessons"].append((lv, ls))
    for r in _all("SELECT level, lesson, ex_index FROM exercise_marks WHERE user_id=?", (uid,)):
        lv, ls, bi = int(r["level"]), int(r["lesson"]), int(r["ex_index"])
        n = lessons_len(lv)
        if n is None or not (1 <= ls <= n):
            out["exercise"].append((lv, ls, bi))
            continue
        try:
            valid = bi in ex_list(lv, ls)
        except Exception:  # noqa: BLE001
            valid = False
        if not valid:
            out["exercise"].append((lv, ls, bi))
    return out


def data_issues_total(issues) -> int:
    return sum(len(v) for v in issues.values())


def data_check_text(uid):
    issues = data_issues(uid)
    total = data_issues_total(issues)
    lines = ["🧪 <b>فحص بياناتك</b>", ""]
    if not total:
        lines.append("بياناتك نضيفة — كل صف بيشاور على محتوى موجود ✅")
        return "\n".join(lines)
    names = {"mistakes": "أخطاء", "quiz": "إجابات أسئلة",
             "lessons": "دروس مفتوحة", "exercise": "علامات تمارين"}
    lines.append("لقيت <b>%d</b> صف قديم مش بيشاور على محتوى موجود:" % total)
    lines.append("")
    for k in ("mistakes", "quiz", "lessons", "exercise"):
        if not issues[k]:
            continue
        sample = "، ".join("م%d/%d" % (a, b) for a, b, *_ in issues[k][:4])
        lines.append("• <b>%s</b>: %d <i>(%s)</i>" % (names[k], len(issues[k]), sample))
    lines.append("")
    lines.append("امسحهم: <code>/dataclean</code>")
    lines.append("<i>ده بيحصل لما المنهج يتحدّث وعدد الأسئلة يتغيّر.</i>")
    return "\n".join(lines)


def data_clean(uid):
    """يمسح الصفوف اللي بتشاور على محتوى مش موجود — (عدد، تفاصيل)."""
    uid = int(uid)
    issues = data_issues(uid)
    total = data_issues_total(issues)
    if not total:
        return 0, "مفيش حاجة تتشال — بياناتك نضيفة ✅"
    for lv, qi in issues["mistakes"]:
        _exec("DELETE FROM mistakes WHERE user_id=? AND level=? AND qidx=?", (uid, lv, qi))
    for lv, qi in issues["quiz"]:
        _exec("DELETE FROM quiz_answers WHERE user_id=? AND level=? AND qidx=?", (uid, lv, qi))
    for lv, ls in issues["lessons"]:
        _exec("DELETE FROM lesson_progress WHERE user_id=? AND level=? AND lesson=?",
              (uid, lv, ls))
    for lv, ls, bi in issues["exercise"]:
        _exec("DELETE FROM exercise_marks WHERE user_id=? AND level=? AND lesson=? "
              "AND ex_index=?", (uid, lv, ls, bi))
    note_event(uid, "dataclean", str(total))
    return total, "🧹 اتشال <b>%d</b> صف قديم — بياناتك بقت نضيفة." % total


async def cmd_datacheck(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    await update.message.reply_text(data_check_text(update.effective_user.id),
                                    reply_markup=_home_kb())


async def cmd_dataclean(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    _n, msg = data_clean(update.effective_user.id)
    await update.message.reply_text(msg, reply_markup=_home_kb())


# ------------------------------------------------- حصيلة المشاريع (دورة ١٢٤)
def project_stats(uid):
    """حصيلة مشاريع الطالب — {"n","chars","langs","last"}."""
    uid = int(uid)
    try:
        rows = _all("SELECT language, length(code) n, updated FROM projects WHERE user_id=?",
                    (uid,))
    except Exception:  # noqa: BLE001
        rows = []
    langs = {}
    chars = 0
    last = ""
    for r in rows:
        chars += int(r["n"] or 0)
        lang = str(r["language"] or "—")
        langs[lang] = langs.get(lang, 0) + 1
        up = str(r["updated"] or "")[:10]
        if up > last:
            last = up
    return {"n": len(rows), "chars": chars, "langs": langs, "last": last}


def project_stats_text(uid):
    s = project_stats(uid)
    lines = ["📊 <b>حصيلة مشاريعك</b>", ""]
    if not s["n"]:
        lines.append("لسه مفيش مشاريع محفوظة.")
        lines.append("ابدأ من المحرر، وبعدها <code>/myprojects</code> هيوريك كل حاجة.")
        return "\n".join(lines)
    lines.append("عدد المشاريع: <b>%d</b>" % s["n"])
    lines.append("إجمالي الكود: <b>%d</b> حرف (تقريبًا %d سطر)"
                 % (s["chars"], max(1, s["chars"] // 30) if s["chars"] else 0))
    if s["last"]:
        lines.append("آخر حفظ: <b>%s</b>" % esc(s["last"]))
    lines.append("")
    lines.append("لغاتك:")
    for lang, n in sorted(s["langs"].items(), key=lambda kv: -kv[1]):
        lines.append("• <b>%s</b> — %d مشروع" % (esc(lang), n))
    lines.append("")
    if len(s["langs"]) == 1:
        lines.append("كل مشاريعك بلغة واحدة — جرّب مشروع بلغة تانية.")
    else:
        lines.append("كويس إنك بتجرّب أكتر من لغة 👌")
    lines.append("")
    lines.append("كل مشاريعك: <code>/myprojects</code>")
    return "\n".join(lines)


async def cmd_projectstats(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    await update.message.reply_text(project_stats_text(update.effective_user.id),
                                    reply_markup=_home_kb())


# ------------------------------------------------- فحص بيانات طالب (دورة ١٢٤)
def student_data_text(uid):
    """فحص بيانات طالب للمشرف."""
    try:
        target = int(str(uid).strip())
    except (TypeError, ValueError):
        return "اكتب رقم الطالب: <code>/studentdata 123456</code>"
    row = _one("SELECT user_id, username, full_name FROM students WHERE user_id=?",
               (target,))
    if not row:
        return "الطالب %d مش مسجل." % target
    name = str(row.get("full_name") or row.get("username") or target)
    issues = data_issues(target)
    total = data_issues_total(issues)
    lines = ["🧪 <b>فحص بيانات %s</b> (%d)" % (esc(name), target), ""]
    if not total:
        lines.append("بياناته نضيفة ✅")
        return "\n".join(lines)
    names = {"mistakes": "أخطاء", "quiz": "إجابات", "lessons": "دروس", "exercise": "تمارين"}
    lines.append("فيه <b>%d</b> صف قديم:" % total)
    for k in ("mistakes", "quiz", "lessons", "exercise"):
        if issues[k]:
            lines.append("• %s: <b>%d</b>" % (names[k], len(issues[k])))
    lines.append("")
    lines.append("الطالب يقدر ينضفهم بنفسه من <code>/dataclean</code>.")
    return "\n".join(lines)


async def cmd_studentdata(update: Update, context: ContextTypes.DEFAULT_TYPE):
    u = update.effective_user
    if not is_owner(u.id):
        await update.message.reply_text("الأمر ده للمشرف فقط.")
        return
    args = list(getattr(context, "args", None) or [])
    if not args:
        await update.message.reply_text("اكتب رقم الطالب: <code>/studentdata 123456</code>",
                                        reply_markup=owner_kb())
        return
    await update.message.reply_text(student_data_text(args[0]), reply_markup=owner_kb())


# ------------------------------------------------- آخر مشروع (دورة ١٢٥)
def project_last_text(uid):
    rows = my_projects(uid, 1)
    if not rows:
        lines = ["💻 <b>آخر مشروع</b>", "", "لسه مفيش مشاريع محفوظة."]
        url = editor_url()
        if url:
            lines.append("افتح المحرر: %s" % url)
        return "\n".join(lines)
    body = project_info_text(uid, rows[0]["name"])
    return "💻 <b>آخر مشروع شغلت عليه</b>\n\n" + body


async def cmd_projectlast(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    await update.message.reply_text(project_last_text(update.effective_user.id),
                                    reply_markup=_home_kb())


# ------------------------------------------------- كل تلميحات درس (دورة ١٢٥)
def lesson_hints_text(uid, lv, ls):
    """كل تلميحات تمارين درس — (نص)."""
    try:
        lvn, lsn = int(str(lv).strip()), int(str(ls).strip())
    except (TypeError, ValueError):
        return "اكتب المستوى ورقم الدرس: <code>/exhints 2 3</code>"
    try:
        data = C.level(lvn)
    except Exception:  # noqa: BLE001
        return "المستوى %d مش موجود." % lvn
    lessons = data.get("lessons") or []
    if not (1 <= lsn <= len(lessons)):
        return "الدرس %d مش موجود في المستوى %d." % (lsn, lvn)
    idx = ex_list(lvn, lsn)
    if not idx:
        return "الدرس ده مفيهوش تمارين."
    lesson = lessons[lsn - 1]
    marks = db.exercise_marks(int(uid), lvn, lsn)
    lines = ["💡 <b>تلميحات تمارين م%d · %s</b>"
             % (lvn, esc(clip(str(lesson.get("title") or ""), 34))), ""]
    with_hint = 0
    for k, j in enumerate(idx):
        block = lesson["blocks"][j]
        state = marks.get(j)
        mark = "✅" if state == "done" else ("🔁" if state == "review" else "⬜")
        prompt = block.get("prompt") or []
        head = clip(str(prompt[0]) if prompt else "تمرين", 60)
        lines.append("%s <b>%d)</b> %s" % (mark, k + 1, esc(head)))
        hint = str(block.get("hint") or "").strip()
        if hint:
            with_hint += 1
            lines.append("   💡 %s" % esc(clip(hint, 160)))
        else:
            lines.append("   <i>مفيش تلميح — جرّب الحل:</i> <code>/solution %d %d %d</code>"
                         % (lvn, lsn, k + 1))
    lines.append("")
    lines.append("<b>%d</b> من <b>%d</b> تمرين عندهم تلميح." % (with_hint, len(idx)))
    lines.append("افتح التمارين: <code>/exercises %d %d</code>" % (lvn, lsn))
    return "\n".join(lines)


async def cmd_exhints(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    args = list(getattr(context, "args", None) or [])
    if len(args) < 2:
        await update.message.reply_text(
            "اكتب المستوى ورقم الدرس: <code>/exhints 2 3</code>", reply_markup=_home_kb())
        return
    await update.message.reply_text(
        lesson_hints_text(update.effective_user.id, args[0], args[1]),
        reply_markup=_home_kb())


# ------------------------------------------------- بحث في الأخطاء والتمارين (دورة ١٢٦)
def miss_find_rows(uid, word, limit=15):
    """أخطاء مفتوحة سؤالها فيه الكلمة — [{"lv","qidx","hits","reason","text"}]."""
    uid = int(uid)
    w = str(word or "").strip().lower()
    if not w:
        return []
    _ensure_mistake_reason_col()
    out = []
    for r in _all("SELECT level, qidx, hits, reason FROM mistakes "
                  "WHERE user_id=? AND mastered=0 ORDER BY hits DESC", (uid,)):
        text = q_text_any(int(r["level"]), int(r["qidx"]))
        if w in text.lower():
            out.append({"lv": int(r["level"]), "qidx": int(r["qidx"]),
                        "hits": int(r["hits"] or 1), "reason": str(r["reason"] or ""),
                        "text": text})
        if len(out) >= int(limit):
            break
    return out


def miss_find_text(uid, word):
    w = " ".join(str(word or "").split())
    lines = ["🔎 <b>بحث في أخطائك</b>", ""]
    if not w:
        lines.append("اكتب كلمة: <code>/missfind while</code>")
        return "\n".join(lines)
    rows = miss_find_rows(uid, w)
    if not rows:
        lines.append("مفيش أخطاء فيها «%s»." % esc(w))
        lines.append("شوف كل أخطائك: <code>/mistakes</code>")
        return "\n".join(lines)
    lines.append("<b>%d</b> نتيجة لـ «%s»:" % (len(rows), esc(w)))
    lines.append("")
    for r in rows:
        extra = (" · 🏷️ %s" % esc(r["reason"])) if r["reason"] else ""
        lines.append("• م%d — %s <i>(%d غلطة%s)</i>"
                     % (r["lv"], esc(clip(r["text"] or "سؤال", 60)), r["hits"], extra))
    lines.append("")
    lines.append("كل أخطائك: <code>/mistakes</code>")
    return "\n".join(lines)


def ex_find_rows(uid, word, limit=15):
    """تمارين نصّها أو تلميحها فيه الكلمة — [{"lv","ls","n","total","text","state"}]."""
    uid = int(uid)
    w = str(word or "").strip().lower()
    if not w:
        return []
    try:
        levels = [int(lv["n"]) for lv in C.index()["levels"]]
    except Exception:  # noqa: BLE001
        levels = []
    out = []
    marks_cache = {}
    for lvn in levels:
        try:
            data = C.level(lvn)
        except Exception:  # noqa: BLE001
            continue
        for ls, lesson in enumerate(data.get("lessons") or [], 1):
            blocks = lesson.get("blocks") or []
            idx = [j for j, b in enumerate(blocks) if b.get("t") == "ex"]
            for k, j in enumerate(idx):
                block = blocks[j]
                blob = " ".join([str(x) for x in (block.get("prompt") or [])]
                                + [str(block.get("hint") or "")]).lower()
                if w not in blob:
                    continue
                key_ls = (lvn, ls)
                if key_ls not in marks_cache:
                    marks_cache[key_ls] = db.exercise_marks(uid, lvn, ls)
                prompt = block.get("prompt") or []
                out.append({"lv": lvn, "ls": ls, "n": k + 1, "total": len(idx),
                            "text": str(prompt[0]) if prompt else "تمرين",
                            "state": marks_cache[key_ls].get(j)})
                if len(out) >= int(limit):
                    return out
    return out


def ex_find_text(uid, word):
    w = " ".join(str(word or "").split())
    lines = ["🔎 <b>بحث في التمارين</b>", ""]
    if not w:
        lines.append("اكتب كلمة: <code>/exfind array</code>")
        return "\n".join(lines)
    rows = ex_find_rows(uid, w)
    if not rows:
        lines.append("مفيش تمارين فيها «%s»." % esc(w))
        lines.append("جرّب كلمة أقصر أو بالإنجليزي.")
        return "\n".join(lines)
    lines.append("<b>%d</b> نتيجة لـ «%s»:" % (len(rows), esc(w)))
    lines.append("")
    for r in rows:
        mark = "✅" if r["state"] == "done" else ("🔁" if r["state"] == "review" else "⬜")
        lines.append("%s م%d · درس %d — تمرين %d: %s"
                     % (mark, r["lv"], r["ls"], r["n"], esc(clip(r["text"], 55))))
    lines.append("")
    first = rows[0]
    lines.append("افتح أول واحد: <code>/practice %d %d %d</code>"
                 % (first["lv"], first["ls"], first["n"]))
    return "\n".join(lines)


async def cmd_missfind(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    args = list(getattr(context, "args", None) or [])
    await update.message.reply_text(
        miss_find_text(update.effective_user.id, " ".join(args)), reply_markup=_home_kb())


async def cmd_exfind(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    args = list(getattr(context, "args", None) or [])
    await update.message.reply_text(
        ex_find_text(update.effective_user.id, " ".join(args)), reply_markup=_home_kb())


# ------------------------------------------------- إدارة المشاريع (دورة ١٢٧)
def project_find(uid, name):
    """يلاقي مشروع بالاسم (مطابق أو جزئي) — الصف أو None."""
    uid = int(uid)
    want = str(name or "").strip()
    if not want:
        return None
    try:
        rows = _all("SELECT id, name, language, code, created, updated FROM projects "
                    "WHERE user_id=? ORDER BY updated DESC", (uid,))
    except Exception:  # noqa: BLE001
        return None
    for r in rows:
        if str(r["name"] or "") == want:
            return r
    for r in rows:
        if want.lower() in str(r["name"] or "").lower():
            return r
    return None


def project_rename(uid, name, new_name):
    uid = int(uid)
    new = " ".join(str(new_name or "").split())[:60]
    if not new:
        return False, "اكتب الاسم الجديد: <code>/projectrename لعبتي لعبة٢</code>"
    row = project_find(uid, name)
    if not row:
        return False, "مفيش مشروع بالاسم ده. شوف: <code>/myprojects</code>"
    try:
        _exec("UPDATE projects SET name=?, updated=CURRENT_TIMESTAMP WHERE id=? AND user_id=?",
              (new, int(row["id"]), uid))
    except Exception:  # noqa: BLE001
        return False, "معرفتش أغيّر الاسم، جرّب تاني."
    return True, "✏️ «%s» بقى «%s»." % (esc(clip(str(row["name"] or ""), 30)), esc(new))


def project_delete(uid, name):
    uid = int(uid)
    row = project_find(uid, name)
    if not row:
        return False, "مفيش مشروع بالاسم ده. شوف: <code>/myprojects</code>"
    try:
        _exec("DELETE FROM projects WHERE id=? AND user_id=?", (int(row["id"]), uid))
    except Exception:  # noqa: BLE001
        return False, "معرفتش أمسح المشروع، جرّب تاني."
    chars = len(str(row["code"] or ""))
    return True, "🗑 اتمسح مشروع «%s» (%d حرف كود)." % (
        esc(clip(str(row["name"] or ""), 30)), chars)


async def cmd_projectrename(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    args = list(getattr(context, "args", None) or [])
    if len(args) < 2:
        await update.message.reply_text(
            "اكتب الاسم القديم والجديد: <code>/projectrename لعبتي لعبة٢</code>",
            reply_markup=_home_kb())
        return
    ok, msg = project_rename(update.effective_user.id, args[0], " ".join(args[1:]))
    await update.message.reply_text(msg, reply_markup=_home_kb())


async def cmd_projectdel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    args = list(getattr(context, "args", None) or [])
    if not args:
        await update.message.reply_text(
            "اكتب اسم المشروع: <code>/projectdel لعبة٢</code>\n"
            "كل مشاريعك: <code>/myprojects</code>", reply_markup=_home_kb())
        return
    ok, msg = project_delete(update.effective_user.id, " ".join(args))
    await update.message.reply_text(msg, reply_markup=_home_kb())


# ------------------------------------------------- مشروع جديد وكوده (دورة ١٢٨)
LANGS_OK = ("javascript", "python", "html", "css", "js")


def project_create(uid, name, lang="javascript"):
    uid = int(uid)
    title = " ".join(str(name or "").split())[:60]
    if not title:
        return False, "اكتب اسم المشروع: <code>/projectnew لعبة٣ javascript</code>"
    language = str(lang or "javascript").strip().lower()
    if language not in LANGS_OK:
        return False, "اللغات المتاحة: %s" % "، ".join(LANGS_OK)
    try:
        n = int(_scalar("SELECT COUNT(*) FROM projects WHERE user_id=?", (uid,)) or 0)
    except Exception:  # noqa: BLE001
        n = 0
    if n >= 30:
        return False, "وصلت ٣٠ مشروع — امسح واحد قديم الأول: <code>/projectdel اسم</code>"
    try:
        _exec("INSERT INTO projects(user_id,name,language,code) VALUES(?,?,?,?)",
              (uid, title, language, ""))
    except Exception:  # noqa: BLE001
        return False, "معرفتش أعمل المشروع، جرّب تاني."
    note_event(uid, "project_new", title[:40])
    url = editor_url()
    msg = "🆕 اتعمل مشروع «%s» (%s) — اكتب كودك من المحرر." % (esc(title), esc(language))
    if url:
        msg += "\n%s" % url
    return True, msg


def project_code_text(uid, name, limit=20):
    row = project_find(uid, name)
    if not row:
        return "مفيش مشروع بالاسم ده. شوف: <code>/myprojects</code>"
    code = str(row["code"] or "")
    lines = ["💻 <b>%s</b> (%s)" % (esc(clip(str(row["name"] or ""), 40)),
                                   esc(str(row["language"] or "—"))), ""]
    if not code.strip():
        lines.append("المشروع فاضي — اكتب كودك من المحرر.")
        return "\n".join(lines)
    body = code.split("\n")
    shown = body[:int(limit)]
    for ln in shown:
        lines.append("<code>%s</code>" % esc(ln[:120]) if ln.strip() else "")
    if len(body) > len(shown):
        lines.append("<i>… و%d سطر كمان</i>" % (len(body) - len(shown)))
    lines.append("")
    lines.append("الحجم الكامل: <code>/projectinfo %s</code>" % esc(clip(str(row["name"] or ""), 20)))
    return "\n".join(lines)


async def cmd_projectnew(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    args = list(getattr(context, "args", None) or [])
    if not args:
        await update.message.reply_text(
            "اكتب اسم المشروع: <code>/projectnew لعبة٣ javascript</code>\n"
            "اللغات: javascript · python · html · css",
            reply_markup=_home_kb())
        return
    name = args[0]
    lang = args[1] if len(args) > 1 else "javascript"
    ok, msg = project_create(update.effective_user.id, name, lang)
    await update.message.reply_text(msg, reply_markup=_home_kb())


async def cmd_projectcode(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    args = list(getattr(context, "args", None) or [])
    if not args:
        await update.message.reply_text(
            "اكتب اسم المشروع: <code>/projectcode لعبة٣</code>", reply_markup=_home_kb())
        return
    await update.message.reply_text(
        project_code_text(update.effective_user.id, " ".join(args)),
        reply_markup=_home_kb())


# ------------------------------------------------- ملاحظة ومسح المحاكاة (دورة ١٢٩)
def _ensure_mock_note_col():
    try:
        _exec("ALTER TABLE px_mock ADD COLUMN note TEXT DEFAULT ''")
    except Exception:  # noqa: BLE001
        pass


def last_done_mock(uid):
    _ensure_mock_note_col()
    return _one("SELECT id, score, total, started, COALESCE(note,'') AS note FROM px_mock "
                "WHERE user_id=? AND state='done' ORDER BY id DESC LIMIT 1", (int(uid),))


def mock_note_set(uid, text):
    row = last_done_mock(uid)
    if not row:
        return False, "لسه ما خلصتش محاكاة — خلّص واحدة الأول من <code>/mock</code>."
    note = " ".join(str(text or "").split())[:300]
    if not note:
        return False, "اكتب الملاحظة: <code>/mocknote كنت مستعجل في آخر ٣ أسئلة</code>"
    _exec("UPDATE px_mock SET note=? WHERE id=?", (note, int(row["id"])))
    return True, "📝 اتسجلت على محاكاة %s: <i>%s</i>" % (str(row["started"])[:10], esc(note))


def mock_note_text(uid):
    row = last_done_mock(uid)
    if not row:
        return "لسه ما خلصتش محاكاة — خلّص واحدة الأول من <code>/mock</code>."
    head = "📝 <b>ملاحظتك على آخر محاكاة</b>\n<i>%s · %d/%d</i>" % (
        str(row["started"])[:10], int(row["score"] or 0), int(row["total"] or 0))
    note = str(row["note"] or "").strip()
    if not note:
        return head + "\n\nمفيش ملاحظة لسه.\nاكتب واحدة: <code>/mocknote إيه اللي ضيّع الدرجة؟</code>"
    return head + "\n\n" + esc(note)


def mock_delete(uid, confirm=""):
    row = last_done_mock(uid)
    if not row:
        return False, "مفيش محاكاة خلصتها تمسحها."
    if str(confirm or "").strip().lower() not in ("yes", "نعم", "أيوه", "ايوه"):
        return False, ("⚠️ هتمسح محاكاة %s (%d/%d) من سجلك.\n"
                       "الأخطاء المسجلة في <code>/mistakes</code> مش هتتأثر.\n"
                       "لو متأكد: <code>/mockdel yes</code>") % (
                          str(row["started"])[:10], int(row["score"] or 0), int(row["total"] or 0))
    _exec("DELETE FROM px_mock WHERE id=?", (int(row["id"]),))
    left = int(_scalar("SELECT COUNT(*) FROM px_mock WHERE user_id=? AND state='done'",
                       (int(uid),)) or 0)
    return True, "🗑 اتمسحت محاكاة %s. فاضل في سجلك <b>%d</b>." % (str(row["started"])[:10], left)


async def cmd_mocknote(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    uid = update.effective_user.id
    args = list(getattr(context, "args", None) or [])
    if not args:
        await update.message.reply_text(mock_note_text(uid), reply_markup=_home_kb())
        return
    ok, msg = mock_note_set(uid, " ".join(args))
    await update.message.reply_text(msg, reply_markup=_home_kb())


async def cmd_mockdel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    args = list(getattr(context, "args", None) or [])
    ok, msg = mock_delete(update.effective_user.id, " ".join(args))
    await update.message.reply_text(msg, reply_markup=_home_kb())


# ------------------------------------------------- تعديل ملاحظة ومسح غلطة (دورة ١٣٠)
def edit_lesson_note(uid, lv, lesson, text):
    """يعدّل نص ملاحظة درس موجودة."""
    uid = int(uid)
    _ensure_lesson_notes()
    try:
        lv, lesson = int(str(lv).strip()), int(str(lesson).strip())
    except (TypeError, ValueError):
        return False, "اكتب المستوى ورقم الدرس: <code>/noteedit 3 2 نص جديد</code>"
    row = _one("SELECT note FROM px_lesson_notes WHERE user_id=? AND level=? AND lesson=?",
               (uid, lv, lesson))
    if not row:
        return False, ("مفيش ملاحظة على م%d درس %d تعدّلها — اكتبها الأول: "
                       "<code>/lessonnote %d %d نص</code>" % (lv, lesson, lv, lesson))
    note = " ".join(str(text or "").split())[:500]
    if not note:
        return False, "اكتب الملاحظة الجديدة: <code>/noteedit 3 2 نص جديد</code>"
    _exec("UPDATE px_lesson_notes SET note=?, updated=CURRENT_TIMESTAMP "
          "WHERE user_id=? AND level=? AND lesson=?", (note, uid, lv, lesson))
    old = str(row["note"] or "").strip()
    msg = "✏️ اتعدلت ملاحظة م%d درس %d: <i>%s</i>" % (lv, lesson, esc(note))
    if old and old != note:
        msg += "\nكانت: %s" % esc(clip(old, 80))
    return True, msg


def delete_mistake(uid, lv, qidx):
    """يمسح غلطة من سجل الأخطاء (لو السؤال اتسجل غلط أو اتحل خلاص)."""
    uid = int(uid)
    try:
        lv, qn = int(str(lv).strip()), int(str(qidx).strip())
    except (TypeError, ValueError):
        return False, "اكتب المستوى ورقم السؤال: <code>/mistakedel 3 5</code>"
    if qn < 1:
        return False, "رقم السؤال يبدأ من ١: <code>/mistakedel 3 5</code>"
    qi = qn - 1
    row = _one("SELECT hits, mastered FROM mistakes WHERE user_id=? AND level=? AND qidx=?",
               (uid, lv, qi))
    if not row:
        return False, "مفيش غلطة مسجلة على م%d س%d — <code>/mistakes %d</code> يشوف القائمة." % (
            lv, qn, lv)
    _exec("DELETE FROM mistakes WHERE user_id=? AND level=? AND qidx=?", (uid, lv, qi))
    left = int(_scalar("SELECT COUNT(*) FROM mistakes WHERE user_id=? AND level=? AND mastered=0",
                       (uid, lv)) or 0)
    return True, "🗑 اتشالت غلطة م%d س%d. فاضل <b>%d</b> غلطة مفتوحة في المستوى ده." % (
        lv, qn, left)


async def cmd_noteedit(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    args = list(getattr(context, "args", None) or [])
    if len(args) < 3:
        await update.message.reply_text(
            "اكتب المستوى والدرس والنص: <code>/noteedit 3 2 نص جديد</code>",
            reply_markup=_home_kb())
        return
    ok, msg = edit_lesson_note(update.effective_user.id, args[0], args[1], " ".join(args[2:]))
    await update.message.reply_text(msg, reply_markup=_home_kb())


async def cmd_mistakedel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    args = list(getattr(context, "args", None) or [])
    if len(args) < 2:
        await update.message.reply_text(
            "اكتب المستوى ورقم السؤال: <code>/mistakedel 3 5</code>", reply_markup=_home_kb())
        return
    ok, msg = delete_mistake(update.effective_user.id, args[0], args[1])
    await update.message.reply_text(msg, reply_markup=_home_kb())


# ------------------------------------------------- إعادة محاكاة وفحص شهادة (دورة ١٣١)
def mock_again(uid):
    """يعيد نفس أسئلة آخر محاكاة خلصتها — عشان تشوف الفرق."""
    uid = int(uid)
    live = mock_live(uid)
    if live:
        if _parse_ts(live["deadline"]) <= now():
            mock_finish(uid, live)
        else:
            return ("عندك محاكاة شغالة دلوقتي — خلّصها الأول وبعدها أعِدها.\n"
                    "<code>/mock</code> يفتحها تاني.", _home_kb())
    row = _one("SELECT picked FROM px_mock WHERE user_id=? AND state='done' "
               "ORDER BY id DESC LIMIT 1", (uid,))
    if not row:
        return ("لسه ما خلصتش محاكاة تعيدها — ابدأ واحدة من <code>/mock</code>.",
                _home_kb())
    try:
        picked = json.loads(row["picked"] or "[]")
    except (ValueError, TypeError):
        picked = []
    picked = [p for p in picked if isinstance(p, list) and len(p) >= 2]
    if not picked:
        return ("آخر محاكاة مفيهاش أسئلة أقدر أعيدها — ابدأ واحدة جديدة من "
                "<code>/mock</code>.", _home_kb())
    started = now()
    deadline = started + dt.timedelta(minutes=MOCK_MINUTES)
    _exec(
        "INSERT INTO px_mock(user_id,picked,answers,started,deadline,state,total) "
        "VALUES(?,?, '{}', ?, ?, 'live', ?)",
        (uid, json.dumps(picked), started.isoformat(timespec="seconds"),
         deadline.isoformat(timespec="seconds"), len(picked)),
    )
    note_event(uid, "mock_again", str(len(picked)))
    return mock_view(uid)


def cert_by_code(code):
    raw = " ".join(str(code or "").split()).strip()
    if not raw:
        return None
    return _one("SELECT c.user_id, c.kind, c.ref, c.code, c.created, "
                "COALESCE(r.name,'') AS name, COALESCE(r.grade,'') AS grade "
                "FROM px_certs c LEFT JOIN registrations r ON r.user_id=c.user_id "
                "WHERE UPPER(c.code)=UPPER(?) LIMIT 1", (raw,))


def cert_check_text(code):
    """يتأكد من شهادة برمزها: صاحبها وإمتى اتصدرت."""
    raw = " ".join(str(code or "").split()).strip()
    if not raw:
        return "اكتب رمز الشهادة: <code>/certcheck QR-3-ABCDE</code>"
    row = cert_by_code(raw)
    if not row:
        return ("❌ مفيش شهادة بالرمز <code>%s</code>.\n"
                "الرمز مكتوب تحت صورة الشهادة — راجعه وحاول تاني." % esc(raw))
    kind = str(row["kind"] or "")
    label = {"level": "مستوى", "course": "كورس", "all": "كورس",
             "sprint": "سباق"}.get(kind, kind or "شهادة")
    ref = str(row["ref"] or "")
    if kind == "all" or ref in ("", "0"):
        ref = ""
    if kind == "level" and ref.isdigit():
        try:
            ref = "%s — %s" % (ref, str(C.level(int(ref)).get("title") or ""))
        except Exception:  # noqa: BLE001
            pass
    name = str(row["name"] or "").strip() or "طالب"
    grade = str(row["grade"] or "").strip()
    lines = ["✅ <b>شهادة سليمة</b>", ""]
    lines.append("النوع: <b>%s</b> %s" % (esc(label), esc(ref)))
    lines.append("صاحبها: <b>%s</b>%s" % (esc(name), (" — " + esc(grade)) if grade else ""))
    lines.append("تاريخ الإصدار: %s" % esc(str(row["created"] or "")[:10]))
    lines.append("الرمز: <code>%s</code>" % esc(str(row["code"] or "")))
    return "\n".join(lines)


async def cmd_mockagain(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    text, kb = mock_again(update.effective_user.id)
    await update.message.reply_text(text, reply_markup=kb)


async def cmd_certcheck(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    args = list(getattr(context, "args", None) or [])
    await update.message.reply_text(cert_check_text(" ".join(args)), reply_markup=_home_kb())


# ------------------------------------------------- شهادة بالرمز وطلاب نايمين (دورة ١٣٢)
def cert_own_by_code(uid, code):
    raw = " ".join(str(code or "").split()).strip()
    if not raw:
        return None
    return _one("SELECT kind, ref, code, created FROM px_certs WHERE user_id=? "
                "AND UPPER(code)=UPPER(?) LIMIT 1", (int(uid), raw))


def cert_get(uid, code):
    """يعيد صورة شهادة قديمة من رمزها — (مسار الصورة أو None، كابشن)."""
    uid = int(uid)
    raw = " ".join(str(code or "").split()).strip()
    if not raw:
        return {"image": None, "text": "اكتب رمز الشهادة: <code>/certget QR-3-ABCDE</code>"}
    row = cert_own_by_code(uid, raw)
    if not row:
        mine = _scalar("SELECT COUNT(*) FROM px_certs WHERE user_id=?", (uid,)) or 0
        return {"image": None,
                "text": ("❌ الرمز <code>%s</code> مش من شهاداتك.\n"
                         "شهاداتك (<b>%d</b>): <code>/mycerts</code>" % (esc(raw), int(mine)))}
    kind = str(row["kind"] or "")
    ref = str(row["ref"] or "")
    reg = db.get_registration(uid)
    name = (reg["name"] if reg else "طالب").strip() or "طالب"
    if kind == "all":
        headline = "لإتمام كورس JavaScript كامل (١٧ مستوى)"
        body = "أتممت جميع مستويات المنهج بنجاح"
    else:
        try:
            lv = int(ref or 1)
        except (TypeError, ValueError):
            lv = 1
        try:
            title = str(C.level_brief(lv)["title"])
        except Exception:  # noqa: BLE001
            title = ""
        headline = "المستوى %d%s" % (lv, (" — " + title) if title else "")
        body = "أتممت دروس المستوى ونجحت في اختباره"
    code_s = str(row["code"] or "")
    created = str(row["created"] or "")[:10]
    date_str = "بتاريخ " + created.replace("-", "/")
    path = CERT_DIR / ("cert_%d_%s_%s.png" % (uid, kind or "x", ref or "0"))
    if not make_cert_png(name, headline, body, date_str, code_s, path):
        return {"image": None,
                "text": "📜 شهادة <b>%s</b>\n%s\n%s\nالرمز: <code>%s</code>" % (
                    esc(name), esc(headline), esc(date_str), esc(code_s))}
    return {"image": str(path),
            "caption": "📜 شهادة %s — %s\nرمز الشهادة: %s" % (esc(name), esc(headline),
                                                             esc(code_s))}


def class_idle(days=7, limit=15):
    """طلاب ليهم حساب ومش دخلوا البوت من كذا يوم."""
    try:
        n_days = max(1, int(days))
    except (TypeError, ValueError):
        n_days = 7
    cutoff = (today() - dt.timedelta(days=n_days)).isoformat()
    rows = _all("SELECT s.user_id, s.last_active, "
                "COALESCE(NULLIF(r.name,''), NULLIF(s.full_name,''), 'طالب') AS name "
                "FROM students s LEFT JOIN registrations r ON r.user_id=s.user_id "
                "WHERE s.last_active IS NOT NULL AND s.last_active < ? "
                "ORDER BY s.last_active ASC LIMIT ?", (cutoff, int(limit)))
    out = []
    base = today()
    for r in rows:
        raw = str(r["last_active"] or "")[:10]
        try:
            gap = (base - dt.date.fromisoformat(raw)).days
        except (TypeError, ValueError):
            gap = n_days
        out.append({"uid": int(r["user_id"]), "name": str(r["name"] or "طالب"),
                    "last": raw, "days": gap})
    return out


def class_idle_text(days=7, limit=15):
    rows = class_idle(days, limit)
    total = int(_scalar("SELECT COUNT(*) FROM students WHERE last_active IS NOT NULL") or 0)
    lines = ["😴 <b>طلاب مش فاتحين البوت</b>", ""]
    if not rows:
        return "\n".join(lines + ["مفيش حد غايب أكتر من %d يوم — الفصل كله نشيط ✅" % int(days)])
    lines.append("<b>%d</b> طالب من %d غايبين أكتر من %d يوم:" % (len(rows), total, int(days)))
    lines.append("")
    for r in rows:
        lines.append("• <b>%s</b> — آخر دخول %s (فاضل %d يوم)" % (
            esc(r["name"]), esc(r["last"]), r["days"]))
    lines.append("")
    lines.append("كارت الطالب: <code>/studentcard رقمه</code> · /classdigest للملخص")
    return "\n".join(lines)


async def cmd_certget(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    args = list(getattr(context, "args", None) or [])
    res = cert_get(update.effective_user.id, " ".join(args))
    if res.get("image"):
        try:
            await update.message.reply_photo(photo=open(res["image"], "rb"),
                                             caption=res.get("caption") or "")
            return
        except TelegramError:
            pass
    await update.message.reply_text(res.get("text") or res.get("caption") or "مش لاقي الشهادة.",
                                    reply_markup=_home_kb())


async def cmd_classidle(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    if not is_owner(update.effective_user.id):
        await update.message.reply_text("الأمر ده للمشرف فقط.")
        return
    args = list(getattr(context, "args", None) or [])
    days = args[0] if args else 7
    await update.message.reply_text(class_idle_text(days), reply_markup=owner_kb())


# ------------------------------------------------- ملاحظات على التمارين (دورة ١٣٣)
EX_NOTES_DDL = """CREATE TABLE IF NOT EXISTS px_ex_notes(
    user_id INTEGER NOT NULL, level INTEGER NOT NULL, lesson INTEGER NOT NULL,
    ex_index INTEGER NOT NULL, note TEXT NOT NULL DEFAULT '',
    updated TEXT DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY(user_id, level, lesson, ex_index))"""


def _ensure_ex_notes():
    try:
        _exec(EX_NOTES_DDL)
    except Exception:  # noqa: BLE001
        pass


def set_ex_note(uid, lv, ls, ex, text):
    """ملاحظة على تمرين معيّن (بنفس ترقيم التمارين في الدرس)."""
    uid = int(uid)
    _ensure_ex_notes()
    try:
        lv, ls, ex = int(str(lv).strip()), int(str(ls).strip()), int(str(ex).strip())
    except (TypeError, ValueError):
        return False, "اكتب المستوى والدرس ورقم التمرين: <code>/exnote 3 2 1 راجع الخطوة ٢</code>"
    if lv < 1 or ls < 1 or ex < 1:
        return False, "الأرقام كلها من ١: <code>/exnote 3 2 1 راجع الخطوة ٢</code>"
    note = " ".join(str(text or "").split())[:300]
    if not note:
        return False, "اكتب الملاحظة: <code>/exnote 3 2 1 راجع الخطوة ٢</code>"
    _exec("INSERT OR REPLACE INTO px_ex_notes(user_id, level, lesson, ex_index, note, updated) "
          "VALUES(?,?,?,?,?, CURRENT_TIMESTAMP)", (uid, lv, ls, ex, note))
    title = lesson_title(lv, ls) or ""
    where = "م%d درس %d" % (lv, ls)
    if title:
        where += " (%s)" % clip(title, 30)
    return True, "📝 اتكتبت ملاحظة على تمرين #%d — %s: <i>%s</i>" % (ex, esc(where), esc(note))


def ex_notes_rows(uid, lv=None, limit=40):
    _ensure_ex_notes()
    uid = int(uid)
    if lv:
        try:
            lv = int(lv)
        except (TypeError, ValueError):
            return []
        rows = _all("SELECT level, lesson, ex_index, note, updated FROM px_ex_notes "
                    "WHERE user_id=? AND level=? ORDER BY lesson, ex_index LIMIT ?",
                    (uid, lv, int(limit)))
    else:
        rows = _all("SELECT level, lesson, ex_index, note, updated FROM px_ex_notes "
                    "WHERE user_id=? ORDER BY level, lesson, ex_index LIMIT ?",
                    (uid, int(limit)))
    out = []
    for r in rows:
        lv_i, ls_i = int(r["level"]), int(r["lesson"])
        out.append({"level": lv_i, "lesson": ls_i, "ex": int(r["ex_index"]),
                    "note": str(r["note"] or ""), "d": str(r["updated"] or "")[:10],
                    "title": lesson_title(lv_i, ls_i) or ""})
    return out


def ex_notes_text(uid, lv=None):
    rows = ex_notes_rows(uid, lv)
    head = "✏️ <b>ملاحظاتك على التمارين</b>"
    if lv:
        try:
            head += " — المستوى %d" % int(lv)
        except (TypeError, ValueError):
            pass
    lines = [head, ""]
    if not rows:
        lines.append("مفيش ملاحظات على تمارين لسه.")
        lines.append("")
        lines.append("اكتب واحدة: <code>/exnote 3 2 1 راجع الخطوة ٢</code>")
        return "\n".join(lines)
    lines.append("<b>%d</b> ملاحظة:" % len(rows))
    lines.append("")
    for r in rows[:12]:
        where = "م%d د%d #%d" % (r["level"], r["lesson"], r["ex"])
        if r["title"]:
            where += " %s" % clip(r["title"], 22)
        lines.append("• <i>%s</i> — %s" % (esc(where), esc(clip(r["note"], 70))))
    lines.append("")
    lines.append("امسح واحدة: <code>/exnotedel 3 2 1</code>")
    return "\n".join(lines)


def del_ex_note(uid, lv, ls, ex):
    uid = int(uid)
    _ensure_ex_notes()
    try:
        lv, ls, ex = int(str(lv).strip()), int(str(ls).strip()), int(str(ex).strip())
    except (TypeError, ValueError):
        return False, "اكتب المستوى والدرس والتمرين: <code>/exnotedel 3 2 1</code>"
    row = _one("SELECT note FROM px_ex_notes WHERE user_id=? AND level=? AND lesson=? "
               "AND ex_index=?", (uid, lv, ls, ex))
    if not row:
        return False, "مفيش ملاحظة على تمرين #%d في م%d درس %d." % (ex, lv, ls)
    _exec("DELETE FROM px_ex_notes WHERE user_id=? AND level=? AND lesson=? AND ex_index=?",
          (uid, lv, ls, ex))
    return True, "🗑 اتشالت ملاحظة تمرين #%d — م%d درس %d." % (ex, lv, ls)


async def cmd_exnote(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    args = list(getattr(context, "args", None) or [])
    if len(args) < 4:
        await update.message.reply_text(
            "اكتب المستوى والدرس والتمرين والملاحظة:\n"
            "<code>/exnote 3 2 1 راجع الخطوة ٢</code>", reply_markup=_home_kb())
        return
    ok, msg = set_ex_note(update.effective_user.id, args[0], args[1], args[2], " ".join(args[3:]))
    await update.message.reply_text(msg, reply_markup=_home_kb())


async def cmd_exnotes(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    args = list(getattr(context, "args", None) or [])
    lv = args[0] if args else None
    await update.message.reply_text(ex_notes_text(update.effective_user.id, lv),
                                    reply_markup=_home_kb())


async def cmd_exnotedel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    args = list(getattr(context, "args", None) or [])
    if len(args) < 3:
        await update.message.reply_text(
            "اكتب المستوى والدرس والتمرين: <code>/exnotedel 3 2 1</code>", reply_markup=_home_kb())
        return
    ok, msg = del_ex_note(update.effective_user.id, args[0], args[1], args[2])
    await update.message.reply_text(msg, reply_markup=_home_kb())


# ------------------------------------------------- بحث في ملاحظات التمارين (دورة ١٣٤)
def ex_notes_find(uid, query, limit=12):
    """يدوّر في ملاحظات التمارين (ومعاها عنوان الدرس)."""
    q = " ".join(str(query or "").split()).strip().lower()
    if not q:
        return []
    out = []
    for r in ex_notes_rows(uid, None, 200):
        hay = (r["note"] + " " + (r["title"] or "")).lower()
        if q in hay:
            out.append(r)
        if len(out) >= int(limit):
            break
    return out


def ex_notes_find_text(uid, query):
    q = " ".join(str(query or "").split()).strip()
    if not q:
        return "اكتب كلمة تدوّر بيها: <code>/exnotefind كسر</code>"
    rows = ex_notes_find(uid, q)
    lines = ["🔎 <b>نتايج البحث في ملاحظات التمارين</b>", ""]
    if not rows:
        lines.append("مفيش ملاحظة فيها «%s»." % esc(clip(q, 40)))
        lines.append("")
        lines.append("كل ملاحظاتك: <code>/exnotes</code>")
        return "\n".join(lines)
    lines.append("<b>%d</b> نتيجة لـ «%s»:" % (len(rows), esc(clip(q, 40))))
    lines.append("")
    for r in rows[:8]:
        where = "م%d د%d #%d" % (r["level"], r["lesson"], r["ex"])
        if r["title"]:
            where += " %s" % clip(r["title"], 20)
        lines.append("• <i>%s</i> — %s" % (esc(where), esc(clip(r["note"], 70))))
    return "\n".join(lines)


async def cmd_exnotefind(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    args = list(getattr(context, "args", None) or [])
    await update.message.reply_text(
        ex_notes_find_text(update.effective_user.id, " ".join(args)),
        reply_markup=_home_kb())


# ------------------------------------------------- إقفال تمارين المراجعة (دورة ١٣٥)
def ex_review_done(uid, lv, ls, ex):
    """يشيل علامة «محتاج مراجعة» من تمرين بعد ما راجعته."""
    uid = int(uid)
    try:
        lv, ls, ex = int(str(lv).strip()), int(str(ls).strip()), int(str(ex).strip())
    except (TypeError, ValueError):
        return False, "اكتب المستوى والدرس والتمرين: <code>/exreviewdone 3 2 1</code>"
    row = _one("SELECT mark FROM exercise_marks WHERE user_id=? AND level=? AND lesson=? "
               "AND ex_index=?", (uid, lv, ls, ex))
    if not row or str(row["mark"] or "") != "review":
        return False, "تمرين #%d في م%d درس %d مش معلّم «محتاج مراجعة»." % (ex, lv, ls)
    _exec("DELETE FROM exercise_marks WHERE user_id=? AND level=? AND lesson=? AND ex_index=?",
          (uid, lv, ls, ex))
    left = ex_review_count(uid)
    msg = "✅ خلصت مراجعة تمرين #%d — م%d درس %d." % (ex, lv, ls)
    if left:
        msg += "\nفاضل <b>%d</b> تمرين في القائمة." % left
    else:
        msg += "\nقايمة المراجعة بقت فاضية 🎉"
    return True, msg


def ex_review_clear(uid, lv, confirm=""):
    """يمسح كل علامات «محتاج مراجعة» في مستوى — خطوتين."""
    uid = int(uid)
    try:
        lv = int(str(lv).strip())
    except (TypeError, ValueError):
        return False, "اكتب رقم المستوى: <code>/exreviewclear 3</code>"
    row = _one("SELECT COUNT(*) n FROM exercise_marks WHERE user_id=? AND level=? "
               "AND mark='review'", (uid, lv)) or {}
    n = int(row.get("n") or 0)
    if not n:
        return False, "مفيش تمارين معلّمة في المستوى %d." % lv
    if str(confirm or "").strip().lower() not in ("yes", "نعم", "أيوه", "ايوه"):
        return False, ("⚠️ هتشيل علامة المراجعة من <b>%d</b> تمرين في المستوى %d.\n"
                       "لو متأكد: <code>/exreviewclear %d yes</code>" % (n, lv, lv))
    _exec("DELETE FROM exercise_marks WHERE user_id=? AND level=? AND mark='review'",
          (uid, lv))
    return True, "🧹 اتشالت علامة المراجعة من <b>%d</b> تمرين في المستوى %d." % (n, lv)


async def cmd_exreviewdone(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    args = list(getattr(context, "args", None) or [])
    if len(args) < 3:
        await update.message.reply_text(
            "اكتب المستوى والدرس والتمرين: <code>/exreviewdone 3 2 1</code>",
            reply_markup=_home_kb())
        return
    ok, msg = ex_review_done(update.effective_user.id, args[0], args[1], args[2])
    await update.message.reply_text(msg, reply_markup=_home_kb())


async def cmd_exreviewclear(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    args = list(getattr(context, "args", None) or [])
    if not args:
        await update.message.reply_text(
            "اكتب رقم المستوى: <code>/exreviewclear 3</code>", reply_markup=_home_kb())
        return
    ok, msg = ex_review_clear(update.effective_user.id, args[0],
                              args[1] if len(args) > 1 else "")
    await update.message.reply_text(msg, reply_markup=_home_kb())


# ------------------------------------------------- ملف المشروع ونسخه (دورة ١٣٦)
PROJECT_EXT = {"javascript": "js", "js": "js", "python": "py", "html": "html", "css": "css"}


def project_file(uid, name):
    """(مسار ملف الكود، اسم الملف) أو (None، رسالة الخطأ)."""
    uid = int(uid)
    row = project_find(uid, name)
    if not row:
        return None, "مفيش مشروع بالاسم ده. شوف: <code>/myprojects</code>"
    code = str(row["code"] or "")
    if not code.strip():
        return None, "المشروع «%s» فاضي — اكتب كودك من المحرر الأول." % clip(str(row["name"] or ""), 40)
    lang = str(row["language"] or "javascript").lower()
    ext = PROJECT_EXT.get(lang, "txt")
    safe = "".join(ch for ch in str(row["name"] or "project")
                   if ch.isalnum() or ch in ("-", "_", " ")).strip().replace(" ", "_") or "project"
    path = CERT_DIR / ("project_%d_%s.%s" % (uid, safe[:30], ext))
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(code, encoding="utf-8")
    except Exception:  # noqa: BLE001
        return None, "معرفتش أجهّز الملف، جرّب تاني."
    return str(path), "%s.%s" % (safe[:30], ext)


def project_dup(uid, name, new_name):
    """ينسخ مشروع موجود باسم جديد."""
    uid = int(uid)
    row = project_find(uid, name)
    if not row:
        return False, "مفيش مشروع بالاسم ده. شوف: <code>/myprojects</code>"
    title = " ".join(str(new_name or "").split())[:60]
    if not title:
        return False, "اكتب الاسم الجديد: <code>/projectdup لعبة٣ لعبة٤</code>"
    if project_find(uid, title):
        return False, "فيه مشروع بالاسم «%s» بالفعل." % esc(clip(title, 30))
    try:
        n = int(_scalar("SELECT COUNT(*) FROM projects WHERE user_id=?", (uid,)) or 0)
    except Exception:  # noqa: BLE001
        n = 0
    if n >= 30:
        return False, "وصلت ٣٠ مشروع — امسح واحد قديم الأول: <code>/projectdel اسم</code>"
    try:
        _exec("INSERT INTO projects(user_id,name,language,code) VALUES(?,?,?,?)",
              (uid, title, str(row["language"] or "javascript"), str(row["code"] or "")))
    except Exception:  # noqa: BLE001
        return False, "معرفتش أنسخ المشروع، جرّب تاني."
    note_event(uid, "project_dup", title[:40])
    return True, "📄 اتعمل مشروع «%s» نسخة من «%s» (%d سطر)." % (
        esc(title), esc(clip(str(row["name"] or ""), 30)),
        len(str(row["code"] or "").splitlines()))


async def cmd_projectfile(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    args = list(getattr(context, "args", None) or [])
    if not args:
        await update.message.reply_text(
            "اكتب اسم المشروع: <code>/projectfile لعبة٣</code>", reply_markup=_home_kb())
        return
    path, info = project_file(update.effective_user.id, " ".join(args))
    if not path:
        await update.message.reply_text(info, reply_markup=_home_kb())
        return
    try:
        await update.message.reply_document(
            document=open(path, "rb"), filename=info,
            caption="💾 كود مشروعك جاهز — افتحه على أي محرر.")
        return
    except TelegramError:
        pass
    await update.message.reply_text("مش قادر أبعت الملف دلوقتي — جرّب تاني.",
                                    reply_markup=_home_kb())


async def cmd_projectdup(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    args = list(getattr(context, "args", None) or [])
    if len(args) < 2:
        await update.message.reply_text(
            "اكتب الاسم القديم والجديد: <code>/projectdup لعبة٣ لعبة٤</code>",
            reply_markup=_home_kb())
        return
    ok, msg = project_dup(update.effective_user.id, args[0], " ".join(args[1:]))
    await update.message.reply_text(msg, reply_markup=_home_kb())


# ------------------------------------------------- كود الفصل وملاحظات المحاكاة (دورة ١٣٧)
def class_projects(limit=12):
    """طلاب عندهم مشاريع في المحرر: عدد المشاريع وطول الكود وآخر تحديث."""
    rows = _all("SELECT p.user_id, COUNT(*) n, SUM(LENGTH(p.code)) chars, "
                "MAX(p.updated) last, "
                "COALESCE(NULLIF(r.name,''), 'طالب') AS name "
                "FROM projects p LEFT JOIN registrations r ON r.user_id=p.user_id "
                "GROUP BY p.user_id ORDER BY chars DESC LIMIT ?", (int(limit),))
    out = []
    for r in rows:
        out.append({"uid": int(r["user_id"]), "name": str(r["name"] or "طالب"),
                    "n": int(r["n"] or 0), "chars": int(r["chars"] or 0),
                    "last": str(r["last"] or "")[:10]})
    return out


def class_projects_text(limit=12):
    rows = class_projects(limit)
    total_students = int(_scalar("SELECT COUNT(*) FROM students") or 0)
    lines = ["💻 <b>كود الفصل</b>", ""]
    if not rows:
        return "\n".join(lines + ["مفيش طالب كتب كود في المحرر لسه."])
    with_code = len(rows)
    lines.append("<b>%d</b> طالب من %d عندهم مشاريع." % (with_code, total_students))
    lines.append("")
    for r in rows[:8]:
        lines.append("• <b>%s</b> — %d مشروع · %d حرف · آخر تحديث %s" % (
            esc(r["name"]), r["n"], r["chars"], esc(r["last"] or "—")))
    idle = total_students - with_code
    if idle > 0:
        lines.append("")
        lines.append("<b>%d</b> طالب لسه مفتحوش المحرر — شجّعهم: "
                     "<code>/projectnew لعبة javascript</code>" % idle)
    return "\n".join(lines)


def mock_notes_rows(uid, limit=10):
    """ملاحظاتك على المحاكاة، الأحدث الأول."""
    _ensure_mock_note_col()
    rows = _all("SELECT score, total, started, COALESCE(note,'') AS note FROM px_mock "
                "WHERE user_id=? AND state='done' AND COALESCE(note,'')<>'' "
                "ORDER BY id DESC LIMIT ?", (int(uid), int(limit)))
    return [{"score": int(r["score"] or 0), "total": int(r["total"] or 0),
             "d": str(r["started"] or "")[:10], "note": str(r["note"] or "")}
            for r in rows]


def mock_notes_text(uid):
    rows = mock_notes_rows(uid)
    lines = ["📝 <b>ملاحظاتك على المحاكاة</b>", ""]
    if not rows:
        lines.append("مفيش ملاحظات مسجلة على محاكاة لسه.")
        lines.append("")
        lines.append("بعد أي محاكاة: <code>/mocknote إيه اللي ضيّع الدرجة؟</code>")
        return "\n".join(lines)
    lines.append("<b>%d</b> ملاحظة — أحدثهم الأول:" % len(rows))
    lines.append("")
    for r in rows:
        pct = int(round(100.0 * r["score"] / r["total"])) if r["total"] else 0
        lines.append("• %s — <b>%d%%</b>: <i>%s</i>" % (
            esc(r["d"]), pct, esc(clip(r["note"], 80))))
    lines.append("")
    lines.append("اقرا اللي اتكرر فيهم قبل الامتحان: <code>/examday 3</code>")
    return "\n".join(lines)


async def cmd_classprojects(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    if not is_owner(update.effective_user.id):
        await update.message.reply_text("الأمر ده للمشرف فقط.")
        return
    await update.message.reply_text(class_projects_text(), reply_markup=owner_kb())


async def cmd_mocknotes(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    await update.message.reply_text(mock_notes_text(update.effective_user.id),
                                    reply_markup=_home_kb())


# ------------------------------------------------- مسح سبب غلطة وملف ملاحظات التمارين (دورة ١٣٨)
def clear_mistake_reason(uid, lv, qidx):
    """يشيل السبب المسجل على غلطة (لو اتحط بالغلط)."""
    uid = int(uid)
    try:
        lv, qidx = int(str(lv).strip()), int(str(qidx).strip())
    except (TypeError, ValueError):
        return False, "اكتب المستوى ورقم السؤال: <code>/reasonclear 3 5</code>"
    _ensure_mistake_reason_col()
    row = _one("SELECT reason FROM mistakes WHERE user_id=? AND level=? AND qidx=?",
               (uid, lv, qidx))
    if not row:
        return False, "السؤال ده مش في أخطاءك."
    old = str(row["reason"] or "").strip()
    if not old:
        return False, "م%d س%d مفيهوش سبب مسجل أصلاً." % (lv, qidx)
    _exec("UPDATE mistakes SET reason='' WHERE user_id=? AND level=? AND qidx=?",
          (uid, lv, qidx))
    return True, "🗑 اتشال سبب م%d س%d (كان «%s»)." % (lv, qidx, esc(old))


def ex_notes_file(uid, lv=None):
    """ملف نصي بملاحظات التمارين — (المسار، اسم الملف) أو (None، رسالة)."""
    uid = int(uid)
    rows = ex_notes_rows(uid, lv)
    if not rows:
        return None, ("مفيش ملاحظات على تمارين%s — <code>/exnote</code> يكتب واحدة."
                      % ((" في المستوى %s" % lv) if lv else ""))
    head = "ملاحظات التمارين — المستوى %s" % lv if lv else "ملاحظات التمارين — كل المستويات"
    lines = [head, "=" * len(head), ""]
    last = None
    for r in rows:
        if (r["level"], r["lesson"]) != last:
            last = (r["level"], r["lesson"])
            title = (" — " + r["title"]) if r["title"] else ""
            lines.append("")
            lines.append("م%d درس %d%s" % (r["level"], r["lesson"], title))
        lines.append("  #%d: %s" % (r["ex"], r["note"]))
    body = "\n".join(lines).strip() + "\n"
    name = "ex_notes_%s.txt" % (lv if lv else "all")
    path = CERT_DIR / ("exnotes_%d_%s" % (uid, name))
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(body, encoding="utf-8")
    except Exception:  # noqa: BLE001
        return None, "معرفتش أجهّز الملف، جرّب تاني."
    return str(path), name


async def cmd_reasonclear(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    args = list(getattr(context, "args", None) or [])
    if len(args) < 2:
        await update.message.reply_text(
            "اكتب المستوى ورقم السؤال: <code>/reasonclear 3 5</code>", reply_markup=_home_kb())
        return
    ok, msg = clear_mistake_reason(update.effective_user.id, args[0], args[1])
    await update.message.reply_text(msg, reply_markup=_home_kb())


async def cmd_exnotesfile(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    args = list(getattr(context, "args", None) or [])
    lv = args[0] if args else None
    path, info = ex_notes_file(update.effective_user.id, lv)
    if not path:
        await update.message.reply_text(info, reply_markup=_home_kb())
        return
    try:
        await update.message.reply_document(document=open(path, "rb"), filename=info,
                                           caption="📄 ملاحظاتك على التمارين جاهزة للمراجعة.")
        return
    except TelegramError:
        pass
    await update.message.reply_text("مش قادر أبعت الملف دلوقتي — جرّب تاني.",
                                    reply_markup=_home_kb())


# ------------------------------------------------- حصيلة الأسبوع (دورة ١٣٩)
def my_week(uid, days=7):
    """أرقام آخر ٧ أيام من اللي متسجل فعلًا."""
    uid = int(uid)
    days = max(1, int(days))
    since = (today() - dt.timedelta(days=days - 1)).isoformat()
    ev = {}
    for r in _all("SELECT kind, COUNT(*) n FROM px_events WHERE user_id=? AND ts>=? "
                  "GROUP BY kind", (uid, since)):
        ev[str(r["kind"] or "")] = int(r["n"] or 0)
    active_days = int(_scalar("SELECT COUNT(DISTINCT substr(ts,1,10)) FROM px_events "
                              "WHERE user_id=? AND ts>=?", (uid, since)) or 0)
    daily_done = int(_scalar("SELECT COUNT(*) FROM px_daily WHERE user_id=? AND day>=? "
                             "AND done IS NOT NULL", (uid, since)) or 0)
    mocks = _all("SELECT score, total FROM px_mock WHERE user_id=? AND state='done' "
                 "AND substr(started,1,10)>=?", (uid, since))
    mock_pcts = [int(round(100.0 * int(m["score"] or 0) / int(m["total"] or 1)))
                 for m in mocks if int(m["total"] or 0) > 0]
    cards = int(_scalar("SELECT COUNT(*) FROM px_srs WHERE user_id=? AND last>=?",
                        (uid, since)) or 0)
    certs = int(_scalar("SELECT COUNT(*) FROM px_certs WHERE user_id=? "
                        "AND substr(created,1,10)>=?", (uid, since)) or 0)
    notes = int(_scalar("SELECT COUNT(*) FROM px_lesson_notes WHERE user_id=? "
                        "AND substr(updated,1,10)>=?", (uid, since)) or 0) if _has_lesson_notes() else 0
    return {"days": days, "since": since, "events": ev, "active_days": active_days,
            "daily_done": daily_done, "mocks": len(mock_pcts), "mock_avg":
            int(round(sum(mock_pcts) / len(mock_pcts))) if mock_pcts else 0,
            "mock_best": max(mock_pcts) if mock_pcts else 0, "cards": cards,
            "certs": certs, "notes": notes}


def _has_lesson_notes():
    try:
        _ensure_lesson_notes()
        return True
    except Exception:  # noqa: BLE001
        return False


def my_week_text(uid, days=7):
    d = my_week(uid, days)
    lines = ["📅 <b>حصيلة أسبوعك</b>", ""]
    lines.append("<i>من %s لـ %s</i>" % (d["since"], today().isoformat()))
    lines.append("")
    if not d["active_days"] and not d["mocks"] and not d["cards"] and not d["daily_done"]:
        lines.append("مفيش نشاط مسجل الأسبوع ده.")
        lines.append("")
        lines.append("ابدأ بسهولة: <code>/daily</code> أو <code>/q</code>")
        return "\n".join(lines)
    lines.append("📆 أيام نشاط: <b>%d</b> من %d" % (d["active_days"], d["days"]))
    if d["daily_done"]:
        lines.append("🎯 تحدي اليوم: <b>%d</b> يوم" % d["daily_done"])
    if d["mocks"]:
        line = "⏱ محاكاة: <b>%d</b>" % d["mocks"]
        line += " · متوسط <b>%d%%</b>" % d["mock_avg"]
        if d["mock_best"]:
            line += " · أحسن <b>%d%%</b>" % d["mock_best"]
        lines.append(line)
    if d["cards"]:
        lines.append("🃏 بطاقات راجعتها: <b>%d</b>" % d["cards"])
    if d["notes"]:
        lines.append("📝 ملاحظات دروس كتبتها: <b>%d</b>" % d["notes"])
    if d["certs"]:
        lines.append("🎓 شهادات جديدة: <b>%d</b>" % d["certs"])
    proj = d["events"].get("project_new", 0)
    if proj:
        lines.append("💻 مشاريع جديدة: <b>%d</b>" % proj)
    lines.append("")
    if d["active_days"] >= 5:
        lines.append("استمرارك حلو — خلّي الشغل ثابت كده.")
    elif d["active_days"] >= 2:
        lines.append("لو زوّدت يوم كمان هتحس بالفرق: <code>/daily</code> خفيف.")
    else:
        lines.append("الأسبوع كان خفيف — ابدأ بـ <code>/daily</code> النهارده.")
    lines.append("")
    lines.append("تفاصيل أكتر: <code>/mystats</code> · <code>/journey</code>")
    return "\n".join(lines)


async def cmd_myweek(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    await update.message.reply_text(my_week_text(update.effective_user.id),
                                    reply_markup=_home_kb())


# ------------------------------------------------- ورقة أخطاء المستوى كملف (دورة ١٤٠)
def mistakes_sheet_file(uid, lv):
    """ملف نصي بأخطاء مستوى: السؤال، مرات الغلط، السبب، والملاحظة."""
    uid = int(uid)
    try:
        lvn = int(str(lv).strip())
    except (TypeError, ValueError):
        return None, "اكتب رقم المستوى: <code>/mistakesheetfile 3</code>"
    if lvn < 1 or lvn > C.levels_count():
        return None, "المستوى لازم يكون من ١ لـ %d." % C.levels_count()
    _ensure_mistake_reason_col()
    _ensure_mistake_note_col()
    rows = _all("SELECT qidx, hits, mastered, COALESCE(reason,'') AS reason, "
                "COALESCE(note,'') AS note FROM mistakes WHERE user_id=? AND level=? "
                "ORDER BY mastered, hits DESC, qidx", (uid, lvn))
    if not rows:
        return None, "مفيش أخطاء مسجلة في المستوى %d — تمام 👌" % lvn
    lines = ["ورقة أخطاء المستوى %d" % lvn, "=" * 24, ""]
    open_n = 0
    for r in rows:
        qi = int(r["qidx"] or 0)
        mastered = int(r["mastered"] or 0)
        if not mastered:
            open_n += 1
        text = q_text_any(lvn, qi) or ""
        lines.append("#%d — %s" % (qi + 1, clip(str(text), 160) if text else "(السؤال غير متاح)"))
        lines.append("  غلطتها %d مرة · %s" % (int(r["hits"] or 0),
                                              "اتقفلت ✅" if mastered else "لسه مفتوحة"))
        if str(r["reason"] or "").strip():
            lines.append("  السبب: %s" % str(r["reason"]).strip())
        if str(r["note"] or "").strip():
            lines.append("  ملاحظتك: %s" % str(r["note"]).strip())
        lines.append("")
    lines.insert(2, "مفتوح: %d من %d" % (open_n, len(rows)))
    body = "\n".join(lines).strip() + "\n"
    name = "mistakes_%d.txt" % lvn
    path = CERT_DIR / ("mistakes_%d_%d" % (uid, lvn))
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(body, encoding="utf-8")
    except Exception:  # noqa: BLE001
        return None, "معرفتش أجهّز الملف، جرّب تاني."
    return str(path), name


async def cmd_mistakesheetfile(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    args = list(getattr(context, "args", None) or [])
    if not args:
        await update.message.reply_text(
            "اكتب رقم المستوى: <code>/mistakesheetfile 3</code>", reply_markup=_home_kb())
        return
    path, info = mistakes_sheet_file(update.effective_user.id, args[0])
    if not path:
        await update.message.reply_text(info, reply_markup=_home_kb())
        return
    try:
        await update.message.reply_document(document=open(path, "rb"), filename=info,
                                           caption="📄 ورقة أخطاء المستوى جاهزة للمراجعة.")
        return
    except TelegramError:
        pass
    await update.message.reply_text("مش قادر أبعت الملف دلوقتي — جرّب تاني.",
                                    reply_markup=_home_kb())


# ------------------------------------------------- ملاحظات الدروس كملف (دورة ١٤١)
def lesson_notes_file(uid, lv=None):
    """ملف نصي بملاحظات الدروس (لمستوى أو لكل المستويات)."""
    uid = int(uid)
    want = None
    if lv not in (None, ""):
        try:
            want = int(str(lv).strip())
        except (TypeError, ValueError):
            return None, "اكتب رقم المستوى أو سيبها فاضية: <code>/lessonnotesfile 3</code>"
        if want < 1 or want > C.levels_count():
            return None, "المستوى لازم يكون من ١ لـ %d." % C.levels_count()
    rows = lesson_note_rows(uid, lv=want, limit=200)
    if not rows:
        return None, ("مفيش ملاحظات دروس%s — <code>/lessonnote</code> يكتب واحدة."
                      % ((" في المستوى %d" % want) if want else ""))
    head = ("ملاحظات دروس المستوى %d" % want) if want else "ملاحظات الدروس — كل المستويات"
    lines = [head, "=" * len(head), ""]
    last_lv = None
    for r in rows:
        if r["lv"] != last_lv:
            last_lv = r["lv"]
            if not want:
                lines.append("")
                lines.append("— المستوى %d —" % last_lv)
        title = (" — " + r["title"]) if r.get("title") else ""
        lines.append("درس %d%s" % (r["lesson"], title))
        lines.append("  %s" % str(r["note"]).replace("\n", "\n  "))
        lines.append("")
    body = "\n".join(lines).strip() + "\n"
    name = "lesson_notes_%s.txt" % (want if want else "all")
    path = CERT_DIR / ("lessonnotes_%d_%s" % (uid, want if want else "all"))
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(body, encoding="utf-8")
    except Exception:  # noqa: BLE001
        return None, "معرفتش أجهّز الملف، جرّب تاني."
    return str(path), name


async def cmd_lessonnotesfile(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    args = list(getattr(context, "args", None) or [])
    path, info = lesson_notes_file(update.effective_user.id, args[0] if args else None)
    if not path:
        await update.message.reply_text(info, reply_markup=_home_kb())
        return
    try:
        await update.message.reply_document(document=open(path, "rb"), filename=info,
                                           caption="📄 ملاحظات دروسك جاهزة للمراجعة.")
        return
    except TelegramError:
        pass
    await update.message.reply_text("مش قادر أبعت الملف دلوقتي — جرّب تاني.",
                                    reply_markup=_home_kb())


# ------------------------------------------------- كل المشاريع في ملف (دورة ١٤٢)
def projects_file(uid):
    """ملف واحد فيه كل مشاريعك بأكوادها."""
    uid = int(uid)
    try:
        rows = _all("SELECT name, language, code, updated FROM projects WHERE user_id=? "
                    "ORDER BY updated DESC", (uid,))
    except Exception:  # noqa: BLE001
        rows = []
    if not rows:
        return None, "مفيش مشاريع لسه — <code>/projectnew لعبة javascript</code>"
    lines = ["مشاريع كوريو — %d مشروع" % len(rows), "=" * 26, ""]
    for r in rows:
        name = str(r["name"] or "بدون اسم")
        lang = str(r["language"] or "javascript")
        code = str(r["code"] or "")
        lines.append("### %s (%s) — %d سطر" % (name, lang, len(code.splitlines())))
        lines.append("آخر تحديث: %s" % str(r["updated"] or "")[:10])
        lines.append("")
        lines.append(code.rstrip() or "(فاضي)")
        lines.append("")
        lines.append("-" * 30)
        lines.append("")
    body = "\n".join(lines).strip() + "\n"
    path = CERT_DIR / ("projects_%d.txt" % uid)
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(body, encoding="utf-8")
    except Exception:  # noqa: BLE001
        return None, "معرفتش أجهّز الملف، جرّب تاني."
    return str(path), "my_projects_%d.txt" % len(rows)


async def cmd_projectsfile(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    path, info = projects_file(update.effective_user.id)
    if not path:
        await update.message.reply_text(info, reply_markup=_home_kb())
        return
    try:
        await update.message.reply_document(document=open(path, "rb"), filename=info,
                                           caption="💾 كل مشاريعك في ملف واحد.")
        return
    except TelegramError:
        pass
    await update.message.reply_text("مش قادر أبعت الملف دلوقتي — جرّب تاني.",
                                    reply_markup=_home_kb())


# ------------------------------------------------- بتذاكر امتى (دورة ١٤٣)
def activity_hours(uid, days=14):
    """توزيع نشاطك على فترات اليوم من الأحداث المسجلة."""
    uid = int(uid)
    days = max(1, int(days))
    since = (today() - dt.timedelta(days=days - 1)).isoformat()
    rows = _all("SELECT ts FROM px_events WHERE user_id=? AND ts>=?", (uid, since))
    buckets = {"صبح (٦-١٢)": 0, "ضهر (١٢-٦)": 0, "مغرب (٦-١٠)": 0, "ليل (١٠-٦)": 0}
    total = 0
    late = 0
    for r in rows:
        raw = str(r["ts"] or "")
        try:
            hour = int(raw[11:13])
        except (TypeError, ValueError):
            continue
        total += 1
        if 6 <= hour < 12:
            buckets["صبح (٦-١٢)"] += 1
        elif 12 <= hour < 18:
            buckets["ضهر (١٢-٦)"] += 1
        elif 18 <= hour < 22:
            buckets["مغرب (٦-١٠)"] += 1
        else:
            buckets["ليل (١٠-٦)"] += 1
            if hour >= 23 or hour < 3:
                late += 1
    return {"days": days, "since": since, "total": total, "buckets": buckets,
            "late": late, "late_pct": int(round(100.0 * late / total)) if total else 0}


def latenight_text(uid, days=14):
    d = activity_hours(uid, days)
    lines = ["🕒 <b>بتذاكر امتى؟</b>", ""]
    if not d["total"]:
        lines.append("مفيش نشاط مسجل آخر %d يوم — <code>/daily</code> يبدأ." % d["days"])
        return "\n".join(lines)
    lines.append("<i>من %s — %d حركة</i>" % (d["since"], d["total"]))
    lines.append("")
    for name, n in d["buckets"].items():
        pct = int(round(100.0 * n / d["total"]))
        bar = "█" * max(0, min(10, int(round(pct / 10.0))))
        lines.append("%s: <b>%d%%</b> %s" % (name, pct, bar))
    lines.append("")
    if d["late_pct"] >= 30:
        lines.append("⚠️ <b>%d%%</b> من نشاطك بعد ١١ بالليل — ده بيقلل تركيزك تاني يوم." % d["late_pct"])
        lines.append("جرّب تقدّم جلسة لنص ساعة قبل: <code>/focus</code>")
    elif d["late_pct"] >= 10:
        lines.append("🌙 %d%% من نشاطك بعد ١١ — مش كتير، بس خلي بالك من نومك." % d["late_pct"])
    else:
        lines.append("✅ بتخلص شغلك قبل ١١ غالبًا — عادة كويسة.")
    best = max(d["buckets"].items(), key=lambda kv: kv[1])
    if best[1]:
        lines.append("")
        lines.append("أكتر وقت بتشتغل فيه: <b>%s</b> — حافظ عليه لأسئلة الامتحان."
                     % best[0])
    return "\n".join(lines)


async def cmd_latenight(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    await update.message.reply_text(latenight_text(update.effective_user.id),
                                    reply_markup=_home_kb())


# ------------------------------------------------- ملاحظات الفصل (دورة ١٤٤)
def class_notes(limit=12):
    """لكل طالب: عدد ملاحظات الدروس وملاحظات التمارين."""
    try:
        _ensure_lesson_notes()
        _ensure_ex_notes()
    except Exception:  # noqa: BLE001
        pass
    lesson = {int(r["user_id"]): int(r["n"] or 0) for r in _all(
        "SELECT user_id, COUNT(*) n FROM px_lesson_notes GROUP BY user_id")}
    exn = {int(r["user_id"]): int(r["n"] or 0) for r in _all(
        "SELECT user_id, COUNT(*) n FROM px_ex_notes GROUP BY user_id")}
    out = []
    for s in roster_rows(limit=200):
        uid = int(s["uid"])
        ln, en = lesson.get(uid, 0), exn.get(uid, 0)
        out.append({"uid": uid, "name": str(s["name"] or "طالب"), "lesson": ln, "ex": en,
                    "total": ln + en})
    out.sort(key=lambda r: (-r["total"], r["name"]))
    return out


def class_notes_text():
    rows = class_notes()
    lines = ["📝 <b>ملاحظات الفصل</b>", ""]
    if not rows:
        return "\n".join(lines + ["مفيش طلاب مسجلين لسه."])
    wrote = [r for r in rows if r["total"]]
    lines.append("<b>%d</b> طالب من %d كتبوا ملاحظات." % (len(wrote), len(rows)))
    lines.append("")
    for r in rows[:8]:
        lines.append("• <b>%s</b> — دروس %d · تمارين %d" % (
            esc(r["name"]), r["lesson"], r["ex"]))
    silent = [r for r in rows if not r["total"]]
    if silent:
        lines.append("")
        lines.append("⚠️ <b>%d</b> طالب من غير أي ملاحظة — ذكّرهم: "
                     "<code>/lessonnote 3 2 ملاحظتك</code>" % len(silent))
    return "\n".join(lines)


async def cmd_classnotes(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    if not is_owner(update.effective_user.id):
        await update.message.reply_text("الأمر ده للمشرف فقط.")
        return
    await update.message.reply_text(class_notes_text(), reply_markup=owner_kb())


# ------------------------------------------------- تلميحات البطاقات (دورة ١٤٥)
CARD_HINTS_DDL = """CREATE TABLE IF NOT EXISTS px_card_hints(
    user_id INTEGER NOT NULL, level INTEGER NOT NULL, qidx INTEGER NOT NULL,
    hint TEXT NOT NULL DEFAULT '', updated TEXT DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY(user_id, level, qidx))"""


def _ensure_card_hints():
    try:
        _exec(CARD_HINTS_DDL)
    except Exception:  # noqa: BLE001
        pass


def card_hint(uid, lv, qidx):
    _ensure_card_hints()
    row = _one("SELECT hint FROM px_card_hints WHERE user_id=? AND level=? AND qidx=?",
               (int(uid), int(lv), int(qidx)))
    return str(row["hint"] or "").strip() if row else ""


def set_card_hint(uid, lv, qidx, text):
    """تلميح شخصي على بطاقة — بيظهر مع السؤال وقت المراجعة."""
    uid = int(uid)
    _ensure_card_hints()
    try:
        lv, qi = int(str(lv).strip()), int(str(qidx).strip())
    except (TypeError, ValueError):
        return False, "اكتب المستوى ورقم السؤال والتلميح: <code>/cardhint 3 5 افتكر القاعدة</code>"
    body = " ".join(str(text or "").split())
    if not body:
        return False, "اكتب التلميح: <code>/cardhint 3 5 افتكر القاعدة</code>"
    if body != "-" and not q_of(lv, qi):
        return False, "مفيش سؤال بالرقم ده في المستوى %d." % lv
    if body == "-":
        if not card_hint(uid, lv, qi):
            return False, "مفيش تلميح على م%d س%d أصلاً." % (lv, qi)
        _exec("DELETE FROM px_card_hints WHERE user_id=? AND level=? AND qidx=?",
              (uid, lv, qi))
        return True, "🗑 اتشال تلميح م%d س%d." % (lv, qi)
    _exec("INSERT OR REPLACE INTO px_card_hints(user_id, level, qidx, hint, updated) "
          "VALUES(?,?,?,?, CURRENT_TIMESTAMP)", (uid, lv, qi, body[:200]))
    return True, "🔖 اتسجل تلميحك على م%d س%d: <i>%s</i>" % (lv, qi, esc(clip(body, 90)))


def card_hints_text(uid, limit=12):
    _ensure_card_hints()
    rows = _all("SELECT level, qidx, hint FROM px_card_hints WHERE user_id=? "
                "ORDER BY level, qidx LIMIT ?", (int(uid), int(limit)))
    lines = ["🔖 <b>تلميحاتك على البطاقات</b>", ""]
    if not rows:
        lines.append("مفيش تلميحات لسه.")
        lines.append("")
        lines.append("زوّد واحد: <code>/cardhint 3 5 افتكر القاعدة</code>")
        return "\n".join(lines)
    lines.append("<b>%d</b> تلميح:" % len(rows))
    lines.append("")
    for r in rows:
        q = q_of(int(r["level"]), int(r["qidx"])) or {}
        head = "م%d س%d" % (int(r["level"]), int(r["qidx"]) + 1)
        if q.get("q"):
            head += " — %s" % clip(str(q["q"]), 40)
        lines.append("• %s" % esc(head))
        lines.append("   <i>%s</i>" % esc(clip(str(r["hint"]), 90)))
    lines.append("")
    lines.append("امسح واحد: <code>/cardhint 3 5 -</code>")
    return "\n".join(lines)


async def cmd_cardhint(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    args = list(getattr(context, "args", None) or [])
    if len(args) < 3:
        await update.message.reply_text(
            "اكتب المستوى ورقم السؤال والتلميح:\n<code>/cardhint 3 5 افتكر القاعدة</code>",
            reply_markup=_home_kb())
        return
    ok, msg = set_card_hint(update.effective_user.id, args[0], args[1], " ".join(args[2:]))
    await update.message.reply_text(msg, reply_markup=_home_kb())


async def cmd_cardhints(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    await update.message.reply_text(card_hints_text(update.effective_user.id),
                                    reply_markup=_home_kb())


# ------------------------------------------------- كل ملاحظات المستوى (دورة ١٤٦)
def level_notes_text(uid, lv, limit=8):
    """ملاحظات الدروس والتمارين وأسباب الأخطاء لمستوى في رسالة واحدة."""
    uid = int(uid)
    try:
        lvn = int(str(lv).strip())
    except (TypeError, ValueError):
        return "اكتب رقم المستوى: <code>/levelnotes 3</code>"
    if lvn < 1 or lvn > C.levels_count():
        return "المستوى لازم يكون من ١ لـ %d." % C.levels_count()
    lessons = lesson_note_rows(uid, lv=lvn, limit=limit)
    ex_notes = ex_notes_rows(uid, lvn, limit)
    _ensure_mistake_reason_col()
    _ensure_mistake_note_col()
    marked = _all("SELECT qidx, COALESCE(reason,'') AS reason, COALESCE(note,'') AS note "
                  "FROM mistakes WHERE user_id=? AND level=? "
                  "AND (COALESCE(reason,'')<>'' OR COALESCE(note,'')<>'') "
                  "ORDER BY qidx LIMIT ?", (uid, lvn, int(limit)))
    lines = ["🗂 <b>ملاحظات المستوى %d</b>" % lvn, ""]
    total = len(lessons) + len(ex_notes) + len(marked)
    if not total:
        lines.append("مفيش ملاحظات في المستوى ده لسه.")
        lines.append("")
        lines.append("اكتب: <code>/lessonnote %d 1 ملاحظتك</code>" % lvn)
        return "\n".join(lines)
    if lessons:
        lines.append("📘 <b>ملاحظات دروس (%d)</b>" % len(lessons))
        for r in lessons:
            lines.append("• درس %d %s" % (r["lesson"], ("— " + clip(r["title"], 30)) if r.get("title") else ""))
            lines.append("   <i>%s</i>" % esc(clip(str(r["note"]), 90)))
        lines.append("")
    if ex_notes:
        lines.append("✏️ <b>ملاحظات تمارين (%d)</b>" % len(ex_notes))
        for r in ex_notes:
            lines.append("• د%d #%d: <i>%s</i>" % (r["lesson"], r["ex"], esc(clip(str(r["note"]), 90))))
        lines.append("")
    if marked:
        lines.append("❌ <b>أخطاء عليها ملاحظات (%d)</b>" % len(marked))
        for r in marked:
            part = "• س%d" % (int(r["qidx"]) + 1)
            if str(r["reason"] or "").strip():
                part += " · سبب: %s" % esc(clip(str(r["reason"]), 20))
            if str(r["note"] or "").strip():
                part += " · <i>%s</i>" % esc(clip(str(r["note"]), 70))
            lines.append(part)
        lines.append("")
    lines.append("قبل الامتحان: <code>/examday %d</code> · كل الملفات: <code>/lessonnotesfile %d</code>"
                 % (lvn, lvn))
    return "\n".join(lines)


async def cmd_levelnotes(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    args = list(getattr(context, "args", None) or [])
    if not args:
        await update.message.reply_text(
            "اكتب رقم المستوى: <code>/levelnotes 3</code>", reply_markup=_home_kb())
        return
    await update.message.reply_text(level_notes_text(update.effective_user.id, args[0]),
                                    reply_markup=_home_kb())


# ------------------------------------------------- اسم الشهادة (دورة ١٤٧)
def set_cert_name(uid, name):
    """يعدّل الاسم اللي بيتكتب على الشهادات (اسم التسجيل)."""
    uid = int(uid)
    clean = " ".join(str(name or "").split())
    if len(clean) < 3:
        return False, "اكتب اسمك كامل (٣ حروف على الأقل): <code>/certname أحمد محمد</code>"
    if len(clean) > 40:
        return False, "الاسم طويل أوي — ٤٠ حرف بالكتير."
    reg = db.get_registration(uid)
    if not reg:
        return False, "مفيش تسجيل ليك — <code>/start</code> الأول."
    old = str(reg["name"] or "").strip()
    if old == clean:
        return False, "الاسم على الشهادات هو «%s» بالفعل." % esc(old)
    try:
        _exec("UPDATE registrations SET name=? WHERE user_id=?", (clean, uid))
    except Exception:  # noqa: BLE001
        return False, "معرفتش أحفظ الاسم، جرّب تاني."
    note_event(uid, "cert_name", clean[:30])
    msg = "🪪 الاسم على شهاداتك بقى: <b>%s</b>" % esc(clean)
    if old:
        msg += "\n(كان: %s)" % esc(old)
    msg += "\nشهاداتك: <code>/mycerts</code>"
    return True, msg


async def cmd_certname(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    args = list(getattr(context, "args", None) or [])
    if not args:
        reg = db.get_registration(update.effective_user.id)
        try:
            cur = str(reg["name"] or "").strip() if reg else ""
        except (TypeError, IndexError, KeyError):
            cur = ""
        await update.message.reply_text(
            "الاسم الحالي على الشهادات: <b>%s</b>\nلتغييره: <code>/certname اسمك الكامل</code>"
            % esc(cur or "—"), reply_markup=_home_kb())
        return
    ok, msg = set_cert_name(update.effective_user.id, " ".join(args))
    await update.message.reply_text(msg, reply_markup=_home_kb())


# ------------------------------------------------- أسباب وملاحظات الأخطاء (دورة ١٤٨)
def mistake_notes_rows(uid, lv=None, limit=15):
    """الأخطاء اللي عليها سبب أو ملاحظة، الأكثر غلطًا الأول."""
    uid = int(uid)
    _ensure_mistake_reason_col()
    _ensure_mistake_note_col()
    if lv not in (None, ""):
        try:
            lv = int(str(lv).strip())
        except (TypeError, ValueError):
            return []
        rows = _all("SELECT level, qidx, hits, mastered, COALESCE(reason,'') AS reason, "
                    "COALESCE(note,'') AS note FROM mistakes WHERE user_id=? AND level=? "
                    "ORDER BY hits DESC LIMIT ?", (uid, lv, int(limit)))
    else:
        rows = _all("SELECT level, qidx, hits, mastered, COALESCE(reason,'') AS reason, "
                    "COALESCE(note,'') AS note FROM mistakes WHERE user_id=? "
                    "ORDER BY hits DESC LIMIT ?", (uid, int(limit)))
    out = []
    for r in rows:
        why = str(r["reason"] or "").strip()
        note = str(r["note"] or "").strip()
        if not why and not note:
            continue
        out.append({"level": int(r["level"]), "qidx": int(r["qidx"]),
                    "hits": int(r["hits"] or 0), "reason": why, "note": note,
                    "mastered": int(r["mastered"] or 0)})
    return out


def mistake_notes_text(uid, lv=None):
    rows = mistake_notes_rows(uid, lv)
    head = "🏷 <b>أسبابك وملاحظاتك على الأخطاء</b>"
    if lv not in (None, ""):
        head += " — المستوى %s" % lv
    lines = [head, ""]
    if not rows:
        lines.append("مفيش أسباب أو ملاحظات مسجلة لسه.")
        lines.append("")
        lines.append("اكتب سبب: <code>/mistakereason 3 5 نسيان</code>")
        return "\n".join(lines)
    lines.append("<b>%d</b> سؤال عليهم حاجة:" % len(rows))
    lines.append("")
    for r in rows[:10]:
        q = q_of(r["level"], r["qidx"]) or {}
        part = "• م%d س%d" % (r["level"], r["qidx"] + 1)
        if q.get("q"):
            part += " — %s" % esc(clip(str(q["q"]), 45))
        lines.append(part)
        if r["reason"]:
            lines.append("   🏷 <i>%s</i>" % esc(clip(r["reason"], 20)))
        if r["note"]:
            lines.append("   📝 <i>%s</i>" % esc(clip(r["note"], 70)))
        if r["mastered"]:
            lines.append("   ✅ اتقفلت")
    lines.append("")
    lines.append("شوف الكل: <code>/mistakes</code> · نزّل ورقة: <code>/mistakesheetfile %s</code>"
                 % (lv if lv not in (None, "") else 1))
    return "\n".join(lines)


# ------------------------------------------------- مذاكرة برّه البوت (دورة ١٤٩)
OFFLINE_MAX = 600


def offline_add(uid, lv, minutes, src="", day=None):
    """يسجّل دقايق مذاكرة من الكتاب/الورق على مستوى معيّن."""
    uid = int(uid)
    try:
        lv = int(str(lv).strip())
        minutes = int(str(minutes).strip())
    except (TypeError, ValueError):
        return False, ("اكتب المستوى والدقايق: <code>/offline 3 45</code> "
                       "(٤٥ دقيقة على المستوى ٣)")
    if lv < 1 or lv > 99:
        return False, "رقم المستوى من ١ لـ ٩٩."
    if minutes < 1 or minutes > OFFLINE_MAX:
        return False, "الدقايق من ١ لـ %d." % OFFLINE_MAX
    src = " ".join(str(src or "").split())[:40]
    day = str(day or today())
    _exec("INSERT INTO px_offline(user_id, level, minutes, src, day) VALUES(?,?,?,?,?)",
          (uid, lv, minutes, src, day))
    return True, ("📚 اتسجلت <b>%d</b> دقيقة مذاكرة برّه البوت على المستوى %d."
                  % (minutes, lv))


def offline_rows(uid, days=7):
    """سجلات المذاكرة برّه البوت في آخر كام يوم، الأحدث الأول."""
    uid = int(uid)
    days = max(1, int(days))
    start = (today() - dt.timedelta(days=days - 1)).isoformat()
    return _all("SELECT level, minutes, src, day FROM px_offline "
                "WHERE user_id=? AND day>=? ORDER BY day DESC, id DESC",
                (uid, start))


def offline_stats(uid, days=7):
    rows = offline_rows(uid, days)
    total = 0
    by_level, by_day = {}, {}
    for r in rows:
        m = int(r["minutes"] or 0)
        total += m
        by_level[int(r["level"])] = by_level.get(int(r["level"]), 0) + m
        by_day[str(r["day"])] = by_day.get(str(r["day"]), 0) + m
    return {"days": max(1, int(days)), "total": total, "count": len(rows),
            "by_level": by_level, "by_day": by_day}


def offline_goal(uid):
    """هدف دقايق المذاكرة برّه البوت في الأسبوع."""
    raw = meta_get("offline_goal_%d" % int(uid), "0")
    try:
        return max(0, int(str(raw).strip()))
    except (TypeError, ValueError):
        return 0


def set_offline_goal(uid, minutes):
    """يحدد هدف أسبوعي بالدقايق (٠ يلغي الهدف)."""
    try:
        minutes = int(str(minutes).strip())
    except (TypeError, ValueError):
        return False, "اكتب عدد الدقايق: <code>/offlinegoal 300</code>"
    if minutes < 0 or minutes > 5000:
        return False, "الهدف من ٠ لـ ٥٠٠٠ دقيقة."
    meta_set("offline_goal_%d" % int(uid), str(minutes))
    if not minutes:
        return True, "اتلغى هدف المذاكرة برّه البوت."
    return True, "🎯 هدفك بقى <b>%s</b> في الأسبوع برّه البوت." % _mins_hm(minutes)


def offline_del_last(uid):
    """يمسح آخر تسجيل مذاكرة برّه البوت (لو اتسجل بالغلط)."""
    uid = int(uid)
    row = _one("SELECT id, level, minutes, day FROM px_offline WHERE user_id=? "
               "ORDER BY id DESC LIMIT 1", (uid,))
    if not row:
        return False, "مفيش تسجيلات تمسحها."
    _exec("DELETE FROM px_offline WHERE id=?", (int(row["id"]),))
    return True, ("🗑 اتشال آخر تسجيل: <b>%d</b> دقيقة على المستوى %d (%s)."
                  % (int(row["minutes"] or 0), int(row["level"] or 0), str(row["day"])))


def offline_goal_line(uid, days=7):
    """سطر تقدم الهدف الأسبوعي، أو فاضي لو مفيش هدف."""
    goal = offline_goal(uid)
    if not goal:
        return ""
    done = offline_stats(uid, days)["total"]
    pct = int(round(100.0 * done / max(1, goal)))
    filled = min(10, int(round(pct / 10.0)))
    bar = "█" * filled + "░" * (10 - filled)
    if done >= goal:
        return "🎯 هدف الأسبوع: %s — <b>%d%%</b> ✅" % (bar, pct)
    return "🎯 هدف الأسبوع: %s <b>%d%%</b> (%d من %d دقيقة)" % (bar, pct, done, goal)


def _mins_hm(m):
    """٩٠ → «ساعة و٣٠ دقيقة»."""
    m = int(m)
    if m < 60:
        return "%d دقيقة" % m
    h, rest = m // 60, m % 60
    if not rest:
        return "%d ساعة" % h
    return "%d ساعة و%d دقيقة" % (h, rest)


def offline_stats_text(uid, days=7):
    uid = int(uid)
    try:
        days = int(str(days).strip())
    except (TypeError, ValueError):
        days = 7
    days = max(1, min(90, days))
    s = offline_stats(uid, days)
    lines = ["📚 <b>مذاكرة برّه البوت — آخر %d يوم</b>" % s["days"], ""]
    if not s["count"]:
        lines.append("مسجلتش أي مذاكرة برّه البوت في الفترة دي.")
        lines.append("")
        lines.append("سجّل: <code>/offline 3 45</code> — ٤٥ دقيقة على المستوى ٣")
        return "\n".join(lines)
    lines.append("الإجمالي: <b>%s</b> في <b>%d</b> جلسة."
                 % (_mins_hm(s["total"]), s["count"]))
    lines.append("متوسط اليوم: <b>%d</b> دقيقة." % round(s["total"] / float(s["days"])))
    lines.append("")
    lines.append("<b>لكل مستوى:</b>")
    for lv, m in sorted(s["by_level"].items(), key=lambda kv: -kv[1])[:6]:
        share = int(round(100.0 * m / max(1, s["total"])))
        lines.append("  • المستوى %d — %s (%d%%)" % (lv, _mins_hm(m), share))
    best_day = max(s["by_day"].items(), key=lambda kv: kv[1])
    lines.append("")
    lines.append("أحسن يوم: <b>%s</b> بـ%s." % (best_day[0], _mins_hm(best_day[1])))
    busy = len(s["by_day"])
    if busy < s["days"]:
        lines.append("أيام مفيهاش مذاكرة برّه: <b>%d</b> من %d."
                     % (s["days"] - busy, s["days"]))
    gl = offline_goal_line(uid)
    if gl:
        lines.append("")
        lines.append(gl)
    lines.append("")
    lines.append("<i>سجّل يوميًا عشان تشوف وقتك الحقيقي: <code>/offline 3 45</code></i>")
    return "\n".join(lines)


async def cmd_offline(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    uid = update.effective_user.id
    args = list(getattr(context, "args", None) or [])
    if len(args) < 2:
        await update.message.reply_text(offline_stats_text(uid), reply_markup=_home_kb())
        return
    ok, msg = offline_add(uid, args[0], args[1], " ".join(args[2:]))
    if ok:
        msg += "\n\n" + offline_stats_text(uid)
    await update.message.reply_text(msg, reply_markup=_home_kb())


def time_balance(uid, days=7):
    """وقتك جوه البوت (جلسات التركيز) مقابل برّه البوت (الكتاب/الورق)."""
    uid = int(uid)
    try:
        days = int(str(days).strip())
    except (TypeError, ValueError):
        days = 7
    days = max(1, min(90, days))
    start = (today() - dt.timedelta(days=days - 1)).isoformat()
    row = _one("SELECT COALESCE(SUM(minutes),0) m, COUNT(*) c FROM px_focus "
               "WHERE user_id=? AND state='done' AND substr(started,1,10)>=?",
               (uid, start)) or {}
    off = offline_stats(uid, days)
    return {"days": days, "inside": int(row.get("m") or 0),
            "inside_n": int(row.get("c") or 0),
            "outside": off["total"], "outside_n": off["count"]}


def time_balance_text(uid, days=7):
    b = time_balance(uid, days)
    total = b["inside"] + b["outside"]
    lines = ["⚖️ <b>ميزان وقتك — آخر %d يوم</b>" % b["days"], ""]
    if not total:
        lines.append("مسجلتش وقت مذاكرة في الفترة دي — لا جوه ولا برّه.")
        lines.append("")
        lines.append("جوه: <code>/focus</code> · برّه: <code>/offline 3 45</code>")
        return "\n".join(lines)
    pin = int(round(100.0 * b["inside"] / total))
    pout = 100 - pin
    filled = min(10, int(round(pin / 10.0)))
    lines.append("جوه البوت: <b>%s</b> (%d جلسة)" % (_mins_hm(b["inside"]), b["inside_n"]))
    lines.append("برّه البوت: <b>%s</b> (%d جلسة)" % (_mins_hm(b["outside"]), b["outside_n"]))
    lines.append("")
    lines.append("%s %d%% جوه · %d%% برّه" % ("█" * filled + "░" * (10 - filled), pin, pout))
    lines.append("")
    if b["outside"] >= b["inside"] * 2 and b["outside"]:
        lines.append("📚 أكتر وقتك برّه البوت — تمام، بس سجّل جلسة تركيز جوه كمان "
                     "عشان تاخد نقاط وبطاقات مراجعة.")
    elif b["inside"] >= b["outside"] * 2 and b["inside"]:
        lines.append("📱 أكتر وقتك جوه البوت — جرّب مذاكرة من الكتاب وسجّلها "
                     "<code>/offline 3 45</code> عشان الميزان يبقى حقيقي.")
    else:
        lines.append("👌 ميزانك متوازن — نص وقتك جوه ونصه برّه.")
    return "\n".join(lines)


def offline_add_many(uid, blob, day=None):
    """يسجّل كذا جلسة مرة واحدة: «3:45, 4:30» — مستوى:دقايق."""
    uid = int(uid)
    parts = [p.strip() for p in str(blob or "").replace("،", ",").split(",") if p.strip()]
    if not parts:
        return False, ("اكتب المستوى والدقايق: <code>/offlineadd 3:45, 4:30</code>")
    ok_n, total, errors = 0, 0, []
    for part in parts:
        sep = ":" if ":" in part else (" " if " " in part else None)
        if not sep:
            errors.append(part)
            continue
        lv, _s, mins = part.partition(sep)
        ok, _msg = offline_add(uid, lv.strip(), mins.strip(), "", day=day)
        if ok:
            ok_n += 1
            try:
                total += int(str(mins).strip())
            except (TypeError, ValueError):
                pass
        else:
            errors.append(part)
    if not ok_n:
        return False, "مفيش جلسة اتسجلت — الشكل: <code>/offlineadd 3:45, 4:30</code>"
    msg = "📚 اتسجلت <b>%d</b> جلسة بإجمالي <b>%s</b>." % (ok_n, _mins_hm(total))
    if errors:
        msg += "\n⚠️ اللي مش فاهمه: %s" % esc(", ".join(errors[:3]))
    return True, msg


def offline_topics(uid, days=30, limit=8):
    """أكتر اللي بتذاكره برّه البوت (من الملاحظة اللي بتكتبها مع الجلسة)."""
    uid = int(uid)
    rows = offline_rows(uid, days)
    buckets = {}
    for r in rows:
        src = " ".join(str(r["src"] or "").split())
        if not src:
            continue
        key = src.lower()
        b = buckets.setdefault(key, {"src": src, "minutes": 0, "n": 0})
        b["minutes"] += int(r["minutes"] or 0)
        b["n"] += 1
    out = sorted(buckets.values(), key=lambda b: -b["minutes"])
    return out[:int(limit)]


def offline_topics_text(uid, days=30):
    try:
        days = max(1, min(365, int(str(days).strip())))
    except (TypeError, ValueError):
        days = 30
    rows = offline_topics(uid, days)
    lines = ["🏷 <b>بتذاكر إيه برّه البوت — آخر %d يوم</b>" % days, ""]
    if not rows:
        lines.append("مسجلتش ملاحظات مع جلساتك، أو مفيش جلسات في الفترة دي.")
        lines.append("")
        lines.append("سجّل ومعاك الملاحظة: <code>/offline 3 45 الفقه الميراث</code>")
        return "\n".join(lines)
    total = sum(r["minutes"] for r in rows)
    for i, r in enumerate(rows, 1):
        share = int(round(100.0 * r["minutes"] / max(1, total)))
        lines.append("%d. <b>%s</b> — %s (%d جلسة · %d%%)" % (
            i, esc(clip(r["src"], 40)), _mins_hm(r["minutes"]), r["n"], share))
    lines.append("")
    lines.append("<i>كل جلسة جديدة: /offlineadd 3:45, 4:30</i>")
    return "\n".join(lines)


def offline_sheet_file(uid, days=30):
    """ملف نصي بسجل المذاكرة برّه البوت."""
    uid = int(uid)
    try:
        days = int(str(days).strip())
    except (TypeError, ValueError):
        days = 30
    days = max(1, min(365, days))
    rows = offline_rows(uid, days)
    if not rows:
        return None, "مفيش تسجيلات مذاكرة برّه البوت في آخر %d يوم." % days
    s = offline_stats(uid, days)
    lines = ["سجل المذاكرة برّه البوت — آخر %d يوم" % days, "=" * 30,
             "الإجمالي: %d دقيقة في %d جلسة" % (s["total"], s["count"]), ""]
    for r in rows:
        src = str(r["src"] or "").strip()
        lines.append("%s · مستوى %d · %d دقيقة%s" % (
            str(r["day"]), int(r["level"] or 0), int(r["minutes"] or 0),
            (" · " + src) if src else ""))
    lines.append("")
    for lv, m in sorted(s["by_level"].items(), key=lambda kv: -kv[1]):
        lines.append("المستوى %d: %d دقيقة" % (lv, m))
    body = "\n".join(lines).strip() + "\n"
    path = CERT_DIR / ("offline_%d" % uid)
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(body, encoding="utf-8")
    except Exception:  # noqa: BLE001
        return None, "معرفتش أجهّز الملف، جرّب تاني."
    return str(path), "offline_log.txt"


def class_offline_rows(days=7, limit=10):
    """ترتيب الفصل في المذاكرة برّه البوت."""
    days = max(1, min(90, int(days)))
    start = (today() - dt.timedelta(days=days - 1)).isoformat()
    rows = _all("SELECT r.user_id, r.name, COALESCE(SUM(o.minutes),0) m, "
                "COUNT(o.id) c FROM registrations r LEFT JOIN px_offline o "
                "ON o.user_id=r.user_id AND o.day>=? "
                "GROUP BY r.user_id ORDER BY m DESC, r.name ASC", (start,))
    out = [{"uid": int(r["user_id"]), "name": str(r["name"] or "طالب"),
            "minutes": int(r["m"] or 0), "sessions": int(r["c"] or 0)} for r in rows]
    return out[:int(limit)]


def class_offline_stats(days=7):
    rows = class_offline_rows(days, limit=1000)
    logged = [r for r in rows if r["minutes"] > 0]
    total = sum(r["minutes"] for r in rows)
    return {"days": max(1, int(days)), "students": len(rows), "logged": len(logged),
            "total": total,
            "avg": int(round(total / float(len(logged)))) if logged else 0}


def class_offline_text(days=7):
    s = class_offline_stats(days)
    lines = ["📚 <b>مذاكرة الفصل برّه البوت — آخر %d يوم</b>" % s["days"], ""]
    if not s["students"]:
        lines.append("مفيش طلاب مسجلين لسه.")
        return "\n".join(lines)
    if not s["logged"]:
        lines.append("مفيش طالب سجّل مذاكرة برّه البوت في الفترة دي.")
        lines.append("")
        lines.append("<i>الطلاب يسجلوا: <code>/offline 3 45</code></i>")
        return "\n".join(lines)
    lines.append("سجّلوا: <b>%d</b> من <b>%d</b> طالب · الإجمالي <b>%s</b>"
                 % (s["logged"], s["students"], _mins_hm(s["total"])))
    lines.append("متوسط الطالب اللي بيسجل: <b>%d</b> دقيقة" % s["avg"])
    lines.append("")
    lines.append("<b>أعلى ٥:</b>")
    for i, r in enumerate(class_offline_rows(days, limit=5), 1):
        if r["minutes"] <= 0:
            break
        lines.append("  %d. %s — %s (%d جلسة)"
                     % (i, esc(r["name"]), _mins_hm(r["minutes"]), r["sessions"]))
    rest = s["students"] - s["logged"]
    if rest:
        lines.append("")
        lines.append("⚠️ <b>%d</b> طالب ما سجّلوش ولا دقيقة برّه البوت." % rest)
    return "\n".join(lines)


async def cmd_classoffline(update: Update, context: ContextTypes.DEFAULT_TYPE):
    u = update.effective_user
    if not is_owner(u.id):
        await update.message.reply_text("الأمر ده للمشرف فقط.")
        return
    if not await _cmd_guard(update, context):
        return
    args = list(getattr(context, "args", None) or [])
    await update.message.reply_text(class_offline_text(args[0] if args else 7),
                                    reply_markup=_home_kb())


# ------------------------------------------------- هدف التركيز اليومي (دورة ١٥٣)
def focus_goal(uid):
    """هدف دقايق التركيز في اليوم."""
    raw = meta_get("focus_goal_%d" % int(uid), "0")
    try:
        return max(0, int(str(raw).strip()))
    except (TypeError, ValueError):
        return 0


def set_focus_goal(uid, minutes):
    try:
        minutes = int(str(minutes).strip())
    except (TypeError, ValueError):
        return False, "اكتب عدد الدقايق: <code>/focusgoal 60</code>"
    if minutes < 0 or minutes > 600:
        return False, "الهدف من ٠ لـ ٦٠٠ دقيقة في اليوم."
    meta_set("focus_goal_%d" % int(uid), str(minutes))
    if not minutes:
        return True, "اتلغى هدف التركيز اليومي."
    return True, "🎯 هدف تركيزك اليومي بقى <b>%d</b> دقيقة." % minutes


def focus_goal_line(uid):
    """سطر تقدم هدف التركيز، أو فاضي لو مفيش هدف."""
    goal = focus_goal(uid)
    if not goal:
        return ""
    done = focus_stats(uid)["today"]
    pct = int(round(100.0 * done / max(1, goal)))
    filled = min(10, int(round(pct / 10.0)))
    bar = "█" * filled + "░" * (10 - filled)
    if done >= goal:
        return "🎯 هدف التركيز: %s <b>%d%%</b> ✅" % (bar, pct)
    return "🎯 هدف التركيز: %s <b>%d%%</b> (%d من %d دقيقة)" % (bar, pct, done, goal)


def focus_goal_text(uid):
    goal = focus_goal(uid)
    s = focus_stats(uid)
    lines = ["🎯 <b>هدف التركيز اليومي</b>", ""]
    if not goal:
        lines.append("مفيش هدف لسه.")
        lines.append("")
        lines.append("حدده: <code>/focusgoal 60</code> — ساعة تركيز في اليوم.")
        lines.append("النهارده عملت <b>%d</b> دقيقة لحد دلوقتي." % s["today"])
        return "\n".join(lines)
    line = focus_goal_line(uid)
    lines.append(line)
    lines.append("")
    lines.append("النهارده: <b>%d</b> دقيقة في %d جلسة." % (s["today"], s["sessions_today"]))
    left = goal - s["today"]
    if left > 0:
        lines.append("فاضل <b>%d</b> دقيقة — جلسة واحدة تقدر تخلصها." % left)
        lines.append("<i>ابدأ جلسة: /focus</i>")
    else:
        lines.append("خلصت هدفك النهارده — كمان جلسة تبقى فوق الهدف 💪")
    lines.append("")
    lines.append("<i>الأسبوع: %d دقيقة · غيّر الهدف: /focusgoal 90</i>" % s["week"])
    return "\n".join(lines)


# ------------------------------------------------- ورقة امتحان من أضعف مستوياتك (دورة ١٥٣)
def exam_paper_rows(uid, per_level=4, max_levels=5):
    """أسئلة ورقة امتحان من أضعف مستويات الطالب."""
    uid = int(uid)
    weak = exam_weak_levels(uid, limit=max_levels)
    if not weak:
        lv = max(1, reached_level(uid))
        weak = [{"lv": lv, "acc": None, "misses": 0}]
    out = []
    for w in weak[:max_levels]:
        lv = int(w["lv"])
        try:
            quiz = C.level(lv).get("quiz") or []
        except Exception:  # noqa: BLE001
            continue
        picked = 0
        for i, q in enumerate(quiz):
            if picked >= per_level:
                break
            if q.get("t") != "mcq" or not q.get("options"):
                continue
            out.append({"lv": lv, "qidx": i, "q": str(q.get("q") or ""),
                        "options": list(q.get("options") or []),
                        "answer": int(q.get("answer") or 0),
                        "acc": w.get("acc")})
            picked += 1
    return out


def exam_paper_file(uid, per_level=4):
    """ملف ورقة امتحان: أسئلة من أضعف مستوياتك + مفتاح الإجابة."""
    uid = int(uid)
    rows = exam_paper_rows(uid, per_level=per_level)
    if not rows:
        return None, "مفيش أسئلة كفاية في المحتوى عشان أجهّز ورقة."
    lines = ["ورقة امتحان — من أضعف مستوياتك", "=" * 30,
             "عدد الأسئلة: %d" % len(rows), ""]
    lv_now = None
    n = 0
    key = []
    for r in rows:
        if r["lv"] != lv_now:
            lv_now = r["lv"]
            acc = r["acc"]
            head = "المستوى %d" % lv_now
            if acc is not None:
                head += " (دقتك %d%%)" % int(round(100 * acc))
            lines.append("")
            lines.append("— %s —" % head)
        n += 1
        lines.append("%d) %s" % (n, r["q"]))
        for j, opt in enumerate(r["options"]):
            lines.append("   %s) %s" % ("ABCDEFG"[j] if j < 7 else str(j + 1), opt))
        key.append("%d) %s" % (n, "ABCDEFG"[r["answer"]] if r["answer"] < 7 else r["answer"] + 1))
        lines.append("")
    lines.append("")
    lines.append("مفتاح الإجابة")
    lines.append("-" * 14)
    lines.extend(key)
    body = "\n".join(lines).strip() + "\n"
    path = CERT_DIR / ("exampaper_%d" % uid)
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(body, encoding="utf-8")
    except Exception:  # noqa: BLE001
        return None, "معرفتش أجهّز الملف، جرّب تاني."
    return str(path), "exam_paper.txt"


# ------------------------------------------------- نومك (دورة ١٥٤)
SLEEP_TARGET = 8.0


def sleep_add(uid, hours, day=None):
    """يسجّل ساعات نوم ليلة معيّنة (الافتراضي: ليلة النهارده)."""
    uid = int(uid)
    try:
        h = float(str(hours).strip().replace("،", ".").replace(",", "."))
    except (TypeError, ValueError):
        return False, "اكتب عدد الساعات: <code>/sleep 7.5</code>"
    if h < 0 or h > 24:
        return False, "الساعات من ٠ لـ ٢٤."
    day = str(day or today())
    _exec("INSERT INTO px_sleep(user_id, day, hours) VALUES(?,?,?) "
          "ON CONFLICT(user_id, day) DO UPDATE SET hours=excluded.hours",
          (uid, day, round(h, 1)))
    msg = "😴 اتسجل نوم %g ساعة." % round(h, 1)
    if h < 6:
        msg += "\nده قليل — النوم أقل من ٦ ساعات بيقلل تركيزك في المراجعة."
    elif h < (sleep_goal(uid) or SLEEP_TARGET):
        msg += "\nتمام، بس هدفك %g ساعات." % (sleep_goal(uid) or SLEEP_TARGET)
    else:
        msg += "\nممتاز — ده اللي مخك محتاجه."
    return True, msg


def sleep_goal(uid):
    """هدف ساعات النوم في الليلة (الافتراضي ٨)."""
    raw = meta_get("sleep_goal_%d" % int(uid), "")
    if raw in ("", None):
        return SLEEP_TARGET
    try:
        return max(0.0, float(str(raw).strip()))
    except (TypeError, ValueError):
        return SLEEP_TARGET


def set_sleep_goal(uid, hours):
    try:
        h = float(str(hours).strip().replace("،", ".").replace(",", "."))
    except (TypeError, ValueError):
        return False, "اكتب عدد الساعات: <code>/sleepgoal 7.5</code>"
    if h < 0 or h > 14:
        return False, "الهدف من ٠ لـ ١٤ ساعة."
    meta_set("sleep_goal_%d" % int(uid), str(round(h, 1)))
    if not h:
        return True, "اتلغى هدف النوم (هستخدم ٨ ساعات كمرجع)."
    return True, "😴 هدف نومك بقى <b>%g</b> ساعة في الليلة." % round(h, 1)


def sleep_goal_line(uid):
    """سطر مقارنة نومك بهدفك، أو فاضي لو مفيش تسجيل."""
    s = sleep_trend(uid, 7)
    if not s["logged"]:
        return ""
    goal = sleep_goal(uid) or SLEEP_TARGET
    diff = s["avg"] - goal
    if abs(diff) < 0.3:
        return "😴 متوسط نومك %g ساعة — عند هدفك (%g) ✅" % (s["avg"], goal)
    if diff < 0:
        return "😴 متوسط نومك %g ساعة — أقل من هدفك (%g) بـ %g ساعة" % (
            s["avg"], goal, round(abs(diff), 1))
    return "😴 متوسط نومك %g ساعة — فوق هدفك (%g) بـ %g ساعة" % (
        s["avg"], goal, round(diff, 1))


def sleep_rows(uid, days=7):
    """ساعات النوم لكل يوم في آخر كام يوم — {يوم: ساعات}."""
    uid = int(uid)
    days = max(1, min(90, int(days)))
    start = (today() - dt.timedelta(days=days - 1)).isoformat()
    rows = _all("SELECT day, hours FROM px_sleep WHERE user_id=? AND day>=?",
                (uid, start))
    return {str(r["day"]): float(r["hours"] or 0) for r in rows}


def sleep_trend(uid, days=7):
    uid = int(uid)
    days = max(1, min(90, int(days)))
    rows = sleep_rows(uid, days)
    base = today()
    out = []
    for i in range(days):
        d = (base - dt.timedelta(days=days - 1 - i)).isoformat()
        out.append({"day": d, "hours": rows.get(d)})
    logged = [r["hours"] for r in out if r["hours"] is not None]
    return {"days": days, "rows": out, "logged": len(logged),
            "avg": round(sum(logged) / len(logged), 1) if logged else 0.0,
            "short": len([h for h in logged if h < 6])}


def sleep_trend_text(uid, days=7):
    s = sleep_trend(uid, days)
    lines = ["😴 <b>نومك — آخر %d يوم</b>" % s["days"], ""]
    if not s["logged"]:
        lines.append("مسجلتش نومك لسه.")
        lines.append("")
        lines.append("سجّل: <code>/sleep 7.5</code> — ساعات نومك امبارح بالليل.")
        return "\n".join(lines)
    for r in s["rows"]:
        d = r["day"][5:]
        if r["hours"] is None:
            lines.append("%s · — " % d)
            continue
        mark = "⚠️" if r["hours"] < 6 else ("✅" if r["hours"] >= SLEEP_TARGET else "🙂")
        lines.append("%s · %g ساعة %s" % (d, r["hours"], mark))
    lines.append("")
    lines.append("المتوسط: <b>%g</b> ساعة · سجلت <b>%d</b> من %d ليلة."
                 % (s["avg"], s["logged"], s["days"]))
    gl = sleep_goal_line(uid)
    if gl:
        lines.append(gl)
    if s["short"]:
        lines.append("⚠️ ليالي أقل من ٦ ساعات: <b>%d</b> — دي اللي بتضيّع تركيزك." % s["short"])
    else:
        lines.append("مفيش ليالي قليلة — نومك منتظم 👌")
    ex = exam_date(uid)
    if ex:
        left = days_left(uid)
        if 0 <= left <= 7:
            lines.append("")
            lines.append("📅 فاضل <b>%d</b> يوم للامتحان — نام ٧-٨ ساعات، "
                         "السهر مش هيزوّد مذاكرة." % left)
    return "\n".join(lines)


async def cmd_sleep(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    uid = update.effective_user.id
    args = list(getattr(context, "args", None) or [])
    if not args:
        await update.message.reply_text(sleep_trend_text(uid), reply_markup=_home_kb())
        return
    ok, msg = sleep_add(uid, args[0])
    if ok:
        msg += "\n\n" + sleep_trend_text(uid)
    await update.message.reply_text(msg, reply_markup=_home_kb())


# ------------------------------------------------- ورقة مراجعة البطاقات (دورة ١٥٦)
def review_sheet_file(uid, limit=30):
    """ملف بطاقاتك المستحقة النهارده: الأسئلة الأول ومفتاح الإجابة في الآخر."""
    uid = int(uid)
    try:
        limit = max(1, min(60, int(str(limit).strip())))
    except (TypeError, ValueError):
        limit = 30
    rows = srs_due(uid)[:limit]
    if not rows:
        return None, "مفيش بطاقات مستحقة النهارده — ارجع بكرة أو ضيف من أخطائك: /srsadd"
    lines = ["ورقة مراجعة البطاقات — %s" % today().isoformat(), "=" * 32,
             "بطاقات مستحقة: %d" % len(rows), ""]
    key = []
    for i, r in enumerate(rows, 1):
        lv, qi = int(r["level"]), int(r["qidx"])
        q = q_of(lv, qi) or {}
        lines.append("%d) [م%d س%d] %s" % (i, lv, qi + 1,
                                          str(q.get("q") or "(السؤال غير متاح)")))
        for j, opt in enumerate(q.get("options") or []):
            lines.append("   %s) %s" % ("ABCDEFG"[j] if j < 7 else str(j + 1), opt))
        ans = int(q.get("answer") or 0)
        letter = "ABCDEFG"[ans] if ans < 7 else str(ans + 1)
        key.append("%d) %s" % (i, letter))
        lines.append("")
    lines.append("")
    lines.append("مفتاح الإجابة")
    lines.append("-" * 14)
    lines.extend(key)
    body = "\n".join(lines).strip() + "\n"
    path = CERT_DIR / ("reviewsheet_%d" % uid)
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(body, encoding="utf-8")
    except Exception:  # noqa: BLE001
        return None, "معرفتش أجهّز الملف، جرّب تاني."
    return str(path), "review_sheet.txt"


def cards_offline_done(uid, n, grade=1):
    """راجعت كام بطاقة برّه البوت: قدّم موعدها من غير نقاط."""
    uid = int(uid)
    try:
        n = int(str(n).strip())
    except (TypeError, ValueError):
        return False, "اكتب عدد البطاقات اللي راجعتها: <code>/cardsoffline 5</code>"
    if n < 1 or n > 60:
        return False, "العدد من ١ لـ ٦٠."
    due = srs_due(uid)
    if not due:
        return False, "مفيش بطاقات مستحقة النهارده — تمام 👌"
    picked = due[:n]
    for row in picked:
        lv, qi = int(row["level"]), int(row["qidx"])
        ease = float(row["ease"] or 2.5)
        interval = int(row["interval_days"] or 0)
        reps = int(row["reps"] or 0)
        interval = 1 if reps == 0 else max(1, int(round(interval * ease)))
        interval = min(interval, 120)
        _exec("UPDATE px_srs SET interval_days=?, reps=reps+1, due=?, last=? "
              "WHERE user_id=? AND level=? AND qidx=?",
              (interval, (today() + dt.timedelta(days=interval)).isoformat(),
               today().isoformat(), uid, lv, qi))
    note_event(uid, "srs_offline", str(len(picked)))
    left = srs_count(uid)
    msg = ("📚 اتقدّمت <b>%d</b> بطاقة من اللي راجعتها برّه البوت." % len(picked))
    if left:
        msg += "\nفاضل <b>%d</b> بطاقة مستحقة النهارده." % left
    else:
        msg += "\nخلصت كل البطاقات المستحقة النهارده ✅"
    return True, msg


# ------------------------------------------------- سؤال تأمل (دورة ١٦٦)
REFLECT_PROMPTS = [
    "إيه أكتر حاجة ضيّعت وقتك الأسبوع ده؟",
    "إيه أحسن حاجة عملتها في مذاكرتك الأسبوع ده؟",
    "أنهي مادة حاسس إنك بتتأخر فيها؟ وإيه أول خطوة؟",
    "إمتى كنت مركز أكتر؟ إيه اللي كان مختلف؟",
    "إيه اللي كنت متوقع تخلصه ولسه ما خلصتوش؟ وليه؟",
    "إيه العادة اللي عايز تبدأها الأسبوع الجاي؟",
    "أنهي سؤال أو فكرة لسه مش واضحة؟",
    "إيه اللي هتعمله مختلف الأسبوع الجاي؟",
]


def reflect_prompt(week=None):
    """سؤال تأمل ثابت لكل أسبوع."""
    wk = str(week or week_key())
    try:
        y, wn = wk.split("-W")
        idx = (int(y) * 53 + int(wn)) % len(REFLECT_PROMPTS)
    except (TypeError, ValueError):
        idx = 0
    return REFLECT_PROMPTS[idx]


def reflect_prompt_text(uid):
    uid = int(uid)
    cur = week_key()
    done = _one("SELECT body FROM px_reflect WHERE user_id=? AND week=?", (uid, cur))
    lines = ["📝 <b>سؤال تأمل الأسبوع</b>", "", "«%s»" % reflect_prompt(), ""]
    if done:
        lines.append("✅ سجلت تأملك للأسبوع ده.")
        lines.append("<i>تشوفه: /reflections · تعدّله: /reflect نص جديد</i>")
    else:
        lines.append("جاوب في سطرين: <code>/reflect جوابك هنا</code>")
        lines.append("<i>التأمل بيخليك تشوف اللي بيتحسن.</i>")
    return "\n".join(lines)


# ------------------------------------------------- خطة النوم (دورة ١٦٦)
def wake_time(uid):
    """وقت الصحيان (HH:MM) أو فاضي."""
    raw = str(meta_get("wake_%d" % int(uid), "") or "").strip()
    return raw


def set_wake_time(uid, value):
    raw = str(value or "").strip()
    if not raw:
        return False, "اكتب وقت صحيانك: <code>/sleepplan 06:30</code>"
    parts = raw.replace("٫", ":").split(":")
    try:
        h, m = int(parts[0]), int(parts[1]) if len(parts) > 1 else 0
    except (TypeError, ValueError):
        return False, "اكتب الوقت كده: <code>/sleepplan 06:30</code>"
    if h < 0 or h > 23 or m < 0 or m > 59:
        return False, "الوقت مش صح — مثال: <code>/sleepplan 06:30</code>"
    meta_set("wake_%d" % int(uid), "%02d:%02d" % (h, m))
    return True, "⏰ وقت صحيانك بقى <b>%02d:%02d</b>." % (h, m)


def sleep_plan(uid):
    """وقت النوم المقترح حسب الصحيان والهدف."""
    wake = wake_time(uid)
    goal = sleep_goal(uid) or SLEEP_TARGET
    if not wake:
        return {"wake": "", "goal": goal, "bed": ""}
    try:
        h, m = [int(x) for x in wake.split(":")]
    except (TypeError, ValueError):
        return {"wake": "", "goal": goal, "bed": ""}
    total = h * 60 + m - int(round(goal * 60)) - 15  # ١٥ دقيقة قبل النوم
    total = total % (24 * 60)
    return {"wake": wake, "goal": goal,
            "bed": "%02d:%02d" % (total // 60, total % 60)}


def sleep_plan_text(uid):
    p = sleep_plan(uid)
    lines = ["🛏 <b>خطة نومك</b>", ""]
    if not p["wake"]:
        lines.append("حدد وقت صحيانك الأول: <code>/sleepplan 06:30</code>")
        lines.append("")
        lines.append("هدف نومك الحالي: <b>%g</b> ساعة (غيّره: /sleepgoal 7.5)" % p["goal"])
        return "\n".join(lines)
    lines.append("بتصحى <b>%s</b> · هدفك <b>%g</b> ساعة." % (p["wake"], p["goal"]))
    lines.append("")
    lines.append("🛏 نام الساعة <b>%s</b> عشان تصحى مرتاح." % p["bed"])
    lines.append("(حسبت ١٥ دقيقة قبل النوم + هدفك)")
    s = sleep_trend(uid, 7)
    if s["logged"]:
        lines.append("")
        lines.append("متوسط نومك آخر أسبوع: <b>%g</b> ساعة (%d ليلة)." % (s["avg"], s["logged"]))
        if s["avg"] < p["goal"] - 0.3:
            lines.append("⚠️ إنت أقل من هدفك — ابدأ من الليلة.")
    lines.append("")
    lines.append("<i>سجّل نومك: /sleep 7.5 · نومك يوم بيوم: /sleeptrend</i>")
    return "\n".join(lines)


# ------------------------------------------------- نوم الفصل (دورة ١٦٥)
def class_sleep_rows(days=7):
    """لكل طالب: متوسط نومه وعدد الليالي المسجلة."""
    days = max(1, min(90, int(days)))
    start = (today() - dt.timedelta(days=days - 1)).isoformat()
    rows = _all("SELECT r.user_id, r.name, COALESCE(AVG(s.hours),0) avg_h, "
                "COUNT(s.day) n FROM registrations r LEFT JOIN px_sleep s "
                "ON s.user_id=r.user_id AND s.day>=? "
                "GROUP BY r.user_id ORDER BY n DESC, avg_h ASC", (start,))
    return [{"uid": int(r["user_id"]), "name": str(r["name"] or "طالب"),
             "avg": round(float(r["avg_h"] or 0), 1), "n": int(r["n"] or 0)} for r in rows]


def class_sleep_text(days=7):
    days = max(1, min(90, int(days)))
    rows = class_sleep_rows(days)
    lines = ["🌙 <b>نوم الفصل — آخر %d يوم</b>" % days, ""]
    if not rows:
        lines.append("مفيش طلاب مسجلين لسه.")
        return "\n".join(lines)
    logged = [r for r in rows if r["n"]]
    if not logged:
        lines.append("مفيش طالب سجّل نومه في الفترة دي.")
        lines.append("")
        lines.append("<i>الطلاب يسجلوا: <code>/sleep 7.5</code></i>")
        return "\n".join(lines)
    short = [r for r in logged if r["avg"] < 6]
    lines.append("سجلوا: <b>%d</b> من <b>%d</b> طالب." % (len(logged), len(rows)))
    lines.append("متوسط الفصل: <b>%g</b> ساعة." % round(
        sum(r["avg"] for r in logged) / float(len(logged)), 1))
    lines.append("")
    lines.append("<b>أقل نوم:</b>")
    for r in sorted(logged, key=lambda x: x["avg"])[:5]:
        lines.append("  • %s — %g ساعة (%d ليلة)" % (esc(r["name"]), r["avg"], r["n"]))
    if short:
        lines.append("")
        lines.append("⚠️ <b>%d</b> طالب متوسط نومهم أقل من ٦ ساعات." % len(short))
    no_log = [r for r in rows if not r["n"]]
    if no_log:
        lines.append("🕳 <b>%d</b> طالب ما سجلوش نوم خالص." % len(no_log))
    return "\n".join(lines)


# ------------------------------------------------- سلسلة المذاكرة برّه البوت (دورة ١٦٥)
def offline_streak(uid):
    """أيام ورا بعض سجلت فيها مذاكرة برّه البوت."""
    uid = int(uid)
    rows = offline_rows(uid, 90)
    days = {str(r["day"]) for r in rows}
    if not days:
        return {"cur": 0, "best": 0, "last": ""}
    base = today()
    cur = 0
    d = base
    # لو النهارده لسه ما اتسجلش، نعد من إمبارح
    if d.isoformat() not in days:
        d = base - dt.timedelta(days=1)
    while d.isoformat() in days:
        cur += 1
        d = d - dt.timedelta(days=1)
    best = 0
    run = 0
    prev = None
    for day in sorted(days):
        try:
            x = dt.date.fromisoformat(day)
        except ValueError:
            continue
        if prev is not None and (x - prev).days == 1:
            run += 1
        else:
            run = 1
        best = max(best, run)
        prev = x
    return {"cur": cur, "best": max(best, cur),
            "last": max(days) if days else ""}


def offline_streak_text(uid):
    s = offline_streak(uid)
    lines = ["🔥 <b>سلسلة المذاكرة برّه البوت</b>", ""]
    if not s["cur"] and not s["best"]:
        lines.append("لسه ما سجلتش مذاكرة برّه البوت.")
        lines.append("")
        lines.append("سجّل: <code>/offline 3 45</code>")
        return "\n".join(lines)
    lines.append("سلسلتك دلوقتي: <b>%d</b> يوم." % s["cur"])
    lines.append("أطول سلسلة: <b>%d</b> يوم." % s["best"])
    if s["last"]:
        lines.append("آخر يوم سجلت فيه: <b>%s</b>." % s["last"])
    lines.append("")
    if s["cur"]:
        lines.append("كمّل النهارده عشان السلسلة متكسرش: <code>/offline 3 30</code>")
    else:
        lines.append("السلسلة اتكسرت — ابدأ من جديد بجلسة صغيرة.")
    return "\n".join(lines)


# ------------------------------------------------- بداية الأسبوع (دورة ١٦٤)
def week_start_text(uid):
    """حصيلة آخر ٧ أيام + اقتراح أهداف الأسبوع الجديد."""
    uid = int(uid)
    s = week_stats(uid)
    acc = int(round(100 * s["correct"] / s["answers"])) if s["answers"] else 0
    due = srs_count(uid)
    off = offline_stats(uid, 7)
    sl = sleep_trend(uid, 7)
    lines = ["🚀 <b>بداية أسبوع جديد</b>", "", "<b>حصيلة آخر ٧ أيام:</b>"]
    lines.append("• دروس جديدة: <b>%d</b> · إجابات: <b>%d</b> (دقة %d%%)"
                 % (s["lessons"], s["answers"], acc))
    lines.append("• تحدي اليوم: <b>%d/7</b> · محاكاة: <b>%d</b>" % (s["daily_days"], s["exams"]))
    lines.append("• بطاقات مستحقة دلوقتي: <b>%d</b>" % due)
    if off["total"]:
        lines.append("• مذاكرة برّه البوت: <b>%s</b>" % _mins_hm(off["total"]))
    if sl["logged"]:
        lines.append("• متوسط نومك: <b>%g</b> ساعة" % sl["avg"])
    lines.append("")
    lines.append("<b>اقتراح الأسبوع:</b>")
    tips = []
    if s["lessons"] < 3:
        tips.append("دروس: <code>/weekgoal %d</code> — هدف خفيف تقدر توصله."
                    % max(3, int(week_goal(uid) or 3)))
    if due > 20:
        tips.append("بطاقات: <code>/cardgoal 10</code> — %d بطاقة مستحقة كتير." % due)
    elif due:
        tips.append("بطاقات: <code>/cardgoal %d</code> — خلّص المستحق." % min(20, due))
    if not off["total"]:
        tips.append("مذاكرة برّه: <code>/offlinegoal 180</code> — سجّل الكتاب والورق.")
    if acc and acc < 60:
        tips.append("دقتك %d%% — ابدأ ببطاقات المراجعة قبل الأسئلة الجديدة." % acc)
    if s["daily_days"] < 4:
        tips.append("حافظ على السلسلة: <code>/daily</code> بياخد دقيقتين.")
    if not tips:
        tips.append("كمّل بنفس الانتظام — زوّد محاكاة واحدة: <code>/mock</code>")
    for tip in tips[:4]:
        lines.append("• %s" % tip)
    lines.append("")
    lines.append("<i>خطة الأسبوع: /weekplan · تأملك: /reflect</i>")
    return "\n".join(lines)


# ------------------------------------------------- تأملات الفصل (دورة ١٦٤)
def class_reflect_rows(week=None):
    """طلاب كتبوا تأمل الأسبوع ده ولا لأ."""
    wk = str(week or week_key())
    rows = _all("SELECT r.user_id, r.name, "
                "(SELECT COUNT(*) FROM px_reflect f WHERE f.user_id=r.user_id AND f.week=?) n "
                "FROM registrations r ORDER BY n DESC, r.name ASC", (wk,))
    return [{"uid": int(r["user_id"]), "name": str(r["name"] or "طالب"),
             "done": int(r["n"] or 0) > 0} for r in rows]


def class_reflect_text():
    rows = class_reflect_rows()
    lines = ["📓 <b>تأملات الفصل — %s</b>" % week_key(), ""]
    if not rows:
        lines.append("مفيش طلاب مسجلين لسه.")
        return "\n".join(lines)
    done = [r for r in rows if r["done"]]
    missing = [r for r in rows if not r["done"]]
    pct = int(round(100.0 * len(done) / len(rows)))
    lines.append("كتبوا تأملهم: <b>%d</b> من <b>%d</b> (%d%%)" % (len(done), len(rows), pct))
    if done:
        lines.append("")
        lines.append("<b>كتبوا:</b> %s" % "، ".join(esc(r["name"]) for r in done[:8]))
    if missing:
        lines.append("")
        lines.append("<b>لسه ما كتبوش (%d):</b> %s"
                     % (len(missing), "، ".join(esc(r["name"]) for r in missing[:8])))
        lines.append("")
        lines.append("<i>ذكّرهم: <code>/reflect إيه اللي كان صعب الأسبوع ده؟</code></i>")
    return "\n".join(lines)


# ------------------------------------------------- بحث شامل (دورة ١٦٣)
def search_all(uid, word):
    """بحث واحد في الدروس والملاحظات والأخطاء والتمارين."""
    uid = int(uid)
    q = " ".join(str(word or "").split())
    out = {"word": q, "lessons": [], "notes": [], "mistakes": [], "exercises": []}
    if not q:
        return out
    try:
        out["lessons"] = search_content(q)[:5]
    except Exception:  # noqa: BLE001
        out["lessons"] = []
    try:
        out["notes"] = find_notes(uid, q, limit=5)
    except Exception:  # noqa: BLE001
        out["notes"] = []
    try:
        out["mistakes"] = miss_find_rows(uid, q, limit=5)
    except Exception:  # noqa: BLE001
        out["mistakes"] = []
    try:
        out["exercises"] = ex_find_rows(uid, q, limit=5)
    except Exception:  # noqa: BLE001
        out["exercises"] = []
    return out


def search_all_text(uid, word):
    r = search_all(uid, word)
    q = r["word"]
    lines = ["🔎 <b>بحث في كل حاجة</b>", ""]
    if not q:
        lines.append("اكتب كلمة: <code>/searchall while</code>")
        return "\n".join(lines)
    total = len(r["lessons"]) + len(r["notes"]) + len(r["mistakes"]) + len(r["exercises"])
    if not total:
        lines.append("مفيش نتايج لـ «%s» في حاجة." % esc(q))
        lines.append("")
        lines.append("جرّب كلمة أقصر: <code>/searchall array</code>")
        return "\n".join(lines)
    lines.append("لقيت <b>%d</b> نتيجة لـ «%s»:" % (total, esc(q)))
    if r["lessons"]:
        lines.append("")
        lines.append("<b>📖 دروس (%d):</b>" % len(r["lessons"]))
        for lv, ls, title in r["lessons"]:
            lines.append("  • م%d درس %d — %s" % (lv, ls, esc(clip(title, 40))))
    if r["notes"]:
        lines.append("")
        lines.append("<b>📝 ملاحظات (%d):</b>" % len(r["notes"]))
        for n in r["notes"]:
            lines.append("  • %s (%s) — %s" % (esc(str(n.get("ref") or "")),
                                               str(n.get("kind") or ""),
                                               esc(clip(str(n.get("text") or ""), 60))))
    if r["mistakes"]:
        lines.append("")
        lines.append("<b>❌ أخطاء (%d):</b>" % len(r["mistakes"]))
        for m in r["mistakes"]:
            lines.append("  • م%d — %s" % (m["lv"], esc(clip(m["text"], 60))))
    if r["exercises"]:
        lines.append("")
        lines.append("<b>💻 تمارين (%d):</b>" % len(r["exercises"]))
        for e in r["exercises"]:
            label = e.get("title") or e.get("text") or ""
            lines.append("  • م%s — %s" % (e.get("lv"), esc(clip(str(label), 55))))
    lines.append("")
    lines.append("<i>بحث في الدروس لوحده: /search</i>")
    return "\n".join(lines)


# ------------------------------------------------- هدف البطاقات اليومي (دورة ١٦٢)
def cards_done_today(uid):
    """كام بطاقة راجعتها النهارده (جوه أو برّه البوت)."""
    uid = int(uid)
    row = _one("SELECT COUNT(*) n FROM px_srs WHERE user_id=? AND last=?",
               (uid, today().isoformat())) or {}
    return int(row.get("n") or 0)


def card_goal(uid):
    raw = meta_get("card_goal_%d" % int(uid), "0")
    try:
        return max(0, int(str(raw).strip()))
    except (TypeError, ValueError):
        return 0


def set_card_goal(uid, n):
    try:
        n = int(str(n).strip())
    except (TypeError, ValueError):
        return False, "اكتب عدد البطاقات: <code>/cardgoal 10</code>"
    if n < 0 or n > 200:
        return False, "الهدف من ٠ لـ ٢٠٠ بطاقة في اليوم."
    meta_set("card_goal_%d" % int(uid), str(n))
    if not n:
        return True, "اتلغى هدف البطاقات اليومي."
    return True, "🎯 هدفك بقى <b>%d</b> بطاقة في اليوم." % n


def card_goal_line(uid):
    goal = card_goal(uid)
    if not goal:
        return ""
    done = cards_done_today(uid)
    pct = int(round(100.0 * done / max(1, goal)))
    filled = min(10, int(round(pct / 10.0)))
    bar = "█" * filled + "░" * (10 - filled)
    if done >= goal:
        return "🎯 بطاقات النهارده: %s <b>%d%%</b> ✅" % (bar, pct)
    return "🎯 بطاقات النهارده: %s <b>%d%%</b> (%d من %d)" % (bar, pct, done, goal)


def card_goal_text(uid):
    uid = int(uid)
    goal = card_goal(uid)
    done = cards_done_today(uid)
    due = srs_count(uid)
    lines = ["🃏 <b>هدف البطاقات اليومي</b>", ""]
    if not goal:
        lines.append("مفيش هدف لسه.")
        lines.append("")
        lines.append("حدده: <code>/cardgoal 10</code> — ١٠ بطاقات في اليوم.")
        lines.append("مستحق النهارده: <b>%d</b> بطاقة." % due)
        return "\n".join(lines)
    lines.append(card_goal_line(uid))
    lines.append("")
    lines.append("راجعت النهارده: <b>%d</b> · فاضل مستحق: <b>%d</b>" % (done, due))
    left = goal - done
    if left > 0:
        lines.append("فاضل <b>%d</b> بطاقة على الهدف." % left)
        lines.append("<i>راجع: /cards · أو نزّل ورقة: /reviewsheet</i>")
    else:
        lines.append("خلصت هدفك النهارده ✅")
    return "\n".join(lines)


# ------------------------------------------------- بطاقات الفصل المتأخرة (دورة ١٦٢)
def class_cards_rows(limit=100):
    """لكل طالب: عدد البطاقات المستحقة عليه."""
    rows = _all("SELECT r.user_id, r.name, "
                "(SELECT COUNT(*) FROM px_srs s WHERE s.user_id=r.user_id AND s.due<=?) n "
                "FROM registrations r ORDER BY n DESC, r.name ASC",
                (today().isoformat(),))
    return [{"uid": int(r["user_id"]), "name": str(r["name"] or "طالب"),
             "due": int(r["n"] or 0)} for r in rows][:int(limit)]


def class_cards_stats():
    rows = class_cards_rows(1000)
    behind = [r for r in rows if r["due"] >= 10]
    return {"students": len(rows), "behind": len(behind),
            "total_due": sum(r["due"] for r in rows),
            "top": rows[:5]}


def class_cards_text():
    s = class_cards_stats()
    lines = ["🃏 <b>بطاقات الفصل المتأخرة</b>", ""]
    if not s["students"]:
        lines.append("مفيش طلاب مسجلين لسه.")
        return "\n".join(lines)
    if not s["total_due"]:
        lines.append("مفيش بطاقات مستحقة على حد — الفصل متظبط 👌")
        return "\n".join(lines)
    lines.append("إجمالي المستحق: <b>%d</b> بطاقة · طلاب عليهم ١٠ أو أكتر: <b>%d</b>"
                 % (s["total_due"], s["behind"]))
    lines.append("")
    lines.append("<b>أعلى ٥:</b>")
    for i, r in enumerate(s["top"], 1):
        if not r["due"]:
            break
        lines.append("  %d. %s — <b>%d</b> بطاقة" % (i, esc(r["name"]), r["due"]))
    if s["behind"]:
        lines.append("")
        lines.append("⚠️ <b>%d</b> طالب وراهم ١٠ بطاقات أو أكتر — ذكّرهم بالمراجعة."
                     % s["behind"])
    return "\n".join(lines)


# ------------------------------------------------- تأملك الأسبوعي (دورة ١٦٠)
def set_reflection(uid, text, week=None):
    """يحفظ تأمل الأسبوع (واحد لكل أسبوع)."""
    uid = int(uid)
    body = " ".join(str(text or "").split())[:600]
    if len(body) < 8:
        return False, ("اكتب سطرين على الأقل: <code>/reflect إيه اللي كان صعب؟ "
                       "وإيه اللي اتعلمته؟</code>")
    wk = str(week or week_key())
    old_row = _one("SELECT body FROM px_reflect WHERE user_id=? AND week=?", (uid, wk))
    _exec("INSERT INTO px_reflect(user_id, week, body, ts) VALUES(?,?,?,?) "
          "ON CONFLICT(user_id, week) DO UPDATE SET body=excluded.body, ts=excluded.ts",
          (uid, wk, body, now().strftime("%Y-%m-%d %H:%M:%S")))
    if old_row:
        return True, "📓 اتحدّث تأمل الأسبوع ده."
    return True, "📓 سجلت تأمل الأسبوع ده."


def reflection_rows(uid, limit=8):
    uid = int(uid)
    return _all("SELECT week, body, ts FROM px_reflect WHERE user_id=? "
                "ORDER BY week DESC LIMIT ?", (uid, int(limit)))


def reflections_text(uid, limit=6):
    uid = int(uid)
    rows = reflection_rows(uid, limit)
    lines = ["📓 <b>تأملاتك الأسبوعية</b>", ""]
    cur = week_key()
    have = {str(r["week"]) for r in rows}
    if cur in have:
        lines.append("✅ سجلت تأمل الأسبوع ده.")
    else:
        lines.append("✍️ لسه ما كتبتش تأمل الأسبوع ده.")
        lines.append("<code>/reflect إيه اللي كان صعب؟ وإيه اللي اتعلمته؟</code>")
    if not rows:
        lines.append("")
        lines.append("💡 التأمل بيوريك اللي بيتحسن وانت مش واخد بالك.")
        return "\n".join(lines)
    lines.append("")
    for r in rows:
        wk = str(r["week"])
        m = {}
        try:
            _y, _wn = wk.split("-W")
            _mon = dt.date.fromisocalendar(int(_y), int(_wn), 1)
            m = _one("SELECT COUNT(*) n, COALESCE(SUM(correct),0) ok FROM attempts "
                     "WHERE user_id=? AND date(created)>=? AND date(created)<?",
                     (uid, _mon.isoformat(),
                      (_mon + dt.timedelta(days=7)).isoformat())) or {}
        except (TypeError, ValueError):
            m = {}
        n = int(m.get("n") or 0)
        acc = int(round(100.0 * int(m.get("ok") or 0) / n)) if n else 0
        tail = (" · %d إجابة (%d%%)" % (n, acc)) if n else " · مفيش إجابات مسجلة"
        lines.append("<b>%s</b>%s" % (wk, tail))
        lines.append(esc(clip(str(r["body"]), 220)))
        lines.append("")
    if len(rows) >= 2:
        lines.append("💡 قارن تأملك ده باللي فات — هتلاقي حاجات اتغيرت.")
    return "\n".join(lines).strip()


def reflect_streak(uid):
    """عدد الأسابيع ورا بعض اللي سجلت فيها تأمل."""
    uid = int(uid)
    weeks = {str(r["week"]) for r in reflection_rows(uid, 60)}
    if not weeks:
        return {"cur": 0, "best": 0}
    base = today()
    cur = 0
    d = base
    while week_key(d) in weeks:
        cur += 1
        d = d - dt.timedelta(days=7)
    # لو الأسبوع الحالي لسه ما اتسجلش، نعد من الأسبوع اللي فات
    if cur == 0:
        d = base - dt.timedelta(days=7)
        while week_key(d) in weeks:
            cur += 1
            d = d - dt.timedelta(days=7)
    best = 0
    run = 0
    prev = None
    for w in sorted(weeks):
        y, wn = w.split("-W")
        try:
            monday = dt.date.fromisocalendar(int(y), int(wn), 1)
        except (TypeError, ValueError):
            continue
        if prev is not None and (monday - prev).days == 7:
            run += 1
        else:
            run = 1
        best = max(best, run)
        prev = monday
    return {"cur": cur, "best": max(best, cur)}


def reflect_streak_text(uid):
    s = reflect_streak(uid)
    lines = ["🔥 <b>سلسلة تأملك الأسبوعي</b>", ""]
    if not s["cur"] and not s["best"]:
        lines.append("لسه ما سجلتش تأمل ولا مرة.")
        lines.append("")
        lines.append("ابدأ: <code>/reflect إيه اللي كان صعب الأسبوع ده؟</code>")
        return "\n".join(lines)
    lines.append("سلسلتك دلوقتي: <b>%d</b> أسبوع." % s["cur"])
    lines.append("أطول سلسلة: <b>%d</b> أسبوع." % s["best"])
    lines.append("")
    if week_key() in {str(r["week"]) for r in reflection_rows(uid, 60)}:
        lines.append("✅ الأسبوع ده متسجل — كمّل.")
    else:
        lines.append("⏳ فاضل تأمل الأسبوع ده عشان السلسلة تكمل.")
    return "\n".join(lines)


# ------------------------------------------------- تقرير الأهل الشهري (دورة ١٥٩)
def month_stats(uid, days=30):
    """حصيلة آخر كام يوم من الأحداث الحقيقية."""
    uid = int(uid)
    days = max(7, min(90, int(days)))
    since = (today() - dt.timedelta(days=days - 1)).isoformat()
    row = _one("SELECT COUNT(*) n, COALESCE(SUM(correct),0) ok FROM attempts "
               "WHERE user_id=? AND date(created)>=?", (uid, since)) or {}
    answers = int(row.get("n") or 0)
    correct = int(row.get("ok") or 0)
    focus = _one("SELECT COALESCE(SUM(minutes),0) m, COUNT(*) n FROM px_focus "
                 "WHERE user_id=? AND state='done' AND substr(started,1,10)>=?",
                 (uid, since)) or {}
    lessons = _one("SELECT COUNT(*) n FROM lesson_progress WHERE user_id=? "
                   "AND date(seen_at)>=?", (uid, since)) or {}
    active = _scalar("SELECT COUNT(DISTINCT date(created)) FROM attempts "
                     "WHERE user_id=? AND date(created)>=?", (uid, since))
    return {"days": days, "answers": answers, "correct": correct,
            "acc": int(round(100.0 * correct / answers)) if answers else 0,
            "focus": int(focus.get("m") or 0), "sessions": int(focus.get("n") or 0),
            "lessons": int(lessons.get("n") or 0),
            "active_days": int(active or 0)}


def parent_month_text(uid) -> str:
    """تقرير شهري جاهز لولي الأمر."""
    uid = int(uid)
    st = dict(db.get_student(uid) or {})
    reg = dict(db.get_registration(uid) or {})
    name = reg.get("name") or st.get("full_name") or "الطالب"
    m = month_stats(uid, 30)
    off = offline_stats(uid, 30)
    sl = sleep_trend(uid, 30)
    lines = ["👨‍👩‍👦 <b>تقرير ولي الأمر — آخر ٣٠ يوم</b>", "",
             "الطالب: <b>%s</b>" % esc(name),
             "المستوى الحالي: <b>%d</b> · الرتبة: <b>%s</b>" % (
                 reached_level(uid), rank_of(db.xp_of(uid))[0]),
             "",
             "• إجابات: <b>%d</b> · دقة: <b>%d%%</b>" % (m["answers"], m["acc"]),
             "• دروس جديدة: <b>%d</b>" % m["lessons"],
             "• دقايق تركيز: <b>%d</b> في %d جلسة" % (m["focus"], m["sessions"]),
             "• أيام نشاط: <b>%d</b> من ٣٠" % m["active_days"]]
    if off["total"]:
        lines.append("• مذاكرة برّه البوت: <b>%s</b>" % _mins_hm(off["total"]))
    if sl["logged"]:
        lines.append("• متوسط النوم: <b>%g</b> ساعة" % sl["avg"])
    lines.append("• السلسلة الحالية: <b>%d</b> يوم" % int(st.get("streak") or 0))
    ex = [e for e in level_exams(uid) if e["days"] >= 0]
    if ex:
        lines.append("• أقرب امتحان: م%d بعد <b>%d</b> يوم" % (ex[0]["lv"], ex[0]["days"]))
    lines.append("")
    if not m["answers"]:
        lines.append("💡 الخطة: يبدأ بحل ٥ أسئلة في اليوم — البداية أهم من الكمية.")
    elif m["active_days"] < 10:
        lines.append("💡 الخطة: %d يوم نشاط من ٣٠ — الانتظام أهم حاجة الشهر الجاي."
                     % m["active_days"])
    elif m["acc"] < 60:
        lines.append("💡 الخطة: يراجع بطاقاته قبل الأسئلة الجديدة — دقته هتطلع.")
    else:
        lines.append("💡 الخطة: يكمل بنفس الانتظام، ويزوّد امتحان محاكاة كل أسبوع.")
    lines.append("")
    lines.append("<i>التقرير ده معمول أوتوماتيك من نشاطه في بوت QUREO.</i>")
    return "\n".join(lines)


async def cmd_remindpreview(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    at = reminder_at(update.effective_user.id)
    head = "👀 <b>ده شكل تذكيرك اليومي</b>"
    if at and at != "off":
        head += " (بيوصلك %s)" % at
    elif at == "off":
        head += " (التذكير مقفول — شغّله: <code>/remindme 19:30</code>)"
    await update.message.reply_text(
        head + "\n\n" + daily_reminder_text(update.effective_user.id),
        reply_markup=_home_kb())


async def cmd_reflectprompt(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    await update.message.reply_text(reflect_prompt_text(update.effective_user.id),
                                    reply_markup=_home_kb())


async def cmd_sleepplan(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    uid = update.effective_user.id
    args = list(getattr(context, "args", None) or [])
    if not args:
        await update.message.reply_text(sleep_plan_text(uid), reply_markup=_home_kb())
        return
    ok, msg = set_wake_time(uid, args[0])
    if ok:
        msg += "\n\n" + sleep_plan_text(uid)
    await update.message.reply_text(msg, reply_markup=_home_kb())


async def cmd_classsleep(update: Update, context: ContextTypes.DEFAULT_TYPE):
    u = update.effective_user
    if not is_owner(u.id):
        await update.message.reply_text("الأمر ده للمشرف فقط.")
        return
    if not await _cmd_guard(update, context):
        return
    args = list(getattr(context, "args", None) or [])
    await update.message.reply_text(class_sleep_text(args[0] if args else 7),
                                    reply_markup=_home_kb())


async def cmd_offlinestreak(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    await update.message.reply_text(offline_streak_text(update.effective_user.id),
                                    reply_markup=_home_kb())


async def cmd_weekstart(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    await update.message.reply_text(week_start_text(update.effective_user.id),
                                    reply_markup=_home_kb())


async def cmd_classreflect(update: Update, context: ContextTypes.DEFAULT_TYPE):
    u = update.effective_user
    if not is_owner(u.id):
        await update.message.reply_text("الأمر ده للمشرف فقط.")
        return
    if not await _cmd_guard(update, context):
        return
    await update.message.reply_text(class_reflect_text(), reply_markup=_home_kb())


async def cmd_searchall(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    args = list(getattr(context, "args", None) or [])
    await update.message.reply_text(
        search_all_text(update.effective_user.id, " ".join(args)), reply_markup=_home_kb())


async def cmd_cardgoal(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    uid = update.effective_user.id
    args = list(getattr(context, "args", None) or [])
    if not args:
        await update.message.reply_text(card_goal_text(uid), reply_markup=_home_kb())
        return
    ok, msg = set_card_goal(uid, args[0])
    if ok:
        msg += "\n\n" + card_goal_text(uid)
    await update.message.reply_text(msg, reply_markup=_home_kb())


async def cmd_classcards(update: Update, context: ContextTypes.DEFAULT_TYPE):
    u = update.effective_user
    if not is_owner(u.id):
        await update.message.reply_text("الأمر ده للمشرف فقط.")
        return
    if not await _cmd_guard(update, context):
        return
    await update.message.reply_text(class_cards_text(), reply_markup=_home_kb())


async def cmd_duelrematch(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    args = list(getattr(context, "args", None) or [])
    if not args:
        await update.message.reply_text(
            "اكتب كود التحدي: <code>/duelrematch ABCDE</code>", reply_markup=_home_kb())
        return
    ok, msg = duel_rematch(update.effective_user.id, args[0])
    await update.message.reply_text(msg, reply_markup=_home_kb())


async def cmd_reflect(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    args = list(getattr(context, "args", None) or [])
    if not args:
        await update.message.reply_text(
            "اكتب تأمل الأسبوع: <code>/reflect إيه اللي كان صعب؟ وإيه اللي اتعلمته؟</code>\n"
            "تشوف اللي فات: <code>/reflections</code>",
            reply_markup=_home_kb())
        return
    ok, msg = set_reflection(update.effective_user.id, " ".join(args))
    await update.message.reply_text(msg, reply_markup=_home_kb())


async def cmd_reflections(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    args = list(getattr(context, "args", None) or [])
    limit = 6
    if args:
        try:
            limit = max(1, min(20, int(str(args[0]).strip())))
        except (TypeError, ValueError):
            limit = 6
    await update.message.reply_text(reflections_text(update.effective_user.id, limit),
                                    reply_markup=_home_kb())


async def cmd_reflectstreak(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    await update.message.reply_text(reflect_streak_text(update.effective_user.id),
                                    reply_markup=_home_kb())


async def cmd_parentmonth(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    await update.message.reply_text(parent_month_text(update.effective_user.id),
                                    reply_markup=_home_kb())


# ------------------------------------------------- نومك قبل الامتحان (دورة ١٥٩)
def sleep_exam_text(uid) -> str:
    uid = int(uid)
    ex = exam_date(uid)
    lines = ["😴 <b>نومك والامتحان</b>", ""]
    if not ex:
        lines.append("مسجلتش تاريخ امتحان لسه.")
        lines.append("")
        lines.append("حدده: <code>/exam 2027-01-10</code>")
        return "\n".join(lines)
    left = days_left(uid)
    lines.append("امتحانك بعد <b>%d</b> يوم (%s)." % (left, str(ex)[:10]))
    s = sleep_trend(uid, 7)
    lines.append("")
    if not s["logged"]:
        lines.append("مسجلتش نومك آخر أسبوع — سجّله عشان تعرف حالك: <code>/sleep 7.5</code>")
        return "\n".join(lines)
    goal = sleep_goal(uid) or SLEEP_TARGET
    lines.append("آخر ٧ ليالي: متوسط <b>%g</b> ساعة." % s["avg"])
    lines.append("هدفك: %g ساعة · ليالي أقل من ٦: <b>%d</b>" % (goal, s["short"]))
    lines.append("")
    if s["avg"] < 6.5:
        lines.append("⚠️ نومك قليل قبل الامتحان — السهر مش بيزوّد مذاكرة، "
                     "بيقلل اللي بتفتكره.")
        lines.append("💡 نام %g ساعات على الأقل في الـ ٥ أيام الجاية." % goal)
    elif s["short"] >= 3:
        lines.append("⚠️ عندك %d ليالي قليلة — ظبّط ميعاد النوم قبل الامتحان." % s["short"])
    else:
        lines.append("👌 نومك مظبوط — كمّل كده لحد الامتحان.")
    return "\n".join(lines)


async def cmd_sleepexam(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    await update.message.reply_text(sleep_exam_text(update.effective_user.id),
                                    reply_markup=_home_kb())


async def cmd_offlineadd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    args = list(getattr(context, "args", None) or [])
    if not args:
        await update.message.reply_text(
            "اكتب جلساتك مرة واحدة: <code>/offlineadd 3:45, 4:30</code>\n"
            "(المستوى:الدقايق، وبينهم فاصلة)", reply_markup=_home_kb())
        return
    ok, msg = offline_add_many(update.effective_user.id, " ".join(args))
    if ok:
        msg += "\n\n" + offline_stats_text(update.effective_user.id)
    await update.message.reply_text(msg, reply_markup=_home_kb())


async def cmd_offlinetopics(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    args = list(getattr(context, "args", None) or [])
    await update.message.reply_text(
        offline_topics_text(update.effective_user.id, args[0] if args else 30),
        reply_markup=_home_kb())


async def cmd_cardsoffline(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    args = list(getattr(context, "args", None) or [])
    if not args:
        await update.message.reply_text(
            "اكتب عدد البطاقات اللي راجعتها برّه البوت: "
            "<code>/cardsoffline 5</code>\n"
            "ونزّل الورقة الأول: <code>/reviewsheet</code>",
            reply_markup=_home_kb())
        return
    ok, msg = cards_offline_done(update.effective_user.id, args[0])
    await update.message.reply_text(msg, reply_markup=_home_kb())


async def cmd_reviewsheet(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    args = list(getattr(context, "args", None) or [])
    path, info = review_sheet_file(update.effective_user.id, args[0] if args else 30)
    if not path:
        await update.message.reply_text(info, reply_markup=_home_kb())
        return
    try:
        await update.message.reply_document(
            document=open(path, "rb"), filename=info,
            caption="📄 ورقة بطاقاتك المستحقة — راجعها برّه البوت.")
        return
    except TelegramError:
        pass
    await update.message.reply_text("مش قادر أبعت الملف دلوقتي — جرّب تاني.",
                                    reply_markup=_home_kb())


# ------------------------------------------------- نومك حسب يوم الأسبوع (دورة ١٥٦)
WEEKDAY_AR = {0: "الاثنين", 1: "الثلاثاء", 2: "الأربعاء", 3: "الخميس",
              4: "الجمعة", 5: "السبت", 6: "الأحد"}


def sleep_by_weekday(uid, weeks=4):
    """متوسط نومك في كل يوم أسبوع على آخر كام أسبوع."""
    uid = int(uid)
    rows = sleep_rows(uid, max(7, int(weeks) * 7))
    buckets = {}
    for day, hours in rows.items():
        try:
            d = dt.date.fromisoformat(str(day))
        except ValueError:
            continue
        b = buckets.setdefault(d.weekday(), [])
        b.append(float(hours or 0))
    out = []
    for wd in range(7):
        vals = buckets.get(wd) or []
        out.append({"wd": wd, "n": len(vals),
                    "avg": round(sum(vals) / len(vals), 1) if vals else None})
    return out


def sleep_by_weekday_text(uid, weeks=4):
    rows = sleep_by_weekday(uid, weeks)
    logged = [r for r in rows if r["n"]]
    lines = ["🌙 <b>نومك حسب يوم الأسبوع — آخر %d أسابيع</b>" % int(weeks), ""]
    if not logged:
        lines.append("مسجلتش نومك لسه.")
        lines.append("")
        lines.append("سجّل: <code>/sleep 7.5</code>")
        return "\n".join(lines)
    goal = sleep_goal(uid) or SLEEP_TARGET
    for r in rows:
        if not r["n"]:
            continue
        mark = "⚠️" if r["avg"] < 6 else ("✅" if r["avg"] >= goal else "🙂")
        lines.append("%s <b>%s</b> — %g ساعة (%d ليلة)" % (
            mark, WEEKDAY_AR[r["wd"]], r["avg"], r["n"]))
    worst = min(logged, key=lambda r: r["avg"])
    best = max(logged, key=lambda r: r["avg"])
    lines.append("")
    if worst["wd"] != best["wd"]:
        lines.append("أقل ليلة: <b>%s</b> (%g ساعة) · أحسن ليلة: <b>%s</b> (%g ساعة)"
                     % (WEEKDAY_AR[worst["wd"]], worst["avg"],
                        WEEKDAY_AR[best["wd"]], best["avg"]))
        if worst["avg"] < 6:
            lines.append("💡 حاول تنام بدري ليلة %s — دي اللي بتسحب تركيزك."
                         % WEEKDAY_AR[worst["wd"]])
    else:
        lines.append("نومك ثابت على طول الأسبوع 👌")
    return "\n".join(lines)


def sleep_missing(uid, days=7):
    """الأيام اللي مسجلتش فيها نوم في آخر كام يوم."""
    uid = int(uid)
    days = max(1, min(60, int(days)))
    rows = sleep_rows(uid, days)
    base = today()
    return [(base - dt.timedelta(days=days - 1 - i)).isoformat()
            for i in range(days)
            if (base - dt.timedelta(days=days - 1 - i)).isoformat() not in rows]


def sleep_missing_text(uid, days=7):
    days = max(1, min(60, int(days)))
    missing = sleep_missing(uid, days)
    lines = ["🕳 <b>ليالي مش مسجلة — آخر %d يوم</b>" % days, ""]
    if not missing:
        lines.append("مسجل كل الليالي 👌")
        return "\n".join(lines)
    lines.append("فاضل <b>%d</b> ليلة:" % len(missing))
    for d in missing[:10]:
        lines.append("  • %s" % d)
    if len(missing) > 10:
        lines.append("  و<b>%d</b> كمان." % (len(missing) - 10))
    lines.append("")
    lines.append("سجّل بسرعة: <code>/sleep 7.5</code>")
    return "\n".join(lines)


async def cmd_sleepmiss(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    args = list(getattr(context, "args", None) or [])
    await update.message.reply_text(
        sleep_missing_text(update.effective_user.id, args[0] if args else 7),
        reply_markup=_home_kb())


async def cmd_sleepbest(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    args = list(getattr(context, "args", None) or [])
    weeks = 4
    if args:
        try:
            weeks = max(1, min(12, int(str(args[0]).strip())))
        except (TypeError, ValueError):
            weeks = 4
    await update.message.reply_text(sleep_by_weekday_text(update.effective_user.id, weeks),
                                    reply_markup=_home_kb())


async def cmd_sleepgoal(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    uid = update.effective_user.id
    args = list(getattr(context, "args", None) or [])
    if not args:
        gl = sleep_goal_line(uid)
        msg = "😴 هدف نومك: <b>%g</b> ساعة في الليلة." % (sleep_goal(uid) or SLEEP_TARGET)
        if gl:
            msg += "\n\n" + gl
        else:
            msg += "\n\nسجّل نومك: <code>/sleep 7.5</code>"
        msg += "\n\n<i>غيّر الهدف: /sleepgoal 7.5</i>"
        await update.message.reply_text(msg, reply_markup=_home_kb())
        return
    ok, msg = set_sleep_goal(uid, args[0])
    if ok:
        gl = sleep_goal_line(uid)
        if gl:
            msg += "\n\n" + gl
    await update.message.reply_text(msg, reply_markup=_home_kb())


async def cmd_sleeptrend(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    args = list(getattr(context, "args", None) or [])
    await update.message.reply_text(
        sleep_trend_text(update.effective_user.id, args[0] if args else 7),
        reply_markup=_home_kb())


async def cmd_focusgoal(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    uid = update.effective_user.id
    args = list(getattr(context, "args", None) or [])
    if not args:
        await update.message.reply_text(focus_goal_text(uid), reply_markup=_home_kb())
        return
    ok, msg = set_focus_goal(uid, args[0])
    if ok:
        msg += "\n\n" + focus_goal_text(uid)
    await update.message.reply_text(msg, reply_markup=_home_kb())


async def cmd_exampaper(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    args = list(getattr(context, "args", None) or [])
    per = 4
    if args:
        try:
            per = max(1, min(10, int(str(args[0]).strip())))
        except (TypeError, ValueError):
            per = 4
    path, info = exam_paper_file(update.effective_user.id, per)
    if not path:
        await update.message.reply_text(info, reply_markup=_home_kb())
        return
    try:
        await update.message.reply_document(
            document=open(path, "rb"), filename=info,
            caption="📝 ورقة امتحان من أضعف مستوياتك + مفتاح الإجابة.")
        return
    except TelegramError:
        pass
    await update.message.reply_text("مش قادر أبعت الملف دلوقتي — جرّب تاني.",
                                    reply_markup=_home_kb())


async def cmd_timebalance(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    args = list(getattr(context, "args", None) or [])
    await update.message.reply_text(
        time_balance_text(update.effective_user.id, args[0] if args else 7),
        reply_markup=_home_kb())


async def cmd_offlinesheet(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    args = list(getattr(context, "args", None) or [])
    path, info = offline_sheet_file(update.effective_user.id, args[0] if args else 30)
    if not path:
        await update.message.reply_text(info, reply_markup=_home_kb())
        return
    try:
        await update.message.reply_document(document=open(path, "rb"), filename=info,
                                           caption="📄 سجل مذاكرتك برّه البوت.")
        return
    except TelegramError:
        pass
    await update.message.reply_text("مش قادر أبعت الملف دلوقتي — جرّب تاني.",
                                    reply_markup=_home_kb())


async def cmd_offlinegoal(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    uid = update.effective_user.id
    args = list(getattr(context, "args", None) or [])
    if not args:
        gl = offline_goal_line(uid)
        msg = gl or ("مفيش هدف لسه. حدده: <code>/offlinegoal 300</code> "
                     "(٥ ساعات في الأسبوع برّه البوت)")
        await update.message.reply_text(msg, reply_markup=_home_kb())
        return
    ok, msg = set_offline_goal(uid, args[0])
    if ok:
        gl = offline_goal_line(uid)
        if gl:
            msg += "\n\n" + gl
    await update.message.reply_text(msg, reply_markup=_home_kb())


async def cmd_offlinedel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    ok, msg = offline_del_last(update.effective_user.id)
    await update.message.reply_text(msg, reply_markup=_home_kb())


async def cmd_offlinestats(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    args = list(getattr(context, "args", None) or [])
    await update.message.reply_text(
        offline_stats_text(update.effective_user.id, args[0] if args else 7),
        reply_markup=_home_kb())


async def cmd_mistakenotes(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await _cmd_guard(update, context):
        return
    args = list(getattr(context, "args", None) or [])
    await update.message.reply_text(
        mistake_notes_text(update.effective_user.id, args[0] if args else None),
        reply_markup=_home_kb())
