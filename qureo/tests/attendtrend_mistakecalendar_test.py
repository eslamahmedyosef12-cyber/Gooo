#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /attendtrend (حضورك أسبوع بأسبوع) + /mistakecalendar (غلطاتك أسبوع بأسبوع) — كوريو.

    python tests/attendtrend_mistakecalendar_test.py
"""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
TMP = tempfile.mkdtemp(prefix="qureo-atm-")
os.environ["DB_PATH"] = str(Path(TMP) / "atm.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["ADMIN_IDS"] = "777"
os.environ["CERT_DIR"] = str(Path(TMP) / "certs")

import db  # noqa: E402
import plus  # noqa: E402

FAILS = []
U = 371101
U2 = 371102


def check(name, cond, extra=""):
    if cond:
        print("  ok  %s" % name)
    else:
        print("  FAIL %s %s" % (name, extra))
        FAILS.append(name)


def main():
    db.init_db()
    plus.ensure()
    for uid, name in ((U, "يوسف"), (U2, "سارة")):
        db.register_user(uid, name, "تالتة ثانوي", "معهد", "01000000001")
        db.touch_student(uid, name, name)
    t = plus.today()
    this_mon = t - dt.timedelta(days=t.weekday())

    # ---------- ١) حضور: مفيش حصص
    txt = plus.attend_trend_text(U, 6)
    check("حضور: فيه العنوان", "حضورك أسبوع بأسبوع" in txt, txt[:200])
    check("حضور: مفيش حصص", "مفيش حصص مسجلة" in txt, txt[:300])

    # ---------- ٢) حضور: ٣ أسابيع
    plus._ensure_attend()
    # الأسبوع الحالي: حصتين، حضر واحدة
    s1 = "%s 10:00:00.000" % t.isoformat()
    plus._exec("INSERT INTO px_attend(session,user_id,at) VALUES(?,?,?)", (s1, U, s1[:19]))
    s2 = "%s 17:00:00.000" % t.isoformat()
    plus._exec("INSERT INTO px_attend(session,user_id,at) VALUES(?,?,?)", (s2, U2, s2[:19]))
    # الأسبوع اللي فات: حصة واحدة حضرها
    last_week = this_mon - dt.timedelta(days=4)
    s3 = "%s 10:00:00.000" % last_week.isoformat()
    plus._exec("INSERT INTO px_attend(session,user_id,at) VALUES(?,?,?)", (s3, U, s3[:19]))
    rows = plus.attend_trend(U, 6)
    check("حضور: ٦ أسابيع", len(rows) == 6, len(rows))
    cur = [r for r in rows if r["start"] == this_mon.isoformat()][0]
    check("حضور: الأسبوع الحالي ١ من ٢", cur["came"] == 1 and cur["total"] == 2, cur)
    check("حضور: نسبة 50%", cur["pct"] == 50, cur)
    prev = [r for r in rows if r["start"] == (this_mon - dt.timedelta(days=7)).isoformat()][0]
    check("حضور: الأسبوع اللي فات ١ من ١", prev["came"] == 1 and prev["total"] == 1, prev)
    txt = plus.attend_trend_text(U, 6)
    check("حضور: فيه نسبة", "50%" in txt, txt[:500])
    check("حضور: فيه المتوسط", "متوسطك" in txt, txt[:600])
    check("حضور: فيه أمر الكشف", "/attendfile" in txt, txt[-200:])
    check("حضور: ٢ أسابيع", len(plus.attend_trend(U, 2)) == 2, len(plus.attend_trend(U, 2)))

    # ---------- ٣) غلطات: مفيش بيانات
    txt = plus.mistake_calendar_text(U, 6)
    check("غلطات: فيه العنوان", "غلطاتك أسبوع بأسبوع" in txt, txt[:200])
    check("غلطات: مفيش غلطات", "مفيش غلطات مسجلة" in txt, txt[:300])

    # ---------- ٤) غلطات: جديدة واتقفلت
    plus._exec("INSERT OR REPLACE INTO mistakes(user_id,level,qidx,hits,mastered,seen_at) "
               "VALUES(?,?,?,?,?,?)", (U, 3, 1, 1, 0, t.isoformat()))
    plus._exec("INSERT OR REPLACE INTO mistakes(user_id,level,qidx,hits,mastered,seen_at) "
               "VALUES(?,?,?,?,?,?)", (U, 3, 2, 1, 0, t.isoformat()))
    plus.note_event(U, "mistake_fixed", "3:1")
    plus._exec("UPDATE px_events SET ts=? WHERE user_id=? AND kind='mistake_fixed'",
               ("%s 09:00:00" % t.isoformat(), U))
    rows = plus.mistake_calendar(U, 6)
    cur = rows[-1]
    check("غلطات: الأسبوع الحالي جديد ٢", cur["new"] == 2, cur)
    check("غلطات: الأسبوع الحالي مقفول ١", cur["fixed"] == 1, cur)
    check("غلطات: الصافي ١", cur["net"] == 1, cur)
    txt = plus.mistake_calendar_text(U, 6)
    check("غلطات: فيه جديدة", "جديدة <b>2</b>" in txt, txt[:600])
    check("غلطات: فيه اتقفلت", "اتقفلت <b>1</b>" in txt, txt[:600])
    check("غلطات: تحذير الفتح أسرع", "بتفتح غلطات أسرع" in txt, txt[:800])
    check("غلطات: فيه أمر mistakerate", "/mistakerate" in txt, txt[-200:])

    # ---------- ٥) غلطات: القفل أسرع
    plus.note_event(U, "mistake_fixed", "3:2")
    plus.note_event(U, "mistake_fixed", "3:3")
    plus._exec("UPDATE px_events SET ts=? WHERE user_id=? AND kind='mistake_fixed'",
               ("%s 10:00:00" % t.isoformat(), U))
    txt = plus.mistake_calendar_text(U, 6)
    check("غلطات: رسالة القفل الأسرع", "بتقفل أسرع" in txt, txt[:800])

    # ---------- ٦) الأوامر متسجلة
    cbs = [getattr(h, "callback", None) for h in plus.command_handlers()]
    check("أمر attendtrend متسجل", plus.cmd_attendtrend in cbs, "")
    check("أمر mistakecalendar متسجل", plus.cmd_mistakecalendar in cbs, "")

    print()
    if FAILS:
        print("FAILED %d: %s" % (len(FAILS), ", ".join(FAILS)))
        return 1
    print("كل الاختبارات عدّت ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
