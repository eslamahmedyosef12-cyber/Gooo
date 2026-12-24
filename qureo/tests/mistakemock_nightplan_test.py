#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: محاكاة من أخطائي /mmock + ليلة الامتحان /nightplan + خطة الرجوع /comeback (كوريو).

    python tests/mistakemock_nightplan_test.py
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
TMP = tempfile.mkdtemp(prefix="qureo-mn-")
os.environ["DB_PATH"] = str(Path(TMP) / "mn.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["ADMIN_IDS"] = "777"
os.environ["CERT_DIR"] = str(Path(TMP) / "certs")

import content as C  # noqa: E402
import db  # noqa: E402
import plus  # noqa: E402

FAILS = []
U, V = 20101, 20102


def check(name, cond, extra=""):
    if cond:
        print("  ok  %s" % name)
    else:
        print("  FAIL %s %s" % (name, extra))
        FAILS.append(name)


def add_mistake(uid, lv, qi, hits=1):
    with db.connection() as c:
        c.execute("INSERT INTO mistakes(user_id,level,qidx,hits,mastered,seen_at) "
                  "VALUES(?,?,?,?,0,?)",
                  (uid, lv, qi, hits, plus.now().isoformat(timespec="seconds")))


async def run():
    db.init_db()
    plus.ensure()
    for uid, name in ((U, "يوسف"), (V, "سارة")):
        db.register_user(uid, name, "أولى ثانوي", "معهد", "01000000000")
        db.touch_student(uid, name, name)

    # ---------- ١) محاكاة من أخطائي
    check("مفيش أخطاء → مفيش أسئلة", plus.mistake_mock_pick(U) == [], plus.mistake_mock_pick(U))
    text = plus.mistake_mock_text(U)
    check("نص مفيش أخطاء", "مفيش أخطاء مفتوحة" in text, text[:200])

    lv = 2
    quiz = C.level(lv)["quiz"]
    add_mistake(U, lv, 0, hits=3)
    add_mistake(U, lv, 1, hits=1)
    add_mistake(U, 3, 0, hits=2)

    picked = plus.mistake_mock_pick(U)
    check("٣ أسئلة من الأخطاء", len(picked) == 3, picked)
    check("كلها mcq موجودة", all(plus.q_of(p[0], p[1]) for p in picked), picked)
    check("الأكتر تكرارًا الأول", picked[0] == [lv, 0], picked)
    check("الحد الأقصى ٥", len(plus.mistake_mock_pick(U, n=2)) == 2, plus.mistake_mock_pick(U, n=2))

    text = plus.mistake_mock_text(U)
    check("النص فيه العدد", "3" in text, text[:300])
    check("النص فيه /mmock", "/mmock" in text, text)

    out = plus.mistake_mock_start(U)
    if isinstance(out, tuple):
        out = out[0]
    check("المحاكاة بدأت", "امتحان محاكاة" in out, out[:200])
    row = plus.mock_live(U)
    check("في محاكاة شغالة", row is not None, row)
    if row:
        saved = json.loads(row["picked"])
        check("الأسئلة من الأخطاء", sorted(map(tuple, saved)) == sorted(map(tuple, picked)), saved)
        check("الوقت مناسب", row["total"] == len(picked), row["total"])

    # محاكاة عادية مش بتلغي اللي شغالة
    out2 = plus.mistake_mock_start(U)
    if isinstance(out2, tuple):
        out2 = out2[0]
    check("بيكمّل نفس المحاكاة", "امتحان محاكاة" in out2, out2[:200])

    # ---------- ٢) ليلة الامتحان
    text = plus.night_plan_text(V)
    check("من غير امتحان بيطلب الموعد", "/exam" in text, text[:200])

    plus.set_exam_date(V, (plus.today() + dt.timedelta(days=6)).isoformat())
    text = plus.night_plan_text(V)
    check("بعيد → يوجّه لـ examplan", "/examplan" in text, text[:250])

    plus.set_exam_date(V, (plus.today() + dt.timedelta(days=1)).isoformat())
    # مستوى ضعيف: إجابات غلط
    for qi in range(4):
        db.record_answer(V, lv, qi, False, "q")
    text = plus.night_plan_text(V)
    check("بكرة → خطة ٤٠ دقيقة", "٤٠ دقيقة" in text, text[:400])
    check("النص فيه مستوى", "مستوى" in text, text[:400])
    check("النص فيه الترتيب", "راجع الدرس" in text, text[:500])
    rows = plus.night_plan_rows(V)
    check("في صفوف خطة", len(rows) >= 1 and rows[0]["lv"] == lv, rows)
    check("فيه عنوان الدرس", bool(rows[0]["title"]), rows[0])

    plus.set_exam_date(V, plus.today().isoformat())
    text = plus.night_plan_text(V)
    check("النهارده → نص النهارده", "النهارده" in text, text[:250])

    plus.set_exam_date(V, (plus.today() - dt.timedelta(days=2)).isoformat())
    text = plus.night_plan_text(V)
    check("عدّى → يطلب موعد جديد", "عدّى" in text, text[:250])

    # ---------- ٣) خطة الرجوع
    text = plus.comeback_text(V)
    check("نشاط النهارده → تشجيع", "اشتغلت النهارده" in text, text[:250])
    check("comeback_days = 0", plus.comeback_days(V) == 0, plus.comeback_days(V))

    old = (plus.today() - dt.timedelta(days=6)).isoformat() + "T10:00:00"
    with db.connection() as c:
        c.execute("DELETE FROM lesson_progress WHERE user_id=?", (U,))
        c.execute("DELETE FROM px_mock WHERE user_id=?", (U,))
        c.execute("DELETE FROM px_events WHERE user_id=?", (U,))
        c.execute("INSERT INTO lesson_progress(user_id,level,lesson,seen_at) VALUES(?,?,?,?)",
                  (U, 1, 1, old))
    check("comeback_days = 6", plus.comeback_days(U) == 6, plus.comeback_days(U))
    text = plus.comeback_text(U)
    check("النص فيه عدد الأيام", "6" in text, text[:300])
    check("النص فيه خطة ٢٠ دقيقة", "٢٠ دقيقة" in text, text[:300])
    check("النص فيه خطوات", "١)" in text and "٢)" in text, text[:400])
    check("فيه أخطاء → خطوة الأخطاء", "/mistakes" in text, text[:500])

    # من غير نشاط خالص
    with db.connection() as c:
        c.execute("DELETE FROM lesson_progress WHERE user_id=?", (V,))
        c.execute("DELETE FROM px_mock WHERE user_id=?", (V,))
        c.execute("DELETE FROM px_events WHERE user_id=?", (V,))
    check("مفيش نشاط → None", plus.comeback_days(V) is None, plus.comeback_days(V))
    text = plus.comeback_text(V)
    check("النص بيطلب أول درس", "/lessons" in text, text[:250])

    # ---------- الأوامر متسجلة
    handlers = [getattr(h, "commands", None) for h in plus.command_handlers()]
    for cmd in ("mmock", "mistakemock", "nightplan", "comeback"):
        check("الأمر /%s متسجل" % cmd, any(c and cmd in c for c in handlers), handlers)
    hl = plus.help_lines()
    for cmd in ("/mmock", "/nightplan", "/comeback"):
        check("الدليل فيه %s" % cmd, cmd in hl, hl[:200])

    print("")
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات محاكاة الأخطاء وليلة الامتحان وخطة الرجوع ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(asyncio.get_event_loop().run_until_complete(run()))
