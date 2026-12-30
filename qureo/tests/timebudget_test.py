#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /timebudget (ميزانية الوقت) + /focuslen (طول جلسة التركيز)."""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="qureo-budget-")
os.environ["DB_PATH"] = str(Path(TMP) / "t.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"

import db  # noqa: E402
import plus  # noqa: E402

FAILS = []
UID = 8812002


def check(name, cond, extra=""):
    if cond:
        print("  ok  %s" % name)
    else:
        print("  FAIL %s %s" % (name, extra))
        FAILS.append(name)


def main():
    db.init_db()
    plus.ensure()
    db.register_user(UID, "طالب ميزانية", "الثالث الثانوي", "الأزهر", "01000000001")
    db.touch_student(UID, "طالب ميزانية", "طالب ميزانية")
    ts = plus.today().isoformat()

    # ١) طالب جديد: مفيش بطاقات ولا أخطاء، بس دروس فاضلة ومحاكاة
    b = plus.time_budget(UID, 60)
    check("مفيش بطاقات مستحقة", b["due"] == 0, b)
    check("مفيش أخطاء مفتوحة", b["open_mis"] == 0, b)
    check("الدروس لسه فاضلة", b["rem"] > 0, b)
    check("الدروس ليها وقت", b["share"].get("lessons", 0) > 0, b["share"])
    txt = plus.time_budget_text(UID, 60)
    check("نص طالب جديد مفهوم", "درس لسه ما فتحتوش" in txt, txt[:300])

    # ٢) بطاقات مستحقة + أخطاء + محاكاة
    plus._exec("INSERT INTO px_srs(user_id,level,qidx,ease,interval_days,reps,due,last) "
               "VALUES(?,?,?,?,?,?,?,?)", (UID, 1, 1, 2.5, 1, 1, ts, ts))
    plus._exec("INSERT INTO px_srs(user_id,level,qidx,ease,interval_days,reps,due,last) "
               "VALUES(?,?,?,?,?,?,?,?)", (UID, 1, 2, 2.5, 1, 1, ts, ts))
    plus._exec("INSERT INTO mistakes(user_id,level,qidx,hits,mastered,seen_at) VALUES(?,?,?,?,?,?)",
               (UID, 1, 7, 2, 0, ts + " 10:00:00"))

    b = plus.time_budget(UID, 60)
    check("بطاقتين مستحقة", b["due"] == 2, b)
    check("خطأ واحد مفتوح", b["open_mis"] == 1, b)
    check("المجموع ٦٠", sum(b["share"].values()) == 60, b["share"])
    check("البطاقات ليها وقت", b["share"].get("srs", 0) > 0, b["share"])
    check("الأخطاء ليها وقت", b["share"].get("mistakes", 0) > 0, b["share"])
    check("المحاكاة ليها وقت", b["share"].get("mock", 0) > 0, b["share"])

    txt = plus.time_budget_text(UID, 60)
    check("النص فيه بطاقة مستحقة", "بطاقة مستحقة" in txt, txt[:400])
    check("النص فيه خطأ مفتوح", "خطأ لسه مفتوح" in txt, txt[:500])
    check("النص فيه المحاكاة", "/mock" in txt, txt[:600])

    # محاكاة اتعملت النهارده → مفيش بند محاكاة
    plus._exec("INSERT INTO px_mock(user_id,picked,answers,started,deadline,state,score,total) "
               "VALUES(?,?,?,?,?,?,?,?)",
               (UID, "[]", "{}", ts + " 09:00:00", ts + " 09:10:00", "done", 8, 10))
    b2 = plus.time_budget(UID, 60)
    check("مفيش محاكاة بعد ما اتعملت", b2["mock_done"] == 1 and b2["share"].get("mock", 0) == 0, b2)

    # ٣) طول جلسة التركيز
    f = plus.focus_len(UID)
    check("مفيش جلسات", f["done"] == 0 and f["canc"] == 0, f)
    txt = plus.focus_len_text(UID)
    check("نص مفيش جلسات", "/focus 25" in txt, txt[:200])

    for mins, state in [(15, "done"), (15, "done"), (15, "done"), (60, "cancelled"),
                        (60, "cancelled"), (60, "cancelled")]:
        plus._exec("INSERT INTO px_focus(user_id,minutes,started,ends,state) VALUES(?,?,?,?,?)",
                   (UID, mins, ts + " 08:00:00", ts + " 09:00:00", state))
    f = plus.focus_len(UID)
    check("٣ خلصت", f["done"] == 3, f)
    check("٣ اتلغت", f["canc"] == 3, f)
    check("نسبة الإلغاء ٥٠", f["cancel_rate"] == 50, f)
    check("الوسيط ١٥", f["median"] == 15, f)
    check("أفضل مدة ١٥", f["best"] and f["best"]["len"] == 15, f)
    check("مجموع الدقايق ٤٥", f["total_min"] == 45, f)

    txt = plus.focus_len_text(UID)
    check("النص فيه أفضل مدة", "بتكمّلها فعلًا" in txt, txt[:500])
    check("النص فيه تحذير الإلغاء", "نسبة الإلغاء عالية" in txt, txt[:700])

    # ٤) الأوامر مسجلة
    names = set()
    for h in plus.command_handlers():
        try:
            names.update(h.commands)
        except Exception:  # noqa: BLE001
            pass
    check("أمر timebudget مسجل", "timebudget" in names)
    check("أمر focuslen مسجل", "focuslen" in names)

    if FAILS:
        print("\n%d فشل" % len(FAILS))
        return 1
    print("\nكل اختبارات ميزانية الوقت وطول الجلسة ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
