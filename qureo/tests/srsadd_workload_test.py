#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: ضيف غلطاتك للبطاقات /srsadd + حمولة الأيام /workload (كوريو).

    python tests/srsadd_workload_test.py
"""
import json
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
TMP = tempfile.mkdtemp(prefix="qureo-sw-")
os.environ["DB_PATH"] = str(Path(TMP) / "sw.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["ADMIN_IDS"] = "777"
os.environ["CERT_DIR"] = str(Path(TMP) / "certs")

import db  # noqa: E402
import plus  # noqa: E402

FAILS = []
U = 217001


def check(name, cond, extra=""):
    if cond:
        print("  ok  %s" % name)
    else:
        print("  FAIL %s %s" % (name, extra))
        FAILS.append(name)


def make_mock(uid, wrong_levels):
    """محاكاة خلصت فيها غلط في أسئلة مستويات معيّنة."""
    picked = [[lv, 0] for lv in wrong_levels]
    answers = {}
    for i, (lv, qi) in enumerate(picked):
        q = plus.q_of(lv, qi)
        right = int(q.get("answer") or 0)
        answers[str(i)] = (right + 1) % max(1, len(q.get("options") or [1]))
    plus._exec(
        "INSERT INTO px_mock(user_id,picked,answers,started,deadline,state,score,total,xp) "
        "VALUES(?,?,?,?,?,?,?,?,?)",
        (uid, json.dumps(picked), json.dumps(answers), "2026-12-26 10:00:00",
         "2026-12-26 10:10:00", "done", 0, len(picked), 0))


def main():
    db.init_db()
    plus.ensure()
    db.register_user(U, "ياسمين٧", "أولى ثانوي", "معهد", "01000000001")
    db.touch_student(U, "ياسمين٧", "ياسمين٧")

    # ---------- srsadd
    ok, msg = plus.srs_add_from(U, "")
    check("من غير مصدر", ok is False and "/srsadd" in msg, msg)
    ok, msg = plus.srs_add_from(U, "mock")
    check("مفيش محاكاة", ok is False and "/mock" in msg, msg)
    ok, msg = plus.srs_add_from(U, "mistakes")
    check("مفيش أخطاء", ok is False and "مفيش أخطاء" in msg, msg)

    txt = plus.srs_add_text(U)
    check("النص فيه البطاقات", "بطاقاتك" in txt, txt[:300])

    make_mock(U, [1, 2, 3])
    ok, msg = plus.srs_add_from(U, "mock")
    check("ضاف غلطات المحاكاة", ok is True and "3" in msg, msg)
    have = plus._srs_have(U)
    check("٣ بطاقات جديدة", len(have) == 3, have)
    check("المستويات صح", {lv for lv, _q in have} == {1, 2, 3}, have)

    ok, msg = plus.srs_add_from(U, "mock")
    check("مش بيضيف مرتين", ok is False and "خلاص" in msg, msg)

    plus._exec("INSERT OR REPLACE INTO mistakes(user_id,level,qidx,hits,mastered,seen_at) "
               "VALUES(?,?,?,?,?,?)", (U, 5, 1, 2, 0, "2026-12-26 09:00:00"))
    ok, msg = plus.srs_add_from(U, "mistakes")
    check("ضاف أخطاءه", ok is True and "1" in msg, msg)
    have = plus._srs_have(U)
    check("بقت ٤ بطاقات", len(have) == 4, have)
    check("بطاقة الأخطاء موجودة", (5, 1) in have, have)

    txt = plus.srs_add_text(U)
    check("النص فيه غلطات المحاكاة", "غلطات آخر محاكاة" in txt, txt[:400])

    # ---------- workload
    w = plus.workload(U, 3)
    check("٣ أيام", len(w["days"]) == 3, w)
    check("الأيام بالترتيب", w["days"][0]["day"] == plus.today().isoformat(), w["days"])
    check("أخطاء مفتوحة واحدة", w["open_mistakes"] == 1, w["open_mistakes"])

    aid, _m = plus.create_assignment(1, 1, 4, due=(plus.today() + __import__("datetime").timedelta(days=2)).isoformat())
    check("واجب اتكريت", bool(aid), aid)
    w = plus.workload(U, 3)
    total_lessons = sum(r["lessons"] for r in w["days"])
    check("دروس الواجب موزعة", total_lessons >= 4, w["days"])

    txt = plus.workload_text(U, 3)
    check("النص فيه النهارده", "النهارده" in txt, txt[:300])
    check("النص فيه بكرة", "بكرة" in txt, txt[:300])
    check("النص فيه أخطاء", "أخطاء مفتوحة" in txt, txt[:400])
    txt = plus.workload_text(U, "abc")
    check("أيام مش رقم بترجع ٣", "النهارده" in txt, txt[:200])

    # ---------- الأوامر متسجلة
    src = (ROOT / "plus.py").read_text(encoding="utf-8")
    check("أمر /srsadd متسجل", 'CommandHandler("srsadd"' in src)
    check("أمر /workload متسجل", 'CommandHandler("workload"' in src)
    check("الأوامر في المساعدة", "/srsadd" in src and "/workload" in src)

    print()
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات البطاقات من الغلطات وحمولة الأيام ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
