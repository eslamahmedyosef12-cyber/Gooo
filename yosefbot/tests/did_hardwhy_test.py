#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /did (خلصت ملف + دقايق) + /hardwhy (ليه صعب) — يوسف بوت."""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-dhw-")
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

    # ---------- ١) /did: صيغة غلط
    ok, msg = plus.did_item("الوضوء", "30", plus.load())
    check("did: من غير :: مرفوض", ok is False, msg)
    check("did: الرسالة بتوضح الشكل", "fiqh::" in msg, msg)
    ok, msg = plus.did_item("xxx::الوضوء", "30", plus.load())
    check("did: مادة غلط", ok is False, msg)
    ok, msg = plus.did_item("fiqh::الحج", "30", plus.load())
    check("did: ملف مش موجود", ok is False, msg)
    ok, msg = plus.did_item("fiqh::الوضوء", "كلام", plus.load())
    check("did: دقايق غلط", ok is False, msg)
    ok, msg = plus.did_item("fiqh::الوضوء", "700", plus.load())
    check("did: دقايق كتير", ok is False, msg)

    # ---------- ٢) /did: نجاح بالدقايق
    ok, msg = plus.did_item("fiqh::الوضو", "30", plus.load())
    check("did: نجح", ok is True, msg)
    check("did: الرسالة فيها الملف", "الوضوء" in msg, msg)
    check("did: الرسالة فيها الدقايق", "30" in msg, msg)
    st = plus.load()
    rec = st["items"].get(plus.key("fiqh", "الوضوء")) or {}
    check("did: الملف اتعلّم منتهي", rec.get("done") == today.isoformat(), rec)
    check("did: الدقايق اتسجلت", int(st["minutes_by_day"].get(today.isoformat()) or 0) == 30,
          st["minutes_by_day"])
    check("did: جلسة اتسجلت", len(st.get("sessions_log") or []) == 1, st.get("sessions_log"))
    check("did: فيها الأمر التالي", "/did fiqh::" in msg, msg)

    # ---------- ٣) /did: من غير دقايق
    ok, msg = plus.did_item("fiqh::الصلاة", None, plus.load())
    check("did: من غير دقايق نجح", ok is True, msg)
    st = plus.load()
    check("did: الدقايق ما اتغيرتش", int(st["minutes_by_day"].get(today.isoformat()) or 0) == 30,
          st["minutes_by_day"])

    # ---------- ٤) /hardwhy: مفيش صعب
    txt = plus.hard_why_text(plus.load())
    check("ليه صعب: فيه العنوان", "ليه الملفات دي صعبة" in txt, txt[:200])
    check("ليه صعب: مفيش صعب", "مفيش ملفات متعلّمة صعب" in txt, txt[:300])

    # ---------- ٥) /hardwhy: صعب + أسباب
    st = plus.load()
    st["items"][plus.key("fiqh", "الوضوء")] = {"done": "", "reviews": 0,
                                              "next": "", "saved": False, "hard": True}
    st["misses"] = [{"d": today.isoformat(), "sid": "fiqh", "why": "نسيان"},
                    {"d": today.isoformat(), "sid": "fiqh", "why": "نسيان"},
                    {"d": today.isoformat(), "sid": "fiqh", "why": "استعجال"}]
    plus.save(st)
    txt = plus.hard_why_text(plus.load())
    check("ليه صعب: فيه المادة", "الفقه" in txt, txt[:400])
    check("ليه صعب: فيه عدد الملفات", "1 ملف صعب" in txt, txt[:400])
    check("ليه صعب: فيه الأسباب", "نسيان (2)" in txt, txt[:500])
    check("ليه صعب: فيه السبب التاني", "استعجال (1)" in txt, txt[:500])
    check("ليه صعب: فيه أمر المراجعة", "/hardrev" in txt, txt[-200:])

    # ---------- ٦) /hardwhy: مادة صعبة من غير أسباب
    st = plus.load()
    st["items"][plus.key("fiqh", "الصلاة")] = {"done": "", "reviews": 0,
                                              "next": "", "saved": False, "hard": True}
    plus.save(st)
    txt = plus.hard_why_text(plus.load())
    check("ليه صعب: ٢ ملفات", "2 ملف صعب" in txt, txt[:400])

    # ---------- ٧) الأوامر في الدليل
    names = [c for _, rows in plus.HELP_GROUPS for c, _ in rows]
    check("/did في الدليل", "/did" in names, names[-6:])
    check("/hardwhy في الدليل", "/hardwhy" in names, names[-6:])

    print()
    if FAILS:
        print("FAILED %d: %s" % (len(FAILS), ", ".join(FAILS)))
        return 1
    print("كل الاختبارات عدّت ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
