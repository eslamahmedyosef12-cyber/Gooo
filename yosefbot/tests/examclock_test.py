#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /examclock و /subjectlog في البوت الخاص."""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-ec-")
os.environ["DATA_DIR"] = TMP
os.environ["YOSEF_BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["OWNER_ID"] = "7664967160"
os.environ["RATE_MAX"] = "100000"

import plus  # noqa: E402

FAILS = []


def check(name, cond, extra=""):
    if cond:
        print("  ok  %s" % name)
    else:
        print("  FAIL %s %s" % (name, extra))
        FAILS.append(name)


def main():
    plus.update_sections([
        {"k": "fiqh", "n": "الفقه", "items": [{"t": "الوضوء"}]},
        {"k": "alg", "n": "الجبر", "items": [{"t": "المعادلات"}]},
    ])
    d0 = dt.date.fromisoformat(plus.today())

    txt = plus.exam_clock_text()
    check("من غير امتحان بيقول", "مفيش امتحان" in txt, txt[:140])

    st = plus.load()
    st["exams"]["fiqh"] = (d0 + dt.timedelta(days=2)).isoformat()
    plus.save(st)
    txt = plus.exam_clock_text()
    check("بيطلب وقت", "مسجلش وقت" in txt, txt[:200])

    st = plus.load()
    st["exam_info"]["fiqh"] = {"time": "09:00", "place": "قاعة 3"}
    plus.save(st)
    d = plus.exam_clock()
    check("حسب الصحيان", d["wake"] == "07:00", d)
    check("حسب الخروج", d["leave"] == "08:15", d)
    check("حسب الوصول", d["arrive"] == "08:30", d)
    check("فاضل يومين", d["days"] == 2, d)
    txt = plus.exam_clock_text()
    check("النص فيه الصحيان", "07:00" in txt, txt[:300])
    check("النص فيه المكان", "قاعة 3" in txt, txt[:200])

    # وقت بدري (بعد نص الليل)
    st = plus.load()
    st["exam_info"]["alg"] = {"time": "00:30"}
    st["exams"]["alg"] = (d0 + dt.timedelta(days=5)).isoformat()
    plus.save(st)
    d2 = plus.exam_clock("alg")
    check("وقت بعد نص الليل", d2["leave"] == "23:45", d2)
    check("الصحيان 22:30", d2["wake"] == "22:30", d2)

    # سجل المواد
    txt = plus.subject_log_text(plus.load())
    check("من غير بيانات بيقول", "مفيش نتايج" in txt, txt[:160])

    st = plus.load()
    st["exam_results"]["fiqh"] = [{"d": plus.today(), "s": 16, "m": 20}]
    st["exam_feel"]["fiqh"] = {"f": "hard", "d": plus.today()}
    plus.save(st)
    plus.add_grade("alg", "12/20", name="اختبار", st=plus.load())

    rows = plus.subject_log(plus.load())
    check("فيه صف الفقه", any(r["sid"] == "fiqh" for r in rows), rows)
    f = [r for r in rows if r["sid"] == "fiqh"][0]
    check("متوسط الفقه 80", int(round(f["avg"])) == 80, f)
    check("إحساس الفقه", f["feel"] == "hard", f)
    check("فيه صف الجبر", any(r["sid"] == "alg" for r in rows), rows)
    txt = plus.subject_log_text(plus.load())
    check("النص فيه الفقه", "الفقه" in txt, txt[:300])
    check("النص فيه الإحساس", "صعب" in txt, txt[:400])

    res = plus.handle_command("/examclock")
    check("أمر الساعة شغال", bool(res and res[0]), (res[0][:60] if res else ""))
    res2 = plus.handle_command("/subjectlog")
    check("أمر السجل شغال", bool(res2 and res2[0]), (res2[0][:60] if res2 else ""))

    if FAILS:
        print("\n%d فشل" % len(FAILS))
        return 1
    print("\nكل اختبارات ساعة الامتحان وسجل المواد ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
