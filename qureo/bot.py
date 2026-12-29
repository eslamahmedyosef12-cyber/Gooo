# -*- coding: utf-8 -*-
"""QUREO EXAM BOT — بوت مذاكرة JavaScript (المستويات 1–17) + محرر أكواد.

التشغيل:  python bot.py
لو التوكن غلط البوت بيقف فورًا بكود خروج 78 (مش بيعيد المحاولة في حلقة).
"""
import csv
import html
import re
import io
import asyncio
import datetime as dt
import logging
import logging.handlers
import os
import sys
import threading
import time
from pathlib import Path

from functools import lru_cache

from dotenv import load_dotenv
from telegram import (
    LinkPreviewOptions,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    Update,
    WebAppInfo,
)
from telegram.constants import ParseMode
from telegram.error import BadRequest, Conflict, InvalidToken, TelegramError
from telegram.ext import (
    PicklePersistence,
    Defaults,
    TypeHandler,
    Application,
    CallbackQueryHandler,
    CommandHandler,
    ContextTypes,
    ConversationHandler,
    MessageHandler,
    filters,
)

import assistant
import codecheck
import content as C
import db
import plus

ROOT = Path(__file__).resolve().parent
MAXLEN = 3600

# حمل: كام تحديث يتعالج في نفس الوقت، وحدود الشبكة (ثواني) عشان طلب بطيء ما يعلّقش البوت
CONCURRENT_UPDATES = int(os.getenv("CONCURRENT_UPDATES", "48"))
POOL_SIZE = int(os.getenv("POOL_SIZE", "256"))
NET_TIMEOUT = float(os.getenv("NET_TIMEOUT", "20"))
EXIT_CONFIG = 78
START_TS = time.time()

logging.basicConfig(
    level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s"
)

# لوج على ملف كمان: التحذيرات والأخطاء بس، عشان نقدر نشوف أي عطل بعد ما يحصل
LOG_PATH = os.getenv("LOG_PATH", "/tmp/qureo_bot.log")
try:
    _fh = logging.handlers.RotatingFileHandler(
        LOG_PATH, maxBytes=2_000_000, backupCount=2, encoding="utf-8")
    _fh.setLevel(logging.WARNING)
    _fh.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(name)s %(message)s"))
    logging.getLogger().addHandler(_fh)
except Exception:  # noqa: BLE001
    pass


# httpx بيسجّل رابط كل طلب، والتوكن جوّه الرابط — نقفل اللوج ده عشان التوكن ما يتكتبش في أي ملف
for _noisy in ("httpx", "httpcore"):
    logging.getLogger(_noisy).setLevel(logging.WARNING)
log = logging.getLogger("qureo")

load_dotenv(ROOT / ".env")
TOKEN = os.getenv("BOT_TOKEN", "").strip()
# حالة المحادثات (التسجيل/الدخول) بتتحفظ على القرص عشان متضيعش لو البوت أعاد التشغيل
STATE_PATH = os.environ.get("PTB_STATE", "/tmp/qureo_state.pickle")
# سجل مختصر لكل ضغطة/رسالة — بيتسحب مع الداتا عشان نعرف الطالب عمل إيه
ACTIVITY_PATH = os.environ.get("ACTIVITY_PATH", "/tmp/qureo_activity.jsonl")
DEV_MODE = os.getenv("DEV_MODE", "false").lower() == "true"
ADMIN_IDS = {int(x) for x in os.getenv("ADMIN_IDS", "").replace(" ", "").split(",") if x.isdigit()}
ASK_NAME, ASK_GRADE, ASK_SCHOOL, ASK_PIN = range(4)
LOGIN_CODE, LOGIN_PIN = range(10, 12)
GRADES = [
    ("الصف الأول الثانوي", "g1"),
    ("الصف الثاني الثانوي", "g2"),
    ("الصف الثالث الثانوي", "g3"),
    ("الصف الثالث الإعدادي", "p3"),
    ("جامعة / أكبر", "uni"),
    ("غير ذلك", "other"),
]


def webapp_url() -> str:
    """رابط المحرر: من البيئة أو من ملف يكتبه tunnel.sh (نفق HTTPS مجاني)."""
    url = os.getenv("WEBAPP_URL", "").strip()
    if not url:
        f = ROOT / "data" / "webapp_url.txt"
        if f.exists():
            url = f.read_text(encoding="utf-8").strip()
    return url if url.startswith("https://") else ""


def valid_lv(n) -> bool:
    try:
        return 1 <= int(n) <= C.levels_count()
    except Exception:
        return False


def block_at(lv: int, ls: int, bi: int):
    """يرجّع البلوك بأمان (None لو الفهرس غلط) — عشان أي زر قديم ميكسرش البوت."""
    try:
        lessons = C.level(lv)["lessons"]
        if not (1 <= ls <= len(lessons)):
            return None
        blocks = lessons[ls - 1]["blocks"]
        if not (0 <= bi < len(blocks)):
            return None
        return blocks[bi]
    except Exception:
        return None


def esc(s) -> str:
    return html.escape(str(s or ""), quote=False)


def short(s, n=48) -> str:
    s = str(s or "").strip().replace("\n", " ")
    return s if len(s) <= n else s[: n - 1] + "…"


# ---------------------------------------------------------------- home / menus
def home_kb(uid: int = 0) -> InlineKeyboardMarkup:
    rows = []
    url = webapp_url()
    if url:
        rows.append([InlineKeyboardButton("💻 محرر الأكواد", web_app=WebAppInfo(url=url))])
    else:
        rows.append([InlineKeyboardButton("💻 محرر الأكواد", callback_data="editor")])
    rows.append(
        [
            InlineKeyboardButton("📚 المستويات", callback_data="levels"),
            InlineKeyboardButton("🧠 اختبر نفسك", callback_data="quizmenu"),
        ]
    )
    rows.append(
        [
            InlineKeyboardButton("📊 تقدمي", callback_data="progress"),
            InlineKeyboardButton("⚡ مراجعة سريعة", callback_data="quick:0"),
        ]
    )
    rows.append([InlineKeyboardButton("🎯 راجع أخطائي", callback_data="review")])
    rows.append([InlineKeyboardButton("🗓 خطة النهارده", callback_data="plan")])
    rows.append([InlineKeyboardButton("▶️ كمّل من حيث وقفت", callback_data="resume")])
    rows.append(
        [
            InlineKeyboardButton("🏆 إنجازاتي", callback_data="badges"),
            InlineKeyboardButton("🥇 المتصدرين", callback_data="top"),
        ]
    )
    rows.append(
        [
            InlineKeyboardButton("📝 الاختبار الشامل", callback_data="exam"),
            InlineKeyboardButton("🤖 مساعد JavaScript", callback_data="assist"),
        ]
    )
    rows.extend(plus.home_rows(uid))
    return InlineKeyboardMarkup(rows)


def levels_kb(seen: dict, answers: dict, uid: int = 0) -> InlineKeyboardMarkup:
    rows = []
    hidden = plus.hidden_levels(uid) if uid else set()
    pinned = plus.pinned_levels(uid) if uid else []
    levels = [lv for lv in C.index()["levels"] if lv["n"] not in hidden]
    levels.sort(key=lambda lv: (0 if lv["n"] in pinned else 1, lv["n"]))
    for lv in levels:
        n = lv["n"]
        total = len(lv["lessons"])
        done = seen.get(n, 0)
        mark = "✅" if total and done >= total else ("🔸" if done else "▫️")
        label = f"{mark} {n} — {short(lv['title'], 16)} · {done}/{total}"
        rows.append([InlineKeyboardButton(label, callback_data=f"lv:{n}")])
    rows.append([InlineKeyboardButton("🏠 الرئيسية", callback_data="home")])
    return InlineKeyboardMarkup(rows)


def quiz_menu_kb(answers_by_level: dict) -> InlineKeyboardMarkup:
    rows = [[InlineKeyboardButton("🎯 راجع أخطائي", callback_data="review")]]
    for lv in C.index()["levels"]:
        n, qn = lv["n"], lv["quiz_count"]
        a = answers_by_level.get(n, {})
        if a:
            ok = sum(1 for v in a.values() if v)
            label = f"{n} — {short(lv['title'], 18)} · {ok}/{qn}"
        else:
            label = f"{n} — {short(lv['title'], 18)} · {qn} سؤال"
        rows.append([InlineKeyboardButton(label, callback_data=f"quiz:{n}")])
    rows.append([InlineKeyboardButton("🏠 الرئيسية", callback_data="home")])
    return InlineKeyboardMarkup(rows)


def back_kb(target="home") -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([[InlineKeyboardButton("🏠 الرئيسية", callback_data=target)]])


# ---------------------------------------------------------------- lesson cards
def ex_text(b: dict) -> str:
    out = [f"🏋️ <b>تمرين {b.get('n', '')}</b>"]
    prompt = " ".join(p for p in b.get("prompt", []) if p).strip()
    if prompt:
        out.append(esc(prompt))
    return "\n\n".join(out)


def ask_text(b: dict, reveal=False) -> str:
    out = ["💬 <b>سؤال تفاعلي من الدرس</b>", esc(b.get("q", ""))]
    if reveal:
        opts = b.get("options") or []
        if opts:
            out.append("\n".join(f"• {esc(o)}" for o in opts))
        out.append("<i>فكّر في إجابتك، والإجابة بتتوضح في الشرح اللي بعد السؤال.</i>")
    return "\n\n".join(x for x in out if x)


# بلوك كود فاضل فيه كلمة لوحدها (return لوحدها) = بقايا استخراج، مالوش معنى للطالب
KEYWORD_ONLY = re.compile(r"^(?:return|break|continue|else|\}|\{)\s*;?$")


STORY_RE = re.compile(
    r"سمك|أسماك|صيد|ريكي|مبروك|أمي|أبي|هدية|مصروف|امتحان|العلوم|درجات|يا بطل|هيا بنا|"
    r"لنبدأ|تخيل|هل تعلم|هل تحاول|أليس كذلك|ما رأيك|الطالب|كودي"
)
TECH_RE = re.compile(
    r"المتغير|المصفوفة|الدالة|الشرط|الحلقة|النوع|القيمة|الجملة|console|let |for |if |"
    r"function|رقم|نص|صحيح|خطأ|يعني|معناها|بمعنى|تستخدم|نكتب|بنكتب|بترجع|يرجع|الأقواس"
)


def _good_point(t: str) -> bool:
    """جملة تصلح خلاصة: فيها كود أو مصطلح تقني، ومفيش كلام قصة ولا سؤال."""
    if not t or len(t) < 18 or "؟" in t:
        return False
    if STORY_RE.search(t):
        return False
    return bool(re.search(r"[A-Za-z]{3,}", t)) or bool(TECH_RE.search(t))


def _ask_ok(b: dict) -> bool:
    """سؤال الدرس بيتعرض لو فيه نص سؤال حقيقي — علامة الاستفهام مش سبب لإخفائه."""
    q = (b.get("q") or "").strip()
    if len(q) < 6:
        return False
    if not re.search(r"[\u0621-\u064a]", q):
        return False
    blob = q + " " + " ".join(b.get("options") or [])
    return len(blob) >= 12


def _arabic_prose(line: str) -> bool:
    """سطر عربي مش كود (اتصنّف كود بالغلط في الاستخراج)."""
    if not re.search(r"[\u0621-\u064a]", line):
        return False
    return not re.search(r"[;(){}<>=\[\]\"']", line)


def _caption(blocks, bi: int) -> str:
    """آخر سطر شرح قبل مثال الكود — يبقى عنوان قصير للمثال."""
    for j in range(bi - 1, max(-1, bi - 3), -1):
        b = blocks[j]
        if b.get("t") == "say" and b.get("text"):
            t = b["text"]
            t = t.split(":", 1)[1].strip() if ":" in t[:14] else t.strip()
            t = t.strip(' "“”')
            # سطر شرح مكسور من الـPDF (نقط متتالية أو إنجليزي في آخر الجملة) ما ينفعش عنوان
            broken = ("…" in t) or (".." in t) or re.search(r"[A-Za-z0-9]\s*[!،.]\s*$", t) or re.search(r"!\s*[A-Za-z]", t)
            if 18 <= len(t) <= 170 and _good_point(t) and not broken:
                return t
    return ""


def summary_points(lv: int, ls: int, lesson: dict):
    """نقط "الفكرة" في صفحة الدرس.

    الخلاصات المكتوبة بإيد عربي سليم من غير كود، فمنفلترهاش بشرط الإنجليزي؛
    الخلاصات المستخرجة من الـPDF هي اللي محتاجة الفلتر القديم.
    """
    pts = [x for x in (lesson.get("summary") or []) if x]
    if C.has_hand_summary(lv, ls):
        return [x for x in pts if len(x) >= 12 and "؟" not in x][:3]
    return [x for x in pts if _good_point(x)][:3]


def lesson_cards(lv: int, ls: int):
    """صفحات الدرس: الخلاصة الأول، بعدها أمثلة الكود والتمارين — من غير حوار."""
    data = C.level(lv)
    lesson = data["lessons"][ls - 1]
    blocks = lesson["blocks"]
    cards = []

    # 1) الخلاصة: أهداف الدرس + أهم النقط
    head = [f"📌 <b>خلاصة الدرس</b> — {esc(lesson['title'])}"]
    learn = [x for x in (lesson.get("learn") or []) if x]
    if learn:
        head.append("🎯 <b>هتفهم:</b>\n" + "\n".join(f"• {esc(x)}" for x in learn[:4]))
    pts = summary_points(lv, ls, lesson)
    if pts:
        head.append("🧩 <b>الفكرة:</b>\n" + "\n".join(f"• {esc(x)}" for x in pts))
    n_code = sum(1 for b in blocks if b.get("t") == "code")
    n_ex = sum(1 for b in blocks if b.get("t") == "ex")
    tail = []
    if n_code:
        tail.append(f"💻 {n_code} مثال كود")
    if n_ex:
        tail.append(f"🏋️ {n_ex} تمرين")
    if tail:
        head.append("<i>" + " · ".join(tail) + "</i>")
    cards.append({"text": "\n\n".join(head), "kind": "text", "bi": None})

    # 2) أمثلة الكود، كل مثال لوحده مع سطر شرح قصير
    for bi, b in enumerate(blocks):
        t = b.get("t")
        if t == "code":
            lines = [x for x in (b.get("lines") or []) if not _arabic_prose(x)]
            if not lines:
                continue
            if all(KEYWORD_ONLY.match(x.strip()) for x in lines):
                continue
            body = "<pre>" + esc("\n".join(lines)) + "</pre>"
            if any(c["text"].endswith(body) for c in cards):
                continue  # نفس المثال متكرر
            cap = _caption(blocks, bi)
            cards.append({"text": (f"{esc(cap)}\n\n" if cap else "") + body, "kind": "text", "bi": None})
        elif t == "ex":
            cards.append({"text": ex_text(b), "kind": "ex", "bi": bi})
        elif t == "ask":
            if not _ask_ok(b):
                continue
            kind = "ask" if b.get("answer", -1) >= 0 else "ask_static"
            cards.append({"text": ask_text(b, reveal=(kind == "ask_static")), "kind": kind, "bi": bi})

    return cards


def dialogue_text(lv: int, ls: int):
    """الحوار الأصلي — اختياري بس، مش في المسار الأساسي."""
    lesson = C.level(lv)["lessons"][ls - 1]
    out = [f"💬 <b>الحوار الأصلي</b> — {esc(lesson['title'])}"]
    for b in lesson["blocks"]:
        if b.get("t") == "say" and b.get("text"):
            who = b.get("who")
            head = "🐺 كودي:" if who == "كودي" else ("🧑 الطالب:" if who == "الطالب" else "")
            out.append(f"{head} {esc(b['text'])}")
        elif b.get("t") == "code":
            out.append("<pre>" + esc("\n".join(b.get("lines", []))) + "</pre>")
    return "\n".join(out)


def lesson_kb(lv: int, ls: int, page: int, cards) -> InlineKeyboardMarkup:
    rows = []
    card = cards[page]
    if card["kind"] == "ex":
        b = C.level(lv)["lessons"][ls - 1]["blocks"][card["bi"]]
        row = [InlineKeyboardButton("👀 الحل", callback_data=f"sol:{lv}:{ls}:{card['bi']}")]
        if b.get("hint"):
            row.insert(0, InlineKeyboardButton("💡 تلميح", callback_data=f"hint:{lv}:{ls}:{card['bi']}"))
        rows.append(row)
    elif card["kind"] == "ask":
        b = C.level(lv)["lessons"][ls - 1]["blocks"][card["bi"]]
        for oi, o in enumerate(b.get("options") or []):
            rows.append([InlineKeyboardButton(short(o, 58), callback_data=f"ask:{lv}:{ls}:{card['bi']}:{oi}")])
    nav = []
    if page > 0:
        nav.append(InlineKeyboardButton("⬅️ السابق", callback_data=f"ls:{lv}:{ls}:{page - 1}"))
    nav.append(InlineKeyboardButton(f"{page + 1}/{len(cards)}", callback_data=f"ls:{lv}:{ls}:{page}"))
    if page < len(cards) - 1:
        nav.append(InlineKeyboardButton("التالي ➡️", callback_data=f"ls:{lv}:{ls}:{page + 1}"))
    rows.append(nav)
    if page == len(cards) - 1:
        total_lessons = len(C.level(lv)["lessons"])
        if ls < total_lessons:
            rows.append(
                [InlineKeyboardButton(f"الدرس التالي ➡️ ({ls + 1})", callback_data=f"ls:{lv}:{ls + 1}:0")]
            )
        elif lv < C.levels_count():
            rows.append(
                [InlineKeyboardButton("المستوى اللي بعده ➡️", callback_data=f"lv:{lv + 1}")]
            )
    if lesson_exercises(lv, ls):
        rows.append([InlineKeyboardButton("🎯 تدرّب على الدرس", callback_data=f"lx:{lv}:{ls}:0")])
    if len(cards) > 1:
        rows.append(
            [InlineKeyboardButton(f"📄 الدرس كامل ({len(cards)} صفحات مرة واحدة)", callback_data=f"lfull:{lv}:{ls}")]
        )
    rows.append([InlineKeyboardButton("💬 الحوار الأصلي (اختياري)", callback_data=f"dlg:{lv}:{ls}")])
    rows.append(
        [
            InlineKeyboardButton("🧠 اختبار المستوى", callback_data=f"quiz:{lv}"),
            InlineKeyboardButton("⚡ سريع (3)", callback_data=f"qs:{lv}"),
        ]
    )
    rows.append([InlineKeyboardButton("📚 المستوى", callback_data=f"lv:{lv}")])
    return InlineKeyboardMarkup(rows)


def lesson_header(lv: int, ls: int, page: int, total: int) -> str:
    data = C.level(lv)
    lesson = data["lessons"][ls - 1]
    return (
        f"📖 <b>المستوى {lv} · درس {lesson['n']}</b> — {esc(lesson['title'])}\n"
        f"<i>صفحة {page + 1} من {total}</i>"
    )


def lesson_full_texts(lv: int, ls: int, limit: int = 3800):
    """الدرس كله في رسايل قليلة — للطالب اللي عايز يقرأ من غير تنقّل صفحة صفحة."""
    cards = lesson_cards(lv, ls)
    head = f"📖 <b>المستوى {lv} · درس {ls}</b> — {esc(C.level(lv)['lessons'][ls - 1]['title'])}"
    chunks, cur = [], head
    for card in cards:
        piece = "\n\n" + card["text"]
        if len(cur) + len(piece) > limit:
            chunks.append(cur)
            cur = piece.strip()
        else:
            cur += piece
    if cur.strip():
        chunks.append(cur)
    return chunks


def render_lesson(lv: int, ls: int, page: int):
    cards = lesson_cards(lv, ls)
    page = max(0, min(page, len(cards) - 1))
    head = lesson_header(lv, ls, page, len(cards))
    text = head + "\n\n" + cards[page]["text"]
    return text, lesson_kb(lv, ls, page, cards), cards, page


# ---------------------------------------------------------------- quiz
# ---------------------------------------------------------------- تدريب الدرس (اختبار لكل درس)
def lesson_exercises(lv: int, ls: int):
    """(فهرس البلوك، البلوك) لكل تمارين الدرس."""
    blocks = C.level(lv)["lessons"][ls - 1]["blocks"]
    return [(i, b) for i, b in enumerate(blocks) if b["t"] == "ex"]


def practice_text(lv: int, ls: int, i: int, marks: dict, show_hint=False, show_sol=False):
    ex = lesson_exercises(lv, ls)
    if not ex:
        return None
    i = max(0, min(i, len(ex) - 1))
    bi, b = ex[i]
    lesson = C.level(lv)["lessons"][ls - 1]
    out = [
        f"🎯 <b>تدريب الدرس</b> — المستوى {lv} · درس {lesson['n']}: {esc(lesson['title'])}",
        f"<i>تمرين {i + 1} من {len(ex)}</i>",
        "",
        ex_text(b),
    ]
    if show_hint and b.get("hint"):
        out.append(f"💡 <i>{esc(b['hint'])}</i>")
    if show_sol:
        sol = "\n".join(b.get("solution") or [])
        out.append(f"👀 <b>الحل</b>\n<pre>{esc(sol)}</pre>")
    m = marks.get(bi)
    if m == "done":
        out.append("✅ علّمت إنك حليته")
    elif m == "review":
        out.append("🔁 في قائمة المراجعة")
    return "\n\n".join(x for x in out if x)


def practice_kb(lv: int, ls: int, i: int, marks: dict) -> InlineKeyboardMarkup:
    ex = lesson_exercises(lv, ls)
    i = max(0, min(i, len(ex) - 1))
    bi, b = ex[i]
    rows = []
    row = []
    if b.get("hint"):
        row.append(InlineKeyboardButton("💡 تلميح", callback_data=f"lxh:{lv}:{ls}:{i}"))
    row.append(InlineKeyboardButton("👀 الحل", callback_data=f"lxs:{lv}:{ls}:{i}"))
    rows.append(row)
    if b.get("solution"):
        rows.append(
            [InlineKeyboardButton("✍️ ابعت كودك وأنا أصححه", callback_data=f"lxc:{lv}:{ls}:{i}")]
        )
    rows.append(
        [
            InlineKeyboardButton("✅ حليتها صح", callback_data=f"lxm:1:{lv}:{ls}:{i}"),
            InlineKeyboardButton("🔁 محتاج مراجعة", callback_data=f"lxm:0:{lv}:{ls}:{i}"),
        ]
    )
    nav = []
    if i > 0:
        nav.append(InlineKeyboardButton("⬅️", callback_data=f"lx:{lv}:{ls}:{i - 1}"))
    nav.append(InlineKeyboardButton(f"{i + 1}/{len(ex)}", callback_data=f"lx:{lv}:{ls}:{i}"))
    if i < len(ex) - 1:
        nav.append(InlineKeyboardButton("➡️", callback_data=f"lx:{lv}:{ls}:{i + 1}"))
    rows.append(nav)
    rows.append([InlineKeyboardButton("📖 رجوع للدرس", callback_data=f"ls:{lv}:{ls}:0")])
    return InlineKeyboardMarkup(rows)


def practice_summary(user_id: int, lv: int, ls: int) -> str:
    ex = lesson_exercises(lv, ls)
    marks = db.exercise_marks(user_id, lv, ls)
    done = sum(1 for bi, _ in ex if marks.get(bi) == "done")
    rev = sum(1 for bi, _ in ex if marks.get(bi) == "review")
    lesson = C.level(lv)["lessons"][ls - 1]
    out = [
        f"🎯 <b>خلصت تدريب الدرس</b> — المستوى {lv} · درس {lesson['n']}",
        f"✅ حليتها: {done} من {len(ex)}",
    ]
    if rev:
        out.append(f"🔁 محتاجة مراجعة: {rev}")
    if done == len(ex) and ex:
        out.append("\n🏆 تمام! الدرس ده اتقفل بالكامل.")
    elif rev:
        out.append("\nارجع للتمارين اللي علّمتها للمراجعة في أي وقت من الدرس نفسه.")
    return "\n".join(out)


def quiz_question_text(lv: int, i: int):
    data = C.level(lv)
    qs = data["quiz"]
    q = qs[i]
    out = [f"🧠 <b>سؤال {i + 1} من {len(qs)}</b> — المستوى {lv}", esc(q["q"])]
    if q["t"] == "code" and q.get("given"):
        out.append("<pre>" + esc("\n".join(q["given"])) + "</pre>")
    if q["t"] == "mcq":
        out.append("<i>اختار الإجابة:</i>")
    else:
        out.append("<i>اكتب البرنامج في المحرر أو في ورقة، وبعدين شوف الحل وقارن.</i>")
    return "\n\n".join(out)


def quiz_kb(lv: int, i: int) -> InlineKeyboardMarkup:
    q = C.level(lv)["quiz"][i]
    rows = []
    if q["t"] == "mcq":
        for oi, o in enumerate(q["options"]):
            rows.append([InlineKeyboardButton(short(o, 60), callback_data=f"qa:{lv}:{i}:{oi}")])
    else:
        rows.append([InlineKeyboardButton("👀 شوف الحل", callback_data=f"qc:{lv}:{i}")])
    rows.append([InlineKeyboardButton("⏭ تخطي", callback_data=f"q:{lv}:{i + 1}"),
                 InlineKeyboardButton("🏠 خروج", callback_data="home")])
    rows.append([InlineKeyboardButton("⚠️ فيه مشكلة في السؤال؟", callback_data=f"qr:{lv}:{i}")])
    return InlineKeyboardMarkup(rows)


def quiz_passed(user_id: int, lv: int) -> bool:
    total = len(C.level(lv)["quiz"])
    _n, ok = db.quiz_summary(user_id, lv)
    return ok >= max(1, int(round(total * 0.7))) if total else False


def quiz_result_text(user_id: int, lv: int) -> str:
    data = C.level(lv)
    total = len(data["quiz"])
    n, ok = db.quiz_summary(user_id, lv)
    pct = int(round(100 * ok / total)) if total else 0
    passed = ok >= max(1, int(round(total * 0.7)))
    head = "🎉 <b>عدّيت الاختبار!</b>" if passed else "📈 <b>محتاج مراجعة</b>"
    tail = (
        "جرّب المستوى اللي بعده، ولو حبيت راجع الشرح الأول."
        if passed
        else "ارجع للدروس السريعة اللي فاتتك، وبعدين جرّب تاني."
    )
    return (
        f"{head}\n\nالمستوى {lv} — {esc(data['title'])}\n"
        f"جاوبت صح: <b>{ok}</b> من {total} ({pct}%)\n"
        f"الحد المطلوب: {max(1, int(round(total * 0.7)))} من {total}\n\n{tail}"
    )



# ---------------------------------------------------------------- التسجيل
def reg_intro_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([[InlineKeyboardButton("📝 سجّل بياناتك", callback_data="reg:start")]])


def reg_prompt_text() -> str:
    return (
        "📝 <b>التسجيل</b>\n\n"
        "قبل ما نبدأ، محتاج أعرف مين بيتعلم معايا.\n"
        "التسجيل بياخد 30 ثانية: الاسم، الصف، والمدرسة (اختياري).\n\n"
        "بياناتك بتتحفظ على سيرفر البوت، وبتُستخدم لعرض تقدمك وإحصاءاتك فقط."
    )


async def reg_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    u = update.effective_user
    if u:
        db.touch_student(u.id, u.username or "", u.full_name or u.first_name or "")
    context.user_data.pop("reg_name", None)
    if update.callback_query:
        await update.callback_query.answer()
        await update.callback_query.edit_message_text(
            reg_prompt_text() + "\n\n✏️ اكتب <b>اسمك</b> (الاسم اللي تحب تظهر بيه):"
        )
    else:
        await update.message.reply_text(
            reg_prompt_text() + "\n\n✏️ اكتب <b>اسمك</b> (الاسم اللي تحب تظهر بيه):"
        )
    return ASK_NAME


async def reg_name(update: Update, context: ContextTypes.DEFAULT_TYPE):
    name = (update.message.text or "").strip()
    if len(name) < 2 or len(name) > 60:
        await update.message.reply_text("الاسم لازم يكون من حرفين لـ60 حرف. اكتبه تاني:")
        return ASK_NAME
    context.user_data["reg_name"] = name
    rows = [[InlineKeyboardButton(label, callback_data=f"grade:{code}")] for label, code in GRADES]
    await update.message.reply_text(
        f"أهلًا <b>{esc(name)}</b> 👋\n\nاختار <b>صفك الدراسي</b>:",
        reply_markup=InlineKeyboardMarkup(rows),
    )
    return ASK_GRADE


async def reg_grade(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    code = q.data.split(":", 1)[1]
    label = dict((c, l) for l, c in GRADES).get(code, "غير ذلك")
    context.user_data["reg_grade"] = label
    await q.edit_message_text(
        f"تمام، <b>{esc(label)}</b>.\n\n"
        "اكتب <b>اسم المدرسة</b> (اختياري — اكتب «تخطي» لو مش عايز):"
    )
    return ASK_SCHOOL


async def reg_school(update: Update, context: ContextTypes.DEFAULT_TYPE):
    school = (update.message.text or "").strip()
    if school in ("تخطي", "تخطّي", "skip", "-"):
        school = ""
    school = school[:60]
    context.user_data["reg_school"] = school
    await update.message.reply_text(
        "🔐 آخر خطوة: اختار <b>رقم سري (PIN)</b> من 4 لـ8 أرقام.\n"
        "هو اللي هتستخدمه لو دخلت من جهاز تاني أو حساب تيليجرام جديد.\n"
        "ماتقولهوش لحد."
    )
    return ASK_PIN


async def reg_pin(update: Update, context: ContextTypes.DEFAULT_TYPE):
    pin = (update.message.text or "").strip()
    if not pin.isdigit() or not (4 <= len(pin) <= 8):
        await update.message.reply_text("الـPIN لازم يكون أرقام فقط، من 4 لـ8 أرقام. جرّب تاني:")
        return ASK_PIN
    uid = update.effective_user.id
    name = context.user_data.get("reg_name") or update.effective_user.first_name or "طالب"
    grade = context.user_data.get("reg_grade") or "غير ذلك"
    school = context.user_data.get("reg_school", "")
    db.register_user(uid, name, grade, school)
    db.set_pin(uid, pin)
    try:
        await update.message.delete()
    except TelegramError:
        pass
    reg = db.get_registration(uid)
    code = reg["code"] if reg else "—"
    for k in ("reg_name", "reg_grade", "reg_school"):
        context.user_data.pop(k, None)
    await update.message.reply_text(
        "✅ <b>تم إنشاء حسابك</b>\n\n"
        f"الاسم: {esc(name)}\nالصف: {esc(grade)}\nالمدرسة: {esc(school) or '—'}\n\n"
        f"🎫 <b>كود الطالب:</b> <code>{esc(code)}</code>\n"
        "احفظ الكود ده. مع الـPIN بتاعك تقدر تدخل من أي جهاز أو حساب تيليجرام تاني بـ /login.\n\n"
        "بياناتك وتقدمك محفوظين على حسابك.",
        reply_markup=home_kb(),
    )
    return ConversationHandler.END


async def login_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    u = update.effective_user
    db.touch_student(u.id, u.username or "", u.full_name or u.first_name or "")
    if db.get_registration(u.id):
        await update.message.reply_text(
            "انت مسجل بالفعل على الحساب ده.\n"
            "لو عايز تعدّل بياناتك: /register — ولو عايز تعرضها: /profile"
        )
        return ConversationHandler.END
    await update.message.reply_text(
        "🔑 <b>دخول</b>\n\nاكتب <b>كود الطالب</b> (6 حروف/أرقام):"
    )
    return LOGIN_CODE


async def login_code(update: Update, context: ContextTypes.DEFAULT_TYPE):
    code = (update.message.text or "").strip()
    row = db.find_by_code(code)
    if not row:
        await update.message.reply_text("الكود مش موجود. راجع الكود واكتبه تاني، أو /cancel:")
        return LOGIN_CODE
    context.user_data["login_code"] = code
    await update.message.reply_text("تمام ✅ اكتب الـ<b>PIN</b>:")
    return LOGIN_PIN


async def login_pin(update: Update, context: ContextTypes.DEFAULT_TYPE):
    pin = (update.message.text or "").strip()
    try:
        await update.message.delete()
    except TelegramError:
        pass
    code = context.user_data.get("login_code", "")
    row = db.check_login(code, pin)
    if not row:
        await update.message.reply_text("الـPIN غلط. جرّب تاني أو /cancel:")
        return LOGIN_PIN
    uid = update.effective_user.id
    old = row["user_id"]
    db.touch_student(uid, update.effective_user.username or "", update.effective_user.first_name or "")
    if old != uid:
        db.move_account(old, uid)
    context.user_data.pop("login_code", None)
    await update.message.reply_text(
        f"✅ <b>أهلًا بيك تاني يا {esc(row['name'])}</b>\n"
        "تقدمك ونقاطك رجعوا زي ما هما. كمّل من حيث وقفت 👇",
        reply_markup=home_kb(),
    )
    return ConversationHandler.END


async def reg_cancel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("تم إلغاء التسجيل. تقدر تبدأ تاني بـ /register", reply_markup=home_kb())
    return ConversationHandler.END


def registration_conv() -> ConversationHandler:
    return ConversationHandler(
        entry_points=[
            CommandHandler("register", reg_start),
            CallbackQueryHandler(reg_start, pattern=r"^reg:start$"),
        ],
        states={
            ASK_NAME: [MessageHandler(filters.TEXT & ~filters.COMMAND, reg_name)],
            ASK_GRADE: [CallbackQueryHandler(reg_grade, pattern=r"^grade:")],
            ASK_SCHOOL: [MessageHandler(filters.TEXT & ~filters.COMMAND, reg_school)],
            ASK_PIN: [MessageHandler(filters.TEXT & ~filters.COMMAND, reg_pin)],
        },
        fallbacks=[CommandHandler("cancel", reg_cancel)],
        per_user=True,
        allow_reentry=True,
    )


def is_registered(uid: int) -> bool:
    return db.get_registration(uid) is not None


async def cmd_profile(update: Update, context: ContextTypes.DEFAULT_TYPE):
    u = update.effective_user
    db.touch_student(u.id, u.username or "", u.full_name or u.first_name or "")
    reg = db.get_registration(u.id)
    if not reg:
        await update.message.reply_text(reg_prompt_text(), reply_markup=reg_intro_kb())
        return
    st = db.get_student(u.id)
    await update.message.reply_text(
        "👤 <b>بياناتك</b>\n\n"
        f"الاسم: {esc(reg['name'])}\nالصف: {esc(reg['grade'])}\n"
        f"المدرسة: {esc(reg['school']) or '—'}\n"
        f"مسجل من: {esc(reg['created'][:10])}\n\n"
        f"النقاط: {st['score'] if st else 0} · الإجابات: {st['answered'] if st else 0}\n\n"
        "لتعديل البيانات: /register",
        reply_markup=home_kb(),
    )


async def cmd_admin(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """لوحة المشرف: أرقام الكورس والطلاب وأصعب الأسئلة."""
    uid = update.effective_user.id
    if not ADMIN_IDS or uid not in ADMIN_IDS:
        await update.message.reply_text("الأمر ده للمشرف فقط.")
        return
    s = db.site_stats()
    acc = int(round(100 * s["correct"] / s["answers"])) if s["answers"] else 0
    out = [
        "🛠 <b>لوحة المشرف</b>",
        f"👥 طلاب: <b>{s['students']}</b> · مسجلين: <b>{s['registered']}</b> · نشطين النهارده: <b>{s['active_today']}</b>",
        f"📖 دروس اتفتحت: <b>{s['lessons_done']}</b>",
        f"🧠 إجابات: <b>{s['answers']}</b> · دقة: <b>{acc}%</b>",
        f"📝 محاولات: <b>{s['attempts']}</b> · اختبارات شاملة: <b>{s['exams']}</b>",
        f"💻 مشاريع في المحرر: <b>{s['projects']}</b> · XP الكل: <b>{s['xp_total']}</b>",
    ]
    if s["grades"]:
        out.append("\n🎓 <b>الصفوف:</b>")
        out.extend(f"• {esc(g)}: {n}" for g, n in s["grades"][:8])
    if s["hardest"]:
        out.append("\n🔥 <b>أصعب 5 أسئلة:</b>")
        for lv, qidx, tries, ok in s["hardest"]:
            try:
                qtext = short(C.level(lv)["quiz"][qidx]["q"], 44)
            except Exception:
                qtext = f"سؤال {qidx + 1}"
            pct = int(round(100 * ok / tries)) if tries else 0
            out.append(f"• مستوى {lv} — {qtext} · {pct}% صح ({ok}/{tries})")
    out.append("\nللتصدير: /export · اللوحة المتقدمة: /owner")
    await update.message.reply_text("\n".join(out), reply_markup=home_kb())


async def cmd_export(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """للمشرف فقط: تصدير المسجلين CSV."""
    uid = update.effective_user.id
    if not ADMIN_IDS or uid not in ADMIN_IDS:
        await update.message.reply_text("الأمر ده للمشرف فقط.")
        return
    rows = db.list_registrations()
    if not rows:
        await update.message.reply_text("مفيش مسجلين لسه.")
        return
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(["user_id", "name", "grade", "school", "phone", "registered", "score", "answers", "lessons", "last_level"])
    for r in rows:
        w.writerow([r["user_id"], r["name"], r["grade"], r["school"], r["phone"], r["created"],
                    r["score"], r["answered"], r["lessons"], r["last_level"]])
    data = buf.getvalue().encode("utf-8-sig")
    await update.message.reply_document(
        document=io.BytesIO(data),
        filename=f"qureo_registrations_{len(rows)}.csv",
        caption=f"📄 {len(rows)} طالب مسجل",
    )



# ---------------------------------------------------------------- التقدم والإنجازات
BADGES = [
    ("🌱", "أول درس", lambda st: st["lessons"] >= 1),
    ("📚", "10 دروس", lambda st: st["lessons"] >= 10),
    ("🎓", "نص الكورس", lambda st: st["lessons"] >= 27),
    ("🏅", "الكورس كامل", lambda st: st["lessons"] >= 54),
    ("🧠", "أول اختبار ناجح", lambda st: st["passed"] >= 1),
    ("🔥", "5 اختبارات ناجحة", lambda st: st["passed"] >= 5),
    ("👑", "كل الاختبارات", lambda st: st["passed"] >= 17),
    ("⚡", "100 XP", lambda st: st["xp"] >= 100),
    ("💎", "500 XP", lambda st: st["xp"] >= 500),
    ("📅", "3 أيام متواصلة", lambda st: st["streak"] >= 3),
    ("🗓", "7 أيام متواصلة", lambda st: st["streak"] >= 7),
    ("🎯", "الاختبار الشامل", lambda st: st["exam"] >= 60),
]


def user_stats(user_id: int) -> dict:
    st = db.get_student(user_id)
    seen = db.lessons_seen_all(user_id)
    levels = C.index()["levels"]
    total_lessons = sum(len(lv["lessons"]) for lv in levels)
    lessons = sum(seen.values())
    passed = 0
    answered = 0
    for lv in levels:
        n, ok = db.quiz_summary(user_id, lv["n"])
        if lv["quiz_count"] and ok >= max(1, round(lv["quiz_count"] * 0.7)):
            passed += 1
        answered += n
    ex = db.best_exam(user_id)
    return {
        "lessons": lessons,
        "total_lessons": total_lessons,
        "seen": seen,
        "passed": passed,
        "answered": answered,
        "xp": (st["xp"] if st and st["xp"] is not None else 0) or 0,
        "score": st["score"] if st else 0,
        "streak": (st["streak"] if st and st["streak"] is not None else 0) or 0,
        "best_streak": (st["best_streak"] if st and st["best_streak"] is not None else 0) or 0,
        "exam": round(ex["p"]) if ex and ex["p"] else 0,
        "exam_tries": ex["n"] if ex else 0,
    }


def completion(st: dict) -> int:
    lesson_part = st["lessons"] / max(1, st["total_lessons"])
    quiz_part = st["passed"] / max(1, C.levels_count())
    return int(round(100 * (0.7 * lesson_part + 0.3 * quiz_part)))


def earned_badges(st: dict):
    return [(e, t) for e, t, fn in BADGES if fn(st)]


def bar(pct: int, width: int = 10) -> str:
    filled = int(round(width * pct / 100))
    return "█" * filled + "░" * (width - filled)


def achievements_text(user_id: int) -> str:
    st = user_stats(user_id)
    pct = completion(st)
    badges = earned_badges(st)
    locked = [b for b in BADGES if (b[0], b[1]) not in badges]
    lines = [
        "🏆 <b>إنجازاتك</b>",
        f"نسبة إنجاز الكورس: <b>{pct}%</b>",
        f"<code>{bar(pct)}</code>",
        "",
        f"⚡ XP: <b>{st['xp']}</b> · 🔥 سلسلة: <b>{st['streak']}</b> يوم (أفضل: {st['best_streak']})",
        f"📖 دروس: {st['lessons']}/{st['total_lessons']} · 🧠 اختبارات ناجحة: {st['passed']}/{C.levels_count()}",
    ]
    if st["exam_tries"]:
        lines.append(f"📝 الاختبار الشامل: أفضل نتيجة {st['exam']}% ({st['exam_tries']} محاولة)")
    lines.append("")
    lines.append("🎖 <b>الشارات:</b>")
    if badges:
        lines.append(" · ".join(f"{e} {t}" for e, t in badges))
    else:
        lines.append("لسه مفيش شارات — ابدأ بأول درس 😉")
    if locked:
        lines.append("")
        lines.append("<i>الجاي: " + " · ".join(t for _, t, _fn in locked[:6]) + "</i>")
    return "\n".join(lines)


def leaderboard_text(user_id: int) -> str:
    rows = db.leaderboard(10)
    if not rows:
        return "🏅 <b>لوحة المتصدرين</b>\n\nلسه مفيش حد مسجل."
    out = ["🏅 <b>لوحة المتصدرين</b>", ""]
    me = db.get_registration(user_id)
    for i, r in enumerate(rows, 1):
        mark = " ←" if me and r["name"] == me["name"] else ""
        medal = {1: "🥇", 2: "🥈", 3: "🥉"}.get(i, f"{i}.")
        out.append(f"{medal} {esc(r['name'])} — {r['xp'] or 0} XP{mark}")
    out.append("")
    out.append("<i>الترتيب بالنقاط (XP) — بتزيد بالدروس والإجابات الصح.</i>")
    return "\n".join(out)


# ---------------------------------------------------------------- اختبار سريع / شامل
def _mcq_pool(level=None, upto=None):
    pool = []
    for n in range(1, C.levels_count() + 1):
        if level and n != level:
            continue
        if upto and n > upto:
            continue
        for i, q in enumerate(C.level(n)["quiz"]):
            if q["t"] == "mcq":
                pool.append([n, i])
    return pool


def start_run(user_id: int, kind: str, level=0):
    import json as _json
    import random as _random

    if kind == "quick":
        pool = _mcq_pool(level)
        answers = db.answer_map(user_id, level)
        fresh = [p for p in pool if p[1] not in answers]
        pick = _random.sample(fresh, min(3, len(fresh))) if fresh else _random.sample(pool, min(3, len(pool)))
    elif kind == "review":
        wrong = db.wrong_answers(user_id, 40)
        pick = []
        for lv_, i_ in wrong:
            try:
                C.level(lv_)["quiz"][i_]
            except (IndexError, KeyError):
                continue
            pick.append([lv_, i_])
            if len(pick) >= 10:
                break
    else:
        # الاختبار الشامل بيتسحب من المستويات اللي وصلها بس، مش من مستوى 17
        # وهو لسه في 9 (كان بيحطله أسئلة من مستويات مفتوحهاش).
        # ملاحظة: لو الأسئلة قليلة (طالب لسه في مستوى 1) الاختبار بيقصر بدل ما
        # يرجع يسأله من مستويات عالية — ده كان بيلغي الإصلاح للطلبة الجدد.
        student = db.get_student(user_id) or {}
        upto = int(student.get("last_level") or 1)
        pool = _mcq_pool(upto=upto)
        if not pool:
            upto = C.levels_count()
            pool = _mcq_pool()
        pick = _random.sample(pool, min(20, len(pool)))
    run = {"kind": kind, "lv": level, "items": pick, "pos": 0, "ok": 0}
    if kind == "exam":
        run["upto"] = upto
    db.save_run(user_id, _json.dumps(run, ensure_ascii=False))
    return run


def load_run(user_id: int):
    import json as _json

    raw = db.load_run(user_id)
    if not raw:
        return None
    try:
        return _json.loads(raw)
    except Exception:
        return None


def run_text(run) -> str:
    lv, i = run["items"][run["pos"]]
    q = C.level(lv)["quiz"][i]
    title = {
        "quick": "⚡ <b>اختبار سريع</b>",
        "review": "🎯 <b>مراجعة أخطائي</b>",
    }.get(run["kind"], "📝 <b>الاختبار الشامل</b>")
    if run["kind"] == "exam" and run.get("upto", 0) > 1 and run["upto"] < C.levels_count():
        title += f" <i>(من المستوى 1 لـ {run['upto']})</i>"
    head = f"{title} — سؤال {run['pos'] + 1}/{len(run['items'])}"
    sub = f"<i>من المستوى {lv}</i>" if run["kind"] != "exam" else f"<i>المستوى {lv} · سؤال {i + 1}</i>"
    return f"{head}\n{sub}\n\n{esc(q['q'])}"


def run_kb(run) -> InlineKeyboardMarkup:
    lv, i = run["items"][run["pos"]]
    q = C.level(lv)["quiz"][i]
    if q.get("t") != "mcq" or not q.get("options"):
        # سؤال كود: نعرض الحل والطالب يقيّم نفسه
        rows = [
            [InlineKeyboardButton("👀 شوف الحل", callback_data="qzs")],
            [InlineKeyboardButton("🏠 خروج", callback_data="home")],
        ]
        return InlineKeyboardMarkup(rows)
    rows = [[InlineKeyboardButton(short(o, 58), callback_data=f"qz:{oi}")] for oi, o in enumerate(q["options"])]
    rows.append([InlineKeyboardButton("🏠 خروج", callback_data="home")])
    return InlineKeyboardMarkup(rows)


def wrong_list_text(run, limit: int = 5) -> str:
    """لستة الأسئلة اللي غلط فيها في الاختبار + الدرس اللي يراجعه."""
    wrong = run.get("wrong") or []
    if not wrong:
        return ""
    out = [f"\n\n❌ <b>غلطت في {len(wrong)} سؤال:</b>"]
    for lv, i in wrong[:limit]:
        try:
            qtext = short(C.level(lv)["quiz"][i]["q"], 46)
        except (IndexError, KeyError):
            qtext = f"سؤال {i + 1}"
        out.append(f"• مستوى {lv}: {qtext}")
    if len(wrong) > limit:
        out.append(f"<i>و{len(wrong) - limit} غيرهم.</i>")
    out.append("\nمن «🎯 راجع أخطائي» هتلاقيهم كلهم مع الشرح.")
    return "\n".join(out)


def wrong_list_kb(run) -> InlineKeyboardMarkup:
    rows = [[InlineKeyboardButton("🎯 راجع أخطائي", callback_data="review")]]
    wrong = run.get("wrong") or []
    if wrong:
        lv, i = wrong[0]
        r = related_row(lv, i)
        if r:
            rows.insert(0, r)
    rows.append([InlineKeyboardButton("🏠 الرئيسية", callback_data="home")])
    return InlineKeyboardMarkup(rows)


def run_result(user_id: int, run) -> str:
    ok, total = run["ok"], len(run["items"])
    pct = int(round(100 * ok / total)) if total else 0
    if run["kind"] == "exam":
        db.save_exam(user_id, "exam", ok, total)
        bonus = 50 if pct >= 70 else 10
        db.add_xp(user_id, bonus)
        head = "🎉 <b>عدّيت الاختبار الشامل!</b>" if pct >= 70 else "📈 <b>محتاج مراجعة</b>"
        return (
            f"{head}\n\nنتيجتك: <b>{ok}/{total}</b> ({pct}%)\n"
            f"XP +{bonus}\n\n"
            + ("تمام جدًا، جرب تحسن نتيجتك تاني." if pct >= 70 else "راجع المستويات اللي غلطت فيها وجرّب تاني.")
            + wrong_list_text(run)
        )
    db.add_xp(user_id, ok * 5)
    if run["kind"] == "review":
        left = len(db.wrong_answers(user_id, 50))
        tail = (
            "\n\n🎉 خلصت كل أخطائك، مفيش أسئلة محتاجة مراجعة."
            if left == 0
            else f"\n\nباقي <b>{left}</b> سؤال غلط في مراجعتك، اضغط «🎯 راجع أخطائي» تاني."
        )
        return f"🎯 مراجعة أخطائك: <b>{ok}/{total}</b> · XP +{ok * 5}{tail}"
    return f"⚡ خلصت الاختبار السريع: <b>{ok}/{total}</b> · XP +{ok * 5}" + wrong_list_text(run)



# ---------------------------------------------------------------- مساعد JavaScript (وحدة assistant.py)
def assist_answer(query: str):
    """يرجّع (نص الرد، كيبورد مقترح) من مزوّد المساعد الحالي."""
    import assistant

    ans = assistant.answer(query)
    if not ans.links:
        return ans.text, InlineKeyboardMarkup(
            [
                [InlineKeyboardButton("📚 المستويات", callback_data="levels")],
                [InlineKeyboardButton("🏠 الرئيسية", callback_data="home")],
            ]
        )
    rows = [
        [InlineKeyboardButton(f"افتح: {short(t, 28)}", callback_data=f"ls:{lv}:{ls}:0")]
        for lv, ls, t in ans.links
    ]
    rows.append([InlineKeyboardButton("🏠 الرئيسية", callback_data="home")])
    return ans.text, InlineKeyboardMarkup(rows)


async def cmd_ask(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = " ".join(context.args or []).strip()
    if not query:
        context.user_data["await_ask"] = True
        await update.message.reply_text(
            "🤖 اكتب سؤالك أو الكلمة اللي محتاجها (مثال: <code>for</code>، <code>typeof</code>):"
        )
        return
    text, kb = assist_answer(query)
    await update.message.reply_text(text, reply_markup=kb or back_kb())


QUESTION_STARTS = (
    "ازاي", "إزاي", "ايه", "إيه", "ليه", "ليش", "امتى", "إمتى", "يعني", "مش فاهم",
    "فسر", "اشرح", "وضح", "عرفني", "difference", "what", "how", "why", "explain",
)


CODE_HINT_RE = re.compile(
    r"console\.log|\b(let|const|var|function|return|typeof|for|while)\b\s*[\w\(]|[;{}]\s*$"
)


def looks_like_code(t: str) -> bool:
    """هل النص اللي الطالب بعته شكله كود JavaScript؟"""
    t = (t or "").strip()
    if len(t) < 6:
        return False
    hits = len(CODE_HINT_RE.findall(t))
    return hits >= 1 and (";" in t or "(" in t or "{" in t or "console" in t)


def is_question(text: str) -> bool:
    """سؤال حر من الطالب؟ (بنسأل المساعد المحلي بدل ما نسكت)."""
    t = (text or "").strip()
    if not t:
        return False
    if "?" in t or "؟" in t:
        return True
    low = t.lower()
    return any(low.startswith(w) for w in QUESTION_STARTS)


async def on_text(update: Update, context: ContextTypes.DEFAULT_TYPE):
    u = update.effective_user
    if u and is_registered(u.id) and (update.message.text or "").strip():
        try:
            res = plus.submit_code(u.id, update.message.text)
        except Exception:  # noqa: BLE001
            res = None
        if res:
            await update.message.reply_text(res[0], reply_markup=res[1])
            return
    if u and not is_registered(u.id):
        # مستخدم مش مسجل بيبعت نص من غير ما يكون في نص التسجيل (مثلًا البوت اتقفل وفتح):
        # بدل السكوت، نرجّعه لبداية التسجيل.
        await update.message.reply_text(reg_prompt_text(), reply_markup=reg_intro_kb())
        return
    chk = context.user_data.get("check")
    if chk:
        context.user_data.pop("check", None)
        lv, ls, i = chk.get("lv"), chk.get("ls"), chk.get("i")
        ex = lesson_exercises(lv, ls) if isinstance(lv, int) and isinstance(ls, int) else []
        if isinstance(i, int) and 0 <= i < len(ex):
            bi, b = ex[i]
            sol = b.get("solution") or []
            code = update.message.text or ""
            if not sol:
                # مفيش حل مرجعي: مفيش تنفيذ لأي كود، بس رسالة واضحة.
                rows = [
                    [InlineKeyboardButton("✅ علّم إنك حلّيته", callback_data=f"lxm:1:{lv}:{ls}:{i}")],
                    [
                        InlineKeyboardButton("👀 الحل", callback_data=f"lxs:{lv}:{ls}:{i}"),
                        InlineKeyboardButton("🏋️ التمرين", callback_data=f"lx:{lv}:{ls}:{i}"),
                    ],
                ]
                await update.message.reply_text(
                    "📝 استلمت كودك.\n\nالتمرين ده مفيهوش حل مرجعي أقارن بيه، والبوت مبيشغّلش أي كود، "
                    "فمقدرش أصححه. قارنه بنفسك مع الشرح، وعلّم إنك حلّيته لو خلصت.",
                    reply_markup=InlineKeyboardMarkup(rows),
                )
                return
            res = codecheck.compare(code, sol)
            marks = db.exercise_marks(u.id, lv, ls)
            if res["ok"]:
                db.mark_exercise(u.id, lv, ls, bi, "done")
                head = "✅ <b>تمام — الكود مظبوط</b>"
                tail = "علّمت التمرين ده إنك حلّيته."
            elif res["score"] >= 70:
                head = f"🟡 <b>قريب جدًا ({res['score']}%)</b>"
                tail = "فيه فرق بسيط عن الحل المرجعي:"
            else:
                head = f"🔴 <b>لسه فيه اختلاف ({res['score']}%)</b>"
                tail = "قارن السطر ده بالحل:"
            parts = [head]
            if res["want"] or res["got"]:
                parts.append(tail)
                parts.append(f"<b>المتوقع:</b> <code>{esc(res['want'])}</code>")
                parts.append(f"<b>اللي عندك:</b> <code>{esc(res['got'])}</code>")
            for n in res["notes"][:3]:
                parts.append(f"• {n}")
            rows = [
                [
                    InlineKeyboardButton("🔁 جرّب تاني", callback_data=f"lxc:{lv}:{ls}:{i}"),
                    InlineKeyboardButton("👀 الحل", callback_data=f"lxs:{lv}:{ls}:{i}"),
                ]
            ]
            if res["ok"] and i + 1 < len(ex):
                rows.append(
                    [InlineKeyboardButton("➡️ التمرين اللي بعده", callback_data=f"lx:{lv}:{ls}:{i + 1}")]
                )
            rows.append([InlineKeyboardButton("🏋️ التمرين", callback_data=f"lx:{lv}:{ls}:{i}")])
            kb = InlineKeyboardMarkup(rows)
            await update.message.reply_text("\n\n".join(p for p in parts if p), reply_markup=kb)
            return
    if not context.user_data.get("await_ask"):
        # مستخدم مسجل بيبعت نص عادي (مش في وضع سؤال): منسكتش أبدًا.
        txt = (update.message.text or "").strip()
        if looks_like_code(txt):
            st = db.get_student(u.id)
            lv = max(1, min(int((st or {}).get("last_level") or 1), C.levels_count()))
            ls = max(1, min(int((st or {}).get("last_lesson") or 1), len(C.level(lv)["lessons"])))
            ex = lesson_exercises(lv, ls)
            rows = []
            for idx, (bi, b) in enumerate(ex[:3]):
                if b.get("solution"):
                    rows.append(
                        [InlineKeyboardButton(
                            f"✍️ صحّحه على تمرين {idx + 1}",
                            callback_data=f"lxc:{lv}:{ls}:{idx}",
                        )]
                    )
            rows.append([InlineKeyboardButton("📖 افتح الدرس", callback_data=f"ls:{lv}:{ls}:0")])
            await update.message.reply_text(
                "الكود ده شكله كود JavaScript 👀\n"
                f"عايزني أقارنه بحل تمرين من درسك الحالي (المستوى {lv} · درس {ls})؟",
                reply_markup=InlineKeyboardMarkup(rows),
            )
            return
        if is_question(txt):
            text, kb = assist_answer(txt)
            await update.message.reply_text(text, reply_markup=kb or back_kb())
            return
        await update.message.reply_text(
            "تحت أمرك 👇 اختار من القائمة اللي تحت، أو اكتب سؤالك في JavaScript "
            "وأنا أجاوبك على طول.",
            reply_markup=home_kb(),
        )
        return
    context.user_data.pop("await_ask", None)
    text, kb = assist_answer(update.message.text or "")
    await update.message.reply_text(text, reply_markup=kb or back_kb())


# ---------------------------------------------------------------- handlers
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    u = update.effective_user
    db.touch_student(u.id, u.username or "", u.full_name or u.first_name or "")
    try:
        payload = (context.args or [""])[0]
        if payload.startswith("ref_"):
            plus.set_pending_ref(u.id, payload[4:])
            if is_registered(u.id):
                plus.settle_pending_ref(u.id)
    except Exception:  # noqa: BLE001
        pass
    if not is_registered(u.id):
        await update.message.reply_text(
            "أهلًا بيك في <b>QUREO</b> 👋\n"
            "بوت مذاكرة JavaScript: شرح المستويات 1–17، تمارين بحلولها، واختبار لكل مستوى.\n\n"
            + reg_prompt_text(),
            reply_markup=InlineKeyboardMarkup(
                [
                    [InlineKeyboardButton("📝 حساب جديد", callback_data="reg:start")],
                    [InlineKeyboardButton("🔑 عندي كود — دخول", callback_data="login:hint")],
                ]
            ),
        )
        return
    plus.checkin(u.id)
    # الطالب المسجل بيدخل على المحتوى على طول — مفيش مقدمات ولا قوائم قبل الدرس.
    st = db.get_student(u.id)
    lv = st["last_level"] if st and st.get("last_level") else 1
    lv = max(1, min(int(lv), C.levels_count()))
    ls = st["last_lesson"] if st and st.get("last_lesson") else 1
    ls = max(1, min(int(ls), len(C.level(lv)["lessons"])))
    page = st["last_page"] if st and st.get("last_page") else 0
    db.mark_lesson(u.id, lv, ls)
    text, kb, _, _ = render_lesson(lv, ls, page)
    await update.message.reply_text(text, reply_markup=kb)


async def cmd_progress(update: Update, context: ContextTypes.DEFAULT_TYPE):
    u = update.effective_user
    db.touch_student(u.id, u.username or "", u.full_name or "")
    await update.message.reply_text(progress_text(u.id), reply_markup=back_kb())


async def cmd_reminder(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """تشغيل/إيقاف التذكير اليومي بخطة النهارده."""
    u = update.effective_user
    db.touch_student(u.id, u.username or "", u.full_name or "")
    arg = (context.args or [""])[0].lower()
    if arg in ("off", "ايقاف", "إيقاف", "stop", "0"):
        db.set_reminder(u.id, False)
        await update.message.reply_text(
            "🔕 تمام، وقّفت التذكير اليومي. تقدر ترجّعه بأمر /reminder on في أي وقت.",
            reply_markup=back_kb(),
        )
        return
    if arg in ("on", "تشغيل", "start", "1"):
        db.set_reminder(u.id, True)
        await update.message.reply_text(
            "🔔 رجّعت التذكير اليومي: كل يوم 7 مساءً هبعتلك خطة النهارده.",
            reply_markup=back_kb(),
        )
        return
    state = "مشغّل 🔔" if db.reminder_on(u.id) else "متوقف 🔕"
    await update.message.reply_text(
        f"تذكير خطة النهارده: <b>{state}</b>\n\nللتغيير: /reminder on أو /reminder off",
        reply_markup=back_kb(),
    )


async def cmd_plan(update: Update, context: ContextTypes.DEFAULT_TYPE):
    u = update.effective_user
    db.touch_student(u.id, u.username or "", u.full_name or "")
    await update.message.reply_text(plan_text(u.id), reply_markup=plan_kb(u.id))


def plan_items(user_id: int):
    """يرجّع خطة النهارده: (نوع، مستوى، درس، نص، callback)."""
    st = db.get_student(user_id)
    seen = db.lessons_seen_all(user_id)
    items = []
    wrong = db.wrong_answers(user_id, 30)
    if wrong:
        items.append(("review", 0, 0, f"راجع {len(wrong)} سؤال غلطت فيه", "review"))
    cur_lv = (st["last_level"] if st and st["last_level"] else 1) or 1
    cur_ls = (st["last_lesson"] if st and st["last_lesson"] else 1) or 1
    for lv in range(cur_lv, C.levels_count() + 1):
        lessons = C.level(lv)["lessons"]
        done = seen.get(lv, 0)
        if done >= len(lessons):
            continue
        ls = cur_ls if lv == cur_lv else 1
        ls = max(1, min(ls, len(lessons)))
        items.append(("lesson", lv, ls, f"كمّل الدرس {ls} من المستوى {lv}", f"ls:{lv}:{ls}:0"))
        if ls < len(lessons):
            items.append(("lesson", lv, ls + 1, f"الدرس اللي بعده ({ls + 1}) في المستوى {lv}", f"ls:{lv}:{ls + 1}:0"))
        break
    for lv in range(cur_lv, C.levels_count() + 1):
        qcount = len(C.level(lv)["quiz"])
        n, ok = db.quiz_summary(user_id, lv)
        need = max(1, round(qcount * 0.7)) if qcount else 0
        if qcount and ok < need:
            items.append(("quiz", lv, 0, f"اختبر نفسك في المستوى {lv}", f"quiz:{lv}"))
            break
    if not items:
        items.append(("exam", 0, 0, "جرّب الاختبار الشامل", "exam"))
    return items[:3]


def plan_text(user_id: int) -> str:
    st = user_stats(user_id)
    items = plan_items(user_id)
    lines = [
        "🎯 <b>خطة النهارده</b>",
        f"<code>{bar(completion(st))}</code> {completion(st)}% · XP {st['xp']} · 🔥 {st['streak']} يوم",
        "",
    ]
    for n, (kind, lv, ls, label, _cb) in enumerate(items, 1):
        lines.append(f"{n}. {esc(label)}")
    lines.append("\n<i>أقل من 15 دقيقة وتكون خلّصت خطوة كاملة.</i>")
    return "\n".join(lines)


def plan_kb(user_id: int) -> InlineKeyboardMarkup:
    items = plan_items(user_id)
    icons = {"review": "🎯", "lesson": "📖", "quiz": "🧠", "exam": "📝"}
    rows = [
        [InlineKeyboardButton(f"{icons.get(kind, '▶️')} {short(label, 40)}", callback_data=cb)]
        for kind, lv, ls, label, cb in items
    ]
    rows.append([InlineKeyboardButton("🔕 وقّف التذكير اليومي", callback_data="remindoff")])
    rows.append([InlineKeyboardButton("🏠 الرئيسية", callback_data="home")])
    return InlineKeyboardMarkup(rows)


def progress_text(user_id: int) -> str:
    st = user_stats(user_id)
    pct = completion(st)
    idx = C.index()["levels"]
    lines = [
        "📊 <b>تقدمك</b>",
        f"<code>{bar(pct)}</code> {pct}% من الكورس",
        f"⚡ XP: <b>{st['xp']}</b> · 🔥 سلسلة: {st['streak']} يوم",
        f"📖 {st['lessons']}/{st['total_lessons']} درس · 🧠 {st['passed']}/{C.levels_count()} اختبار ناجح",
        "",
    ]
    rows = []
    for lv in idx:
        n = lv["n"]
        done = st["seen"].get(n, 0)
        total = len(lv["lessons"])
        qn, ok = db.quiz_summary(user_id, n)
        qtxt = f"{ok}/{lv['quiz_count']}" if qn else "—"
        flag = "✅" if total and done >= total else ("🔸" if done else "▫️")
        rows.append(f"{flag} {n}. {short(lv['title'], 16)} — {done}/{total} · اختبار {qtxt}")
    return "\n".join(lines) + "\n".join(rows)


async def cmd_help(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "/start القائمة الرئيسية\n"
        "/register تسجيل حساب جديد\n"
        "/login دخول بكود الطالب والـPIN (جهاز أو حساب تاني)\n"
        "/profile بياناتك\n"
        "/progress تقدمك في كل المستويات\n"
        "/quick مراجعة سريعة قبل الاختبار\n"
        "/plan خطة النهارده (٣ خطوات)\n"
        "/reminder on|off تشغيل/إيقاف التذكير اليومي\n"
        "🎯 راجع أخطائي: زر في القائمة الرئيسية، بيرجّعلك الأسئلة اللي غلطت فيها\n"
        "/help المساعدة" + plus.help_lines(),
        reply_markup=back_kb(),
    )


async def show_level(q, lv: int):
    brief = C.level_brief(lv)
    seen = db.lessons_seen(q.from_user.id, lv)
    data = C.level(lv)
    rows = []
    for i, lesson in enumerate(data["lessons"], start=1):
        mark = "✅" if i in seen else "▫️"
        rows.append([InlineKeyboardButton(f"{mark} درس {lesson['n']} — {short(lesson['title'], 30)}", callback_data=f"ls:{lv}:{i}:0")])
    qn, ok = db.quiz_summary(q.from_user.id, lv)
    qlabel = f"🧠 اختبار المستوى ({ok}/{len(data['quiz'])})" if qn else f"🧠 اختبار المستوى ({len(data['quiz'])} سؤال)"
    rows.append([InlineKeyboardButton(qlabel, callback_data=f"quiz:{lv}")])
    rows.append(
        [
            InlineKeyboardButton("⬅️ المستويات", callback_data="levels"),
            InlineKeyboardButton("🏠 الرئيسية", callback_data="home"),
        ]
    )
    text = (
        f"📘 <b>المستوى {lv} — {esc(brief['title'])}</b>\n\n"
        f"{esc(brief.get('intro', ''))}\n\n"
        f"<i>{len(data['lessons'])} دروس · {len(data['quiz'])} سؤال</i>"
    )
    await q.edit_message_text(text, reply_markup=InlineKeyboardMarkup(rows))


async def callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    u = q.from_user
    key = q.data or ""
    db.touch_student(u.id, u.username or "", u.full_name or u.first_name or "")
    if is_registered(u.id):
        plus.checkin(u.id)
    try:
        await q.answer()
    except TelegramError:
        pass

    if key == "login:hint":
        await q.edit_message_text(
            "🔑 اكتب الأمر /login وهتسألك على كود الطالب والـPIN.",
            reply_markup=reg_intro_kb(),
        )
        return

    if not is_registered(u.id) and not key.startswith("reg:"):
        await q.edit_message_text(reg_prompt_text(), reply_markup=reg_intro_kb())
        return

    if key.startswith("dlg:"):
        try:
            _, lv, ls = key.split(":")
            lv, ls = int(lv), int(ls)
        except ValueError:
            return
        if not valid_lv(lv) or not (1 <= ls <= len(C.level(lv)["lessons"])):
            return
        text = dialogue_text(lv, ls)
        # الرسالة ممكن تكون طويلة: نقسمها لو زادت عن حد تيليجرام
        if len(text) > 3900:
            text = text[:3900] + "\n\n<i>… الباقي طويل، افتح الدرس في الكورس.</i>"
        await q.edit_message_text(text, reply_markup=back_kb(f"ls:{lv}:{ls}:0"))
        return

    # ---- تدريب الدرس
    if key.startswith("lx"):
        parts = key.split(":")
        try:
            lv, ls, i = int(parts[1]), int(parts[2]), int(parts[3])
        except (IndexError, ValueError):
            return
        if not valid_lv(lv) or not (1 <= ls <= len(C.level(lv)["lessons"])):
            return
        marks = db.exercise_marks(u.id, lv, ls)
        if parts[0] == "lxc":
            ex = lesson_exercises(lv, ls)
            if not (0 <= i < len(ex)):
                await q.edit_message_text("التمرين ده مش موجود.", reply_markup=back_kb(f"ls:{lv}:{ls}:0"))
                return
            bi, b = ex[i]
            context.user_data["check"] = {"lv": lv, "ls": ls, "i": i, "bi": bi}
            body = practice_text(lv, ls, i, marks) or ex_text(b)
            await q.edit_message_text(
                body
                + "\n\n✍️ <b>ابعت كودك في رسالة واحدة</b> وأنا هقارنه بالحل المرجعي "
                + "وأقولك أول اختلاف بالظبط.\n"
                + "<i>اكتبه نص عادي (مش صورة)، والكود اللي بين علامتين تنصيص إنجليزي.</i>",
                reply_markup=InlineKeyboardMarkup(
                    [
                        [
                            InlineKeyboardButton("👀 الحل", callback_data=f"lxs:{lv}:{ls}:{i}"),
                            InlineKeyboardButton("🔙 رجوع", callback_data=f"lx:{lv}:{ls}:{i}"),
                        ]
                    ]
                ),
            )
            return
        if parts[0] == "lxm":
            ex = lesson_exercises(lv, ls)
            if 0 <= i < len(ex):
                db.mark_exercise(u.id, lv, ls, ex[i][0], "done" if parts[1] == "1" else "review")
                marks = db.exercise_marks(u.id, lv, ls)
            nxt = i + 1
            if nxt >= len(ex):
                rows = [
                    [InlineKeyboardButton("📖 الدرس", callback_data=f"ls:{lv}:{ls}:0")],
                    [InlineKeyboardButton("🧠 اختبار المستوى", callback_data=f"quiz:{lv}")],
                ]
                if ls < len(C.level(lv)["lessons"]):
                    rows.insert(
                        1,
                        [
                            InlineKeyboardButton(
                                "➡️ الدرس اللي بعده", callback_data=f"ls:{lv}:{ls + 1}:0"
                            )
                        ],
                    )
                rows.append([InlineKeyboardButton("🏠 الرئيسية", callback_data="home")])
                await q.edit_message_text(
                    practice_summary(u.id, lv, ls), reply_markup=InlineKeyboardMarkup(rows)
                )
                return
            i = nxt
        text = practice_text(
            lv, ls, i, marks, show_hint=(parts[0] == "lxh"), show_sol=(parts[0] == "lxs")
        )
        if not text:
            await q.edit_message_text("الدرس ده مفيش فيه تمارين.", reply_markup=back_kb(f"ls:{lv}:{ls}:0"))
            return
        await q.edit_message_text(text, reply_markup=practice_kb(lv, ls, i, marks))
        return

    if key == "home":
        await q.edit_message_text("القائمة الرئيسية:", reply_markup=home_kb(u.id))
        return

    if key == "levels":
        await q.edit_message_text(
            "📚 <b>المستويات 1–17</b>\nاختار المستوى:",
            reply_markup=levels_kb(db.lessons_seen_all(u.id), {}, u.id),
        )
        return

    if key == "quizmenu":
        answers = {lv["n"]: db.answer_map(u.id, lv["n"]) for lv in C.index()["levels"]}
        await q.edit_message_text(
            "🧠 <b>اختبر نفسك</b>\nاختار مستوى:", reply_markup=quiz_menu_kb(answers)
        )
        return

    if key == "progress":
        await q.edit_message_text(progress_text(u.id), reply_markup=back_kb())
        return

    if key == "editor":
        await q.edit_message_text(
            "💻 <b>محرر الأكواد</b>\n\n"
            "اكتب الكود عندك (في أي محرر أو على الموبايل)، وبعدين ابعت الكود هنا كرسالة — "
            "وأنا أقارنه بالحل المرجعي وأقولك أول اختلاف.\n\n"
            "من صفحة أي تمرين اضغط <b>✍️ ابعت كودك وأنا أصححه</b>.\n"
            "<i>المحرر اللي جوه تيليجرام محتاج رابط HTTPS عام، وده اختياري — تفاصيله في DEPLOY_AR.md.</i>",
            reply_markup=back_kb(),
        )
        return

    if key == "resume":
        st = db.get_student(u.id)
        lv = st["last_level"] if st else 1
        ls = st["last_lesson"] if st and st["last_lesson"] else 1
        page = st["last_page"] if st else 0
        data = C.level(lv)
        ls = max(1, min(ls, len(data["lessons"])))
        text, kb, _, page = render_lesson(lv, ls, page)
        await q.edit_message_text(text, reply_markup=kb)
        return

    if key.startswith("lv:"):
        lv = int(key.split(":")[1])
        if not valid_lv(lv):
            await q.edit_message_text("اختار مستوى من القائمة:", reply_markup=home_kb())
            return
        await show_level(q, lv)
        return

    if key.startswith("lfull:"):
        try:
            _, lv, ls = key.split(":")
            lv, ls = int(lv), int(ls)
        except ValueError:
            return
        if not valid_lv(lv) or not (1 <= ls <= len(C.level(lv)["lessons"])):
            return
        db.mark_lesson(u.id, lv, ls)
        db.set_position(u.id, level=lv, lesson=ls, page=0)
        chunks = lesson_full_texts(lv, ls)
        await q.edit_message_text(chunks[0], reply_markup=back_kb(f"ls:{lv}:{ls}:0"))
        for extra in chunks[1:6]:
            try:
                await q.message.reply_text(extra, reply_markup=back_kb(f"ls:{lv}:{ls}:0"))
            except TelegramError:
                break
        return

    if key.startswith("ls:"):
        _, lv, ls, page = key.split(":")
        lv, ls, page = int(lv), int(ls), int(page)
        if not valid_lv(lv):
            await q.edit_message_text("اختار مستوى من القائمة:", reply_markup=home_kb())
            return
        data = C.level(lv)
        if not (1 <= ls <= len(data["lessons"])):
            ls = 1
        first_time = ls not in db.lessons_seen(u.id, lv)
        db.mark_lesson(u.id, lv, ls)
        db.set_position(u.id, level=lv, lesson=ls, page=page)
        if first_time:
            db.add_xp(u.id, 2)
        text, kb, _, page = render_lesson(lv, ls, page)
        await q.edit_message_text(text, reply_markup=kb)
        return

    if key.startswith("sol:"):
        lv, ls, bi = (int(x) for x in key.split(":")[1:])
        b = block_at(lv, ls, bi)
        if not b:
            if valid_lv(lv):
                text, kb, _, _ = render_lesson(lv, max(1, ls), 0)
            else:
                text, kb = "اختار مستوى من القائمة:", home_kb()
            await q.edit_message_text(text, reply_markup=kb)
            return
        body = ex_text(b)
        if b.get("hint"):
            body += f"\n\n💡 <b>تلميح:</b> {esc(b['hint'])}"
        sol = "\n".join(b.get("solution") or [])
        body += "\n\n✅ <b>الحل:</b>\n" + (
            f"<pre>{esc(sol)}</pre>"
            if sol
            else "<i>التمرين ده تحريري: عدّل البرنامج بنفسك في المحرر وجرّبه، وشوف المثال اللي فوق.</i>"
        )
        cards = lesson_cards(lv, ls)
        page = next((i for i, c in enumerate(cards) if c["bi"] == bi and c["kind"] == "ex"), 0)
        kb = InlineKeyboardMarkup(
            [
                [
                    InlineKeyboardButton("⬅️ رجوع للتمرين", callback_data=f"ls:{lv}:{ls}:{page}"),
                    InlineKeyboardButton("➡️ كمّل الدرس", callback_data=f"ls:{lv}:{ls}:{min(page + 1, len(cards) - 1)}"),
                ],
                [InlineKeyboardButton("📚 المستوى", callback_data=f"lv:{lv}")],
            ]
        )
        await q.edit_message_text(lesson_header(lv, ls, page, len(cards)) + "\n\n" + body, reply_markup=kb)
        return

    if key.startswith("hint:"):
        lv, ls, bi = (int(x) for x in key.split(":")[1:])
        b = block_at(lv, ls, bi)
        if not b:
            if valid_lv(lv):
                text, kb, _, _ = render_lesson(lv, max(1, ls), 0)
            else:
                text, kb = "اختار مستوى من القائمة:", home_kb()
            await q.edit_message_text(text, reply_markup=kb)
            return
        cards = lesson_cards(lv, ls)
        page = next((i for i, c in enumerate(cards) if c["bi"] == bi and c["kind"] == "ex"), 0)
        text = lesson_header(lv, ls, page, len(cards)) + "\n\n" + ex_text(b)
        if b.get("hint"):
            text += f"\n\n💡 <b>تلميح:</b> {esc(b['hint'])}"
        await q.edit_message_text(text, reply_markup=lesson_kb(lv, ls, page, cards))
        return

    if key.startswith("ask:"):
        lv, ls, bi, oi = (int(x) for x in key.split(":")[1:])
        b = block_at(lv, ls, bi)
        if not b or b.get("t") != "ask" or not b.get("options") or b.get("answer", -1) < 0:
            if valid_lv(lv):
                text, kb, _, _ = render_lesson(lv, max(1, ls), 0)
            else:
                text, kb = "اختار مستوى من القائمة:", home_kb()
            await q.edit_message_text(text, reply_markup=kb)
            return
        ok = oi == b.get("answer", -1)
        body = ask_text(b)
        body += "\n\n" + ("✅ <b>صح!</b>" if ok else f"❌ <b>مش صح.</b> الصح: {esc(b['options'][b['answer']])}")
        why = b.get("why")
        if why:
            body += f"\n💡 {esc(why)}"
        cards = lesson_cards(lv, ls)
        page = next((i for i, c in enumerate(cards) if c["bi"] == bi and c["kind"] == "ask"), 0)
        kb = InlineKeyboardMarkup(
            [[InlineKeyboardButton("➡️ كمّل الدرس", callback_data=f"ls:{lv}:{ls}:{min(page + 1, len(cards) - 1)}")]]
        )
        await q.edit_message_text(lesson_header(lv, ls, page, len(cards)) + "\n\n" + body, reply_markup=kb)
        return

    if key.startswith("quiz:"):
        lv = int(key.split(":")[1])
        if not valid_lv(lv):
            await q.edit_message_text("اختار مستوى من القائمة:", reply_markup=home_kb())
            return
        data = C.level(lv)
        if not data["quiz"]:
            await q.edit_message_text("مفيش أسئلة لهذا المستوى.", reply_markup=back_kb("quizmenu"))
            return
        answers = db.answer_map(u.id, lv)
        start_i = next((i for i in range(len(data["quiz"])) if i not in answers), None)
        if start_i is None:
            await q.edit_message_text(quiz_result_text(u.id, lv), reply_markup=quiz_done_kb(lv, quiz_passed(u.id, lv)))
            return
        await q.edit_message_text(quiz_question_text(lv, start_i), reply_markup=quiz_kb(lv, start_i))
        return

    if key.startswith("q:"):
        lv, i = (int(x) for x in key.split(":")[1:])
        if not valid_lv(lv):
            await q.edit_message_text("اختار مستوى من القائمة:", reply_markup=home_kb())
            return
        data = C.level(lv)
        if i >= len(data["quiz"]):
            await q.edit_message_text(quiz_result_text(u.id, lv), reply_markup=quiz_done_kb(lv, quiz_passed(u.id, lv)))
            return
        await q.edit_message_text(quiz_question_text(lv, i), reply_markup=quiz_kb(lv, i))
        return

    if key.startswith("qr:"):
        try:
            lv, i = (int(x) for x in key.split(":")[1:])
        except ValueError:
            await q.answer("حصلت مشكلة، جرّب تاني")
            return
        msg = plus.report_question(u.id, lv + 1, i + 1)
        await q.answer(msg[:190])
        return

    if key.startswith("qa:"):
        lv, i, oi = (int(x) for x in key.split(":")[1:])
        if not valid_lv(lv) or not (0 <= i < len(C.level(lv)["quiz"])):
            await q.edit_message_text("اختار مستوى من القائمة:", reply_markup=home_kb())
            return
        qdata = C.level(lv)["quiz"][i]
        ok = oi == qdata["answer"]
        thr = max(1, round(len(C.level(lv)["quiz"]) * 0.7))
        _, ok_before = db.quiz_summary(u.id, lv)
        db.record_answer(u.id, lv, i, ok, qdata["q"])
        _, ok_after = db.quiz_summary(u.id, lv)
        if ok_after >= thr and ok_before < thr:
            db.add_xp(u.id, 25)
        text = quiz_question_text(lv, i)
        if ok:
            text += "\n\n✅ <b>صح!</b> +10 نقاط"
        else:
            text += f"\n\n❌ <b>مش صح.</b> الصح: <b>{esc(qdata['options'][qdata['answer']])}</b>"
        if qdata.get("why"):
            text += f"\n💡 {esc(qdata['why'])}"
        await q.edit_message_text(text, reply_markup=next_kb(lv, i, wrong=not ok))
        return

    if key.startswith("qc:"):
        lv, i = (int(x) for x in key.split(":")[1:])
        if not valid_lv(lv) or not (0 <= i < len(C.level(lv)["quiz"])):
            await q.edit_message_text("اختار مستوى من القائمة:", reply_markup=home_kb())
            return
        qdata = C.level(lv)["quiz"][i]
        text = quiz_question_text(lv, i)
        text += "\n\n✅ <b>الحل:</b>\n<pre>" + esc("\n".join(qdata["answer"])) + "</pre>"
        if qdata.get("why"):
            text += f"\n💡 {esc(qdata['why'])}"
        text += "\n\n<i>قيّم نفسك بصراحة:</i>"
        kb = InlineKeyboardMarkup(
            [
                [
                    InlineKeyboardButton("✅ حليتها صح", callback_data=f"qk:{lv}:{i}:1"),
                    InlineKeyboardButton("❌ محتاج أراجع", callback_data=f"qk:{lv}:{i}:0"),
                ]
            ]
        )
        await q.edit_message_text(text, reply_markup=kb)
        return

    if key.startswith("qk:"):
        lv, i, ok = (int(x) for x in key.split(":")[1:])
        if not valid_lv(lv) or not (0 <= i < len(C.level(lv)["quiz"])):
            await q.edit_message_text("اختار مستوى من القائمة:", reply_markup=home_kb())
            return
        qdata = C.level(lv)["quiz"][i]
        thr = max(1, round(len(C.level(lv)["quiz"]) * 0.7))
        _, ok_before = db.quiz_summary(u.id, lv)
        db.record_answer(u.id, lv, i, bool(ok), qdata["q"])
        _, ok_after = db.quiz_summary(u.id, lv)
        if ok_after >= thr and ok_before < thr:
            db.add_xp(u.id, 25)
        text = quiz_question_text(lv, i)
        text += "\n\n✅ <b>الحل:</b>\n<pre>" + esc("\n".join(qdata["answer"])) + "</pre>"
        if qdata.get("why"):
            text += f"\n💡 {esc(qdata['why'])}"
        text += "\n\n" + ("👍 تمام، كمّل." if ok else "📖 راجع الدرس المرتبط بالسؤال وبعدين كمّل.")
        await q.edit_message_text(text, reply_markup=next_kb(lv, i, wrong=not ok))
        return

    if key == "badges":
        await q.edit_message_text(achievements_text(u.id), reply_markup=back_kb())
        return

    if key == "top":
        await q.edit_message_text(leaderboard_text(u.id), reply_markup=back_kb())
        return

    if key == "exam":
        run = start_run(u.id, "exam")
        if not run["items"]:
            await q.edit_message_text("مفيش أسئلة كفاية.", reply_markup=back_kb())
            return
        await q.edit_message_text(run_text(run), reply_markup=run_kb(run))
        return

    if key == "plan":
        await q.edit_message_text(plan_text(u.id), reply_markup=plan_kb(u.id))
        return

    if key == "remindoff":
        db.set_reminder(u.id, False)
        await q.edit_message_text(
            "🔕 وقّفت التذكير اليومي. ترجّعه بأمر /reminder on وقت ما تحب.",
            reply_markup=back_kb(),
        )
        return

    if key == "review":
        run = start_run(u.id, "review")
        if not run["items"]:
            await q.edit_message_text(
                "🎯 <b>مراجعة أخطائي</b>\n\nمفيش أخطاء مسجّلة عليك حاليًا 👌\n"
                "حلّ شوية أسئلة من «🧠 اختبر نفسك» وأي سؤال تغلط فيه هيجيلك هنا تلقائيًا.",
                reply_markup=back_kb("quizmenu"),
            )
            return
        await q.edit_message_text(run_text(run), reply_markup=run_kb(run))
        return

    if key.startswith("qs:"):
        lv = int(key.split(":")[1])
        if not valid_lv(lv):
            await q.edit_message_text("اختار مستوى من القائمة:", reply_markup=home_kb())
            return
        run = start_run(u.id, "quick", lv)
        if not run["items"]:
            await q.edit_message_text("مفيش أسئلة لهذا المستوى.", reply_markup=back_kb(f"lv:{lv}"))
            return
        await q.edit_message_text(run_text(run), reply_markup=run_kb(run))
        return

    if key.startswith("qz:"):
        oi = int(key.split(":")[1])
        run = load_run(u.id)
        if not run or run["pos"] >= len(run["items"]):
            await q.edit_message_text("الاختبار خلص. ابدأ واحد جديد من القائمة.", reply_markup=home_kb())
            return
        lv, i = run["items"][run["pos"]]
        qd = C.level(lv)["quiz"][i]
        ok = oi == qd["answer"]
        if ok:
            run["ok"] += 1
        # كل إجابة بتتسجل، حتى في الاختبار الشامل: عشان «🎯 راجع أخطائي»
        # وتقدّم كل مستوى يشوفوا اللي غلط فيه مش بس الاختبار السريع.
        db.record_answer(u.id, lv, i, ok, qd["q"])
        if not ok:
            run.setdefault("wrong", []).append([lv, i])
        body = run_text(run)
        body += "\n\n" + ("✅ <b>صح!</b>" if ok else f"❌ <b>مش صح.</b> الصح: <b>{esc(qd['options'][qd['answer']])}</b>")
        if qd.get("why"):
            body += f"\n💡 {esc(qd['why'])}"
        run["pos"] += 1
        import json as _json

        db.save_run(u.id, _json.dumps(run, ensure_ascii=False))
        if run["pos"] >= len(run["items"]):
            kb = InlineKeyboardMarkup(
                [
                    [InlineKeyboardButton("📊 النتيجة", callback_data="qzend")],
                    [InlineKeyboardButton("🏠 الرئيسية", callback_data="home")],
                ]
            )
        else:
            rows = []
            if not ok:
                r = related_row(lv, i)
                if r:
                    rows.append(r)
            rows.append([InlineKeyboardButton("التالي ➡️", callback_data="qzn")])
            rows.append([InlineKeyboardButton("🏠 خروج", callback_data="home")])
            kb = InlineKeyboardMarkup(rows)
        await q.edit_message_text(body, reply_markup=kb)
        return

    if key == "qzn":
        run = load_run(u.id)
        if not run or run["pos"] >= len(run["items"]):
            await q.edit_message_text("خلص الاختبار.", reply_markup=home_kb())
            return
        await q.edit_message_text(run_text(run), reply_markup=run_kb(run))
        return

    if key == "qzs":
        run = load_run(u.id)
        if not run or run["pos"] >= len(run["items"]):
            await q.edit_message_text("المراجعة خلصت.", reply_markup=home_kb())
            return
        lv, i = run["items"][run["pos"]]
        qd = C.level(lv)["quiz"][i]
        ans = qd.get("answer")
        body = run_text(run) + "\n\n✅ <b>الحل:</b>\n<pre>"
        body += esc("\n".join(ans) if isinstance(ans, list) else str(ans))
        body += "</pre>"
        if qd.get("why"):
            body += f"\n💡 {esc(qd['why'])}"
        body += "\n\n<i>قيّم نفسك بصراحة:</i>"
        kb = InlineKeyboardMarkup(
            [
                [
                    InlineKeyboardButton("✅ حليتها صح", callback_data="qzok:1"),
                    InlineKeyboardButton("❌ محتاج أراجع", callback_data="qzok:0"),
                ],
                [InlineKeyboardButton("🏠 خروج", callback_data="home")],
            ]
        )
        await q.edit_message_text(body, reply_markup=kb)
        return

    if key.startswith("qzok:"):
        ok = key.split(":")[1] == "1"
        run = load_run(u.id)
        if not run or run["pos"] >= len(run["items"]):
            await q.edit_message_text("المراجعة خلصت.", reply_markup=home_kb())
            return
        lv, i = run["items"][run["pos"]]
        qd = C.level(lv)["quiz"][i]
        db.record_answer(u.id, lv, i, ok, qd["q"])
        if ok:
            run["ok"] += 1
        run["pos"] += 1
        import json as _json

        db.save_run(u.id, _json.dumps(run, ensure_ascii=False))
        if run["pos"] >= len(run["items"]):
            kb = InlineKeyboardMarkup(
                [
                    [InlineKeyboardButton("📊 النتيجة", callback_data="qzend")],
                    [InlineKeyboardButton("🏠 الرئيسية", callback_data="home")],
                ]
            )
        else:
            kb = InlineKeyboardMarkup(
                [
                    [InlineKeyboardButton("التالي ➡️", callback_data="qzn")],
                    [InlineKeyboardButton("🏠 خروج", callback_data="home")],
                ]
            )
        nxt = load_run(u.id)
        text = "👍 تمام، كمّل." if ok else "📖 راجع الدرس المرتبط وبعدين كمّل."
        if nxt and nxt["pos"] < len(nxt["items"]):
            text += "\n\n" + run_text(nxt)
        await q.edit_message_text(text, reply_markup=kb)
        return

    if key == "qzend":
        run = load_run(u.id)
        if not run:
            await q.edit_message_text("مفيش نتيجة محفوظة.", reply_markup=home_kb())
            return
        text = run_result(u.id, run)
        kb = wrong_list_kb(run) if run.get("wrong") else back_kb()
        await q.edit_message_text(text, reply_markup=kb)
        db.clear_run(u.id)
        return

    if key == "assist":
        await q.edit_message_text(
            "🤖 <b>مساعد JavaScript</b>\n\n"
            "اكتب سؤالك أو الكلمة اللي محتاجها (مثال: <code>for</code>، <code>typeof</code>، "
            "<code>ليه بيطلع NaN</code>)، وأنا أدوّر لك في دروس الكورس وأجيب لك الشرح والمثال.\n\n"
            "أو استخدم: <code>/ask سؤالك</code>",
            reply_markup=back_kb(),
        )
        context.user_data["await_ask"] = True
        return

    if key.startswith("quick:"):
        page = int(key.split(":")[1])
        blocks = C.index().get("quick_review") or []
        pages = paginate_quick(blocks)
        page = max(0, min(page, len(pages) - 1))
        nav = []
        if page > 0:
            nav.append(InlineKeyboardButton("⬅️", callback_data=f"quick:{page - 1}"))
        nav.append(InlineKeyboardButton(f"{page + 1}/{len(pages)}", callback_data=f"quick:{page}"))
        if page < len(pages) - 1:
            nav.append(InlineKeyboardButton("➡️", callback_data=f"quick:{page + 1}"))
        kb = InlineKeyboardMarkup([nav, [InlineKeyboardButton("🏠 الرئيسية", callback_data="home")]])
        await q.edit_message_text("⚡ <b>مراجعة سريعة قبل توفاس</b>\n\n" + pages[page], reply_markup=kb)
        return

    await q.edit_message_text("مش فاهم الطلب، جرّب من القائمة.", reply_markup=home_kb())


def quiz_done_kb(lv: int, passed: bool = False) -> InlineKeyboardMarkup:
    rows = []
    if passed and lv < C.levels_count():
        rows.append(
            [InlineKeyboardButton(f"➡️ المستوى {lv + 1}", callback_data=f"lv:{lv + 1}")]
        )
    rows.append([InlineKeyboardButton("🔁 راجع الدروس", callback_data=f"lv:{lv}")])
    rows.append([InlineKeyboardButton("🏠 الرئيسية", callback_data="home")])
    return InlineKeyboardMarkup(rows)


def related_target(lv: int, i: int):
    """أقرب حاجة تشرح السؤال: ('lesson', lv, ls) أو ('level', lv, 0)."""
    try:
        q = C.level(lv)["quiz"][i]
    except (IndexError, KeyError):
        return None
    text = " ".join(
        [q.get("q", "")] + [str(o) for o in (q.get("options") or [])] + [q.get("why") or ""]
    )
    try:
        hits = assistant.search_lessons(text, 6)
    except Exception:
        hits = []
    same = [h for h in hits if h[1] == lv]
    if same:
        return ("lesson", same[0][1], same[0][2])
    return ("level", lv, 0)


def related_row(lv: int, i: int):
    """صف زر يوديه على الدرس اللي بيشرح السؤال، أو على المستوى لو مفيش درس محدد."""
    rel = related_target(lv, i)
    if not rel:
        return None
    kind, rlv, rls = rel
    if kind == "lesson":
        return [InlineKeyboardButton("📖 الدرس المرتبط", callback_data=f"ls:{rlv}:{rls}:0")]
    return [InlineKeyboardButton("📖 راجع المستوى", callback_data=f"lv:{rlv}")]


def next_kb(lv: int, i: int, wrong: bool = False) -> InlineKeyboardMarkup:
    total = len(C.level(lv)["quiz"])
    rows = []
    if i + 1 < total:
        rows.append([InlineKeyboardButton("التالي ➡️", callback_data=f"q:{lv}:{i + 1}")])
    else:
        rows.append([InlineKeyboardButton("📊 النتيجة", callback_data=f"quiz:{lv}")])
    if wrong:
        r = related_row(lv, i)
        if r:
            rows.append(r)
    rows.append([InlineKeyboardButton("🏠 خروج", callback_data="home")])
    return InlineKeyboardMarkup(rows)


def paginate_quick(blocks) -> list:
    pages, cur = [], ""
    for b in blocks:
        if b["t"] == "h":
            chunk = f"\n<b>{esc(b['text'])}</b>"
        elif b["t"] == "code":
            chunk = "<pre>" + esc("\n".join(b["lines"])) + "</pre>"
        else:
            chunk = esc(b["text"])
        if len(cur) + len(chunk) + 2 > MAXLEN and cur.strip():
            pages.append(cur.strip())
            cur = ""
        cur += ("\n" + chunk) if cur else chunk
    if cur.strip():
        pages.append(cur.strip())
    return pages or ["مفيش محتوى."]


async def cmd_quick(update: Update, context: ContextTypes.DEFAULT_TYPE):
    pages = paginate_quick(C.index().get("quick_review") or [])
    kb = InlineKeyboardMarkup(
        [
            [InlineKeyboardButton("➡️", callback_data="quick:1"), InlineKeyboardButton("🏠", callback_data="home")],
        ]
    )
    await update.message.reply_text(
        f"⚡ <b>مراجعة سريعة قبل توفاس</b> — 1/{len(pages)}\n\n{pages[0]}", reply_markup=kb
    )



def note_activity(uid: int, kind: str, data: str) -> None:
    """يكتب سطر JSON لكل تفاعل في /tmp/qureo_activity.jsonl (بيتسحب مع live.db)."""
    try:
        import json as _json

        line = _json.dumps(
            {"ts": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
             "uid": uid, "kind": kind, "data": (data or "")[:120]},
            ensure_ascii=False,
        )
        with open(ACTIVITY_PATH, "a", encoding="utf-8") as fh:
            fh.write(line + "\n")
        if os.path.getsize(ACTIVITY_PATH) > 400_000:
            with open(ACTIVITY_PATH, encoding="utf-8") as fh:
                rows = fh.readlines()[-1500:]
            with open(ACTIVITY_PATH, "w", encoding="utf-8") as fh:
                fh.writelines(rows)
    except Exception:  # noqa: BLE001
        pass


async def log_update(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """يسجّل كل تحديث جاي من تيليجرام — للتشخيص ومعرفة إن البوت شايف الرسالة."""
    u = update.effective_user
    if update.callback_query:
        log.info("update %s from %s (%s) callback=%s", update.update_id, u.id if u else "?", u.username if u else "", update.callback_query.data)
        note_activity(u.id if u else 0, "cb", update.callback_query.data or "")
    elif update.message:
        txt = (update.message.text or "")[:80].replace("\n", " ")
        log.info("update %s from %s (%s) text=%r", update.update_id, u.id if u else "?", u.username if u else "", txt)
        note_activity(u.id if u else 0, "text", txt)
    return


async def on_other(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """أي رسالة مش نص (صورة/فويس/ملف/ستيكر): نرد بدل ما نسكت."""
    u = update.effective_user
    if not u:
        return
    if not is_registered(u.id):
        await update.effective_message.reply_text(reg_prompt_text(), reply_markup=reg_intro_kb())
        return
    await update.effective_message.reply_text(
        "وصلتني، بس أنا بشتغل بالكلام المكتوب 👀\n"
        "اكتب سؤالك أو الكود كنص، وأنا أجاوبك أو أصححه على طول.",
        reply_markup=home_kb(),
    )


async def on_error(update, context):
    # التوكن شغال في نسخة تانية: تيليجرام بيرفض بـ Conflict كل ما نحاول نسحب تحديثات.
    # بدل حلقة إعادة تشغيل صامتة، نقول السبب بوضوح ونقف.
    if isinstance(context.error, Conflict):
        log.error(
            "في نسخة تانية من البوت شغالة بنفس التوكن (Telegram Conflict).\n"
            "اقفل النسخة التانية (موبايل/سيرفر) وبعدين شغّل من هنا — أو استخدم توكن بوت تاني."
        )
        sys.stdout.flush()
        sys.stderr.flush()
        os._exit(EXIT_CONFIG)
    log.exception("handler error", exc_info=context.error)
    try:
        # للمتابعة: نوع الخطأ ومكانه بس (من غير نص الخطأ عشان ميتسربش توكن أو بيانات).
        import traceback as _tb

        err = context.error
        frames = _tb.extract_tb(err.__traceback__) if err is not None else []
        where = f"{os.path.basename(frames[-1].filename)}:{frames[-1].lineno}" if frames else "?"
        uid = update.effective_user.id if isinstance(update, Update) and update.effective_user else 0
        note_activity(uid, "error", f"{type(err).__name__} @ {where}")
        plus.note_event(uid, "error", f"{type(err).__name__} @ {where}")
    except Exception:
        pass
    try:
        if isinstance(update, Update) and update.effective_message:
            await update.effective_message.reply_text("حصل خطأ مؤقت. جرّب تاني بعد لحظة 🙏")
    except TelegramError:
        pass


PLAN_TZ_NAME = os.getenv("TZ_NAME", "Africa/Cairo")


def daily_plan_time_utc(hour: int = 19, tz_name: str = ""):
    """وقت التذكير اليومي بالساعة UTC (تيليجرام بيشتغل بـUTC، إحنا عايزين 7م بتوقيت القاهرة)."""
    name = tz_name or PLAN_TZ_NAME
    try:
        from zoneinfo import ZoneInfo

        tz = ZoneInfo(name)
    except Exception:
        return dt.time(hour, 0)
    now = dt.datetime.now(tz)
    target = now.replace(hour=hour, minute=0, second=0, microsecond=0)
    return target.astimezone(dt.timezone.utc).time().replace(second=0, microsecond=0)


async def post_init(app):
    plus.ensure()
    plus.schedule(app)

    async def backup_job(ctx):
        try:
            db.backup_db()
        except Exception:
            log.exception("backup failed")

    app.job_queue.run_repeating(backup_job, interval=86400, first=86400)

    async def heartbeat_job(ctx):
        """بصمة حياة: السيرفر بيزامن الملف ده، فبنعرف منه إن البوت فعلًا شغال."""
        write_heartbeat()

    await heartbeat_job(None)
    app.job_queue.run_repeating(heartbeat_job, interval=60, first=60)

    async def plan_job(ctx):
        """تذكير يومي بخطة النهارده للمشتركين النشطين آخر 7 أيام."""
        sent = 0
        for uid in db.recent_students(7):
            if not db.reminder_on(uid):
                continue
            try:
                await ctx.bot.send_message(
                    uid, plan_text(uid), reply_markup=plan_kb(uid)
                )
                sent += 1
            except TelegramError:
                continue
            await asyncio.sleep(0.05)
        log.info("daily plan sent to %d students", sent)

    async def family_job(ctx):
        """كل جمعة: ورقة الأهل للأهالي اللي فعّلوا الإرسال الأسبوعي."""
        if plus.now().weekday() != 4:
            return
        sent = 0
        for uid in plus.family_weekly_targets():
            path = str(plus.CERT_DIR / ("parent_%d.png" % int(uid)))
            try:
                if not plus.parent_card_png(uid, path):
                    continue
                with open(path, "rb") as fh:
                    await ctx.bot.send_photo(
                        chat_id=uid, photo=fh,
                        caption="\U0001F468\u200D\U0001F469\u200D\U0001F466 ورقة الأسبوع — ابعتها لبيتك",
                    )
                sent += 1
            except TelegramError:
                continue
            except Exception:  # noqa: BLE001
                log.warning("family card failed for %s", uid, exc_info=True)
                continue
            await asyncio.sleep(0.05)
        log.info("weekly family cards sent to %d students", sent)

    try:
        app.job_queue.run_daily(
            family_job, time=daily_plan_time_utc() + dt.timedelta(minutes=10), name="family_weekly"
        )
    except Exception:
        log.warning("family job not scheduled", exc_info=True)
    try:
        app.job_queue.run_daily(
            plan_job, time=daily_plan_time_utc(), name="daily_plan"
        )
        log.info("daily plan scheduled for 19:00 %s", PLAN_TZ_NAME)
    except Exception:
        log.warning("daily plan job not scheduled", exc_info=True)
    try:
        me = await app.bot.get_me()
        log.info("bot @%s ready", me.username)
    except InvalidToken:
        log.error("BOT_TOKEN غير صالح")
        raise SystemExit(EXIT_CONFIG)
    url = webapp_url()
    if url:
        try:
            from telegram import MenuButtonWebApp

            await app.bot.set_chat_menu_button(menu_button=MenuButtonWebApp(text="محرر الأكواد", web_app=WebAppInfo(url=url)))
        except TelegramError:
            log.warning("couldn't set menu button")


def check_token() -> bool:
    """فحص سريع للتوكن قبل التشغيل — يمنع حلقة إعادة التشغيل بتوكن غلط."""
    import json as _json
    import urllib.request

    if not TOKEN or TOKEN.startswith("PUT_"):
        print("BOT_TOKEN مش متحدد في .env")
        return False
    try:
        with urllib.request.urlopen(f"https://api.telegram.org/bot{TOKEN}/getMe", timeout=20) as r:
            data = _json.load(r)
        if data.get("ok"):
            print(f"OK @{data['result'].get('username')} ({data['result'].get('first_name')})")
            return True
        print(f"Telegram رفض التوكن: {data}")
    except Exception as e:
        print(f"فشل الاتصال بتيليجرام: {e}")
    return False


def other_instance_running() -> bool:
    """هل في نسخة تانية بتسحب التحديثات بنفس التوكن؟ (Telegram بيرفض بـ 409 Conflict)."""
    import json as _json
    import urllib.error
    import urllib.request

    try:
        with urllib.request.urlopen(
            f"https://api.telegram.org/bot{TOKEN}/getUpdates?timeout=0&limit=1&offset=-1", timeout=20
        ) as r:
            _json.load(r)
        return False
    except urllib.error.HTTPError as e:
        try:
            body = _json.load(e)
        except Exception:
            body = {}
        if e.code == 409 or "terminated by other getUpdates" in str(body.get("description", "")):
            return True
        return False
    except Exception:
        return False


HEARTBEAT_SECONDS = 60


def heartbeat_path():
    return Path(os.environ.get("HEARTBEAT_PATH", "/tmp/bot_alive"))


def write_heartbeat():
    """يكتب البصمة. يرجّع True لو نجح."""
    try:
        heartbeat_path().write_text(
            dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
            encoding="utf-8",
        )
        return True
    except Exception:  # noqa: BLE001
        return False


def heartbeat_loop(interval=None):
    """خيط مستقل للبصمة.

    ليه؟ البصمة لو اتكتبت من جوب جوه الـ event loop، أي عملية بطيئة أو معلّقة
    (إرسال، توليد صورة، استعلام) بتوقفها والبوت بيبان ميت وهو شغال.
    """
    gap = int(interval or HEARTBEAT_SECONDS)
    fails = 0
    while True:
        if write_heartbeat():
            fails = 0
        else:
            fails += 1
            if fails == 1 or fails % 30 == 0:
                log.warning("heartbeat write failed (%d)", fails)
        time.sleep(gap)


def build_app():
    if not TOKEN:
        log.error("ضع BOT_TOKEN في .env (انسخ .env.example)")
        raise SystemExit(EXIT_CONFIG)
    app = (
        Application.builder()
        .token(TOKEN)
        .concurrent_updates(CONCURRENT_UPDATES)
        .connection_pool_size(POOL_SIZE)
        .pool_timeout(NET_TIMEOUT)
        .read_timeout(NET_TIMEOUT)
        .write_timeout(NET_TIMEOUT)
        .connect_timeout(10.0)
        .get_updates_read_timeout(NET_TIMEOUT)
        .persistence(PicklePersistence(STATE_PATH))
        .defaults(
            Defaults(
                parse_mode=ParseMode.HTML,
                link_preview_options=LinkPreviewOptions(is_disabled=True),
            )
        )
        .post_init(post_init)
        .build()
    )
    app.add_handler(TypeHandler(Update, log_update), group=-1)
    app.add_handler(registration_conv())
    app.add_handler(
        ConversationHandler(
            entry_points=[CommandHandler("login", login_start)],
            states={
                LOGIN_CODE: [MessageHandler(filters.TEXT & ~filters.COMMAND, login_code)],
                LOGIN_PIN: [MessageHandler(filters.TEXT & ~filters.COMMAND, login_pin)],
            },
            fallbacks=[CommandHandler("cancel", reg_cancel)],
            per_user=True,
            allow_reentry=True,
        )
    )
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("profile", cmd_profile))
    app.add_handler(CommandHandler("export", cmd_export))
    app.add_handler(CommandHandler("admin", cmd_admin))
    app.add_handler(CommandHandler("ask", cmd_ask))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, on_text), group=1)
    app.add_handler(
        MessageHandler(
            (filters.PHOTO | filters.VOICE | filters.AUDIO | filters.Document.ALL
             | filters.Sticker.ALL | filters.VIDEO | filters.LOCATION | filters.CONTACT)
            & ~filters.COMMAND,
            on_other,
        ),
        group=2,
    )
    app.add_handler(CommandHandler("help", cmd_help))
    app.add_handler(CommandHandler("progress", cmd_progress))
    app.add_handler(CommandHandler("plan", cmd_plan))
    app.add_handler(CommandHandler("reminder", cmd_reminder))
    app.add_handler(CommandHandler("quick", cmd_quick))
    for _h in plus.command_handlers():
        app.add_handler(_h)
    app.add_handler(plus.callback_handler())
    app.add_handler(CallbackQueryHandler(callback))
    app.add_error_handler(on_error)
    return app


def main():
    if "--check" in sys.argv:
        db.init_db()
        sys.exit(0 if check_token() else EXIT_CONFIG)
    db.init_db()
    plus.ensure()
    if other_instance_running():
        log.error(
            "في نسخة تانية من البوت شغالة بنفس التوكن (Telegram Conflict).\n"
            "اقفلها الأول (موبايل/سيرفر/نسخة قديمة) وشغّل من هنا، أو استخدم توكن بوت تاني."
        )
        sys.exit(EXIT_CONFIG)
    app = build_app()
    threading.Thread(target=heartbeat_loop, daemon=True).start()
    log.info("QUREO bot starting (content: %s levels)", C.levels_count())
    try:
        asyncio.set_event_loop(asyncio.new_event_loop())
    except Exception:  # noqa: BLE001
        pass
    try:
        app.run_polling(drop_pending_updates=False, allowed_updates=Update.ALL_TYPES)
    except Conflict:
        log.error(
            "في نسخة تانية من البوت شغالة بنفس التوكن (Telegram Conflict).\n"
            "اقفل النسخة التانية الأول (موبايل/سيرفر) وبعدين شغّل من هنا."
        )
        sys.exit(EXIT_CONFIG)


if __name__ == "__main__":
    try:
        main()
    except InvalidToken:
        log.error("BOT_TOKEN غير صالح — صحّحه في .env")
        sys.exit(EXIT_CONFIG)
    except Conflict:
        log.error("نسخة تانية شغالة بنفس التوكن — اقفلها وشغّل تاني")
        sys.exit(EXIT_CONFIG)
