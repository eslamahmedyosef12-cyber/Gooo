#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /streaks (كل السلاسل) + /hardwins (بقى سهل) — يوسف بوت."""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-shr-")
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
    ])
    today = plus.now_local().date()

    # ---------- ١) السلاسل: طالب جديد
    txt = plus.streaks_text(plus.load())
    check("سلاسل: فيه العنوان", "كل سلاسلك" in txt, txt[:200])
    check("سلاسل: فيه سلسلة المراجعة", "سلسلة المراجعة" in txt, txt[:400])
    check("سلاسل: فيه سلسلة التركيز", "سلسلة التركيز" in txt, txt[:500])
    check("سلاسل: فيه عدد السلاسل", "سلاسل شغالة:" in txt, txt[-300:])

    # ---------- ٢) السلاسل: نشاط
    st = plus.load()
    st["minutes_by_day"] = {today.isoformat(): 40,
                            (today - dt.timedelta(days=1)).isoformat(): 30}
    st["notes_srs"] = {plus.key("fiqh", "الوضوء"): {"due": today.isoformat(), "reps": 1,
                                                    "last": today.isoformat()}}
    plus.save(st)
    txt = plus.streaks_text(plus.load())
    check("سلاسل: التركيز ٢", "سلسلة التركيز — <b>2</b>" in txt, txt[:600])
    check("سلاسل: المراجعة ١", "سلسلة المراجعة — <b>1</b>" in txt, txt[:500])

    # ---------- ٣) بقى سهل: مفيش سجل
    txt = plus.hard_wins_text(30, plus.load())
    check("سهل: فيه العنوان", "ملفات بقيت سهلة" in txt, txt[:200])
    check("سهل: مفيش سجل", "لسه ما شلتش" in txt, txt[:300])

    # ---------- ٤) بقى سهل: علامة اتشالت
    st = plus.load()
    st["items"] = {plus.key("fiqh", "الوضوء"): {"done": "", "reviews": 0,
                                               "next": "", "saved": False}}
    plus.save(st)
    on = plus.toggle_hard("fiqh", "الوضوء", plus.load())
    check("العلم اتعلّم صعب", on is True, on)
    off = plus.toggle_hard("fiqh", "الوضوء", plus.load())
    check("العلم اتشال", off is False, off)
    st = plus.load()
    log = st.get("hard_log") or []
    check("السجل فيه ٢ حركات", len(log) == 2, log)
    check("السجل فيه تشال", any(not x.get("on") for x in log), log)
    rows = plus.hard_wins_rows(30, plus.load())
    check("صف واحد بقى سهل", len(rows) == 1, rows)
    check("اسم الملف صح", rows[0]["t"] == "الوضوء", rows[0])
    txt = plus.hard_wins_text(30, plus.load())
    check("سهل: فيه العدد", "شلت علامة الصعب عن <b>1</b> ملف" in txt, txt[:400])
    check("سهل: فيه الاسم", "الوضوء" in txt, txt[:500])
    check("سهل: فيه الفاضل", "فاضل صعب:" in txt, txt[-300:])

    # ---------- ٥) بقى سهل: نافذة الأيام
    st = plus.load()
    st["hard_log"] = [{"k": plus.key("fiqh", "الصلاة"),
                       "d": (today - dt.timedelta(days=90)).isoformat(), "on": False}]
    plus.save(st)
    txt = plus.hard_wins_text(30, plus.load())
    check("سهل: القديم برّه النافذة", "لسه ما شلتش" in txt, txt[:300])

    # ---------- ٦) الأوامر في الدليل
    names = [c for _, rows in plus.HELP_GROUPS for c, _ in rows]
    check("/streaks في الدليل", "/streaks" in names, names[-6:])
    check("/hardwins في الدليل", "/hardwins" in names, names[-6:])

    print()
    if FAILS:
        print("FAILED %d: %s" % (len(FAILS), ", ".join(FAILS)))
        return 1
    print("كل الاختبارات عدّت ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
