#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /notesage (أعمار ملاحظاتك) + /journalfit (تأملك مقابل أرقامك) — يوسف بوت."""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-na-")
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
        {"k": "nahw", "n": "النحو", "items": [{"t": "المرفوعات"}]},
    ])
    t = plus.now_local().date()

    # ---------- ١) مفيش ملاحظات
    check("١ فاضي", plus.notes_age_rows(plus.load()) == [], plus.notes_age_rows(plus.load()))
    txt = plus.notes_age_text(plus.load())
    check("١ نص", "مفيش ملاحظات داخلة المراجعة" in txt, txt)

    # ---------- ٢) ملاحظتين بأعمار مختلفة
    st = plus.load()
    st["notes_srs"] = {
        plus.key("fiqh", "الوضوء"): {"last": (t - dt.timedelta(days=40)).isoformat(),
                                     "due": t.isoformat(), "reps": 1},
        plus.key("nahw", "المرفوعات"): {"last": t.isoformat(),
                                        "due": (t + dt.timedelta(days=3)).isoformat(),
                                        "reps": 3},
    }
    plus.save(st)
    rows = plus.notes_age_rows(plus.load())
    check("٢ صفين", len(rows) == 2, rows)
    check("٢ الأقدم الأول", rows[0]["t"] == "الوضوء", rows)
    check("٢ عمر الأقدم", rows[0]["age"] == 40, rows)
    check("٢ مراجعات الأقدم", rows[0]["reps"] == 1, rows)
    check("٢ النهارده", rows[1]["age"] == 0, rows)
    txt = plus.notes_age_text(plus.load())
    check("٢ نص العدد", "منهم <b>1</b> عدّى عليهم ٢١ يوم" in txt, txt)
    check("٢ نص العمر", "من 40 يوم" in txt, txt)
    check("٢ نص النهارده", "راجعتها النهارده" in txt, txt)
    check("٢ نص الأقدم", "أقدم واحدة" in txt, txt)

    # ---------- ٣) ملاحظة من غير تاريخ
    st = plus.load()
    st["notes_srs"][plus.key("fiqh", "الصلاة")] = {"due": t.isoformat(), "reps": 0}
    plus.save(st)
    rows = plus.notes_age_rows(plus.load())
    check("٣ تلاتة", len(rows) == 3, rows)
    check("٣ من غير تاريخ الأول", rows[0]["age"] is None, rows)
    txt = plus.notes_age_text(plus.load())
    check("٣ نص من غير تاريخ", "لسه ما اتراجعتش" in txt, txt)

    # ---------- ٤) تأمل: لسه مكتوبش
    b = plus.journal_fit(plus.load())
    check("٤ الأسبوع", b["cur"] == plus.week_label(), b)
    check("٤ مش مكتوب", b["written"] is False, b)
    check("٤ مفيش أسابيع", b["weeks"] == 0, b)
    txt = plus.journal_fit_text(plus.load())
    check("٤ نص", "لسه ما كتبتش تأمل" in txt, txt)
    check("٤ أمر", "/reflect" in txt, txt)

    # ---------- ٥) تأمل مكتوب وهدف ملفات
    st = plus.load()
    st["journal"] = {plus.week_label(): "أسبوع كويس"}
    st["files_week_goal"] = 4
    st["items"] = {plus.key("fiqh", "الوضوء"): {"done": t.isoformat()}}
    plus.save(st)
    b = plus.journal_fit(plus.load())
    check("٥ مكتوب", b["written"] is True, b)
    check("٥ الأسابيع", b["weeks"] == 1, b)
    check("٥ الهدف", b["goal"] == 4, b)
    check("٥ الخلصان", b["done"] == 1, b)
    txt = plus.journal_fit_text(plus.load())
    check("٥ نص مكتوب", "كتبت تأملك" in txt, txt)
    check("٥ نص الملفات", "<b>1</b> من <b>4</b>" in txt, txt)
    check("٥ نص آخر تأمل", "آخر واحد" in txt, txt)

    # ---------- ٦) مفيش هدف ملفات
    st = plus.load()
    st["files_week_goal"] = 0
    plus.save(st)
    txt = plus.journal_fit_text(plus.load())
    check("٦ نص من غير هدف", "خلصت <b>1</b> ملف" in txt, txt)

    # ---------- ٧) الأوامر شغالة
    for cmd in ("/notesage", "/journalfit"):
        res = plus.handle_command(cmd)
        check("أمر %s شغال" % cmd, res is not None and isinstance(res[0], str) and res[0], res)
    res = plus.handle_command("/help")
    h = res[0] if res else ""
    for cmd in ("/notesage", "/journalfit"):
        check("الدليل فيه %s" % cmd, cmd in h, h[-200:])

    print()
    if FAILS:
        print("فشل: %d — %s" % (len(FAILS), ", ".join(FAILS)))
        return 1
    print("كل الاختبارات عدّت ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
