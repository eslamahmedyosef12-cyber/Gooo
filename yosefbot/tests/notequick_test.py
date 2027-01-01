#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /notequick (ملاحظة على آخر ملف) + /planquick (جلسة على أهم ملف) — يوسف بوت."""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-nq-")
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

    # ---------- ١) مفيش ملف خلص
    check("١ مفيش آخر ملف", plus.last_done_item(plus.load()) is None, plus.last_done_item(plus.load()))
    ok, msg = plus.note_quick("ملاحظة", plus.load())
    check("١ رفض", ok is False and "/did" in msg, msg)

    # ---------- ٢) ملاحظة على آخر ملف
    st = plus.load()
    st.setdefault("items", {})
    st["items"][plus.key("fiqh", "الوضوء")] = {"done": (t - dt.timedelta(days=2)).isoformat(),
                                               "reviews": 0, "next": "", "saved": False}
    st["items"][plus.key("nahw", "المرفوعات")] = {"done": t.isoformat(), "reviews": 0,
                                                  "next": "", "saved": False}
    plus.save(st)
    item = plus.last_done_item(plus.load())
    check("٢ الأحدث", item and item["sid"] == "nahw" and item["title"] == "المرفوعات", item)
    ok, msg = plus.note_quick("الفاعل والمفعول", plus.load())
    check("٢ اتحفظت", ok is True, msg)
    check("٢ النص", "المرفوعات" in msg, msg)
    notes = plus.load().get("notes") or {}
    check("٢ الملاحظة موجودة",
          notes.get(plus.key("nahw", "المرفوعات")) == "الفاعل والمفعول", notes)
    check("٢ مفيش ملاحظة على التاني", plus.key("fiqh", "الوضوء") not in notes, notes)

    # ---------- ٣) نص فاضي مرفوض
    ok, msg = plus.note_quick("   ", plus.load())
    check("٣ رفض الفاضي", ok is False, msg)

    # ---------- ٤) planquick من غير خطة
    top, msg = plus.plan_quick_start(25, plus.load())
    check("٤ مفيش خطة", top is None and "/plan" in msg, msg)
    check("٤ نص", "مفيش ملفات فاضلة" in plus.plan_quick_text(25, plus.load()),
          plus.plan_quick_text(25, plus.load()))

    # ---------- ٥) planquick بيبدأ جلسة على الأهم
    st = plus.load()
    st.setdefault("plan_assigned", {})
    st["plan_assigned"][plus.key("fiqh", "الوضوء")] = t.isoformat()
    st["plan_assigned"][plus.key("fiqh", "الصلاة")] = t.isoformat()
    plus.save(st)
    plus.set_exam("fiqh", (t + dt.timedelta(days=1)).isoformat())
    top, msg = plus.plan_quick_start(20, plus.load())
    check("٥ اختار ملف", top is not None, msg)
    check("٥ الرسالة", "20" in msg and "جلسة" in msg, msg)
    f = plus.focus_state()
    check("٥ الجلسة", f and int(f.get("minutes") or 0) == 20, f)
    check("٥ الملف في الجلسة", f and f.get("sid") == "fiqh", f)
    txt = plus.plan_quick_text(15, plus.load())
    check("٥ نص", "/planorder" in txt, txt)

    # ---------- ٦) الأوامر متسجلة
    for cmd in ("/notequick", "/planquick"):
        res = plus.handle_command(cmd)
        check("أمر %s شغال" % cmd, res is not None and isinstance(res[0], str) and res[0], res)
    res = plus.handle_command("/help")
    h = res[0] if res else ""
    for cmd in ("/notequick", "/planquick"):
        check("الدليل فيه %s" % cmd, cmd in h, h[-200:])

    print()
    if FAILS:
        print("فشل: %d — %s" % (len(FAILS), ", ".join(FAILS)))
        return 1
    print("كل الاختبارات عدّت ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
