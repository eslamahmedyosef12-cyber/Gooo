#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /receipt (إيصال المذاكرة) + /attendeffect (أثر الحضور)."""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="qureo-receipt-")
os.environ["DB_PATH"] = str(Path(TMP) / "t.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"

import db  # noqa: E402
import plus  # noqa: E402

FAILS = []
UID = 8811001


def check(name, cond, extra=""):
    if cond:
        print("  ok  %s" % name)
    else:
        print("  FAIL %s %s" % (name, extra))
        FAILS.append(name)


def main():
    db.init_db()
    plus.ensure()
    db.register_user(UID, "طالب اختبار", "الثالث الثانوي", "الأزهر", "01000000000")
    db.touch_student(UID, "طالب اختبار", "طالب اختبار")

    t = plus.today()
    ys = (t - dt.timedelta(days=1)).isoformat()
    ts = t.isoformat()

    # ١) إيصال فاضي
    txt = plus.study_receipt_text(UID)
    check("إيصال فاضي", "لسه مفيش حاجة مسجلة" in txt, txt[:200])

    # ٢) بيانات النهارده
    for i in range(4):
        plus._exec("INSERT INTO attempts(user_id,level,question,correct,created) "
                   "VALUES(?,?,?,?,?)", (UID, 1, "س%d" % i, 1 if i < 3 else 0, ts + " 10:0%d:00" % i))
    plus._exec("INSERT INTO px_mock(user_id,picked,answers,started,deadline,state,score,total) "
               "VALUES(?,?,?,?,?,?,?,?)",
               (UID, "[]", "{}", ts + " 11:00:00", ts + " 11:10:00", "done", 7, 10))
    plus._exec("INSERT INTO px_focus(user_id,minutes,started,ends,state) VALUES(?,?,?,?,?)",
               (UID, 25, ts + " 09:00:00", ts + " 09:25:00", "done"))
    plus._exec("INSERT INTO mistakes(user_id,level,qidx,hits,mastered,seen_at) VALUES(?,?,?,?,?,?)",
               (UID, 1, 5, 1, 0, ts + " 12:00:00"))
    plus._exec("INSERT OR REPLACE INTO px_daily(user_id,day,picked,answers,xp,done) "
               "VALUES(?,?,?,?,?,?)", (UID, ts, "[]", "[]", 10, ts + " 12:30:00"))

    r = plus.study_receipt(UID, t)
    check("٤ إجابات", r["n"] == 4, r)
    check("دقة ٧٥٪", r["acc"] == 75, r)
    check("محاكاة واحدة", r["mocks"] == 1, r)
    check("٢٥ دقيقة تركيز", r["focus"] == 25, r)
    check("خطأ جديد واحد", r["mis"] == 1, r)
    check("تحدي اليوم خلص", r["daily"] is True, r)

    txt = plus.study_receipt_text(UID)
    check("النص فيه الدقة", "75%" in txt, txt[:400])
    check("النص فيه التركيز", "25" in txt, txt[:400])
    check("النص فيه خلصت التحدي", "خلصته" in txt, txt[:400])

    # ٣) مقارنة بامبارح: امبارح سؤالين بس
    plus._exec("INSERT INTO attempts(user_id,level,question,correct,created) VALUES(?,?,?,?,?)",
               (UID, 1, "ق", 1, ys + " 10:00:00"))
    plus._exec("INSERT INTO attempts(user_id,level,question,correct,created) VALUES(?,?,?,?,?)",
               (UID, 1, "ق٢", 0, ys + " 10:05:00"))
    txt = plus.study_receipt_text(UID)
    check("بيقول أحسن من امبارح", "أحسن من امبارح" in txt, txt[-200:])

    # ٤) أثر الحضور
    plus._ensure_attend()
    plus._exec("INSERT INTO px_attend(session,user_id,at) VALUES(?,?,?)",
               (ts + " 08:00:00.000", UID, ts + " 08:01:00"))
    plus._exec("INSERT INTO px_attend(session,user_id,at) VALUES(?,?,?)",
               ((t - dt.timedelta(days=3)).isoformat() + " 08:00:00.000", UID,
                (t - dt.timedelta(days=3)).isoformat() + " 08:01:00"))
    # يوم غياب: دقة ٣٣٪
    d2 = (t - dt.timedelta(days=2)).isoformat()
    for i in range(3):
        plus._exec("INSERT INTO attempts(user_id,level,question,correct,created) "
                   "VALUES(?,?,?,?,?)", (UID, 1, "غ%d" % i, 1 if i == 0 else 0, d2 + " 19:00:00"))

    a = plus.attend_effect(UID, 30)
    check("حضرت يومين", a["mine"] == 2, a)
    check("أيام حضور فيها إجابات", a["att_days"] == 1, a)
    check("دقة الحضور ٧٥", a["att_acc"] == 75, a)
    # أيام الغياب: امبارح (٢ سؤال، ١ صح) + قبل يومين (٣ سؤال، ١ صح) = ٢ من ٥
    check("دقة الغياب ٤٠", a["not_acc"] == 40, a)
    check("عدد أسئلة الغياب ٥", a["not_n"] == 5, a)
    check("أيام الغياب ٢", a["not_days"] == 2, a)

    txt = plus.attend_effect_text(UID, 30)
    check("النص فيه مقارنة", "أيام الحضور" in txt and "أيام الغياب" in txt, txt[:400])
    check("النص فيه الفرق", "نقطة دقة" in txt, txt[:600])

    # ٥) الأوامر مسجلة
    names = set()
    for h in plus.command_handlers():
        try:
            names.update(h.commands)
        except Exception:  # noqa: BLE001
            pass
    check("أمر receipt مسجل", "receipt" in names, sorted(names)[:5])
    check("أمر attendeffect مسجل", "attendeffect" in names, sorted(names)[:5])
    check("دالة الإيصال موجودة", callable(getattr(plus, "cmd_receipt", None)))
    check("دالة الأثر موجودة", callable(getattr(plus, "cmd_attendeffect", None)))

    if FAILS:
        print("\n%d فشل" % len(FAILS))
        return 1
    print("\nكل اختبارات الإيصال وأثر الحضور ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
