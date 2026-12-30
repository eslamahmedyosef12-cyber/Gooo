# -*- coding: utf-8 -*-
"""نظام قوي للبوت الخاص: تقدم، خطة يومية، امتحانات وعدّاد، تركيز (بومودورو)،
بحث، محفوظات، مراجعة متباعدة، نقاط وسلسلة، تذكيرات، وإحصائيات — كله حقيقي
ومحفوظ على القرص في DATA_DIR (وبيتزامن مع ريبو البيانات).

الشكل: الدوال بترجّع (نص، كيبورد، ملف) عشان تتختبر من غير تيليجرام.
"""
import csv
import datetime as dt
import io
import json
import os
import re
import time
from pathlib import Path

import links as L

DATA_DIR = os.environ.get("DATA_DIR") or "/tmp/data"
STATE_PATH = os.path.join(DATA_DIR, "yosef_plus.json")

SECTIONS = []

DEFAULT = {
    "exam_info": {},      # sid -> {"time": "09:00", "place": "قاعة 3"}
    "kit_remind_day": "",  # آخر يوم اتبعت فيه تذكير الشنطة
    "exam_kit": [],       # [{"t": نص, "done": bool}] شنطة الامتحان
    "conf_notes": {},     # sid -> {"t": سبب ضعف الثقة, "d": تاريخ}
    "conf_goal": 2,      # هدف أسبوعي: كام مادة تحسّن ثقتها
    "conf_hist": [],     # تاريخ تقييمات الثقة [{"d","k","s"}]
    "conf": {},          # sid -> ثقتك في المادة (1 لـ 5)
    "_snap": None,      # نسخة قبل آخر أمر مبوّظ (عشان /undo)
    "items": {},          # "sid::title" -> {"done": iso, "reviews": n, "next": iso, "saved": bool}
    "xp": 0,
    "streak": 0,
    "best_streak": 0,
    "last_active": "",
    "minutes": 0,         # دقايق تركيز مسجلة
    "focus": None,        # {"ends": ts, "minutes": n, "started": ts}
    "exams": {},          # sid -> "YYYY-MM-DD"
    "remind": {"on": True, "time": "20:00", "morning": "08:00", "morning_on": True,
               "last_morning": ""},
    "prefs": {},          # sid -> {"goal": n, "hide": bool, "order": n, "remind": bool, "diff": "normal"}
    "notes": {},          # "sid::title" -> نص الملاحظة
    "pending_note": None, # {"sid":.., "idx":..} لما البوت مستني ملاحظة
    "last_remind": "",
    "last_morning": "",
    "history": [],        # [{"d": date, "k": kind, "n": 1}]
    "minutes_by_day": {}, # "YYYY-MM-DD" -> دقايق تركيز
    "exam_alerts": {},    # مفاتيح التنبيهات اللي اتبعتت
    "grades": {},         # sid -> [{"s": score, "m": max, "w": weight, "t": اسم, "d": تاريخ}]
    "focus_sessions": 0,  # عدد جلسات التركيز اللي خلصت
    "sessions_log": [],   # سجل الجلسات: [{"ts": iso, "min": n}]
    "focus_goal": 0,      # هدف التركيز اليومي بالدقايق
    "plan_assigned": {},  # "sid::title" -> أول يوم ظهر في الخطة
    "plan_undo": {},      # نسخة الخطة اللي قبل آخر تغيير
    "plan_log": [],       # آخر تغييرات الخطة [{"ts","from","to"}]
    "custom_items": {},   # sid -> [ملفات ضافها المستخدم]
    "last_weekly": "",    # آخر أسبوع اتبعت فيه تقرير الأسبوع
    "daily_goal": {"files": 1},  # هدف اليوم: كام ملف
    "reminders": [],      # [{"at": "18:30", "t": "فقه", "on": True, "last": "YYYY-MM-DD"}]
    "once_reminders": [],  # [{"date": "YYYY-MM-DD", "at": "18:30", "t": "نص", "sent": ""}]
    "targets": {},        # sid -> النسبة اللي بيحلم بيها
    "exam_results": {},   # sid -> [{"d": تاريخ, "s": الدرجة, "m": من كام}]
    "notes_reviewed": {}, # "sid::title" -> تاريخ آخر مراجعة
    "pending_focus_mark": None,  # {"sid","title"} بعد جلسة تركيز على ملف
    "focus_goal_week": 0,        # هدف دقايق التركيز الأسبوعي
    "notes_srs": {},             # "sid::title" -> {"due": iso, "reps": n, "last": iso}
    "files_week_goal": 0,        # هدف عدد الملفات في الأسبوع
    "flash_current": "",         # مفتاح البطاقة اللي بتتعرض دلوقتي
    "mood": {},                  # "YYYY-MM-DD" -> 1..5 (طاقتك)
    "journal": {},               # "YYYY-Www" -> نص التأمل الأسبوعي
    "streak_goal": 0,            # هدف أيام السلسلة
    "distractions": [],          # [{"d": "YYYY-MM-DD", "t": iso, "w": السبب, "m": دقايق}]
    "misses": [],                # [{"d": "YYYY-MM-DD", "sid": المادة, "why": سبب الغلط}]
    "mood_why": {},              # "YYYY-MM-DD" -> سبب الطاقة (نص قصير)
    "hard_goal_week": 0,         # هدف عدد الملفات الصعبة في الأسبوع
    "sleep": {},                 # "YYYY-MM-DD" -> ساعات النوم
    "topics": {},                # sid -> {موضوع: {"c": 1..5, "d": تاريخ}}
    "mistake_bank": [],          # [{"d": تاريخ, "sid": المادة, "what": الغلطة, "why": السبب, "fixed": تاريخ}]
    "sleep_goal": 0,             # هدف ساعات النوم في الليلة
    "last_backup": "",           # آخر مرة عملت نسخة احتياطية
    "books": [],                # [{"sid","name","pages","page","d","upd"}] كتبك
    "book_log": [],             # [{"d": تاريخ, "name": الكتاب, "page": n}] سجل صفحاتك
    "book_goal": 0,             # هدف الصفحات في اليوم
    "timetable": [],            # [{"d": 0-6, "p": الحصة, "sid": المادة}] جدول الحصص
    "doubts": [],               # [{"d","sid","q","done"}] أسئلة للمدرس
    "teacher_notes": [],        # [{"d","sid","t"}] كلام المدرس المهم
    "exam_feel": {},            # sid -> {"f": easy|ok|hard, "d": تاريخ}
}


# ------------------------------------------------------------------ حالة
def load() -> dict:
    try:
        with open(STATE_PATH, encoding="utf-8") as fh:
            data = json.load(fh)
        if not isinstance(data, dict):
            raise ValueError("bad state")
    except Exception:  # noqa: BLE001
        data = {}
    out = json.loads(json.dumps(DEFAULT))
    out.update({k: v for k, v in data.items() if k in DEFAULT})
    out["remind"].update(data.get("remind") or {})
    return out


_SAVE_LOCK = __import__("threading").Lock()


_PLAN_RESTORE = {"on": False}


def _plan_shadow(state: dict) -> None:
    """يحفظ نسخة الخطة اللي قبل آخر تغيير عشان /planundo."""
    try:
        path = STATE_PATH + ".plan"
        prev = {}
        try:
            with open(path, "r", encoding="utf-8") as fh:
                prev = json.load(fh) or {}
        except Exception:  # noqa: BLE001
            prev = {}
        now_plan = state.get("plan_assigned") or {}
        if prev == now_plan:
            return
        if prev and not _PLAN_RESTORE["on"]:
            state["plan_undo"] = prev
            log = [r for r in (state.get("plan_log") or []) if isinstance(r, dict)]
            log.append({"ts": now_local().strftime("%Y-%m-%d %H:%M"),
                        "from": len(prev), "to": len(now_plan)})
            state["plan_log"] = log[-20:]
        with open(path, "w", encoding="utf-8") as fh:
            json.dump(now_plan, fh, ensure_ascii=False)
    except Exception:  # noqa: BLE001
        pass


def save(state: dict) -> None:
    try:
        with _SAVE_LOCK:
            os.makedirs(DATA_DIR, exist_ok=True)
            _plan_shadow(state)
            tmp = STATE_PATH + ".tmp"
            with open(tmp, "w", encoding="utf-8") as fh:
                json.dump(state, fh, ensure_ascii=False)
            os.replace(tmp, STATE_PATH)
    except Exception as exc:  # noqa: BLE001
        print("plus save failed: %s" % type(exc).__name__, flush=True)


TZ_NAME = os.environ.get("TZ_NAME", "Africa/Cairo")


def now_local() -> dt.datetime:
    """الوقت بتوقيت القاهرة (السيرفر بيشتغل UTC)."""
    try:
        from zoneinfo import ZoneInfo

        return dt.datetime.now(ZoneInfo(TZ_NAME)).replace(tzinfo=None)
    except Exception:  # noqa: BLE001
        return dt.datetime.now(dt.timezone.utc).replace(tzinfo=None) + dt.timedelta(hours=2)


def today() -> str:
    return now_local().date().isoformat()


def key(sid: str, title: str) -> str:
    return "%s::%s" % (sid, (title or "").strip())


def update_sections(sections) -> None:
    global SECTIONS
    SECTIONS = sections or []


def custom_items(sid, st=None):
    """ملفات المستخدم اللي ضافها بنفسه لمادة."""
    st = st or load()
    rows = (st.get("custom_items") or {}).get(sid) or []
    return [r for r in rows if isinstance(r, str) and r.strip()]


def add_custom_item(sid, title, st=None):
    """يضيف ملف لمادة (في الآخر عشان ترقيم الملفات الأصلية ما يتغيّرش)."""
    own = st is None
    st = st or load()
    title = str(title or "").strip()[:120]
    if not title:
        return False, "اكتب اسم الملف."
    if not section(sid):
        return False, "المادة مش موجودة."
    rows = st.setdefault("custom_items", {}).setdefault(sid, [])
    if not isinstance(rows, list):
        rows = []
        st["custom_items"][sid] = rows
    if title in rows or any((i.get("t") or "") == title for i in (section(sid) or {}).get("items") or []):
        return False, "الملف ده موجود بالفعل في %s." % ((section(sid) or {}).get("n") or sid)
    rows.append(title)
    if own:
        touch(st)
        save(st)
    return True, title


def remove_custom_item(sid, title, st=None):
    own = st is None
    st = st or load()
    rows = (st.get("custom_items") or {}).get(sid) or []
    if title not in rows:
        return False
    rows.remove(title)
    st["items"].pop(key(sid, title), None)
    if own:
        touch(st)
        save(st)
    return True


def section(sid):
    for s in SECTIONS:
        if s.get("k") == sid:
            return s
    return None


ITEM_STATE_KEYS = ("items", "notes", "notes_srs", "notes_reviewed", "plan_assigned")


def file_titles(sid):
    """أسماء ملفات مادة: الأصلي الأول وبعده اللي انت ضفته."""
    out = []
    for it in (section_full(sid) or {}).get("items") or []:
        t = str(it.get("t") or "")
        if t and t not in out:
            out.append(t)
    return out


def _rekey(st, old_key, new_key):
    """ينقل كل بيانات الملف من مفتاح لمفتاح في كل خزانات الحالة."""
    moved = []
    for k in ITEM_STATE_KEYS:
        box = st.get(k)
        if isinstance(box, dict) and old_key in box:
            box[new_key] = box.pop(old_key)
            moved.append(k)
    return moved


def _register_own_title(st, sid, title):
    """يتأكد إن الملف ظاهر في قائمة مادة (لو مش ملف أصلي في المنهج)."""
    title = str(title or "").strip()
    if not title or not section(sid):
        return
    base = [str(i.get("t") or "") for i in (section(sid) or {}).get("items") or []]
    if title in base:
        return
    rows = st.setdefault("custom_items", {}).setdefault(sid, [])
    if not isinstance(rows, list):
        rows = []
        st["custom_items"][sid] = rows
    if title not in rows:
        rows.append(title)


def _split_file_ref(text):
    """'fiqh::درس الوضوء' → ('fiqh', 'درس الوضوء')."""
    raw = str(text or "")
    if "::" not in raw:
        return "", ""
    sid, title = raw.split("::", 1)
    return sid.strip(), title.strip()


def move_file(ref, new_sid, st=None):
    """ينقل ملف من مادة لمادة تانية وبياناته معاه."""
    own = st is None
    st = st or load()
    sid, title = _split_file_ref(ref)
    new_sid = str(new_sid or "").strip()
    if not sid or not title:
        return False, "اكتب المادة والملف كده: <code>/movefile fiqh::الوضوء alg</code>"
    if not section(sid):
        return False, "المادة «%s» مش موجودة." % sid
    if not section(new_sid):
        return False, "المادة «%s» مش موجودة." % new_sid
    if sid == new_sid:
        return False, "الملف في نفس المادة — استخدم <code>/renamefile</code>."
    titles = file_titles(sid)
    if title not in titles:
        near = [t for t in titles if title in t or t in title]
        if len(near) == 1:
            title = near[0]
        else:
            return False, "مفيش ملف اسمه «%s» في %s." % (title, (section(sid) or {}).get("n") or sid)
    if title in file_titles(new_sid):
        return False, "فيه ملف بنفس الاسم في %s خلاص." % ((section(new_sid) or {}).get("n") or new_sid)
    base = [str(i.get("t") or "") for i in (section(sid) or {}).get("items") or []]
    if title in base and title not in (st.get("custom_items") or {}).get(sid, []):
        return False, "«%s» من ملفات المنهج — بتنقل الملفات اللي انت ضفتها بس." % _clip(title, 40)
    old_key = key(sid, title)
    new_key = key(new_sid, title)
    moved = _rekey(st, old_key, new_key)
    own_rows = st.get("custom_items") or {}
    if title in (own_rows.get(sid) or []):
        own_rows[sid].remove(title)
    _register_own_title(st, new_sid, title)
    save(st)
    name_from = (section(sid) or {}).get("n") or sid
    name_to = (section(new_sid) or {}).get("n") or new_sid
    extra = ""
    if moved:
        extra = " (نقلت معاه: %s)" % " · ".join(moved)
    return True, "📦 «%s» اتنقل من %s لـ %s%s" % (_clip(title, 40), name_from, name_to, extra)


def rename_file(ref, new_title, st=None):
    """يغيّر اسم ملف في نفس المادة وبياناته تفضل معاه."""
    st = st or load()
    parts = str(ref or "").split("::")
    if len(parts) < 2:
        return False, "اكتب المادة والملف كده: <code>/renamefile fiqh::القديم::الجديد</code>"
    sid = parts[0].strip()
    old = parts[1].strip()
    new = str(new_title or "").strip() or (parts[2].strip() if len(parts) > 2 else "")
    if not section(sid):
        return False, "المادة «%s» مش موجودة." % sid
    if not old or not new:
        return False, "اكتب الاسم القديم والجديد: <code>/renamefile fiqh::القديم::الجديد</code>"
    new = new[:120]
    titles = file_titles(sid)
    if old not in titles:
        near = [t for t in titles if old in t or t in old]
        if len(near) == 1:
            old = near[0]
        else:
            return False, "مفيش ملف اسمه «%s» في %s." % (old, (section(sid) or {}).get("n") or sid)
    if new in titles:
        return False, "فيه ملف بالاسم الجديد ده خلاص."
    base = [str(i.get("t") or "") for i in (section(sid) or {}).get("items") or []]
    rows = (st.get("custom_items") or {}).get(sid) or []
    if old in base and old not in rows:
        return False, "«%s» من ملفات المنهج — بتقدر تغيّر اسم الملفات اللي انت ضفتها بس." % _clip(old, 40)
    moved = _rekey(st, key(sid, old), key(sid, new))
    if old in rows:
        rows[rows.index(old)] = new
    else:
        _register_own_title(st, sid, new)
    save(st)
    extra = (" (معاه: %s)" % " · ".join(moved)) if moved else ""
    return True, "✏️ اتغيّر الاسم: «%s» → «%s»%s" % (_clip(old, 40), _clip(new, 40), extra)


def section_full(sid):
    """المادة بملفاتها الأصلية + المخصصة (من غير ما نغيّر ترقيم الأصلي)."""
    sec = section(sid)
    if not sec:
        return None
    base = list(sec.get("items") or [])
    extra = custom_items(sid)
    if not extra:
        return sec
    out = dict(sec)
    out["items"] = base + [{"t": t, "custom": True} for t in extra]
    return out


def all_items():
    """[(sid, index, item)] لكل الملفات الحالية، بما فيها اللي المستخدم ضافها."""
    out = []
    for s in SECTIONS:
        sid = s["k"]
        for i, item in enumerate(s.get("items") or []):
            out.append((sid, i, item))
        for j, title in enumerate(custom_items(sid)):
            out.append((sid, len(s.get("items") or []) + j, {"t": title, "custom": True}))
    return out


def find_item(sid, index):
    s = section_full(sid)
    if not s:
        return None
    items = s.get("items") or []
    if 0 <= int(index) < len(items):
        return items[int(index)]
    return None


# ------------------------------------------------------------------ تقدم ونقاط
def mark(sid, title, done=True):
    st = load()
    k = key(sid, title)
    rec = st["items"].setdefault(k, {"done": "", "reviews": 0, "next": "", "saved": False})
    if done:
        if not rec.get("done"):
            rec["done"] = today()
            rec["next"] = (now_local().date() + dt.timedelta(days=3)).isoformat()
            st["xp"] = int(st.get("xp") or 0) + 15
        rec["done"] = today()
    else:
        rec["done"] = ""
        rec["next"] = ""
        st["xp"] = max(0, int(st.get("xp") or 0) - 15)
    touch(st)
    save(st)
    return rec


def toggle_saved(sid, title):
    st = load()
    k = key(sid, title)
    rec = st["items"].setdefault(k, {"done": "", "reviews": 0, "next": "", "saved": False})
    rec["saved"] = not rec.get("saved")
    save(st)
    return bool(rec["saved"])


def touch(st):
    """سلسلة الأيام: بترجع السلسلة الجديدة."""
    last = st.get("last_active") or ""
    if last == today():
        return int(st.get("streak") or 0)
    streak = int(st.get("streak") or 0)
    if last:
        try:
            prev = dt.date.fromisoformat(last)
            streak = streak + 1 if (now_local().date() - prev).days == 1 else 1
        except ValueError:
            streak = 1
    else:
        streak = 1
    st["streak"] = streak
    st["best_streak"] = max(streak, int(st.get("best_streak") or 0))
    st["last_active"] = today()
    return streak


def is_done(sid, title, st=None) -> bool:
    st = st or load()
    return bool((st["items"].get(key(sid, title)) or {}).get("done"))


def subject_progress(st=None):
    st = st or load()
    rows = []
    for s in SECTIONS:
        items = (section_full(s["k"]) or {}).get("items") or []
        done = sum(1 for it in items if (st["items"].get(key(s["k"], it.get("t"))) or {}).get("done"))
        total = len(items)
        rows.append({
            "k": s["k"], "n": s.get("n") or s["k"], "emoji": s.get("emoji") or "",
            "done": done, "total": total, "pct": int(round(100 * done / total)) if total else 0,
        })
    return rows


def overall(st=None):
    st = st or load()
    items = all_items()
    done = sum(1 for sid, _idx, it in items if (st["items"].get(key(sid, it.get("t"))) or {}).get("done"))
    total = len(items)
    return done, total, (int(round(100 * done / total)) if total else 0)


def bar(pct, width=10):
    pct = max(0, min(100, int(pct)))
    filled = int(round(width * pct / 100))
    return "█" * filled + "░" * (width - filled)


def rank(xp):
    table = [(0, "🌱 مبتدئ"), (80, "📗 مجتهد"), (200, "📘 شاطر"), (400, "⚡ محترف"), (700, "💎 أسطورة")]
    name = table[0][1]
    for need, label in table:
        if int(xp or 0) >= need:
            name = label
    return name


# ------------------------------------------------------------------ امتحانات وخطة
def set_exam(sid, date_str):
    try:
        d = dt.date.fromisoformat(date_str)
    except ValueError:
        return False
    st = load()
    st["exams"][sid] = d.isoformat()
    save(st)
    return True


def exam_rows(st=None):
    st = st or load()
    rows = []
    for sid, d in (st.get("exams") or {}).items():
        try:
            day = dt.date.fromisoformat(d)
        except ValueError:
            continue
        s = section(sid)
        rows.append({
            "k": sid,
            "n": (s or {}).get("n") or sid,
            "date": d,
            "days": (day - now_local().date()).days,
        })
    rows.sort(key=lambda r: r["date"])
    return rows


def plan_items(n=3, st=None):
    """أهم الملفات النهارده: المواد اللي امتحانها قريب والأقل إنجازًا الأول."""
    st = st or load()
    exams = {r["k"]: r for r in exam_rows(st)}
    progress = {r["k"]: r for r in subject_progress(st)}
    order = sorted(
        progress.values(),
        key=lambda r: (
            exams.get(r["k"], {}).get("days", 999),
            -r["pct"],
            r["k"],
        ),
    )
    out = []
    picked = set()
    for _round in range(3):
        for sub in order:
            if len(out) >= n:
                return out
            s = section_full(sub["k"])
            if not s:
                continue
            if (prefs(st).get(s["k"]) or {}).get("hide"):
                continue
            taken = 0
            for i, item in enumerate(s.get("items") or []):
                if is_done(s["k"], item.get("t"), st):
                    continue
                if (s["k"], i) in picked:
                    continue
                out.append((s["k"], i, item.get("t") or "ملف"))
                picked.add((s["k"], i))
                taken += 1
                if taken >= subject_goal(s["k"], st) or len(out) >= n:
                    break
            if len(out) >= n:
                return out
    return out


def plan_text(st=None):
    st = st or load()
    done, total, pct = overall(st)
    items = plan_items(3, st)
    exams = exam_rows(st)
    lines = ["📅 خطة النهارده", ""]
    lines.append("إنجازك الكلي: %s %d%% (%d/%d ملف)" % (bar(pct), pct, done, total))
    if exams:
        near = exams[0]
        lines.append("⏳ أقرب امتحان: %s — %s" % (near["n"], _days_text(near["days"])))
    lines.append("")
    if items:
        for n, (sid, idx, title) in enumerate(items, 1):
            s = section(sid)
            lines.append("%d. %s — %s" % (n, (s or {}).get("n") or sid, title))
    else:
        lines.append("كل الملفات خلصتها ✅ — راجع بقى من «🔁 مراجعة».")
    _weak = [r for r in conf_rows_sub(st) if r["score"] <= 2]
    if _weak:
        lines.append("")
        lines.append("🎚 أضعف ثقة: <b>%s</b> (%d/5) — راجعها: <code>/sprint %s</code>"
                     % (_esc(_weak[0]["n"]), _weak[0]["score"], _weak[0]["sid"]))
    lines.append("")
    lines.append("سلسلتك: 🔥 %d يوم · نقاطك: %d XP" % (int(st.get("streak") or 0), int(st.get("xp") or 0)))
    return "\n".join(lines)


def _days_text(days):
    if days < 0:
        return "عدّى"
    if days == 0:
        return "النهارده!"
    if days == 1:
        return "بكرة"
    return "فاضل %d يوم" % days


def exams_text(st=None):
    st = st or load()
    rows = exam_rows(st)
    lines = ["📝 امتحاناتي", ""]
    if not rows:
        lines.append("مفيش امتحانات متسجلة.")
        lines.append("")
        lines.append("سجّل امتحان: /exam <كود المادة> <التاريخ>")
        lines.append("مثال: /exam fiqh 2027-01-05")
        subs = [s["k"] for s in SECTIONS][:8]
        if subs:
            lines.append("أكواد المواد: " + ", ".join(subs))
        return "\n".join(lines)
    for r in rows:
        lines.append("• %s — %s (%s)" % (r["n"], r["date"], _days_text(r["days"])))
    lines.append("")
    lines.append("خطة الأيام قبل كل امتحان: /examplan أو /examplan fiqh")
    lines.append("بعد ما تحل: /examresult fiqh 18/20")
    lines.append("التعديل: /exam <كود> <تاريخ> · المسح: /exam <كود> clear")
    return "\n".join(lines)


# ------------------------------------------------------------------ بحث ومحفوظات ومراجعة
def find(query, limit=12, st=None):
    """بحث في عناوين الملفات وأسماء المواد وكمان الملاحظات."""
    q = (query or "").strip().lower()
    if not q:
        return []
    st = st or load()
    out = []
    for sid, idx, item in all_items():
        title = item.get("t") or ""
        s = section(sid)
        note = get_note(sid, title, st)
        hay = (title + " " + ((s or {}).get("n") or "") + " " + note).lower()
        if q in hay:
            out.append((sid, idx, title))
        if len(out) >= limit:
            break
    return out


def find_text(query):
    rows = find(query)
    lines = ["🔎 نتائج البحث عن: %s" % query, ""]
    if not rows:
        lines.append("مفيش نتائج. جرّب كلمة أقصر.")
        return "\n".join(lines)
    for sid, idx, title in rows:
        s = section(sid)
        lines.append("• %s — %s" % ((s or {}).get("n") or sid, title))
    lines.append("")
    lines.append("اضغط على النتيجة من الأزرار تحت.")
    return "\n".join(lines)


def saved_items(st=None):
    st = st or load()
    out = []
    for sid, idx, item in all_items():
        rec = st["items"].get(key(sid, item.get("t"))) or {}
        if rec.get("saved"):
            out.append((sid, idx, item.get("t") or "ملف"))
    return out


def saved_text(st=None):
    rows = saved_items(st)
    lines = ["⭐ المحفوظات", ""]
    if not rows:
        lines.append("مفيش حاجة محفوظة. من أي ملف اضغط «⭐ احفظ».")
        return "\n".join(lines)
    for sid, idx, title in rows:
        s = section(sid)
        lines.append("• %s — %s" % ((s or {}).get("n") or sid, title))
    return "\n".join(lines)


def review_items(limit=3, st=None):
    """مراجعة متباعدة: ملفات خلصتها من ٣ أيام أو أكتر."""
    st = st or load()
    due = []
    for sid, idx, item in all_items():
        rec = st["items"].get(key(sid, item.get("t"))) or {}
        if not rec.get("done"):
            continue
        nxt = rec.get("next") or ""
        if not nxt or nxt <= today():
            due.append((sid, idx, item.get("t") or "ملف", rec))
    due.sort(key=lambda r: (0 if r[3].get("hard") else 1, r[3].get("next") or ""))
    return due[:limit]


def review_text(st=None):
    st = st or load()
    rows = review_items(3, st)
    lines = ["🔁 مراجعة سريعة", ""]
    if not rows:
        lines.append("مفيش حاجة مستحقة للمراجعة النهارده ✅")
        lines.append("كل ملف خلصته بيرجعلك للمراجعة بعد ٣ أيام، وبعدها الفترة تطول.")
        return "\n".join(lines)
    lines.append("راجع دول النهارده (٣ ملفات):")
    for sid, idx, title, rec in rows:
        s = section(sid)
        lines.append("• %s — %s" % ((s or {}).get("n") or sid, title))
    return "\n".join(lines)


def mark_reviewed(sid, title):
    st = load()
    k = key(sid, title)
    rec = st["items"].setdefault(k, {"done": today(), "reviews": 0, "next": "", "saved": False})
    rec["reviews"] = int(rec.get("reviews") or 0) + 1
    gap = min(30, 3 * (2 ** min(3, rec["reviews"] - 1)))
    diff = subject_diff(sid)
    if diff == "easy":
        gap = min(30, gap * 2)
    elif diff == "hard":
        gap = max(2, gap // 2)
    rec["next"] = (now_local().date() + dt.timedelta(days=gap)).isoformat()
    st["xp"] = int(st.get("xp") or 0) + 5
    touch(st)
    save(st)
    return gap


# ------------------------------------------------------------------ تركيز (بومودورو)
FOCUS_PRESETS = [15, 25, 45, 60, 90]


def focus_start(minutes, sid=None, title=None):
    st = load()
    minutes = max(5, min(120, int(minutes or 25)))
    st["focus"] = {
        "started": int(time.time()),
        "ends": int(time.time()) + minutes * 60,
        "minutes": minutes,
        "sid": sid or "",
        "title": (title or "")[:120],
    }
    save(st)
    return st["focus"]


def focus_state():
    st = load()
    return st.get("focus")


def focus_left():
    f = focus_state()
    if not f:
        return 0
    return max(0, int(f.get("ends", 0) - time.time()))


def focus_text():
    f = focus_state()
    if not f:
        lines = ["⏱ جلسة تركيز", "", "اختار مدة، والبوت هيعد معاك ويقولك لما تخلص."]
        return "\n".join(lines)
    left = focus_left()
    if left <= 0:
        return "⏱ الجلسة خلصت! اضغط «خلصت» عشان نسجل الدقايق."
    return "⏱ جلسة شغالة — فاضل %d:%02d من %d دقيقة." % (left // 60, left % 60, int(f.get("minutes") or 0))


def focus_finish():
    st = load()
    f = st.get("focus")
    if not f:
        return 0
    minutes = int(f.get("minutes") or 0)
    st["minutes"] = int(st.get("minutes") or 0) + minutes
    st["focus_sessions"] = int(st.get("focus_sessions") or 0) + 1
    by_day = st.setdefault("minutes_by_day", {})
    by_day[today()] = int(by_day.get(today()) or 0) + minutes
    st["xp"] = int(st.get("xp") or 0) + minutes
    log = st.setdefault("sessions_log", [])
    if not isinstance(log, list):
        log = []
        st["sessions_log"] = log
    entry = {"ts": now_local().isoformat(timespec="minutes"), "min": int(minutes)}
    if f.get("title"):
        entry["item"] = f.get("title")
        entry["sid"] = f.get("sid") or ""
    log.append(entry)
    del log[:-SESSION_MAX]
    if f.get("title"):
        st["pending_focus_mark"] = {"sid": f.get("sid") or "", "title": f.get("title")}
    st["focus"] = None
    touch(st)
    save(st)
    return minutes


def focus_finished_prompt(st=None):
    """نص سؤال «خلصت الملف؟» بعد جلسة التركيز — أو None لو مفيش ملف."""
    st = st or load()
    pend = st.get("pending_focus_mark") or {}
    title = str(pend.get("title") or "")
    if not title:
        return None
    text = "⏱ عاش! جلسة التركيز خلصت.\n\nخلّصت <b>%s</b>؟" % _clip(title, 50)
    sid = str(pend.get("sid") or "")
    if sid:
        text += ("\n\n🎚 وبعدها قيّم ثقتك في المادة: <code>/confidence %s 4</code>"
                 % sid)
    return text


def mark_pending_focus(st=None):
    """تعليم الملف اللي كانت عليه الجلسة كإنه خلص."""
    st = st or load()
    pend = st.get("pending_focus_mark") or {}
    sid, title = str(pend.get("sid") or ""), str(pend.get("title") or "")
    st["pending_focus_mark"] = None
    save(st)
    if not title:
        return "مفيش ملف متسجل للجلسة دي."
    if not sid:
        return "الجلسة دي كانت من غير مادة — سجّل الملف من المادة نفسها."
    if is_done(sid, title):
        return "الملف ده متسجل خلاص ✅"
    mark(sid, title, True)
    return "✅ تمام — سجلت <b>%s</b> كمخلص. +15 نقطة" % _clip(title, 40)


def skip_pending_focus(st=None):
    st = st or load()
    st["pending_focus_mark"] = None
    save(st)
    return "تمام — كمّل وقت ما تحب."


# ------------------------------------------------------------------ هدف دقايق الأسبوع
def week_focus_goal(st=None) -> int:
    st = st or load()
    return int(st.get("focus_goal_week") or 0)


def set_week_focus_goal(minutes, st=None):
    st = st or load()
    try:
        minutes = int(minutes)
    except (TypeError, ValueError):
        return False, "اكتب عدد الدقايق: /wgoal 300"
    if minutes < 0 or minutes > 5000:
        return False, "خليها بين ٠ و٥٠٠٠ دقيقة."
    st["focus_goal_week"] = minutes
    save(st)
    if not minutes:
        return True, "اتلغى هدف دقايق الأسبوع."
    return True, "🎯 هدف دقايق الأسبوع: <b>%d</b> دقيقة." % minutes


def week_focus_minutes(st=None) -> int:
    st = st or load()
    by_day = st.get("minutes_by_day") or {}
    start = (now_local().date() - dt.timedelta(days=6)).isoformat()
    return sum(int(v or 0) for d, v in by_day.items() if d >= start)


def week_focus_text(st=None):
    st = st or load()
    goal = week_focus_goal(st)
    done = week_focus_minutes(st)
    lines = ["⏱ <b>دقايق تركيزك هذا الأسبوع</b>", ""]
    lines.append("آخر ٧ أيام: <b>%d</b> دقيقة." % done)
    if not goal:
        lines.append("")
        lines.append("حدّد هدف: <code>/wgoal 300</code> (٣٠٠ دقيقة في الأسبوع).")
        return "\n".join(lines)
    pct = int(round(100.0 * done / goal)) if goal else 0
    bar_txt = "█" * min(10, int(round(pct / 10.0))) + "░" * (10 - min(10, int(round(pct / 10.0))))
    lines.append("هدفك: <b>%d</b> دقيقة — %s <b>%d%%</b>" % (goal, bar_txt, min(100, pct)))
    left = max(0, goal - done)
    if left:
        per_day = int(-(-left // 7))
        lines.append("فاضل <b>%d</b> دقيقة — حوالي <b>%d</b> في اليوم." % (left, per_day))
    else:
        lines.append("✅ خلّصت هدف الأسبوع — تحفة!")
    lines.append("")
    lines.append("غيّر الهدف: <code>/wgoal 240</code>")
    return "\n".join(lines)




def focus_cancel():
    st = load()
    st["focus"] = None
    save(st)


# ------------------------------------------------------------------ إحصائيات وتصدير
def stats_text(st=None):
    st = st or load()
    done, total, pct = overall(st)
    rows = subject_progress(st)
    lines = [
        "📊 إحصائياتي",
        "",
        "%s %d%% من المكتبة (%d/%d ملف)" % (bar(pct), pct, done, total),
        "⚡ نقاط: %d XP · %s" % (int(st.get("xp") or 0), rank(st.get("xp"))),
        "🔥 سلسلة: %d يوم (أفضل %d)" % (int(st.get("streak") or 0), int(st.get("best_streak") or 0)),
        "⏱ دقايق تركيز: %d دقيقة" % int(st.get("minutes") or 0),
    ]
    exams = exam_rows(st)
    if exams:
        near = exams[0]
        lines.append("⏳ أقرب امتحان: %s — %s" % (near["n"], _days_text(near["days"])))
    lines.append("")
    lines.append("بالمواد:")
    for r in sorted(rows, key=lambda r: -r["pct"]):
        if not r["total"]:
            continue
        lines.append("%s %s — %d%% (%d/%d)" % (bar(r["pct"], 6), (r["emoji"] + " " + r["n"]).strip(),
                                               r["pct"], r["done"], r["total"]))
    weak = [r for r in rows if r["total"] and r["pct"] < 40]
    if weak:
        lines.append("")
        lines.append("💡 ابدأ بـ: " + "، ".join(w["n"] for w in weak[:3]))
    return "\n".join(lines)


def export_csv(st=None) -> bytes:
    st = st or load()
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(["subject", "file", "pages", "done", "done_on", "reviews", "next_review", "saved"])
    for sid, idx, item in all_items():
        s = section(sid)
        rec = st["items"].get(key(sid, item.get("t"))) or {}
        w.writerow([
            (s or {}).get("n") or sid, item.get("t") or "", item.get("p") or 0,
            "yes" if rec.get("done") else "no", rec.get("done") or "",
            rec.get("reviews") or 0, rec.get("next") or "", "yes" if rec.get("saved") else "no",
        ])
    return buf.getvalue().encode("utf-8-sig")


# ------------------------------------------------------------------ تذكيرات
def _slot_due(now, target, done_flag, st_key, st):
    """هل وقت التذكير ده جه النهارده؟ (بحد أقصى ساعتين تأخير)."""
    if not target:
        return False
    if now.strftime("%H:%M") < target:
        return False
    try:
        th, tm = [int(x) for x in target.split(":")[:2]]
        late = (now.hour * 60 + now.minute) - (th * 60 + tm)
        if late > 120:
            return False
    except (ValueError, AttributeError):
        return False
    return st.get(st_key) != today()


def reminder_due(now=None):
    """تذكير صباحي (بداية اليوم) وتذكير مسائي (خطة النهارده)."""
    st = load()
    rem = st.get("remind") or {}
    if not rem.get("on", True) or paused_today(st):
        return None
    now = now or now_local()
    if rem.get("morning_on", True) and _slot_due(now, rem.get("morning") or "08:00",
                                                 None, "last_morning", st):
        st["last_morning"] = today()
        save(st)
        items = plan_items(2, st)
        over = overdue_items(st)
        lines = ["☀️ صباح الخير — خطة سريعة لليوم:", ""]
        last = st.get("last_active") or ""
        if last and last < today():
            gap = (now_local().date() - dt.date.fromisoformat(last)).days
            if gap >= 2:
                lines.append("⚠️ بقالك %d يوم مفتحتش — النهارده خطوة صغيرة أحسن من ولا حاجة." % gap)
                lines.append("")
        if items:
            for sid, idx, title in items:
                s = section(sid)
                lines.append("• %s — %s" % ((s or {}).get("n") or sid, title))
        else:
            lines.append("كل الملفات خلصت — يوم مراجعة خفيف.")
        if over:
            lines.append("")
            lines.append("⏳ عندك <b>%d</b> ملف فات من خطتك — أقدمهم: %s"
                         % (len(over), _clip(over[0][2], 34)))
        lessons = class_prep_rows(now_local().date(), st)
        if lessons:
            lines.append("")
            lines.append("📅 حصص النهارده: %d" % len(lessons))
            need = [r for r in lessons if r["left"] or r["doubts"]]
            for r in need[:3]:
                bits = []
                if r["left"]:
                    bits.append("فاضل %d ملف" % r["left"])
                if r["doubts"]:
                    bits.append("%d سؤال" % r["doubts"])
                lines.append("• %s — %s" % (r["n"], " · ".join(bits)))
        exams = exam_rows(st)
        if exams:
            near = exams[0]
            lines.append("")
            lines.append("⏳ %s: %s" % (near["n"], _days_text(near["days"])))
            if 0 <= int(near["days"] or 0) <= 2:
                _kit = kit_items(st)
                _done = len([it for it in _kit if it["done"]])
                lines.append("\U0001F392 شنطة الامتحان: <b>%d</b> من <b>%d</b> — <code>/examkit</code>"
                             % (_done, len(_kit)))
        return "\n".join(lines)
    if _slot_due(now, rem.get("time") or "20:00", None, "last_remind", st):
        st["last_remind"] = today()
        save(st)
        text = plan_text(st)
        exams = exam_rows(st)
        if exams:
            near = exams[0]
            text += "\n\n⏳ %s: %s" % (near["n"], _days_text(near["days"]))
        goal_pages = int(st.get("book_goal") or 0)
        if goal_pages:
            done_pages = book_pages_today(st)
            if done_pages >= goal_pages:
                text += "\n\n📄 هدف الصفحات: خلصته (%d/%d) ✅" % (done_pages, goal_pages)
            else:
                text += "\n\n📄 هدف الصفحات: %d من %d — فاضل %d." % (
                    done_pages, goal_pages, goal_pages - done_pages)
        new_notes = tnote_week_rows(1, st)
        if new_notes:
            text += "\n\n🗣 كلام مدرس النهارده: <b>%d</b> — %s" % (
                len(new_notes), _clip(str(new_notes[0].get("t") or ""), 40))
        rev = notes_review_stats(st)
        if rev["never"]:
            text += "\n\n🗂 عندك <b>%d</b> ملاحظة عمرها ما اتراجعت — /notesreview" % rev["never"]
        over = overdue_items(st)
        if len(over) >= 3:
            text += "\n🔁 المتأخرات <b>%d</b> — خطة التعويض: /catchup" % len(over)
        return "🔔 تذكير المذاكرة\n\n" + text
    return None


def set_reminder(on=None, at=None, morning=None):
    st = load()
    rem = st.setdefault("remind", {"on": True, "time": "20:00"})
    if on is not None:
        rem["on"] = bool(on)
    if at:
        rem["time"] = at
    if morning:
        rem["morning"] = morning
        rem["morning_on"] = True
    save(st)
    return rem


# ------------------------------------------------------------------ روابطي
def links_text():
    """كل الروابط من links.py — مصدر واحد، مفيش لينكات مكتوبة هنا."""
    return L.links_text()


def links_kb():
    return {"inline_keyboard": L.links_rows()}


# ------------------------------------------------------------------ تخصيص لكل مادة
DIFFS = [("easy", "🟢 سهل"), ("normal", "🟡 عادي"), ("hard", "🔴 تحدي")]
GOALS = [1, 2, 3]


def prefs(st=None):
    st = st or load()
    return st.get("prefs") or {}


def get_pref(sid, key, default=None, st=None):
    return (prefs(st).get(sid) or {}).get(key, default)


def set_pref(sid, key, value):
    st = load()
    prefs_ = st.setdefault("prefs", {})
    entry = prefs_.setdefault(sid, {})
    entry[key] = value
    save(st)
    return entry


def visible_sections(st=None):
    """المواد بعد الإخفاء والترتيب اللي المستخدم ظبطه."""
    st = st or load()
    p = prefs(st)
    out = []
    for s in SECTIONS:
        entry = p.get(s["k"]) or {}
        if entry.get("hide"):
            continue
        out.append(s)
    def rank(s):
        entry = p.get(s["k"]) or {}
        try:
            order = int(entry.get("order", 999))
        except (TypeError, ValueError):
            order = 999
        pinned = 0 if entry.get("pin") else 1
        return (pinned, order, SECTIONS.index(s))
    out.sort(key=rank)
    return out


def subject_pinned(sid, st=None) -> bool:
    return bool(get_pref(sid, "pin", 0, st))


def toggle_pin(sid, st=None):
    st = st or load()
    now_pin = 0 if subject_pinned(sid, st) else 1
    st.setdefault("prefs", {}).setdefault(sid, {})["pin"] = now_pin
    save(st)
    return bool(now_pin)


def subject_goal(sid, st=None):
    try:
        return max(1, min(5, int(get_pref(sid, "goal", 1, st) or 1)))
    except (TypeError, ValueError):
        return 1


def subject_remind(sid, st=None):
    return get_pref(sid, "remind", True, st) is not False


def subject_diff(sid, st=None):
    return get_pref(sid, "diff", "normal", st) or "normal"


def prefs_text(st=None):
    st = st or load()
    rows = []
    for s in SECTIONS:
        entry = prefs(st).get(s["k"]) or {}
        marks = []
        if entry.get("hide"):
            marks.append("🙈")
        if entry.get("remind") is False:
            marks.append("🔕")
        diff = dict(DIFFS).get(entry.get("diff", "normal"), "")
        rows.append("• %s %s — هدف %d/يوم · %s %s" % (
            "".join(marks), s.get("n") or s["k"], subject_goal(s["k"], st), diff,
            "" if subject_remind(s["k"], st) else "(مقفول التذكير)"))
    lines = ["⚙️ تخصيص المواد", "", "اختار مادة وظبطها: هدف يومي، صعوبة المراجعة، التذكير، الترتيب، إخفاء."]
    if rows:
        lines.append("")
        lines.extend(rows[:20])
    return "\n".join(lines)


def prefs_kb(st=None):
    st = st or load()
    kb = []
    for s in SECTIONS:
        entry = prefs(st).get(s["k"]) or {}
        mark = ("🙈 " if entry.get("hide") else "") + ("🔕 " if entry.get("remind") is False else "")
        kb.append([{"text": (mark + (s.get("n") or s["k"]))[:56], "callback_data": "p:pref:" + s["k"]}])
    kb.append([{"text": L.OWNER_LABEL, "callback_data": "p:links"},
               {"text": "🔙 رجوع", "callback_data": "home"}])
    return {"inline_keyboard": kb}


def pref_text(sid, st=None):
    st = st or load()
    s = section(sid)
    if not s:
        return "المادة مش موجودة."
    entry = prefs(st).get(sid) or {}
    diff = dict(DIFFS).get(entry.get("diff", "normal"), "🟡 عادي")
    return ("⚙️ تخصيص: %s\n\n"
            "🎯 الهدف اليومي: %d ملف\n"
            "📊 صعوبة المراجعة: %s\n"
            "🔔 التذكير: %s\n"
            "🙈 الإخفاء من القائمة: %s\n"
            "🔢 الترتيب: %s" % (
                s.get("n") or sid, subject_goal(sid, st), diff,
                "شغال" if subject_remind(sid, st) else "مقفول",
                "أيوه" if entry.get("hide") else "لأ",
                entry.get("order", "افتراضي")))


def pref_kb(sid, st=None):
    st = st or load()
    entry = prefs(st).get(sid) or {}
    goal = subject_goal(sid, st)
    diff = subject_diff(sid, st)
    kb = [[{"text": ("🎯 %d/يوم" % g) + (" ✅" if g == goal else ""),
            "callback_data": "p:set:%s:goal:%d" % (sid, g)} for g in GOALS]]
    kb.append([{"text": label + (" ✅" if key == diff else ""),
                "callback_data": "p:set:%s:diff:%s" % (sid, key)} for key, label in DIFFS])
    kb.append([{"text": ("🔕 اقفل التذكير" if subject_remind(sid, st) else "🔔 شغّل التذكير"),
                "callback_data": "p:set:%s:remind:%s" % (sid, "0" if subject_remind(sid, st) else "1")}])
    kb.append([{"text": ("👁 إظهار" if entry.get("hide") else "🙈 إخفاء"),
                "callback_data": "p:set:%s:hide:%s" % (sid, "0" if entry.get("hide") else "1")}])
    order = entry.get("order")
    kb.append([{"text": "⬆️ فوق", "callback_data": "p:set:%s:order:%d" % (sid, max(0, int(order or 9) - 1))},
               {"text": "⬇️ تحت", "callback_data": "p:set:%s:order:%d" % (sid, int(order or 0) + 1)}])
    kb.append([{"text": ("📌 شيل التثبيت" if subject_pinned(sid, st) else "📌 ثبّت المادة"),
                "callback_data": "p:pin:%s" % sid}])
    kb.append([{"text": "⬅️ كل المواد", "callback_data": "p:prefs"},
               {"text": "🔙 رجوع", "callback_data": "home"}])
    return {"inline_keyboard": kb}

# ------------------------------------------------------------------ ملاحظات على الملفات
def add_note(sid, title, text):
    st = load()
    st.setdefault("notes", {})[key(sid, title)] = str(text or "").strip()[:600]
    st["pending_note"] = None
    save(st)
    return st["notes"][key(sid, title)]


def get_note(sid, title, st=None):
    st = st or load()
    return (st.get("notes") or {}).get(key(sid, title), "")


def clear_note(sid, title):
    st = load()
    (st.get("notes") or {}).pop(key(sid, title), None)
    save(st)


def ask_note(sid, idx):
    item = find_item(sid, idx)
    if not item:
        return None
    st = load()
    st["pending_note"] = {"sid": sid, "idx": int(idx)}
    save(st)
    s = section(sid)
    old = get_note(sid, item.get("t"), st)
    lines = ["📝 ملاحظة على: %s — %s" % ((s or {}).get("n") or sid, item.get("t") or "ملف"), ""]
    if old:
        lines.append("ملاحظتك الحالية: %s" % old)
        lines.append("")
    lines.append("اكتب الملاحظة في رسالة واحدة (أو /cancel للإلغاء).")
    return "\n".join(lines)


def pending_note():
    return load().get("pending_note")


def save_pending_note(text):
    st = load()
    pend = st.get("pending_note")
    if not pend:
        return None
    item = find_item(pend["sid"], pend["idx"])
    if not item:
        st["pending_note"] = None
        save(st)
        return None
    title = item.get("t") or "ملف"
    add_note(pend["sid"], title, text)
    return title


def cancel_pending_note():
    st = load()
    st["pending_note"] = None
    save(st)


def notes_text(st=None):
    st = st or load()
    rows = []
    for sid, idx, item in all_items():
        note = get_note(sid, item.get("t"), st)
        if note:
            s = section(sid)
            rows.append("%s — %s: %s" % ((s or {}).get("n") or sid, item.get("t"), note))
    lines = ["📝 ملاحظاتي", ""]
    if not rows:
        lines.append("مفيش ملاحظات. من أي ملف اضغط «📝 ملاحظة».")
    else:
        lines.extend("• " + r for r in rows[:15])
    return "\n".join(lines)

# ------------------------------------------------------------------ خطة الأسبوع
def week_plan(days=7, st=None):
    """يوزّع الملفات المتبقية على الأيام الجاية حسب أقرب امتحان."""
    st = st or load()
    remaining = []
    exams = {r["k"]: r for r in exam_rows(st)}
    order = sorted(subject_progress(st), key=lambda r: (exams.get(r["k"], {}).get("days", 999), -r["pct"]))
    for sub in order:
        s = section_full(sub["k"])
        if not s or (prefs(st).get(sub["k"]) or {}).get("hide"):
            continue
        for i, item in enumerate(s.get("items") or []):
            if not is_done(sub["k"], item.get("t"), st):
                remaining.append((sub["k"], i, item.get("t") or "ملف"))
    if not remaining:
        return []
    per_day = max(1, -(-len(remaining) // days))
    out = []
    cursor = 0
    base = now_local().date()
    for d in range(days):
        chunk = remaining[cursor:cursor + per_day]
        cursor += per_day
        out.append((base + dt.timedelta(days=d), chunk))
    return out


def week_plan_text(st=None):
    st = st or load()
    plan = week_plan(7, st)
    lines = ["🗓 خطة الأسبوع", ""]
    if not plan:
        lines.append("كل حاجة خلصت ✅ — راجع من «🔁 مراجعة».")
        return "\n".join(lines)
    total = sum(len(c) for _d, c in plan)
    lines.append("فاضل %d ملف — موزعين على ٧ أيام:" % total)
    lines.append("")
    names = ["النهارده", "بكرة", "بعد بكرة"]
    for i, (day, chunk) in enumerate(plan):
        label = names[i] if i < len(names) else day.strftime("%A %d/%m")
        if not chunk:
            lines.append("%s: راحة / مراجعة" % label)
            continue
        lines.append("%s (%s):" % (label, day.strftime("%d/%m")))
        for sid, idx, title in chunk[:4]:
            s = section(sid)
            lines.append("  • %s — %s" % ((s or {}).get("n") or sid, title))
        if len(chunk) > 4:
            lines.append("  • +%d كمان" % (len(chunk) - 4))
    lines.append("")
    lines.append("الهدف اليومي بيتظبط من ⚙️ تخصيص.")
    return "\n".join(lines)


# ------------------------------------------------------------------ تنبيهات الامتحان
EXAM_ALERTS = [7, 3, 1, 0]


def exam_alerts_pending(st=None):
    st = st or load()
    out = []
    sent = st.setdefault("exam_alerts", {})
    changed = False
    for r in exam_rows(st):
        left = r["days"]
        if left not in EXAM_ALERTS:
            continue
        key = "%s:%s:%d" % (r["k"], r["date"], left)
        if sent.get(key):
            continue
        sent[key] = True
        changed = True
        if left == 0:
            text = "⏳ امتحان %s النهارده! راجع المراجعة الشاملة وملاحظاتك، وخد نفس عميق 💪" % r["n"]
        elif left == 1:
            text = "⏳ امتحان %s بكرة — مراجعة خفيفة النهارده ومفيش حاجة جديدة كتير." % r["n"]
        else:
            text = "⏳ فاضل %d أيام على امتحان %s — خطة المراجعة جاهزة في /sprint." % (left, r["n"])
        out.append(text)
    if changed:
        save(st)
    return out


# ------------------------------------------------------------------ ملخص المادة
def subject_summary(sid, st=None):
    st = st or load()
    sec = section_full(sid)
    if not sec:
        return None
    items = sec.get("items") or []
    done = [it for it in items if is_done(sid, it.get("t"), st)]
    notes = [it for it in items if get_note(sid, it.get("t"), st)]
    due = [it for it in items if (st["items"].get(key(sid, it.get("t"))) or {}).get("next")
           and (st["items"].get(key(sid, it.get("t"))) or {}).get("next") <= today()]
    nxt = [(i, it.get("t") or "ملف") for i, it in enumerate(items) if not is_done(sid, it.get("t"), st)]
    pct = int(round(100 * len(done) / len(items))) if items else 0
    return {
        "sid": sid, "name": sec.get("n") or sid, "total": len(items), "done": len(done),
        "pct": pct, "notes": len(notes), "due": len(due), "next": nxt[:3],
    }


def subject_summary_text(sid, st=None):
    st = st or load()
    info = subject_summary(sid, st)
    if not info:
        return "المادة مش موجودة."
    lines = [
        "📚 %s" % info["name"],
        "",
        "%s %d%% (%d/%d ملف)" % (bar(info["pct"]), info["pct"], info["done"], info["total"]),
        "📝 ملاحظات: %d · 🔁 مستحق للمراجعة: %d" % (info["notes"], info["due"]),
    ]
    exams = [r for r in exam_rows(st) if r["k"] == sid]
    if exams:
        lines.append("⏳ الامتحان: %s (%s)" % (exams[0]["date"], _days_text(exams[0]["days"])))
    grades = [r for r in ((st.get("grades") or {}).get(sid) or []) if isinstance(r, dict)]
    if grades:
        g = grade_stats(sid, st)
        if g["pct"] is not None:
            lines.append("🧮 درجاتي: <b>%d%%</b> %s (%d درجة)" % (
                int(round(g["pct"])), grade_label(g["pct"]), g["n"]))
    target = (st.get("targets") or {}).get(sid)
    if target:
        lines.append("🎯 هدفي: <b>%d%%</b>" % int(target))
    if subject_pinned(sid, st):
        lines.append("📌 مادة مثبتة في أول القائمة")
    quick = subject_notes(sid, st)
    if quick:
        lines.append("")
        lines.append("📝 ملاحظات سريعة:")
        lines.extend("• " + ln for ln in quick[-3:])
    if info["next"]:
        lines.append("")
        lines.append("الجاي:")
        for i, title in info["next"]:
            lines.append("• " + title)
    else:
        lines.append("")
        lines.append("المادة دي خلصت ✅")
    return "\n".join(lines)


def subject_summary_kb(sid, st=None):
    st = st or load()
    info = subject_summary(sid, st)
    kb = []
    if info and info["next"]:
        for i, title in info["next"]:
            kb.append([{"text": "📖 " + _clip(title, 44), "callback_data": "p:item:%s:%d" % (sid, i)}])
    kb.append([{"text": "📥 ملفاتي المضافة", "callback_data": "p:customlist:" + sid}])
    kb.append([{"text": "⚙️ تخصيص المادة", "callback_data": "p:pref:" + sid}])
    kb.append([{"text": "🔙 رجوع", "callback_data": "home"}])
    return {"inline_keyboard": kb}

# ------------------------------------------------------------------ نسخة احتياطية
def backup_bytes():
    """ملف JSON فيه كل تقدمه (ملفات، ملاحظات، امتحانات، إعدادات)."""
    st = load()
    payload = {
        "version": 1,
        "exported_at": now_local().isoformat(timespec="seconds"),
        "progress": st.get("items") or {},
        "notes": st.get("notes") or {},
        "exams": st.get("exams") or {},
        "prefs": st.get("prefs") or {},
        "xp": st.get("xp") or 0,
        "streak": st.get("streak") or 0,
        "best_streak": st.get("best_streak") or 0,
        "minutes": st.get("minutes") or 0,
        "minutes_by_day": st.get("minutes_by_day") or {},
        "remind": st.get("remind") or {},
    }
    return json.dumps(payload, ensure_ascii=False, indent=1).encode("utf-8")

# ------------------------------------------------------------------ إحصاء الأسبوع
def week_stats(st=None):
    st = st or load()
    since = (now_local().date() - dt.timedelta(days=6)).isoformat()
    done_now = 0
    done_by_subject = {}
    for sid, idx, item in all_items():
        rec = st["items"].get(key(sid, item.get("t"))) or {}
        done = rec.get("done") or ""
        if done and done >= since:
            done_now += 1
            done_by_subject[sid] = done_by_subject.get(sid, 0) + 1
    reviews = sum(int((rec or {}).get("reviews") or 0)
                  for rec in (st.get("items") or {}).values())
    minutes = sum(v for d, v in (st.get("minutes_by_day") or {}).items() if d >= since)
    active_days = len([d for d in (st.get("minutes_by_day") or {}) if d >= since])
    top = None
    if done_by_subject:
        sid = max(done_by_subject, key=lambda k: done_by_subject[k])
        top = (section(sid) or {}).get("n") or sid
    return {
        "done": done_now, "reviews": reviews, "minutes": minutes,
        "active_days": active_days, "top": top,
        "streak": int(st.get("streak") or 0),
    }


def week_stats_text(st=None):
    st = st or load()
    w = week_stats(st)
    done, total, pct = overall(st)
    lines = ["📈 آخر ٧ أيام", ""]
    lines.append("ملفات خلصتها: <b>%d</b>" % w["done"])
    lines.append("دقايق تركيز: <b>%d</b> دقيقة" % w["minutes"])
    lines.append("أيام فيها تركيز: <b>%d</b>/7" % w["active_days"])
    lines.append("مراجعات مسجلة: <b>%d</b>" % w["reviews"])
    if w["top"]:
        lines.append("أكتر مادة اشتغلت عليها: <b>%s</b>" % w["top"])
    lines.append("")
    lines.append("الإجمالي: %s %d%% (%d/%d) · 🔥 %d يوم" % (bar(pct), pct, done, total, w["streak"]))
    if w["done"] == 0:
        lines.append("")
        lines.append("💡 ابدأ بملف واحد النهارده — «📌 النهارده» بتقولك تبدأ منين.")
    return "\n".join(lines)

# ------------------------------------------------------------------ النهارده (كل حاجة في رسالة)
def today_text(st=None):
    st = st or load()
    done, total, pct = overall(st)
    exams = exam_rows(st)
    plan = plan_items(3, st)
    review = review_items(3, st)
    lines = ["📌 النهارده", ""]
    lines.append("%s %d%% (%d/%d) · ⚡ %d XP · 🔥 %d يوم" % (
        bar(pct), pct, done, total, int(st.get("xp") or 0), int(st.get("streak") or 0)))
    if exams:
        near = exams[0]
        lines.append("⏳ أقرب امتحان: %s — %s" % (near["n"], _days_text(near["days"])))
    lines.append("")
    lines.append("📅 الخطة:")
    if plan:
        for sid, idx, title in plan:
            s = section(sid)
            lines.append("• %s — %s" % ((s or {}).get("n") or sid, title))
    else:
        lines.append("• كل الملفات خلصت ✅")
    if review:
        lines.append("")
        lines.append("🔁 راجع كمان:")
        for sid, idx, title, rec in review:
            lines.append("• " + title)
    return "\n".join(lines)


def today_kb(st=None):
    st = st or load()
    kb = []
    for sid, idx, title in plan_items(3, st):
        kb.append([{"text": "📖 " + _clip(title, 46), "callback_data": "p:item:%s:%d" % (sid, idx)}])
    kb.append([{"text": "🗓 خطة الأسبوع", "callback_data": "p:weekplan"},
               {"text": "🔥 قبل الامتحان", "callback_data": "p:sprint"}])
    kb.append([{"text": "🏠 رجوع", "callback_data": "home"}])
    return {"inline_keyboard": kb}

# ------------------------------------------------------------------ مراجعة قبل الامتحان
def sprint_items(days=3, st=None):
    """أقرب امتحان: الملفات المتبقية في مادته + المراجعات الشاملة، موزعة على الأيام."""
    st = st or load()
    exams = exam_rows(st)
    if not exams:
        return []
    near = exams[0]
    sid = near["k"]
    sec = section_full(sid)
    if not sec:
        return []
    items = []
    for i, item in enumerate(sec.get("items") or []):
        if is_done(sid, item.get("t"), st):
            continue
        title = item.get("t") or "ملف"
        score = 0
        if "مراجعة" in title or "شامل" in title:
            score = -1
        items.append((score, i, title))
    items.sort(key=lambda r: (r[0], r[1]))
    picked = [(sid, i, t) for _s, i, t in items]
    if not picked:
        return []
    per_day = max(1, -(-len(picked) // max(1, days)))
    out = []
    cursor = 0
    for d in range(days):
        chunk = picked[cursor:cursor + per_day]
        cursor += per_day
        if not chunk:
            break
        out.append((d + 1, chunk))
    return out


def sprint_text(st=None):
    st = st or load()
    exams = exam_rows(st)
    if not exams:
        return ("🔥 مراجعة قبل الامتحان\n\nسجّل امتحاناتك الأول:\n/exam fiqh 2027-01-05")
    near = exams[0]
    plan = sprint_items(3, st)
    lines = ["🔥 مراجعة قبل الامتحان", ""]
    lines.append("أقرب امتحان: %s — %s" % (near["n"], _days_text(near["days"])))
    lines.append("")
    if not plan:
        lines.append("كل ملفات المادة خلصت ✅ — راجع المراجعة الشاملة والملاحظات.")
        return "\n".join(lines)
    for day, chunk in plan:
        lines.append("اليوم %d:" % day)
        for sid, idx, title in chunk[:4]:
            lines.append("  • " + title)
        if len(chunk) > 4:
            lines.append("  • +%d كمان" % (len(chunk) - 4))
    lines.append("")
    lines.append("كل يوم كمان: ٣ ملفات من «🔁 مراجعة».")
    return "\n".join(lines)

# ------------------------------------------------------------------ تقرير صورة
EMOJI_RE = re.compile("[\U0001F000-\U0001FAFF\u2600-\u27BF\u2B00-\u2BFF\uFE0F\u2190-\u21FF]")


def _plain(text) -> str:
    """يشيل الإيموجي اللي الخط مش بيرسمه (بيطلع مربعات)."""
    return EMOJI_RE.sub("", str(text or "")).strip()


def report_png(path) -> bool:
    """بطاقة تقدم PNG قابلة للمشاركة."""
    try:
        from PIL import Image, ImageDraw, ImageFont
    except Exception:  # noqa: BLE001
        return False
    base = Path(__file__).resolve().parent / "assets"
    fonts = {}
    for name in ("DejaVuSans.ttf", "DejaVuSans-Bold.ttf"):
        f = base / name
        if not f.exists():
            f = Path("/usr/share/fonts/truetype/dejavu") / name
        fonts[name] = str(f)
    try:
        st = load()
        done, total, pct = overall(st)
        W, H = 1000, 1200
        img = Image.new("RGB", (W, H), (18, 22, 30))
        d = ImageDraw.Draw(img)
        gold = (222, 184, 92)
        white = (240, 240, 245)
        dim = (150, 155, 165)
        d.rectangle([0, 0, W, 10], fill=gold)
        f_title = ImageFont.truetype(fonts["DejaVuSans-Bold.ttf"], 52)
        f_big = ImageFont.truetype(fonts["DejaVuSans-Bold.ttf"], 64)
        f_mid = ImageFont.truetype(fonts["DejaVuSans.ttf"], 34)
        f_small = ImageFont.truetype(fonts["DejaVuSans.ttf"], 26)

        def center(text, y, font, fill=white):
            w = d.textlength(str(text), font=font)
            d.text(((W - w) / 2, y), str(text), font=font, fill=fill)

        center("تقرير مذاكرتي", 60, f_title, gold)
        center("%d%%" % pct, 150, f_big)
        center("%d من %d ملف" % (done, total), 240, f_mid, dim)
        # شريط التقدم
        bar_x, bar_y, bar_w, bar_h = 120, 310, W - 240, 26
        d.rounded_rectangle([bar_x, bar_y, bar_x + bar_w, bar_y + bar_h], 13, fill=(40, 46, 58))
        if pct:
            d.rounded_rectangle([bar_x, bar_y, bar_x + int(bar_w * pct / 100), bar_y + bar_h],
                                13, fill=gold)
        center("%d XP   |   سلسلة %d يوم   |   %d دقيقة تركيز" % (
            int(st.get("xp") or 0), int(st.get("streak") or 0), int(st.get("minutes") or 0)),
            370, f_mid)
        y = 450
        d.text((120, y), "بالمواد:", font=f_mid, fill=dim)
        y += 55
        rows = [r for r in sorted(subject_progress(st), key=lambda r: -r["pct"]) if r["total"]]
        for r in rows[:10]:
            d.text((120, y), _plain(r["n"])[:34], font=f_small, fill=white)
            d.rounded_rectangle([640, y + 6, 880, y + 24], 9, fill=(40, 46, 58))
            if r["pct"]:
                d.rounded_rectangle([640, y + 6, 640 + int(240 * r["pct"] / 100), y + 24],
                                    9, fill=gold)
            d.text((900, y), "%d%%" % r["pct"], font=f_small, fill=dim)
            y += 44
        exams = exam_rows(st)
        if exams:
            near = exams[0]
            d.text((120, H - 130), _plain("%s: %s" % (near["n"], _days_text(near["days"])))[:60],
                   font=f_mid, fill=gold)
        d.text((120, H - 70), "مكتبة يوسف — تقدمي", font=f_small, fill=dim)
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        img.save(path, "PNG")
        return True
    except Exception as exc:  # noqa: BLE001
        print("report png failed: %s" % type(exc).__name__, flush=True)
        return False


# ------------------------------------------------------------------ استرجاع النسخة الاحتياطية
BACKUP_KEYS = {
    "progress": "items",
    "items": "items",
    "notes": "notes",
    "exams": "exams",
    "prefs": "prefs",
    "xp": "xp",
    "streak": "streak",
    "best_streak": "best_streak",
    "minutes": "minutes",
    "minutes_by_day": "minutes_by_day",
    "remind": "remind",
    "grades": "grades",
}


def restore_bytes(payload: bytes):
    """يستورد ملف /backup: (نجح؟، رسالة). النسخة القديمة بتتحفظ قبل الاستبدال."""
    try:
        data = json.loads((payload or b"").decode("utf-8"))
    except Exception:  # noqa: BLE001
        return False, "الملف مش JSON صالح — ابعت ملف النسخة الاحتياطية زي ما هو."
    if not isinstance(data, dict):
        return False, "شكل الملف غلط."
    incoming = {}
    for src, dest in BACKUP_KEYS.items():
        if src in data:
            incoming[dest] = data[src]
    if not incoming:
        return False, "الملف ده مش نسخة من البوت."
    cur = load()
    merged = json.loads(json.dumps(cur))
    for dest, value in incoming.items():
        want = DEFAULT.get(dest)
        if isinstance(want, dict):
            if not isinstance(value, dict):
                continue
            merged[dest] = value
        elif isinstance(want, list):
            if isinstance(value, list):
                merged[dest] = value
        elif isinstance(want, int):
            try:
                merged[dest] = int(value or 0)
            except (TypeError, ValueError):
                continue
        else:
            merged[dest] = value
    merged["remind"] = dict(DEFAULT["remind"])
    merged["remind"].update((cur.get("remind") or {}))
    merged["remind"].update((incoming.get("remind") or {}))
    merged["pending_note"] = None
    merged["focus"] = None
    merged["restored_at"] = now_local().isoformat(timespec="seconds")
    try:
        os.makedirs(DATA_DIR, exist_ok=True)
        with open(STATE_PATH + ".before_restore.json", "w", encoding="utf-8") as fh:
            json.dump(cur, fh, ensure_ascii=False)
    except Exception:  # noqa: BLE001
        pass
    save(merged)
    items = merged.get("items") or {}
    done = len([1 for v in items.values() if isinstance(v, dict) and v.get("done")])
    return True, (
        "✅ رجّعت النسخة الاحتياطية\n\n"
        "📚 %d عنصر · ✅ %d خلصتهم\n📝 %d ملاحظة · 📅 %d امتحان\n"
        "⚡ %d XP · 🔥 %d يوم\n\nالنسخة اللي كانت معاك اتحفظت كـ before_restore."
        % (len(items), done, len(merged.get("notes") or {}), len(merged.get("exams") or {}),
           int(merged.get("xp") or 0), int(merged.get("streak") or 0))
    )


# ------------------------------------------------------------------ حاسبة الدرجات
GRADE_TABLE = [(90, "ممتاز"), (80, "جيد جدًا"), (65, "جيد"), (50, "مقبول")]
GRADE_RE = re.compile(r"^(\d+(?:\.\d+)?)\s*/\s*(\d+(?:\.\d+)?)(?:\*(\d+(?:\.\d+)?))?$")


def grade_label(pct):
    for cut, name in GRADE_TABLE:
        if pct >= cut:
            return name
    return "ضعيف"


def grade_stats(sid, st=None) -> dict:
    st = st or load()
    rows = (st.get("grades") or {}).get(sid) or []
    rows = [r for r in rows if isinstance(r, dict) and float(r.get("m") or 0) > 0]
    if not rows:
        return {"n": 0, "pct": None, "best": None, "worst": None}
    pcts = [100.0 * float(r["s"]) / float(r["m"]) for r in rows]
    weighted = [r for r in rows if float(r.get("w") or 0) > 0]
    if weighted and len(weighted) == len(rows):
        total_w = sum(float(r["w"]) for r in weighted)
        pct = sum(100.0 * float(r["s"]) / float(r["m"]) * float(r["w"]) for r in weighted) / total_w
    else:
        pct = sum(pcts) / len(pcts)
    return {"n": len(rows), "pct": pct, "best": max(pcts), "worst": min(pcts)}


def _grade_warn(sid, st=None):
    """تنبيه قصير بعد تسجيل درجة: نازلة عن هدفك أو أوطى درجة في آخر ٥."""
    st = load() if st is None else st
    rows = [r for r in ((st.get("grades") or {}).get(sid) or [])
            if isinstance(r, dict) and float(r.get("m") or 0) > 0]
    if len(rows) < 2:
        return ""
    pcts = [100.0 * float(r["s"]) / float(r["m"]) for r in rows]
    last = pcts[-1]
    bits = []
    target = float((st.get("targets") or {}).get(sid) or 0)
    if target and last < target - 10:
        bits.append("⚠️ أقل من هدفك (%d%%) بـ %d نقطة."
                    % (int(target), int(round(target - last))))
    if len(pcts) >= 3 and last <= min(pcts[-5:]) and pcts.count(last) == 1:
        bits.append("دي أوطى درجة في آخر %d." % min(5, len(pcts)))
    if not bits:
        return ""
    return "\n" + "\n".join(bits) + "\nراجع غلطاتها: <code>/miss %s</code>" % sid


def add_grade(sid, spec, name="", st=None):
    """يسجل درجة زي 18/20 أو 18/20*40 (وزن)."""
    st = st or load()
    raw = (spec or "").strip().replace("٪", "").replace("%", "").replace(" ", "")
    m = GRADE_RE.match(raw)
    if not m:
        return False, "اكتب الدرجة كده: /grade fiqh 18/20 — ولو ليها وزن: /grade fiqh 18/20*40"
    score, total = float(m.group(1)), float(m.group(2))
    weight = float(m.group(3)) if m.group(3) else 0.0
    if total <= 0 or score < 0 or score > total:
        return False, "الدرجة لازم تكون بين ٠ والمجموع."
    sec = section(sid)
    if not sec:
        return False, "المادة «%s» مش موجودة." % sid
    rows = st.setdefault("grades", {}).setdefault(sid, [])
    rows.append({
        "s": score, "m": total, "w": weight,
        "t": (name or "").strip()[:20], "d": today(),
    })
    save(st)
    warn = _grade_warn(sid, st)
    msg = "✅ اتسجلت: %s %g/%g (%d%%)" % (
        (name or sec.get("t") or sid), score, total, int(round(100.0 * score / total)))
    return True, (msg + warn) if warn else msg


def grade_rows_numbered(sid, st=None):
    """درجات مادة مرقّمة من الأقدم للأحدث — نفس الترقيم اللي /grades بيوريه."""
    st = load() if st is None else st
    rows = [r for r in ((st.get("grades") or {}).get(sid) or []) if isinstance(r, dict)]
    return [{"n": i + 1, "s": r.get("s"), "m": r.get("m"), "t": str(r.get("t") or ""),
             "d": str(r.get("d") or "")} for i, r in enumerate(rows)]


def del_grade(sid, index, st=None):
    """يحذف درجة اتدخلت غلط بالرقم اللي في /grades."""
    st = load() if st is None else st
    sid = (sid or "").strip()
    sec = section(sid)
    if not sec:
        return False, "المادة «%s» مش موجودة." % sid
    rows = (st.get("grades") or {}).get(sid) or []
    try:
        want = int(str(index).strip())
    except (TypeError, ValueError):
        return False, "اكتب رقم الدرجة: <code>/delgrade %s 2</code>" % sid
    if want < 1 or want > len(rows):
        return False, "مفيش درجة رقم %d في %s (عندك %d)." % (want, sec.get("t") or sid, len(rows))
    gone = rows.pop(want - 1)
    st.setdefault("grades", {})[sid] = rows
    save(st)
    pct = int(round(100.0 * float(gone.get("s") or 0) / max(1.0, float(gone.get("m") or 1))))
    return True, "🗑 اتشالت: %s %g/%g (%d%%)%s" % (
        sec.get("t") or sid, float(gone.get("s") or 0), float(gone.get("m") or 1), pct,
        (" — %s" % gone.get("t")) if gone.get("t") else "")


def del_mistake_item(index, st=None):
    """يحذف غلطة من البنك بالرقم اللي في /mb (ترقيم المفتوح بس)."""
    st = load() if st is None else st
    bank = st.get("mistake_bank") or []
    try:
        want = int(str(index).strip())
    except (TypeError, ValueError):
        return False, "اكتب رقم الغلطة من <code>/mb</code>: <code>/mbdel 1</code>"
    seen = 0
    for pos, it in enumerate(bank):
        if not isinstance(it, dict) or it.get("fixed"):
            continue
        seen += 1
        if seen == want:
            gone = bank.pop(pos)
            st["mistake_bank"] = bank
            save(st)
            return True, "🗑 اتشالت من بنك الغلطات: «%s»" % _clip(
                str(gone.get("what") or ""), 50)
    return False, "مفيش غلطة مفتوحة رقم %d — شوف القائمة: <code>/mb</code>" % want


def grades_detail_text(sid, st=None) -> str:
    st = st or load()
    sec = section(sid) or {"t": sid}
    rows = [r for r in ((st.get("grades") or {}).get(sid) or []) if isinstance(r, dict)]
    lines = ["🧮 <b>%s</b>" % (sec.get("t") or sid)]
    if not rows:
        lines.append("\nمفيش درجات مسجلة.\nسجّل كده: <code>/grade %s 18/20</code>" % sid)
        return "\n".join(lines)
    for r in rows[-10:]:
        pct = int(round(100.0 * float(r["s"]) / max(1.0, float(r["m"]))))
        name = (" — %s" % r["t"]) if r.get("t") else ""
        lines.append("• %g/%g (%d%%)%s" % (float(r["s"]), float(r["m"]), pct, name))
    g = grade_stats(sid, st)
    if g["pct"] is not None:
        lines.append("\nالمتوسط: <b>%d%%</b> — %s" % (int(round(g["pct"])), grade_label(g["pct"])))
    if (st.get("targets") or {}).get(sid):
        lines.append("\n" + target_text(sid, st).split("\n", 1)[-1].strip())
    return "\n".join(lines)


def grades_text(st=None):
    st = st or load()
    grades = st.get("grades") or {}
    subjects = [sid for sid in grades if (grades.get(sid) or [])]
    if not subjects:
        return (
            "🧮 <b>حاسبة الدرجات</b>\n\nمفيش درجات مسجلة لسه.\n"
            "سجّل درجة أي مادة كده:\n<code>/grade fiqh 18/20</code>\n"
            "ولو ليها وزن: <code>/grade fiqh 18/20*40</code>\n\n"
            "وأنا أحسبلك النسبة والتقدير والمتوسط."
        )
    lines = ["🧮 <b>درجاتي</b>"]
    total = []
    for sid in subjects:
        sec = section(sid) or {"t": sid}
        g = grade_stats(sid, st)
        if g["pct"] is None:
            continue
        total.append(g["pct"])
        lines.append("• %s — <b>%d%%</b> %s (%d درجة)" % (
            sec.get("t") or sid, int(round(g["pct"])), grade_label(g["pct"]), g["n"]))
    if total:
        avg = sum(total) / len(total)
        lines.append("\nالمتوسط العام: <b>%d%%</b> — %s" % (int(round(avg)), grade_label(avg)))
    lines.append("\nزوّد درجة: <code>/grade %s 18/20</code>" % subjects[0])
    return "\n".join(lines)



# ------------------------------------------------------------------ تذكيرات مخصصة
MAX_REMINDERS = 12


def _valid_time(value):
    m = re.match(r"^([01]?\d|2[0-3]):([0-5]\d)$", (value or "").strip())
    return "%02d:%s" % (int(m.group(1)), m.group(2)) if m else None


DAYS_AR = ["الاتنين", "التلات", "الأربع", "الخميس", "الجمعة", "السبت", "الأحد"]
DAY_TOKENS = {
    "mon": 0, "tue": 1, "wed": 2, "thu": 3, "fri": 4, "sat": 5, "sun": 6,
    "monday": 0, "tuesday": 1, "wednesday": 2, "thursday": 3,
    "friday": 4, "saturday": 5, "sunday": 6,
    "الاتنين": 0, "الاثنين": 0, "اتنين": 0, "اثنين": 0,
    "التلات": 1, "الثلاثاء": 1, "تلات": 1, "ثلاثاء": 1,
    "الأربع": 2, "الاربع": 2, "الأربعاء": 2, "الاربعاء": 2, "اربع": 2,
    "الخميس": 3, "خميس": 3,
    "الجمعة": 4, "جمعة": 4,
    "السبت": 5, "سبت": 5,
    "الأحد": 6, "الاحد": 6, "حد": 6,
}
EVERY_DAY_TOKENS = ("كل", "يومي", "كل_يوم", "daily", "everyday", "every", "all")


def parse_days(value):
    """'sun,tue' أو 'الأحد,الثلاثاء' أو 'daily' -> (أيام أسبوع بأرقام الاتنين=0, رسالة خطأ)."""
    raw = (value or "").strip().lower()
    if not raw or raw in EVERY_DAY_TOKENS:
        return [], None
    out = []
    for token in re.split(r"[,\s/|]+", raw):
        token = token.strip()
        if not token:
            continue
        if token in EVERY_DAY_TOKENS:
            return [], None
        if token not in DAY_TOKENS:
            return None, "مش فاهم اليوم «%s» — اكتب زي sun,tue أو الأحد,الثلاثاء." % token
        idx = DAY_TOKENS[token]
        if idx not in out:
            out.append(idx)
    return sorted(out), None


def days_label(days):
    if not days:
        return "كل يوم"
    return " · ".join(DAYS_AR[d] for d in days if 0 <= d < 7)


def add_reminder(text, at, st=None, days=None):
    st = st or load()
    hhmm = _valid_time(at)
    if not hhmm:
        return False, "الوقت لازم يكون كده: 18:30"
    body = (text or "").strip()[:60]
    if not body:
        return False, "اكتب التذكير نفسه: /remind add 18:30 فقه"
    rows = st.setdefault("reminders", [])
    if len(rows) >= MAX_REMINDERS:
        return False, "عندك %d تذكير — امسح واحد الأول." % MAX_REMINDERS
    rows.append({"at": hhmm, "t": body, "on": True, "last": "", "days": list(days or [])})
    save(st)
    return True, "⏰ هفكّرك: %s الساعة %s — %s" % (body, hhmm, days_label(days))


def set_reminder_days(index, value, st=None):
    """تحديد أيام تذكير موجود: /remind days 1 sun,wed"""
    st = st or load()
    rows = st.get("reminders") or []
    try:
        i = int(index) - 1
    except (TypeError, ValueError):
        return False, "اكتب رقم التذكير: /remind days 1 sun,wed"
    if i < 0 or i >= len(rows):
        return False, "مفيش تذكير بالرقم ده."
    days, err = parse_days(value)
    if err:
        return False, err
    rows[i]["days"] = days
    rows[i].pop("snooze", None)
    save(st)
    return True, "⏰ «%s» بقى: %s" % (rows[i].get("t"), days_label(days))


def snooze_reminder(index, minutes=30, st=None):
    """تأجيل تذكير لمدة دقايق: /remind snooze 1 30"""
    st = st or load()
    rows = st.get("reminders") or []
    try:
        i = int(index) - 1
    except (TypeError, ValueError):
        return False, "اكتب كده: /remind snooze 1 30"
    if i < 0 or i >= len(rows):
        return False, "مفيش تذكير بالرقم ده."
    try:
        minutes = int(minutes)
    except (TypeError, ValueError):
        minutes = 30
    minutes = max(5, min(600, minutes))
    when = now_local() + dt.timedelta(minutes=minutes)
    rows[i]["snooze"] = when.isoformat(timespec="minutes")
    rows[i]["on"] = True
    save(st)
    return True, "⏰ «%s» اتأجل لـ %s" % (rows[i].get("t"), when.strftime("%H:%M"))


def del_reminder(index, st=None):
    st = st or load()
    rows = st.get("reminders") or []
    try:
        i = int(index) - 1
    except (TypeError, ValueError):
        return False, "اكتب رقم التذكير: /remind del 1"
    if i < 0 or i >= len(rows):
        return False, "مفيش تذكير بالرقم ده."
    gone = rows.pop(i)
    save(st)
    return True, "اتمسح: %s" % gone.get("t")


def reminders_text(st=None):
    st = st or load()
    rows = st.get("reminders") or []
    if not rows:
        return ("⏰ <b>تذكيراتي</b>\n\nمفيش تذكيرات.\n"
                "زوّد واحد كده: <code>/remind add 18:30 فقه</code>")
    lines = ["⏰ <b>تذكيراتي</b>"]
    for i, r in enumerate(rows, 1):
        days = r.get("days") or []
        extra = "" if not days else " (%s)" % days_label(days)
        lines.append("%d. %s — %s%s" % (i, r.get("at"), r.get("t"), extra))
    lines.append("\nأيام تذكير: <code>/remind days 1 sun,wed</code>")
    lines.append("تأجيل: <code>/remind snooze 1 30</code>")
    lines.append("امسح واحد: <code>/remind del 1</code>")
    return "\n".join(lines)


def due_reminders(now=None, st=None):
    """التذكيرات اللي معادها جه النهارده ولسه ما اتبعتتش."""
    st = st or load()
    if paused_today(st):
        return []
    now = now or now_local()
    hhmm = now.strftime("%H:%M")
    day = now.date().isoformat()
    out = []
    changed = False
    for r in st.get("reminders") or []:
        if not r.get("on", True):
            continue
        sn = r.get("snooze")
        if sn:
            try:
                when = dt.datetime.fromisoformat(sn)
            except (TypeError, ValueError):
                r.pop("snooze", None)
                changed = True
                when = None
            if when is not None:
                if now < when:
                    continue
                r.pop("snooze", None)
                r["last"] = day
                changed = True
                out.append("⏰ (بعد التأجيل) %s" % r.get("t"))
                continue
        days = r.get("days") or []
        if days and now.date().weekday() not in days:
            continue
        if r.get("last") == day:
            continue
        if (r.get("at") or "") > hhmm:
            continue
        r["last"] = day
        changed = True
        out.append("⏰ %s" % r.get("t"))
    for r in (st.get("once_reminders") or []):
        if not isinstance(r, dict):
            continue
        if str(r.get("date") or "")[:10] != day:
            continue
        if r.get("sent") == day:
            continue
        at = str(r.get("at") or "").strip()
        if at and at > hhmm:
            continue
        r["sent"] = day
        changed = True
        out.append("📅 %s" % r.get("t"))
    if changed:
        save(st)
    return out


# ------------------------------------------------------------------ المطلوب في الفاينل
def set_target(sid, pct, st=None):
    st = st or load()
    try:
        pct = float(pct)
    except (TypeError, ValueError):
        return False, "اكتب النسبة اللي عايزها: /target fiqh 90"
    if not 0 < pct <= 100:
        return False, "النسبة لازم تكون بين ١ و١٠٠."
    st.setdefault("targets", {})[sid] = pct
    save(st)
    return True, "🎯 هدفك في %s: %d%%" % ((section(sid) or {}).get("t") or sid, int(pct))


def target_needed(sid, st=None):
    """كام محتاج في اللي فاضل عشان توصل لهدفك — بوزن الدرجات لو موجود."""
    st = st or load()
    target = float((st.get("targets") or {}).get(sid) or 0)
    if not target:
        return None
    rows = [r for r in ((st.get("grades") or {}).get(sid) or [])
            if isinstance(r, dict) and float(r.get("m") or 0) > 0]
    if not rows:
        return {"target": target, "needed": target, "used": 0.0, "left": 100.0, "have": 0.0}
    weighted = [r for r in rows if float(r.get("w") or 0) > 0]
    if weighted and len(weighted) == len(rows):
        used = min(100.0, sum(float(r["w"]) for r in weighted))
        have = sum(100.0 * float(r["s"]) / float(r["m"]) * float(r["w"]) / 100.0 for r in weighted)
        left = max(0.0, 100.0 - used)
        needed = ((target - have) / left * 100.0) if left > 0 else None
        return {"target": target, "needed": needed, "used": used, "left": left, "have": have}
    pcts = [100.0 * float(r["s"]) / float(r["m"]) for r in rows]
    need = target * (len(pcts) + 1) - sum(pcts)
    return {"target": target, "needed": need, "used": 0.0, "left": 100.0,
            "have": sum(pcts) / len(pcts)}


def target_text(sid, st=None):
    st = st or load()
    sec = section(sid) or {"t": sid}
    res = target_needed(sid, st)
    if not res:
        return ("🎯 <b>هدف %s</b>\n\nحدّد الهدف الأول: <code>/target %s 90</code>"
                % (sec.get("t") or sid, sid))
    lines = ["🎯 <b>هدف %s: %d%%</b>" % (sec.get("t") or sid, int(res["target"]))]
    if res["needed"] is None:
        lines.append("\nالدرجات اللي مسجلها خدت كل الوزن — مفيش حاجة فاضلة تحسبها.")
        return "\n".join(lines)
    needed = res["needed"]
    if needed <= 0:
        lines.append("\n🎉 إنت وصلت هدفك خلاص — حافظ على المستوى ده.")
        return "\n".join(lines)
    lines.append("جامع لحد دلوقتي: <b>%d%%</b>" % int(round(res["have"])))
    if res["left"] < 100:
        lines.append("فاضل من الوزن: <b>%d%%</b>" % int(round(res["left"])))
    if needed > 100:
        lines.append("\n⚠️ محتاج <b>%d%%</b> في اللي فاضل — أعلى من ١٠٠، "
                     "يعني الهدف ده محتاج شدّة في المذاكرة." % int(round(needed)))
    else:
        lines.append("\nمحتاج <b>%d%%</b> في اللي فاضل عشان توصل." % int(round(needed)))
    return "\n".join(lines)


def targets_text(st=None):
    st = st or load()
    targets = st.get("targets") or {}
    if not targets:
        return ("🎯 <b>أهدافي</b>\n\nمفيش أهداف.\nحدّد كده: <code>/target fiqh 90</code>")
    lines = ["🎯 <b>أهدافي</b>"]
    for sid, pct in targets.items():
        sec = section(sid) or {"t": sid}
        res = target_needed(sid, st) or {}
        need = res.get("needed")
        tail = ("— محتاج %d%% في الفاينل" % int(round(need))) if need and need > 0 else "— في الطريق"
        lines.append("• %s: %d%% %s" % (sec.get("t") or sid, int(pct), tail))
    return "\n".join(lines)



# ------------------------------------------------------------------ سجل التركيز
def focus_log_text(st=None):
    st = st or load()
    by_day = st.get("minutes_by_day") or {}
    total = int(st.get("minutes") or 0)
    sessions = int(st.get("focus_sessions") or 0)
    start = (now_local().date() - dt.timedelta(days=6)).isoformat()
    week = sum(int(v or 0) for k, v in by_day.items() if k >= start)
    today_min = int(by_day.get(today()) or 0)
    lines = ["📈 <b>سجل التركيز</b>", ""]
    lines.append("النهارده: <b>%d دقيقة</b>" % today_min)
    lines.append("آخر ٧ أيام: <b>%d دقيقة</b>" % week)
    lines.append("الإجمالي: <b>%d دقيقة</b> في %d جلسة" % (total, sessions))
    if sessions:
        lines.append("متوسط الجلسة: <b>%d دقيقة</b>" % int(round(total / sessions)))
    if by_day:
        best_day, best_min = max(by_day.items(), key=lambda kv: int(kv[1] or 0))
        lines.append("أفضل يوم: <b>%s</b> — %d دقيقة" % (best_day, int(best_min or 0)))
    rows = []
    for i in range(6, -1, -1):
        day = (now_local().date() - dt.timedelta(days=i)).isoformat()
        minutes = int(by_day.get(day) or 0)
        mark = "█" * min(10, int(round(minutes / 6.0))) if minutes else "·"
        rows.append("%s %s %d" % (day[5:], mark, minutes))
    lines.append("\n<b>آخر ٧ أيام:</b>")
    lines.extend("<code>%s</code>" % r for r in rows)
    if not sessions:
        lines.append("\nلسه مفيش جلسات — جرّب «⏱ تركيز» ٢٥ دقيقة.")
    else:
        lines.append("\nدقايقك لكل مادة: /focustats")
    return "\n".join(lines)


# ------------------------------------------------------------------ أرشيف اللي خلصته
def archive_rows(st=None):
    st = st or load()
    items = st.get("items") or {}
    done = []
    for k, v in items.items():
        if isinstance(v, dict) and v.get("done"):
            sid, _, title = k.partition("::")
            done.append((str(v["done"])[:10], sid, title))
    done.sort(reverse=True)
    return done


def archive_text(st=None):
    st = st or load()
    done = archive_rows(st)
    if not done:
        return ("🗂 <b>أرشيفي</b>\n\nلسه مفيش حاجة خلصتها.\n"
                "أول ما تعلّم عنصر «✅ خلصته» هيظهر هنا بالتاريخ.")
    by_month = {}
    for day, sid, _title in done:
        by_month.setdefault(day[:7], []).append((day, sid, _title))
    lines = ["🗂 <b>أرشيفي</b> — %d عنصر خلصته" % len(done), ""]
    for month in sorted(by_month, reverse=True)[:6]:
        rows = by_month[month]
        lines.append("<b>%s</b> — %d عنصر" % (month, len(rows)))
        for day, sid, title in rows[:5]:
            sec = section(sid) or {"t": sid}
            lines.append("• %s — %s: %s" % (day[5:], sec.get("t") or sid, _clip(title, 34)))
        if len(rows) > 5:
            lines.append("  و%d كمان" % (len(rows) - 5))
        lines.append("")
    if len(done) >= 3:
        lines.append("👏 %d عنصر خلصتهم — كمّل على نفس الحال." % len(done))
    return "\n".join(lines).strip()



# ------------------------------------------------------------------ تقويم الشهر
MONTHS_AR = ["يناير", "فبراير", "مارس", "أبريل", "مايو", "يونيو", "يوليو",
             "أغسطس", "سبتمبر", "أكتوبر", "نوفمبر", "ديسمبر"]
DAY_LETTERS = ["ح", "ن", "ث", "ر", "خ", "ج", "س"]


def month_calendar(st=None, when=None):
    """تقويم الشهر الحالي: أيام فيه امتحان أو تذكير أو مذاكرة."""
    st = st or load()
    today_d = now_local().date()
    when = when or today_d
    first = when.replace(day=1)
    days_in_month = ((first.replace(day=28) + dt.timedelta(days=4)).replace(day=1)
                     - dt.timedelta(days=1)).day
    exams = {}
    for row in exam_rows(st):
        try:
            d = dt.date.fromisoformat(row["date"])
        except (TypeError, ValueError):
            continue
        if d.year == first.year and d.month == first.month:
            sec = section(row["k"]) or {}
            exams.setdefault(d.day, []).append(sec.get("t") or row["n"])
    done_days = set()
    for k, v in (st.get("items") or {}).items():
        if isinstance(v, dict) and v.get("done"):
            raw = str(v["done"])[:10]
            if raw[:7] == first.isoformat()[:7]:
                try:
                    done_days.add(int(raw[8:10]))
                except ValueError:
                    continue
    return {
        "year": first.year, "month": first.month, "days": days_in_month,
        # التقويم بيبدأ بالسبت: Python بيعد من الاثنين (0)، فبنزح ٢
        "start_weekday": (first.weekday() + 1) % 7, "exams": exams,
        "done_days": done_days, "today": today_d.day if today_d.month == first.month else None,
    }


def calendar_text(st=None, when=None):
    cal = month_calendar(st, when)
    lines = ["🗓 <b>%s %d</b>" % (MONTHS_AR[cal["month"] - 1], cal["year"]), ""]
    lines.append(" ".join(DAY_LETTERS))
    row = ["  "] * cal["start_weekday"]
    for day in range(1, cal["days"] + 1):
        mark = "%2d" % day
        if day in cal["exams"]:
            mark = "%2d❗" % day
        elif day in cal["done_days"]:
            mark = "%2d✓" % day
        row.append(mark)
        if len(row) == 7:
            lines.append(" ".join(row))
            row = []
    if row:
        lines.append(" ".join(row))
    lines.append("")
    if cal["exams"]:
        lines.append("<b>امتحانات الشهر:</b>")
        for day in sorted(cal["exams"]):
            lines.append("• %d — %s" % (day, "، ".join(cal["exams"][day])))
    else:
        lines.append("مفيش امتحانات متسجلة الشهر ده — سجّل: /exam fiqh 2027-01-05")
    if cal["done_days"]:
        lines.append("")
        lines.append("✓ أيام ذاكرت فيها: <b>%d</b> يوم" % len(cal["done_days"]))
    return "\n".join(lines)


# ------------------------------------------------------------------ ملاحظة سريعة على مادة
def add_quick_note(sid, text, st=None):
    st = st or load()
    if not section(sid):
        return False, "المادة «%s» مش موجودة." % sid
    body = (text or "").strip()[:500]
    if not body:
        return False, "اكتب الملاحظة: /note fiqh راجع الباب التاني"
    key_sid = "%s::*" % sid
    notes = st.setdefault("notes", {})
    old = notes.get(key_sid) or ""
    line = "[%s] %s" % (today()[5:], body)
    notes[key_sid] = (old + "\n" + line).strip()
    save(st)
    return True, "📝 اتحفظت على %s" % ((section(sid) or {}).get("t") or sid)


def subject_notes(sid, st=None):
    st = st or load()
    raw = (st.get("notes") or {}).get("%s::*" % sid) or ""
    return [ln for ln in raw.split("\n") if ln.strip()]



# ------------------------------------------------------------------ تركيز بمدة تختارها
FOCUS_MIN, FOCUS_MAX = 5, 120


def focus_start_custom(minutes, st=None):
    """يبدأ جلسة تركيز بأي مدة بين ٥ و١٢٠ دقيقة."""
    st = st or load()
    try:
        minutes = int(minutes)
    except (TypeError, ValueError):
        return False, "اكتب المدة بالدقايق: /focus 40"
    if not FOCUS_MIN <= minutes <= FOCUS_MAX:
        return False, "المدة لازم تكون بين %d و%d دقيقة." % (FOCUS_MIN, FOCUS_MAX)
    focus_start(minutes)
    return True, "⏱ جلسة %d دقيقة بدأت — سيب الموبايل بعيد." % minutes


def focus_kb(st=None):
    st = st or load()
    rows = []
    line = []
    for m in FOCUS_PRESETS:
        line.append({"text": "⏱ %d" % m, "callback_data": "p:foc:%d" % m})
        if len(line) == 3:
            rows.append(line)
            line = []
    if line:
        rows.append(line)
    f = st.get("focus")
    if f:
        rows.insert(0, [{"text": "✅ خلصت / إلغاء", "callback_data": "p:focus:done"}])
    rows.append([{"text": "📈 سجل التركيز", "callback_data": "p:focuslog"},
                 {"text": "📋 سجل الجلسات", "callback_data": "p:sessions"}])
    rows.append([{"text": "🎯 هدف التركيز", "callback_data": "p:fgoal"}])
    rows.append([{"text": "🔙 رجوع", "callback_data": "home"}])
    return {"inline_keyboard": rows}


# ------------------------------------------------------------------ مشاركة خطة النهارده
def share_plan_url(st=None):
    """لينك واتساب جاهز فيه خطة النهارده — يبعتها لنفسه أو لأي حد."""
    st = st or load()
    lines = ["خطة النهارده:"]
    for sid, idx, title in plan_items(4, st):
        sec = section(sid) or {}
        lines.append("• %s — %s" % (sec.get("t") or sid, title))
    exams = exam_rows(st)
    if exams:
        lines.append("⏳ أقرب امتحان: %s (%s)" % (exams[0]["n"], _days_text(exams[0]["days"])))
    if len(lines) == 1:
        lines.append("كل الملفات خلصت — يوم مراجعة خفيف.")
    body = "\n".join(lines)
    from urllib.parse import quote

    return "https://wa.me/?text=" + quote(body, safe=""), body



# ------------------------------------------------------------------ لوحة المواد
def subjects_board_text(st=None):
    """كل المواد في نظرة واحدة: نسبة الإنجاز واللي فاضل في كل واحدة."""
    st = st or load()
    rows = [r for r in subject_progress(st) if r["total"]]
    if not rows:
        return "📚 <b>موادي</b>\n\nمفيش مواد متاحة دلوقتي."
    rows.sort(key=lambda r: (-r["pct"], r["n"]))
    done, total, pct = overall(st)
    lines = ["📚 <b>موادي</b> — %s %d%% (%d/%d)" % (bar(pct), pct, done, total), ""]
    for r in rows:
        lines.append("%s%s %s %d%% (%d/%d)" % (
            (r.get("emoji") or ""), r["n"], bar(r["pct"], 8), r["pct"], r["done"], r["total"]))
    finished = [r for r in rows if r["pct"] >= 100]
    behind = [r for r in rows if r["pct"] < 50]
    lines.append("")
    if finished:
        lines.append("✅ خلّصت: " + "، ".join(r["n"] for r in finished))
    if behind:
        lines.append("⏳ محتاجة شغل: " + "، ".join("%s (%d%%)" % (r["n"], r["pct"]) for r in behind[:4]))
        lines.append("المواد اللي بقالها فترة من غير شغل: /neglected")
    elif not finished:
        lines.append("👌 كل المواد فوق النص — كمّل.")
    return "\n".join(lines)


def subjects_board_kb(st=None):
    st = st or load()
    rows = []
    line = []
    for r in [x for x in subject_progress(st) if x["total"]][:8]:
        line.append({"text": "%s %d%%" % (r["n"][:12], r["pct"]),
                     "callback_data": "p:subj:%s" % r["k"]})
        if len(line) == 2:
            rows.append(line)
            line = []
    if line:
        rows.append(line)
    rows.append([{"text": "📊 تقدمي", "callback_data": "p:stats"},
                 {"text": "🔙 رجوع", "callback_data": "home"}])
    return {"inline_keyboard": rows}


# ------------------------------------------------------------------ أسبوعين ورا بعض
def _range_done(st, start, end):
    """عدد الملفات اللي خلصت في فترة + دقايق التركيز فيها."""
    done = 0
    for _sid, _idx, item in all_items():
        rec = st["items"].get(key(_sid, item.get("t"))) or {}
        raw = str(rec.get("done") or "")[:10]
        if raw and start <= raw <= end:
            done += 1
    minutes = sum(int(v or 0) for d, v in (st.get("minutes_by_day") or {}).items()
                  if start <= d <= end)
    return done, minutes


def two_weeks_text(st=None):
    st = st or load()
    today_d = now_local().date()
    this_end = today_d.isoformat()
    this_start = (today_d - dt.timedelta(days=6)).isoformat()
    last_end = (today_d - dt.timedelta(days=7)).isoformat()
    last_start = (today_d - dt.timedelta(days=13)).isoformat()
    d1, m1 = _range_done(st, this_start, this_end)
    d2, m2 = _range_done(st, last_start, last_end)
    # كل ملف خلصته = 15 XP، وكل دقيقة تركيز = 1 XP (نفس حساب البوت)
    xp1, xp2 = d1 * 15 + m1, d2 * 15 + m2
    lines = ["⚖️ <b>الأسبوع ده مقابل اللي فات</b>", ""]

    def line(label, now_v, old_v, unit=""):
        diff = now_v - old_v
        arrow = "⬆️ +%d" % diff if diff > 0 else ("⬇️ %d" % diff if diff < 0 else "➖ زي ما هو")
        return "%s: <b>%d%s</b> (كان %d) — %s" % (label, now_v, unit, old_v, arrow)

    lines.append(line("📚 ملفات خلصتها", d1, d2))
    lines.append(line("⏱ دقايق تركيز", m1, m2, " دقيقة"))
    lines.append(line("⚡ XP", xp1, xp2))
    lines.append("")
    if d1 > d2 or m1 > m2:
        lines.append("🏆 الأسبوع ده أحسن — كمّل بنفس الروتين.")
    elif d1 < d2 and m1 < m2:
        lines.append("💪 الأسبوع ده أهدى — ابدأ بملف واحد النهارده.")
    else:
        lines.append("↔️ نفس المستوى تقريبًا — زوّد ملف واحد بس وهتفرق.")
    return "\n".join(lines)



# ------------------------------------------------------------------ هدف اليوم
GOAL_CHOICES = [1, 2, 3, 5]


def daily_goal_files(st=None) -> int:
    st = st or load()
    try:
        n = int((st.get("daily_goal") or {}).get("files") or 1)
    except (TypeError, ValueError):
        n = 1
    return max(1, min(10, n))


def set_daily_goal_files(n, st=None):
    st = st or load()
    try:
        n = int(n)
    except (TypeError, ValueError):
        return False, "اكتب رقم من ١ لـ١٠: /goal 2"
    if not 1 <= n <= 10:
        return False, "الهدف لازم يكون من ١ لـ١٠ ملفات."
    st["daily_goal"] = {"files": n}
    save(st)
    return True, "🎯 هدفك اليومي بقى %d ملف." % n


def done_today(st=None) -> int:
    st = st or load()
    day = today()
    return sum(1 for rec in (st.get("items") or {}).values()
               if isinstance(rec, dict) and str(rec.get("done") or "")[:10] == day)


def goal_text_daily(st=None):
    st = st or load()
    goal = daily_goal_files(st)
    done = done_today(st)
    pct = min(100, int(round(100.0 * done / goal))) if goal else 0
    minutes = int((st.get("minutes_by_day") or {}).get(today()) or 0)
    lines = ["🎯 <b>هدف اليوم</b>", ""]
    lines.append("%s <b>%d/%d ملف</b> (%d%%)" % (bar(pct), done, goal, pct))
    lines.append("⏱ تركيز النهارده: <b>%d دقيقة</b>" % minutes)
    if done >= goal:
        lines.append("\n✅ خلّصت هدفك النهارده — عاش! زوّد ملف لو لسه فاضي.")
    else:
        lines.append("\nفاضل <b>%d ملف</b> — «📌 النهارده» بتقولك تبدأ منين." % (goal - done))
    rows = []
    line = []
    for n in GOAL_CHOICES:
        line.append({"text": "🎯 %d" % n, "callback_data": "p:dgoal:%d" % n})
        if len(line) == 2:
            rows.append(line)
            line = []
    if line:
        rows.append(line)
    rows.append([{"text": "📌 النهارده", "callback_data": "p:today"},
                 {"text": "🔙 رجوع", "callback_data": "home"}])
    return "\n".join(lines), {"inline_keyboard": rows}


# ------------------------------------------------------------------ جاهزية كل مادة
def readiness_rows(st=None):
    """لكل مادة فيها امتحان: نسبة الإنجاز، الأيام الباقية، والسرعة المطلوبة."""
    st = st or load()
    out = []
    for sid, date_str in (st.get("exams") or {}).items():
        try:
            d = dt.date.fromisoformat(str(date_str))
        except (TypeError, ValueError):
            continue
        left = (d - now_local().date()).days
        items = (section(sid) or {}).get("items") or []
        done = sum(1 for it in items
                   if (st["items"].get(key(sid, it.get("t"))) or {}).get("done"))
        total = len(items)
        rem = max(0, total - done)
        pct = int(round(100.0 * done / total)) if total else 0
        per_day = (rem / left) if left > 0 else float(rem)
        out.append({"k": sid, "n": (section(sid) or {}).get("n") or sid,
                    "left": left, "done": done, "total": total, "rem": rem,
                    "pct": pct, "per_day": per_day})
    out.sort(key=lambda r: (r["left"], -r["rem"]))
    return out


def readiness_text(st=None):
    rows = readiness_rows(st)
    if not rows:
        return ("🎓 <b>جاهزيتي للامتحانات</b>\n\nمفيش امتحانات متسجلة.\n"
                "سجّل: <code>/exam fiqh 2027-01-05</code>")
    lines = ["🎓 <b>جاهزيتي للامتحانات</b>", ""]
    for r in rows:
        if r["left"] < 0:
            head = "✔️ %s — الامتحان عدّى" % r["n"]
        elif r["left"] == 0:
            head = "🔴 %s — الامتحان النهارده" % r["n"]
        else:
            head = "⏳ %s — فاضل %d يوم" % (r["n"], r["left"])
        lines.append(head)
        lines.append("%s %d%% (%d/%d) · فاضل %d ملف" % (bar(r["pct"], 8), r["pct"],
                                                       r["done"], r["total"], r["rem"]))
        if r["rem"] == 0:
            lines.append("✅ جاهز — راجع بس.")
        elif r["left"] <= 0:
            lines.append("🔥 محتاج تخلّص الباقي النهارده.")
        elif r["per_day"] <= 1:
            lines.append("👌 ملف واحد في اليوم يكفّي.")
        elif r["per_day"] <= 2:
            lines.append("💪 محتاج ~%d ملف في اليوم." % int(round(r["per_day"])))
        else:
            lines.append("⚠️ محتاج ~%d ملف في اليوم — ابدأ بدري." % int(round(r["per_day"])))
        lines.append("")
    return "\n".join(lines).strip()



# ------------------------------------------------------------------ تصدير درجاتي
def grades_csv(st=None) -> bytes:
    """ملف CSV بكل الدرجات المسجلة — يفتحه في إكسل أو يبعته لأي حد."""
    st = st or load()
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(["subject", "label", "score", "max", "percent", "weight", "date"])
    for sid, rows in (st.get("grades") or {}).items():
        sec = section(sid) or {}
        for r in rows or []:
            if not isinstance(r, dict):
                continue
            try:
                mx = float(r.get("m") or 0)
                sc = float(r.get("s") or 0)
            except (TypeError, ValueError):
                continue
            pct = int(round(100.0 * sc / mx)) if mx else 0
            w.writerow([sec.get("n") or sid, r.get("t") or "", r.get("s"), r.get("m"),
                        pct, r.get("w") or 0, r.get("d") or ""])
    return buf.getvalue().encode("utf-8-sig")


# ------------------------------------------------------------------ آخر اللي اشتغلت عليه
def recent_rows(st=None, limit=10):
    """آخر العناصر اللي خلصتها أو راجعتها — بالأحدث."""
    st = st or load()
    out = []
    for k, rec in (st.get("items") or {}).items():
        if not isinstance(rec, dict):
            continue
        sid, _, title = k.partition("::")
        day = str(rec.get("done") or "")[:10]
        nxt = str(rec.get("next") or "")[:10]
        if day:
            out.append((day, "done", sid, title, int(rec.get("reviews") or 0)))
        elif nxt:
            out.append((nxt, "review", sid, title, int(rec.get("reviews") or 0)))
    out.sort(reverse=True)
    return out[:limit]


def recent_text(st=None):
    st = st or load()
    rows = recent_rows(st)
    if not rows:
        return ("📌 <b>آخر اللي اشتغلت عليه</b>\n\nلسه مفيش حاجة.\n"
                "أول ما تعلّم ملف «✅ خلصته» هيظهر هنا.")
    lines = ["📌 <b>آخر اللي اشتغلت عليه</b>", ""]
    for day, kind, sid, title, reviews in rows:
        sec = section(sid) or {}
        tag = "✅" if kind == "done" else "🔁"
        extra = " · %d مراجعة" % reviews if reviews else ""
        lines.append("%s %s — %s: %s%s" % (tag, day[5:], sec.get("n") or sid,
                                           _clip(title, 34), extra))
    lines.append("")
    lines.append("المجموع: <b>%d</b> ملف اتلمس." % len([1 for k, r in (st.get("items") or {}).items()
                                                    if isinstance(r, dict) and r.get("done")]))
    return "\n".join(lines)



# ------------------------------------------------------------------ تقرير الشهر
MONTHS_AR_SHORT = ["يناير", "فبراير", "مارس", "أبريل", "مايو", "يونيو", "يوليو",
                   "أغسطس", "سبتمبر", "أكتوبر", "نوفمبر", "ديسمبر"]


def month_stats(st=None, when=None):
    st = st or load()
    now_d = now_local().date()
    when = when or now_d
    prefix = "%04d-%02d" % (when.year, when.month)
    done = 0
    by_subject = {}
    for k, rec in (st.get("items") or {}).items():
        if not isinstance(rec, dict):
            continue
        day = str(rec.get("done") or "")[:10]
        if day[:7] != prefix:
            continue
        done += 1
        sid = k.split("::", 1)[0]
        by_subject[sid] = by_subject.get(sid, 0) + 1
    minutes = sum(int(v or 0) for d, v in (st.get("minutes_by_day") or {}).items()
                  if str(d)[:7] == prefix)
    active_days = len([d for d in (st.get("minutes_by_day") or {}) if str(d)[:7] == prefix])
    sessions = int(st.get("focus_sessions") or 0)
    return {"prefix": prefix, "month": when.month, "year": when.year, "done": done,
            "minutes": minutes, "active_days": active_days, "by_subject": by_subject,
            "sessions": sessions}


def month_extra_lines(st=None, when=None):
    """سطور إضافية لتقرير الشهر: مقارنة بالشهر اللي فات + امتحانات + درجات + مواد مهملة."""
    st = st or load()
    when = when or now_local().date()
    m = month_stats(st, when)
    first = dt.date(when.year, when.month, 1)
    prev = month_stats(st, first - dt.timedelta(days=1))
    prefix = m["prefix"]
    out = []

    def _delta(now_n, before):
        diff = int(now_n) - int(before)
        if not before:
            return "" if not now_n else " (أول شهر)"
        if diff > 0:
            return " ⬆️ +%d" % diff
        if diff < 0:
            return " ⬇️ %d" % abs(diff)
        return " ="

    if prev["done"] or prev["minutes"]:
        out.append("")
        out.append("📈 <b>مقارنة بالشهر اللي فات:</b>")
        out.append("• ملفات: %d%s" % (m["done"], _delta(m["done"], prev["done"])))
        out.append("• تركيز: %d دقيقة%s" % (m["minutes"], _delta(m["minutes"], prev["minutes"])))

    pcts = []
    for _sid, rows in (st.get("exam_results") or {}).items():
        for r in rows or []:
            if not isinstance(r, dict) or str(r.get("d") or "")[:7] != prefix:
                continue
            try:
                pcts.append(100.0 * float(r.get("s") or 0) / float(r.get("m") or 1))
            except (TypeError, ValueError, ZeroDivisionError):
                continue
    gs = []
    for _sid, rows in (st.get("grades") or {}).items():
        for r in rows or []:
            if not isinstance(r, dict) or str(r.get("d") or "")[:7] != prefix:
                continue
            try:
                gs.append(100.0 * float(r.get("s") or 0) / float(r.get("m") or 1))
            except (TypeError, ValueError, ZeroDivisionError):
                continue
    if pcts or gs:
        out.append("")
        out.append("📊 <b>أرقام الشهر:</b>")
        if pcts:
            out.append("• امتحانات: %d — متوسط %d%%" % (len(pcts), int(round(sum(pcts) / len(pcts)))))
        if gs:
            out.append("• درجات مسجلة: %d — متوسط %d%%" % (len(gs), int(round(sum(gs) / len(gs)))))

    idle = [r for r in subject_progress(st) if r["total"] and r["k"] not in m["by_subject"]]
    if idle and m["done"]:
        out.append("😴 ولا ملف في: %s" % _clip("، ".join(r["n"] for r in idle[:4]), 70))

    if m["done"] and m["active_days"]:
        per = m["done"] / float(max(m["active_days"], 1))
        if per >= 1.5:
            out.append("💪 بتخلص %.1f ملف في اليوم اللي بتذاكر فيه." % per)
        else:
            out.append("💡 معدلك %.1f ملف في اليوم — ملف زيادة كل يوم بتذاكر فيه بتفرق." % per)
    elif not m["done"]:
        out.append("🎯 هدف الشهر: ملف واحد كل يوم = ٣٠ ملف.")
    return out


def month_text(st=None, when=None):
    st = st or load()
    m = month_stats(st, when)
    name = MONTHS_AR_SHORT[m["month"] - 1]
    lines = ["📊 <b>تقرير %s %d</b>" % (name, m["year"]), ""]
    lines.append("📚 ملفات خلصتها: <b>%d</b>" % m["done"])
    lines.append("⏱ دقايق تركيز: <b>%d</b> دقيقة" % m["minutes"])
    lines.append("📅 أيام فيها تركيز: <b>%d</b>" % m["active_days"])
    if m["by_subject"]:
        lines.append("")
        lines.append("<b>أكتر المواد:</b>")
        for sid, n in sorted(m["by_subject"].items(), key=lambda kv: -kv[1])[:5]:
            sec = section(sid) or {}
            lines.append("• %s — %d ملف" % (sec.get("n") or sid, n))
    lines.extend(month_extra_lines(st, when))
    done_all, total_all, pct_all = overall(st)
    lines.append("")
    lines.append("الإجمالي: %s %d%% (%d/%d)" % (bar(pct_all), pct_all, done_all, total_all))
    if m["done"] == 0 and m["minutes"] == 0:
        lines.append("\n💡 الشهر لسه فاضي — ملف واحد النهارده يكفي تبدأ.")
    elif m["active_days"] >= 15:
        lines.append("\n🔥 شهر منتظم — كمّل بنفس المعدل.")
    else:
        lines.append("\n👌 محتاج أيام أكتر — «⏱ تركيز» ٢٥ دقيقة بتحسب.")
    return "\n".join(lines)


# ------------------------------------------------------------------ بحث في الملاحظات
def search_notes(query, st=None, limit=15):
    st = st or load()
    q = (query or "").strip().lower()
    if not q:
        return []
    out = []
    for k, body in (st.get("notes") or {}).items():
        if not isinstance(body, str):
            continue
        if q not in body.lower():
            continue
        sid, _, title = k.partition("::")
        sec = section(sid) or {}
        out.append({
            "sid": sid, "subject": sec.get("n") or sid,
            "item": "ملاحظة عامة" if title == "*" else title,
            "body": body,
        })
    return out[:limit]


def notes_search_text(query, st=None):
    rows = search_notes(query, st)
    head = "🔎 <b>بحث في الملاحظات</b> — «%s»" % (query or "")
    if not rows:
        return head + "\n\nمفيش ملاحظات فيها الكلمة دي.\nجرّب كلمة أقصر."
    lines = [head, ""]
    for r in rows:
        snippet = _clip(r["body"].replace("\n", " "), 90)
        lines.append("• <b>%s</b> — %s\n  %s" % (r["subject"], r["item"], snippet))
    lines.append("")
    lines.append("النتايج: <b>%d</b>" % len(rows))
    return "\n".join(lines)



# ------------------------------------------------------------------ المعدل التراكمي
def subject_weight(sid, st=None):
    try:
        return max(1, min(10, int(get_pref(sid, "weight", 1, st) or 1)))
    except (TypeError, ValueError):
        return 1


def set_subject_weight(sid, weight, st=None):
    st = st or load()
    if not section(sid):
        return False, "المادة «%s» مش موجودة." % sid
    try:
        w = int(weight)
    except (TypeError, ValueError):
        return False, "الوزن لازم يكون رقم من ١ لـ١٠."
    if not 1 <= w <= 10:
        return False, "الوزن لازم يكون من ١ لـ١٠."
    st.setdefault("prefs", {}).setdefault(sid, {})["weight"] = w
    save(st)
    return True, "⚖️ وزن %s بقى %d." % ((section(sid) or {}).get("n") or sid, w)


def gpa_rows(st=None):
    """متوسط كل مادة + وزنها، والمعدل المرجّح."""
    st = st or load()
    rows = []
    for sid in (st.get("grades") or {}):
        g = grade_stats(sid, st)
        if g["pct"] is None:
            continue
        rows.append({"k": sid, "n": (section(sid) or {}).get("n") or sid,
                     "pct": g["pct"], "w": subject_weight(sid, st), "count": g["n"]})
    rows.sort(key=lambda r: -r["pct"])
    return rows


def gpa_value(st=None):
    rows = gpa_rows(st)
    if not rows:
        return None
    total_w = sum(r["w"] for r in rows)
    if not total_w:
        return None
    return sum(r["pct"] * r["w"] for r in rows) / total_w


def gpa_text(st=None):
    st = st or load()
    rows = gpa_rows(st)
    if not rows:
        return ("🧮 <b>المعدل التراكمي</b>\n\nمفيش درجات مسجلة.\n"
                "سجّل درجة: <code>/grade fiqh 18/20</code>")
    gpa = gpa_value(st) or 0
    lines = ["🧮 <b>المعدل التراكمي</b>", ""]
    lines.append("المعدل: <b>%d%%</b> — %s" % (int(round(gpa)), grade_label(gpa)))
    lines.append("")
    for r in rows:
        lines.append("• %s: <b>%d%%</b> × %d (%d درجة)" % (r["n"], int(round(r["pct"])),
                                                          r["w"], r["count"]))
    lines.append("")
    lines.append("غيّر وزن مادة: <code>/gpa fiqh 3</code>")
    best = rows[0]
    worst = rows[-1]
    if len(rows) > 1:
        lines.append("💪 أقوى مادة: %s · أضعف مادة: %s" % (best["n"], worst["n"]))
    return "\n".join(lines)



# ------------------------------------------------------------------ خطة المادة قبل امتحانها
def subject_remaining(sid, st=None):
    """ملفات المادة اللي لسه ما خلصتش — (index, title)."""
    st = st or load()
    s = section_full(sid) or {}
    out = []
    for i, item in enumerate(s.get("items") or []):
        if is_done(sid, item.get("t"), st):
            continue
        out.append((i, item.get("t") or "ملف"))
    return out


def subject_rate(sid, st=None, days=14):
    """معدلك في المادة دي: ملف/يوم على آخر N يوم."""
    st = st or load()
    today_d = now_local().date()
    start = (today_d - dt.timedelta(days=days - 1)).isoformat()
    n = 0
    for _sid, _idx, item in all_items():
        if _sid != sid:
            continue
        rec = st["items"].get(key(_sid, item.get("t"))) or {}
        day = str(rec.get("done") or "")[:10]
        if day and day >= start:
            n += 1
    return n / float(days)


def exam_plan_subject(sid, st=None):
    """حسابات الخطة لمادة واحدة: فاضل كام، لازم كام في اليوم، وهل أنت على المسار."""
    st = st or load()
    exams = {r["k"]: r for r in exam_rows(st)}
    ex = exams.get(sid)
    sec = section(sid) or {"k": sid, "n": sid}
    rem = subject_remaining(sid, st)
    rate = subject_rate(sid, st)
    out = {"sid": sid, "name": sec.get("n") or sid, "left": len(rem), "remaining": rem,
           "rate": rate, "exam": None, "days": None, "need": None, "on_track": None,
           "finish": None, "late_days": None}
    if not ex:
        return out
    days = int(ex.get("days"))
    out["exam"] = ex.get("date")
    out["days"] = days
    if days <= 0:
        out["need"] = out["left"]
        out["on_track"] = out["left"] == 0
        return out
    out["need"] = int(-(-len(rem) // days)) if rem else 0
    if not rem:
        out["on_track"] = True
        out["finish"] = now_local().date()
        out["late_days"] = 0
        return out
    if rate > 0:
        need_days = int(-(-len(rem) / rate))
        finish = now_local().date() + dt.timedelta(days=need_days)
        out["finish"] = finish
        out["late_days"] = max(0, (finish - now_local().date()).days - days)
        out["on_track"] = out["late_days"] == 0
    else:
        out["on_track"] = False
    return out


def examplan_text(sid=None, st=None):
    """خطة الأيام قبل الامتحان: لمادة واحدة لو اتبعت sid، أو جدول لكل المواد."""
    st = st or load()
    if sid:
        sec = section(sid)
        if not sec:
            return ("المادة «%s» مش موجودة — /board يشوف أكواد المواد." % sid)
        p = exam_plan_subject(sid, st)
        lines = ["🗓 <b>خطة %s قبل الامتحان</b>" % (sec.get("n") or sid), ""]
        if not p["exam"]:
            lines.append("مفيش امتحان متسجل للمادة دي.")
            lines.append("سجّله: <code>/exam %s 2027-01-05</code>" % sid)
            lines.append("")
            lines.append("فاضل في المادة: <b>%d</b> ملف." % p["left"])
            return "\n".join(lines)
        left_days = p["days"]
        if left_days > 0:
            lines.append("امتحانك: <b>%s</b> — فاضل <b>%d</b> يوم." % (p["exam"], left_days))
        elif left_days == 0:
            lines.append("امتحانك <b>النهارده</b> (%s)." % p["exam"])
        else:
            lines.append("امتحانك كان <b>%s</b> — عدّى." % p["exam"])
        lines.append("فاضل في المادة: <b>%d</b> ملف." % p["left"])
        if p["left"] == 0:
            lines.append("")
            lines.append("✅ خلّصت كل ملفات المادة — راجع ملاحظاتك والصعب.")
            return "\n".join(lines)
        if left_days > 0:
            lines.append("لازم تعمل: <b>%d</b> ملف في اليوم عشان تخلص قبل الامتحان." % p["need"])
        lines.append("معدلك الحالي: <b>%.1f</b> ملف/يوم." % p["rate"])
        if p["finish"] and p["late_days"]:
            lines.append("⚠️ بالمعدل ده هتخلص <b>%s</b> — متأخر <b>%d</b> يوم عن الامتحان."
                         % (p["finish"].isoformat(), p["late_days"]))
        elif p["finish"] and left_days >= 0:
            lines.append("✅ بالمعدل ده هتخلص <b>%s</b> — على المسار." % p["finish"].isoformat())
        elif p["rate"] <= 0:
            lines.append("⚠️ مفيش إنجاز في المادة دي آخر ١٤ يوم.")
        lines.append("")
        lines.append("<b>النهارده:</b>")
        take = max(1, p["need"] or 1)
        for i, (idx, title) in enumerate(p["remaining"][:take], 1):
            lines.append("  %d. %s" % (i, _clip(title, 50)))
        if len(p["remaining"]) > take:
            lines.append("  <i>وفاضل %d ملف بعدهم.</i>" % (len(p["remaining"]) - take))
        lines.append("")
        lines.append("خطط كل المواد: <code>/examplan</code>")
        return "\n".join(lines)

    rows = exam_rows(st)
    lines = ["🗓 <b>خطط المواد قبل الامتحانات</b>", ""]
    if not rows:
        lines.append("مفيش امتحانات متسجلة.")
        lines.append("سجّل: <code>/exam fiqh 2027-01-05</code>")
        return "\n".join(lines)
    late = 0
    for r in rows:
        p = exam_plan_subject(r["k"], st)
        flag = ""
        if p["left"] == 0:
            flag = "✅ خلصت"
        elif p["on_track"]:
            flag = "✅ على المسار"
        elif p["late_days"]:
            flag = "⚠️ متأخر %d يوم" % p["late_days"]
            late += 1
        else:
            flag = "⚠️ مش ماشي في المادة"
            late += 1
        lines.append("• <b>%s</b> — %s · فاضل %d · لازم %s/يوم · معدلك %.1f — %s" % (
            r["n"], _days_text(r["days"]), p["left"],
            (str(p["need"]) if p["need"] is not None else "—"), p["rate"], flag))
    lines.append("")
    if late:
        lines.append("⚠️ <b>%d</b> مادة محتاجة تسريع — افتحها: <code>/examplan fiqh</code>" % late)
    else:
        lines.append("✅ كل موادك على المسار.")
    lines.append("تفاصيل مادة: <code>/examplan fiqh</code>")
    return "\n".join(lines)

# ------------------------------------------------------------------ مشاركة تقرير الشهر
def month_share_url(st=None):
    st = st or load()
    m = month_stats(st)
    name = MONTHS_AR_SHORT[m["month"] - 1]
    body = "تقرير %s %d\nملفات خلصتها: %d\nدقايق تركيز: %d\nأيام نشاط: %d" % (
        name, m["year"], m["done"], m["minutes"], m["active_days"])
    from urllib.parse import quote

    return "https://wa.me/?text=" + quote(body, safe=""), body



# ------------------------------------------------------------------ تصدير الملاحظات
def notes_csv(st=None) -> bytes:
    """كل ملاحظاتك في ملف CSV (المادة، الملف، الملاحظة)."""
    st = st or load()
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(["subject", "file", "note"])
    for k, body in (st.get("notes") or {}).items():
        if not isinstance(body, str) or not body.strip():
            continue
        sid, _, title = k.partition("::")
        sec = section(sid) or {}
        w.writerow([sec.get("n") or sid, "ملاحظة عامة" if title == "*" else title, body.strip()])
    return buf.getvalue().encode("utf-8-sig")


def notes_count(st=None):
    st = st or load()
    return sum(1 for b in (st.get("notes") or {}).values() if isinstance(b, str) and b.strip())


# ------------------------------------------------------------------ متوقع أخلص امتى
def pace_stats(st=None, days=14):
    """معدل الإنجاز في آخر N يوم: ملفات/يوم."""
    st = st or load()
    today_d = now_local().date()
    start = (today_d - dt.timedelta(days=days - 1)).isoformat()
    done = 0
    for _sid, _idx, item in all_items():
        rec = st["items"].get(key(_sid, item.get("t"))) or {}
        day = str(rec.get("done") or "")[:10]
        if day and day >= start:
            done += 1
    left = len([1 for sid, idx, item in all_items()
                if not (st["items"].get(key(sid, item.get("t"))) or {}).get("done")])
    rate = done / float(days)
    return {"done": done, "days": days, "rate": rate, "left": left}


def finish_estimate_text(st=None):
    st = st or load()
    p = pace_stats(st)
    done_all, total_all, pct = overall(st)
    lines = ["📈 <b>متوقع أخلص امتى</b>", ""]
    lines.append("آخر ١٤ يوم: <b>%d ملف</b> — بمعدل <b>%.2f</b> ملف في اليوم." % (p["done"], p["rate"]))
    lines.append("فاضل: <b>%d ملف</b> (%d%% خلصت)" % (p["left"], pct))
    lines.append("")
    if p["left"] == 0:
        lines.append("🎉 خلّصت المنهج — وقت المراجعة والامتحانات التجريبية.")
        return "\n".join(lines)
    if p["rate"] <= 0:
        lines.append("⏳ مفيش نشاط آخر أسبوعين، فمش قادر أحسب ميعاد.")
        lines.append("💡 خلّص ملف النهارده وأنا أحسبلك الميعاد.")
        return "\n".join(lines)
    need_days = int(-(-p["left"] // max(0.01, p["rate"])))
    eta = now_local().date() + dt.timedelta(days=need_days)
    lines.append("بالمعدل ده هتخلص في <b>%d يوم</b> — يعني حوالي <b>%s</b>." % (
        need_days, eta.isoformat()))
    exams = exam_rows(st)
    if exams:
        near = exams[0]
        left_days = int(near["days"])
        if need_days > left_days:
            faster = p["left"] / max(1, left_days)
            lines.append("")
            lines.append("⚠️ أقرب امتحان (%s) فاضل له <b>%d يوم</b>." % (near["n"], left_days))
            lines.append("يعني محتاج <b>%.1f ملف في اليوم</b> عشان تخلص قبله." % faster)
        else:
            lines.append("")
            lines.append("✅ هتخلص قبل امتحان %s بـ<b>%d يوم</b>." % (near["n"], left_days - need_days))
    return "\n".join(lines)



# ------------------------------------------------------------------ خطة اليوم بالساعات
def avg_session_minutes(st=None):
    """متوسط جلسة التركيز الحقيقية، وإلا ٢٥ دقيقة."""
    st = st or load()
    sessions = int(st.get("focus_sessions") or 0)
    minutes = int(st.get("minutes") or 0)
    if sessions <= 0 or minutes <= 0:
        return 25
    return max(10, min(60, int(round(float(minutes) / sessions))))


def day_plan_blocks(st=None, start=None):
    """يوزّع ملفات النهارده على ساعات: [(بداية، نهاية، sid، العنوان)]."""
    st = st or load()
    items = plan_items(3, st)
    if not items:
        return []
    block = avg_session_minutes(st)
    base = start or now_local()
    # نبدأ من أقرب ٥ دقايق جاية
    base = base.replace(second=0, microsecond=0)
    if base.minute % 5:
        base = base + dt.timedelta(minutes=5 - base.minute % 5)
    out = []
    cursor = base
    for sid, idx, title in items:
        end = cursor + dt.timedelta(minutes=block)
        out.append((cursor, end, sid, title))
        cursor = end + dt.timedelta(minutes=5)  # راحة قصيرة
    return out


def day_hours_text(st=None):
    st = st or load()
    blocks = day_plan_blocks(st)
    block = avg_session_minutes(st)
    lines = ["⏱ <b>خطة اليوم بالساعات</b>", ""]
    if not blocks:
        lines.append("مفيش ملفات فاضلة — كل حاجة خلصت ✅")
        lines.append("استخدم الوقت في مراجعة: «🔁 مراجعة».")
        return "\n".join(lines), {"inline_keyboard": [
            [{"text": "🔁 مراجعة", "callback_data": "p:review"}],
            [{"text": "🔙 رجوع", "callback_data": "home"}]]}
    total = block * len(blocks) + 5 * (len(blocks) - 1)
    lines.append("مبني على متوسط جلساتك: <b>%d دقيقة</b> لكل ملف." % block)
    lines.append("")
    for start, end, sid, title in blocks:
        sec = section(sid) or {}
        lines.append("🕐 <b>%s — %s</b>" % (start.strftime("%H:%M"), end.strftime("%H:%M")))
        lines.append("   %s — %s" % (sec.get("n") or sid, title))
    lines.append("")
    lines.append("تبدأ دلوقتي وتخلص حوالي <b>%s</b> (%d دقيقة مذاكرة)."
                 % (blocks[-1][1].strftime("%H:%M"), total))
    rows = [[{"text": "▶️ ابدأ %d دقيقة" % block, "callback_data": "p:focus:start:%d" % block}],
            [{"text": "📅 خطة الأسبوع", "callback_data": "p:weekplan"},
             {"text": "🔙 رجوع", "callback_data": "home"}]]
    return "\n".join(lines), {"inline_keyboard": rows}


# ------------------------------------------------------------------ تصدير خطة الأسبوع (ICS)
def _ics_escape(text):
    return (str(text or "").replace("\\", "\\\\").replace(";", "\\;")
            .replace(",", "\\,").replace("\n", "\\n"))


def week_ics(st=None):
    """ملف تقويم (.ics) فيه مواعيد الامتحانات وخطة الأسبوع — يفتح في جوجل كالندر."""
    st = st or load()
    stamp = dt.datetime.now(dt.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    out = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//Yosef Study Bot//AR//EN",
           "CALSCALE:GREGORIAN", "METHOD:PUBLISH", "X-WR-CALNAME:خطة يوسف"]
    seq = 0
    for row in exam_rows(st):
        seq += 1
        day = str(row["date"]).replace("-", "")
        nxt = (dt.date.fromisoformat(str(row["date"])) + dt.timedelta(days=1)).strftime("%Y%m%d")
        out += ["BEGIN:VEVENT",
                "UID:exam-%s-%d@yosef-bot" % (row["k"], seq),
                "DTSTAMP:" + stamp,
                "DTSTART;VALUE=DATE:" + day,
                "DTEND;VALUE=DATE:" + nxt,
                "SUMMARY:" + _ics_escape("امتحان " + str(row["n"])),
                "DESCRIPTION:" + _ics_escape("امتحان %s — جاهز؟" % row["n"]),
                "BEGIN:VALARM", "TRIGGER:-P1D", "ACTION:DISPLAY",
                "DESCRIPTION:" + _ics_escape("امتحان بكرة: " + str(row["n"])),
                "END:VALARM", "END:VEVENT"]
    for day, chunk in week_plan(7, st):
        if not chunk:
            continue
        seq += 1
        names = []
        for sid, idx, title in chunk:
            sec = section(sid) or {}
            names.append("%s — %s" % (sec.get("n") or sid, title))
        d1 = day.strftime("%Y%m%d")
        d2 = (day + dt.timedelta(days=1)).strftime("%Y%m%d")
        out += ["BEGIN:VEVENT",
                "UID:plan-%s-%d@yosef-bot" % (d1, seq),
                "DTSTAMP:" + stamp,
                "DTSTART;VALUE=DATE:" + d1,
                "DTEND;VALUE=DATE:" + d2,
                "SUMMARY:" + _ics_escape("مذاكرة: %d ملف" % len(chunk)),
                "DESCRIPTION:" + _ics_escape("\n".join(names)),
                "END:VEVENT"]
    out.append("END:VCALENDAR")
    return ("\r\n".join(out) + "\r\n").encode("utf-8")



# ------------------------------------------------------------------ سجل الجلسات
SESSION_MAX = 300


def session_log(st=None):
    """آخر الجلسات: [{"ts": iso, "min": n}] — الأحدث الأول."""
    st = st or load()
    rows = st.get("sessions_log") or []
    return list(reversed(rows)) if isinstance(rows, list) else []


def sessions_today(st=None):
    st = st or load()
    day = today()
    return [r for r in (st.get("sessions_log") or [])
            if str(r.get("ts") or "")[:10] == day]


def sessions_text(st=None):
    st = st or load()
    rows = session_log(st)
    lines = ["📈 <b>سجل الجلسات</b>", ""]
    if not rows:
        lines.append("مفيش جلسات مسجلة لسه.")
        lines.append("من «⏱ تركيز» ابدأ جلسة، وأول ما تخلصها هتتسجل هنا بالوقت والمدة.")
        return "\n".join(lines), {"inline_keyboard": [
            [{"text": "⏱ ابدأ جلسة", "callback_data": "p:focus"}],
            [{"text": "🔙 رجوع", "callback_data": "home"}]]}
    today_rows = sessions_today(st)
    total_today = sum(int(r.get("min") or 0) for r in today_rows)
    total_all = sum(int(r.get("min") or 0) for r in rows)
    lines.append("النهارده: <b>%d جلسة</b> — %d دقيقة." % (len(today_rows), total_today))
    lines.append("الإجمالي المسجل: <b>%d جلسة</b> — %d دقيقة." % (len(rows), total_all))
    lines.append("")
    lines.append("<b>آخر الجلسات:</b>")
    for r in rows[:10]:
        ts = str(r.get("ts") or "")
        when = ts[11:16] if len(ts) >= 16 else ts
        day = ts[:10]
        label = "النهارده" if day == today() else day[5:]
        item = str(r.get("item") or "")
        suffix = (" — " + _clip(item, 28)) if item else ""
        lines.append("• %s %s — <b>%d دقيقة</b>%s" % (label, when, int(r.get("min") or 0), suffix))
    if len(rows) > 10:
        lines.append("<i>و%d جلسة قبل كده.</i>" % (len(rows) - 10))
    lines.append("")
    lines.append("<i>المتوسط: %d دقيقة للجلسة.</i>" % int(round(float(total_all) / len(rows))))
    lines.append("أحسن وقت ليك: /besttime · خريطة نشاطك: /heat")
    return "\n".join(lines), {"inline_keyboard": [
        [{"text": "⏱ جلسة جديدة", "callback_data": "p:focus"},
         {"text": "📈 سجل التركيز", "callback_data": "p:focuslog"}],
        [{"text": "🔙 رجوع", "callback_data": "home"}]]}













# ------------------------------------------------------------------ أفضل أرقامك
def personal_records(st=None):
    """أفضل أرقامك: أطول جلسة، أكثر يوم، أفضل امتحان، أطول سلسلة."""
    st = st or load()
    log = [r for r in (st.get("sessions_log") or []) if isinstance(r, dict)]
    longest = max([int(r.get("min") or 0) for r in log] or [0])
    longest_item = ""
    for r in log:
        if int(r.get("min") or 0) == longest and longest:
            longest_item = str(r.get("item") or "")
            break
    per_day = {}
    for _sid, _idx, item in all_items():
        rec = st["items"].get(key(_sid, item.get("t"))) or {}
        day = str(rec.get("done") or "")[:10]
        if day:
            per_day[day] = per_day.get(day, 0) + 1
    best_day, best_day_n = ("", 0)
    if per_day:
        best_day, best_day_n = max(per_day.items(), key=lambda kv: kv[1])
    best_exam = None
    for sid, rows in (exam_results(None, st) or {}).items():
        for r in rows:
            try:
                pct = 100.0 * float(r.get("s") or 0) / float(r.get("m") or 1)
            except (TypeError, ValueError):
                continue
            if best_exam is None or pct > best_exam[1]:
                best_exam = ((section(sid) or {}).get("n") or sid, pct, str(r.get("d") or "")[5:])
    focus_day = ("", 0)
    for day, mins in (st.get("minutes_by_day") or {}).items():
        if int(mins or 0) > focus_day[1]:
            focus_day = (day, int(mins or 0))
    return {"longest": longest, "longest_item": longest_item,
            "best_day": best_day, "best_day_n": best_day_n,
            "best_exam": best_exam, "focus_day": focus_day,
            "best_streak": int(st.get("best_streak") or 0),
            "streak": int(st.get("streak") or 0)}


def records_text(st=None):
    st = st or load()
    r = personal_records(st)
    lines = ["🏅 <b>أفضل أرقامك</b>", ""]
    empty = True
    if r["longest"]:
        empty = False
        extra = (" — %s" % _clip(r["longest_item"], 30)) if r["longest_item"] else ""
        lines.append("⏱ أطول جلسة تركيز: <b>%d</b> دقيقة%s" % (r["longest"], extra))
    if r["best_day_n"]:
        empty = False
        lines.append("📅 أكثر يوم إنجاز: <b>%s</b> — <b>%d</b> ملف" % (
            r["best_day"], r["best_day_n"]))
    if r["focus_day"][1]:
        empty = False
        lines.append("🔥 أكثر يوم تركيز: <b>%s</b> — <b>%d</b> دقيقة" % (
            r["focus_day"][0], r["focus_day"][1]))
    if r["best_exam"]:
        empty = False
        name, pct, day = r["best_exam"]
        lines.append("📝 أفضل امتحان: <b>%s</b> — <b>%d%%</b>%s" % (
            name, int(round(pct)), (" (%s)" % day) if day else ""))
    if r["best_streak"]:
        empty = False
        lines.append("🔥 أطول سلسلة: <b>%d</b> يوم (الحالية %d)" % (r["best_streak"], r["streak"]))
    if empty:
        lines.append("لسه مفيش أرقام — ابدأ بجلسة تركيز أو ملف النهارده.")
        return "\n".join(lines)
    lines.append("")
    lines.append("💡 حاول تكسر رقم واحد منهم الأسبوع ده.")
    return "\n".join(lines)


# ------------------------------------------------------------------ بطاقات من الملاحظات
FLASH_GAPS = [1, 3, 7, 14, 30]


def flash_cards(st=None):
    """كل الملاحظات كبطاقات، وكل واحدة ليها موعد مراجعة."""
    st = st or load()
    srs = st.get("notes_srs") or {}
    out = []
    for k, note in (st.get("notes") or {}).items():
        if not isinstance(note, str) or not note.strip():
            continue
        sid, _sep, title = k.partition("::")
        rec = srs.get(k) or {}
        out.append({"k": k, "sid": sid, "title": title or k,
                    "note": note.strip(),
                    "due": str(rec.get("due") or today())[:10],
                    "reps": int(rec.get("reps") or 0)})
    out.sort(key=lambda c: (c["due"], c["k"]))
    return out


def flash_due(st=None):
    """البطاقات المستحقة النهارده (أو اللي فات موعدها)."""
    t = today()
    return [c for c in flash_cards(st) if c["due"] <= t]


def flash_stats(st=None):
    st = st or load()
    cards = flash_cards(st)
    due = flash_due(st)
    learned = [c for c in cards if c["reps"] >= 3]
    return {"total": len(cards), "due": len(due), "learned": len(learned)}


def flash_card_text(card, st=None):
    st = st or load()
    sec = section(card["sid"]) or {}
    due_n = len(flash_due(st))
    lines = ["🔁 <b>بطاقة مراجعة</b>",
             "<i>%s · %s · مستحق النهارده: %d</i>" % (
                 sec.get("n") or card["sid"], _clip(card["title"], 40), due_n),
             ""]
    if card["reps"] == 0:
        lines.append("إيه أهم حاجة فاكرهـا في <b>%s</b>؟" % _clip(card["title"], 50))
    else:
        lines.append("افتكر ملاحظتك عن <b>%s</b> قبل ما تشوفها." % _clip(card["title"], 50))
    lines.append("")
    lines.append("<i>مراجعاتك: %d</i>" % card["reps"])
    return "\n".join(lines)


def flash_kb():
    return {"inline_keyboard": [
        [{"text": "👀 ورّيني الملاحظة", "callback_data": "p:flash:show"}],
        [{"text": "✅ عارفها", "callback_data": "p:flash:ok"},
         {"text": "🔁 مش فاكرها", "callback_data": "p:flash:no"}],
        [{"text": "🔙 رجوع", "callback_data": "home"}]]}


def flash_reveal(card):
    sec = section(card["sid"]) or {}
    return ("📝 <b>%s — %s</b>\n\n%s" % (
        sec.get("n") or card["sid"], _clip(card["title"], 40), _clip(card["note"], 500)),
        flash_kb())


def flash_rate(card_key, ok, st=None):
    """يسجّل تقييمك للبطاقة ويجيب اللي بعدها."""
    st = st or load()
    srs = st.setdefault("notes_srs", {})
    rec = srs.setdefault(card_key, {"due": today(), "reps": 0, "last": ""})
    if ok:
        rec["reps"] = int(rec.get("reps") or 0) + 1
        gap = FLASH_GAPS[min(rec["reps"], len(FLASH_GAPS)) - 1]
        rec["due"] = (now_local().date() + dt.timedelta(days=gap)).isoformat()
        msg = "✅ تمام — هترجعلك بعد %d يوم." % gap
    else:
        rec["reps"] = 0
        rec["due"] = today()
        msg = "🔁 هتفضل النهارده — اقروا تاني وقول عارفها."
    rec["last"] = today()
    save(st)
    nxt = flash_pick(st)
    head = msg + "\n\n"
    if not nxt:
        stats = flash_stats(st)
        return (head + "🎉 خلصت كل البطاقات المستحقة!\n\n"
                "📚 عندك <b>%d</b> بطاقة، منهم <b>%d</b> اتقنتها." % (
                    stats["total"], stats["learned"]), _flash_done_kb())
    return head + flash_card_text(nxt, st), flash_kb()


def flash_pick(st=None):
    due = flash_due(st)
    return due[0] if due else None


def _flash_done_kb():
    return {"inline_keyboard": [[
        {"text": "📝 ملاحظاتي", "callback_data": "p:notes"},
        {"text": "🔙 رجوع", "callback_data": "home"}]]}


def flash_text(st=None):
    st = st or load()
    stats = flash_stats(st)
    card = flash_pick(st)
    if card:
        return flash_card_text(card, st), flash_kb()
    lines = ["🔁 <b>بطاقات من ملاحظاتك</b>", ""]
    if not stats["total"]:
        lines.append("لسه مفيش ملاحظات تتحول لبطاقات.")
        lines.append("")
        lines.append("💡 من أي ملف اضغط «📝 ملاحظة» واكتب ملاحظتك — "
                     "هتتحول لبطاقة مراجعة تلقائيًا.")
        return "\n".join(lines), _flash_done_kb()
    lines.append("مفيش بطاقات مستحقة النهارده ✅")
    lines.append("📚 عندك <b>%d</b> بطاقة، منهم <b>%d</b> اتقنتها." % (
        stats["total"], stats["learned"]))
    nxt = min((c["due"] for c in flash_cards(st)), default="")
    if nxt and nxt > today():
        lines.append("أقرب مراجعة: <b>%s</b>" % nxt)
    return "\n".join(lines), _flash_done_kb()


# ------------------------------------------------------------------ هدف الملفات الأسبوعي
def week_start_sat(day=None):
    """أول الأسبوع (السبت) للنهارده."""
    day = day or now_local().date()
    return day - dt.timedelta(days=(day.weekday() + 2) % 7)


def files_week(st=None):
    """أرقام هدف الملفات الأسبوعي: خلّصت كام، فاضل كام، وكام يوم."""
    st = st or load()
    start = week_start_sat().isoformat()
    done = 0
    for sid, _idx, item in all_items():
        rec = st["items"].get(key(sid, item.get("t"))) or {}
        d = str(rec.get("done") or "")[:10]
        if d and d >= start:
            done += 1
    goal = int(st.get("files_week_goal") or 0)
    left_days = 7 - ((now_local().date().weekday() + 2) % 7)
    need = max(0, goal - done)
    per_day = (need / float(left_days)) if left_days else float(need)
    return {"done": done, "goal": goal, "need": need, "left_days": left_days,
            "per_day": per_day, "start": start}


def set_files_week_goal(n, st=None):
    st = st or load()
    try:
        n = int(n)
    except (TypeError, ValueError):
        return False, "اكتب رقم: /wfiles 7"
    if n < 1 or n > 200:
        return False, "الهدف لازم يكون بين ١ و٢٠٠ ملف."
    st["files_week_goal"] = n
    save(st)
    return True, "🎯 هدف الأسبوع بقى <b>%d</b> ملف." % n


def files_week_text(st=None):
    st = st or load()
    d = files_week(st)
    lines = ["🎯 <b>هدف الملفات الأسبوعي</b>", ""]
    if not d["goal"]:
        lines.append("لسه محددتش هدف.")
        lines.append("")
        lines.append("💡 اكتب <code>/wfiles 7</code> لو عايز ٧ ملفات الأسبوع ده.")
        return "\n".join(lines)
    pct = int(round(100.0 * d["done"] / d["goal"])) if d["goal"] else 0
    filled = int(round(10.0 * min(d["done"], d["goal"]) / d["goal"])) if d["goal"] else 0
    lines.append("%s <b>%d%%</b>" % ("█" * filled + "░" * (10 - filled), min(pct, 100)))
    lines.append("خلصت <b>%d</b> من <b>%d</b> ملف الأسبوع ده." % (d["done"], d["goal"]))
    if d["need"] == 0:
        lines.append("")
        lines.append("🎉 خلصت هدف الأسبوع — لو عايز تزود، اكتب /wfiles رقم أكبر.")
        return "\n".join(lines)
    lines.append("فاضل <b>%d</b> ملف في <b>%d</b> يوم." % (d["need"], d["left_days"]))
    if d["per_day"] <= 1:
        lines.append("💡 ملف كل يوم يكفي — ابدأ بالملف اللي بعده في /plan.")
    else:
        lines.append("💡 يعني ~%.1f ملف في اليوم عشان تلحق." % d["per_day"])
    return "\n".join(lines)


# ------------------------------------------------------------------ لو جبت كذا
def whatif(sid, score, st=None):
    """لو جبت درجة كذا في المادة دي، النسبة بتبقى كام؟ — (نسبة قديمة، جديدة، وزن فاضل)."""
    st = st or load()
    if not section(sid):
        return None
    try:
        score = float(score)
    except (TypeError, ValueError):
        return None
    if score < 0 or score > 100:
        return None
    rows = [r for r in ((st.get("grades") or {}).get(sid) or []) if isinstance(r, dict)]
    have = used = 0.0
    for r in rows:
        try:
            m = float(r.get("m") or 0)
            sc = float(r.get("s") or 0)
            w = float(r.get("w") or 1)
        except (TypeError, ValueError):
            continue
        if m <= 0:
            continue
        have += (sc / m) * w
        used += w
    old_pct = (have / used * 100.0) if used else None
    # الدرجة الجديدة بتدخل بوزن ١
    new_pct = ((have + score / 100.0) / (used + 1.0)) * 100.0
    return {"old": old_pct, "new": new_pct, "used": used, "score": score}


def whatif_text(sid=None, score=None, st=None):
    st = st or load()
    if sid and score is not None:
        res = whatif(sid, score, st)
        if not res:
            return ("مش عارف أحسب كده. جرب: <code>/whatif fiqh 18</code> "
                    "(مادة ودرجة من ١٠٠).")
        sec = section(sid) or {}
        lines = ["🧪 <b>لو جبت %d%% في %s</b>" % (int(round(res["score"])), sec.get("n") or sid), ""]
        if res["old"] is None:
            lines.append("مفيش درجات مسجلة للمادة دي، فأول درجة هي اللي هتحسب.")
        else:
            diff = res["new"] - res["old"]
            arrow = "⬆️" if diff > 0.5 else ("⬇️" if diff < -0.5 else "=")
            lines.append("نسبتك دلوقتي: <b>%d%%</b>" % int(round(res["old"])))
            lines.append("بعد الدرجة: <b>%d%%</b> %s" % (int(round(res["new"])), arrow))
        tgt = int(st.get("targets", {}).get(sid) or 0)
        if tgt:
            if res["new"] >= tgt:
                lines.append("")
                lines.append("🎉 كده تعدّي هدفك (%d%%) — شد حيلك فيها." % tgt)
            else:
                lines.append("")
                lines.append("هدفك %d%% — لسه محتاج %d%% زيادة." % (
                    tgt, int(round(tgt - res["new"]))))
        lines.append("")
        lines.append("<i>الحساب بيفترض الوزن الافتراضي ١ للدرجة الجديدة.</i>")
        return "\n".join(lines)

    # من غير أرقام: لوحة «محتاج كام في كل مادة»
    lines = ["🧪 <b>لو جبت كذا…</b>", ""]
    rows = []
    for s_ in SECTIONS:
        sid_ = s_["k"]
        res = target_needed(sid_, st)
        if not res or res.get("needed") is None:
            continue
        rows.append((sid_, s_.get("n") or sid_, res))
    if not rows:
        lines.append("لسه مفيش أهداف ولا درجات كفاية.")
        lines.append("")
        lines.append("💡 حدد هدفك: <code>/target fiqh 90</code> — وبعدها شوف محتاج كام.")
        return "\n".join(lines)
    rows.sort(key=lambda r: r[2]["needed"], reverse=True)
    for sid_, name, res in rows:
        need = res["needed"]
        if need <= 0:
            lines.append("✅ <b>%s</b> — وصلت هدفك (%d%%)" % (name, int(res["target"])))
        elif need > 100:
            lines.append("⚠️ <b>%s</b> — محتاج %d%% في الفاضل (أعلى من ١٠٠)" % (
                name, int(round(need))))
        else:
            lines.append("• <b>%s</b> — محتاج <b>%d%%</b> في الفاضل" % (name, int(round(need))))
    lines.append("")
    lines.append("جرّب رقم: <code>/whatif %s 18</code>" % rows[0][0])
    return "\n".join(lines)


# ------------------------------------------------------------------ متأخرات الخطة
def plan_left(st=None, limit=8):
    """ملفات دخلت الخطة ولسه ما اتعملتش — الأقدم الأول."""
    st = st or load()
    out = []
    for k, day in (st.get("plan_assigned") or {}).items():
        rec = st["items"].get(k) or {}
        if rec.get("done"):
            continue
        sid, _sep, title = k.partition("::")
        try:
            age = (now_local().date() - dt.date.fromisoformat(str(day)[:10])).days
        except (TypeError, ValueError):
            age = 0
        out.append({"k": k, "sid": sid, "title": title or k, "day": str(day)[:10], "age": age})
    out.sort(key=lambda r: (-r["age"], r["k"]))
    return out[:int(limit)]


def plan_move(ref, day, st=None):
    """يحدد يوم ملف في الخطة (أو يشيله منها لو اليوم فاضي/clear)."""
    st = load() if st is None else st
    sid, title = _split_file_ref(ref)
    if not sid or not title:
        return False, "اكتب الملف واليوم: <code>/planmove fiqh::الوضوء 2026-12-28</code>"
    if not section(sid):
        return False, "المادة «%s» مش موجودة." % sid
    titles = file_titles(sid)
    if title not in titles:
        near = [t for t in titles if title in t or t in title]
        if len(near) == 1:
            title = near[0]
        else:
            return False, "مفيش ملف اسمه «%s» في %s." % (title, (section(sid) or {}).get("n") or sid)
    k = key(sid, title)
    rec = st["items"].get(k) or {}
    if rec.get("done"):
        return False, "الملف ده خلص خلاص — مش محتاج خطة."
    raw = str(day or "").strip().lower()
    assigned = st.setdefault("plan_assigned", {})
    if raw in ("", "clear", "شيل", "الغاء", "إلغاء"):
        if k not in assigned:
            return False, "الملف مش في الخطة أصلاً."
        assigned.pop(k, None)
        save(st)
        return True, "🗑 «%s» اتشال من الخطة." % _clip(title, 40)
    try:
        want = dt.date.fromisoformat(raw.replace("/", "-"))
    except ValueError:
        return False, "اكتب اليوم كده: <code>2026-12-28</code>"
    assigned[k] = want.isoformat()
    save(st)
    left = (want - now_local().date()).days
    when = ("النهارده" if left == 0 else
            ("بكرة" if left == 1 else
             ("فاضل %d يوم" % left if left > 0 else "فات من %d يوم" % abs(left))))
    return True, "📅 «%s» في الخطة يوم <b>%s</b> (%s)." % (_clip(title, 40), want.isoformat(), when)


def edit_grade(sid, index, spec, st=None):
    """يصلّح درجة مسجلة بالرقم (الدرجة أو المجموع أو الوزن) من غير ما يمسحها."""
    st = load() if st is None else st
    sid = (sid or "").strip()
    sec = section(sid)
    if not sec:
        return False, "المادة «%s» مش موجودة." % sid
    rows = (st.get("grades") or {}).get(sid) or []
    try:
        want = int(str(index).strip())
    except (TypeError, ValueError):
        return False, "اكتب رقم الدرجة: <code>/gradeset %s 2 17/20</code>" % sid
    if want < 1 or want > len(rows):
        return False, "مفيش درجة رقم %d في %s (عندك %d)." % (want, sec.get("t") or sid, len(rows))
    raw = str(spec or "").strip().replace("٪", "").replace("%", "").replace(" ", "")
    m = GRADE_RE.match(raw)
    if not m:
        return False, "اكتب الدرجة كده: <code>/gradeset %s %d 17/20</code>" % (sid, want)
    score, total = float(m.group(1)), float(m.group(2))
    weight = float(m.group(3)) if m.group(3) else 0.0
    if total <= 0 or score < 0 or score > total:
        return False, "الدرجة لازم تكون بين ٠ والمجموع."
    rec = rows[want - 1]
    old = "%g/%g" % (float(rec.get("s") or 0), float(rec.get("m") or 1))
    rec["s"], rec["m"] = score, total
    if weight:
        rec["w"] = weight
    st.setdefault("grades", {})[sid] = rows
    save(st)
    return True, "✏️ الدرجة %d في %s: %s → <b>%g/%g</b>" % (
        want, sec.get("t") or sid, old, score, total)


def import_grades(sid, blob, st=None):
    """يسجل كذا درجة مرة واحدة: 18/20, 15/20, 12/20*40."""
    st = load() if st is None else st
    sid = (sid or "").strip()
    sec = section(sid)
    if not sec:
        return False, "المادة «%s» مش موجودة." % sid
    parts = [p.strip() for p in str(blob or "").replace("،", ",").split(",") if p.strip()]
    if not parts:
        return False, "اكتب الدرجات مفصولة بفاصلة: <code>/gradesimport fiqh 18/20, 15/20</code>"
    rows = st.setdefault("grades", {}).setdefault(sid, [])
    added, bad = [], []
    for p in parts:
        m = GRADE_RE.match(p.replace(" ", ""))
        if not m:
            bad.append(p)
            continue
        score, total = float(m.group(1)), float(m.group(2))
        if total <= 0 or score < 0 or score > total:
            bad.append(p)
            continue
        rows.append({"s": score, "m": total,
                     "w": float(m.group(3)) if m.group(3) else 0.0,
                     "t": "", "d": today()})
        added.append("%g/%g" % (score, total))
    if not added:
        return False, "مفيش درجة صحيحة في اللي كتبته: %s" % _clip(", ".join(bad), 60)
    save(st)
    msg = "✅ اتسجلت <b>%d</b> درجة في %s: %s" % (
        len(added), sec.get("n") or sid, _clip(" · ".join(added), 80))
    if bad:
        msg += chr(10) + "⚠️ اتخطى %d: %s" % (len(bad), _clip(", ".join(bad), 60))
    return True, msg


def add_many_items(sid, blob, st=None):
    """يضيف كذا ملف لمادة مرة واحدة."""
    st = load() if st is None else st
    sid = (sid or "").strip()
    sec = section(sid)
    if not sec:
        return False, "المادة «%s» مش موجودة." % sid
    parts = [p.strip() for p in str(blob or "").replace("،", ",").split(",") if p.strip()]
    if not parts:
        return False, "اكتب الملفات مفصولة بفاصلة: <code>/addmany fiqh الوضوء, الصلاة</code>"
    added, skipped = [], []
    for p in parts:
        ok, _msg = add_custom_item(sid, p, st=st)
        (added if ok else skipped).append(p)
    if added:
        save(st)
    if not added:
        return False, "مفيش ملف جديد يتضاف (كلهم موجودين أو فاضيين)."
    msg = "✅ اتضاف <b>%d</b> ملف في %s: %s" % (
        len(added), sec.get("n") or sid, _clip(" · ".join(added), 80))
    if skipped:
        msg += chr(10) + "⚠️ موجودين خلاص: %s" % _clip(", ".join(skipped), 60)
    return True, msg


def import_mistakes(sid, blob, st=None):
    """يسجل كذا غلطة مرة واحدة في بنك الغلطات."""
    st = load() if st is None else st
    sid = (sid or "").strip()
    sec = section(sid)
    if not sec:
        return False, "المادة «%s» مش موجودة." % sid
    parts = [p.strip() for p in str(blob or "").replace("،", ",").split(",") if p.strip()]
    if not parts:
        return False, "اكتب الغلطات مفصولة بفاصلة: <code>/mbimport fiqh نسيت الترتيب, غلطت في الإشارة</code>"
    bank = st.setdefault("mistake_bank", [])
    have = {str(it.get("what") or "").strip() for it in bank if isinstance(it, dict)}
    added = []
    for p in parts:
        what = p[:160]
        if what in have:
            continue
        bank.append({"d": today(), "sid": sid, "what": what, "why": "", "fixed": ""})
        have.add(what)
        added.append(what)
    if not added:
        return False, "كل الغلطات دي موجودة في البنك خلاص."
    save(st)
    msg = "📝 اتسجلت <b>%d</b> غلطة في %s." % (len(added), sec.get("n") or sid)
    if len(parts) > len(added):
        msg += chr(10) + "⚠️ %d كانت موجودة." % (len(parts) - len(added))
    return True, msg


def import_targets(blob, st=None):
    """يحدد أهداف كذا مادة مرة واحدة: fiqh 90, alg 85."""
    st = load() if st is None else st
    parts = [p.strip() for p in str(blob or "").replace("،", ",").split(",") if p.strip()]
    if not parts:
        return False, "اكتب المادة والنسبة: <code>/targetsimport fiqh 90, alg 85</code>"
    targets = st.setdefault("targets", {})
    done, bad = [], []
    for p in parts:
        bits = p.replace(":", " ").split()
        if len(bits) < 2:
            bad.append(p)
            continue
        sid, raw = bits[0], bits[1].replace("%", "")
        if not section(sid):
            bad.append(p)
            continue
        try:
            pct = float(raw)
        except (TypeError, ValueError):
            bad.append(p)
            continue
        if not 0 < pct <= 100:
            bad.append(p)
            continue
        targets[sid] = pct
        done.append("%s %d%%" % ((section(sid) or {}).get("n") or sid, int(pct)))
    if not done:
        return False, "مفيش هدف صحيح في اللي كتبته: %s" % _clip(", ".join(bad), 60)
    save(st)
    msg = "🎯 اتحددت <b>%d</b> أهداف: %s" % (len(done), _clip(" · ".join(done), 90))
    if bad:
        msg += chr(10) + "⚠️ اتخطى %d: %s" % (len(bad), _clip(", ".join(bad), 60))
    return True, msg


def import_results(sid, blob, st=None):
    """يسجل كذا نتيجة امتحان مرة واحدة: 18/20, 15/20."""
    st = load() if st is None else st
    sid = (sid or "").strip()
    sec = section(sid)
    if not sec:
        return False, "المادة «%s» مش موجودة." % sid
    parts = [p.strip() for p in str(blob or "").replace("،", ",").split(",") if p.strip()]
    if not parts:
        return False, "اكتب النتايج مفصولة بفاصلة: <code>/resultimport fiqh 18/20, 15/20</code>"
    rows = st.setdefault("exam_results", {}).setdefault(sid, [])
    added, bad = [], []
    for p in parts:
        m = GRADE_RE.match(p.replace(" ", ""))
        if not m or m.group(3):
            bad.append(p)
            continue
        sc, mx = float(m.group(1)), float(m.group(2))
        if mx <= 0 or sc < 0 or sc > mx:
            bad.append(p)
            continue
        rows.append({"d": today(), "s": sc, "m": mx})
        added.append("%g/%g" % (sc, mx))
    if not added:
        return False, "مفيش نتيجة صحيحة في اللي كتبته: %s" % _clip(", ".join(bad), 60)
    save(st)
    msg = "📝 اتسجلت <b>%d</b> نتيجة في %s: %s" % (
        len(added), sec.get("n") or sid, _clip(" · ".join(added), 80))
    if bad:
        msg += chr(10) + "⚠️ اتخطى %d: %s" % (len(bad), _clip(", ".join(bad), 60))
    return True, msg


def set_miss_reason_bulk(indexes, reason, st=None):
    """يحط سبب واحد على كذا غلطة مفتوحة بالأرقام اللي في /mb."""
    st = load() if st is None else st
    reason = str(reason or "").strip()
    if not reason:
        return False, "اكتب السبب: <code>/mbwhy 1,2 نسيان</code>"
    bank = st.get("mistake_bank") or []
    wanted = []
    for raw in str(indexes or "").replace("،", ",").replace(" ", ",").split(","):
        raw = raw.strip()
        if not raw:
            continue
        try:
            wanted.append(int(raw))
        except (TypeError, ValueError):
            continue
    if not wanted:
        return False, "اكتب أرقام الغلطات: <code>/mbwhy 1,2 نسيان</code>"
    open_pos = []
    for pos, it in enumerate(bank):
        if isinstance(it, dict) and not it.get("fixed"):
            open_pos.append(pos)
    hit, miss = 0, []
    key_reason = _miss_reason_key(reason) or reason[:30]
    for n in wanted:
        if n < 1 or n > len(open_pos):
            miss.append(n)
            continue
        bank[open_pos[n - 1]]["why"] = key_reason
        hit += 1
    if not hit:
        return False, "مفيش غلطة مفتوحة بالأرقام دي — شوف <code>/mb</code>."
    st["mistake_bank"] = bank
    save(st)
    msg = "🏷 اتحدد سبب «%s» على <b>%d</b> غلطة." % (key_reason, hit)
    if miss:
        msg += chr(10) + "⚠️ أرقام مش موجودة: %s" % ", ".join(str(m) for m in miss)
    return True, msg


def clear_grades(sid, confirm="", st=None):
    """يمسح كل درجات مادة — خطوتين: الأول بيقول الكام، والتأكيد بيمسح."""
    st = load() if st is None else st
    sid = (sid or "").strip()
    sec = section(sid)
    if not sec:
        return False, "المادة «%s» مش موجودة." % sid
    rows = (st.get("grades") or {}).get(sid) or []
    if not rows:
        return False, "مفيش درجات مسجلة في %s أصلاً." % (sec.get("n") or sid)
    if str(confirm or "").strip().lower() not in ("yes", "تاكيد", "تأكيد", "confirm"):
        return False, ("⚠️ ده هيمسح <b>%d</b> درجة من %s. لو متأكد: "
                       "<code>/gradesclear %s yes</code>" % (len(rows), sec.get("n") or sid, sid))
    st.setdefault("grades", {})[sid] = []
    save(st)
    return True, "🗑 اتشالت <b>%d</b> درجة من %s." % (len(rows), sec.get("n") or sid)


def del_session(index, st=None):
    """يمسح جلسة تركيز متسجلة غلط بالرقم من /sessions (الأحدث = ١)."""
    st = load() if st is None else st
    rows = st.get("sessions_log") or []
    try:
        want = int(str(index).strip().lstrip("#"))
    except (TypeError, ValueError):
        return False, "اكتب رقم الجلسة من <code>/sessions</code>: <code>/sessiondel 1</code>"
    if want < 1 or want > len(rows):
        return False, "مفيش جلسة رقم %d (عندك %d جلسة)." % (want, len(rows))
    pos = len(rows) - want
    gone = rows.pop(pos)
    st["sessions_log"] = rows
    mins = int(gone.get("min") or 0)
    st["minutes"] = max(0, int(st.get("minutes") or 0) - mins)
    save(st)
    return True, "🗑 اتشالت جلسة %d دقيقة (%s)." % (mins, str(gone.get("ts") or "")[:16])


def fix_all_mistakes(sid, confirm="", st=None):
    """يقفل كل غلطات مادة مفتوحة — خطوتين: الأول بيقول الكام، والتأكيد بيقفل."""
    st = load() if st is None else st
    sid = (sid or "").strip()
    sec = section(sid)
    if not sec:
        return False, "المادة «%s» مش موجودة." % sid
    bank = st.get("mistake_bank") or []
    open_rows = [it for it in bank if isinstance(it, dict) and not it.get("fixed")
                 and str(it.get("sid") or "") == sid]
    if not open_rows:
        return False, "مفيش غلطات مفتوحة في %s." % (sec.get("n") or sid)
    if str(confirm or "").strip().lower() not in ("yes", "تاكيد", "تأكيد", "confirm"):
        return False, ("⚠️ ده هيقفل <b>%d</b> غلطة في %s. لو راجعتهم فعلاً: "
                       "<code>/mbfixall %s yes</code>" % (len(open_rows), sec.get("n") or sid, sid))
    for it in open_rows:
        it["fixed"] = today()
    st["mistake_bank"] = bank
    save(st)
    return True, "✅ اتقفلت <b>%d</b> غلطة في %s." % (len(open_rows), sec.get("n") or sid)


def import_exams(blob, st=None):
    """يحدد تواريخ كذا امتحان مرة واحدة: fiqh 2026-12-28, alg 2027-01-05."""
    st = load() if st is None else st
    parts = [p.strip() for p in str(blob or "").replace("،", ",").split(",") if p.strip()]
    if not parts:
        return False, "اكتب المادة والتاريخ: <code>/examsimport fiqh 2026-12-28</code>"
    done, bad = [], []
    for p in parts:
        bits = p.replace(":", " ").split()
        if len(bits) < 2:
            bad.append(p)
            continue
        sid, raw = bits[0], bits[1].replace("/", "-")
        if not section(sid):
            bad.append(p)
            continue
        try:
            d = dt.date.fromisoformat(raw)
        except ValueError:
            bad.append(p)
            continue
        st.setdefault("exams", {})[sid] = d.isoformat()
        done.append("%s %s" % ((section(sid) or {}).get("n") or sid, d.isoformat()))
    if not done:
        return False, "مفيش تاريخ صحيح في اللي كتبته: %s" % _clip(", ".join(bad), 60)
    save(st)
    msg = "📅 اتحدد <b>%d</b> امتحان: %s" % (len(done), _clip(" · ".join(done), 90))
    if bad:
        msg += chr(10) + "⚠️ اتخطى %d: %s" % (len(bad), _clip(", ".join(bad), 60))
    return True, msg


def health_stats(st=None):
    """أرقام سريعة عن الحالة: حجم البيانات وآخر نشاط."""
    st = load() if st is None else st
    items = st.get("items") or {}
    done = len([1 for r in items.values() if isinstance(r, dict) and r.get("done")])
    grades = sum(len(v or []) for v in (st.get("grades") or {}).values())
    results = sum(len(v or []) for v in (st.get("exam_results") or {}).values())
    bank = [i for i in (st.get("mistake_bank") or []) if isinstance(i, dict)]
    open_bank = len([i for i in bank if not i.get("fixed")])
    sessions = st.get("sessions_log") or []
    mins = sum(int(r.get("min") or 0) for r in sessions if isinstance(r, dict))
    return {
        "items": len(items), "done": done,
        "notes": len(st.get("notes") or {}),
        "grades": grades, "results": results,
        "bank": len(bank), "bank_open": open_bank,
        "exams": len(st.get("exams") or {}),
        "targets": len(st.get("targets") or {}),
        "plan": len(st.get("plan_assigned") or {}),
        "sessions": len(sessions), "minutes": mins,
        "streak": int(st.get("streak") or 0),
        "last": str(st.get("last_active") or ""),
        "reminders": len(st.get("reminders") or []),
        "xp": int(st.get("xp") or 0),
    }


def health_text(st=None):
    st = load() if st is None else st
    h = health_stats(st)
    lines = ["🩺 <b>فحص الحالة</b>", ""]
    lines.append("ملفات: <b>%d</b> (خلصت %d) · ملاحظات: <b>%d</b>"
                 % (h["items"], h["done"], h["notes"]))
    lines.append("درجات: <b>%d</b> · نتايج امتحانات: <b>%d</b> · امتحانات متحددة: <b>%d</b>"
                 % (h["grades"], h["results"], h["exams"]))
    lines.append("بنك الغلطات: <b>%d</b> (مفتوح %d) · أهداف: <b>%d</b>"
                 % (h["bank"], h["bank_open"], h["targets"]))
    lines.append("الخطة: <b>%d</b> ملف · تذكيرات: <b>%d</b>"
                 % (h["plan"], h["reminders"]))
    lines.append("جلسات تركيز: <b>%d</b> (%d دقيقة) · نقاط: <b>%d</b> · سلسلة: <b>%d</b>"
                 % (h["sessions"], h["minutes"], h["xp"], h["streak"]))
    lines.append("آخر نشاط: <b>%s</b>" % (h["last"] or "—"))
    lines.append("")
    if not h["items"]:
        lines.append("💡 ابدأ بضيف ملف: <code>/add fiqh درس</code>")
    elif h["bank_open"] >= 5:
        lines.append("⚠️ عندك %d غلطة مفتوحة — ابدأ بواحدة: <code>/mb</code>" % h["bank_open"])
    else:
        lines.append("✅ كل حاجة متسجلة ومترتبة.")
    return "\n".join(lines)


def state_fix(st=None):
    """يشيل المفاتيح القديمة اللي بتشاور على ملفات مش موجودة."""
    st = load() if st is None else st
    valid = set()
    for sid, _idx, item in all_items():
        valid.add(key(sid, item.get("t") or ""))
    removed = {}
    for box_name in ("items", "notes", "notes_srs", "notes_reviewed", "plan_assigned"):
        box = st.get(box_name)
        if not isinstance(box, dict):
            continue
        dead = [k for k in list(box.keys()) if k not in valid]
        for k in dead:
            box.pop(k, None)
        if dead:
            removed[box_name] = len(dead)
    if not removed:
        return 0, {}
    save(st)
    return sum(removed.values()), removed


def state_fix_text(st=None):
    st = load() if st is None else st
    total, removed = state_fix(st)
    lines = ["🧹 <b>تنضيف الحالة</b>", ""]
    if not total:
        lines.append("مفيش مفاتيح قديمة — كله نضيف ✅")
        return "\n".join(lines)
    names = {"items": "ملفات", "notes": "ملاحظات", "notes_srs": "بطاقات",
             "notes_reviewed": "مراجعات", "plan_assigned": "خطة"}
    for k, n in removed.items():
        lines.append("• %s: <b>%d</b>" % (names.get(k, k), n))
    lines.append("")
    lines.append("اتشال <b>%d</b> مفتاح بيشاور على ملفات مش موجودة." % total)
    return "\n".join(lines)


def import_reminders(blob, st=None):
    """يضيف كذا تذكير مرة واحدة: 18:30 فقه, 20:00 جبر."""
    st = load() if st is None else st
    parts = [p.strip() for p in str(blob or "").replace("،", ",").split(",") if p.strip()]
    if not parts:
        return False, "اكتب الوقت والمادة: <code>/remindersimport 18:30 فقه, 20:00 جبر</code>"
    rows = st.setdefault("reminders", [])
    have = {(str(r.get("at") or ""), str(r.get("t") or "")) for r in rows if isinstance(r, dict)}
    added, bad = [], []
    for p in parts:
        bits = p.replace(":", " ").split()
        if len(bits) < 3:
            bad.append(p)
            continue
        try:
            hh, mm = int(bits[0]), int(bits[1])
        except (TypeError, ValueError):
            bad.append(p)
            continue
        if not (0 <= hh <= 23 and 0 <= mm <= 59):
            bad.append(p)
            continue
        at = "%02d:%02d" % (hh, mm)
        topic = " ".join(bits[2:])[:40]
        if (at, topic) in have:
            continue
        rows.append({"at": at, "t": topic, "on": True, "last": ""})
        have.add((at, topic))
        added.append("%s %s" % (at, topic))
    if not added:
        return False, "مفيش تذكير جديد يتضاف (الوقت صح والشكل: 18:30 مادة)."
    save(st)
    msg = "⏰ اتضاف <b>%d</b> تذكير: %s" % (len(added), _clip(" · ".join(added), 90))
    if bad:
        msg += chr(10) + "⚠️ اتخطى %d: %s" % (len(bad), _clip(", ".join(bad), 60))
    return True, msg


def clear_plan(confirm="", st=None):
    """يفرّغ أيام الخطة كلها — خطوتين تأكيد."""
    st = load() if st is None else st
    plan = st.get("plan_assigned") or {}
    if not plan:
        return False, "الخطة فاضية أصلاً — مفيش أيام متحددة."
    if str(confirm or "").strip().lower() not in ("yes", "تاكيد", "تأكيد", "confirm"):
        return False, ("⚠️ ده هيفرّغ <b>%d</b> ملف من الخطة (الملفات نفسها مش هتتمسح). "
                       "لو متأكد: <code>/planclear yes</code>" % len(plan))
    st["plan_assigned"] = {}
    save(st)
    return True, "🧹 اتفرّغت الخطة — %d ملف بقوا من غير يوم." % len(plan)


def mark_backup(st=None):
    """يسجل إن نسخة احتياطية اتبعتت النهارده."""
    own = st is None
    st = st or load()
    st["last_backup"] = now_local().strftime("%Y-%m-%d %H:%M:%S")
    if own:
        save(st)
    return st["last_backup"]


def backup_check_text(st=None):
    st = load() if st is None else st
    raw = str(st.get("last_backup") or "")[:10]
    lines = ["💾 <b>النسخة الاحتياطية</b>", ""]
    if not raw:
        lines.append("لسه ما عملتش نسخة احتياطية.")
        lines.append("")
        lines.append("اعملها دلوقتي: <code>/backup</code> — الملف بيتحفظ عندك في تليجرام.")
        return "\n".join(lines)
    try:
        age = (now_local().date() - dt.date.fromisoformat(raw)).days
    except ValueError:
        age = 999
    lines.append("آخر نسخة: <b>%s</b> (فاضل %d يوم)." % (raw, max(0, age)))
    lines.append("")
    if age <= 7:
        lines.append("✅ تمام — نسخة حديثة.")
    elif age <= 30:
        lines.append("💡 بقالك %d يوم — اعمل نسخة: <code>/backup</code>" % age)
    else:
        lines.append("⚠️ بقالك <b>%d</b> يوم من غير نسخة — اعملها حالاً: <code>/backup</code>" % age)
    return "\n".join(lines)


def pause_until(st=None):
    st = load() if st is None else st
    return str((st.get("remind") or {}).get("paused_until") or "")[:10]


def paused_today(st=None):
    raw = pause_until(st)
    return bool(raw) and raw >= today()


def set_pause(days, st=None):
    """يوقف التذكيرات لعدد أيام (أو يرجعها)."""
    own = st is None
    st = st or load()
    rem = st.setdefault("remind", dict(DEFAULT["remind"]))
    raw = str(days or "").strip().lower()
    if raw in ("off", "0", "رجوع", "شغل", "resume"):
        rem.pop("paused_until", None)
        if own:
            save(st)
        return True, "🔔 التذكيرات رجعت شغالة."
    try:
        n = int(raw)
    except (TypeError, ValueError):
        return False, "اكتب عدد أيام: <code>/pause 3</code> أو <code>/pause off</code>"
    if n < 1 or n > 60:
        return False, "الإيقاف من ١ لـ ٦٠ يوم."
    until = (now_local().date() + dt.timedelta(days=n - 1)).isoformat()
    rem["paused_until"] = until
    if own:
        save(st)
    return True, "⏸ التذكيرات متوقفة لحد <b>%s</b> (%d يوم)." % (until, n)


def pause_text(st=None):
    st = load() if st is None else st
    until = pause_until(st)
    lines = ["⏸ <b>التذكيرات</b>", ""]
    if paused_today(st):
        lines.append("متوقفة لحد <b>%s</b>." % until)
        lines.append("ترجعها دلوقتي: <code>/pause off</code>")
    else:
        lines.append("شغالة عادي ✅")
        lines.append("")
        lines.append("توقفها كام يوم؟ <code>/pause 3</code>")
    return "\n".join(lines)


def plan_auto(days=14, st=None):
    """يوزّع الملفات اللي فاضلة على كل المواد — المواد اللي امتحانها أقرب بتاخد أولوية."""
    st = load() if st is None else st
    try:
        horizon = int(str(days).strip())
    except (TypeError, ValueError):
        return False, "اكتب عدد الأيام: <code>/planauto 14</code>"
    if horizon < 1 or horizon > 60:
        return False, "عدد الأيام من ١ لـ ٦٠."
    t = now_local().date()
    todo = {}
    for sid, _idx, item in all_items():
        title = str(item.get("t") or "")
        if not title:
            continue
        rec = st["items"].get(key(sid, title)) or {}
        if rec.get("done"):
            continue
        todo.setdefault(sid, []).append(title)
    if not todo:
        return False, "مفيش ملفات فاضلة تتخطط — كل حاجة خلصت ✅"
    exams = {}
    for sid, day in (st.get("exams") or {}).items():
        try:
            exams[sid] = (dt.date.fromisoformat(str(day)[:10]) - t).days
        except (TypeError, ValueError):
            continue
    busy = {str(v)[:10] for v in (st.get("exams") or {}).values()}
    slots = []
    step = 0
    while len(slots) < horizon and step < horizon * 2:
        d = t + dt.timedelta(days=step)
        step += 1
        if d.isoformat() in busy:
            continue
        slots.append(d)
    if not slots:
        return False, "كل الأيام الجاية فيها امتحانات — غيّر المواعيد الأول."
    order = sorted(todo, key=lambda s: (exams.get(s, 999), -len(todo[s]), s))
    assigned = st.setdefault("plan_assigned", {})
    total = 0
    for i, sid in enumerate(order):
        left = exams.get(sid)
        share = len(slots)
        if left is not None and left > 0:
            share = max(1, min(len(slots), left))
        files = todo[sid]
        per = -(-len(files) // share)
        idx = 0
        for f in files:
            day = slots[min(share - 1, idx // max(1, per))]
            assigned[key(sid, f)] = day.isoformat()
            idx += 1
            total += 1
    save(st)
    names = " · ".join("%s %d" % ((section(s) or {}).get("n") or s, len(todo[s]))
                       for s in order[:5])
    return True, ("📅 اتوزّع <b>%d</b> ملف على <b>%d</b> يوم (الأقرب امتحانًا الأول).\n%s"
                  % (total, len(slots), names))


def hard_from_misses(days=60, confirm="", st=None):
    """يعلّم الملفات اللي بتغلط فيها كتير كصعب — خطوتين تأكيد."""
    st = load() if st is None else st
    rows = miss_by_file(None, days, st) or []
    picks = [r for r in rows if int(r.get("n") or 0) >= 2]
    if not picks:
        return False, "مفيش ملف اتكررت فيه الغلطات (%d يوم) — مفيش حاجة تتعلّم." % int(days)
    fresh = []
    for r in picks:
        sid = str(r.get("sid") or "")
        title = str(r.get("file") or "")
        if not sid or not title:
            continue
        if is_hard(sid, title, st):
            continue
        fresh.append((sid, title, int(r.get("n") or 0)))
    if not fresh:
        return False, "الملفات دي متعلّمة صعب خلاص."
    if str(confirm or "").strip().lower() not in ("yes", "تاكيد", "تأكيد", "confirm"):
        sample = " · ".join("%s (%d)" % (_clip(t, 30), n) for _s, t, n in fresh[:3])
        return False, ("⚠️ هعلّم <b>%d</b> ملف صعب: %s\nلو تمام: "
                       "<code>/hardauto yes</code>" % (len(fresh), sample))
    for sid, title, _n in fresh:
        toggle_hard(sid, title, st)
    save(st)
    return True, "🔥 اتعلّم <b>%d</b> ملف صعب من غلطاتك." % len(fresh)


def log_minutes(mins, ref="", st=None):
    """يسجل دقايق مذاكرة اتعملت بره البوت (بدون مؤقت)."""
    st = st or load()
    try:
        n = int(str(mins).strip())
    except (TypeError, ValueError):
        return False, "اكتب عدد الدقايق: <code>/logminutes 30 fiqh</code>"
    if n < 1 or n > 600:
        return False, "الدقايق من ١ لـ ٦٠٠."
    ref = str(ref or "").strip()
    item_key = ""
    if ref:
        sid, title = _split_file_ref(ref)
        if not sid:
            sid = ref
        if not section(sid):
            return False, "المادة «%s» مش موجودة." % ref
        if title:
            titles = file_titles(sid)
            if title not in titles:
                near = [t for t in titles if title in t or t in title]
                if len(near) == 1:
                    title = near[0]
                else:
                    return False, "مفيش ملف اسمه «%s» في %s." % (
                        title, (section(sid) or {}).get("n") or sid)
            item_key = key(sid, title)
        else:
            item_key = key(sid, (file_titles(sid) or [""])[0]) if file_titles(sid) else ""
    day = today()
    st["minutes"] = int(st.get("minutes") or 0) + n
    by_day = st.setdefault("minutes_by_day", {})
    by_day[day] = int(by_day.get(day) or 0) + n
    log = st.setdefault("sessions_log", [])
    log.append({"ts": now_local().strftime("%Y-%m-%d %H:%M:%S"), "min": n, "item": item_key})
    if len(log) > SESSION_MAX:
        st["sessions_log"] = log[-SESSION_MAX:]
    touch(st)
    save(st)
    total_today = int((st.get("minutes_by_day") or {}).get(day) or 0)
    return True, ("⏱ اتسجلت <b>%d</b> دقيقة.%s\nالنهارده: <b>%d</b> دقيقة."
                  % (n, (" (" + _clip(item_key.split("::")[-1], 30) + ")") if item_key else "",
                     total_today))


def mb_from_miss(index, days=60, st=None):
    """يحوّل غلطة من سجل الغلطات لبنك الغلطات (بالرقم من /miss)."""
    st = load() if st is None else st
    rows = miss_rows(None, days, st)
    if not rows:
        return False, "مفيش غلطات مسجلة في آخر %d يوم." % int(days)
    try:
        want = int(str(index).strip().lstrip("#"))
    except (TypeError, ValueError):
        return False, "اكتب رقم الغلطة من <code>/miss</code>: <code>/mbfrommiss 1</code>"
    if want < 1 or want > len(rows):
        return False, "مفيش غلطة رقم %d (عندك %d)." % (want, len(rows))
    r = rows[want - 1]
    sid = str(r.get("sid") or "")
    what = str(r.get("f") or "").strip() or str(r.get("why") or "").strip()
    if not section(sid):
        return False, "المادة بتاعة الغلطة مش موجودة دلوقتي."
    if not what:
        return False, "الغلطة دي مش متسجل معاها الملف — سجّلها من الأول."
    ok, msg = add_mistake_item(sid, what, str(r.get("why") or ""), st=st)
    if not ok:
        return False, msg
    save(st)
    return True, "📝 «%s» بقت في بنك الغلطات — اقفلها من <code>/mb</code>." % _clip(what, 40)


def focus_next(minutes=25, st=None):
    """يبدأ جلسة تركيز على الملف اللي /startnow بيقترحه."""
    st = load() if st is None else st
    try:
        mins = int(str(minutes).strip())
    except (TypeError, ValueError):
        return False, "المدة لازم تكون رقم: <code>/focusnext 25</code>"
    if mins < 5 or mins > 120:
        return False, "المدة من ٥ لـ ١٢٠ دقيقة."
    if st.get("focus"):
        left = int(st["focus"].get("ends") or 0) - int(time.time())
        if left > 0:
            return False, "فيه جلسة شغالة فاضلها <b>%d</b> دقيقة." % max(0, left // 60)
    pick = start_now(st)
    if not pick.get("chosen"):
        return False, "مفيش ملفات في خطتك — ضيف ملف الأول: <code>/add fiqh درس</code>"
    sid, title = pick["chosen"]
    st["focus"] = {
        "started": int(time.time()),
        "ends": int(time.time()) + mins * 60,
        "minutes": mins,
        "sid": sid or "",
        "title": (title or "")[:120],
    }
    save(st)
    return True, ("⏱ بدأت <b>%d</b> دقيقة على: <b>%s</b> — %s\n<i>%s</i>"
                  % (mins, _clip(str(title), 40), _esc(str(pick.get("name") or "")),
                     pick.get("reason") or ""))


def exam_minutes(st=None):
    """لكل امتحان قريب: فاضل كام ملف، وكم دقيقة في اليوم محتاجة."""
    st = load() if st is None else st
    t = now_local().date()
    out = []
    for sid, day in (st.get("exams") or {}).items():
        sec = section(sid)
        if not sec:
            continue
        try:
            d = dt.date.fromisoformat(str(day)[:10])
        except (TypeError, ValueError):
            continue
        days = (d - t).days
        if days < 0:
            continue
        left = 0
        for it in (section_full(sid) or {}).get("items") or []:
            title = str(it.get("t") or "")
            if not title:
                continue
            if (st["items"].get(key(sid, title)) or {}).get("done"):
                continue
            left += 1
        per = _avg_minutes_for(sid, st)
        total_min = left * per
        per_day = -(-total_min // max(1, days + 1))
        out.append({"sid": sid, "name": sec.get("n") or sid, "days": days,
                    "left": left, "per": per, "total": total_min, "per_day": per_day})
    out.sort(key=lambda r: (r["days"], -r["left"]))
    return out


def exam_minutes_text(st=None):
    st = load() if st is None else st
    rows = exam_minutes(st)
    lines = ["⏳ <b>دقايق الامتحانات</b>", ""]
    if not rows:
        lines.append("مفيش امتحانات جاية مسجلة.")
        lines.append("")
        lines.append("سجّل: <code>/exam fiqh 2027-01-10</code>")
        return "\n".join(lines)
    for r in rows[:6]:
        when = "النهارده" if r["days"] == 0 else ("بكرة" if r["days"] == 1
                                                  else "فاضل %d يوم" % r["days"])
        lines.append("• <b>%s</b> — %s · فاضل <b>%d</b> ملف"
                     % (_esc(str(r["name"])), when, r["left"]))
        if r["left"]:
            lines.append("   محتاج <b>%d</b> دقيقة في اليوم (≈%d دقيقة للملف)."
                         % (r["per_day"], r["per"]))
    lines.append("")
    first = rows[0]
    if first["left"] and first["days"] <= 3 and first["per_day"] > 90:
        lines.append("⚠️ الوقت ضيق على %s — ابدأ حالاً: <code>/focusnext 45</code>"
                     % _esc(str(first["name"])))
    elif first["left"]:
        lines.append("💡 ابدأ بـ<code>/focusnext</code> على %s." % _esc(str(first["name"])))
    else:
        lines.append("✅ مفيش ملفات فاضلة قبل الامتحان — راجع بس.")
    return "\n".join(lines)


def subject_minutes(days=7, st=None):
    """دقايق التركيز لكل مادة في آخر كام يوم."""
    st = load() if st is None else st
    since = (now_local().date() - dt.timedelta(days=max(1, int(days)) - 1)).isoformat()
    agg = {}
    for r in (st.get("sessions_log") or []):
        if not isinstance(r, dict):
            continue
        if str(r.get("ts") or "")[:10] < since:
            continue
        item = str(r.get("item") or "")
        sid = item.split("::")[0] if "::" in item else ""
        try:
            mins = int(r.get("min") or 0)
        except (TypeError, ValueError):
            continue
        if mins <= 0:
            continue
        k = sid or "_"
        cur = agg.setdefault(k, {"sid": sid, "min": 0, "n": 0})
        cur["min"] += mins
        cur["n"] += 1
    rows = []
    for k, v in agg.items():
        name = (section(v["sid"]) or {}).get("n") if v["sid"] else "من غير مادة"
        rows.append({"sid": v["sid"], "name": name or v["sid"] or "من غير مادة",
                     "min": v["min"], "n": v["n"]})
    rows.sort(key=lambda r: (-r["min"], r["name"]))
    total = sum(r["min"] for r in rows)
    return {"days": int(days), "rows": rows, "total": total}


def subject_minutes_text(days=7, st=None):
    st = load() if st is None else st
    d = subject_minutes(days, st)
    lines = ["⏱ <b>دقايقك لكل مادة</b>", ""]
    if not d["total"]:
        lines.append("مفيش جلسات تركيز في آخر %d يوم." % d["days"])
        lines.append("")
        lines.append("سجّل: <code>/logminutes 30 fiqh</code> أو ابدأ <code>/focusnext</code>")
        return "\n".join(lines)
    lines.append("الإجمالي: <b>%d</b> دقيقة في %d يوم." % (d["total"], d["days"]))
    lines.append("")
    for r in d["rows"][:8]:
        pct = int(round(100.0 * r["min"] / d["total"]))
        lines.append("• <b>%s</b> — %d دقيقة (%d%%) · %d جلسة"
                     % (_esc(str(r["name"])), r["min"], pct, r["n"]))
    lines.append("")
    have = {r["sid"] for r in d["rows"] if r["sid"]}
    idle = [s for s in SECTIONS if s.get("k") not in have]
    if idle:
        lines.append("💡 مواد مفيهاش وقت خالص: " + " · ".join(
            _esc(str(s.get("n") or s.get("k"))) for s in idle[:4]))
    elif d["rows"] and d["rows"][0]["min"] >= 2 * max(1, d["total"] // 3):
        lines.append("⚠️ أغلب وقتك في مادة واحدة — نوّع: <code>/variety</code>")
    else:
        lines.append("✅ توزيعك متوازن.")
    return "\n".join(lines)


def week_kickoff(st=None):
    """بداية الأسبوع: حصيلة الأسبوع اللي فات + خطة الأسبوع الجاي في رسالة واحدة."""
    own = st is None
    st = st or load()
    since = (now_local().date() - dt.timedelta(days=6)).isoformat()
    done = 0
    for k, rec in (st.get("items") or {}).items():
        if isinstance(rec, dict) and str(rec.get("done") or "")[:10] >= since:
            done += 1
    mins = sum(int(r.get("min") or 0) for r in (st.get("sessions_log") or [])
               if isinstance(r, dict) and str(r.get("ts") or "")[:10] >= since)
    grades = 0
    for _sid, rows in (st.get("grades") or {}).items():
        for g in (rows or []):
            if str(g.get("d") or "")[:10] >= since:
                grades += 1
    fixed = 0
    for it in (st.get("mistake_bank") or []):
        if isinstance(it, dict) and str(it.get("fixed") or "")[:10] >= since:
            fixed += 1
    lines = ["🚀 <b>بداية أسبوع جديد</b>", ""]
    lines.append("الأسبوع اللي فات:")
    lines.append("• ملفات خلّصتها: <b>%d</b> · دقايق تركيز: <b>%d</b>" % (done, mins))
    lines.append("• درجات سجلتها: <b>%d</b> · غلطات قفلتها: <b>%d</b>"
                 % (grades, fixed))
    left = len([1 for it in (st.get("mistake_bank") or [])
                if isinstance(it, dict) and not it.get("fixed")])
    if left:
        lines.append("• غلطات لسه مفتوحة: <b>%d</b>" % left)
    lines.append("")
    plan_now = len(st.get("plan_assigned") or {})
    if plan_now:
        lines.append("خطتك الحالية: <b>%d</b> ملف — <code>/planon</code> يشوف يومك." % plan_now)
    else:
        ok, msg = plan_auto(14, st)
        st = load()
        lines.append("مفيش خطة — " + (msg if ok else msg))
    lines.append("")
    tips = []
    exams = []
    for sid, day in (st.get("exams") or {}).items():
        try:
            days = (dt.date.fromisoformat(str(day)[:10]) - now_local().date()).days
        except (TypeError, ValueError):
            continue
        if days >= 0:
            exams.append((days, sid))
    exams.sort()
    if exams:
        tips.append("أقرب امتحان: %s بعد <b>%d</b> يوم — <code>/examminutes</code>"
                    % (_esc(str((section(exams[0][1]) or {}).get("n") or exams[0][1])),
                       exams[0][0]))
    if left >= 3:
        tips.append("ابدأ بقفل غلطة: <code>/mb</code>")
    if mins < 60:
        tips.append("وقتك قليل — جلسة واحدة النهارده: <code>/focusnext 25</code>")
    if not tips:
        tips.append("اختار ملف وابدأ: <code>/startnow</code>")
    lines.append("خطوتك النهارده:")
    for t in tips[:3]:
        lines.append("• %s" % t)
    if own:
        save(st)
    return "\n".join(lines)


def learned_from_session(text, st=None):
    """يحفظ خلاصة على ملف آخر جلسة تركيز."""
    st = load() if st is None else st
    body = " ".join(str(text or "").split())[:300]
    if not body:
        return False, "اكتب الخلاصة: <code>/learned النهارده فهمت الفرق بين كذا وكذا</code>"
    rows = [r for r in (st.get("sessions_log") or []) if isinstance(r, dict)]
    if not rows:
        return False, "مفيش جلسات مسجلة — ابدأ <code>/focusnext</code> الأول."
    last = rows[-1]
    item = str(last.get("item") or "")
    if "::" not in item:
        return False, "آخر جلسة مش مربوطة بملف — ابدأ جلسة من الملف: <code>/focusnext</code>"
    sid, _sep, title = item.partition("::")
    if not section(sid) or not title:
        return False, "الملف بتاع آخر جلسة مش موجود دلوقتي."
    notes = st.setdefault("notes", {})
    k = key(sid, title)
    old = str(notes.get(k) or "").strip()
    notes[k] = (old + chr(10) + "• " + body).strip() if old else body
    st.setdefault("notes_reviewed", {})[k] = today()
    save(st)
    return True, "📝 اتضافت الخلاصة على <b>%s</b>." % _clip(title, 40)


def file_card_text(ref, st=None):
    """كارت ملف: حالته، ملاحظاته، مراجعته، وأخطاؤه."""
    st = load() if st is None else st
    sid, title = _split_file_ref(ref)
    if not sid or not title:
        return "اكتب المادة والملف: <code>/filecard fiqh::الوضوء</code>"
    sec = section(sid)
    if not sec:
        return "المادة «%s» مش موجودة." % sid
    titles = file_titles(sid)
    if title not in titles:
        near = [t for t in titles if title in t or t in title]
        if len(near) == 1:
            title = near[0]
        else:
            return "مفيش ملف اسمه «%s» في %s." % (title, sec.get("n") or sid)
    k = key(sid, title)
    rec = st["items"].get(k) or {}
    lines = ["📄 <b>%s</b> — %s" % (_esc(_clip(title, 50)), _esc(str(sec.get("n") or sid))), ""]
    lines.append("الحالة: %s" % ("✅ خلصته (%s)" % str(rec.get("done"))[:10]
                                if rec.get("done") else "⬜ لسه"))
    if rec.get("hard"):
        lines.append("🔥 متعلّم صعب")
    if rec.get("saved"):
        lines.append("⭐ محفوظ")
    lines.append("مراجعات: <b>%d</b>" % int(rec.get("reviews") or 0))
    if rec.get("next"):
        lines.append("المراجعة الجاية: <b>%s</b>" % str(rec.get("next"))[:10])
    if k in (st.get("plan_assigned") or {}):
        lines.append("في الخطة يوم: <b>%s</b>" % str(st["plan_assigned"][k])[:10])
    note = str((st.get("notes") or {}).get(k) or "").strip()
    lines.append("")
    if note:
        lines.append("📝 ملاحظتك:")
        for ln in note.split(chr(10))[:4]:
            lines.append("   %s" % _esc(ln[:160]))
    else:
        lines.append("📝 مفيش ملاحظة — من الكارت: <code>/note %s</code>" % sid)
    misses = [r for r in (st.get("misses") or [])
              if isinstance(r, dict) and str(r.get("sid")) == sid
              and str(r.get("f") or "") == title]
    if misses:
        whys = {}
        for r in misses:
            w = str(r.get("why") or "غير محدد")
            whys[w] = whys.get(w, 0) + 1
        top = sorted(whys.items(), key=lambda kv: -kv[1])[0][0]
        lines.append("")
        lines.append("❌ غلطت فيه <b>%d</b> مرة — أكتر سبب: %s"
                     % (len(misses), _esc(str(top))))
    lines.append("")
    if rec.get("done"):
        lines.append("راجعه: <code>/review</code> · علّم صعب: <code>/hardmark %s::%s</code>"
                     % (sid, title))
    else:
        lines.append("ابدأ جلسة عليه: <code>/focusnext</code>")
    return "\n".join(lines)


def clear_target(sid, st=None):
    """يمسح هدف مادة (لو اتحدد غلط أو خلاص مش مطلوب)."""
    st = load() if st is None else st
    sid = (sid or "").strip()
    sec = section(sid)
    if not sec:
        return False, "المادة «%s» مش موجودة." % sid
    targets = st.get("targets") or {}
    if sid not in targets:
        return False, "مفيش هدف متحدد لـ %s." % (sec.get("n") or sid)
    gone = targets.pop(sid)
    st["targets"] = targets
    save(st)
    return True, "🗑 اتشال هدف %s (كان %d%%)." % (sec.get("n") or sid, int(float(gone or 0)))


def hard_mark(ref, st=None):
    """يعلّم ملف كصعب أو يشيل العلامة بالأمر — (حالة جديدة، نص)."""
    st = load() if st is None else st
    sid, title = _split_file_ref(ref)
    if not sid or not title:
        return None, "اكتب المادة والملف: <code>/hardmark fiqh::الوضوء</code>"
    if not section(sid):
        return None, "المادة «%s» مش موجودة." % sid
    titles = file_titles(sid)
    if title not in titles:
        near = [t for t in titles if title in t or t in title]
        if len(near) == 1:
            title = near[0]
        else:
            return None, "مفيش ملف اسمه «%s» في %s." % (title, (section(sid) or {}).get("n") or sid)
    on = toggle_hard(sid, title, st)
    if on:
        return True, "🔥 «%s» اتعلّم صعب — هيرجعلك في المراجعة الأول." % _clip(title, 40)
    return False, "✳️ اتشالت علامة الصعب من «%s»." % _clip(title, 40)


def del_note_file(ref, st=None):
    """يمسح ملاحظة ملف (وبطاقة المراجعة بتاعتها) — للتصحيح مش للحذف العشوائي."""
    st = load() if st is None else st
    sid, title = _split_file_ref(ref)
    if not sid or not title:
        return False, "اكتب المادة والملف: <code>/notedel fiqh::الوضوء</code>"
    if not section(sid):
        return False, "المادة «%s» مش موجودة." % sid
    titles = file_titles(sid)
    if title not in titles:
        near = [t for t in titles if title in t or t in title]
        if len(near) == 1:
            title = near[0]
        else:
            return False, "مفيش ملف اسمه «%s» في %s." % (title, (section(sid) or {}).get("n") or sid)
    k = key(sid, title)
    had = bool((st.get("notes") or {}).get(k))
    if not had:
        return False, "مفيش ملاحظة على «%s»." % _clip(title, 40)
    (st.get("notes") or {}).pop(k, None)
    (st.get("notes_srs") or {}).pop(k, None)
    (st.get("notes_reviewed") or {}).pop(k, None)
    save(st)
    return True, "🗑 اتشالت ملاحظة «%s» (ومعاها بطاقة المراجعة)." % _clip(title, 40)


def clear_exam(sid, st=None):
    """يمسح تاريخ امتحان مادة (لو اتحدد غلط)."""
    st = load() if st is None else st
    sid = (sid or "").strip()
    sec = section(sid)
    if not sec:
        return False, "المادة «%s» مش موجودة." % sid
    exams = st.get("exams") or {}
    if sid not in exams:
        return False, "مفيش امتحان متسجل لـ %s." % (sec.get("n") or sid)
    gone = exams.pop(sid)
    st["exams"] = exams
    save(st)
    return True, "🗑 اتشال امتحان %s (كان %s)." % (sec.get("n") or sid, str(gone)[:10])


def plan_on(day, st=None):
    """ملفات الخطة في يوم معيّن مع الوقت المتوقع."""
    st = load() if st is None else st
    raw = str(day or "").strip().lower()
    base = now_local().date()
    if raw in ("", "today", "النهارده", "نهارده"):
        want = base
    elif raw in ("tomorrow", "بكرة", "بكره"):
        want = base + dt.timedelta(days=1)
    else:
        try:
            want = dt.date.fromisoformat(raw.replace("/", "-"))
        except ValueError:
            return None
    rows = []
    for k, day_s in (st.get("plan_assigned") or {}).items():
        if str(day_s or "")[:10] != want.isoformat():
            continue
        sid, _sep, title = k.partition("::")
        rec = st["items"].get(k) or {}
        rows.append({"sid": sid, "title": title or k, "done": bool(rec.get("done")),
                     "name": (section(sid) or {}).get("n") or sid})
    rows.sort(key=lambda r: (r["done"], r["sid"], r["title"]))
    mins = 0
    for r in rows:
        if not r["done"]:
            mins += _avg_minutes_for(r["sid"], st)
    return {"day": want, "rows": rows, "minutes": mins,
            "left": len([r for r in rows if not r["done"]])}


def plan_on_text(day, st=None):
    st = load() if st is None else st
    d = plan_on(day, st)
    if d is None:
        return "اكتب اليوم كده: <code>/planon 2026-12-28</code> أو <code>/planon بكرة</code>"
    lines = ["📅 <b>خطة %s</b>" % d["day"].isoformat(), ""]
    if not d["rows"]:
        lines.append("مفيش حاجة متخططة اليوم ده.")
        lines.append("")
        lines.append("وزّع ملفات مادة: <code>/planspread fiqh 7</code>")
        return "\n".join(lines)
    for r in d["rows"]:
        lines.append("%s <b>%s</b> — %s" % ("✅" if r["done"] else "⬜",
                                            _esc(_clip(r["title"], 40)), _esc(r["name"])))
    lines.append("")
    if d["left"]:
        lines.append("فاضل <b>%d</b> ملف · حوالي <b>%d</b> دقيقة." % (d["left"], d["minutes"]))
        lines.append("ابدأ بيهم: <code>/startnow</code>")
    else:
        lines.append("كل اللي في اليوم ده خلص ✅")
    return "\n".join(lines)


def fix_exam_result(sid, index, spec, st=None):
    """يصلّح نتيجة امتحان مسجلة بالرقم من غير ما يمسحها."""
    st = load() if st is None else st
    sid = (sid or "").strip()
    sec = section(sid)
    if not sec:
        return False, "المادة «%s» مش موجودة." % sid
    rows = (st.get("exam_results") or {}).get(sid) or []
    try:
        want = int(str(index).strip())
    except (TypeError, ValueError):
        return False, "اكتب رقم النتيجة: <code>/resultfix %s 1 18/20</code>" % sid
    if want < 1 or want > len(rows):
        return False, "مفيش نتيجة رقم %d في %s (عندك %d)." % (
            want, sec.get("n") or sid, len(rows))
    raw = str(spec or "").strip().replace(" ", "")
    m = GRADE_RE.match(raw)
    if not m:
        return False, "اكتب الدرجة كده: <code>/resultfix %s %d 18/20</code>" % (sid, want)
    sc, mx = float(m.group(1)), float(m.group(2))
    if mx <= 0 or sc < 0 or sc > mx:
        return False, "الدرجة لازم تكون بين ٠ والمجموع."
    rec = rows[want - 1]
    old = "%g/%g" % (float(rec.get("s") or 0), float(rec.get("m") or 1))
    rec["s"], rec["m"] = sc, mx
    st.setdefault("exam_results", {})[sid] = rows
    save(st)
    return True, "✏️ نتيجة %d في %s: %s → <b>%g/%g</b>" % (
        want, sec.get("n") or sid, old, sc, mx)


def plan_left_text(st=None):
    st = st or load()
    rows = plan_left(st)
    lines = ["🗂 <b>خططت ليهم ولسه</b>", ""]
    if not rows:
        lines.append("مفيش حاجة متأخرة عن الخطة ✅ — كل اللي دخل الخطة اتعمل.")
        return "\n".join(lines)
    for r in rows:
        sec = section(r["sid"]) or {}
        age = r["age"]
        when = "النهارده" if age <= 0 else ("امبارح" if age == 1 else "من %d يوم" % age)
        lines.append("• <b>%s</b> — %s <i>(%s، %s)</i>" % (
            _clip(r["title"], 40), sec.get("n") or r["sid"], when, r["day"]))
    lines.append("")
    oldest = rows[0]
    lines.append("أقدم واحدة: <b>%s</b> من %d يوم." % (_clip(oldest["title"], 40), oldest["age"]))
    lines.append("💡 ابدأ بيها — ١٠ دقايق تكفي تقفلها.")
    return "\n".join(lines)


# ------------------------------------------------------------------ تاريخ درجاتك
def grade_history(sid, st=None):
    """درجات مادة بالترتيب مع النسبة والاتجاه."""
    st = st or load()
    rows = [r for r in ((st.get("grades") or {}).get(sid) or []) if isinstance(r, dict)]
    out = []
    for r in rows:
        try:
            m = float(r.get("m") or 0)
            sc = float(r.get("s") or 0)
        except (TypeError, ValueError):
            continue
        if m <= 0:
            continue
        out.append({"pct": 100.0 * sc / m, "s": sc, "m": m,
                    "t": str(r.get("t") or ""), "d": str(r.get("d") or "")[:10],
                    "w": r.get("w") or 1})
    return out


def grade_history_text(sid, st=None):
    st = st or load()
    sec = section(sid)
    if not sec:
        return "المادة «%s» مش موجودة — /board يشوف الأكواد." % sid
    rows = grade_history(sid, st)
    lines = ["📈 <b>تاريخ درجات %s</b>" % (sec.get("n") or sid), ""]
    if not rows:
        lines.append("مفيش درجات مسجلة للمادة دي.")
        lines.append("")
        lines.append("سجّل: <code>/grade %s 18/20</code>" % sid)
        return "\n".join(lines)
    for i, r in enumerate(rows, 1):
        arrow = ""
        if i > 1:
            diff = r["pct"] - rows[i - 2]["pct"]
            arrow = " ⬆️" if diff > 1 else (" ⬇️" if diff < -1 else " =")
        label = (" <i>(%s)</i>" % _clip(r["t"], 22)) if r["t"] else ""
        lines.append("%d. %s/%s = <b>%d%%</b>%s%s%s" % (
            i, _fmt_num(r["s"]), _fmt_num(r["m"]), int(round(r["pct"])), arrow,
            (" · " + r["d"]) if r["d"] else "", label))
    best = max(rows, key=lambda r: r["pct"])
    worst = min(rows, key=lambda r: r["pct"])
    avg = sum(r["pct"] for r in rows) / len(rows)
    last3 = rows[-3:]
    avg3 = sum(r["pct"] for r in last3) / len(last3)
    lines.append("")
    lines.append("📊 المتوسط: <b>%d%%</b> · آخر ٣ درجات: <b>%d%%</b>" % (
        int(round(avg)), int(round(avg3))))
    lines.append("🥇 أفضل: <b>%d%%</b> · 🥉 أضعف: <b>%d%%</b>" % (
        int(round(best["pct"])), int(round(worst["pct"]))))
    if len(rows) >= 2:
        trend = rows[-1]["pct"] - rows[0]["pct"]
        if trend > 5:
            lines.append("💪 في تحسن واضح (+%d نقطة من أول درجة)." % int(round(trend)))
        elif trend < -5:
            lines.append("⚠️ نازل %d نقطة من أول درجة — راجع اللي اتغير." % int(round(-trend)))
        else:
            lines.append("👌 مستواك ثابت — درجة أحسن في الجاي تفرق.")
    return "\n".join(lines)


def _fmt_num(x):
    try:
        x = float(x)
    except (TypeError, ValueError):
        return str(x)
    return str(int(x)) if x == int(x) else ("%.1f" % x)


# ------------------------------------------------------------------ أنواع الامتحانات
def grade_types(st=None):
    """متوسط كل نوع امتحان (من اسم الدرجة) لكل مادة."""
    st = st or load()
    out = {}
    for sid, rows in (st.get("grades") or {}).items():
        for r in rows or []:
            if not isinstance(r, dict):
                continue
            try:
                m = float(r.get("m") or 0)
                sc = float(r.get("s") or 0)
            except (TypeError, ValueError):
                continue
            if m <= 0:
                continue
            t = (str(r.get("t") or "").strip() or "بدون اسم")
            out.setdefault(sid, {}).setdefault(t, []).append(100.0 * sc / m)
    return out


def grade_types_text(st=None):
    st = st or load()
    data = grade_types(st)
    lines = ["🗂 <b>درجاتك حسب نوع الامتحان</b>", ""]
    if not data:
        lines.append("مفيش درجات مسجلة لسه.")
        lines.append("")
        lines.append("سجّل درجة باسمها: <code>/grade fiqh 18/20 شهري</code>")
        return "\n".join(lines)
    overall = {}
    for sid, types in data.items():
        sec = section(sid) or {}
        parts = []
        for t, vals in types.items():
            avg = sum(vals) / len(vals)
            overall.setdefault(t, []).append(avg)
            parts.append("%s: <b>%d%%</b>" % (_clip(t, 20), int(round(avg))))
        lines.append("• <b>%s</b> — %s" % (sec.get("n") or sid, " · ".join(parts)))
    lines.append("")
    lines.append("<b>المتوسط لكل نوع:</b>")
    ranked = sorted(((sum(v) / len(v), t) for t, v in overall.items()))
    for avg, t in ranked:
        lines.append("• %s — <b>%d%%</b>" % (_clip(t, 24), int(round(avg))))
    if len(ranked) >= 2 and ranked[-1][0] - ranked[0][0] > 5:
        lines.append("")
        lines.append("⚠️ أضعف نوع عندك: <b>%s</b> (%d%%) — ركّز عليه في المراجعة." % (
            _clip(ranked[0][1], 24), int(round(ranked[0][0]))))
    return "\n".join(lines)


# ------------------------------------------------------------------ خطة تركيز الأسبوع
def focus_plan(st=None):
    """خطة التركيز: الهدف الأسبوعي، المنفذ، الفاضل، والمطلوب كل يوم."""
    st = st or load()
    goal = week_focus_goal(st)
    done = week_focus_minutes(st)
    today_d = now_local().date()
    start = week_start_sat(today_d)
    left_days = 7 - ((today_d.weekday() + 2) % 7)
    need = max(0, goal - done) if goal else 0
    per_day = (need / float(left_days)) if left_days else float(need)
    today_min = int((st.get("minutes_by_day") or {}).get(today_d.isoformat()) or 0)
    return {"goal": goal, "done": done, "need": need, "left_days": left_days,
            "per_day": per_day, "today": today_min, "start": start.isoformat()}


def focus_plan_text(st=None):
    st = st or load()
    d = focus_plan(st)
    lines = ["🎯 <b>خطة تركيز الأسبوع</b>", ""]
    if not d["goal"]:
        lines.append("لسه محددتش هدف أسبوعي.")
        lines.append("")
        lines.append("حدّده: <code>/wgoal 300</code> (٣٠٠ دقيقة في الأسبوع).")
        lines.append("💡 ٣٠٠ دقيقة = ٢٠ دقيقة كل يوم تقريبًا.")
        return "\n".join(lines)
    pct = min(100, int(round(100.0 * d["done"] / d["goal"])))
    filled = int(round(10.0 * pct / 100))
    lines.append("%s <b>%d%%</b>" % ("█" * filled + "░" * (10 - filled), pct))
    lines.append("خلصت <b>%d</b> من <b>%d</b> دقيقة." % (d["done"], d["goal"]))
    if d["need"] == 0:
        lines.append("")
        lines.append("🎉 هدف الأسبوع خلص — لو عايز تزود: <code>/wgoal %d</code>." % (d["goal"] + 60))
        return "\n".join(lines)
    lines.append("فاضل <b>%d</b> دقيقة في <b>%d</b> يوم." % (d["need"], d["left_days"]))
    lines.append("يعني ~<b>%d</b> دقيقة كل يوم." % int(round(d["per_day"] + 0.49)))
    lines.append("")
    if d["today"]:
        lines.append("⏱ النهارده عملت <b>%d</b> دقيقة." % d["today"])
    else:
        lines.append("⏱ النهارده لسه مفيش تركيز مسجل.")
    if d["per_day"] <= 25:
        lines.append("💡 جلسة ٢٥ دقيقة النهارده تكفي وتعدّي.")
    else:
        lines.append("💡 جلسة ٢٥ دقيقة × %d النهارده." % max(1, int(round(d["per_day"] / 25.0 + 0.49))))
    return "\n".join(lines)


# ------------------------------------------------------------------ خطة النهارده بالوقت
def _avg_minutes_for(sid, st, default=20):
    """متوسط طول جلسة التركيز على المادة دي من السجل، وإلا الافتراضي."""
    rows = [r for r in (st.get("sessions_log") or []) if isinstance(r, dict)]
    mins = [int(r.get("min") or 0) for r in rows if str(r.get("item") or "")]
    if not mins:
        return int(default)
    avg = sum(mins) / float(len(mins))
    return max(10, min(60, int(round(avg))))


def plan_time_text(st=None):
    """خطة النهارده مع وقت متوقع لكل ملف والإجمالي."""
    st = st or load()
    items = plan_items(3, st)
    lines = ["🕒 <b>خطة النهارده بالوقت</b>", ""]
    if not items:
        lines.append("مفيش حاجة في الخطة النهارده — كل حاجة متظبطة ✅")
        return "\n".join(lines)
    total = 0
    for sid, idx, title in items:
        est = _avg_minutes_for(sid, st)
        total += est
        sec = section(sid) or {}
        lines.append("• <b>%s</b> — %s <i>(~%d دقيقة)</i>" % (
            _clip(title, 40), sec.get("n") or sid, est))
    lines.append("")
    lines.append("⏱ الإجمالي المتوقع: <b>%d</b> دقيقة." % total)
    now = now_local()
    end = now + dt.timedelta(minutes=total)
    lines.append("لو بدأت دلوقتي: تخلص حوالي <b>%s</b>." % end.strftime("%H:%M"))
    if total > 60:
        lines.append("💡 قسّمها جلسة أو اتنين — %d دقيقة ورا بعض تقيلة." % total)
    return "\n".join(lines)


# ------------------------------------------------------------------ امتحانات عدّت
def past_exams(st=None):
    """امتحانات تاريخها عدّى — ومحتاجة نتيجة أو أرشفة."""
    st = st or load()
    t = now_local().date().isoformat()
    out = []
    for sid, d in (st.get("exams") or {}).items():
        day = str(d or "")[:10]
        if not day or day >= t:
            continue
        sec = section(sid) or {}
        recorded = any(str(r.get("d") or "")[:10] >= day
                       for r in ((st.get("exam_results") or {}).get(sid) or [])
                       if isinstance(r, dict))
        try:
            gap = (now_local().date() - dt.date.fromisoformat(day)).days
        except ValueError:
            gap = 0
        out.append({"k": sid, "n": sec.get("n") or sid, "date": day,
                    "gap": gap, "recorded": recorded})
    out.sort(key=lambda r: r["date"], reverse=True)
    return out


def examcheck_text(st=None):
    st = st or load()
    rows = past_exams(st)
    lines = ["🗂 <b>امتحانات عدّت</b>", ""]
    if not rows:
        lines.append("مفيش امتحان قديم مسجل — كله تمام ✅")
        lines.append("")
        lines.append("سجّل امتحان جاي: <code>/exam fiqh 2027-01-05</code>")
        return "\n".join(lines)
    need = [r for r in rows if not r["recorded"]]
    done = [r for r in rows if r["recorded"]]
    if need:
        lines.append("<b>محتاجة نتيجة:</b>")
        for r in need:
            lines.append("• <b>%s</b> — كان %s (من %d يوم)" % (r["n"], r["date"], r["gap"]))
        lines.append("")
        lines.append("سجّل النتيجة: <code>/examresult %s 18/20</code>" % need[0]["k"])
    if done:
        lines.append("")
        lines.append("<b>نتايجها متسجلة:</b>")
        for r in done:
            lines.append("• %s — %s ✅" % (r["n"], r["date"]))
    lines.append("")
    lines.append("💡 بعد ما تسجل النتيجة، امسح الامتحان القديم من الأزرار تحت.")
    return "\n".join(lines)


def examcheck_kb(st=None):
    st = st or load()
    rows = [r for r in past_exams(st) if r["recorded"]][:4]
    kb = []
    for r in rows:
        kb.append([{"text": "🧹 امسح %s" % _clip(r["n"], 20),
                    "callback_data": "p:examclear:%s" % r["k"]}])
    kb.append([{"text": "📝 امتحاناتي", "callback_data": "p:exams"},
               {"text": "🔙 رجوع", "callback_data": "home"}])
    return {"inline_keyboard": kb}


# ------------------------------------------------------------------ طاقتك ومذاكرتك
MOOD_LABELS = {5: "🔥 طاقة عالية", 4: "🙂 كويس", 3: "😐 عادي", 2: "😕 تعبان", 1: "😩 خلاص"}


def set_mood(level, st=None):
    st = st or load()
    try:
        level = int(level)
    except (TypeError, ValueError):
        return False, "اكتب رقم من ١ لـ ٥: /mood 4"
    if level < 1 or level > 5:
        return False, "الطاقة من ١ (تعبان) لـ ٥ (مشتعل)."
    st.setdefault("mood", {})[today()] = level
    save(st)
    return True, "%s — سجلت طاقتك النهارده." % MOOD_LABELS[level]


def mood_rows(days=14, st=None):
    st = st or load()
    mood = st.get("mood") or {}
    mins = st.get("minutes_by_day") or {}
    out = []
    d0 = now_local().date()
    for i in range(int(days)):
        day = (d0 - dt.timedelta(days=i)).isoformat()
        if day in mood:
            out.append({"d": day, "mood": int(mood[day]), "min": int(mins.get(day) or 0)})
    return out


def mood_text(st=None):
    st = st or load()
    rows = mood_rows(14, st)
    lines = ["🙂 <b>طاقتك ومذاكرتك</b>", ""]
    if not rows:
        lines.append("لسه مسجلتش طاقتك — اكتب <code>/mood 4</code> كل يوم دقيقتين.")
        lines.append("")
        lines.append("💡 بعد أسبوع هتشوف إمتى طاقتك عالية وإمتى مذاكرتك أحسن.")
        return "\n".join(lines)
    for r in rows[:7]:
        when = "النهارده" if r["d"] == today() else r["d"][5:]
        lines.append("%s — %s · <b>%d</b> دقيقة تركيز" % (
            when, MOOD_LABELS.get(r["mood"], str(r["mood"])), r["min"]))
    high = [r["min"] for r in rows if r["mood"] >= 4]
    low = [r["min"] for r in rows if r["mood"] <= 2]
    lines.append("")
    if high and low:
        avg_h = sum(high) / len(high)
        avg_l = sum(low) / len(low)
        lines.append("📊 أيام طاقتك عالية: <b>%d</b> دقيقة في المتوسط." % int(round(avg_h)))
        lines.append("📊 أيام طاقتك واطية: <b>%d</b> دقيقة في المتوسط." % int(round(avg_l)))
        if avg_h > avg_l + 5:
            lines.append("💡 لما تكون مرتاح بتذاكر أكتر — خطط الشغل التقيل في الأيام دي.")
        elif avg_l > avg_h + 5:
            lines.append("💡 بتذاكر أحسن وإنت هادي — جرّب جلسات أقصر في الأيام الكويسة.")
        else:
            lines.append("💡 مذاكرتك مش متأثرة بطاقتك — استمر.")
    else:
        lines.append("📊 محتاج تسجل أيام أكتر (طاقة عالية وواطية) عشان أقارنلك.")
    lines.append("")
    lines.append("<i>آخر %d يوم مسجل فيهم طاقة.</i>" % len(rows))
    return "\n".join(lines)


def mood_kb():
    row = [{"text": MOOD_LABELS[i].split()[0], "callback_data": "p:mood:%d" % i}
           for i in (5, 4, 3, 2, 1)]
    return {"inline_keyboard": [row,
                                [{"text": "🔙 رجوع", "callback_data": "home"}]]}


# ------------------------------------------------------------------ كل أهدافك في شاشة
def files_today(st=None):
    st = st or load()
    t = today()
    n = 0
    for sid, _idx, item in all_items():
        rec = st["items"].get(key(sid, item.get("t"))) or {}
        if str(rec.get("done") or "")[:10] == t:
            n += 1
    return n


def goals_overview(st=None):
    """كل أهدافك في قاموس واحد: يومي، أسبوعي، مواد، سلسلة."""
    st = st or load()
    dg = st.get("daily_goal") or {}
    fw = files_week(st)
    fp = focus_plan(st)
    today_min = int((st.get("minutes_by_day") or {}).get(today()) or 0)
    targets = []
    for sid, val in (st.get("targets") or {}).items():
        try:
            tgt = int(float(val))
        except (TypeError, ValueError):
            continue
        g = grade_stats(sid, st)
        targets.append({"k": sid, "n": (section(sid) or {}).get("n") or sid,
                        "target": tgt, "have": g["pct"]})
    return {
        "files_goal": int(dg.get("files") or 0),
        "files_done": files_today(st),
        "focus_goal": int(st.get("focus_goal") or 0),
        "focus_today": today_min,
        "week_focus_goal": fp["goal"], "week_focus_done": fp["done"],
        "week_files_goal": fw["goal"], "week_files_done": fw["done"],
        "targets": targets,
        "streak": int(st.get("streak") or 0),
        "best": int(st.get("best_streak") or 0),
    }


def goals_text(st=None):
    st = st or load()
    d = goals_overview(st)
    lines = ["🎯 <b>أهدافك كلها</b>", ""]
    any_goal = False

    def bar(done, goal):
        pct = min(100, int(round(100.0 * done / goal))) if goal else 0
        filled = int(round(10.0 * pct / 100))
        return "%s %d%%" % ("█" * filled + "░" * (10 - filled), pct)

    if d["files_goal"]:
        any_goal = True
        lines.append("📄 ملفات النهارده: %s (%d/%d)" % (
            bar(d["files_done"], d["files_goal"]), d["files_done"], d["files_goal"]))
    if d["focus_goal"]:
        any_goal = True
        lines.append("⏱ تركيز النهارده: %s (%d/%d دقيقة)" % (
            bar(d["focus_today"], d["focus_goal"]), d["focus_today"], d["focus_goal"]))
    if d["week_files_goal"]:
        any_goal = True
        lines.append("🗓 ملفات الأسبوع: %s (%d/%d)" % (
            bar(d["week_files_done"], d["week_files_goal"]),
            d["week_files_done"], d["week_files_goal"]))
    if d["week_focus_goal"]:
        any_goal = True
        lines.append("⏱ تركيز الأسبوع: %s (%d/%d دقيقة)" % (
            bar(d["week_focus_done"], d["week_focus_goal"]),
            d["week_focus_done"], d["week_focus_goal"]))
    if d["targets"]:
        any_goal = True
        lines.append("")
        lines.append("<b>أهداف المواد:</b>")
        for t in d["targets"]:
            if t["have"] is None:
                lines.append("• %s — هدف %d%% (مفيش درجات)" % (t["n"], t["target"]))
                continue
            gap = t["target"] - t["have"]
            mark = "✅" if gap <= 0 else "•"
            extra = "" if gap <= 0 else " — فاضل %d%%" % int(round(gap))
            lines.append("%s %s: %d%% من %d%%%s" % (
                mark, t["n"], int(round(t["have"])), t["target"], extra))
    if d["streak"] or d["best"]:
        any_goal = True
        lines.append("")
        lines.append("🔥 السلسلة: <b>%d</b> يوم (أفضل %d)" % (d["streak"], d["best"]))
    if not any_goal:
        lines.append("مفيش أهداف محددة لسه.")
        lines.append("")
        lines.append("ابدأ بواحد: <code>/dgoal 1</code> ملف النهارده، "
                     "<code>/fgoal 25</code>، أو <code>/target fiqh 90</code>.")
        return "\n".join(lines)
    lines.append("")
    lines.append("💡 عدّل أي هدف من أوامره: /dgoal · /fgoal · /wgoal · /wfiles · /target")
    return "\n".join(lines)


# ------------------------------------------------------------------ انتظامك ٤ أسابيع
def consistency(st=None, weeks=4):
    """أيام المذاكرة في كل أسبوع (السبت أول) + إجمالي الدقايق."""
    st = st or load()
    mins = st.get("minutes_by_day") or {}
    done_days = {}
    for sid, _idx, item in all_items():
        rec = st["items"].get(key(sid, item.get("t"))) or {}
        d = str(rec.get("done") or "")[:10]
        if d:
            done_days[d] = done_days.get(d, 0) + 1
    out = []
    base = week_start_sat()
    for i in range(int(weeks)):
        start = base - dt.timedelta(days=7 * i)
        end = start + dt.timedelta(days=6)
        a, b = start.isoformat(), end.isoformat()
        days = {d for d in mins if a <= str(d)[:10] <= b and int(mins.get(d) or 0) > 0}
        days |= {d for d in done_days if a <= d <= b}
        m = sum(int(v or 0) for d, v in mins.items() if a <= str(d)[:10] <= b)
        out.append({"start": a, "end": b, "days": len(days),
                    "files": sum(n for d, n in done_days.items() if a <= d <= b),
                    "minutes": m})
    return out


def consistency_text(st=None):
    st = st or load()
    rows = consistency(st)
    lines = ["📅 <b>انتظامك آخر ٤ أسابيع</b>", ""]
    if not any(r["days"] or r["minutes"] for r in rows):
        lines.append("لسه مفيش نشاط مسجل في الأسابيع دي.")
        lines.append("")
        lines.append("💡 جلسة تركيز واحدة أو ملف واحد يكفي يبدأ العد.")
        return "\n".join(lines)
    for i, r in enumerate(rows):
        label = "الأسبوع ده" if i == 0 else ("الأسبوع اللي فات" if i == 1 else "من %s" % r["start"][5:])
        pct = int(round(100.0 * r["days"] / 7.0))
        filled = int(round(10.0 * r["days"] / 7.0))
        lines.append("<b>%s</b> (%s → %s)" % (label, r["start"][5:], r["end"][5:]))
        lines.append("  %s %d/7 يوم · %d ملف · %d دقيقة" % (
            "█" * filled + "░" * (10 - filled), r["days"], r["files"], r["minutes"]))
    lines.append("")
    cur = rows[0]["days"]
    prev = rows[1]["days"] if len(rows) > 1 else 0
    if cur >= prev + 2:
        lines.append("📈 أحسن من الأسبوع اللي فات (+%d يوم)." % (cur - prev))
    elif prev >= cur + 2:
        lines.append("📉 أقل من الأسبوع اللي فات (%d يوم)." % (prev - cur))
    else:
        lines.append("👌 مستواك ثابت — %d يوم الأسبوع ده." % cur)
    avg = sum(r["days"] for r in rows) / float(len(rows))
    lines.append("💡 متوسطك %.1f يوم في الأسبوع — ٥ أيام هدف كويس." % avg)
    return "\n".join(lines)


# ------------------------------------------------------------------ ملاحظات محتاجة مراجعة
def stale_notes(days=30, st=None):
    """ملاحظات عمرها أكتر من كام يوم من غير مراجعة (أو ما اتراجعتش خالص)."""
    st = st or load()
    reviewed = st.get("notes_reviewed") or {}
    out = []
    for k, body in (st.get("notes") or {}).items():
        if not isinstance(body, str) or not body.strip():
            continue
        sid, _sep, title = k.partition("::")
        last = str(reviewed.get(k) or "")[:10]
        if last:
            try:
                age = (now_local().date() - dt.date.fromisoformat(last)).days
            except ValueError:
                age = None
        else:
            age = None
        if age is None:
            out.append({"k": k, "sid": sid, "title": title or k,
                        "note": body.strip(), "last": last, "age": None})
        elif age >= int(days):
            out.append({"k": k, "sid": sid, "title": title or k,
                        "note": body.strip(), "last": last, "age": age})
    out.sort(key=lambda r: (r["age"] is not None, -(r["age"] or 0), r["k"]))
    return out


def stale_notes_text(days=30, st=None):
    st = st or load()
    rows = stale_notes(days, st)
    total_notes = sum(1 for v in (st.get("notes") or {}).values()
                      if isinstance(v, str) and v.strip())
    lines = ["🗒 <b>ملاحظات محتاجة مراجعة</b>", ""]
    if not rows:
        lines.append("كل ملاحظاتك ات راجعت قريب ✅")
        return "\n".join(lines)
    never = [r for r in rows if r["age"] is None]
    old = [r for r in rows if r["age"] is not None]
    if never:
        lines.append("<b>ما اتراجعتش قبل كده (%d):</b>" % len(never))
        for r in never[:5]:
            sec = section(r["sid"]) or {}
            lines.append("• <b>%s</b> — %s" % (
                _clip(r["title"], 34), sec.get("n") or r["sid"]))
    if old:
        if never:
            lines.append("")
        lines.append("<b>مر عليها %d يوم أو أكتر (%d):</b>" % (int(days), len(old)))
        for r in old[:5]:
            sec = section(r["sid"]) or {}
            lines.append("• <b>%s</b> — %s (آخر مراجعة %s)" % (
                _clip(r["title"], 34), sec.get("n") or r["sid"], r["last"]))
    lines.append("")
    lines.append("من <b>%d</b> ملاحظة، <b>%d</b> محتاجة مراجعة." % (total_notes, len(rows)))
    lines.append("💡 افتح /notesreview وراجع شوية — دقيقة لكل ملاحظة.")
    return "\n".join(lines)


# ------------------------------------------------------------------ جاهزية كل مادة للامتحان
def exam_readiness(st=None):
    """لكل مادة ليها امتحان: الأيام الباقية، نسبة إنجاز الملفات، والمراجعات المتأخرة."""
    st = st or load()
    out = []
    today_d = now_local().date()
    for sid, d in (st.get("exams") or {}).items():
        try:
            day = dt.date.fromisoformat(str(d))
        except ValueError:
            continue
        days = (day - today_d).days
        if days < 0:
            continue
        sec = section(sid) or {}
        items = (section_full(sid) or {}).get("items") or []
        done = sum(1 for it in items
                   if (st["items"].get(key(sid, it.get("t"))) or {}).get("done"))
        total = len(items)
        pct = int(round(100.0 * done / total)) if total else 0
        due = 0
        for it in items:
            rec = st["items"].get(key(sid, it.get("t"))) or {}
            nxt = str(rec.get("next") or "")[:10]
            if rec.get("done") and nxt and nxt <= today_d.isoformat():
                due += 1
        need_per_day = 0.0
        left = max(0, total - done)
        if days > 0 and left:
            need_per_day = left / float(days)
        out.append({"k": sid, "n": sec.get("n") or sid, "date": day.isoformat(),
                    "days": days, "done": done, "total": total, "pct": pct,
                    "due": due, "per_day": need_per_day})
    out.sort(key=lambda r: (r["days"], -r["pct"]))
    return out


def exam_ready_text(st=None):
    st = st or load()
    rows = exam_readiness(st)
    lines = ["🎯 <b>جاهزيتك للامتحانات</b>", ""]
    if not rows:
        lines.append("مفيش امتحانات جاية مسجلة.")
        lines.append("")
        lines.append("سجّل: <code>/exam fiqh 2027-01-05</code>")
        return "\n".join(lines)
    for r in rows:
        filled = int(round(10.0 * r["pct"] / 100))
        when = "النهارده" if r["days"] == 0 else ("بكرة" if r["days"] == 1 else "بعد %d يوم" % r["days"])
        lines.append("<b>%s</b> — %s (%s)" % (r["n"], when, r["date"]))
        lines.append("  %s %d%% (%d/%d ملف)" % (
            "█" * filled + "░" * (10 - filled), r["pct"], r["done"], r["total"]))
        if r["due"]:
            lines.append("  🔁 مراجعات مستحقة: <b>%d</b>" % r["due"])
        if r["per_day"] > 0:
            lines.append("  ⏱ محتاج <b>%.1f</b> ملف كل يوم عشان تخلص." % r["per_day"])
        elif r["total"] and r["done"] >= r["total"]:
            lines.append("  ✅ خلّصت ملفات المادة — راجع بس.")
    lines.append("")
    worst = min(rows, key=lambda r: (r["pct"], r["days"]))
    lines.append("⚠️ أقل مادة جاهزة: <b>%s</b> (%d%%) — ابدأ بيها." % (worst["n"], worst["pct"]))
    return "\n".join(lines)


# ------------------------------------------------------------------ ملفات من غير ملاحظات
def missing_notes(st=None):
    """ملفات خلصتها ومفيهاش ملاحظة — الأقدم إنجازًا الأول."""
    st = st or load()
    out = []
    for sid, _idx, item in all_items():
        rec = st["items"].get(key(sid, item.get("t"))) or {}
        if not rec.get("done"):
            continue
        if get_note(sid, item.get("t"), st):
            continue
        out.append({"sid": sid, "title": item.get("t") or "ملف",
                    "done": str(rec.get("done"))[:10]})
    out.sort(key=lambda r: r["done"])
    return out


def missing_notes_text(st=None):
    st = st or load()
    rows = missing_notes(st)
    done_total = 0
    for sid, _idx, item in all_items():
        rec = st["items"].get(key(sid, item.get("t"))) or {}
        if rec.get("done"):
            done_total += 1
    lines = ["📝 <b>ملفات من غير ملاحظات</b>", ""]
    if not done_total:
        lines.append("لسه ما خلصتش ملفات — أول ما تخلص ملف تقدر تكتب عليه ملاحظة.")
        return "\n".join(lines)
    if not rows:
        lines.append("كل ملف خلصته عليه ملاحظة 👏")
        lines.append("")
        lines.append("💡 الملاحظة هي اللي تتحول لبطاقة مراجعة في /flash.")
        return "\n".join(lines)
    by_subject = {}
    for r in rows:
        by_subject.setdefault(r["sid"], []).append(r)
    for sid, items in sorted(by_subject.items(), key=lambda kv: -len(kv[1])):
        sec = section(sid) or {}
        lines.append("<b>%s</b> — %d ملف" % (sec.get("n") or sid, len(items)))
        for r in items[:3]:
            lines.append("  • %s <i>(%s)</i>" % (_clip(r["title"], 34), r["done"]))
        if len(items) > 3:
            lines.append("  <i>و%d كمان</i>" % (len(items) - 3))
    lines.append("")
    pct = int(round(100.0 * (done_total - len(rows)) / done_total)) if done_total else 0
    lines.append("عندك ملاحظات على <b>%d%%</b> من الملفات اللي خلصتها (%d من %d)." % (
        pct, done_total - len(rows), done_total))
    lines.append("💡 من أي ملف اضغط «📝 ملاحظة» — دقيقة واحدة تكفي.")
    return "\n".join(lines)


# ------------------------------------------------------------------ تنفيذ هدف اليوم
def daily_goal_hits(days=14, st=None):
    """كام يوم حققت هدف الملفات اليومي في آخر فترة."""
    st = st or load()
    goal = int((st.get("daily_goal") or {}).get("files") or 0)
    if goal <= 0:
        return {"goal": 0, "rows": [], "hits": 0, "total": 0, "streak": 0}
    per_day = {}
    for sid, _idx, item in all_items():
        rec = st["items"].get(key(sid, item.get("t"))) or {}
        d = str(rec.get("done") or "")[:10]
        if d:
            per_day[d] = per_day.get(d, 0) + 1
    rows = []
    d0 = now_local().date()
    for i in range(int(days)):
        day = (d0 - dt.timedelta(days=i)).isoformat()
        n = per_day.get(day, 0)
        rows.append({"d": day, "n": n, "hit": n >= goal})
    hits = sum(1 for r in rows if r["hit"])
    # أطول سلسلة أيام متتالية وصل فيها الهدف
    best = cur = 0
    for r in reversed(rows):
        if r["hit"]:
            cur += 1
            best = max(best, cur)
        else:
            cur = 0
    return {"goal": goal, "rows": rows, "hits": hits, "total": len(rows), "streak": best}


def planhit_text(days=14, st=None):
    st = st or load()
    d = daily_goal_hits(days, st)
    lines = ["🎯 <b>تنفيذ هدف اليوم</b>", ""]
    if not d["goal"]:
        lines.append("مفيش هدف يومي محدد.")
        lines.append("")
        lines.append("حدّده: <code>/dgoal 1</code> — ملف واحد في اليوم.")
        return "\n".join(lines)
    lines.append("هدفك: <b>%d</b> ملف في اليوم." % d["goal"])
    pct = int(round(100.0 * d["hits"] / d["total"])) if d["total"] else 0
    filled = int(round(10.0 * pct / 100))
    lines.append("%s <b>%d%%</b>" % ("█" * filled + "░" * (10 - filled), pct))
    lines.append("وصلت هدفك <b>%d</b> يوم من <b>%d</b>." % (d["hits"], d["total"]))
    if d["streak"]:
        lines.append("🔥 أطول سلسلة أيام متتالية وصلت فيها الهدف: <b>%d</b>." % d["streak"])
    lines.append("")
    lines.append("<b>آخر ٧ أيام:</b>")
    for r in d["rows"][:7]:
        mark = "✅" if r["hit"] else "⚪"
        when = "النهارده" if r["d"] == today() else r["d"][5:]
        lines.append("%s %s — %d ملف" % (mark, when, r["n"]))
    lines.append("")
    if pct >= 70:
        lines.append("💪 التزامك بالهدف اليومي عالي — كمّل.")
    elif pct >= 40:
        lines.append("👌 نص الطريق — يوم كمان في الأسبوع يفرق.")
    else:
        lines.append("💡 الهدف اليومي صغير وممكن: ملف واحد بس، وعدّد الأيام اللي بتوصله.")
    return "\n".join(lines)


# ------------------------------------------------------------------ مراجعة الأسبوع الجاي
def review_forecast(days=7, st=None):
    """(متأخر، [(تاريخ، عدد ملفات مستحقة)]) لمواعيد المراجعة."""
    st = st or load()
    t = now_local().date()
    overdue = 0
    by_day = {}
    for k, rec in (st.get("items") or {}).items():
        if not isinstance(rec, dict) or not rec.get("done"):
            continue
        nxt = str(rec.get("next") or "")[:10]
        if not nxt:
            continue
        if nxt < t.isoformat():
            overdue += 1
            continue
        by_day[nxt] = by_day.get(nxt, 0) + 1
    out = []
    for i in range(int(days)):
        d = (t + dt.timedelta(days=i)).isoformat()
        out.append((d, by_day.get(d, 0)))
    return overdue, out


def reviewweek_text(days=7, st=None):
    st = st or load()
    overdue, week = review_forecast(days, st)
    total = overdue + sum(n for _d, n in week)
    lines = ["🔁 <b>مراجعة %d أيام</b>" % int(days), ""]
    if not total:
        lines.append("مفيش مراجعات مستحقة الأيام الجاية ✅")
        lines.append("")
        lines.append("💡 المراجعات بتتحدد لوحدها لما تخلص ملف — بترجعلك بعد ٣ أيام.")
        return "\n".join(lines)
    if overdue:
        lines.append("⚠️ متأخر عليك: <b>%d</b> ملف — ابدأ بيهم." % overdue)
    peak = max(week, key=lambda kv: kv[1]) if week else ("", 0)
    for i, (d, n) in enumerate(week):
        if i == 0:
            label = "النهارده"
        elif i == 1:
            label = "بكرة"
        else:
            label = "يوم %d" % (i + 1)
        bar = ("█" * min(n, 12)) if n else "—"
        lines.append("%s (%s): <b>%d</b> %s" % (label, d[5:], n, bar))
    lines.append("")
    lines.append("الإجمالي: <b>%d</b> ملف في %d يوم." % (total, int(days)))
    if peak[1]:
        lines.append("أتقل يوم: <b>%s</b> — %d ملف." % (peak[0][5:], peak[1]))
    if peak[1] >= 10:
        lines.append("💡 قسّمهم على يومين — المراجعة مش لازم مرة واحدة.")
    else:
        lines.append("💡 المراجعة بتاخد دقايق — افتح /review وخلّص اللي مستحق.")
    return "\n".join(lines)


# ------------------------------------------------------------------ سلسلة التركيز
def focus_streak(min_minutes=10, lookback=90, st=None):
    """(السلسلة الحالية، أطول سلسلة) لأيام فيها تركيز >= الحد."""
    st = st or load()
    mins = st.get("minutes_by_day") or {}
    t = now_local().date()
    days = []
    for i in range(int(lookback)):
        d = (t - dt.timedelta(days=i)).isoformat()
        days.append(int(mins.get(d) or 0) >= int(min_minutes))
    current = 0
    for hit in days:
        if hit:
            current += 1
        else:
            break
    # لو النهارده لسه مفيش تركيز، السلسلة بتتحسب من امبارح
    if current == 0 and days and not days[0] and len(days) > 1 and days[1]:
        current = 0
        for hit in days[1:]:
            if hit:
                current += 1
            else:
                break
    best = cur = 0
    for hit in reversed(days):
        if hit:
            cur += 1
            best = max(best, cur)
        else:
            cur = 0
    return current, best


def focusstreak_text(st=None):
    st = st or load()
    cur, best = focus_streak(st=st)
    today_min = int((st.get("minutes_by_day") or {}).get(today()) or 0)
    lines = ["🔥 <b>سلسلة التركيز</b>", ""]
    if not cur and not best:
        lines.append("لسه مفيش أيام فيها تركيز — جلسة ١٠ دقايق تبدأ السلسلة.")
        lines.append("")
        lines.append("💡 /focus 25 — وابدأ.")
        return "\n".join(lines)
    lines.append("🔥 السلسلة الحالية: <b>%d</b> يوم" % cur)
    lines.append("🏆 أطول سلسلة: <b>%d</b> يوم" % best)
    lines.append("")
    if today_min >= 10:
        lines.append("✅ النهارده فيه <b>%d</b> دقيقة تركيز — السلسلة مأمّنة." % today_min)
    elif today_min:
        lines.append("⚠️ النهارده <b>%d</b> دقيقة بس — محتاج ١٠ على الأقل." % today_min)
    else:
        lines.append("⚠️ النهارده لسه مفيش تركيز — ١٠ دقايق تكفي تحافظ على السلسلة.")
    if cur and best and cur >= best:
        lines.append("👑 إنت في أفضل سلسلة ليك — كمّل!")
    elif best:
        lines.append("فاضل <b>%d</b> يوم تكسر رقمك." % (best - cur + 1))
    lines.append("")
    lines.append("<i>اليوم بيتحسب لو فيه ١٠ دقايق تركيز مسجلة على الأقل.</i>")
    return "\n".join(lines)


# ------------------------------------------------------------------ روتين قبل النوم
def night_plan(st=None):
    """روتين بسيط قبل النوم: مراجعة مستحقة + بطاقات + ملف واحد."""
    st = st or load()
    t = now_local().date().isoformat()
    due_items = []
    for sid, idx, item in all_items():
        rec = st["items"].get(key(sid, item.get("t"))) or {}
        nxt = str(rec.get("next") or "")[:10]
        if rec.get("done") and nxt and nxt <= t:
            due_items.append({"sid": sid, "idx": idx, "title": item.get("t") or "ملف"})
    cards = [k for k, v in (st.get("notes") or {}).items()
             if isinstance(v, str) and v.strip()]
    srs = st.get("notes_srs") or {}
    due_cards = [k for k in cards
                 if str((srs.get(k) or {}).get("due") or t)[:10] <= t]
    plan = plan_items(1, st)
    return {"due_items": due_items, "due_cards": due_cards, "next_file": plan[0] if plan else None,
            "total_cards": len(cards)}


def night_text(st=None):
    st = st or load()
    d = night_plan(st)
    lines = ["🌙 <b>قبل النوم — ٥ دقايق</b>", ""]
    steps = []
    if d["due_items"]:
        steps.append("1️⃣ راجع <b>%d</b> ملف مستحق (أولهم: %s)" % (
            len(d["due_items"]), _clip(d["due_items"][0]["title"], 34)))
    if d["due_cards"]:
        steps.append("%s افتح <b>%d</b> بطاقة من /flash" % (
            "2️⃣" if steps else "1️⃣", len(d["due_cards"])))
    elif d["total_cards"]:
        steps.append("%s مفيش بطاقات مستحقة النهارده ✅" % ("2️⃣" if steps else "1️⃣"))
    if d["next_file"]:
        n = len(steps) + 1
        steps.append("%s بكره ابدأ بـ <b>%s</b>" % ("%d️⃣" % n, _clip(d["next_file"][2], 34)))
    if not steps:
        lines.append("كل حاجة متظبطة النهارده ✅")
        lines.append("")
        lines.append("💡 لو حابب، سجّل طاقتك بـ /mood أو اكتب ملاحظة على ملف.")
        return "\n".join(lines)
    lines.extend(steps)
    lines.append("")
    if d["due_items"] or d["due_cards"]:
        lines.append("💡 ٥ دقايق بس — المراجعة قبل النوم بتثبّت أكتر.")
    else:
        lines.append("💡 مفيش حاجة مستحقة — نام مرتاح، وبكره ملف جديد.")
    streak = int(st.get("streak") or 0)
    if streak:
        lines.append("🔥 سلسلتك: <b>%d</b> يوم." % streak)
    return "\n".join(lines)


# ------------------------------------------------------------------ مذكرات أسبوعية
def week_label(day=None):
    day = day or now_local().date()
    iso = day.isocalendar()
    return "%04d-W%02d" % (iso[0], iso[1])


def set_reflection(text, st=None):
    st = st or load()
    body = (text or "").strip()
    if len(body) < 3:
        return False, "اكتب سطرين على الأقل: /reflect إيه أصعب حاجة الأسبوع ده؟"
    st.setdefault("journal", {})[week_label()] = body[:600]
    save(st)
    return True, "📓 سجلت تأملك للأسبوع ده."


def journal_rows(weeks=6, st=None):
    st = st or load()
    j = st.get("journal") or {}
    return [{"w": w, "text": j[w]} for w in sorted(j, reverse=True)[:int(weeks)]]


def reflect_text(st=None):
    st = st or load()
    rows = journal_rows(6, st)
    lines = ["📓 <b>مذكراتك الأسبوعية</b>", ""]
    cur = week_label()
    if cur in (st.get("journal") or {}):
        lines.append("✅ سجلت تأمل الأسبوع ده.")
    else:
        lines.append("✍️ لسه ما كتبتش تأمل الأسبوع ده.")
        lines.append("اكتب: <code>/reflect إيه اللي كان صعب؟ وإيه اللي اتعلمته؟</code>")
    if not rows:
        lines.append("")
        lines.append("💡 التأمل الأسبوعي بيخليك تلاحظ اللي بيتحسن وانت مش واخد بالك.")
        return "\n".join(lines)
    lines.append("")
    for r in rows:
        lines.append("<b>%s</b>" % r["w"])
        lines.append(_clip(r["text"], 220))
        lines.append("")
    if len(rows) >= 2:
        lines.append("💡 قارن تأملك الأسبوع ده باللي فات — هتلاقي حاجات اتغيرت.")
    return "\n".join(lines).strip()


# ------------------------------------------------------------------ لوحة التنبيهات
def settings_text(st=None):
    st = st or load()
    rem = st.get("remind") or {}
    ev_on = bool(rem.get("on", True))
    mo_on = bool(rem.get("morning_on", True))
    lines = ["⚙️ <b>تنبيهاتك</b>", ""]
    lines.append("%s تذكير المسا — <b>%s</b>" % (
        "🔔" if ev_on else "🔕", rem.get("time") or "20:00"))
    lines.append("%s تذكير الصبح — <b>%s</b>" % (
        "🌅" if mo_on else "🔕", rem.get("morning") or "08:00"))
    custom = [r for r in (st.get("reminders") or []) if r.get("at")]
    lines.append("")
    if custom:
        lines.append("⏰ تذكيراتك الخاصة: <b>%d</b>" % len(custom))
        for r in custom[:4]:
            lines.append("  • %s — %s" % (r.get("at"), _clip(str(r.get("t") or ""), 30)))
    else:
        lines.append("⏰ مفيش تذكيرات خاصة.")
    lines.append("")
    lines.append("<i>زوّد تذكير: /remind add 18:30 فقه · غيّر الوقت من الأزرار.</i>")
    return "\n".join(lines)


def settings_kb(st=None):
    st = st or load()
    rem = st.get("remind") or {}
    ev_on = bool(rem.get("on", True))
    mo_on = bool(rem.get("morning_on", True))
    return {"inline_keyboard": [
        [{"text": ("🔕 اقفل تذكير المسا" if ev_on else "🔔 شغّل تذكير المسا"),
          "callback_data": "p:sr:evening"}],
        [{"text": ("🔕 اقفل تذكير الصبح" if mo_on else "🔔 شغّل تذكير الصبح"),
          "callback_data": "p:sr:morning"}],
        [{"text": "⏰ تذكيراتي الخاصة", "callback_data": "p:reminders"},
         {"text": "🔙 رجوع", "callback_data": "home"}]]}


def toggle_remind_switch(which, st=None):
    st = st or load()
    rem = st.setdefault("remind", {})
    if which == "morning":
        rem["morning_on"] = not bool(rem.get("morning_on", True))
        save(st)
        return ("🌅 تذكير الصبح اتشغّل." if rem["morning_on"] else "🔕 تذكير الصبح اتقفل.")
    rem["on"] = not bool(rem.get("on", True))
    save(st)
    return ("🔔 تذكير المسا اتشغّل." if rem["on"] else "🔕 تذكير المسا اتقفل.")


# ------------------------------------------------------------------ تاريخ ملفات مادة
def item_history(sid, st=None):
    """كل ملفات مادة: اتعمل امتى، مراجعاته، آخر مراجعة، وفيه ملاحظة؟"""
    st = st or load()
    if not section(sid):
        return None
    rows = []
    items = (section_full(sid) or {}).get("items") or []
    for i, item in enumerate(items):
        title = item.get("t") or "ملف"
        rec = st["items"].get(key(sid, title)) or {}
        rows.append({
            "title": title, "idx": i,
            "done": str(rec.get("done") or "")[:10],
            "reviews": int(rec.get("reviews") or 0),
            "next": str(rec.get("next") or "")[:10],
            "note": bool(get_note(sid, title, st)),
        })
    return rows


def item_history_text(sid, st=None):
    st = st or load()
    rows = item_history(sid, st)
    sec = section(sid) or {}
    if rows is None:
        return "المادة «%s» مش موجودة — /board يشوف الأكواد." % sid
    lines = ["🗂 <b>ملفات %s</b>" % (sec.get("n") or sid), ""]
    if not rows:
        lines.append("المادة دي مافيهاش ملفات لسه.")
        return "\n".join(lines)
    done = [r for r in rows if r["done"]]
    for r in rows[:10]:
        if not r["done"]:
            lines.append("⚪ %s — لسه" % _clip(r["title"], 34))
            continue
        extra = []
        if r["reviews"]:
            extra.append("مراجعات %d" % r["reviews"])
        if r["next"]:
            extra.append("جاي %s" % r["next"][5:])
        if r["note"]:
            extra.append("📝")
        lines.append("✅ %s — %s%s" % (
            _clip(r["title"], 34), r["done"][5:],
            (" · " + " · ".join(extra)) if extra else ""))
    if len(rows) > 10:
        lines.append("<i>و%d ملف كمان.</i>" % (len(rows) - 10))
    lines.append("")
    lines.append("خلصت <b>%d</b> من <b>%d</b>." % (len(done), len(rows)))
    reviewed = sum(1 for r in done if r["reviews"])
    if done:
        lines.append("فيهم مراجعة: <b>%d</b> من <b>%d</b>." % (reviewed, len(done)))
    return "\n".join(lines)


# ------------------------------------------------------------------ راحة بعد الجلسة
def break_tip(minutes=0, st=None):
    """نصيحة راحة على قد طول الجلسة والوقت من اليوم."""
    st = st or load()
    hour = now_local().hour
    if minutes >= 90:
        head = "جلسة طويلة (%d دقيقة) — خد راحة ١٠-١٥ دقيقة." % int(minutes)
        body = "قوم امشي شوية أو اشرب مية، وارجع بذهن صاحي."
    elif minutes >= 45:
        head = "جلسة كويسة (%d دقيقة) — خد راحة ٥ دقايق." % int(minutes)
        body = "ابعد عن الشاشة شوية، وارجع للملف اللي بعده."
    elif minutes >= 20:
        head = "خلصت %d دقيقة — راحة قصيرة دقيقتين تكفي." % int(minutes)
        body = "متفتحش حاجة تاخد وقت — بس اسند ظهرك وارجع."
    else:
        head = "جلسة قصيرة (%d دقيقة) — تقدر تكمل على طول." % int(minutes)
        body = "لو حاسس بتعب، خد دقيقة وبعدين كمّل."
    if hour >= 23 or hour < 5:
        body += " الوقت متأخر — النوم أهم من مذاكرة متعبة."
    return head + "\n" + body


def break_text(st=None):
    st = load() if st is None else st
    lines = ["☕ <b>الراحة</b>", ""]
    log = [r for r in (st.get("sessions_log") or []) if isinstance(r, dict)]
    last_min = int(log[-1].get("min") or 0) if log else 0
    if last_min:
        lines.append("آخر جلسة ليك: <b>%d</b> دقيقة." % last_min)
        lines.append("")
        lines.append(break_tip(last_min, st))
    else:
        lines.append("لسه مفيش جلسات مسجلة.")
        lines.append("")
        lines.append("💡 جلسة ٢٥ دقيقة وبعدها راحة ٥ دقايق — أحسن من ساعة ورا بعض.")
    today_min = int((st.get("minutes_by_day") or {}).get(today()) or 0)
    if today_min >= 120:
        lines.append("")
        lines.append("⚠️ النهارده <b>%d</b> دقيقة تركيز — جسمك محتاج راحة أطول." % today_min)
    return "\n".join(lines)


# ------------------------------------------------------------------ ساعاتك على اليوم
BUCKETS = [("🌅 الصبح", 5, 12), ("☀️ الضهر", 12, 16), ("🌇 العصر", 16, 20),
           ("🌙 بالليل", 20, 24), ("🌃 بعد نص الليل", 0, 5)]


def hours_plan(st=None):
    """توزيع دقايق التركيز على فترات اليوم من سجل الجلسات."""
    st = load() if st is None else st
    out = {label: 0 for label, _a, _b in BUCKETS}
    counted = 0
    for r in (st.get("sessions_log") or []):
        if not isinstance(r, dict):
            continue
        ts = str(r.get("ts") or "")
        if len(ts) < 13:
            continue
        try:
            hour = int(ts[11:13])
        except ValueError:
            continue
        mins = int(r.get("min") or 0)
        if mins <= 0:
            continue
        counted += mins
        for label, a, b in BUCKETS:
            if a <= hour < b:
                out[label] += mins
                break
    return out, counted


def hoursplan_text(st=None):
    st = load() if st is None else st
    dist, total = hours_plan(st)
    lines = ["🕐 <b>ساعاتك على اليوم</b>", ""]
    if not total:
        lines.append("لسه مفيش جلسات مسجلة — /focus 25 وابدأ.")
        return "\n".join(lines)
    top = max(dist, key=lambda k: dist[k])
    for label, _a, _b in BUCKETS:
        mins = dist[label]
        if not mins:
            lines.append("%s — —" % label)
            continue
        pct = int(round(100.0 * mins / total))
        filled = int(round(10.0 * mins / max(dist.values() or [1])))
        lines.append("%s — <b>%d</b> دقيقة (%d%%) %s" % (
            label, mins, pct, "█" * max(1, filled)))
    lines.append("")
    lines.append("أكتر وقت بتركز فيه: <b>%s</b> (%d%%)" % (
        top, int(round(100.0 * dist[top] / total))))
    if dist[top] >= total * 0.6:
        lines.append("💡 معظم شغلك في فترة واحدة — جرّب توزّع شوية على فترة تانية.")
    else:
        lines.append("👌 توزيعك متوازن على اليوم.")
    late = dist["🌙 بالليل"] + dist["🌃 بعد نص الليل"]
    if late and late >= total * 0.5:
        lines.append("⚠️ نص تركيزك بالليل — النوم المنتظم بيفرق في الحفظ.")
    return "\n".join(lines)


# ------------------------------------------------------------------ استرجاع نشط
def recall_pick(st=None):
    """ملف مخلص من غير ملاحظة (الأقدم إنجازًا) أو أقدم ملاحظة مراجعة."""
    st = st or load()
    best = None
    for sid, idx, item in all_items():
        rec = st["items"].get(key(sid, item.get("t"))) or {}
        if not rec.get("done"):
            continue
        if get_note(sid, item.get("t"), st):
            continue
        day = str(rec.get("done"))[:10]
        if best is None or day < best[2]:
            best = (sid, idx, day, item.get("t") or "ملف")
    if best:
        return best
    # كل الملفات عليها ملاحظات → أقدم مراجعة
    reviewed = st.get("notes_reviewed") or {}
    cand = None
    for sid, idx, item in all_items():
        k = key(sid, item.get("t"))
        rec = st["items"].get(k) or {}
        if not rec.get("done"):
            continue
        last = str(reviewed.get(k) or "0000-00-00")[:10]
        if cand is None or last < cand[2]:
            cand = (sid, idx, last, item.get("t") or "ملف")
    return cand


def recall_text(st=None):
    st = load() if st is None else st
    pick = recall_pick(st)
    if not pick:
        return ("🧠 <b>استرجاع نشط</b>\n\nمفيش ملفات مخلصة تتمرن عليها لسه.\n"
                "ابدأ بملف من /plan.")
    sid, idx, _day, title = pick
    sec = section(sid) or {}
    lines = ["🧠 <b>استرجاع نشط</b>", "",
             "من غير ما تفتح الملف: <b>%s</b> (%s)" % (_clip(title, 44), sec.get("n") or sid),
             "",
             "اكتب في سطر أو اتنين أهم حاجة فاكرهـا. الكتابة من الذاكرة بتثبّت أكتر من القراءة.",
             ""]
    ask = ask_note(sid, idx)
    if ask:
        lines.append("<i>ملاحظتك هتتحفظ على الملف، وهتتحول لبطاقة مراجعة في /flash.</i>")
    return "\n".join(lines)


# ------------------------------------------------------------------ كفاءة وقتك لكل مادة
def efficiency_rows(days=30, st=None):
    """دقايق التركيز مقابل الملفات المنجزة لكل مادة."""
    st = load() if st is None else st
    by_sub = minutes_by_subject(st, days)
    since = (now_local().date() - dt.timedelta(days=int(days) - 1)).isoformat()
    done_by = {}
    for sid, _idx, item in all_items():
        rec = st["items"].get(key(sid, item.get("t"))) or {}
        d = str(rec.get("done") or "")[:10]
        if d and d >= since:
            done_by[sid] = done_by.get(sid, 0) + 1
    rows = []
    for sid in set(list(by_sub) + list(done_by)):
        mins = int(by_sub.get(sid, 0))
        files = int(done_by.get(sid, 0))
        per = (mins / float(files)) if files else None
        rows.append({"sid": sid, "n": (section(sid) or {}).get("n") or sid,
                     "min": mins, "files": files, "per": per})
    rows.sort(key=lambda r: (-(r["per"] or 0), -r["min"]))
    return rows


def efficiency_text(days=30, st=None):
    st = load() if st is None else st
    rows = efficiency_rows(days, st)
    lines = ["⚖️ <b>كفاءة وقتك لكل مادة</b> — آخر %d يوم" % int(days), ""]
    if not rows:
        lines.append("لسه مفيش بيانات — سجّل جلسات تركيز مربوطة بمادة (<code>/focus fiqh 25</code>).")
        return "\n".join(lines)
    priced = [r for r in rows if r["per"] is not None]
    if not priced:
        lines.append("فيه تركيز مسجل بس مفيش ملفات خلصت في الفترة دي.")
        for r in rows[:4]:
            lines.append("• %s — %d دقيقة، ولا ملف" % (r["n"], r["min"]))
        lines.append("")
        lines.append("💡 خلّص ملف واحد في المادة اللي بتاخد وقتك أكتر.")
        return "\n".join(lines)
    if not any(r["min"] for r in priced):
        lines.append("في ملفات خلصتها بس مفيش تركيز مسجل في الفترة دي.")
        lines.append("سجّل جلسة مربوطة بمادة: <code>/focus fiqh 25</code>.")
        return "\n".join(lines)
    for r in priced[:6]:
        lines.append("• <b>%s</b> — %d دقيقة على %d ملف = <b>%d</b> دقيقة/ملف" % (
            r["n"], r["min"], r["files"], int(round(r["per"]))))
    idle = [r for r in rows if not r["files"]]
    if idle:
        lines.append("")
        lines.append("⏳ وقت من غير إنجاز: %s" % "، ".join(
            "%s (%d دقيقة)" % (r["n"], r["min"]) for r in idle[:3]))
    lines.append("")
    worst = priced[0]
    best = min(priced, key=lambda r: r["per"])
    lines.append("أغلى مادة: <b>%s</b> (%d دقيقة لكل ملف)." % (worst["n"], int(round(worst["per"]))))
    if best["sid"] != worst["sid"]:
        lines.append("أسرع مادة: <b>%s</b> (%d دقيقة لكل ملف)." % (best["n"], int(round(best["per"]))))
    if worst["per"] and best["per"] and worst["per"] > best["per"] * 2:
        lines.append("💡 الفرق كبير — يمكن المادة الصعبة محتاجة تقسيم لملفات أصغر.")
    return "\n".join(lines)


# ------------------------------------------------------------------ دليل الأوامر
HELP_GROUPS = [
    ("📅 المذاكرة اليومية", [
        ("/plan", "خطة النهارده"), ("/plantime", "خطة النهارده بالوقت"),
        ("/weekplan", "خطة الأسبوع"), ("/reviewweek", "مراجعات الأسبوع الجاي"),
        ("/planreal", "خطتي واقعية؟"),
        ("/turnover", "الملف بياخد كام يوم لحد ما يخلص"),
        ("/planpace", "خطتك محتاجة كام ملف في اليوم"),
        ("/risksubjects", "أنهي مادة تستحق وقتك الأول"),
        ("/gradesvsresults", "درجاتك اليومية مقابل امتحاناتك"),
        ("/gpadrag", "أنهي مادة بتنزّل معدلك"),
        ("/topicsstale", "مواضيع محتاجة تحديث ثقتك فيها"),
        ("/topicsmix", "خريطة مواضيعك لكل مادة"),
        ("/brief", "بريف سريع للنهارده"),
        ("/needscore", "الدرجة اللي محتاجها عشان توصل هدفك"),
        ("/teacherfollow", "أسئلتك وكلام المدرس قبل الحصة الجاية"),
        ("/sleepgrades", "نومك قبل يوم الدرجات بيأثر ولا لأ"),
        ("/targetpace", "هدفك محتاج كام نقطة في الأسبوع"),
        ("/srsplan", "بطاقاتك المستحقة قبل كل امتحان"),
        ("/planburndown", "خطتك كفاية قبل الامتحان ولا محتاجة تسريع"),
        ("/slipday", "أكتر يوم أسبوع بتأجل فيه"),
        ("/examafter", "رحّل اللي فاضل بعد ما الامتحان يعدي"),
        ("/weekclose", "اقفل أسبوعك وظبط هدف الأسبوع الجاي"),
        ("/targetreview", "أهدافك مظبوطة على متوسطك ولا محتاجة تعديل"),
        ("/examagenda", "٣ خطوات مرتبة لمادة قبل امتحانها"),
        ("/srsleech", "البطاقات اللي بتنساها كل مرة"),
        ("/whatsnew", "آخر الميزات اللي اتضافت"),
        ("/examstress", "أسابيع الامتحانات مقابل العادي"),
        ("/exampredict", "المتوقع في امتحانك من تاريخك"),
        ("/planboost", "رصّ كل المتأخرات على الأيام الجاية"),
        ("/sleepdebtplan", "نومك لحد الامتحان: كام ساعة كل ليلة"),
        ("/mbcards", "حوّل غلطاتك لبطاقات مراجعة"),
        ("/examkitday", "تذكير ليلة الامتحان تجهّز الشنطة"),
        ("/mbage", "غلطات مفتوحة من زمان"),
        ("/notesexam", "ملاحظات مواد امتحاناتها قريبة"),
        ("/exammorning", "صباح الامتحان: الميعاد والشنطة والمراجعة"),
        ("/examfeel", "إحساسك بعد الامتحان مقابل نتيجتك"),
        ("/doubtclean", "نضّف الأسئلة القديمة اللي ما اتسألتش"),
        ("/targetkeep", "كام أسبوع ورا بعض فوق هدفك"),
        ("/examhelp", "مسار الامتحان خطوة بخطوة"),
        ("/doubtweek", "أسئلتك أسبوع بأسبوع"),
        ("/planstreak", "أيام ورا بعض خلّصت فيها ملف"),
        ("/weekwins", "حصيلة أسبوعك: ملفات ودقايق ودرجات"),
        ("/examclock", "خطة يوم الامتحان بالساعة"),
        ("/subjectlog", "سجل كل مادة: نتايجك وإحساسك"),
        ("/confgap", "ثقتك مقابل درجاتك — فين الفرق"),
        ("/subjectlogcsv", "سجل المواد كملف CSV"),
        ("/gradeflow", "إيقاع درجاتك أسبوع بأسبوع"),
        ("/targetmove", "هل بتقرب من هدفك ولا بتبعد"),
        ("/focusgrade", "تركيزك مقابل درجاتك أسبوع بأسبوع"),
        ("/gradesplit", "توزيع درجاتك على المواد"),
        ("/kitadd", "ضيف حاجة في شنطة الامتحان"),
        ("/kitdel", "امسح حاجة من الشنطة برقمها"),
        ("/notesgap", "مواد فيها أخطاء ومفيش عليها ملاحظات"),
        ("/planorphan", "ملفات في خطتك مش في المنهج"),
        ("/examkitgap", "ناقص إيه في الشنطة قبل كل امتحان"),
        ("/gradestreak", "سلسلة أسابيع بتسجل فيها درجات"),
        ("/feelavg", "إحساسك بالامتحان مقابل نتيجتك"),
        ("/sessiongap", "إيقاع جلساتك خلال اليوم"),
        ("/mbrate", "نسبة إصلاح غلطاتك"),
        ("/gradeday", "إمتى درجاتك بتوصل فعلاً"),
        ("/doubtspeed", "أسئلتك بتتقفل في كام يوم"),
        ("/doubtby", "أسئلتك موزعة على المواد"),
        ("/sessionstart", "بتذاكر أول حاجة إمتى"),
        ("/sleepgap", "أيام من غير ساعات نوم مسجلة"),
        ("/focusbyday", "تركيزك حسب أيام الأسبوع"),
        ("/kitreset", "رجّع الشنطة للعناصر الافتراضية"),
        ("/doubtscsv", "أسئلتك كلها في ملف"),
        ("/sleepcsv", "سجل نومك في ملف"),
        ("/targetscsv", "أهدافك وتقدمك في ملف"),
        ("/kitall", "علّم الشنطة كلها جاهزة"),
        ("/planfinish", "خلّص كل ملفات خطة النهاردة"),
        ("/topicpace", "سرعة تغطيتك للمنهج"),
        ("/todaydone", "حصيلة النهاردة بالأرقام"),
        ("/sleepsplit", "نوم المدرسة مقابل الويكند"),
        ("/mbfresh", "أخطاء بنك الغلطات الجديدة"),
        ("/topicscsv", "خريطة مواضيعك في ملف"),
        ("/focuscsv", "جلسات تركيزك في ملف"),
        ("/cmdfind", "دوّر على أمر بالكلمة"),
        ("/kitcsv", "شنطة الامتحان في ملف"),
        ("/journalcsv", "تأملاتك الأسبوعية في ملف"),
        ("/feelscsv", "إحساسك ونتايجك في ملف"),
        ("/gradepace", "إيقاع درجاتك قبل الامتحانات"),
        ("/mbweek", "أخطاؤك الجديدة أسبوع بأسبوع"),
        ("/sleepmood", "نومك وطاقتك مع بعض"),
        ("/resulttrend", "اتجاه نتايج امتحاناتك"),
        ("/distractwin", "مشتتاتك أسبوع بأسبوع"),
        ("/planload", "خطة النهارده محتاجة كام دقيقة"),
        ("/startnow", "ابدأ إيه دلوقتي بالظبط"),
        ("/variety", "بتنوّع موادك ولا مادة واحدة"),
        ("/moodday", "طاقتك حسب يوم الأسبوع"),
        ("/sleepday", "نومك حسب يوم الأسبوع"),
        ("/mbstreak", "سلسلة أيام بتقفل فيها غلطات"),
        ("/delgrade", "امسح درجة اتسجلت غلط"),
        ("/mbdel", "امسح غلطة من بنك الغلطات"),
        ("/movefile", "انقل ملف لمادة تانية"),
        ("/renamefile", "غيّر اسم ملف"),
        ("/planmove", "حدد يوم ملف في الخطة أو شيله"),
        ("/gradeset", "صحح درجة مسجلة"),
        ("/resultdel", "امسح نتيجة امتحان غلط"),
        ("/planspread", "وزّع ملفات مادة على الأيام الجاية"),
        ("/planon", "خطة يوم معيّن"),
        ("/resultfix", "صحح نتيجة امتحان مسجلة"),
        ("/notedel", "امسح ملاحظة ملف"),
        ("/examdel", "امسح تاريخ امتحان"),
        ("/targetclear", "امسح هدف مادة"),
        ("/hardmark", "علّم/شيل علامة الصعب بالأمر"),
        ("/gradesimport", "سجّل كذا درجة مرة واحدة"),
        ("/addmany", "ضيف كذا ملف مرة واحدة"),
        ("/mbimport", "سجّل كذا غلطة مرة واحدة"),
        ("/targetsimport", "حدد أهداف كذا مادة مرة واحدة"),
        ("/resultimport", "سجّل كذا نتيجة امتحان مرة واحدة"),
        ("/mbwhy", "حط سبب على كذا غلطة مرة واحدة"),
        ("/gradesclear", "صفّر درجات مادة (بتأكيد)"),
        ("/sessiondel", "امسح جلسة تركيز غلط"),
        ("/mbfixall", "اقفل كل غلطات مادة (بتأكيد)"),
        ("/examsimport", "حدد تواريخ كذا امتحان مرة واحدة"),
        ("/health", "فحص سريع لكل حاجة متسجلة"),
        ("/statefix", "نضّف المفاتيح القديمة"),
        ("/remindersimport", "ضيف كذا تذكير مرة واحدة"),
        ("/planclear", "فرّغ أيام الخطة (بتأكيد)"),
        ("/backupcheck", "آخر نسخة احتياطية إمتى"),
        ("/pause", "وقف التذكيرات كام يوم"),
        ("/planauto", "وزّع كل ملفاتك على الأيام تلقائي"),
        ("/hardauto", "علّم الملفات اللي بتغلط فيها صعب"),
        ("/logminutes", "سجّل دقايق مذاكرة يدوي"),
        ("/mbfrommiss", "حوّل غلطة من السجل لبنك الغلطات"),
        ("/focusnext", "ابدأ جلسة على الملف الجاي"),
        ("/examminutes", "دقايق محتاجة في اليوم لكل امتحان"),
        ("/weekkickoff", "بداية الأسبوع: حصيلة وخطة"),
        ("/minutesby", "دقايقك لكل مادة"),
        ("/learned", "خلاصة من آخر جلسة على الملف"),
        ("/filecard", "كارت ملف: حالته وملاحظاته وأخطاؤه"),
        ("/plancheck", "خطتي والامتحانات"),
        ("/planfix", "رتّب خطتي المتأخرة"),
        ("/night", "روتين قبل النوم"), ("/break", "نصيحة راحة"),
        ("/chart", "دقايق تركيزك آخر ٧ أيام"), ("/undo", "تراجع عن آخر أمر بوّظ بيانات"),
        ("/confidence", "ثقتك في موادك (مثال: /confidence fiqh 4)"),
        ("/warmup", "تسخين 5 دقايق من أصعب ملفاتك"),
        ("/conftrend", "اتجاه ثقتك أسبوع بأسبوع"),
        ("/confexam", "ثقتك في مواد امتحاناتك الجاية"),
        ("/confgoal", "هدف أسبوعي لتحسين ثقتك"),
        ("/confwork", "ثقتك مقابل الوقت اللي بتحطه"),
        ("/confplan", "خطة مذاكرة على ثقتك وامتحاناتك"),
        ("/confclear", "امسح تقييمات ثقتك (/confclear yes)"),
        ("/confquick", "تقييم ثقتك بأزرار سريعة"),
        ("/confmiss", "مواد ثقتك ضعيفة وفيها غلطات"),
        ("/confweek", "حصيلة ثقتك آخر ٧ أيام"),
        ("/errors", "آخر أخطاء البوت من اللوج"),
        ("/ops", "حالة التشغيل والبصمة واللوج"),
        ("/examkit", "شنطة الامتحان (add / done / reset)"),
        ("/kitcheck", "فحص سريع: ناقص إيه في شنطتك"),
        ("/examtime", "وقت امتحان مادة (/examtime fiqh 09:00)"),
        ("/examplace", "مكان امتحان مادة (/examplace fiqh قاعة 3)"),
        ("/findall", "بحث في كل حاجة (ملفات وملاحظات وأخطاء)"),
        ("/confnote", "سبب ضعف ثقتك في مادة"),
    ]),
    ("📚 الملفات والمواد", [
        ("/board", "المواد"), ("/itemhistory", "تاريخ ملفات مادة"),
        ("/missingnotes", "ملفات من غير ملاحظات"),
        ("/notecover", "تغطية الملاحظات"), ("/neglected", "المواد المهملة"),
        ("/saved", "الملفات المحفوظة"), ("/archive", "اللي خلصته"),
    ]),
    ("🧮 الدرجات والامتحانات", [
        ("/grade", "تسجيل درجة"), ("/grades", "درجاتي"), ("/gradetypes", "حسب نوع الامتحان"),
        ("/gradehistory", "تاريخ درجات مادة"), ("/gpa", "المعدل"),
        ("/graderecent", "آخر درجاتك"),
        ("/gradeweek", "درجاتك الأسبوع ده"),
        ("/subjectrank", "ترتيب موادك"),
        ("/weaknotes", "موادك الضعيفة وملاحظاتها"),
        ("/gradetrend", "اتجاه درجاتك"),
        ("/gradestale", "مواد من غير درجات جديدة"),
        ("/exam", "تسجيل امتحان"), ("/exams", "امتحاناتي"), ("/examready", "جاهزيتي"),
        ("/examcheck", "امتحانات عدّت"), ("/examresult", "نتيجة امتحان"),
        ("/results", "كل نتايج امتحاناتك"),
        ("/resulttarget", "نتايجك مقابل أهدافك"),
        ("/sprint", "مراجعة قبل الامتحان"), ("/whatif", "لو جبت كذا"),
        ("/gradedrop", "المواد اللي نزلت"),
        ("/examorder", "ترتيب مذاكرة أقرب امتحان"),
    ]),
    ("🎯 الأهداف", [
        ("/goals", "كل أهدافك"), ("/dgoal", "هدف اليوم"), ("/fgoal", "هدف التركيز اليومي"),
        ("/wgoal", "هدف تركيز الأسبوع"), ("/wfiles", "هدف ملفات الأسبوع"),
        ("/focusplan", "خطة تركيز الأسبوع"), ("/planhit", "تنفيذ هدف اليوم"),
        ("/target", "هدف درجة مادة"),
        ("/targetalert", "أهدافي واقعيًا"),
        ("/targettime", "هدفي والوقت الباقي"),
    ]),
    ("⏱ التركيز", [
        ("/focus", "ابدأ جلسة"), ("/focuslog", "جلساتي"), ("/hoursplan", "ساعاتي على اليوم"),
        ("/besttime", "أحسن وقت"), ("/focusstreak", "سلسلة التركيز"),
        ("/sessionstats", "إحصائيات جلساتي"),
        ("/focusgap", "آخر جلسة تركيز"),
        ("/sessionsdaily", "تركيزك يوم بيوم"),
        ("/focustrend", "تركيزك أسبوع بأسبوع"),
        ("/momentum", "زخمك آخر ٣ أيام"), ("/moodwork", "طاقتك مقابل شغلك"),
        ("/fragments", "جلساتك القصيرة"), ("/dayparts", "أجزاء يومك"),
        ("/dupes", "تكرارات في بياناتك"), ("/subjecttime", "وقت كل مادة"),
        ("/filecost", "تكلفة الملف بالدقايق"), ("/gradespread", "تفاوت درجاتي"),
        ("/focuslast", "كرر آخر جلسة"), ("/planage", "ملفات قاعدة في خطتك"),
        ("/focusrate", "جلساتك بتحول لملفات؟"), ("/gradescover", "تغطية درجاتك"),
        ("/examclash", "امتحانات متزاحمة"), ("/gradehit", "كم مرة وصلت لهدفك"),
        ("/noteadd", "ضيف على ملاحظة ملف"), ("/gradenote", "ملاحظة على درجة"),
        ("/sessionmix", "وقتك مقابل حجم موادك"), ("/neverreviewed", "خلصت وماراجعتهاش"),
        ("/exammissing", "مواد من غير موعد امتحان"), ("/sessionavg", "طول جلساتك لكل مادة"),
        ("/finishtime", "إمتى هتخلص كل مادة"), ("/noteempty", "ملفات من غير ملاحظة"),
        ("/exampriority", "أولوية امتحاناتك"), ("/remindon", "تذكير ليوم معيّن"),
        ("/weekcheck", "شيك ليست الأسبوع"), ("/sleepcost", "تكلفة السهر"),
        ("/delfile", "امسح ملف ضفته"), ("/subjectclean", "نضّف ملفات مادة"),
        ("/notecopy", "انسخ ملاحظة بين ملفين"), ("/noteshort", "ملاحظات قصيرة"),
        ("/examdone", "سجّل نتيجة امتحان وامسح تاريخه"), ("/planfree", "الأيام الفاضية في خطتك"),
        ("/planmark", "خلّصت ملف من خطة النهارده"), ("/sessionnote", "ملاحظة على آخر جلسة"),
        ("/planundo", "ارجّع خطتك قبل آخر تغيير"), ("/sessionnotes", "ملاحظات جلساتك"),
        ("/gradebook", "دفتر درجات مادة"),
        ("/planhistory", "آخر تغييرات خطتك"), ("/notesby", "ملاحظاتك مادة بمادة"),
        ("/mbcauses", "غلطاتك حسب السبب"), ("/plancopy", "انسخ خطة يوم ليوم تاني"),
        ("/planclearday", "فرّغ يوم من خطتك"), ("/planfill", "حط الملفات اللي مش في الخطة"),
        ("/sessionnoteedit", "عدّل ملاحظة آخر جلسة"), ("/planshift", "زحزح خطتك أيام"),
        ("/mbclosed", "غلطاتك اللي قفلتها"), ("/targetsmissing", "مواد من غير هدف"),
        ("/examsconflict", "امتحانات في نفس اليوم"),
        ("/gradesmissing", "مواد من غير درجات"),
        ("/sessionscsv", "جلساتك كملف CSV"), ("/mbby", "غلطاتك مادة بمادة"),
        ("/planby", "خطتك مادة بمادة"),
        ("/plancsv", "خطتك كملف CSV"), ("/examscsv", "امتحاناتك كملف CSV"),
        ("/gradepred", "توقع درجتك الجاية"),
        ("/sessionbreak", "الراحة بين جلساتك"),
        ("/notesfile", "ملاحظات مادة كملف"),
        ("/subjectnotes", "كل ملاحظات مادة في رسالة"),
        ("/examsweek", "امتحانات الأسبوع الجاي وحالتها"),
        ("/cancel", "إلغاء ملاحظة مستنية"),
        ("/book", "كتبك بصفحاتها (add / رقم وصفحة)"),
        ("/books", "كل كتبك وتقدمك فيها"),
        ("/bookdel", "امسح كتاب من القائمة"),
        ("/journaltrend", "تأملاتك وحصيلتك أسبوع بأسبوع"),
        ("/class", "حصص النهارده (و add تضيف حصة)"),
        ("/classes", "جدول حصصك كامل"),
        ("/classdel", "امسح حصة من الجدول"),
        ("/doubt", "سجّل سؤال للمدرس (و /doubts تشوفهم)"),
        ("/doubts", "أسئلتك المفتوحة للمدرس"),
        ("/doubtdone", "قفل سؤال سألته"),
        ("/classprep", "تحضير حصص بكرة (و /classprep today)"),
        ("/bookplan", "كام صفحة في اليوم تخلص الكتاب (مثال: /bookplan 1 2027-01-15)"),
        ("/doubtsprep", "أسئلتك مرتّبة بأقرب حصة"),
        ("/classgap", "مواد في جدولك ومش بتذاكرها"),
        ("/classload", "أيامك المزحومة مقابل مذاكرتك"),
        ("/doubtfind", "دوّر في أسئلتك (مثال: /doubtfind كسر)"),
        ("/classfree", "أيام مفيش فيها حصص وبتذاكر فيها ولا لأ"),
        ("/classnext", "حصتك الجاية وإيه اللي محتاجه"),
        ("/doubtsheet", "ورقة أسئلتك للمدرس كملف"),
        ("/classsheet", "ورقة جدول حصصك كملف"),
        ("/booksheet", "ورقة كتبك الفاضلة كملف"),
        ("/plansheet", "ورقة خطتك النهارده كملف"),
        ("/tnote", "سجّل اللي المدرس قاله (مثال: /tnote fiqh ركز على السهو)"),
        ("/tnotes", "ملاحظات المدرس لكل مادة"),
        ("/tnotedel", "امسح ملاحظة مدرس (مثال: /tnotedel 1)"),
        ("/tnotefind", "دوّر في كلام المدرس (مثال: /tnotefind سهو)"),
        ("/tnotesheet", "ورقة كلام المدرس كملف"),
        ("/doubtstats", "حصيلة أسئلتك للمدرس"),
        ("/bookspeed", "سرعة قراءتك لكل كتاب"),
        ("/bookgap", "كتب وقفت فيها من كام يوم"),
        ("/bookgoal", "هدف الصفحات اليومي (مثال: /bookgoal 10)"),
        ("/bookstreak", "سلسلة أيام القراءة"),
        ("/dayend", "حصيلة النهارده في رسالة"),
        ("/planprep", "تحضير خطة النهارده: إيه اللي على كل ملف"),
        ("/mbfixed", "غلطات صلحتها آخر أسبوع"),
        ("/tnoteweek", "كلام المدرس آخر أسبوع"),
        ("/mbsheet", "ورقة غلطاتك المفتوحة كملف"),
        ("/exampack", "ملف تحضير امتحان مادة (مثال: /exampack fiqh)"),
        ("/doubtsdone", "اقفل كذا سؤال مرة واحدة (مثال: /doubtsdone 1,3)"),
        ("/bookhistory", "تاريخ صفحات كتاب (مثال: /bookhistory 1)"),
        ("/mbrepeat", "غلطات بتتكرر بنفس المعنى"),
        ("/classswap", "انقل حصة ليوم تاني (مثال: /classswap 1 الثلاثاء 3)"),
        ("/doubtstale", "أسئلة مستنية من زمان (مثال: /doubtstale 14)"),
        ("/focustats", "تركيزي لكل مادة"), ("/efficiency", "كفاءة وقتي"),
    ]),
    ("📝 الملاحظات والمراجعة", [
        ("/notes", "ملاحظاتي"), ("/nfind", "بحث في الملاحظات"),
        ("/notestop", "أنهي ملاحظات بتشتغل معاك"), ("/notesreview", "راجع ملاحظاتي"), ("/notesstale", "ملاحظات محتاجة مراجعة"),
        ("/examnotes", "ملاحظات قبل الامتحان"),
        ("/notesweek", "مراجعة ملاحظاتي الأسبوع ده"),
        ("/flash", "بطاقات المراجعة"), ("/recall", "استرجاع نشط"),
        ("/hard", "الملفات الصعبة"),
        ("/hardweek", "الصعب اللي خلصته الأسبوع ده"),
        ("/stalehard", "الصعب اللي سيبته من زمان"),
        ("/hardgoal", "هدف الصعب الأسبوعي"),
        ("/hardmix", "الصعب لكل مادة: خلصت كام وفاضل كام"),
        ("/topics", "ثقتك في كل موضوع"),
        ("/mb", "بنك غلطاتك واصلاحها"),
        ("/mbwin", "غلطاتك زادت ولا اتصححت"), ("/mbnote", "اكتب ملاحظة على غلطة"),
        ("/hardnotes", "صعب من غير ملاحظة"),
        ("/misshard", "صعب وغلطت فيه"),
    ]),
    ("📊 أرقامك", [
        ("/summary", "ملف إنجازي"), ("/records", "أفضل أرقامك"), ("/stats", "إحصائياتي"),
        ("/weekstats", "آخر ٧ أيام"), ("/month", "تقرير الشهر"), ("/delta", "تقدمي الأسبوع"),
        ("/consistency", "انتظامي"), ("/heat", "خريطتي"), ("/projection", "توقع مجموعي"),
        ("/energy", "طاقتي وإنتاجي"),
        ("/sleep", "نومك وتأثيره على تركيزك"),
        ("/sleepgoal", "هدف ساعات نومك"),
        ("/sleeptrend", "نومك أسبوع بأسبوع"),
        ("/sleepexam", "نومك قبل الامتحانات ونتايجها"),
        ("/moodplan", "خطة النهارده على حسب طاقتك"),
        ("/sleepdebt", "دين النوم اللي عليك"),
        ("/reviewload", "حمل المراجعة الأسبوع ده"),
        ("/reviewstreak", "سلسلة أيام مراجعة الملاحظات"),
        ("/distracttime", "إمتى بتتشتت أكتر"),
        ("/examtopics", "تشيك ليست أقرب امتحان"),
        ("/examload", "حمل كل امتحان بالأرقام"),
        ("/topicplan", "خطة من مواضيعك الضعيفة"),
        ("/recap", "ملخص آخر أسبوع"),
        ("/speed", "سرعتي"), ("/adherence", "التزامي"),
    ]),
    ("🧠 التركيز والصحة", [
        ("/distract", "سجّل مشتت"), ("/distractstats", "أكتر حاجة بتقطعك"),
        ("/miss", "سجّل سبب غلطة"), ("/missstats", "أسباب أخطائك"),
        ("/missreasonweek", "نوع الغلطة أسبوع بأسبوع"),
        ("/missplan", "خطة من أخطائك"),
        ("/missfile", "أخطاء كل ملف"),
        ("/missnotes", "غلطات من غير ملاحظة"),
        ("/reviewmiss", "رجّع ملفات غلطت فيها للمراجعة"),
        ("/reviewall", "طابور المراجعة كله"),
        ("/missweek", "أسباب أخطائك أسبوع بأسبوع"),
        ("/missage", "عمر أخطائك"),
        ("/missdays", "غلطاتك يوم بيوم"),
        ("/mood", "طاقتي"),
        ("/moodtrend", "اتجاه طاقتي"),
        ("/moodwhy", "سبب طاقتي"),
    ]),
    ("⚙️ إعدادات", [
        ("/settings", "التنبيهات"), ("/remind", "تذكيرات مخصصة"),
        ("/reflect", "تأملي الأسبوعي"),
        ("/export", "تصدير"), ("/backup", "نسخة احتياطية"),
    ]),
]


# ------------------------------------------------------------------ كتبك بصفحاتها (دورة ١٤٩)
def book_rows(st=None):
    st = st or load()
    return [r for r in (st.get("books") or []) if isinstance(r, dict)]


def _book_pace(b):
    """صفحات في اليوم وإمتى تخلص (من تاريخ الإضافة)."""
    try:
        start = dt.date.fromisoformat(str(b.get("d") or today()))
    except (TypeError, ValueError):
        start = now_local().date()
    days = max(1, (now_local().date() - start).days + 1)
    page = int(b.get("page") or 0)
    pages = int(b.get("pages") or 0)
    pace = page / float(days)
    left = max(0, pages - page)
    eta = int(-(-left // pace)) if pace > 0 else 0
    return days, pace, left, eta


def book_add(sid, name, pages, st=None):
    """يضيف كتاب لمادة بعدد صفحاته."""
    st = load() if st is None else st
    sid = (sid or "").strip()
    sec = section(sid)
    if not sec:
        return False, "المادة «%s» مش موجودة. شوف المواد: /board" % sid
    name = " ".join(str(name or "").split())[:60]
    if not name:
        return False, "اكتب اسم الكتاب: <code>/book add fiqh الفقه الميسر 120</code>"
    try:
        pages = int(str(pages).strip())
    except (TypeError, ValueError):
        return False, "اكتب عدد الصفحات: <code>/book add fiqh الفقه الميسر 120</code>"
    if pages < 1 or pages > 5000:
        return False, "عدد الصفحات من ١ لـ ٥٠٠٠."
    books = st.setdefault("books", [])
    for b in books:
        if isinstance(b, dict) and str(b.get("name") or "") == name and b.get("sid") == sid:
            return False, "الكتاب ده متسجل خلاص في %s." % (sec.get("n") or sid)
    books.append({"sid": sid, "name": name, "pages": pages, "page": 0,
                  "d": today(), "upd": today()})
    save(st)
    return True, "📖 اتسجل «%s» في %s — %d صفحة." % (name, sec.get("n") or sid, pages)


def book_set_page(index, page, st=None):
    """يحدد الصفحة اللي وقفت عندها في كتاب بالرقم اللي في /books."""
    st = load() if st is None else st
    books = st.get("books") or []
    try:
        want = int(str(index).strip())
        page = int(str(page).strip())
    except (TypeError, ValueError):
        return False, "اكتب رقم الكتاب والصفحة: <code>/book 1 45</code>"
    if want < 1 or want > len(books):
        return False, "مفيش كتاب رقم %d — شوف القائمة: /books" % want
    b = books[want - 1]
    if not isinstance(b, dict):
        return False, "الكتاب ده مش سليم — امسحه وضيفه تاني: /bookdel %d" % want
    pages = int(b.get("pages") or 0)
    if page < 0 or page > pages:
        return False, "الصفحة لازم تكون من ٠ لـ %d." % pages
    b["page"] = page
    b["upd"] = today()
    log = [r for r in (st.get("book_log") or []) if isinstance(r, dict)]
    log.append({"d": today(), "name": str(b.get("name") or ""), "page": page})
    st["book_log"] = log[-400:]
    st["books"] = books
    save(st)
    days, pace, left, eta = _book_pace(b)
    pct = int(round(100.0 * page / max(1, pages)))
    msg = "📖 «%s» — صفحة %d من %d (%d%%)." % (str(b.get("name") or ""), page, pages, pct)
    if left:
        msg += chr(10) + "فاضل <b>%d</b> صفحة · سرعتك %g صفحة/يوم · تخلص في <b>%d</b> يوم." % (
            left, round(pace, 1), eta)
    else:
        msg += chr(10) + "🎉 خلصت الكتاب!"
    return True, msg


def book_del(index, st=None):
    """يمسح كتاب من القائمة."""
    st = load() if st is None else st
    books = st.get("books") or []
    try:
        want = int(str(index).strip())
    except (TypeError, ValueError):
        return False, "اكتب رقم الكتاب: <code>/bookdel 1</code>"
    if want < 1 or want > len(books):
        return False, "مفيش كتاب رقم %d — شوف القائمة: /books" % want
    gone = books.pop(want - 1)
    st["books"] = books
    save(st)
    return True, "🗑 اتشال: «%s»" % _clip(str((gone or {}).get("name") or ""), 50)


def books_text(st=None):
    st = st or load()
    books = book_rows(st)
    lines = ["📖 <b>كتبك</b>", ""]
    if not books:
        lines.append("مفيش كتب مسجلة.")
        lines.append("")
        lines.append("ضيف كتاب: <code>/book add fiqh الفقه الميسر 120</code>")
        return "\n".join(lines)
    total_left = 0
    for i, b in enumerate(books, 1):
        pages = int(b.get("pages") or 0)
        page = int(b.get("page") or 0)
        days, pace, left, eta = _book_pace(b)
        total_left += left
        sec = section(str(b.get("sid") or "")) or {}
        pct = int(round(100.0 * page / max(1, pages)))
        lines.append("<b>%d.</b> %s — %s" % (i, _clip(str(b.get("name") or ""), 40),
                                            sec.get("n") or b.get("sid") or ""))
        lines.append("   %d/%d صفحة (%d%%) · فاضل %d" % (page, pages, pct, left))
        if pace > 0 and left:
            lines.append("   %g صفحة/يوم · تخلص في %d يوم" % (round(pace, 1), eta))
    lines.append("")
    lines.append("إجمالي الفاضل: <b>%d</b> صفحة في %d كتاب." % (total_left, len(books)))
    lines.append("<i>حدّث صفحتك: /book 1 45 · امسح: /bookdel 1</i>")
    return "\n".join(lines)


# ------------------------------------------------------------------ تأملاتك أسبوع بأسبوع (دورة ١٤٩)
def journal_trend_rows(weeks=6, st=None):
    st = st or load()
    today_d = now_local().date()
    j = st.get("journal") or {}
    mins = st.get("minutes_by_day") or {}
    done_days = []
    for v in (st.get("items") or {}).values():
        if isinstance(v, dict) and v.get("done"):
            done_days.append(str(v["done"])[:10])
    out = []
    for i in range(int(weeks)):
        d = today_d - dt.timedelta(days=7 * i)
        monday = d - dt.timedelta(days=d.weekday())
        days = [(monday + dt.timedelta(days=x)).isoformat() for x in range(7)]
        focus = sum(int(mins.get(x) or 0) for x in days)
        files = len([1 for x in done_days if x in days])
        w = week_label(d)
        out.append({"w": w, "focus": focus, "files": files,
                    "reflected": w in j, "text": str(j.get(w) or "")})
    return out


def journal_trend_text(weeks=6, st=None):
    st = st or load()
    rows = journal_trend_rows(weeks, st)
    lines = ["📈 <b>تأملاتك وحصيلتك أسبوع بأسبوع</b>", ""]
    if not any(r["reflected"] or r["focus"] or r["files"] for r in rows):
        lines.append("لسه مفيش بيانات في الأسابيع الأخيرة.")
        lines.append("")
        lines.append("اكتب تأمل الأسبوع: <code>/reflect إيه اللي كان صعب؟</code>")
        return "\n".join(lines)
    lines.append("<b>الأسبوع · تركيز · ملفات · تأمل</b>")
    for r in rows:
        lines.append("%s · %d د · %d ملف · %s" % (
            r["w"], r["focus"], r["files"], "✅" if r["reflected"] else "—"))
    cur, prev = rows[0], rows[1] if len(rows) > 1 else None
    lines.append("")
    if prev:
        df = cur["focus"] - prev["focus"]
        if df > 0:
            lines.append("تركيزك أعلى من الأسبوع اللي فات بـ <b>%d</b> دقيقة." % df)
        elif df < 0:
            lines.append("تركيزك أقل من الأسبوع اللي فات بـ <b>%d</b> دقيقة." % abs(df))
        else:
            lines.append("تركيزك زي الأسبوع اللي فات بالظبط.")
    best = max(rows, key=lambda r: r["focus"])
    if best["focus"]:
        lines.append("أحسن أسبوع في التركيز: <b>%s</b> (%d دقيقة)." % (best["w"], best["focus"]))
    missing = [r["w"] for r in rows[:4] if not r["reflected"]]
    if missing:
        lines.append("أسابيع من غير تأمل: <b>%d</b> من آخر ٤." % len(missing))
    lines.append("")
    lines.append("<i>التأمل بيوريك اللي بيتحسن وانت مش واخد بالك: /reflect</i>")
    return "\n".join(lines)


# ------------------------------------------------------------------ جدول الحصص (دورة ١٥٠)
DAY_KEYS = {"sat": 5, "sun": 6, "mon": 0, "tue": 1, "wed": 2, "thu": 3, "fri": 4,
            "السبت": 5, "الأحد": 6, "الاحد": 6, "الاثنين": 0, "الاتنين": 0,
            "الثلاثاء": 1, "الأربعاء": 2, "الاربعاء": 2, "الخميس": 3, "الجمعة": 4}
DAY_AR = {0: "الاثنين", 1: "الثلاثاء", 2: "الأربعاء", 3: "الخميس", 4: "الجمعة",
          5: "السبت", 6: "الأحد"}
WEEK_ORDER = [5, 6, 0, 1, 2, 3, 4]  # الأسبوع عندنا يبدأ بالسبت


def day_of_key(word):
    """يحوّل اسم اليوم (عربي أو إنجليزي) لرقم، أو None."""
    w = str(word or "").strip().lower()
    return DAY_KEYS.get(w)


def class_rows(st=None):
    st = st or load()
    rows = [r for r in (st.get("timetable") or []) if isinstance(r, dict)]
    return sorted(rows, key=lambda r: (WEEK_ORDER.index(int(r.get("d") or 0))
                                       if int(r.get("d") or 0) in WEEK_ORDER else 9,
                                       int(r.get("p") or 0)))


def class_add(day_word, period, sid, st=None):
    """يضيف حصة للجدول: /class add الأحد 2 fiqh."""
    st = load() if st is None else st
    d = day_of_key(day_word)
    if d is None:
        return False, ("اكتب اليوم: السبت، الأحد، الاثنين، الثلاثاء، الأربعاء، الخميس، الجمعة.\n"
                       "مثال: <code>/class add الأحد 2 fiqh</code>")
    try:
        p = int(str(period).strip())
    except (TypeError, ValueError):
        return False, "اكتب رقم الحصة: <code>/class add الأحد 2 fiqh</code>"
    if p < 1 or p > 12:
        return False, "رقم الحصة من ١ لـ ١٢."
    sid = (sid or "").strip()
    sec = section(sid)
    if not sec:
        return False, "المادة «%s» مش موجودة. شوف المواد: /board" % sid
    rows = st.setdefault("timetable", [])
    for r in rows:
        if isinstance(r, dict) and int(r.get("d") or 0) == d and int(r.get("p") or 0) == p:
            r["sid"] = sid
            save(st)
            return True, "🔄 اتغيّرت حصة %s رقم %d لـ %s." % (
                DAY_AR[d], p, sec.get("n") or sid)
    rows.append({"d": d, "p": p, "sid": sid})
    save(st)
    return True, "📅 اتضافت حصة %s — الحصة %d: %s." % (DAY_AR[d], p, sec.get("n") or sid)


def class_del(index, st=None):
    """يمسح حصة بالرقم اللي في /classes."""
    st = load() if st is None else st
    rows = class_rows(st)
    try:
        want = int(str(index).strip())
    except (TypeError, ValueError):
        return False, "اكتب رقم الحصة من <code>/classes</code>: <code>/classdel 1</code>"
    if want < 1 or want > len(rows):
        return False, "مفيش حصة رقم %d — شوف الجدول: /classes" % want
    target = rows[want - 1]
    allrows = st.get("timetable") or []
    for pos, r in enumerate(allrows):
        if isinstance(r, dict) and r is target:
            allrows.pop(pos)
            break
    else:
        for pos, r in enumerate(allrows):
            if (isinstance(r, dict) and int(r.get("d") or 0) == int(target.get("d") or 0)
                    and int(r.get("p") or 0) == int(target.get("p") or 0)):
                allrows.pop(pos)
                break
    st["timetable"] = allrows
    save(st)
    sec = section(str(target.get("sid") or "")) or {}
    return True, "🗑 اتشالت حصة %s رقم %d (%s)." % (
        DAY_AR.get(int(target.get("d") or 0), ""), int(target.get("p") or 0),
        sec.get("n") or target.get("sid") or "")


def _left_files(sid, st):
    """عدد الملفات اللي لسه ما خلصتش في مادة."""
    st = st or {}
    items = st.get("items") or {}
    n = 0
    for title in file_titles(sid):
        v = items.get(key(sid, title))
        if not (isinstance(v, dict) and v.get("done")):
            n += 1
    return n


def today_classes_text(st=None):
    st = st or load()
    wd = now_local().date().weekday()
    rows = [r for r in class_rows(st) if int(r.get("d") or 0) == wd]
    lines = ["📅 <b>حصص النهارده — %s</b>" % DAY_AR[wd], ""]
    if not rows:
        lines.append("مفيش حصص مسجلة النهارده.")
        lines.append("")
        lines.append("ضيف: <code>/class add %s 1 fiqh</code>" % DAY_AR[wd])
        return "\n".join(lines)
    for r in rows:
        sec = section(str(r.get("sid") or "")) or {}
        left = _left_files(str(r.get("sid") or ""), st)
        tail = (" · فاضل %d ملف" % left) if left else " · جاهز ✅"
        lines.append("• الحصة %d — <b>%s</b>%s" % (int(r.get("p") or 0),
                                                   sec.get("n") or r.get("sid"), tail))
    lines.append("")
    lines.append("<i>الجدول كامل: /classes</i>")
    return "\n".join(lines)


def classes_text(st=None):
    st = st or load()
    rows = class_rows(st)
    lines = ["🗓 <b>جدول حصصك</b>", ""]
    if not rows:
        lines.append("مفيش حصص مسجلة.")
        lines.append("")
        lines.append("ضيف: <code>/class add الأحد 1 fiqh</code>")
        return "\n".join(lines)
    wd = now_local().date().weekday()
    for d in WEEK_ORDER:
        day_rows = [r for r in rows if int(r.get("d") or 0) == d]
        if not day_rows:
            continue
        head = "<b>%s</b>%s" % (DAY_AR[d], " ← النهارده" if d == wd else "")
        lines.append(head)
        for r in day_rows:
            sec = section(str(r.get("sid") or "")) or {}
            lines.append("   %d. %s" % (int(r.get("p") or 0), sec.get("n") or r.get("sid")))
    lines.append("")
    lines.append("إجمالي: <b>%d</b> حصة في الأسبوع." % len(rows))
    lines.append("<i>امسح حصة برقمها في /classes: /classdel 2</i>")
    return "\n".join(lines)


# ------------------------------------------------------------------ أسئلة المدرس (دورة ١٥٠)
def doubt_rows(st=None, sid=None):
    st = st or load()
    rows = [r for r in (st.get("doubts") or []) if isinstance(r, dict)]
    if sid:
        rows = [r for r in rows if str(r.get("sid") or "") == str(sid)]
    return rows


def doubt_add(sid, text, st=None):
    """يسجل سؤال هتسأله للمدرس في مادة."""
    st = load() if st is None else st
    sid = (sid or "").strip()
    sec = section(sid)
    if not sec:
        return False, "المادة «%s» مش موجودة. شوف المواد: /board" % sid
    body = " ".join(str(text or "").split())[:200]
    if len(body) < 3:
        return False, "اكتب سؤالك: <code>/doubt fiqh إزاي أحسب نصيب الأم؟</code>"
    rows = st.setdefault("doubts", [])
    rows.append({"d": today(), "sid": sid, "q": body, "done": ""})
    save(st)
    left = len([r for r in rows if isinstance(r, dict) and not r.get("done")])
    return True, "❓ اتسجل سؤالك في %s (عندك %d سؤال مفتوح)." % (
        sec.get("n") or sid, left)


def doubt_done(index, st=None):
    """يعلّم سؤال إنك سألته وخلصت منه."""
    st = load() if st is None else st
    rows = [r for r in (st.get("doubts") or []) if isinstance(r, dict) and not r.get("done")]
    try:
        want = int(str(index).strip())
    except (TypeError, ValueError):
        return False, "اكتب رقم السؤال من <code>/doubts</code>: <code>/doubtdone 1</code>"
    if want < 1 or want > len(rows):
        return False, "مفيش سؤال مفتوح رقم %d — شوف القائمة: /doubts" % want
    target = rows[want - 1]
    for r in st.get("doubts") or []:
        if r is target:
            r["done"] = today()
            break
    save(st)
    return True, "✅ اتقفل السؤال: «%s»" % _clip(str(target.get("q") or ""), 50)


def doubts_text(sid=None, st=None):
    st = st or load()
    rows = [r for r in doubt_rows(st, sid) if not r.get("done")]
    head = "❓ <b>أسئلتك للمدرس</b>"
    if sid:
        sec = section(str(sid)) or {}
        head += " — %s" % (sec.get("n") or sid)
    lines = [head, ""]
    if not rows:
        lines.append("مفيش أسئلة مفتوحة.")
        lines.append("")
        lines.append("سجّل سؤال: <code>/doubt fiqh إزاي أحسب نصيب الأم؟</code>")
        return "\n".join(lines)
    for i, r in enumerate(rows, 1):
        sec = section(str(r.get("sid") or "")) or {}
        lines.append("<b>%d.</b> %s <i>(%s · %s)</i>" % (
            i, _clip(str(r.get("q") or ""), 70), sec.get("n") or r.get("sid"),
            str(r.get("d") or "")))
    lines.append("")
    lines.append("عندك <b>%d</b> سؤال مستني تسأله." % len(rows))
    lines.append("<i>بعد ما تسأل: /doubtdone 1</i>")
    return "\n".join(lines)


# ------------------------------------------------------------------ تحضير الحصص (دورة ١٥١)
def class_prep_rows(day=None, st=None):
    """حصص يوم معيّن مع اللي محتاج تحضير في كل مادة."""
    st = st or load()
    day = day or now_local().date()
    out = []
    for r in class_rows(st):
        if int(r.get("d") or 0) != day.weekday():
            continue
        sid = str(r.get("sid") or "")
        sec = section(sid) or {}
        left = _left_files(sid, st)
        doubts = [d for d in (st.get("doubts") or [])
                  if isinstance(d, dict) and str(d.get("sid") or "") == sid and not d.get("done")]
        out.append({"p": int(r.get("p") or 0), "sid": sid,
                    "n": sec.get("n") or sid, "left": left, "doubts": len(doubts)})
    return out


def class_prep_text(which="tomorrow", st=None):
    """ورقة تحضير لحصص بكرة (أو النهارده)."""
    st = st or load()
    day = now_local().date()
    if str(which or "").strip().lower() in ("today", "النهارده", "اليوم"):
        label = "النهارده"
    else:
        day = day + dt.timedelta(days=1)
        label = "بكرة"
    rows = class_prep_rows(day, st)
    lines = ["📝 <b>تحضير حصص %s — %s</b>" % (label, DAY_AR[day.weekday()]), ""]
    if not rows:
        lines.append("مفيش حصص مسجلة %s." % label)
        lines.append("")
        lines.append("<i>ضيف جدولك: <code>/class add الأحد 1 fiqh</code></i>")
        return "\n".join(lines)
    need = 0
    for r in rows:
        bits = []
        if r["left"]:
            bits.append("فاضل %d ملف" % r["left"])
        if r["doubts"]:
            bits.append("%d سؤال للمدرس" % r["doubts"])
        if not bits:
            lines.append("• الحصة %d — <b>%s</b> · جاهز ✅" % (r["p"], r["n"]))
            continue
        need += 1
        lines.append("• الحصة %d — <b>%s</b> · %s" % (r["p"], r["n"], " · ".join(bits)))
    lines.append("")
    if need:
        lines.append("محتاج تحضير: <b>%d</b> من %d حصة." % (need, len(rows)))
        lines.append("<i>افتح خطتك: /plan · الأسئلة: /doubts</i>")
    else:
        lines.append("كل حصص %s جاهزة 👌" % label)
    return "\n".join(lines)


# ------------------------------------------------------------------ خطة صفحات كتاب (دورة ١٥١)
def book_plan_text(index, date_str, st=None):
    """كام صفحة في اليوم عشان تخلص كتاب قبل تاريخ معيّن."""
    st = st or load()
    books = st.get("books") or []
    try:
        want = int(str(index).strip())
    except (TypeError, ValueError):
        return "اكتب رقم الكتاب والتاريخ: <code>/bookplan 1 2027-01-15</code>"
    if want < 1 or want > len(books):
        return "مفيش كتاب رقم %d — شوف القائمة: /books" % want
    b = books[want - 1]
    try:
        target = dt.date.fromisoformat(str(date_str or "").strip())
    except ValueError:
        return "اكتب التاريخ كده: <code>/bookplan %d 2027-01-15</code>" % want
    days_left = (target - now_local().date()).days
    if days_left < 0:
        return "التاريخ ده عدّى خلاص — اختار تاريخ جاي."
    pages = int(b.get("pages") or 0)
    page = int(b.get("page") or 0)
    left = max(0, pages - page)
    name = _clip(str(b.get("name") or ""), 40)
    if not left:
        return "🎉 «%s» خلص خلاص — مفيش صفحات فاضلة." % name
    need = int(-(-left // max(1, days_left + 1)))
    _d, pace, _l, eta = _book_pace(b)
    lines = ["📖 <b>خطة «%s»</b>" % name, ""]
    lines.append("فاضل <b>%d</b> صفحة لحد <b>%s</b> (%d يوم)." % (
        left, target.isoformat(), days_left + 1))
    lines.append("محتاج <b>%d</b> صفحة في اليوم عشان تخلص في الوقت." % need)
    if pace <= 0:
        lines.append("سرعتك الحالية: لسه ما بدأتش — ابدأ بصفحة واحدة النهارده.")
    elif pace >= need:
        lines.append("سرعتك الحالية %g صفحة/يوم — إنت في الطريق الصح ✅" % round(pace, 1))
    else:
        lines.append("سرعتك الحالية %g صفحة/يوم — محتاج تزوّد <b>%d</b> صفحة/يوم."
                     % (round(pace, 1), need - int(pace)))
    lines.append("")
    lines.append("<i>حدّث صفحتك: <code>/book %d 45</code></i>" % want)
    return "\n".join(lines)


# ------------------------------------------------------------------ أسئلتك قبل الحصة (دورة ١٥٢)
def next_class_day(sid, st=None, from_day=None):
    """أقرب يوم في الجدول فيه حصة للمادة (كام يوم من النهارده)."""
    st = st or load()
    start = from_day or now_local().date()
    days = sorted({int(r.get("d") or 0) for r in class_rows(st)
                   if str(r.get("sid") or "") == str(sid)})
    if not days:
        return None
    for step in range(8):
        d = start + dt.timedelta(days=step)
        if d.weekday() in days:
            return step
    return None


def doubts_prep_rows(st=None):
    """كل سؤال مفتوح مع أقرب حصة لمادته."""
    st = st or load()
    out = []
    for r in (st.get("doubts") or []):
        if not isinstance(r, dict) or r.get("done"):
            continue
        sid = str(r.get("sid") or "")
        step = next_class_day(sid, st)
        sec = section(sid) or {}
        out.append({"q": str(r.get("q") or ""), "sid": sid,
                    "n": sec.get("n") or sid, "in": step})
    out.sort(key=lambda r: (99 if r["in"] is None else r["in"], r["n"]))
    return out


def doubts_prep_text(st=None):
    st = st or load()
    rows = doubts_prep_rows(st)
    lines = ["📌 <b>أسئلتك مرتّبة بالحصص</b>", ""]
    if not rows:
        lines.append("مفيش أسئلة مفتوحة.")
        lines.append("")
        lines.append("سجّل سؤال: <code>/doubt fiqh إزاي أحسب نصيب الأم؟</code>")
        return "\n".join(lines)
    for r in rows:
        if r["in"] is None:
            when = "مفيش حصة في جدولك"
        elif r["in"] == 0:
            when = "حصتها النهارده"
        elif r["in"] == 1:
            when = "حصتها بكرة"
        else:
            when = "حصتها بعد %d يوم" % r["in"]
        lines.append("• <b>%s</b> — %s" % (r["n"], when))
        lines.append("   %s" % _clip(r["q"], 70))
    soon = [r for r in rows if r["in"] in (0, 1)]
    lines.append("")
    if soon:
        lines.append("⚠️ <b>%d</b> سؤال حصته قريبة — جهّزه قبل الحصة." % len(soon))
    else:
        lines.append("عندك <b>%d</b> سؤال مستني." % len(rows))
    if not any(r["in"] is not None for r in rows):
        lines.append("<i>ضيف جدولك عشان أعرف أقرب حصة: <code>/class add الأحد 1 fiqh</code></i>")
    return "\n".join(lines)


# ------------------------------------------------------------------ مواد في جدولك ومش بتذاكرها (دورة ١٥٢)
def class_gap_rows(days=7, st=None):
    """مواد ليها حصص في الجدول — وعدد ملفاتها اللي خلّصتها في آخر كام يوم."""
    st = st or load()
    days = max(1, int(days))
    start = (now_local().date() - dt.timedelta(days=days - 1)).isoformat()
    done_by = {}
    for k, v in (st.get("items") or {}).items():
        if not (isinstance(v, dict) and v.get("done")):
            continue
        if str(v.get("done"))[:10] < start:
            continue
        sid = str(k).split("::")[0]
        done_by[sid] = done_by.get(sid, 0) + 1
    out = []
    seen = []
    for r in class_rows(st):
        sid = str(r.get("sid") or "")
        if sid in seen:
            continue
        seen.append(sid)
        sec = section(sid) or {}
        out.append({"sid": sid, "n": sec.get("n") or sid,
                    "done": done_by.get(sid, 0), "left": _left_files(sid, st),
                    "lessons": len([1 for x in class_rows(st)
                                    if str(x.get("sid") or "") == sid])})
    out.sort(key=lambda r: (r["done"], -r["left"]))
    return out


def class_gap_text(days=7, st=None):
    st = st or load()
    days = max(1, min(60, int(days)))
    rows = class_gap_rows(days, st)
    lines = ["🕳 <b>مواد في جدولك — آخر %d يوم</b>" % days, ""]
    if not rows:
        lines.append("مفيش حصص في جدولك لسه.")
        lines.append("")
        lines.append("<i>ضيف: <code>/class add الأحد 1 fiqh</code></i>")
        return "\n".join(lines)
    quiet = [r for r in rows if r["done"] == 0]
    for r in rows:
        mark = "⚠️" if r["done"] == 0 else "✅"
        lines.append("%s <b>%s</b> — خلّصت %d ملف · فاضل %d · %d حصة/أسبوع"
                     % (mark, r["n"], r["done"], r["left"], r["lessons"]))
    lines.append("")
    if quiet:
        lines.append("⚠️ <b>%d</b> مادة ليهم حصص وما خلّصتش فيهم ولا ملف الأسبوع ده: %s"
                     % (len(quiet), "، ".join(r["n"] for r in quiet[:4])))
        lines.append("<i>ابدأ بملف واحد منهم النهارده: /plan</i>")
    else:
        lines.append("كل مواد جدولك اتحركت الأسبوع ده 👌")
    return "\n".join(lines)


# ------------------------------------------------------------------ أثقل يوم في جدولك (دورة ١٥٣)
def class_load_rows(st=None):
    """لكل يوم في الأسبوع: عدد الحصص، دقايق التركيز المسجلة فيه، والملفات اللي خلّصتها."""
    st = st or load()
    per_day = {}
    for r in class_rows(st):
        d = int(r.get("d") or 0)
        per_day[d] = per_day.get(d, 0) + 1
    mins = st.get("minutes_by_day") or {}
    done = {}
    for v in (st.get("items") or {}).values():
        if isinstance(v, dict) and v.get("done"):
            day = str(v["done"])[:10]
            done[day] = done.get(day, 0) + 1
    today_d = now_local().date()
    out = []
    for d in WEEK_ORDER:
        days = []
        for back in range(28):
            x = today_d - dt.timedelta(days=back)
            if x.weekday() == d:
                days.append(x.isoformat())
        focus = sum(int(mins.get(x) or 0) for x in days)
        files = sum(int(done.get(x) or 0) for x in days)
        out.append({"d": d, "lessons": per_day.get(d, 0), "focus": focus,
                    "files": files, "weeks": 4})
    return out


def class_load_text(st=None):
    st = st or load()
    rows = class_load_rows(st)
    lines = ["📊 <b>جدولك مقابل مذاكرتك — آخر ٤ أسابيع</b>", ""]
    if not any(r["lessons"] for r in rows):
        lines.append("مفيش حصص في جدولك لسه.")
        lines.append("")
        lines.append("<i>ضيف: <code>/class add الأحد 1 fiqh</code></i>")
        return "\n".join(lines)
    lines.append("<b>اليوم · حصص · تركيز · ملفات</b>")
    for r in rows:
        if not r["lessons"] and not r["focus"] and not r["files"]:
            continue
        lines.append("%s · %d · %d د · %d" % (DAY_AR[r["d"]], r["lessons"],
                                              r["focus"], r["files"]))
    busy = [r for r in rows if r["lessons"] >= 3]
    quiet = [r for r in busy if r["focus"] == 0]
    lines.append("")
    if quiet:
        lines.append("⚠️ أيام عليك فيها <b>٣ حصص أو أكتر</b> وما فيش تركيز مسجل: %s"
                     % "، ".join(DAY_AR[r["d"]] for r in quiet))
        lines.append("<i>سجّل جلسة: /focus · أو برّه البوت: /logminutes 30 fiqh</i>")
    elif busy:
        lines.append("أيامك المزحومة فيها تركيز مسجل 👌")
    heaviest = max(rows, key=lambda r: (r["lessons"], -r["focus"]))
    if heaviest["lessons"]:
        lines.append("أثقل يوم عندك: <b>%s</b> — %d حصة." % (
            DAY_AR[heaviest["d"]], heaviest["lessons"]))
    best = max(rows, key=lambda r: r["focus"])
    if best["focus"]:
        lines.append("أكتر يوم بتذاكر فيه: <b>%s</b> — %d دقيقة في ٤ أسابيع."
                     % (DAY_AR[best["d"]], best["focus"]))
    return "\n".join(lines)


# ------------------------------------------------------------------ بحث في أسئلتك (دورة ١٥٣)
def doubt_find(query, st=None, limit=10):
    """يدوّر في أسئلتك (المفتوحة والمقفولة)."""
    st = st or load()
    q = " ".join(str(query or "").split()).lower()
    if len(q) < 2:
        return [], "اكتب كلمة تدوّر عليها: <code>/doubtfind كسر</code>"
    out = []
    for r in (st.get("doubts") or []):
        if not isinstance(r, dict):
            continue
        body = str(r.get("q") or "")
        sec = section(str(r.get("sid") or "")) or {}
        name = sec.get("n") or str(r.get("sid") or "")
        if q in body.lower() or q in name.lower():
            out.append({"q": body, "n": name, "d": str(r.get("d") or ""),
                        "done": str(r.get("done") or "")})
    return out[:int(limit)], ""


def doubt_find_text(query, st=None):
    rows, err = doubt_find(query, st)
    if err:
        return err
    lines = ["🔍 <b>أسئلتك فيها «%s»</b>" % _clip(str(query).strip(), 30), ""]
    if not rows:
        lines.append("مفيش سؤال فيه الكلمة دي.")
        lines.append("")
        lines.append("<i>كل الأسئلة: /doubts</i>")
        return "\n".join(lines)
    for i, r in enumerate(rows, 1):
        mark = "✅" if r["done"] else "❓"
        lines.append("%s <b>%d.</b> %s" % (mark, i, _clip(r["q"], 70)))
        lines.append("   %s · %s" % (r["n"], r["d"]))
    lines.append("")
    lines.append("لقيت <b>%d</b> سؤال." % len(rows))
    return "\n".join(lines)


# ------------------------------------------------------------------ أيامك الفاضية (دورة ١٥٤)
def class_free_rows(st=None, weeks=4):
    """أيام مفيش فيها حصص، وكام مرة ذاكرت فيها في آخر كام أسبوع."""
    st = st or load()
    busy = {int(r.get("d") or 0) for r in class_rows(st)}
    mins = st.get("minutes_by_day") or {}
    today_d = now_local().date()
    out = []
    for d in WEEK_ORDER:
        if d in busy:
            continue
        days = [today_d - dt.timedelta(days=b) for b in range(7 * int(weeks))
                if (today_d - dt.timedelta(days=b)).weekday() == d]
        studied = len([1 for x in days if int(mins.get(x.isoformat()) or 0) > 0])
        out.append({"d": d, "studied": studied, "total": len(days)})
    return out


def class_free_text(st=None):
    st = st or load()
    rows = class_free_rows(st)
    lines = ["🆓 <b>أيامك الفاضية — آخر ٤ أسابيع</b>", ""]
    if not rows:
        lines.append("كل أيام أسبوعك فيها حصص — مفيش يوم فاضي.")
        lines.append("<i>شوف الجدول: /classes</i>")
        return "\n".join(lines)
    for r in rows:
        pct = int(round(100.0 * r["studied"] / max(1, r["total"])))
        mark = "✅" if pct >= 50 else ("⚠️" if pct == 0 else "🙂")
        lines.append("%s <b>%s</b> — ذاكرت فيه %d من %d مرة (%d%%)"
                     % (mark, DAY_AR[r["d"]], r["studied"], r["total"], pct))
    idle = [r for r in rows if r["studied"] == 0]
    lines.append("")
    if idle:
        lines.append("⚠️ أيام فاضية تمامًا ومفيش فيها مذاكرة: %s"
                     % "، ".join(DAY_AR[r["d"]] for r in idle))
        lines.append("<i>حط فيهم مراجعة خفيفة: /plan</i>")
    else:
        lines.append("كل أيامك الفاضية بتذاكر فيها 👌")
    return "\n".join(lines)


# ------------------------------------------------------------------ أسئلة قديمة مستنية (دورة ١٥٤)
def doubt_stale_rows(days=7, st=None):
    """أسئلة مفتوحة من أكتر من كام يوم."""
    st = st or load()
    days = max(1, int(days))
    limit_day = (now_local().date() - dt.timedelta(days=days)).isoformat()
    out = []
    for r in (st.get("doubts") or []):
        if not isinstance(r, dict) or r.get("done"):
            continue
        d = str(r.get("d") or "")
        if not d or d > limit_day:
            continue
        sec = section(str(r.get("sid") or "")) or {}
        out.append({"q": str(r.get("q") or ""), "d": d,
                    "n": sec.get("n") or str(r.get("sid") or ""),
                    "age": (now_local().date() - dt.date.fromisoformat(d)).days})
    out.sort(key=lambda r: -r["age"])
    return out


def doubt_stale_text(days=7, st=None):
    st = st or load()
    days = max(1, min(365, int(days)))
    rows = doubt_stale_rows(days, st)
    lines = ["⏳ <b>أسئلة مستنية أكتر من %d يوم</b>" % days, ""]
    if not rows:
        lines.append("مفيش أسئلة قديمة — تمام 👌")
        lines.append("<i>كل أسئلتك: /doubts</i>")
        return "\n".join(lines)
    for i, r in enumerate(rows, 1):
        lines.append("<b>%d.</b> %s" % (i, _clip(r["q"], 70)))
        lines.append("   %s · مستني <b>%d</b> يوم" % (r["n"], r["age"]))
    lines.append("")
    lines.append("عندك <b>%d</b> سؤال قديم — اسأل واحد منهم بكرة." % len(rows))
    lines.append("<i>بعد ما تسأل: /doubtdone 1</i>")
    return "\n".join(lines)


# ------------------------------------------------------------------ حصتك الجاية (دورة ١٥٥)
def next_class(st=None, now=None):
    """أقرب حصة جاية: النهارده الأول وبعدها الأيام اللي بعدها."""
    st = st or load()
    rows = class_rows(st)
    if not rows:
        return None
    now = now or now_local()
    for step in range(8):
        d = now.date() + dt.timedelta(days=step)
        day_rows = sorted([r for r in rows if int(r.get("d") or 0) == d.weekday()],
                          key=lambda r: int(r.get("p") or 0))
        for r in day_rows:
            if step == 0 and not now_class_passed(r, now):
                return {"d": d, "step": step, "p": int(r.get("p") or 0),
                        "sid": str(r.get("sid") or "")}
            if step > 0:
                return {"d": d, "step": step, "p": int(r.get("p") or 0),
                        "sid": str(r.get("sid") or "")}
    return None


def now_class_passed(row, now):
    """الحصة عدّت ولا لسه؟ (تقدير: كل حصة ساعة، أول حصة ٨ الصبح)."""
    try:
        p = int(row.get("p") or 1)
    except (TypeError, ValueError):
        p = 1
    start_hour = 8 + (p - 1)
    return now.hour >= start_hour + 1


def class_next_text(st=None):
    st = st or load()
    nx = next_class(st)
    lines = ["⏭ <b>حصتك الجاية</b>", ""]
    if not nx:
        lines.append("مفيش حصص في جدولك.")
        lines.append("")
        lines.append("<i>ضيف: <code>/class add الأحد 1 fiqh</code></i>")
        return "\n".join(lines)
    sec = section(nx["sid"]) or {}
    name = sec.get("n") or nx["sid"]
    if nx["step"] == 0:
        when = "النهارده"
    elif nx["step"] == 1:
        when = "بكرة"
    else:
        when = "بعد %d يوم" % nx["step"]
    lines.append("📅 <b>%s</b> — %s · الحصة %d" % (name, when, nx["p"]))
    left = _left_files(nx["sid"], st)
    doubts = [d for d in (st.get("doubts") or [])
              if isinstance(d, dict) and str(d.get("sid") or "") == nx["sid"] and not d.get("done")]
    lines.append("")
    if left:
        lines.append("📂 فاضل <b>%d</b> ملف في المادة." % left)
    else:
        lines.append("📂 كل ملفات المادة خلصت ✅")
    if doubts:
        lines.append("❓ عندك <b>%d</b> سؤال للمدرس — جهّزه." % len(doubts))
        lines.append("   %s" % _clip(str(doubts[0].get("q") or ""), 60))
    lines.append("")
    if left or doubts:
        lines.append("<i>خطتك: /plan · أسئلتك: /doubtsprep</i>")
    else:
        lines.append("<i>جاهز للحصة 👌 · الجدول: /classes</i>")
    return "\n".join(lines)


# ------------------------------------------------------------------ نقل حصة (دورة ١٥٥)
def class_swap(index, day_word, period, st=None):
    """ينقل حصة ليوم وحصة تانيين."""
    st = load() if st is None else st
    rows = class_rows(st)
    try:
        want = int(str(index).strip())
    except (TypeError, ValueError):
        return False, "اكتب رقم الحصة واليوم والحصة: <code>/classswap 1 الثلاثاء 3</code>"
    if want < 1 or want > len(rows):
        return False, "مفيش حصة رقم %d — شوف الجدول: /classes" % want
    d = day_of_key(day_word)
    if d is None:
        return False, "اكتب اليوم: السبت، الأحد، الاثنين، الثلاثاء، الأربعاء، الخميس، الجمعة."
    try:
        p = int(str(period).strip())
    except (TypeError, ValueError):
        return False, "اكتب رقم الحصة: <code>/classswap 1 الثلاثاء 3</code>"
    if p < 1 or p > 12:
        return False, "رقم الحصة من ١ لـ ١٢."
    target = rows[want - 1]
    if int(target.get("d") or 0) == d and int(target.get("p") or 0) == p:
        return False, "الحصة دي أصلًا في المكان ده."
    for r in (st.get("timetable") or []):
        if not isinstance(r, dict):
            continue
        if int(r.get("d") or 0) == d and int(r.get("p") or 0) == p:
            return False, "المكان ده فيه حصة تانية (%s) — امسحها الأول." % (
                (section(str(r.get("sid") or "")) or {}).get("n") or r.get("sid"))
    old_day = int(target.get("d") or 0)
    old_p = int(target.get("p") or 0)
    target["d"] = d
    target["p"] = p
    st["timetable"] = st.get("timetable") or []
    save(st)
    sec = section(str(target.get("sid") or "")) or {}
    return True, "🔀 اتنقلت حصة %s من %s %d لـ %s %d." % (
        sec.get("n") or target.get("sid"), DAY_AR.get(old_day, ""), old_p,
        DAY_AR[d], p)


# ------------------------------------------------------------------ ورقات للطباعة (دورة ١٥٦)
def doubts_sheet_txt(st=None):
    """ورقة أسئلتك المفتوحة مرتّبة بالمادة وأقرب حصة — للطباعة."""
    st = st or load()
    rows = [r for r in (st.get("doubts") or []) if isinstance(r, dict) and not r.get("done")]
    head = ["ورقة أسئلتي للمدرس", "=" * 24, "التاريخ: %s" % today(),
            "عدد الأسئلة: %d" % len(rows), ""]
    if not rows:
        head.append("مفيش أسئلة مفتوحة.")
        return ("\n".join(head) + "\n").encode("utf-8")
    by_subject = {}
    for r in rows:
        sid = str(r.get("sid") or "")
        by_subject.setdefault(sid, []).append(r)
    n = 0
    for sid in sorted(by_subject, key=lambda s: (next_class_day(s, st) is None,
                                                 next_class_day(s, st) or 0)):
        sec = section(sid) or {}
        step = next_class_day(sid, st)
        if step is None:
            when = "مفيش حصة في الجدول"
        elif step == 0:
            when = "الحصة النهارده"
        elif step == 1:
            when = "الحصة بكرة"
        else:
            when = "الحصة بعد %d يوم" % step
        head.append("")
        head.append("— %s (%s) —" % (sec.get("n") or sid, when))
        for r in by_subject[sid]:
            n += 1
            head.append("%d) %s" % (n, str(r.get("q") or "")))
            head.append("   سجلته: %s" % str(r.get("d") or ""))
    head.append("")
    head.append("(بعد ما تسأل: /doubtdone رقم السؤال)")
    return ("\n".join(head) + "\n").encode("utf-8")


def class_sheet_txt(st=None):
    """ورقة جدول حصصك الأسبوعي — للطباعة."""
    st = load() if st is None else st
    rows = class_rows(st)
    out = ["جدول حصصي الأسبوعي", "=" * 24, "التاريخ: %s" % today(), ""]
    if not rows:
        out.append("مفيش حصص مسجلة.")
        return ("\n".join(out) + "\n").encode("utf-8")
    wd = now_local().date().weekday()
    for d in WEEK_ORDER:
        day_rows = [r for r in rows if int(r.get("d") or 0) == d]
        if not day_rows:
            continue
        out.append("")
        out.append("— %s%s —" % (DAY_AR[d], " (النهارده)" if d == wd else ""))
        for r in day_rows:
            sec = section(str(r.get("sid") or "")) or {}
            out.append("  الحصة %d: %s" % (int(r.get("p") or 0), sec.get("n") or r.get("sid")))
    out.append("")
    out.append("إجمالي: %d حصة في الأسبوع" % len(rows))
    return ("\n".join(out) + "\n").encode("utf-8")


# ------------------------------------------------------------------ ورقة كتبك (دورة ١٥٧)
def book_sheet_txt(st=None):
    """ورقة كتبك بصفحاتها الفاضلة — للطباعة."""
    st = load() if st is None else st
    books = book_rows(st)
    out = ["كتبي — الصفحات الفاضلة", "=" * 24, "التاريخ: %s" % today(), ""]
    if not books:
        out.append("مفيش كتب مسجلة.")
        return ("\n".join(out) + "\n").encode("utf-8")
    total = 0
    for i, b in enumerate(books, 1):
        pages = int(b.get("pages") or 0)
        page = int(b.get("page") or 0)
        _d, pace, left, eta = _book_pace(b)
        total += left
        sec = section(str(b.get("sid") or "")) or {}
        out.append("%d) %s — %s" % (i, str(b.get("name") or ""), sec.get("n") or b.get("sid")))
        out.append("   الصفحة %d من %d · فاضل %d" % (page, pages, left))
        if pace > 0 and left:
            out.append("   سرعتك %g صفحة/يوم · تخلص في %d يوم" % (round(pace, 1), eta))
        out.append("")
    out.append("إجمالي الفاضل: %d صفحة في %d كتاب." % (total, len(books)))
    return ("\n".join(out) + "\n").encode("utf-8")


# ------------------------------------------------------------------ الغلطة المتكررة (دورة ١٥٧)
def _norm_mistake(text):
    """تطبيع نص الغلطة عشان نقارن."""
    s = " ".join(str(text or "").split()).lower()
    for ch in "،,.؟?!:;\"'()[]{}":
        s = s.replace(ch, " ")
    return " ".join(s.split())


def mb_repeat_groups(threshold=0.82, st=None):
    """مجموعات الغلطات اللي بتتكرر بنفس المعنى (نص متشابه)."""
    import difflib

    st = st or load()
    bank = [i for i in (st.get("mistake_bank") or []) if isinstance(i, dict)]
    items = []
    for i, it in enumerate(bank):
        norm = _norm_mistake(it.get("what"))
        if len(norm) < 4:
            continue
        items.append({"i": i, "norm": norm, "sid": str(it.get("sid") or ""),
                      "what": str(it.get("what") or ""), "d": str(it.get("d") or ""),
                      "fixed": str(it.get("fixed") or "")})
    used = set()
    groups = []
    for a in range(len(items)):
        if a in used:
            continue
        group = [a]
        for b in range(a + 1, len(items)):
            if b in used:
                continue
            ratio = difflib.SequenceMatcher(None, items[a]["norm"], items[b]["norm"]).ratio()
            if ratio >= float(threshold):
                group.append(b)
        if len(group) > 1:
            used.update(group)
            groups.append([items[x] for x in group])
    groups.sort(key=lambda g: (-len(g), g[0]["d"]))
    return groups


def mb_repeat_text(threshold=0.82, st=None):
    st = st or load()
    groups = mb_repeat_groups(threshold, st)
    lines = ["🔁 <b>غلطات بتتكرر عندك</b>", ""]
    if not groups:
        lines.append("مفيش غلطات متشابهة متكررة 👌")
        lines.append("<i>بنك غلطاتك: /mb</i>")
        return "\n".join(lines)
    open_n = 0
    for gi, g in enumerate(groups, 1):
        sec = section(g[0]["sid"]) or {}
        opened = [x for x in g if not x["fixed"]]
        if opened:
            open_n += 1
        lines.append("<b>%d.</b> %s — %d مرة %s" % (
            gi, sec.get("n") or g[0]["sid"], len(g),
            "(لسه مفتوحة)" if opened else "(اتقفلت)"))
        for x in g[:3]:
            lines.append("   • %s" % _clip(x["what"], 60))
        if len(g) > 3:
            lines.append("   و<b>%d</b> كمان." % (len(g) - 3))
    lines.append("")
    lines.append("عندك <b>%d</b> غلطة بتتكرر — دي أول حاجة تصلحها." % len(groups))
    lines.append("<i>اقفلها: /mbfixall أو /mbdel رقم</i>")
    return "\n".join(lines)


# ------------------------------------------------------------------ ورقة خطتك (دورة ١٥٨)
def plan_sheet_txt(st=None):
    """ورقة خطة النهارده وبكرة — للطباعة."""
    st = load() if st is None else st
    done, total, pct = overall(st)
    plan = plan_items(5, st)
    exams = exam_rows(st)
    out = ["خطتي", "=" * 24, "التاريخ: %s" % today(),
           "الإنجاز الكلي: %d%% (%d/%d)" % (pct, done, total), ""]
    if exams:
        near = exams[0]
        out.append("أقرب امتحان: %s — بعد %d يوم (%s)" % (
            near["n"], int(near["days"]), str(near["date"])[:10]))
    out.append("")
    out.append("— خطة النهارده —")
    if plan:
        for i, (sid, _idx, title) in enumerate(plan, 1):
            sec = section(sid) or {}
            out.append("  [ ] %d) %s — %s" % (i, sec.get("n") or sid, title))
    else:
        out.append("  (كل الملفات خلصت)")
    out.append("")
    review = review_items(5, st)
    if review:
        out.append("— مراجعة مستحقة —")
        for sid, _idx, title in review:
            sec = section(sid) or {}
            out.append("  [ ] %s — %s" % (sec.get("n") or sid, title))
        out.append("")
    lessons = class_prep_rows(now_local().date() + dt.timedelta(days=1), st)
    if lessons:
        out.append("— حصص بكرة —")
        for r in lessons:
            out.append("  الحصة %d: %s" % (r["p"], r["n"]))
        out.append("")
    out.append("(بعد ما تخلص ملف: /plan وعلّم عليه)")
    return ("\n".join(out) + "\n").encode("utf-8")


# ------------------------------------------------------------------ تاريخ صفحات كتابك (دورة ١٥٨)
def book_history_rows(index, st=None):
    """سجل تحديثات كتاب: كل مرة حدّثت الصفحة."""
    st = st or load()
    books = st.get("books") or []
    try:
        want = int(str(index).strip())
    except (TypeError, ValueError):
        return None, "اكتب رقم الكتاب: <code>/bookhistory 1</code>"
    if want < 1 or want > len(books):
        return None, "مفيش كتاب رقم %d — شوف القائمة: /books" % want
    name = str((books[want - 1] or {}).get("name") or "")
    rows = [r for r in (st.get("book_log") or [])
            if isinstance(r, dict) and str(r.get("name") or "") == name]
    return {"name": name, "rows": rows}, ""


def book_history_text(index, st=None):
    data, err = book_history_rows(index, st)
    if err:
        return err
    rows = data["rows"]
    lines = ["📈 <b>تاريخ «%s»</b>" % _clip(data["name"], 40), ""]
    if not rows:
        lines.append("مفيش تحديثات مسجلة لسه.")
        lines.append("")
        lines.append("<i>حدّث صفحتك: <code>/book %s 45</code></i>" % index)
        return "\n".join(lines)
    prev = None
    for r in rows[-10:]:
        page = int(r.get("page") or 0)
        if prev is None:
            lines.append("%s · صفحة %d" % (str(r.get("d") or ""), page))
        else:
            diff = page - prev
            lines.append("%s · صفحة %d (%+d)" % (str(r.get("d") or ""), page, diff))
        prev = page
    first = int(rows[0].get("page") or 0)
    last = int(rows[-1].get("page") or 0)
    days = len({str(r.get("d") or "") for r in rows})
    lines.append("")
    lines.append("من صفحة %d لصفحة %d في %d يوم تحديث." % (first, last, max(1, days)))
    if days and last > first:
        lines.append("متوسط: <b>%g</b> صفحة في يوم المذاكرة." % round((last - first) / float(days), 1))
    return "\n".join(lines)


# ------------------------------------------------------------------ ملاحظات المدرس (دورة ١٥٩)
def tnote_add(sid, text, st=None):
    """يسجل حاجة المدرس قالها وركّز عليها."""
    st = load() if st is None else st
    sid = (sid or "").strip()
    sec = section(sid)
    if not sec:
        return False, "المادة «%s» مش موجودة. شوف المواد: /board" % sid
    body = " ".join(str(text or "").split())[:240]
    if len(body) < 3:
        return False, "اكتب اللي المدرس قاله: <code>/tnote fiqh ركز على أحكام السهو</code>"
    rows = st.setdefault("teacher_notes", [])
    rows.append({"d": today(), "sid": sid, "t": body})
    save(st)
    return True, "🗣 اتسجلت في %s (عندك %d ملاحظة)." % (
        sec.get("n") or sid, len([r for r in rows if isinstance(r, dict)
                                  and str(r.get("sid") or "") == sid]))


def tnote_rows(sid=None, st=None, limit=10):
    st = st or load()
    rows = [r for r in (st.get("teacher_notes") or []) if isinstance(r, dict)]
    if sid:
        rows = [r for r in rows if str(r.get("sid") or "") == str(sid)]
    rows.sort(key=lambda r: str(r.get("d") or ""), reverse=True)
    return rows[:int(limit)]


def tnotes_text(sid=None, st=None):
    st = st or load()
    head = "🗣 <b>ملاحظات المدرس</b>"
    if sid:
        sec = section(str(sid)) or {}
        head += " — %s" % (sec.get("n") or sid)
    rows = tnote_rows(sid, st)
    lines = [head, ""]
    if not rows:
        lines.append("مفيش ملاحظات مسجلة.")
        lines.append("")
        lines.append("سجّل: <code>/tnote fiqh ركز على أحكام السهو</code>")
        return "\n".join(lines)
    for i, r in enumerate(rows, 1):
        sec = section(str(r.get("sid") or "")) or {}
        lines.append("<b>%d.</b> %s" % (i, _clip(str(r.get("t") or ""), 80)))
        lines.append("   %s · %s" % (sec.get("n") or r.get("sid"), str(r.get("d") or "")))
    lines.append("")
    lines.append("عندك <b>%d</b> ملاحظة." % len(rows))
    return "\n".join(lines)


def tnotes_before_class(st=None):
    """ملاحظات المدرس لمادة حصتها قريبة."""
    st = st or load()
    out = []
    for sid in {str(r.get("sid") or "") for r in class_rows(st)}:
        step = next_class_day(sid, st)
        if step is None or step > 2:
            continue
        notes = tnote_rows(sid, st, 3)
        if not notes:
            continue
        out.append({"sid": sid, "n": (section(sid) or {}).get("n") or sid,
                    "step": step, "notes": notes})
    out.sort(key=lambda r: r["step"])
    return out


# ------------------------------------------------------------------ قفل كذا سؤال (دورة ١٥٩)
def doubts_done_many(blob, st=None):
    """يقفل كذا سؤال مرة واحدة: /doubtsdone 1,3,5."""
    st = load() if st is None else st
    parts = [p.strip() for p in str(blob or "").replace("،", ",").replace(" ", ",").split(",")
             if p.strip()]
    nums = []
    for p in parts:
        try:
            nums.append(int(p))
        except (TypeError, ValueError):
            continue
    if not nums:
        return False, "اكتب أرقام الأسئلة: <code>/doubtsdone 1,3</code>"
    rows = [r for r in (st.get("doubts") or []) if isinstance(r, dict) and not r.get("done")]
    closed, skipped = [], []
    for n in sorted(set(nums)):
        if n < 1 or n > len(rows):
            skipped.append(n)
            continue
        target = rows[n - 1]
        for r in st.get("doubts") or []:
            if r is target:
                r["done"] = today()
                closed.append(_clip(str(r.get("q") or ""), 40))
                break
    if not closed:
        return False, "مفيش أرقام صح — شوف القائمة: /doubts"
    save(st)
    msg = "✅ اتقفلوا <b>%d</b> سؤال." % len(closed)
    if skipped:
        msg += "\n⚠️ أرقام مش موجودة: %s" % ", ".join(str(x) for x in skipped[:5])
    return True, msg


# ------------------------------------------------------------------ ملف تحضير الامتحان (دورة ١٦٠)
def exam_pack_txt(sid, st=None):
    """ملف واحد فيه كل حاجة عن مادة قبل امتحانها."""
    st = load() if st is None else st
    sid = str(sid or "").strip()
    sec = section(sid)
    if not sec:
        return None, "المادة «%s» مش موجودة. شوف المواد: /board" % sid
    name = sec.get("n") or sid
    out = ["ملف تحضير: %s" % name, "=" * 28, "التاريخ: %s" % today(), ""]

    # الامتحان
    ex = [r for r in exam_rows(st) if r["k"] == sid]
    if ex:
        out.append("الامتحان: %s — بعد %d يوم" % (str(ex[0]["date"])[:10], int(ex[0]["days"])))
    else:
        out.append("الامتحان: مش محدد (حدده: /exam %s 2027-01-10)" % sid)

    # الهدف وآخر الدرجات
    target = (st.get("targets") or {}).get(sid)
    if target:
        out.append("هدفك في المادة: %s%%" % target)
    grades = [g for g in ((st.get("grades") or {}).get(sid) or []) if isinstance(g, dict)]
    if grades:
        last = grades[-1]
        try:
            pct = int(round(100.0 * float(last.get("s") or 0) / max(1.0, float(last.get("m") or 1))))
        except (TypeError, ValueError):
            pct = 0
        out.append("آخر درجة: %g/%g (%d%%) — %s" % (
            float(last.get("s") or 0), float(last.get("m") or 1), pct, str(last.get("d") or "")))

    # الملفات الفاضلة
    left = _left_files(sid, st)
    out.append("")
    out.append("— الملفات —")
    if left:
        out.append("فاضل %d ملف:" % left)
        n = 0
        for title in file_titles(sid):
            v = (st.get("items") or {}).get(key(sid, title)) or {}
            if isinstance(v, dict) and v.get("done"):
                continue
            n += 1
            if n > 12:
                out.append("  ...")
                break
            out.append("  [ ] %s" % title)
    else:
        out.append("كل الملفات خلصت ✅")

    # المواضيع الضعيفة
    topics = ((st.get("topics") or {}).get(sid) or {})
    weak = [(k, v.get("c")) for k, v in topics.items()
            if isinstance(v, dict) and int(v.get("c") or 0) <= 2]
    if weak:
        out.append("")
        out.append("— مواضيع ثقتك فيها ضعيفة —")
        for k, c in weak[:8]:
            out.append("  • %s (ثقة %s/5)" % (k, c))

    # الغلطات المفتوحة
    bank = [i for i in (st.get("mistake_bank") or [])
            if isinstance(i, dict) and str(i.get("sid") or "") == sid and not i.get("fixed")]
    if bank:
        out.append("")
        out.append("— غلطات مفتوحة (%d) —" % len(bank))
        for it in bank[:10]:
            out.append("  • %s" % str(it.get("what") or ""))

    # الأسئلة
    doubts = [d for d in (st.get("doubts") or [])
              if isinstance(d, dict) and str(d.get("sid") or "") == sid and not d.get("done")]
    if doubts:
        out.append("")
        out.append("— أسئلة للمدرس (%d) —" % len(doubts))
        for d in doubts[:8]:
            out.append("  • %s" % str(d.get("q") or ""))

    # ملاحظات المدرس
    tnotes = tnote_rows(sid, st, 6)
    if tnotes:
        out.append("")
        out.append("— كلام المدرس —")
        for r in tnotes:
            out.append("  • %s (%s)" % (str(r.get("t") or ""), str(r.get("d") or "")))

    # الكتب
    books = [b for b in book_rows(st) if str(b.get("sid") or "") == sid]
    if books:
        out.append("")
        out.append("— كتب المادة —")
        for b in books:
            _d, pace, bl, eta = _book_pace(b)
            out.append("  • %s: صفحة %d من %d · فاضل %d" % (
                str(b.get("name") or ""), int(b.get("page") or 0),
                int(b.get("pages") or 0), bl))

    out.append("")
    out.append("(خطة المادة: /plan · أضعف المستويات: /weaknotes · الامتحانات: /exams)")
    return ("\n".join(out) + "\n").encode("utf-8"), ""


# ------------------------------------------------------------------ مسح ملاحظة مدرس (دورة ١٦٠)
def tnote_del(index, st=None):
    st = load() if st is None else st
    rows = tnote_rows(None, st, 1000)
    try:
        want = int(str(index).strip())
    except (TypeError, ValueError):
        return False, "اكتب رقم الملاحظة من <code>/tnotes</code>: <code>/tnotedel 1</code>"
    if want < 1 or want > len(rows):
        return False, "مفيش ملاحظة رقم %d — شوف القائمة: /tnotes" % want
    target = rows[want - 1]
    allrows = st.get("teacher_notes") or []
    for pos, r in enumerate(allrows):
        if r is target:
            allrows.pop(pos)
            break
    else:
        for pos, r in enumerate(allrows):
            if (isinstance(r, dict) and str(r.get("t") or "") == str(target.get("t") or "")
                    and str(r.get("d") or "") == str(target.get("d") or "")):
                allrows.pop(pos)
                break
    st["teacher_notes"] = allrows
    save(st)
    return True, "🗑 اتشالت: «%s»" % _clip(str(target.get("t") or ""), 50)


# ------------------------------------------------------------------ سرعة كتبك (دورة ١٦١)
def book_speed_rows(st=None):
    """لكل كتاب: كام صفحة في يوم المذاكرة، وإمتى خلص."""
    st = st or load()
    out = []
    for i, b in enumerate(book_rows(st), 1):
        name = str(b.get("name") or "")
        log = [r for r in (st.get("book_log") or [])
               if isinstance(r, dict) and str(r.get("name") or "") == name]
        pages = int(b.get("pages") or 0)
        page = int(b.get("page") or 0)
        days = len({str(r.get("d") or "") for r in log})
        first = int(log[0].get("page") or 0) if log else 0
        moved = max(0, page - first)
        speed = round(moved / float(max(1, days)), 1) if days else 0.0
        left = max(0, pages - page)
        eta = int(-(-left // speed)) if speed > 0 else 0
        out.append({"i": i, "name": name, "page": page, "pages": pages,
                    "days": days, "speed": speed, "left": left, "eta": eta,
                    "sid": str(b.get("sid") or "")})
    return out


def book_speed_text(st=None):
    st = st or load()
    rows = book_speed_rows(st)
    lines = ["⚡ <b>سرعة كتبك</b>", ""]
    if not rows:
        lines.append("مفيش كتب مسجلة.")
        lines.append("")
        lines.append("ضيف كتاب: <code>/book add fiqh الفقه الميسر 120</code>")
        return "\n".join(lines)
    for r in rows:
        sec = section(r["sid"]) or {}
        lines.append("<b>%d. %s</b> — %s" % (r["i"], _clip(r["name"], 35),
                                             sec.get("n") or r["sid"]))
        if not r["days"]:
            lines.append("   لسه ما حدّثتش صفحتك — /book %d 10" % r["i"])
            continue
        lines.append("   %g صفحة/يوم في %d يوم · فاضل %d" % (r["speed"], r["days"], r["left"]))
        if r["left"] and r["eta"]:
            lines.append("   تخلص في <b>%d</b> يوم بالسرعة دي." % r["eta"])
    done = [r for r in rows if not r["left"]]
    if done:
        lines.append("")
        lines.append("🎉 خلّصت: %s" % "، ".join(_clip(r["name"], 25) for r in done))
    slow = [r for r in rows if r["days"] and r["left"] and r["speed"] < 2]
    if slow:
        lines.append("")
        lines.append("⚠️ بطيء في: %s — جرّب تقرا ٣ صفحات في اليوم."
                     % "، ".join(_clip(r["name"], 25) for r in slow[:3]))
    return "\n".join(lines)


# ------------------------------------------------------------------ بحث في كلام المدرس (دورة ١٦١)
def tnote_find(query, st=None, limit=10):
    st = st or load()
    q = " ".join(str(query or "").split()).lower()
    if len(q) < 2:
        return [], "اكتب كلمة تدوّر عليها: <code>/tnotefind سهو</code>"
    out = []
    for r in tnote_rows(None, st, 1000):
        body = str(r.get("t") or "")
        sec = section(str(r.get("sid") or "")) or {}
        name = sec.get("n") or str(r.get("sid") or "")
        if q in body.lower() or q in name.lower():
            out.append({"t": body, "n": name, "d": str(r.get("d") or "")})
    return out[:int(limit)], ""


def tnote_find_text(query, st=None):
    rows, err = tnote_find(query, st)
    if err:
        return err
    lines = ["🔍 <b>كلام المدرس فيه «%s»</b>" % _clip(str(query).strip(), 30), ""]
    if not rows:
        lines.append("مفيش ملاحظة فيها الكلمة دي.")
        lines.append("")
        lines.append("<i>كل الملاحظات: /tnotes</i>")
        return "\n".join(lines)
    for i, r in enumerate(rows, 1):
        lines.append("<b>%d.</b> %s" % (i, _clip(r["t"], 80)))
        lines.append("   %s · %s" % (r["n"], r["d"]))
    lines.append("")
    lines.append("لقيت <b>%d</b> ملاحظة." % len(rows))
    return "\n".join(lines)


# ------------------------------------------------------------------ ورقة كلام المدرس (دورة ١٦٢)
def tnotes_sheet_txt(st=None):
    """ورقة ملاحظات المدرس مرتّبة بالمادة وأقرب حصة — للطباعة."""
    st = load() if st is None else st
    rows = tnote_rows(None, st, 200)
    out = ["كلام المدرس — ملاحظاتي", "=" * 26, "التاريخ: %s" % today(),
           "عدد الملاحظات: %d" % len(rows), ""]
    if not rows:
        out.append("مفيش ملاحظات مسجلة.")
        return ("\n".join(out) + "\n").encode("utf-8")
    by_subject = {}
    for r in rows:
        by_subject.setdefault(str(r.get("sid") or ""), []).append(r)

    def _order(sid):
        step = next_class_day(sid, st)
        return (step is None, step or 0, sid)

    for sid in sorted(by_subject, key=_order):
        sec = section(sid) or {}
        step = next_class_day(sid, st)
        if step is None:
            when = "مفيش حصة في الجدول"
        elif step == 0:
            when = "الحصة النهارده"
        elif step == 1:
            when = "الحصة بكرة"
        else:
            when = "الحصة بعد %d يوم" % step
        out.append("")
        out.append("— %s (%s) —" % (sec.get("n") or sid, when))
        for r in by_subject[sid]:
            out.append("  • %s   [%s]" % (str(r.get("t") or ""), str(r.get("d") or "")))
    out.append("")
    out.append("(زوّد ملاحظة: /tnote fiqh النص)")
    return ("\n".join(out) + "\n").encode("utf-8")


# ------------------------------------------------------------------ حصيلة أسئلتك (دورة ١٦٢)
def doubt_stats(st=None):
    st = st or load()
    rows = [r for r in (st.get("doubts") or []) if isinstance(r, dict)]
    today_d = now_local().date()
    open_rows, closed = [], 0
    ages = []
    by_subject = {}
    for r in rows:
        sid = str(r.get("sid") or "")
        sec = section(sid) or {}
        name = sec.get("n") or sid
        if r.get("done"):
            closed += 1
            continue
        open_rows.append(r)
        by_subject[name] = by_subject.get(name, 0) + 1
        d = str(r.get("d") or "")
        try:
            ages.append(max(0, (today_d - dt.date.fromisoformat(d)).days))
        except (TypeError, ValueError):
            continue
    return {"total": len(rows), "open": len(open_rows), "closed": closed,
            "avg_age": round(sum(ages) / float(len(ages)), 1) if ages else 0.0,
            "oldest": max(ages) if ages else 0, "by_subject": by_subject}


def doubt_stats_text(st=None):
    st = st or load()
    s = doubt_stats(st)
    lines = ["📊 <b>حصيلة أسئلتك للمدرس</b>", ""]
    if not s["total"]:
        lines.append("مسجلتش أي سؤال لسه.")
        lines.append("")
        lines.append("سجّل: <code>/doubt fiqh إزاي أحسب نصيب الأم؟</code>")
        return "\n".join(lines)
    lines.append("سجلت <b>%d</b> سؤال · قفلت <b>%d</b> · فاضل <b>%d</b>."
                 % (s["total"], s["closed"], s["open"]))
    if s["open"]:
        lines.append("متوسط عمر السؤال المفتوح: <b>%g</b> يوم · الأقدم: <b>%d</b> يوم."
                     % (s["avg_age"], s["oldest"]))
        lines.append("")
        lines.append("<b>لكل مادة:</b>")
        for name, n in sorted(s["by_subject"].items(), key=lambda kv: -kv[1])[:6]:
            lines.append("  • %s — <b>%d</b> سؤال مفتوح" % (name, n))
        if s["oldest"] >= 7:
            lines.append("")
            lines.append("⏳ عندك سؤال مستني من <b>%d</b> يوم — شوفه: /doubtstale" % s["oldest"])
    else:
        lines.append("")
        lines.append("كل أسئلتك اتقفلت 👌")
    return "\n".join(lines)


# ------------------------------------------------------------------ كتب وقفت فيها (دورة ١٦٣)
def book_gap_rows(days=7, st=None):
    """كتب لسه فاضلة ومحدّثتهاش من كام يوم."""
    st = st or load()
    days = max(1, int(days))
    today_d = now_local().date()
    out = []
    for i, b in enumerate(book_rows(st), 1):
        pages = int(b.get("pages") or 0)
        page = int(b.get("page") or 0)
        left = max(0, pages - page)
        if not left:
            continue
        upd = str(b.get("upd") or b.get("d") or "")[:10]
        try:
            gap = (today_d - dt.date.fromisoformat(upd)).days
        except (TypeError, ValueError):
            gap = days
        out.append({"i": i, "name": str(b.get("name") or ""),
                    "sid": str(b.get("sid") or ""), "left": left, "gap": gap})
    out.sort(key=lambda r: -r["gap"])
    return [r for r in out if r["gap"] >= days]


def book_gap_text(days=7, st=None):
    st = st or load()
    days = max(1, min(120, int(days)))
    rows = book_gap_rows(days, st)
    lines = ["⏸ <b>كتب وقفت فيها — أكتر من %d يوم</b>" % days, ""]
    if not rows:
        lines.append("مفيش كتب واقفة 👌")
        lines.append("<i>كتبك: /books</i>")
        return "\n".join(lines)
    for r in rows:
        sec = section(r["sid"]) or {}
        lines.append("• <b>%s</b> — %s" % (_clip(r["name"], 35), sec.get("n") or r["sid"]))
        lines.append("   فاضل %d صفحة · آخر تحديث من <b>%d</b> يوم" % (r["left"], r["gap"]))
    lines.append("")
    lines.append("عندك <b>%d</b> كتاب واقف — ابدأ بواحد بس: <code>/book %d 5</code>"
                 % (len(rows), rows[0]["i"]))
    return "\n".join(lines)


# ------------------------------------------------------------------ ورقة بنك الغلطات (دورة ١٦٣)
def mb_sheet_txt(st=None):
    """ورقة غلطاتك المفتوحة مرتّبة بالمادة — للطباعة."""
    st = load() if st is None else st
    bank = [i for i in (st.get("mistake_bank") or [])
            if isinstance(i, dict) and not i.get("fixed")]
    out = ["بنك غلطاتي المفتوحة", "=" * 24, "التاريخ: %s" % today(),
           "عدد الغلطات: %d" % len(bank), ""]
    if not bank:
        out.append("مفيش غلطات مفتوحة ✅")
        return ("\n".join(out) + "\n").encode("utf-8")
    by_subject = {}
    for it in bank:
        by_subject.setdefault(str(it.get("sid") or ""), []).append(it)
    n = 0
    for sid in sorted(by_subject):
        sec = section(sid) or {}
        out.append("")
        out.append("— %s (%d) —" % (sec.get("n") or sid, len(by_subject[sid])))
        for it in by_subject[sid]:
            n += 1
            out.append("  [ ] %d) %s" % (n, str(it.get("what") or "")))
            why = str(it.get("why") or "").strip()
            if why:
                out.append("        السبب: %s" % why)
            out.append("        تاريخها: %s" % str(it.get("d") or ""))
    out.append("")
    out.append("(بعد ما تصلحها: /mbdel رقم أو /mbfixall)")
    return ("\n".join(out) + "\n").encode("utf-8")


# ------------------------------------------------------------------ هدف الصفحات (دورة ١٦٤)
def book_pages_today(st=None):
    """كام صفحة اتقدمت النهارده في كل كتبك (من سجل الصفحات)."""
    st = st or load()
    day = today()
    total = 0
    for b in book_rows(st):
        name = str(b.get("name") or "")
        log = [r for r in (st.get("book_log") or [])
               if isinstance(r, dict) and str(r.get("name") or "") == name]
        todays = [int(r.get("page") or 0) for r in log if str(r.get("d") or "") == day]
        if not todays:
            continue
        before = [int(r.get("page") or 0) for r in log if str(r.get("d") or "") < day]
        base = max(before) if before else 0
        total += max(0, max(todays) - base)
    return total


def set_book_goal(pages, st=None):
    own = st is None
    st = st or load()
    try:
        n = int(str(pages).strip())
    except (TypeError, ValueError):
        return False, "اكتب عدد الصفحات: <code>/bookgoal 10</code>"
    if n < 0 or n > 500:
        return False, "الهدف من ٠ لـ ٥٠٠ صفحة في اليوم."
    st["book_goal"] = n
    save(st)
    if not n:
        return True, "اتلغى هدف الصفحات اليومي."
    return True, "🎯 هدفك بقى <b>%d</b> صفحة في اليوم." % n


def book_goal_text(st=None):
    st = st or load()
    goal = int(st.get("book_goal") or 0)
    done = book_pages_today(st)
    lines = ["📄 <b>هدف الصفحات اليومي</b>", ""]
    if not goal:
        lines.append("مفيش هدف لسه.")
        lines.append("")
        lines.append("حدده: <code>/bookgoal 10</code> — ١٠ صفحات في اليوم.")
        lines.append("النهارده اتقدمت <b>%d</b> صفحة." % done)
        return "\n".join(lines)
    pct = int(round(100.0 * done / max(1, goal)))
    filled = min(10, int(round(pct / 10.0)))
    bar = "█" * filled + "░" * (10 - filled)
    lines.append("%s <b>%d%%</b> — %d من %d صفحة" % (bar, pct, done, goal))
    lines.append("")
    if done >= goal:
        lines.append("خلصت هدفك النهارده ✅")
    else:
        lines.append("فاضل <b>%d</b> صفحة." % (goal - done))
        lines.append("<i>حدّث صفحتك: /books · أو اقرا وقوللي: /book 1 45</i>")
    return "\n".join(lines)


# ------------------------------------------------------------------ كلام المدرس الأسبوع ده (دورة ١٦٤)
def tnote_week_rows(days=7, st=None):
    st = st or load()
    days = max(1, int(days))
    start = (now_local().date() - dt.timedelta(days=days - 1)).isoformat()
    rows = [r for r in tnote_rows(None, st, 1000) if str(r.get("d") or "") >= start]
    return rows


def tnote_week_text(days=7, st=None):
    st = st or load()
    days = max(1, min(60, int(days)))
    rows = tnote_week_rows(days, st)
    lines = ["🗣 <b>كلام المدرس — آخر %d يوم</b>" % days, ""]
    if not rows:
        lines.append("مفيش ملاحظات جديدة.")
        lines.append("")
        lines.append("سجّل: <code>/tnote fiqh ركز على السهو</code>")
        return "\n".join(lines)
    by_subject = {}
    for r in rows:
        by_subject.setdefault(str(r.get("sid") or ""), []).append(r)
    for sid, items in sorted(by_subject.items(), key=lambda kv: -len(kv[1])):
        sec = section(sid) or {}
        lines.append("<b>%s</b> (%d):" % (sec.get("n") or sid, len(items)))
        for it in items[:4]:
            lines.append("  • %s" % _clip(str(it.get("t") or ""), 70))
    lines.append("")
    lines.append("جديد: <b>%d</b> ملاحظة في %d مادة." % (len(rows), len(by_subject)))
    lines.append("<i>الورقة للطباعة: /tnotesheet</i>")
    return "\n".join(lines)


# ------------------------------------------------------------------ سلسلة القراءة (دورة ١٦٥)
def book_streak(st=None):
    """أيام ورا بعض حدّثت فيها صفحة في أي كتاب."""
    st = st or load()
    days = {str(r.get("d") or "") for r in (st.get("book_log") or []) if isinstance(r, dict)}
    days = {d for d in days if d}
    if not days:
        return {"cur": 0, "best": 0, "last": ""}
    base = now_local().date()
    cur = 0
    d = base
    if d.isoformat() not in days:
        d = base - dt.timedelta(days=1)
    while d.isoformat() in days:
        cur += 1
        d = d - dt.timedelta(days=1)
    best, run, prev = 0, 0, None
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
    return {"cur": cur, "best": max(best, cur), "last": max(days)}


def book_streak_text(st=None):
    st = st or load()
    s = book_streak(st)
    lines = ["🔥 <b>سلسلة القراءة</b>", ""]
    if not s["cur"] and not s["best"]:
        lines.append("لسه ما حدّثتش صفحة في أي كتاب.")
        lines.append("")
        lines.append("ابدأ: <code>/book 1 5</code> — ٥ صفحات النهارده.")
        return "\n".join(lines)
    lines.append("سلسلتك دلوقتي: <b>%d</b> يوم." % s["cur"])
    lines.append("أطول سلسلة: <b>%d</b> يوم." % s["best"])
    lines.append("آخر يوم قرأت فيه: <b>%s</b>." % s["last"])
    lines.append("")
    if s["cur"]:
        lines.append("كمّل النهارده: <code>/books</code> وحدّث صفحتك.")
    else:
        lines.append("السلسلة اتكسرت — ٣ صفحات النهارده تكفي للبداية.")
    return "\n".join(lines)


# ------------------------------------------------------------------ غلطات صلحتها الأسبوع ده (دورة ١٦٥)
def mb_fixed_rows(days=7, st=None):
    st = st or load()
    days = max(1, int(days))
    start = (now_local().date() - dt.timedelta(days=days - 1)).isoformat()
    out = []
    for it in (st.get("mistake_bank") or []):
        if not isinstance(it, dict):
            continue
        fixed = str(it.get("fixed") or "")[:10]
        if not fixed or fixed < start:
            continue
        sec = section(str(it.get("sid") or "")) or {}
        out.append({"what": str(it.get("what") or ""), "d": fixed,
                    "n": sec.get("n") or str(it.get("sid") or "")})
    out.sort(key=lambda r: r["d"], reverse=True)
    return out


def mb_fixed_text(days=7, st=None):
    st = st or load()
    days = max(1, min(120, int(days)))
    rows = mb_fixed_rows(days, st)
    lines = ["✅ <b>غلطات صلحتها — آخر %d يوم</b>" % days, ""]
    if not rows:
        lines.append("مفيش غلطات اتقفلت في الفترة دي.")
        lines.append("")
        lines.append("<i>اقفل غلطة: /mbdel رقم · أو /mbfixall</i>")
        return "\n".join(lines)
    for r in rows[:12]:
        lines.append("• %s <i>(%s · %s)</i>" % (_clip(r["what"], 60), r["n"], r["d"]))
    lines.append("")
    lines.append("صلحت <b>%d</b> غلطة — كمّل." % len(rows))
    open_n = len([i for i in (st.get("mistake_bank") or [])
                  if isinstance(i, dict) and not i.get("fixed")])
    if open_n:
        lines.append("فاضل مفتوح: <b>%d</b> · /mb" % open_n)
    return "\n".join(lines)


# ------------------------------------------------------------------ حصيلة يومك (دورة ١٦٦)
def day_end_rows(st=None):
    """كل حاجة عملتها النهارده."""
    st = st or load()
    day = today()
    files = []
    for k, v in (st.get("items") or {}).items():
        if isinstance(v, dict) and str(v.get("done") or "")[:10] == day:
            files.append(str(k).split("::", 1)[-1])
    sessions = [r for r in (st.get("sessions_log") or [])
                if isinstance(r, dict) and str(r.get("ts") or "")[:10] == day]
    doubts = [r for r in (st.get("doubts") or [])
              if isinstance(r, dict) and str(r.get("done") or "")[:10] == day]
    fixed = [r for r in (st.get("mistake_bank") or [])
             if isinstance(r, dict) and str(r.get("fixed") or "")[:10] == day]
    notes = [r for r in (st.get("teacher_notes") or [])
             if isinstance(r, dict) and str(r.get("d") or "")[:10] == day]
    return {"day": day, "files": files,
            "minutes": int((st.get("minutes_by_day") or {}).get(day) or 0),
            "sessions": len(sessions),
            "doubts": len(doubts), "fixed": len(fixed),
            "tnotes": len(notes), "pages": book_pages_today(st)}


def day_end_text(st=None):
    st = st or load()
    d = day_end_rows(st)
    lines = ["🌇 <b>حصيلة النهارده — %s</b>" % d["day"], ""]
    did = 0
    if d["files"]:
        did += 1
        lines.append("📂 ملفات خلصتها: <b>%d</b> — %s" % (
            len(d["files"]), "، ".join(_clip(x, 22) for x in d["files"][:3])))
    if d["minutes"]:
        did += 1
        lines.append("⏱ دقايق مذاكرة: <b>%d</b> في %d جلسة" % (d["minutes"], d["sessions"]))
    elif d["sessions"]:
        did += 1
        lines.append("⏱ جلسات: <b>%d</b>" % d["sessions"])
    if d["pages"]:
        did += 1
        lines.append("📖 صفحات قرأتها: <b>%d</b>" % d["pages"])
    if d["fixed"]:
        did += 1
        lines.append("✅ غلطات صلحتها: <b>%d</b>" % d["fixed"])
    if d["doubts"]:
        did += 1
        lines.append("❓ أسئلة قفلتها: <b>%d</b>" % d["doubts"])
    if d["tnotes"]:
        did += 1
        lines.append("🗣 ملاحظات مدرس سجلتها: <b>%d</b>" % d["tnotes"])
    if not did:
        lines.append("لسه مفيش حاجة مسجلة النهارده.")
        lines.append("")
        lines.append("ابدأ بحاجة صغيرة: <code>/plan</code> أو <code>/focus 25</code>")
        return "\n".join(lines)
    lines.append("")
    lines.append("🔥 السلسلة: <b>%d</b> يوم · ⚡ %d XP" % (
        int(st.get("streak") or 0), int(st.get("xp") or 0)))
    nx = next_class(st)
    if nx:
        sec = section(nx["sid"]) or {}
        when = "النهارده" if nx["step"] == 0 else ("بكرة" if nx["step"] == 1 else
                                                  "بعد %d يوم" % nx["step"])
        lines.append("⏭ أول حصة: <b>%s</b> %s (الحصة %d)" % (
            sec.get("n") or nx["sid"], when, nx["p"]))
    lines.append("")
    lines.append("<i>قفل يومك: /night · حصيلة الأسبوع: /weekstats</i>")
    return "\n".join(lines)


# ------------------------------------------------------------------ تحضير خطة النهارده (دورة ١٦٦)
def plan_prep_rows(st=None, n=5):
    """كل ملف في خطة النهارده وإيه اللي عليه قبل ما تبدأ."""
    st = st or load()
    out = []
    for sid, _idx, title in plan_items(n, st):
        sec = section(sid) or {}
        note = str((st.get("notes") or {}).get(key(sid, title)) or "").strip()
        doubts = [d for d in (st.get("doubts") or [])
                  if isinstance(d, dict) and str(d.get("sid") or "") == sid and not d.get("done")]
        tnotes = tnote_rows(sid, st, 3)
        books = [b for b in book_rows(st) if str(b.get("sid") or "") == sid]
        out.append({"sid": sid, "n": sec.get("n") or sid, "title": title,
                    "note": note, "doubts": len(doubts),
                    "tnotes": len(tnotes), "books": len(books)})
    return out


def plan_prep_text(st=None):
    st = st or load()
    rows = plan_prep_rows(st)
    lines = ["🧭 <b>تحضير خطة النهارده</b>", ""]
    if not rows:
        lines.append("خطتك فاضية — كل الملفات خلصت ✅")
        lines.append("")
        lines.append("<i>خطة جديدة: /planauto</i>")
        return "\n".join(lines)
    for i, r in enumerate(rows, 1):
        bits = []
        if r["note"]:
            bits.append("عليه ملاحظة")
        if r["doubts"]:
            bits.append("%d سؤال" % r["doubts"])
        if r["tnotes"]:
            bits.append("%d كلام مدرس" % r["tnotes"])
        if r["books"]:
            bits.append("%d كتاب" % r["books"])
        lines.append("<b>%d. %s</b> — %s" % (i, r["n"], _clip(r["title"], 40)))
        lines.append("   %s" % (" · ".join(bits) if bits else "مفيش حاجة عليه — ابدأ فيه"))
    first = rows[0]
    lines.append("")
    lines.append("ابدأ بـ <b>%s — %s</b>." % (first["n"], _clip(first["title"], 34)))
    lines.append("<i>افتح الملف: /plan · كلام المدرس: /tnoteweek</i>")
    return "\n".join(lines)


def help_text(st=None):
    st = load() if st is None else st
    lines = ["📖 <b>دليل الأوامر</b>", ""]
    for title, rows in HELP_GROUPS:
        lines.append("<b>%s</b>" % title)
        for cmd, what in rows:
            lines.append("• <code>%s</code> — %s" % (cmd, what))
        lines.append("")
    lines.append("<i>اكتب أي أمر لوحده. في أوامر كتير بتقبل مادة: مثال "
                 "<code>/itemhistory fiqh</code>.</i>")
    return "\n".join(lines)


# ------------------------------------------------------------------ هدف السلسلة
def set_streak_goal(days, st=None):
    st = st or load()
    try:
        days = int(days)
    except (TypeError, ValueError):
        return False, "اكتب رقم: /streakgoal 10"
    if days < 3 or days > 365:
        return False, "الهدف من ٣ لـ ٣٦٥ يوم."
    st["streak_goal"] = days
    save(st)
    return True, "🔥 هدف سلسلتك بقى <b>%d</b> يوم." % days


def streakgoal_text(st=None):
    st = load() if st is None else st
    goal = int(st.get("streak_goal") or 0)
    cur = int(st.get("streak") or 0)
    best = int(st.get("best_streak") or 0)
    lines = ["🔥 <b>هدف السلسلة</b>", ""]
    if not goal:
        lines.append("لسه محددتش هدف سلسلة.")
        lines.append("")
        lines.append("حدده: <code>/streakgoal 10</code> — ١٠ أيام ورا بعض.")
        if cur:
            lines.append("سلسلتك دلوقتي: <b>%d</b> يوم." % cur)
        return "\n".join(lines)
    pct = min(100, int(round(100.0 * cur / goal)))
    filled = int(round(10.0 * pct / 100))
    lines.append("%s <b>%d%%</b>" % ("█" * filled + "░" * (10 - filled), pct))
    lines.append("سلسلتك: <b>%d</b> من <b>%d</b> يوم." % (cur, goal))
    if cur >= goal:
        lines.append("")
        lines.append("🎉 وصلت هدفك! زوّده لو عايز تحدي أكبر: <code>/streakgoal %d</code>."
                     % (goal + 10))
    else:
        lines.append("فاضل <b>%d</b> يوم." % (goal - cur))
        lines.append("💡 أي نشاط في اليوم يحسب — حتى ملف واحد أو سؤال.")
    if best:
        lines.append("")
        lines.append("🏆 أفضل سلسلة ليك: <b>%d</b> يوم." % best)
    return "\n".join(lines)

def _esc(t):
    """تهريب بسيط لـ HTML."""
    return (str(t or "").replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;"))


# ------------------------------------------------------------------ هدف الصعب وملاحظات المواد الضعيفة
def set_hard_goal(n, st=None):
    """هدف أسبوعي لعدد الملفات الصعبة اللي تخلصها."""
    st = st or load()
    try:
        n = int(n)
    except (TypeError, ValueError):
        return False, "اكتب رقم: /hardgoal 3"
    if n < 1 or n > 50:
        return False, "الهدف من ١ لـ ٥٠ ملف."
    st["hard_goal_week"] = n
    save(st)
    return True, "😤 هدف الصعب الأسبوع ده: <b>%d</b> ملف." % n


def hard_goal_text(st=None):
    st = load() if st is None else st
    goal = int(st.get("hard_goal_week") or 0)
    hw = hard_week(7, st)
    done = len(hw["done"])
    lines = ["😤 <b>هدف الملفات الصعبة</b> — الأسبوع ده", ""]
    if goal <= 0:
        lines.append("مفيش هدف متظبط.")
        lines.append("")
        lines.append("حدده: <code>/hardgoal 3</code> — ٣ ملفات صعبة في الأسبوع.")
        lines.append("خلّصت الأسبوع ده: <b>%d</b>" % done)
        return "\n".join(lines)
    pct = min(100, int(round(100.0 * done / goal)))
    filled = int(round(10.0 * pct / 100))
    lines.append("%s <b>%d%%</b>" % ("█" * filled + "░" * (10 - filled), pct))
    lines.append("خلّصت <b>%d</b> من <b>%d</b> صعب." % (done, goal))
    left = max(0, goal - done)
    if left:
        lines.append("فاضل <b>%d</b> — شوفهم: <code>/hardweek</code>" % left)
    else:
        lines.append("🎉 وصلت هدفك — زوّده: <code>/hardgoal %d</code>" % (goal + 1))
    return "\n".join(lines)


def weak_notes(st=None, limit=5):
    """مواد درجاتها ضعيفة: كام ملف خلصته وكام ملاحظة كتبت."""
    st = load() if st is None else st
    out = []
    for sid, rows in (st.get("grades") or {}).items():
        pcts = []
        for r in (rows or []):
            if not isinstance(r, dict):
                continue
            try:
                m = float(r.get("m") or 0)
                sc = float(r.get("s") or 0)
            except (TypeError, ValueError):
                continue
            if m > 0:
                pcts.append(100.0 * sc / m)
        if not pcts:
            continue
        avg = sum(pcts) / len(pcts)
        if avg >= 70:
            continue
        done = noted = 0
        for s_id, _idx, item in all_items():
            if s_id != sid:
                continue
            rec = st["items"].get(key(s_id, item.get("t"))) or {}
            if not rec.get("done"):
                continue
            done += 1
            if get_note(s_id, item.get("t"), st):
                noted += 1
        sec = section(sid) or {}
        out.append({"sid": sid, "name": sec.get("n") or sec.get("t") or sid,
                    "avg": avg, "done": done, "noted": noted})
    out.sort(key=lambda r: r["avg"])
    return out[:int(limit)]


def weak_notes_text(st=None):
    st = load() if st is None else st
    rows = weak_notes(st)
    lines = ["📚 <b>موادك الضعيفة وملاحظاتها</b>", ""]
    if not rows:
        lines.append("مفيش مواد تحت ٧٠٪ — تمام ✅")
        lines.append("")
        lines.append("شوف ترتيب موادك: <code>/subjectrank</code>")
        return "\n".join(lines)
    for r in rows:
        gap = r["done"] - r["noted"]
        lines.append("• <b>%s</b> — متوسط %d%% · خلّصت %d ملف · فيهم %d ملاحظة"
                     % (_esc(r["name"]), int(round(r["avg"])), r["done"], r["noted"]))
        if gap > 0:
            lines.append("   ⚠️ %d ملف من غير ملاحظة — دي اللي بتتنسى في الامتحان." % gap)
    lines.append("")
    first = rows[0]
    lines.append("ابدأ: <code>/missnotes</code> أو <code>/target %s %d</code>"
                 % (first["sid"], int(min(95, first["avg"] + 10))))
    return "\n".join(lines)


# ------------------------------------------------------------------ أخطاء الأيام والهدف مع الوقت الباقي
def miss_days(days=14, st=None):
    """عدد الغلطات المسجلة كل يوم."""
    st = st or load()
    days = max(1, int(days))
    counts = {}
    for r in (st.get("misses") or []):
        if not isinstance(r, dict):
            continue
        d = str(r.get("d") or "")[:10]
        if d:
            counts[d] = counts.get(d, 0) + 1
    out = []
    for i in range(days - 1, -1, -1):
        day = (dt.date.fromisoformat(today()) - dt.timedelta(days=i)).isoformat()
        out.append({"d": day, "n": counts.get(day, 0)})
    return out


def miss_days_text(days=14, st=None):
    st = load() if st is None else st
    rows = miss_days(days, st)
    total = sum(r["n"] for r in rows)
    lines = ["📝 <b>غلطاتك يوم بيوم</b> — آخر %d يوم" % int(days), ""]
    if not total:
        lines.append("مفيش غلطات مسجلة في الفترة دي ✅")
        lines.append("")
        lines.append("سجّل: <code>/miss fiqh غفلة</code>")
        return "\n".join(lines)
    peak = max(r["n"] for r in rows) or 1
    for r in rows:
        if not r["n"] and int(days) > 7:
            continue
        bars = int(round(8.0 * r["n"] / peak))
        lines.append("• %s %s <b>%d</b>" % (r["d"][5:], "█" * bars or "—", r["n"]))
    active = len([r for r in rows if r["n"]])
    lines.append("")
    lines.append("الإجمالي: <b>%d</b> غلطة في <b>%d</b> يوم" % (total, active))
    if active and total / float(active) >= 2:
        lines.append("💡 معدلك غلطتين في اليوم اللي بتذاكر فيه — ابدأ تسجل الأسباب: <code>/missplan</code>")
    return "\n".join(lines)


def target_time(st=None):
    """لكل مادة ليها هدف: الدرجة المطلوبة والوقت الباقي للامتحان."""
    st = st or load()
    exams = {r["k"]: r for r in exam_rows(st)}
    out = []
    for sid, pct in (st.get("targets") or {}).items():
        res = target_needed(sid, st) or {}
        sec = section(sid) or {}
        exam = exams.get(sid)
        out.append({"sid": sid, "name": sec.get("n") or sec.get("t") or sid,
                    "target": float(pct), "needed": res.get("needed"),
                    "have": res.get("have") or 0.0,
                    "days": exam["days"] if exam else None})
    out.sort(key=lambda r: (r["days"] if r["days"] is not None else 999,
                            -(r["needed"] or 0)))
    return out


def target_time_text(st=None):
    st = load() if st is None else st
    rows = target_time(st)
    lines = ["⏳ <b>هدفك والوقت الباقي</b>", ""]
    if not rows:
        lines.append("مفيش أهداف درجات. حدد: <code>/target fiqh 90</code>")
        return "\n".join(lines)
    for r in rows[:6]:
        when = ("فاضل %d يوم" % r["days"]) if r["days"] is not None and r["days"] >= 0 else (
            "من غير امتحان مسجل" if r["days"] is None else "الامتحان عدّى")
        need = r["needed"]
        if need is None:
            tail = "الدرجات خلصت"
        elif need <= 0:
            tail = "✅ في الهدف"
        else:
            tail = "محتاج %d%% في اللي فاضل" % int(round(need))
        lines.append("• <b>%s</b> — هدف %d%% · عندك %d%% · %s · %s"
                     % (_esc(r["name"]), int(r["target"]), int(round(r["have"])), tail, when))
    urgent = [r for r in rows if r["days"] is not None and 0 <= r["days"] <= 7]
    lines.append("")
    if urgent:
        lines.append("🔥 أقرب امتحان: <b>%s</b> بعد %d يوم — <code>/sprint</code>"
                     % (_esc(urgent[0]["name"]), urgent[0]["days"]))
    else:
        lines.append("💡 مفيش امتحان قريب مسجل — سجّله: <code>/exam fiqh 2026-12-31</code>")
    return "\n".join(lines)


# ------------------------------------------------------------------ النتايج مقابل الأهداف واتجاه التركيز
def result_targets(st=None):
    """لكل مادة: هدفك مقابل متوسط نتايج امتحاناتك."""
    st = st or load()
    out = []
    for sid, target in (st.get("targets") or {}).items():
        rows = [r for r in (st.get("exam_results") or {}).get(sid, []) if isinstance(r, dict)]
        pcts = []
        for r in rows:
            try:
                m = float(r.get("m") or 0)
                sc = float(r.get("s") or 0)
            except (TypeError, ValueError):
                continue
            if m > 0:
                pcts.append(100.0 * sc / m)
        sec = section(sid) or {}
        avg = (sum(pcts) / len(pcts)) if pcts else None
        out.append({"sid": sid, "name": sec.get("n") or sec.get("t") or sid,
                    "target": float(target), "avg": avg, "n": len(pcts),
                    "gap": (avg - float(target)) if avg is not None else None})
    out.sort(key=lambda r: (r["gap"] if r["gap"] is not None else -999))
    return out


def result_target_text(st=None):
    st = load() if st is None else st
    rows = result_targets(st)
    lines = ["🎯 <b>نتايجك مقابل أهدافك</b>", ""]
    if not rows:
        lines.append("مفيش أهداف درجات متظبطة.")
        lines.append("")
        lines.append("حدد هدف: <code>/target fiqh 90</code>")
        return "\n".join(lines)
    for r in rows[:6]:
        if r["avg"] is None:
            lines.append("• <b>%s</b> — هدف %d%% · مفيش نتايج امتحانات مسجلة"
                         % (_esc(r["name"]), int(r["target"])))
            continue
        icon = "✅" if r["gap"] >= 0 else ("⚠️" if r["gap"] >= -10 else "🔴")
        lines.append("%s <b>%s</b> — هدف %d%% · متوسطك %d%% (%+d) · %d نتيجة"
                     % (icon, _esc(r["name"]), int(r["target"]), int(round(r["avg"])),
                        int(round(r["gap"])), r["n"]))
    short = [r for r in rows if r["gap"] is not None and r["gap"] < 0]
    lines.append("")
    if short:
        lines.append("🔴 تحت الهدف: %s" % "، ".join(_esc(r["name"]) for r in short[:3]))
        lines.append("سجّل نتيجة: <code>/examresult %s 18/20</code>" % short[0]["sid"])
    else:
        lines.append("👏 كله في الهدف أو فوقه — حافظ على المستوى.")
    return "\n".join(lines)


def focus_trend(weeks=4, st=None):
    """دقايق التركيز أسبوع بأسبوع (الأحدث الأول)."""
    st = st or load()
    today_d = dt.date.fromisoformat(today())
    out = []
    for w in range(int(weeks)):
        end = today_d - dt.timedelta(days=7 * w)
        start = end - dt.timedelta(days=6)
        total = 0
        days = 0
        for r in (st.get("sessions_log") or []):
            if not isinstance(r, dict):
                continue
            try:
                d = dt.date.fromisoformat(str(r.get("ts") or "")[:10])
            except ValueError:
                continue
            if not (start <= d <= end):
                continue
            try:
                total += int(r.get("min") or 0)
            except (TypeError, ValueError):
                pass
            days += 1
        out.append({"week_start": start.isoformat(), "min": total, "sessions": days})
    return out


def focus_trend_text(weeks=4, st=None):
    st = load() if st is None else st
    rows = focus_trend(weeks, st)
    lines = ["⏱ <b>تركيزك أسبوع بأسبوع</b>", ""]
    if not any(r["min"] for r in rows):
        lines.append("مفيش جلسات مسجلة في آخر %d أسبوع." % int(weeks))
        lines.append("")
        lines.append("ابدأ: <code>/focus 25</code>")
        return "\n".join(lines)
    peak = max(r["min"] for r in rows) or 1
    for r in rows:
        bars = int(round(10.0 * r["min"] / peak))
        lines.append("• أسبوع %s %s <b>%d</b> دقيقة (%d جلسة)"
                     % (r["week_start"], "█" * bars or "—", r["min"], r["sessions"]))
    have = [r for r in rows if r["min"]]
    if len(have) >= 2:
        diff = have[0]["min"] - have[1]["min"]
        lines.append("")
        if diff > 0:
            lines.append("🔼 تركيزك زاد <b>%d</b> دقيقة عن الأسبوع اللي فات." % diff)
        elif diff < 0:
            lines.append("🔽 تركيزك قل <b>%d</b> دقيقة عن الأسبوع اللي فات." % abs(diff))
        else:
            lines.append("➡️ نفس تركيز الأسبوع اللي فات.")
    return "\n".join(lines)


# ------------------------------------------------------------------ كل نتايج الامتحانات وتعارض الخطة
def all_results(st=None):
    """كل نتايج الامتحانات لكل المواد — الأحدث الأول."""
    st = st or load()
    out = []
    for sid, rows in (st.get("exam_results") or {}).items():
        sec = section(sid) or {}
        for r in (rows or []):
            if not isinstance(r, dict):
                continue
            try:
                m = float(r.get("m") or 0)
                s_ = float(r.get("s") or 0)
            except (TypeError, ValueError):
                continue
            if m <= 0:
                continue
            out.append({"sid": sid, "name": sec.get("n") or sec.get("t") or sid,
                        "d": str(r.get("d") or "")[:10], "pct": 100.0 * s_ / m,
                        "s": s_, "m": m})
    out.sort(key=lambda r: (r["d"], r["pct"]), reverse=True)
    return out


def all_results_text(st=None):
    st = load() if st is None else st
    rows = all_results(st)
    lines = ["📝 <b>نتايج امتحاناتك</b>", ""]
    if not rows:
        lines.append("مفيش نتايج مسجلة.")
        lines.append("")
        lines.append("سجّل: <code>/examresult fiqh 18/20</code>")
        return "\n".join(lines)
    for r in rows[:8]:
        lines.append("• <b>%s</b> — %d%% (%g/%g) <i>%s</i>"
                     % (_esc(r["name"]), int(round(r["pct"])), r["s"], r["m"], r["d"]))
    avg = sum(r["pct"] for r in rows) / float(len(rows))
    lines.append("")
    lines.append("المتوسط: <b>%d%%</b> من %d نتيجة" % (int(round(avg)), len(rows)))
    # اتجاه آخر نتيجتين
    if len(rows) >= 2:
        diff = rows[0]["pct"] - rows[1]["pct"]
        arrow = "🔼" if diff > 0 else ("🔽" if diff < 0 else "➡️")
        lines.append("%s آخر نتيجتين: %+d نقطة" % (arrow, int(round(diff))))
    return "\n".join(lines)


def plan_conflicts(st=None):
    """تعارض بين خطة المواد ومواعيد الامتحانات: هل هتخلص قبل الامتحان؟"""
    st = st or load()
    act = day_activity(st, 14)
    per_day = [f for _d, f, _m in act][-14:]
    avg = (sum(per_day) / float(len(per_day))) if per_day else 0.0
    exams = {r["k"]: r for r in exam_rows(st)}
    out = []
    for sub in subject_progress(st):
        sid = sub["k"]
        exam = exams.get(sid)
        if not exam or exam["days"] < 0:
            continue
        left = max(0, int(sub.get("total") or 0) - int(sub.get("done") or 0))
        if not left:
            continue
        days = max(1, exam["days"])
        need = left / float(days)
        out.append({"sid": sid, "name": exam["n"], "days": exam["days"], "left": left,
                    "need": need, "avg": avg,
                    "ok": (avg <= 0 and need <= 0) or (avg > 0 and need <= avg),
                    "tight": avg > 0 and need > avg})
    out.sort(key=lambda r: (r["ok"], r["days"]))
    return out


def plan_conflict_text(st=None):
    st = load() if st is None else st
    rows = plan_conflicts(st)
    lines = ["🧭 <b>خطتك والامتحانات</b>", ""]
    if not rows:
        lines.append("مفيش مواد ليها امتحان جاي وفاضل فيها ملفات ✅")
        lines.append("")
        lines.append("شوف خطة الأسبوع: <code>/weekplan</code>")
        return "\n".join(lines)
    for r in rows:
        icon = "✅" if r["ok"] else "⚠️"
        lines.append("%s <b>%s</b> — فاضل %d ملف في %d يوم"
                     % (icon, _esc(r["name"]), r["left"], r["days"]))
        lines.append("   محتاج %0.1f ملف/يوم · إيقاعك %0.1f" % (r["need"], r["avg"]))
    bad = [r for r in rows if not r["ok"]]
    lines.append("")
    if bad:
        lines.append("⚠️ %d مادة خطتها مش هتخلص قبل امتحانها — قلّل أو زوّد يوم."
                     % len(bad))
        lines.append("ابدأ بالأقرب: <code>/plan</code>")
    else:
        lines.append("✅ كل المواد في متناول إيقاعك.")
    return "\n".join(lines)


# ------------------------------------------------------------------ طابور المراجعة كله والصعب اللي غلطت فيه
def review_all(st=None, limit=40):
    """كل الملفات المستحقة للمراجعة (مش ٣ بس) — الأقدم أولًا."""
    st = st or load()
    due = []
    for sid, idx, item in all_items():
        rec = st["items"].get(key(sid, item.get("t"))) or {}
        if not rec.get("done"):
            continue
        nxt = str(rec.get("next") or "")[:10]
        if nxt and nxt > today():
            continue
        sec = section(sid) or {}
        due.append({"sid": sid, "name": sec.get("n") or sec.get("t") or sid,
                    "title": item.get("t") or "ملف", "next": nxt,
                    "hard": bool(rec.get("hard"))})
    due.sort(key=lambda r: (r["next"] or "0000", 0 if r["hard"] else 1))
    return due[:int(limit)]


def review_all_text(st=None):
    st = load() if st is None else st
    rows = review_all(st)
    lines = ["🔁 <b>طابور المراجعة</b>", ""]
    if not rows:
        lines.append("مفيش ملفات مستحقة للمراجعة النهارده ✅")
        lines.append("")
        lines.append("شوف خطتك: <code>/plan</code>")
        return "\n".join(lines)
    hard = [r for r in rows if r["hard"]]
    lines.append("عندك <b>%d</b> ملف مستحق (منهم %d صعب)." % (len(rows), len(hard)))
    lines.append("")
    for r in rows[:10]:
        tag = " · صعب" if r["hard"] else ""
        lines.append("• %s — %s%s" % (_esc(_clip(r["title"], 38)), _esc(r["name"]), tag))
    if len(rows) > 10:
        lines.append("• ... و%d غيرهم" % (len(rows) - 10))
    lines.append("")
    lines.append("ابدأ بالأقدم: <code>/review</code>")
    return "\n".join(lines)


def miss_hard(st=None):
    """ملفات صعبة AND غلطت فيها — أولوية قصوى."""
    st = st or load()
    hard = {}
    for sid, _idx, title, is_done in hard_items(st):
        hard[(sid, title)] = {"sid": sid, "title": title, "done": bool(is_done)}
    out = []
    for r in miss_by_file(None, 120, st):
        k = (r["sid"], r["file"])
        if k not in hard:
            continue
        rec = hard[k]
        out.append({"sid": r["sid"], "name": r["name"], "file": r["file"],
                    "n": r["n"], "why": r["top_why"], "done": rec["done"]})
    out.sort(key=lambda r: (-r["n"], not r["done"]))
    return out


def miss_hard_text(st=None):
    st = load() if st is None else st
    rows = miss_hard(st)
    lines = ["🚨 <b>صعب + غلطت فيه</b>", ""]
    if not rows:
        lines.append("مفيش ملف صعب مسجل عليه غلطة — تمام ✅")
        lines.append("")
        lines.append("علّم الصعب: <code>/hard fiqh درس 1</code>")
        return "\n".join(lines)
    lines.append("دي أول حاجة تذاكرها (<b>%d</b> ملف):" % len(rows))
    lines.append("")
    for r in rows[:6]:
        state = "خلصته" if r["done"] else "لسه"
        lines.append("• %s — %s · %d غلطة · %s"
                     % (_esc(_clip(r["file"], 36)), _esc(r["name"]), r["n"], state))
    lines.append("")
    lines.append("💡 %s" % MISS_ADVICE.get(rows[0]["why"], "راجع الملف ده الأول."))
    return "\n".join(lines)


# ------------------------------------------------------------------ عمر الأخطاء ودرجات قديمة
def miss_age(st=None, days=120):
    """أعمار أخطائك المفتوحة: كام غلطة عمرها كام يوم."""
    st = st or load()
    since = (dt.date.fromisoformat(today()) - dt.timedelta(days=max(1, int(days)) - 1)).isoformat()
    buckets = {"0-3": 0, "4-7": 0, "8-30": 0, "30+": 0}
    rows = []
    for r in (st.get("misses") or []):
        if not isinstance(r, dict):
            continue
        d = str(r.get("d") or "")[:10]
        if not d or d < since:
            continue
        try:
            age = (dt.date.fromisoformat(today()) - dt.date.fromisoformat(d)).days
        except ValueError:
            continue
        if age <= 3:
            buckets["0-3"] += 1
        elif age <= 7:
            buckets["4-7"] += 1
        elif age <= 30:
            buckets["8-30"] += 1
        else:
            buckets["30+"] += 1
        rows.append({"d": d, "age": age, "why": str(r.get("why") or ""),
                     "f": str(r.get("f") or "")})
    rows.sort(key=lambda r: -r["age"])
    return {"buckets": buckets, "rows": rows, "total": len(rows)}


def miss_age_text(st=None):
    st = st or load()
    a = miss_age(st)
    lines = ["📝 <b>عمر أخطائك</b>", ""]
    if not a["total"]:
        lines.append("مفيش غلطات مسجلة في الفترة دي ✅")
        lines.append("")
        lines.append("سجّل: <code>/miss fiqh غفلة</code>")
        return "\n".join(lines)
    lines.append("إجمالي: <b>%d</b> غلطة" % a["total"])
    lines.append("")
    for k in ("0-3", "4-7", "8-30", "30+"):
        n = a["buckets"][k]
        bars = "█" * min(10, n)
        lines.append("• %s يوم: <b>%d</b> %s" % (k, n, bars))
    old = [r for r in a["rows"] if r["age"] > 30]
    if old:
        lines.append("")
        lines.append("⚠️ <b>%d</b> غلطة عدّى عليها شهر — دي اللي بتضيع في الامتحان." % len(old))
        lines.append("شوفها: <code>/missfile</code>")
    else:
        lines.append("")
        lines.append("💡 مفيش غلطات قديمة — تمام.")
    return "\n".join(lines)


def grade_stale(days=30, st=None):
    """المواد اللي مفيش فيها درجات جديدة من كام يوم."""
    st = st or load()
    out = []
    for sid in (st.get("grades") or {}):
        rows = [r for r in (st["grades"].get(sid) or []) if isinstance(r, dict)]
        dates = [str(r.get("d") or "")[:10] for r in rows if str(r.get("d") or "")]
        sec = section(sid) or {}
        if not dates:
            continue
        last = max(dates)
        try:
            age = (dt.date.fromisoformat(today()) - dt.date.fromisoformat(last)).days
        except ValueError:
            continue
        out.append({"sid": sid, "name": sec.get("n") or sec.get("t") or sid,
                    "last": last, "age": age, "n": len(rows)})
    out.sort(key=lambda r: -r["age"])
    return [r for r in out if r["age"] >= int(days)]


def grade_stale_text(days=30, st=None):
    st = st or load()
    rows = grade_stale(days, st)
    lines = ["🧮 <b>مواد من غير درجات جديدة</b> — أكتر من %d يوم" % int(days), ""]
    if not rows:
        lines.append("تمام ✅ كل المواد فيها درجات حديثة.")
        lines.append("")
        lines.append("سجّل درجة: <code>/grade fiqh 18/20</code>")
        return "\n".join(lines)
    for r in rows:
        lines.append("• <b>%s</b> — آخر درجة من <b>%d</b> يوم (%s) · %d درجة مسجلة"
                     % (_esc(r["name"]), r["age"], r["last"], r["n"]))
    lines.append("")
    lines.append("💡 آخر درجة قديمة بمعناها إنك مش متابع المادة: <code>/grade %s 0/0</code>"
                 % rows[0]["sid"])
    return "\n".join(lines)


# ------------------------------------------------------------------ خطة واقعية واتجاه الدرجات
def plan_realism(days=7, st=None):
    """هل خطة الأسبوع واقعية؟ المطلوب يوميًا مقابل اللي بتعمله فعلاً."""
    st = st or load()
    left = []
    for _day, chunk in (week_plan(days, st) or []):
        for sid, _idx, title in (chunk or []):
            if not is_done(sid, title, st):
                left.append(title)
    needed = len(left) / float(max(1, int(days)))
    act = day_activity(st, 14)
    per_day = [f for _d, f, _m in act]
    recent = per_day[-14:] if per_day else []
    avg = (sum(recent) / float(len(recent))) if recent else 0.0
    return {"left": len(left), "days": int(days), "needed": needed, "avg": avg,
            "titles": left[:5]}


def plan_real_text(days=7, st=None):
    st = st or load()
    r = plan_realism(days, st)
    lines = ["📐 <b>خطتك واقعية؟</b>", ""]
    if not r["left"]:
        lines.append("مفيش ملفات متبقية — خطتك خلصت ✅")
        return "\n".join(lines)
    lines.append("فاضل <b>%d</b> ملف على <b>%d</b> يوم." % (r["left"], r["days"]))
    lines.append("يعني محتاج <b>%0.1f</b> ملف كل يوم." % r["needed"])
    lines.append("وإنت فعليًا بتخلص <b>%0.1f</b> ملف في اليوم (متوسط آخر أسبوعين)." % r["avg"])
    lines.append("")
    if r["avg"] <= 0:
        lines.append("💡 مفيش نشاط مسجل قريب — ابدأ بملف واحد النهارده: <code>/plan</code>")
    elif r["needed"] > r["avg"] * 1.5:
        lines.append("⚠️ خطتك أكبر من إيقاعك. جرّب: زوّد يوم أو قلّل الملفات.")
        lines.append("ابدأ بأقرب حاجة: <code>/plan</code>")
    elif r["needed"] <= r["avg"]:
        lines.append("✅ خطتك في متناولك — كمّل بنفس الإيقاع.")
    else:
        lines.append("💡 قريبة: زوّد ملف كل يوم وخلاص.")
    if r["titles"]:
        lines.append("")
        lines.append("<b>أول حاجات:</b> " + "، ".join(_esc(_clip(t, 30)) for t in r["titles"]))
    return "\n".join(lines)


def grade_trends(st=None):
    """اتجاه كل مادة: آخر ٣ درجات مقارنة ببعضها."""
    st = st or load()
    out = []
    for sid, rows in (st.get("grades") or {}).items():
        pcts = []
        for r in (rows or []):
            if not isinstance(r, dict):
                continue
            try:
                m = float(r.get("m") or 0)
                sc = float(r.get("s") or 0)
            except (TypeError, ValueError):
                continue
            if m > 0:
                pcts.append(100.0 * sc / m)
        if len(pcts) < 2:
            continue
        last = pcts[-3:]
        diff = last[-1] - last[0]
        if diff >= 5:
            arrow = "🔼"
        elif diff <= -5:
            arrow = "🔽"
        else:
            arrow = "➡️"
        sec = section(sid) or {}
        out.append({"sid": sid, "name": sec.get("n") or sec.get("t") or sid,
                    "last": last, "diff": diff, "arrow": arrow})
    out.sort(key=lambda r: -r["diff"])
    return out


def grade_trend_text(st=None):
    st = load() if st is None else st
    rows = grade_trends(st)
    lines = ["📈 <b>اتجاه درجاتك</b>", ""]
    if not rows:
        lines.append("محتاج درجتين على الأقل في مادة عشان الاتجاه يبان.")
        lines.append("")
        lines.append("سجّل: <code>/grade fiqh 18/20</code>")
        return "\n".join(lines)
    for r in rows:
        seq = " ← ".join("%d" % int(round(p)) for p in r["last"])
        lines.append("%s <b>%s</b>: %s (%+d)"
                     % (r["arrow"], _esc(r["name"]), seq, int(round(r["diff"]))))
    lines.append("")
    up = [r for r in rows if r["diff"] >= 5]
    down = [r for r in rows if r["diff"] <= -5]
    if up:
        lines.append("👏 بتحسن في: %s" % "، ".join(_esc(r["name"]) for r in up[:3]))
    if down:
        lines.append("💡 محتاج وقفة في: %s — <code>/missplan</code>"
                     % "، ".join(_esc(r["name"]) for r in down[:3]))
    if not up and not down:
        lines.append("💡 كله ثابت — استمر، والفرق هيبان مع الدرجات الجاية.")
    return "\n".join(lines)


# ------------------------------------------------------------------ ملفات صعبة من غير ملاحظة وسبب الطاقة
def hard_notes_gap(st=None):
    """ملفات معلّمة صعبة ولسه مفيهاش ملاحظة."""
    st = st or load()
    out = []
    for sid, _idx, title, is_done in hard_items(st):
        if get_note(sid, title, st):
            continue
        sec = section(sid) or {}
        rec = st["items"].get(key(sid, title)) or {}
        out.append({"sid": sid, "name": sec.get("n") or sec.get("t") or sid,
                    "file": title, "done": bool(is_done),
                    "day": str(rec.get("done") or "")[:10]})
    out.sort(key=lambda r: (not r["done"], r["day"]))
    return out


def hard_notes_text(st=None):
    st = st or load()
    rows = hard_notes_gap(st)
    lines = ["😤 <b>صعب من غير ملاحظة</b>", ""]
    if not rows:
        lines.append("تمام ✅ كل ملف صعب ليه ملاحظة.")
        lines.append("")
        lines.append("شوف الصعب كله: <code>/hard</code>")
        return "\n".join(lines)
    done = [r for r in rows if r["done"]]
    lines.append("عندك <b>%d</b> ملف صعب من غير ملاحظة (منهم %d خلصتهم)."
                 % (len(rows), len(done)))
    lines.append("")
    for r in rows[:6]:
        tag = "" if r["done"] else " · لسه ما خلصش"
        lines.append("• %s — %s%s" % (_esc(_clip(r["file"], 38)), _esc(r["name"]), tag))
    first = rows[0]
    lines.append("")
    lines.append("اكتب أول ملاحظة: <code>/note %s %s</code>" % (first["sid"], first["file"]))
    return "\n".join(lines)


def set_mood_why(text, st=None):
    """يسجل سبب الطاقة النهارده (ليه طاقتك كده)."""
    st = st or load()
    why = str(text or "").strip()[:80]
    if not why:
        return False, "اكتب السبب: /moodwhy مش نايم كفاية"
    st.setdefault("mood_why", {})[today()] = why
    save(st)
    return True, "🔋 اتسجل سبب طاقتك النهارده: <b>%s</b>" % _esc(why)


def mood_why_rows(days=30, st=None):
    st = st or load()
    since = (dt.date.fromisoformat(today()) - dt.timedelta(days=max(1, int(days)) - 1)).isoformat()
    out = []
    for day, why in (st.get("mood_why") or {}).items():
        d = str(day)[:10]
        if d < since or not str(why).strip():
            continue
        mood = (st.get("mood") or {}).get(d)
        out.append({"d": d, "why": str(why), "mood": int(mood) if mood else None})
    out.sort(key=lambda r: r["d"], reverse=True)
    return out


def mood_why_text(days=30, st=None):
    st = st or load()
    rows = mood_why_rows(days, st)
    lines = ["🔋 <b>إيه اللي بيأثر في طاقتك</b> — آخر %d يوم" % int(days), ""]
    if not rows:
        lines.append("مفيش أسباب مسجلة.")
        lines.append("")
        lines.append("سجّل: <code>/moodwhy مش نايم كفاية</code>")
        return "\n".join(lines)
    for r in rows[:8]:
        mood = (" · طاقة %d/5" % r["mood"]) if r["mood"] else ""
        lines.append("• %s — %s%s" % (r["d"], _esc(_clip(r["why"], 50)), mood))
    low = [r for r in rows if r["mood"] is not None and r["mood"] <= 2]
    if low:
        lines.append("")
        lines.append("أكتر سبب مع طاقة واطية: <b>%s</b>"
                     % _esc(_clip(low[0]["why"], 40)))
    return "\n".join(lines)


# ------------------------------------------------------------------ مراجعة الملاحظات أسبوعيًا وإرجاع ملفات الغلط
def notes_week(days=7, st=None):
    """ملاحظات راجعتها في آخر N يوم + اللي لسه."""
    st = st or load()
    since = (dt.date.fromisoformat(today()) - dt.timedelta(days=max(1, int(days)) - 1)).isoformat()
    reviewed = st.get("notes_reviewed") or {}
    rows = []
    for k, day in reviewed.items():
        d = str(day or "")[:10]
        if d >= since:
            sid, _sep, title = str(k).partition("::")
            sec = section(sid) or {}
            rows.append({"sid": sid, "name": sec.get("n") or sec.get("t") or sid,
                         "title": title, "d": d})
    rows.sort(key=lambda r: r["d"], reverse=True)
    total = len([1 for k, body in (st.get("notes") or {}).items()
                 if isinstance(body, str) and body.strip()])
    return {"rows": rows, "total_notes": total}


def notes_week_text(days=7, st=None):
    st = st or load()
    w = notes_week(days, st)
    lines = ["🗂 <b>مراجعة الملاحظات</b> — آخر %d يوم" % int(days), ""]
    if not w["total_notes"]:
        lines.append("مفيش ملاحظات لسه.")
        lines.append("")
        lines.append("اكتب ملاحظة: <code>/note fiqh درس 1</code>")
        return "\n".join(lines)
    lines.append("راجعت <b>%d</b> من <b>%d</b> ملاحظة" % (len(w["rows"]), w["total_notes"]))
    if w["rows"]:
        lines.append("")
        for r in w["rows"][:6]:
            lines.append("• %s — %s <i>(%s)</i>"
                         % (_esc(_clip(r["title"], 36)), _esc(r["name"]), r["d"]))
    left = w["total_notes"] - len(w["rows"])
    lines.append("")
    if left > 0:
        lines.append("فاضل <b>%d</b> ملاحظة ما اتراجعتش الأسبوع ده." % left)
        lines.append("ابدأ: <code>/notesreview</code>")
    else:
        lines.append("✅ راجعت كل ملاحظاتك الأسبوع ده.")
    return "\n".join(lines)


def review_miss(st=None):
    """يرجّع ملفات غلطت فيها لمراجعة النهارده (لو خلصتها)."""
    st = st or load()
    moved = []
    for r in miss_by_file(None, 90, st):
        k = key(r["sid"], r["file"])
        rec = st["items"].get(k) or {}
        if not rec.get("done"):
            continue
        if str(rec.get("next") or "")[:10] == today():
            continue
        rec["next"] = today()
        st["items"][k] = rec
        moved.append({"sid": r["sid"], "name": r["name"], "file": r["file"], "n": r["n"]})
    if moved:
        save(st)
    return moved


def review_miss_text(st=None):
    st = st or load()
    moved = review_miss(st)
    lines = ["🔁 <b>مراجعة ملفات غلطت فيها</b>", ""]
    if not moved:
        lines.append("مفيش ملفات غلطت فيها ومستحقة للمراجعة.")
        lines.append("")
        lines.append("شوف الغلطات: <code>/missfile</code>")
        return "\n".join(lines)
    lines.append("رجّعت <b>%d</b> ملف لمراجعة النهارده:" % len(moved))
    for m in moved[:8]:
        lines.append("• %s — %s (%d غلطة)"
                     % (_esc(_clip(m["file"], 40)), _esc(m["name"]), m["n"]))
    lines.append("")
    lines.append("ابدأ المراجعة: <code>/review</code>")
    return "\n".join(lines)


# ------------------------------------------------------------------ ترتيب المواد وجلسات كل يوم
def subject_rank(st=None):
    """ترتيب موادك بمتوسط الدرجات — الأقوى الأول."""
    st = st or load()
    out = []
    for sid, rows in (st.get("grades") or {}).items():
        pcts = []
        for r in (rows or []):
            if not isinstance(r, dict):
                continue
            try:
                m = float(r.get("m") or 0)
                sc = float(r.get("s") or 0)
            except (TypeError, ValueError):
                continue
            if m > 0:
                pcts.append(100.0 * sc / m)
        if not pcts:
            continue
        sec = section(sid) or {}
        out.append({"sid": sid, "name": sec.get("n") or sec.get("t") or sid,
                    "avg": sum(pcts) / len(pcts), "n": len(pcts),
                    "best": max(pcts), "worst": min(pcts)})
    out.sort(key=lambda r: -r["avg"])
    return out


def subject_rank_text(st=None):
    st = st or load()
    rows = subject_rank(st)
    lines = ["📊 <b>ترتيب موادك</b>", ""]
    if not rows:
        lines.append("مفيش درجات كفاية. سجّل: <code>/grade fiqh 18/20</code>")
        return "\n".join(lines)
    for i, r in enumerate(rows, 1):
        lines.append("%d) <b>%s</b> — %d%% (%d درجة · أعلى %d%% · أقل %d%%)"
                     % (i, _esc(r["name"]), int(round(r["avg"])), r["n"],
                        int(round(r["best"])), int(round(r["worst"]))))
    lines.append("")
    worst = rows[-1]
    if len(rows) > 1:
        gap = rows[0]["avg"] - worst["avg"]
        lines.append("الفرق بين أقوى وأضعف مادة: <b>%d</b> نقطة." % int(round(gap)))
        lines.append("💡 ابدأ بالأضعف: <code>/target %s %d</code>"
                     % (worst["sid"], int(min(95, worst["avg"] + 10))))
    else:
        lines.append("💡 سجّل درجات مواد تانية عشان المقارنة تبان.")
    return "\n".join(lines)


def sessions_daily(days=7, st=None):
    """دقايق التركيز لكل يوم في آخر N يوم."""
    st = st or load()
    days = max(1, int(days))
    today_d = dt.date.fromisoformat(today())
    out = []
    for i in range(days - 1, -1, -1):
        day = (today_d - dt.timedelta(days=i)).isoformat()
        mins = 0
        for r in (st.get("sessions_log") or []):
            if not isinstance(r, dict):
                continue
            if str(r.get("ts") or "")[:10] != day:
                continue
            try:
                mins += int(r.get("min") or 0)
            except (TypeError, ValueError):
                pass
        out.append({"d": day, "min": mins})
    return out


def sessions_daily_text(days=7, st=None):
    st = st or load()
    rows = sessions_daily(days, st)
    total = sum(r["min"] for r in rows)
    lines = ["⏱ <b>تركيزك يوم بيوم</b> — آخر %d يوم" % int(days), ""]
    if not total:
        lines.append("مفيش جلسات في الفترة دي.")
        lines.append("")
        lines.append("ابدأ: <code>/focus 25</code>")
        return "\n".join(lines)
    peak = max(r["min"] for r in rows)
    for r in rows:
        bars = int(round(10.0 * r["min"] / peak)) if peak else 0
        lines.append("• %s %s <b>%d</b> دقيقة" % (r["d"][5:], "█" * bars or "—", r["min"]))
    active = len([r for r in rows if r["min"]])
    lines.append("")
    lines.append("الإجمالي: <b>%d</b> دقيقة في <b>%d</b> يوم · متوسط %d دقيقة/يوم نشط"
                 % (total, active, int(round(total / float(active))) if active else 0))
    return "\n".join(lines)


# ------------------------------------------------------------------ اتجاه الطاقة و آخر جلسة تركيز
def mood_trend(weeks=4, st=None):
    """متوسط طاقتك أسبوع بأسبوع (الأحدث الأول) + دقايق التركيز."""
    st = st or load()
    mood = st.get("mood") or {}
    mins = st.get("minutes_by_day") or {}
    today_d = dt.date.fromisoformat(today())
    out = []
    for w in range(int(weeks)):
        end = today_d - dt.timedelta(days=7 * w)
        start = end - dt.timedelta(days=6)
        vals, ms = [], []
        for day, mv in mood.items():
            try:
                d = dt.date.fromisoformat(str(day))
            except ValueError:
                continue
            if start <= d <= end:
                try:
                    vals.append(int(mv))
                except (TypeError, ValueError):
                    pass
                try:
                    ms.append(int(mins.get(day) or 0))
                except (TypeError, ValueError):
                    pass
        out.append({"week_start": start.isoformat(), "days": len(vals),
                    "avg": (sum(vals) / float(len(vals))) if vals else 0.0,
                    "minutes": sum(ms)})
    return out


def mood_trend_text(weeks=4, st=None):
    st = st or load()
    rows = mood_trend(weeks, st)
    lines = ["🔋 <b>اتجاه طاقتك</b> — آخر %d أسبوع" % int(weeks), ""]
    if not any(r["days"] for r in rows):
        lines.append("مفيش تسجيل طاقة لسه.")
        lines.append("")
        lines.append("سجّل طاقتك كل يوم: <code>/mood 4</code>")
        return "\n".join(lines)
    for r in rows:
        if not r["days"]:
            lines.append("• أسبوع %s — مفيش تسجيل" % r["week_start"])
            continue
        bar_txt = "█" * max(1, int(round(r["avg"])))
        lines.append("• أسبوع %s — %s <b>%0.1f</b> من ٥ (%d يوم · %d دقيقة تركيز)"
                     % (r["week_start"], bar_txt, r["avg"], r["days"], r["minutes"]))
    have = [r for r in rows if r["days"]]
    if len(have) >= 2:
        diff = have[0]["avg"] - have[1]["avg"]
        lines.append("")
        if diff >= 0.5:
            lines.append("💡 طاقتك بتحسن (+%0.1f عن الأسبوع اللي فات) — كمّل." % diff)
        elif diff <= -0.5:
            lines.append("💡 طاقتك نازلة (%0.1f) — خد راحة النهارده: <code>/break</code>" % diff)
        else:
            lines.append("💡 طاقتك ثابتة — حاول تنام كفاية وتظبط مواعيد المذاكرة.")
    return "\n".join(lines)


def focus_gap(st=None):
    """آخر جلسة تركيز: إمتى وفاضل كام يوم."""
    st = st or load()
    log = [r for r in (st.get("sessions_log") or []) if isinstance(r, dict)]
    if not log:
        return {"last": "", "days": None, "count": 0, "best_min": 0}
    last = ""
    best = 0
    for r in log:
        ts = str(r.get("ts") or "")[:10]
        if ts > last:
            last = ts
        try:
            best = max(best, int(r.get("min") or 0))
        except (TypeError, ValueError):
            pass
    days = None
    if last:
        try:
            days = (dt.date.fromisoformat(today()) - dt.date.fromisoformat(last)).days
        except ValueError:
            days = None
    return {"last": last, "days": days, "count": len(log), "best_min": best}


def focus_gap_text(st=None):
    st = st or load()
    g = focus_gap(st)
    lines = ["⏱ <b>آخر جلسة تركيز</b>", ""]
    if g["days"] is None:
        lines.append("لسه ما عملتش جلسة تركيز.")
        lines.append("")
        lines.append("ابدأ ٢٥ دقيقة: <code>/focus 25</code>")
        return "\n".join(lines)
    if g["days"] == 0:
        lines.append("عملت جلسة <b>النهارده</b> ✅")
    else:
        lines.append("آخر جلسة كانت من <b>%d</b> يوم (%s)." % (g["days"], g["last"]))
    lines.append("إجمالي جلساتك: <b>%d</b> · أطول جلسة: <b>%d</b> دقيقة"
                 % (g["count"], g["best_min"]))
    lines.append("")
    if g["days"] == 0:
        lines.append("💡 كمان جلسة واحدة تفرق: <code>/focus 25</code>")
    elif g["days"] >= 3:
        lines.append("💡 الرجوع صعب لو استنيت أكتر — ابدأ بـ ١٠ دقايق بس: <code>/focus 10</code>")
    else:
        lines.append("💡 عايز ترجع؟ جلسة ٢٥ دقيقة كفاية: <code>/focus 25</code>")
    return "\n".join(lines)


# ------------------------------------------------------------------ ملاحظات قبل الامتحان ودرجات الأسبوع
def exam_notes(sid=None, st=None):
    """ملاحظات مادة أقرب امتحان اللي محتاجة مراجعة (أو كلها لو مفيش امتحان)."""
    st = st or load()
    if not sid:
        exams = exam_rows(st)
        sid = exams[0]["k"] if exams else None
    out = []
    for k, body in (st.get("notes") or {}).items():
        if not isinstance(body, str) or not body.strip():
            continue
        s_id, _sep, title = k.partition("::")
        if sid and s_id != sid:
            continue
        last = str((st.get("notes_reviewed") or {}).get(k) or "")[:10]
        srs = (st.get("notes_srs") or {}).get(k) or {}
        due = str(srs.get("due") or "")[:10]
        out.append({"sid": s_id, "title": title, "last": last, "due": due,
                    "body": body})
    out.sort(key=lambda r: (r["last"] or "0000", r["title"]))
    return sid, out


def exam_notes_text(sid=None, st=None):
    st = load() if st is None else st
    want = str(sid or "").strip()
    if want and not section(want):
        return ("المادة «%s» مش موجودة — <code>/board</code> يشوف الأكواد." % want)
    sid, rows = exam_notes(want or None, st=st)
    sec = section(sid) or {} if sid else {}
    head = "📝 <b>ملاحظات قبل الامتحان</b>"
    if sid:
        exams = exam_rows(st)
        near = exams[0] if exams else None
        head += " — %s" % _esc((near or {}).get("n") or sec.get("n") or sid)
    lines = [head, ""]
    if not rows:
        lines.append("مفيش ملاحظات في المادة دي لسه.")
        lines.append("")
        lines.append("اكتب ملاحظة: <code>/note %s درس 1</code>" % (sid or "fiqh"))
        return "\n".join(lines)
    stale = [r for r in rows if not r["last"]]
    lines.append("عندك <b>%d</b> ملاحظة" % len(rows)
                 + ("، منهم <b>%d</b> ما اتراجعتش خالص." % len(stale) if stale else "."))
    lines.append("")
    for r in rows[:6]:
        when = r["last"] or "ما اتراجعتش"
        lines.append("• %s <i>(%s)</i>" % (_esc(_clip(r["title"], 40)), when))
    lines.append("")
    lines.append("راجعهم: <code>/notesreview</code>")
    return "\n".join(lines)


def grade_week(st=None):
    """درجات الأسبوع ده مقابل اللي فات."""
    st = st or load()
    d0 = dt.date.fromisoformat(today())
    cur_since = (d0 - dt.timedelta(days=6)).isoformat()
    prev_since = (d0 - dt.timedelta(days=13)).isoformat()

    def bucket(lo, hi=None):
        out = []
        for sid, rows in (st.get("grades") or {}).items():
            for r in (rows or []):
                if not isinstance(r, dict):
                    continue
                d = str(r.get("d") or "")[:10]
                if not d or d < lo:
                    continue
                if hi and d >= hi:
                    continue
                try:
                    m = float(r.get("m") or 0)
                    sc = float(r.get("s") or 0)
                except (TypeError, ValueError):
                    continue
                if m <= 0:
                    continue
                out.append({"sid": sid, "pct": 100.0 * sc / m, "d": d})
        return out

    cur = bucket(cur_since)
    prev = bucket(prev_since, cur_since)

    def avg(rows):
        return (sum(r["pct"] for r in rows) / float(len(rows))) if rows else 0.0

    return {"now": len(cur), "now_avg": avg(cur), "before": len(prev),
            "before_avg": avg(prev), "rows": sorted(cur, key=lambda r: r["d"])}


def grade_week_text(st=None):
    st = st or load()
    w = grade_week(st)
    lines = ["🧮 <b>درجاتك الأسبوع ده</b>", ""]
    if not w["now"] and not w["before"]:
        lines.append("مفيش درجات مسجلة في الأسبوعين.")
        lines.append("")
        lines.append("سجّل: <code>/grade fiqh 18/20</code>")
        return "\n".join(lines)
    lines.append("الأسبوع ده: <b>%d</b> درجة" % w["now"])
    if w["now"]:
        lines.append("متوسطك: <b>%d%%</b>" % int(round(w["now_avg"])))
    if w["before"]:
        diff = w["now_avg"] - w["before_avg"] if w["now"] else -w["before_avg"]
        arrow = "🔼" if diff > 0 else ("🔽" if diff < 0 else "➡️")
        lines.append("الأسبوع اللي فات: %d درجة بمتوسط %d%%"
                     % (w["before"], int(round(w["before_avg"]))))
        if w["now"]:
            lines.append("%s الفرق: <b>%+d</b> نقطة" % (arrow, int(round(diff))))
    lines.append("")
    if w["now"]:
        for r in w["rows"][:6]:
            sec = section(r["sid"]) or {}
            lines.append("• %s — %d%% <i>(%s)</i>"
                         % (_esc(sec.get("n") or r["sid"]), int(round(r["pct"])), r["d"]))
    else:
        lines.append("💡 سجّل درجات الأسبوع ده عشان المقارنة تبان: <code>/grade</code>")
    return "\n".join(lines)


# ------------------------------------------------------------------ ملفات الغلط من غير ملاحظة وتغطية الملاحظات
def miss_notes_gap(days=90, st=None):
    """ملفات غلطت فيها ولسه مفيهاش ملاحظة — أول حاجة تكتبها."""
    st = st or load()
    out = []
    seen = set()
    for r in miss_by_file(None, days, st):
        k = (r["sid"], r["file"])
        if k in seen:
            continue
        seen.add(k)
        if get_note(r["sid"], r["file"], st):
            continue
        out.append({"sid": r["sid"], "name": r["name"], "file": r["file"],
                    "n": r["n"], "why": r["top_why"]})
    out.sort(key=lambda r: -r["n"])
    return out


def miss_notes_text(st=None):
    st = st or load()
    rows = miss_notes_gap(st=st)
    lines = ["📝 <b>ملفات غلطت فيها من غير ملاحظة</b>", ""]
    if not rows:
        lines.append("تمام ✅ كل ملف غلطت فيه ليه ملاحظة.")
        lines.append("")
        lines.append("شوف ملاحظاتك: <code>/notes</code>")
        return "\n".join(lines)
    for r in rows[:6]:
        lines.append("• <b>%s</b> — %s (%d غلطة · %s)"
                     % (_esc(_clip(r["file"], 40)), _esc(r["name"]), r["n"], _esc(r["why"])))
    lines.append("")
    first = rows[0]
    lines.append("اكتب أول ملاحظة: <code>/note %s %s</code>" % (first["sid"], first["file"]))
    return "\n".join(lines)


def note_coverage(st=None):
    """نسبة تغطية الملاحظات لكل مادة: كام ملف خلصته وفيه ملاحظة."""
    st = st or load()
    out = []
    for sid, _idx, item in all_items():
        rec = st["items"].get(key(sid, item.get("t"))) or {}
        if not rec.get("done"):
            continue
        cur = out_map = None
        title = item.get("t") or "ملف"
        has = bool(get_note(sid, title, st))
        row = next((r for r in out if r["sid"] == sid), None)
        if row is None:
            sec = section(sid) or {}
            row = {"sid": sid, "name": sec.get("n") or sec.get("t") or sid,
                   "done": 0, "noted": 0}
            out.append(row)
        row["done"] += 1
        if has:
            row["noted"] += 1
    for r in out:
        r["pct"] = int(round(100.0 * r["noted"] / r["done"])) if r["done"] else 0
    out.sort(key=lambda r: (r["pct"], -r["done"]))
    return out


def note_cover_text(st=None):
    st = st or load()
    rows = note_coverage(st)
    lines = ["🗂 <b>تغطية الملاحظات</b>", ""]
    if not rows:
        lines.append("لسه ما خلصتش ملفات — ابدأ: <code>/plan</code>")
        return "\n".join(lines)
    for r in rows:
        lines.append("• <b>%s</b> — %d%% (%d من %d ملف)"
                     % (_esc(r["name"]), r["pct"], r["noted"], r["done"]))
    lines.append("")
    worst = rows[0]
    if worst["pct"] < 100:
        lines.append("💡 أقل مادة: %s — شوف الفايت: <code>/missingnotes</code>"
                     % _esc(worst["name"]))
    else:
        lines.append("✅ كل الملفات اللي خلصتها فيها ملاحظات.")
    return "\n".join(lines)


# ------------------------------------------------------------------ أخطاء كل ملف والملفات الصعبة
def miss_by_file(sid=None, days=60, st=None):
    """أكتر الملفات اللي بتغلط فيها (لازم تكون سجلت الملف مع الغلطة)."""
    st = st or load()
    rows = miss_rows(sid, days, st)
    agg = {}
    for r in rows:
        f = str(r.get("f") or "").strip()
        if not f:
            continue
        k = (str(r.get("sid") or ""), f)
        cur = agg.setdefault(k, {"sid": k[0], "file": f, "n": 0, "why": {}})
        cur["n"] += 1
        why = str(r.get("why") or "")
        if why:
            cur["why"][why] = cur["why"].get(why, 0) + 1
    out = list(agg.values())
    for r in out:
        r["top_why"] = sorted(r["why"].items(), key=lambda kv: (-kv[1], kv[0]))[0][0]
        sec = section(r["sid"]) or {}
        r["name"] = sec.get("n") or sec.get("t") or r["sid"]
    out.sort(key=lambda r: (-r["n"], r["file"]))
    return out


def miss_by_file_text(sid=None, days=60, st=None):
    st = st or load()
    rows = miss_by_file(sid, days, st)
    lines = ["📂 <b>أخطاء كل ملف</b> — آخر %d يوم" % int(days), ""]
    if not rows:
        lines.append("مفيش أخطاء مربوطة بملف لسه.")
        lines.append("")
        lines.append("سجّلها بالملف: <code>/miss fiqh غفلة درس 3</code>")
        return "\n".join(lines)
    for r in rows[:6]:
        lines.append("• <b>%s</b> — %s: %d غلطة (%s)"
                     % (_esc(_clip(r["file"], 40)), _esc(r["name"]), r["n"],
                        _esc(r["top_why"])))
    lines.append("")
    top = rows[0]
    advice = MISS_ADVICE.get(top["top_why"])
    if advice:
        lines.append("💡 " + advice)
    return "\n".join(lines)


def hard_week(days=7, st=None):
    """الملفات الصعبة: اللي خلصتها الأسبوع ده واللي لسه."""
    st = st or load()
    since = (dt.date.fromisoformat(today()) - dt.timedelta(days=max(1, int(days)) - 1)).isoformat()
    done, left = [], []
    for sid, _idx, title, is_done in hard_items(st):
        rec = st["items"].get(key(sid, title)) or {}
        day = str(rec.get("done") or "")[:10]
        sec = section(sid) or {}
        row = {"sid": sid, "title": title, "name": sec.get("n") or sec.get("t") or sid,
               "day": day}
        if is_done and day and day >= since:
            done.append(row)
        elif not is_done:
            left.append(row)
    return {"done": done, "left": left}


def hard_week_text(days=7, st=None):
    st = st or load()
    d = hard_week(days, st)
    lines = ["😤 <b>الملفات الصعبة</b> — آخر %d يوم" % int(days), ""]
    if not d["done"] and not d["left"]:
        lines.append("مفيش ملفات معلّمة صعبة.")
        lines.append("")
        lines.append("علّم ملف صعب: <code>/hard fiqh درس 3</code>")
        return "\n".join(lines)
    lines.append("خلصت <b>%d</b> صعب الأسبوع ده · فاضل <b>%d</b>"
                 % (len(d["done"]), len(d["left"])))
    if d["done"]:
        lines.append("")
        lines.append("<b>اللي خلصته:</b>")
        for r in d["done"][:4]:
            lines.append("• %s — %s" % (_esc(_clip(r["title"], 40)), _esc(r["name"])))
    if d["left"]:
        lines.append("")
        lines.append("<b>لسه محتاج:</b>")
        for r in d["left"][:5]:
            lines.append("• %s — %s" % (_esc(_clip(r["title"], 40)), _esc(r["name"])))
        lines.append("")
        lines.append("ابدأ بواحد بس: <code>/focus 25</code>")
    return "\n".join(lines)


# ------------------------------------------------------------------ آخر الدرجات وإعادة جدولة الخطة
def grade_recent(limit=7, st=None):
    """آخر N درجة في كل المواد — الأحدث الأول."""
    st = st or load()
    out = []
    for sid, rows in (st.get("grades") or {}).items():
        sec = section(sid) or {}
        for r in (rows or []):
            if not isinstance(r, dict):
                continue
            try:
                m = float(r.get("m") or 0)
                sc = float(r.get("s") or 0)
            except (TypeError, ValueError):
                continue
            if m <= 0:
                continue
            out.append({"sid": sid, "name": sec.get("n") or sec.get("t") or sid,
                        "t": str(r.get("t") or ""), "d": str(r.get("d") or ""),
                        "pct": 100.0 * sc / m, "s": sc, "m": m})
    out.sort(key=lambda r: (r["d"], r["pct"]), reverse=True)
    return out[:int(limit)]


def grade_recent_text(limit=7, st=None):
    rows = grade_recent(limit, st)
    lines = ["🧮 <b>آخر درجاتك</b>", ""]
    if not rows:
        lines.append("مفيش درجات مسجلة.")
        lines.append("")
        lines.append("سجّل أول درجة: <code>/grade fiqh 18/20</code>")
        return "\n".join(lines)
    for r in rows:
        name = ("%s — %s" % (_esc(r["name"]), _esc(r["t"]))) if r["t"] else _esc(r["name"])
        lines.append("• %s: <b>%d%%</b> (%g/%g) <i>%s</i>"
                     % (name, int(round(r["pct"])), r["s"], r["m"], r["d"]))
    avg = sum(r["pct"] for r in rows) / float(len(rows))
    best = max(rows, key=lambda r: r["pct"])
    worst = min(rows, key=lambda r: r["pct"])
    lines.append("")
    lines.append("المتوسط: <b>%d%%</b> · أعلى: %s (%d%%) · أقل: %s (%d%%)"
                 % (int(round(avg)), _esc(best["name"]), int(round(best["pct"])),
                    _esc(worst["name"]), int(round(worst["pct"]))))
    if worst["pct"] < 60:
        lines.append("")
        lines.append("💡 %s محتاجة شغل: <code>/target %s %d</code>"
                     % (_esc(worst["name"]), worst["sid"], int(min(95, worst["pct"] + 15))))
    return "\n".join(lines)


def plan_fix(st=None):
    """يعيد جدولة الملفات اللي قاعدة في الخطة من ٥ أيام أو أكتر — ترجعها النهارده."""
    st = st or load()
    assigned = assign_plan_days(st)
    cutoff = (dt.date.fromisoformat(today()) - dt.timedelta(days=5)).isoformat()
    moved = []
    for sid, idx, item in all_items():
        k = key(sid, item.get("t"))
        rec = st["items"].get(k) or {}
        if rec.get("done"):
            continue
        day = str(assigned.get(k) or "")
        if day and day < cutoff:
            assigned[k] = today()
            moved.append({"sid": sid, "title": item.get("t") or "ملف", "was": day})
    if moved:
        st["plan_assigned"] = assigned
        save(st)
    return moved


def plan_fix_text(st=None):
    st = st or load()
    moved = plan_fix(st)
    lines = ["🔄 <b>إعادة جدولة الخطة</b>", ""]
    if not moved:
        lines.append("مفيش ملفات قاعدة في الخطة من ٥ أيام — الخطة نضيفة ✅")
        lines.append("")
        lines.append("شوف خطة النهارده: <code>/plan</code>")
        return "\n".join(lines)
    lines.append("رجّعت <b>%d</b> ملف للنهارده:" % len(moved))
    for m in moved[:8]:
        sec = section(m["sid"]) or {}
        lines.append("• %s — %s <i>(كانت من %s)</i>"
                     % (_esc(sec.get("n") or m["sid"]), _esc(_clip(m["title"], 40)), m["was"]))
    if len(moved) > 8:
        lines.append("• ... و%d غيرهم" % (len(moved) - 8))
    lines.append("")
    lines.append("ابدأ بأول واحد: <code>/plan</code>")
    return "\n".join(lines)


# ------------------------------------------------------------------ جلساتي وأهداف الدرجات
def session_stats(days=30, st=None):
    """إحصائيات جلسات التركيز: العدد، المتوسط، الأطول، وأحسن يوم."""
    st = st or load()
    since = (dt.date.fromisoformat(today()) - dt.timedelta(days=max(1, int(days)) - 1)).isoformat()
    rows = []
    for r in (st.get("sessions_log") or []):
        if not isinstance(r, dict):
            continue
        if str(r.get("ts") or "")[:10] < since:
            continue
        try:
            m = int(r.get("min") or 0)
        except (TypeError, ValueError):
            continue
        if m > 0:
            rows.append({"d": str(r.get("ts") or "")[:10], "min": m})
    if not rows:
        return {"days": int(days), "count": 0, "total": 0, "avg": 0.0, "best": 0,
                "best_day": "", "per_day": 0.0}
    total = sum(r["min"] for r in rows)
    by_day = {}
    for r in rows:
        by_day[r["d"]] = by_day.get(r["d"], 0) + r["min"]
    best_day = max(by_day.items(), key=lambda kv: (kv[1], kv[0]))
    return {"days": int(days), "count": len(rows), "total": total,
            "avg": total / float(len(rows)), "best": max(r["min"] for r in rows),
            "best_day": best_day[0], "per_day": total / float(max(1, int(days))),
            "days_active": len(by_day)}


def session_stats_text(days=30, st=None):
    st = st or load()
    s = session_stats(days, st)
    lines = ["⏱ <b>جلساتي</b> — آخر %d يوم" % s["days"], ""]
    if not s["count"]:
        lines.append("مفيش جلسات مسجلة في الفترة دي.")
        lines.append("")
        lines.append("ابدأ جلسة: <code>/focus 25</code>")
        return "\n".join(lines)
    lines.append("عدد الجلسات: <b>%d</b> في <b>%d</b> يوم" % (s["count"], s["days_active"]))
    lines.append("إجمالي: <b>%d</b> دقيقة (%0.0f دقيقة/يوم)" % (s["total"], s["per_day"]))
    lines.append("متوسط الجلسة: <b>%0.1f</b> دقيقة" % s["avg"])
    lines.append("أطول جلسة: <b>%d</b> دقيقة" % s["best"])
    if s["best_day"]:
        lines.append("أحسن يوم: <b>%s</b>" % s["best_day"])
    lines.append("")
    if s["avg"] < 15:
        lines.append("💡 جلساتك قصيرة — جرّب ٢٥ دقيقة: <code>/focus 25</code>")
    elif s["avg"] > 50:
        lines.append("💡 جلساتك طويلة — خد ٥ دقايق راحة بينها: <code>/break</code>")
    else:
        lines.append("💡 طول جلساتك مناسب — حافظ على نفس الإيقاع.")
    return "\n".join(lines)


def target_alerts(st=None):
    """أهداف درجات مستحيلة أو آمنة زيادة — عشان تظبط الهدف."""
    st = st or load()
    targets = st.get("targets") or {}
    out = []
    for sid, pct in targets.items():
        try:
            pct = float(pct)
        except (TypeError, ValueError):
            continue
        res = target_needed(sid, st)
        if not res:
            continue
        need = res.get("needed")
        sec = section(sid) or {}
        row = {"sid": sid, "name": sec.get("n") or sec.get("t") or sid,
               "target": pct, "have": res.get("have") or 0.0,
               "left": res.get("left") or 0.0, "needed": need}
        if need is None:
            row["state"] = "done"
        elif need > 100:
            row["state"] = "impossible"
        elif need <= 0:
            row["state"] = "safe"
        elif need > 90:
            row["state"] = "tight"
        else:
            row["state"] = "ok"
        out.append(row)
    order = {"impossible": 0, "tight": 1, "ok": 2, "safe": 3, "done": 4}
    out.sort(key=lambda r: (order.get(r["state"], 9), -r["target"]))
    return out


def target_alert_text(st=None):
    st = st or load()
    rows = target_alerts(st)
    lines = ["🎯 <b>أهداف درجاتك — نظرة واقعية</b>", ""]
    if not rows:
        lines.append("مفيش أهداف درجات. حدد: <code>/target fiqh 90</code>")
        return "\n".join(lines)
    for r in rows[:6]:
        head = "• <b>%s</b> — هدف %d%% (عندك %d%%)" % (
            _esc(r["name"]), int(r["target"]), int(round(r["have"])))
        if r["state"] == "impossible":
            lines.append(head)
            lines.append("  ⚠️ محتاج <b>%d%%</b> في اللي فاضل — صعب. نزّل الهدف لـ%d%%: "
                         "<code>/target %s %d</code>"
                         % (int(round(r["needed"])), int(max(r["have"] + 3, 60)),
                            r["sid"], int(max(r["have"] + 3, 60))))
        elif r["state"] == "tight":
            lines.append(head)
            lines.append("  🔥 محتاج %d%% في اللي فاضل — ممكن بس لازم تركيز."
                         % int(round(r["needed"])))
        elif r["state"] == "safe":
            lines.append(head + " ✅ في السليم")
        elif r["state"] == "done":
            lines.append(head + " ✅ خلصت الدرجات")
        else:
            lines.append(head)
            lines.append("  محتاج %d%% في اللي فاضل." % int(round(r["needed"])))
    return "\n".join(lines)


# ------------------------------------------------------------------ ملخص الأسبوع وأسباب الأخطاء أسبوعيًا
def recap_stats(days=7, st=None):
    """ملخص آخر N يوم: ملفات، تركيز، درجات، غلطات، مشتتات، طاقة."""
    st = st or load()
    since = (dt.date.fromisoformat(today()) - dt.timedelta(days=max(1, int(days)) - 1)).isoformat()
    files = 0
    for sid, _idx, item in all_items():
        rec = st["items"].get(key(sid, item.get("t"))) or {}
        if str(rec.get("done") or "")[:10] >= since:
            files += 1
    mins = 0
    for day, m in (st.get("minutes_by_day") or {}).items():
        if str(day) >= since:
            try:
                mins += int(m or 0)
            except (TypeError, ValueError):
                pass
    grades = 0
    for _sid, rows in (st.get("grades") or {}).items():
        for r in (rows or []):
            if isinstance(r, dict) and str(r.get("d") or "")[:10] >= since:
                grades += 1
    misses = len(miss_rows(None, days, st))
    dis = distraction_stats(days, st)
    moods = [int(m) for d, m in (st.get("mood") or {}).items() if str(d) >= since]
    return {"days": int(days), "files": files, "minutes": mins, "grades": grades,
            "misses": misses, "distractions": dis["count"], "distract_min": dis["minutes"],
            "mood_avg": (sum(moods) / float(len(moods))) if moods else 0.0,
            "mood_days": len(moods)}


def recap_text(days=7, st=None):
    st = st or load()
    r = recap_stats(days, st)
    lines = ["🧾 <b>ملخص آخر %d يوم</b>" % r["days"], ""]
    lines.append("📚 ملفات خلصتها: <b>%d</b>" % r["files"])
    lines.append("⏱ تركيز: <b>%d</b> دقيقة" % r["minutes"])
    if r["grades"]:
        lines.append("🧮 درجات مسجلة: <b>%d</b>" % r["grades"])
    if r["misses"]:
        lines.append("📝 غلطات مسجلة: <b>%d</b>" % r["misses"])
    if r["distractions"]:
        lines.append("📵 مشتتات: <b>%d</b> (%d دقيقة)" % (r["distractions"], r["distract_min"]))
    if r["mood_days"]:
        lines.append("🔋 متوسط طاقتك: <b>%0.1f</b> من ٥" % r["mood_avg"])
    lines.append("")
    if not (r["files"] or r["minutes"]):
        lines.append("الأسبوع فاضي — ابدأ بملف واحد النهارده: <code>/plan</code>")
        return "\n".join(lines)
    lines.append("<b>٣ خطوات للأسبوع الجاي:</b>")
    steps = 0
    if r["files"] < r["days"]:
        steps += 1
        lines.append("%d) ملف كل يوم على الأقل (<code>/dgoal 1</code>)" % steps)
    if r["distractions"] >= 3:
        steps += 1
        lines.append("%d) قلّل المشتتات — سجلها: <code>/distractstats</code>" % steps)
    if r["misses"] >= 3:
        steps += 1
        lines.append("%d) اشتغل على أسباب أخطائك: <code>/missplan</code>" % steps)
    if not r["grades"]:
        steps += 1
        lines.append("%d) سجّل درجاتك أول بأول: <code>/grade</code>" % steps)
    if steps < 3:
        lines.append("%d) كمّل بنفس الإيقاع وزوّد تركيز ١٠ دقيقة: <code>/fgoal</code>"
                     % (steps + 1))
    return "\n".join(lines)


def miss_week(days=7, st=None):
    """أسباب الأخطاء: الأسبوع الحالي مقابل اللي قبله."""
    st = st or load()
    cur = miss_reason_stats(None, days, st)
    prev_days = int(days)
    cutoff_new = (dt.date.fromisoformat(today())
                  - dt.timedelta(days=max(1, prev_days) - 1)).isoformat()
    cutoff_old = (dt.date.fromisoformat(today())
                  - dt.timedelta(days=max(1, prev_days) * 2 - 1)).isoformat()
    old = {}
    for r in (st.get("misses") or []):
        if not isinstance(r, dict):
            continue
        d = str(r.get("d") or "")
        if cutoff_old <= d < cutoff_new:
            why = str(r.get("why") or "")
            if why:
                old[why] = old.get(why, 0) + 1
    rows = []
    for why, n in cur["rows"]:
        rows.append({"why": why, "now": n, "before": old.get(why, 0),
                     "delta": n - old.get(why, 0)})
    for why, n in old.items():
        if why not in dict(cur["rows"]):
            rows.append({"why": why, "now": 0, "before": n, "delta": -n})
    rows.sort(key=lambda r: (-r["now"], -r["before"], r["why"]))
    return {"now_total": cur["total"], "before_total": sum(old.values()), "rows": rows}


def miss_week_text(days=7, st=None):
    w = miss_week(days, st)
    lines = ["📝 <b>أسباب أخطائك — أسبوع بأسبوع</b>", ""]
    if not (w["now_total"] or w["before_total"]):
        lines.append("مفيش غلطات مسجلة في الأسبوعين.")
        lines.append("")
        lines.append("سجّل أول غلطة: <code>/miss fiqh غفلة</code>")
        return "\n".join(lines)
    diff = w["now_total"] - w["before_total"]
    arrow = "🔽" if diff < 0 else ("🔼" if diff > 0 else "➡️")
    lines.append("الأسبوع ده: <b>%d</b> غلطة · اللي فات: <b>%d</b> (%s %+d)"
                 % (w["now_total"], w["before_total"], arrow, diff))
    lines.append("")
    for r in w["rows"][:5]:
        sign = "+" if r["delta"] > 0 else ""
        lines.append("• <b>%s</b>: %d ← %d (%s%d)"
                     % (_esc(r["why"]), r["now"], r["before"], sign, r["delta"]))
    top = w["rows"][0] if w["rows"] else None
    if top and top["now"]:
        lines.append("")
        advice = MISS_ADVICE.get(top["why"])
        if advice:
            lines.append("💡 " + advice)
    return "\n".join(lines)


# ------------------------------------------------------------------ ترتيب مذاكرة الامتحان وخطة الأخطاء
def exam_order(limit=6, st=None):
    """أقرب امتحان: ترتيب الملفات المتبقية (الصعب الأول، وبعدين اللي لسه ما اتلمسش)."""
    st = st or load()
    exams = exam_rows(st)
    if not exams:
        return None, []
    near = exams[0]
    sid = near["k"]
    assigned = assign_plan_days(st)
    rows = []
    for s_id, idx, item in all_items():
        if s_id != sid:
            continue
        title = item.get("t") or "ملف"
        rec = st["items"].get(key(s_id, title)) or {}
        if rec.get("done"):
            continue
        hard = 1 if rec.get("hard") else 0
        day = str(assigned.get(key(s_id, title)) or "")
        rows.append({"sid": s_id, "idx": idx, "title": title,
                     "hard": hard, "day": day})
    rows.sort(key=lambda r: (-r["hard"], r["day"] or "9999-99-99", r["idx"]))
    return near, rows[:int(limit)]


def exam_order_text(st=None):
    st = st or load()
    near, rows = exam_order(st=st)
    lines = ["📋 <b>ترتيب مذاكرة أقرب امتحان</b>", ""]
    if not near:
        lines.append("مفيش امتحان مسجل. سجله: <code>/exam fiqh 2026-12-31</code>")
        return "\n".join(lines)
    lines.append("<b>%s</b> — %s" % (_esc(near["n"]), _days_text(near["days"])))
    lines.append("")
    if not rows:
        lines.append("كل ملفات المادة خلصت ✅ راجع بس: <code>/sprint</code>")
        return "\n".join(lines)
    for i, r in enumerate(rows, 1):
        bits = []
        if r["hard"]:
            bits.append("صعب")
        if not r["day"]:
            bits.append("لسه ما دخلش الخطة")
        tail = (" · " + " · ".join(bits)) if bits else ""
        lines.append("%d) %s%s" % (i, _esc(_clip(r["title"], 50)), tail))
    lines.append("")
    lines.append("ابدأ بالأول، وبعد كل ملف: <code>/done %s %s</code>"
                 % (rows[0]["sid"], rows[0]["title"]))
    return "\n".join(lines)


def miss_plan(st=None, days=30):
    """خطة عملية من أسباب أخطائك: أكتر سبب في كل مادة + خطوة."""
    st = st or load()
    rows = miss_rows(None, days, st)
    if not rows:
        return []
    per = {}
    for r in rows:
        sid = str(r.get("sid") or "")
        why = str(r.get("why") or "")
        if not sid or not why:
            continue
        per.setdefault(sid, {}).setdefault(why, 0)
        per[sid][why] += 1
    out = []
    for sid, agg in per.items():
        top_why, n = sorted(agg.items(), key=lambda kv: (-kv[1], kv[0]))[0]
        sec = section(sid) or {}
        out.append({"sid": sid, "name": sec.get("n") or sec.get("t") or sid,
                    "why": top_why, "n": n, "total": sum(agg.values()),
                    "advice": MISS_ADVICE.get(top_why, "")})
    out.sort(key=lambda r: -r["n"])
    return out


def miss_plan_text(days=30, st=None):
    st = st or load()
    plan = miss_plan(st=st, days=days)
    lines = ["🧭 <b>خطة من أخطائك</b> — آخر %d يوم" % int(days), ""]
    if not plan:
        lines.append("مفيش غلطات مسجلة.")
        lines.append("")
        lines.append("سجّل أول غلطة: <code>/miss fiqh غفلة</code>")
        return "\n".join(lines)
    for p in plan[:4]:
        lines.append("<b>%s</b> — %s (%d من %d)" % (
            _esc(p["name"]), _esc(p["why"]), p["n"], p["total"]))
        if p["advice"]:
            lines.append("  💡 " + p["advice"])
    lines.append("")
    top = plan[0]
    lines.append("ابدأ بـ<b>%s</b> — افتح ملفاتها من <code>/board</code> واختار واحد."
                 % _esc(top["name"]))
    return "\n".join(lines)


# ------------------------------------------------------------------ نزول الدرجات والطاقة
def grade_drops(min_drop=10.0, st=None):
    """المواد اللي آخر درجة فيها نزلت بشكل واضح عن متوسطها."""
    st = st or load()
    out = []
    for sid, rows in (st.get("grades") or {}).items():
        pcts = []
        for r in (rows or []):
            if not isinstance(r, dict):
                continue
            try:
                m = float(r.get("m") or 0)
                sc = float(r.get("s") or 0)
            except (TypeError, ValueError):
                continue
            if m > 0:
                pcts.append(100.0 * sc / m)
        if len(pcts) < 2:
            continue
        before = pcts[:-1]
        avg = sum(before) / len(before)
        last = pcts[-1]
        drop = avg - last
        if drop >= float(min_drop):
            sec = section(sid) or {}
            out.append({"sid": sid, "name": sec.get("n") or sec.get("t") or sid,
                        "avg": avg, "last": last, "drop": drop, "n": len(pcts)})
    out.sort(key=lambda r: -r["drop"])
    return out


def gradedrop_text(st=None):
    st = st or load()
    drops = grade_drops(st=st)
    lines = ["📉 <b>نزول درجات</b>", ""]
    if not drops:
        lines.append("مفيش مادة درجاتها نزلت بشكل واضح ✅")
        lines.append("")
        lines.append("لما تسجل درجات كل امتحان، هنا هتشوف أي مادة بتضعف.")
        return "\n".join(lines)
    for d in drops[:4]:
        lines.append("• <b>%s</b>: %d%% ← كنت %d%% (نزلت %d)" % (
            _esc(d["name"]), int(round(d["last"])), int(round(d["avg"])), int(round(d["drop"]))))
    lines.append("")
    top = drops[0]
    lines.append("💡 ابدأ بـ<b>%s</b>: راجع آخر ملف فيها، وسجّل السبب: "
                 "<code>/miss %s غفلة</code>" % (_esc(top["name"]), top["sid"]))
    lines.append("ولو محتاج خطة: <code>/target %s %d</code>" % (top["sid"], int(round(top["avg"]))))
    return "\n".join(lines)


def energy_stats(days=30, st=None):
    """علاقة طاقتك اليومية (mood) بإنتاجك: ملفات ودقايق تركيز."""
    st = st or load()
    mood = st.get("mood") or {}
    act = {d: (f, m) for d, f, m in day_activity(st, days)}
    hi, lo = [], []
    for day, mv in mood.items():
        if day not in act:
            continue
        try:
            mv = int(mv)
        except (TypeError, ValueError):
            continue
        pair = act[day]
        if mv >= 4:
            hi.append(pair)
        elif mv <= 2:
            lo.append(pair)

    def avg(rows, i):
        return (sum(r[i] for r in rows) / float(len(rows))) if rows else 0.0

    return {"high_days": len(hi), "low_days": len(lo),
            "high_files": avg(hi, 0), "low_files": avg(lo, 0),
            "high_min": avg(hi, 1), "low_min": avg(lo, 1)}


def energy_text(st=None):
    st = st or load()
    e = energy_stats(st=st)
    lines = ["🔋 <b>طاقتك وإنتاجك</b> — آخر ٣٠ يوم", ""]
    if e["high_days"] + e["low_days"] < 3:
        lines.append("محتاج تسجل طاقتك كام يوم الأول: <code>/mood 4</code>")
        lines.append("")
        lines.append("بعد كده هقارن أيام طاقتك العالية بأيامك الواطية.")
        return "\n".join(lines)
    lines.append("أيام طاقة عالية (٤–٥): <b>%d</b> يوم" % e["high_days"])
    lines.append("  متوسط %0.1f ملف · %d دقيقة تركيز"
                 % (e["high_files"], int(round(e["high_min"]))))
    lines.append("أيام طاقة واطية (١–٢): <b>%d</b> يوم" % e["low_days"])
    lines.append("  متوسط %0.1f ملف · %d دقيقة تركيز"
                 % (e["low_files"], int(round(e["low_min"]))))
    lines.append("")
    if e["high_days"] and e["low_days"]:
        diff = e["high_files"] - e["low_files"]
        if diff >= 0.5:
            lines.append("💡 في أيام طاقتك العالية بتخلص ملفات أكتر بـ%0.1f." % diff)
            lines.append("خطّط الملفات الصعبة في الأيام دي، والسهل في الأيام الواطية.")
        elif diff <= -0.5:
            lines.append("💡 غريب: أيام طاقتك الواطية بتخلص فيها أكتر — يمكن بتذاكر وقت أطول؟")
        else:
            lines.append("💡 إنتاجك ثابت مهما كانت طاقتك — عادة قوية.")
    else:
        lines.append("💡 محتاج أيام من النوعين عشان المقارنة تبان. سجّل طاقتك كل يوم.")
    return "\n".join(lines)


# ------------------------------------------------------------------ سجل المشتتات وأسباب الأخطاء
MISS_REASONS = [
    ("غفلة", ("غفلة", "غفله", "تركيز", "استعجال", "استعجلت", "careless")),
    ("مش فاهم", ("مش فاهم", "مشفاهم", "مش فاهمه", "مفهمتش", "صعب", "مش عارف", "don't know")),
    ("نسيان", ("نسيان", "نسيت", "نسي", "ناسي", "نسيt")),
    ("قراءة السؤال", ("قراءة", "قراه", "قرأت", "مقريتش", "السؤال", "read")),
    ("وقت", ("وقت", "مفيش وقت", "الوقت", "ضيق الوقت", "time")),
]


def _miss_reason_key(raw):
    """يحوّل سبب الغلط الحر لمفتاح من القائمة (أو النص زي ما هو)."""
    t = (raw or "").strip().lower().replace("_", " ")
    if not t:
        return ""
    for key, aliases in MISS_REASONS:
        for a in aliases:
            if a in t or t in a:
                return key
    return (raw or "").strip()[:30]


def add_distraction(what, minutes=0, st=None):
    """يسجل مشتت حصل أثناء المذاكرة."""
    st = st or load()
    w = (what or "").strip()[:40]
    if not w:
        return False, "اكتب السبب: /distract الموبايل 10"
    try:
        m = int(float(minutes or 0))
    except (TypeError, ValueError):
        return False, "الدقايق لازم رقم: /distract الموبايل 10"
    if m < 0 or m > 600:
        return False, "الدقايق من ٠ لـ ٦٠٠."
    rows = st.setdefault("distractions", [])
    rows.append({"d": today(), "t": now_local().isoformat(timespec="seconds"),
                 "w": w, "m": m})
    st["distractions"] = rows[-400:]
    save(st)
    tail = (" (%d دقيقة)" % m) if m else ""
    return True, "📵 اتسجل: <b>%s</b>%s" % (_esc(w), tail)


def distraction_rows(days=7, st=None):
    st = st or load()
    since = (dt.date.fromisoformat(today()) - dt.timedelta(days=max(0, int(days) - 1))).isoformat()
    return [r for r in (st.get("distractions") or [])
            if isinstance(r, dict) and str(r.get("d") or "") >= since]


def distraction_stats(days=7, st=None):
    """أكتر المشتتات تكرارًا + إجمالي الدقايق."""
    rows = distraction_rows(days, st)
    agg = {}
    for r in rows:
        k = str(r.get("w") or "").strip()
        if not k:
            continue
        cur = agg.setdefault(k, {"w": k, "n": 0, "m": 0})
        cur["n"] += 1
        try:
            cur["m"] += int(r.get("m") or 0)
        except (TypeError, ValueError):
            pass
    top = sorted(agg.values(), key=lambda r: (-r["n"], -r["m"], r["w"]))
    return {"days": int(days), "count": len(rows), "minutes": sum(int(r.get("m") or 0) for r in rows),
            "top": top}


def distraction_text(days=7, st=None):
    st = st or load()
    s = distraction_stats(days, st)
    lines = ["📵 <b>سجل المشتتات</b> — آخر %d يوم" % s["days"], ""]
    if not s["count"]:
        lines.append("مفيش مشتتات مسجلة ✅")
        lines.append("")
        lines.append("لما حاجة تقطعك سجّلها: <code>/distract الموبايل 10</code>")
        return "\n".join(lines)
    lines.append("عدد المرات: <b>%d</b> · الوقت الضايع: <b>%d</b> دقيقة" % (s["count"], s["minutes"]))
    lines.append("")
    lines.append("<b>أكتر حاجة بتقطعك:</b>")
    for r in s["top"][:5]:
        extra = (" · %d دقيقة" % r["m"]) if r["m"] else ""
        lines.append("• %s — %d مرة%s" % (_esc(r["w"]), r["n"], extra))
    top = s["top"][0]
    lines.append("")
    if top["n"] >= 3:
        lines.append("💡 «%s» اتكرر %d مرة. جرّب تحطه بعيد عنك في أول ٢٥ دقيقة تركيز."
                     % (_esc(top["w"]), top["n"]))
    else:
        lines.append("💡 سجّل كل مرة تقطعك أسبوع كامل، وهتشوف نمط واضح.")
    return "\n".join(lines)


def _split_miss_args(text):
    """يفصل سبب الغلطة عن اسم الملف: «غفلة درس ٣» → (غفلة, درس ٣)."""
    words = str(text or "").split()
    for i in range(1, len(words) + 1):
        cand = " ".join(words[:i])
        low = cand.strip().lower()
        for key, aliases in MISS_REASONS:
            if low == key or low in [a.lower() for a in aliases]:
                return cand, " ".join(words[i:]).strip()
    return str(text or "").strip(), ""


def add_miss(sid, reason, title="", st=None):
    """يسجل غلطة في مادة وسببها — واختياريًا الملف اللي غلطت فيه."""
    st = st or load()
    sec = section(sid)
    if not sec:
        return False, "المادة «%s» مش موجودة." % sid
    key = _miss_reason_key(reason)
    if not key:
        return False, ("اكتب السبب: <code>/miss %s غفلة</code>\n"
                       "الأسباب: غفلة · مش فاهم · نسيان · قراءة السؤال · وقت" % sid)
    rows = st.setdefault("misses", [])
    rec = {"d": today(), "sid": sid, "why": key}
    title = str(title or "").strip()[:60]
    if title:
        rec["f"] = title
    rows.append(rec)
    st["misses"] = rows[-500:]
    save(st)
    if title:
        return True, "📝 اتسجلت غلطة في <b>%s</b> — %s — السبب: <b>%s</b>" % (
            _esc(sec.get("n") or sec.get("t") or sid), _esc(title), _esc(key))
    return True, "📝 اتسجلت غلطة في <b>%s</b> — السبب: <b>%s</b>" % (
        _esc(sec.get("n") or sec.get("t") or sid), _esc(key))


def miss_rows(sid=None, days=30, st=None):
    st = st or load()
    since = (dt.date.fromisoformat(today()) - dt.timedelta(days=max(0, int(days) - 1))).isoformat()
    out = []
    for r in (st.get("misses") or []):
        if not isinstance(r, dict) or str(r.get("d") or "") < since:
            continue
        if sid and str(r.get("sid")) != str(sid):
            continue
        out.append(r)
    return out


def miss_reason_stats(sid=None, days=30, st=None):
    rows = miss_rows(sid, days, st)
    agg = {}
    for r in rows:
        k = str(r.get("why") or "").strip()
        if not k:
            continue
        agg[k] = agg.get(k, 0) + 1
    total = sum(agg.values())
    ranked = sorted(agg.items(), key=lambda kv: (-kv[1], kv[0]))
    return {"total": total, "rows": ranked,
            "pct": {k: (100.0 * n / total if total else 0.0) for k, n in ranked}}


MISS_ADVICE = {
    "غفلة": "الغلط مش في الفهم — اقرأ السؤال مرتين وقبل ما تسلّم راجع الحل.",
    "مش فاهم": "ده محتاج مذاكرة مش مراجعة: ارجع للشرح، وبعدها حل ٣ أسئلة على نفس الجزء.",
    "نسيان": "المعلومة محتاجة تكرار متباعد — حط الملف في المراجعة وارجع له بعد يومين.",
    "قراءة السؤال": "بطّأ في القراءة وحدد المطلوب قبل ما تبدأ الحل.",
    "وقت": "درّب نفسك على وقت محدد لكل سؤال، وسيب آخر ٥ دقايق للمراجعة.",
}


def miss_text(sid=None, days=30, st=None):
    st = st or load()
    stats = miss_reason_stats(sid, days, st)
    title = "أسباب أخطائك"
    if sid and (section(sid) or {}).get("t"):
        title += " في %s" % _esc(section(sid)["t"])
    lines = ["📝 <b>%s</b> — آخر %d يوم" % (title, int(days)), ""]
    if not stats["total"]:
        lines.append("مفيش غلطات مسجلة.")
        lines.append("")
        example = "/miss %s غفلة" % (sid or "fiqh")
        lines.append("سجّل أول غلطة: <code>%s</code>" % example)
        return "\n".join(lines)
    lines.append("إجمالي: <b>%d</b> غلطة" % stats["total"])
    lines.append("")
    for k, n in stats["rows"][:5]:
        pct = int(round(stats["pct"][k]))
        lines.append("• <b>%s</b> — %d (%d%%)" % (_esc(k), n, pct))
    top = stats["rows"][0][0]
    advice = MISS_ADVICE.get(top)
    if advice:
        lines.append("")
        lines.append("💡 " + advice)
    return "\n".join(lines)


# ------------------------------------------------------------------ توقع النتيجة وأفضل يوم
def projected_grades(st=None):
    """لكل مادة: الحالي بالوزن، والمتوقع لو كمّلت بنفس المتوسط."""
    st = st or load()
    out = []
    for sid in (st.get("grades") or {}):
        rows = [r for r in ((st.get("grades") or {}).get(sid) or [])
                if isinstance(r, dict) and float(r.get("m") or 0) > 0]
        if not rows:
            continue
        pcts = [100.0 * float(r["s"]) / float(r["m"]) for r in rows]
        avg = sum(pcts) / len(pcts)
        weighted = [r for r in rows if float(r.get("w") or 0) > 0]
        if weighted and len(weighted) == len(rows):
            used = min(100.0, sum(float(r["w"]) for r in weighted))
            have = sum(100.0 * float(r["s"]) / float(r["m"]) * float(r["w"]) / 100.0
                       for r in weighted)
            projected = have + avg * (100.0 - used) / 100.0
        else:
            used = 0.0
            have = avg
            projected = avg
        out.append({"sid": sid, "n": (section(sid) or {}).get("n") or sid,
                    "avg": avg, "have": have, "used": used, "projected": projected})
    out.sort(key=lambda r: -r["projected"])
    return out


def projection_text(st=None):
    st = st or load()
    rows = projected_grades(st)
    lines = ["🔮 <b>متوقع مجموعك</b>", ""]
    if not rows:
        lines.append("مفيش درجات مسجلة لسه — سجّل درجة: <code>/grade fiqh 18/20</code>")
        return "\n".join(lines)
    for r in rows:
        extra = ""
        if r["used"]:
            extra = " · اتقفل %d%% بالوزن" % int(round(r["used"]))
        lines.append("• <b>%s</b>: متوسطك %d%% ← متوقع <b>%d%%</b>%s" % (
            r["n"], int(round(r["avg"])), int(round(r["projected"])), extra))
    overall = sum(r["projected"] for r in rows) / len(rows)
    lines.append("")
    lines.append("الإجمالي المتوقع: <b>%d%%</b> — %s" % (
        int(round(overall)), grade_label(overall)))
    weakest = min(rows, key=lambda r: r["projected"])
    if len(rows) > 1:
        lines.append("أضعف مادة متوقعة: <b>%s</b> (%d%%) — ابدأ بيها." % (
            weakest["n"], int(round(weakest["projected"]))))
    lines.append("")
    lines.append("التوقع مبني على متوسطك الحالي — كل درجة أحسن ترفعه.")
    return "\n".join(lines)


def best_weekday(st=None):
    """أكتر يوم في الأسبوع بتنجز فيه — (قائمة, أفضل يوم)."""
    st = st or load()
    counts = [0] * 7
    for _sid, _idx, item in all_items():
        rec = st["items"].get(key(_sid, item.get("t"))) or {}
        day = str(rec.get("done") or "")[:10]
        if not day:
            continue
        try:
            counts[dt.date.fromisoformat(day).weekday()] += 1
        except ValueError:
            continue
    total = sum(counts)
    best = counts.index(max(counts)) if total else None
    return counts, best, total


def bestday_text(st=None):
    st = st or load()
    counts, best, total = best_weekday(st)
    lines = ["📅 <b>أفضل أيام أسبوعك</b>", ""]
    if not total:
        lines.append("مفيش إنجاز مسجل لسه — خلّص ملف واحد وهتلاقي يومك.")
        return "\n".join(lines)
    for i, name in enumerate(plus_weekdays()):
        n = counts[i]
        bar_txt = "█" * min(10, n) if n else "·"
        lines.append("%s %s %d" % (name, bar_txt, n))
    lines.append("")
    lines.append("أكتر يوم بتنجز فيه: <b>%s</b> (%d ملف)." % (plus_weekdays()[best], counts[best]))
    quiet = [plus_weekdays()[i] for i, n in enumerate(counts) if n == 0]
    if quiet:
        lines.append("أيام مفيهاش إنجاز: %s — جرب تحجز فيها ٢٥ دقيقة." % "، ".join(quiet[:3]))
    return "\n".join(lines)


def plus_weekdays():
    return ["الاتنين", "التلات", "الأربع", "الخميس", "الجمعة", "السبت", "الأحد"]

# ------------------------------------------------------------------ ملف الإنجاز وجودة المذاكرة
def term_summary(st=None):
    """كل أرقام الترم في قاموس واحد."""
    st = st or load()
    done, total, pct = overall(st)
    subjects = [r for r in subject_progress(st) if r["total"]]
    finished = [r for r in subjects if r["pct"] >= 100]
    gpa = gpa_value(st)
    results = exam_results(None, st)
    res_pcts = []
    for _sid, rows in (results or {}).items():
        for r in rows:
            try:
                res_pcts.append(100.0 * float(r.get("s") or 0) / float(r.get("m") or 1))
            except (TypeError, ValueError):
                continue
    by_day = st.get("minutes_by_day") or {}
    active_days = len([1 for v in by_day.values() if int(v or 0) > 0])
    notes = notes_count(st)
    best_subject = max(subjects, key=lambda r: r["pct"]) if subjects else None
    return {
        "done": done, "total": total, "pct": pct,
        "subjects": len(subjects), "finished": len(finished),
        "gpa": gpa, "exams": len(res_pcts),
        "exam_avg": (sum(res_pcts) / len(res_pcts)) if res_pcts else None,
        "minutes": int(st.get("minutes") or 0), "sessions": int(st.get("focus_sessions") or 0),
        "active_days": active_days, "notes": notes,
        "streak": int(st.get("streak") or 0), "best_streak": int(st.get("best_streak") or 0),
        "xp": int(st.get("xp") or 0),
        "best": best_subject,
    }


def summary_text(st=None):
    st = st or load()
    d = term_summary(st)
    lines = ["🎓 <b>ملف إنجازك</b>", ""]
    lines.append("المنهج: <b>%d%%</b> (%d من %d ملف)" % (d["pct"], d["done"], d["total"]))
    lines.append("المواد: <b>%d</b> — خلّصت <b>%d</b>" % (d["subjects"], d["finished"]))
    if d["best"]:
        lines.append("أقوى مادة: <b>%s</b> (%d%%)" % (d["best"]["n"], d["best"]["pct"]))
    lines.append("")
    if d["gpa"] is not None:
        lines.append("🧮 المعدل: <b>%d%%</b> — %s" % (int(round(d["gpa"])), grade_label(d["gpa"])))
    if d["exams"]:
        lines.append("📝 نتايج امتحانات مسجلة: <b>%d</b> — متوسط <b>%d%%</b>" % (
            d["exams"], int(round(d["exam_avg"] or 0))))
    lines.append("⏱ تركيز: <b>%d</b> دقيقة في <b>%d</b> جلسة" % (d["minutes"], d["sessions"]))
    lines.append("🗓 أيام فيها مذاكرة: <b>%d</b>" % d["active_days"])
    lines.append("🗒 ملاحظات: <b>%d</b>" % d["notes"])
    lines.append("🔥 السلسلة: <b>%d</b> يوم (أفضل %d)" % (d["streak"], d["best_streak"]))
    lines.append("⚡ النقاط: <b>%d</b>" % d["xp"])
    lines.append("")
    if d["pct"] >= 80:
        lines.append("💪 إنجاز كبير — باقي شوية وتخلص المنهج.")
    elif d["pct"] >= 40:
        lines.append("👌 نص الطريق — كمّل بنفس الوتيرة.")
    else:
        lines.append("💡 البداية دايماً أصعب — ملف كل يوم يفرق.")
    return "\n".join(lines)


def study_quality(st=None):
    """جودة المذاكرة: ملاحظات، مراجعة، وصعوبة الملفات."""
    st = load() if st is None else st
    done_items = []
    for sid, _idx, item in all_items():
        rec = st["items"].get(key(sid, item.get("t"))) or {}
        if rec.get("done"):
            done_items.append((sid, item.get("t") or "ملف"))
    total_done = len(done_items)
    with_notes = sum(1 for sid, title in done_items if get_note(sid, title, st))
    hard = len([1 for sid, title in done_items if is_hard(sid, title, st)])
    reviewed = sum(1 for sid, title in done_items
                   if int((st["items"].get(key(sid, title)) or {}).get("reviews") or 0) > 0)
    rev = notes_review_stats(st)
    return {"done": total_done, "with_notes": with_notes, "hard": hard,
            "reviewed": reviewed, "notes_total": rev["total"],
            "notes_never": rev["never"]}


def quality_report_text(st=None):
    st = st or load()
    q = study_quality(st)
    lines = ["🧪 <b>جودة مذاكرتك</b>", ""]
    if not q["done"]:
        lines.append("لسه مفيش ملفات مخلصة — ابدأ بملف واحد: /plan")
        return "\n".join(lines)
    note_pct = int(round(100.0 * q["with_notes"] / q["done"]))
    rev_pct = int(round(100.0 * q["reviewed"] / q["done"]))
    lines.append("ملفات خلّصتها: <b>%d</b>" % q["done"])
    lines.append("فيها ملاحظة: <b>%d</b> (%d%%)" % (q["with_notes"], note_pct))
    lines.append("اتعليم عليها صعب: <b>%d</b>" % q["hard"])
    lines.append("اتمراجعت مرة على الأقل: <b>%d</b> (%d%%)" % (q["reviewed"], rev_pct))
    if q["notes_total"]:
        lines.append("ملاحظات عمرها ما اتراجعت: <b>%d</b> من %d" % (
            q["notes_never"], q["notes_total"]))
    lines.append("")
    tips = []
    if note_pct < 40:
        tips.append("اكتب ملاحظة قصيرة على كل ملف خلصته — بتفرق في المراجعة.")
    if rev_pct < 50:
        tips.append("راجع الملفات القديمة: /review")
    if q["notes_never"]:
        tips.append("راجع ملاحظاتك: /notesreview")
    if not tips:
        lines.append("✅ مذاكرتك منظّمة — ملاحظات ومراجعة تمام.")
    else:
        lines.append("<b>عايز تتحسن؟</b>")
        for t in tips:
            lines.append("• " + t)
    return "\n".join(lines)

# ------------------------------------------------------------------ تقدم الأسبوع لكل مادة
def subject_week_delta(st=None):
    """[{sid, name, this_week, last_week, diff}] لكل مادة فيها شغل."""
    st = st or load()
    today_d = now_local().date()
    w0 = (today_d - dt.timedelta(days=6)).isoformat()
    p0 = (today_d - dt.timedelta(days=13)).isoformat()
    p1 = (today_d - dt.timedelta(days=7)).isoformat()
    counts = {}
    for sid, _idx, item in all_items():
        rec = st["items"].get(key(sid, item.get("t"))) or {}
        day = str(rec.get("done") or "")[:10]
        if not day:
            continue
        rec_c = counts.setdefault(sid, {"this": 0, "last": 0})
        if w0 <= day <= today_d.isoformat():
            rec_c["this"] += 1
        elif p0 <= day <= p1:
            rec_c["last"] += 1
    out = []
    for sid, c in counts.items():
        sec = section(sid) or {"k": sid, "n": sid}
        out.append({"sid": sid, "name": sec.get("n") or sid, "this_week": c["this"],
                    "last_week": c["last"], "diff": c["this"] - c["last"]})
    out.sort(key=lambda r: (-r["this_week"], -r["diff"], r["name"]))
    return out


def week_delta_text(st=None):
    st = st or load()
    rows = subject_week_delta(st)
    lines = ["📈 <b>تقدمك لكل مادة — الأسبوع ده مقابل اللي فات</b>", ""]
    if not rows:
        lines.append("مفيش إنجاز في آخر أسبوعين.")
        lines.append("ابدأ بملف واحد النهارده: /plan")
        return "\n".join(lines)
    total_this = sum(r["this_week"] for r in rows)
    total_last = sum(r["last_week"] for r in rows)
    for r in rows:
        if not r["this_week"] and not r["last_week"]:
            continue
        arrow = "⬆️" if r["diff"] > 0 else ("⬇️" if r["diff"] < 0 else "➡️")
        lines.append("• <b>%s</b>: <b>%d</b> الأسبوع ده · %d اللي فات %s" % (
            r["name"], r["this_week"], r["last_week"], arrow))
    lines.append("")
    diff = total_this - total_last
    lines.append("الإجمالي: <b>%d</b> الأسبوع ده مقابل <b>%d</b> اللي فات (%+d)." % (
        total_this, total_last, diff))
    if diff > 0:
        lines.append("💪 أحسن من الأسبوع اللي فات — كمّل.")
    elif diff < 0:
        lines.append("💡 أقل شوية من اللي فات — ملف واحد زيادة يفرق.")
    else:
        lines.append("➡️ نفس المستوى — جرّب تزوّد ملف.")
    return "\n".join(lines)

# ------------------------------------------------------------------ مراجعة الملاحظات
def notes_review_pool(st=None):
    """ملاحظات مرتبة للمراجعة: مواد امتحانها أقرب الأول، وبعدها الأقدم مراجعة."""
    st = st or load()
    reviewed = st.get("notes_reviewed") or {}
    exams = {r["k"]: r for r in exam_rows(st)}
    pool = []
    for sid in {str(k).split("::", 1)[0] for k in (st.get("notes") or {})}:
        for title, body in subject_notes_digest(sid, st):
            key = "%s::%s" % (sid, title)
            days = exams.get(sid, {}).get("days")
            pool.append({
                "sid": sid, "title": title, "body": body, "key": key,
                "exam_days": days if isinstance(days, int) else 999,
                "last": str(reviewed.get(key) or ""),
            })
    pool.sort(key=lambda r: (r["exam_days"], r["last"] or "0000", r["title"]))
    return pool


def notes_review(st=None, count=3):
    """٣ ملاحظات للمراجعة — (قائمة, نص)."""
    st = st or load()
    pool = notes_review_pool(st)
    if not pool:
        return [], ("🗂 <b>راجع ملاحظاتك</b>\n\nمفيش ملاحظات مسجلة لسه.\n"
                    "من أي ملف اضغط «📝 ملاحظة» واكتب اللي فهمته.")
    picked = pool[:count]
    lines = ["🗂 <b>راجع ملاحظاتك</b>", ""]
    for i, r in enumerate(picked, 1):
        name = (section(r["sid"]) or {}).get("n") or r["sid"]
        lines.append("<b>%d. %s — %s</b>" % (i, name, _clip(r["title"], 34)))
        lines.append("   %s" % _clip(r["body"], 160))
        if r["last"]:
            lines.append("   <i>آخر مراجعة: %s</i>" % r["last"][5:])
        lines.append("")
    lines.append("خلصت؟ <code>/notesreview done</code>")
    return picked, "\n".join(lines)


def notes_review_done(st=None, count=3):
    """تعليم أول N ملاحظة إنها اتراجعت النهارده."""
    st = st or load()
    pool = notes_review_pool(st)
    if not pool:
        return "مفيش ملاحظات تراجعها."
    reviewed = st.setdefault("notes_reviewed", {})
    for r in pool[:count]:
        reviewed[r["key"]] = today()
    save(st)
    return "✅ اتسجلت مراجعة %d ملاحظة النهارده." % min(count, len(pool))


def notes_review_stats(st=None):
    st = st or load()
    reviewed = st.get("notes_reviewed") or {}
    pool = notes_review_pool(st)
    done_today = sum(1 for k, d in reviewed.items() if d == today())
    return {"total": len(pool), "reviewed_today": done_today,
            "never": sum(1 for r in pool if not r["last"])}

# ------------------------------------------------------------------ ملاحظات مادة وسرعتك
def subject_notes_digest(sid, st=None):
    """[(العنوان, النص)] لكل ملاحظات مادة."""
    st = st or load()
    out = []
    for k, body in (st.get("notes") or {}).items():
        if not isinstance(body, str) or not body.strip():
            continue
        s_id, _sep, title = str(k).partition("::")
        if s_id != sid:
            continue
        out.append((title or "ملف", body.strip()))
    out.sort(key=lambda x: x[0])
    return out


def notes_digest_text(sid=None, st=None):
    st = st or load()
    if sid:
        sec = section(sid)
        if not sec:
            return "المادة «%s» مش موجودة — /board يشوف أكواد المواد." % sid
        rows = subject_notes_digest(sid, st)
        lines = ["🗒 <b>ملاحظات %s</b>" % (sec.get("n") or sid), ""]
        if not rows:
            lines.append("مفيش ملاحظات في المادة دي.")
            lines.append("زوّد واحدة من صفحة أي ملف: «📝 ملاحظة».")
            return "\n".join(lines)
        for title, body in rows[:12]:
            lines.append("• <b>%s</b>" % _clip(title, 40))
            lines.append("   %s" % _clip(body, 120))
        if len(rows) > 12:
            lines.append("<i>و%d ملاحظة كمان.</i>" % (len(rows) - 12))
        lines.append("")
        lines.append("كل ملاحظاتك CSV: /notescsv")
        return "\n".join(lines)

    lines = ["🗒 <b>ملاحظاتي حسب المادة</b>", ""]
    total = 0
    for sec in SECTIONS:
        rows = subject_notes_digest(sec["k"], st)
        if not rows:
            continue
        total += len(rows)
        lines.append("• %s — <b>%d</b> ملاحظة" % (sec.get("n") or sec["k"], len(rows)))
    if not total:
        lines.append("مفيش ملاحظات لسه.")
        lines.append("من أي ملف: «📝 ملاحظة» واكتب اللي فهمته.")
        return "\n".join(lines)
    lines.append("")
    lines.append("الإجمالي: <b>%d</b> ملاحظة. تفاصيل مادة: <code>/notes fiqh</code>" % total)
    st_rev = notes_review_stats(st)
    if st_rev["never"]:
        lines.append("ملاحظات عمرها ما اتراجعت: <b>%d</b> — /notesreview" % st_rev["never"])
    return "\n".join(lines)


def speed_table(st=None):
    """[(sid, اسم, ملفات خلصها, معدل/يوم)] لكل مادة فيها شغل."""
    st = st or load()
    out = []
    for r in subject_progress(st):
        if not r["total"]:
            continue
        done = int(r["done"])
        rate = subject_rate(r["k"], st)
        out.append({"k": r["k"], "n": r["n"], "done": done, "total": r["total"],
                    "pct": r["pct"], "rate": rate})
    out.sort(key=lambda x: -x["rate"])
    return out


def speed_text(st=None):
    st = st or load()
    rows = [r for r in speed_table(st) if r["done"]]
    lines = ["⚡ <b>سرعتك في كل مادة</b> — آخر ١٤ يوم", ""]
    if not rows:
        lines.append("مفيش إنجاز مسجل آخر أسبوعين.")
        lines.append("ابدأ بملف واحد: /plan")
        return "\n".join(lines)
    for r in rows:
        lines.append("• <b>%s</b>: %.1f ملف/يوم · خلّصت %d من %d (%d%%)" % (
            r["n"], r["rate"], r["done"], r["total"], r["pct"]))
    fastest = rows[0]
    slowest = rows[-1]
    lines.append("")
    lines.append("أسرع مادة: <b>%s</b> (%.1f/يوم)" % (fastest["n"], fastest["rate"]))
    if slowest["k"] != fastest["k"]:
        lines.append("أبطأ مادة: <b>%s</b> (%.1f/يوم)" % (slowest["n"], slowest["rate"]))
    idle = [r for r in speed_table(st) if not r["done"] and r["total"]]
    if idle:
        lines.append("")
        lines.append("مواد واقفة: " + "، ".join(r["n"] for r in idle[:4]))
        lines.append("خطة تعويض: /catchup")
    return "\n".join(lines)

# ------------------------------------------------------------------ تركيز على مادة
def focus_start_subject(sid, minutes=25, st=None):
    """بدء جلسة تركيز مربوطة بمادة عشان الدقايق تتحسب لكل مادة."""
    st = st or load()
    sec = section(sid)
    if not sec:
        return False, "المادة «%s» مش موجودة — /board يشوف الأكواد." % sid, None
    f = focus_start(minutes, sid=sid, title=sec.get("n") or sid)
    return True, ("⏱ جلسة <b>%d دقيقة</b> على <b>%s</b> بدأت.\n"
                  "اقفل كل حاجة تانية وابدأ — هقولك لما تخلص." % (
                      int(f.get("minutes") or 0), sec.get("n") or sid)), f


def minutes_by_subject(st=None, days=30):
    """دقايق التركيز لكل مادة من سجل الجلسات — {sid: دقايق}."""
    st = st or load()
    start = (now_local().date() - dt.timedelta(days=days - 1)).isoformat()
    out = {}
    for r in (st.get("sessions_log") or []):
        if not isinstance(r, dict):
            continue
        ts = str(r.get("ts") or "")[:10]
        if ts and ts < start:
            continue
        sid = str(r.get("sid") or "")
        if not sid:
            continue
        out[sid] = out.get(sid, 0) + int(r.get("min") or 0)
    return out


def focustats_text(days=30, st=None):
    st = st or load()
    by_sub = minutes_by_subject(st, days)
    total = sum(by_sub.values())
    lines = ["⏱ <b>دقايق التركيز لكل مادة</b> — آخر %d يوم" % days, ""]
    if not total:
        lines.append("لسه مفيش جلسات مربوطة بمادة.")
        lines.append("ابدأ واحدة: <code>/focus fiqh 25</code>")
        return "\n".join(lines)
    rows = sorted(by_sub.items(), key=lambda kv: -kv[1])
    for sid, mins in rows:
        name = (section(sid) or {}).get("n") or sid
        pct = int(round(100.0 * mins / total))
        bars = "█" * max(1, int(round(pct / 10.0)))
        lines.append("• <b>%s</b> — %d دقيقة (%d%%) %s" % (name, mins, pct, bars))
    lines.append("")
    lines.append("الإجمالي: <b>%d</b> دقيقة على %d مادة." % (total, len(rows)))
    top_sid, top_min = rows[0]
    lines.append("أكتر مادة ركزت فيها: <b>%s</b> (%d دقيقة)." % (
        (section(top_sid) or {}).get("n") or top_sid, top_min))
    neglected = [r["k"] for r in subject_progress(st)
                 if r["total"] and r["k"] not in by_sub]
    if neglected:
        lines.append("")
        lines.append("مواد مفيهاش تركيز مسجل: %s" % "، ".join(
            (section(k) or {}).get("n") or k for k in neglected[:4]))
    return "\n".join(lines)

# ------------------------------------------------------------------ نتيجة الامتحان وخطة التعويض
def exam_results(sid=None, st=None):
    st = st or load()
    rows = st.get("exam_results") or {}
    if sid:
        return list(rows.get(sid) or [])
    return rows


def add_exam_result(sid, score, max_score, st=None):
    """تسجيل درجة امتحان فعلي بعد ما تحله."""
    st = st or load()
    sec = section(sid)
    if not sec:
        return False, "المادة «%s» مش موجودة — /board يشوف الأكواد." % sid
    try:
        sc = float(score)
        mx = float(max_score)
    except (TypeError, ValueError):
        return False, "اكتب الدرجة كده: /examresult fiqh 18/20"
    if mx <= 0 or sc < 0 or sc > mx:
        return False, "الدرجة لازم تكون بين ٠ و%d." % int(mx)
    rows = st.setdefault("exam_results", {}).setdefault(sid, [])
    rows.append({"d": today(), "s": sc, "m": mx})
    save(st)
    pct = int(round(100.0 * sc / mx))
    return True, "📝 سجلت %d%% في %s." % (pct, sec.get("n") or sid)


def result_rows_numbered(sid, st=None):
    """نتايج مادة مرقّمة من الأقدم للأحدث."""
    st = load() if st is None else st
    rows = [r for r in (exam_results(sid, st) or []) if isinstance(r, dict)]
    return [{"n": i + 1, "d": str(r.get("d") or ""), "s": r.get("s"), "m": r.get("m")}
            for i, r in enumerate(rows)]


def del_exam_result(sid, index, st=None):
    """يحذف نتيجة امتحان اتسجلت غلط."""
    st = load() if st is None else st
    sid = (sid or "").strip()
    sec = section(sid)
    if not sec:
        return False, "المادة «%s» مش موجودة." % sid
    rows = (st.get("exam_results") or {}).get(sid) or []
    try:
        want = int(str(index).strip())
    except (TypeError, ValueError):
        return False, "اكتب رقم النتيجة: <code>/resultdel %s 2</code>" % sid
    if want < 1 or want > len(rows):
        return False, "مفيش نتيجة رقم %d في %s (عندك %d)." % (
            want, sec.get("n") or sid, len(rows))
    gone = rows.pop(want - 1)
    st.setdefault("exam_results", {})[sid] = rows
    save(st)
    pct = int(round(100.0 * float(gone.get("s") or 0) / max(1.0, float(gone.get("m") or 1))))
    return True, "🗑 اتشالت نتيجة %s: %d%% (%s)" % (
        sec.get("n") or sid, pct, str(gone.get("d") or "")[5:])


def plan_spread(sid, days, st=None):
    """يوزّع ملفات مادة لسه ما اتعملتش على الأيام الجاية — يوم بيوم، وبيتخطى أيام الامتحانات."""
    st = load() if st is None else st
    sid = (sid or "").strip()
    sec = section(sid)
    if not sec:
        return False, "المادة «%s» مش موجودة." % sid
    try:
        n = int(str(days).strip())
    except (TypeError, ValueError):
        return False, "اكتب عدد الأيام: <code>/planspread %s 7</code>" % sid
    if n < 1 or n > 60:
        return False, "عدد الأيام لازم يكون من ١ لـ ٦٠."
    todo = []
    for it in (section_full(sid) or {}).get("items") or []:
        title = str(it.get("t") or "")
        if not title:
            continue
        rec = st["items"].get(key(sid, title)) or {}
        if rec.get("done"):
            continue
        todo.append(title)
    if not todo:
        return False, "كل ملفات %s خلصت — مفيش حاجة تتوزع." % (sec.get("n") or sid)
    busy = set()
    for _s, day in (st.get("exams") or {}).items():
        busy.add(str(day or "")[:10])
    start = now_local().date()
    slots = []
    step = 0
    while len(slots) < n and step < n * 3:
        d = start + dt.timedelta(days=step)
        step += 1
        if d.isoformat() in busy:
            continue
        slots.append(d)
    if not slots:
        return False, "كل الأيام الجاية فيها امتحانات — شيل امتحان أو غيّر التاريخ."
    assigned = st.setdefault("plan_assigned", {})
    for i, title in enumerate(todo):
        assigned[key(sid, title)] = slots[i % len(slots)].isoformat()
    save(st)
    per_day = -(-len(todo) // len(slots))
    return True, "📅 وزّعت <b>%d</b> ملف من %s على <b>%d</b> يوم (حوالي %d في اليوم، من %s)." % (
        len(todo), sec.get("n") or sid, len(slots), per_day, slots[0].isoformat())


def exam_result_text(sid=None, st=None):
    st = st or load()
    if sid:
        sec = section(sid)
        if not sec:
            return "المادة «%s» مش موجودة." % sid
        rows = exam_results(sid, st)
        lines = ["📝 <b>نتايج %s</b>" % (sec.get("n") or sid), ""]
        if not rows:
            lines.append("مفيش نتايج مسجلة.")
            lines.append("سجّل: <code>/examresult %s 18/20</code>" % sid)
            return "\n".join(lines)
        pcts = []
        for r in rows[-6:]:
            pct = int(round(100.0 * float(r.get("s") or 0) / float(r.get("m") or 1)))
            pcts.append(pct)
            lines.append("• %s — %d/%d (<b>%d%%</b>)" % (
                str(r.get("d") or "")[5:], int(float(r.get("s") or 0)),
                int(float(r.get("m") or 0)), pct))
        if len(pcts) >= 2:
            diff = pcts[-1] - pcts[0]
            arrow = "⬆️" if diff > 0 else ("⬇️" if diff < 0 else "➡️")
            lines.append("")
            lines.append("%s الفرق من أول نتيجة: <b>%+d</b> نقطة." % (arrow, diff))
        target = float((st.get("targets") or {}).get(sid) or 0)
        if target and pcts:
            gap = pcts[-1] - target
            lines.append("هدفك %d%% — %s" % (
                int(target), ("عدّيته بـ %d" % int(gap)) if gap >= 0 else ("ناقصك %d" % int(-gap))))
        return "\n".join(lines)

    all_rows = exam_results(None, st)
    lines = ["📝 <b>نتايج امتحاناتك</b>", ""]
    if not all_rows:
        lines.append("مفيش نتايج مسجلة لسه.")
        lines.append("سجّل: <code>/examresult fiqh 18/20</code>")
        return "\n".join(lines)
    for k, rows in all_rows.items():
        if not rows:
            continue
        last = rows[-1]
        pct = int(round(100.0 * float(last.get("s") or 0) / float(last.get("m") or 1)))
        lines.append("• <b>%s</b>: %d%% (آخر امتحان %s) — %d نتيجة" % (
            (section(k) or {}).get("n") or k, pct, str(last.get("d") or "")[5:], len(rows)))
    lines.append("")
    lines.append("تفاصيل مادة: <code>/examresult fiqh</code>")
    return "\n".join(lines)


def catchup_plan(days=7, st=None):
    """توزيع المتأخرات على الأيام الجاية — [(تاريخ, [(sid, title, متأخر من)])]."""
    st = st or load()
    rows = overdue_items(st)
    if not rows:
        return []
    per_day = max(1, -(-len(rows) // max(1, days)))
    start = now_local().date()
    out = []
    cursor = 0
    i = 0
    while cursor < len(rows):
        chunk = rows[cursor:cursor + per_day]
        cursor += per_day
        out.append(((start + dt.timedelta(days=i)).isoformat(), chunk))
        i += 1
        if i > 60:
            break
    return out


def catchup_text(days=7, st=None):
    st = st or load()
    rows = overdue_items(st)
    lines = ["🔁 <b>خطة التعويض</b>", ""]
    if not rows:
        lines.append("✅ مفيش متأخرات — إنت ماشي مع الخطة.")
        return "\n".join(lines)
    plan = catchup_plan(days, st)
    per_day = len(plan[0][1]) if plan else 0
    lines.append("عندك <b>%d</b> ملف متأخر." % len(rows))
    lines.append("لو عملت <b>%d</b> في اليوم تخلصهم في <b>%d</b> يوم." % (per_day, len(plan)))
    lines.append("")
    for day, chunk in plan[:7]:
        label = day[5:]
        names = "، ".join(_clip(t, 22) for _s, _i, t, _d in chunk[:3])
        more = (" +%d" % (len(chunk) - 3)) if len(chunk) > 3 else ""
        lines.append("<b>%s</b> — %s%s" % (label, names, more))
    if len(plan) > 7:
        lines.append("<i>وفاضل %d يوم كمان.</i>" % (len(plan) - 7))
    lines.append("")
    lines.append("ابدأ بأقدم واحد: /overdue")
    return "\n".join(lines)

# ------------------------------------------------------------------ الالتزام بالخطة وتقدير المادة
def adherence_stats(st=None):
    """نسبة اللي خلّصته في يومه المخطط مقابل اللي اتأخر."""
    st = st or load()
    assigned = st.get("plan_assigned") or {}
    on_time = late = 0
    delay_sum = 0
    late_items = []
    for k, day in assigned.items():
        rec = st["items"].get(k) or {}
        done = str(rec.get("done") or "")[:10]
        day = str(day or "")[:10]
        if not done or not day:
            continue
        if done <= day:
            on_time += 1
        else:
            late += 1
            try:
                gap = (dt.date.fromisoformat(done) - dt.date.fromisoformat(day)).days
            except ValueError:
                gap = 0
            delay_sum += gap
            late_items.append({"k": k, "day": day, "done": done, "gap": gap})
    total = on_time + late
    pct = int(round(100.0 * on_time / total)) if total else 0
    avg_delay = (delay_sum / late) if late else 0.0
    late_items.sort(key=lambda x: -x["gap"])
    return {"on_time": on_time, "late": late, "total": total, "pct": pct,
            "avg_delay": avg_delay, "worst": late_items[:3]}


def adherence_text(st=None):
    st = st or load()
    a = adherence_stats(st)
    lines = ["🎯 <b>التزامك بالخطة</b>", ""]
    if not a["total"]:
        lines.append("لسه مفيش ملفات خلصتها وهي داخلة في خطة يوم.")
        lines.append("افتح /plan وسجّل اللي بتخلصه — وأنا أحسبلك التزامك.")
        return "\n".join(lines)
    lines.append("خلّصت في وقته: <b>%d</b> · اتأخر: <b>%d</b>" % (a["on_time"], a["late"]))
    lines.append("نسبة الالتزام: <b>%d%%</b>" % a["pct"])
    if a["late"]:
        lines.append("متوسط التأخير: <b>%.1f</b> يوم" % a["avg_delay"])
    lines.append("")
    if a["pct"] >= 80:
        lines.append("💪 التزام عالي — كمّل كده.")
    elif a["pct"] >= 50:
        lines.append("👌 نص ونص — خليك مع الخطة أكتر.")
    else:
        lines.append("💡 جرب خطة أخف: عدد أقل في اليوم، بس تخلصه.")
    if a["worst"]:
        lines.append("")
        lines.append("<b>أكتر حاجات اتأخرت:</b>")
        for w in a["worst"]:
            title = w["k"].split("::", 1)[-1]
            lines.append("• %s — %d يوم" % (_clip(title, 34), w["gap"]))
    return "\n".join(lines)


def subject_eta_text(sid, st=None):
    """تقدير إتمام مادة واحدة بمعدلك فيها، ومقارنته بتاريخ الامتحان."""
    st = st or load()
    sec = section(sid)
    if not sec:
        return "المادة «%s» مش موجودة — /board يشوف أكواد المواد." % sid
    rem = subject_remaining(sid, st)
    rate = subject_rate(sid, st)
    ex = {r["k"]: r for r in exam_rows(st)}.get(sid)
    lines = ["📈 <b>متوقع تخلص %s امتى</b>" % (sec.get("n") or sid), ""]
    lines.append("فاضل: <b>%d</b> ملف · معدلك: <b>%.1f</b> ملف/يوم." % (len(rem), rate))
    if not rem:
        lines.append("")
        lines.append("✅ المادة دي خلصت — راجع ملاحظاتك والصعب.")
        return "\n".join(lines)
    if rate <= 0:
        lines.append("")
        lines.append("⚠️ مفيش إنجاز في المادة دي آخر ١٤ يوم — مش هقدر أقدّر.")
        if ex:
            lines.append("امتحانها فاضل <b>%s</b>." % _days_text(int(ex.get("days"))))
        return "\n".join(lines)
    need_days = int(-(-len(rem) / rate))
    finish = now_local().date() + dt.timedelta(days=need_days)
    lines.append("بمعدلك ده هتخلص: <b>%s</b> (بعد %d يوم)." % (finish.isoformat(), need_days))
    if ex:
        days = int(ex.get("days"))
        if finish.isoformat() <= str(ex.get("date")):
            lines.append("امتحانك <b>%s</b> — هتخلص قبلها بـ <b>%d</b> يوم. ✅" % (
                ex.get("date"), days - need_days))
        else:
            late = need_days - days
            need = int(-(-len(rem) // max(1, days))) if days > 0 else len(rem)
            lines.append("⚠️ امتحانك <b>%s</b> — بالمعدل ده هتتأخر <b>%d</b> يوم." % (ex.get("date"), late))
            lines.append("محتاج <b>%d</b> ملف في اليوم عشان تلحق." % need)
    return "\n".join(lines)

# ------------------------------------------------------------------ المواد المهملة وجدول الدرجات
def subject_last_done(sid, st=None):
    """آخر يوم خلّصت فيه ملف في المادة (YYYY-MM-DD) أو '' لو مفيش."""
    st = st or load()
    last = ""
    for _sid, _idx, item in all_items():
        if _sid != sid:
            continue
        rec = st["items"].get(key(_sid, item.get("t"))) or {}
        day = str(rec.get("done") or "")[:10]
        if day > last:
            last = day
    return last


def neglected_subjects(days=5, st=None):
    """مواد لسه فيها شغل وبقالها فترة من غير إنجاز — الأطول أول."""
    st = st or load()
    today_d = now_local().date()
    out = []
    for r in subject_progress(st):
        if not r["total"] or r["pct"] >= 100:
            continue
        if (prefs(st).get(r["k"]) or {}).get("hide"):
            continue
        last = subject_last_done(r["k"], st)
        gap = None
        if last:
            try:
                gap = (today_d - dt.date.fromisoformat(last)).days
            except ValueError:
                gap = None
        if gap is None:
            out.append({"k": r["k"], "n": r["n"], "pct": r["pct"], "gap": None,
                        "left": r["total"] - r["done"], "last": last,
                        "reason": "مابدأتش خالص"})
        elif gap >= days:
            out.append({"k": r["k"], "n": r["n"], "pct": r["pct"], "gap": gap,
                        "left": r["total"] - r["done"], "last": last,
                        "reason": "بقالك %d يوم" % gap})
    out.sort(key=lambda x: (-(x["gap"] if x["gap"] is not None else 999), x["pct"]))
    return out


def neglected_text(days=5, st=None):
    st = st or load()
    rows = neglected_subjects(days, st)
    lines = ["😴 <b>مواد مهملة</b>", ""]
    if not rows:
        lines.append("✅ مفيش مادة مهملة — كله بيتحرك.")
        return "\n".join(lines)
    for r in rows:
        lines.append("• <b>%s</b> — %d%% · فاضل %d · %s" % (
            r["n"], r["pct"], r["left"], r["reason"]))
        rem = subject_remaining(r["k"], st)
        if rem:
            lines.append("   <i>ابدأ بـ: %s</i>" % _clip(rem[0][1], 40))
    lines.append("")
    lines.append("عايز تعمل إيه النهارده؟ /plan")
    return "\n".join(lines)


def gradeboard_text(st=None):
    """جدول درجاتك + هدفك + اللي ناقصك في كل مادة."""
    st = st or load()
    rows = gpa_rows(st)
    lines = ["🎯 <b>درجاتك وهدفك</b>", ""]
    if not rows:
        lines.append("مفيش درجات مسجلة لسه.")
        lines.append("سجّل درجة: <code>/grade fiqh 18/20</code>")
        return "\n".join(lines)
    targets = st.get("targets") or {}
    gpa = gpa_value(st)
    lines.append("المعدل: <b>%d%%</b> — %s" % (int(round(gpa or 0)), grade_label(gpa or 0)))
    lines.append("")
    for r in rows:
        target = float(targets.get(r["k"]) or 0)
        part = "• <b>%s</b>: %d%% × وزن %d" % (r["n"], int(round(r["pct"])), r["w"])
        if target:
            res = target_needed(r["k"], st) or {}
            have = res.get("have")
            need = res.get("needed")
            part += " · هدفك %d%%" % int(target)
            if need is None:
                part += " ✅"
            elif need <= 0:
                part += " ✅ عدّيت الهدف"
            elif need > 100:
                part += " ⚠️ صعب (محتاج %d%% في الباقي)" % int(round(need))
            else:
                part += " · محتاج %d%% في الباقي" % int(round(need))
        lines.append(part)
    missing = [r for r in rows if not float(targets.get(r["k"]) or 0)]
    lines.append("")
    if missing:
        lines.append("مواد من غير هدف: " + "، ".join(r["n"] for r in missing[:4]))
        lines.append("حدّد هدف: <code>/target fiqh 90</code>")
    else:
        lines.append("✅ كل موادك لها هدف.")
    return "\n".join(lines)

# ------------------------------------------------------------------ خريطة النشاط وأحسن وقت
HEAT_BLOCKS = " ▁▂▃▄▅▆▇█"


def day_activity(st=None, days=30):
    """[(تاريخ, عدد ملفات خلصتها, دقايق تركيز)] لآخر N يوم."""
    st = st or load()
    today_d = now_local().date()
    files = {}
    for _sid, _idx, item in all_items():
        rec = st["items"].get(key(_sid, item.get("t"))) or {}
        day = str(rec.get("done") or "")[:10]
        if day:
            files[day] = files.get(day, 0) + 1
    mins = st.get("minutes_by_day") or {}
    out = []
    for i in range(days - 1, -1, -1):
        d = (today_d - dt.timedelta(days=i)).isoformat()
        out.append((d, files.get(d, 0), int(mins.get(d) or 0)))
    return out


def heat_text(st=None, days=30):
    """خريطة نشاط بصرية بالنص لآخر N يوم — ملفات + دقايق تركيز."""
    st = st or load()
    rows = day_activity(st, days)
    total_files = sum(r[1] for r in rows)
    total_min = sum(r[2] for r in rows)
    active = [r for r in rows if r[1] or r[2]]
    peak = max([r[1] + r[2] / 30.0 for r in rows] or [0]) or 1
    line = ""
    for _d, f, m in rows:
        score = f + m / 30.0
        idx = int(round(8 * score / peak)) if score else 0
        line += HEAT_BLOCKS[max(0, min(8, idx))]
    lines = ["🗓 <b>خريطة نشاطك — آخر %d يوم</b>" % days, ""]
    lines.append("<code>%s</code>" % line)
    lines.append("<i>كل مربع يوم — كل ما يبقى أغمق يبقى اليوم أقوى.</i>")
    lines.append("")
    lines.append("أيام فيها نشاط: <b>%d</b> من <b>%d</b>" % (len(active), days))
    lines.append("ملفات خلصتها: <b>%d</b> · دقايق تركيز: <b>%d</b>" % (total_files, total_min))
    best = max(rows, key=lambda r: (r[1], r[2])) if rows else None
    if best and (best[1] or best[2]):
        lines.append("أقوى يوم: <b>%s</b> — %d ملف · %d دقيقة" % (best[0][5:], best[1], best[2]))
    quiet = [r[0][5:] for r in rows if not r[1] and not r[2]]
    if quiet:
        lines.append("أيام فاضية: %d (آخرها %s)" % (len(quiet), quiet[-1]))
    lines.append("")
    if total_files == 0 and total_min == 0:
        lines.append("لسه مفيش نشاط مسجل — خلّص ملف واحد وهتلاقي المربع نور.")
    elif len(active) >= days * 0.6:
        lines.append("💪 ثبات حلو — أكتر من نص الشهر فيه نشاط.")
    else:
        lines.append("💡 هدف بسيط: نور يوم جديد كل يوم، ولو بملف واحد.")
    return "\n".join(lines)


def hour_histogram(st=None):
    """(عدد الجلسات, الدقايق) لكل ساعة من 0 لـ 23 من سجل التركيز."""
    st = st or load()
    hours = [0] * 24
    mins = [0] * 24
    for r in (st.get("sessions_log") or []):
        ts = str(r.get("ts") or "")
        if len(ts) < 13:
            continue
        try:
            h = int(ts[11:13])
        except ValueError:
            continue
        if 0 <= h < 24:
            hours[h] += 1
            mins[h] += int(r.get("min") or 0)
    return hours, mins


def _hour_label(h):
    if h < 5:
        return "%d بعد منتصف الليل" % h
    if h < 12:
        return "%d الصبح" % h
    if h == 12:
        return "١٢ الضهر"
    if h < 17:
        return "%d بعد الضهر" % h
    return "%d بالليل" % h


def besttime_text(st=None):
    """أحسن وقت بتذاكر فيه، مبني على سجل جلسات التركيز."""
    st = st or load()
    hours, mins = hour_histogram(st)
    total_sessions = sum(hours)
    if not total_sessions:
        return ("⏰ <b>أحسن وقت بتذاكر فيه</b>\n\n"
                "مفيش جلسات تركيز مسجلة لسه.\n"
                "ابدأ جلسة من «⏱ تركيز» وأنا أحسبلك أحسن ساعاتك.")
    order = sorted(range(24), key=lambda h: (-mins[h], -hours[h], h))
    best = order[0]
    lines = ["⏰ <b>أحسن وقت بتذاكر فيه</b>", ""]
    lines.append("أحسن ساعة: <b>%s</b> — %d جلسة · %d دقيقة" % (
        _hour_label(best), hours[best], mins[best]))
    for h in order[1:3]:
        if mins[h] <= 0:
            continue
        lines.append("كمان: %s — %d جلسة · %d دقيقة" % (_hour_label(h), hours[h], mins[h]))
    lines.append("")
    buckets = [("الصبح (٥–١٢)", range(5, 12)), ("الضهر (١٢–١٧)", range(12, 17)),
               ("بالليل (١٧–٢٣)", range(17, 23)), ("بالفجر (٠–٥)", list(range(0, 5)) + [23])]
    for name, rng in buckets:
        s_count = sum(hours[h] for h in rng)
        m_count = sum(mins[h] for h in rng)
        if not s_count:
            continue
        lines.append("• %s: <b>%d</b> جلسة · %d دقيقة" % (name, s_count, m_count))
    lines.append("")
    lines.append("💡 جرّب تحجز <b>%s</b> كل يوم لجلسة ٢٥ دقيقة — ده وقتك اللي بتنجز فيه." % _hour_label(best))
    return "\n".join(lines)

# ------------------------------------------------------------------ الملفات الصعبة
def toggle_hard(sid, title, st=None):
    """يعلّم الملف كصعب أو يشيل العلامة — بيرجّع الحالة الجديدة."""
    st = st or load()
    k = key(sid, title)
    rec = st["items"].setdefault(k, {"done": "", "reviews": 0, "next": "", "saved": False})
    rec["hard"] = not bool(rec.get("hard"))
    touch(st)
    save(st)
    return bool(rec["hard"])


def is_hard(sid, title, st=None):
    st = st or load()
    return bool((st["items"].get(key(sid, title)) or {}).get("hard"))


def hard_items(st=None):
    """الملفات المعلّمة صعبة — اللي لسه ما خلصتش الأول."""
    st = st or load()
    out = []
    for sid, idx, item in all_items():
        rec = st["items"].get(key(sid, item.get("t"))) or {}
        if rec.get("hard"):
            out.append((sid, idx, item.get("t") or "ملف", bool(rec.get("done"))))
    out.sort(key=lambda r: r[3])
    return out


def hard_text(st=None):
    st = st or load()
    rows = hard_items(st)
    lines = ["🔥 <b>الملفات الصعبة</b>", ""]
    if not rows:
        lines.append("مفيش ملفات معلّمة صعبة.")
        lines.append("من أي ملف اضغط «🔥 صعب» عشان يرجعلك في المراجعة الأول.")
        return "\n".join(lines), {"inline_keyboard": [
            [{"text": "🔁 مراجعة", "callback_data": "p:review"}],
            [{"text": "🔙 رجوع", "callback_data": "home"}]]}
    open_rows = [r for r in rows if not r[3]]
    lines.append("عندك <b>%d</b> ملف صعب — %d منهم لسه ما خلصوش." % (len(rows), len(open_rows)))
    lines.append("")
    for sid, idx, title, done in rows[:8]:
        sec = section(sid) or {}
        mark = "✅" if done else "▫️"
        lines.append("%s %s — %s" % (mark, sec.get("n") or sid, title))
    kb = [[{"text": "🔥 %s · %s" % ((section(sid) or {}).get("n") or sid, _clip(title, 26)),
            "callback_data": "p:item:%s:%d" % (sid, idx)}] for sid, idx, title, done in rows[:6]]
    kb.append([{"text": "🔁 راجع الصعب دلوقتي", "callback_data": "p:hardrev"}])
    kb.append([{"text": "🔁 مراجعة", "callback_data": "p:review"},
               {"text": "🔙 رجوع", "callback_data": "home"}])
    return "\n".join(lines), {"inline_keyboard": kb}



# ------------------------------------------------------------------ اللي فات من خطتي
def assign_plan_days(st=None):
    """يحفظ أول يوم ظهر فيه كل ملف في الخطة — عشان نعرف المتأخرات."""
    st = st or load()
    assigned = st.get("plan_assigned")
    if not isinstance(assigned, dict):
        assigned = {}
        st["plan_assigned"] = assigned
    changed = False
    for sid, idx, item in all_items():
        k = key(sid, item.get("t"))
        rec = st["items"].get(k) or {}
        if rec.get("done"):
            continue
        if k not in assigned:
            assigned[k] = today()
            changed = True
    if changed:
        save(st)
    return assigned


def overdue_items(st=None):
    """ملفات كانت في خطتك في يوم فات ولسه ما خلصتش."""
    st = st or load()
    assigned = assign_plan_days(st)
    out = []
    for sid, idx, item in all_items():
        k = key(sid, item.get("t"))
        rec = st["items"].get(k) or {}
        if rec.get("done"):
            continue
        day = str(assigned.get(k) or "")
        if day and day < today():
            out.append((sid, idx, item.get("t") or "ملف", day))
    out.sort(key=lambda r: r[3])
    return out


def overdue_text(st=None):
    st = st or load()
    rows = overdue_items(st)
    lines = ["⏳ <b>اللي فات من خطتي</b>", ""]
    if not rows:
        lines.append("مفيش حاجة متأخرة — إنت ماشي على الخطة ✅")
        lines.append("أي ملف يظهر في خطتك ومخلصش في يومه، هتلاقيه هنا.")
        return "\n".join(lines), {"inline_keyboard": [
            [{"text": "📅 خطة الأسبوع", "callback_data": "p:weekplan"}],
            [{"text": "🔙 رجوع", "callback_data": "home"}]]}
    lines.append("عندك <b>%d</b> ملف كان في خطتك ولسه ما خلصش." % len(rows))
    lines.append("")
    for sid, idx, title, day in rows[:8]:
        sec = section(sid) or {}
        lines.append("• %s — %s <i>(من %s)</i>" % (sec.get("n") or sid, title, day[5:]))
    if len(rows) > 8:
        lines.append("<i>و%d كمان.</i>" % (len(rows) - 8))
    lines.append("")
    lines.append("ابدأ بالأقدم — دول اللي بيوقفوا الخطة.")
    kb = [[{"text": "⏳ %s · %s" % ((section(sid) or {}).get("n") or sid, _clip(title, 26)),
            "callback_data": "p:item:%s:%d" % (sid, idx)}] for sid, idx, title, day in rows[:5]]
    kb.append([{"text": "⏱ خطة اليوم بالساعات", "callback_data": "p:hours"}])
    kb.append([{"text": "🔙 رجوع", "callback_data": "home"}])
    return "\n".join(lines), {"inline_keyboard": kb}


# ------------------------------------------------------------------ هدف التركيز اليومي
FOCUS_GOALS = [30, 60, 90, 120]


def focus_goal(st=None) -> int:
    st = st or load()
    try:
        return int(st.get("focus_goal") or 0)
    except (TypeError, ValueError):
        return 0


def set_focus_goal(minutes, st=None):
    st = st or load()
    try:
        minutes = int(minutes)
    except (TypeError, ValueError):
        minutes = 0
    st["focus_goal"] = max(0, min(480, minutes))
    touch(st)
    save(st)
    return st["focus_goal"]


def focus_minutes_today(st=None) -> int:
    st = st or load()
    return int((st.get("minutes_by_day") or {}).get(today()) or 0)


def focus_goal_streak(st=None):
    """أيام ورا بعض وصلت فيها هدف التركيز."""
    st = st or load()
    goal = focus_goal(st)
    if goal <= 0:
        return 0
    by_day = st.get("minutes_by_day") or {}
    day = now_local().date()
    if int(by_day.get(day.isoformat()) or 0) < goal:
        day = day - dt.timedelta(days=1)
    streak = 0
    while streak < 365:
        if int(by_day.get(day.isoformat()) or 0) >= goal:
            streak += 1
            day = day - dt.timedelta(days=1)
        else:
            break
    return streak


def focus_goal_text(st=None):
    st = st or load()
    goal = focus_goal(st)
    today_min = focus_minutes_today(st)
    lines = ["🎯 <b>هدف التركيز اليومي</b>", ""]
    if goal <= 0:
        lines.append("مفيش هدف متظبط. اختار هدف وأنا أتابعه معاك يوم بيوم.")
    else:
        pct = min(100, int(round(100.0 * today_min / goal)))
        lines.append("هدفك: <b>%d دقيقة</b> في اليوم." % goal)
        lines.append("النهارده: <b>%d دقيقة</b>" % today_min)
        lines.append("<code>%s</code> %d%%" % (bar(pct), pct))
        left = max(0, goal - today_min)
        if left == 0:
            lines.append("✅ وصلت هدف النهارده — عاش 👏")
        else:
            lines.append("فاضل <b>%d دقيقة</b> — يعني جلسة %s." % (
                left, "قصيرة" if left <= 25 else "طويلة"))
        streak = focus_goal_streak(st)
        if streak:
            lines.append("🔥 سلسلة أيام الهدف: <b>%d يوم</b>" % streak)
    rows = []
    row = []
    for n in FOCUS_GOALS:
        row.append({"text": "🎯 %d د" % n, "callback_data": "p:fgoal:%d" % n})
        if len(row) == 2:
            rows.append(row)
            row = []
    if row:
        rows.append(row)
    if goal:
        rows.append([{"text": "🔕 شيل الهدف", "callback_data": "p:fgoal:0"}])
    rows.append([{"text": "⏱ ابدأ جلسة", "callback_data": "p:focus"},
                 {"text": "📈 سجل التركيز", "callback_data": "p:focuslog"}])
    rows.append([{"text": "🔙 رجوع", "callback_data": "home"}])
    return "\n".join(lines), {"inline_keyboard": rows}



# ------------------------------------------------------------------ إضافة ملفات لمادة
def add_help_text():
    lines = ["📥 <b>أضف ملف لمادة</b>", ""]
    lines.append("اكتب: <code>/add فقه ملف ٤</code>")
    lines.append("أو أكتر من ملف مرة واحدة بفاصلة: <code>/add فقه ملف ٤، ملف ٥</code>")
    lines.append("")
    lines.append("الملف بيتضاف في آخر قايمة المادة، وبيدخل الخطة والمراجعة زي أي ملف.")
    secs = [s for s in SECTIONS if s.get("k")]
    if secs:
        lines.append("<b>موادك:</b> " + " · ".join("%s (%s)" % (s.get("n") or s["k"], s["k"])
                                                   for s in secs[:8]))
    return "\n".join(lines)


def add_items(sid, titles):
    """يضيف أكتر من ملف: بيرجّع (عدد اللي اتضاف، رسايل)."""
    added, msgs = 0, []
    for title in titles:
        ok, msg = add_custom_item(sid, title)
        if ok:
            added += 1
        else:
            msgs.append(msg)
    return added, msgs


def custom_list_text(sid):
    rows = custom_items(sid)
    sec = section(sid) or {}
    name = sec.get("n") or sid
    lines = ["📥 <b>ملفاتك المضافة في %s</b>" % name, ""]
    if not rows:
        lines.append("مفيش ملفات مضافة هنا.")
        lines.append("أضف بـ <code>/add %s اسم الملف</code>" % sid)
        return "\n".join(lines), {"inline_keyboard": [
            [{"text": "🔙 رجوع للمادة", "callback_data": "s:" + sid}]]}
    for i, title in enumerate(rows, 1):
        done = "✅" if is_done(sid, title) else "▫️"
        lines.append("%s %d) %s" % (done, i, title))
    lines.append("")
    lines.append("اضغط على ملف تحذفه من القايمة.")
    kb = [[{"text": "🗑 " + _clip(t, 40), "callback_data": "p:delcustom:%s:%d" % (sid, i)}]
          for i, t in enumerate(rows[:8])]
    kb.append([{"text": "🔙 رجوع للمادة", "callback_data": "s:" + sid}])
    return "\n".join(lines), {"inline_keyboard": kb}


# ------------------------------------------------------------------ نسخة كاملة ZIP
def bundle_zip(st=None):
    """ملف ZIP فيه: النسخة الكاملة JSON + الملاحظات CSV + الدرجات CSV + التقويم ICS."""
    import zipfile

    st = st or load()
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("yosef-backup.json", backup_bytes())
        try:
            zf.writestr("yosef-notes.csv", notes_csv(st))
        except Exception:  # noqa: BLE001
            pass
        try:
            zf.writestr("yosef-grades.csv", grades_csv(st))
        except Exception:  # noqa: BLE001
            pass
        try:
            zf.writestr("yosef-plan.ics", week_ics(st))
        except Exception:  # noqa: BLE001
            pass
        readme = ("نسخة كاملة من تقدمك — %s\n"
                  "yosef-backup.json: كل حاجة (تستوردها بـ /restore)\n"
                  "yosef-notes.csv: ملاحظاتك\n"
                  "yosef-grades.csv: درجاتك\n"
                  "yosef-plan.ics: خطة الأسبوع ومواعيد الامتحانات\n" % now_local().isoformat(timespec="minutes"))
        zf.writestr("اقرأني.txt", readme)
    return buf.getvalue()


def bundle_text(st=None):
    st = st or load()
    done, total, pct = overall(st)
    lines = ["📦 <b>نسخة كاملة من كل حاجتي</b>", ""]
    lines.append("هيوصلك ملف ZIP فيه:")
    lines.append("• نسخة كاملة تقدر ترجّعها بأمر /restore")
    lines.append("• ملاحظاتك CSV (%d ملاحظة)" % notes_count(st))
    lines.append("• درجاتك CSV")
    lines.append("• خطة الأسبوع ومواعيد الامتحانات ICS")
    lines.append("")
    lines.append("تقدمك دلوقتي: %d%% (%d/%d ملف)" % (pct, done, total))
    return "\n".join(lines)


# ------------------------------------------------------------------ راجع الصعب
def hard_review_queue(st=None):
    """يحط الملفات الصعبة المخلّصة في مراجعة النهارده — بيرجّع عددها."""
    st = st or load()
    count = 0
    day = today()
    for sid, idx, title, done in hard_items(st):
        if not done:
            continue
        rec = st["items"].setdefault(key(sid, title),
                                     {"done": today(), "reviews": 0, "next": "", "saved": False})
        rec["next"] = day
        count += 1
    if count:
        touch(st)
        save(st)
    return count


def hard_review_text(st=None):
    st = st or load()
    rows = hard_items(st)
    left = [r for r in rows if not r[3]]
    done_rows = [r for r in rows if r[3]]
    lines = ["\U0001F501 <b>مراجعة الملفات الصعبة</b>", ""]
    if not rows:
        lines.append("مفيش ملفات معلّمة صعبة لسه.")
        lines.append("من أي ملف اضغط «\U0001F525 صعب».")
        return "\n".join(lines), {"inline_keyboard": [
            [{"text": "\U0001F525 الملفات الصعبة", "callback_data": "p:hard"}],
            [{"text": "\U0001F519 رجوع", "callback_data": "home"}]]}
    queued = hard_review_queue(st)
    if done_rows:
        lines.append("حطيت <b>%d</b> ملف صعب مخلّص في مراجعة النهارده." % queued)
    if left:
        lines.append("وفاضل <b>%d</b> ملف صعب لسه محتاج تخلصه." % len(left))
        lines.append("")
        for sid, idx, title, done in left[:5]:
            lines.append("• %s — %s" % ((section(sid) or {}).get("n") or sid, title))
    kb = [[{"text": "\U0001F4D6 %s · %s" % ((section(sid) or {}).get("n") or sid, _clip(title, 26)),
            "callback_data": "p:item:%s:%d" % (sid, idx)}] for sid, idx, title, done in left[:4]]
    if done_rows:
        kb.append([{"text": "\U0001F501 افتح المراجعة", "callback_data": "p:review"},
                   {"text": "\U0001F4CC النهارده", "callback_data": "p:today"}])
    kb.append([{"text": "\U0001F525 الملفات الصعبة", "callback_data": "p:hard"},
               {"text": "\U0001F519 رجوع", "callback_data": "home"}])
    return "\n".join(lines), {"inline_keyboard": kb}


# ------------------------------------------------------------------ تقرير أسبوعي تلقائي
def weekly_key() -> str:
    iso = now_local().isocalendar()
    return "%d-W%02d" % (iso[0], iso[1])


def weekly_report_text(st=None):
    st = st or load()
    done, total, pct = overall(st)
    week_min = 0
    start = (now_local().date() - dt.timedelta(days=6)).isoformat()
    for day, minutes in (st.get("minutes_by_day") or {}).items():
        if str(day) >= start:
            week_min += int(minutes or 0)
    rows = []
    for sid, idx, item in all_items():
        rec = st["items"].get(key(sid, item.get("t"))) or {}
        day = str(rec.get("done") or "")[:10]
        if day and day >= start:
            rows.append(item.get("t") or "ملف")
    hard = [r for r in hard_items(st) if not r[3]]
    lines = ["🗓 <b>تقرير الأسبوع</b>", ""]
    lines.append("خلصت <b>%d</b> ملف الأسبوع ده." % len(rows))
    lines.append("تقدّمك الكلي: %s <b>%d%%</b> (%d/%d)" % (bar(pct), pct, done, total))
    if week_min:
        lines.append("⏱ تركيزك: <b>%d دقيقة</b> آخر ٧ أيام." % week_min)
    if hard:
        lines.append("🔥 ملفات صعبة محتاجة شغل: <b>%d</b>" % len(hard))
    plan = week_plan(7, st)
    if plan:
        nxt = plan[0][1]
        if nxt:
            lines.append("")
            lines.append("<b>أول خطوة بكرة:</b>")
            for sid, idx, title in nxt[:3]:
                lines.append("• %s — %s" % ((section(sid) or {}).get("n") or sid, title))
    lines.append("")
    lines.append("<i>التقرير ده بيتبعتلك تلقائي كل جمعة بالليل.</i>")
    kb = {"inline_keyboard": [
        [{"text": "📅 خطة الأسبوع", "callback_data": "p:weekplan"},
         {"text": "📊 تقدمي", "callback_data": "p:stats"}],
        [{"text": "🔙 رجوع", "callback_data": "home"}]]}
    return "\n".join(lines), kb


def weekly_due(now=None):
    """تقرير الأسبوع: كل جمعة بعد ٧ بالليل، مرة واحدة في الأسبوع."""
    st = load()
    now = now or now_local()
    if now.weekday() != 4 or now.hour < 19:
        return None
    if str(st.get("last_weekly") or "") == weekly_key():
        return None
    st["last_weekly"] = weekly_key()
    save(st)
    return weekly_report_text(st)


# ------------------------------------------------------------------ جلسة تركيز على ملف
def item_focus_text(sid, index, st=None):
    """شاشة بدء جلسة تركيز مربوطة بملف معين."""
    st = st or load()
    item = find_item(sid, index)
    if not item:
        return "الملف مش موجود.", {"inline_keyboard": [
            [{"text": "🏠 الرئيسية", "callback_data": "home"}]]}
    sec = section(sid) or {}
    title = item.get("t") or "ملف"
    minutes = avg_session_minutes(st)
    lines = ["⏱ <b>تركيز على ملف</b>", ""]
    lines.append("📚 %s — %s" % (sec.get("n") or sid, title))
    lines.append("")
    lines.append("اختار مدة الجلسة، وأول ما تخلص هتتسجل في سجل الجلسات باسم الملف ده.")
    rows = [[{"text": "▶️ %d دقيقة" % minutes, "callback_data": "p:fstart:%s:%d:%d" % (sid, index, minutes)},
             {"text": "▶️ ٢٥ دقيقة", "callback_data": "p:fstart:%s:%d:25" % (sid, index)}],
            [{"text": "▶️ ٤٥ دقيقة", "callback_data": "p:fstart:%s:%d:45" % (sid, index)},
             {"text": "🔙 رجوع", "callback_data": "p:item:%s:%d" % (sid, index)}]]
    return "\n".join(lines), {"inline_keyboard": rows}

# ------------------------------------------------------------------ أزرار وواجهة
def menu_rows():
    """صفوف بتتضاف لفوق قائمة المواد."""
    return [
        [{"text": "📌 النهارده (كل حاجة)", "callback_data": "p:today"}],
        [{"text": "📈 آخر ٧ أيام", "callback_data": "p:weekstats"}],
        [{"text": "📅 خطة النهارده", "callback_data": "p:plan"},
         {"text": "📊 تقدمي", "callback_data": "p:stats"}],
        [{"text": "🔁 مراجعة", "callback_data": "p:review"},
         {"text": "⭐ المحفوظات", "callback_data": "p:saved"}],
        [{"text": "⏱ تركيز", "callback_data": "p:focus"},
         {"text": "📝 امتحاناتي", "callback_data": "p:exams"}],
        [{"text": "🔎 بحث", "callback_data": "p:findhint"},
         {"text": "⚙️ تخصيص", "callback_data": "p:prefs"}],
        [{"text": "🔥 مراجعة قبل الامتحان", "callback_data": "p:sprint"}],
        [{"text": "🗓 خطة الأسبوع", "callback_data": "p:weekplan"},
         {"text": "📤 تقريري صورة", "callback_data": "p:report"}],
        [{"text": "📈 متوقع أخلص امتى", "callback_data": "p:eta"},
         {"text": "⏱ خطة اليوم بالساعات", "callback_data": "p:hours"}],
        [{"text": "📅 صدّر التقويم ICS", "callback_data": "p:ics"},
         {"text": "📊 تقرير الشهر", "callback_data": "p:month"}],
        [{"text": "📈 سجل الجلسات", "callback_data": "p:sessions"},
         {"text": "🔥 الملفات الصعبة", "callback_data": "p:hard"}],
        [{"text": "⏳ اللي فات من خطتي", "callback_data": "p:overdue"},
         {"text": "🎯 هدف التركيز", "callback_data": "p:fgoal"}],
        [{"text": "📥 أضف ملف لمادة", "callback_data": "p:addhelp"},
         {"text": "📦 نسخة كاملة", "callback_data": "p:bundle"}],
        [{"text": "🔁 راجع الصعب", "callback_data": "p:hardrev"},
         {"text": "🗓 تقرير الأسبوع", "callback_data": "p:weekly"}],
        [{"text": "🧮 المعدل التراكمي", "callback_data": "p:gpa"},
         {"text": "🔎 بحث في الملاحظات", "callback_data": "p:notesearch"}],
        [{"text": "📌 آخر اللي اشتغلت عليه", "callback_data": "p:recent"},
         {"text": "📤 درجاتي CSV", "callback_data": "p:gradescsv"}],
        [{"text": "🎯 هدف اليوم", "callback_data": "p:dgoal"},
         {"text": "🎓 جاهزيتي", "callback_data": "p:ready"}],
        [{"text": "📚 لوحة المواد", "callback_data": "p:board"},
         {"text": "⚖️ مقارنة الأسبوعين", "callback_data": "p:twoweeks"}],
        [{"text": "📤 ابعتها واتساب", "callback_data": "p:shareplan"},
         {"text": "🗓 تقويم الشهر", "callback_data": "p:cal"},
         {"text": "📝 ملاحظة سريعة", "callback_data": "p:quicknote"}],
        [{"text": "📈 سجل التركيز", "callback_data": "p:focuslog"},
         {"text": "🗂 أرشيفي", "callback_data": "p:archive"}],
        [{"text": "🎯 أهدافي", "callback_data": "p:targets"},
         {"text": "⏰ تذكيراتي", "callback_data": "p:reminders"}],
        [{"text": "🧮 درجاتي", "callback_data": "p:grades"},
         {"text": "💾 نسخة احتياطية", "callback_data": "p:backup"}],
        [{"text": "📝 ملاحظاتي", "callback_data": "p:notes"},
         {"text": L.OWNER_LABEL, "callback_data": "p:links"}],
    ]


def item_rows(sid, index, item, st=None):
    """أزرار تحت أي ملف: خلصته/رجّع، احفظ، راجع."""
    st = st or load()
    done = is_done(sid, item.get("t"), st)
    rec = st["items"].get(key(sid, item.get("t"))) or {}
    rows = []
    rows.append([
        {"text": "↩️ رجّع (متخلصش)" if done else "✅ خلصته", "callback_data": "p:%s:%s:%s" % (
            "undo" if done else "done", sid, index)},
        {"text": "⭐ متحفظ" if rec.get("saved") else "⭐ احفظ", "callback_data": "p:save:%s:%s" % (sid, index)},
    ])
    rows.append([{"text": "⏱ تركيز على الملف", "callback_data": "p:fitem:%s:%s" % (sid, index)}])
    rows.append([{"text": "📝 ملاحظة", "callback_data": "p:note:%s:%s" % (sid, index)},
                 {"text": ("🔥 صعب ✓" if rec.get("hard") else "🔥 صعب"),
                  "callback_data": "p:hard:%s:%s" % (sid, index)}])
    if done:
        rows.append([{"text": "🔁 راجعته دلوقتي", "callback_data": "p:rev:%s:%s" % (sid, index)}])
    return rows


def _item_kb(sid, index, extra=None):
    rows = []
    if extra:
        rows.extend(extra)
    rows.append([{"text": "🔙 رجوع", "callback_data": "s:" + sid}])
    return {"inline_keyboard": rows}


def _list_kb(rows_src, prefix="p:item"):
    kb = []
    for sid, idx, title in rows_src:
        kb.append([{"text": _clip(title), "callback_data": "%s:%s:%d" % (prefix, sid, idx)}])
    kb.append([{"text": "🔙 رجوع", "callback_data": "home"}])
    return {"inline_keyboard": kb}


def _clip(text, limit=58):
    text = (text or "").strip()
    return text if len(text) <= limit else text[: limit - 1] + "…"


def handle_callback(data, sections=None):
    """يرجّع (نص، كيبورد، ملف) — ملف = (sid, index) لو لازم نبعت PDF."""
    if sections is not None:
        update_sections(sections)
    st = load()
    parts = data.split(":")
    head = parts[1] if len(parts) > 1 else ""

    if head == "plan":
        return plan_text(st), _list_kb(plan_items(3, st)), None
    if head == "examclear":
        sid = parts[2] if len(parts) > 2 else ""
        if sid:
            st.get("exams", {}).pop(sid, None)
            save(st)
        return examcheck_text(st), examcheck_kb(st), None
    if head == "mood":
        try:
            lvl = int(parts[2])
        except (IndexError, ValueError):
            lvl = 0
        ok, msg = set_mood(lvl, st)
        st = load()
        return (msg + "\n\n" + mood_text(st)), mood_kb(), None
    if head == "flash":
        sub = parts[2] if len(parts) > 2 else ""
        if sub in ("ok", "no"):
            key_ = (st.get("flash_current") or "")
            if not key_:
                text, kb = flash_text(st)
                return text, kb, None
            text, kb = flash_rate(key_, sub == "ok", st)
            return text, kb, None
        card = flash_pick(st)
        if not card:
            text, kb = flash_text(st)
            return text, kb, None
        st["flash_current"] = card["k"]
        save(st)
        if sub == "show":
            return flash_reveal(card)[0], flash_kb(), None
        return flash_card_text(card, st), flash_kb(), None
    if head == "wfiles":
        d = files_week(st)
        opts = [3, 5, 7, 10, 14]
        kb = [[{"text": "%d ملف" % n, "callback_data": "p:wfilesset:%d" % n} for n in opts[:3]],
              [{"text": "%d ملف" % n, "callback_data": "p:wfilesset:%d" % n} for n in opts[3:]],
              [{"text": "🔙 رجوع", "callback_data": "home"}]]
        return ("🎯 <b>هدف الملفات الأسبوعي</b>\n\nدلوقتي: <b>%d</b> ملف.\nاختار هدفك:"
                % d["goal"], {"inline_keyboard": kb}, None)
    if head == "wfilesset":
        try:
            n = int(parts[2])
        except (IndexError, ValueError):
            return files_week_text(st), None, None
        ok, msg = set_files_week_goal(n, st)
        return msg + "\n\n" + files_week_text(load()), None, None
    if head == "stats":
        return stats_text(st), {"inline_keyboard": [[{"text": "🔙 رجوع", "callback_data": "home"}]]}, None
    if head == "review":
        rows = review_items(3, st)
        kb = []
        for sid, idx, title, rec in rows:
            kb.append([
                {"text": _clip(title), "callback_data": "p:item:%s:%d" % (sid, idx)},
                {"text": "✅ راجعته", "callback_data": "p:rev:%s:%d" % (sid, idx)},
            ])
        kb.append([{"text": "🔙 رجوع", "callback_data": "home"}])
        return review_text(st), {"inline_keyboard": kb}, None
    if head == "saved":
        return saved_text(st), _list_kb(saved_items(st)), None
    if head == "cal":
        return (calendar_text(st), {"inline_keyboard": [[
            {"text": "📝 امتحاناتي", "callback_data": "p:exams"},
            {"text": "🔙 رجوع", "callback_data": "home"}]]}, None)
    if head == "quicknote":
        subs = [s["k"] for s in SECTIONS][:8]
        return ("📝 <b>ملاحظة سريعة</b>\n\nاكتب: <code>/note %s ملاحظتك</code>\n\nالمواد: %s"
                % (subs[0] if subs else "fiqh", ", ".join(subs)),
                {"inline_keyboard": [[{"text": "🔙 رجوع", "callback_data": "home"}]]}, None)
    if head == "addhelp":
        return (add_help_text(), {"inline_keyboard": [
            [{"text": "🔙 رجوع", "callback_data": "home"}]]}, None)
    if head == "bundle":
        return (bundle_text(st), {"inline_keyboard": [
            [{"text": "🔙 رجوع", "callback_data": "home"}]]}, "zip")
    if head == "customlist":
        sid = parts[2] if len(parts) > 2 else ""
        text, kb = custom_list_text(sid)
        return (text, kb, None)
    if head == "delcustom":
        sid = parts[2] if len(parts) > 2 else ""
        try:
            idx = int(parts[3])
        except (IndexError, ValueError):
            idx = -1
        rows = custom_items(sid)
        if 0 <= idx < len(rows):
            title = rows[idx]
            remove_custom_item(sid, title)
            note = "🗑 شلت «%s» من %s." % (_clip(title, 40), (section(sid) or {}).get("n") or sid)
        else:
            note = "الملف مش موجود."
        text, kb = custom_list_text(sid)
        return (note + chr(10) + chr(10) + text, kb, None)
    if head == "overdue":
        text, kb = overdue_text(st)
        return (text, kb, None)
    if head == "fgoal":
        if len(parts) > 2:
            try:
                set_focus_goal(int(parts[2]))
            except ValueError:
                pass
            st = load()
        text, kb = focus_goal_text(st)
        return (text, kb, None)
    if head == "sessions":
        text, kb = sessions_text(st)
        return (text, kb, None)
    if head == "fitem":
        sid = parts[2] if len(parts) > 2 else ""
        try:
            idx = int(parts[3])
        except (IndexError, ValueError):
            idx = -1
        text, kb = item_focus_text(sid, idx, st)
        return (text, kb, None)
    if head == "fstart":
        sid = parts[2] if len(parts) > 2 else ""
        try:
            idx = int(parts[3])
            minutes = int(parts[4]) if len(parts) > 4 else 25
        except (IndexError, ValueError):
            idx, minutes = -1, 25
        item = find_item(sid, idx)
        if not item:
            return ("الملف مش موجود.", {"inline_keyboard": [
                [{"text": "🏠 الرئيسية", "callback_data": "home"}]]}, None)
        focus_start(minutes, sid, item.get("t") or "ملف")
        text = ("⏱ جلسة <b>%d دقيقة</b> بدأت على «%s»." % (minutes, _clip(item.get("t") or "", 40))
                + chr(10) + chr(10) + "سيب الموبايل وركّز في الملف ده بس.")
        return (text, {"inline_keyboard": [
            [{"text": "🏁 خلصت", "callback_data": "p:focus:done"},
             {"text": "❌ إلغاء", "callback_data": "p:focus:cancel"}],
            [{"text": "🏠 الرئيسية", "callback_data": "home"}]]}, None)
    if head == "hardrev":
        text, kb = hard_review_text(st)
        return (text, kb, None)
    if head == "weekly":
        text, kb = weekly_report_text(st)
        return (text, kb, None)
    if head == "hard":
        if len(parts) > 3:
            sid = parts[2]
            try:
                idx = int(parts[3])
            except ValueError:
                idx = -1
            item = find_item(sid, idx)
            if item:
                on = toggle_hard(sid, item.get("t") or "", st)
                st = load()
                done, total, pct = overall(st)
                note = ("🔥 علّمته صعب — هيرجعلك في المراجعة الأول." if on
                        else "شلت علامة الصعب.")
                note += chr(10) + chr(10) + "%s %d%% (%d/%d)" % (bar(pct), pct, done, total)
                extra = item_rows(sid, idx, item, st)
                return note, _item_kb(sid, idx, extra), None
        text, kb = hard_text(st)
        return (text, kb, None)
    if head == "hours":
        text, kb = day_hours_text(st)
        return (text, kb, None)
    if head == "ics":
        return ("📅 ملف التقويم جاهز — نزّله وافتحه في جوجل كالندر", {"inline_keyboard": [[
            {"text": "🔙 رجوع", "callback_data": "home"}]]}, "ics")
    if head == "eta":
        return (finish_estimate_text(st), {"inline_keyboard": [[
            {"text": "📌 النهارده", "callback_data": "p:today"},
            {"text": "🔙 رجوع", "callback_data": "home"}]]}, None)
    if head == "notescsv":
        return ("📄 ملف ملاحظاتك جاهز", {"inline_keyboard": [[
            {"text": "🔙 رجوع", "callback_data": "home"}]]}, "notescsv")
    if head == "gpa":
        return (gpa_text(st), {"inline_keyboard": [[
            {"text": "🧮 درجاتي", "callback_data": "p:grades"},
            {"text": "🔙 رجوع", "callback_data": "home"}]]}, None)
    if head == "monthshare":
        url, body = month_share_url(st)
        return ("📤 <b>تقرير الشهر جاهز</b>\n\n<pre>%s</pre>" % body,
                {"inline_keyboard": [[{"text": "📤 ابعته واتساب", "url": url}],
                                     [{"text": "🔙 رجوع", "callback_data": "home"}]]}, None)
    if head == "month":
        return (month_text(st), {"inline_keyboard": [[
            {"text": "📤 ابعته واتساب", "callback_data": "p:monthshare"}],
            [{"text": "📈 آخر ٧ أيام", "callback_data": "p:weekstats"},
             {"text": "🔙 رجوع", "callback_data": "home"}]]}, None)
    if head == "notesearch":
        return ("🔎 <b>بحث في الملاحظات</b>\n\nاكتب: <code>/nfind فقه</code>\n"
                "هيبحث في كل ملاحظاتك ويوريك اللي فيها الكلمة.",
                {"inline_keyboard": [[{"text": "📝 ملاحظاتي", "callback_data": "p:notes"},
                                      {"text": "🔙 رجوع", "callback_data": "home"}]]}, None)
    if head == "recent":
        return (recent_text(st), {"inline_keyboard": [[
            {"text": "📌 النهارده", "callback_data": "p:today"},
            {"text": "🔙 رجوع", "callback_data": "home"}]]}, None)
    if head == "gradescsv":
        return ("📄 ملف درجاتك جاهز — احتفظ بيه", {"inline_keyboard": [[
            {"text": "🔙 رجوع", "callback_data": "home"}]]}, "grades")
    if head == "pin":
        sid = parts[2] if len(parts) > 2 else ""
        if not section(sid):
            return ("المادة مش موجودة.", None, None)
        on = toggle_pin(sid)
        return ("📌 %s اتثبتت في أول القائمة." % ((section(sid) or {}).get("n") or sid) if on
                else "📌 شيلنا التثبيت من %s." % ((section(sid) or {}).get("n") or sid),
                {"inline_keyboard": [[{"text": "📚 المادة", "callback_data": "p:subj:%s" % sid},
                                      {"text": "🔙 رجوع", "callback_data": "home"}]]}, None)
    if head == "dgoal":
        if len(parts) > 2:
            ok, msg = set_daily_goal_files(parts[2], load())
            st = load()
        return (goal_text_daily(st)[0], goal_text_daily(st)[1], None)
    if head == "ready":
        return (readiness_text(st), {"inline_keyboard": [[
            {"text": "📝 امتحاناتي", "callback_data": "p:exams"},
            {"text": "🔙 رجوع", "callback_data": "home"}]]}, None)
    if head == "kit":
        return (kit_text(st),
                {"inline_keyboard": [[{"text": "\U0001F519 رجوع", "callback_data": "home"}]]}, None)
    if head == "conf":
        sid = parts[2] if len(parts) > 2 else ""
        val = parts[3] if len(parts) > 3 else ""
        ok, msg = set_subject_conf(sid, val, st)
        st = load()
        text = (msg + "\n\n" if ok else msg + "\n\n") + conf_quick_text(st)
        return (text, conf_quick_kb(st), None)
    if head == "board":
        return (subjects_board_text(st), subjects_board_kb(st), None)
    if head == "twoweeks":
        return (two_weeks_text(st), {"inline_keyboard": [[
            {"text": "📈 آخر ٧ أيام", "callback_data": "p:weekstats"},
            {"text": "🔙 رجوع", "callback_data": "home"}]]}, None)
    if head == "focuslog":
        return (focus_log_text(st), {"inline_keyboard": [[
            {"text": "⏱ جلسة جديدة", "callback_data": "p:focus"},
            {"text": "🔙 رجوع", "callback_data": "home"}]]}, None)
    if head == "archive":
        return (archive_text(st), {"inline_keyboard": [[
            {"text": "📊 تقدمي", "callback_data": "p:stats"},
            {"text": "🔙 رجوع", "callback_data": "home"}]]}, None)
    if head == "fmark":
        return (mark_pending_focus(st), {"inline_keyboard": [[
            {"text": "📅 خطة النهارده", "callback_data": "p:plan"},
            {"text": "🔙 رجوع", "callback_data": "home"}]]})
    if head == "fskip":
        return (skip_pending_focus(st), {"inline_keyboard": [[
            {"text": "🔙 رجوع", "callback_data": "home"}]]})
    if head == "notesrev":
        _picked, text = notes_review(st)
        return (text, {"inline_keyboard": [[
            {"text": "✅ راجعتها", "callback_data": "p:notesrevdone"},
            {"text": "🔙 رجوع", "callback_data": "home"}]]})
    if head == "notesrevdone":
        msg = notes_review_done(st)
        _picked, text = notes_review(load())
        return (msg + "\n\n" + text, {"inline_keyboard": [[
            {"text": "🔙 رجوع", "callback_data": "home"}]]})
    if head == "sr":
        which = parts[2] if len(parts) > 2 else "evening"
        msg = toggle_remind_switch(which, st)
        st = load()
        return msg + "\n\n" + settings_text(st), settings_kb(st), None
    if head == "reminders":
        return (reminders_text(st), {"inline_keyboard": [[
            {"text": "🔙 رجوع", "callback_data": "home"}]]}, None)
    if head == "targets":
        return (targets_text(st), {"inline_keyboard": [[
            {"text": "🔙 رجوع", "callback_data": "home"}]]}, None)
    if head == "grades":
        if len(parts) > 2:
            return (grades_detail_text(parts[2], st), {"inline_keyboard": [[
                {"text": "🧮 كل الدرجات", "callback_data": "p:grades"},
                {"text": "🔙 رجوع", "callback_data": "home"}]]}, None)
        return (grades_text(st), {"inline_keyboard": [[
            {"text": "🔙 رجوع", "callback_data": "home"}]]}, None)
    if head == "backup":
        return ("💾 نسخة احتياطية من كل تقدمك — احتفظ بالملف ده", {"inline_keyboard": [[
            {"text": "🔙 رجوع", "callback_data": "home"}]]}, "backup")
    if head == "exams":
        return exams_text(st), {"inline_keyboard": [[{"text": "🔙 رجوع", "callback_data": "home"}]]}, None
    if head == "foc":
        try:
            minutes = int(parts[2])
        except (IndexError, ValueError):
            minutes = 25
        ok, msg = focus_start_custom(minutes)
        return (msg if not ok else msg + "\n\n" + focus_text(), focus_kb(), None)
    if head == "shareplan":
        url, body = share_plan_url(st)
        return ("📤 <b>خطة النهارده جاهزة</b>\n\n<pre>%s</pre>" % body,
                {"inline_keyboard": [[{"text": "📤 ابعتها واتساب", "url": url}],
                                     [{"text": "🔙 رجوع", "callback_data": "home"}]]}, None)
    if head == "focus":
        sub = parts[2] if len(parts) > 2 else ""
        if sub == "start":
            focus_start(parts[3] if len(parts) > 3 else 25)
        elif sub == "done":
            minutes = focus_finish()
            if minutes:
                st = load()
                done, total, pct = overall(st)
                note = ("🏁 سجلت %d دقيقة تركيز. عاش 👏\n\n%s %d%% · ⚡ %d XP · 🔥 %d يوم"
                        % (minutes, bar(pct), pct, int(st.get("xp") or 0), int(st.get("streak") or 0)))
            else:
                note = "مفيش جلسة شغالة."
            return (note, {"inline_keyboard": [[{"text": "⏱ جلسة جديدة", "callback_data": "p:focus"}],
                                               [{"text": "🔙 رجوع", "callback_data": "home"}]]}, None)
        elif sub == "cancel":
            focus_cancel()
            return ("اتلغت الجلسة.", {"inline_keyboard": [[{"text": "🔙 رجوع", "callback_data": "home"}]]}, None)
        rows = [
            [{"text": "▶️ ١٥ دقيقة", "callback_data": "p:focus:start:15"},
             {"text": "▶️ ٢٥ دقيقة", "callback_data": "p:focus:start:25"},
             {"text": "▶️ ٤٥ دقيقة", "callback_data": "p:focus:start:45"}],
            [{"text": "🏁 خلصت الجلسة", "callback_data": "p:focus:done"},
             {"text": "❌ إلغاء", "callback_data": "p:focus:cancel"}],
            [{"text": "🔙 رجوع", "callback_data": "home"}],
        ]
        return focus_text(), {"inline_keyboard": rows}, None
    if head == "note":
        sid, idx = parts[2], int(parts[3])
        txt = ask_note(sid, idx)
        if not txt:
            return "الملف مش موجود.", {"inline_keyboard": [[{"text": "🏠", "callback_data": "home"}]]}, None
        return txt, {"inline_keyboard": [[{"text": "❌ إلغاء", "callback_data": "p:notecancel"}]]}, None
    if head == "notecancel":
        cancel_pending_note()
        return "اتلغت.", {"inline_keyboard": [[{"text": "🏠 رجوع", "callback_data": "home"}]]}, None
    if head == "notes":
        return (notes_text(st), {"inline_keyboard": [[
            {"text": "📤 صدّر الملاحظات", "callback_data": "p:notescsv"}],
            [{"text": "🔙 رجوع", "callback_data": "home"}]]}, None)
    if head == "notes_old":
        return notes_text(st), {"inline_keyboard": [[{"text": "🔙 رجوع", "callback_data": "home"}]]}, None
    if head == "subj":
        sid = parts[2] if len(parts) > 2 else ""
        return subject_summary_text(sid, st), subject_summary_kb(sid, st), None
    if head == "weekstats":
        return week_stats_text(st), {"inline_keyboard": [[
            {"text": "📊 إحصائياتي", "callback_data": "p:stats"},
            {"text": "🔙 رجوع", "callback_data": "home"}]]}, None
    if head == "today":
        return today_text(st), today_kb(st), None
    if head == "sprint":
        rows = sprint_items(3, st)
        kb = []
        for day, chunk in rows[:3]:
            for sid, idx, title in chunk[:2]:
                kb.append([{"text": "%d. %s" % (day, _clip(title, 40)),
                            "callback_data": "p:item:%s:%d" % (sid, idx)}])
        kb.append([{"text": "🔙 رجوع", "callback_data": "home"}])
        return sprint_text(st), {"inline_keyboard": kb}, None
    if head == "weekplan":
        return week_plan_text(st), {"inline_keyboard": [[
            {"text": "📅 خطة النهارده", "callback_data": "p:plan"},
            {"text": "🔙 رجوع", "callback_data": "home"}]]}, None
    if head == "report":
        path = os.path.join(DATA_DIR, "yosef_report.png")
        if report_png(path):
            return ("📤 تقريرك جاهز فوق 👆", {"inline_keyboard": [[
                {"text": "📊 إحصائياتي", "callback_data": "p:stats"},
                {"text": "🔙 رجوع", "callback_data": "home"}]]}, ("report", path))
        return (stats_text(st), {"inline_keyboard": [[{"text": "🔙 رجوع", "callback_data": "home"}]]}, None)
    if head == "links":
        return links_text(), links_kb(), None
    if head == "prefs":
        return prefs_text(st), prefs_kb(st), None
    if head == "pref":
        sid = parts[2] if len(parts) > 2 else ""
        return pref_text(sid, st), pref_kb(sid, st), None
    if head == "set":
        if len(parts) < 5:
            return None, None, None
        sid, key, val = parts[2], parts[3], parts[4]
        if key == "goal":
            set_pref(sid, "goal", int(val))
        elif key == "diff":
            set_pref(sid, "diff", val)
        elif key in ("remind", "hide"):
            set_pref(sid, key, val == "1")
        elif key == "order":
            set_pref(sid, "order", int(val))
        st = load()
        return pref_text(sid, st), pref_kb(sid, st), None
    if head == "findhint":
        return ("🔎 اكتب: /find كلمة\nمثال: /find فقه — هجيبلك كل ملف فيه الكلمة.",
                {"inline_keyboard": [[{"text": "🔙 رجوع", "callback_data": "home"}]]}, None)
    if head == "item":
        sid, idx = parts[2], int(parts[3])
        item = find_item(sid, idx)
        if not item:
            return "الملف مش موجود.", {"inline_keyboard": [[{"text": "🏠 رجوع", "callback_data": "home"}]]}, None
        s = section(sid)
        cap = "%s\n%s" % ((s or {}).get("n") or sid, item.get("t") or "")
        if item.get("p"):
            cap += "\n%d صفحة" % item["p"]
        note = get_note(sid, item.get("t"), st)
        if note:
            cap += "\n📝 ملاحظتك: %s" % note
        extra = item_rows(sid, idx, item, st)
        if item.get("video"):
            extra = [[{"text": "▶️ فيديو الشرح", "url": item["video"]}]] + extra
        return cap, _item_kb(sid, idx, extra), (sid, idx)
    if head in ("done", "undo", "save", "rev"):
        sid, idx = parts[2], int(parts[3])
        item = find_item(sid, idx)
        if not item:
            return "الملف مش موجود.", {"inline_keyboard": [[{"text": "🏠 رجوع", "callback_data": "home"}]]}, None
        title = item.get("t") or "ملف"
        if head == "save":
            on = toggle_saved(sid, title)
            note = "⭐ اتحفظ في المحفوظات." if on else "شيلته من المحفوظات."
        elif head == "done":
            mark(sid, title, True)
            note = "✅ تمام، اتسجل إنك خلصت «%s».\nهيرجعلك للمراجعة بعد ٣ أيام." % _clip(title, 40)
        elif head == "undo":
            mark(sid, title, False)
            note = "↩️ رجّعت «%s» لغير مكتمل." % _clip(title, 40)
        else:
            gap = mark_reviewed(sid, title)
            note = "🔁 تسجيل مراجعة — هيرجعلك تاني بعد %d يوم." % gap
        st = load()
        done, total, pct = overall(st)
        note += "\n\n%s %d%% (%d/%d) · ⚡ %d XP · 🔥 %d يوم" % (
            bar(pct), pct, done, total, int(st.get("xp") or 0), int(st.get("streak") or 0))
        extra = item_rows(sid, idx, item, st)
        return note, _item_kb(sid, idx, extra), None
    return None, None, None


# --------------------------------------------------- تراجع + مخطط الأسبوع
UNDO_CMDS = ("/gradesclear", "/mbfixall", "/planclear", "/delfile", "/examdel",
             "/targetclear", "/sessiondel", "/resultdel", "/notedel", "/mbdel",
             "/subjectclean")


def snap_before(st, cmd):
    """نسخة من الحالة قبل أمر بيبوّظ بيانات — عشان /undo."""
    try:
        snap = json.loads(json.dumps(
            {k: v for k, v in st.items() if k != "_snap"}, ensure_ascii=False))
    except (TypeError, ValueError):
        return
    st["_snap"] = {"cmd": cmd, "at": now_local().strftime("%Y-%m-%d %H:%M"), "state": snap}
    save(st)


def undo_last(st=None):
    """يرجّع الحالة اللي كانت قبل آخر أمر مبوّظ."""
    st = load() if st is None else st
    snap = st.get("_snap") or {}
    state = snap.get("state")
    if not isinstance(state, dict) or not state:
        return ("مفيش حاجة أتراجع عنها.\n"
                "التراجع بيشتغل بعد أوامر زي /gradesclear و /mbfixall و /planclear.")
    save(state)
    return ("\u21a9\ufe0f رجّعت بياناتك زي ما كانت قبل <b>%s</b> (الساعة %s)."
            % (_esc(str(snap.get("cmd") or "الأمر")), _esc(str(snap.get("at") or ""))))


def week_chart_text(st=None):
    """مخطط نصي لدقايق التركيز آخر ٧ أيام."""
    st = load() if st is None else st
    rows = sessions_daily(7, st)
    total = sum(int(r.get("min") or 0) for r in rows)
    lines = ["\U0001F4CA <b>دقايق تركيزك آخر ٧ أيام</b>", ""]
    if not total:
        lines.append("مفيش جلسات تركيز مسجلة الأسبوع ده.")
        lines.append("ابدأ جلسة: /focus")
        return "\n".join(lines)
    best = max(rows, key=lambda r: int(r.get("min") or 0))
    top = int(best.get("min") or 0) or 1
    for r in rows:
        mins = int(r.get("min") or 0)
        try:
            d = dt.date.fromisoformat(str(r.get("d") or ""))
            name = DAY_AR[d.weekday()]
        except (ValueError, IndexError):
            name = str(r.get("d") or "")
        width = int(round(10.0 * mins / top))
        bar = ("\u2588" * width) if width else "\u00b7"
        lines.append("%s %s <b>%d</b>" % (name, bar, mins))
    try:
        bd = dt.date.fromisoformat(str(best.get("d") or ""))
        bname = DAY_AR[bd.weekday()]
    except (ValueError, IndexError):
        bname = ""
    lines.append("")
    lines.append("الإجمالي: <b>%d</b> دقيقة · أحسن يوم: %s (%d)"
                 % (total, bname, int(best.get("min") or 0)))
    avg = total / 7.0
    lines.append("المتوسط اليومي: <b>%.0f</b> دقيقة" % avg)
    return "\n".join(lines)


# --------------------------------------------------- ثقة المواد + تسخين
CONF_FACES2 = {1: "\U0001F630", 2: "\U0001F615", 3: "\U0001F642", 4: "\U0001F603", 5: "\U0001F929"}


def set_subject_conf(sid, score, st=None):
    """يسجل ثقتك في مادة من 1 لـ 5."""
    st = st or load()
    sid = str(sid or "").strip()
    sec = section(sid)
    if not sec:
        return False, "مفيش مادة بالكود ده. شوف المواد: /board"
    try:
        sc = int(str(score).strip())
    except (TypeError, ValueError):
        return False, "الصيغة: <code>/confidence fiqh 4</code> — من 1 لـ 5."
    if sc < 1 or sc > 5:
        return False, "درجة الثقة من 1 لـ 5."
    st.setdefault("conf", {})[sid] = sc
    hist = st.setdefault("conf_hist", [])
    hist.append({"d": today(), "k": sid, "s": sc})
    st["conf_hist"] = hist[-300:]
    save(st)
    return True, "\u2705 ثقتك في <b>%s</b>: %d/5 %s" % (
        _esc(sec.get("n") or sid), sc, CONF_FACES2.get(sc, ""))


def conf_rows_sub(st=None):
    """ثقتك في كل مادة مرتّبة من الأقل."""
    st = st or load()
    out = []
    for sid, v in (st.get("conf") or {}).items():
        try:
            sc = int(v)
        except (TypeError, ValueError):
            continue
        sec = section(sid) or {}
        out.append({"sid": sid, "n": sec.get("n") or sid, "score": sc})
    out.sort(key=lambda r: (r["score"], r["sid"]))
    return out


def conf_text_sub(st=None):
    st = st or load()
    rows = conf_rows_sub(st)
    lines = ["\U0001F39A <b>ثقتك في موادك</b>", ""]
    if not rows:
        lines.append("لسه ما قيّمتش مواد.")
        lines.append("قيّم مادة: <code>/confidence fiqh 4</code> (من 1 لـ 5).")
        return "\n".join(lines)
    avg = sum(r["score"] for r in rows) / float(len(rows))
    low = [r for r in rows if r["score"] <= 2]
    lines.append("متوسط ثقتك <b>%.1f</b>/5 في %d مادة." % (avg, len(rows)))
    lines.append("")
    if low:
        lines.append("\u26a0\ufe0f مواد محتاجة وقت أكتر:")
        for r in low:
            lines.append("• %s %s — %d/5 · <code>/sprint %s</code> · <code>/itemhistory %s</code>" % (
                CONF_FACES2.get(r["score"], ""), _esc(r["n"]), r["score"], r["sid"], r["sid"]))
    else:
        lines.append("مفيش مادة ثقتك فيها ضعيفة \U0001F44F")
    high = [r for r in rows if r["score"] >= 4]
    if high:
        lines.append("")
        lines.append("ثقتك عالية في: " + " · ".join(_esc(r["n"]) for r in high[:4]))
    lines.append("")
    lines.append("غيّر تقييمك: <code>/confidence fiqh 5</code>")
    return "\n".join(lines)


def warmup_text(st=None):
    """تسخين 5 دقايق: مراجعة سريعة من أصعب ملفاتك وأخطائك."""
    st = st or load()
    items = plan_items(3, st)
    sid = items[0][0] if items else None
    if not sid:
        hard_all = hard_items(st)
        sid = hard_all[0][0] if hard_all else None
    lines = ["\U0001F525 <b>تسخين 5 دقايق</b>", ""]
    if not sid:
        lines.append("مفيش ملفات مفتوحة — شوف /board وابدأ بملف.")
        return "\n".join(lines)
    name = (section(sid) or {}).get("n") or sid
    lines.append("المادة: <b>%s</b>" % _esc(name))
    prompts = []
    for row in hard_items(st):
        if len(prompts) >= 3:
            break
        if row[0] != sid or row[3]:
            continue
        prompts.append("اشرح «%s» لنفسك في سطرين من غير ما تفتح الملف." % _esc(row[2]))
    for r in miss_rows(sid, 30, st):
        if len(prompts) >= 5:
            break
        f = str(r.get("f") or "").strip()
        why = str(r.get("why") or "").strip()
        if f:
            prompts.append("افتكر غلطتك في «%s»%s — إيه اللي ضيّعها؟" % (
                _esc(f), (" (" + _esc(why) + ")") if why else ""))
        else:
            prompts.append("افتكر غلطتك الأخيرة في %s — إيه سببها؟" % _esc(name))
    if not prompts:
        for row in items[:3]:
            if row[0] == sid:
                prompts.append("راجع «%s» بسرعة قبل ما تبدأ." % _esc(row[2]))
    if not prompts:
        prompts.append("افتح أول ملف في %s واقرأ عنوانه بصوت عالي." % _esc(name))
    lines.append("")
    for i, pr in enumerate(prompts[:5], 1):
        lines.append("%d. %s" % (i, pr))
    lines.append("")
    lines.append("خلصت؟ <code>/focus</code> جلسة كاملة")
    return "\n".join(lines)


def conf_trend_text(st=None):
    """متوسط ثقتك أسبوع بأسبوع (آخر 4 أسابيع)."""
    st = st or load()
    rows = [r for r in (st.get("conf_hist") or []) if isinstance(r, dict)]
    lines = ["\U0001F4C8 <b>اتجاه ثقتك أسبوع بأسبوع</b>", ""]
    if not rows:
        lines.append("مفيش تاريخ تقييمات لسه.")
        lines.append("قيّم مادة: <code>/confidence fiqh 4</code>")
        return "\n".join(lines)
    t0 = dt.date.fromisoformat(today())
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
        lines.append("التقييمات كلها أقدم من 4 أسابيع.")
        lines.append("قيّم مادة من جديد: <code>/confidence fiqh 4</code>")
        return "\n".join(lines)
    names = {0: "الأسبوع ده", 1: "الأسبوع اللي فات",
             2: "قبل أسبوعين", 3: "قبل 3 أسابيع"}
    prev = None
    for w in range(3, -1, -1):
        b = buckets.get(w)
        if not b:
            continue
        avg = b[0] / float(b[1])
        bar = "\u2588" * int(round(avg * 2))
        delta = ""
        if prev is not None and abs(avg - prev) >= 0.3:
            delta = " \u2191" if avg > prev else " \u2193"
        lines.append("%s %s <b>%.1f</b>/5%s" % (names.get(w, "أسبوع"), bar, avg, delta))
        prev = avg
    low = [r for r in conf_rows_sub(st) if r["score"] <= 2]
    lines.append("")
    if low:
        lines.append("ثقتك لسه ضعيفة في: " + " · ".join(_esc(r["n"]) for r in low[:4]))
    else:
        lines.append("مفيش مادة ثقتك فيها ضعيفة دلوقتي \U0001F44F")
    return "\n".join(lines)


def conf_exam_text(st=None):
    """امتحاناتك الجاية وثقتك في كل مادة قبلها."""
    st = st or load()
    conf = {}
    for sid, v in (st.get("conf") or {}).items():
        try:
            conf[sid] = int(v)
        except (TypeError, ValueError):
            continue
    exams = [r for r in exam_rows(st) if int(r.get("days") or 0) >= 0]
    lines = ["\U0001F3AF <b>ثقتك قبل امتحاناتك</b>", ""]
    if not exams:
        lines.append("مفيش امتحانات جاية متسجلة.")
        lines.append("سجّل: <code>/exam fiqh 2027-01-10</code>")
        return "\n".join(lines)
    for e in exams[:5]:
        sid = str(e.get("k") or "")
        days = int(e.get("days") or 0)
        when = "النهارده" if days == 0 else ("بكرة" if days == 1 else "بعد %d يوم" % days)
        sc = conf.get(sid)
        lines.append("<b>%s</b> — %s" % (_esc(str(e.get("n") or sid)), when))
        if sc is None:
            lines.append("  • لسه ما قيّمتش ثقتك: <code>/confidence %s 3</code>" % sid)
        elif sc <= 2:
            lines.append("  • ثقتك %d/5 %s — ابدأ بيها: <code>/sprint %s</code> · <code>/exampriority</code>"
                         % (sc, CONF_FACES2.get(sc, ""), sid))
        else:
            lines.append("  • ثقتك %d/5 %s — كمّل مراجعة عادية." % (sc, CONF_FACES2.get(sc, "")))
        lines.append("")
    return "\n".join(lines).rstrip()


def conf_goal_get(st=None):
    st = st or load()
    try:
        return max(1, min(10, int(st.get("conf_goal") or 2)))
    except (TypeError, ValueError):
        return 2


def set_conf_goal(value, st=None):
    """هدف أسبوعي لتحسين ثقتك في المواد."""
    st = st or load()
    try:
        n = int(str(value).strip())
    except (TypeError, ValueError):
        return False, "اكتب رقم: <code>/confgoal 2</code> — عدد المواد اللي عايز تحسّنها."
    if n < 1 or n > 10:
        return False, "الهدف من 1 لـ 10 مواد."
    st["conf_goal"] = n
    save(st)
    return True, "\u2705 هدفك: تحسّن ثقتك في <b>%d</b> مادة." % n


def conf_goal_stats(st=None):
    """مواد كانت ثقتها ضعيفة واتحسنت، ومواد لسه ضعيفة."""
    st = st or load()
    t0 = dt.date.fromisoformat(today())
    ever = []
    for r in (st.get("conf_hist") or []):
        if not isinstance(r, dict):
            continue
        try:
            d = dt.date.fromisoformat(str(r.get("d") or "")[:10])
            sc = int(r.get("s"))
        except (TypeError, ValueError):
            continue
        age = (t0 - d).days
        if age < 0 or age > 30 or sc > 2:
            continue
        k = str(r.get("k") or "")
        if k and k not in ever:
            ever.append(k)
    now = {r["sid"]: r["score"] for r in conf_rows_sub(st)}
    improved = [k for k in ever if now.get(k, 0) >= 3]
    still = [k for k in ever if now.get(k, 0) <= 2]
    return {"goal": conf_goal_get(st), "improved": improved, "still": still}


def conf_goal_text(st=None):
    st = st or load()
    data = conf_goal_stats(st)
    goal = data["goal"]
    done = len(data["improved"])
    pct = int(round(100.0 * min(done, goal) / goal)) if goal else 0
    lines = ["\U0001F3AF <b>هدف الثقة الأسبوعي</b>", ""]
    lines.append("الهدف: تحسّن <b>%d</b> مادة — خلّصت <b>%d</b> (%d%%)" % (goal, done, pct))
    filled = int(round(pct / 10.0))
    lines.append("\u2588" * filled + "\u2591" * (10 - filled))
    if done >= goal:
        lines.append("")
        lines.append("\U0001F389 خلّصت هدفك — <code>/confgoal %d</code> لو عايز ترفعه." % (goal + 1))
    lines.append("")
    if data["still"]:
        names = {r["sid"]: r["n"] for r in conf_rows_sub(st)}
        lines.append("لسه محتاج شغل: " + " · ".join(
            _esc(names.get(k, k)) for k in data["still"][:5]))
        lines.append("ابدأ بواحدة: <code>/sprint %s</code>" % data["still"][0])
    else:
        lines.append("مفيش مادة ضعيفة مسجلة في آخر 30 يوم \U0001F44F")
    lines.append("")
    lines.append("غيّر الهدف: <code>/confgoal 3</code> · التقييم: <code>/confidence fiqh 4</code>")
    return "\n".join(lines)


def conf_work_text(days=14, st=None):
    """ثقتك في كل مادة مقابل الوقت اللي بتحطه فيها."""
    st = st or load()
    days = max(1, int(days))
    mins = minutes_by_subject(st, days)
    rows = conf_rows_sub(st)
    lines = ["\u2696\ufe0f <b>ثقتك مقابل وقتك</b> — آخر %d يوم" % days, ""]
    if not rows:
        lines.append("لسه ما قيّمتش مواد.")
        lines.append("قيّم مادة: <code>/confidence fiqh 4</code>")
        return "\n".join(lines)
    total = sum(int(v) for v in mins.values())
    avg = (total / float(len(rows))) if rows else 0
    gaps = []
    for r in rows:
        m = int(mins.get(r["sid"], 0))
        note = ""
        if r["score"] <= 2:
            gaps.append(r)
            if avg == 0 or m < avg:
                note = " \u26a0\ufe0f وقت قليل لثقة ضعيفة"
            else:
                note = " \u26a0\ufe0f ثقة ضعيفة — كمّل بنفس الوقت"
        elif r["score"] >= 4 and m >= avg and avg:
            note = " \u2705 كويس"
        lines.append("• <b>%s</b> — ثقة %d/5 · <b>%d</b> دقيقة%s"
                     % (_esc(r["n"]), r["score"], m, note))
    lines.append("")
    if gaps:
        lines.append("ابدأ بـ: " + " · ".join("<code>/focus %s 25</code>" % g["sid"] for g in gaps[:2]))
    elif total:
        lines.append("توزيع وقتك ماشي مع ثقتك \U0001F44F")
    else:
        lines.append("مفيش جلسات مسجلة الفترة دي — <code>/focus fiqh 25</code>")
    return "\n".join(lines)


def findall_text(query, st=None):
    """بحث واحد في كل حاجة: ملفات وملاحظات وأخطاء وأسئلة وكلام مدرسين وكتب."""
    st = st or load()
    q = " ".join(str(query or "").split()).strip().lower()
    lines = ["\U0001F50E <b>بحث في كل حاجة</b> — \u00ab%s\u00bb" % _esc(q), ""]
    if len(q) < 2:
        lines.append("اكتب كلمتين على الأقل: <code>/findall كسر</code>")
        return "\n".join(lines)

    def hit(*parts):
        return any(q in str(pp or "").lower() for pp in parts)

    found = []
    for sid, idx, item in all_items():
        t = item.get("t") or ""
        if hit(t):
            found.append(("\U0001F4C4 ملف", t, (section(sid) or {}).get("n") or sid))

    for k, v in (st.get("notes") or {}).items():
        body = v if isinstance(v, str) else str((v or {}).get("t") or "")
        if hit(body):
            title = str(k).split("::")[-1]
            found.append(("\U0001F4DD ملاحظة", title, body[:60]))

    for r in (st.get("misses") or []):
        if not isinstance(r, dict):
            continue
        if hit(r.get("f"), r.get("why")):
            found.append(("\u274c غلطة", str(r.get("f") or r.get("why") or ""),
                          (section(str(r.get("sid") or "")) or {}).get("n") or str(r.get("sid") or "")))

    for r in (st.get("doubts") or []):
        if isinstance(r, dict) and hit(r.get("q")):
            found.append(("\u2753 سؤال", str(r.get("q") or "")[:60],
                          (section(str(r.get("sid") or "")) or {}).get("n") or str(r.get("sid") or "")))

    for r in (st.get("teacher_notes") or []):
        if isinstance(r, dict) and hit(r.get("t")):
            found.append(("\U0001F5E3 كلام مدرس", str(r.get("t") or "")[:60],
                          (section(str(r.get("sid") or "")) or {}).get("n") or str(r.get("sid") or "")))

    for r in (st.get("books") or []):
        if isinstance(r, dict) and hit(r.get("name")):
            found.append(("\U0001F4DA كتاب", str(r.get("name") or ""),
                          (section(str(r.get("sid") or "")) or {}).get("n") or str(r.get("sid") or "")))

    if not found:
        lines.append("مفيش حاجة فيها الكلمة دي.")
        lines.append("جرّب كلمة أقصر أو شوف /search للبحث في الملاحظات.")
        return "\n".join(lines)

    counts = {}
    for kind, _label, _where in found:
        counts[kind] = counts.get(kind, 0) + 1
    lines.append("لقيت <b>%d</b> نتيجة: %s" % (
        len(found), " · ".join("%s %d" % (k, v) for k, v in counts.items())))
    lines.append("")
    for kind, label, where in found[:12]:
        lines.append("%s — %s <i>(%s)</i>" % (kind, _esc(label), _esc(where)))
    if len(found) > 12:
        lines.append("… وفيه <b>%d</b> كمان — ضيّق البحث." % (len(found) - 12))
    return "\n".join(lines)


def set_conf_note(sid, text, st=None):
    """سبب إن ثقتك في المادة ضعيفة."""
    st = st or load()
    sid = str(sid or "").strip()
    sec = section(sid)
    if not sec:
        return False, "مفيش مادة بالكود ده. شوف المواد: /board"
    body = " ".join(str(text or "").split())[:200]
    if len(body) < 3:
        return False, "اكتب السبب: <code>/confnote fiqh مش فاهم باب البيوع</code>"
    st.setdefault("conf_notes", {})[sid] = {"t": body, "d": today()}
    save(st)
    return True, "\u2705 سجلت سبب ضعف ثقتك في <b>%s</b>." % _esc(sec.get("n") or sid)


def conf_notes_text(st=None):
    st = st or load()
    rows = st.get("conf_notes") or {}
    lines = ["\U0001F4DD <b>أسباب ضعف ثقتك</b>", ""]
    if not rows:
        lines.append("لسه ما كتبتش أسباب.")
        lines.append("اكتب: <code>/confnote fiqh مش فاهم باب البيوع</code>")
        return "\n".join(lines)
    conf = {r["sid"]: r["score"] for r in conf_rows_sub(st)}
    for sid, rec in rows.items():
        name = (section(sid) or {}).get("n") or sid
        score = conf.get(sid)
        extra = (" — ثقة %d/5" % score) if score else ""
        lines.append("• <b>%s</b>%s" % (_esc(name), extra))
        lines.append("  %s <i>(%s)</i>" % (_esc(str((rec or {}).get("t") or "")),
                                          _esc(str((rec or {}).get("d") or ""))))
    lines.append("")
    lines.append("امسح سبب: <code>/confnote fiqh -</code>")
    return "\n".join(lines)


def conf_plan_rows(st=None):
    """موادك مرتّبة بأولوية المذاكرة: ثقة ضعيفة + امتحان قريب."""
    st = st or load()
    exams = {str(r.get("k") or ""): int(r.get("days") or 0) for r in exam_rows(st)}
    rows = []
    for r in conf_rows_sub(st):
        sid = r["sid"]
        days = exams.get(sid)
        score = 0.0
        why = []
        if r["score"] <= 2:
            score += (3 - r["score"]) * 2
            why.append("ثقة %d/5" % r["score"])
        if days is not None and days >= 0:
            if days <= 7:
                score += 3
            elif days <= 14:
                score += 2
            elif days <= 30:
                score += 1
            if days <= 14:
                why.append("امتحان بعد %d يوم" % days)
        rows.append({"sid": sid, "n": r["n"], "score": r["score"],
                     "days": days, "pri": score, "why": why})
    rows.sort(key=lambda r: (-r["pri"], r["score"]))
    return rows


def conf_plan_text(st=None):
    """خطة مذاكرة مرتّبة على ثقتك ومواعيد امتحاناتك."""
    st = st or load()
    rows = conf_plan_rows(st)
    lines = ["\U0001F5D3 <b>خطة المذاكرة على ثقتك</b>", ""]
    if not rows:
        lines.append("لسه ما قيّمتش مواد — قيّم مادة وبعدها الخطة هتتبني.")
        lines.append("مثال: <code>/confidence fiqh 3</code>")
        return "\n".join(lines)
    top = [r for r in rows if r["pri"] > 0][:3]
    if not top:
        lines.append("ثقتك كويسة في موادك ومفيش امتحانات قريبة \U0001F44F")
        lines.append("لو عايز تراجع براحتك: <code>/weekplan</code>")
        return "\n".join(lines)
    lines.append("ابدأ بالترتيب ده:")
    for i, r in enumerate(top, 1):
        lines.append("")
        lines.append("<b>%d. %s</b> — %s" % (i, _esc(r["n"]), " · ".join(r["why"]) or "مراجعة"))
        if r["score"] <= 2:
            lines.append("   <code>/sprint %s</code> · <code>/itemhistory %s</code>"
                         % (r["sid"], r["sid"]))
        else:
            lines.append("   <code>/itemhistory %s</code>" % r["sid"])
        lines.append("   جلسة: <code>/focus %s 25</code>" % r["sid"])
    rest = len([r for r in rows if r["pri"] > 0]) - len(top)
    if rest > 0:
        lines.append("")
        lines.append("… وفيه <b>%d</b> مادة كمان بعد كده." % rest)
    lines.append("")
    lines.append("غيّر تقييمك بعد كل جلسة: <code>/confidence %s 4</code>" % top[0]["sid"])
    return "\n".join(lines)


def conf_clear(st=None):
    """يمسح تقييمات الثقة (بعد تأكيد)."""
    st = st or load()
    rows = conf_rows_sub(st)
    if not rows:
        return "مفيش تقييمات عشان تمسحها."
    st["conf"] = {}
    save(st)
    return ("\U0001F5D1 اتمسحت <b>%d</b> مادة من تقييماتك. ابدأ من جديد: "
            "<code>/confidence fiqh 3</code>\nتاريخ تقييماتك لسه محفوظ في "
            "<code>/conftrend</code>." % len(rows))


def conf_quick_kb(st=None):
    """أزرار تقييم سريع لكل مادة."""
    st = st or load()
    rows = []
    for r in conf_rows_sub(st)[:6]:
        row = []
        for n in (1, 2, 3, 4, 5):
            row.append({"text": "%s %d" % (CONF_FACES2.get(n, ""), n),
                        "callback_data": "p:conf:%s:%d" % (r["sid"], n)})
        rows.append(row)
    if not rows:
        rows.append([{"text": "\U0001F4DA المواد", "callback_data": "p:board"}])
    rows.append([{"text": "\U0001F519 رجوع", "callback_data": "home"}])
    return {"inline_keyboard": rows}


def conf_quick_text(st=None):
    """شاشة تقييم سريع: زر لكل درجة لكل مادة."""
    st = st or load()
    rows = conf_rows_sub(st)
    lines = ["\U0001F39A <b>تقييم سريع</b>", ""]
    if not rows:
        lines.append("لسه ما قيّمتش مواد.")
        lines.append("من غير أزرار: <code>/confidence fiqh 4</code>")
        return "\n".join(lines)
    lines.append("دوس على الدرجة اللي تناسب ثقتك في المادة:")
    lines.append("")
    for r in rows[:6]:
        lines.append("• <b>%s</b> — دلوقتي %d/5" % (_esc(r["n"]), r["score"]))
    return "\n".join(lines)


def conf_miss_rows(st=None, days=30):
    """مواد ثقتك ضعيفة فيها وفيها غلطات مسجلة — أولوية المراجعة."""
    st = st or load()
    out = []
    for r in conf_rows_sub(st):
        if r["score"] > 2:
            continue
        rows = miss_rows(r["sid"], days, st)
        bank = [x for x in (st.get("mistake_bank") or [])
                if isinstance(x, dict) and str(x.get("sid") or "") == r["sid"]
                and not x.get("fixed")]
        out.append({"sid": r["sid"], "n": r["n"], "score": r["score"],
                    "misses": len(rows), "bank": len(bank)})
    out.sort(key=lambda r: (-(r["misses"] + r["bank"]), r["score"]))
    return out


def conf_miss_text(st=None, days=30):
    st = st or load()
    rows = conf_miss_rows(st, days)
    lines = ["\U0001F3AF <b>ثقة ضعيفة + غلطات مسجلة</b>", ""]
    if not rows:
        lines.append("مفيش مادة ثقتك فيها ضعيفة وعندك فيها غلطات.")
        lines.append("قيّم موادك: <code>/confidence fiqh 3</code>")
        return "\n".join(lines)
    for r in rows[:5]:
        bits = []
        if r["misses"]:
            bits.append("<b>%d</b> غلطة آخر %d يوم" % (r["misses"], days))
        if r["bank"]:
            bits.append("<b>%d</b> في بنك الغلطات" % r["bank"])
        lines.append("• <b>%s</b> — ثقة %d/5 · %s" % (
            _esc(r["n"]), r["score"], " · ".join(bits) or "مفيش غلطات مسجلة"))
        lines.append("  <code>/missplan %s</code> · <code>/sprint %s</code>" % (r["sid"], r["sid"]))
    lines.append("")
    lines.append("ابدأ بالأول — الثقة الضعيفة + الغلطات مع بعض.")
    return "\n".join(lines)


def conf_week_text(st=None):
    """حصيلة ثقتك آخر ٧ أيام: كام تقييم، المتوسط، اللي اتحسن واللي نزل."""
    st = st or load()
    t0 = dt.date.fromisoformat(today())
    hist = []
    for r in (st.get("conf_hist") or []):
        if not isinstance(r, dict):
            continue
        try:
            d = dt.date.fromisoformat(str(r.get("d") or "")[:10])
            sc = int(r.get("s"))
        except (TypeError, ValueError):
            continue
        age = (t0 - d).days
        if 0 <= age < 7:
            hist.append({"d": d, "s": sc, "k": str(r.get("k") or "")})
    lines = ["\U0001F4C5 <b>حصيلة ثقتك آخر ٧ أيام</b>", ""]
    if not hist:
        lines.append("مفيش تقييمات الأسبوع ده.")
        lines.append("قيّم مادة: <code>/confidence fiqh 4</code>")
        return "\n".join(lines)
    avg = sum(r["s"] for r in hist) / float(len(hist))
    subs = {r["k"] for r in hist if r["k"]}
    lines.append("قيّمت <b>%d</b> مرة على <b>%d</b> مادة · متوسط <b>%.1f</b>/5"
                 % (len(hist), len(subs), avg))
    now = {r["sid"]: r["score"] for r in conf_rows_sub(st)}
    first = {}
    for r in sorted(hist, key=lambda x: x["d"]):
        if r["k"]:
            first.setdefault(r["k"], r["s"])
    improved = [k for k, s0 in first.items() if s0 <= 2 and now.get(k, 0) >= 3]
    declined = [k for k, s0 in first.items() if s0 >= 4 and now.get(k, 0) <= 2]
    lines.append("")
    if improved:
        lines.append("\u2b06\ufe0f اتحسن: <b>%d</b> مادة" % len(improved))
    if declined:
        lines.append("\u2b07\ufe0f نزل: <b>%d</b> مادة — راجعهم الأول" % len(declined))
    if not improved and not declined:
        lines.append("مفيش تغيير كبير — قيّم بعد كل جلسة.")
    low = [r for r in conf_rows_sub(st) if r["score"] <= 2]
    if low:
        lines.append("")
        lines.append("لسه ضعيف: " + " · ".join(_esc(r["n"]) for r in low[:4]))
        lines.append("خطة: <code>/confplan</code>")
    return "\n".join(lines)


def log_path():
    return os.environ.get("LOG_PATH", "/tmp/yosef_bot.log")


def log_tail_text(limit=8):
    """آخر الأخطاء من ملف لوج البوت."""
    path = log_path()
    lines = ["\U0001F6E0 <b>آخر أخطاء البوت</b>", ""]
    if not os.path.exists(path):
        lines.append("مفيش ملف لوج (<code>%s</code>)." % _esc(path))
        return "\n".join(lines)
    try:
        size = os.path.getsize(path)
        with open(path, encoding="utf-8", errors="replace") as fh:
            tail = fh.readlines()[-500:]
    except OSError as exc:
        lines.append("مش قادر أقرا اللوج: <code>%s</code>" % _esc(type(exc).__name__))
        return "\n".join(lines)
    keys = ("error", "failed", "Traceback", "exception", "تعذّر", "خطأ")
    errs = [ln.rstrip() for ln in tail
            if any(k.lower() in ln.lower() for k in keys)]
    lines.append("الملف: <b>%d</b> كيلوبايت · آخر 500 سطر" % (int(size / 1024) + 1))
    lines.append("أسطر فيها أخطاء: <b>%d</b>" % len(errs))
    if not errs:
        lines.append("")
        lines.append("مفيش أخطاء في آخر 500 سطر \U0001F44F")
        return "\n".join(lines)
    lines.append("")
    for ln in errs[-limit:]:
        lines.append("• <code>%s</code>" % _esc(_clip(ln, 150)))
    return "\n".join(lines)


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


def ops_text(st=None):
    """حالة التشغيل: مدة التشغيل، البصمة، اللوج، حجم البيانات."""
    st = st or load()
    lines = ["\U0001F6E0 <b>حالة التشغيل</b>", ""]
    try:
        import bot as _bot
        start = float(getattr(_bot, "START_TS", 0) or 0)
    except Exception:  # noqa: BLE001
        start = 0.0
    if start:
        lines.append("شغال من: <b>%s</b>" % _uptime_text(time.time() - start))
    hb = os.path.join(os.environ.get("DATA_DIR", ""), "yosef_alive.txt")
    hb_age = _file_age_min(hb)
    if hb_age is None:
        lines.append("البصمة: <b>مش موجودة</b> \u26a0\ufe0f")
    elif hb_age <= 5:
        lines.append("البصمة: <b>حديثة</b> (من %d دقيقة) \u2705" % hb_age)
    else:
        lines.append("البصمة: <b>قديمة</b> (من %d دقيقة) \u26a0\ufe0f" % hb_age)
    logf = log_path()
    if os.path.exists(logf):
        try:
            size = os.path.getsize(logf)
            with open(logf, encoding="utf-8", errors="replace") as fh:
                tail = fh.readlines()[-500:]
            keys = ("error", "failed", "Traceback")
            errs = len([ln for ln in tail
                        if any(k.lower() in ln.lower() for k in keys)])
            lines.append("اللوج: <b>%d</b> كيلو · <b>%d</b> خطأ في آخر 500 سطر"
                         % (int(size / 1024) + 1, errs))
        except OSError:
            lines.append("اللوج: مش قادر أقراه")
    else:
        lines.append("اللوج: مفيش ملف لسه")
    items = st.get("items") or {}
    done = len([k for k, v in items.items() if isinstance(v, dict) and v.get("done")])
    lines.append("الملفات: <b>%d</b> خلصت من <b>%d</b>" % (done, len(items)))
    lines.append("السلسلة: <b>%d</b> يوم · النقاط: <b>%d</b>"
                 % (int(st.get("streak") or 0), int(st.get("xp") or 0)))
    lines.append("")
    lines.append("تفاصيل الأخطاء: <code>/errors</code>")
    return "\n".join(lines)


KIT_DEFAULT = ["كارنيه/بطاقة الامتحان", "أقلام + أستيك", "آلة حاسبة (لو مسموحة)",
               "مياه", "ساعة", "مراجعة سريعة قبل الدخول"]


def kit_items(st=None):
    """عناصر شنطة الامتحان (بترجع الافتراضي لو لسه مفيش)."""
    st = st or load()
    data = st.get("exam_kit") or []
    out = []
    for it in data:
        if isinstance(it, dict) and str(it.get("t") or "").strip():
            out.append({"t": str(it["t"])[:80], "done": bool(it.get("done"))})
    if not out:
        return [{"t": t, "done": False} for t in KIT_DEFAULT]
    return out


def kit_save(items, st=None):
    st = st or load()
    st["exam_kit"] = items[-30:]
    save(st)


def kit_text(st=None):
    st = st or load()
    items = kit_items(st)
    done = len([it for it in items if it["done"]])
    lines = ["\U0001F392 <b>شنطة الامتحان</b>", ""]
    exams = [r for r in exam_rows(st) if int(r.get("days") or 0) >= 0]
    if exams:
        e = exams[0]
        lines.append("أقرب امتحان: <b>%s</b> — %s" % (_esc(str(e.get("n") or "")),
                                                     _days_text(int(e.get("days") or 0))))
        _info = exam_info_line(str(e.get("k") or ""), st)
        if _info:
            lines.append("\U0001F4CD " + _info)
    else:
        lines.append("مفيش امتحان متسجل — <code>/exam fiqh 2027-01-10</code>")
    lines.append("جاهز: <b>%d</b> من <b>%d</b>" % (done, len(items)))
    filled = int(round(10.0 * done / len(items))) if items else 0
    lines.append("\u2588" * filled + "\u2591" * (10 - filled))
    lines.append("")
    for i, it in enumerate(items, 1):
        mark = "\u2705" if it["done"] else "\u2b1c"
        lines.append("%s %d. %s" % (mark, i, _esc(it["t"])))
    lines.append("")
    if done == len(items):
        lines.append("كله جاهز \U0001F44F — نام بدري واصحى بدري.")
    else:
        lines.append("علّم اللي جهزته: <code>/examkit done 1</code>")
    lines.append("زود حاجة: <code>/examkit add كوباية شاي</code> · صفّر: <code>/examkit reset</code>")
    return "\n".join(lines)


def kit_add(text, st=None):
    st = st or load()
    body = " ".join(str(text or "").split())[:80]
    if len(body) < 2:
        return False, "اكتب الحاجة: <code>/examkit add كوباية شاي</code>"
    items = kit_items(st)
    if any(it["t"] == body for it in items):
        return False, "الحاجة دي موجودة في الشنطة خلاص."
    items.append({"t": body, "done": False})
    kit_save(items, st)
    return True, "\u2705 اتضافت: %s" % _esc(body)


def kit_done(number, st=None):
    st = st or load()
    items = kit_items(st)
    try:
        idx = int(str(number).strip()) - 1
    except (TypeError, ValueError):
        return False, "اكتب رقم العنصر: <code>/examkit done 2</code>"
    if idx < 0 or idx >= len(items):
        return False, "مفيش عنصر بالرقم ده (عندك %d)." % len(items)
    items[idx]["done"] = not items[idx]["done"]
    kit_save(items, st)
    state = "اتعلّم ✅" if items[idx]["done"] else "اتشال ⬜"
    return True, "%s — %s" % (state, _esc(items[idx]["t"]))


def kit_reset(st=None):
    st = st or load()
    kit_save([{"t": t, "done": False} for t in KIT_DEFAULT], st)
    return "\u267b\ufe0f رجّعت شنطة الامتحان للعناصر الافتراضية."


def kit_missing(st=None):
    """عناصر الشنطة اللي لسه ما اتعلّمتش."""
    return [it["t"] for it in kit_items(st) if not it["done"]]


def kit_check_text(st=None):
    """فحص سريع: الشنطة ناقصة إيه."""
    st = st or load()
    items = kit_items(st)
    missing = kit_missing(st)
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
        lines.append("\u2b1c %s" % _esc(t))
    if len(missing) > 8:
        lines.append("… و%d كمان." % (len(missing) - 8))
    lines.append("")
    lines.append("علّم اللي جهزته: <code>/examkit done 1</code>")
    return "\n".join(lines)


def kit_reminder_text(st=None, now=None):
    """تذكير مسائي بالشنطة قبل امتحان بكرة — أو None."""
    st = st or load()
    now = now or now_local()
    if now.hour < 18:
        return None
    exams = [r for r in exam_rows(st) if int(r.get("days") or 0) == 1]
    if not exams:
        return None
    missing = kit_missing(st)
    if not missing:
        return None
    if str(st.get("kit_remind_day") or "") == today():
        return None
    st["kit_remind_day"] = today()
    save(st)
    e = exams[0]
    return ("\U0001F392 <b>امتحان %s بكرة</b> — شنطتك ناقصة <b>%d</b> حاجة:\n%s\n\n"
            "<code>/examkit</code> جهّزها الليلة، ومتنمش متأخر."
            % (_esc(str(e.get("n") or "")), len(missing),
               "\n".join("\u2b1c " + _esc(t) for t in missing[:6])))


def exam_info(st=None, sid=None):
    """وقت ومكان امتحان مادة: {"time": ..., "place": ...}."""
    st = st or load()
    data = st.get("exam_info") or {}
    if not isinstance(data, dict):
        data = {}
    if sid is None:
        return data
    rec = data.get(str(sid)) or {}
    return rec if isinstance(rec, dict) else {}


def exam_info_line(sid, st=None):
    rec = exam_info(st, sid)
    bits = []
    if rec.get("time"):
        bits.append("الساعة <b>%s</b>" % _esc(str(rec["time"])))
    if rec.get("place"):
        bits.append("في <b>%s</b>" % _esc(str(rec["place"])))
    return " · ".join(bits)


def set_exam_time(sid, value, st=None):
    st = st or load()
    sid = str(sid or "").strip()
    if not section(sid):
        return False, "مفيش مادة بالكود ده. شوف المواد: /board"
    raw = str(value or "").strip()
    data = dict(exam_info(st) or {})
    rec = dict(data.get(sid) or {})
    if raw.lower() in ("clear", "امسح", "-"):
        rec.pop("time", None)
        if rec:
            data[sid] = rec
        else:
            data.pop(sid, None)
        st["exam_info"] = data
        save(st)
        return True, "\U0001F5D1 اتمسح وقت امتحان المادة."
    m = re.match(r"^(\d{1,2})[:.](\d{2})$", raw)
    if not m:
        return False, "اكتب الوقت كده: <code>/examtime fiqh 09:00</code>"
    hh, mm = int(m.group(1)), int(m.group(2))
    if hh > 23 or mm > 59:
        return False, "الوقت غلط — الساعة من 0 لـ 23 والدقايق من 0 لـ 59."
    rec["time"] = "%02d:%02d" % (hh, mm)
    data[sid] = rec
    st["exam_info"] = data
    save(st)
    return True, "\u2705 وقت امتحان <b>%s</b>: <b>%02d:%02d</b>" % (
        _esc((section(sid) or {}).get("n") or sid), hh, mm)


def set_exam_place(sid, value, st=None):
    st = st or load()
    sid = str(sid or "").strip()
    if not section(sid):
        return False, "مفيش مادة بالكود ده. شوف المواد: /board"
    body = " ".join(str(value or "").split())[:60]
    data = dict(exam_info(st) or {})
    rec = dict(data.get(sid) or {})
    if body.lower() in ("clear", "امسح", "-"):
        rec.pop("place", None)
        if rec:
            data[sid] = rec
        else:
            data.pop(sid, None)
        st["exam_info"] = data
        save(st)
        return True, "\U0001F5D1 اتمسح مكان امتحان المادة."
    if len(body) < 2:
        return False, "اكتب المكان: <code>/examplace fiqh قاعة 3</code>"
    rec["place"] = body
    data[sid] = rec
    st["exam_info"] = data
    save(st)
    return True, "\u2705 مكان امتحان <b>%s</b>: <b>%s</b>" % (
        _esc((section(sid) or {}).get("n") or sid), _esc(body))


def exam_info_text(st=None):
    st = st or load()
    data = exam_info(st) or {}
    lines = ["\U0001F4CD <b>مواعيد وأماكن امتحاناتك</b>", ""]
    if not data:
        lines.append("لسه ما سجلتش حاجة.")
        lines.append("")
        lines.append("<code>/examtime fiqh 09:00</code> · <code>/examplace fiqh قاعة 3</code>")
        return "\n".join(lines)
    for sid, rec in data.items():
        name = (section(sid) or {}).get("n") or sid
        bits = []
        if isinstance(rec, dict):
            if rec.get("time"):
                bits.append("الساعة <b>%s</b>" % _esc(str(rec["time"])))
            if rec.get("place"):
                bits.append("في <b>%s</b>" % _esc(str(rec["place"])))
        lines.append("• <b>%s</b> — %s" % (_esc(name), " · ".join(bits) or "مفيش تفاصيل"))
    lines.append("")
    lines.append("غيّر: <code>/examtime fiqh 10:30</code> · <code>/examplace fiqh قاعة 5</code>")
    return "\n".join(lines)


# ------------------------------------------------------------------ متابعة المدرس
def teacher_follow(st=None, days=14):
    """كلام المدرس + أسئلتك المفتوحة + أقرب حصة تسأله فيها، لكل مادة."""
    st = load() if st is None else st
    td = now_local().date()
    wd = td.weekday()
    tt = [r for r in (st.get("timetable") or []) if isinstance(r, dict)]
    doubts = [r for r in (st.get("doubts") or [])
              if isinstance(r, dict) and not r.get("done")]
    notes = [r for r in (st.get("teacher_notes") or []) if isinstance(r, dict)]
    fresh = []
    for r in notes:
        d = str(r.get("d") or "")[:10]
        try:
            age = (td - dt.date.fromisoformat(d)).days
        except (TypeError, ValueError):
            age = 999
        if 0 <= age <= int(days):
            rec = dict(r)
            rec["age"] = age
            fresh.append(rec)
    sids = []
    for r in doubts + fresh:
        sid = str(r.get("sid") or "").strip()
        if sid and section(sid) and sid not in sids:
            sids.append(sid)
    out = []
    for sid in sids:
        dc = len([r for r in doubts if str(r.get("sid") or "") == sid])
        nrows = [r for r in fresh if str(r.get("sid") or "") == sid]
        nrows.sort(key=lambda r: r.get("age", 999))
        best = 99
        slot = None
        for r in tt:
            if str(r.get("sid") or "") != sid:
                continue
            try:
                d = int(r.get("d") or 0) % 7
            except (TypeError, ValueError):
                continue
            ahead = (d - wd) % 7
            if ahead < best:
                best = ahead
                slot = {"d": d, "p": r.get("p")}
        out.append({"sid": sid, "name": (section(sid) or {}).get("n") or sid,
                    "doubts": dc, "notes": nrows[:2], "slot": slot,
                    "ahead": best if slot else None})
    out.sort(key=lambda r: (-(r["doubts"]),
                            r["ahead"] if r["ahead"] is not None else 99))
    return out


def teacher_follow_text(st=None):
    st = load() if st is None else st
    rows = teacher_follow(st)
    lines = ["\U0001F4CC <b>متابعة المدرس</b>", ""]
    if not rows:
        lines.append("مفيش أسئلة مفتوحة ولا كلام مدرس جديد.")
        lines.append("")
        lines.append("سجّل سؤال: <code>/doubt fiqh السؤال</code>")
        lines.append("أو كلام المدرس: <code>/tnote fiqh قال كذا</code>")
        return "\n".join(lines)
    for r in rows:
        head = "<b>%s</b>" % _esc(r["name"])
        bits = []
        if r["doubts"]:
            bits.append("%d سؤال مفتوح" % r["doubts"])
        if r["notes"]:
            bits.append("آخر كلام مدرس %s" % ("النهارده" if r["notes"][0].get("age") == 0
                                              else "من %d يوم" % int(r["notes"][0].get("age") or 0)))
        lines.append(head + " · " + " · ".join(bits))
        if r["notes"]:
            t = str(r["notes"][0].get("t") or "").strip()
            if len(t) > 80:
                t = t[:77] + "…"
            if t:
                lines.append("  💬 %s" % _esc(t))
        if r["slot"]:
            when = "النهارده" if r["ahead"] == 0 else ("بكرة" if r["ahead"] == 1
                                                       else "بعد %d يوم" % r["ahead"])
            lines.append("  🏫 أقرب حصة: %s · الحصة %s (%s)"
                         % (DAY_AR.get(int(r["slot"]["d"]), ""), r["slot"].get("p"), when))
        else:
            lines.append("  🏫 مفيش حصة للمادة دي في الجدول")
        lines.append("")
    lines.append("شوف الأسئلة كلها: <code>/doubts</code>")
    return "\n".join(lines)


# ------------------------------------------------------------------ النوم والدرجات
SLEEP_BUCKETS = (
    ("نوم قليل (أقل من 6 س)", lambda h: h < 6.0),
    ("متوسط (6 لـ 7.5 س)", lambda h: 6.0 <= h < 7.5),
    ("كويس (7.5 س أو أكتر)", lambda h: h >= 7.5),
)


def sleep_grades(st=None, days=30):
    """درجاتك اللي ليها نوم مسجل في الليلة اللي قبلها."""
    st = load() if st is None else st
    sleep = st.get("sleep") or {}
    td = now_local().date()
    rows = []
    for sid, items in (st.get("grades") or {}).items():
        for r in (items or []):
            if not isinstance(r, dict):
                continue
            try:
                m = float(r.get("m") or 0)
                sc = float(r.get("s") or 0)
            except (TypeError, ValueError):
                continue
            if m <= 0:
                continue
            d = str(r.get("d") or "")[:10]
            try:
                dd = dt.date.fromisoformat(d)
            except (TypeError, ValueError):
                continue
            if (td - dd).days > int(days):
                continue
            hrs = sleep.get(d)
            if hrs is None:
                hrs = sleep.get((dd - dt.timedelta(days=1)).isoformat())
            try:
                hrs = float(hrs)
            except (TypeError, ValueError):
                continue
            rows.append({"sid": sid, "d": d, "pct": 100.0 * sc / m, "h": hrs,
                         "name": (section(sid) or {}).get("n") or sid})
    return rows


def sleep_grades_text(st=None):
    st = load() if st is None else st
    rows = sleep_grades(st)
    lines = ["\U0001F634 <b>نومك قبل يوم الدرجات</b>", ""]
    if len(rows) < 2:
        lines.append("محتاج درجتين على الأقل مع نوم مسجل عشان أقارن.")
        lines.append("")
        lines.append("سجّل نومك: <code>/sleep 7</code> والدرجة: <code>/grade fiqh 18/20</code>")
        return "\n".join(lines)
    for label, fn in SLEEP_BUCKETS:
        vals = [r["pct"] for r in rows if fn(r["h"])]
        if vals:
            lines.append("• <b>%s</b>: متوسط %d%% (%d درجة)"
                         % (label, int(round(sum(vals) / len(vals))), len(vals)))
    lines.append("")
    low = [r["pct"] for r in rows if r["h"] < 6.0]
    good = [r["pct"] for r in rows if r["h"] >= 7.5]
    if low and good:
        diff = (sum(good) / len(good)) - (sum(low) / len(low))
        if diff >= 5:
            lines.append("📈 لما تنام 7.5+ درجاتك أعلى بـ <b>%d</b> نقطة في المتوسط."
                         % int(round(diff)))
        elif diff <= -5:
            lines.append("🤔 النوم مش هو الفرق عندك (%d نقطة)." % int(round(abs(diff))))
        else:
            lines.append("➖ الفرق بسيط (%d نقطة) بين قليل النوم وكويسه." % int(round(abs(diff))))
    else:
        lines.append("محتاج درجات في الحالتين (نوم قليل وكويس) عشان أقارن.")
    best = max(rows, key=lambda r: r["pct"])
    worst = min(rows, key=lambda r: r["pct"])
    lines.append("")
    lines.append("أعلى: <b>%s</b> %d%% بنوم %g س."
                 % (_esc(best["name"]), int(round(best["pct"])), best["h"]))
    lines.append("أقل: <b>%s</b> %d%% بنوم %g س."
                 % (_esc(worst["name"]), int(round(worst["pct"])), worst["h"]))
    return "\n".join(lines)


# ------------------------------------------------------------------ وتيرة الهدف
def target_pace(st=None):
    """لكل مادة ليها هدف وامتحان: كام نقطة محتاج تزوّد في الأسبوع."""
    st = load() if st is None else st
    exams = {}
    for r in exam_rows(st):
        sid = str(r.get("k") or r.get("sid") or "")
        if sid:
            exams[sid] = r
    out = []
    for sid, pct in (st.get("targets") or {}).items():
        sec = section(sid)
        if not sec:
            continue
        try:
            target = float(pct)
        except (TypeError, ValueError):
            continue
        g = grade_stats(sid, st)
        have = g.get("pct")
        if have is None:
            res = target_needed(sid, st) or {}
            have = res.get("have")
        e = exams.get(sid)
        days = None
        if e is not None:
            try:
                days = int(e.get("days"))
            except (TypeError, ValueError):
                days = None
        gap = (target - float(have)) if have is not None else None
        per_week = None
        if gap is not None and days is not None and days > 0:
            per_week = gap * 7.0 / days
        out.append({"sid": sid, "name": sec.get("n") or sec.get("t") or sid,
                    "target": target, "have": have, "gap": gap, "days": days,
                    "per_week": per_week, "n": int(g.get("n") or 0)})
    out.sort(key=lambda r: -(r["per_week"] if r["per_week"] is not None else -999))
    return out


def target_pace_text(st=None):
    st = load() if st is None else st
    rows = target_pace(st)
    lines = ["\U0001F4C8 <b>وتيرة هدفك</b>", ""]
    if not rows:
        lines.append("مفيش أهداف درجات متظبطة.")
        lines.append("")
        lines.append("حدد هدف: <code>/target fiqh 90</code>")
        return "\n".join(lines)
    for r in rows:
        if r["have"] is None or (r["n"] == 0 and not r["have"]):
            lines.append("• <b>%s</b> · هدفك %d%% · محتاج درجات الأول"
                         % (_esc(r["name"]), int(r["target"])))
            continue
        have = int(round(r["have"]))
        if r["gap"] is not None and r["gap"] <= 0:
            lines.append("✅ <b>%s</b> · متوسطك %d فوق هدفك %d"
                         % (_esc(r["name"]), have, int(r["target"])))
            continue
        if r["days"] is None:
            lines.append("• <b>%s</b> · متوسطك %d وهدفك %d · مفيش موعد امتحان"
                         % (_esc(r["name"]), have, int(r["target"])))
            continue
        if r["days"] <= 0:
            lines.append("🔥 <b>%s</b> · الامتحان النهارده · متوسطك %d وهدفك %d"
                         % (_esc(r["name"]), have, int(r["target"])))
            continue
        per = r["per_week"]
        lines.append("• <b>%s</b> · متوسطك %d وهدفك %d · فاضل %d يوم"
                     % (_esc(r["name"]), have, int(r["target"]), r["days"]))
        if per is not None:
            if per >= 12:
                tag = "🔴 وتيرة عالية"
            elif per >= 5:
                tag = "🟡 محتاجة شد"
            else:
                tag = "🟢 في المتناول"
            lines.append("  محتاج <b>+%0.1f</b> نقطة كل أسبوع · %s" % (per, tag))
    lines.append("")
    lines.append("الدرجة المطلوبة في الامتحان الجاي: <code>/needscore</code>")
    return "\n".join(lines)


# ------------------------------------------------------------------ بطاقات قبل الامتحان
def srs_plan(st=None):
    """لكل امتحان جاي: كام بطاقة مستحقة قبل الامتحان وكام في اليوم."""
    st = load() if st is None else st
    td = now_local().date()
    srs = st.get("notes_srs") or {}
    cards = [k for k, v in (st.get("notes") or {}).items()
             if isinstance(v, str) and v.strip()]
    out = []
    for r in exam_rows(st):
        sid = str(r.get("k") or r.get("sid") or "")
        if not sid or not section(sid):
            continue
        try:
            days = int(r.get("days"))
        except (TypeError, ValueError):
            continue
        if days < 0:
            continue
        try:
            dd = dt.date.fromisoformat(str(r.get("date") or "")[:10])
        except (TypeError, ValueError):
            continue
        mine = [k for k in cards if k.startswith(sid + "::")]
        due_before = 0
        overdue = 0
        for k in mine:
            due = str((srs.get(k) or {}).get("due") or "")[:10]
            if not due:
                continue
            try:
                ddue = dt.date.fromisoformat(due)
            except (TypeError, ValueError):
                continue
            if ddue <= dd:
                due_before += 1
            if ddue <= td:
                overdue += 1
        out.append({"sid": sid, "name": (section(sid) or {}).get("n") or sid,
                    "days": days, "date": dd.isoformat(), "cards": len(mine),
                    "due_before": due_before, "overdue": overdue,
                    "per_day": due_before / float(max(days, 1))})
    out.sort(key=lambda r: r["days"])
    return out[:4]


def srs_plan_text(st=None):
    st = load() if st is None else st
    rows = srs_plan(st)
    lines = ["\U0001F5C2 <b>بطاقاتك قبل الامتحان</b>", ""]
    if not rows:
        lines.append("مفيش امتحانات جاية مسجلة.")
        lines.append("")
        lines.append("سجّل: <code>/exam fiqh 2027-01-05</code>")
        return "\n".join(lines)
    for r in rows:
        when = "النهارده" if r["days"] == 0 else ("بكرة" if r["days"] == 1
                                                  else "بعد %d يوم" % r["days"])
        lines.append("<b>%s</b> · %s" % (_esc(r["name"]), when))
        if not r["cards"]:
            lines.append("  مفيش بطاقات للمادة دي · اكتب: <code>/note fiqh ملاحظة</code>")
            continue
        lines.append("  بطاقاتك: %d · مستحقة قبل الامتحان: <b>%d</b>"
                     % (r["cards"], r["due_before"]))
        if r["overdue"]:
            lines.append("  ⏰ متأخرة عن موعدها: <b>%d</b>، افتح <code>/flash</code>" % r["overdue"])
        if r["due_before"]:
            lines.append("  محتاج <b>%0.1f</b> بطاقة كل يوم" % r["per_day"])
        else:
            lines.append("  ✅ مفيش مستحق، كله متظبط")
    lines.append("")
    lines.append("كل البطاقات المستحقة: <code>/reviewweek</code>")
    return "\n".join(lines)


# ------------------------------------------------------------------ حرق الخطة قبل الامتحان
def plan_burndown(st=None, days=14):
    """لكل امتحان جاي: فاضل كام ملف، محتاج كام في اليوم، وبتخلص كام فعلاً."""
    st = load() if st is None else st
    td = now_local().date()
    items = st.get("items") or {}
    try:
        span = max(1, int(days))
    except (TypeError, ValueError):
        span = 14
    cutoff = td - dt.timedelta(days=span)
    done_n = 0
    for _k, rec in items.items():
        d = str((rec or {}).get("done") or "")[:10]
        if not d:
            continue
        try:
            dd = dt.date.fromisoformat(d)
        except (TypeError, ValueError):
            continue
        if dd >= cutoff:
            done_n += 1
    rate = done_n / float(span)
    out = []
    for r in exam_rows(st):
        sid = str(r.get("k") or r.get("sid") or "")
        if not sid or not section(sid):
            continue
        try:
            days_left = int(r.get("days"))
        except (TypeError, ValueError):
            continue
        if days_left < 0:
            continue
        left = 0
        for it in (section_full(sid) or {}).get("items") or []:
            rec = items.get(key(sid, it.get("t"))) or {}
            if not rec.get("done"):
                left += 1
        need = left / float(max(days_left, 1))
        out.append({"sid": sid, "name": (section(sid) or {}).get("n") or sid,
                    "days": days_left, "left": left, "need": need, "rate": rate,
                    "fit": rate >= need})
    out.sort(key=lambda r: r["days"])
    return out


def plan_burndown_text(st=None):
    st = load() if st is None else st
    rows = plan_burndown(st)
    lines = ["\U0001F525 <b>حرق الخطة قبل الامتحان</b>", ""]
    if not rows:
        lines.append("مفيش امتحانات جاية مسجلة.")
        lines.append("")
        lines.append("سجّل: <code>/exam fiqh 2027-01-05</code>")
        return "\n".join(lines)
    for r in rows:
        when = "النهارده" if r["days"] == 0 else ("بكرة" if r["days"] == 1
                                                  else "بعد %d يوم" % r["days"])
        lines.append("<b>%s</b> · %s · فاضل <b>%d</b> ملف" % (_esc(r["name"]), when, r["left"]))
        if not r["left"]:
            lines.append("  ✅ خلّصت ملفات المادة، راجع بس")
            continue
        lines.append("  محتاج <b>%0.1f</b> ملف في اليوم" % r["need"])
        lines.append("  وتيرتك: <b>%0.1f</b> ملف في اليوم" % r["rate"])
        if r["fit"]:
            lines.append("  🟢 الوتيرة كفاية")
        else:
            lines.append("  🔴 محتاج تسرّع · <code>/planspread %s %d</code>"
                         % (r["sid"], max(1, r["days"])))
    lines.append("")
    lines.append("خطتك كاملة: <code>/planload</code>")
    return "\n".join(lines)


# ------------------------------------------------------------------ أيام التأخير
def slip_day(st=None):
    """في أي يوم أسبوع بتأجل ملفات الخطة أكتر."""
    st = load() if st is None else st
    per = {}
    for k, day in (st.get("plan_assigned") or {}).items():
        rec = st["items"].get(k) or {}
        done = str(rec.get("done") or "")[:10]
        day = str(day or "")[:10]
        if not done or not day:
            continue
        try:
            dd = dt.date.fromisoformat(day)
            dn = dt.date.fromisoformat(done)
        except (TypeError, ValueError):
            continue
        b = per.setdefault(dd.weekday(), {"wd": dd.weekday(), "on_time": 0, "late": 0})
        if dn <= dd:
            b["on_time"] += 1
        else:
            b["late"] += 1
    return sorted(per.values(), key=lambda r: r["wd"])


def slip_day_text(st=None):
    st = load() if st is None else st
    rows = slip_day(st)
    lines = ["\U0001F4C5 <b>أيام التأخير في خطتك</b>", ""]
    if not rows:
        lines.append("مفيش ملفات مخططة وخلصت لسه، عشان أعرف أيامك.")
        lines.append("")
        lines.append("خطط ملفاتك: <code>/planspread fiqh 7</code>")
        return "\n".join(lines)
    worst = None
    best = None
    best_pct = -1
    for r in rows:
        total = r["on_time"] + r["late"]
        pct = int(round(100.0 * r["on_time"] / total)) if total else 0
        lines.append("• <b>%s</b>: %d في وقته · %d متأخر (%d%%)"
                     % (DAY_AR.get(r["wd"], ""), r["on_time"], r["late"], pct))
        if worst is None or r["late"] > worst["late"]:
            worst = r
        if pct > best_pct:
            best_pct = pct
            best = r
    lines.append("")
    if worst and worst["late"]:
        lines.append("أكتر يوم بتتأخر فيه: <b>%s</b> (%d متأخر)"
                     % (DAY_AR.get(worst["wd"], ""), worst["late"]))
        lines.append("حاول تحط في اليوم ده ملف واحد بس.")
    if best is not None and (worst is None or best["wd"] != worst["wd"]):
        lines.append("أحسن يوم عندك: <b>%s</b>، انقل عليه شغل أكتر."
                     % DAY_AR.get(best["wd"], ""))
    return "\n".join(lines)


# ------------------------------------------------------------------ بعد الامتحان
def exam_after(sid, st=None):
    """بعد ما الامتحان يعدي: نشيله ونرحّل اللي فاضل من ملفاته لخطة الامتحان الجاي."""
    st = load() if st is None else st
    sid = str(sid or "").strip()
    sec = section(sid)
    if not sec:
        return "المادة «%s» مش موجودة. شوف المواد: /board" % sid
    day = (st.get("exams") or {}).get(sid)
    if not day:
        return "مفيش امتحان مسجل لـ %s." % (sec.get("n") or sid)
    td = now_local().date()
    try:
        dd = dt.date.fromisoformat(str(day)[:10])
    except (TypeError, ValueError):
        return ("تاريخ الامتحان مش واضح، سجّله تاني: "
                "<code>/exam %s 2027-01-05</code>" % sid)
    if dd > td:
        return ("امتحان %s لسه بعد %d يوم. الأمر ده بعد ما يعدي."
                % (sec.get("n") or sid, (dd - td).days))
    nxt = None
    for r in exam_rows(st):
        k = str(r.get("k") or r.get("sid") or "")
        if k == sid:
            continue
        try:
            if int(r.get("days")) >= 0:
                nxt = r
                break
        except (TypeError, ValueError):
            continue
    items = st.get("items") or {}
    open_keys = []
    for it in (section_full(sid) or {}).get("items") or []:
        k = key(sid, it.get("t"))
        rec = items.get(k) or {}
        if not rec.get("done"):
            open_keys.append(k)
    st.setdefault("exams", {}).pop(sid, None)
    moved = 0
    if nxt is not None and open_keys:
        target_day = str(nxt.get("date") or "")[:10]
        if target_day:
            assigned = st.setdefault("plan_assigned", {})
            for k in open_keys:
                assigned[k] = target_day
                moved += 1
    save(st)
    return {"sid": sid, "name": sec.get("n") or sid, "open": len(open_keys),
            "moved": moved,
            "next": (str(nxt.get("k") or "") if nxt else None),
            "next_name": ((section(str(nxt.get("k") or "")) or {}).get("n")
                          if nxt else None),
            "next_day": (str(nxt.get("date") or "")[:10] if nxt else None)}


def exam_after_text(sid, st=None):
    res = exam_after(sid, st)
    if not isinstance(res, dict):
        return res
    lines = ["\U0001F4E4 <b>%s خلص</b>" % _esc(res["name"]), ""]
    lines.append("شلت الامتحان من القائمة.")
    if not res["open"]:
        lines.append("وكل ملفات المادة خلصت \u2705")
        return "\n".join(lines)
    if res["moved"]:
        lines.append("رحّلت <b>%d</b> ملف فاضل لخطة <b>%s</b> (%s)."
                     % (res["moved"], _esc(res["next_name"] or ""), res["next_day"]))
    else:
        lines.append("فاضل <b>%d</b> ملف من غير امتحان جاي أرحّلهم عليه." % res["open"])
        lines.append("حدد امتحان جديد: <code>/exam %s 2027-02-01</code>" % res["sid"])
    lines.append("")
    lines.append("خطة النهارده: <code>/plan</code>")
    return "\n".join(lines)


# ------------------------------------------------------------------ قفل الأسبوع
def week_close(st=None, days=7):
    """ملخص آخر أسبوع + هدف ملفات الأسبوع الجاي على وتيرتك."""
    st = load() if st is None else st
    td = now_local().date()
    try:
        span = max(1, int(days))
    except (TypeError, ValueError):
        span = 7
    start = (td - dt.timedelta(days=span)).isoformat()
    items = st.get("items") or {}
    done = 0
    for _k, rec in items.items():
        d = str((rec or {}).get("done") or "")[:10]
        if d and d >= start:
            done += 1
    mins = 0
    for d, v in (st.get("minutes_by_day") or {}).items():
        if str(d)[:10] >= start:
            try:
                mins += int(v or 0)
            except (TypeError, ValueError):
                continue
    grades = []
    for _sid, rows in (st.get("grades") or {}).items():
        for r in (rows or []):
            if not isinstance(r, dict):
                continue
            d = str(r.get("d") or "")[:10]
            if d and d >= start:
                try:
                    m = float(r.get("m") or 0)
                    sc = float(r.get("s") or 0)
                except (TypeError, ValueError):
                    continue
                if m > 0:
                    grades.append(100.0 * sc / m)
    overdue = [r for r in plan_left(st, limit=99) if int(r.get("age") or 0) > 0]
    old_goal = int(st.get("files_week_goal") or 0)
    new_goal = max(1, int(round(done * 1.1))) if done else max(1, old_goal)
    st["files_week_goal"] = new_goal
    save(st)
    return {"done": done, "mins": mins, "grades": len(grades),
            "avg": (sum(grades) / len(grades)) if grades else None,
            "overdue": len(overdue), "old_goal": old_goal, "new_goal": new_goal}


def week_close_text(st=None):
    st = load() if st is None else st
    d = week_close(st)
    lines = ["\U0001F512 <b>قفل الأسبوع</b>", ""]
    lines.append("ملفات خلصتها: <b>%d</b>" % d["done"])
    lines.append("دقايق تركيز: <b>%d</b>" % d["mins"])
    if d["avg"] is not None:
        lines.append("متوسط درجاتك: <b>%d%%</b> (%d درجة)" % (int(round(d["avg"])), d["grades"]))
    if d["overdue"]:
        lines.append("ملفات متأخرة من الخطة: <b>%d</b>" % d["overdue"])
    lines.append("")
    lines.append("هدف ملفات الأسبوع الجاي: <b>%d</b> (كان %d)"
                 % (d["new_goal"], d["old_goal"]))
    lines.append("")
    if d["done"]:
        lines.append("كمّل بنفس الوتيرة، وشوف <code>/planburndown</code> لو فيه امتحان قريب.")
    else:
        lines.append("أسبوع من غير ملفات مخلصة، ابدأ النهارده: <code>/plan</code>")
    return "\n".join(lines)


# ------------------------------------------------------------------ مراجعة الأهداف
def target_review(st=None, apply=False):
    """يقترح أهداف جديدة على متوسط درجاتك الحقيقي."""
    st = load() if st is None else st
    targets = st.get("targets") or {}
    sids = []
    for k in list(targets.keys()) + list((st.get("grades") or {}).keys()):
        if k not in sids and section(k):
            sids.append(k)
    out = []
    for sid in sids:
        g = grade_stats(sid, st)
        cur = g.get("pct")
        n = int(g.get("n") or 0)
        old = targets.get(sid)
        row = {"sid": sid, "name": (section(sid) or {}).get("n") or sid,
               "cur": cur, "n": n, "old": int(old) if old else None, "suggest": None,
               "why": ""}
        if cur is None or n < 2:
            row["why"] = "محتاج درجتين على الأقل"
            out.append(row)
            continue
        new = max(50, min(98, int(round(cur + 5))))
        row["suggest"] = new
        if old and abs(new - int(old)) < 3:
            row["why"] = "هدفك قريب من متوسطك"
        elif old and new > int(old):
            row["why"] = "متوسطك عدّى هدفك"
        elif old and new < int(old):
            row["why"] = "هدفك بعيد عن متوسطك"
        else:
            row["why"] = "مفيش هدف متسجل"
        out.append(row)
    if apply:
        changed = 0
        for r in out:
            if r["suggest"] and (r["old"] is None or abs(r["suggest"] - r["old"]) >= 3):
                st.setdefault("targets", {})[r["sid"]] = r["suggest"]
                changed += 1
        if changed:
            save(st)
        return out, changed
    return out, 0


def target_review_text(st=None, apply=False):
    st = load() if st is None else st
    rows, changed = target_review(st, apply=apply)
    lines = ["\U0001F3AF <b>مراجعة أهدافك</b>", ""]
    if not rows:
        lines.append("مفيش مواد بأهداف أو درجات لسه.")
        lines.append("")
        lines.append("حدد هدف: <code>/target fiqh 90</code>")
        return "\n".join(lines)
    if changed:
        lines.append("طبّقت <b>%d</b> هدف جديد \u2705" % changed)
        lines.append("")
    for r in rows:
        if r["cur"] is None or r["suggest"] is None:
            lines.append("• <b>%s</b> · %s" % (_esc(r["name"]), r["why"]))
            continue
        cur = int(round(r["cur"]))
        if r["old"] is None:
            lines.append("• <b>%s</b> · متوسطك %d · أقترح هدف <b>%d</b>"
                         % (_esc(r["name"]), cur, r["suggest"]))
        elif abs(r["suggest"] - r["old"]) < 3:
            lines.append("• <b>%s</b> · متوسطك %d وهدفك %d · مظبوط"
                         % (_esc(r["name"]), cur, r["old"]))
        else:
            lines.append("• <b>%s</b> · متوسطك %d · هدفك %d، أقترح <b>%d</b>"
                         % (_esc(r["name"]), cur, r["old"], r["suggest"]))
    if not apply:
        todo = [r for r in rows if r["suggest"] and
                (r["old"] is None or abs(r["suggest"] - r["old"]) >= 3)]
        if todo:
            lines.append("")
            lines.append("طبّقهم كلهم: <code>/targetreview apply</code>")
            lines.append("أو واحد واحد: <code>/target fiqh 92</code>")
    return "\n".join(lines)


# ------------------------------------------------------------------ أجندة مادة قبل الامتحان
def exam_agenda(sid, st=None):
    """٣ خطوات مرتبة لمادة قبل امتحانها: ملف متأخر، بطاقات مستحقة، سؤال مفتوح."""
    st = load() if st is None else st
    sid = str(sid or "").strip()
    sec = section(sid)
    if not sec:
        return None, "المادة «%s» مش موجودة. شوف المواد: /board" % sid
    exam = None
    for r in exam_rows(st):
        if str(r.get("k") or r.get("sid") or "") == sid:
            exam = r
            break
    left = [r for r in plan_left(st, limit=99) if r["sid"] == sid]
    left.sort(key=lambda r: -int(r.get("age") or 0))
    t = now_local().date().isoformat()
    srs = st.get("notes_srs") or {}
    due = []
    for k in (st.get("notes") or {}):
        if not k.startswith(sid + "::"):
            continue
        d = str((srs.get(k) or {}).get("due") or "")[:10]
        if not d or d <= t:
            due.append(k)
    doubts = [r for r in (st.get("doubts") or [])
              if isinstance(r, dict) and not r.get("done")
              and str(r.get("sid") or "") == sid]
    return {"sid": sid, "name": sec.get("n") or sec.get("t") or sid,
            "days": (int(exam.get("days")) if exam and exam.get("days") is not None else None),
            "file": (left[0] if left else None), "left": len(left),
            "cards": len(due), "doubts": len(doubts)}, ""


def exam_agenda_text(sid, st=None):
    st = load() if st is None else st
    d, err = exam_agenda(sid, st)
    if d is None:
        return err
    lines = ["\U0001F4CB <b>أجندة %s</b>" % _esc(d["name"]), ""]
    if d["days"] is not None:
        if d["days"] == 0:
            lines.append("الامتحان النهارده \U0001F525")
        elif d["days"] == 1:
            lines.append("الامتحان بكرة")
        else:
            lines.append("فاضل <b>%d</b> يوم على الامتحان" % d["days"])
        lines.append("")
    step = 1
    if d["file"]:
        lines.append("%d\uFE0F\u20E3 ابدأ بـ <b>%s</b> (متأخر %d يوم)"
                     % (step, _esc(str(d["file"]["title"])[:40]),
                        int(d["file"].get("age") or 0)))
        step += 1
    elif d["left"]:
        lines.append("%d\uFE0F\u20E3 فاضل <b>%d</b> ملف في الخطة" % (step, d["left"]))
        step += 1
    if d["cards"]:
        lines.append("%d\uFE0F\u20E3 افتح <b>%d</b> بطاقة مستحقة: <code>/flash</code>"
                     % (step, d["cards"]))
        step += 1
    if d["doubts"]:
        lines.append("%d\uFE0F\u20E3 اسأل المدرس <b>%d</b> سؤال: <code>/doubts</code>"
                     % (step, d["doubts"]))
        step += 1
    if step == 1:
        lines.append("مفيش ملفات ولا بطاقات ولا أسئلة مفتوحة في المادة دي \u2705")
        lines.append("اعمل مراجعة سريعة: <code>/examkit %s</code>" % d["sid"])
    else:
        lines.append("")
        lines.append("خلصت التلاتة؟ شوف <code>/exampack %s</code>" % d["sid"])
    return "\n".join(lines)


# ------------------------------------------------------------------ الميزات الجديدة
WHATS_NEW = [
    ("/teacherfollow", "كلام المدرس وأسئلتك قبل الحصة الجاية"),
    ("/sleepgrades", "نومك قبل يوم الدرجات بيأثر ولا لأ"),
    ("/targetpace", "هدفك محتاج كام نقطة في الأسبوع"),
    ("/srsplan", "بطاقاتك المستحقة قبل كل امتحان"),
    ("/planburndown", "خطتك كفاية قبل الامتحان ولا محتاجة تسريع"),
    ("/slipday", "أكتر يوم أسبوع بتأجل فيه"),
    ("/examafter", "رحّل اللي فاضل بعد ما الامتحان يعدي"),
    ("/weekclose", "اقفل أسبوعك وظبط هدف الأسبوع الجاي"),
    ("/targetreview", "أهدافك مظبوطة على متوسطك ولا محتاجة تعديل"),
    ("/examagenda", "٣ خطوات مرتبة لمادة قبل امتحانها"),
    ("/srsleech", "البطاقات اللي بتنساها كل مرة"),
]


def whats_new_text(limit=12):
    lines = ["\U0001F195 <b>آخر الميزات</b>", ""]
    for cmd, desc in WHATS_NEW[:int(limit)]:
        lines.append("<code>%s</code> · %s" % (cmd, desc))
    lines.append("")
    lines.append("كل الأوامر: <code>/help</code>")
    return "\n".join(lines)


# ------------------------------------------------------------------ بطاقات بتتنسي
def srs_leech(st=None, min_reps=3):
    """البطاقات اللي عدّت مراجعات كتير ولسه بترجع."""
    st = load() if st is None else st
    try:
        need = max(1, int(min_reps))
    except (TypeError, ValueError):
        need = 3
    srs = st.get("notes_srs") or {}
    td = now_local().date().isoformat()
    out = []
    for k, v in srs.items():
        if not isinstance(v, dict):
            continue
        try:
            reps = int(v.get("reps") or 0)
        except (TypeError, ValueError):
            reps = 0
        if reps < need:
            continue
        due = str(v.get("due") or "")[:10]
        sid, _sep, title = k.partition("::")
        out.append({"k": k, "sid": sid, "title": title or k, "reps": reps,
                    "due": due, "overdue": bool(due and due <= td),
                    "name": (section(sid) or {}).get("n") or sid})
    out.sort(key=lambda r: (-r["reps"], r["due"] or "9999"))
    return out


def srs_leech_text(st=None, min_reps=3):
    st = load() if st is None else st
    rows = srs_leech(st, min_reps)
    lines = ["\U0001F501 <b>بطاقات بتنساها</b>", ""]
    if not rows:
        lines.append("مفيش بطاقة عدّت %d مراجعات لسه \u2705" % int(min_reps))
        lines.append("")
        lines.append("بطاقاتك: <code>/flash</code>")
        return "\n".join(lines)
    lines.append("عندك <b>%d</b> بطاقة رجعتلك %d مرة أو أكتر." % (len(rows), int(min_reps)))
    lines.append("")
    for r in rows[:8]:
        tag = " · مستحقة" if r["overdue"] else ""
        lines.append("• <b>%s</b> · %s · %d مراجعة%s"
                     % (_esc(str(r["title"])[:40]), _esc(r["name"]), r["reps"], tag))
    lines.append("")
    lines.append("راجعهم: <code>/flash</code>")
    return "\n".join(lines)


# ------------------------------------------------------------------ أسبوع الامتحان
def exam_stress(st=None, days=60):
    """مقارنة أسبوع الامتحان بغيره: نوم، طاقة، تشتت، وملفات."""
    st = load() if st is None else st
    td = now_local().date()
    try:
        span = max(7, int(days))
    except (TypeError, ValueError):
        span = 60
    start = td - dt.timedelta(days=span)
    exam_days = set()
    for _sid, day in (st.get("exams") or {}).items():
        try:
            dd = dt.date.fromisoformat(str(day)[:10])
        except (TypeError, ValueError):
            continue
        for i in range(0, 7):
            exam_days.add((dd - dt.timedelta(days=i)).isoformat())
    sleep = st.get("sleep") or {}
    mood = st.get("mood") or {}
    mins = {}
    for r in (st.get("distractions") or []):
        if not isinstance(r, dict):
            continue
        d = str(r.get("d") or "")[:10]
        if not d:
            continue
        try:
            mins[d] = mins.get(d, 0) + int(r.get("m") or 0)
        except (TypeError, ValueError):
            continue
    done = {}
    for _k, rec in (st.get("items") or {}).items():
        d = str((rec or {}).get("done") or "")[:10]
        if d:
            done[d] = done.get(d, 0) + 1

    def avg(vals):
        vals = [v for v in vals if v is not None]
        return (sum(vals) / float(len(vals))) if vals else None

    ex = {"sleep": [], "mood": [], "dist": [], "done": []}
    ot = {"sleep": [], "mood": [], "dist": [], "done": []}
    d = start
    while d <= td:
        iso = d.isoformat()
        bucket = ex if iso in exam_days else ot
        try:
            sv = sleep.get(iso)
            bucket["sleep"].append(float(sv) if sv is not None else None)
        except (TypeError, ValueError):
            pass
        try:
            mv = mood.get(iso)
            bucket["mood"].append(int(mv) if mv is not None else None)
        except (TypeError, ValueError):
            pass
        bucket["dist"].append(mins.get(iso, 0) if iso in mins else None)
        bucket["done"].append(done.get(iso, 0) if iso in done else None)
        d += dt.timedelta(days=1)
    out = {"exam_days": len([x for x in exam_days if start.isoformat() <= x <= td.isoformat()])}
    for k in ("sleep", "mood", "dist", "done"):
        out["ex_" + k] = avg(ex[k])
        out["ot_" + k] = avg(ot[k])
    return out


def exam_stress_text(st=None):
    st = load() if st is None else st
    d = exam_stress(st)
    lines = ["\U0001F9E0 <b>أسابيع الامتحانات مقابل العادي</b>", ""]
    if not d["exam_days"]:
        lines.append("مفيش أيام امتحانات في آخر شهرين، فمش قادر أقارن.")
        lines.append("")
        lines.append("سجّل مواعيدك: <code>/exam fiqh 2027-01-05</code>")
        return "\n".join(lines)
    lines.append("أيام الامتحانات: <b>%d</b>" % d["exam_days"])
    lines.append("")
    rows = [
        ("النوم (ساعة)", d["ex_sleep"], d["ot_sleep"], "%0.1f"),
        ("الطاقة (من ٥)", d["ex_mood"], d["ot_mood"], "%0.1f"),
        ("تشتت (دقيقة/يوم)", d["ex_dist"], d["ot_dist"], "%d"),
        ("ملفات (في اليوم)", d["ex_done"], d["ot_done"], "%0.1f"),
    ]
    for label, a, b, fmt in rows:
        if a is None or b is None:
            continue
        lines.append("• %s: في الامتحانات <b>%s</b> · غير كده %s"
                     % (label, fmt % a, fmt % b))
    lines.append("")
    notes = []
    if d["ex_sleep"] is not None and d["ot_sleep"] is not None and d["ex_sleep"] < d["ot_sleep"] - 0.5:
        notes.append("بتنام أقل في أسابيع الامتحانات.")
    if d["ex_dist"] is not None and d["ot_dist"] is not None and d["ex_dist"] > d["ot_dist"] + 5:
        notes.append("بتتشتت أكتر في أسابيع الامتحانات.")
    if d["ex_done"] is not None and d["ot_done"] is not None and d["ex_done"] < d["ot_done"]:
        notes.append("بتخلص ملفات أقل في أسابيع الامتحانات.")
    if not notes:
        notes.append("مفيش فرق كبير، روتينك ثابت في الامتحانات \u2705")
    for n in notes:
        lines.append("• " + n)
    return "\n".join(lines)


# ------------------------------------------------------------------ توقع الدرجة
def exam_predict(st=None):
    """توقع مدى درجتك في كل امتحان جاي من تاريخك."""
    st = load() if st is None else st
    out = []
    for r in exam_rows(st):
        sid = str(r.get("k") or r.get("sid") or "")
        if not sid or not section(sid):
            continue
        try:
            days = int(r.get("days"))
        except (TypeError, ValueError):
            continue
        if days < 0:
            continue
        g = grade_stats(sid, st)
        daily = g.get("pct")
        res = [x for x in ((st.get("exam_results") or {}).get(sid) or [])
               if isinstance(x, dict)]
        pcts = []
        for x in res:
            try:
                m = float(x.get("m") or 0)
                sc = float(x.get("s") or 0)
            except (TypeError, ValueError):
                continue
            if m > 0:
                pcts.append(100.0 * sc / m)
        exam_avg = (sum(pcts) / len(pcts)) if pcts else None
        base = None
        if daily is not None and exam_avg is not None:
            base = 0.6 * daily + 0.4 * exam_avg
        elif daily is not None:
            base = daily
        elif exam_avg is not None:
            base = exam_avg
        low = high = None
        if base is not None:
            low = max(0, int(round(base - 8)))
            high = min(100, int(round(base + 8)))
        out.append({"sid": sid, "name": (section(sid) or {}).get("n") or sid,
                    "days": days, "daily": daily, "exam_avg": exam_avg,
                    "base": base, "low": low, "high": high,
                    "n_daily": int(g.get("n") or 0), "n_exam": len(pcts)})
    out.sort(key=lambda r: r["days"])
    return out


def exam_predict_text(st=None):
    st = load() if st is None else st
    rows = exam_predict(st)
    lines = ["\U0001F52E <b>المتوقع من تاريخك</b>", ""]
    if not rows:
        lines.append("مفيش امتحانات جاية مسجلة.")
        lines.append("")
        lines.append("سجّل: <code>/exam fiqh 2027-01-05</code>")
        return "\n".join(lines)
    for r in rows:
        when = "النهارده" if r["days"] == 0 else ("بكرة" if r["days"] == 1
                                                  else "بعد %d يوم" % r["days"])
        if r["base"] is None:
            lines.append("• <b>%s</b> · %s · محتاج درجات عشان أتوقع"
                         % (_esc(r["name"]), when))
            continue
        lines.append("• <b>%s</b> · %s · المتوقع <b>%d%% لـ %d%%</b>"
                     % (_esc(r["name"]), when, r["low"], r["high"]))
        bits = []
        if r["daily"] is not None:
            bits.append("درجاتك اليومية %d%% (%d درجة)" % (int(round(r["daily"])), r["n_daily"]))
        if r["exam_avg"] is not None:
            bits.append("امتحاناتك السابقة %d%%" % int(round(r["exam_avg"])))
        if bits:
            lines.append("  " + " · ".join(bits))
    lines.append("")
    lines.append("تقدير من تاريخك مش وعد، والمراجعة بتغيّره.")
    return "\n".join(lines)


# ------------------------------------------------------------------ رصّ المتأخرات
def plan_boost(st=None, days=None):
    """يوزّع كل المتأخرات على الأيام الجاية لكل مادة ورا بعض."""
    st = load() if st is None else st
    left = plan_left(st, limit=200)
    if not left:
        return {"subjects": [], "total": 0, "days": 0}
    sids = []
    for r in left:
        if r["sid"] and r["sid"] not in sids:
            sids.append(r["sid"])
    span = days
    if span is None:
        days_to_exam = None
        for r in exam_rows(st):
            sid = str(r.get("k") or r.get("sid") or "")
            if sid in sids:
                try:
                    d = int(r.get("days"))
                except (TypeError, ValueError):
                    continue
                if d > 0 and (days_to_exam is None or d < days_to_exam):
                    days_to_exam = d
        span = days_to_exam if days_to_exam else 7
    try:
        span = max(1, min(30, int(span)))
    except (TypeError, ValueError):
        span = 7
    out = []
    for sid in sids:
        n_left = len([r for r in left if r["sid"] == sid])
        try:
            ok, _msg = plan_spread(sid, span)
        except Exception:  # noqa: BLE001
            ok = False
        out.append({"sid": sid, "name": (section(sid) or {}).get("n") or sid,
                    "left": n_left, "ok": bool(ok)})
    return {"subjects": out, "total": len(left), "days": span}


def plan_boost_text(st=None, days=None):
    st = load() if st is None else st
    d = plan_boost(st, days)
    lines = ["\U0001F680 <b>رصّ المتأخرات</b>", ""]
    if not d["total"]:
        lines.append("مفيش متأخرات في الخطة \u2705")
        return "\n".join(lines)
    lines.append("وزّعت <b>%d</b> ملف على <b>%d</b> يوم." % (d["total"], d["days"]))
    lines.append("")
    for r in d["subjects"]:
        mark = "✅" if r["ok"] else "⚠️"
        lines.append("%s <b>%s</b> · %d ملف" % (mark, _esc(r["name"]), r["left"]))
    lines.append("")
    lines.append("شوف الخطة: <code>/plan</code> · الأسبوع: <code>/weekplan</code>")
    return "\n".join(lines)


# ------------------------------------------------------------------ دين النوم قبل الامتحان
def sleep_debt_plan(st=None, days=None):
    """خطة نوم لحد الامتحان الجاي: كام ساعة كل ليلة عشان تسدد الدين."""
    st = load() if st is None else st
    goal = float(sleep_goal(st) or 0)
    debt = sleep_debt(goal=goal, days=14, st=st)
    owed = 0.0
    try:
        owed = float(debt.get("debt") or 0)
    except (TypeError, ValueError):
        owed = 0.0
    owed = owed if owed > 0 else 0.0
    nxt = None
    for r in exam_rows(st):
        try:
            d = int(r.get("days"))
        except (TypeError, ValueError):
            continue
        if d >= 0 and (nxt is None or d < nxt["days"]):
            nxt = {"days": d, "date": str(r.get("date") or "")[:10],
                   "sid": str(r.get("k") or r.get("sid") or "")}
    if days is None:
        days = (nxt["days"] if nxt and nxt["days"] > 0 else 7)
    try:
        days = max(1, min(30, int(days)))
    except (TypeError, ValueError):
        days = 7
    extra = (owed / float(days)) if owed else 0.0
    per_night = goal + extra
    return {"goal": goal, "owed": owed, "days": days, "per_night": per_night,
            "exam": nxt}


def sleep_debt_plan_text(st=None, days=None):
    st = load() if st is None else st
    d = sleep_debt_plan(st, days)
    lines = ["\U0001F634 <b>نومك لحد الامتحان</b>", ""]
    if not d["goal"]:
        lines.append("محددتش هدف نوم. حدده: <code>/sleepgoal 7.5</code>")
        return "\n".join(lines)
    if d["exam"]:
        lines.append("الامتحان الجاي بعد <b>%d</b> يوم." % d["exam"]["days"])
    else:
        lines.append("مفيش امتحان مسجل، هنحسب على %d يوم." % d["days"])
    lines.append("")
    if d["owed"] >= 1:
        lines.append("عليك دين نوم <b>%0.1f</b> ساعة." % d["owed"])
        lines.append("عشان تسدده قبل الامتحان: <b>%0.1f</b> ساعة كل ليلة."
                     % d["per_night"])
        lines.append("يعني تنام بدري بحوالي <b>%d</b> دقيقة عن المعتاد."
                     % int(round((d["per_night"] - d["goal"]) * 60)))
    else:
        lines.append("مفيش دين نوم، كمّل على <b>%0.1f</b> ساعة في الليلة ✅" % d["goal"])
    lines.append("")
    lines.append("سجّل نومك: <code>/sleep 7.5</code> · تفاصيل: <code>/sleepdebt</code>")
    return "\n".join(lines)


# ------------------------------------------------------------------ غلطاتك كبطاقات
def mb_cards(st=None):
    """يحوّل غلطاتك اللي ما اتصلحتش لبطاقات مراجعة."""
    st = load() if st is None else st
    bank = [r for r in (st.get("mistake_bank") or []) if isinstance(r, dict)]
    notes = st.setdefault("notes", {})
    srs = st.setdefault("notes_srs", {})
    added = 0
    skipped = 0
    for i, r in enumerate(bank, 1):
        if str(r.get("fixed") or "").strip():
            continue
        sid = str(r.get("sid") or "").strip()
        what = str(r.get("what") or "").strip()
        why = str(r.get("why") or "").strip()
        if not sid or not section(sid) or len(what) < 3:
            continue
        title = "غلطة %d" % i
        k = key(sid, title)
        if k in notes:
            skipped += 1
            continue
        body = what
        if why:
            body = "%s — السبب: %s" % (what, why)
        notes[k] = body[:300]
        srs[k] = {"due": today(), "reps": 0, "last": ""}
        added += 1
    if added:
        save(st)
    return {"added": added, "skipped": skipped,
            "open": len([r for r in bank if not str(r.get("fixed") or "").strip()])}


def mb_cards_text(st=None):
    st = load() if st is None else st
    d = mb_cards(st)
    lines = ["\U0001F5C2 <b>غلطاتك كبطاقات</b>", ""]
    if not d["open"]:
        lines.append("مفيش غلطات مفتوحة في بنك الغلطات \u2705")
        lines.append("")
        lines.append("ضيف غلطة: <code>/mb fiqh نسيت التشهد</code>")
        return "\n".join(lines)
    if d["added"]:
        lines.append("عملت <b>%d</b> بطاقة من غلطاتك." % d["added"])
    else:
        lines.append("كل غلطاتك المفتوحة عندها بطاقة خلاص.")
    if d["skipped"]:
        lines.append("(فيه %d كانت موجودة قبل كده)" % d["skipped"])
    lines.append("")
    lines.append("راجعهم: <code>/flash</code>")
    return "\n".join(lines)


# ------------------------------------------------------------------ ليلة الشنطة
def exam_kit_day(st=None):
    """يحط تذكير ليلة الامتحان تجهّز الشنطة."""
    st = load() if st is None else st
    nxt = None
    for r in exam_rows(st):
        try:
            d = int(r.get("days"))
        except (TypeError, ValueError):
            continue
        if d >= 0 and (nxt is None or d < nxt["days"]):
            nxt = {"days": d, "date": str(r.get("date") or "")[:10],
                   "sid": str(r.get("k") or r.get("sid") or "")}
    if nxt is None:
        return {"ok": False, "msg": "مفيش امتحان جاي مسجل. سجّل: <code>/exam fiqh 2027-01-05</code>"}
    if nxt["days"] == 0:
        return {"ok": False, "msg": "الامتحان النهارده، جهّز الشنطة دلوقتي: <code>/kitcheck</code>"}
    try:
        dd = dt.date.fromisoformat(nxt["date"])
    except (TypeError, ValueError):
        return {"ok": False, "msg": "تاريخ الامتحان مش واضح."}
    night = dd - dt.timedelta(days=1)
    name = (section(nxt["sid"]) or {}).get("n") or nxt["sid"]
    body = "جهّز شنطة امتحان %s" % name
    rows = st.setdefault("once_reminders", [])
    for r in rows:
        if isinstance(r, dict) and str(r.get("date") or "")[:10] == night.isoformat()                 and body in str(r.get("t") or ""):
            return {"ok": True, "exists": True, "date": night.isoformat(),
                    "sid": nxt["sid"], "name": name}
    ok, msg = add_once_reminder(night.isoformat(), body, at="20:00", st=st)
    return {"ok": bool(ok), "exists": False, "date": night.isoformat(),
            "sid": nxt["sid"], "name": name, "msg": msg}


def exam_kit_day_text(st=None):
    st = load() if st is None else st
    d = exam_kit_day(st)
    if not d.get("ok"):
        return d.get("msg") or "مش قادر أحدد الميعاد."
    lines = ["\U0001F45F <b>ليلة الشنطة</b>", ""]
    if d.get("exists"):
        lines.append("التذكير موجود خلاص: <b>%s</b> الساعة 20:00." % d["date"])
    else:
        lines.append("حطيت تذكير <b>%s</b> الساعة 20:00 تجهّز الشنطة." % d["date"])
    lines.append("")
    lines.append("الشنطة نفسها: <code>/kitcheck</code>")
    return "\n".join(lines)


# ------------------------------------------------------------------ غلطات قديمة
def mb_age(st=None, days=30):
    """غلطات لسه مفتوحة من أكتر من N يوم."""
    st = load() if st is None else st
    try:
        span = max(1, int(days))
    except (TypeError, ValueError):
        span = 30
    td = now_local().date()
    out = []
    for i, r in enumerate(st.get("mistake_bank") or [], 1):
        if not isinstance(r, dict):
            continue
        if str(r.get("fixed") or "").strip():
            continue
        d = str(r.get("d") or "")[:10]
        try:
            age = (td - dt.date.fromisoformat(d)).days
        except (TypeError, ValueError):
            age = 0
        if age < span:
            continue
        out.append({"n": i, "sid": str(r.get("sid") or ""),
                    "name": (section(str(r.get("sid") or "")) or {}).get("n")
                    or str(r.get("sid") or ""),
                    "what": str(r.get("what") or ""), "why": str(r.get("why") or ""),
                    "d": d, "age": int(age)})
    out.sort(key=lambda r: -r["age"])
    return out


def mb_age_text(st=None, days=30):
    st = load() if st is None else st
    rows = mb_age(st, days)
    lines = ["\U0001F5D3 <b>غلطات قديمة</b>", ""]
    if not rows:
        lines.append("مفيش غلطة مفتوحة من أكتر من %d يوم \u2705" % int(days))
        lines.append("")
        lines.append("بنك الغلطات: <code>/mb</code>")
        return "\n".join(lines)
    lines.append("عندك <b>%d</b> غلطة مفتوحة من أكتر من %d يوم." % (len(rows), int(days)))
    lines.append("")
    for r in rows[:8]:
        lines.append("• <b>%s</b> · %s · من %d يوم"
                     % (_esc(r["name"]), _esc(r["what"][:60]), r["age"]))
    lines.append("")
    lines.append("اقفلها: <code>/mbfix</code> · أو اعملها بطاقات: <code>/mbcards</code>")
    return "\n".join(lines)


# ------------------------------------------------------------------ ملاحظات قبل الامتحان
def notes_exam(st=None, days=14):
    """ملاحظات مواد امتحاناتها قريبة ولسه ما اتراجعتش."""
    st = load() if st is None else st
    try:
        span = max(1, int(days))
    except (TypeError, ValueError):
        span = 14
    exams = {}
    for r in exam_rows(st):
        sid = str(r.get("k") or r.get("sid") or "")
        try:
            d = int(r.get("days"))
        except (TypeError, ValueError):
            continue
        if sid and 0 <= d <= span:
            exams[sid] = d
    if not exams:
        return []
    reviewed = st.get("notes_reviewed") or {}
    out = []
    for k, v in (st.get("notes") or {}).items():
        if not isinstance(v, str) or not v.strip():
            continue
        sid, _sep, title = k.partition("::")
        if sid not in exams:
            continue
        last = str(reviewed.get(k) or "")[:10]
        out.append({"k": k, "sid": sid, "title": title or k,
                    "name": (section(sid) or {}).get("n") or sid,
                    "days": exams[sid], "last": last,
                    "never": not last})
    out.sort(key=lambda r: (r["days"], r["last"] or ""))
    return out


def notes_exam_text(st=None, days=14):
    st = load() if st is None else st
    rows = notes_exam(st, days)
    lines = ["\U0001F4DD <b>ملاحظات قبل الامتحان</b>", ""]
    if not rows:
        lines.append("مفيش ملاحظات لمواد امتحاناتها في الأيام الـ%d الجايين." % int(days))
        lines.append("")
        lines.append("اكتب ملاحظة: <code>/noteadd fiqh ملاحظة</code>")
        return "\n".join(lines)
    lines.append("عندك <b>%d</b> ملاحظة في مواد امتحاناتها قريبة." % len(rows))
    lines.append("")
    for r in rows[:8]:
        when = "النهارده" if r["days"] == 0 else ("بكرة" if r["days"] == 1
                                                  else "بعد %d يوم" % r["days"])
        tag = "ما اتراجعتش" if r["never"] else ("آخر مراجعة %s" % r["last"][5:])
        lines.append("• <b>%s</b> · %s · %s (%s)"
                     % (_esc(str(r["title"])[:40]), _esc(r["name"]), when, tag))
    lines.append("")
    lines.append("راجعهم: <code>/notesreview</code> · أو <code>/flash</code>")
    return "\n".join(lines)


# ------------------------------------------------------------------ صباح الامتحان
def exam_morning(sid=None, st=None):
    """صباح الامتحان: الميعاد والمكان، الشنطة، وآخر حاجتين تراجعهم."""
    st = load() if st is None else st
    target = str(sid or "").strip()
    row = None
    for r in exam_rows(st):
        k = str(r.get("k") or r.get("sid") or "")
        if target:
            if k == target:
                row = r
                break
            continue
        try:
            d = int(r.get("days"))
        except (TypeError, ValueError):
            continue
        if 0 <= d <= 1 and (row is None or d < int(row.get("days") or 9)):
            row = r
    if row is None:
        return None
    k = str(row.get("k") or row.get("sid") or "")
    info = exam_info(st, k)
    kit = [it for it in (st.get("exam_kit") or []) if isinstance(it, dict)]
    kit_left = [it.get("t") for it in kit if not it.get("done")]
    t = now_local().date().isoformat()
    srs = st.get("notes_srs") or {}
    cards = [c for c in (st.get("notes") or {})
             if c.startswith(k + "::")
             and str((srs.get(c) or {}).get("due") or "")[:10] <= t]
    bank = [r for r in (st.get("mistake_bank") or [])
            if isinstance(r, dict) and not str(r.get("fixed") or "").strip()
            and str(r.get("sid") or "") == k]
    return {"sid": k, "name": (section(k) or {}).get("n") or k,
            "days": int(row.get("days") or 0),
            "time": str(info.get("time") or ""), "place": str(info.get("place") or ""),
            "kit_left": kit_left, "cards": len(cards), "mistakes": bank[:2]}


def exam_morning_text(sid=None, st=None):
    st = load() if st is None else st
    d = exam_morning(sid, st)
    lines = ["\u2600\uFE0F <b>صباح الامتحان</b>", ""]
    if d is None:
        lines.append("مفيش امتحان النهارده ولا بكرة.")
        lines.append("")
        lines.append("شوف اللي جاي: <code>/exams</code>")
        return "\n".join(lines)
    if d["days"] == 0:
        when = "النهارده"
    elif d["days"] == 1:
        when = "بكرة"
    else:
        when = "بعد %d يوم" % d["days"]
    lines.append("<b>%s</b> · %s" % (_esc(d["name"]), when))
    bits = []
    if d["time"]:
        bits.append("⏰ %s" % d["time"])
    if d["place"]:
        bits.append("📍 %s" % d["place"])
    if bits:
        lines.append(" · ".join(bits))
    lines.append("")
    if d["kit_left"]:
        lines.append("🎒 الشنطة ناقصة: %s" % "، ".join([str(x) for x in d["kit_left"][:4]]))
    else:
        lines.append("🎒 الشنطة كاملة ✅")
    if d["mistakes"]:
        lines.append("")
        lines.append("<b>آخر حاجتين تراجعهم:</b>")
        for r in d["mistakes"]:
            lines.append("• %s" % _esc(str(r.get("what") or "")[:70]))
    if d["cards"]:
        lines.append("")
        lines.append("🗂 عندك <b>%d</b> بطاقة مستحقة: <code>/flash</code>" % d["cards"])
    lines.append("")
    lines.append("بالتوفيق \U0001F4AA")
    return "\n".join(lines)


# ------------------------------------------------------------------ إحساسك بالامتحان
def exam_feel_set(sid, feel, st=None):
    """يسجل إحساسك بعد امتحان مادة."""
    st = load() if st is None else st
    sid = str(sid or "").strip()
    if not section(sid):
        return False, "المادة «%s» مش موجودة. شوف المواد: /board" % sid
    alias = {"سهل": "easy", "easy": "easy", "متوسط": "ok", "ok": "ok",
             "عادي": "ok", "صعب": "hard", "hard": "hard", "وحش": "hard"}
    f = alias.get(str(feel or "").strip().lower())
    if not f:
        return False, "اكتب إحساسك: سهل أو متوسط أو صعب."
    st.setdefault("exam_feel", {})[sid] = {"f": f, "d": today()}
    save(st)
    ar = {"easy": "سهل", "ok": "متوسط", "hard": "صعب"}
    return True, "📝 سجلت إن امتحان %s كان <b>%s</b>." % (
        (section(sid) or {}).get("n") or sid, ar.get(f, f))


def exam_feel_rows(st=None):
    st = load() if st is None else st
    feels = st.get("exam_feel") or {}
    out = []
    for sid, rec in feels.items():
        if not isinstance(rec, dict):
            continue
        if not section(sid):
            continue
        pcts = []
        for x in ((st.get("exam_results") or {}).get(sid) or []):
            if not isinstance(x, dict):
                continue
            try:
                m = float(x.get("m") or 0)
                sc = float(x.get("s") or 0)
            except (TypeError, ValueError):
                continue
            if m > 0:
                pcts.append(100.0 * sc / m)
        out.append({"sid": sid, "name": (section(sid) or {}).get("n") or sid,
                    "f": str(rec.get("f") or ""), "d": str(rec.get("d") or "")[:10],
                    "pct": (sum(pcts) / len(pcts)) if pcts else None})
    out.sort(key=lambda r: r["d"])
    return out


def exam_feel_text(st=None):
    st = load() if st is None else st
    rows = exam_feel_rows(st)
    ar = {"easy": "سهل", "ok": "متوسط", "hard": "صعب"}
    lines = ["\U0001F9E0 <b>إحساسك بالامتحانات</b>", ""]
    if not rows:
        lines.append("مسجلتش إحساسك بأي امتحان لسه.")
        lines.append("")
        lines.append("بعد الامتحان: <code>/examfeel fiqh صعب</code>")
        return "\n".join(lines)
    for r in rows:
        feel = ar.get(r["f"], r["f"])
        if r["pct"] is None:
            lines.append("• <b>%s</b> · %s · النتيجة لسه" % (_esc(r["name"]), feel))
            continue
        pct = int(round(r["pct"]))
        if r["f"] == "hard" and pct >= 70:
            tag = "أحسن من إحساسك"
        elif r["f"] == "easy" and pct < 60:
            tag = "الإحساس خدعك"
        else:
            tag = "متوافق"
        lines.append("• <b>%s</b> · %s · نتيجتك %d%% · %s"
                     % (_esc(r["name"]), feel, pct, tag))
    return "\n".join(lines)


# ------------------------------------------------------------------ تنضيف الأسئلة القديمة
def doubt_clean(sid="", days=14, st=None):
    """يقفل الأسئلة القديمة اللي عدّى عليها N يوم."""
    st = load() if st is None else st
    sid = str(sid or "").strip()
    if sid and not section(sid):
        return None, "المادة «%s» مش موجودة." % sid
    try:
        span = max(1, int(days))
    except (TypeError, ValueError):
        span = 14
    td = now_local().date()
    closed = 0
    for r in (st.get("doubts") or []):
        if not isinstance(r, dict) or r.get("done"):
            continue
        if sid and str(r.get("sid") or "") != sid:
            continue
        d = str(r.get("d") or "")[:10]
        try:
            age = (td - dt.date.fromisoformat(d)).days
        except (TypeError, ValueError):
            continue
        if age < span:
            continue
        r["done"] = today()
        closed += 1
    if closed:
        save(st)
    left = len([r for r in (st.get("doubts") or [])
                if isinstance(r, dict) and not r.get("done")
                and (not sid or str(r.get("sid") or "") == sid)])
    return {"closed": closed, "left": left, "sid": sid, "days": span}, ""


def doubt_clean_text(sid="", days=14, st=None):
    st = load() if st is None else st
    d, err = doubt_clean(sid, days, st)
    if d is None:
        return err
    lines = ["\U0001F9F9 <b>تنضيف الأسئلة القديمة</b>", ""]
    if not d["closed"]:
        lines.append("مفيش أسئلة عدّى عليها %d يوم." % d["days"])
    else:
        lines.append("قفلت <b>%d</b> سؤال قديم." % d["closed"])
    lines.append("فاضل مفتوح: <b>%d</b>" % d["left"])
    lines.append("")
    lines.append("شوف الباقي: <code>/doubts</code>")
    return "\n".join(lines)


# ------------------------------------------------------------------ ثباتك فوق الهدف
def target_keep(st=None, weeks=8):
    """كام أسبوع ورا بعض ومتوسطك فوق هدفك."""
    st = load() if st is None else st
    try:
        span = max(1, int(weeks))
    except (TypeError, ValueError):
        span = 8
    td = now_local().date()
    targets = st.get("targets") or {}
    out = []
    for sid, pct in targets.items():
        sec = section(sid)
        if not sec:
            continue
        try:
            target = float(pct)
        except (TypeError, ValueError):
            continue
        buckets = {}
        for r in ((st.get("grades") or {}).get(sid) or []):
            if not isinstance(r, dict):
                continue
            d = str(r.get("d") or "")[:10]
            try:
                m = float(r.get("m") or 0)
                sc = float(r.get("s") or 0)
                dd = dt.date.fromisoformat(d)
            except (TypeError, ValueError):
                continue
            if m <= 0:
                continue
            if (td - dd).days > span * 7:
                continue
            wk = dd.isocalendar()[:2]
            buckets.setdefault(wk, []).append(100.0 * sc / m)
        if not buckets:
            out.append({"sid": sid, "name": sec.get("n") or sid, "target": target,
                        "weeks": 0, "above": 0, "avg": None})
            continue
        keys = sorted(buckets.keys())
        above = 0
        for k in reversed(keys):
            vals = buckets[k]
            avg = sum(vals) / float(len(vals))
            if avg >= target:
                above += 1
            else:
                break
        all_avg = sum(sum(v) for v in buckets.values()) / float(
            sum(len(v) for v in buckets.values()))
        out.append({"sid": sid, "name": sec.get("n") or sid, "target": target,
                    "weeks": len(keys), "above": above, "avg": all_avg})
    out.sort(key=lambda r: -r["above"])
    return out


def target_keep_text(st=None, weeks=8):
    st = load() if st is None else st
    rows = target_keep(st, weeks)
    lines = ["\U0001F4C8 <b>ثباتك فوق هدفك</b>", ""]
    if not rows:
        lines.append("مفيش أهداف متسجلة.")
        lines.append("")
        lines.append("حدد هدف: <code>/target fiqh 90</code>")
        return "\n".join(lines)
    for r in rows:
        if not r["weeks"]:
            lines.append("• <b>%s</b> · هدف %d · مفيش درجات الفترة دي"
                         % (_esc(r["name"]), int(r["target"])))
            continue
        if r["above"]:
            lines.append("• <b>%s</b> · <b>%d</b> أسبوع ورا بعض فوق هدفك (%d) \u2705"
                         % (_esc(r["name"]), r["above"], int(r["target"])))
        else:
            lines.append("• <b>%s</b> · متوسطك %d وهدفك %d · محتاج شد"
                         % (_esc(r["name"]), int(round(r["avg"])), int(r["target"])))
    lines.append("")
    lines.append("الوتيرة المطلوبة: <code>/targetpace</code>")
    return "\n".join(lines)


# ------------------------------------------------------------------ مسار الامتحان
def exam_help_text():
    lines = ["\U0001F9ED <b>مسار الامتحان خطوة بخطوة</b>", ""]
    lines.append("<b>قبل بأسبوع:</b>")
    lines.append("• <code>/exam fiqh 2027-02-01</code> حدد الموعد")
    lines.append("• <code>/examready</code> جاهزيتك لكل مادة")
    lines.append("• <code>/planburndown</code> خطتك كفاية؟")
    lines.append("• <code>/srsplan</code> بطاقاتك قبل الامتحان")
    lines.append("• <code>/examagenda fiqh</code> ٣ خطوات للمادة")
    lines.append("")
    lines.append("<b>قبل بيوم:</b>")
    lines.append("• <code>/kitcheck</code> الشنطة")
    lines.append("• <code>/exampack fiqh</code> ملف تحضير المادة")
    lines.append("• <code>/examkitday</code> تذكير ليلة الشنطة")
    lines.append("")
    lines.append("<b>يوم الامتحان:</b>")
    lines.append("• <code>/exammorning</code> الميعاد والشنطة وآخر مراجعة")
    lines.append("")
    lines.append("<b>بعد الامتحان:</b>")
    lines.append("• <code>/examresult fiqh 17/20</code> سجل النتيجة")
    lines.append("• <code>/examfeel fiqh صعب</code> إحساسك")
    lines.append("• <code>/examafter fiqh</code> رحّل اللي فاضل")
    lines.append("")
    lines.append("<b>للمتابعة:</b> <code>/examstress</code> · <code>/exampredict</code> · <code>/exams</code>")
    return "\n".join(lines)


# ------------------------------------------------------------------ أسئلتك أسبوع بأسبوع
def doubt_week(st=None, weeks=6):
    """عدد الأسئلة اللي سألتها كل أسبوع."""
    st = load() if st is None else st
    try:
        span = max(1, int(weeks))
    except (TypeError, ValueError):
        span = 6
    td = now_local().date()
    buckets = {}
    for r in (st.get("doubts") or []):
        if not isinstance(r, dict):
            continue
        d = str(r.get("d") or "")[:10]
        try:
            dd = dt.date.fromisoformat(d)
        except (TypeError, ValueError):
            continue
        if (td - dd).days > span * 7:
            continue
        wk = dd.isocalendar()[:2]
        buckets[wk] = buckets.get(wk, 0) + 1
    out = []
    for wk in sorted(buckets.keys(), reverse=True):
        out.append({"week": "%d-W%02d" % (wk[0], wk[1]), "n": buckets[wk]})
    return out


def doubt_week_text(st=None, weeks=6):
    st = load() if st is None else st
    rows = doubt_week(st, weeks)
    open_n = len([r for r in (st.get("doubts") or [])
                  if isinstance(r, dict) and not r.get("done")])
    lines = ["\U0001F4C8 <b>أسئلتك أسبوع بأسبوع</b>", ""]
    if not rows:
        lines.append("مسجلتش أسئلة الفترة دي.")
        lines.append("")
        lines.append("سجّل سؤال: <code>/doubt fiqh السؤال</code>")
        return "\n".join(lines)
    for r in rows:
        bar = "█" * min(10, int(r["n"]))
        lines.append("• %s: <b>%d</b> %s" % (r["week"], r["n"], bar))
    lines.append("")
    lines.append("مفتوح دلوقتي: <b>%d</b> · <code>/doubts</code>" % open_n)
    if len(rows) >= 2:
        if rows[0]["n"] > rows[1]["n"]:
            lines.append("أسئلتك زادت الأسبوع ده، ده مؤشر إنك بتذاكر أعمق \U0001F44D")
        elif rows[0]["n"] < rows[1]["n"]:
            lines.append("أسئلتك قلت الأسبوع ده، خد بالك متسيبش حاجة مش فاهمها.")
    return "\n".join(lines)


# ------------------------------------------------------------------ سلسلة الخطة
def plan_streak(st=None, days=30):
    """أيام ورا بعض خلّصت فيها ملف من خطتك."""
    st = load() if st is None else st
    try:
        span = max(1, int(days))
    except (TypeError, ValueError):
        span = 30
    td = now_local().date()
    start = td - dt.timedelta(days=span)
    done_days = set()
    for _k, rec in (st.get("items") or {}).items():
        d = str((rec or {}).get("done") or "")[:10]
        if not d:
            continue
        try:
            dd = dt.date.fromisoformat(d)
        except (TypeError, ValueError):
            continue
        if dd < start:
            continue
        done_days.add(dd)
    streak = 0
    d = td
    while d in done_days:
        streak += 1
        d = d - dt.timedelta(days=1)
    best = 0
    run = 0
    prev = None
    for day in sorted(done_days):
        if prev is not None and (day - prev).days == 1:
            run += 1
        else:
            run = 1
        best = max(best, run)
        prev = day
    return {"streak": streak, "best": best, "days": len(done_days), "span": span}


def plan_streak_text(st=None, days=30):
    st = load() if st is None else st
    d = plan_streak(st, days)
    lines = ["\U0001F525 <b>سلسلة خطتك</b>", ""]
    if not d["days"]:
        lines.append("لسه ما خلصتش ملفات في آخر %d يوم." % d["span"])
        lines.append("")
        lines.append("ابدأ بملف واحد: <code>/plan</code>")
        return "\n".join(lines)
    lines.append("سلسلتك الحالية: <b>%d</b> يوم" % d["streak"])
    lines.append("أطول سلسلة: <b>%d</b> يوم" % d["best"])
    lines.append("أيام فيها إنجاز: <b>%d</b> من %d" % (d["days"], d["span"]))
    lines.append("")
    if d["streak"] >= 3:
        lines.append("متكسرش السلسلة \U0001F4AA")
    elif d["streak"] == 1:
        lines.append("يوم واحد، خلّي بكرة كمان ملف.")
    else:
        lines.append("ابدأ سلسلة جديدة النهارده: <code>/plan</code>")
    lines.append("")
    lines.append("حرق الخطة: <code>/planburndown</code>")
    return "\n".join(lines)


# ------------------------------------------------------------------ حصيلة الأسبوع
def week_wins(st=None, days=7):
    """حصيلة الأسبوع: ملفات، دقايق، درجات، وأسئلة اتقفلت."""
    st = load() if st is None else st
    td = now_local().date()
    try:
        span = max(1, int(days))
    except (TypeError, ValueError):
        span = 7
    since = (td - dt.timedelta(days=span)).isoformat()
    files = 0
    for _k, rec in (st.get("items") or {}).items():
        d = str((rec or {}).get("done") or "")[:10]
        if d and d >= since:
            files += 1
    mins = 0
    for d, v in (st.get("minutes_by_day") or {}).items():
        if str(d)[:10] >= since:
            try:
                mins += int(v or 0)
            except (TypeError, ValueError):
                continue
    grades = 0
    pcts = []
    for _sid, rows in (st.get("grades") or {}).items():
        for r in (rows or []):
            if not isinstance(r, dict):
                continue
            d = str(r.get("d") or "")[:10]
            if not d or d < since:
                continue
            try:
                m = float(r.get("m") or 0)
                sc = float(r.get("s") or 0)
            except (TypeError, ValueError):
                continue
            if m > 0:
                grades += 1
                pcts.append(100.0 * sc / m)
    doubts = len([r for r in (st.get("doubts") or [])
                  if isinstance(r, dict) and str(r.get("done") or "")[:10] >= since])
    return {"files": files, "mins": mins, "grades": grades,
            "avg": (sum(pcts) / len(pcts)) if pcts else None,
            "doubts": doubts, "span": span}


def week_wins_text(st=None, days=7):
    st = load() if st is None else st
    d = week_wins(st, days)
    lines = ["\U0001F3C6 <b>حصيلة الأسبوع</b>", ""]
    lines.append("• ملفات خلصتها: <b>%d</b>" % d["files"])
    lines.append("• دقايق تركيز: <b>%d</b>" % d["mins"])
    lines.append("• درجات سجلتها: <b>%d</b>" % d["grades"])
    if d["avg"] is not None:
        lines.append("• متوسطها: <b>%d%%</b>" % int(round(d["avg"])))
    lines.append("• أسئلة قفلتها: <b>%d</b>" % d["doubts"])
    lines.append("")
    if d["files"] >= 5:
        lines.append("أسبوع شغل حقيقي \U0001F4AA")
    elif d["files"]:
        lines.append("خطوة كويسة، زوّد ملف كمان الأسبوع الجاي.")
    else:
        lines.append("أسبوع فاضي من الملفات، ابدأ: <code>/plan</code>")
    lines.append("")
    lines.append("قفل الأسبوع وهدف جديد: <code>/weekclose</code>")
    return "\n".join(lines)


# ------------------------------------------------------------------ ساعة الامتحان
def _shift_hm(hm, minutes):
    """يطرح دقايق من وقت HH:MM ويرجّع HH:MM."""
    try:
        h, m = [int(x) for x in str(hm).strip().split(":")[:2]]
    except (TypeError, ValueError):
        return None
    total = h * 60 + m - int(minutes)
    while total < 0:
        total += 24 * 60
    return "%02d:%02d" % (total // 60, total % 60)


def exam_clock(sid=None, st=None):
    """خطة ساعة الامتحان من وقت الامتحان المسجل."""
    st = load() if st is None else st
    target = str(sid or "").strip()
    row = None
    for r in exam_rows(st):
        k = str(r.get("k") or r.get("sid") or "")
        if target:
            if k == target:
                row = r
                break
            continue
        try:
            d = int(r.get("days"))
        except (TypeError, ValueError):
            continue
        if d >= 0 and (row is None or d < int(row.get("days") or 999)):
            row = r
    if row is None:
        return None
    k = str(row.get("k") or row.get("sid") or "")
    info = exam_info(st, k)
    hm = str(info.get("time") or "").strip()
    if not hm:
        return {"sid": k, "name": (section(k) or {}).get("n") or k,
                "need_time": True, "days": int(row.get("days") or 0)}
    wake = _shift_hm(hm, 120)
    leave = _shift_hm(hm, 45)
    arrive = _shift_hm(hm, 30)
    if not (wake and leave and arrive):
        return {"sid": k, "name": (section(k) or {}).get("n") or k,
                "need_time": True, "days": int(row.get("days") or 0)}
    return {"sid": k, "name": (section(k) or {}).get("n") or k,
            "need_time": False, "time": hm, "wake": wake, "leave": leave,
            "arrive": arrive, "days": int(row.get("days") or 0),
            "place": str(info.get("place") or "").strip()}


def exam_clock_text(sid=None, st=None):
    st = load() if st is None else st
    d = exam_clock(sid, st)
    lines = ["\u23F0 <b>خطة يوم الامتحان</b>", ""]
    if d is None:
        lines.append("مفيش امتحان مسجل. سجّل: <code>/exam fiqh 2027-01-05</code>")
        return "\n".join(lines)
    when = ("النهارده" if d["days"] == 0 else
            ("بكرة" if d["days"] == 1 else "بعد %d يوم" % d["days"]))
    lines.append("<b>%s</b> · %s" % (_esc(d["name"]), when))
    if d["need_time"]:
        lines.append("")
        lines.append("مسجلش وقت الامتحان. حدده: <code>/examtime %s 09:00</code>" % d["sid"])
        return "\n".join(lines)
    if d["place"]:
        lines.append("المكان: %s" % d["place"])
    lines.append("")
    lines.append("😴 نام قبلها بـ٨ ساعات على الأقل.")
    lines.append("☀️ اصحى <b>%s</b>." % d["wake"])
    lines.append("🚗 اخرج <b>%s</b>." % d["leave"])
    lines.append("🏫 اوصل <b>%s</b>." % d["arrive"])
    lines.append("📝 الامتحان <b>%s</b>." % d["time"])
    lines.append("")
    lines.append("الشنطة: <code>/kitcheck</code>")
    return "\n".join(lines)


# ------------------------------------------------------------------ سجل كل مادة
def subject_log(st=None):
    """لكل مادة: نتيجتك الحقيقية، آخر درجة، وإحساسك، وامتحانها الجاي."""
    st = load() if st is None else st
    exams = {}
    for r in exam_rows(st):
        k = str(r.get("k") or r.get("sid") or "")
        if k:
            exams[k] = r
    feels = st.get("exam_feel") or {}
    out = []
    for sec in (SECTIONS or []):
        sid = str(sec.get("k") or "")
        if not sid:
            continue
        res = [x for x in ((st.get("exam_results") or {}).get(sid) or [])
               if isinstance(x, dict)]
        pcts = []
        for x in res:
            try:
                m = float(x.get("m") or 0)
                sc = float(x.get("s") or 0)
            except (TypeError, ValueError):
                continue
            if m > 0:
                pcts.append(100.0 * sc / m)
        g = grade_stats(sid, st)
        e = exams.get(sid)
        feel = feels.get(sid) if isinstance(feels.get(sid), dict) else {}
        if not (pcts or g.get("pct") is not None or feel):
            continue
        out.append({"sid": sid, "name": sec.get("n") or sid,
                    "n": len(pcts),
                    "avg": (sum(pcts) / len(pcts)) if pcts else None,
                    "daily": g.get("pct"),
                    "feel": str(feel.get("f") or ""),
                    "days": (int(e.get("days")) if e and e.get("days") is not None else None)})
    out.sort(key=lambda r: (r["days"] if r["days"] is not None else 999,
                            -(r["avg"] or 0)))
    return out


def subject_log_text(st=None):
    st = load() if st is None else st
    rows = subject_log(st)
    ar = {"easy": "سهل", "ok": "متوسط", "hard": "صعب"}
    lines = ["\U0001F4D2 <b>سجل كل مادة</b>", ""]
    if not rows:
        lines.append("مفيش نتايج ولا درجات مسجلة لسه.")
        lines.append("")
        lines.append("سجّل: <code>/examresult fiqh 17/20</code>")
        return "\n".join(lines)
    for r in rows:
        bits = []
        if r["avg"] is not None:
            bits.append("امتحاناتك %d%%" % int(round(r["avg"])))
        if r["daily"] is not None:
            bits.append("درجاتك اليومية %d%%" % int(round(r["daily"])))
        if r["feel"]:
            bits.append("حسّيته %s" % ar.get(r["feel"], r["feel"]))
        if r["days"] is not None and r["days"] >= 0:
            bits.append("امتحانه بعد %d يوم" % r["days"])
        lines.append("• <b>%s</b>: %s" % (_esc(r["name"]), " · ".join(bits) or "بيانات قليلة"))
    lines.append("")
    lines.append("توقع الامتحان الجاي: <code>/exampredict</code>")
    return "\n".join(lines)


# ------------------------------------------------------------------ ثقتك مقابل درجاتك
CONF_AR = {1: "واطية جدًا", 2: "واطية", 3: "متوسطة", 4: "حلوة", 5: "عالية"}


def conf_gap_rows(st=None):
    """مواد ثقتك فيها مش على قد درجاتك — أو درجاتك مش على قد ثقتك."""
    st = load() if st is None else st
    conf = st.get("conf") or {}
    out = []
    for sec in SECTIONS:
        sid = str(sec.get("k") or "")
        if not sid:
            continue
        try:
            c = int(conf.get(sid) or 0)
        except (TypeError, ValueError):
            c = 0
        if not 1 <= c <= 5:
            continue
        g = grade_stats(sid, st)
        if g.get("pct") is None or g.get("n", 0) < 1:
            continue
        pct = float(g["pct"])
        if c <= 2 and pct >= 75:
            kind = "under"
        elif c >= 4 and pct < 60:
            kind = "over"
        else:
            continue
        out.append({"sid": sid, "name": sec.get("n") or sec.get("t") or sid,
                    "conf": c, "pct": pct, "n": g["n"], "kind": kind})
    out.sort(key=lambda r: abs(r["pct"] - 60), reverse=True)
    return out


def conf_gap_text(st=None):
    """فين إحساسك بالظلم أو بالاطمئنان الزيادة."""
    st = load() if st is None else st
    rows = conf_gap_rows(st)
    lines = ["\U0001F9ED <b>ثقتك مقابل درجاتك</b>", ""]
    if not rows:
        lines.append("ثقتك ماشية مع درجاتك — مفيش فرق يستاهل تنبيه.")
        lines.append("")
        lines.append("قيّم ثقتك: <code>/confidence fiqh 3</code>")
        return "\n".join(lines)
    under = [r for r in rows if r["kind"] == "under"]
    over = [r for r in rows if r["kind"] == "over"]
    if under:
        lines.append("<b>ثقتك واطية ودرجاتك أحسن</b> — اطمن شوية:")
        for r in under[:4]:
            lines.append("• <b>%s</b> — ثقة %d/5 (%s) · درجاتك %d%% من %d درجة"
                         % (_esc(r["name"]), r["conf"], CONF_AR.get(r["conf"], ""),
                            int(round(r["pct"])), r["n"]))
    if over:
        if under:
            lines.append("")
        lines.append("<b>ثقتك عالية ودرجاتك أقل</b> — خد بالك:")
        for r in over[:4]:
            lines.append("• <b>%s</b> — ثقة %d/5 (%s) · درجاتك %d%% من %d درجة"
                         % (_esc(r["name"]), r["conf"], CONF_AR.get(r["conf"], ""),
                            int(round(r["pct"])), r["n"]))
        lines.append("")
        lines.append("المواد دي محتاجة مراجعة أعمق: <code>/missplan %s</code>"
                     % over[0]["sid"])
    lines.append("")
    lines.append("سجل النتايج: <code>/examresult fiqh 17/20</code>")
    return "\n".join(lines)


# ------------------------------------------------------------------ سجل المواد كملف
def subject_log_csv(st=None) -> bytes:
    """سجل كل مادة (نتايج + درجات + إحساس + أيام للامتحان) في ملف CSV."""
    st = load() if st is None else st
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(["subject", "code", "exam_avg", "exam_count", "daily_avg",
                "daily_count", "feel", "exam_in_days", "target"])
    ar = {"easy": "سهل", "ok": "متوسط", "hard": "صعب"}
    for r in subject_log(st):
        w.writerow([r["name"], r["sid"],
                    "" if r["avg"] is None else int(round(r["avg"])), r["n"],
                    "" if r["daily"] is None else int(round(r["daily"])),
                    int((grade_stats(r["sid"], st) or {}).get("n") or 0),
                    ar.get(r["feel"] or "", r["feel"] or ""),
                    "" if r["days"] is None else r["days"],
                    (st.get("targets") or {}).get(r["sid"]) or ""])
    return buf.getvalue().encode("utf-8-sig")


# ------------------------------------------------------------------ إيقاع الدرجات
def grade_flow(st=None, weeks=4):
    """كام درجة دخلت كل أسبوع (الأحدث الأول) + متوسط الأسبوع."""
    st = load() if st is None else st
    t = now_local().date()
    out = []
    for w in range(int(weeks)):
        end = t - dt.timedelta(days=7 * w)
        start = end - dt.timedelta(days=6)
        n = 0
        pcts = []
        for rows in (st.get("grades") or {}).values():
            for r in (rows or []):
                if not isinstance(r, dict):
                    continue
                d = str(r.get("d") or "")[:10]
                if not d or d < start.isoformat() or d > end.isoformat():
                    continue
                try:
                    m = float(r.get("m") or 0)
                    sc = float(r.get("s") or 0)
                except (TypeError, ValueError):
                    continue
                if m <= 0:
                    continue
                n += 1
                pcts.append(100.0 * sc / m)
        out.append({"start": start.isoformat(), "end": end.isoformat(), "n": n,
                    "avg": (sum(pcts) / len(pcts)) if pcts else None})
    return out


def grade_flow_text(st=None, weeks=4):
    """إيقاعك في تسجيل الدرجات — آخر ٤ أسابيع."""
    st = load() if st is None else st
    rows = grade_flow(st, weeks)
    lines = ["\U0001F4CA <b>إيقاع درجاتك</b>", ""]
    total = sum(r["n"] for r in rows)
    if not total:
        lines.append("مفيش درجات اتسجلت في آخر %d أسبوع." % int(weeks))
        lines.append("")
        lines.append("سجّل: <code>/grade fiqh 18/20</code>")
        return "\n".join(lines)
    for r in rows:
        head = "• %s → %s" % (r["start"][5:], r["end"][5:])
        if r["n"]:
            lines.append("%s — <b>%d</b> درجة%s"
                         % (head, r["n"],
                            (" · متوسط %d%%" % int(round(r["avg"])))
                            if r["avg"] is not None else ""))
        else:
            lines.append("%s — مفيش درجات" % head)
    lines.append("")
    this_n = rows[0]["n"] if rows else 0
    if this_n == 0:
        lines.append("⚠️ الأسبوع ده لسه من غير أي درجة مسجلة — "
                     "سجّل اللي عندك: <code>/grade fiqh 18/20</code>")
    elif rows[0]["avg"] is not None and rows[1]["avg"] is not None:
        diff = rows[0]["avg"] - rows[1]["avg"]
        if diff >= 5:
            lines.append("🔼 متوسطك أحسن من الأسبوع اللي فات بـ %d نقطة." % int(round(diff)))
        elif diff <= -5:
            lines.append("🔽 متوسطك نزل %d نقطة عن الأسبوع اللي فات — "
                         "شوف <code>/gradetrend</code>." % int(round(-diff)))
        else:
            lines.append("➡️ متوسطك ثابت عن الأسبوع اللي فات.")
    lines.append("")
    lines.append("اتجاه كل مادة: <code>/gradetrend</code> · كل الدرجات: "
                 "<code>/grades</code>")
    return "\n".join(lines)


# ------------------------------------------------------------------ الحركة ناحية الهدف
def target_move_rows(st=None):
    """لكل مادة بهدف: آخر ٣ درجات مقابل الهدف، وهل بتقرب ولا بتبعد."""
    st = load() if st is None else st
    targets = st.get("targets") or {}
    out = []
    for sid, target in targets.items():
        try:
            target = float(target)
        except (TypeError, ValueError):
            continue
        if not target:
            continue
        rows = [r for r in ((st.get("grades") or {}).get(sid) or [])
                if isinstance(r, dict)]
        pcts = []
        for r in rows:
            try:
                m = float(r.get("m") or 0)
                sc = float(r.get("s") or 0)
            except (TypeError, ValueError):
                continue
            if m > 0:
                pcts.append(100.0 * sc / m)
        if not pcts:
            continue
        last3 = pcts[-3:]
        cur = sum(last3) / len(last3)
        prev3 = pcts[-6:-3]
        move = (cur - (sum(prev3) / len(prev3))) if prev3 else None
        sec = section(sid) or {}
        out.append({"sid": sid, "name": sec.get("n") or sec.get("t") or sid,
                    "target": target, "cur": cur, "gap": cur - target,
                    "move": move, "n": len(pcts)})
    out.sort(key=lambda r: r["gap"])
    return out


def target_move_text(st=None):
    """هل بتقرب من هدفك ولا بتبعد؟ بالأرقام."""
    st = load() if st is None else st
    rows = target_move_rows(st)
    lines = ["\U0001F9ED <b>حركتك ناحية أهدافك</b>", ""]
    if not rows:
        lines.append("مفيش أهداف ولا درجات كفاية.")
        lines.append("")
        lines.append("حدد هدف: <code>/target fiqh 90</code>")
        return "\n".join(lines)
    for r in rows:
        arrow = "➡️"
        if r["move"] is not None:
            if r["move"] >= 5:
                arrow = "🔼"
            elif r["move"] <= -5:
                arrow = "🔽"
        gap = r["gap"]
        if gap >= 0:
            state = "فوق هدفك بـ %d" % int(round(gap))
        else:
            state = "ناقص %d عن هدفك" % int(round(-gap))
        extra = ""
        if r["move"] is not None:
            extra = " · بيتحرك %+d" % int(round(r["move"]))
        lines.append("%s <b>%s</b> — %d%% (%s)%s"
                     % (arrow, _esc(r["name"]), int(round(r["cur"])), state, extra))
    lines.append("")
    low = [r for r in rows if r["gap"] < 0]
    if low:
        lines.append("أقرب مادة للهدف: <b>%s</b> — ناقصها %d نقطة."
                     % (_esc(low[0]["name"]), int(round(-low[0]["gap"]))))
        lines.append("احسب كمان محتاج إيه: <code>/target %s</code>" % low[0]["sid"])
    else:
        lines.append("كله فوق هدفه — حافظ على المستوى: <code>/targetalert</code>")
    return "\n".join(lines)


# ------------------------------------------------------------------ التركيز مقابل الدرجات
def focus_grade_rows(st=None, weeks=4):
    """لكل أسبوع: دقايق التركيز ومتوسط الدرجات اللي دخلت فيه."""
    st = load() if st is None else st
    t = now_local().date()
    out = []
    for w in range(int(weeks)):
        end = t - dt.timedelta(days=7 * w)
        start = end - dt.timedelta(days=6)
        mins = 0
        for r in (st.get("sessions_log") or []):
            if not isinstance(r, dict):
                continue
            d = str(r.get("ts") or "")[:10]
            if not d or d < start.isoformat() or d > end.isoformat():
                continue
            try:
                mins += int(r.get("min") or 0)
            except (TypeError, ValueError):
                continue
        pcts = []
        for rows in (st.get("grades") or {}).values():
            for g in (rows or []):
                if not isinstance(g, dict):
                    continue
                d = str(g.get("d") or "")[:10]
                if not d or d < start.isoformat() or d > end.isoformat():
                    continue
                try:
                    m = float(g.get("m") or 0)
                    sc = float(g.get("s") or 0)
                except (TypeError, ValueError):
                    continue
                if m > 0:
                    pcts.append(100.0 * sc / m)
        out.append({"start": start.isoformat(), "end": end.isoformat(), "min": mins,
                    "avg": (sum(pcts) / len(pcts)) if pcts else None, "n": len(pcts)})
    return out


def focus_grade_text(st=None, weeks=4):
    """هل أسابيع التركيز العالي بتيجي بدرجات أعلى؟"""
    st = load() if st is None else st
    rows = focus_grade_rows(st, weeks)
    lines = ["\u23F1 <b>تركيزك مقابل درجاتك</b>", ""]
    pairs = [r for r in rows if r["avg"] is not None and r["min"] > 0]
    if not pairs:
        lines.append("محتاج أسبوع فيه جلسات تركيز ودرجات مسجلة عشان أقارن.")
        lines.append("")
        lines.append("ابدأ جلسة: <code>/focus 25</code> · وسجّل درجة: "
                     "<code>/grade fiqh 18/20</code>")
        return "\n".join(lines)
    for r in rows:
        bits = "%d دقيقة" % r["min"]
        if r["avg"] is not None:
            bits += " · متوسط %d%% (%d درجة)" % (int(round(r["avg"])), r["n"])
        else:
            bits += " · مفيش درجات"
        lines.append("• %s → %s — %s" % (r["start"][5:], r["end"][5:], bits))
    lines.append("")
    pairs.sort(key=lambda r: r["min"], reverse=True)
    hi = pairs[:max(1, len(pairs) // 2)]
    lo = pairs[max(1, len(pairs) // 2):]
    hi_avg = sum(r["avg"] for r in hi) / len(hi)
    if lo:
        lo_avg = sum(r["avg"] for r in lo) / len(lo)
        diff = hi_avg - lo_avg
        if diff >= 5:
            lines.append("📈 أسابيع التركيز العالي درجاتها أعلى بـ <b>%d نقطة</b> "
                         "— التركيز بيستاهل." % int(round(diff)))
        elif diff <= -5:
            lines.append("أسابيع التركيز العالي درجاتها أقل بـ <b>%d نقطة</b> — "
                         "يمكن بتذاكر أكتر لما تحس إنك متأخر."
                         % int(round(-diff)))
        else:
            lines.append("الفرق بسيط (%+d نقطة) — جرب جلسات أطول: "
                         "<code>/focus 40</code>" % int(round(diff)))
    lines.append("")
    lines.append("تركيزك أسبوع بأسبوع: <code>/focustrend</code> · الدرجات: "
                 "<code>/gradeflow</code>")
    return "\n".join(lines)


# ------------------------------------------------------------------ توزيع الدرجات
def grade_split_rows(st=None, days=30):
    """عدد الدرجات لكل مادة في آخر كام يوم — مين بتسجل فيه ومين مهمل."""
    st = load() if st is None else st
    t = now_local().date()
    since = (t - dt.timedelta(days=int(days) - 1)).isoformat()
    out = []
    for sec in SECTIONS:
        sid = str(sec.get("k") or "")
        if not sid:
            continue
        n = 0
        pcts = []
        for g in ((st.get("grades") or {}).get(sid) or []):
            if not isinstance(g, dict):
                continue
            d = str(g.get("d") or "")[:10]
            if not d or d < since:
                continue
            try:
                m = float(g.get("m") or 0)
                sc = float(g.get("s") or 0)
            except (TypeError, ValueError):
                continue
            if m <= 0:
                continue
            n += 1
            pcts.append(100.0 * sc / m)
        out.append({"sid": sid, "name": sec.get("n") or sec.get("t") or sid, "n": n,
                    "avg": (sum(pcts) / len(pcts)) if pcts else None})
    out.sort(key=lambda r: (-r["n"], r["name"]))
    return out


def grade_split_text(st=None, days=30):
    """فين بتسجل درجات وفين لأ — آخر ٣٠ يوم."""
    st = load() if st is None else st
    rows = grade_split_rows(st, days)
    total = sum(r["n"] for r in rows)
    lines = ["\U0001F4CA <b>توزيع درجاتك</b> — آخر %d يوم" % int(days), ""]
    if not total:
        lines.append("مفيش درجات مسجلة في الفترة دي.")
        lines.append("")
        lines.append("سجّل: <code>/grade fiqh 18/20</code>")
        return "\n".join(lines)
    have = [r for r in rows if r["n"]]
    for r in have[:8]:
        share = int(round(100.0 * r["n"] / total))
        lines.append("• <b>%s</b> — %d درجة (%d%% من اللي سجلته)%s"
                     % (_esc(r["name"]), r["n"], share,
                        (" · متوسط %d%%" % int(round(r["avg"])))
                        if r["avg"] is not None else ""))
    empty = [r for r in rows if not r["n"]]
    if empty:
        lines.append("")
        lines.append("مفيش ولا درجة في: %s"
                     % "، ".join(_esc(r["name"]) for r in empty[:6]))
        lines.append("لو عندك درجات فيها سجّلها — الصورة ناقصة من غيرها.")
    lines.append("")
    lines.append("الإيقاع الأسبوعي: <code>/gradeflow</code> · الاتجاه: "
                 "<code>/gradetrend</code>")
    return "\n".join(lines)


# ------------------------------------------------------------------ تعديل الشنطة
def kit_del(index, st=None):
    """امسح حاجة من الشنطة برقمها (زي ما ظاهرة في /kitcheck)."""
    st = load() if st is None else st
    items = kit_items(st)
    try:
        i = int(str(index).strip())
    except (TypeError, ValueError):
        return False, "اكتب رقم الحاجة زي ما هو في <code>/kitcheck</code>: <code>/kitdel 3</code>"
    if not 1 <= i <= len(items):
        return False, "مفيش حاجة برقم %d — الشنطة فيها %d حاجة." % (i, len(items))
    gone = items.pop(i - 1)
    kit_save(items, st)
    return True, "🗑 اتمسحت: <b>%s</b>\nفاضل <b>%d</b> حاجة." % (
        _esc(str(gone.get("t") or "")), len(items))


# ------------------------------------------------------------------ أخطاء بدون ملاحظات
def notes_gap_rows(st=None):
    """لكل مادة: أخطاء مفتوحة في بنك الغلطات مقابل عدد الملاحظات."""
    st = load() if st is None else st
    bank = {}
    for r in (st.get("mistake_bank") or []):
        if not isinstance(r, dict) or str(r.get("fixed") or "").strip():
            continue
        sid = str(r.get("sid") or "")
        if sid:
            bank[sid] = bank.get(sid, 0) + 1
    notes = {}
    for key in (st.get("notes") or {}):
        sid = str(key).split("::")[0]
        if sid:
            notes[sid] = notes.get(sid, 0) + 1
    out = []
    for sec in SECTIONS:
        sid = str(sec.get("k") or "")
        if not sid:
            continue
        m, n = bank.get(sid, 0), notes.get(sid, 0)
        if not m and not n:
            continue
        out.append({"sid": sid, "name": sec.get("n") or sec.get("t") or sid,
                    "mis": m, "notes": n})
    out.sort(key=lambda r: (r["notes"] - r["mis"], -r["mis"]))
    return out


def notes_gap_text(st=None):
    """المواد اللي بتغلط فيها ومكتوبش عليها ملاحظات."""
    st = load() if st is None else st
    rows = notes_gap_rows(st)
    lines = ["\U0001F4DD <b>أخطاء من غير ملاحظات</b>", ""]
    if not rows:
        lines.append("مفيش أخطاء ولا ملاحظات مسجلة لسه.")
        lines.append("")
        lines.append("سجّل غلطة: <code>/mb</code>")
        return "\n".join(lines)
    gaps = [r for r in rows if r["mis"] and not r["notes"]]
    thin = [r for r in rows if r["mis"] >= 3 and r["notes"] and r["mis"] > r["notes"]]
    if not gaps and not thin:
        lines.append("كل مادة فيها أخطاء عندك عليها ملاحظة — شغل نضيف.")
        lines.append("")
        lines.append("ملاحظاتك: <code>/notes</code>")
        return "\n".join(lines)
    if gaps:
        lines.append("<b>مواد فيها أخطاء ومفيش عليها ملاحظة:</b>")
        for r in gaps[:6]:
            lines.append("• <b>%s</b> — <b>%d</b> غلطة · "
                         "اكتب: <code>/note %s نص الملاحظة</code>"
                         % (_esc(r["name"]), r["mis"], r["sid"]))
    if thin:
        if gaps:
            lines.append("")
        lines.append("<b>مواد ملاحظاتها أقل من أخطائها:</b>")
        for r in thin[:5]:
            lines.append("• <b>%s</b> — %d غلطة · %d ملاحظة"
                         % (_esc(r["name"]), r["mis"], r["notes"]))
    lines.append("")
    lines.append("بنك الغلطات: <code>/mb</code> · ملاحظاتك: <code>/notes</code>")
    return "\n".join(lines)


# ------------------------------------------------------------------ ملفات مش في المنهج
def plan_orphan_rows(st=None):
    """لكل مادة: ملفات في خطتك مش موجودة في المنهج، وملفات في المنهج مش في خطتك."""
    st = load() if st is None else st
    assigned = {}
    for key in (st.get("plan_assigned") or {}):
        sid, _, title = str(key).partition("::")
        if sid and title:
            assigned.setdefault(sid, set()).add(title)
    out = []
    for sec in SECTIONS:
        sid = str(sec.get("k") or "")
        if not sid:
            continue
        titles = set()
        for it in (section_full(sid) or {}).get("items") or []:
            t = str(it.get("t") or "").strip()
            if t:
                titles.add(t)
        mine = assigned.get(sid) or set()
        if not mine and not titles:
            continue
        ghosts = sorted(mine - titles)
        missing = sorted(titles - mine)
        if not ghosts and not missing:
            continue
        out.append({"sid": sid, "name": sec.get("n") or sec.get("t") or sid,
                    "ghosts": ghosts, "missing": missing, "total": len(titles)})
    return out


def plan_orphan_text(st=None):
    """خطتك فيها ملفات مش في المنهج؟ وملفات في المنهج مش في خطتك؟"""
    st = load() if st is None else st
    rows = plan_orphan_rows(st)
    lines = ["\U0001F5C2 <b>خطتك مقابل منهجك</b>", ""]
    if not rows:
        lines.append("خطتك ماشية مع منهجك — مفيش ملفات غريبة ولا ناقصة.")
        lines.append("")
        lines.append("خطتك: <code>/plan</code>")
        return "\n".join(lines)
    ghosts = [r for r in rows if r["ghosts"]]
    missing = [r for r in rows if r["missing"]]
    if ghosts:
        lines.append("<b>ملفات في خطتك مش في المنهج:</b>")
        for r in ghosts[:5]:
            for t in r["ghosts"][:3]:
                lines.append("• <b>%s</b> — %s" % (_esc(r["name"]), _esc(t[:40])))
        lines.append("<i>غالباً الاسم اتغيّر في المنهج — شيلها من الخطة: "
                     "<code>/planclear</code></i>")
    if missing:
        if ghosts:
            lines.append("")
        lines.append("<b>ملفات في المنهج مش داخلة خطتك:</b>")
        for r in missing[:5]:
            lines.append("• <b>%s</b> — %d ملف (من %d)"
                         % (_esc(r["name"]), len(r["missing"]), r["total"]))
        lines.append("<i>وزّعها: <code>/planauto</code> أو <code>/planfill</code></i>")
    lines.append("")
    lines.append("خطتك: <code>/plan</code> · المنهج: <code>/topics</code>")
    return "\n".join(lines)


# ------------------------------------------------------------------ الشنطة قبل كل امتحان
def exam_kit_gap_rows(st=None):
    """لكل امتحان جاي: إيه الناقص في الشنطة وكام يوم باقي."""
    st = load() if st is None else st
    items = kit_items(st)
    left = [it for it in items if not it["done"]]
    out = []
    for r in exam_rows(st):
        days = int(r.get("days") or 0)
        if days < 0 or days > 30:
            continue
        out.append({"sid": r["k"], "name": r["n"], "days": days,
                    "date": r["date"], "left": [it["t"] for it in left],
                    "done": len(items) - len(left), "total": len(items)})
    return out


def exam_kit_gap_text(st=None):
    """الشنطة قبل أقرب امتحاناتك — إيه اللي لسه مش متجهز."""
    st = load() if st is None else st
    rows = exam_kit_gap_rows(st)
    lines = ["\U0001F392 <b>شنطتك قبل الامتحانات</b>", ""]
    if not rows:
        lines.append("مفيش امتحانات في الشهر الجاي.")
        lines.append("")
        lines.append("سجّل: <code>/exam fiqh 2027-01-10</code>")
        return "\n".join(lines)
    for r in rows[:4]:
        when = ("النهاردة" if r["days"] == 0 else
                ("بكرة" if r["days"] == 1 else "بعد %d يوم" % r["days"]))
        lines.append("<b>%s</b> — %s" % (_esc(r["name"]), when))
        if not r["left"]:
            lines.append("  ✅ الشنطة كاملة (%d/%d)" % (r["done"], r["total"]))
            continue
        lines.append("  ناقص <b>%d</b> من %d:" % (len(r["left"]), r["total"]))
        for t in r["left"][:5]:
            lines.append("   ⬜ " + _esc(t))
        if len(r["left"]) > 5:
            lines.append("   … و%d كمان" % (len(r["left"]) - 5))
        if r["days"] <= 1:
            lines.append("  ⚠️ جهّزها دلوقتي — <code>/kitcheck</code>")
    lines.append("")
    lines.append("الشنطة كلها: <code>/kitcheck</code> · ضيف حاجة: "
                 "<code>/kitadd قلم</code>")
    return "\n".join(lines)


# ------------------------------------------------------------------ سلسلة تسجيل الدرجات
def grade_streak_rows(st=None, weeks=12):
    """أسابيع ورا بعض فيها درجة مسجلة (الأحدث الأول)."""
    st = load() if st is None else st
    t = now_local().date()
    out = []
    for w in range(int(weeks)):
        end = t - dt.timedelta(days=7 * w)
        start = end - dt.timedelta(days=6)
        n = 0
        for rows in (st.get("grades") or {}).values():
            for r in (rows or []):
                if not isinstance(r, dict):
                    continue
                d = str(r.get("d") or "")[:10]
                if d and start.isoformat() <= d <= end.isoformat():
                    n += 1
        out.append({"start": start.isoformat(), "end": end.isoformat(), "n": n})
    return out


def grade_streak_text(st=None, weeks=12):
    """سلسلة الأسابيع اللي بتسجل فيها درجات — وإمتى وقفت."""
    st = load() if st is None else st
    rows = grade_streak_rows(st, weeks)
    lines = ["\U0001F525 <b>سلسلة تسجيل درجاتك</b>", ""]
    if not any(r["n"] for r in rows):
        lines.append("مفيش درجات مسجلة في آخر %d أسبوع." % int(weeks))
        lines.append("")
        lines.append("سجّل: <code>/grade fiqh 18/20</code>")
        return "\n".join(lines)
    cur = 0
    for r in rows:
        if r["n"]:
            cur += 1
        else:
            break
    best = 0
    run = 0
    for r in rows:
        if r["n"]:
            run += 1
            best = max(best, run)
        else:
            run = 0
    lines.append("سلسلتك الحالية: <b>%d</b> أسبوع · أطول سلسلة: <b>%d</b> أسبوع."
                 % (cur, best))
    total = sum(r["n"] for r in rows)
    active = len([r for r in rows if r["n"]])
    lines.append("سجلت <b>%d</b> درجة في %d أسبوع من %d." % (total, active, int(weeks)))
    lines.append("")
    if cur >= 4:
        lines.append("👏 ٤ أسابيع أو أكتر ورا بعض — ده اللي بيبني صورة حقيقية عن مستواك.")
    elif cur:
        lines.append("كمّل: أسبوع كمان وتقفل شهر كامل من المتابعة.")
    else:
        lines.append("⚠️ الأسبوع ده لسه من غير درجة — سجّل اللي عندك قبل ما يضيع.")
    gaps = [r for r in rows if not r["n"]]
    if gaps:
        lines.append("")
        lines.append("أطول فترة وقفت فيها: من %s لـ %s."
                     % (gaps[-1]["start"][5:], gaps[0]["end"][5:]))
    lines.append("")
    lines.append("الإيقاع: <code>/gradeflow</code> · الاتجاه: <code>/gradetrend</code>")
    return "\n".join(lines)


# ------------------------------------------------------------------ إحساسك مقابل الواقع
def feel_avg_rows(st=None):
    """متوسط نتيجتك حسب إحساسك قبل/بعد الامتحان."""
    st = load() if st is None else st
    feels = st.get("exam_feel") or {}
    results = st.get("exam_results") or {}
    buckets = {}
    for sid, f in feels.items():
        kind = str((f or {}).get("f") or "").strip()
        if kind not in ("easy", "ok", "hard"):
            continue
        res = [x for x in (results.get(sid) or []) if isinstance(x, dict)]
        pcts = []
        for x in res:
            try:
                m = float(x.get("m") or 0)
                sc = float(x.get("s") or 0)
            except (TypeError, ValueError):
                continue
            if m > 0:
                pcts.append(100.0 * sc / m)
        if not pcts:
            continue
        b = buckets.setdefault(kind, {"n": 0, "sum": 0.0})
        b["n"] += 1
        b["sum"] += sum(pcts) / len(pcts)
    out = []
    for kind in ("easy", "ok", "hard"):
        b = buckets.get(kind)
        if b and b["n"]:
            out.append({"kind": kind, "n": b["n"], "avg": b["sum"] / b["n"]})
    return out


def feel_avg_text(st=None):
    """لما بتحس إن الامتحان سهل، بتجيب كام فعلاً؟"""
    st = load() if st is None else st
    rows = feel_avg_rows(st)
    ar = {"easy": "سهل", "ok": "متوسط", "hard": "صعب"}
    lines = ["\U0001F9E0 <b>إحساسك مقابل أرقامك</b>", ""]
    if not rows:
        lines.append("محتاج تسجل إحساسك بنتيجة: <code>/examfeel fiqh صعب</code>")
        lines.append("وبعدها نتيجتك: <code>/examresult fiqh 17/20</code>")
        return "\n".join(lines)
    for r in rows:
        lines.append("• حسّيته <b>%s</b>: متوسطك <b>%d%%</b> (%d مادة)"
                     % (ar.get(r["kind"], r["kind"]), int(round(r["avg"])), r["n"]))
    lines.append("")
    by = {r["kind"]: r["avg"] for r in rows}
    if "easy" in by and "hard" in by:
        diff = by["easy"] - by["hard"]
        if diff >= 8:
            lines.append("إحساسك مظبوط: الامتحانات اللي حسّيتها سهلة "
                         "نتايجها أعلى بـ <b>%d نقطة</b>." % int(round(diff)))
        elif diff <= -8:
            lines.append("خد بالك: الامتحانات اللي حسّيتها سهلة نتايجها "
                         "<b>أقل</b> بـ %d نقطة — يمكن بتستعجل فيها."
                         % int(round(-diff)))
        else:
            lines.append("إحساسك مش بيفرق في النتيجة (%+d نقطة) — "
                         "يعني المشكلة في التحضير مش في يوم الامتحان."
                         % int(round(diff)))
    elif "hard" in by and by["hard"] >= 70:
        lines.append("الامتحانات اللي حسّيتها صعبة جبت فيها %d%% — "
                     "إحساسك أصعب من الحقيقة." % int(round(by["hard"])))
    lines.append("")
    lines.append("كل الإحساسات: <code>/examfeel</code> · ثقتك: <code>/confgap</code>")
    return "\n".join(lines)


# ------------------------------------------------------------------ إيقاع الجلسات
def session_gap_rows(st=None, days=14):
    """لكل يوم: عدد الجلسات وأطول فجوة بينهم بالساعات."""
    st = load() if st is None else st
    t = now_local().date()
    since = (t - dt.timedelta(days=int(days) - 1)).isoformat()
    by_day = {}
    for r in (st.get("sessions_log") or []):
        if not isinstance(r, dict):
            continue
        ts = str(r.get("ts") or "")
        day = ts[:10]
        if not day or day < since:
            continue
        by_day.setdefault(day, []).append(ts)
    out = []
    for day in sorted(by_day, reverse=True):
        stamps = []
        for ts in by_day[day]:
            try:
                stamps.append(dt.datetime.fromisoformat(ts))
            except (TypeError, ValueError):
                continue
        stamps.sort()
        gaps = []
        for a, b in zip(stamps, stamps[1:]):
            gaps.append((b - a).total_seconds() / 3600.0)
        out.append({"day": day, "n": len(stamps),
                    "max_gap": (max(gaps) if gaps else None)})
    return out


def session_gap_text(st=None, days=14):
    """جلساتك متجمعة ورا بعض ولا موزعة على اليوم؟"""
    st = load() if st is None else st
    rows = session_gap_rows(st, days)
    lines = ["\u23F1 <b>إيقاع جلساتك</b> — آخر %d يوم" % int(days), ""]
    if not rows:
        lines.append("مفيش جلسات مسجلة في الفترة دي.")
        lines.append("")
        lines.append("ابدأ: <code>/focus 25</code>")
        return "\n".join(lines)
    multi = [r for r in rows if r["n"] >= 2 and r["max_gap"] is not None]
    for r in rows[:7]:
        if r["max_gap"] is None:
            lines.append("• %s — جلسة واحدة" % r["day"][5:])
        else:
            lines.append("• %s — %d جلسات · أطول فجوة %d ساعة"
                         % (r["day"][5:], r["n"], int(round(r["max_gap"]))))
    lines.append("")
    if multi:
        avg_gap = sum(r["max_gap"] for r in multi) / len(multi)
        if avg_gap >= 6:
            lines.append("⚠️ أطول فجوة بين جلساتك %d ساعة في المتوسط — "
                         "يعني بتذاكر في وقت واحد طويل. جرّب جلسة تانية بالليل: "
                         "<code>/focus 20</code>" % int(round(avg_gap)))
        elif avg_gap <= 2:
            lines.append("👏 جلساتك قريبة من بعض (%d ساعة بينهم) — "
                         "ده بيحافظ على التركيز." % int(round(avg_gap)))
        else:
            lines.append("إيقاعك معقول: %d ساعة بين الجلسات في المتوسط."
                         % int(round(avg_gap)))
    else:
        lines.append("معظم أيامك جلسة واحدة — جرب تقسمها لجلسة الصبح وجلسة بالليل.")
    lines.append("")
    lines.append("تركيزك أسبوع بأسبوع: <code>/focustrend</code> · جلساتك: "
                 "<code>/sessions</code>")
    return "\n".join(lines)


# ------------------------------------------------------------------ نسبة إصلاح الغلطات
def mb_rate(st=None):
    """نسبة الغلطات اللي أصلحتها من إجمالي اللي سجلتها."""
    st = load() if st is None else st
    bank = [r for r in (st.get("mistake_bank") or []) if isinstance(r, dict)]
    total = len(bank)
    fixed = len([r for r in bank if str(r.get("fixed") or "").strip()])
    by_sid = {}
    for r in bank:
        sid = str(r.get("sid") or "")
        if not sid:
            continue
        b = by_sid.setdefault(sid, {"n": 0, "f": 0})
        b["n"] += 1
        if str(r.get("fixed") or "").strip():
            b["f"] += 1
    return {"total": total, "fixed": fixed, "open": total - fixed, "by_sid": by_sid}


def mb_rate_text(st=None):
    """نسبة إصلاح غلطاتك — وإيه المواد اللي بتسيب فيها غلطات."""
    st = load() if st is None else st
    d = mb_rate(st)
    lines = ["\U0001F527 <b>نسبة إصلاح غلطاتك</b>", ""]
    if not d["total"]:
        lines.append("مفيش غلطات في بنك الغلطات لسه.")
        lines.append("")
        lines.append("سجّل غلطة: <code>/mb</code>")
        return "\n".join(lines)
    pct = int(round(100.0 * d["fixed"] / d["total"]))
    filled = int(round(10.0 * pct / 100))
    lines.append("صلحت <b>%d</b> من <b>%d</b> غلطة" % (d["fixed"], d["total"]))
    lines.append("█" * filled + "░" * (10 - filled) + " <b>%d%%</b>" % pct)
    lines.append("")
    if d["open"]:
        lines.append("فاضل <b>%d</b> غلطة مفتوحة." % d["open"])
    rows = []
    for sid, b in d["by_sid"].items():
        if b["n"] >= 2:
            rows.append({"sid": sid, "n": b["n"], "f": b["f"],
                         "open": b["n"] - b["f"],
                         "pct": 100.0 * b["f"] / b["n"]})
    rows.sort(key=lambda r: (r["pct"], -r["open"]))
    if rows:
        lines.append("")
        lines.append("<b>أقل مواد بتصلح فيها:</b>")
        for r in rows[:3]:
            name = (section(r["sid"]) or {}).get("n") or r["sid"]
            lines.append("• <b>%s</b> — %d%% (%d مفتوحة من %d)"
                         % (_esc(name), int(round(r["pct"])), r["open"], r["n"]))
    lines.append("")
    if pct >= 70:
        lines.append("👏 نسبة إصلاح عالية — كمّل على نفس النمط.")
    elif pct >= 40:
        lines.append("نص الطريق: ابدأ بأقدم ٣ غلطات: <code>/mbage</code>")
    else:
        lines.append("⚠️ نص غلطاتك لسه مفتوحة — دي اللي بتنزل في الامتحان: "
                     "<code>/mb</code>")
    return "\n".join(lines)


# ------------------------------------------------------------------ أيام تسجيل الدرجات
DAY_NAMES = ["الاثنين", "الثلاثاء", "الأربعاء", "الخميس", "الجمعة", "السبت", "الأحد"]


def grade_day_rows(st=None):
    """عدد الدرجات اللي بتسجلها في كل يوم من أيام الأسبوع."""
    st = load() if st is None else st
    counts = {i: 0 for i in range(7)}
    for rows in (st.get("grades") or {}).values():
        for r in (rows or []):
            if not isinstance(r, dict):
                continue
            d = str(r.get("d") or "")[:10]
            try:
                day = dt.date.fromisoformat(d)
            except (TypeError, ValueError):
                continue
            counts[day.weekday()] += 1
    out = [{"day": i, "name": DAY_NAMES[i], "n": counts[i]} for i in range(7)]
    out.sort(key=lambda r: -r["n"])
    return out


def grade_day_text(st=None):
    """إمتى بتوصلك الدرجات فعلاً — عشان تعرف تسأل امتى."""
    st = load() if st is None else st
    rows = grade_day_rows(st)
    total = sum(r["n"] for r in rows)
    lines = ["📅 <b>درجاتك بتوصل إمتى؟</b>", ""]
    if not total:
        lines.append("مفيش درجات مسجلة لسه.")
        lines.append("")
        lines.append("سجّل: <code>/grade fiqh 18/20</code>")
        return "\n".join(lines)
    for r in rows:
        if not r["n"]:
            continue
        share = int(round(100.0 * r["n"] / total))
        filled = int(round(8.0 * r["n"] / rows[0]["n"])) if rows[0]["n"] else 0
        lines.append("%s — %s <b>%d</b> (%d%%)"
                     % (r["name"], "█" * filled + "░" * (8 - filled), r["n"], share))
    empty = [r["name"] for r in rows if not r["n"]]
    lines.append("")
    top = rows[0]
    lines.append("أكتر يوم بتسجل فيه: <b>%s</b> (%d درجة)." % (top["name"], top["n"]))
    if empty:
        lines.append("أيام مفيش فيها درجات: %s." % "، ".join(empty))
    lines.append("")
    lines.append("كل الدرجات: <code>/grades</code> · إيقاعك: <code>/gradeflow</code>")
    return "\n".join(lines)


# ------------------------------------------------------------------ سرعة إغلاق الأسئلة
def doubt_speed_rows(st=None):
    """الأيام من سؤال للمدرس لحد ما اتقفل."""
    st = load() if st is None else st
    out = []
    for r in (st.get("doubts") or []):
        if not isinstance(r, dict):
            continue
        done = str(r.get("done") or "").strip()
        if not done:
            continue
        try:
            a = dt.date.fromisoformat(str(r.get("d") or "")[:10])
            b = dt.date.fromisoformat(done[:10])
        except (TypeError, ValueError):
            continue
        gap = (b - a).days
        if gap >= 0:
            out.append({"sid": str(r.get("sid") or ""), "gap": gap})
    return out


def doubt_speed_text(st=None):
    """أسئلتك للمدرس بتقعد كام يوم لحد ما تتقفل؟"""
    st = load() if st is None else st
    rows = doubt_speed_rows(st)
    open_n = len([r for r in (st.get("doubts") or [])
                  if isinstance(r, dict) and not str(r.get("done") or "").strip()])
    lines = ["❓ <b>أسئلتك بتتقفل في كام يوم؟</b>", ""]
    if not rows:
        lines.append("مفيش أسئلة مقفولة لسه — مفيش قياس.")
        if open_n:
            lines.append("عندك <b>%d</b> سؤال مفتوح." % open_n)
        lines.append("")
        lines.append("سجّل سؤال: <code>/doubt fiqh إزاي أحسب نصيب الأم؟</code>")
        return "\n".join(lines)
    avg = sum(r["gap"] for r in rows) / len(rows)
    lines.append("متوسط: <b>%d</b> يوم (من %d سؤال اتقفل)."
                 % (int(round(avg)), len(rows)))
    lines.append("أسرع: %d يوم · أبطأ: %d يوم."
                 % (min(r["gap"] for r in rows), max(r["gap"] for r in rows)))
    lines.append("")
    if avg <= 2:
        lines.append("👏 بتسأل وبتقفل بسرعة — ده بيوفر عليك وقت كبير.")
    elif avg <= 7:
        lines.append("معقول — بس السؤال اللي بيقعد أسبوع غالباً بيتنسى: "
                     "<code>/doubts</code>")
    else:
        lines.append("⚠️ السؤال بيقعد معاك %d يوم — اسأل المدرس بكرة: "
                     "<code>/doubts</code>" % int(round(avg)))
    if open_n:
        lines.append("")
        lines.append("مفتوح دلوقتي: <b>%d</b> سؤال · شوفهم: <code>/doubts</code>" % open_n)
    return "\n".join(lines)


# ------------------------------------------------------------------ أسئلتك مادة بمادة
def doubt_by_rows(st=None):
    """لكل مادة: عدد الأسئلة المفتوحة والمقفولة."""
    st = load() if st is None else st
    out = {}
    for r in (st.get("doubts") or []):
        if not isinstance(r, dict):
            continue
        sid = str(r.get("sid") or "")
        if not sid:
            continue
        b = out.setdefault(sid, {"open": 0, "done": 0})
        if str(r.get("done") or "").strip():
            b["done"] += 1
        else:
            b["open"] += 1
    rows = []
    for sid, b in out.items():
        rows.append({"sid": sid, "name": (section(sid) or {}).get("n") or sid,
                     "open": b["open"], "done": b["done"],
                     "total": b["open"] + b["done"]})
    rows.sort(key=lambda r: (-r["open"], -r["total"]))
    return rows


def doubt_by_text(st=None):
    """أسئلتك للمدرس موزعة على المواد — فين بتسأل أكتر وفين سايب."""
    st = load() if st is None else st
    rows = doubt_by_rows(st)
    lines = ["❓ <b>أسئلتك مادة بمادة</b>", ""]
    if not rows:
        lines.append("مفيش أسئلة مسجلة.")
        lines.append("")
        lines.append("سجّل سؤال: <code>/doubt fiqh إزاي أحسب نصيب الأم؟</code>")
        return "\n".join(lines)
    for r in rows[:8]:
        bits = []
        if r["open"]:
            bits.append("<b>%d</b> مفتوح" % r["open"])
        if r["done"]:
            bits.append("%d اتقفل" % r["done"])
        lines.append("• <b>%s</b> — %s" % (_esc(r["name"]), " · ".join(bits)))
    total_open = sum(r["open"] for r in rows)
    lines.append("")
    if total_open:
        top = rows[0]
        lines.append("أكتر مادة عندك فيها أسئلة: <b>%s</b> (%d مفتوح)."
                     % (_esc(top["name"]), top["open"]))
        lines.append("اسألهم بكرة: <code>/doubt %s نص السؤال</code>" % top["sid"])
    else:
        lines.append("كله مقفول ✅ — لو عندك سؤال جديد سجّله قبل ما تنساه.")
    lines.append("")
    lines.append("كل الأسئلة: <code>/doubts</code> · سرعتك: <code>/doubtspeed</code>")
    return "\n".join(lines)


# ------------------------------------------------------------------ بداية مذاكرتك
def session_start_rows(st=None, days=14):
    """أول جلسة في كل يوم — بالساعة."""
    st = load() if st is None else st
    t = now_local().date()
    since = (t - dt.timedelta(days=int(days) - 1)).isoformat()
    first = {}
    for r in (st.get("sessions_log") or []):
        if not isinstance(r, dict):
            continue
        ts = str(r.get("ts") or "")
        day = ts[:10]
        if not day or day < since:
            continue
        try:
            when = dt.datetime.fromisoformat(ts)
        except (TypeError, ValueError):
            continue
        if day not in first or when < first[day]:
            first[day] = when
    out = [{"day": d, "hour": first[d].hour, "minute": first[d].minute}
           for d in sorted(first, reverse=True)]
    return out


def session_start_text(st=None, days=14):
    """بتذاكر أول حاجة إمتى؟ وبتتأخر عن نفسك؟"""
    st = load() if st is None else st
    rows = session_start_rows(st, days)
    lines = ["\U0001F305 <b>بداية مذاكرتك</b> — آخر %d يوم" % int(days), ""]
    if not rows:
        lines.append("مفيش جلسات مسجلة في الفترة دي.")
        lines.append("")
        lines.append("ابدأ: <code>/focus 25</code>")
        return "\n".join(lines)
    for r in rows[:7]:
        lines.append("• %s — أول جلسة %02d:%02d" % (r["day"][5:], r["hour"], r["minute"]))
    avg_min = sum(r["hour"] * 60 + r["minute"] for r in rows) / len(rows)
    avg_h, avg_m = int(avg_min // 60), int(round(avg_min % 60))
    if avg_m == 60:
        avg_h, avg_m = avg_h + 1, 0
    lines.append("")
    lines.append("متوسط بدايتك: <b>%02d:%02d</b>." % (avg_h, avg_m))
    late = [r for r in rows if r["hour"] >= 21]
    if late:
        lines.append("⚠️ %d يوم بدأت بعد ٩ بالليل — البدري أحسن: "
                     "جرّب جلسة قبل المغرب." % len(late))
    elif avg_h < 16:
        lines.append("👏 بدايتك بدري — ده بيخلي الباقي سهل.")
    else:
        lines.append("لو قدّمت أول جلسة ساعة، اليوم كله بيتظبط.")
    lines.append("")
    lines.append("جلساتك: <code>/sessions</code> · إيقاعك: <code>/sessiongap</code>")
    return "\n".join(lines)


# ------------------------------------------------------------------ أيام من غير نوم مسجل
def sleep_gap_rows(st=None, days=14):
    """أيام مفيش فيها ساعات نوم مسجلة، ومعاها متوسط اللي مسجل."""
    st = load() if st is None else st
    t = now_local().date()
    sleep = st.get("sleep") or {}
    rows = []
    for i in range(int(days)):
        day = (t - dt.timedelta(days=i)).isoformat()
        try:
            hours = float(sleep.get(day))
        except (TypeError, ValueError):
            hours = None
        rows.append({"day": day, "hours": hours})
    return rows


def sleep_gap_text(st=None, days=14):
    """نومك مسجل بانتظام ولا فيه أيام ضايعة؟"""
    st = load() if st is None else st
    rows = sleep_gap_rows(st, days)
    have = [r for r in rows if r["hours"] is not None]
    lines = ["\U0001F634 <b>سجل نومك</b> — آخر %d يوم" % int(days), ""]
    if not have:
        lines.append("مفيش أي يوم فيه ساعات نوم مسجلة.")
        lines.append("")
        lines.append("سجّل: <code>/sleep 7.5</code>")
        return "\n".join(lines)
    avg = sum(r["hours"] for r in have) / len(have)
    lines.append("مسجل <b>%d</b> يوم من %d · متوسط <b>%0.1f</b> ساعة."
                 % (len(have), len(rows), avg))
    missing = [r for r in rows if r["hours"] is None]
    if missing:
        lines.append("أيام من غير تسجيل: <b>%d</b> (آخرهم %s)."
                     % (len(missing), missing[0]["day"][5:]))
    lines.append("")
    goal = float(st.get("sleep_goal") or 0)
    if goal and avg < goal - 0.5:
        lines.append("⚠️ متوسطك أقل من هدفك (%0.1f) بـ %0.1f ساعة — "
                     "النوم الناقص بينزل دقتك." % (goal, goal - avg))
    elif goal:
        lines.append("👏 متوسطك عند هدفك أو فوقه (%0.1f من %0.1f)." % (avg, goal))
    else:
        lines.append("حدد هدف نومك: <code>/sleepgoal 7.5</code>")
    short = [r for r in have if r["hours"] < 6]
    if short:
        lines.append("ليالي نوم أقل من ٦ ساعات: <b>%d</b>." % len(short))
    lines.append("")
    lines.append("اتجاه نومك: <code>/sleeptrend</code> · تأثيره على درجاتك: "
                 "<code>/sleepgrades</code>")
    return "\n".join(lines)


# ------------------------------------------------------------------ تركيزك أي يوم
def focus_by_day_rows(st=None, days=28):
    """دقايق التركيز على أيام الأسبوع."""
    st = load() if st is None else st
    t = now_local().date()
    since = (t - dt.timedelta(days=int(days) - 1)).isoformat()
    mins = {i: 0 for i in range(7)}
    for r in (st.get("sessions_log") or []):
        if not isinstance(r, dict):
            continue
        day = str(r.get("ts") or "")[:10]
        if not day or day < since:
            continue
        try:
            wd = dt.date.fromisoformat(day).weekday()
            mins[wd] += int(r.get("min") or 0)
        except (TypeError, ValueError):
            continue
    out = [{"day": i, "name": DAY_NAMES[i], "min": mins[i]} for i in range(7)]
    out.sort(key=lambda r: -r["min"])
    return out


def focus_by_day_text(st=None, days=28):
    """أي يوم في الأسبوع بتحط فيه تركيز أكتر؟"""
    st = load() if st is None else st
    rows = focus_by_day_rows(st, days)
    total = sum(r["min"] for r in rows)
    lines = ["\U0001F4C6 <b>تركيزك حسب اليوم</b> — آخر %d يوم" % int(days), ""]
    if not total:
        lines.append("مفيش جلسات في الفترة دي.")
        lines.append("")
        lines.append("ابدأ: <code>/focus 25</code>")
        return "\n".join(lines)
    for r in rows:
        if not r["min"]:
            continue
        filled = int(round(8.0 * r["min"] / rows[0]["min"])) if rows[0]["min"] else 0
        lines.append("%s — %s <b>%d</b> دقيقة" % (r["name"],
                                                 "█" * filled + "░" * (8 - filled),
                                                 r["min"]))
    lines.append("")
    best = rows[0]
    weak = [r for r in rows if not r["min"]]
    lines.append("أقوى يوم: <b>%s</b> بـ %d دقيقة." % (best["name"], best["min"]))
    if weak:
        lines.append("أيام من غير تركيز: %s — جرّب جلسة ١٥ دقيقة فيهم."
                     % "، ".join(r["name"] for r in weak))
    lines.append("")
    lines.append("جلساتك: <code>/sessions</code> · إيقاعك: <code>/sessiongap</code>")
    return "\n".join(lines)


# ------------------------------------------------------------------ رجّع الشنطة للافتراضي
# ------------------------------------------------------------------ أسئلتك كملف
def doubts_csv(st=None) -> bytes:
    """كل أسئلتك للمدرس (المادة، السؤال، تاريخ السؤال، تاريخ الإغلاق)."""
    st = load() if st is None else st
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(["subject", "code", "question", "asked", "closed", "status"])
    for r in (st.get("doubts") or []):
        if not isinstance(r, dict):
            continue
        sid = str(r.get("sid") or "")
        done = str(r.get("done") or "").strip()
        w.writerow([(section(sid) or {}).get("n") or sid, sid,
                    str(r.get("q") or ""), str(r.get("d") or ""),
                    done, "closed" if done else "open"])
    return buf.getvalue().encode("utf-8-sig")


# ------------------------------------------------------------------ ملفات النوم والأهداف
def sleep_csv(st=None) -> bytes:
    """سجل نومك (تاريخ، ساعات) في ملف CSV."""
    st = load() if st is None else st
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(["date", "hours", "goal"])
    goal = st.get("sleep_goal") or 0
    for day in sorted((st.get("sleep") or {})):
        try:
            hours = float((st.get("sleep") or {})[day])
        except (TypeError, ValueError):
            continue
        w.writerow([day, hours, goal])
    return buf.getvalue().encode("utf-8-sig")


def targets_csv(st=None) -> bytes:
    """أهدافك مع الوضع الحالي لكل مادة في ملف CSV."""
    st = load() if st is None else st
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(["subject", "code", "target", "current", "gap", "grades", "state"])
    for r in target_move_rows(st):
        state = "above" if r["gap"] >= 0 else "below"
        w.writerow([r["name"], r["sid"], int(round(r["target"])),
                    int(round(r["cur"])), int(round(r["gap"])), r["n"], state])
    return buf.getvalue().encode("utf-8-sig")


# ------------------------------------------------------------------ الشنطة كلها جاهزة
def kit_done_all(st=None):
    """يعلّم كل عناصر الشنطة جاهزة بأمر واحد."""
    st = load() if st is None else st
    items = kit_items(st)
    left = [it for it in items if not it["done"]]
    if not left:
        return False, "الشنطة كلها متعلّمة جاهزة خلاص ✅"
    for it in items:
        it["done"] = True
    kit_save(items, st)
    return True, "✅ اتعلّم <b>%d</b> عنصر جاهز — الشنطة كاملة." % len(items)


# ------------------------------------------------------------------ خلّص خطة النهاردة
def plan_finish_day(st=None):
    """يعلّم كل ملفات خطة النهاردة خلصت."""
    st = load() if st is None else st
    day = plan_on("today", st) or {}
    rows = [r for r in (day.get("rows") or []) if not r["done"]]
    if not rows:
        return False, "مفيش ملفات فاضلة في خطة النهارده — كله خلص ✅"
    done = 0
    for r in rows:
        try:
            mark(r["sid"], r["title"])
            done += 1
        except Exception:  # noqa: BLE001
            continue
    st = load()
    left = len([r for r in (plan_on("today", st) or {}).get("rows") or [] if not r["done"]])
    return True, ("✅ خلّصت <b>%d</b> ملف من خطة النهارده.\n"
                  "فاضل في الخطة: <b>%d</b> · XP زاد 15 لكل ملف." % (done, left))


# ------------------------------------------------------------------ سرعة تغطية المنهج
def topic_pace_rows(st=None, weeks=4):
    """عدد المواضيع اللي قيّمتها كل أسبوع."""
    st = load() if st is None else st
    t = now_local().date()
    out = []
    for w in range(int(weeks)):
        end = t - dt.timedelta(days=7 * w)
        start = end - dt.timedelta(days=6)
        n = 0
        for tops in (st.get("topics") or {}).values():
            if not isinstance(tops, dict):
                continue
            for v in tops.values():
                if not isinstance(v, dict):
                    continue
                d = str(v.get("d") or "")[:10]
                if d and start.isoformat() <= d <= end.isoformat():
                    n += 1
        out.append({"start": start.isoformat(), "end": end.isoformat(), "n": n})
    return out


def topic_pace_text(st=None, weeks=4):
    """سرعة تغطيتك للمنهج — وهل هتخلص قبل الامتحان؟"""
    st = load() if st is None else st
    rows = topic_pace_rows(st, weeks)
    total = sum(r["n"] for r in rows)
    lines = ["🗂 <b>سرعة تغطية المنهج</b>", ""]
    if not total:
        lines.append("مفيش مواضيع مقيّمة في آخر %d أسبوع." % int(weeks))
        lines.append("")
        lines.append("قيّم موضوع: <code>/topic fiqh 3</code>")
        return "\n".join(lines)
    for r in rows:
        lines.append("• %s → %s — <b>%d</b> موضوع" % (r["start"][5:], r["end"][5:], r["n"]))
    pace = total / float(weeks)
    lines.append("")
    lines.append("إيقاعك: <b>%0.1f</b> موضوع في الأسبوع." % pace)
    exams = [r for r in exam_rows(st) if 0 <= int(r.get("days") or 0) <= 60]
    if exams and pace > 0:
        e = exams[0]
        left = int(e.get("days") or 0)
        weeks_left = max(0.1, left / 7.0)
        cover = int(round(pace * weeks_left))
        lines.append("أقرب امتحان: <b>%s</b> بعد %d يوم — بسرعتك دي هتغطي "
                     "حوالي <b>%d</b> موضوع كمان." % (_esc(str(e.get("n") or "")), left, cover))
    elif pace > 0:
        lines.append("سجّل امتحانك عشان أحسب هل هتخلص في الوقت: "
                     "<code>/exam fiqh 2027-01-10</code>")
    lines.append("")
    lines.append("خريطة المواضيع: <code>/topics</code> · خطة المواضيع: <code>/topicplan</code>")
    return "\n".join(lines)


# ------------------------------------------------------------------ حصيلة النهاردة
def today_done(st=None):
    """إيه اللي خلصته النهاردة: ملفات، درجات، جلسات، مراجعات."""
    st = load() if st is None else st
    t = now_local().date().isoformat()
    files = 0
    for rec in (st.get("items") or {}).values():
        if isinstance(rec, dict) and str(rec.get("done") or "")[:10] == t:
            files += 1
    grades = 0
    for rows in (st.get("grades") or {}).values():
        for r in (rows or []):
            if isinstance(r, dict) and str(r.get("d") or "")[:10] == t:
                grades += 1
    mins = 0
    sessions = 0
    for r in (st.get("sessions_log") or []):
        if isinstance(r, dict) and str(r.get("ts") or "")[:10] == t:
            sessions += 1
            try:
                mins += int(r.get("min") or 0)
            except (TypeError, ValueError):
                pass
    reviews = 0
    for rec in (st.get("notes_reviewed") or {}).values():
        if isinstance(rec, dict):
            days = [str(x)[:10] for x in (rec.get("days") or [])]
            if t in days:
                reviews += 1
    return {"files": files, "grades": grades, "sessions": sessions,
            "minutes": mins, "reviews": reviews}


def today_done_text(st=None):
    """حصيلة النهاردة بالأرقام — ولو لسه فاضي، أصغر خطوة."""
    st = load() if st is None else st
    d = today_done(st)
    total = d["files"] + d["grades"] + d["sessions"] + d["reviews"]
    lines = ["\U0001F4CB <b>حصيلة النهاردة</b>", ""]
    if not total:
        lines.append("لسه مفيش حاجة متسجلة النهاردة.")
        lines.append("")
        lines.append("أصغر خطوة: <code>/plan</code> تشوف ملف واحد، "
                     "أو <code>/focus 15</code> جلسة قصيرة.")
        return "\n".join(lines)
    lines.append("✅ ملفات خلصتها: <b>%d</b>" % d["files"])
    lines.append("📝 درجات سجلتها: <b>%d</b>" % d["grades"])
    lines.append("⏱ جلسات: <b>%d</b> (%d دقيقة)" % (d["sessions"], d["minutes"]))
    if d["reviews"]:
        lines.append("🔁 ملاحظات راجعتها: <b>%d</b>" % d["reviews"])
    lines.append("")
    if d["minutes"] >= 60:
        lines.append("👏 ساعة تركيز أو أكتر النهاردة — ده يوم كويس.")
    elif d["minutes"]:
        lines.append("كمّل لجلسة كمان وتقفل الساعة: <code>/focus 25</code>")
    else:
        lines.append("ابدأ جلسة صغيرة عشان النهاردة تتحسب: <code>/focus 15</code>")
    lines.append("")
    lines.append("خطتك: <code>/plan</code> · تركيزك: <code>/sessions</code>")
    return "\n".join(lines)


# ------------------------------------------------------------------ نوم الأسبوع مقابل الويكند
def sleep_split_rows(st=None, days=28):
    """متوسط ساعات النوم في أيام المدرسة مقابل الويكند."""
    st = load() if st is None else st
    t = now_local().date()
    since = (t - dt.timedelta(days=int(days) - 1)).isoformat()
    school, weekend = [], []
    for day, hours in (st.get("sleep") or {}).items():
        d = str(day or "")[:10]
        if not d or d < since:
            continue
        try:
            when = dt.date.fromisoformat(d)
            h = float(hours)
        except (TypeError, ValueError):
            continue
        # الويكند هنا: الجمعة والسبت (weekday 4 و 5)
        (weekend if when.weekday() in (4, 5) else school).append(h)
    return {"school": school, "weekend": weekend}


def sleep_split_text(st=None, days=28):
    """نومك في أيام المدرسة مقابل الويكند — بتعوّض ولا بتسهر؟"""
    st = load() if st is None else st
    d = sleep_split_rows(st, days)
    lines = ["\U0001F634 <b>نومك: المدرسة مقابل الويكند</b>", ""]
    if not d["school"] and not d["weekend"]:
        lines.append("مفيش ساعات نوم مسجلة في آخر %d يوم." % int(days))
        lines.append("")
        lines.append("سجّل: <code>/sleep 7.5</code>")
        return "\n".join(lines)
    if d["school"]:
        lines.append("أيام المدرسة: متوسط <b>%0.1f</b> ساعة (%d ليلة)."
                     % (sum(d["school"]) / len(d["school"]), len(d["school"])))
    if d["weekend"]:
        lines.append("الويكند: متوسط <b>%0.1f</b> ساعة (%d ليلة)."
                     % (sum(d["weekend"]) / len(d["weekend"]), len(d["weekend"])))
    lines.append("")
    if d["school"] and d["weekend"]:
        s_avg = sum(d["school"]) / len(d["school"])
        w_avg = sum(d["weekend"]) / len(d["weekend"])
        diff = w_avg - s_avg
        if diff >= 1.5:
            lines.append("⚠️ بتعوّض في الويكند (%+0.1f ساعة) — ده بيلخبط ساعتك "
                         "ويخلي بداية الأسبوع صعبة. جرّب فرق أقل من ساعة." % diff)
        elif diff <= -1.0:
            lines.append("الويكند نومك فيه أقل (%0.1f ساعة) — خد راحتك فيه، "
                         "ده وقت التعويض الطبيعي." % diff)
        else:
            lines.append("نومك متوازن بين المدرسة والويكند (%+0.1f ساعة) — ممتاز."
                         % diff)
    elif d["school"]:
        lines.append("مفيش ليالي ويكند مسجلة — سجّلهم عشان المقارنة تبان.")
    lines.append("")
    if d["school"]:
        short = [h for h in d["school"] if h < 6]
        if short:
            lines.append("ليالي مدرسة أقل من ٦ ساعات: <b>%d</b> — دي اللي بتنزل دقتك."
                         % len(short))
    lines.append("هدف نومك: <code>/sleepgoal</code> · اتجاهك: <code>/sleeptrend</code>")
    return "\n".join(lines)


# ------------------------------------------------------------------ أخطاء بنك الغلطات الجديدة
def mb_fresh(st=None, days=7):
    """أخطاء بنك الغلطات الجديدة مقابل الفترة اللي قبلها."""
    st = load() if st is None else st
    t = now_local().date()
    since = (t - dt.timedelta(days=int(days) - 1)).isoformat()
    prev = (t - dt.timedelta(days=2 * int(days) - 1)).isoformat()
    new_n = old_n = 0
    by_sid = {}
    for r in (st.get("mistake_bank") or []):
        if not isinstance(r, dict):
            continue
        d = str(r.get("d") or "")[:10]
        if not d:
            continue
        if d >= since:
            new_n += 1
            sid = str(r.get("sid") or "")
            if sid:
                by_sid[sid] = by_sid.get(sid, 0) + 1
        elif d >= prev:
            old_n += 1
    return {"new": new_n, "old": old_n, "by_sid": by_sid}


def mb_fresh_text(st=None, days=7):
    """أخطاؤك الجديدة قلت ولا زادت؟"""
    st = load() if st is None else st
    d = mb_fresh(st, days)
    lines = ["🆕 <b>أخطاء بنك الغلطات الجديدة</b> — آخر %d يوم" % int(days), ""]
    if not d["new"] and not d["old"]:
        lines.append("مفيش أخطاء مسجلة في آخر %d يوم." % (2 * int(days)))
        lines.append("")
        lines.append("سجّل غلطة: <code>/mb</code>")
        return "\n".join(lines)
    lines.append("الفترة الأخيرة: <b>%d</b> غلطة" % d["new"])
    lines.append("اللي قبلها: <b>%d</b> غلطة" % d["old"])
    lines.append("")
    if d["old"] and d["new"] < d["old"]:
        lines.append("👏 قلت <b>%d%%</b> — ده تحسن حقيقي."
                     % int(round(100.0 * (d["old"] - d["new"]) / d["old"])))
    elif d["old"] and d["new"] > d["old"]:
        lines.append("⚠️ زادت <b>%d%%</b> — راجع <code>/mbwhy</code> "
                     "عشان تعرف السبب المتكرر."
                     % int(round(100.0 * (d["new"] - d["old"]) / d["old"])))
    elif d["new"]:
        lines.append("نفس العدد تقريباً — ثابت.")
    rows = sorted(d["by_sid"].items(), key=lambda kv: -kv[1])
    if rows:
        lines.append("")
        for sid, n in rows[:3]:
            name = (section(sid) or {}).get("n") or sid
            lines.append("• <b>%s</b> — %d غلطة جديدة" % (_esc(name), n))
    lines.append("")
    lines.append("بنك الغلطات: <code>/mb</code> · نسبة إصلاحك: <code>/mbrate</code>")
    return "\n".join(lines)


# ------------------------------------------------------------------ ملفات المواضيع والجلسات
def topics_csv(st=None) -> bytes:
    """خريطة ثقتك في المواضيع (مادة، موضوع، ثقة ١-٥، تاريخ) في ملف CSV."""
    st = load() if st is None else st
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(["subject", "code", "topic", "confidence", "rated_on"])
    for r in topics_rows(st):
        w.writerow([r["name"], r["sid"], r["title"], r["c"], r["d"]])
    return buf.getvalue().encode("utf-8-sig")


def focus_csv(st=None) -> bytes:
    """جلسات التركيز (تاريخ، دقايق) في ملف CSV."""
    st = load() if st is None else st
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(["date", "minutes"])
    for r in (st.get("sessions_log") or []):
        if not isinstance(r, dict):
            continue
        w.writerow([str(r.get("ts") or "")[:19], int(r.get("min") or 0)])
    return buf.getvalue().encode("utf-8-sig")


# ------------------------------------------------------------------ بحث في الأوامر
def cmd_search(query, limit=12):
    """يبحث في أوامر البوت (الاسم أو الوصف) ويرجّع [(الأمر، الوصف)]."""
    q = " ".join(str(query or "").lower().split())
    if not q:
        return []
    out = []
    for group in HELP_GROUPS:
        for item in group[1] if isinstance(group, (list, tuple)) and len(group) > 1 else []:
            try:
                cmd, desc = item[0], item[1]
            except (IndexError, TypeError):
                continue
            cmd = str(cmd or "")
            desc = str(desc or "")
            if not cmd.startswith("/"):
                continue
            if q in cmd.lower() or q in desc.lower():
                out.append((cmd, desc))
            if len(out) >= int(limit):
                return out
    return out


def cmd_search_text(query, limit=12):
    """تلاقي الأمر اللي محتاجه بالكلمة."""
    q = " ".join(str(query or "").split())
    if not q:
        return ("🔎 <b>دوّر على أمر</b>\n\n"
                "اكتب كلمة: <code>/cmdfind امتحان</code>")
    rows = cmd_search(q, limit)
    lines = ["🔎 <b>نتايج البحث عن: %s</b>" % _esc(q), ""]
    if not rows:
        lines.append("مفيش أمر فيه الكلمة دي.")
        lines.append("")
        lines.append("جرّب كلمة تانية أو شوف الدليل: <code>/commands</code>")
        return "\n".join(lines)
    for cmd, desc in rows:
        lines.append("<code>%s</code> — %s" % (_esc(cmd), desc or "—"))
    lines.append("")
    lines.append("الدليل الكامل: <code>/commands</code>")
    return "\n".join(lines)


# ------------------------------------------------------------------ ملف الشنطة
def kit_csv(st=None) -> bytes:
    """شنطة الامتحان (العنصر، جاهز/لأ) في ملف CSV."""
    st = load() if st is None else st
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(["item", "done"])
    for it in kit_items(st):
        w.writerow([str(it["t"]), 1 if it["done"] else 0])
    return buf.getvalue().encode("utf-8-sig")


# ------------------------------------------------------------------ ملفات التأمل والإحساس
def journal_csv(st=None) -> bytes:
    """تأملاتك الأسبوعية (أسبوع، نص) في ملف CSV."""
    st = load() if st is None else st
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(["week", "reflection"])
    for wk in sorted((st.get("journal") or {})):
        w.writerow([wk, str((st.get("journal") or {})[wk] or "")])
    return buf.getvalue().encode("utf-8-sig")


def feels_csv(st=None) -> bytes:
    """إحساسك بكل مادة ونتيجتها (مادة، إحساس، تاريخ، متوسط النتايج) في ملف CSV."""
    st = load() if st is None else st
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(["subject", "code", "feel", "felt_on", "exam_avg", "results"])
    ar = {"easy": "سهل", "ok": "متوسط", "hard": "صعب"}
    feels = st.get("exam_feel") or {}
    results = st.get("exam_results") or {}
    for sid, f in feels.items():
        if not isinstance(f, dict):
            continue
        pcts = []
        for x in (results.get(sid) or []):
            if not isinstance(x, dict):
                continue
            try:
                m = float(x.get("m") or 0)
                sc = float(x.get("s") or 0)
            except (TypeError, ValueError):
                continue
            if m > 0:
                pcts.append(100.0 * sc / m)
        avg = int(round(sum(pcts) / len(pcts))) if pcts else ""
        w.writerow([(section(sid) or {}).get("n") or sid, sid,
                    ar.get(str(f.get("f") or ""), str(f.get("f") or "")),
                    str(f.get("d") or ""), avg, len(pcts)])
    return buf.getvalue().encode("utf-8-sig")


# ------------------------------------------------------------------ إيقاع الدرجات قبل الامتحان
def grade_pace_rows(st=None, days=21):
    """لكل مادة: كام درجة سجلتها آخر ٣ أسابيع وكام فاضل قبل امتحانها."""
    st = load() if st is None else st
    t = now_local().date()
    since = (t - dt.timedelta(days=int(days) - 1)).isoformat()
    exams = {r["k"]: r for r in exam_rows(st)}
    out = []
    for sec in SECTIONS:
        sid = str(sec.get("k") or "")
        if not sid:
            continue
        n = 0
        for r in ((st.get("grades") or {}).get(sid) or []):
            if not isinstance(r, dict):
                continue
            d = str(r.get("d") or "")[:10]
            if d and d >= since:
                n += 1
        e = exams.get(sid)
        if not n and not e:
            continue
        out.append({"sid": sid, "name": sec.get("n") or sec.get("t") or sid,
                    "n": n, "days": (int(e.get("days")) if e else None)})
    out.sort(key=lambda r: (r["days"] if r["days"] is not None else 999, r["n"]))
    return out


def grade_pace_text(st=None, days=21):
    """المواد اللي امتحانها قريب ودرجاتها مش مسجلة — دي اللي محتاجة متابعة."""
    st = load() if st is None else st
    rows = grade_pace_rows(st, days)
    lines = ["📈 <b>إيقاع درجاتك قبل الامتحانات</b>", ""]
    if not rows:
        lines.append("مفيش درجات ولا امتحانات مسجلة.")
        lines.append("")
        lines.append("سجّل: <code>/grade fiqh 18/20</code> أو <code>/exam fiqh 2027-01-10</code>")
        return "\n".join(lines)
    for r in rows[:8]:
        if r["days"] is None:
            when = "مفيش امتحان مسجل"
        elif r["days"] < 0:
            when = "الامتحان عدّى"
        elif r["days"] == 0:
            when = "الامتحان النهاردة"
        else:
            when = "امتحان بعد %d يوم" % r["days"]
        mark = "⚠️" if (r["days"] is not None and 0 <= r["days"] <= 10 and not r["n"]) else "•"
        lines.append("%s <b>%s</b> — %s · %d درجة آخر %d يوم"
                     % (mark, _esc(r["name"]), when, r["n"], int(days)))
    risk = [r for r in rows if r["days"] is not None and 0 <= r["days"] <= 10 and not r["n"]]
    lines.append("")
    if risk:
        lines.append("⚠️ <b>%d</b> مادة امتحانها قريب ومفيش فيها ولا درجة مسجلة — "
                     "سجّل اللي عندك عشان الصورة تبان: <code>/grade %s 18/20</code>"
                     % (len(risk), risk[0]["sid"]))
    else:
        lines.append("كل المواد القريبة فيها درجات مسجلة — متابعتك ماشية.")
    lines.append("")
    lines.append("إيقاعك الأسبوعي: <code>/gradeflow</code> · اتجاهك: <code>/gradetrend</code>")
    return "\n".join(lines)


# ------------------------------------------------------------------ بنك الغلطات أسبوع بأسبوع
def mb_week_rows(st=None, weeks=6):
    """عدد أخطاء بنك الغلطات الجديدة كل أسبوع."""
    st = load() if st is None else st
    t = now_local().date()
    out = []
    for w in range(int(weeks)):
        end = t - dt.timedelta(days=7 * w)
        start = end - dt.timedelta(days=6)
        n = 0
        for r in (st.get("mistake_bank") or []):
            if not isinstance(r, dict):
                continue
            d = str(r.get("d") or "")[:10]
            if d and start.isoformat() <= d <= end.isoformat():
                n += 1
        out.append({"start": start.isoformat(), "end": end.isoformat(), "n": n})
    return out


def mb_week_text(st=None, weeks=6):
    """أخطاؤك الجديدة أسبوع بأسبوع — بتقل ولا بتزيد؟"""
    st = load() if st is None else st
    rows = mb_week_rows(st, weeks)
    total = sum(r["n"] for r in rows)
    lines = ["📉 <b>أخطاؤك الجديدة أسبوع بأسبوع</b>", ""]
    if not total:
        lines.append("مفيش أخطاء في بنك الغلطات آخر %d أسبوع." % int(weeks))
        lines.append("")
        lines.append("سجّل غلطة: <code>/mb</code>")
        return "\n".join(lines)
    peak = max(r["n"] for r in rows) or 1
    for r in rows:
        filled = int(round(6.0 * r["n"] / peak)) if r["n"] else 0
        lines.append("%s → %s — %s <b>%d</b>"
                     % (r["start"][5:], r["end"][5:],
                        "█" * filled + "░" * (6 - filled), r["n"]))
    lines.append("")
    this_w = rows[0]["n"]
    if len(rows) > 1 and rows[1]["n"]:
        if this_w < rows[1]["n"]:
            lines.append("👏 أقل من الأسبوع اللي فات (%d مقابل %d)."
                         % (this_w, rows[1]["n"]))
        elif this_w > rows[1]["n"]:
            lines.append("⚠️ أكتر من الأسبوع اللي فات (%d مقابل %d) — راجع "
                         "<code>/mbwhy</code>." % (this_w, rows[1]["n"]))
        else:
            lines.append("نفس العدد — ثابت.")
    lines.append("")
    lines.append("بنك الغلطات: <code>/mb</code> · نسبة إصلاحك: <code>/mbrate</code>")
    return "\n".join(lines)


def handle_command(text, sections=None):
    """أوامر النص. يرجّع (نص، كيبورد، ملف) أو None لو مش أمر بتاعنا."""
    if sections is not None:
        update_sections(sections)
    raw = (text or "").strip()
    if not raw.startswith("/"):
        return None
    parts = raw.split()
    cmd = parts[0].split("@")[0].lower()
    args = parts[1:]
    st = load()

    if cmd in UNDO_CMDS:
        snap_before(st, cmd)

    if cmd in ("/undo", "/تراجع"):
        return (undo_last(st),
                {"inline_keyboard": [[{"text": "\U0001F519 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/chart", "/مخطط"):
        return (week_chart_text(st),
                {"inline_keyboard": [[{"text": "\u23f1 ابدأ جلسة", "callback_data": "p:focus"},
                                      {"text": "\U0001F519 رجوع", "callback_data": "home"}]]}, None)

    if cmd in ("/teacherfollow", "/متابعة_المدرس"):
        return (teacher_follow_text(st), {"inline_keyboard": [[
            {"text": "\U0001F4DD أسئلتي", "callback_data": "home"}]]}, None)
    if cmd in ("/sleepgrades", "/نوم_ودرجات"):
        return (sleep_grades_text(st), {"inline_keyboard": [[
            {"text": "\U0001F9EE درجاتي", "callback_data": "home"}]]}, None)
    if cmd in ("/targetpace", "/وتيرة_هدفي"):
        return (target_pace_text(st), {"inline_keyboard": [[
            {"text": "\U0001F3AF أهدافي", "callback_data": "home"}]]}, None)
    if cmd in ("/srsplan", "/بطاقات_الامتحان"):
        return (srs_plan_text(st), {"inline_keyboard": [[
            {"text": "\U0001F5C2 بطاقات", "callback_data": "home"}]]}, None)
    if cmd in ("/planburndown", "/حرق_الخطة"):
        return (plan_burndown_text(st), {"inline_keyboard": [[
            {"text": "\U0001F4C5 خطة النهارده", "callback_data": "p:plan"}]]}, None)
    if cmd in ("/slipday", "/أيام_التأخير"):
        return (slip_day_text(st), {"inline_keyboard": [[
            {"text": "\U0001F4C5 خطة النهارده", "callback_data": "p:plan"}]]}, None)
    if cmd in ("/examafter", "/بعد_الامتحان"):
        if not args:
            return ("اكتب المادة: <code>/examafter fiqh</code>", None, None)
        return (exam_after_text(args[0], st), {"inline_keyboard": [[
            {"text": "\U0001F4C5 خطة النهارده", "callback_data": "p:plan"}]]}, None)
    if cmd in ("/weekclose", "/قفل_الأسبوع"):
        return (week_close_text(st), {"inline_keyboard": [[
            {"text": "\U0001F4C8 خطتي", "callback_data": "home"}]]}, None)
    if cmd in ("/targetreview", "/مراجعة_الأهداف"):
        return (target_review_text(st, apply=bool(args and args[0].lower() in ("apply", "طبق"))),
                {"inline_keyboard": [[{"text": "\U0001F3AF أهدافي", "callback_data": "home"}]]}, None)
    if cmd in ("/examagenda", "/أجندة_الامتحان"):
        if not args:
            return ("اكتب المادة: <code>/examagenda fiqh</code>", None, None)
        return (exam_agenda_text(args[0], st), {"inline_keyboard": [[
            {"text": "\U0001F4C5 خطة النهارده", "callback_data": "p:plan"}]]}, None)
    if cmd in ("/whatsnew", "/الجديد"):
        try:
            lim = int(args[0]) if args else 12
        except (TypeError, ValueError):
            lim = 12
        return (whats_new_text(lim), {"inline_keyboard": [[
            {"text": "\U0001F4D6 المساعدة", "callback_data": "home"}]]}, None)
    if cmd in ("/srsleech", "/بطاقات_بتتنسي"):
        return (srs_leech_text(st), {"inline_keyboard": [[
            {"text": "\U0001F5C2 بطاقات", "callback_data": "home"}]]}, None)
    if cmd in ("/examstress", "/ضغط_الامتحان"):
        return (exam_stress_text(st), {"inline_keyboard": [[
            {"text": "\U0001F4C8 خطتي", "callback_data": "home"}]]}, None)
    if cmd in ("/exampredict", "/توقع_الدرجة"):
        return (exam_predict_text(st), {"inline_keyboard": [[
            {"text": "\U0001F3AF أهدافي", "callback_data": "home"}]]}, None)
    if cmd in ("/planboost", "/رص_المتأخرات"):
        return (plan_boost_text(st, args[0] if args else None), {"inline_keyboard": [[
            {"text": "\U0001F4C5 خطة النهارده", "callback_data": "p:plan"}]]}, None)
    if cmd in ("/sleepdebtplan", "/نوم_لحد_الامتحان"):
        return (sleep_debt_plan_text(st, args[0] if args else None), {"inline_keyboard": [[
            {"text": "\U0001F634 نومي", "callback_data": "home"}]]}, None)
    if cmd in ("/mbcards", "/غلطاتي_كبطاقات"):
        return (mb_cards_text(st), {"inline_keyboard": [[
            {"text": "\U0001F5C2 بطاقات", "callback_data": "home"}]]}, None)
    if cmd in ("/examkitday", "/ليلة_الشنطة"):
        return (exam_kit_day_text(st), {"inline_keyboard": [[
            {"text": "\U0001F4C5 خطة النهارده", "callback_data": "p:plan"}]]}, None)
    if cmd in ("/mbage", "/غلطات_قديمة"):
        return (mb_age_text(st), {"inline_keyboard": [[
            {"text": "\U0001F9FE بنك الغلطات", "callback_data": "home"}]]}, None)
    if cmd in ("/notesexam", "/ملاحظات_قبل_الامتحان"):
        return (notes_exam_text(st), {"inline_keyboard": [[
            {"text": "\U0001F4DD ملاحظاتي", "callback_data": "home"}]]}, None)
    if cmd in ("/exammorning", "/صباح_الامتحان"):
        return (exam_morning_text(args[0] if args else None, st), {"inline_keyboard": [[
            {"text": "\U0001F4C5 خطة النهارده", "callback_data": "p:plan"}]]}, None)
    if cmd in ("/examfeel", "/إحساس_الامتحان"):
        if len(args) >= 2:
            ok, msg = exam_feel_set(args[0], args[1], st=st)
            return (msg, {"inline_keyboard": [[
                {"text": "\U0001F4DD نتايحي", "callback_data": "home"}]]}, None)
        return (exam_feel_text(st), {"inline_keyboard": [[
            {"text": "\U0001F4DD نتايحي", "callback_data": "home"}]]}, None)
    if cmd in ("/doubtclean", "/نضف_الأسئلة"):
        return (doubt_clean_text(args[0] if args else "",
                                 args[1] if len(args) > 1 else 14, st), {
            "inline_keyboard": [[{"text": "\U0001F4DD أسئلتي", "callback_data": "home"}]]}, None)
    if cmd in ("/targetkeep", "/ثبات_الهدف"):
        return (target_keep_text(st), {"inline_keyboard": [[
            {"text": "\U0001F3AF أهدافي", "callback_data": "home"}]]}, None)
    if cmd in ("/examhelp", "/مسار_الامتحان"):
        return (exam_help_text(), {"inline_keyboard": [[
            {"text": "\U0001F4C5 خطة النهارده", "callback_data": "p:plan"}]]}, None)
    if cmd in ("/doubtweek", "/أسئلتي_أسبوع"):
        return (doubt_week_text(st), {"inline_keyboard": [[
            {"text": "\U0001F4DD أسئلتي", "callback_data": "home"}]]}, None)
    if cmd in ("/planstreak", "/سلسلة_الخطة"):
        return (plan_streak_text(st), {"inline_keyboard": [[
            {"text": "\U0001F4C5 خطة النهارده", "callback_data": "p:plan"}]]}, None)
    if cmd in ("/weekwins", "/حصيلة_الأسبوع"):
        return (week_wins_text(st), {"inline_keyboard": [[
            {"text": "\U0001F4C8 خطتي", "callback_data": "home"}]]}, None)
    if cmd in ("/examclock", "/ساعة_الامتحان"):
        return (exam_clock_text(args[0] if args else None, st), {"inline_keyboard": [[
            {"text": "\U0001F4C5 خطة النهارده", "callback_data": "p:plan"}]]}, None)
    if cmd in ("/subjectlog", "/سجل_المواد"):
        return (subject_log_text(st), {"inline_keyboard": [[
            {"text": "\U0001F4DD نتايحي", "callback_data": "home"}]]}, None)
    if cmd in ("/confgap", "/ثقة_مقابل_درجاتي"):
        return (conf_gap_text(st), {"inline_keyboard": [[
            {"text": "\U0001F4DA المواد", "callback_data": "p:board"},
            {"text": "\U0001F519 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/subjectlogcsv", "/سجل_المواد_ملف"):
        return ("\U0001F4C4 سجل موادك جاهز", None, "subjectlog")
    if cmd in ("/gradeflow", "/إيقاع_الدرجات"):
        return (grade_flow_text(st), {"inline_keyboard": [[
            {"text": "\U0001F4C8 اتجاه الدرجات", "callback_data": "home"},
            {"text": "\U0001F519 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/kitadd", "/ضيف_للشنطة"):
        ok, msg = kit_add(" ".join(args), st)
        return (msg, {"inline_keyboard": [[
            {"text": "\U0001F392 الشنطة", "callback_data": "home"}]]}, None)
    if cmd in ("/kitdel", "/امسح_من_الشنطة"):
        ok, msg = kit_del(args[0] if args else "", st)
        return (msg, {"inline_keyboard": [[
            {"text": "\U0001F392 الشنطة", "callback_data": "home"}]]}, None)
    if cmd in ("/gradepace", "/إيقاع_درجاتي"):
        return (grade_pace_text(st), {"inline_keyboard": [[
            {"text": "\U0001F4C8 اتجاه الدرجات", "callback_data": "home"},
            {"text": "\U0001F519 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/mbweek", "/أخطائي_أسبوع"):
        return (mb_week_text(st), {"inline_keyboard": [[
            {"text": "\U0001F527 بنك الغلطات", "callback_data": "home"},
            {"text": "\U0001F519 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/journalcsv", "/ملف_تأملاتي"):
        return ("\U0001F4C4 ملف تأملاتك جاهز", None, "journalcsv")
    if cmd in ("/feelscsv", "/ملف_إحساسي"):
        return ("\U0001F4C4 ملف إحساسك جاهز", None, "feelscsv")
    if cmd in ("/cmdfind", "/دوّر_على_أمر"):
        return (cmd_search_text(" ".join(args)), {"inline_keyboard": [[
            {"text": "\U0001F4D6 الدليل", "callback_data": "home"}]]}, None)
    if cmd in ("/kitcsv", "/ملف_الشنطة"):
        return ("\U0001F4C4 ملف الشنطة جاهز", None, "kitcsv")
    if cmd in ("/topicscsv", "/ملف_مواضيعي"):
        return ("\U0001F4C4 ملف مواضيعك جاهز", None, "topicscsv")
    if cmd in ("/focuscsv", "/ملف_جلساتي"):
        return ("\U0001F4C4 ملف جلساتك جاهز", None, "focuscsv")
    if cmd in ("/sleepsplit", "/نومي_مقارنة"):
        return (sleep_split_text(st), {"inline_keyboard": [[
            {"text": "\U0001F634 نومي", "callback_data": "home"},
            {"text": "\U0001F519 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/mbfresh", "/أخطائي_الجديدة"):
        return (mb_fresh_text(st), {"inline_keyboard": [[
            {"text": "\U0001F527 بنك الغلطات", "callback_data": "home"},
            {"text": "\U0001F519 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/topicpace", "/سرعة_المنهج"):
        return (topic_pace_text(st), {"inline_keyboard": [[
            {"text": "\U0001F5C2 مواضيعي", "callback_data": "home"},
            {"text": "\U0001F519 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/todaydone", "/حصيلة_النهاردة"):
        return (today_done_text(st), {"inline_keyboard": [[
            {"text": "\U0001F4C5 خطة النهارده", "callback_data": "p:plan"},
            {"text": "\U0001F519 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/kitall", "/الشنطة_جاهزة"):
        ok, msg = kit_done_all(st)
        return (msg if not ok else msg + "\n\n" + kit_text(load()),
                {"inline_keyboard": [[
                    {"text": "\U0001F392 الشنطة", "callback_data": "home"}]]}, None)
    if cmd in ("/planfinish", "/خلصت_خطة_النهاردة"):
        ok, msg = plan_finish_day(st)
        return (msg, {"inline_keyboard": [[
            {"text": "\U0001F4C5 خطة النهارده", "callback_data": "p:plan"}]]}, None)
    if cmd in ("/sleepcsv", "/ملف_نومي"):
        return ("\U0001F4C4 ملف نومك جاهز", None, "sleepcsv")
    if cmd in ("/targetscsv", "/ملف_أهدافي"):
        return ("\U0001F4C4 ملف أهدافك جاهز", None, "targetscsv")
    if cmd in ("/kitreset", "/رجّع_الشنطة"):
        msg = kit_reset(st)
        return (msg + "\n\n" + kit_text(load()), {"inline_keyboard": [[
            {"text": "\U0001F392 الشنطة", "callback_data": "home"}]]}, None)
    if cmd in ("/doubtscsv", "/أسئلتي_ملف"):
        return ("\U0001F4C4 ملف أسئلتك جاهز", None, "doubts")
    if cmd in ("/sleepgap", "/سجل_نومي"):
        return (sleep_gap_text(st), {"inline_keyboard": [[
            {"text": "\U0001F634 نومي", "callback_data": "home"},
            {"text": "\U0001F519 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/focusbyday", "/تركيزي_بالأيام"):
        return (focus_by_day_text(st), {"inline_keyboard": [[
            {"text": "\u23F1 جلسة تركيز", "callback_data": "p:focus"},
            {"text": "\U0001F519 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/doubtby", "/أسئلتي_بالمواد"):
        return (doubt_by_text(st), {"inline_keyboard": [[
            {"text": "\u2753 أسئلتي", "callback_data": "home"},
            {"text": "\U0001F519 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/sessionstart", "/بداية_مذاكرتي"):
        return (session_start_text(st), {"inline_keyboard": [[
            {"text": "\u23F1 جلسة تركيز", "callback_data": "p:focus"},
            {"text": "\U0001F519 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/gradeday", "/أيام_درجاتي"):
        return (grade_day_text(st), {"inline_keyboard": [[
            {"text": "\U0001F4C8 اتجاه الدرجات", "callback_data": "home"},
            {"text": "\U0001F519 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/doubtspeed", "/سرعة_أسئلتي"):
        return (doubt_speed_text(st), {"inline_keyboard": [[
            {"text": "\u2753 أسئلتي", "callback_data": "home"},
            {"text": "\U0001F519 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/sessiongap", "/إيقاع_جلساتي"):
        return (session_gap_text(st), {"inline_keyboard": [[
            {"text": "\u23F1 جلسة تركيز", "callback_data": "p:focus"},
            {"text": "\U0001F519 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/mbrate", "/نسبة_الإصلاح"):
        return (mb_rate_text(st), {"inline_keyboard": [[
            {"text": "\U0001F527 بنك الغلطات", "callback_data": "home"},
            {"text": "\U0001F519 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/gradestreak", "/سلسلة_درجاتي"):
        return (grade_streak_text(st), {"inline_keyboard": [[
            {"text": "\U0001F4C8 اتجاه الدرجات", "callback_data": "home"},
            {"text": "\U0001F519 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/feelavg", "/إحساسي_وأرقامي"):
        return (feel_avg_text(st), {"inline_keyboard": [[
            {"text": "\U0001F9E0 إحساسي", "callback_data": "home"},
            {"text": "\U0001F519 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/planorphan", "/ملفات_غريبة"):
        return (plan_orphan_text(st), {"inline_keyboard": [[
            {"text": "\U0001F4C5 خطتي", "callback_data": "p:plan"},
            {"text": "\U0001F519 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/examkitgap", "/شنطة_الامتحانات"):
        return (exam_kit_gap_text(st), {"inline_keyboard": [[
            {"text": "\U0001F392 الشنطة", "callback_data": "home"},
            {"text": "\U0001F519 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/notesgap", "/ملاحظات_ناقصة"):
        return (notes_gap_text(st), {"inline_keyboard": [[
            {"text": "\U0001F4DD ملاحظاتي", "callback_data": "p:notes"},
            {"text": "\U0001F519 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/focusgrade", "/تركيز_ودرجاتي"):
        return (focus_grade_text(st), {"inline_keyboard": [[
            {"text": "\u23F1 جلسة تركيز", "callback_data": "p:focus"},
            {"text": "\U0001F519 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/gradesplit", "/توزيع_درجاتي"):
        return (grade_split_text(st), {"inline_keyboard": [[
            {"text": "\U0001F4C8 اتجاه الدرجات", "callback_data": "home"},
            {"text": "\U0001F519 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/targetmove", "/ناحية_هدفي"):
        return (target_move_text(st), {"inline_keyboard": [[
            {"text": "\U0001F3AF أهدافي", "callback_data": "home"},
            {"text": "\U0001F519 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/confidence", "/ثقة"):
        if args:
            ok, msg = set_subject_conf(args[0], args[1] if len(args) > 1 else "", st)
            if not ok:
                return (msg, {"inline_keyboard": [[{"text": "\U0001F519 رجوع", "callback_data": "home"}]]}, None)
            return (msg + "\n\n" + conf_text_sub(load()),
                    {"inline_keyboard": [[{"text": "\U0001F519 رجوع", "callback_data": "home"}]]}, None)
        return (conf_text_sub(st),
                {"inline_keyboard": [[{"text": "\U0001F4DA المواد", "callback_data": "p:board"},
                                      {"text": "\U0001F519 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/findall", "/دور_في_كل_حاجة"):
        return (findall_text(" ".join(args), st),
                {"inline_keyboard": [[{"text": "\U0001F519 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/confnote", "/سبب_الثقة"):
        kb = {"inline_keyboard": [[{"text": "\U0001F519 رجوع", "callback_data": "home"}]]}
        if not args:
            return (conf_notes_text(st), kb, None)
        sid = args[0]
        body = " ".join(args[1:]).strip()
        if body == "-":
            notes = dict(st.get("conf_notes") or {})
            if sid in notes:
                notes.pop(sid)
                st["conf_notes"] = notes
                save(st)
                return ("\U0001F5D1 اتمسح سبب %s." % sid, kb, None)
            return ("مفيش سبب مسجل للمادة دي.", kb, None)
        ok, msg = set_conf_note(sid, body, st)
        return ((msg + "\n\n" + conf_notes_text(load())) if ok else msg, kb, None)
    if cmd in ("/confgoal", "/هدف_الثقة"):
        if args:
            ok, msg = set_conf_goal(args[0], st)
            if not ok:
                return (msg, {"inline_keyboard": [[{"text": "\U0001F519 رجوع", "callback_data": "home"}]]}, None)
            return (msg + "\n\n" + conf_goal_text(load()),
                    {"inline_keyboard": [[{"text": "\U0001F519 رجوع", "callback_data": "home"}]]}, None)
        return (conf_goal_text(st),
                {"inline_keyboard": [[{"text": "\U0001F519 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/examtime", "/وقت_الامتحان"):
        kb = {"inline_keyboard": [[{"text": "\U0001F519 رجوع", "callback_data": "home"}]]}
        if len(args) < 2:
            return (exam_info_text(st), kb, None)
        ok, msg = set_exam_time(args[0], args[1], st)
        return (msg, kb, None)
    if cmd in ("/examplace", "/مكان_الامتحان"):
        kb = {"inline_keyboard": [[{"text": "\U0001F519 رجوع", "callback_data": "home"}]]}
        if len(args) < 2:
            return (exam_info_text(st), kb, None)
        ok, msg = set_exam_place(args[0], " ".join(args[1:]), st)
        return (msg, kb, None)
    if cmd in ("/kitcheck", "/فحص_الشنطة"):
        return (kit_check_text(st),
                {"inline_keyboard": [[{"text": "\U0001F392 الشنطة", "callback_data": "p:kit"},
                                      {"text": "\U0001F519 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/examkit", "/شنطة_الامتحان"):
        kb = {"inline_keyboard": [[{"text": "\U0001F519 رجوع", "callback_data": "home"}]]}
        sub = (args[0].strip().lower() if args else "")
        if sub in ("add", "ضيف"):
            ok, msg = kit_add(" ".join(args[1:]), st)
            return (msg if not ok else msg + "\n\n" + kit_text(load()), kb, None)
        if sub in ("done", "تم"):
            ok, msg = kit_done(args[1] if len(args) > 1 else "", st)
            return (msg if not ok else msg + "\n\n" + kit_text(load()), kb, None)
        if sub in ("reset", "صفّر"):
            return (kit_reset(st) + "\n\n" + kit_text(load()), kb, None)
        return (kit_text(st), kb, None)
    if cmd in ("/ops", "/حالة_التشغيل"):
        return (ops_text(st),
                {"inline_keyboard": [[{"text": "\U0001F519 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/errors", "/أخطاء"):
        return (log_tail_text(),
                {"inline_keyboard": [[{"text": "\U0001F519 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/confweek", "/أسبوع_الثقة"):
        return (conf_week_text(st),
                {"inline_keyboard": [[{"text": "\U0001F4C8 الاتجاه", "callback_data": "p:conftrend"},
                                      {"text": "\U0001F519 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/confmiss", "/ثقة_وغلطات"):
        return (conf_miss_text(st),
                {"inline_keyboard": [[{"text": "\U0001F4DA المواد", "callback_data": "p:board"},
                                      {"text": "\U0001F519 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/confquick", "/تقييم_سريع"):
        return (conf_quick_text(st), conf_quick_kb(st), None)
    if cmd in ("/confclear", "/امسح_الثقة"):
        if not args or args[0].strip().lower() not in ("yes", "أكد", "اكد", "تم"):
            return ("ده هيمسح كل تقييمات الثقة. لو متأكد: <code>/confclear yes</code>",
                    {"inline_keyboard": [[{"text": "\U0001F519 رجوع", "callback_data": "home"}]]}, None)
        return (conf_clear(st),
                {"inline_keyboard": [[{"text": "\U0001F519 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/confplan", "/خطة_الثقة"):
        return (conf_plan_text(st),
                {"inline_keyboard": [[{"text": "\U0001F4DA المواد", "callback_data": "p:board"},
                                      {"text": "\U0001F519 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/confwork", "/ثقة_ووقت"):
        return (conf_work_text(14, st),
                {"inline_keyboard": [[{"text": "\u23f1 ابدأ جلسة", "callback_data": "p:focus"},
                                      {"text": "\U0001F519 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/conftrend", "/اتجاه_الثقة"):
        return (conf_trend_text(st),
                {"inline_keyboard": [[{"text": "\U0001F519 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/confexam", "/ثقة_الامتحان"):
        return (conf_exam_text(st),
                {"inline_keyboard": [[{"text": "\U0001F4DD امتحاناتي", "callback_data": "p:exams"},
                                      {"text": "\U0001F519 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/warmup", "/تسخين"):
        return (warmup_text(st),
                {"inline_keyboard": [[{"text": "\u23f1 ابدأ جلسة", "callback_data": "p:focus"},
                                      {"text": "\U0001F519 رجوع", "callback_data": "home"}]]}, None)

    if cmd in ("/plan", "/today"):
        return plan_text(st), _list_kb(plan_items(3, st)), None
    if cmd == "/stats":
        return stats_text(st), {"inline_keyboard": [[{"text": "🔙 رجوع", "callback_data": "home"}]]}, None
    if cmd == "/review":
        return handle_callback("p:review")
    if cmd == "/saved":
        return handle_callback("p:saved")
    if cmd == "/exams":
        return handle_callback("p:exams")
    if cmd in ("/neglected", "/المهملة"):
        return (neglected_text(5, st),
                {"inline_keyboard": [[{"text": "📅 خطة النهارده", "callback_data": "p:plan"},
                                      {"text": "🔙 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/gradeboard", "/درجاتي_وهدفي"):
        return (gradeboard_text(st),
                {"inline_keyboard": [[{"text": "🧮 معدلي", "callback_data": "p:gpa"},
                                      {"text": "🔙 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/heat", "/خريطتي"):
        return (heat_text(st),
                {"inline_keyboard": [[{"text": "⏱ ابدأ جلسة", "callback_data": "p:focus"},
                                      {"text": "🔙 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/besttime", "/أحسن_وقت"):
        return (besttime_text(st),
                {"inline_keyboard": [[{"text": "⏱ ابدأ جلسة", "callback_data": "p:focus"},
                                      {"text": "🔙 رجوع", "callback_data": "home"}]]}, None)
    if cmd == "/examplan":
        if args:
            return (examplan_text(args[0].strip(), st),
                    {"inline_keyboard": [[{"text": "📝 امتحاناتي", "callback_data": "p:exams"},
                                          {"text": "🔙 رجوع", "callback_data": "home"}]]}, None)
        return (examplan_text(None, st),
                {"inline_keyboard": [[{"text": "📝 امتحاناتي", "callback_data": "p:exams"},
                                      {"text": "🔙 رجوع", "callback_data": "home"}]]}, None)
    if cmd == "/exam":
        if len(args) < 2:
            return ("سجّل امتحان كده: /exam fiqh 2027-01-05\nأو امسحه: /exam fiqh clear",
                    {"inline_keyboard": [[{"text": "🔙 رجوع", "callback_data": "home"}]]}, None)
        sid = args[0]
        if args[1].lower() == "clear":
            st["exams"].pop(sid, None)
            save(st)
            return "اتمسح.", {"inline_keyboard": [[{"text": "📝 امتحاناتي", "callback_data": "p:exams"}]]}, None
        if not set_exam(sid, args[1]):
            return "التاريخ لازم يكون بالشكل ده: 2027-01-05", None, None
        return handle_callback("p:exams")
    if cmd == "/find":
        q = " ".join(args).strip()
        if not q:
            return ("اكتب كلمة بعد الأمر: /find فقه", None, None)
        rows = find(q)
        return find_text(q), _list_kb(rows), None
    if cmd in ("/add", "/ضيف"):
        if len(args) < 2:
            return (add_help_text(), {"inline_keyboard": [
                [{"text": "🔙 رجوع", "callback_data": "home"}]]}, None)
        sid = args[0].strip()
        if not section(sid):
            return ("المادة «%s» مش موجودة.\n\n%s" % (sid, add_help_text()), None, None)
        titles = [t.strip() for t in re.split(r"[،,]", " ".join(args[1:])) if t.strip()]
        added, msgs = add_items(sid, titles)
        if not added:
            return ("مفيش حاجة اتضافت.\n" + "\n".join(msgs[:3]), None, None)
        note = "✅ ضفت <b>%d</b> ملف في %s." % (added, (section(sid) or {}).get("n") or sid)
        if msgs:
            note += "\n<i>" + " · ".join(msgs[:2]) + "</i>"
        text, kb = custom_list_text(sid)
        return (note + chr(10) + chr(10) + text, kb, None)
    if cmd in ("/myitems", "/ملفاتي"):
        if not args:
            return (add_help_text(), None, None)
        text, kb = custom_list_text(args[0].strip())
        return (text, kb, None)
    if cmd in ("/bundle", "/نسخة"):
        return (bundle_text(st), {"inline_keyboard": [
            [{"text": "🔙 رجوع", "callback_data": "home"}]]}, "zip")
    if cmd in ("/hardrev", "/راجع_الصعب"):
        text, kb = hard_review_text(st)
        return (text, kb, None)
    if cmd in ("/weekly", "/أسبوعي"):
        text, kb = weekly_report_text(st)
        return (text, kb, None)
    if cmd in ("/overdue", "/متأخراتي"):
        text, kb = overdue_text(st)
        return (text, kb, None)
    if cmd in ("/fgoal", "/هدف_التركيز"):
        text, kb = focus_goal_text(st)
        return (text, kb, None)
    if cmd in ("/sessions", "/جلساتي"):
        text, kb = sessions_text(st)
        return (text, kb, None)
    if cmd in ("/hard", "/صعب"):
        text, kb = hard_text(st)
        return (text, kb, None)
    if cmd in ("/hours", "/ساعاتي"):
        text, kb = day_hours_text(st)
        return (text, kb, None)
    if cmd in ("/ics", "/تقويمي"):
        return ("📅 ملف التقويم جاهز", None, "ics")
    if cmd in ("/eta", "/متوقع"):
        if args:
            return (subject_eta_text(args[0].strip(), st), {"inline_keyboard": [[
                {"text": "📝 امتحاناتي", "callback_data": "p:exams"},
                {"text": "🔙 رجوع", "callback_data": "home"}]]}, None)
        return (finish_estimate_text(st), {"inline_keyboard": [[
            {"text": "🔙 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/examresult", "/نتيجة"):
        if not args:
            return (exam_result_text(None, st), {"inline_keyboard": [[
                {"text": "🔙 رجوع", "callback_data": "home"}]]}, None)
        sid = args[0].strip()
        if len(args) >= 2:
            spec = args[1]
            if "/" in spec:
                a, b = spec.split("/", 1)
            else:
                a, b = spec, "20"
            ok, msg = add_exam_result(sid, a, b, st)
            return (msg, {"inline_keyboard": [[
                {"text": "📝 نتايجي", "callback_data": "p:exams"},
                {"text": "🔙 رجوع", "callback_data": "home"}]]}, None)
        return (exam_result_text(sid, st), {"inline_keyboard": [[
            {"text": "🔙 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/catchup", "/تعويض"):
        return (catchup_text(7, st), {"inline_keyboard": [[
            {"text": "⏳ المتأخرات", "callback_data": "p:overdue"},
            {"text": "🔙 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/adherence", "/التزامي"):
        return (adherence_text(st), {"inline_keyboard": [[
            {"text": "📅 خطة النهارده", "callback_data": "p:plan"},
            {"text": "🔙 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/notescsv", "/ملاحظاتي"):
        return ("📄 ملف ملاحظاتك جاهز (%d ملاحظة)" % notes_count(st), None, "notescsv")
    if cmd in ("/gpa", "/معدلي"):
        if len(args) >= 2:
            ok, msg = set_subject_weight(args[0], args[1], st)
            if not ok:
                return msg, None, None
            st = load()
        return (gpa_text(st), {"inline_keyboard": [[
            {"text": "🔙 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/month", "/monthstats"):
        return (month_text(st), {"inline_keyboard": [[
            {"text": "🔙 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/nfind", "/notesearch"):
        q = " ".join(args).strip()
        if not q:
            return ("اكتب كلمة بعد الأمر: /nfind فقه", None, None)
        return (notes_search_text(q, st), {"inline_keyboard": [[
            {"text": "📝 ملاحظاتي", "callback_data": "p:notes"},
            {"text": "🔙 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/gradescsv", "/mygrades"):
        return ("📄 ملف درجاتك جاهز", None, "grades")
    if cmd in ("/recent", "/last"):
        return (recent_text(st), {"inline_keyboard": [[
            {"text": "🔙 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/goal", "/dgoal"):
        if args:
            ok, msg = set_daily_goal_files(args[0], st)
            if not ok:
                return msg, None, None
            st = load()
        text, kb = goal_text_daily(st)
        return (text, kb, None)
    if cmd in ("/ready", "/readiness"):
        return (readiness_text(st), {"inline_keyboard": [[
            {"text": "🔙 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/board", "/subjects"):
        return (subjects_board_text(st), subjects_board_kb(st), None)
    if cmd in ("/compare", "/weeks"):
        return (two_weeks_text(st), {"inline_keyboard": [[
            {"text": "🔙 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/share", "/wa"):
        url, body = share_plan_url(st)
        return ("📤 <b>خطة النهارده جاهزة</b>\n\n<pre>%s</pre>" % body,
                {"inline_keyboard": [[{"text": "📤 ابعتها واتساب", "url": url}],
                                     [{"text": "🔙 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/cal", "/calendar"):
        return (calendar_text(st), {"inline_keyboard": [[
            {"text": "🔙 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/note", "/n"):
        if len(args) < 2:
            return ("اكتب: /note fiqh راجع الباب التاني", None, None)
        ok, msg = add_quick_note(args[0], " ".join(args[1:]), st)
        return (msg, {"inline_keyboard": [[{"text": "📚 المادة", "callback_data": "p:subj:%s" % args[0]},
                                           {"text": "🔙 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/focuslog", "/log"):
        return (focus_log_text(st), {"inline_keyboard": [[
            {"text": "🔙 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/archive", "/done"):
        return (archive_text(st), {"inline_keyboard": [[
            {"text": "🔙 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/target", "/هدف"):
        if len(args) < 2:
            return (targets_text(st), {"inline_keyboard": [[
                {"text": "🔙 رجوع", "callback_data": "home"}]]}, None)
        ok, msg = set_target(args[0], args[1], st)
        if not ok:
            return msg, None, None
        return (msg + "\n\n" + target_text(args[0], load()),
                {"inline_keyboard": [[{"text": "🧮 درجاتي", "callback_data": "p:grades"},
                                      {"text": "🔙 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/grade", "/grades", "/marks"):
        if cmd == "/grade":
            if len(args) < 2:
                return ("سجّل درجة كده: /grade fiqh 18/20\n"
                        "ولو ليها وزن: /grade fiqh 18/20*40", None, None)
            ok, msg = add_grade(args[0], args[1], " ".join(args[2:]), st)
            if not ok:
                return msg, None, None
            return (msg + "\n\n" + grades_detail_text(args[0], load()),
                    {"inline_keyboard": [[{"text": "🧮 كل الدرجات", "callback_data": "p:grades"},
                                          {"text": "🔙 رجوع", "callback_data": "home"}]]}, None)
        return (grades_text(st), {"inline_keyboard": [[
            {"text": "🔙 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/restore", "/استرجاع"):
        return ("📥 ابعت ملف النسخة الاحتياطية (yosef-backup.json) وأنا أرجّع كل حاجة.",
                None, None)
    if cmd in ("/backup", "/save"):
        mark_backup(st)
        return ("💾 نسخة احتياطية من كل تقدمك جاهزة.", None, "backup")
    if cmd in ("/subject", "/sub"):
        sid = args[0] if args else ""
        return subject_summary_text(sid, st), subject_summary_kb(sid, st), None
    if cmd in ("/weekstats", "/w"):
        return week_stats_text(st), {"inline_keyboard": [[
            {"text": "📊 إحصائياتي", "callback_data": "p:stats"},
            {"text": "🔙 رجوع", "callback_data": "home"}]]}, None
    if cmd in ("/today", "/now"):
        return today_text(st), today_kb(st), None
    if cmd in ("/sprint", "/before"):
        return handle_callback("p:sprint")
    if cmd == "/notes":
        if args and args[0].strip().lower() in ("all", "الكل"):
            return notes_text(st), {"inline_keyboard": [[{"text": "🔙 رجوع", "callback_data": "home"}]]}, None
        return (notes_digest_text(args[0].strip() if args else None, st),
                {"inline_keyboard": [[{"text": "🔎 بحث في الملاحظات", "callback_data": "p:notesearch"},
                                      {"text": "🔙 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/weekplan", "/week"):
        return week_plan_text(st), {"inline_keyboard": [[
            {"text": "📅 خطة النهارده", "callback_data": "p:plan"},
            {"text": "🔙 رجوع", "callback_data": "home"}]]}, None
    if cmd in ("/report", "/share"):
        path = os.path.join(DATA_DIR, "yosef_report.png")
        if report_png(path):
            return "📤 تقريرك جاهز.", None, ("report", path)
        return stats_text(st), None, None
    if cmd == "/focus":
        if args:
            first = args[0].strip()
            if section(first):
                minutes = 25
                if len(args) > 1:
                    try:
                        minutes = int(args[1])
                    except ValueError:
                        minutes = 25
                ok, msg, _f = focus_start_subject(first, minutes, st)
                return (msg, focus_kb(), None)
            ok, msg = focus_start_custom(first)
            return (msg, focus_kb(), None)
        return (focus_text(), focus_kb(), None)
    if cmd in ("/wgoal", "/هدف_الأسبوع_دقايق"):
        if args:
            ok, msg = set_week_focus_goal(args[0], st)
            return (msg, {"inline_keyboard": [[{"text": "⏱ تركيزي", "callback_data": "p:focuslog"}]]}, None)
        return (week_focus_text(st), {"inline_keyboard": [[
            {"text": "⏱ ابدأ جلسة", "callback_data": "p:focus"}]]}, None)
    if cmd in ("/help", "/أوامر", "/commands"):
        if args:
            return (help_search(" ".join(args), st), {"inline_keyboard": [[
                {"text": "🔙 رجوع", "callback_data": "home"}]]}, None)
        return (help_text(st), {"inline_keyboard": [[
            {"text": "📅 خطة النهارده", "callback_data": "p:plan"},
            {"text": "🔙 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/streakgoal", "/هدف_سلسلتي"):
        if args:
            ok, msg = set_streak_goal(args[0], st)
            st = load()
            if not ok:
                return msg, None, None
            return msg + "\n\n" + streakgoal_text(st), None, None
        return (streakgoal_text(st), {"inline_keyboard": [[
            {"text": "🔙 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/hardgoal", "/هدف_الصعب"):
        if not args:
            return (hard_goal_text(st), {"inline_keyboard": [[
                {"text": "🔙 رجوع", "callback_data": "home"}]]}, None)
        ok, msg = set_hard_goal(args[0], st)
        st = load()
        if not ok:
            return msg, None, None
        return msg + "\n\n" + hard_goal_text(st), {"inline_keyboard": [[
            {"text": "🔙 رجوع", "callback_data": "home"}]]}, None
    if cmd in ("/weaknotes", "/موادي_الضعيفة"):
        return (weak_notes_text(st), {"inline_keyboard": [[
            {"text": "🔙 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/sleep", "/نومي"):
        if not args:
            return (sleep_text(st), {"inline_keyboard": [[
                {"text": "🔙 رجوع", "callback_data": "home"}]]}, None)
        ok, msg = add_sleep(args[0], st=st)
        st = load()
        if not ok:
            return msg, None, None
        return msg + chr(10) + chr(10) + sleep_text(st), {"inline_keyboard": [[
            {"text": "🔙 رجوع", "callback_data": "home"}]]}, None
    if cmd in ("/mbstreak", "/سلسلة_الغلطات"):
        return (mb_streak_text(st), {"inline_keyboard": [[
            {"text": "🧾 بنك الغلطات", "callback_data": "home"},
            {"text": "🔙 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/startnow", "/ابدأ_إيه_دلوقتي"):
        return (start_now_text(st), {"inline_keyboard": [[
            {"text": "⏱ ابدأ جلسة", "callback_data": "p:focus"},
            {"text": "📅 خطة النهارده", "callback_data": "p:plan"}]]}, None)
    if cmd in ("/sleepday", "/نومي_حسب_اليوم"):
        return (sleep_day_text(st), {"inline_keyboard": [[
            {"text": "😴 سجل نومك", "callback_data": "home"},
            {"text": "🔙 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/mbnote", "/ملاحظة_على_غلطة"):
        if len(args) < 2:
            return ("اكتب رقم الغلطة والملاحظة: <code>/mbnote 1 راجع قاعدة كذا</code>",
                    {"inline_keyboard": [[{"text": "🧾 بنك الغلطات",
                                           "callback_data": "home"}]]}, None)
        ok, msg = add_bank_note(args[0], " ".join(args[1:]), st=st)
        st = load()
        if not ok:
            return msg, None, None
        return msg + chr(10) + chr(10) + mistake_bank_text(st), {"inline_keyboard": [[
            {"text": "🔙 رجوع", "callback_data": "home"}]]}, None
    if cmd in ("/moodday", "/طاقتي_حسب_اليوم"):
        return (mood_day_text(st), {"inline_keyboard": [[
            {"text": "🔋 سجل طاقتك", "callback_data": "home"},
            {"text": "🔙 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/notestop", "/أحسن_ملاحظاتي"):
        return (notes_top_text(st), {"inline_keyboard": [[
            {"text": "🔁 راجع ملاحظاتي", "callback_data": "p:flash"},
            {"text": "🔙 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/variety", "/تنويع_موادي"):
        return (variety_text(st), {"inline_keyboard": [[
            {"text": "📅 خطة النهارده", "callback_data": "p:plan"},
            {"text": "🔙 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/hardmix", "/الصعب_لكل_مادة"):
        return (hard_mix_text(st), {"inline_keyboard": [[
            {"text": "🔥 الصعب", "callback_data": "p:hard"},
            {"text": "🔙 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/planload", "/وقت_خطتي"):
        return (plan_load_text(st), {"inline_keyboard": [[
            {"text": "📅 خطة النهارده", "callback_data": "p:plan"},
            {"text": "⏱ ابدأ جلسة", "callback_data": "p:focus"}]]}, None)
    if cmd in ("/examload", "/حمل_الامتحانات"):
        return (exam_load_text(st), {"inline_keyboard": [[
            {"text": "📝 امتحاناتي", "callback_data": "p:exams"},
            {"text": "🔙 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/distractwin", "/مشتتاتي_أسبوعيًا"):
        return (distract_week_text(st), {"inline_keyboard": [[
            {"text": "📵 سجل مشتت", "callback_data": "home"},
            {"text": "🔙 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/topicsmix", "/مواضيعي_لكل_مادة"):
        return (topics_mix_text(st), {"inline_keyboard": [[
            {"text": "🗂 كل مواضيعي", "callback_data": "home"},
            {"text": "🔙 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/resulttrend", "/اتجاه_نتايجي"):
        return (result_trend_text(st), {"inline_keyboard": [[
            {"text": "📝 كل النتايج", "callback_data": "home"},
            {"text": "🔙 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/missreasonweek", "/أسباب_غلطي_أسبوعيًا"):
        return (miss_reason_week_text(st), {"inline_keyboard": [[
            {"text": "🧾 غلطاتي", "callback_data": "home"},
            {"text": "🔙 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/sleepmood", "/نومي_وطاقتي"):
        return (sleep_mood_text(st), {"inline_keyboard": [[
            {"text": "🔋 سجل طاقتك", "callback_data": "home"},
            {"text": "🔙 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/stalehard", "/الصعب_المسيب"):
        return (stale_hard_text(st), {"inline_keyboard": [[
            {"text": "🔥 الصعب", "callback_data": "p:hard"},
            {"text": "🔙 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/needscore", "/الدرجة_المطلوبة"):
        return (need_score_text(st), {"inline_keyboard": [[
            {"text": "🎯 أهدافي", "callback_data": "p:grades"},
            {"text": "🔙 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/mbwin", "/غلطاتي_زادت_ولا_اتصلحت"):
        return (mb_window_text(st), {"inline_keyboard": [[
            {"text": "🧾 بنك الغلطات", "callback_data": "home"},
            {"text": "🔙 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/brief", "/بريف_النهارده"):
        return (brief_text(st), {"inline_keyboard": [[
            {"text": "📅 خطة النهارده", "callback_data": "p:plan"},
            {"text": "⏱ ابدأ جلسة", "callback_data": "p:focus"}]]}, None)
    if cmd in ("/reviewstreak", "/سلسلة_المراجعة"):
        return (review_streak_text(st), {"inline_keyboard": [[
            {"text": "🔁 ابدأ المراجعة", "callback_data": "p:flash"},
            {"text": "🔙 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/topicsstale", "/مواضيع_قديمة"):
        return (topics_stale_text(21, st), {"inline_keyboard": [[
            {"text": "🗂 كل مواضيعي", "callback_data": "home"},
            {"text": "🔙 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/sleepdebt", "/دين_النوم"):
        return (sleep_debt_text(st), {"inline_keyboard": [[
            {"text": "😴 سجل نومك", "callback_data": "home"},
            {"text": "🔙 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/gpadrag", "/مين_بينزّل_معدلي"):
        return (gpa_drag_text(st), {"inline_keyboard": [[
            {"text": "🧮 معدلي", "callback_data": "p:gpa"},
            {"text": "🔙 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/moodplan", "/خطة_على_حسب_طاقتي"):
        return (mood_plan_text(st), {"inline_keyboard": [[
            {"text": "📅 خطة النهارده", "callback_data": "p:plan"},
            {"text": "🔙 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/gradesvsresults", "/درجاتي_في_الاتنين"):
        return (grades_vs_results_text(st), {"inline_keyboard": [[
            {"text": "📝 امتحاناتي", "callback_data": "p:exams"},
            {"text": "🔙 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/sleepexam", "/نومي_قبل_الامتحان"):
        return (sleep_exam_text(st), {"inline_keyboard": [[
            {"text": "😴 سجل نومك", "callback_data": "home"},
            {"text": "🔙 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/risksubjects", "/مواد_الخطر"):
        return (risk_subjects_text(st), {"inline_keyboard": [[
            {"text": "📅 خطة النهارده", "callback_data": "p:plan"},
            {"text": "🔙 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/sleeptrend", "/نومي_أسبوعيًا"):
        return (sleep_trend_text(4, st), {"inline_keyboard": [[
            {"text": "🔙 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/sleepgoal", "/هدف_النوم"):
        if not args:
            return (sleep_goal_text(st), {"inline_keyboard": [[
                {"text": "🔙 رجوع", "callback_data": "home"}]]}, None)
        ok, msg = set_sleep_goal(args[0], st=st)
        st = load()
        if not ok:
            return msg, None, None
        return msg + chr(10) + chr(10) + sleep_goal_text(st), {"inline_keyboard": [[
            {"text": "🔙 رجوع", "callback_data": "home"}]]}, None
    if cmd in ("/planpace", "/إيقاع_خطتي"):
        return (plan_pace_text(st), {"inline_keyboard": [[
            {"text": "📅 خطة النهارده", "callback_data": "p:plan"},
            {"text": "🔙 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/topicplan", "/خطة_المواضيع"):
        return (topic_plan_text(7, st), {"inline_keyboard": [[
            {"text": "🔁 ابدأ مراجعة", "callback_data": "p:flash"},
            {"text": "🔙 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/turnover", "/سرعة_الخطة"):
        return (turnover_text(30, st), {"inline_keyboard": [[
            {"text": "📅 خطة النهارده", "callback_data": "p:plan"},
            {"text": "🔙 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/distracttime", "/إمتى_بتتشتت"):
        return (distract_hour_text(30, st), {"inline_keyboard": [[
            {"text": "⏱ ابدأ جلسة", "callback_data": "p:focus"},
            {"text": "🔙 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/examtopics", "/مواضيع_الامتحان"):
        sid = args[0].strip() if args else None
        return (exam_topics_text(sid, st), {"inline_keyboard": [[
            {"text": "📝 امتحاناتي", "callback_data": "p:exams"},
            {"text": "🔙 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/reviewload", "/حمل_المراجعة"):
        return (review_load_text(st), {"inline_keyboard": [[
            {"text": "🔁 ابدأ المراجعة", "callback_data": "p:flash"},
            {"text": "🔙 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/mb", "/بنك_الغلطات"):
        if not args:
            return (mistake_bank_text(st), {"inline_keyboard": [[
                {"text": "🔙 رجوع", "callback_data": "home"}]]}, None)
        if len(args) < 2:
            return ("سجّل غلطة كده: <code>/mb fiqh نسيت ترتيب الخطوات</code>"
                    + chr(10) + "ولما تصلحها: <code>/mbfix 1</code>", None, None)
        sid = args[0].strip()
        ok, msg = add_mistake_item(sid, " ".join(args[1:]), st=st)
        st = load()
        if not ok:
            return msg, None, None
        return msg + chr(10) + chr(10) + mistake_bank_text(st), {"inline_keyboard": [[
            {"text": "🔙 رجوع", "callback_data": "home"}]]}, None
    if cmd in ("/mbfix", "/صلحت_غلطة"):
        if not args:
            return ("اكتب رقم الغلطة من القائمة: <code>/mbfix 1</code>", None, None)
        ok, msg = fix_mistake_item(args[0], st=st)
        st = load()
        if not ok:
            return msg, None, None
        return msg + chr(10) + chr(10) + mistake_bank_text(st), {"inline_keyboard": [[
            {"text": "🔙 رجوع", "callback_data": "home"}]]}, None
    if cmd in ("/delgrade", "/امسح_درجة"):
        if len(args) < 2:
            return ("اكتب المادة ورقم الدرجة: <code>/delgrade fiqh 2</code>"
                    " — الأرقام من <code>/grades</code>", None, None)
        ok, msg = del_grade(args[0], args[1], st=st)
        st = load()
        if not ok:
            return msg, None, None
        return msg + chr(10) + chr(10) + grades_detail_text(args[0], st=st), {
            "inline_keyboard": [[{"text": "🧮 درجاتي", "callback_data": "home"}]]}, None
    if cmd in ("/mbdel", "/امسح_غلطة"):
        if not args:
            return ("اكتب رقم الغلطة من <code>/mb</code>: <code>/mbdel 1</code>", None, None)
        ok, msg = del_mistake_item(args[0], st=st)
        st = load()
        if not ok:
            return msg, None, None
        return msg + chr(10) + chr(10) + mistake_bank_text(st), {"inline_keyboard": [[
            {"text": "🧾 بنك الغلطات", "callback_data": "home"}]]}, None
    if cmd in ("/movefile", "/انقل_ملف"):
        if len(args) < 2:
            return ("اكتب المادة والملف والمادة الجديدة: "
                    "<code>/movefile fiqh::الوضوء alg</code>", None, None)
        ok, msg = move_file(" ".join(args[:-1]), args[-1], st=st)
        st = load()
        if not ok:
            return msg, None, None
        return msg + chr(10) + chr(10) + subjects_board_text(st), {"inline_keyboard": [[
            {"text": "📚 المواد", "callback_data": "home"}]]}, None
    if cmd in ("/renamefile", "/غيّر_اسم_ملف"):
        if not args:
            return ("اكتب: <code>/renamefile fiqh::القديم::الجديد</code>", None, None)
        ok, msg = rename_file(args[0], " ".join(args[1:]) if len(args) > 1 else "", st=st)
        st = load()
        if not ok:
            return msg, None, None
        return msg + chr(10) + chr(10) + subjects_board_text(st), {"inline_keyboard": [[
            {"text": "📚 المواد", "callback_data": "home"}]]}, None
    if cmd in ("/planmove", "/حدد_يوم_ملف"):
        if len(args) < 2:
            return ("اكتب الملف واليوم: <code>/planmove fiqh::الوضوء 2026-12-28</code>"
                    " — أو <code>clear</code> تشيله من الخطة", None, None)
        ok, msg = plan_move(" ".join(args[:-1]), args[-1], st=st)
        st = load()
        if not ok:
            return msg, None, None
        return msg + chr(10) + chr(10) + plan_left_text(st), {"inline_keyboard": [[
            {"text": "📅 خطة النهارده", "callback_data": "p:plan"}]]}, None
    if cmd in ("/gradeset", "/صحح_درجة"):
        if len(args) < 3:
            return ("اكتب المادة ورقم الدرجة والدرجة الصح: "
                    "<code>/gradeset fiqh 2 17/20</code>", None, None)
        ok, msg = edit_grade(args[0], args[1], args[2], st=st)
        st = load()
        if not ok:
            return msg, None, None
        return msg + chr(10) + chr(10) + grades_detail_text(args[0], st=st), {
            "inline_keyboard": [[{"text": "🧮 درجاتي", "callback_data": "home"}]]}, None
    if cmd in ("/resultdel", "/امسح_نتيجة"):
        if len(args) < 2:
            return ("اكتب المادة ورقم النتيجة: <code>/resultdel fiqh 2</code>", None, None)
        ok, msg = del_exam_result(args[0], args[1], st=st)
        st = load()
        if not ok:
            return msg, None, None
        return msg + chr(10) + chr(10) + exam_result_text(args[0], st=st), {
            "inline_keyboard": [[{"text": "📝 نتايحي", "callback_data": "home"}]]}, None
    if cmd in ("/planspread", "/وزّع_خطتي"):
        if len(args) < 2:
            return ("اكتب المادة وعدد الأيام: <code>/planspread fiqh 7</code>", None, None)
        ok, msg = plan_spread(args[0], args[1], st=st)
        st = load()
        if not ok:
            return msg, None, None
        return msg + chr(10) + chr(10) + plan_left_text(st), {"inline_keyboard": [[
            {"text": "📅 خطة النهارده", "callback_data": "p:plan"}]]}, None
    if cmd in ("/planon", "/خطة_يوم"):
        return (plan_on_text(args[0] if args else "", st), {"inline_keyboard": [[
            {"text": "📅 خطة النهارده", "callback_data": "p:plan"},
            {"text": "🔙 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/resultfix", "/صحح_نتيجة"):
        if len(args) < 3:
            return ("اكتب المادة ورقم النتيجة والدرجة الصح: "
                    "<code>/resultfix fiqh 1 18/20</code>", None, None)
        ok, msg = fix_exam_result(args[0], args[1], args[2], st=st)
        st = load()
        if not ok:
            return msg, None, None
        return msg + chr(10) + chr(10) + exam_result_text(args[0], st=st), {
            "inline_keyboard": [[{"text": "📝 نتايحي", "callback_data": "home"}]]}, None
    if cmd in ("/notedel", "/امسح_ملاحظة"):
        if not args:
            return ("اكتب المادة والملف: <code>/notedel fiqh::الوضوء</code>", None, None)
        ok, msg = del_note_file(" ".join(args), st=st)
        st = load()
        if not ok:
            return msg, None, None
        return msg + chr(10) + chr(10) + notes_text(st), {"inline_keyboard": [[
            {"text": "📝 ملاحظاتي", "callback_data": "p:notes"}]]}, None
    if cmd in ("/examdel", "/امسح_امتحان"):
        if not args:
            return ("اكتب المادة: <code>/examdel fiqh</code>", None, None)
        ok, msg = clear_exam(args[0], st=st)
        st = load()
        if not ok:
            return msg, None, None
        return msg + chr(10) + chr(10) + exams_text(st), {"inline_keyboard": [[
            {"text": "📅 امتحاناتي", "callback_data": "home"}]]}, None
    if cmd in ("/targetclear", "/امسح_هدف"):
        if not args:
            return ("اكتب المادة: <code>/targetclear fiqh</code>", None, None)
        ok, msg = clear_target(args[0], st=st)
        st = load()
        if not ok:
            return msg, None, None
        return msg + chr(10) + chr(10) + targets_text(st), {"inline_keyboard": [[
            {"text": "🎯 أهدافي", "callback_data": "home"}]]}, None
    if cmd in ("/hardmark", "/علّم_صعب"):
        if not args:
            return ("اكتب المادة والملف: <code>/hardmark fiqh::الوضوء</code>", None, None)
        state, msg = hard_mark(" ".join(args), st=st)
        st = load()
        if state is None:
            return msg, None, None
        text, kb = hard_text(st)
        return msg + chr(10) + chr(10) + text, kb, None
    if cmd in ("/gradesimport", "/درجات_بالجملة"):
        if len(args) < 2:
            return ("اكتب المادة والدرجات: "
                    "<code>/gradesimport fiqh 18/20, 15/20, 12/20</code>", None, None)
        ok, msg = import_grades(args[0], " ".join(args[1:]), st=st)
        st = load()
        if not ok:
            return msg, None, None
        return msg + chr(10) + chr(10) + grades_detail_text(args[0], st=st), {
            "inline_keyboard": [[{"text": "🧮 درجاتي", "callback_data": "home"}]]}, None
    if cmd in ("/addmany", "/ملفات_بالجملة"):
        if len(args) < 2:
            return ("اكتب المادة والملفات: <code>/addmany fiqh الوضوء, الصلاة</code>",
                    None, None)
        ok, msg = add_many_items(args[0], " ".join(args[1:]), st=st)
        st = load()
        if not ok:
            return msg, None, None
        return msg + chr(10) + chr(10) + subjects_board_text(st), {"inline_keyboard": [[
            {"text": "📚 المواد", "callback_data": "home"}]]}, None
    if cmd in ("/mbimport", "/غلطات_بالجملة"):
        if len(args) < 2:
            return ("اكتب المادة والغلطات: "
                    "<code>/mbimport fiqh نسيت الترتيب, غلطت في الإشارة</code>", None, None)
        ok, msg = import_mistakes(args[0], " ".join(args[1:]), st=st)
        st = load()
        if not ok:
            return msg, None, None
        return msg + chr(10) + chr(10) + mistake_bank_text(st), {"inline_keyboard": [[
            {"text": "🧾 بنك الغلطات", "callback_data": "home"}]]}, None
    if cmd in ("/targetsimport", "/أهداف_بالجملة"):
        if not args:
            return ("اكتب المادة والنسبة: <code>/targetsimport fiqh 90, alg 85</code>",
                    None, None)
        ok, msg = import_targets(" ".join(args), st=st)
        st = load()
        if not ok:
            return msg, None, None
        return msg + chr(10) + chr(10) + targets_text(st), {"inline_keyboard": [[
            {"text": "🎯 أهدافي", "callback_data": "home"}]]}, None
    if cmd in ("/resultimport", "/نتايج_بالجملة"):
        if len(args) < 2:
            return ("اكتب المادة والنتايج: "
                    "<code>/resultimport fiqh 18/20, 15/20</code>", None, None)
        ok, msg = import_results(args[0], " ".join(args[1:]), st=st)
        st = load()
        if not ok:
            return msg, None, None
        return msg + chr(10) + chr(10) + exam_result_text(args[0], st=st), {
            "inline_keyboard": [[{"text": "📝 نتايحي", "callback_data": "home"}]]}, None
    if cmd in ("/mbwhy", "/سبب_الغلطات"):
        if len(args) < 2:
            return ("اكتب أرقام الغلطات والسبب: <code>/mbwhy 1,2 نسيان</code>", None, None)
        ok, msg = set_miss_reason_bulk(args[0], " ".join(args[1:]), st=st)
        st = load()
        if not ok:
            return msg, None, None
        return msg + chr(10) + chr(10) + mistake_bank_text(st), {"inline_keyboard": [[
            {"text": "🧾 بنك الغلطات", "callback_data": "home"}]]}, None
    if cmd in ("/gradesclear", "/صفّر_درجات"):
        if not args:
            return ("اكتب المادة: <code>/gradesclear fiqh</code> — وهيسألك تأكيد.", None, None)
        ok, msg = clear_grades(args[0], args[1] if len(args) > 1 else "", st=st)
        st = load()
        if not ok:
            return msg, None, None
        return msg + chr(10) + chr(10) + grades_detail_text(args[0], st=st), {
            "inline_keyboard": [[{"text": "🧮 درجاتي", "callback_data": "home"}]]}, None
    if cmd in ("/sessiondel", "/امسح_جلسة"):
        if not args:
            return ("اكتب رقم الجلسة من <code>/sessions</code>: <code>/sessiondel 1</code>",
                    None, None)
        ok, msg = del_session(args[0], st=st)
        st = load()
        if not ok:
            return msg, None, None
        text, kb = sessions_text(st)
        return msg + chr(10) + chr(10) + text, kb, None
    if cmd in ("/mbfixall", "/اقفل_غلطات_مادة"):
        if not args:
            return ("اكتب المادة: <code>/mbfixall fiqh</code> — وهيسألك تأكيد.", None, None)
        ok, msg = fix_all_mistakes(args[0], args[1] if len(args) > 1 else "", st=st)
        st = load()
        if not ok:
            return msg, None, None
        return msg + chr(10) + chr(10) + mistake_bank_text(st), {"inline_keyboard": [[
            {"text": "🧾 بنك الغلطات", "callback_data": "home"}]]}, None
    if cmd in ("/examsimport", "/امتحانات_بالجملة"):
        if not args:
            return ("اكتب المادة والتاريخ: <code>/examsimport fiqh 2026-12-28, alg 2027-01-05</code>",
                    None, None)
        ok, msg = import_exams(" ".join(args), st=st)
        st = load()
        if not ok:
            return msg, None, None
        return msg + chr(10) + chr(10) + exams_text(st), {"inline_keyboard": [[
            {"text": "📅 امتحاناتي", "callback_data": "home"}]]}, None
    if cmd in ("/health", "/فحص"):
        return (health_text(st), {"inline_keyboard": [[
            {"text": "🔙 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/statefix", "/نضّف_الحالة"):
        return (state_fix_text(st), {"inline_keyboard": [[
            {"text": "🔙 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/remindersimport", "/تذكيرات_بالجملة"):
        if not args:
            return ("اكتب الوقت والمادة: "
                    "<code>/remindersimport 18:30 فقه, 20:00 جبر</code>", None, None)
        ok, msg = import_reminders(" ".join(args), st=st)
        st = load()
        if not ok:
            return msg, None, None
        return msg + chr(10) + chr(10) + reminders_text(st), {"inline_keyboard": [[
            {"text": "⏰ تذكيراتي", "callback_data": "home"}]]}, None
    if cmd in ("/planclear", "/فرّغ_الخطة"):
        ok, msg = clear_plan(args[0] if args else "", st=st)
        st = load()
        if not ok:
            return msg, None, None
        return msg + chr(10) + chr(10) + plan_left_text(st), {"inline_keyboard": [[
            {"text": "📅 خطة النهارده", "callback_data": "p:plan"}]]}, None
    if cmd in ("/backupcheck", "/فحص_النسخة"):
        return (backup_check_text(st), {"inline_keyboard": [[
            {"text": "💾 اعمل نسخة", "callback_data": "home"},
            {"text": "🔙 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/pause", "/إيقاف_مؤقت"):
        if not args:
            return (pause_text(st), {"inline_keyboard": [[
                {"text": "🔙 رجوع", "callback_data": "home"}]]}, None)
        ok, msg = set_pause(args[0], st=st)
        if not ok:
            return msg, None, None
        return msg + chr(10) + chr(10) + pause_text(load()), {"inline_keyboard": [[
            {"text": "🔙 رجوع", "callback_data": "home"}]]}, None
    if cmd in ("/planauto", "/خطة_تلقائية"):
        ok, msg = plan_auto(args[0] if args else 14, st=st)
        st = load()
        if not ok:
            return msg, None, None
        return msg + chr(10) + chr(10) + plan_left_text(st), {"inline_keyboard": [[
            {"text": "📅 خطة النهارده", "callback_data": "p:plan"}]]}, None
    if cmd in ("/hardauto", "/صعب_تلقائي"):
        ok, msg = hard_from_misses(60, args[0] if args else "", st=st)
        st = load()
        if not ok:
            return msg, None, None
        text, kb = hard_text(st)
        return msg + chr(10) + chr(10) + text, kb, None
    if cmd in ("/logminutes", "/سجل_دقايق"):
        if not args:
            return ("اكتب الدقايق: <code>/logminutes 30</code> أو "
                    "<code>/logminutes 30 fiqh::الوضوء</code>", None, None)
        ok, msg = log_minutes(args[0], " ".join(args[1:]), st=st)
        st = load()
        if not ok:
            return msg, None, None
        return msg + chr(10) + chr(10) + focus_log_text(st), {"inline_keyboard": [[
            {"text": "⏱ جلساتي", "callback_data": "p:focus"}]]}, None
    if cmd in ("/mbfrommiss", "/غلطة_من_السجل"):
        if not args:
            return ("اكتب رقم الغلطة من <code>/miss</code>: <code>/mbfrommiss 1</code>",
                    None, None)
        ok, msg = mb_from_miss(args[0], 60, st=st)
        st = load()
        if not ok:
            return msg, None, None
        return msg + chr(10) + chr(10) + mistake_bank_text(st), {"inline_keyboard": [[
            {"text": "🧾 بنك الغلطات", "callback_data": "home"}]]}, None
    if cmd in ("/focusnext", "/جلسة_على_الجاي"):
        ok, msg = focus_next(args[0] if args else 25, st=st)
        if not ok:
            return msg, None, None
        return msg + chr(10) + chr(10) + focus_text(), {"inline_keyboard": [[
            {"text": "✅ خلصت", "callback_data": "p:focus:done"},
            {"text": "⏱ حالة الجلسة", "callback_data": "p:focus"}]]}, None
    if cmd in ("/examminutes", "/دقايق_الامتحان"):
        return (exam_minutes_text(st), {"inline_keyboard": [[
            {"text": "⏱ ابدأ جلسة", "callback_data": "p:focus"},
            {"text": "🔙 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/weekkickoff", "/بداية_الأسبوع"):
        return (week_kickoff(st), {"inline_keyboard": [[
            {"text": "▶️ ابدأ", "callback_data": "p:focus"},
            {"text": "📅 خطة النهارده", "callback_data": "p:plan"}]]}, None)
    if cmd in ("/minutesby", "/دقايق_موادي"):
        days = 7
        if args and str(args[0]).isdigit():
            days = max(1, min(60, int(args[0])))
        return (subject_minutes_text(days, st), {"inline_keyboard": [[
            {"text": "⏱ جلساتي", "callback_data": "p:focuslog"},
            {"text": "🔙 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/learned", "/خلاصة_الجلسة"):
        if not args:
            return ("اكتب الخلاصة: <code>/learned فهمت الفرق بين كذا وكذا</code>", None, None)
        ok, msg = learned_from_session(" ".join(args), st=st)
        st = load()
        if not ok:
            return msg, None, None
        return msg + chr(10) + chr(10) + notes_text(st), {"inline_keyboard": [[
            {"text": "📝 ملاحظاتي", "callback_data": "p:notes"}]]}, None
    if cmd in ("/filecard", "/كارت_ملف"):
        if not args:
            return ("اكتب المادة والملف: <code>/filecard fiqh::الوضوء</code>", None, None)
        return (file_card_text(" ".join(args), st), {"inline_keyboard": [[
            {"text": "⏱ ابدأ جلسة", "callback_data": "p:focus"},
            {"text": "🔙 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/topics", "/مواضيعي"):
        if not args:
            return (topics_text(st), {"inline_keyboard": [[
                {"text": "🔙 رجوع", "callback_data": "home"}]]}, None)
        if len(args) < 3:
            return ("سجّل ثقتك في موضوع كده: <code>/topics fiqh الوضوء 2</code>"
                    + chr(10) + "الرقم من ١ (ضعيف) لـ٥ (متقن).", None, None)
        sid = args[0].strip()
        conf = args[-1]
        title = " ".join(args[1:-1]).strip()
        ok, msg = add_topic(sid, title, conf, st=st)
        st = load()
        if not ok:
            return msg, None, None
        return msg + chr(10) + chr(10) + topics_text(st), {"inline_keyboard": [[
            {"text": "🔙 رجوع", "callback_data": "home"}]]}, None
    if cmd in ("/missdays", "/غلطاتي_يوميًا"):
        return (miss_days_text(14, st), {"inline_keyboard": [[
            {"text": "🔙 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/targettime", "/هدفي_والوقت"):
        return (target_time_text(st), {"inline_keyboard": [[
            {"text": "🔙 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/resulttarget", "/نتايجي_وأهدافي"):
        return (result_target_text(st), {"inline_keyboard": [[
            {"text": "🔙 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/focustrend", "/تركيزي_أسبوعيًا"):
        return (focus_trend_text(4, st), {"inline_keyboard": [[
            {"text": "🔙 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/results", "/نتايجي"):
        return (all_results_text(st), {"inline_keyboard": [[
            {"text": "🔙 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/plancheck", "/خطتي_والامتحانات"):
        return (plan_conflict_text(st), {"inline_keyboard": [[
            {"text": "🔙 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/reviewall", "/طابور_المراجعة"):
        return (review_all_text(st), {"inline_keyboard": [[
            {"text": "🔙 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/misshard", "/صعبي_وغلطت"):
        return (miss_hard_text(st), {"inline_keyboard": [[
            {"text": "🔙 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/missage", "/عمر_أخطائي"):
        return (miss_age_text(st), {"inline_keyboard": [[
            {"text": "🔙 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/gradestale", "/درجاتي_القديمة"):
        return (grade_stale_text(30, st), {"inline_keyboard": [[
            {"text": "🔙 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/planreal", "/خطتي_واقعية"):
        return (plan_real_text(7, st), {"inline_keyboard": [[
            {"text": "🔙 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/gradetrend", "/اتجاه_درجاتي"):
        return (grade_trend_text(st), {"inline_keyboard": [[
            {"text": "🔙 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/hardnotes", "/صعبي_من_غير_ملاحظة"):
        return (hard_notes_text(st), {"inline_keyboard": [[
            {"text": "🔙 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/moodwhy", "/سبب_طاقتي"):
        if not args:
            return (mood_why_text(30, st), {"inline_keyboard": [[
                {"text": "🔙 رجوع", "callback_data": "home"}]]}, None)
        ok, msg = set_mood_why(" ".join(args), st)
        st = load()
        if not ok:
            return msg, None, None
        return msg + "\n\n" + mood_why_text(30, st), {"inline_keyboard": [[
            {"text": "🔙 رجوع", "callback_data": "home"}]]}, None
    if cmd in ("/notesweek", "/مراجعة_ملاحظاتي"):
        return (notes_week_text(7, st), {"inline_keyboard": [[
            {"text": "🔙 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/reviewmiss", "/راجع_غلطاتي"):
        return (review_miss_text(st), {"inline_keyboard": [[
            {"text": "🔙 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/subjectrank", "/ترتيب_موادي"):
        return (subject_rank_text(st), {"inline_keyboard": [[
            {"text": "🔙 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/sessionsdaily", "/جلساتي_يوم_بيوم"):
        return (sessions_daily_text(7, st), {"inline_keyboard": [[
            {"text": "🔙 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/moodtrend", "/اتجاه_طاقتي"):
        return (mood_trend_text(4, st), {"inline_keyboard": [[
            {"text": "🔙 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/focusgap", "/آخر_جلسة"):
        return (focus_gap_text(st), {"inline_keyboard": [[
            {"text": "🔙 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/examnotes", "/ملاحظات_الامتحان"):
        sid = args[0] if args else None
        return (exam_notes_text(sid, st), {"inline_keyboard": [[
            {"text": "🔙 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/gradeweek", "/درجاتي_الأسبوع"):
        return (grade_week_text(st), {"inline_keyboard": [[
            {"text": "🔙 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/missnotes", "/غلطاتي_من_غير_ملاحظة"):
        return (miss_notes_text(st), {"inline_keyboard": [[
            {"text": "🔙 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/notecover", "/تغطية_ملاحظاتي"):
        return (note_cover_text(st), {"inline_keyboard": [[
            {"text": "🔙 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/missfile", "/أخطاء_ملفاتي"):
        sid = args[0] if args else None
        return (miss_by_file_text(sid, 60, st), {"inline_keyboard": [[
            {"text": "🔙 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/hardweek", "/صعبي_الأسبوع"):
        return (hard_week_text(7, st), {"inline_keyboard": [[
            {"text": "🔙 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/graderecent", "/آخر_درجاتي"):
        return (grade_recent_text(7, st), {"inline_keyboard": [[
            {"text": "🔙 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/planfix", "/رتّب_خطتي"):
        return (plan_fix_text(st), {"inline_keyboard": [[
            {"text": "🔙 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/sessionstats", "/جلساتي"):
        days = 30
        if args and str(args[0]).isdigit():
            days = max(1, min(365, int(args[0])))
        return (session_stats_text(days, st), {"inline_keyboard": [[
            {"text": "🔙 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/targetalert", "/أهدافي_واقعيًا"):
        return (target_alert_text(st), {"inline_keyboard": [[
            {"text": "🔙 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/recap", "/ملخص_أسبوعي"):
        days = 7
        if args and str(args[0]).isdigit():
            days = max(1, min(60, int(args[0])))
        return (recap_text(days, st), {"inline_keyboard": [[
            {"text": "🔙 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/missweek", "/أخطائي_أسبوعيًا"):
        return (miss_week_text(7, st), {"inline_keyboard": [[
            {"text": "🔙 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/examorder", "/ترتيب_الامتحان"):
        return (exam_order_text(st), {"inline_keyboard": [[
            {"text": "🔙 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/missplan", "/خطة_الأخطاء"):
        return (miss_plan_text(30, st), {"inline_keyboard": [[
            {"text": "🔙 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/gradedrop", "/نزول_درجات"):
        return (gradedrop_text(st), {"inline_keyboard": [[
            {"text": "🔙 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/energy", "/طاقتي_وأدائي"):
        return (energy_text(st), {"inline_keyboard": [[
            {"text": "🔙 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/distract", "/مشتت"):
        if not args:
            return (distraction_text(7, st), {"inline_keyboard": [[
                {"text": "🔙 رجوع", "callback_data": "home"}]]}, None)
        what = args[0]
        minutes = args[1] if len(args) > 1 else 0
        ok, msg = add_distraction(what, minutes, st)
        st = load()
        if not ok:
            return msg, None, None
        return msg + "\n\n" + distraction_text(7, st), {"inline_keyboard": [[
            {"text": "🔙 رجوع", "callback_data": "home"}]]}, None
    if cmd in ("/distractstats", "/مشتتاتي"):
        days = 7
        if args and str(args[0]).isdigit():
            days = max(1, min(90, int(args[0])))
        return (distraction_text(days, st), {"inline_keyboard": [[
            {"text": "🔙 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/miss", "/غلطة"):
        if len(args) < 2:
            return ("سجّل غلطة وسببها: <code>/miss fiqh غفلة</code>\n"
                    "الأسباب: غفلة · مش فاهم · نسيان · قراءة السؤال · وقت"), None, None
        why, fname = _split_miss_args(" ".join(args[1:]))
        ok, msg = add_miss(args[0], why, fname, st)
        st = load()
        if not ok:
            return msg, None, None
        return msg + "\n\n" + miss_text(args[0], 30, st), {"inline_keyboard": [[
            {"text": "🔙 رجوع", "callback_data": "home"}]]}, None
    if cmd in ("/missstats", "/أسباب_أخطائي"):
        sid = args[0] if args else None
        days = 30
        if len(args) > 1 and str(args[1]).isdigit():
            days = max(1, min(365, int(args[1])))
        return (miss_text(sid, days, st), {"inline_keyboard": [[
            {"text": "🔙 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/recall", "/استرجاع"):
        return (recall_text(st), {"inline_keyboard": [[
            {"text": "🔙 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/efficiency", "/كفاءة_وقتي"):
        return (efficiency_text(30, st), {"inline_keyboard": [[
            {"text": "⏱ ابدأ جلسة", "callback_data": "p:focus"},
            {"text": "🔙 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/break", "/راحة"):
        return (break_text(st), {"inline_keyboard": [[
            {"text": "⏱ جلسة جديدة", "callback_data": "p:focus"},
            {"text": "🔙 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/hoursplan", "/ساعاتي_على_اليوم"):
        return (hoursplan_text(st), {"inline_keyboard": [[
            {"text": "📊 آخر ٧ أيام", "callback_data": "p:weekstats"},
            {"text": "🔙 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/settings", "/تنبيهاتي"):
        return settings_text(st), settings_kb(st), None
    if cmd in ("/itemhistory", "/تاريخ_ملفاتي"):
        if not args:
            return ("اكتب كود المادة: <code>/itemhistory fiqh</code>\nالمواد: /board",
                    None, None)
        return (item_history_text(args[0].strip(), st),
                {"inline_keyboard": [[{"text": "📚 المواد", "callback_data": "p:board"},
                                      {"text": "🔙 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/night", "/قبل_النوم"):
        return (night_text(st), {"inline_keyboard": [[
            {"text": "🔁 راجع دلوقتي", "callback_data": "p:review"},
            {"text": "🃏 البطاقات", "callback_data": "p:flash"}],
            [{"text": "🔙 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/reflect", "/تأملي"):
        if args:
            ok, msg = set_reflection(" ".join(args), st)
            if not ok:
                return msg, None, None
            st = load()
            return msg + "\n\n" + reflect_text(st), None, None
        return (reflect_text(st), {"inline_keyboard": [[
            {"text": "🔙 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/reviewweek", "/مراجعة_الأسبوع"):
        return (reviewweek_text(7, st), {"inline_keyboard": [[
            {"text": "🔁 راجع دلوقتي", "callback_data": "p:review"},
            {"text": "🔙 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/focusstreak", "/سلسلة_تركيزي"):
        return (focusstreak_text(st), {"inline_keyboard": [[
            {"text": "⏱ ابدأ جلسة", "callback_data": "p:focus"},
            {"text": "🔙 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/missingnotes", "/ملفات_من_غير_ملاحظات"):
        return (missing_notes_text(st), {"inline_keyboard": [[
            {"text": "📝 ملاحظاتي", "callback_data": "p:notes"},
            {"text": "🔙 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/planhit", "/تنفيذ_هدفي"):
        return (planhit_text(14, st), {"inline_keyboard": [[
            {"text": "📅 خطة النهارده", "callback_data": "p:plan"},
            {"text": "🔙 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/notesstale", "/ملاحظات_محتاجة"):
        return (stale_notes_text(30, st), {"inline_keyboard": [[
            {"text": "🔁 راجع ملاحظاتي", "callback_data": "p:notesrev"},
            {"text": "🔙 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/examready", "/جاهزيتي"):
        return (exam_ready_text(st), {"inline_keyboard": [[
            {"text": "📝 امتحاناتي", "callback_data": "p:exams"},
            {"text": "🔙 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/goals", "/أهدافي"):
        return (goals_text(st), {"inline_keyboard": [[
            {"text": "📅 خطة النهارده", "callback_data": "p:plan"},
            {"text": "🔙 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/consistency", "/انتظامي"):
        return (consistency_text(st), {"inline_keyboard": [[
            {"text": "📈 آخر ٧ أيام", "callback_data": "p:weekstats"},
            {"text": "🔙 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/examcheck", "/امتحانات_عدت"):
        return examcheck_text(st), examcheck_kb(st), None
    if cmd in ("/mood", "/طاقتي"):
        if args:
            ok, msg = set_mood(args[0], st)
            st = load()
            if not ok:
                return msg, mood_kb(), None
            return msg + "\n\n" + mood_text(st), mood_kb(), None
        return mood_text(st), mood_kb(), None
    if cmd in ("/focusplan", "/خطة_تركيزي"):
        return (focus_plan_text(st), {"inline_keyboard": [[
            {"text": "⏱ ابدأ جلسة", "callback_data": "p:focus"},
            {"text": "🔙 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/plantime", "/خطة_بوقت"):
        return (plan_time_text(st), {"inline_keyboard": [[
            {"text": "📅 خطة النهارده", "callback_data": "p:plan"},
            {"text": "🔙 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/gradehistory", "/تاريخ_درجاتي"):
        if not args:
            return ("اكتب اسم المادة: <code>/gradehistory fiqh</code>\n"
                    "المواد: /board", None, None)
        return (grade_history_text(args[0].strip(), st),
                {"inline_keyboard": [[{"text": "🧮 درجاتي", "callback_data": "p:grades"},
                                      {"text": "🔙 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/gradetypes", "/أنواع_امتحاناتي"):
        return (grade_types_text(st),
                {"inline_keyboard": [[{"text": "🧮 درجاتي", "callback_data": "p:grades"},
                                      {"text": "🔙 رجوع", "callback_data": "home"}]]}, None)
    if cmd == "/whatif":
        if len(args) >= 2:
            return (whatif_text(args[0], args[1], st),
                    {"inline_keyboard": [[{"text": "🎯 أهدافي", "callback_data": "p:targets"},
                                          {"text": "🔙 رجوع", "callback_data": "home"}]]}, None)
        return (whatif_text(st=st),
                {"inline_keyboard": [[{"text": "🎯 أهدافي", "callback_data": "p:targets"},
                                      {"text": "🔙 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/planleft", "/متأخرات_الخطة"):
        return (plan_left_text(st), {"inline_keyboard": [[
            {"text": "📅 خطة النهارده", "callback_data": "p:plan"},
            {"text": "🔙 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/flash", "/بطاقاتي"):
        text, kb = flash_text(st)
        return text, kb, None
    if cmd in ("/wfiles", "/هدف_الملفات"):
        if args:
            ok, msg = set_files_week_goal(args[0], st)
            st = load()
            return msg + "\n\n" + files_week_text(st), None, None
        return (files_week_text(st), {"inline_keyboard": [[
            {"text": "🎯 حدد هدف", "callback_data": "p:wfiles"},
            {"text": "🔙 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/records", "/أرقامي"):
        return (records_text(st), {"inline_keyboard": [[
            {"text": "⏱ ابدأ جلسة", "callback_data": "p:focus"},
            {"text": "🔙 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/projection", "/متوقع_مجموعي"):
        return (projection_text(st), {"inline_keyboard": [[
            {"text": "🎯 درجاتي وهدفي", "callback_data": "p:gpa"},
            {"text": "🔙 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/bestday", "/أفضل_يوم"):
        return (bestday_text(st), {"inline_keyboard": [[
            {"text": "🗓 خريطة نشاطي", "callback_data": "p:stats"},
            {"text": "🔙 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/summary", "/ملف_إنجازي"):
        return (summary_text(st), {"inline_keyboard": [[
            {"text": "📊 تقرير الشهر", "callback_data": "p:month"},
            {"text": "🔙 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/quality", "/جودة_مذاكرتي"):
        return (quality_report_text(st), {"inline_keyboard": [[
            {"text": "🔁 مراجعة", "callback_data": "p:review"},
            {"text": "🔙 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/delta", "/تقدمي_الأسبوع"):
        return (week_delta_text(st), {"inline_keyboard": [[
            {"text": "⚖️ مقارنة الأسبوعين", "callback_data": "p:twoweeks"},
            {"text": "🔙 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/notesreview", "/راجع_ملاحظاتي"):
        if args and args[0].strip().lower() in ("done", "خلصت", "تم"):
            return (notes_review_done(st), {"inline_keyboard": [[
                {"text": "🗂 كمان ٣", "callback_data": "p:notesrev"},
                {"text": "🔙 رجوع", "callback_data": "home"}]]}, None)
        _picked, text = notes_review(st)
        return (text, {"inline_keyboard": [[
            {"text": "✅ راجعتها", "callback_data": "p:notesrevdone"},
            {"text": "🗒 ملاحظاتي", "callback_data": "p:notesearch"}]]}, None)
    if cmd in ("/speed", "/سرعتي"):
        return (speed_text(st), {"inline_keyboard": [[
            {"text": "📚 لوحة المواد", "callback_data": "p:board"},
            {"text": "🔙 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/focustats", "/تركيزي_لكل_مادة"):
        return (focustats_text(30, st), {"inline_keyboard": [[
            {"text": "⏱ ابدأ جلسة", "callback_data": "p:focus"},
            {"text": "🔙 رجوع", "callback_data": "home"}]]}, None)
    if cmd == "/remind":
        if args and args[0].lower() == "add":
            if len(args) < 3:
                return ("اكتب كده: /remind add 18:30 فقه\n"
                        "أو بأيام محددة: /remind add 18:30 فقه sun,tue", None, None)
            days, _derr = ([], None)
            body_args = list(args[2:])
            if len(body_args) >= 2:
                maybe, err = parse_days(body_args[-1])
                if not err and maybe is not None:
                    days = maybe
                    body_args = body_args[:-1]
            ok, msg = add_reminder(" ".join(body_args), args[1], st, days=days)
            return (msg, {"inline_keyboard": [[{"text": "⏰ تذكيراتي", "callback_data": "p:reminders"},
                                               {"text": "🔙 رجوع", "callback_data": "home"}]]}, None)
        if args and args[0].lower() in ("list", "ls"):
            return (reminders_text(st), {"inline_keyboard": [[
                {"text": "🔙 رجوع", "callback_data": "home"}]]}, None)
        if args and args[0].lower() == "days":
            if len(args) < 3:
                return ("اكتب كده: /remind days 1 sun,wed\n"
                        "أو كل يوم: /remind days 1 daily", None, None)
            ok, msg = set_reminder_days(args[1], " ".join(args[2:]), st)
            return (msg, {"inline_keyboard": [[{"text": "⏰ تذكيراتي", "callback_data": "p:reminders"}]]}, None)
        if args and args[0].lower() == "snooze":
            if len(args) < 2:
                return ("اكتب كده: /remind snooze 1 30", None, None)
            ok, msg = snooze_reminder(args[1], args[2] if len(args) > 2 else 30, st)
            return (msg, None, None)
        if args and args[0].lower() == "del":
            ok, msg = del_reminder(args[1] if len(args) > 1 else "", st)
            return (msg, None, None)
        if not args:
            rem = st.get("remind") or {}
            return ("التذكير اليومي: %s الساعة %s\n/remind on | off | 21:30" % (
                "شغال" if rem.get("on", True) else "متوقف", rem.get("time") or "20:00"), None, None)
        a = args[0].lower()
        if a in ("on", "off"):
            rem = set_reminder(on=(a == "on"))
            return "التذكير اليومي: %s" % ("شغال" if rem["on"] else "متوقف"), None, None
        if a.startswith("m") and ":" in a:
            rem = set_reminder(morning=a[1:])
            return "تذكير الصباح بقى الساعة %s." % rem.get("morning"), None, None
        if ":" in a:
            rem = set_reminder(at=a)
            return "التذكير اليومي بقى الساعة %s." % rem["time"], None, None
        return "استخدم: /remind on | off | 21:30", None, None
    if cmd in ("/momentum", "/زخمي"):
        days = 3
        if args:
            try:
                days = int(args[0])
            except ValueError:
                days = 3
        return (momentum_text(st, days), {"inline_keyboard": [[
            {"text": "🏆 أرقامي", "callback_data": "home"},
            {"text": "🔙 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/moodwork", "/طاقتي_وشغلي"):
        return (mood_work_text(st), {"inline_keyboard": [[
            {"text": "🔋 طاقتي", "callback_data": "home"},
            {"text": "🔙 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/fragments", "/جلساتي_القصيرة"):
        return (fragments_text(st), {"inline_keyboard": [[
            {"text": "⏱ ابدأ جلسة", "callback_data": "p:focus"},
            {"text": "🔙 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/dayparts", "/أجزاء_يومي"):
        return (dayparts_text(st), {"inline_keyboard": [[
            {"text": "🕐 أحسن وقت", "callback_data": "home"},
            {"text": "🔙 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/dupes", "/تكراراتي"):
        return (dupes_text(st), {"inline_keyboard": [[
            {"text": "🩺 فحص الحالة", "callback_data": "home"},
            {"text": "🔙 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/subjecttime", "/وقت_كل_مادة"):
        return (subject_time_text(st), {"inline_keyboard": [[
            {"text": "🕐 أحسن وقت", "callback_data": "home"},
            {"text": "🔙 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/filecost", "/تكلفة_الملف"):
        return (file_cost_text(st), {"inline_keyboard": [[
            {"text": "⏱ دقايق موادي", "callback_data": "home"},
            {"text": "🔙 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/gradespread", "/تفاوت_درجاتي"):
        return (grade_spread_text(st), {"inline_keyboard": [[
            {"text": "📈 اتجاه درجاتي", "callback_data": "home"},
            {"text": "🔙 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/focuslast", "/كرر_آخر_جلسة"):
        last = focus_last_session(st)
        if not last:
            return ("مفيش جلسة مسجلة قبل كده — ابدأ واحدة: <code>/focus 25</code>", None, None)
        mins = max(5, min(120, int(last["min"] or 25)))
        focus_start(mins, last["sid"] or None, last["title"] or None)
        title = last["title"] or "من غير ملف"
        return ("⏱ جلسة <b>%d</b> دقيقة على «%s» — زي آخر مرة." % (mins, _esc(title)),
                focus_kb(), None)
    if cmd in ("/planage", "/عمر_خطتي"):
        return (plan_age_text(st), {"inline_keyboard": [[
            {"text": "📅 خطة النهارده", "callback_data": "p:plan"},
            {"text": "🔙 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/focusrate", "/جلساتي_للملفات"):
        return (focus_rate_text(st), {"inline_keyboard": [[
            {"text": "⏱ جلساتي", "callback_data": "p:focuslog"},
            {"text": "🔙 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/gradescover", "/تغطية_درجاتي"):
        return (grades_cover_text(st), {"inline_keyboard": [[
            {"text": "📝 درجاتي", "callback_data": "home"},
            {"text": "🔙 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/examclash", "/امتحانات_متزاحمة"):
        return (exam_clash_text(st), {"inline_keyboard": [[
            {"text": "📝 امتحاناتي", "callback_data": "p:exams"},
            {"text": "🔙 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/gradehit", "/عدّات_هدفي"):
        return (grade_hit_text(st), {"inline_keyboard": [[
            {"text": "🎯 أهدافي", "callback_data": "home"},
            {"text": "🔙 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/noteadd", "/أضف_ملاحظة"):
        if len(args) < 2:
            return ("اكتب المادة ورقم الملف: <code>/noteadd fiqh 2</code>\n"
                    "ولو عايز تضيف: <code>/noteadd fiqh 2 راجع الخطوات</code>", None, None)
        if len(args) < 3:
            return (file_note_text(args[0], args[1], st), None, None)
        ok, msg = append_file_note(args[0], args[1], " ".join(args[2:]), st)
        return (msg, {"inline_keyboard": [[
            {"text": "📚 المادة", "callback_data": "p:subj:%s" % args[0]},
            {"text": "🔙 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/gradenote", "/ملاحظة_على_درجة"):
        if len(args) < 2:
            return (grade_notes_text(st), {"inline_keyboard": [[
                {"text": "📝 درجاتي", "callback_data": "p:grades"},
                {"text": "🔙 رجوع", "callback_data": "home"}]]}, None)
        if len(args) < 3:
            return (grade_note_text(args[0], args[1], st), None, None)
        ok, msg = set_grade_note(args[0], args[1], " ".join(args[2:]), st)
        return (msg, {"inline_keyboard": [[
            {"text": "📝 درجاتي", "callback_data": "p:grades"},
            {"text": "🔙 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/sessionmix", "/وقتي_وحجم_موادي"):
        return (session_mix_text(st), {"inline_keyboard": [[
            {"text": "⏱ دقايق موادي", "callback_data": "home"},
            {"text": "🔙 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/neverreviewed", "/خلصت_وماراجعتهاش"):
        return (never_reviewed_text(st), {"inline_keyboard": [[
            {"text": "🔁 طابور المراجعة", "callback_data": "p:review"},
            {"text": "🔙 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/exammissing", "/مواد_من_غير_امتحان"):
        return (exam_missing_text(st), {"inline_keyboard": [[
            {"text": "📝 امتحاناتي", "callback_data": "p:exams"},
            {"text": "🔙 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/sessionavg", "/طول_جلساتي"):
        return (session_avg_text(st), {"inline_keyboard": [[
            {"text": "⏱ جلساتي", "callback_data": "p:focuslog"},
            {"text": "🔙 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/finishtime", "/امتى_هخلص"):
        return (finish_time_text(st), {"inline_keyboard": [[
            {"text": "📚 مواد", "callback_data": "p:subjects"},
            {"text": "🔙 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/noteempty", "/ملفات_من_غير_ملاحظة"):
        return (note_empty_text(st), {"inline_keyboard": [[
            {"text": "📝 ملاحظاتي", "callback_data": "home"},
            {"text": "🔙 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/exampriority", "/أولوية_امتحاناتي"):
        return (exam_priority_text(st), {"inline_keyboard": [[
            {"text": "📝 امتحاناتي", "callback_data": "p:exams"},
            {"text": "🔙 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/remindon", "/تذكير_بيوم"):
        if not args:
            return (once_reminders_text(st), {"inline_keyboard": [[
                {"text": "⏰ تذكيراتي", "callback_data": "p:reminders"},
                {"text": "🔙 رجوع", "callback_data": "home"}]]}, None)
        if args[0].lower() in ("del", "delete", "امسح"):
            if len(args) < 2:
                return ("اكتب رقم التذكير: <code>/remindon del 1</code>", None, None)
            ok, msg = del_once_reminder(args[1])
            return (msg, {"inline_keyboard": [[
                {"text": "⏰ تذكيراتي", "callback_data": "p:reminders"}]]}, None)
        if len(args) < 2:
            return ("اكتب التاريخ والنص: <code>/remindon 2027-01-05 امتحان الفقه</code>",
                    None, None)
        date_s = args[0]
        rest = list(args[1:])
        at = ""
        if rest and ":" in rest[0] and len(rest[0]) <= 5:
            at = rest[0]
            rest = rest[1:]
        ok, msg = add_once_reminder(date_s, " ".join(rest), at, st)
        return (msg, {"inline_keyboard": [[
            {"text": "⏰ تذكيراتي", "callback_data": "p:reminders"},
            {"text": "🔙 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/weekcheck", "/شيك_ليست_الأسبوع"):
        return (week_check_text(st), {"inline_keyboard": [[
            {"text": "📅 خطة النهارده", "callback_data": "p:plan"},
            {"text": "🔙 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/sleepcost", "/تكلفة_السهر"):
        return (sleep_cost_text(st), {"inline_keyboard": [[
            {"text": "😴 نومي", "callback_data": "p:sleep"},
            {"text": "🔙 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/delfile", "/امسح_ملف"):
        if len(args) < 2:
            return ("اكتب المادة ورقم الملف: <code>/delfile fiqh 4</code>\n"
                    "أرقام الملفات: <code>/myitems fiqh</code>", None, None)
        ok, msg = delete_file(args[0], args[1], st)
        return (msg, {"inline_keyboard": [[
            {"text": "📁 ملفات المادة", "callback_data": "p:subj:%s" % args[0]},
            {"text": "🔙 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/subjectclean", "/نضّف_مادة"):
        if len(args) < 1:
            return ("اكتب المادة: <code>/subjectclean fiqh</code>\n"
                    "وللتأكيد: <code>/subjectclean fiqh yes</code>", None, None)
        confirm = len(args) > 1 and str(args[1]).lower() in ("yes", "أيوه", "اكد")
        text, kb = subject_clean_text(args[0], confirm, st)
        return (text, kb, None)
    if cmd in ("/examdone", "/خلصت_امتحان"):
        if len(args) < 2:
            return ("اكتب المادة والدرجة: <code>/examdone fiqh 18/20</code>", None, None)
        ok, msg = exam_done(args[0], args[1], st)
        return (msg, {"inline_keyboard": [[
            {"text": "📝 امتحاناتي", "callback_data": "p:exams"},
            {"text": "🔙 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/planmark", "/خلّصت_ملف"):
        if len(args) < 1:
            return ("اكتب المادة ورقم الملف: <code>/planmark fiqh 1</code>", None, None)
        ok, msg = plan_mark(args[0], args[1] if len(args) > 1 else "1", st)
        return (msg, {"inline_keyboard": [[
            {"text": "📅 خطة النهارده", "callback_data": "p:plan"},
            {"text": "🔙 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/examsconflict", "/امتحانات_متزاحمة"):
        return (exam_conflict_text(st), {"inline_keyboard": [[
            {"text": "📝 امتحاناتي", "callback_data": "p:exams"},
            {"text": "🔙 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/cancel", "/إلغاء"):
        pend = st.get("pending_note")
        cancel_pending_note()
        if pend:
            return ("❌ اتلغت — مفيش ملاحظة اتسجلت.",
                    {"inline_keyboard": [[{"text": "🏠 رجوع", "callback_data": "home"}]]}, None)
        return ("مفيش حاجة مستنية تتلغي.",
                {"inline_keyboard": [[{"text": "🏠 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/books", "/كتبي"):
        return (books_text(st), {"inline_keyboard": [[
            {"text": "🏠 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/book", "/كتاب"):
        if not args:
            return (books_text(st), {"inline_keyboard": [[
                {"text": "🏠 رجوع", "callback_data": "home"}]]}, None)
        if args[0].strip() in ("add", "ضيف", "أضف"):
            if len(args) < 4:
                return ("اكتب: <code>/book add fiqh الفقه الميسر 120</code>",
                        {"inline_keyboard": [[{"text": "🏠 رجوع", "callback_data": "home"}]]}, None)
            ok, msg = book_add(args[1], " ".join(args[2:-1]), args[-1], st=st)
            return (msg, {"inline_keyboard": [[{"text": "🏠 رجوع", "callback_data": "home"}]]}, None)
        if len(args) < 2:
            return ("اكتب رقم الكتاب والصفحة: <code>/book 1 45</code>",
                    {"inline_keyboard": [[{"text": "🏠 رجوع", "callback_data": "home"}]]}, None)
        ok, msg = book_set_page(args[0], args[1], st=st)
        return (msg, {"inline_keyboard": [[{"text": "🏠 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/bookdel", "/امسح_كتاب"):
        if not args:
            return ("اكتب رقم الكتاب: <code>/bookdel 1</code>",
                    {"inline_keyboard": [[{"text": "🏠 رجوع", "callback_data": "home"}]]}, None)
        ok, msg = book_del(args[0], st=st)
        return (msg, {"inline_keyboard": [[{"text": "🏠 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/journaltrend", "/تأملاتي"):
        return (journal_trend_text(st=st), {"inline_keyboard": [[
            {"text": "🏠 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/classes", "/جدولي"):
        return (classes_text(st), {"inline_keyboard": [[
            {"text": "📅 حصص النهارده", "callback_data": "home"}],
            [{"text": "🏠 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/class", "/حصة"):
        if not args:
            return (today_classes_text(st), {"inline_keyboard": [[
                {"text": "🗓 الجدول", "callback_data": "home"}],
                [{"text": "🏠 رجوع", "callback_data": "home"}]]}, None)
        if args[0].strip() in ("add", "ضيف", "أضف"):
            if len(args) < 4:
                return ("اكتب: <code>/class add الأحد 2 fiqh</code>",
                        {"inline_keyboard": [[{"text": "🏠 رجوع", "callback_data": "home"}]]}, None)
            ok, msg = class_add(args[1], args[2], args[3], st=st)
            return (msg, {"inline_keyboard": [[{"text": "🏠 رجوع", "callback_data": "home"}]]}, None)
        return ("عرض حصص النهارده: /class · الجدول: /classes · إضافة: "
                "<code>/class add الأحد 2 fiqh</code>",
                {"inline_keyboard": [[{"text": "🏠 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/classdel", "/امسح_حصة"):
        if not args:
            return ("اكتب رقم الحصة: <code>/classdel 1</code>",
                    {"inline_keyboard": [[{"text": "🏠 رجوع", "callback_data": "home"}]]}, None)
        ok, msg = class_del(args[0], st=st)
        return (msg, {"inline_keyboard": [[{"text": "🏠 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/doubt", "/سؤال"):
        if not args:
            return (doubts_text(st=st), {"inline_keyboard": [[
                {"text": "🏠 رجوع", "callback_data": "home"}]]}, None)
        if len(args) < 2:
            return ("اكتب: <code>/doubt fiqh إزاي أحسب نصيب الأم؟</code>",
                    {"inline_keyboard": [[{"text": "🏠 رجوع", "callback_data": "home"}]]}, None)
        ok, msg = doubt_add(args[0], " ".join(args[1:]), st=st)
        return (msg, {"inline_keyboard": [[{"text": "🏠 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/doubts", "/أسئلتي"):
        return (doubts_text(st=st), {"inline_keyboard": [[
            {"text": "🏠 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/doubtdone", "/سألت"):
        if not args:
            return ("اكتب رقم السؤال: <code>/doubtdone 1</code>",
                    {"inline_keyboard": [[{"text": "🏠 رجوع", "callback_data": "home"}]]}, None)
        ok, msg = doubt_done(args[0], st=st)
        return (msg, {"inline_keyboard": [[{"text": "🏠 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/classprep", "/تحضير"):
        return (class_prep_text(args[0] if args else "tomorrow", st=st),
                {"inline_keyboard": [[
                    {"text": "🗓 الجدول", "callback_data": "home"}],
                    [{"text": "🏠 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/bookplan", "/خطة_كتاب"):
        if len(args) < 2:
            return ("اكتب رقم الكتاب والتاريخ: <code>/bookplan 1 2027-01-15</code>",
                    {"inline_keyboard": [[{"text": "🏠 رجوع", "callback_data": "home"}]]}, None)
        return (book_plan_text(args[0], args[1], st=st),
                {"inline_keyboard": [[{"text": "🏠 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/doubtsprep", "/أسئلتي_بالحصص"):
        return (doubts_prep_text(st=st), {"inline_keyboard": [[
            {"text": "❓ كل الأسئلة", "callback_data": "home"}],
            [{"text": "🏠 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/classgap", "/مواد_مهملة"):
        return (class_gap_text(args[0] if args else 7, st=st), {"inline_keyboard": [[
            {"text": "🗓 الجدول", "callback_data": "home"}],
            [{"text": "🏠 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/classload", "/حمولة_الأسبوع"):
        return (class_load_text(st), {"inline_keyboard": [[
            {"text": "🗓 الجدول", "callback_data": "home"}],
            [{"text": "🏠 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/doubtfind", "/دوّر_في_أسئلتي"):
        if not args:
            return ("اكتب كلمة تدوّر عليها: <code>/doubtfind كسر</code>",
                    {"inline_keyboard": [[{"text": "🏠 رجوع", "callback_data": "home"}]]}, None)
        return (doubt_find_text(" ".join(args), st=st),
                {"inline_keyboard": [[{"text": "🏠 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/classfree", "/أيامي_الفاضية"):
        return (class_free_text(st), {"inline_keyboard": [[
            {"text": "🗓 الجدول", "callback_data": "home"}],
            [{"text": "🏠 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/doubtstale", "/أسئلة_قديمة"):
        return (doubt_stale_text(args[0] if args else 7, st=st), {"inline_keyboard": [[
            {"text": "❓ كل الأسئلة", "callback_data": "home"}],
            [{"text": "🏠 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/classnext", "/حصتي_الجاية"):
        return (class_next_text(st), {"inline_keyboard": [[
            {"text": "🗓 الجدول", "callback_data": "home"}],
            [{"text": "🏠 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/classswap", "/انقل_حصة"):
        if len(args) < 3:
            return ("اكتب: <code>/classswap 1 الثلاثاء 3</code> (رقم الحصة من /classes)",
                    {"inline_keyboard": [[{"text": "🏠 رجوع", "callback_data": "home"}]]}, None)
        ok, msg = class_swap(args[0], args[1], args[2], st=st)
        return (msg, {"inline_keyboard": [[{"text": "🏠 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/doubtsheet", "/ورقة_أسئلتي"):
        return ("📄 ورقة أسئلتك للمدرس جاهزة كملف — اطبعها وخدها معاك.",
                {"inline_keyboard": [[{"text": "🏠 رجوع", "callback_data": "home"}]]},
                "doubtsheet")
    if cmd in ("/classsheet", "/ورقة_جدولي"):
        return ("📄 جدول حصصك جاهز كملف — اطبعه وعلّقه.",
                {"inline_keyboard": [[{"text": "🏠 رجوع", "callback_data": "home"}]]},
                "classsheet")
    if cmd in ("/booksheet", "/ورقة_كتبي"):
        return ("📄 ورقة كتبك جاهزة كملف — اطبعها وعلّم على صفحاتك.",
                {"inline_keyboard": [[{"text": "🏠 رجوع", "callback_data": "home"}]]},
                "booksheet")
    if cmd in ("/mbrepeat", "/غلطات_متكررة"):
        return (mb_repeat_text(st=st), {"inline_keyboard": [[
            {"text": "📝 بنك الغلطات", "callback_data": "home"}],
            [{"text": "🏠 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/plansheet", "/ورقة_خطتي"):
        return ("📄 ورقة خطتك جاهزة كملف — اطبعها وعلّم على اللي خلصته.",
                {"inline_keyboard": [[{"text": "🏠 رجوع", "callback_data": "home"}]]},
                "plansheet")
    if cmd in ("/bookhistory", "/تاريخ_كتابي"):
        if not args:
            return ("اكتب رقم الكتاب: <code>/bookhistory 1</code>",
                    {"inline_keyboard": [[{"text": "🏠 رجوع", "callback_data": "home"}]]}, None)
        return (book_history_text(args[0], st=st),
                {"inline_keyboard": [[{"text": "🏠 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/tnote", "/كلام_المدرس"):
        if len(args) < 2:
            return ("اكتب: <code>/tnote fiqh ركز على أحكام السهو</code>",
                    {"inline_keyboard": [[{"text": "🏠 رجوع", "callback_data": "home"}]]}, None)
        ok, msg = tnote_add(args[0], " ".join(args[1:]), st=st)
        return (msg, {"inline_keyboard": [[{"text": "🏠 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/tnotes", "/ملاحظات_المدرس"):
        return (tnotes_text(args[0] if args else None, st), {"inline_keyboard": [[
            {"text": "🏠 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/doubtsdone", "/قفل_أسئلة"):
        if not args:
            return ("اكتب أرقام الأسئلة: <code>/doubtsdone 1,3</code>",
                    {"inline_keyboard": [[{"text": "🏠 رجوع", "callback_data": "home"}]]}, None)
        ok, msg = doubts_done_many(" ".join(args), st=st)
        return (msg, {"inline_keyboard": [[{"text": "🏠 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/exampack", "/ملف_الامتحان"):
        if not args:
            return ("اكتب كود المادة: <code>/exampack fiqh</code>",
                    {"inline_keyboard": [[{"text": "🏠 رجوع", "callback_data": "home"}]]}, None)
        payload, err = exam_pack_txt(args[0], st)
        if payload is None:
            return (err, {"inline_keyboard": [[{"text": "🏠 رجوع", "callback_data": "home"}]]}, None)
        return ("📄 ملف تحضير الامتحان جاهز كملف.",
                {"inline_keyboard": [[{"text": "🏠 رجوع", "callback_data": "home"}]]},
                ("exampack:%s" % args[0]))
    if cmd in ("/tnotedel", "/امسح_ملاحظة_مدرس"):
        if not args:
            return ("اكتب رقم الملاحظة: <code>/tnotedel 1</code>",
                    {"inline_keyboard": [[{"text": "🏠 رجوع", "callback_data": "home"}]]}, None)
        ok, msg = tnote_del(args[0], st=st)
        return (msg, {"inline_keyboard": [[{"text": "🏠 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/bookspeed", "/سرعة_كتبي"):
        return (book_speed_text(st), {"inline_keyboard": [[
            {"text": "📖 كتبي", "callback_data": "home"}],
            [{"text": "🏠 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/tnotefind", "/دوّر_في_كلام_المدرس"):
        if not args:
            return ("اكتب كلمة تدوّر عليها: <code>/tnotefind سهو</code>",
                    {"inline_keyboard": [[{"text": "🏠 رجوع", "callback_data": "home"}]]}, None)
        return (tnote_find_text(" ".join(args), st=st),
                {"inline_keyboard": [[{"text": "🏠 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/tnotesheet", "/ورقة_كلام_المدرس"):
        return ("📄 ورقة كلام المدرس جاهزة كملف — اطبعها قبل الحصص.",
                {"inline_keyboard": [[{"text": "🏠 رجوع", "callback_data": "home"}]]},
                "tnotesheet")
    if cmd in ("/doubtstats", "/حصيلة_أسئلتي"):
        return (doubt_stats_text(st), {"inline_keyboard": [[
            {"text": "❓ كل الأسئلة", "callback_data": "home"}],
            [{"text": "🏠 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/bookgap", "/كتب_واقفة"):
        return (book_gap_text(args[0] if args else 7, st=st), {"inline_keyboard": [[
            {"text": "📖 كتبي", "callback_data": "home"}],
            [{"text": "🏠 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/mbsheet", "/ورقة_غلطاتي"):
        return ("📄 ورقة غلطاتك المفتوحة جاهزة كملف.",
                {"inline_keyboard": [[{"text": "🏠 رجوع", "callback_data": "home"}]]},
                "mbsheet")
    if cmd in ("/bookgoal", "/هدف_الصفحات"):
        if not args:
            return (book_goal_text(st), {"inline_keyboard": [[
                {"text": "📖 كتبي", "callback_data": "home"}],
                [{"text": "🏠 رجوع", "callback_data": "home"}]]}, None)
        ok, msg = set_book_goal(args[0], st=st)
        if ok:
            msg += chr(10) + chr(10) + book_goal_text(load())
        return (msg, {"inline_keyboard": [[{"text": "🏠 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/tnoteweek", "/كلام_المدرس_الأسبوع"):
        return (tnote_week_text(args[0] if args else 7, st=st), {"inline_keyboard": [[
            {"text": "🗣 كل الملاحظات", "callback_data": "home"}],
            [{"text": "🏠 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/bookstreak", "/سلسلة_القراءة"):
        return (book_streak_text(st), {"inline_keyboard": [[
            {"text": "📖 كتبي", "callback_data": "home"}],
            [{"text": "🏠 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/mbfixed", "/غلطات_اتصلحت"):
        return (mb_fixed_text(args[0] if args else 7, st=st), {"inline_keyboard": [[
            {"text": "📝 بنك الغلطات", "callback_data": "home"}],
            [{"text": "🏠 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/dayend", "/حصيلة_يومي"):
        return (day_end_text(st), {"inline_keyboard": [[
            {"text": "🌙 خطة الليلة", "callback_data": "home"}],
            [{"text": "🏠 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/planprep", "/تحضير_خطتي"):
        return (plan_prep_text(st), {"inline_keyboard": [[
            {"text": "📌 خطتي", "callback_data": "home"}],
            [{"text": "🏠 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/examsweek", "/امتحانات_الأسبوع"):
        return (exams_week_text(st), {"inline_keyboard": [[
            {"text": "📝 امتحاناتي", "callback_data": "p:exams"},
            {"text": "🔙 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/subjectnotes", "/ملاحظات_مادة"):
        if not args:
            return ("اكتب المادة: <code>/subjectnotes fiqh</code>", None, None)
        return (subject_notes_text(args[0], st), {"inline_keyboard": [[
            {"text": "📝 ملاحظاتي", "callback_data": "home"},
            {"text": "🔙 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/notesfile", "/ملاحظاتي_كملف"):
        if not args:
            return ("اكتب المادة: <code>/notesfile fiqh</code>", None, None)
        ok, msg, path = notes_export(args[0], st)
        if not ok:
            return (msg, None, None)
        return (msg, None, "notes:%s" % args[0].strip())
    if cmd in ("/sessionbreak", "/راحتي"):
        return (session_break_text(st), {"inline_keyboard": [[
            {"text": "⏱ جلساتي", "callback_data": "p:sessions"},
            {"text": "🔙 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/gradepred", "/توقع_درجتي"):
        return (grade_predict_text(st), {"inline_keyboard": [[
            {"text": "🧮 درجاتي", "callback_data": "p:grades"},
            {"text": "🔙 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/plancsv", "/خطتي_كملف"):
        return ("📄 خطتك جاهزة كملف CSV", None, "plancsv")
    if cmd in ("/examscsv", "/امتحاناتي_كملف"):
        return ("📄 امتحاناتك جاهزة كملف CSV", None, "examscsv")
    if cmd in ("/planby", "/خطتي_بمادة"):
        return (plan_by_subject_text(st), {"inline_keyboard": [[
            {"text": "📅 خطتي", "callback_data": "p:plan"},
            {"text": "🔙 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/sessionscsv", "/جلساتي_كملف"):
        return ("📄 سجل جلساتك جاهز كملف CSV", None, "sessions")
    if cmd in ("/mbby", "/غلطاتي_بمادة"):
        return (mb_by_subject_text(st), {"inline_keyboard": [[
            {"text": "🧾 بنك الغلطات", "callback_data": "home"},
            {"text": "🔙 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/gradesmissing", "/مواد_من_غير_درجات"):
        return (grades_missing_text(st), {"inline_keyboard": [[
            {"text": "🧮 درجاتي", "callback_data": "p:grades"},
            {"text": "🔙 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/mbclosed", "/غلطات_قفلتها"):
        return (mb_closed_text(st=st), {"inline_keyboard": [[
            {"text": "🔙 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/targetsmissing", "/مواد_من_غير_هدف"):
        return (targets_missing_text(st), {"inline_keyboard": [[
            {"text": "🎯 أهدافي", "callback_data": "p:grades"},
            {"text": "🔙 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/sessionnoteedit", "/عدّل_ملاحظة_جلسة"):
        ok, msg = session_note_edit(" ".join(args), st)
        return (msg, {"inline_keyboard": [[
            {"text": "⏱ جلساتي", "callback_data": "p:sessions"},
            {"text": "🔙 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/planshift", "/زحزح_خطتي"):
        ok, msg = plan_shift(args[0] if args else "1", st)
        return (msg, {"inline_keyboard": [[
            {"text": "📅 خطتي", "callback_data": "p:plan"},
            {"text": "🔙 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/planclearday", "/فرّغ_يوم"):
        if not args:
            return ("اكتب اليوم: <code>/planclearday tomorrow</code>", None, None)
        ok, msg = plan_clear_day(args[0], st)
        return (msg, {"inline_keyboard": [[
            {"text": "📅 خطتي", "callback_data": "p:plan"},
            {"text": "🔙 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/planfill", "/املأ_خطتي"):
        ok, msg = plan_fill(args[0] if args else "14", st)
        return (msg, {"inline_keyboard": [[
            {"text": "📅 خطتي", "callback_data": "p:plan"},
            {"text": "🔙 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/mbcauses", "/أسباب_غلطاتي"):
        return (mb_causes_text(st), {"inline_keyboard": [[
            {"text": "🔙 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/plancopy", "/انسخ_خطة_يوم"):
        if len(args) < 2:
            return ("اكتب اليومين: <code>/plancopy today tomorrow</code>", None, None)
        ok, msg = plan_copy_day(args[0], args[1], st)
        return (msg, {"inline_keyboard": [[
            {"text": "📅 خطتي", "callback_data": "p:plan"},
            {"text": "🔙 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/planhistory", "/سجل_خطتي"):
        return (plan_history_text(st), {"inline_keyboard": [[
            {"text": "📅 خطتي", "callback_data": "p:plan"},
            {"text": "🔙 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/notesby", "/ملاحظاتي_بمادة"):
        return (notes_by_text(st), {"inline_keyboard": [[
            {"text": "📝 ملاحظاتي", "callback_data": "home"},
            {"text": "🔙 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/gradebook", "/دفتر_درجاتي"):
        if not args:
            return ("اكتب المادة: <code>/gradebook fiqh</code>", None, None)
        return (gradebook_text(args[0], st), {"inline_keyboard": [[
            {"text": "📊 درجاتي", "callback_data": "p:grades"},
            {"text": "🔙 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/planundo", "/ارجّع_خطتي"):
        ok, msg = plan_undo(st)
        return (msg, {"inline_keyboard": [[
            {"text": "📅 خطتي", "callback_data": "p:plan"},
            {"text": "🔙 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/sessionnotes", "/ملاحظات_جلساتي"):
        return (session_notes_text(st), {"inline_keyboard": [[
            {"text": "⏱ جلساتي", "callback_data": "p:sessions"},
            {"text": "🔙 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/sessionnote", "/ملاحظة_جلسة"):
        ok, msg = session_note(" ".join(args), st)
        return (msg, {"inline_keyboard": [[
            {"text": "⏱ جلساتي", "callback_data": "p:sessions"},
            {"text": "🔙 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/planfree", "/أيام_فاضية"):
        return (plan_free_text(st=st), {"inline_keyboard": [[
            {"text": "🗓 خطتي", "callback_data": "p:plan"},
            {"text": "🔙 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/notecopy", "/انسخ_ملاحظة"):
        if len(args) < 3:
            return ("اكتب المادة ورقم الملفين: <code>/notecopy fiqh 1 2</code>", None, None)
        ok, msg = copy_note(args[0], args[1], args[2], st)
        return (msg, {"inline_keyboard": [[
            {"text": "📚 المادة", "callback_data": "p:subj:%s" % args[0]},
            {"text": "🔙 رجوع", "callback_data": "home"}]]}, None)
    if cmd in ("/noteshort", "/ملاحظات_قصيرة"):
        return (short_notes_text(st), {"inline_keyboard": [[
            {"text": "📝 ملاحظاتي", "callback_data": "home"},
            {"text": "🔙 رجوع", "callback_data": "home"}]]}, None)
    if cmd == "/export":
        return ("📄 ملف تقدمك جاهز.", None, "export")
    return None


# ------------------------------------------------------------------ ساعات النوم
def add_sleep(value, st=None, day=None):
    """يسجل ساعات نوم يوم (الافتراضي النهارده)."""
    st = st or load()
    try:
        h = float(str(value).replace(",", ".").strip())
    except (TypeError, ValueError):
        return False, "اكتب ساعات النوم كده: /sleep 7.5"
    if h <= 0 or h > 16:
        return False, "الساعات لازم تكون بين ٠ و١٦."
    day = day or today()
    st.setdefault("sleep", {})[day] = round(h, 1)
    save(st)
    return True, "😴 سجلت <b>%0.1f</b> ساعة نوم ليوم %s." % (h, day)


def sleep_rows(days=7, st=None):
    """صفوف النوم + دقايق تركيز اليوم اللي بعده."""
    st = st or load()
    sleep = st.get("sleep") or {}
    mins = st.get("minutes_by_day") or {}
    td = dt.date.fromisoformat(today())
    out = []
    for i in range(int(days) - 1, -1, -1):
        d = (td - dt.timedelta(days=i)).isoformat()
        nxt = (td - dt.timedelta(days=i - 1)).isoformat()
        raw = sleep.get(d)
        try:
            h = float(raw) if raw is not None else None
        except (TypeError, ValueError):
            h = None
        try:
            nmin = int(mins.get(nxt) or 0)
        except (TypeError, ValueError):
            nmin = 0
        out.append({"d": d, "h": h, "next_min": nmin})
    return out


def sleep_stats(days=14, st=None):
    """متوسط نومك، وأيام نوم كفاية مقابل أيام نوم قليل، وتركيز اليوم اللي بعدهم."""
    rows = sleep_rows(days, st)
    logged = [r for r in rows if r["h"] is not None]
    good = [r for r in logged if r["h"] >= 7]
    short = [r for r in logged if r["h"] < 6]

    def avg(rs, k):
        return (sum(r[k] for r in rs) / float(len(rs))) if rs else 0.0

    return {"days": int(days), "logged": len(logged),
            "avg": avg(logged, "h"), "good": len(good), "short": len(short),
            "good_min": avg(good, "next_min"), "short_min": avg(short, "next_min"),
            "rows": rows}


def sleep_text(st=None, days=7):
    st = st or load()
    s = sleep_stats(14, st)
    rows = s["rows"][-int(days):]
    lines = ["😴 <b>نومك وتأثيره</b> — آخر %d يوم" % int(days), ""]
    if not s["logged"]:
        lines.append("مفيش نوم مسجل لسه.")
        lines.append("")
        lines.append("سجّل كل يوم كده: <code>/sleep 7.5</code>")
        lines.append("بعدها هقارن نومك بتركيزك في اليوم اللي بعده.")
        return "\n".join(lines)
    for r in rows:
        if r["h"] is None:
            lines.append("• %s — مفيش تسجيل" % r["d"][5:])
            continue
        lines.append("• %s — <b>%0.1f</b> ساعة · تركيز اليوم اللي بعده: %d دقيقة"
                     % (r["d"][5:], r["h"], r["next_min"]))
    lines.append("")
    lines.append("متوسطك (آخر ١٤ يوم): <b>%0.1f</b> ساعة في %d يوم مسجل"
                 % (s["avg"], s["logged"]))
    if s["good"] and s["short"]:
        diff = s["good_min"] - s["short_min"]
        lines.append("ليالي ٧ ساعات أو أكتر: %d · تركيز اليوم اللي بعدها %d دقيقة"
                     % (s["good"], int(round(s["good_min"]))))
        lines.append("ليالي أقل من ٦ ساعات: %d · تركيز اليوم اللي بعدها %d دقيقة"
                     % (s["short"], int(round(s["short_min"]))))
        lines.append("")
        if diff >= 10:
            lines.append("💡 لما تنام ٧+ بتذاكر أكتر بـ%d دقيقة في المتوسط." % int(round(diff)))
        elif diff <= -10:
            lines.append("💡 تركيزك مش متأثر بقلة النوم قوي — بس النوم المنتظم بيحمي صحتك.")
        else:
            lines.append("💡 الفرق صغير — حاول تثبّت مواعيد النوم أكتر.")
    elif s["logged"] >= 3:
        lines.append("")
        lines.append("💡 محتاج ليالي من النوعين (٧+ وأقل من ٦) عشان المقارنة تبان.")
    if s["avg"] and s["avg"] < 6.5:
        lines.append("⚠️ متوسط نومك قليل — نام بدري النهارده: النوم أهم من مذاكرة متعبة.")
    return "\n".join(lines)


# ------------------------------------------------------------------ خريطة المواضيع
CONF_LABELS = {1: "ضعيف جدًا", 2: "ضعيف", 3: "متوسط", 4: "كويس", 5: "متقن"}


def add_topic(sid, title, conf, st=None):
    """يسجل ثقتك في موضوع جوه مادة (١ ضعيف … ٥ متقن)."""
    st = st or load()
    sid = (sid or "").strip()
    title = (title or "").strip()
    if not section(sid):
        return False, "المادة «%s» مش موجودة." % sid
    if not title:
        return False, "اكتب اسم الموضوع: <code>/topics %s الوضوء 2</code>" % sid
    try:
        c = int(str(conf).strip())
    except (TypeError, ValueError):
        return False, "الرقم من ١ لـ٥: <code>/topics %s %s 2</code>" % (sid, title)
    if c < 1 or c > 5:
        return False, "الثقة من ١ (ضعيف جدًا) لـ٥ (متقن)."
    st.setdefault("topics", {}).setdefault(sid, {})[title] = {"c": c, "d": today()}
    save(st)
    return True, "📌 سجلت «%s» في %s — ثقة %d/٥ (%s)." % (
        title, (section(sid) or {}).get("n") or sid, c, CONF_LABELS.get(c, ""))


def topics_rows(st=None):
    """كل المواضيع المسجلة، الأضعف والأقدم الأول."""
    st = st or load()
    out = []
    for sid, tops in (st.get("topics") or {}).items():
        if not isinstance(tops, dict):
            continue
        name = (section(sid) or {}).get("n") or sid
        for title, v in tops.items():
            if not isinstance(v, dict):
                continue
            try:
                c = int(v.get("c") or 0)
            except (TypeError, ValueError):
                c = 0
            if not 1 <= c <= 5:
                continue
            out.append({"sid": sid, "name": name, "title": title, "c": c,
                        "d": str(v.get("d") or "")})
    out.sort(key=lambda r: (r["c"], r["d"]))
    return out


def topics_text(st=None):
    st = st or load()
    rows = topics_rows(st)
    lines = ["🗂 <b>خريطة ثقتك في المواضيع</b>", ""]
    if not rows:
        lines.append("لسه مفيش مواضيع مسجلة.")
        lines.append("")
        lines.append("سجّل كل موضوع خلصته: <code>/topics fiqh الوضوء 4</code>")
        lines.append("من ١ (ضعيف جدًا) لـ٥ (متقن) — وأنا أطلعلك الأضعف الأول.")
        return "\n".join(lines)
    weak = [r for r in rows if r["c"] <= 2]
    solid = [r for r in rows if r["c"] >= 4]
    lines.append("مواضيعك: <b>%d</b> · محتاجة شغل: <b>%d</b> · متقنة: <b>%d</b>"
                 % (len(rows), len(weak), len(solid)))
    lines.append("")
    lines.append("⬇️ <b>الأضعف الأول:</b>")
    for r in rows[:6]:
        lines.append("• %s — %s (%s) · %s"
                     % (_clip(r["title"], 30), CONF_LABELS.get(r["c"], str(r["c"])),
                        r["name"], r["d"] or "—"))
    if weak:
        lines.append("")
        lines.append("💡 ابدأ بـ«%s» — راجعه النهارده وسجّله تاني بعد ما تحس إنه ثبت."
                     % _clip(weak[0]["title"], 30))
    else:
        lines.append("")
        lines.append("💡 مفيش موضوع ضعيف مسجل — جرّب تسجل مواضيع أصعب عشان تتابعها.")
    return "\n".join(lines)


# ------------------------------------------------------------------ حمل المراجعة
def review_load(days=7, st=None):
    """كام بطاقة ملاحظات مستحقة كل يوم في الأيام الجاية (وأول يوم بيضم المتأخر)."""
    st = st or load()
    cards = flash_cards(st)
    td = now_local().date()
    today_s = td.isoformat()
    overdue = len([c for c in cards if c["due"] < today_s])
    rows = []
    for i in range(max(1, int(days))):
        d = (td + dt.timedelta(days=i)).isoformat()
        if i == 0:
            n = len([c for c in cards if c["due"] <= d])
        else:
            n = len([c for c in cards if c["due"] == d])
        rows.append({"d": d, "n": n})
    return {"rows": rows, "overdue": overdue, "total": len(cards),
            "week": sum(r["n"] for r in rows)}


def review_load_text(st=None, days=7):
    st = st or load()
    d = review_load(days, st)
    lines = ["📚 <b>حمل المراجعة</b> — الأيام الجاية", ""]
    if not d["total"]:
        lines.append("مفيش ملاحظات متسجلة عشان تتراجع.")
        lines.append("")
        lines.append("اكتب ملاحظة: <code>/note fiqh أول درس</code>")
        return "\n".join(lines)
    lines.append("عندك <b>%d</b> بطاقة · الأسبوع ده محتاج <b>%d</b> مراجعة"
                 % (d["total"], d["week"]))
    if d["overdue"]:
        lines.append("⚠️ متأخر عنك <b>%d</b> بطاقة." % d["overdue"])
    lines.append("")
    for r in d["rows"]:
        label = "النهارده" if r["d"] == d["rows"][0]["d"] else r["d"][5:]
        lines.append("• %s — %s %d" % (label, "█" * min(10, r["n"]), r["n"]))
    heavy = max(d["rows"], key=lambda r: r["n"]) if d["rows"] else None
    lines.append("")
    if heavy and heavy["n"] >= 15:
        lines.append("⚠️ أثقل يوم %s فيه %d بطاقة — ابدأ بدري عليه."
                     % (heavy["d"][5:], heavy["n"]))
    elif d["overdue"]:
        lines.append("💡 ابدأ بالمتأخر النهارده: <code>/flash</code>")
    else:
        lines.append("💡 الحمل متوازن — ٥ دقايق مراجعة كل يوم تكفي.")
    return "\n".join(lines)


# ------------------------------------------------------------------ بنك الغلطات
def add_mistake_item(sid, what, why="", st=None):
    """يسجل غلطة بعينها في مادة عشان ترجع لها وتصلحها."""
    st = st or load()
    sid = (sid or "").strip()
    what = (what or "").strip()
    if not section(sid):
        return False, "المادة «%s» مش موجودة." % sid
    if not what:
        return False, "اكتب الغلطة: <code>/mb %s نسيت ترتيب الخطوات</code>" % sid
    st.setdefault("mistake_bank", []).append(
        {"d": today(), "sid": sid, "what": what[:160], "why": (why or "")[:60], "fixed": ""})
    save(st)
    name = (section(sid) or {}).get("n") or sid
    return True, "📝 سجلت غلطة في %s: «%s»" % (name, _clip(what, 40))


def mistake_bank_rows(st=None, open_only=True):
    """غلطاتك، الأقدم الأول، مع رقم لكل واحدة مفتوحة."""
    st = st or load()
    rows = []
    n = 0
    for it in (st.get("mistake_bank") or []):
        if not isinstance(it, dict):
            continue
        if open_only and it.get("fixed"):
            continue
        n += 1
        sid = str(it.get("sid") or "")
        rows.append({"n": n, "sid": sid, "name": (section(sid) or {}).get("n") or sid,
                     "what": str(it.get("what") or ""), "d": str(it.get("d") or ""),
                     "note": str(it.get("note") or ""),
                     "fixed": str(it.get("fixed") or "")})
    return rows


def fix_mistake_item(index, st=None):
    """يعلّم غلطة إنها اتصلحت بالرقم اللي في القائمة."""
    st = st or load()
    try:
        want = int(str(index).strip())
    except (TypeError, ValueError):
        return False, "اكتب رقم الغلطة من القائمة: <code>/mbfix 1</code>"
    rows = mistake_bank_rows(st)
    if want < 1 or want > len(rows):
        return False, "مفيش غلطة بالرقم ده — عندك %d غلطة مفتوحة." % len(rows)
    target = rows[want - 1]
    for it in (st.get("mistake_bank") or []):
        if (not it.get("fixed") and str(it.get("sid") or "") == target["sid"]
                and str(it.get("what") or "") == target["what"]):
            it["fixed"] = today()
            save(st)
            return True, "✅ صلحت غلطة «%s» في %s." % (
                _clip(target["what"], 40), target["name"])
    return False, "مش لاقي الغلطة دي — جرّب تحدّث القائمة."


def mistake_bank_text(st=None):
    st = st or load()
    rows = mistake_bank_rows(st)
    fixed_week = 0
    week_start = (now_local().date() - dt.timedelta(days=6)).isoformat()
    for it in (st.get("mistake_bank") or []):
        if isinstance(it, dict) and str(it.get("fixed") or "") >= week_start and it.get("fixed"):
            fixed_week += 1
    lines = ["🧾 <b>بنك غلطاتك</b>", ""]
    if not rows:
        lines.append("مفيش غلطات مفتوحة — تمام 👌")
        if fixed_week:
            lines.append("صلحت <b>%d</b> غلطة آخر ٧ أيام." % fixed_week)
        lines.append("")
        lines.append("سجّل غلطة كده: <code>/mb fiqh نسيت ترتيب الخطوات</code>")
        return "\n".join(lines)
    lines.append("مفتوح: <b>%d</b> غلطة · صلحت آخر ٧ أيام: <b>%d</b>"
                 % (len(rows), fixed_week))
    lines.append("")
    for r in rows[:8]:
        age = ""
        try:
            gap = (now_local().date() - dt.date.fromisoformat(str(r["d"])[:10])).days
            if gap >= 14:
                age = " ⏳%d يوم" % gap
        except (TypeError, ValueError):
            age = ""
        lines.append("%d. %s — %s (%s)%s" % (r["n"], _clip(r["what"], 46), r["name"],
                                             r["d"][5:] or "—", age))
        if r.get("note"):
            lines.append("   <i>%s</i>" % _clip(r["note"], 60))
    lines.append("")
    lines.append("صلحت واحدة؟ <code>/mbfix %d</code>" % rows[0]["n"])
    if len(rows) > 8:
        lines.append("وفي %d كمان مستنيين." % (len(rows) - 8))
    return "\n".join(lines)


# ------------------------------------------------------------------ إمتى بتتشتت
def distract_hours(days=30, st=None):
    """المشتتات موزعة على ساعات اليوم — عشان تعرف أخطر وقت عليك."""
    st = st or load()
    start = (now_local().date() - dt.timedelta(days=max(1, int(days)) - 1)).isoformat()
    buckets = {}
    for r in (st.get("distractions") or []):
        if not isinstance(r, dict):
            continue
        d = str(r.get("d") or "")[:10]
        if d and d < start:
            continue
        ts = str(r.get("t") or "")
        hour = None
        if "T" in ts:
            try:
                hour = dt.datetime.fromisoformat(ts.replace("Z", "")).hour
            except ValueError:
                hour = None
        if hour is None:
            continue
        b = buckets.setdefault(hour, {"n": 0, "m": 0})
        b["n"] += 1
        try:
            b["m"] += int(r.get("m") or 0)
        except (TypeError, ValueError):
            pass
    rows = [{"h": h, "n": v["n"], "m": v["m"]} for h, v in sorted(buckets.items())]
    return {"days": int(days), "rows": rows,
            "total": sum(r["n"] for r in rows),
            "minutes": sum(r["m"] for r in rows)}


def distract_hour_text(days=30, st=None):
    st = st or load()
    d = distract_hours(days, st)
    lines = ["🕒 <b>إمتى بتتشتت</b> — آخر %d يوم" % d["days"], ""]
    if not d["total"]:
        lines.append("مفيش مشتتات مسجلة بتوقيت.")
        lines.append("")
        lines.append("سجّل لما تقطعك حاجة: <code>/distract الموبايل 10</code>")
        return "\n".join(lines)
    lines.append("عدد المرات: <b>%d</b> · الوقت الضايع: <b>%d</b> دقيقة"
                 % (d["total"], d["minutes"]))
    lines.append("")
    worst = max(d["rows"], key=lambda r: (r["n"], r["m"]))
    for r in d["rows"]:
        label = _hour_label(r["h"])
        mark = " ⬅️" if r["h"] == worst["h"] else ""
        lines.append("• %s — %s %d مرة%s" % (label, "█" * min(10, r["n"]), r["n"], mark))
    lines.append("")
    lines.append("⚠️ أخطر ساعة عليك: <b>%s</b> (%d مرة)" % (_hour_label(worst["h"]), worst["n"]))
    lines.append("💡 سيب الموبايل بره الأوضة في الساعة دي، وحط جلسة تركيز قبلها بـ١٠ دقايق.")
    return "\n".join(lines)


# ------------------------------------------------------------------ تشيك ليست الامتحان
def exam_topics(sid=None, st=None):
    """أقرب امتحان (أو مادة محددة): مواضيعك الضعيفة + غلطاتك المفتوحة + الملفات الباقية."""
    st = st or load()
    exams = st.get("exams") or {}
    td = now_local().date()
    picked = None
    if sid:
        if not section(sid):
            return None
        picked = {"sid": sid, "d": str(exams.get(sid) or "")}
    else:
        cands = []
        for k, v in exams.items():
            try:
                d = dt.date.fromisoformat(str(v)[:10])
            except ValueError:
                continue
            if not section(k):
                continue
            cands.append({"sid": k, "d": str(v)[:10], "days": (d - td).days})
        cands.sort(key=lambda r: r["days"])
        picked = cands[0] if cands else None
    if not picked:
        return None
    sid = picked["sid"]
    sec = section(sid) or {}
    tops = [r for r in topics_rows(st) if r["sid"] == sid and r["c"] <= 3]
    tops.sort(key=lambda r: r["c"])
    misses = [r for r in mistake_bank_rows(st) if r["sid"] == sid]
    left = [k for k, rec in (st.get("items") or {}).items()
            if k.startswith(sid + "::") and not (rec or {}).get("done")]
    try:
        days = (dt.date.fromisoformat(picked["d"]) - td).days
    except ValueError:
        days = None
    return {"sid": sid, "name": sec.get("n") or sid, "d": picked["d"], "days": days,
            "topics": tops, "misses": misses, "left": len(left)}


def exam_topics_text(sid=None, st=None):
    st = st or load()
    d = exam_topics(sid, st)
    lines = ["🎯 <b>تشيك ليست أقرب امتحان</b>", ""]
    if not d:
        lines.append("مفيش امتحان مسجل للمادة دي." if sid else "مفيش امتحانات مسجلة.")
        lines.append("")
        lines.append("سجّل: <code>/exam fiqh 2027-01-05</code>")
        return "\n".join(lines)
    if d["d"] and d["days"] is not None:
        when = ("النهارده" if d["days"] == 0 else
                ("فاضل %d يوم" % d["days"] if d["days"] > 0 else "عدّى"))
        lines.append("<b>%s</b> — %s (%s)" % (d["name"], d["d"], when))
    else:
        lines.append("<b>%s</b> — من غير تاريخ" % d["name"])
    lines.append("")
    lines.append("1️⃣ مواضيع محتاجة شغل: <b>%d</b>" % len(d["topics"]))
    for r in d["topics"][:4]:
        lines.append("   • %s (%s)" % (_clip(r["title"], 34), CONF_LABELS.get(r["c"], r["c"])))
    if not d["topics"]:
        lines.append("   <i>سجّل مواضيعك: /topics %s الموضوع 2</i>" % d["sid"])
    lines.append("2️⃣ غلطات مفتوحة في المادة: <b>%d</b>" % len(d["misses"]))
    for r in d["misses"][:3]:
        lines.append("   • %s" % _clip(r["what"], 44))
    lines.append("3️⃣ ملفات لسه ما خلصتهاش: <b>%d</b>" % d["left"])
    lines.append("")
    if not d["topics"] and not d["misses"] and not d["left"]:
        lines.append("✅ المادة دي جاهزة — راجع بسرعة بس: <code>/flash</code>")
    else:
        lines.append("ابدأ بالأضعف: <code>/flash</code> للمراجعة أو <code>/sprint</code> قبل الامتحان.")
    return "\n".join(lines)


# ------------------------------------------------------------------ خطة المواضيع الضعيفة
def topic_plan(days=7, st=None):
    """خطة أيام: كل يوم موضوعين من أضعف مواضيعك، والأقرب للامتحان الأول."""
    st = st or load()
    weak = [r for r in topics_rows(st) if r["c"] <= 3]
    exams = st.get("exams") or {}
    td = now_local().date()

    def exam_days(sid):
        try:
            return (dt.date.fromisoformat(str(exams.get(sid) or "")[:10]) - td).days
        except (TypeError, ValueError):
            return 9999

    weak.sort(key=lambda r: (r["c"], exam_days(r["sid"]), r["title"]))
    rows = []
    if not weak:
        return {"days": int(days), "rows": [], "total": 0}
    for i in range(max(1, int(days))):
        d = td + dt.timedelta(days=i)
        chunk = weak[i * 2:(i + 1) * 2]
        rows.append({"d": d.isoformat(), "items": chunk})
    return {"days": int(days), "rows": rows, "total": len(weak)}


def topic_plan_text(days=7, st=None):
    st = load() if st is None else st
    plan = topic_plan(days, st)
    lines = ["🗂 <b>خطة مواضيعك الضعيفة</b> — %d يوم" % plan["days"], ""]
    if not plan["total"]:
        lines.append("مفيش مواضيع ضعيفة مسجلة.")
        lines.append("")
        lines.append("سجّل ثقتك في مواضيعك: <code>/topics fiqh الوضوء 2</code>")
        return "\n".join(lines)
    lines.append("عندك <b>%d</b> موضوع محتاج شغل — موزعين على %d يوم (موضوعين كل يوم)."
                 % (plan["total"], plan["days"]))
    lines.append("")
    for r in plan["rows"]:
        if not r["items"]:
            continue
        bits = " · ".join("%s (%s)" % (_clip(it["title"], 24), it["name"]) for it in r["items"])
        lines.append("• %s — %s" % (r["d"][5:], bits))
    lines.append("")
    if plan["total"] > plan["days"] * 2:
        lines.append("فاضل %d موضوع بعد الأسبوع — كرر الخطة." % (plan["total"] - plan["days"] * 2))
    lines.append("بعد كل موضوع راجعه وسجّل ثقتك الجديدة: <code>/topics المادة الموضوع 4</code>")
    return "\n".join(lines)


# ------------------------------------------------------------------ سرعة الخطة
def plan_turnover(days=30, st=None):
    """متوسط الأيام من دخول الملف الخطة لحد ما خلصته، لكل مادة."""
    st = st or load()
    span = max(1, int(days))
    start = (now_local().date() - dt.timedelta(days=span - 1)).isoformat()
    assigned = st.get("plan_assigned") or {}
    items = st.get("items") or {}
    per = {}
    for k, day in assigned.items():
        rec = items.get(k) or {}
        done = str(rec.get("done") or "")[:10]
        if not done or done < start:
            continue
        try:
            a = dt.date.fromisoformat(str(day)[:10])
            b = dt.date.fromisoformat(done)
        except ValueError:
            continue
        sid = k.partition("::")[0]
        per.setdefault(sid, []).append(max(0, (b - a).days))
    rows = []
    for sid, vals in per.items():
        rows.append({"sid": sid, "name": (section(sid) or {}).get("n") or sid,
                     "n": len(vals), "avg": sum(vals) / float(len(vals)),
                     "max": max(vals)})
    rows.sort(key=lambda r: (-r["avg"], -r["n"]))
    allv = [v for vals in per.values() for v in vals]
    return {"rows": rows, "n": len(allv), "days": span,
            "avg": (sum(allv) / float(len(allv))) if allv else 0.0}


def turnover_text(days=30, st=None):
    st = load() if st is None else st
    d = plan_turnover(days, st)
    lines = ["⏳ <b>سرعة خطتك</b> — آخر %d يوم" % d["days"], ""]
    if not d["n"]:
        lines.append("مفيش ملفات خلصتها وهي داخلة الخطة في الفترة دي.")
        lines.append("")
        lines.append("خطة النهارده: <code>/plan</code>")
        return "\n".join(lines)
    lines.append("خلّصت <b>%d</b> ملف · متوسط <b>%0.1f</b> يوم للملف"
                 % (d["n"], d["avg"]))
    lines.append("")
    for r in d["rows"][:6]:
        lines.append("• %s — %0.1f يوم في المتوسط (%d ملف · أطول واحد %d يوم)"
                     % (_esc(r["name"]), r["avg"], r["n"], r["max"]))
    lines.append("")
    slow = d["rows"][0]
    if slow["avg"] >= 7:
        lines.append("⚠️ %s بتاخد وقت طويل — قسّم الملفات الكبيرة أو شيلها من الخطة."
                     % _esc(slow["name"]))
    elif d["avg"] <= 2:
        lines.append("⚡ إيقاعك سريع — اتأكد إنك بتثبّت: <code>/flash</code> بعد كل ملف.")
    else:
        lines.append("💡 إيقاع معقول — حافظ عليه.")
    return "\n".join(lines)


# ------------------------------------------------------------------ هدف النوم
def sleep_goal(st=None) -> float:
    st = st or load()
    try:
        return float(st.get("sleep_goal") or 0)
    except (TypeError, ValueError):
        return 0.0


def set_sleep_goal(value, st=None):
    """يحدد هدف ساعات النوم (٠ يلغي)."""
    st = st or load()
    try:
        h = float(str(value).replace(",", ".").strip())
    except (TypeError, ValueError):
        return False, "اكتب الساعات كده: <code>/sleepgoal 7.5</code>"
    if h < 0 or h > 12:
        return False, "الهدف لازم يكون بين ٠ و١٢ ساعة."
    st["sleep_goal"] = round(h, 1)
    save(st)
    if h == 0:
        return True, "اتلغى هدف النوم."
    return True, "😴 هدف نومك: <b>%0.1f</b> ساعة في الليلة." % h


def sleep_goal_stats(days=14, st=None):
    st = st or load()
    goal = sleep_goal(st)
    rows = [r for r in sleep_rows(days, st) if r["h"] is not None]
    hit = [r for r in rows if goal and r["h"] >= goal]
    short = [r for r in rows if goal and r["h"] < goal - 0.5]
    avg = (sum(r["h"] for r in rows) / float(len(rows))) if rows else 0.0
    return {"goal": goal, "logged": len(rows), "hit": len(hit), "short": len(short),
            "avg": avg, "days": int(days),
            "pct": int(round(100.0 * len(hit) / len(rows))) if rows and goal else 0}


def sleep_goal_text(st=None):
    st = st or load()
    d = sleep_goal_stats(14, st)
    lines = ["🌙 <b>هدف نومك</b>", ""]
    if not d["goal"]:
        lines.append("مفيش هدف نوم متظبط.")
        lines.append("")
        lines.append("حدده كده: <code>/sleepgoal 7.5</code>")
        if d["logged"]:
            lines.append("متوسط نومك دلوقتي: <b>%0.1f</b> ساعة." % d["avg"])
        return "\n".join(lines)
    lines.append("هدفك: <b>%0.1f</b> ساعة · متوسطك: <b>%0.1f</b>" % (d["goal"], d["avg"]))
    if not d["logged"]:
        lines.append("")
        lines.append("لسه ما سجلتش نوم — <code>/sleep 7.5</code> كل يوم.")
        return "\n".join(lines)
    lines.append("وصّلت الهدف: <b>%d</b> من <b>%d</b> ليلة (%d%%)"
                 % (d["hit"], d["logged"], d["pct"]))
    filled = int(round(10.0 * d["pct"] / 100))
    lines.append("█" * filled + "░" * (10 - filled))
    lines.append("")
    if d["avg"] >= d["goal"]:
        lines.append("✅ متوسطك فوق الهدف — نومك مظبوط.")
    elif d["avg"] >= d["goal"] - 0.5:
        lines.append("💡 قريب من الهدف — نام ١٥ دقيقة بدري النهارده.")
    else:
        lines.append("⚠️ متوسطك أقل من هدفك بـ%0.1f ساعة." % (d["goal"] - d["avg"]))
        lines.append("جرّب تقفل الموبايل قبل النوم بنص ساعة.")
    if d["short"]:
        lines.append("ليالي قصيرة (أقل من الهدف بنص ساعة+): <b>%d</b>" % d["short"])
    return "\n".join(lines)


# ------------------------------------------------------------------ إيقاع الخطة
def plan_pace(st=None):
    """خطتك الحالية محتاجة كام ملف في اليوم قبل أقرب امتحان."""
    st = st or load()
    left = len(plan_left(st, limit=500))
    td = now_local().date()
    exams = st.get("exams") or {}
    near = None
    for sid, day in exams.items():
        if not section(sid):
            continue
        try:
            d = dt.date.fromisoformat(str(day)[:10])
        except ValueError:
            continue
        days = (d - td).days
        if days < 0:
            continue
        if near is None or days < near["days"]:
            near = {"sid": sid, "name": (section(sid) or {}).get("n") or sid,
                    "d": d.isoformat(), "days": days}
    turn = plan_turnover(30, st)
    need = None
    if left and near and near["days"] > 0:
        need = left / float(near["days"])
    return {"left": left, "exam": near, "need": need,
            "rate": (1.0 / turn["avg"]) if turn["avg"] > 0 else 0.0,
            "avg_days": turn["avg"], "done": turn["n"]}


def plan_pace_text(st=None):
    st = load() if st is None else st
    d = plan_pace(st)
    lines = ["🏃 <b>إيقاع خطتك</b>", ""]
    if not d["left"]:
        lines.append("مفيش ملفات مفتوحة في خطتك ✅")
        lines.append("")
        lines.append("شوف خطة النهارده: <code>/plan</code>")
        return "\n".join(lines)
    lines.append("ملفات مفتوحة في الخطة: <b>%d</b>" % d["left"])
    if d["exam"]:
        lines.append("أقرب امتحان: <b>%s</b> — %s" % (
            _esc(d["exam"]["name"]),
            "النهارده" if d["exam"]["days"] == 0 else "فاضل %d يوم" % d["exam"]["days"]))
    lines.append("")
    if d["need"]:
        lines.append("محتاج <b>%0.1f</b> ملف في اليوم عشان تخلص قبل الامتحان." % d["need"])
    if d["avg_days"] > 0:
        lines.append("إيقاعك الحالي: <b>%0.1f</b> ملف في اليوم (الملف بياخد %0.1f يوم)"
                     % (d["rate"], d["avg_days"]))
        lines.append("")
        if d["need"] and d["rate"] < d["need"]:
            gap = d["need"] - d["rate"]
            lines.append("⚠️ إنت أبطأ من المطلوب بـ%0.1f ملف/يوم." % gap)
            lines.append("يا تزوّد ملف كل يوم، يا تشيل ملفات مش أساسية من الخطة.")
        elif d["need"]:
            lines.append("✅ إيقاعك كفاية — كمّل.")
    else:
        lines.append("")
        lines.append("لسه مفيش ملفات خلصتها وهي في الخطة — محتاج بيانات أكتر.")
    return "\n".join(lines)


# ------------------------------------------------------------------ مواد الخطر
def subject_risk(st=None, days=30):
    """ترتيب المواد حسب الخطر: ملفات مفتوحة + غلطات + بعُد الهدف + قرب الامتحان."""
    st = st or load()
    td = now_local().date()
    exams = st.get("exams") or {}
    items = st.get("items") or {}
    start = (td - dt.timedelta(days=max(1, int(days)) - 1)).isoformat()
    miss_count = {}
    for r in (st.get("misses") or []):
        if not isinstance(r, dict):
            continue
        d = str(r.get("d") or "")[:10]
        if d and d < start:
            continue
        sid = str(r.get("sid") or "")
        miss_count[sid] = miss_count.get(sid, 0) + 1
    rows = []
    for sec in SECTIONS:
        sid = str(sec.get("k") or "")
        if not sid:
            continue
        files = list((section_full(sid) or {}).get("items") or [])
        total = len(files)
        done = 0
        for it in files:
            title = str(it.get("t") or "")
            rec = items.get(key(sid, title)) or {}
            if rec.get("done"):
                done += 1
        opened = max(0, total - done)
        misses = miss_count.get(sid, 0)
        target = int((st.get("targets") or {}).get(sid) or 0)
        res = (st.get("exam_results") or {}).get(sid) or []
        avg = None
        if res:
            try:
                avg = 100.0 * sum(float(x.get("s") or 0) for x in res) / sum(
                    max(1.0, float(x.get("m") or 0)) for x in res)
            except (TypeError, ValueError):
                avg = None
        days = None
        try:
            days = (dt.date.fromisoformat(str(exams.get(sid) or "")[:10]) - td).days
        except (TypeError, ValueError):
            days = None
        score = 0.0
        score += opened * 2.0
        score += misses * 3.0
        if target and avg is not None and avg < target:
            score += (target - avg) * 0.6
        if days is not None and 0 <= days <= 7:
            score += 20.0
        if total and done == 0:
            score += 10.0
        rows.append({"sid": sid, "name": sec.get("n") or sid, "total": total,
                     "done": done, "opened": opened, "misses": misses,
                     "target": target, "avg": avg, "days": days, "score": score})
    rows.sort(key=lambda r: (-r["score"], -r["opened"], r["name"]))
    return rows


def risk_subjects_text(st=None, days=30):
    st = load() if st is None else st
    rows = [r for r in subject_risk(st, days) if r["score"] > 0]
    lines = ["🚨 <b>أنهي مادة تستحق وقتك الأول</b>", ""]
    if not rows:
        lines.append("مفيش ضغط على أي مادة — تمام 👌")
        lines.append("")
        lines.append("شوف خطة النهارده: <code>/plan</code>")
        return "\n".join(lines)
    for i, r in enumerate(rows[:5], 1):
        bits = []
        if r["opened"]:
            bits.append("%d ملف مفتوح" % r["opened"])
        if r["misses"]:
            bits.append("%d غلطة" % r["misses"])
        if r["target"] and r["avg"] is not None and r["avg"] < r["target"]:
            bits.append("متوسطك %d تحت هدفك %d" % (int(round(r["avg"])), r["target"]))
        if r["days"] is not None and 0 <= r["days"] <= 7:
            bits.append("امتحان بعد %d يوم" % r["days"])
        lines.append("%d. <b>%s</b> — %s" % (i, _esc(r["name"]), " · ".join(bits) or "محتاجة بداية"))
    lines.append("")
    top = rows[0]
    lines.append("💡 ابدأ بـ<b>%s</b> النهارده." % _esc(top["name"]))
    lines.append("خطة النهارده: <code>/plan</code> · ترتيب أقرب امتحان: <code>/examorder</code>")
    return "\n".join(lines)


# ------------------------------------------------------------------ نومك أسبوع بأسبوع
def sleep_trend(weeks=4, st=None):
    st = st or load()
    sleep = st.get("sleep") or {}
    td = now_local().date()
    out = []
    for w in range(max(1, int(weeks))):
        end = td - dt.timedelta(days=7 * w)
        start = end - dt.timedelta(days=6)
        vals = []
        for day, v in sleep.items():
            try:
                d = dt.date.fromisoformat(str(day)[:10])
            except (TypeError, ValueError):
                continue
            if start <= d <= end:
                try:
                    vals.append(float(v))
                except (TypeError, ValueError):
                    pass
        out.append({"start": start.isoformat(), "days": len(vals),
                    "avg": (sum(vals) / float(len(vals))) if vals else 0.0})
    return out


def sleep_trend_text(weeks=4, st=None):
    st = load() if st is None else st
    rows = sleep_trend(weeks, st)
    goal = sleep_goal(st)
    lines = ["😴 <b>نومك أسبوع بأسبوع</b> — آخر %d أسبوع" % int(weeks), ""]
    if not any(r["days"] for r in rows):
        lines.append("مفيش نوم مسجل لسه.")
        lines.append("")
        lines.append("سجّل كل يوم: <code>/sleep 7.5</code>")
        return "\n".join(lines)
    for r in rows:
        if not r["days"]:
            lines.append("• أسبوع %s — مفيش تسجيل" % r["start"])
            continue
        bar_txt = "█" * max(1, int(round(r["avg"])))
        goal_txt = ""
        if goal:
            goal_txt = " · %s الهدف" % ("فوق ✅" if r["avg"] >= goal else "تحت ⚠️")
        lines.append("• أسبوع %s — %s <b>%0.1f</b> ساعة (%d ليلة)%s"
                     % (r["start"], bar_txt, r["avg"], r["days"], goal_txt))
    have = [r for r in rows if r["days"]]
    if len(have) >= 2:
        diff = have[0]["avg"] - have[1]["avg"]
        lines.append("")
        if diff >= 0.4:
            lines.append("📈 نومك بيتحسن (+%0.1f ساعة عن الأسبوع اللي فات)." % diff)
        elif diff <= -0.4:
            lines.append("📉 نومك قلّ (%0.1f ساعة) — حاول تظبط مواعيد النوم." % abs(diff))
        else:
            lines.append("➖ نومك ثابت — كمّل على نفس النظام.")
    return "\n".join(lines)


# ------------------------------------------------------------------ درجاتي في الاتنين
def _pct_avg(rows):
    vals = []
    for r in rows or []:
        if not isinstance(r, dict):
            continue
        try:
            s = float(r.get("s") or 0)
            m = float(r.get("m") or 0)
        except (TypeError, ValueError):
            continue
        if m <= 0:
            continue
        vals.append(100.0 * s / m)
    return (sum(vals) / float(len(vals))) if vals else None


def grades_vs_results(st=None):
    """مقارنة معدلك من الدرجات اليومية بمعدلك في الامتحانات، لكل مادة."""
    st = st or load()
    rows = []
    for sec in SECTIONS:
        sid = str(sec.get("k") or "")
        if not sid:
            continue
        g = _pct_avg((st.get("grades") or {}).get(sid))
        e = _pct_avg((st.get("exam_results") or {}).get(sid))
        if g is None and e is None:
            continue
        rows.append({"sid": sid, "name": sec.get("n") or sid, "grades": g, "exams": e,
                     "gap": (None if (g is None or e is None) else e - g)})
    rows.sort(key=lambda r: -(abs(r["gap"]) if r["gap"] is not None else -1))
    return rows


def grades_vs_results_text(st=None):
    st = load() if st is None else st
    rows = grades_vs_results(st)
    lines = ["🧮 <b>درجاتك في الاتنين</b>", ""]
    if not rows:
        lines.append("مفيش درجات مسجلة.")
        lines.append("")
        lines.append("سجّل: <code>/grade fiqh 18/20</code> · <code>/examresult fiqh 85/100</code>")
        return "\n".join(lines)
    for r in rows:
        g = "%d%%" % int(round(r["grades"])) if r["grades"] is not None else "—"
        e = "%d%%" % int(round(r["exams"])) if r["exams"] is not None else "—"
        tail = ""
        if r["gap"] is not None:
            tail = " · فرق %+d" % int(round(r["gap"]))
        lines.append("• <b>%s</b> — يومي %s · امتحانات %s%s"
                     % (_esc(r["name"]), g, e, tail))
    gaps = [r for r in rows if r["gap"] is not None]
    lines.append("")
    if not gaps:
        lines.append("💡 محتاج درجات من النوعين في نفس المادة عشان المقارنة تبان.")
        return "\n".join(lines)
    worst = max(gaps, key=lambda r: abs(r["gap"]))
    if worst["gap"] <= -10:
        lines.append("⚠️ <b>%s</b>: امتحاناتك أقل من يومياتك بـ%d — يمكن بتتوتر في الامتحان."
                     % (_esc(worst["name"]), int(round(abs(worst["gap"])))))
        lines.append("جرّب تحل امتحان كامل بالوقت: <code>/sprint</code>")
    elif worst["gap"] >= 10:
        lines.append("⚠️ <b>%s</b>: امتحاناتك أعلى من يومياتك بـ%d — يمكن بتتهاون في الواجب."
                     % (_esc(worst["name"]), int(round(worst["gap"]))))
    else:
        lines.append("✅ اليومي والامتحانات متقاربين — تقييمك لنفسك دقيق.")
    return "\n".join(lines)


# ------------------------------------------------------------------ نومك قبل الامتحان
def sleep_before_exams(st=None):
    """لكل نتيجة امتحان: نومك الليلة اللي قبله (لو متسجل)."""
    st = st or load()
    sleep = st.get("sleep") or {}
    out = []
    for sid, res in (st.get("exam_results") or {}).items():
        for x in (res or []):
            if not isinstance(x, dict):
                continue
            d = str(x.get("d") or "")[:10]
            try:
                prev = (dt.date.fromisoformat(d) - dt.timedelta(days=1)).isoformat()
            except ValueError:
                continue
            raw = sleep.get(prev, sleep.get(d))
            h = None
            try:
                h = float(raw) if raw is not None else None
            except (TypeError, ValueError):
                h = None
            try:
                pct = 100.0 * float(x.get("s") or 0) / max(1.0, float(x.get("m") or 0))
            except (TypeError, ValueError):
                continue
            out.append({"sid": sid, "name": (section(sid) or {}).get("n") or sid,
                        "d": d, "pct": pct, "h": h})
    out.sort(key=lambda r: r["d"])
    return out


def sleep_exam_text(st=None):
    st = load() if st is None else st
    rows = sleep_before_exams(st)
    lines = ["😴 <b>نومك قبل الامتحان</b>", ""]
    if not rows:
        lines.append("مفيش نتايج امتحانات مسجلة.")
        lines.append("")
        lines.append("سجّل نتيجة: <code>/examresult fiqh 85/100</code>")
        return "\n".join(lines)
    have = [r for r in rows if r["h"] is not None]
    for r in rows[-6:]:
        h = ("%0.1f ساعة" % r["h"]) if r["h"] is not None else "مفيش تسجيل"
        lines.append("• %s — %s · %s · <b>%d%%</b>"
                     % (r["d"][5:], _esc(r["name"]), h, int(round(r["pct"]))))
    lines.append("")
    if not have:
        lines.append("💡 سجّل نومك كل يوم: <code>/sleep 7.5</code> — وأنا أقارن بنتايجك.")
        return "\n".join(lines)
    good = [r for r in have if r["h"] >= 7]
    short = [r for r in have if r["h"] < 7]
    if good and short:
        g = sum(r["pct"] for r in good) / float(len(good))
        s = sum(r["pct"] for r in short) / float(len(short))
        lines.append("امتحانات بعد نوم ٧+ ساعات: <b>%d</b> · متوسط <b>%d%%</b>"
                     % (len(good), int(round(g))))
        lines.append("امتحانات بعد نوم أقل من ٧: <b>%d</b> · متوسط <b>%d%%</b>"
                     % (len(short), int(round(s))))
        lines.append("")
        if g - s >= 5:
            lines.append("💡 نمت كفاية قبل امتحاناتك فجبت أعلى بـ%d نقطة." % int(round(g - s)))
        elif s - g >= 5:
            lines.append("💡 النتايج مش متأثرة بالنوم في بياناتك — بس النوم المنتظم بيحمي صحتك.")
        else:
            lines.append("💡 الفرق صغير — نام ٧+ ساعات قبل أي امتحان كاحتياط.")
    else:
        lines.append("💡 محتاج امتحانات بعد ليالي نوم مختلفة عشان المقارنة تبان.")
    return "\n".join(lines)


# ------------------------------------------------------------------ مين بتنزّل المعدل
def gpa_drag(st=None):
    """مساهمة كل مادة في المعدل: مين بتنزّله ومين بترفعه."""
    st = st or load()
    rows = gpa_rows(st)
    gpa = gpa_value(st)
    if not rows or gpa is None:
        return {"gpa": gpa, "rows": [], "total_w": 0.0}
    total_w = sum(r["w"] for r in rows) or 1.0
    out = []
    for r in rows:
        share = r["w"] / float(total_w)
        out.append({"k": r["k"], "n": r["n"], "pct": r["pct"], "w": r["w"],
                    "share": share, "effect": share * (r["pct"] - gpa)})
    out.sort(key=lambda r: r["effect"])
    return {"gpa": gpa, "rows": out, "total_w": total_w}


def gpa_drag_text(st=None):
    st = load() if st is None else st
    d = gpa_drag(st)
    lines = ["⚖️ <b>مين بتنزّل معدلك</b>", ""]
    if d["gpa"] is None or not d["rows"]:
        lines.append("مفيش درجات كفاية لحساب المعدل.")
        lines.append("")
        lines.append("سجّل درجاتك: <code>/grade fiqh 18/20</code>")
        return "\n".join(lines)
    lines.append("معدلك الحالي: <b>%0.1f%%</b>" % d["gpa"])
    lines.append("")
    lines.append("<b>بتنزّله:</b>")
    down = [r for r in d["rows"] if r["effect"] < 0][:3]
    if not down:
        lines.append("• مفيش — كل موادك فوق المعدل 👌")
    for r in down:
        lines.append("• %s — %0.1f%% (وزن %0.0f) · بتنزّله <b>%0.1f</b> نقطة"
                     % (_esc(r["n"]), r["pct"], r["w"], abs(r["effect"])))
    lines.append("")
    lines.append("<b>بترفعه:</b>")
    up = [r for r in d["rows"] if r["effect"] > 0][-3:]
    up.reverse()
    if not up:
        lines.append("• مفيش — كل موادك تحت المعدل")
    for r in up:
        lines.append("• %s — %0.1f%% (وزن %0.0f) · بترفعه <b>%0.1f</b> نقطة"
                     % (_esc(r["n"]), r["pct"], r["w"], r["effect"]))
    lines.append("")
    if down:
        worst = down[0]
        lines.append("💡 <b>%s</b> بتنزّل معدلك أكتر من غيرها — رفعها بيحرّك المعدل كله."
                     % _esc(worst["n"]))
    lines.append("كل الدرجات: <code>/gpa</code> · أهدافك: <code>/target</code>")
    return "\n".join(lines)


# ------------------------------------------------------------------ خطة على حسب طاقتك
def mood_plan(st=None, day=None):
    """خطة النهارده مرتّبة على طاقتك: طاقة واطية = السهل الأول."""
    st = st or load()
    day = day or today()
    mood = (st.get("mood") or {}).get(day)
    try:
        mood = int(mood) if mood is not None else None
    except (TypeError, ValueError):
        mood = None
    entries = []
    for sid, _idx, title in (plan_items(3, st) or []):
        try:
            hard = bool(is_hard(sid, title, st))
        except Exception:  # noqa: BLE001
            hard = False
        entries.append({"sid": sid, "title": str(title or ""), "hard": hard,
                        "name": (section(sid) or {}).get("n") or sid})
    light = [e for e in entries if not e["hard"]]
    heavy = [e for e in entries if e["hard"]]
    if mood is not None and mood <= 2:
        order, mode = light + heavy, "light"
    elif mood is not None and mood >= 4:
        order, mode = heavy + light, "heavy"
    else:
        order, mode = entries, "normal"
    return {"mood": mood, "mode": mode, "items": order,
            "light": len(light), "heavy": len(heavy)}


def mood_plan_text(st=None):
    st = load() if st is None else st
    d = mood_plan(st)
    lines = ["🔋 <b>خطة النهارده على حسب طاقتك</b>", ""]
    if d["mood"] is None:
        lines.append("مسجلتش طاقتك النهارده — <code>/mood 1..5</code>")
        lines.append("")
    else:
        lines.append("طاقتك النهارده: <b>%d</b> من ٥" % d["mood"])
    if not d["items"]:
        lines.append("")
        lines.append("مفيش ملفات في خطة النهارده — <code>/plan</code>")
        return "\n".join(lines)
    lines.append("")
    if d["mode"] == "light":
        lines.append("طاقتك واطية — ابدأ بالسهل عشان تبدأ:")
    elif d["mode"] == "heavy":
        lines.append("طاقتك عالية — ابدأ بالصعب وإنت في القمة:")
    else:
        lines.append("ترتيب خطة النهارده:")
    for i, it in enumerate(d["items"], 1):
        tag = " · صعب" if it["hard"] else ""
        lines.append("%d. %s — %s%s" % (i, _clip(it["title"], 40), _esc(it["name"]), tag))
    lines.append("")
    if d["mode"] == "light":
        lines.append("💡 ٢٥ دقيقة كفاية النهارده — مش لازم تخلص كل حاجة.")
    elif d["mode"] == "heavy":
        lines.append("💡 خد ملف صعب واحد الأول، وبعديه راحة ٥ دقايق.")
    else:
        lines.append("💡 ابدأ بأول ملف وخلاص — ٢٥ دقيقة: <code>/focus</code>")
    return "\n".join(lines)


# ------------------------------------------------------------------ مواضيع محتاجة تحديث
def topics_stale(days=21, st=None):
    """مواضيع مسجلتها من فترة ومحتاجة تحدّث ثقتك فيها."""
    st = st or load()
    td = now_local().date()
    out = []
    for r in topics_rows(st):
        d = str(r.get("d") or "")[:10]
        if not d:
            age = None
        else:
            try:
                age = (td - dt.date.fromisoformat(d)).days
            except ValueError:
                age = None
        if age is not None and age < int(days):
            continue
        out.append({"sid": r["sid"], "name": r["name"], "title": r["title"],
                    "c": r["c"], "d": d, "age": age})
    out.sort(key=lambda r: (-(r["age"] or 9999), r["c"]))
    return out


def topics_stale_text(days=21, st=None):
    st = load() if st is None else st
    rows = topics_stale(days, st)
    lines = ["🗂 <b>مواضيع محتاجة تحديث</b>", ""]
    if not rows:
        lines.append("كل مواضيعك محدّثة في آخر %d يوم ✅" % int(days))
        lines.append("")
        lines.append("سجّل موضوع جديد: <code>/topics fiqh الوضوء 3</code>")
        return "\n".join(lines)
    lines.append("عندك <b>%d</b> موضوع مسجل من %d يوم أو أكتر:" % (len(rows), int(days)))
    lines.append("")
    for r in rows[:8]:
        age = ("من %d يوم" % r["age"]) if r["age"] is not None else "من غير تاريخ"
        lines.append("• %s — %s (%s · %s)"
                     % (_clip(r["title"], 30), r["name"],
                        CONF_LABELS.get(r["c"], str(r["c"])), age))
    lines.append("")
    lines.append("💡 راجع أول موضوع منهم وسجّل ثقتك من جديد:")
    lines.append("<code>/topics %s %s 4</code>" % (rows[0]["sid"], _clip(rows[0]["title"], 20)))
    return "\n".join(lines)


# ------------------------------------------------------------------ دين النوم
def sleep_debt(goal=None, days=14, st=None):
    """دين النوم: مجموع الفرق بين هدفك وكل ليلة مسجلة (بالسالب = دين)."""
    st = st or load()
    if goal is None:
        goal = sleep_goal(st)
    goal = float(goal or 0)
    rows = [r for r in sleep_rows(days, st) if r["h"] is not None]
    if not goal or not rows:
        return {"goal": goal, "days": int(days), "logged": len(rows),
                "debt": 0.0, "surplus": 0.0, "avg": 0.0, "rows": rows}
    debt = 0.0
    surplus = 0.0
    for r in rows:
        diff = r["h"] - goal
        if diff < 0:
            debt += -diff
        else:
            surplus += diff
    avg = sum(r["h"] for r in rows) / float(len(rows))
    return {"goal": goal, "days": int(days), "logged": len(rows), "debt": debt,
            "surplus": surplus, "avg": avg, "rows": rows}


def sleep_debt_text(st=None):
    st = load() if st is None else st
    d = sleep_debt(st=st)
    lines = ["🛏 <b>دين النوم</b>", ""]
    if not d["goal"]:
        lines.append("مفيش هدف نوم متظبط.")
        lines.append("")
        lines.append("حدده: <code>/sleepgoal 7.5</code>")
        return "\n".join(lines)
    if not d["logged"]:
        lines.append("مفيش نوم مسجل في آخر %d يوم." % d["days"])
        lines.append("")
        lines.append("سجّل: <code>/sleep 7.5</code>")
        return "\n".join(lines)
    lines.append("هدفك: <b>%0.1f</b> ساعة · متوسطك: <b>%0.1f</b>"
                 % (d["goal"], d["avg"]))
    lines.append("ليالي مسجلة: <b>%d</b> من %d" % (d["logged"], d["days"]))
    lines.append("")
    net = d["debt"] - d["surplus"]
    if net > 0:
        lines.append("⚠️ عليك دين نوم: <b>%0.1f</b> ساعة." % net)
        per_night = net / 7.0
        lines.append("تعويضه على أسبوع = نام بدري <b>%d</b> دقيقة كل ليلة."
                     % int(round(per_night * 60)))
        if net >= 7:
            lines.append("ده يوم كامل نوم ناقص — ابدأ بليلتين ٨ ساعات.")
    else:
        lines.append("✅ مفيش دين — إنت نام كفاية (%0.1f ساعة زيادة)." % abs(net))
    return "\n".join(lines)


# ------------------------------------------------------------------ بريف النهارده
def brief(st=None):
    """كل اللي محتاج تعرفه النهارده في نظرة."""
    st = load() if st is None else st
    td = now_local().date()
    plan = []
    for sid, _idx, title in (plan_items(3, st) or []):
        plan.append({"sid": sid, "title": str(title or ""),
                     "name": (section(sid) or {}).get("n") or sid})
    exams = []
    for sid, day in (st.get("exams") or {}).items():
        if not section(sid):
            continue
        try:
            dd = dt.date.fromisoformat(str(day)[:10])
        except ValueError:
            continue
        days = (dd - td).days
        if days >= 0:
            exams.append({"sid": sid, "name": (section(sid) or {}).get("n") or sid,
                          "days": days, "d": dd.isoformat()})
    exams.sort(key=lambda r: r["days"])
    due = flash_stats(st)
    mood = (st.get("mood") or {}).get(today())
    return {"plan": plan, "exam": exams[0] if exams else None, "due": due,
            "focus_today": focus_minutes_today(st), "focus_goal": focus_goal(st),
            "mood": mood, "streak": int(st.get("streak") or 0)}


def brief_text(st=None):
    st = load() if st is None else st
    d = brief(st)
    lines = ["☀️ <b>بريف النهارده</b>", ""]
    if d["exam"]:
        when = "النهارده" if d["exam"]["days"] == 0 else "فاضل %d يوم" % d["exam"]["days"]
        lines.append("🎯 أقرب امتحان: <b>%s</b> — %s" % (_esc(d["exam"]["name"]), when))
    if d["streak"]:
        lines.append("🔥 سلسلتك: <b>%d</b> يوم" % d["streak"])
    if d["focus_goal"]:
        lines.append("⏱ تركيزك النهارده: <b>%d</b> من %d دقيقة"
                     % (d["focus_today"], d["focus_goal"]))
    lines.append("")
    if d["plan"]:
        lines.append("<b>خطتك:</b>")
        for i, it in enumerate(d["plan"], 1):
            lines.append("%d. %s — %s" % (i, _clip(it["title"], 34), _esc(it["name"])))
    else:
        lines.append("مفيش ملفات في الخطة — <code>/plan</code>")
    lines.append("")
    _nex = [r for r in exam_rows(st) if 0 <= int(r.get("days") or 0) <= 2]
    if _nex:
        _kit = kit_items(st)
        _kdone = len([it for it in _kit if it["done"]])
        lines.append("\U0001F392 الشنطة: <b>%d</b> من <b>%d</b> — <code>/examkit</code>"
                     % (_kdone, len(_kit)))
    _crows = [r for r in conf_rows_sub(st) if r["score"] <= 2]
    if _crows:
        lines.append("🎚 أضعف ثقة: <b>%s</b> (%d/5) — <code>/confplan</code>"
                     % (_esc(_crows[0]["n"]), _crows[0]["score"]))
    if d["due"]["due"]:
        lines.append("🔁 بطاقات مستحقة النهارده: <b>%d</b>" % d["due"]["due"])
    else:
        lines.append("🔁 مفيش بطاقات مستحقة — تمام.")
    if d["mood"] is None:
        lines.append("🔋 مسجلتش طاقتك: <code>/mood 1..5</code>")
    else:
        lines.append("🔋 طاقتك: <b>%s</b> من ٥" % d["mood"])
    lines.append("")
    lines.append("ابدأ بـ٢٥ دقيقة: <code>/focus</code>")
    return "\n".join(lines)


# ------------------------------------------------------------------ سلسلة المراجعة
def review_streak(days=60, st=None):
    """كام يوم ورا بعض راجعت فيه ملاحظات على الأقل مرة."""
    st = st or load()
    td = now_local().date()
    had = set()
    for rec in (st.get("notes_srs") or {}).values():
        if not isinstance(rec, dict):
            continue
        last = str(rec.get("last") or "")[:10]
        if last:
            had.add(last)
    streak = 0
    probe = td
    if td.isoformat() not in had:
        probe = td - dt.timedelta(days=1)
        if probe.isoformat() not in had:
            return {"streak": 0, "today": td.isoformat() in had,
                    "days": len(had), "best": 0, "last": ""}
    while probe.isoformat() in had and streak < int(days):
        streak += 1
        probe = probe - dt.timedelta(days=1)
    return {"streak": streak, "today": td.isoformat() in had,
            "days": len(had), "best": streak,
            "last": max(had) if had else ""}


def review_streak_text(st=None):
    st = load() if st is None else st
    d = review_streak(st=st)
    lines = ["🔁 <b>سلسلة مراجعة الملاحظات</b>", ""]
    if not d["days"]:
        lines.append("لسه ما راجعتش أي ملاحظة.")
        lines.append("")
        lines.append("ابدأ: <code>/flash</code>")
        return "\n".join(lines)
    lines.append("سلسلتك: <b>%d</b> يوم ورا بعض" % d["streak"])
    lines.append("أيام راجعت فيها: <b>%d</b> · آخر يوم: <b>%s</b>"
                 % (d["days"], d["last"] or "—"))
    lines.append("")
    if d["today"]:
        lines.append("✅ راجعت النهارده — السلسلة مكملة.")
    elif d["streak"]:
        lines.append("⚠️ لسه ما راجعتش النهارده — ٥ دقايق تكفي عشان السلسلة تكمل.")
    else:
        lines.append("ابدأ سلسلة جديدة النهارده: <code>/flash</code>")
    return "\n".join(lines)


# ------------------------------------------------------------------ الدرجة المطلوبة
def need_score(sid=None, weight=None, st=None):
    """الدرجة اللي محتاجها في الامتحان الجاي عشان توصل هدفك في المادة."""
    st = load() if st is None else st
    targets = st.get("targets") or {}
    sids = [sid] if sid else [k for k in targets if section(k)]
    out = []
    for s in sids:
        if not section(s):
            continue
        target = int(targets.get(s) or 0)
        g = grade_stats(s, st)
        cur = g.get("pct")
        w = float(subject_weight(s, st) or 0)
        nw = float(weight if weight is not None else w)
        if not target or cur is None or nw <= 0 or w <= 0:
            out.append({"sid": s, "name": (section(s) or {}).get("n") or s,
                        "target": target, "cur": cur, "need": None, "w": w, "nw": nw})
            continue
        need = (target * (w + nw) - cur * w) / nw
        out.append({"sid": s, "name": (section(s) or {}).get("n") or s, "target": target,
                    "cur": cur, "need": need, "w": w, "nw": nw})
    return out


def need_score_text(st=None):
    st = load() if st is None else st
    rows = need_score(st=st)
    lines = ["🎯 <b>الدرجة اللي محتاجها</b>", ""]
    if not rows:
        lines.append("مفيش أهداف درجات متظبطة.")
        lines.append("")
        lines.append("حدد هدف: <code>/target fiqh 90</code>")
        return "\n".join(lines)
    todo = [r for r in rows if r["need"] is not None]
    missing = [r for r in rows if r["need"] is None]
    for r in todo:
        if r["cur"] >= r["target"]:
            lines.append("✅ <b>%s</b> — متوسطك %d فوق هدفك %d"
                         % (_esc(r["name"]), int(round(r["cur"])), r["target"]))
            continue
        need = r["need"]
        if need > 100:
            lines.append("🔴 <b>%s</b> — متوسطك %d وهدفك %d: امتحان واحد مش كفاية."
                         % (_esc(r["name"]), int(round(r["cur"])), r["target"]))
        elif need <= 0:
            lines.append("✅ <b>%s</b> — هدفك في المتناول بأي درجة." % _esc(r["name"]))
        else:
            lines.append("• <b>%s</b> — متوسطك %d · محتاج <b>%d</b> في الامتحان الجاي"
                         % (_esc(r["name"]), int(round(r["cur"])), int(round(need))))
    for r in missing:
        lines.append("• <b>%s</b> — هدفك %d بس مفيش درجات كفاية لسه."
                     % (_esc(r["name"]), r["target"]))
    lines.append("")
    hard = [r for r in todo if r["need"] is not None and 0 < r["need"] <= 100]
    if hard:
        hard.sort(key=lambda r: -r["need"])
        lines.append("💡 أعلى درجة مطلوبة: <b>%s</b> (%d)."
                     % (_esc(hard[0]["name"]), int(round(hard[0]["need"]))))
        lines.append("راجع أخطاءها: <code>/miss %s غفلة</code> · خطة: <code>/plan</code>"
                     % hard[0]["sid"])
    return "\n".join(lines)


# ------------------------------------------------------------------ بنك الغلطات: زاد ولا اتصحح
def mb_window(days=7, st=None):
    """في آخر كام يوم: غلطات جديدة في البنك، وغلطات اتصححت."""
    st = st or load()
    span = max(1, int(days))
    start = (now_local().date() - dt.timedelta(days=span - 1)).isoformat()
    added = fixed = 0
    by_subject = {}
    for it in (st.get("mistake_bank") or []):
        if not isinstance(it, dict):
            continue
        d = str(it.get("d") or "")[:10]
        f = str(it.get("fixed") or "")[:10]
        sid = str(it.get("sid") or "")
        if d and d >= start:
            added += 1
            by_subject[sid] = by_subject.get(sid, 0) + 1
        if f and f >= start:
            fixed += 1
    open_rows = mistake_bank_rows(st)
    return {"days": span, "added": added, "fixed": fixed, "net": added - fixed,
            "open": len(open_rows), "by_subject": by_subject}


def mb_window_text(st=None):
    st = load() if st is None else st
    d = mb_window(st=st)
    lines = ["🧾 <b>بنك غلطاتك: زاد ولا اتصحح</b> — آخر %d يوم" % d["days"], ""]
    if not d["added"] and not d["fixed"] and not d["open"]:
        lines.append("مفيش غلطات في البنك — تمام 👌")
        lines.append("")
        lines.append("سجّل غلطة: <code>/mb fiqh نسيت الترتيب</code>")
        return "\n".join(lines)
    lines.append("جديد: <b>%d</b> · اتصحح: <b>%d</b>" % (d["added"], d["fixed"]))
    lines.append("مفتوح دلوقتي: <b>%d</b>" % d["open"])
    lines.append("")
    if d["net"] > 0:
        lines.append("⚠️ البنك بيكبر (+%d) — ابدأ بأقدم غلطة: <code>/mb</code>" % d["net"])
    elif d["net"] < 0:
        lines.append("✅ بتقفل أكتر من اللي بتفتحه (%d)." % abs(d["net"]))
    else:
        lines.append("➖ متعادل — اقفل غلطة النهارده.")
    if d["by_subject"]:
        lines.append("")
        lines.append("<b>أكتر مادة ظهرت فيها غلطات:</b>")
        for sid, n in sorted(d["by_subject"].items(), key=lambda kv: -kv[1])[:3]:
            name = (section(sid) or {}).get("n") or sid
            lines.append("• %s — %d" % (_esc(name), n))
    return "\n".join(lines)


# ------------------------------------------------------------------ نومك وطاقتك
def sleep_mood(days=21, st=None):
    """متوسط طاقتك بعد ليالي النوم الكويسة مقابل الليالي القصيرة."""
    st = load() if st is None else st
    sleep = st.get("sleep") or {}
    mood = st.get("mood") or {}
    good, short = [], []
    for day, mv in mood.items():
        d = str(day)[:10]
        raw = sleep.get(d)
        if raw is None:
            continue
        try:
            h = float(raw)
            m = int(mv)
        except (TypeError, ValueError):
            continue
        if h >= 7:
            good.append(m)
        elif h < 6:
            short.append(m)
    avg = lambda xs: (sum(xs) / float(len(xs))) if xs else 0.0  # noqa: E731
    return {"good": len(good), "short": len(short),
            "good_avg": avg(good), "short_avg": avg(short),
            "logged": len(good) + len(short)}


def sleep_mood_text(st=None):
    st = load() if st is None else st
    d = sleep_mood(st=st)
    lines = ["😴🔋 <b>نومك وطاقتك</b>", ""]
    if d["logged"] < 2:
        lines.append("محتاج تسجل نومك وطاقتك كام يوم عشان المقارنة تبان.")
        lines.append("")
        lines.append("سجّل: <code>/sleep 7.5</code> و<code>/mood 4</code>")
        return "\n".join(lines)
    if d["good"]:
        lines.append("ليالي ٧+ ساعات: <b>%d</b> · متوسط طاقتك <b>%0.1f</b> من ٥"
                     % (d["good"], d["good_avg"]))
    else:
        lines.append("مفيش ليالي ٧+ ساعات مسجلة.")
    if d["short"]:
        lines.append("ليالي أقل من ٦: <b>%d</b> · متوسط طاقتك <b>%0.1f</b> من ٥"
                     % (d["short"], d["short_avg"]))
    else:
        lines.append("مفيش ليالي قصيرة مسجلة.")
    lines.append("")
    if d["good"] and d["short"]:
        diff = d["good_avg"] - d["short_avg"]
        if diff >= 0.5:
            lines.append("💡 لما تنام ٧+ طاقتك أعلى بـ%0.1f نقطة." % diff)
            lines.append("الليلة اللي هتنام فيها بدري، خطّط مذاكرة تقيلة تاني يوم.")
        elif diff <= -0.5:
            lines.append("💡 طاقتك مش متأثرة بالنوم في بياناتك — يمكن بتسجل الطاقه في وقت مختلف.")
        else:
            lines.append("💡 الفرق صغير — النوم المنتظم أهم من عدد الساعات في ليلة.")
    else:
        lines.append("💡 محتاج أيام من النوعين (٧+ وأقل من ٦) عشان أقارن.")
    return "\n".join(lines)


# ------------------------------------------------------------------ الصعب اللي سيبته
def stale_hard(days=14, st=None, limit=10):
    """الملفات الصعبة اللي بقالها فترة ما لمستهاش."""
    st = st or load()
    td = now_local().date()
    out = []
    for sid, idx, title, done in (hard_items(st) or []):
        rec = (st.get("items") or {}).get(key(sid, title)) or {}
        last = str(rec.get("done") or "")[:10] or str(rec.get("next") or "")[:10]
        age = None
        if last:
            try:
                age = (td - dt.date.fromisoformat(last)).days
            except ValueError:
                age = None
        if age is not None and age < int(days):
            continue
        out.append({"sid": sid, "idx": idx, "title": str(title or ""),
                    "name": (section(sid) or {}).get("n") or sid,
                    "done": bool(done), "last": last, "age": age})
    out.sort(key=lambda r: -(r["age"] if r["age"] is not None else 0))
    return out[:int(limit)]


def stale_hard_text(st=None, days=14):
    st = load() if st is None else st
    rows = stale_hard(days, st)
    lines = ["🔥 <b>الصعب اللي سيبته</b>", ""]
    if not rows:
        lines.append("كل ملفاتك الصعبة لسه طازة في آخر %d يوم ✅" % int(days))
        lines.append("")
        lines.append("علّم ملف كصعب من <code>/hard</code>")
        return "\n".join(lines)
    lines.append("عندك <b>%d</b> ملف صعب من %d يوم أو أكتر:" % (len(rows), int(days)))
    lines.append("")
    for r in rows[:8]:
        age = ("من %d يوم" % r["age"]) if r["age"] is not None else "من غير تاريخ"
        status = "خلصته" if r["done"] else "لسه مفتوح"
        lines.append("• %s — %s (%s · %s)"
                     % (_clip(r["title"], 32), _esc(r["name"]), status, age))
    lines.append("")
    lines.append("💡 خد أول واحد منهم في جلسة ٢٥ دقيقة: <code>/focus</code>")
    lines.append("ولو مش صعب خلاص، شيل العلامة من <code>/hard</code>")
    return "\n".join(lines)


# ------------------------------------------------------------------ اتجاه نتايج الامتحانات
def result_trend(st=None):
    """لكل مادة: أول نتيجة، آخر نتيجة، والاتجاه."""
    st = load() if st is None else st
    out = []
    for sid, rows in (st.get("exam_results") or {}).items():
        if not section(sid):
            continue
        items = []
        for x in (rows or []):
            if not isinstance(x, dict):
                continue
            try:
                pct = 100.0 * float(x.get("s") or 0) / max(1.0, float(x.get("m") or 0))
            except (TypeError, ValueError):
                continue
            items.append({"d": str(x.get("d") or "")[:10], "pct": pct})
        if not items:
            continue
        items.sort(key=lambda r: r["d"])
        first, last = items[0]["pct"], items[-1]["pct"]
        out.append({"sid": sid, "name": (section(sid) or {}).get("n") or sid,
                    "n": len(items), "first": first, "last": last,
                    "best": max(i["pct"] for i in items),
                    "diff": last - first, "last_d": items[-1]["d"]})
    out.sort(key=lambda r: -r["diff"])
    return out


def result_trend_text(st=None):
    st = load() if st is None else st
    rows = result_trend(st)
    lines = ["📈 <b>اتجاه نتايج امتحاناتك</b>", ""]
    if not rows:
        lines.append("مفيش نتايج امتحانات مسجلة.")
        lines.append("")
        lines.append("سجّل: <code>/examresult fiqh 85/100</code>")
        return "\n".join(lines)
    for r in rows:
        arrow = "📈" if r["diff"] >= 5 else ("📉" if r["diff"] <= -5 else "➖")
        if r["n"] == 1:
            lines.append("• %s — نتيجة واحدة: <b>%d%%</b> (%s)"
                         % (_esc(r["name"]), int(round(r["last"])), r["last_d"][5:] or "—"))
            continue
        lines.append("%s <b>%s</b> — من <b>%d%%</b> لـ<b>%d%%</b> (%+d) · أحسن %d%% · %d نتيجة"
                     % (arrow, _esc(r["name"]), int(round(r["first"])),
                        int(round(r["last"])), int(round(r["diff"])),
                        int(round(r["best"])), r["n"]))
    up = [r for r in rows if r["diff"] >= 5]
    down = [r for r in rows if r["diff"] <= -5]
    lines.append("")
    if up:
        lines.append("👏 بتحسن في: %s" % "، ".join(_esc(r["name"]) for r in up[:3]))
    if down:
        worst = down[-1]
        lines.append("⚠️ بتنزل في: %s (%d نقطة) — راجع <code>/miss %s</code>"
                     % (_esc(worst["name"]), int(abs(worst["diff"])), worst["sid"]))
    if not up and not down:
        lines.append("➖ نتايجك ثابتة — جرب تغيّر طريقة المذاكرة: <code>/quality</code>")
    return "\n".join(lines)


# ------------------------------------------------------------------ أسباب غلطك أسبوع بأسبوع
def miss_reason_week(st=None, weeks=2):
    st = load() if st is None else st
    td = now_local().date()
    out = []
    for w in range(max(1, int(weeks))):
        end = td - dt.timedelta(days=7 * w)
        start = end - dt.timedelta(days=6)
        counts = {}
        total = 0
        for r in (st.get("misses") or []):
            if not isinstance(r, dict):
                continue
            d = str(r.get("d") or "")[:10]
            if not d:
                continue
            try:
                dd = dt.date.fromisoformat(d)
            except ValueError:
                continue
            if start <= dd <= end:
                why = str(r.get("why") or "غير محدد")
                counts[why] = counts.get(why, 0) + 1
                total += 1
        top = sorted(counts.items(), key=lambda kv: -kv[1])[:3]
        out.append({"start": start.isoformat(), "total": total, "top": top})
    return out


def miss_reason_week_text(st=None):
    st = load() if st is None else st
    rows = miss_reason_week(st=st)
    lines = ["🧾 <b>نوع الغلطة أسبوع بأسبوع</b>", ""]
    if not any(r["total"] for r in rows):
        lines.append("مفيش غلطات مسجلة في الفترة دي.")
        lines.append("")
        lines.append("سجّل غلطة: <code>/miss fiqh غفلة</code>")
        return "\n".join(lines)
    for r in rows:
        if not r["total"]:
            lines.append("• أسبوع %s — مفيش غلطات" % r["start"])
            continue
        bits = " · ".join("%s %d" % (_esc(k), v) for k, v in r["top"])
        lines.append("• أسبوع %s — <b>%d</b> غلطة: %s" % (r["start"], r["total"], bits))
    have = [r for r in rows if r["total"]]
    if len(have) >= 2:
        diff = have[0]["total"] - have[1]["total"]
        lines.append("")
        if diff < 0:
            lines.append("📉 غلطاتك قلت بـ%d عن الأسبوع اللي فات — تمام." % abs(diff))
        elif diff > 0:
            lines.append("📈 غلطاتك زادت %d — راجع <code>/quality</code>." % diff)
        else:
            lines.append("➖ نفس عدد الغلطات.")
        if have[0]["top"]:
            lines.append("أكتر سبب الأسبوع ده: <b>%s</b>." % _esc(have[0]["top"][0][0]))
    return "\n".join(lines)


# ------------------------------------------------------------------ مشتتاتك أسبوع بأسبوع
def distract_week(st=None, weeks=2):
    st = load() if st is None else st
    td = now_local().date()
    out = []
    for w in range(max(1, int(weeks))):
        end = td - dt.timedelta(days=7 * w)
        start = end - dt.timedelta(days=6)
        n = 0
        minutes = 0
        top = {}
        for r in (st.get("distractions") or []):
            if not isinstance(r, dict):
                continue
            d = str(r.get("d") or "")[:10]
            try:
                dd = dt.date.fromisoformat(d)
            except ValueError:
                continue
            if not (start <= dd <= end):
                continue
            n += 1
            try:
                minutes += int(r.get("m") or 0)
            except (TypeError, ValueError):
                pass
            why = str(r.get("w") or "غير محدد")
            top[why] = top.get(why, 0) + 1
        best = sorted(top.items(), key=lambda kv: -kv[1])[:2]
        out.append({"start": start.isoformat(), "n": n, "minutes": minutes, "top": best})
    return out


def distract_week_text(st=None):
    st = load() if st is None else st
    rows = distract_week(st=st)
    lines = ["📵 <b>مشتتاتك أسبوع بأسبوع</b>", ""]
    if not any(r["n"] for r in rows):
        lines.append("مفيش مشتتات مسجلة في الفترة دي ✅")
        lines.append("")
        lines.append("سجّل لما تقطعك حاجة: <code>/distract الموبايل 10</code>")
        return "\n".join(lines)
    for r in rows:
        if not r["n"]:
            lines.append("• أسبوع %s — مفيش مشتتات" % r["start"])
            continue
        bits = (" · ".join("%s %d" % (_esc(k), v) for k, v in r["top"])) if r["top"] else ""
        lines.append("• أسبوع %s — <b>%d</b> مرة · <b>%d</b> دقيقة%s"
                     % (r["start"], r["n"], r["minutes"], (" · " + bits) if bits else ""))
    have = [r for r in rows if r["n"]]
    if len(have) >= 2:
        dn = have[0]["n"] - have[1]["n"]
        dm = have[0]["minutes"] - have[1]["minutes"]
        lines.append("")
        if dn < 0:
            lines.append("📉 مشتتاتك قلت بـ%d مرة" % abs(dn))
            if dm < 0:
                lines.append("ووقتك الضايع قل بـ%d دقيقة — تمام." % abs(dm))
        elif dn > 0:
            lines.append("📈 مشتتاتك زادت %d مرة — جرّب <code>/focus</code> أطول." % dn)
        else:
            lines.append("➖ نفس عدد المشتتات.")
    return "\n".join(lines)


# ------------------------------------------------------------------ خريطة مواضيعك لكل مادة
def topics_mix(st=None):
    """لكل مادة: كام موضوع سجلته، متوسط ثقتك، وكام موضوع ضعيف."""
    st = load() if st is None else st
    rows = {}
    for r in topics_rows(st):
        rec = rows.setdefault(r["sid"], {"sid": r["sid"], "name": r["name"],
                                         "n": 0, "sum": 0, "weak": 0})
        rec["n"] += 1
        rec["sum"] += int(r["c"])
        if int(r["c"]) <= 2:
            rec["weak"] += 1
    out = []
    for rec in rows.values():
        files = len((section_full(rec["sid"]) or {}).get("items") or [])
        out.append({"sid": rec["sid"], "name": rec["name"], "n": rec["n"],
                    "avg": rec["sum"] / float(rec["n"]) if rec["n"] else 0.0,
                    "weak": rec["weak"], "files": files})
    out.sort(key=lambda r: (r["avg"], -r["n"]))
    return out


def topics_mix_text(st=None):
    st = load() if st is None else st
    rows = topics_mix(st)
    lines = ["🗂 <b>خريطة مواضيعك لكل مادة</b>", ""]
    if not rows:
        lines.append("مفيش مواضيع مسجلة.")
        lines.append("")
        lines.append("سجّل: <code>/topics fiqh الوضوء 3</code>")
        return "\n".join(lines)
    for r in rows:
        lines.append("• <b>%s</b> — %d موضوع · متوسط الثقة <b>%0.1f</b>/٥ · ضعيف: %d (من %d ملف)"
                     % (_esc(r["name"]), r["n"], r["avg"], r["weak"], r["files"]))
    lines.append("")
    worst = rows[0]
    if worst["avg"] <= 2.5:
        lines.append("⚠️ أضعف مادة في خريطتك: <b>%s</b> — ابدأ بمواضيعها الضعيفة."
                     % _esc(worst["name"]))
        lines.append("خطة: <code>/topicplan</code>")
    else:
        lines.append("✅ متوسط ثقتك كويس — كمّل تسجيل مواضيع جديدة.")
    thin = [r for r in rows if r["files"] and r["n"] * 2 < r["files"]]
    if thin:
        lines.append("")
        lines.append("💡 مواد عندك فيها ملفات أكتر من مواضيعك المسجلة: %s"
                     % "، ".join(_esc(r["name"]) for r in thin[:3]))
    return "\n".join(lines)


# ------------------------------------------------------------------ وقت خطة النهارده
def plan_load(st=None, days=14):
    """خطة النهارده محتاجة كام دقيقة على حسب سرعتك الحقيقية."""
    st = load() if st is None else st
    items = plan_items(3, st) or []
    td = now_local().date()
    start = (td - dt.timedelta(days=max(1, int(days)) - 1)).isoformat()
    files_done = 0
    for k, rec in (st.get("items") or {}).items():
        done = str((rec or {}).get("done") or "")[:10]
        if done and done >= start:
            files_done += 1
    minutes = 0
    for day, m in (st.get("minutes_by_day") or {}).items():
        if str(day)[:10] >= start:
            try:
                minutes += int(m or 0)
            except (TypeError, ValueError):
                continue
    per_file = (minutes / float(files_done)) if files_done else 0.0
    per_day = minutes / float(max(1, int(days)))
    need = len(items) * per_file
    return {"items": len(items), "per_file": per_file, "need": need,
            "avg_day": per_day, "files_done": files_done, "minutes": minutes,
            "days": int(days), "goal": focus_goal(st)}


def plan_load_text(st=None):
    st = load() if st is None else st
    d = plan_load(st)
    lines = ["📅 <b>خطة النهارده بالوقت</b>", ""]
    if not d["items"]:
        lines.append("مفيش ملفات في خطة النهارده — <code>/plan</code>")
        return "\n".join(lines)
    lines.append("خطتك: <b>%d</b> ملف" % d["items"])
    if not d["files_done"]:
        lines.append("")
        lines.append("لسه مفيش ملفات مخلّصة في آخر %d يوم — مش عارف أحسب وقتك." % d["days"])
        lines.append("اقتراح: ابدأ بـ٢٥ دقيقة: <code>/focus</code>")
        return "\n".join(lines)
    lines.append("متوسط الملف عندك: <b>%d</b> دقيقة (من %d ملف · %d دقيقة)"
                 % (int(round(d["per_file"])), d["files_done"], d["minutes"]))
    lines.append("يعني خطة النهارده محتاجة حوالي <b>%d</b> دقيقة."
                 % int(round(d["need"])))
    lines.append("متوسط تركيزك اليومي: <b>%d</b> دقيقة." % int(round(d["avg_day"])))
    lines.append("")
    if d["need"] > d["avg_day"] * 1.2 and d["avg_day"] > 0:
        over = d["need"] - d["avg_day"]
        lines.append("⚠️ خطتك أكبر من وقتك بـ%d دقيقة." % int(round(over)))
        lines.append("يا تاخد ملف أقل النهارده، يا تعمل جلستين: <code>/focus</code>")
    elif d["avg_day"] > d["need"] * 1.5 and d["need"] > 0:
        lines.append("✅ عندك وقت زيادة — تقدر تاخد ملف كمان من <code>/plan</code>")
    else:
        lines.append("✅ خطتك مناسبة لوقتك — ابدأ بأول ملف.")
    if d["goal"]:
        lines.append("هدف تركيزك النهارده: %d دقيقة." % d["goal"])
    return "\n".join(lines)


# ------------------------------------------------------------------ حمل كل امتحان
def exam_load(st=None):
    """لكل امتحان: فاضل كام ملف وكام يوم، وكام ملف في اليوم."""
    st = load() if st is None else st
    td = now_local().date()
    items = st.get("items") or {}
    out = []
    for sid, day in (st.get("exams") or {}).items():
        if not section(sid):
            continue
        try:
            dd = dt.date.fromisoformat(str(day)[:10])
        except (TypeError, ValueError):
            continue
        left = 0
        for it in (section_full(sid) or {}).get("items") or []:
            rec = items.get(key(sid, it.get("t"))) or {}
            if not rec.get("done"):
                left += 1
        days = (dd - td).days
        out.append({"sid": sid, "name": (section(sid) or {}).get("n") or sid,
                    "d": dd.isoformat(), "days": days, "left": left,
                    "need": (left / float(days)) if days > 0 and left else None})
    out.sort(key=lambda r: r["days"])
    return out


def exam_load_text(st=None):
    st = load() if st is None else st
    rows = exam_load(st)
    lines = ["🎯 <b>حمل امتحاناتك</b>", ""]
    if not rows:
        lines.append("مفيش امتحانات مسجلة.")
        lines.append("")
        lines.append("سجّل: <code>/exam fiqh 2027-01-05</code>")
        return "\n".join(lines)
    total = 0
    for r in rows:
        when = ("النهارده" if r["days"] == 0 else
                ("فاضل %d يوم" % r["days"] if r["days"] > 0 else "عدّى"))
        if r["left"] and r["need"]:
            tail = "%d ملف · محتاج %0.1f/يوم" % (r["left"], r["need"])
        elif r["left"]:
            tail = "%d ملف · الوقت ضيق" % r["left"]
        else:
            tail = "خلصت ملفاته ✅"
        lines.append("• <b>%s</b> — %s · %s" % (_esc(r["name"]), when, tail))
        if r["days"] >= 0:
            total += r["left"]
    lines.append("")
    lines.append("إجمالي الملفات الباقية: <b>%d</b>" % total)
    soon = [r for r in rows if 0 <= r["days"] <= 7 and r["left"]]
    if soon:
        lines.append("⚠️ أقرب امتحان فيه شغل: <b>%s</b> — <code>/examtopics</code>"
                     % _esc(soon[0]["name"]))
    return "\n".join(lines)


# ------------------------------------------------------------------ تنويع موادك
def variety(st=None, days=7):
    """توزيع شغلك على المواد في آخر كام يوم."""
    st = load() if st is None else st
    td = now_local().date()
    start = (td - dt.timedelta(days=max(1, int(days)) - 1)).isoformat()
    per = {}
    for k, rec in (st.get("items") or {}).items():
        done = str((rec or {}).get("done") or "")[:10]
        if not done or done < start:
            continue
        sid = k.partition("::")[0]
        per[sid] = per.get(sid, 0) + 1
    total = sum(per.values())
    rows = []
    for sid, n in per.items():
        rows.append({"sid": sid, "name": (section(sid) or {}).get("n") or sid, "n": n,
                     "pct": int(round(100.0 * n / total)) if total else 0})
    rows.sort(key=lambda r: -r["n"])
    subjects = [s.get("k") for s in SECTIONS if s.get("k")]
    touched = set(per.keys())
    return {"rows": rows, "total": total, "days": int(days),
            "subjects": len(subjects), "touched": len(touched),
            "missing": [s for s in subjects if s not in touched]}


def variety_text(st=None):
    st = load() if st is None else st
    d = variety(st)
    lines = ["🎨 <b>تنويع موادك</b> — آخر %d يوم" % d["days"], ""]
    if not d["total"]:
        lines.append("مفيش ملفات مخلّصة في الفترة دي.")
        lines.append("")
        lines.append("خطة النهارده: <code>/plan</code>")
        return "\n".join(lines)
    lines.append("خلّصت <b>%d</b> ملف من <b>%d</b> مادة (عندك %d مادة)."
                 % (d["total"], d["touched"], d["subjects"]))
    lines.append("")
    for r in d["rows"]:
        lines.append("• %s — %d ملف (%d%%)" % (_esc(r["name"]), r["n"], r["pct"]))
    lines.append("")
    top = d["rows"][0]
    if d["touched"] == 1:
        lines.append("⚠️ مادة واحدة بس في الفترة دي — جرّب مادة تانية بكرة.")
    elif top["pct"] >= 70:
        lines.append("⚠️ %d%% من شغلك في <b>%s</b> لوحدها." % (top["pct"], _esc(top["name"])))
        lines.append("نوّع شوية — الدماغ بتثبّت أكتر لما تبدّل بين المواد.")
    else:
        lines.append("✅ توزيعك متوازن.")
    if d["missing"]:
        names = [(section(s) or {}).get("n") or s for s in d["missing"]][:3]
        lines.append("")
        lines.append("💡 مواد ما لمستهاش: %s" % "، ".join(_esc(n) for n in names))
    return "\n".join(lines)


# ------------------------------------------------------------------ الصعب لكل مادة
def hard_mix(st=None):
    """لكل مادة: كام ملف صعب خلصته وكام لسه."""
    st = load() if st is None else st
    per = {}
    for sid, _idx, title, done in (hard_items(st) or []):
        rec = per.setdefault(sid, {"sid": sid, "name": (section(sid) or {}).get("n") or sid,
                                   "open": 0, "done": 0, "total_files": 0})
        if done:
            rec["done"] += 1
        else:
            rec["open"] += 1
    for sid, rec in per.items():
        rec["total_files"] = len((section_full(sid) or {}).get("items") or [])
    out = sorted(per.values(), key=lambda r: (-r["open"], -r["done"]))
    return out


def hard_mix_text(st=None):
    st = load() if st is None else st
    rows = hard_mix(st)
    lines = ["🔥 <b>الصعب لكل مادة</b>", ""]
    if not rows:
        lines.append("مفيش ملفات معلّمة صعبة.")
        lines.append("")
        lines.append("علّم ملف صعب من <code>/hard</code>")
        return "\n".join(lines)
    total_open = sum(r["open"] for r in rows)
    total_done = sum(r["done"] for r in rows)
    lines.append("الصعب كله: <b>%d</b> ملف · خلصت <b>%d</b> · فاضل <b>%d</b>"
                 % (total_open + total_done, total_done, total_open))
    lines.append("")
    for r in rows:
        share = int(round(100.0 * (r["open"] + r["done"]) / r["total_files"])) if r["total_files"] else 0
        lines.append("• <b>%s</b> — خلصت %d · فاضل %d (%d%% من ملفاتها صعب)"
                     % (_esc(r["name"]), r["done"], r["open"], share))
    lines.append("")
    if total_open:
        top = rows[0]
        lines.append("💡 ابدأ بـ<b>%s</b>: فاضل %d ملف صعب." % (_esc(top["name"]), top["open"]))
        lines.append("خد أول واحد في جلسة: <code>/focus</code>")
    else:
        lines.append("🎉 خلّصت كل الصعب — علّم ملفات جديدة من <code>/hard</code>")
    return "\n".join(lines)


# ------------------------------------------------------------------ طاقتك حسب يوم الأسبوع
DAY_NAMES = ["السبت", "الأحد", "الاثنين", "الثلاثاء", "الأربعاء", "الخميس", "الجمعة"]


def mood_day(st=None, days=42):
    """متوسط طاقتك في كل يوم من أيام الأسبوع."""
    st = load() if st is None else st
    mood = st.get("mood") or {}
    td = now_local().date()
    start = (td - dt.timedelta(days=max(7, int(days)) - 1)).isoformat()
    per = {}
    for day, mv in mood.items():
        d = str(day)[:10]
        if d < start:
            continue
        try:
            dd = dt.date.fromisoformat(d)
            v = int(mv)
        except (TypeError, ValueError):
            continue
        idx = (dd.weekday() + 2) % 7  # السبت = 0
        b = per.setdefault(idx, {"n": 0, "sum": 0})
        b["n"] += 1
        b["sum"] += v
    out = []
    for idx in range(7):
        b = per.get(idx)
        out.append({"i": idx, "name": DAY_NAMES[idx],
                    "n": b["n"] if b else 0,
                    "avg": (b["sum"] / float(b["n"])) if b else 0.0})
    return out


def mood_day_text(st=None):
    st = load() if st is None else st
    rows = mood_day(st)
    lines = ["🔋 <b>طاقتك حسب يوم الأسبوع</b>", ""]
    if not any(r["n"] for r in rows):
        lines.append("مفيش طاقة مسجلة لسه.")
        lines.append("")
        lines.append("سجّل كل يوم: <code>/mood 1..5</code>")
        return "\n".join(lines)
    for r in rows:
        if not r["n"]:
            lines.append("• %s — مفيش تسجيل" % r["name"])
            continue
        lines.append("• %s — %s <b>%0.1f</b> من ٥ (%d يوم)"
                     % (r["name"], "█" * max(1, int(round(r["avg"]))), r["avg"], r["n"]))
    have = [r for r in rows if r["n"]]
    if len(have) >= 2:
        best = max(have, key=lambda r: (r["avg"], r["n"]))
        worst = min(have, key=lambda r: (r["avg"], -r["n"]))
        lines.append("")
        lines.append("🏆 أحسن يوم طاقة: <b>%s</b> (%0.1f)" % (best["name"], best["avg"]))
        if worst["i"] != best["i"]:
            lines.append("😴 أقل يوم: <b>%s</b> (%0.1f)" % (worst["name"], worst["avg"]))
            lines.append("خطّط التقيل في «%s» والخفيف في «%s»." % (best["name"], worst["name"]))
    return "\n".join(lines)


# ------------------------------------------------------------------ أنهي ملاحظات بتشتغل
def notes_top(st=None, limit=6):
    """لكل مادة: عدد الملاحظات، ومتوسط المراجعات، ونسبة اللي بتفتكرها."""
    st = load() if st is None else st
    srs = st.get("notes_srs") or {}
    per = {}
    for k, note in (st.get("notes") or {}).items():
        if not isinstance(note, str) or not note.strip():
            continue
        sid = k.partition("::")[0]
        rec = srs.get(k) or {}
        b = per.setdefault(sid, {"sid": sid, "name": (section(sid) or {}).get("n") or sid,
                                 "notes": 0, "reps": 0, "reviewed": 0})
        b["notes"] += 1
        try:
            reps = int(rec.get("reps") or 0)
        except (TypeError, ValueError):
            reps = 0
        b["reps"] += reps
        if rec.get("last"):
            b["reviewed"] += 1
    out = []
    for b in per.values():
        b["avg_reps"] = (b["reps"] / float(b["notes"])) if b["notes"] else 0.0
        b["pct"] = int(round(100.0 * b["reviewed"] / b["notes"])) if b["notes"] else 0
        out.append(b)
    out.sort(key=lambda r: (-r["avg_reps"], -r["notes"]))
    return out[:int(limit)]


def notes_top_text(st=None):
    st = load() if st is None else st
    rows = notes_top(st)
    lines = ["📝 <b>أنهي ملاحظات بتشتغل معاك</b>", ""]
    if not rows:
        lines.append("مفيش ملاحظات مكتوبة.")
        lines.append("")
        lines.append("اكتب: <code>/note fiqh أول درس</code>")
        return "\n".join(lines)
    for r in rows:
        lines.append("• <b>%s</b> — %d ملاحظة · %d%% اتراجعت · متوسط %0.1f مراجعة"
                     % (_esc(r["name"]), r["notes"], r["pct"], r["avg_reps"]))
    lines.append("")
    best = rows[0]
    if best["avg_reps"] > 0:
        lines.append("💡 ملاحظات <b>%s</b> هي اللي بتتراجع أكتر — كمّل عليها."
                     % _esc(best["name"]))
    else:
        lines.append("💡 لسه مفيش ملاحظة اتراجعت — ابدأ: <code>/flash</code>")
    idle = [r for r in rows if r["pct"] == 0]
    if idle:
        lines.append("⚠️ مواد ملاحظاتها ما اتراجعتش: %s"
                     % "، ".join(_esc(r["name"]) for r in idle[:3]))
    return "\n".join(lines)


# ------------------------------------------------------------------ نومك حسب يوم الأسبوع
def sleep_day(st=None, days=42):
    """متوسط ساعات نومك في كل يوم من أيام الأسبوع (السبت أول)."""
    st = load() if st is None else st
    sleep = st.get("sleep") or {}
    td = now_local().date()
    start = (td - dt.timedelta(days=max(7, int(days)) - 1)).isoformat()
    per = {}
    for day, hv in sleep.items():
        d = str(day)[:10]
        if d < start:
            continue
        try:
            dd = dt.date.fromisoformat(d)
            v = float(hv)
        except (TypeError, ValueError):
            continue
        idx = (dd.weekday() + 2) % 7
        b = per.setdefault(idx, {"n": 0, "sum": 0.0})
        b["n"] += 1
        b["sum"] += v
    out = []
    for idx in range(7):
        b = per.get(idx)
        out.append({"i": idx, "name": DAY_NAMES[idx],
                    "n": b["n"] if b else 0,
                    "avg": (b["sum"] / b["n"]) if b else 0.0})
    return out


def sleep_day_text(st=None):
    st = load() if st is None else st
    rows = sleep_day(st)
    lines = ["😴 <b>نومك حسب يوم الأسبوع</b>", ""]
    if not any(r["n"] for r in rows):
        lines.append("مفيش نوم مسجل لسه.")
        lines.append("")
        lines.append("سجّل كل يوم: <code>/sleep 7.5</code>")
        return "\n".join(lines)
    for r in rows:
        if not r["n"]:
            lines.append("• %s — مفيش تسجيل" % r["name"])
            continue
        lines.append("• %s — %s <b>%0.1f</b> ساعة (%d ليلة)"
                     % (r["name"], "█" * max(1, int(round(r["avg"]))), r["avg"], r["n"]))
    have = [r for r in rows if r["n"]]
    if len(have) >= 2:
        best = max(have, key=lambda r: (r["avg"], r["n"]))
        worst = min(have, key=lambda r: (r["avg"], -r["n"]))
        lines.append("")
        lines.append("🏆 أكتر يوم بتنام فيه: <b>%s</b> (%0.1f ساعة)"
                     % (best["name"], best["avg"]))
        if worst["i"] != best["i"]:
            lines.append("⚠️ أقل يوم: <b>%s</b> (%0.1f) — حاول تنام بدري فيه."
                         % (worst["name"], worst["avg"]))
    return "\n".join(lines)


# ------------------------------------------------------------------ ملاحظة على غلطة في البنك
def add_bank_note(index, body, st=None):
    """يحط ملاحظة على غلطة مفتوحة في بنك الغلطات."""
    st = st or load()
    body = str(body or "").strip()
    if not body:
        return False, "اكتب نص الملاحظة بعد الرقم."
    try:
        want = int(str(index).strip())
    except (TypeError, ValueError):
        return False, "اكتب رقم الغلطة من القائمة: <code>/mbnote 1 ملاحظتك</code>"
    rows = mistake_bank_rows(st)
    if want < 1 or want > len(rows):
        return False, "مفيش غلطة بالرقم ده — عندك %d غلطة مفتوحة." % len(rows)
    target = rows[want - 1]
    for it in (st.get("mistake_bank") or []):
        if (not it.get("fixed") and str(it.get("sid") or "") == target["sid"]
                and str(it.get("what") or "") == target["what"]):
            it["note"] = body[:200]
            save(st)
            return True, "📝 اتكتبت ملاحظة على «%s»." % _clip(target["what"], 40)
    return False, "مش لاقي الغلطة دي — جرّب تحدّث القائمة."


# ------------------------------------------------------------------ سلسلة إغلاق الغلطات
def mb_streak(st=None, days=60):
    """أيام ورا بعض قفلت فيها غلطة واحدة على الأقل من البنك."""
    st = load() if st is None else st
    closed = set()
    for it in (st.get("mistake_bank") or []):
        if not isinstance(it, dict):
            continue
        f = str(it.get("fixed") or "")[:10]
        if f:
            closed.add(f)
    td = now_local().date()
    probe = td
    if td.isoformat() not in closed:
        probe = td - dt.timedelta(days=1)
    streak = 0
    while probe.isoformat() in closed and streak < int(days):
        streak += 1
        probe = probe - dt.timedelta(days=1)
    best = 0
    run = 0
    prev = None
    for d in sorted(closed):
        try:
            dd = dt.date.fromisoformat(d)
        except ValueError:
            continue
        run = run + 1 if (prev is not None and (dd - prev).days == 1) else 1
        best = max(best, run)
        prev = dd
    return {"streak": streak, "best": best, "days": len(closed),
            "today": td.isoformat() in closed}


def mb_streak_text(st=None):
    st = load() if st is None else st
    d = mb_streak(st)
    open_rows = mistake_bank_rows(st)
    lines = ["🧾 <b>سلسلة إغلاق الغلطات</b>", ""]
    if not d["days"] and not open_rows:
        lines.append("مفيش غلطات في البنك لسه.")
        lines.append("")
        lines.append("سجّل: <code>/mb fiqh نسيت الترتيب</code>")
        return "\n".join(lines)
    lines.append("سلسلتك: <b>%d</b> يوم ورا بعض" % d["streak"])
    lines.append("أطول سلسلة: <b>%d</b> · أيام قفلت فيها غلطات: <b>%d</b>"
                 % (d["best"], d["days"]))
    lines.append("مفتوح عندك: <b>%d</b> غلطة" % len(open_rows))
    lines.append("")
    if d["today"]:
        lines.append("✅ قفلت غلطة النهارده — السلسلة مكملة.")
    elif open_rows:
        lines.append("⚠️ لسه ما قفلتش غلطة النهارده — <code>/mb</code> واختار واحدة.")
        lines.append("اقفلها: <code>/mbfix 1</code>")
    else:
        lines.append("مفيش غلطات مفتوحة — سجّل غلطة جديدة لما تغلط.")
    return "\n".join(lines)


# ------------------------------------------------------------------ ابدأ إيه دلوقتي
def start_now(st=None):
    """اختيار واحد للبداية دلوقتي: امتحان قريب → مادة الامتحان، وإلا الصعب، وإلا أول الخطة."""
    st = load() if st is None else st
    td = now_local().date()
    exams = []
    for sid, day in (st.get("exams") or {}).items():
        if not section(sid):
            continue
        try:
            dd = dt.date.fromisoformat(str(day)[:10])
        except (TypeError, ValueError):
            continue
        days = (dd - td).days
        if days >= 0:
            exams.append({"sid": sid, "days": days})
    exams.sort(key=lambda r: r["days"])
    near = exams[0] if exams and exams[0]["days"] <= 7 else None
    items = plan_items(5, st) or []
    chosen = None
    reason = ""
    if near:
        for sid, _idx, title in items:
            if sid == near["sid"]:
                chosen = (sid, title)
                reason = "امتحان %s فاضل %d يوم" % ((section(near["sid"]) or {}).get("n")
                                                    or near["sid"], near["days"])
                break
        if not chosen:
            for it in (section_full(near["sid"]) or {}).get("items") or []:
                rec = st["items"].get(key(near["sid"], it.get("t"))) or {}
                if not rec.get("done"):
                    chosen = (near["sid"], it.get("t"))
                    reason = "أول ملف لسه مفتوح في مادة الامتحان"
                    break
    if not chosen:
        for sid, _idx, title in items:
            try:
                hard = bool(is_hard(sid, title, st))
            except Exception:  # noqa: BLE001
                hard = False
            if hard:
                chosen = (sid, title)
                reason = "ملف صعب في خطتك — ابدأ بيه وإنت فاضي"
                break
    if not chosen and items:
        chosen = (items[0][0], items[0][2])
        reason = "أول ملف في خطة النهارده"
    return {"chosen": chosen, "reason": reason,
            "name": (section(chosen[0]) or {}).get("n") if chosen else "",
            "exam": near, "mood": (st.get("mood") or {}).get(today())}


def start_now_text(st=None):
    st = load() if st is None else st
    d = start_now(st)
    lines = ["▶️ <b>ابدأ إيه دلوقتي</b>", ""]
    if not d["chosen"]:
        lines.append("مفيش ملفات في خطتك — <code>/plan</code> أو ضيف ملف: <code>/add fiqh درس</code>")
        return "\n".join(lines)
    lines.append("ابدأ بـ: <b>%s</b> — %s" % (_clip(str(d["chosen"][1]), 44),
                                              _esc(str(d["name"] or ""))))
    lines.append("<i>%s</i>" % d["reason"])
    lines.append("")
    try:
        mood = int(d["mood"]) if d["mood"] is not None else None
    except (TypeError, ValueError):
        mood = None
    if mood is not None and mood <= 2:
        lines.append("طاقتك واطية — ٢٥ دقيقة وخلاص: <code>/focus</code>")
    elif mood is not None and mood >= 4:
        lines.append("طاقتك عالية — ٤٥ دقيقة: <code>/focus</code>")
    else:
        lines.append("٢٥ دقيقة: <code>/focus</code> — وبعدها قولّي خلّصت.")
    return "\n".join(lines)


# ------------------------------------------------- زخم الأيام (دورة ١١٤)
def momentum_window(st=None, days=3):
    """(آخر N يوم، الـN اللي قبلهم، N) — دقايق/جلسات/ملفات/غلطات."""
    st = st or load()
    try:
        days = int(days)
    except (TypeError, ValueError):
        days = 3
    days = max(1, min(14, days))
    today_d = dt.date.fromisoformat(today())
    cur = {"min": 0, "sessions": 0, "files": 0, "misses": 0}
    prev = {"min": 0, "sessions": 0, "files": 0, "misses": 0}
    start_cur = (today_d - dt.timedelta(days=days - 1)).isoformat()
    start_prev = (today_d - dt.timedelta(days=2 * days - 1)).isoformat()

    def bucket(day):
        day = str(day or "")[:10]
        if len(day) != 10:
            return None
        if day >= start_cur:
            return cur
        if day >= start_prev:
            return prev
        return None

    for d, m in (st.get("minutes_by_day") or {}).items():
        b = bucket(d)
        if b is None:
            continue
        try:
            b["min"] += int(m or 0)
        except (TypeError, ValueError):
            pass
    for r in (st.get("sessions_log") or []):
        if not isinstance(r, dict):
            continue
        b = bucket(r.get("ts"))
        if b is not None:
            b["sessions"] += 1
    for v in (st.get("items") or {}).values():
        if not isinstance(v, dict):
            continue
        b = bucket(v.get("done"))
        if b is not None:
            b["files"] += 1
    for r in (st.get("misses") or []):
        if not isinstance(r, dict):
            continue
        b = bucket(r.get("d"))
        if b is not None:
            b["misses"] += 1
    return cur, prev, days


def momentum_text(st=None, days=3):
    st = load() if st is None else st
    cur, prev, days = momentum_window(st, days)
    lines = ["🚀 <b>زخمك</b> — آخر %d يوم مقابل الـ%d اللي قبلهم" % (days, days), ""]
    rows = [("دقايق تركيز", "min", "دقيقة"), ("جلسات", "sessions", "جلسة"),
            ("ملفات خلصتها", "files", "ملف")]
    up = 0
    for label, key, unit in rows:
        a, b = cur[key], prev[key]
        mark = "🟢" if a > b else ("🔴" if a < b else "⚪")
        diff = a - b
        tail = (" (+%d)" % diff) if diff > 0 else ((" (%d)" % diff) if diff < 0 else "")
        lines.append("%s %s: <b>%d</b> %s · قبلها <b>%d</b>%s"
                     % (mark, label, a, unit, b, tail))
        if a > b:
            up += 1
    if cur["misses"] or prev["misses"]:
        lines.append("")
        lines.append("غلطات مسجلة: <b>%d</b> · قبلها <b>%d</b>"
                     % (cur["misses"], prev["misses"]))
    lines.append("")
    if not any(cur.values()) and not any(prev.values()):
        lines.append("مفيش نشاط في الفترتين — ابدأ بجلسة ٢٥ دقيقة: <code>/focus 25</code>")
    elif up >= 2:
        lines.append("🔼 الزخم طالع في %d من ٣ — كمّل بنفس الإيقاع." % up)
    elif up == 1:
        lines.append("➡️ الزخم ثابت تقريبًا — زوّد جلسة واحدة النهارده.")
    else:
        lines.append("🔽 الزخم نازل — أصغر خطوة: <code>/startnow</code>")
    return "\n".join(lines)


# ------------------------------------------------- طاقتي مقابل شغلي (دورة ١١٤)
def mood_work_rows(st=None, days=60):
    """متوسط الدقايق والملفات لكل مستوى طاقة — [(مستوى، أيام، دقايق، ملفات)]."""
    st = st or load()
    try:
        days = max(7, min(180, int(days)))
    except (TypeError, ValueError):
        days = 60
    start = (dt.date.fromisoformat(today()) - dt.timedelta(days=days - 1)).isoformat()
    files = {}
    for v in (st.get("items") or {}).values():
        if not isinstance(v, dict):
            continue
        d = str(v.get("done") or "")[:10]
        if d:
            files[d] = files.get(d, 0) + 1
    mins = {}
    for d, m in (st.get("minutes_by_day") or {}).items():
        try:
            mins[str(d)[:10]] = int(m or 0)
        except (TypeError, ValueError):
            pass
    buckets = {}
    for d, val in (st.get("mood") or {}).items():
        day = str(d)[:10]
        if len(day) != 10 or day < start:
            continue
        try:
            lvl = int(val)
        except (TypeError, ValueError):
            continue
        if not (1 <= lvl <= 5):
            continue
        b = buckets.setdefault(lvl, {"days": 0, "min": 0, "files": 0})
        b["days"] += 1
        b["min"] += mins.get(day, 0)
        b["files"] += files.get(day, 0)
    out = []
    for lvl in sorted(buckets):
        b = buckets[lvl]
        out.append((lvl, b["days"],
                    int(round(b["min"] / float(b["days"]))),
                    round(b["files"] / float(b["days"]), 1)))
    return out


MOOD_WORK_NAMES = {1: "١ — تعبان", 2: "٢ — واطي", 3: "٣ — عادي",
                   4: "٤ — كويس", 5: "٥ — نشيط"}


def mood_work_text(st=None, days=60):
    st = load() if st is None else st
    rows = mood_work_rows(st, days)
    lines = ["🔋 <b>طاقتك مقابل شغلك</b> — آخر %d يوم" % int(days), ""]
    if not rows:
        lines.append("لسه مسجلتش طاقتك كل يوم.")
        lines.append("سجلها: <code>/mood 4</code> — وبعدها شوف الفرق.")
        return "\n".join(lines)
    lines.append("متوسط اليوم لكل مستوى طاقة:")
    lines.append("")
    for lvl, n, avg_min, avg_files in rows:
        lines.append("• <b>%s</b> — %d يوم · %d دقيقة/يوم · %g ملف/يوم"
                     % (MOOD_WORK_NAMES.get(lvl, str(lvl)), n, avg_min, avg_files))
    lines.append("")
    best = max(rows, key=lambda r: (r[2], r[3]))
    worst = min(rows, key=lambda r: (r[2], r[3]))
    if best[0] != worst[0] and (best[2] - worst[2]) >= 10:
        lines.append("أحسن شغل في أيام «%s» (%d دقيقة) وأقل في «%s» (%d دقيقة)."
                     % (MOOD_WORK_NAMES.get(best[0], best[0]), best[2],
                        MOOD_WORK_NAMES.get(worst[0], worst[0]), worst[2]))
        lines.append("في الأيام الواطية قلّل الهدف: <code>/moodplan</code>")
    else:
        lines.append("إنتاجك مش متأثر كتير بطاقتك — عاش.")
    if len(rows) < 2:
        lines.append("")
        lines.append("سجل طاقتك كام يوم كمان عشان المقارنة تبقى أوضح: <code>/mood 3</code>")
    return "\n".join(lines)


# ------------------------------------------------- جلساتك القصيرة (دورة ١١٥)
def fragment_stats(st=None, days=30, short=10):
    """جلسات أقل من short دقيقة في آخر days يوم."""
    st = st or load()
    try:
        days = max(1, min(180, int(days)))
    except (TypeError, ValueError):
        days = 30
    start = (dt.date.fromisoformat(today()) - dt.timedelta(days=days - 1)).isoformat()
    out = {"days": days, "short": short, "total": 0, "short_n": 0, "short_min": 0,
           "long_n": 0, "long_min": 0, "avg": 0}
    for r in (st.get("sessions_log") or []):
        if not isinstance(r, dict):
            continue
        d = str(r.get("ts") or "")[:10]
        if len(d) != 10 or d < start:
            continue
        try:
            m = int(r.get("min") or 0)
        except (TypeError, ValueError):
            continue
        if m <= 0:
            continue
        out["total"] += 1
        if m < short:
            out["short_n"] += 1
            out["short_min"] += m
        else:
            out["long_n"] += 1
            out["long_min"] += m
    if out["total"]:
        out["avg"] = int(round((out["short_min"] + out["long_min"]) / float(out["total"])))
    return out


def fragments_text(st=None, days=30):
    st = load() if st is None else st
    f = fragment_stats(st, days)
    lines = ["⏱ <b>جلساتك القصيرة</b> — آخر %d يوم" % f["days"], ""]
    if not f["total"]:
        lines.append("مفيش جلسات مسجلة في الفترة دي.")
        lines.append("ابدأ واحدة: <code>/focus 25</code>")
        return "\n".join(lines)
    share = int(round(100.0 * f["short_n"] / f["total"]))
    lines.append("جلساتك: <b>%d</b> — متوسط الجلسة <b>%d</b> دقيقة."
                 % (f["total"], f["avg"]))
    lines.append("")
    lines.append("• أقل من %d دقيقة: <b>%d</b> جلسة (%d%%) · %d دقيقة"
                 % (f["short"], f["short_n"], share, f["short_min"]))
    lines.append("• %d دقيقة وأكتر: <b>%d</b> جلسة · %d دقيقة"
                 % (f["short"], f["long_n"], f["long_min"]))
    lines.append("")
    if not f["short_n"]:
        lines.append("مفيش جلسات قصيرة — تركيزك ماشي صح 💪")
    elif share >= 50:
        lines.append("أكتر من نص جلساتك قصيرة — التركيز بيتقطع بسرعة.")
        lines.append("جرّب جلسة واحدة طويلة النهارده: <code>/focus 25</code>")
    elif share >= 25:
        lines.append("ربع جلساتك تقريبًا قصيرة — عادي، بس خلّي الأساسي طويل: "
                     "<code>/focus 25</code>")
    else:
        lines.append("نسبة الجلسات القصيرة قليلة — تمام.")
    if f["avg"] and f["avg"] < 12:
        lines.append("")
        lines.append("متوسطك أقل من ١٢ دقيقة — ابدأ بـ١٠ وكمّل: <code>/sprint</code>")
    return "\n".join(lines)


# ------------------------------------------------- أجزاء يومك (دورة ١١٥)
DAY_PARTS = [("الصبح (٥–١١)", 5, 11), ("الضهر (١٢–٤)", 12, 16),
             ("بالليل (٥–٩)", 17, 21), ("بعد نص الليل (١٠–٤)", 22, 4)]


def daypart_rows(st=None, days=30):
    """دقايق وجلسات كل جزء من اليوم — [(اسم، دقايق، جلسات)]."""
    st = st or load()
    try:
        days = max(1, min(180, int(days)))
    except (TypeError, ValueError):
        days = 30
    start = (dt.date.fromisoformat(today()) - dt.timedelta(days=days - 1)).isoformat()
    mins = [0] * len(DAY_PARTS)
    counts = [0] * len(DAY_PARTS)
    for r in (st.get("sessions_log") or []):
        if not isinstance(r, dict):
            continue
        ts = str(r.get("ts") or "")
        if len(ts) < 13 or ts[:10] < start:
            continue
        try:
            hour = int(ts[11:13])
            m = int(r.get("min") or 0)
        except (TypeError, ValueError):
            continue
        if m <= 0:
            continue
        for i, (_label, h1, h2) in enumerate(DAY_PARTS):
            inside = (h1 <= hour <= h2) if h1 <= h2 else (hour >= h1 or hour <= h2)
            if inside:
                mins[i] += m
                counts[i] += 1
                break
    return [(DAY_PARTS[i][0], mins[i], counts[i]) for i in range(len(DAY_PARTS))]


def dayparts_text(st=None, days=30):
    st = load() if st is None else st
    rows = daypart_rows(st, days)
    total = sum(r[1] for r in rows)
    lines = ["🕐 <b>أجزاء يومك</b> — آخر %d يوم" % int(days), ""]
    if not total:
        lines.append("مفيش جلسات في الفترة دي — <code>/focus 25</code>")
        return "\n".join(lines)
    lines.append("إجمالي <b>%d</b> دقيقة على %d جلسة." % (total, sum(r[2] for r in rows)))
    lines.append("")
    for label, m, n in rows:
        pct = int(round(100.0 * m / total))
        bars = "█" * max(0, int(round(pct / 10.0)))
        lines.append("• <b>%s</b> — %d دقيقة (%d%%) · %d جلسة %s"
                     % (label, m, pct, n, bars))
    best = max(rows, key=lambda r: r[1])
    weak = [r for r in rows if not r[1]]
    lines.append("")
    lines.append("أكتر وقت بتذاكر فيه: <b>%s</b>." % best[0])
    if weak:
        lines.append("مبتذاكرش خالص: %s." % " · ".join(w[0] for w in weak))
        lines.append("جرّب جلسة قصيرة في وقت فاضي: <code>/focus 10</code>")
    if best[1] and best[1] * 2 >= total:
        lines.append("أكتر من نص شغلك في جزء واحد — لو ده متعبك، وزّع: <code>/planpace</code>")
    return "\n".join(lines)


# ------------------------------------------------- تكرارات (دورة ١١٦)
def dupes_report(st=None):
    """تكرارات محتملة: درجات متطابقة، ملفات بنفس الاسم، غلطات وتذكيرات مكررة."""
    st = st or load()
    dup_grades = []
    for sid, rows in (st.get("grades") or {}).items():
        seen = {}
        for g in (rows or []):
            if not isinstance(g, dict):
                continue
            k = (str(g.get("s")), str(g.get("m")), str(g.get("t") or ""), str(g.get("d") or ""))
            seen[k] = seen.get(k, 0) + 1
        for k, n in seen.items():
            if n > 1:
                dup_grades.append({"sid": sid, "n": n, "s": k[0], "m": k[1],
                                   "t": k[2], "d": k[3]})
    dup_items = []
    titles = {}
    for sid, _idx, item in all_items():
        t = str((item or {}).get("t") or "").strip()
        if not t:
            continue
        k = (sid, t)
        titles[k] = titles.get(k, 0) + 1
    for (sid, t), n in titles.items():
        if n > 1:
            dup_items.append({"sid": sid, "t": t, "n": n})
    dup_misses = []
    seen_m = {}
    for r in (st.get("misses") or []):
        if not isinstance(r, dict):
            continue
        k = (str(r.get("d") or ""), str(r.get("sid") or ""), str(r.get("why") or ""))
        seen_m[k] = seen_m.get(k, 0) + 1
    for k, n in seen_m.items():
        if n > 1:
            dup_misses.append({"d": k[0], "sid": k[1], "why": k[2], "n": n})
    dup_rem = []
    seen_r = {}
    for r in (st.get("reminders") or []):
        if not isinstance(r, dict):
            continue
        k = (str(r.get("at") or ""), str(r.get("t") or ""))
        seen_r[k] = seen_r.get(k, 0) + 1
    for k, n in seen_r.items():
        if n > 1:
            dup_rem.append({"at": k[0], "t": k[1], "n": n})
    return {"grades": dup_grades, "items": dup_items, "misses": dup_misses,
            "reminders": dup_rem}


def dupes_text(st=None):
    st = load() if st is None else st
    d = dupes_report(st)
    total = (len(d["grades"]) + len(d["items"]) + len(d["misses"]) + len(d["reminders"]))
    lines = ["🧹 <b>تكرارات في بياناتك</b>", ""]
    if not total:
        lines.append("مفيش تكرار واضح — بياناتك نضيفة ✅")
        lines.append("")
        lines.append("فحص كامل: <code>/health</code>")
        return "\n".join(lines)
    if d["grades"]:
        lines.append("📝 <b>درجات متطابقة</b>:")
        for g in d["grades"][:4]:
            name = (section(g["sid"]) or {}).get("n") or g["sid"]
            extra = (" · " + _esc(g["t"])) if g["t"] else ""
            lines.append("• %s — %s/%s%s ×%d <i>(%s)</i>"
                         % (_esc(name), _esc(g["s"]), _esc(g["m"]), extra,
                            g["n"], _esc(g["d"])))
        lines.append("<i>امسح الزيادة: <code>/delgrade</code></i>")
        lines.append("")
    if d["items"]:
        lines.append("📁 <b>ملفات بنفس الاسم في نفس المادة</b>:")
        for it in d["items"][:4]:
            name = (section(it["sid"]) or {}).get("n") or it["sid"]
            lines.append("• %s — «%s» ×%d" % (_esc(name), _esc(_clip(it["t"], 40)), it["n"]))
        lines.append("<i>راجع: <code>/myitems</code></i>")
        lines.append("")
    if d["misses"]:
        lines.append("⚠️ <b>غلطات مكررة بنفس السبب ونفس اليوم</b>:")
        for m in d["misses"][:3]:
            lines.append("• %s — «%s» ×%d <i>(%s)</i>"
                         % (_esc(m["sid"] or "—"), _esc(_clip(m["why"], 30)), m["n"],
                            _esc(m["d"])))
        lines.append("<i>راجع: <code>/mb</code></i>")
        lines.append("")
    if d["reminders"]:
        lines.append("⏰ <b>تذكيرات مكررة</b>:")
        for r in d["reminders"][:3]:
            lines.append("• %s — «%s» ×%d" % (_esc(r["at"] or "—"),
                                             _esc(_clip(r["t"], 30)), r["n"]))
        lines.append("<i>راجع: <code>/remind list</code></i>")
        lines.append("")
    lines.append("الإجمالي: <b>%d</b> تكرار محتمل." % total)
    return "\n".join(lines)


# ------------------------------------------------- وقت كل مادة (دورة ١١٦)
SUBJ_SLOTS = [("الصبح", 5, 11), ("الضهر", 12, 16),
              ("بالليل", 17, 21), ("بعد نص الليل", 22, 4)]


def subject_time_rows(st=None, days=60, min_sessions=2):
    """وقت كل مادة: أكتر جزء من اليوم بتذاكرها فيه — [(sid، اسم، الجزء، دقايق، إجمالي)]."""
    st = st or load()
    try:
        days = max(1, min(365, int(days)))
    except (TypeError, ValueError):
        days = 60
    start = (dt.date.fromisoformat(today()) - dt.timedelta(days=days - 1)).isoformat()
    owner = {}
    for sid, _idx, item in all_items():
        t = str((item or {}).get("t") or "").strip()
        if t and t not in owner:
            owner[t] = sid
    per = {}
    for r in (st.get("sessions_log") or []):
        if not isinstance(r, dict):
            continue
        ts = str(r.get("ts") or "")
        if len(ts) < 13 or ts[:10] < start:
            continue
        sid = owner.get(str(r.get("item") or "").strip())
        if not sid:
            continue
        try:
            hour = int(ts[11:13])
            m = int(r.get("min") or 0)
        except (TypeError, ValueError):
            continue
        if m <= 0:
            continue
        slot = None
        for label, h1, h2 in SUBJ_SLOTS:
            inside = (h1 <= hour <= h2) if h1 <= h2 else (hour >= h1 or hour <= h2)
            if inside:
                slot = label
                break
        if slot is None:
            continue
        d = per.setdefault(sid, {"total": 0, "n": 0, "slots": {}})
        d["total"] += m
        d["n"] += 1
        d["slots"][slot] = d["slots"].get(slot, 0) + m
    out = []
    for sid, d in per.items():
        if d["n"] < int(min_sessions) or not d["slots"]:
            continue
        slot = max(d["slots"].items(), key=lambda kv: kv[1])
        name = (section(sid) or {}).get("n") or sid
        out.append({"sid": sid, "name": name, "slot": slot[0], "slot_min": slot[1],
                    "total": d["total"], "sessions": d["n"]})
    out.sort(key=lambda r: -r["total"])
    return out


def subject_time_text(st=None, days=60):
    st = load() if st is None else st
    rows = subject_time_rows(st, days)
    lines = ["🕐 <b>وقت كل مادة</b> — آخر %d يوم" % int(days), ""]
    if not rows:
        lines.append("مفيش جلسات مربوطة بمواد في الفترة دي.")
        lines.append("ابدأ جلسة على ملف: <code>/focus fiqh 25</code>")
        return "\n".join(lines)
    for r in rows[:6]:
        share = int(round(100.0 * r["slot_min"] / r["total"])) if r["total"] else 0
        lines.append("• <b>%s</b> — أكتر وقت: %s (%d%% من %d دقيقة)"
                     % (_esc(r["name"]), r["slot"], share, r["total"]))
    lines.append("")
    slots = {}
    for r in rows:
        slots[r["slot"]] = slots.get(r["slot"], 0) + 1
    top_slot = max(slots.items(), key=lambda kv: kv[1])[0]
    lines.append("أغلب موادك بتذاكرها <b>%s</b>." % top_slot)
    if len(slots) == 1 and len(rows) >= 3:
        lines.append("كل موادك في نفس الوقت — جرّب مادة واحدة في وقت تاني: <code>/dayparts</code>")
    else:
        lines.append("لو مادة درجاتها بتنزل، جرّب تغيّر وقتها: <code>/besttime</code>")
    return "\n".join(lines)


# ------------------------------------------------- تكلفة الملف (دورة ١١٧)
def file_cost_rows(st=None, days=60, min_minutes=10):
    """متوسط الدقايق لكل ملف في كل مادة — [{"sid","name","min","files","avg"}]."""
    st = st or load()
    try:
        days = max(1, min(365, int(days)))
    except (TypeError, ValueError):
        days = 60
    start = (dt.date.fromisoformat(today()) - dt.timedelta(days=days - 1)).isoformat()
    owner = {}
    for sid, _idx, item in all_items():
        t = str((item or {}).get("t") or "").strip()
        if t and t not in owner:
            owner[t] = sid
    per = {}
    for r in (st.get("sessions_log") or []):
        if not isinstance(r, dict):
            continue
        ts = str(r.get("ts") or "")
        if len(ts) < 10 or ts[:10] < start:
            continue
        title = str(r.get("item") or "").strip()
        sid = owner.get(title)
        if not sid:
            continue
        try:
            m = int(r.get("min") or 0)
        except (TypeError, ValueError):
            continue
        if m <= 0:
            continue
        d = per.setdefault(sid, {"min": 0, "files": set()})
        d["min"] += m
        d["files"].add(title)
    out = []
    for sid, d in per.items():
        n = len(d["files"])
        if not n or d["min"] < int(min_minutes):
            continue
        out.append({"sid": sid, "name": (section(sid) or {}).get("n") or sid,
                    "min": d["min"], "files": n,
                    "avg": int(round(d["min"] / float(n)))})
    out.sort(key=lambda r: -r["avg"])
    return out


def file_cost_text(st=None, days=60):
    st = load() if st is None else st
    rows = file_cost_rows(st, days)
    lines = ["💸 <b>تكلفة الملف بالدقايق</b> — آخر %d يوم" % int(days), ""]
    if not rows:
        lines.append("مفيش جلسات مربوطة بملفات في الفترة دي.")
        lines.append("ابدأ جلسة على ملف: <code>/focus fiqh 25</code>")
        return "\n".join(lines)
    for r in rows[:6]:
        lines.append("• <b>%s</b> — %d دقيقة على %d ملف → <b>%d</b> دقيقة/ملف"
                     % (_esc(r["name"]), r["min"], r["files"], r["avg"]))
    lines.append("")
    top = rows[0]
    if top["avg"] >= 45:
        lines.append("أغلى مادة عندك <b>%s</b> — %d دقيقة للملف. قسّم الملف على جلستين."
                     % (_esc(top["name"]), top["avg"]))
    elif top["avg"] <= 15:
        lines.append("ملفاتك بتخلص بسرعة (%d دقيقة للملف في %s) — راجع إنك مش بتعدي بسرعة."
                     % (top["avg"], _esc(top["name"])))
    else:
        lines.append("أغلى مادة عندك <b>%s</b> — %d دقيقة للملف."
                     % (_esc(top["name"]), top["avg"]))
    if len(rows) > 1:
        cheap = rows[-1]
        lines.append("أرخص مادة: <b>%s</b> — %d دقيقة للملف."
                     % (_esc(cheap["name"]), cheap["avg"]))
    return "\n".join(lines)


# ------------------------------------------------- تفاوت الدرجات (دورة ١١٧)
def grade_spread_rows(st=None, min_grades=2):
    """لكل مادة: أعلى/أقل/آخر نسبة والفرق بينهم."""
    st = st or load()
    out = []
    for sid, rows in (st.get("grades") or {}).items():
        vals = []
        for g in (rows or []):
            if not isinstance(g, dict):
                continue
            try:
                s, m = float(g.get("s")), float(g.get("m"))
            except (TypeError, ValueError):
                continue
            if m <= 0:
                continue
            vals.append((100.0 * s / m, str(g.get("d") or "")))
        if len(vals) < int(min_grades):
            continue
        vals.sort(key=lambda v: v[1])
        pcts = [v[0] for v in vals]
        out.append({"sid": sid, "name": (section(sid) or {}).get("n") or sid,
                    "n": len(pcts), "best": int(round(max(pcts))),
                    "worst": int(round(min(pcts))), "last": int(round(pcts[-1])),
                    "avg": int(round(sum(pcts) / len(pcts))),
                    "spread": int(round(max(pcts) - min(pcts)))})
    out.sort(key=lambda r: -r["spread"])
    return out


def grade_spread_text(st=None):
    st = load() if st is None else st
    rows = grade_spread_rows(st)
    lines = ["📉 <b>تفاوت درجاتك</b>", ""]
    if not rows:
        lines.append("محتاج درجتين على الأقل في مادة عشان أحسب التفاوت.")
        lines.append("سجّل: <code>/grade fiqh 18/20</code>")
        return "\n".join(lines)
    for r in rows[:6]:
        verdict = "مش ثابتة" if r["spread"] >= 25 else ("ثابتة" if r["spread"] <= 10 else "متوسطة")
        lines.append("• <b>%s</b> — أعلى %d%% · أقل %d%% · آخر %d%% · فرق <b>%d</b> (%s)"
                     % (_esc(r["name"]), r["best"], r["worst"], r["last"],
                        r["spread"], verdict))
    lines.append("")
    top = rows[0]
    if top["spread"] >= 25:
        lines.append("⚠️ <b>%s</b> فيها فرق %d نقطة — مادة بتعتمد على حظك."
                     % (_esc(top["name"]), top["spread"]))
        lines.append("راجع أسباب الغلط فيها: <code>/mb</code>")
    else:
        lines.append("درجاتك ثابتة نسبيًا — تمام.")
    lines.append("")
    lines.append("الاتجاه: <code>/gradetrend</code> · المعدل: <code>/gpa</code>")
    return "\n".join(lines)


# ------------------------------------------------- كرر آخر جلسة (دورة ١١٨)
def focus_last_session(st=None):
    """آخر جلسة مسجلة: {"sid","title","min","ts"} أو None."""
    st = st or load()
    log = [r for r in (st.get("sessions_log") or []) if isinstance(r, dict)]
    if not log:
        return None
    last = log[-1]
    title = str(last.get("item") or "").strip()
    try:
        mins = int(last.get("min") or 0)
    except (TypeError, ValueError):
        mins = 0
    sid = ""
    if title:
        for s, _i, it in all_items():
            if str((it or {}).get("t") or "").strip() == title:
                sid = s
                break
    return {"sid": sid, "title": title, "min": mins, "ts": str(last.get("ts") or "")}


# ------------------------------------------------- عمر ملفات الخطة (دورة ١١٨)
def plan_age_rows(st=None):
    """ملفات اتحددت في الخطة ولسه ما اتعملتش — [{"sid","title","day","age"}]."""
    st = st or load()
    out = []
    today_d = dt.date.fromisoformat(today())
    for k, day in (st.get("plan_assigned") or {}).items():
        key_s = str(k)
        if "::" not in key_s:
            continue
        sid, title = key_s.split("::", 1)
        rec = (st.get("items") or {}).get(key_s) or {}
        if rec.get("done"):
            continue
        try:
            d0 = dt.date.fromisoformat(str(day)[:10])
        except (TypeError, ValueError):
            continue
        age = (today_d - d0).days
        if age < 0:
            continue
        out.append({"sid": sid, "title": title, "day": str(day)[:10], "age": age})
    out.sort(key=lambda r: -r["age"])
    return out


def plan_age_text(st=None):
    st = load() if st is None else st
    rows = plan_age_rows(st)
    lines = ["🕰️ <b>ملفات قاعدة في خطتك</b>", ""]
    if not rows:
        lines.append("مفيش ملفات قديمة قاعدة في الخطة ✅")
        lines.append("خطتك: <code>/plan</code>")
        return "\n".join(lines)
    avg = int(round(sum(r["age"] for r in rows) / float(len(rows))))
    old = [r for r in rows if r["age"] >= 7]
    lines.append("<b>%d</b> ملف لسه ما اتعملش، متوسط قعدتهم <b>%d</b> يوم." % (len(rows), avg))
    if old:
        lines.append("منهم <b>%d</b> قاعدين أسبوع أو أكتر." % len(old))
    lines.append("")
    for r in rows[:6]:
        name = (section(r["sid"]) or {}).get("n") or r["sid"]
        lines.append("• %s — «%s» <i>(%d يوم)</i>"
                     % (_esc(name), _esc(_clip(r["title"], 34)), r["age"]))
    lines.append("")
    if old:
        lines.append("أقدمهم: «%s» — قرر: تخلصه النهارده أو تشيله من الخطة."
                     % _esc(_clip(rows[0]["title"], 34)))
        lines.append("حرّكه: <code>/planmove</code> · نضّف الخطة: <code>/planclear</code>")
    else:
        lines.append("كمّلهم بالترتيب: <code>/plan</code>")
    return "\n".join(lines)


# ------------------------------------------------- جلسات مقابل ملفات (دورة ١١٩)
def focus_rate_stats(st=None, days=30):
    """الجلسات مقابل الملفات اللي خلصت في نفس اليوم."""
    st = st or load()
    try:
        days = max(1, min(180, int(days)))
    except (TypeError, ValueError):
        days = 30
    start = (dt.date.fromisoformat(today()) - dt.timedelta(days=days - 1)).isoformat()
    sess_day = {}
    for r in (st.get("sessions_log") or []):
        if not isinstance(r, dict):
            continue
        d = str(r.get("ts") or "")[:10]
        if len(d) != 10 or d < start:
            continue
        sess_day[d] = sess_day.get(d, 0) + 1
    file_day = {}
    for v in (st.get("items") or {}).values():
        if not isinstance(v, dict):
            continue
        d = str(v.get("done") or "")[:10]
        if len(d) != 10 or d < start:
            continue
        file_day[d] = file_day.get(d, 0) + 1
    sessions = sum(sess_day.values())
    files = sum(file_day.values())
    both = len([d for d in sess_day if file_day.get(d)])
    best = None
    for d, n in sess_day.items():
        f = file_day.get(d, 0)
        if f and (best is None or f > best[1]):
            best = (d, f, n)
    return {"days": days, "sessions": sessions, "files": files,
            "sess_days": len(sess_day), "both": both, "best": best}


def focus_rate_text(st=None, days=30):
    st = load() if st is None else st
    d = focus_rate_stats(st, days)
    lines = ["⚖️ <b>جلساتك مقابل ملفاتك</b> — آخر %d يوم" % d["days"], ""]
    if not d["sessions"]:
        lines.append("مفيش جلسات مسجلة في الفترة دي.")
        lines.append("ابدأ: <code>/focus 25</code>")
        return "\n".join(lines)
    lines.append("الجلسات: <b>%d</b> · الملفات اللي خلصت: <b>%d</b>"
                 % (d["sessions"], d["files"]))
    if d["files"]:
        lines.append("يعني كل <b>%0.1f</b> جلسة بتخلّص ملف."
                     % (d["sessions"] / float(d["files"])))
    else:
        lines.append("لسه مفيش ملف اتعلّم إنه خلص بعد جلسة.")
    lines.append("")
    if d["sess_days"]:
        pct = int(round(100.0 * d["both"] / d["sess_days"]))
        lines.append("من <b>%d</b> يوم فيهم جلسات، <b>%d</b> فيهم ملف خلص (%d%%)."
                     % (d["sess_days"], d["both"], pct))
        if pct < 40:
            lines.append("جلساتك كتير من غير نتيجة — اربط كل جلسة بملف واحد: "
                         "<code>/focus fiqh 25</code>")
        elif pct >= 70:
            lines.append("معدل ممتاز — كل جلسة بتقربك من ملف.")
        else:
            lines.append("متوسط — خلّي هدف كل جلسة ملف معيّن.")
    if d["best"]:
        lines.append("")
        lines.append("أحسن يوم: <b>%s</b> — %d ملف في %d جلسة."
                     % (_esc(d["best"][0]), d["best"][1], d["best"][2]))
    return "\n".join(lines)


# ------------------------------------------------- تغطية الدرجات (دورة ١١٩)
def grades_cover_rows(st=None):
    """لكل مادة: عدد الدرجات المسجلة مقابل عدد ملفاتها."""
    st = st or load()
    out = []
    for row in subject_progress(st):
        sid = row["k"]
        rows = (st.get("grades") or {}).get(sid) or []
        n = len([g for g in rows if isinstance(g, dict)])
        out.append({"sid": sid, "name": row["n"], "grades": n, "files": row["total"],
                    "per": (round(float(row["total"]) / n, 1) if n else None)})
    out.sort(key=lambda r: (r["grades"], -r["files"]))
    return out


def grades_cover_text(st=None):
    st = load() if st is None else st
    rows = grades_cover_rows(st)
    lines = ["📝 <b>تغطية درجاتك</b>", ""]
    if not rows:
        lines.append("مفيش مواد متسجلة.")
        return "\n".join(lines)
    with_files = [r for r in rows if r["files"]]
    no_grades = [r for r in with_files if not r["grades"]]
    lines.append("المواد اللي فيها درجات: <b>%d</b> من %d."
                 % (len(with_files) - len(no_grades), len(with_files)))
    lines.append("")
    for r in rows[:8]:
        if not r["grades"]:
            lines.append("• <b>%s</b> — مفيش درجات (%d ملف)" % (_esc(r["name"]), r["files"]))
        else:
            lines.append("• <b>%s</b> — %d درجة على %d ملف (درجة كل %g ملف)"
                         % (_esc(r["name"]), r["grades"], r["files"], r["per"] or 0))
    lines.append("")
    if no_grades:
        lines.append("⚠️ <b>%s</b> من غير أي درجة — معدلك ناقص." % _esc(no_grades[0]["name"]))
        lines.append("سجّل: <code>/grade %s 18/20</code>" % no_grades[0]["sid"])
    elif rows and rows[0]["grades"] and rows[0]["per"] and rows[0]["per"] > 3:
        lines.append("أقل تغطية: <b>%s</b> — درجة كل %g ملف. سجّل درجات أكتر."
                     % (_esc(rows[0]["name"]), rows[0]["per"]))
    else:
        lines.append("تغطية درجاتك كويسة في كل المواد.")
    lines.append("")
    lines.append("معدلك: <code>/gpa</code> · درجاتك: <code>/grades</code>")
    return "\n".join(lines)


# ------------------------------------------------- امتحانات متزاحمة (دورة ١٢٠)
def exam_clash_rows(st=None, window=2):
    """امتحانات في نفس اليوم أو قريبين — (كل الامتحانات، الأزواج المتزاحمة)."""
    st = st or load()
    items = []
    for sid, day in (st.get("exams") or {}).items():
        try:
            d = dt.date.fromisoformat(str(day)[:10])
        except (TypeError, ValueError):
            continue
        items.append({"sid": sid, "day": d})
    items.sort(key=lambda r: r["day"])
    pairs = []
    for i in range(len(items) - 1):
        gap = (items[i + 1]["day"] - items[i]["day"]).days
        if gap <= int(window):
            pairs.append({"a": items[i], "b": items[i + 1], "gap": gap})
    return items, pairs


def exam_clash_text(st=None, window=2):
    st = load() if st is None else st
    items, pairs = exam_clash_rows(st, window)
    lines = ["📅 <b>امتحانات متزاحمة</b>", ""]
    if not items:
        lines.append("مفيش امتحانات مسجلة.")
        lines.append("سجّل: <code>/exam fiqh 2027-01-05</code>")
        return "\n".join(lines)
    lines.append("عندك <b>%d</b> امتحان مسجل." % len(items))
    lines.append("")
    if not pairs:
        lines.append("مفيش امتحانات في نفس اليوم أو قريبين — تمام ✅")
        return "\n".join(lines)
    for p in pairs[:6]:
        na = (section(p["a"]["sid"]) or {}).get("n") or p["a"]["sid"]
        nb = (section(p["b"]["sid"]) or {}).get("n") or p["b"]["sid"]
        if p["gap"] == 0:
            lines.append("🔴 <b>%s</b> و<b>%s</b> في نفس اليوم (%s)"
                         % (_esc(na), _esc(nb), p["a"]["day"].isoformat()))
        else:
            lines.append("⚠️ <b>%s</b> (%s) و<b>%s</b> (%s) — بينهم %d يوم"
                         % (_esc(na), p["a"]["day"].isoformat(),
                            _esc(nb), p["b"]["day"].isoformat(), p["gap"]))
    lines.append("")
    worst = min(pairs, key=lambda p: p["gap"])
    if worst["gap"] == 0:
        lines.append("ابدأ تحضير الاتنين من دلوقتي، ووزّع الوقت بينهم بالتساوي.")
    else:
        lines.append("خطّط مراجعة الاتنين بدري: <code>/examplan %s</code>"
                     % worst["a"]["sid"])
    lines.append("ترتيب امتحاناتك: <code>/exams</code>")
    return "\n".join(lines)


# ------------------------------------------------- عدّات الهدف (دورة ١٢٠)
def grade_hit_rows(st=None):
    """كم مرة وصلت لهدف المادة — [{"sid","name","target","n","hit","pct"}]."""
    st = st or load()
    out = []
    for sid, t in (st.get("targets") or {}).items():
        try:
            target = float(t)
        except (TypeError, ValueError):
            continue
        if target <= 0:
            continue
        pcts = []
        for g in ((st.get("grades") or {}).get(sid) or []):
            if not isinstance(g, dict):
                continue
            try:
                s, m = float(g.get("s")), float(g.get("m"))
            except (TypeError, ValueError):
                continue
            if m <= 0:
                continue
            pcts.append(100.0 * s / m)
        if not pcts:
            continue
        hit = len([p for p in pcts if p >= target])
        out.append({"sid": sid, "name": (section(sid) or {}).get("n") or sid,
                    "target": int(round(target)), "n": len(pcts), "hit": hit,
                    "pct": int(round(100.0 * hit / len(pcts)))})
    out.sort(key=lambda r: r["pct"])
    return out


def grade_hit_text(st=None):
    st = load() if st is None else st
    rows = grade_hit_rows(st)
    lines = ["🎯 <b>كم مرة وصلت لهدفك</b>", ""]
    if not rows:
        lines.append("مفيش أهداف ولا درجات كفاية.")
        lines.append("حدد هدف: <code>/target fiqh 90</code> وسجّل درجة: "
                     "<code>/grade fiqh 18/20</code>")
        return "\n".join(lines)
    for r in rows[:6]:
        icon = "🟢" if r["pct"] >= 70 else ("🟡" if r["pct"] >= 40 else "🔴")
        lines.append("%s <b>%s</b> — وصلت %d من %d درجة لهدف %d%% (%d%%)"
                     % (icon, _esc(r["name"]), r["hit"], r["n"], r["target"], r["pct"]))
    lines.append("")
    worst = rows[0]
    if worst["pct"] < 40:
        lines.append("🔴 <b>%s</b> بعيدة عن هدفك — هدف %d%% ومعظم درجاتك أقل."
                     % (_esc(worst["name"]), worst["target"]))
        lines.append("لو الهدف عالي أوي عدّله: <code>/target %s 80</code>" % worst["sid"])
    else:
        lines.append("أهدافك واقعية وبتوصلها — كمّل.")
    lines.append("")
    lines.append("أهدافك: <code>/target fiqh 90</code> · نتايجك: <code>/resulttarget</code>")
    return "\n".join(lines)


# ------------------------------------------------- ملاحظة ملف بالزيادة (دورة ١٢١)
def append_file_note(sid, idx, text, st=None):
    """يضيف سطر بتاريخ على ملاحظة ملف رقم idx (١-based) — بدل ما يمسحها."""
    st = st or load()
    sid = str(sid or "").strip()
    if not section(sid):
        return False, "المادة «%s» مش موجودة." % sid
    titles = file_titles(sid)
    try:
        n = int(str(idx).strip())
    except (TypeError, ValueError):
        return False, "اكتب رقم الملف: <code>/noteadd fiqh 2 ملاحظتك</code>"
    if not (1 <= n <= len(titles)):
        return False, "مفيش ملف رقم %d في %s." % (n, (section(sid) or {}).get("n") or sid)
    title = titles[n - 1]
    body = " ".join(str(text or "").split())[:300]
    if not body:
        return False, "اكتب الملاحظة: <code>/noteadd %s %d ملاحظتك</code>" % (sid, n)
    k = key(sid, title)
    notes = st.setdefault("notes", {})
    old = str(notes.get(k) or "").strip()
    line = "[%s] %s" % (today()[5:], body)
    notes[k] = ((old + "\n" + line) if old else line)[:900]
    save(st)
    return True, "📝 اتضافت على ملاحظة «%s»:\n%s" % (_clip(title, 40), _esc(line))


def file_note_text(sid, idx, st=None):
    """ملاحظة ملف رقم idx — (نص)."""
    st = st or load()
    sid = str(sid or "").strip()
    if not section(sid):
        return "المادة «%s» مش موجودة." % sid
    titles = file_titles(sid)
    try:
        n = int(str(idx).strip())
    except (TypeError, ValueError):
        return "اكتب رقم الملف: <code>/noteadd fiqh 2</code>"
    if not (1 <= n <= len(titles)):
        return "مفيش ملف رقم %d في %s." % (n, (section(sid) or {}).get("n") or sid)
    title = titles[n - 1]
    note = get_note(sid, title, st)
    lines = ["📄 <b>%s · %s</b>" % (_esc((section(sid) or {}).get("n") or sid),
                                    _esc(_clip(title, 40))), ""]
    if note:
        lines.append(_esc(note))
        lines.append("")
        lines.append("ضيف سطر جديد: <code>/noteadd %s %d ملاحظتك</code>" % (sid, n))
    else:
        lines.append("مفيش ملاحظة على الملف ده.")
        lines.append("اكتب: <code>/noteadd %s %d ملاحظتك</code>" % (sid, n))
    return "\n".join(lines)


# ------------------------------------------------- ملاحظة على درجة (دورة ١٢١)
def set_grade_note(sid, idx, text, st=None):
    """يسجل سبب فقدان درجات على درجة معيّنة."""
    st = st or load()
    sid = str(sid or "").strip()
    if not section(sid):
        return False, "المادة «%s» مش موجودة." % sid
    rows = (st.get("grades") or {}).get(sid) or []
    try:
        n = int(str(idx).strip())
    except (TypeError, ValueError):
        return False, "اكتب رقم الدرجة: <code>/gradenote fiqh 2 نسيت سؤال ٣</code>"
    if not (1 <= n <= len(rows)):
        return False, "مفيش درجة رقم %d في %s." % (n, (section(sid) or {}).get("n") or sid)
    body = " ".join(str(text or "").split())[:160]
    if not body:
        return False, "اكتب السبب: <code>/gradenote %s %d ...</code>" % (sid, n)
    g = rows[n - 1]
    if not isinstance(g, dict):
        return False, "الدرجة دي مش مسجلة صح."
    g["note"] = body
    save(st)
    return True, "📝 على درجة %s (%s/%s): «%s»" % (
        _esc((section(sid) or {}).get("n") or sid), g.get("s"), g.get("m"), _esc(body))


def grade_note_text(sid, idx, st=None):
    """درجة معيّنة وملاحظتها."""
    st = st or load()
    sid = str(sid or "").strip()
    if not section(sid):
        return "المادة «%s» مش موجودة." % sid
    rows = (st.get("grades") or {}).get(sid) or []
    try:
        n = int(str(idx).strip())
    except (TypeError, ValueError):
        return "اكتب رقم الدرجة: <code>/gradenote fiqh 2</code>"
    if not (1 <= n <= len(rows)):
        return "مفيش درجة رقم %d في %s." % (n, (section(sid) or {}).get("n") or sid)
    g = rows[n - 1]
    if not isinstance(g, dict):
        return "الدرجة دي مش مسجلة صح."
    lines = ["📝 <b>%s — درجة %d</b>" % (_esc((section(sid) or {}).get("n") or sid), n), ""]
    try:
        pct = int(round(100.0 * float(g.get("s")) / float(g.get("m"))))
    except (TypeError, ValueError, ZeroDivisionError):
        pct = 0
    lines.append("%s/%s (%d%%)%s" % (g.get("s"), g.get("m"), pct,
                                     (" · " + _esc(str(g.get("t")))) if g.get("t") else ""))
    if g.get("note"):
        lines.append("الملاحظة: «%s»" % _esc(str(g.get("note"))))
    else:
        lines.append("مفيش ملاحظة — اكتب سبب فقدان الدرجات: "
                     "<code>/gradenote %s %d ...</code>" % (sid, n))
    return "\n".join(lines)


def grade_notes_text(st=None):
    """كل الدرجات اللي عليها ملاحظة."""
    st = load() if st is None else st
    lines = ["📝 <b>ملاحظاتك على درجاتك</b>", ""]
    total = 0
    for sid, rows in (st.get("grades") or {}).items():
        name = (section(sid) or {}).get("n") or sid
        for i, g in enumerate(rows or [], 1):
            if not isinstance(g, dict) or not g.get("note"):
                continue
            total += 1
            lines.append("• <b>%s</b> درجة %d (%s/%s) — «%s»"
                         % (_esc(name), i, g.get("s"), g.get("m"), _esc(str(g.get("note")))))
    if not total:
        lines.append("مفيش ملاحظات على درجات لسه.")
        lines.append("")
        lines.append("اكتب: <code>/gradenote fiqh 2 نسيت سؤال ٣</code>")
        return "\n".join(lines)
    lines.append("")
    lines.append("الإجمالي: <b>%d</b> ملاحظة." % total)
    return "\n".join(lines)


# ------------------------------------------------- وقتك مقابل حجم موادك (دورة ١٢٢)
def session_mix_rows(st=None, days=30):
    """وقت كل مادة مقابل حجمها — (الصفوف، إجمالي الدقايق)."""
    st = st or load()
    try:
        days = max(1, min(365, int(days)))
    except (TypeError, ValueError):
        days = 30
    start = (dt.date.fromisoformat(today()) - dt.timedelta(days=days - 1)).isoformat()
    owner = {}
    for sid0, _i, item in all_items():
        t = str((item or {}).get("t") or "").strip()
        if t and t not in owner:
            owner[t] = sid0
    by = {}
    for r in (st.get("sessions_log") or []):
        if not isinstance(r, dict):
            continue
        ts = str(r.get("ts") or "")[:10]
        if len(ts) != 10 or ts < start:
            continue
        sid = str(r.get("sid") or "").strip()
        if not sid:
            sid = owner.get(str(r.get("item") or "").strip(), "")
        if not sid:
            continue
        try:
            m = int(r.get("min") or 0)
        except (TypeError, ValueError):
            continue
        if m <= 0:
            continue
        by[sid] = by.get(sid, 0) + m
    total = sum(by.values())
    rows = []
    for r in subject_progress(st):
        m = int(by.get(r["k"], 0))
        rows.append({"sid": r["k"], "name": r["n"], "min": m, "files": r["total"],
                     "share": (100.0 * m / total if total else 0.0)})
    ftotal = sum(r["files"] for r in rows) or 0
    for r in rows:
        r["fileshare"] = (100.0 * r["files"] / ftotal if ftotal else 0.0)
        r["gap"] = r["share"] - r["fileshare"]
    rows.sort(key=lambda r: r["gap"])
    return rows, total


def session_mix_text(st=None, days=30):
    st = load() if st is None else st
    rows, total = session_mix_rows(st, days)
    lines = ["⚖️ <b>وقتك مقابل حجم موادك</b> — آخر %d يوم" % int(days), ""]
    if not total:
        lines.append("مفيش جلسات مربوطة بمواد في الفترة دي.")
        lines.append("ابدأ جلسة على مادة: <code>/focus fiqh 25</code>")
        return "\n".join(lines)
    lines.append("إجمالي <b>%d</b> دقيقة على %d مادة." % (total, len([r for r in rows if r["min"]])))
    lines.append("")
    for r in rows[:6]:
        lines.append("• <b>%s</b> — %d%% من وقتك · %d%% من ملفاتك <i>(%d دقيقة)</i>"
                     % (_esc(r["name"]), int(round(r["share"])),
                        int(round(r["fileshare"])), r["min"]))
    lines.append("")
    under = [r for r in rows if r["gap"] <= -10 and r["files"]]
    over = [r for r in rows if r["gap"] >= 10]
    if under:
        w = under[0]
        lines.append("⚠️ <b>%s</b> كبيرة (%d ملف) وخدت %d%% بس من وقتك — ادّيها جلسة."
                     % (_esc(w["name"]), w["files"], int(round(w["share"]))))
    if over:
        lines.append("أكتر مادة واخدة وقت زيادة عن حجمها: <b>%s</b>."
                     % _esc(over[-1]["name"]))
    if not under and not over:
        lines.append("توزيع وقتك متوازن مع حجم موادك ✅")
    return "\n".join(lines)


# ------------------------------------------------- خلصت وماراجعتهاش (دورة ١٢٢)
def never_reviewed_rows(st=None):
    """ملفات خلصتها وماراجعتهاش ولا مرة — [{"sid","name","title","done"}]."""
    st = st or load()
    out = []
    for sid, _idx, item in all_items():
        title = str((item or {}).get("t") or "")
        if not title:
            continue
        rec = (st.get("items") or {}).get(key(sid, title)) or {}
        if not rec.get("done"):
            continue
        try:
            reviews = int(rec.get("reviews") or 0)
        except (TypeError, ValueError):
            reviews = 0
        if reviews > 0:
            continue
        out.append({"sid": sid, "name": (section(sid) or {}).get("n") or sid,
                    "title": title, "done": str(rec.get("done") or "")[:10]})
    out.sort(key=lambda r: r["done"])
    return out


def never_reviewed_text(st=None):
    st = load() if st is None else st
    rows = never_reviewed_rows(st)
    lines = ["🔁 <b>خلصت وماراجعتهاش</b>", ""]
    if not rows:
        lines.append("كل ملف خلصته دخل المراجعة ✅")
        lines.append("طابور المراجعة: <code>/reviewall</code>")
        return "\n".join(lines)
    lines.append("<b>%d</b> ملف خلصته وماراجعتهوش ولا مرة." % len(rows))
    lines.append("")
    for r in rows[:6]:
        lines.append("• <b>%s</b> — «%s» <i>(خلص %s)</i>"
                     % (_esc(r["name"]), _esc(_clip(r["title"], 32)), _esc(r["done"])))
    lines.append("")
    old = rows[0]
    lines.append("أقدمهم: «%s» — ابدأ بيه." % _esc(_clip(old["title"], 34)))
    lines.append("طابور المراجعة: <code>/reviewall</code> · مراجعة سريعة: <code>/hardrev</code>")
    return "\n".join(lines)


# ------------------------------------------------- مواد من غير امتحان (دورة ١٢٣)
def exam_missing_rows(st=None):
    """مواد فيها ملفات ومن غير موعد امتحان مسجل."""
    st = st or load()
    exams = st.get("exams") or {}
    out = []
    for r in subject_progress(st):
        if not r["total"]:
            continue
        if str(exams.get(r["k"]) or "").strip():
            continue
        out.append({"sid": r["k"], "name": r["n"], "files": r["total"], "done": r["done"]})
    out.sort(key=lambda r: -r["files"])
    return out


def exam_missing_text(st=None):
    st = load() if st is None else st
    rows = exam_missing_rows(st)
    total_subj = len([r for r in subject_progress(st) if r["total"]])
    lines = ["📝 <b>مواد من غير موعد امتحان</b>", ""]
    if not rows:
        lines.append("كل موادك ليها موعد امتحان مسجل ✅")
        lines.append("مواعيدك: <code>/exams</code>")
        return "\n".join(lines)
    lines.append("<b>%d</b> من <b>%d</b> مادة من غير موعد." % (len(rows), total_subj))
    lines.append("")
    for r in rows[:6]:
        lines.append("• <b>%s</b> — %d ملف (خلصت %d)"
                     % (_esc(r["name"]), r["files"], r["done"]))
    lines.append("")
    lines.append("من غير الموعد، خطتك ومراجعتك مش هتعرف تستنى: "
                 "<code>/exam %s 2027-01-05</code>" % rows[0]["sid"])
    return "\n".join(lines)


# ------------------------------------------------- طول جلساتك لكل مادة (دورة ١٢٣)
def session_avg_rows(st=None, days=30, min_sessions=1):
    """متوسط طول الجلسة لكل مادة — [{"sid","name","min","n","avg"}]."""
    st = st or load()
    try:
        days = max(1, min(365, int(days)))
    except (TypeError, ValueError):
        days = 30
    start = (dt.date.fromisoformat(today()) - dt.timedelta(days=days - 1)).isoformat()
    owner = {}
    for sid0, _i, item in all_items():
        t = str((item or {}).get("t") or "").strip()
        if t and t not in owner:
            owner[t] = sid0
    per = {}
    for r in (st.get("sessions_log") or []):
        if not isinstance(r, dict):
            continue
        ts = str(r.get("ts") or "")[:10]
        if len(ts) != 10 or ts < start:
            continue
        sid = str(r.get("sid") or "").strip()
        if not sid:
            sid = owner.get(str(r.get("item") or "").strip(), "")
        if not sid:
            continue
        try:
            m = int(r.get("min") or 0)
        except (TypeError, ValueError):
            continue
        if m <= 0:
            continue
        d = per.setdefault(sid, {"min": 0, "n": 0})
        d["min"] += m
        d["n"] += 1
    out = []
    for sid, d in per.items():
        if d["n"] < int(min_sessions):
            continue
        out.append({"sid": sid, "name": (section(sid) or {}).get("n") or sid,
                    "min": d["min"], "n": d["n"],
                    "avg": int(round(d["min"] / float(d["n"])))})
    out.sort(key=lambda r: -r["avg"])
    return out


def session_avg_text(st=None, days=30):
    st = load() if st is None else st
    rows = session_avg_rows(st, days)
    lines = ["⏱ <b>طول جلساتك لكل مادة</b> — آخر %d يوم" % int(days), ""]
    if not rows:
        lines.append("مفيش جلسات مربوطة بمواد في الفترة دي.")
        lines.append("ابدأ جلسة على مادة: <code>/focus fiqh 25</code>")
        return "\n".join(lines)
    for r in rows[:6]:
        lines.append("• <b>%s</b> — متوسط <b>%d</b> دقيقة (%d جلسة · %d دقيقة)"
                     % (_esc(r["name"]), r["avg"], r["n"], r["min"]))
    lines.append("")
    top = rows[0]
    low = rows[-1]
    lines.append("أطول تركيز عندك في <b>%s</b> (%d دقيقة/جلسة)."
                 % (_esc(top["name"]), top["avg"]))
    if len(rows) > 1 and top["avg"] - low["avg"] >= 10:
        lines.append("أقصر جلساتك في <b>%s</b> (%d دقيقة) — جرّب ١٥ دقيقة مرة واحدة."
                     % (_esc(low["name"]), low["avg"]))
    if top["avg"] < 15:
        lines.append("")
        lines.append("جلساتك قصيرة بشكل عام — ابدأ بـ<code>/focus 25</code> على مادة واحدة.")
    return "\n".join(lines)


# ------------------------------------------------- إمتى هتخلص (دورة ١٢٤)
def finish_time_rows(st=None, days=30):
    """إمتى تخلص كل مادة بمعدلك الحالي — [{"sid","name","left","per_day","days"}]."""
    st = st or load()
    try:
        days = max(7, min(365, int(days)))
    except (TypeError, ValueError):
        days = 30
    start = (dt.date.fromisoformat(today()) - dt.timedelta(days=days - 1)).isoformat()
    done_by_sid = {}
    done_days = set()
    for k, rec in (st.get("items") or {}).items():
        if not isinstance(rec, dict):
            continue
        d = str(rec.get("done") or "")[:10]
        if len(d) != 10 or d < start:
            continue
        sid = str(k).split("::", 1)[0]
        done_by_sid[sid] = done_by_sid.get(sid, 0) + 1
        done_days.add(d)
    rate = (len([1 for k in (st.get("items") or {})
                 if isinstance((st.get("items") or {}).get(k), dict)
                 and str(((st.get("items") or {}).get(k)).get("done") or "")[:10] >= start])
            / float(max(1, len(done_days)))) if done_days else 0.0
    out = []
    for r in subject_progress(st):
        left = max(0, r["total"] - r["done"])
        if not left:
            continue
        per_day = (done_by_sid.get(r["k"], 0) / float(max(1, len(done_days)))
                   if done_days else 0.0)
        out.append({"sid": r["k"], "name": r["n"], "left": left,
                    "per_day": per_day,
                    "days": (int(-(-left // per_day)) if per_day > 0 else None)})
    out.sort(key=lambda r: -(r["days"] or 10 ** 6))
    return out, rate


def finish_time_text(st=None, days=30):
    st = load() if st is None else st
    rows, rate = finish_time_rows(st, days)
    lines = ["🏁 <b>إمتى هتخلص كل مادة</b>", ""]
    if not rows:
        lines.append("مفيش ملفات فاضلة — كل موادك خلصت ✅")
        return "\n".join(lines)
    if rate <= 0:
        lines.append("لسه مفيش ملفات خلصتها في آخر %d يوم." % int(days))
        lines.append("ابدأ بملف واحد النهارده: <code>/plan</code>")
        return "\n".join(lines)
    lines.append("معدلك: <b>%0.1f</b> ملف في اليوم اللي بتشتغل فيه." % rate)
    lines.append("")
    for r in rows[:6]:
        if r["days"] is None:
            lines.append("• <b>%s</b> — فاضل %d ملف (مفيش معدل)" % (_esc(r["name"]), r["left"]))
            continue
        lines.append("• <b>%s</b> — فاضل %d ملف → حوالي <b>%d</b> يوم شغل"
                     % (_esc(r["name"]), r["left"], r["days"]))
    lines.append("")
    slow = rows[0]
    if slow["days"] and slow["days"] > 60:
        lines.append("⚠️ <b>%s</b> محتاجة %d يوم بمعدلك — يا تزوّد ملف في اليوم يا تقلل."
                     % (_esc(slow["name"]), slow["days"]))
    else:
        lines.append("كمّل بنفس المعدل — الأرقام دي على شغلك الفعلي مش على أمنيات.")
    lines.append("")
    lines.append("خطة الأسبوع: <code>/weekplan</code>")
    return "\n".join(lines)


# ------------------------------------------------- ملفات من غير ملاحظة (دورة ١٢٤)
def note_empty_rows(st=None):
    """ملفات خلصتها من غير أي ملاحظة."""
    st = st or load()
    out = []
    for sid, _idx, item in all_items():
        title = str((item or {}).get("t") or "")
        if not title:
            continue
        k = key(sid, title)
        rec = (st.get("items") or {}).get(k) or {}
        if not rec.get("done"):
            continue
        if str((st.get("notes") or {}).get(k) or "").strip():
            continue
        out.append({"sid": sid, "name": (section(sid) or {}).get("n") or sid,
                    "title": title, "done": str(rec.get("done") or "")[:10]})
    out.sort(key=lambda r: r["done"])
    return out


def note_empty_text(st=None):
    st = load() if st is None else st
    rows = note_empty_rows(st)
    lines = ["📝 <b>ملفات خلصتها من غير ملاحظة</b>", ""]
    if not rows:
        lines.append("كل ملف خلصته عليه ملاحظة ✅")
        lines.append("ملاحظاتك: <code>/notes</code>")
        return "\n".join(lines)
    lines.append("<b>%d</b> ملف خلصته ومارضيتش تكتب عليه حاجة." % len(rows))
    lines.append("")
    for r in rows[:6]:
        lines.append("• <b>%s</b> — «%s» <i>(%s)</i>"
                     % (_esc(r["name"]), _esc(_clip(r["title"], 32)), _esc(r["done"])))
    lines.append("")
    first = rows[0]
    try:
        first_idx = file_titles(first["sid"]).index(first["title"]) + 1
    except ValueError:
        first_idx = 1
    lines.append("اكتب ملاحظة على أول واحد: "
                 "<code>/noteadd %s %d ملاحظتك</code>" % (first["sid"], first_idx))
    lines.append("أو شوف ملاحظاتك: <code>/notes</code>")
    return "\n".join(lines)


# ------------------------------------------------- أولوية الامتحانات (دورة ١٢٥)
def exam_priority_rows(st=None):
    """امتحاناتك مرتّبة بالإلحاح مع الفاضل من كل مادة — [{"sid","name","day","days","left","total"}]."""
    st = st or load()
    today_d = dt.date.fromisoformat(today())
    prog = {r["k"]: r for r in subject_progress(st)}
    out = []
    for sid, day in (st.get("exams") or {}).items():
        try:
            d = dt.date.fromisoformat(str(day)[:10])
        except (TypeError, ValueError):
            continue
        days = (d - today_d).days
        if days < 0:
            continue
        p = prog.get(sid) or {}
        out.append({"sid": sid, "name": (section(sid) or {}).get("n") or sid,
                    "day": d.isoformat(), "days": days,
                    "left": max(0, int(p.get("total") or 0) - int(p.get("done") or 0)),
                    "total": int(p.get("total") or 0)})
    out.sort(key=lambda r: (r["days"], -r["left"]))
    return out


def exam_priority_text(st=None):
    st = load() if st is None else st
    rows = exam_priority_rows(st)
    lines = ["📌 <b>أولوية امتحاناتك</b>", ""]
    if not rows:
        lines.append("مفيش امتحانات جاية مسجلة.")
        lines.append("سجّل: <code>/exam fiqh 2027-01-05</code>")
        return "\n".join(lines)
    for r in rows[:6]:
        if r["days"] == 0:
            when = "النهارده"
        elif r["days"] == 1:
            when = "بكرة"
        else:
            when = "بعد %d يوم" % r["days"]
        per_day = ""
        if r["left"] and r["days"]:
            per_day = " · %0.1f ملف/يوم" % (r["left"] / float(r["days"]))
        lines.append("• <b>%s</b> — %s (%s) · فاضل <b>%d</b> من %d%s"
                     % (_esc(r["name"]), when, _esc(r["day"][5:]), r["left"], r["total"],
                        per_day))
    lines.append("")
    top = rows[0]
    if top["days"] == 0:
        lines.append("🔴 <b>%s</b> النهارده — ذاكر له بس." % _esc(top["name"]))
    elif top["left"] and top["days"] and (top["left"] / float(top["days"])) > 3:
        lines.append("🔴 <b>%s</b> محتاجة %0.1f ملف في اليوم — ابدأ بيها."
                     % (_esc(top["name"]), top["left"] / float(top["days"])))
    else:
        lines.append("ابدأ بـ<b>%s</b> — أقرب امتحان." % _esc(top["name"]))
    lines.append("خطة المادة: <code>/examplan %s</code>" % top["sid"])
    return "\n".join(lines)


# ------------------------------------------------- تذكير ليوم معيّن (دورة ١٢٥)
def add_once_reminder(date_s, text, at="", st=None):
    """تذكير مرة واحدة في يوم محدد."""
    st = st or load()
    raw = str(date_s or "").strip().replace("/", "-")
    try:
        d = dt.date.fromisoformat(raw[:10])
    except (TypeError, ValueError):
        return False, "التاريخ لازم يكون بالشكل ده: <code>/remindon 2027-01-05 نص</code>"
    body = " ".join(str(text or "").split())[:120]
    if not body:
        return False, "اكتب التذكير: <code>/remindon 2027-01-05 امتحان الفقه</code>"
    today_d = dt.date.fromisoformat(today())
    if d < today_d:
        return False, "التاريخ ده فات."
    at_s = str(at or "").strip()[:5]
    if at_s and (len(at_s) < 4 or ":" not in at_s):
        return False, "الوقت لازم يكون بالشكل ده: 18:30"
    rows = st.setdefault("once_reminders", [])
    rows.append({"date": d.isoformat(), "at": at_s, "t": body, "sent": ""})
    rows.sort(key=lambda r: (str(r.get("date") or ""), str(r.get("at") or "")))
    save(st)
    days = (d - today_d).days
    when = ("النهارده" if days == 0 else ("بكرة" if days == 1 else "بعد %d يوم" % days))
    return True, "⏰ اتسجل تذكير %s (%s)%s: «%s»" % (
        when, d.isoformat(), (" الساعة " + at_s) if at_s else "", _esc(body))


def once_reminder_rows(st=None):
    """التذكيرات اللي جاية ليوم معيّن — (الصفوف، تواريخها)."""
    st = st or load()
    today_s = today()
    rows = [r for r in (st.get("once_reminders") or [])
            if isinstance(r, dict) and str(r.get("date") or "")[:10] >= today_s]
    rows.sort(key=lambda r: (str(r.get("date") or ""), str(r.get("at") or "")))
    return rows


def del_once_reminder(idx, st=None):
    """يمسح تذكير برقمه (١-based)."""
    st = st or load()
    rows = st.get("once_reminders") or []
    try:
        n = int(str(idx).strip())
    except (TypeError, ValueError):
        return False, "اكتب رقم التذكير: <code>/remindon del 1</code>"
    today_s = today()
    live = [r for r in rows if isinstance(r, dict) and str(r.get("date") or "")[:10] >= today_s]
    if not (1 <= n <= len(live)):
        return False, "مفيش تذكير رقم %d." % n
    target = live[n - 1]
    st["once_reminders"] = [r for r in rows if r is not target]
    save(st)
    return True, "🗑 اتمسح تذكير «%s»." % _esc(_clip(str(target.get("t") or ""), 40))


def once_reminders_text(st=None):
    st = load() if st is None else st
    rows = once_reminder_rows(st)
    lines = ["📅 <b>تذكيرات أيام معيّنة</b>", ""]
    if not rows:
        lines.append("مفيش تذكيرات ليوم معيّن.")
        lines.append("")
        lines.append("أضف: <code>/remindon 2027-01-05 امتحان الفقه</code>")
        lines.append("أو بوقت: <code>/remindon 2027-01-05 18:30 راجع الباب</code>")
        return "\n".join(lines)
    for i, r in enumerate(rows, 1):
        at = str(r.get("at") or "").strip()
        lines.append("%d) <b>%s</b>%s — %s"
                     % (i, _esc(str(r.get("date") or "")), (" " + at) if at else "",
                        _esc(_clip(str(r.get("t") or ""), 50))))
    lines.append("")
    lines.append("امسح واحد: <code>/remindon del 1</code>")
    return "\n".join(lines)


# ------------------------------------------------- شيك ليست الأسبوع (دورة ١٢٦)
def week_check_rows(st=None, days=7):
    """٤ حاجات أساسية في آخر أسبوع — [{"label","ok","detail"}]."""
    st = st or load()
    try:
        days = max(1, min(30, int(days)))
    except (TypeError, ValueError):
        days = 7
    start = (dt.date.fromisoformat(today()) - dt.timedelta(days=days - 1)).isoformat()
    files = 0
    for v in (st.get("items") or {}).values():
        if isinstance(v, dict) and str(v.get("done") or "")[:10] >= start:
            files += 1
    minutes = 0
    for d, m in (st.get("minutes_by_day") or {}).items():
        if str(d)[:10] >= start:
            try:
                minutes += int(m or 0)
            except (TypeError, ValueError):
                pass
    notes = 0
    for v in (st.get("notes") or {}).values():
        if str(v or "").strip():
            notes += 1
    reviewed = 0
    for d in (st.get("notes_reviewed") or {}).values():
        if str(d or "")[:10] >= start:
            reviewed += 1
    fixed = 0
    for r in (st.get("mistake_bank") or []):
        if isinstance(r, dict) and str(r.get("fixed") or "")[:10] >= start:
            fixed += 1
    rows = [
        {"label": "خلّصت ٣ ملفات على الأقل", "ok": files >= 3, "detail": "%d ملف" % files},
        {"label": "جمعت ٩٠ دقيقة تركيز", "ok": minutes >= 90, "detail": "%d دقيقة" % minutes},
        {"label": "راجعت ٣ ملفات", "ok": reviewed >= 3, "detail": "%d مراجعة" % reviewed},
        {"label": "صلّحت غلطة من بنك غلطاتك", "ok": fixed >= 1, "detail": "%d غلطة" % fixed},
        {"label": "عندك ملاحظات مكتوبة", "ok": notes >= 1, "detail": "%d ملاحظة" % notes},
    ]
    return rows


def week_check_text(st=None, days=7):
    st = load() if st is None else st
    rows = week_check_rows(st, days)
    done = len([r for r in rows if r["ok"]])
    lines = ["✅ <b>شيك ليست آخر %d يوم</b>" % int(days), ""]
    for r in rows:
        lines.append("%s %s <i>(%s)</i>"
                     % ("✅" if r["ok"] else "⬜", _esc(r["label"]), _esc(r["detail"])))
    lines.append("")
    lines.append("خلّصت <b>%d</b> من <b>%d</b>." % (done, len(rows)))
    left = [r for r in rows if not r["ok"]]
    if not left:
        lines.append("🎉 كل حاجة اتعملت — أسبوع كامل.")
    else:
        lines.append("الناقص: %s" % _esc(left[0]["label"]))
        lines.append("ابدأ بالسهل: <code>/plan</code>")
    return "\n".join(lines)


# ------------------------------------------------- تكلفة السهر (دورة ١٢٦)
def sleep_cost_stats(st=None, days=30):
    """فرق إنتاجك بين ليالي نوم كفاية وليالي قليلة — dict أو None."""
    st = st or load()
    s = sleep_stats(days, st)
    if s["good"] < 2 or s["short"] < 2:
        return None
    files_by_day = {}
    for v in (st.get("items") or {}).values():
        if not isinstance(v, dict):
            continue
        d = str(v.get("done") or "")[:10]
        if d:
            files_by_day[d] = files_by_day.get(d, 0) + 1
    good_days = [r for r in s["rows"] if r["h"] is not None and r["h"] >= 7]
    short_days = [r for r in s["rows"] if r["h"] is not None and r["h"] < 6]
    def avg_files(rs):
        if not rs:
            return 0.0
        tot = 0
        for r in rs:
            nxt = (dt.date.fromisoformat(r["d"]) + dt.timedelta(days=1)).isoformat()
            tot += files_by_day.get(nxt, 0)
        return tot / float(len(rs))
    return {"good_min": s["good_min"], "short_min": s["short_min"],
            "good_files": avg_files(good_days), "short_files": avg_files(short_days),
            "good": s["good"], "short": s["short"]}


def sleep_cost_text(st=None, days=30):
    st = load() if st is None else st
    d = sleep_cost_stats(st, days)
    lines = ["😴 <b>تكلفة السهر</b> — آخر %d يوم" % int(days), ""]
    if not d:
        lines.append("محتاج تسجل نومك كام يوم (٧+ ساعات وكام يوم أقل من ٦) عشان أحسب.")
        lines.append("")
        lines.append("سجّل: <code>/sleep 7.5</code>")
        return "\n".join(lines)
    diff_min = int(round(d["good_min"] - d["short_min"]))
    lines.append("بعد ليالي ٧+ ساعات: <b>%d</b> دقيقة تركيز في المتوسط."
                 % int(round(d["good_min"])))
    lines.append("بعد ليالي أقل من ٦: <b>%d</b> دقيقة." % int(round(d["short_min"])))
    lines.append("")
    if diff_min > 0:
        lines.append("🔴 الليلة القصيرة بتكلفك حوالي <b>%d</b> دقيقة تركيز تاني يوم." % diff_min)
        if d["good_files"] or d["short_files"]:
            lines.append("ملفات: <b>%0.1f</b> بعد النوم الكويس مقابل <b>%0.1f</b> بعد السهر."
                         % (d["good_files"], d["short_files"]))
        lines.append("يعني السهر مش بيوفّر وقت — بياخده من بكرة.")
    elif diff_min < 0:
        lines.append("مفاجأة: تركيزك أعلى بعد الليالي القصيرة بـ<b>%d</b> دقيقة."
                     % abs(diff_min))
        lines.append("بس ده مش سبب تسهر — راقب النتيجة كام يوم كمان.")
    else:
        lines.append("مفيش فرق واضح بين الليالي الكويسة والقصيرة في بياناتك.")
    lines.append("")
    lines.append("هدف النوم: <code>/sleepgoal 7.5</code>")
    return "\n".join(lines)


# ------------------------------------------------- امسح ملف ضفته (دورة ١٢٧)
def delete_file(sid, idx, st=None):
    """يمسح ملف من الملفات اللي انت ضفتها (الأصلي مش بيتمسح)."""
    st = st or load()
    sid = str(sid or "").strip()
    if not section(sid):
        return False, "المادة «%s» مش موجودة." % sid
    rows = custom_items(sid, st)
    if not rows:
        return False, "مفيش ملفات ضفتها في %s." % ((section(sid) or {}).get("n") or sid)
    try:
        n = int(str(idx).strip())
    except (TypeError, ValueError):
        return False, "اكتب رقم الملف: <code>/delfile %s 1</code>" % sid
    if not (1 <= n <= len(rows)):
        return False, "مفيش ملف ضفته رقم %d (عندك %d)." % (n, len(rows))
    title = rows[n - 1]
    if not remove_custom_item(sid, title, st):
        return False, "معرفتش أمسح الملف."
    save(st)
    return True, "🗑 اتمسح «%s» من %s (ومعاه حالته وملاحظاته)." % (
        _clip(title, 40), (section(sid) or {}).get("n") or sid)


# ------------------------------------------------- نضّف ملفات مادة (دورة ١٢٧)
def subject_clean_rows(sid, st=None):
    """ملفات ضفتها ومارضيتش تلمسها — (الصفوف)."""
    st = st or load()
    rows = custom_items(sid, st)
    out = []
    for title in rows:
        k = key(sid, title)
        rec = (st.get("items") or {}).get(k) or {}
        note = str((st.get("notes") or {}).get(k) or "").strip()
        touched = bool(rec.get("done") or rec.get("reviews") or note
                       or (st.get("plan_assigned") or {}).get(k))
        if touched:
            continue
        out.append({"title": title, "idx": rows.index(title) + 1})
    return out


def subject_clean_text(sid, confirm=False, st=None):
    st = st or load()
    sid = str(sid or "").strip()
    if not section(sid):
        return ("المادة «%s» مش موجودة." % sid, None)
    name = (section(sid) or {}).get("n") or sid
    rows = subject_clean_rows(sid, st)
    if not rows:
        return ("مفيش ملفات ضفتها ومارضيتش تلمسها في %s ✅" % name, None)
    if not confirm:
        lines = ["🧹 <b>%s — ملفات ممكن تتشال</b>" % _esc(name), ""]
        for r in rows:
            lines.append("• %d) %s" % (r["idx"], _esc(_clip(r["title"], 40))))
        lines.append("")
        lines.append("مفيش عليهم شغل ولا ملاحظات ولا خطة.")
        lines.append("للتأكيد: <code>/subjectclean %s yes</code>" % sid)
        return ("\n".join(lines), {"inline_keyboard": [[
            {"text": "🔙 رجوع", "callback_data": "p:subj:%s" % sid}]]})
    removed = 0
    for r in rows:
        if remove_custom_item(sid, r["title"], st):
            removed += 1
    if removed:
        save(st)
    return ("🧹 اتمسح <b>%d</b> ملف من %s." % (removed, _esc(name)),
            {"inline_keyboard": [[{"text": "📚 المادة", "callback_data": "p:subj:%s" % sid}]]})


# ------------------------------------------------- انسخ ملاحظة (دورة ١٢٨)
def copy_note(sid, src_idx, dst_idx, st=None):
    """ينسخ ملاحظة ملف لملف تاني في نفس المادة."""
    st = st or load()
    sid = str(sid or "").strip()
    if not section(sid):
        return False, "المادة «%s» مش موجودة." % sid
    titles = file_titles(sid)
    try:
        a = int(str(src_idx).strip())
        b = int(str(dst_idx).strip())
    except (TypeError, ValueError):
        return False, "اكتب رقمي الملفين: <code>/notecopy fiqh 1 2</code>"
    for n in (a, b):
        if not (1 <= n <= len(titles)):
            return False, "مفيش ملف رقم %d في %s." % (n, (section(sid) or {}).get("n") or sid)
    if a == b:
        return False, "الملفين نفس الحاجة."
    src = get_note(sid, titles[a - 1], st)
    if not str(src or "").strip():
        return False, "مفيش ملاحظة على «%s» تنسخها." % _clip(titles[a - 1], 40)
    dst_key = key(sid, titles[b - 1])
    old = str((st.get("notes") or {}).get(dst_key) or "").strip()
    line = "[%s] %s" % (today()[5:], "نسخة من «%s»" % _clip(titles[a - 1], 30))
    st.setdefault("notes", {})[dst_key] = ((old + "\n" + line + "\n" + str(src))
                                           if old else (line + "\n" + str(src)))[:900]
    save(st)
    return True, "📋 اتنقلت ملاحظة «%s» على «%s»." % (
        _clip(titles[a - 1], 30), _clip(titles[b - 1], 30))


# ------------------------------------------------- ملاحظات قصيرة (دورة ١٢٨)
def short_notes_rows(st=None, min_len=15):
    """ملاحظات قصيرة أوي إنها تفيدك بعدين."""
    st = st or load()
    out = []
    for k, body in (st.get("notes") or {}).items():
        text = str(body or "").strip()
        if not text:
            continue
        if len(text) >= int(min_len):
            continue
        if "::" not in str(k):
            continue
        sid, title = str(k).split("::", 1)
        if title == "*":
            continue
        out.append({"sid": sid, "title": title, "text": text, "n": len(text),
                    "name": (section(sid) or {}).get("n") or sid})
    out.sort(key=lambda r: r["n"])
    return out


def short_notes_text(st=None, min_len=15):
    st = load() if st is None else st
    rows = short_notes_rows(st, min_len)
    lines = ["✏️ <b>ملاحظات قصيرة</b>", ""]
    if not rows:
        lines.append("مفيش ملاحظات قصيرة — ملاحظاتك مفيدة ✅")
        return "\n".join(lines)
    lines.append("<b>%d</b> ملاحظة أقصر من %d حرف." % (len(rows), int(min_len)))
    lines.append("")
    for r in rows[:6]:
        lines.append("• <b>%s</b> — «%s»: «%s»"
                     % (_esc(r["name"]), _esc(_clip(r["title"], 28)), _esc(_clip(r["text"], 30))))
    lines.append("")
    lines.append("الملاحظة القصيرة بتنسى — اكتب فيها الخطوة اللي هتفتكرها بيها.")
    lines.append("زوّد على ملاحظة: <code>/noteadd %s 1 تفصيلة</code>" % rows[0]["sid"])
    return "\n".join(lines)


# ------------------------------------------------- امتحان خلص + أيام فاضية (دورة ١٢٩)
def exam_done(sid, score_arg, st=None):
    """تسجيل نتيجة امتحان فعلي وشيل تاريخه من القائمة في خطوة واحدة."""
    st = load() if st is None else st
    sid = str(sid or "").strip()
    if not section(sid):
        return False, "المادة «%s» مش موجودة — /board يشوف الأكواد." % sid
    raw = str(score_arg or "").replace(" ", "")
    if "/" not in raw:
        return False, "اكتب الدرجة كده: <code>/examdone fiqh 18/20</code>"
    a, b = raw.split("/", 1)
    ok, msg = add_exam_result(sid, a, b, st)
    if not ok:
        return False, msg
    st = load()
    had = (st.get("exams") or {}).pop(str(sid), None)
    _info = dict(st.get("exam_info") or {})
    _had_info = bool(_info.pop(str(sid), None))
    st["exam_info"] = _info
    st["exam_kit"] = [{"t": t, "done": False} for t in KIT_DEFAULT]
    save(st)
    lines = [msg]
    if had:
        lines.append("🗑 اتشال تاريخ الامتحان (%s) — متسجلش تاني." % str(had)[:10])
    lines.append("🔄 صفّرت شنطة الامتحان" + (" وشلت وقت/مكان الامتحان" if _had_info else "") + ".")
    nxt = exam_rows(st)[:1]
    if nxt:
        lines.append("الجاي: <b>%s</b> — %s · <code>/examplan %s</code>" % (
            _esc(nxt[0]["n"]), _days_text(nxt[0]["days"]), nxt[0]["k"]))
    else:
        lines.append("مفيش امتحانات تانية مسجلة — <code>/exam %s تاريخ</code>" % sid)
    return True, "\n".join(lines)


def plan_free_days(days=14, st=None):
    """الأيام الجاية: كام ملف في الخطة، وفيها امتحان ولا لأ."""
    st = load() if st is None else st
    t = now_local().date()
    used = {}
    for _k, day in (st.get("plan_assigned") or {}).items():
        try:
            d = dt.date.fromisoformat(str(day)[:10])
        except (TypeError, ValueError):
            continue
        used[d] = used.get(d, 0) + 1
    exams = {}
    for sid, day in (st.get("exams") or {}).items():
        try:
            d = dt.date.fromisoformat(str(day)[:10])
        except (TypeError, ValueError):
            continue
        exams.setdefault(d, []).append((section(sid) or {}).get("n") or sid)
    out = []
    for i in range(int(days)):
        d = t + dt.timedelta(days=i)
        out.append({"d": d.isoformat(), "wd": DAYS_AR[d.weekday()],
                    "files": used.get(d, 0), "exams": exams.get(d) or []})
    return out


def plan_free_text(days=14, st=None):
    st = load() if st is None else st
    rows = plan_free_days(days, st)
    free = [r for r in rows if r["files"] == 0 and not r["exams"]]
    lines = ["🗓 <b>الأيام الفاضية في خطتك</b>", ""]
    if not rows:
        return "\n".join(lines + ["مفيش أيام جاية."])
    lines.append("<b>%d</b> يوم فاضي من %d — تقدر تحط فيهم ملفات." % (len(free), len(rows)))
    lines.append("")
    for r in free[:5]:
        lines.append("• %s %s" % (r["d"][5:], r["wd"]))
    if not free:
        lines.append("مفيش أيام فاضية — خطتك مليانة، <code>/planload</code> يشوف الحمل.")
    exam_days = [r for r in rows if r["exams"]]
    if exam_days:
        lines.append("")
        lines.append("⚠️ أيام فيها امتحان:")
        for r in exam_days[:4]:
            lines.append("• %s — %s" % (r["d"][5:], "، ".join(_esc(x) for x in r["exams"])))
    lines.append("")
    lines.append("وزّع ملفات مادة: <code>/planspread fiqh 3</code>")
    return "\n".join(lines)


# ------------------------------------------------- خلّصت ملف + ملاحظة جلسة (دورة ١٣٠)
def plan_mark(sid, n=1, st=None):
    """يعلّم ملف من خطة النهارده خلصان من غير ما تفتح المادة."""
    st = load() if st is None else st
    sid = str(sid or "").strip()
    sec = section(sid)
    if not sec:
        return False, "المادة «%s» مش موجودة — /board يشوف الأكواد." % sid
    name = sec.get("n") or sid
    day = plan_on("today", st)
    rows = [r for r in ((day or {}).get("rows") or []) if r["sid"] == sid and not r["done"]]
    if not rows:
        return False, ("مفيش ملفات %s في خطة النهارده — <code>/planspread %s 3</code> "
                       "أو <code>/planmove %s::اسم 1</code>" % (_esc(name), sid, sid))
    try:
        idx = int(str(n).strip())
    except (TypeError, ValueError):
        return False, "اكتب رقم الملف: <code>/planmark %s 1</code>" % sid
    if not (1 <= idx <= len(rows)):
        return False, "فيه <b>%d</b> ملف بس لـ%s في خطة النهارده." % (len(rows), _esc(name))
    title = rows[idx - 1]["title"]
    mark(sid, title)
    st = load()
    left = len([r for r in (plan_on("today", st) or {}).get("rows") or []
                if r["sid"] == sid and not r["done"]])
    msg = "✅ خلّصت «%s»." % _esc(_clip(title, 40))
    if left:
        msg += "\nفاضل <b>%d</b> ملف لـ%s النهارده." % (left, _esc(name))
    else:
        msg += "\n%s خلصت خطة النهارده 🎉" % _esc(name)
    return True, msg


def session_note(text, st=None):
    """ملاحظة على آخر جلسة تركيز: عملت إيه فعلًا."""
    st = load() if st is None else st
    log = [r for r in (st.get("sessions_log") or []) if isinstance(r, dict)]
    if not log:
        return False, "مفيش جلسة مسجلة — سجّل دقايق الأول: <code>/logminutes 25</code>"
    note = " ".join(str(text or "").split())[:200]
    if not note:
        return False, "اكتب الملاحظة: <code>/sessionnote خلصت أول ٣ صفحات</code>"
    last = log[-1]
    last["n"] = note
    st["sessions_log"] = log
    save(st)
    return True, "📝 اتكتبت على آخر جلسة (%s دقيقة): <i>%s</i>" % (
        last.get("min") or 0, _esc(note))


# ------------------------------------------------- رجّع الخطة + ملاحظات الجلسات (دورة ١٣١)
def plan_undo(st=None):
    """يرجّع الخطة اللي كانت قبل آخر تغيير (نقل/توزيع/تفريغ)."""
    st = load() if st is None else st
    prev = st.get("plan_undo") or {}
    if not isinstance(prev, dict) or not prev:
        return False, "مفيش تغيير في الخطة أرجع منه — <code>/planauto</code> أو <code>/planspread</code> الأول."
    cur = st.get("plan_assigned") or {}
    st["plan_assigned"] = dict(prev)
    st["plan_undo"] = {}
    _PLAN_RESTORE["on"] = True
    try:
        save(st)
    finally:
        _PLAN_RESTORE["on"] = False
    return True, "↩️ رجّعت خطتك زي ما كانت قبل آخر تغيير (%d ملف بدل %d)." % (
        len(prev), len(cur))


def session_notes_text(st=None, limit=6):
    """آخر ملاحظاتك على جلسات التركيز."""
    st = load() if st is None else st
    rows = [r for r in (st.get("sessions_log") or [])
            if isinstance(r, dict) and str(r.get("n") or "").strip()]
    lines = ["📝 <b>ملاحظات جلساتك</b>", ""]
    if not rows:
        lines.append("مفيش ملاحظات على جلسات لسه.")
        lines.append("")
        lines.append("بعد ما تذاكر: <code>/sessionnote خلصت أول ٣ صفحات</code>")
        return "\n".join(lines)
    lines.append("<b>%d</b> ملاحظة مسجلة — آخرهم:" % len(rows))
    lines.append("")
    for r in list(reversed(rows))[:int(limit)]:
        item = str(r.get("item") or "")
        title = item.split("::")[-1] if "::" in item else ""
        head = "• %s · %s دقيقة" % (str(r.get("ts") or "")[:16], int(r.get("min") or 0))
        if title:
            head += " · %s" % _esc(_clip(title, 24))
        lines.append(head)
        lines.append("   «%s»" % _esc(_clip(str(r.get("n") or ""), 90)))
    return "\n".join(lines)


# ------------------------------------------------- دفتر درجات مادة (دورة ١٣٢)
def gradebook(sid, st=None):
    """(صفوف درجات مادة مرتبة بالتاريخ، رسالة الخطأ لو فيه)."""
    st = load() if st is None else st
    sid = str(sid or "").strip()
    if not section(sid):
        return None, "المادة «%s» مش موجودة — <code>/board</code> يشوف الأكواد." % sid
    out = []
    for r in (st.get("grades") or {}).get(sid) or []:
        if not isinstance(r, dict):
            continue
        try:
            s = float(r.get("s") or 0)
            m = float(r.get("m") or 0)
        except (TypeError, ValueError):
            continue
        if m <= 0:
            continue
        out.append({"d": str(r.get("d") or "")[:10], "t": str(r.get("t") or ""),
                    "s": s, "m": m, "pct": int(round(100.0 * s / m))})
    out.sort(key=lambda x: x["d"])
    return out, ""


def gradebook_text(sid, st=None):
    st = load() if st is None else st
    rows, err = gradebook(sid, st)
    if err:
        return err
    sid = str(sid or "").strip()
    name = (section(sid) or {}).get("n") or sid
    lines = ["📒 <b>دفتر درجات %s</b>" % _esc(name), ""]
    if not rows:
        lines.append("مفيش درجات مسجلة في المادة دي.")
        lines.append("")
        lines.append("سجّل درجة: <code>/grade %s 18/20</code>" % sid)
        return "\n".join(lines)
    for r in rows[-10:]:
        label = (" " + _esc(_clip(r["t"], 18))) if r["t"] else ""
        lines.append("• %s%s — <b>%d%%</b> (%s/%s)" % (
            r["d"][5:] or r["d"], label, r["pct"], _num(r["s"]), _num(r["m"])))
    pcts = [r["pct"] for r in rows]
    avg = int(round(sum(pcts) / len(pcts)))
    best = max(rows, key=lambda r: r["pct"])
    worst = min(rows, key=lambda r: r["pct"])
    lines.append("")
    lines.append("المتوسط: <b>%d%%</b> من <b>%d</b> درجة" % (avg, len(rows)))
    lines.append("أحسن: %d%% (%s) · أقل: %d%% (%s)" % (
        best["pct"], best["d"][5:] or best["d"], worst["pct"], worst["d"][5:] or worst["d"]))
    if len(rows) >= 3:
        last3 = pcts[-3:]
        if last3[2] > last3[0]:
            lines.append("الاتجاه: بتتحسن ⬆️")
        elif last3[2] < last3[0]:
            lines.append("الاتجاه: بينزل ⬇️ — راجع <code>/gradetrend</code>")
        else:
            lines.append("الاتجاه: ثابت =")
    return "\n".join(lines)


def _num(x):
    try:
        f = float(x)
    except (TypeError, ValueError):
        return str(x)
    return str(int(f)) if abs(f - int(f)) < 0.01 else ("%g" % f)


# ------------------------------------------------- سجل الخطة + ملاحظات بمادة (دورة ١٣٣)
def plan_history_text(st=None, limit=6):
    """آخر تغييرات خطتك: إمتى وكم ملف كان وكم بقى."""
    st = load() if st is None else st
    rows = [r for r in (st.get("plan_log") or []) if isinstance(r, dict)]
    lines = ["🗂 <b>سجل تغييرات خطتك</b>", ""]
    if not rows:
        return "\n".join(lines + ["مفيش تغييرات مسجلة لسه — <code>/planauto</code> يوزّع، "
                                   "وهنا هتشوف كل تغيير."])
    now_n = len(st.get("plan_assigned") or {})
    lines.append("دلوقتي في خطتك <b>%d</b> ملف." % now_n)
    lines.append("")
    for r in list(reversed(rows))[:int(limit)]:
        frm, to = int(r.get("from") or 0), int(r.get("to") or 0)
        arrow = "⬆️" if to > frm else ("⬇️" if to < frm else "=")
        lines.append("• %s — من %d لـ %d ملف %s" % (str(r.get("ts") or ""), frm, to, arrow))
    lines.append("")
    lines.append("ترجّع آخر تغيير: <code>/planundo</code>")
    return "\n".join(lines)


def notes_by_rows(st=None):
    """عدد الملاحظات لكل مادة + كام واحدة ما اتراجعتش."""
    st = load() if st is None else st
    out = []
    for s in SECTIONS:
        sid = s.get("k") or ""
        if not sid:
            continue
        total = 0
        reviewed = 0
        for k, body in (st.get("notes") or {}).items():
            if not isinstance(body, str) or not body.strip():
                continue
            s_id, _sep, title = str(k).partition("::")
            if s_id != sid or not title or title == "*":
                continue
            total += 1
            if str((st.get("notes_reviewed") or {}).get(k) or "").strip():
                reviewed += 1
        if total:
            out.append({"sid": sid, "name": s.get("n") or sid, "total": total,
                        "reviewed": reviewed, "fresh": total - reviewed})
    out.sort(key=lambda r: -r["total"])
    return out


def notes_by_text(st=None):
    st = load() if st is None else st
    rows = notes_by_rows(st)
    lines = ["📝 <b>ملاحظاتك مادة بمادة</b>", ""]
    if not rows:
        lines.append("مفيش ملاحظات مسجلة — <code>/note fiqh الوضوء راجع الخطوات</code>")
        return "\n".join(lines)
    total = sum(r["total"] for r in rows)
    fresh = sum(r["fresh"] for r in rows)
    lines.append("<b>%d</b> ملاحظة في <b>%d</b> مادة · <b>%d</b> ما اتراجعتش."
                 % (total, len(rows), fresh))
    lines.append("")
    for r in rows[:8]:
        extra = (" · <b>%d</b> جديدة" % r["fresh"]) if r["fresh"] else " · كلها اتراجعت ✅"
        lines.append("• <b>%s</b>: %d ملاحظة%s" % (_esc(r["name"]), r["total"], extra))
    lines.append("")
    lines.append("راجعهم: <code>/notesreview</code> · لمادة: <code>/examnotes fiqh</code>")
    return "\n".join(lines)


# ------------------------------------------------- أسباب الغلطات ونسخ خطة يوم (دورة ١٣٤)
def mb_causes(st=None):
    """(إجمالي المفتوح، [(السبب، العدد)] مرتب بالأكتر)."""
    st = load() if st is None else st
    rows = [it for it in (st.get("mistake_bank") or [])
            if isinstance(it, dict) and not it.get("fixed")]
    counts = {}
    for it in rows:
        why = str(it.get("why") or "").strip() or "من غير سبب"
        counts[why] = counts.get(why, 0) + 1
    out = sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))
    return len(rows), out


def mb_causes_text(st=None):
    st = load() if st is None else st
    total, rows = mb_causes(st)
    lines = ["🏷 <b>غلطاتك حسب السبب</b>", ""]
    if not total:
        return "\n".join(lines + ["مفيش غلطات مفتوحة — تمام 👌",
                                   "سجّل غلطة: <code>/mb fiqh نسيت الخطوات</code>"])
    lines.append("مفتوح: <b>%d</b> غلطة في <b>%d</b> سبب." % (total, len(rows)))
    lines.append("")
    for why, n in rows[:6]:
        pct = int(round(100.0 * n / total))
        lines.append("• <b>%s</b>: %d (%d%%)" % (_esc(why), n, pct))
    top_why, top_n = rows[0]
    lines.append("")
    if top_why != "من غير سبب":
        lines.append("أكتر سبب: <b>%s</b> — %d غلطة. ابدأ بيه." % (_esc(top_why), top_n))
    else:
        lines.append("اكتب أسباب غلطاتك عشان تعرف تبدأ منين: <code>/mbwhy 1,2 نسيان</code>")
    lines.append("اقفل واحدة: <code>/mbfix 1</code> · شوفهم: <code>/mb</code>")
    return "\n".join(lines)


def plan_copy_day(src, dst, st=None):
    """ينسخ خطة يوم ليوم تاني (الملفات اللي في اليوم الهدف مش بتتلمس)."""
    st = load() if st is None else st
    a = plan_on(src, st)
    b = plan_on(dst, st)
    if a is None:
        return False, "اليوم «%s» مش مفهوم — جرّب <code>/plancopy today tomorrow</code>" % src
    if b is None:
        return False, "اليوم «%s» مش مفهوم — استخدم تاريخ زي 2026-12-30 أو tomorrow" % dst
    src_day, dst_day = a["day"], b["day"]
    if src_day == dst_day:
        return False, "اليومين نفس الحاجة."
    assigned = st.get("plan_assigned") or {}
    moved = 0
    skipped = 0
    for k, day_s in list(assigned.items()):
        if str(day_s or "")[:10] != src_day.isoformat():
            continue
        if (st.get("items") or {}).get(k, {}).get("done"):
            skipped += 1
            continue
        assigned[k] = dst_day.isoformat()
        moved += 1
    if not moved:
        return False, ("مفيش ملفات فاضلة في خطة %s تنسخها." % src_day.isoformat())
    st["plan_assigned"] = assigned
    save(st)
    msg = "📋 اتنقلت <b>%d</b> ملف من %s لـ %s." % (
        moved, src_day.isoformat()[5:], dst_day.isoformat()[5:])
    if skipped:
        msg += "\nاتساب <b>%d</b> ملف خلصان في مكانه." % skipped
    left = len([r for r in (plan_on(dst_day.isoformat(), st) or {}).get("rows") or []
                if not r["done"]])
    msg += "\nخطة %s بقى فيها <b>%d</b> ملف فاضل." % (dst_day.isoformat()[5:], left)
    return True, msg


# ------------------------------------------------- تفريغ يوم وملء الأيام (دورة ١٣٥)
def plan_clear_day(day, st=None):
    """يفرّغ يوم من الخطة (الملفات الخلصانة مش بتتلمس)."""
    st = load() if st is None else st
    d = plan_on(day, st)
    if d is None:
        return False, "اليوم «%s» مش مفهوم — جرّب today أو tomorrow أو 2026-12-30" % day
    want = d["day"].isoformat()
    assigned = st.get("plan_assigned") or {}
    removed = kept = 0
    for k, day_s in list(assigned.items()):
        if str(day_s or "")[:10] != want:
            continue
        if (st.get("items") or {}).get(k, {}).get("done"):
            kept += 1
            continue
        del assigned[k]
        removed += 1
    if not removed:
        return False, "مفيش ملفات فاضلة في %s تفرّغها." % want[5:]
    st["plan_assigned"] = assigned
    save(st)
    msg = "🧹 اتفضّى <b>%d</b> ملف من خطة %s." % (removed, want[5:])
    if kept:
        msg += "\nاتساب <b>%d</b> ملف خلصان في مكانه." % kept
    msg += "\nترجّعها: <code>/planundo</code>"
    return True, msg


def plan_fill(days=14, st=None):
    """يحط الملفات اللي مش في الخطة خالص في الأيام الفاضية."""
    st = load() if st is None else st
    try:
        horizon = int(str(days).strip())
    except (TypeError, ValueError):
        return False, "اكتب عدد الأيام: <code>/planfill 14</code>"
    if horizon < 1 or horizon > 60:
        return False, "عدد الأيام من ١ لـ ٦٠."
    assigned = st.get("plan_assigned") or {}
    loose = []
    for sid, _idx, item in all_items():
        title = str(item.get("t") or "")
        if not title:
            continue
        k = key(sid, title)
        if k in assigned:
            continue
        if (st.get("items") or {}).get(k, {}).get("done"):
            continue
        loose.append((sid, title))
    if not loose:
        return False, "كل ملفاتك الفاضلة معمولها خطة — تمام ✅"
    free = [r for r in plan_free_days(horizon, st) if r["files"] == 0 and not r["exams"]]
    if not free:
        return False, ("مفيش أيام فاضية في الـ%d يوم الجايين — <code>/planfree</code> يشوف "
                       "الأيام، و<code>/planclearday</code> يفرّغ يوم." % horizon)
    per_day = 2
    slots = []
    for r in free:
        slots.extend([r["d"]] * per_day)
    placed = 0
    for (sid, title), day in zip(loose, slots):
        assigned[key(sid, title)] = day
        placed += 1
    st["plan_assigned"] = assigned
    save(st)
    left = len(loose) - placed
    msg = "📅 اتحط <b>%d</b> ملف في %d يوم فاضي (ملفين كل يوم)." % (placed, len(free))
    if left:
        msg += "\nفاضل <b>%d</b> ملف بره الخطة — كبّر المدة: <code>/planfill 30</code>" % left
    msg += "\nترجّعها: <code>/planundo</code>"
    return True, msg


# ------------------------------------------------- تعديل ملاحظة جلسة وزحزحة الخطة (دورة ١٣٦)
def session_note_edit(text, st=None):
    """يعدّل ملاحظة آخر جلسة، أو يمسحها لو النص "-"."""
    st = load() if st is None else st
    log = [r for r in (st.get("sessions_log") or []) if isinstance(r, dict)]
    if not log:
        return False, "مفيش جلسة مسجلة — سجّل دقايق الأول: <code>/logminutes 25</code>"
    last = log[-1]
    old = str(last.get("n") or "").strip()
    if not old:
        return False, ("آخر جلسة مفيهاش ملاحظة — اكتبها: "
                       "<code>/sessionnote خلصت أول ٣ صفحات</code>")
    new = " ".join(str(text or "").split())
    if new == "-":
        last.pop("n", None)
        st["sessions_log"] = log
        save(st)
        return True, "🗑 اتشالت ملاحظة آخر جلسة."
    if not new:
        return False, ("آخر ملاحظة: <i>%s</i>\nلتعدّلها: <code>/sessionnoteedit النص الجديد</code>\n"
                       "لمسحها: <code>/sessionnoteedit -</code>" % _esc(_clip(old, 90)))
    last["n"] = new[:200]
    st["sessions_log"] = log
    save(st)
    return True, "✏️ اتعدلت ملاحظة آخر جلسة: <i>%s</i>" % _esc(_clip(new, 90))


def plan_shift(days=1, st=None):
    """يزحزح خطة الأيام الجاية كذا يوم للأمام (أو للخلف بالسالب)."""
    st = load() if st is None else st
    try:
        n = int(str(days).strip())
    except (TypeError, ValueError):
        return False, "اكتب عدد الأيام: <code>/planshift 1</code> (أو <code>-1</code> للخلف)"
    if n == 0:
        return False, "صفر مش زحزحة."
    if abs(n) > 30:
        return False, "الزحزحة من -٣٠ لـ ٣٠ يوم."
    assigned = st.get("plan_assigned") or {}
    if not assigned:
        return False, "خطتك فاضية — <code>/planfill</code> أو <code>/planauto</code> الأول."
    today_d = now_local().date()
    moved = skipped = 0
    for k, day_s in list(assigned.items()):
        try:
            d = dt.date.fromisoformat(str(day_s or "")[:10])
        except (TypeError, ValueError):
            continue
        if d < today_d:
            skipped += 1
            continue
        if (st.get("items") or {}).get(k, {}).get("done"):
            skipped += 1
            continue
        assigned[k] = (d + dt.timedelta(days=n)).isoformat()
        moved += 1
    if not moved:
        return False, "مفيش ملفات فاضلة في الأيام الجاية تزحزحها."
    st["plan_assigned"] = assigned
    save(st)
    word = "قدّم" if n < 0 else "أخّر"
    msg = "🗓 %s <b>%d</b> ملف %d يوم." % (word, moved, abs(n))
    if skipped:
        msg += "\nاتساب <b>%d</b> ملف (خلصان أو عدّى يومه)." % skipped
    msg += "\nترجّعها: <code>/planundo</code>"
    return True, msg


# ------------------------------------------------- غلطات مقفولة ومواد من غير هدف (دورة ١٣٧)
def mb_closed(days=30, st=None):
    """الغلطات اللي قفلتها في آخر كام يوم."""
    st = load() if st is None else st
    since = (now_local().date() - dt.timedelta(days=int(days))).isoformat()
    out = []
    for it in (st.get("mistake_bank") or []):
        if not isinstance(it, dict):
            continue
        fixed = str(it.get("fixed") or "")[:10]
        if not fixed or fixed < since:
            continue
        sid = str(it.get("sid") or "")
        out.append({"d": fixed, "what": str(it.get("what") or ""),
                    "why": str(it.get("why") or ""), "name": (section(sid) or {}).get("n") or sid})
    out.sort(key=lambda r: r["d"], reverse=True)
    return out


def mb_closed_text(days=30, st=None):
    st = load() if st is None else st
    rows = mb_closed(days, st)
    lines = ["✅ <b>غلطات قفلتها</b>", ""]
    if not rows:
        return "\n".join(lines + [
            "مفيش غلطات مقفولة في آخر %d يوم." % int(days),
            "اقفل واحدة: <code>/mbfix 1</code> (الأرقام من <code>/mb</code>)"])
    lines.append("<b>%d</b> غلطة قفلتها في آخر %d يوم:" % (len(rows), int(days)))
    lines.append("")
    for r in rows[:10]:
        extra = (" · <i>%s</i>" % _esc(_clip(r["why"], 18))) if r["why"] else ""
        lines.append("• %s — %s (%s)%s" % (r["d"][5:], _esc(_clip(r["what"], 40)),
                                           _esc(r["name"]), extra))
    if len(rows) > 10:
        lines.append("… و%d كمان." % (len(rows) - 10))
    lines.append("")
    lines.append("شوف المفتوح: <code>/mb</code> · الأسباب: <code>/mbcauses</code>")
    return "\n".join(lines)


def targets_missing(st=None):
    """مواد لسه مفيهاش هدف درجة."""
    st = load() if st is None else st
    targets = st.get("targets") or {}
    out = []
    for s in SECTIONS:
        sid = s.get("k") or ""
        if not sid:
            continue
        try:
            has = float(targets.get(sid) or 0)
        except (TypeError, ValueError):
            has = 0.0
        if has > 0:
            continue
        grades = [g for g in (st.get("grades") or {}).get(sid) or [] if isinstance(g, dict)]
        last = ""
        pct = None
        if grades:
            g = grades[-1]
            try:
                s_v, m_v = float(g.get("s") or 0), float(g.get("m") or 0)
                pct = int(round(100.0 * s_v / m_v)) if m_v else None
            except (TypeError, ValueError):
                pct = None
            last = str(g.get("d") or "")[:10]
        out.append({"sid": sid, "name": s.get("n") or sid, "pct": pct, "last": last,
                    "files": len((s.get("items") or []))})
    return out


def targets_missing_text(st=None):
    st = load() if st is None else st
    rows = targets_missing(st)
    lines = ["🎯 <b>مواد من غير هدف</b>", ""]
    if not rows:
        return "\n".join(lines + ["كل موادك ليها هدف محدد ✅ <code>/gradeboard</code> يشوفها."])
    lines.append("<b>%d</b> مادة مفيهاش هدف:" % len(rows))
    lines.append("")
    for r in rows[:8]:
        tail = ""
        if r["pct"] is not None:
            tail = " · آخر درجة %d%% (%s)" % (r["pct"], r["last"][5:] or r["last"])
        lines.append("• <b>%s</b>%s" % (_esc(r["name"]), tail))
    lines.append("")
    lines.append("حدد هدف: <code>/target %s 85</code>" % rows[0]["sid"])
    lines.append("أو الكل مرة واحدة: <code>/targetsimport</code>")
    return "\n".join(lines)


# ------------------------------------------------- بحث في الأوامر وامتحانات متزاحمة (دورة ١٣٨)
def help_search(query, st=None):
    """يدوّر في سطور الدليل — عشان تلاقي الأمر من كلمة."""
    q = " ".join(str(query or "").split()).strip().lower()
    if not q:
        return "اكتب كلمة تدوّر بيها: <code>/help خطة</code>"
    hits = []
    for line in help_text(st).splitlines():
        if q in line.lower():
            hits.append(line.strip())
    lines = ["🔎 <b>نتايج البحث في الأوامر</b>", ""]
    if not hits:
        return "\n".join(lines + ["مفيش أمر فيه «%s»." % _esc(_clip(q, 30)),
                                   "الأوامر كلها: <code>/help</code>"])
    lines.append("<b>%d</b> نتيجة لـ «%s»:" % (len(hits), _esc(_clip(q, 30))))
    lines.append("")
    for h in hits[:12]:
        lines.append(h)
    return "\n".join(lines)


def exam_conflicts(st=None):
    """امتحانات في نفس اليوم أو ورا بعض من غير يوم فاضي."""
    st = load() if st is None else st
    rows = exam_rows(st)
    same = {}
    for r in rows:
        same.setdefault(r["date"], []).append(r)
    out = {"same": [v for v in same.values() if len(v) > 1], "tight": []}
    for a, b in zip(rows, rows[1:]):
        try:
            gap = (dt.date.fromisoformat(b["date"]) - dt.date.fromisoformat(a["date"])).days
        except (TypeError, ValueError):
            continue
        if gap == 1:
            out["tight"].append((a, b))
    return out


def exam_conflict_text(st=None):
    st = load() if st is None else st
    data = exam_conflicts(st)
    rows = exam_rows(st)
    lines = ["⚠️ <b>امتحانات متزاحمة</b>", ""]
    if not rows:
        return "\n".join(lines + ["مفيش امتحانات مسجلة — <code>/exam fiqh 2027-01-05</code>"])
    if not data["same"] and not data["tight"]:
        return "\n".join(lines + ["امتحاناتك موزّعة كويس — مفيش يومين ورا بعض ✅",
                                   "شوفها: <code>/exam</code>"])
    for group in data["same"]:
        names = "، ".join(_esc(g["n"]) for g in group)
        lines.append("🔴 <b>%s</b>: %s في نفس اليوم." % (group[0]["date"][5:], names))
    for a, b in data["tight"]:
        lines.append("🟠 <b>%s</b> %s، وبعدها <b>%s</b> %s — يوم واحد بس بينهم." % (
            a["date"][5:], _esc(a["n"]), b["date"][5:], _esc(b["n"])))
    lines.append("")
    lines.append("خطّط قبلهم: <code>/examplan %s</code> · الدقايق: <code>/examminutes</code>"
                 % (rows[0]["k"]))
    return "\n".join(lines)


# ------------------------------------------------- مواد من غير درجات (دورة ١٣٩)
def grades_missing(st=None):
    """مواد لسه مفيهاش أي درجة مسجلة."""
    st = load() if st is None else st
    out = []
    for s in SECTIONS:
        sid = s.get("k") or ""
        if not sid:
            continue
        rows = [g for g in (st.get("grades") or {}).get(sid) or [] if isinstance(g, dict)]
        if rows:
            continue
        exam = str((st.get("exams") or {}).get(sid) or "")[:10]
        out.append({"sid": sid, "name": s.get("n") or sid, "exam": exam,
                    "files": len(s.get("items") or [])})
    return out


def grades_missing_text(st=None):
    st = load() if st is None else st
    rows = grades_missing(st)
    lines = ["🧮 <b>مواد من غير درجات</b>", ""]
    if not rows:
        return "\n".join(lines + ["كل موادك فيها درجات مسجلة ✅ <code>/gradeboard</code> يشوفها."])
    lines.append("<b>%d</b> مادة مفيهاش أي درجة:" % len(rows))
    lines.append("")
    for r in rows[:8]:
        tail = ""
        if r["exam"]:
            tail = " · امتحان %s" % r["exam"][5:]
        lines.append("• <b>%s</b> (%d ملف)%s" % (_esc(r["name"]), r["files"], tail))
    lines.append("")
    lines.append("سجّل أول درجة: <code>/grade %s 18/20</code>" % rows[0]["sid"])
    lines.append("أو كذا واحدة: <code>/gradesimport</code>")
    return "\n".join(lines)


# ------------------------------------------------- جلساتي CSV وغلطاتي بمادة (دورة ١٤٠)
def sessions_csv(st=None):
    """CSV بكل جلساتك: الوقت، الدقايق، الملف، الملاحظة."""
    st = load() if st is None else st
    rows = [r for r in (st.get("sessions_log") or []) if isinstance(r, dict)]
    lines = ["ts,minutes,file,note"]
    for r in rows:
        item = str(r.get("item") or "")
        title = item.split("::")[-1] if "::" in item else item
        note = str(r.get("n") or "").replace('"', "'").replace("\n", " ")
        lines.append('"%s",%d,"%s","%s"' % (str(r.get("ts") or ""), int(r.get("min") or 0),
                                            title.replace('"', "'"), note))
    return ("\n".join(lines) + "\n").encode("utf-8")


def mb_by_subject(st=None):
    """(المفتوح لكل مادة، المقفول لكل مادة) مرتب بالمفتوح."""
    st = load() if st is None else st
    bank = [it for it in (st.get("mistake_bank") or []) if isinstance(it, dict)]
    agg = {}
    for it in bank:
        sid = str(it.get("sid") or "")
        rec = agg.setdefault(sid, {"open": 0, "closed": 0})
        if it.get("fixed"):
            rec["closed"] += 1
        else:
            rec["open"] += 1
    out = []
    for sid, rec in agg.items():
        out.append({"sid": sid, "name": (section(sid) or {}).get("n") or sid,
                    "open": rec["open"], "closed": rec["closed"]})
    out.sort(key=lambda r: (-r["open"], -r["closed"], r["sid"]))
    return out


def mb_by_subject_text(st=None):
    st = load() if st is None else st
    rows = mb_by_subject(st)
    lines = ["📊 <b>غلطاتك مادة بمادة</b>", ""]
    if not rows:
        return "\n".join(lines + ["مفيش غلطات مسجلة — <code>/mb fiqh نسيت الخطوات</code>"])
    total_open = sum(r["open"] for r in rows)
    total_closed = sum(r["closed"] for r in rows)
    lines.append("مفتوح: <b>%d</b> · مقفول: <b>%d</b>" % (total_open, total_closed))
    lines.append("")
    for r in rows[:8]:
        if not r["open"] and not r["closed"]:
            continue
        lines.append("• <b>%s</b> — مفتوح %d · مقفول %d" % (_esc(r["name"]), r["open"],
                                                          r["closed"]))
    worst = [r for r in rows if r["open"]]
    if worst:
        lines.append("")
        lines.append("ابدأ بـ<b>%s</b>: <code>/mb</code> يشوف الغلطات بالأرقام."
                     % _esc(worst[0]["name"]))
    return "\n".join(lines)


# ------------------------------------------------- خطتك مادة بمادة (دورة ١٤١)
def plan_by_subject(st=None):
    """لكل مادة: كام ملف في الخطة، كام خلص، وكام فاضل."""
    st = load() if st is None else st
    agg = {}
    for k, day in (st.get("plan_assigned") or {}).items():
        sid = str(k).split("::")[0]
        if not sid:
            continue
        rec = agg.setdefault(sid, {"total": 0, "done": 0})
        rec["total"] += 1
        if (st.get("items") or {}).get(k, {}).get("done"):
            rec["done"] += 1
    out = []
    for sid, rec in agg.items():
        out.append({"sid": sid, "name": (section(sid) or {}).get("n") or sid,
                    "total": rec["total"], "done": rec["done"],
                    "left": rec["total"] - rec["done"]})
    out.sort(key=lambda r: (-r["left"], -r["total"], r["sid"]))
    return out


def plan_by_subject_text(st=None):
    st = load() if st is None else st
    rows = plan_by_subject(st)
    lines = ["🗂 <b>خطتك مادة بمادة</b>", ""]
    if not rows:
        return "\n".join(lines + ["خطتك فاضية — <code>/planfill</code> أو <code>/planauto</code>"])
    total = sum(r["total"] for r in rows)
    done = sum(r["done"] for r in rows)
    lines.append("في الخطة: <b>%d</b> ملف · خلصت <b>%d</b>" % (total, done))
    lines.append("")
    for r in rows[:8]:
        pct = int(round(100.0 * r["done"] / r["total"])) if r["total"] else 0
        lines.append("• <b>%s</b>: %d ملف · خلصت %d%% · فاضل %d" % (
            _esc(r["name"]), r["total"], pct, r["left"]))
    lines.append("")
    if rows[0]["left"]:
        lines.append("أكتر حاجة متأخرة: <b>%s</b> — <code>/planon today</code> يشوف يومك."
                     % _esc(rows[0]["name"]))
    else:
        lines.append("كل اللي في خطتك خلص 🎉 — <code>/planfill</code> يضيف الجديد.")
    return "\n".join(lines)


# ------------------------------------------------- خطة وامتحانات كملفات CSV (دورة ١٤٢)
def plan_csv(st=None):
    """CSV بخطتك: اليوم، المادة، الملف، خلص ولا لأ."""
    st = load() if st is None else st
    rows = []
    for k, day in (st.get("plan_assigned") or {}).items():
        sid, _sep, title = str(k).partition("::")
        rec = (st.get("items") or {}).get(k) or {}
        rows.append({"day": str(day or "")[:10], "sid": sid,
                     "name": (section(sid) or {}).get("n") or sid,
                     "title": title or k, "done": "1" if rec.get("done") else "0"})
    rows.sort(key=lambda r: (r["day"], r["name"], r["title"]))
    lines = ["day,subject,file,done"]
    for r in rows:
        lines.append('"%s","%s","%s",%s' % (r["day"], r["name"].replace('"', "'"),
                                            r["title"].replace('"', "'"), r["done"]))
    return ("\n".join(lines) + "\n").encode("utf-8")


def exams_csv(st=None):
    """CSV بامتحاناتك: المادة، التاريخ، فاضل كام يوم."""
    st = load() if st is None else st
    rows = exam_rows(st)
    lines = ["subject,code,date,days_left"]
    for r in rows:
        lines.append('"%s","%s","%s",%d' % (str(r["n"]).replace('"', "'"), r["k"],
                                            str(r["date"])[:10], int(r["days"])))
    return ("\n".join(lines) + "\n").encode("utf-8")


# ------------------------------------------------- توقع الدرجة الجاية (دورة ١٤٣)
def grade_predict(st=None, limit=3):
    """توقع الدرجة الجاية من آخر درجاتك (الأحدث له وزن أكبر)."""
    st = load() if st is None else st
    targets = st.get("targets") or {}
    out = []
    for s in SECTIONS:
        sid = s.get("k") or ""
        if not sid:
            continue
        rows = [g for g in (st.get("grades") or {}).get(sid) or [] if isinstance(g, dict)]
        pcts = []
        for g in rows[-int(limit):]:
            try:
                s_v, m_v = float(g.get("s") or 0), float(g.get("m") or 0)
            except (TypeError, ValueError):
                continue
            if m_v > 0:
                pcts.append(100.0 * s_v / m_v)
        if not pcts:
            continue
        weights = list(range(1, len(pcts) + 1))
        pred = sum(p * w for p, w in zip(pcts, weights)) / float(sum(weights))
        try:
            target = float(targets.get(sid) or 0)
        except (TypeError, ValueError):
            target = 0.0
        out.append({"sid": sid, "name": s.get("n") or sid, "pred": int(round(pred)),
                    "last": int(round(pcts[-1])), "n": len(pcts), "target": int(target)})
    out.sort(key=lambda r: r["pred"])
    return out


def grade_predict_text(st=None):
    st = load() if st is None else st
    rows = grade_predict(st)
    lines = ["🔮 <b>توقع درجتك الجاية</b>", ""]
    if not rows:
        return "\n".join(lines + ["مفيش درجات كفاية — <code>/grade fiqh 18/20</code>"])
    lines.append("<i>من آخر ٣ درجات، الأحدث له وزن أكبر.</i>")
    lines.append("")
    for r in rows[:8]:
        part = "• <b>%s</b>: متوقع <b>%d%%</b> (آخرها %d%%)" % (_esc(r["name"]), r["pred"],
                                                                r["last"])
        if r["target"]:
            gap = r["pred"] - r["target"]
            if gap >= 0:
                part += " · فوق هدفك ✅"
            elif gap >= -10:
                part += " · قريب من هدفك (%d%%)" % r["target"]
            else:
                part += " · بعيد عن هدفك (%d%%)" % r["target"]
        lines.append(part)
    lines.append("")
    low = [r for r in rows if r["target"] and r["pred"] < r["target"] - 10]
    if low:
        lines.append("ابدأ بـ<b>%s</b>: <code>/gradebook %s</code> يشوف درجاتها."
                     % (_esc(low[0]["name"]), low[0]["sid"]))
    else:
        lines.append("كمّل كده: <code>/gradeweek</code> يشوف أسبوعك.")
    lines.append("")
    lines.append("الدهان مش حكم — التوقع بيتغير مع أول درجة جديدة.")
    return "\n".join(lines)


# ------------------------------------------------- الراحة بين الجلسات (دورة ١٤٤)
def session_breaks(days=7, st=None):
    """(عدد الفواصل، متوسط الدقايق، أقصر، أطول) من سجل جلساتك."""
    st = load() if st is None else st
    since = (now_local() - dt.timedelta(days=int(days))).strftime("%Y-%m-%d %H:%M:%S")
    stamps = []
    for r in (st.get("sessions_log") or []):
        if not isinstance(r, dict):
            continue
        raw = str(r.get("ts") or "")
        if raw < since:
            continue
        try:
            stamps.append(dt.datetime.strptime(raw[:19], "%Y-%m-%d %H:%M:%S"))
        except ValueError:
            continue
    stamps.sort()
    gaps = []
    for a, b in zip(stamps, stamps[1:]):
        mins = int(round((b - a).total_seconds() / 60.0))
        if 0 <= mins <= 600:
            gaps.append(mins)
    if not gaps:
        return {"n": 0, "avg": 0, "short": 0, "long": 0, "sessions": len(stamps),
                "days": int(days)}
    return {"n": len(gaps), "avg": int(round(sum(gaps) / len(gaps))), "short": min(gaps),
            "long": max(gaps), "sessions": len(stamps), "days": int(days)}


def session_break_text(st=None):
    st = load() if st is None else st
    d = session_breaks(7, st)
    lines = ["☕ <b>الراحة بين جلساتك</b>", ""]
    if d["n"] == 0:
        lines.append("محتاج جلسة تانية على الأقل في الأسبوع ده عشان أحسب الفواصل.")
        lines.append("")
        lines.append("سجّل: <code>/logminutes 25</code>")
        return "\n".join(lines)
    lines.append("<i>آخر ٧ أيام · %d جلسة</i>" % d["sessions"])
    lines.append("")
    lines.append("متوسط الراحة: <b>%d</b> دقيقة" % d["avg"])
    lines.append("أقصر راحة: %d دقيقة · أطول راحة: %d دقيقة" % (d["short"], d["long"]))
    lines.append("")
    if d["avg"] < 5:
        lines.append("راحتك قصيرة أوي — ٥-١٠ دقايق بين الجلسات بيرجّع تركيزك.")
    elif d["avg"] > 60:
        lines.append("الفواصل طويلة — جرّب جلسة أطول شوية بدل الوقفات الكتير.")
    else:
        lines.append("إيقاعك متوازن — كمّل كده.")
    lines.append("")
    lines.append("جلسة جديدة: <code>/focus</code> · التاريخ: <code>/sessions</code>")
    return "\n".join(lines)


# ------------------------------------------------- ملاحظات مادة كملف (دورة ١٤٥)
def notes_export(sid, st=None):
    """يكتب ملف ملاحظات مادة — (تم؟، رسالة، مسار الملف)."""
    st = load() if st is None else st
    sid = str(sid or "").strip()
    sec = section(sid)
    if not sec:
        return False, "المادة «%s» مش موجودة — <code>/board</code> يشوف الأكواد." % sid, None
    rows = []
    for k, body in (st.get("notes") or {}).items():
        if not isinstance(body, str) or not body.strip():
            continue
        s_id, _sep, title = str(k).partition("::")
        if s_id != sid or not title or title == "*":
            continue
        reviewed = str((st.get("notes_reviewed") or {}).get(k) or "")[:10]
        rows.append((title, body.strip(), reviewed))
    if not rows:
        return False, ("مفيش ملاحظات على %s — <code>/note %s اسم_الملف ملاحظتك</code>"
                       % (sec.get("n") or sid, sid)), None
    rows.sort(key=lambda r: r[0])
    name = sec.get("n") or sid
    lines = ["ملاحظات %s" % name, "=" * (9 + len(name)), ""]
    for title, body, reviewed in rows:
        lines.append("• %s" % title)
        lines.append("  %s" % body.replace("\n", "\n  "))
        lines.append("  آخر مراجعة: %s" % (reviewed or "لسه ما اتراجعتش"))
        lines.append("")
    path = Path(DATA_DIR) / ("notes_%s.txt" % sid)
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("\n".join(lines).strip() + "\n", encoding="utf-8")
    except Exception:  # noqa: BLE001
        return False, "معرفتش أجهّز الملف، جرّب تاني.", None
    return True, "📄 %d ملاحظة في %s جاهزة في الملف." % (len(rows), name), str(path)


def notes_export_path(sid):
    return Path(DATA_DIR) / ("notes_%s.txt" % str(sid or "").strip())


# ------------------------------------------------- كل ملاحظات مادة (دورة ١٤٦)
def subject_notes_rows(sid, st=None):
    """(العنوان، الملاحظة، آخر مراجعة) لكل ملاحظات مادة."""
    st = load() if st is None else st
    sid = str(sid or "").strip()
    out = []
    for k, body in (st.get("notes") or {}).items():
        if not isinstance(body, str) or not body.strip():
            continue
        s_id, _sep, title = str(k).partition("::")
        if s_id != sid or not title or title == "*":
            continue
        out.append({"title": title, "body": body.strip(),
                    "reviewed": str((st.get("notes_reviewed") or {}).get(k) or "")[:10]})
    out.sort(key=lambda r: r["title"])
    return out


def subject_notes_text(sid, st=None):
    st = load() if st is None else st
    sid = str(sid or "").strip()
    sec = section(sid)
    if not sec:
        return "المادة «%s» مش موجودة — <code>/board</code> يشوف الأكواد." % sid
    rows = subject_notes_rows(sid, st)
    name = sec.get("n") or sid
    lines = ["📝 <b>ملاحظات %s</b>" % _esc(name), ""]
    if not rows:
        lines.append("مفيش ملاحظات في المادة دي.")
        lines.append("")
        lines.append("اكتب: <code>/note %s اسم_الملف ملاحظتك</code>" % sid)
        return "\n".join(lines)
    fresh = [r for r in rows if not r["reviewed"]]
    lines.append("<b>%d</b> ملاحظة" % len(rows)
                 + ("، منهم <b>%d</b> ما اتراجعتش." % len(fresh) if fresh else "."))
    lines.append("")
    for r in rows[:8]:
        lines.append("• <b>%s</b>" % _esc(_clip(r["title"], 40)))
        lines.append("   <i>%s</i>" % _esc(_clip(r["body"], 110)))
        if r["reviewed"]:
            lines.append("   آخر مراجعة: %s" % r["reviewed"][5:])
    if len(rows) > 8:
        lines.append("… و%d ملاحظة كمان — نزّلهم: <code>/notesfile %s</code>"
                     % (len(rows) - 8, sid))
    lines.append("")
    lines.append("راجعهم: <code>/notesreview</code>")
    return "\n".join(lines)


# ------------------------------------------------- امتحانات الأسبوع الجاي (دورة ١٤٧)
def exams_week(days=7, st=None):
    """امتحانات الأسبوع الجاي مع كام ملف فاضل في كل مادة."""
    st = load() if st is None else st
    out = []
    for r in exam_rows(st):
        if r["days"] < 0 or r["days"] > int(days):
            continue
        sid = r["k"]
        left = 0
        for it in (section_full(sid) or {}).get("items") or []:
            title = str(it.get("t") or "")
            if not title:
                continue
            if (st.get("items") or {}).get(key(sid, title), {}).get("done"):
                continue
            left += 1
        out.append({"k": sid, "n": r["n"], "date": r["date"], "days": r["days"], "left": left})
    return out


def exams_week_text(st=None):
    st = load() if st is None else st
    rows = exams_week(7, st)
    lines = ["📅 <b>امتحانات الأسبوع الجاي</b>", ""]
    if not rows:
        return "\n".join(lines + ["مفيش امتحانات في الأسبوع الجاي — تمام 👌",
                                   "كل امتحاناتك: <code>/exam</code>"])
    for r in rows:
        when = "النهارده" if r["days"] == 0 else ("بكرة" if r["days"] == 1
                                                 else "فاضل %d يوم" % r["days"])
        line = "• <b>%s</b> — %s (%s)" % (_esc(r["n"]), r["date"][5:], when)
        if r["left"]:
            line += " · فاضل <b>%d</b> ملف" % r["left"]
        else:
            line += " · ملفاتك خلصت ✅"
        lines.append(line)
    lines.append("")
    worst = max(rows, key=lambda r: r["left"])
    if worst["left"]:
        lines.append("الأولوية: <b>%s</b> — <code>/examplan %s</code>"
                     % (_esc(worst["n"]), worst["k"]))
    lines.append("دقايق كل امتحان: <code>/examminutes</code>")
    return "\n".join(lines)
