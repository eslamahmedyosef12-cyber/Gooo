#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: سرعة المنهج /pace + هدف إصلاح الأخطاء /fixgoal (كوريو).

    python tests/pace_fixgoal_test.py
"""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
TMP = tempfile.mkdtemp(prefix="qureo-pc-")
os.environ["DB_PATH"] = str(Path(TMP) / "pc.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["ADMIN_IDS"] = "777"
os.environ["CERT_DIR"] = str(Path(TMP) / "certs")

import db  # noqa: E402
import plus  # noqa: E402

FAILS = []
A = 210301
B = 210302


def check(name, cond, extra=""):
    if cond:
        print("  ok  %s" % name)
    else:
        print("  FAIL %s %s" % (name, extra))
        FAILS.append(name)


def seen(uid, level, lesson, day):
    plus._exec("INSERT INTO lesson_progress(user_id,level,lesson,seen_at) VALUES(?,?,?,?)",
               (int(uid), int(level), int(lesson), "%s 12:00:00" % day.isoformat()))


def main():
    db.init_db()
    plus.ensure()
    for uid, name in ((A, "هدى"), (B, "طارق")):
        db.register_user(uid, name, "تالتة ثانوي", "معهد", "0100000000%d" % (uid % 10))
        db.touch_student(uid, name, name)

    td = plus.today()

    # ---------- سرعة المنهج
    seen(A, 1, 1, td - dt.timedelta(days=10))
    seen(A, 1, 2, td - dt.timedelta(days=10))
    seen(A, 1, 3, td - dt.timedelta(days=5))
    seen(A, 1, 4, td - dt.timedelta(days=5))

    p = plus.lesson_pace(A, 4)
    check("٤ دروس في ٤ أسابيع", p["total"] == 4, p["total"])
    check("سرعة اليوم ٤/٢٨", abs(p["per_day"] - (4 / 28.0)) < 1e-9, p["per_day"])

    d = plus.pace_forecast(A, 4)
    check("الباقي = باقي المنهج", d["left"] == len(plus.remaining_lessons(A)), d["left"])
    check("مفيش امتحان: مفيش أيام", d["exam_days"] is None, d["exam_days"])
    if d["left"] and d["rate_day"] > 0:
        want = int(-(-d["left"] // d["rate_day"]))
        check("التاريخ المتوقع صح",
              d["eta"] is not None and (d["eta"] - td).days == want, (d["eta"], want))
    else:
        check("منهج خلص", d["left"] == 0, d["left"])

    plus.set_exam_date(A, (td + dt.timedelta(days=10)).isoformat())
    d = plus.pace_forecast(A, 4)
    check("الامتحان بعد ١٠ أيام", d["exam_days"] == 10, d["exam_days"])
    check("المطلوب يوميًا = الباقي/١٠",
          d["need_day"] is not None and abs(d["need_day"] - d["left"] / 10.0) < 1e-9,
          d["need_day"])
    check("مش هيلحق بسرعته", d["on_track"] is False, d["on_track"])

    plus.set_exam_date(A, (td + dt.timedelta(days=5000)).isoformat())
    d = plus.pace_forecast(A, 4)
    check("امتحان بعيد: هيلحق", d["on_track"] is True, d["on_track"])

    plus.set_exam_date(A, (td + dt.timedelta(days=10)).isoformat())
    txt = plus.pace_text(A, 4)
    check("النص فيه سرعتك", "سرعتك" in txt, txt[:300])
    check("النص فيه المطلوب", "درس/يوم" in txt, txt[:500])
    check("النص فيه تحذير", "أقل من المطلوب" in txt, txt[:600])

    empty = plus.pace_text(B, 4)
    check("من غير دروس", "مفيش دروس جديدة" in empty, empty[:300])

    # ---------- هدف إصلاح الأخطاء
    for i in range(3):
        plus._exec("INSERT INTO mistakes(user_id,level,qidx,hits,mastered) VALUES(?,?,?,?,0)",
                   (A, 1, i + 1, 1))
    plus._exec("INSERT INTO mistakes(user_id,level,qidx,hits,mastered) VALUES(?,?,?,?,1)",
               (A, 1, 9, 2))
    check("٣ أخطاء مفتوحة", plus.open_mistakes(A) == 3, plus.open_mistakes(A))

    for i in range(2):
        plus._exec("INSERT INTO px_events(user_id,kind,data,ts) VALUES(?,?,?,?)",
                   (A, "mistake_fixed", "1:%d" % (i + 1),
                    "%s 12:00:00" % td.isoformat()))
    check("صلح ٢ آخر أسبوع", plus.fixed_recently(A, 7) == 2, plus.fixed_recently(A, 7))

    st0 = plus.fix_goal_state(A)
    check("مفيش هدف افتراضي", st0["goal"] == 0, st0)
    check("النص بيطلب هدف", "حدد هدف" in plus.fix_goal_text(A), plus.fix_goal_text(A)[:200])

    ok, msg = plus.set_fix_goal(A, "6")
    check("تحديد هدف ٦", ok is True and plus.fix_goal(A) == 6, msg)
    st1 = plus.fix_goal_state(A)
    check("نسبة ٣٣٪", st1["pct"] == 33, st1)
    check("فاضل ٤", st1["left"] == 4, st1)

    for bad in ("abc", "-1", "200"):
        okb, _m = plus.set_fix_goal(A, bad)
        check("هدف مرفوض: %s" % bad, okb is False, _m)
    check("الهدف متغيرش بالمدخلات الغلط", plus.fix_goal(A) == 6, plus.fix_goal(A))

    txt = plus.fix_goal_text(A)
    check("النص فيه فاضل", "فاضل" in txt and "4" in txt, txt[:400])
    check("النص فيه الأخطاء المفتوحة", "3" in txt, txt[:200])

    ok, msg = plus.set_fix_goal(A, "2")
    txt = plus.fix_goal_text(A)
    check("هدف ٢ اتتم", "خلّصت هدفك" in txt, txt[:400])

    ok, msg = plus.set_fix_goal(A, "0")
    check("إلغاء الهدف", ok is True and plus.fix_goal(A) == 0, msg)

    print()
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات سرعة المنهج وهدف الأخطاء ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
