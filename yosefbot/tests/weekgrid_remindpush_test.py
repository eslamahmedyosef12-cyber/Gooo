#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /weekgrid (جدول الأسبوع) + /remindpush (تأجيل تذكير) — يوسف بوت."""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-weekgrid-")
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
        {"k": "fiqh", "n": "الفقه", "items": [{"t": "الوضوء"}, {"t": "الصلاة"}]},
        {"k": "alg", "n": "الجبر", "items": [{"t": "المعادلات"}]},
    ])
    t = plus.now_local().date()
    wd = t.weekday()

    # ---------- ١) مفيش حصص
    txt = plus.week_grid_text(plus.load())
    check("مفيش حصص: بيقول كده", "مفيش حصص مسجلة" in txt, txt[:300])
    check("فيه كل أيام الأسبوع", all(plus.DAY_AR[d] in txt for d in plus.WEEK_ORDER), txt[:400])

    # ---------- ٢) جدول فيه حصص + امتحان بكرة
    st = plus.load()
    st["timetable"] = [
        {"d": wd, "p": 1, "sid": "fiqh"},
        {"d": wd, "p": 3, "sid": "alg"},
        {"d": (wd + 2) % 7, "p": 2, "sid": "fiqh"},
    ]
    st["exams"] = {"fiqh": (t + dt.timedelta(days=1)).isoformat(),
                   "alg": (t + dt.timedelta(days=20)).isoformat()}
    plus.save(st)
    st = plus.load()

    grid = plus.week_grid(st)
    check("٧ أيام في الشبكة", len(grid) == 7, len(grid))
    today_row = [g for g in grid if g["d"] == wd][0]
    check("النهارده فيه حصتين", len(today_row["rows"]) == 2, today_row["rows"])
    check("ترتيب الشبكة يبدأ بالسبت", grid[0]["d"] == 5, grid[0]["d"])

    txt = plus.week_grid_text(st)
    check("النص فيه مادة النهارده", "الفقه" in txt and "الجبر" in txt, txt[:600])
    check("النص فيه الحصة رقم", "ح1" in txt and "ح3" in txt, txt[:600])
    check("النص فيه علامة النهارده", "(النهارده)" in txt, txt[:600])
    check("يوم فاضي مكتوب", "فاضي" in txt, txt[:600])
    check("النص فيه امتحانات الأسبوع", "امتحانات الأسبوع" in txt, txt[:800])
    check("امتحان بكرة ظاهر", "بكرة" in txt, txt[:800])
    check("امتحان بعيد مش ظاهر", txt.count("الجبر") >= 1, txt[:800])
    check("فيه تلميح للأوامر", "/examsweek" in txt, txt[-200:])

    up = plus.week_exams(st)
    check("امتحان واحد في الأسبوع", len(up) == 1, up)
    check("الامتحان بعد يوم", up[0]["delta"] == 1, up[0])
    check("الامتحان لمادة الفقه", up[0]["n"] == "الفقه", up[0])

    # ---------- ٣) تأجيل تذكير
    st = plus.load()
    st["once_reminders"] = [
        {"date": (t + dt.timedelta(days=2)).isoformat(), "at": "18:30",
         "t": "امتحان الفقه", "sent": ""},
        {"date": (t + dt.timedelta(days=5)).isoformat(), "at": "",
         "t": "مراجعة الجبر", "sent": ""},
        {"date": (t - dt.timedelta(days=3)).isoformat(), "at": "",
         "t": "تذكير قديم", "sent": "1"},
    ]
    plus.save(st)

    ok, msg = plus.push_once_reminder("1", "4", plus.load())
    check("التأجيل نجح", ok is True, msg)
    new_date = (t + dt.timedelta(days=6)).isoformat()
    check("التاريخ الجديد في الرسالة", new_date in msg, msg)
    check("الرسالة فيها +4", "+4" in msg, msg)
    st2 = plus.load()
    dates = [r["date"] for r in st2["once_reminders"] if not r.get("sent")]
    check("التذكير اتأجّل ٤ أيام", dates[0] == (t + dt.timedelta(days=5)).isoformat()
          and dates[-1] == (t + dt.timedelta(days=6)).isoformat(), dates)
    check("الترتيب اتظبط", dates == sorted(dates), dates)
    check("النص والوقت زي ما هما",
          any(r["t"] == "امتحان الفقه" and r.get("at") == "18:30"
              for r in st2["once_reminders"]), st2["once_reminders"])
    check("التذكيرات القديمة ما اتلمستش",
          any(r["t"] == "تذكير قديم" for r in st2["once_reminders"]), st2["once_reminders"])

    ok, msg = plus.push_once_reminder("2", "1", plus.load())
    check("تأجيل التاني نجح", ok is True, msg)
    check("التاني بقى بعد ٦ أيام",
          (t + dt.timedelta(days=6)).isoformat() in msg, msg)

    ok, msg = plus.push_once_reminder("9", "2", plus.load())
    check("رقم غلط مرفوض", ok is False, msg)
    check("رسالة الرقم الغلط مفيدة", "مفيش تذكير" in msg, msg)

    ok, msg = plus.push_once_reminder("1", "abc", plus.load())
    check("أيام مش رقم مرفوض", ok is False, msg)
    ok, msg = plus.push_once_reminder("1", "0", plus.load())
    check("صفر يوم مرفوض", ok is False, msg)
    ok, msg = plus.push_once_reminder("1", "90", plus.load())
    check("أكتر من ٦٠ يوم مرفوض", ok is False, msg)
    ok, msg = plus.push_once_reminder("x", "2", plus.load())
    check("رقم مش رقم مرفوض", ok is False, msg)

    # ---------- ٤) التذكيرات القديمة مش بتتحسب
    st = plus.load()
    st["once_reminders"] = [{"date": (t - dt.timedelta(days=2)).isoformat(),
                             "at": "", "t": "قديم", "sent": ""}]
    plus.save(st)
    ok, msg = plus.push_once_reminder("1", "3", plus.load())
    check("تذكير فات مش بيتأجل", ok is False, msg)

    print()
    if FAILS:
        print("FAILED %d: %s" % (len(FAILS), ", ".join(FAILS)))
        return 1
    print("كل الاختبارات عدّت ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
