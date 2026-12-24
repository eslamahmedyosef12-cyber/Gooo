#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: أخطاء قديمة /oldmistakes + فجوات المستوى /levelgap + ساعات الفصل /classhours (كوريو).

    python tests/oldmistakes_levelgap_test.py
"""
import asyncio
import datetime as dt
import json
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
TMP = tempfile.mkdtemp(prefix="qureo-ol-")
os.environ["DB_PATH"] = str(Path(TMP) / "ol.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["ADMIN_IDS"] = "777"
os.environ["CERT_DIR"] = str(Path(TMP) / "certs")

import content as C  # noqa: E402
import db  # noqa: E402
import plus  # noqa: E402

FAILS = []
U, V = 30101, 30102


def check(name, cond, extra=""):
    if cond:
        print("  ok  %s" % name)
    else:
        print("  FAIL %s %s" % (name, extra))
        FAILS.append(name)


def add_mistake(uid, lv, qi, days_ago=0, hits=1):
    when = (plus.now() - dt.timedelta(days=days_ago)).isoformat(timespec="seconds")
    with db.connection() as c:
        c.execute("INSERT OR REPLACE INTO mistakes(user_id,level,qidx,hits,mastered,seen_at) "
                  "VALUES(?,?,?,?,0,?)", (uid, lv, qi, hits, when))


async def run():
    db.init_db()
    plus.ensure()
    for uid, name in ((U, "يوسف"), (V, "سلمى")):
        db.register_user(uid, name, "أولى ثانوي", "معهد", "01000000000")
        db.touch_student(uid, name, name)

    # ---------- ١) أخطاء قديمة
    check("مفيش أخطاء قديمة", plus.old_mistakes(U) == [], plus.old_mistakes(U))
    text = plus.old_mistakes_text(U)
    check("النص بيقول تمام", "مفيش أخطاء مفتوحة قديمة" in text, text[:200])

    add_mistake(U, 2, 0, days_ago=1)
    check("الحديث مش قديم", plus.old_mistakes(U) == [], plus.old_mistakes(U))

    add_mistake(U, 2, 1, days_ago=9)
    add_mistake(U, 3, 0, days_ago=14)
    old = plus.old_mistakes(U)
    check("٢ قديمين", len(old) == 2, old)
    check("الأقدم الأول", old[0]["days"] >= old[1]["days"] and old[0]["days"] >= 14, old)
    check("فيه نص السؤال", bool(old[0]["q"]), old[0])

    text = plus.old_mistakes_text(U)
    check("النص فيه العدد", "2" in text, text[:250])
    check("النص فيه الأمر", "/oldmistakes start" in text, text)
    check("النص فيه عدد الأيام", "يوم" in text, text)

    out = plus.old_mistakes_mock_start(U)
    if isinstance(out, tuple):
        out = out[0]
    check("المحاكاة بدأت", "امتحان محاكاة" in out, out[:200])
    row = plus.mock_live(U)
    check("في محاكاة شغالة", row is not None, row)
    if row:
        picked = json.loads(row["picked"])
        check("الأسئلة من القديم بس", sorted(map(tuple, picked)) ==
              sorted((r["level"], r["qidx"]) for r in old), picked)

    # ---------- ٢) فجوات المستوى
    lvl = 2
    lessons = C.level(lvl)["lessons"]
    for i in range(1, len(lessons) + 1):
        db.mark_lesson(U, lvl, i)
    check("مفيش فجوة في ٢", plus.level_gap_rows(U, lvl) == [], plus.level_gap_rows(U, lvl))
    text = plus.level_gap_text(U, lvl)
    check("النص بيقول اتفتح", "كل دروس المستوى اتفتحت" in text, text[:200])

    rows = plus.level_gap_rows(V, lvl)
    check("سلمى عندها فجوات", len(rows) == len(lessons), rows)
    check("الفجوة بتبدأ من ١", rows[0]["i"] == 1, rows[0])
    check("فيه عنوان", bool(rows[0]["title"]), rows[0])

    db.mark_lesson(V, lvl, 1)
    rows = plus.level_gap_rows(V, lvl)
    check("بعد فتح درس", len(rows) == len(lessons) - 1, rows)

    text = plus.level_gap_text(V, lvl)
    check("النص فيه عدد الدروس", str(len(lessons) - 1) in text, text[:300])
    check("النص فيه زر البدء", "ابدأ المستوى" in text, text)
    check("مفيش أمر ميت", "/lesson " not in text, text)

    text_all = plus.level_gap_text(V)
    check("ملخص الفجوات", "فجوات مستوياتك" in text_all, text_all[:200])
    check("فيه إجمالي", "فاضل" in text_all, text_all)

    text_bad = plus.level_gap_text(V, "abc")
    check("مستوى غلط", "اكتب رقم المستوى" in text_bad, text_bad)

    # ---------- ٣) ساعات الفصل
    base = int((plus._one("SELECT COUNT(*) n FROM px_events") or {}).get("n") or 0)
    now_utc = plus.now()
    for i in range(6):
        plus._exec("INSERT INTO px_events(user_id,kind,ts,data) VALUES(?,?,?,?)",
                   (U, "xp", now_utc.isoformat(timespec="seconds"), "xp:+10"))
    for i in range(2):
        plus._exec("INSERT INTO px_events(user_id,kind,ts,data) VALUES(?,?,?,?)",
                   (V, "xp", now_utc.isoformat(timespec="seconds"), "xp:+10"))
    hist = plus.class_hours(14)
    check("٨ أنشطة", sum(hist.values()) == base + 8, (base, sum(hist.values())))
    hour = now_utc.astimezone(plus.now().tzinfo or dt.timezone.utc).hour
    check("كله في الساعة الحالية", hist[hour] >= 8, (hour, hist[hour]))

    text = plus.class_hours_text(14)
    check("النص فيه الإجمالي", str(base + 8) in text, text[:300])
    check("النص فيه أعلى الساعات", "أعلى الساعات" in text, text)
    check("النص فيه توصية", "أحسن وقت" in text, text)

    # ---------- الأوامر
    handlers = [getattr(h, "commands", None) for h in plus.command_handlers()]
    for cmd in ("classhours", "oldmistakes", "levelgap"):
        check("الأمر /%s متسجل" % cmd, any(c and cmd in c for c in handlers), handlers)
    hl = plus.help_lines()
    for cmd in ("/oldmistakes", "/levelgap", "/classhours"):
        check("الدليل فيه %s" % cmd, cmd in hl, hl[:200])

    print("")
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات الأخطاء القديمة وفجوات المستوى وساعات الفصل ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(asyncio.get_event_loop().run_until_complete(run()))
