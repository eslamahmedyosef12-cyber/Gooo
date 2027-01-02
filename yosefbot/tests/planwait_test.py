#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /planwait (ملفات لسه ما اتلمستش) + /missreasonmix (أسباب غلطاتك) — يوسف بوت."""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-pw-")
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

    # ---------- ١) خطة فاضية
    check("١ فاضي", plus.plan_wait_rows(plus.load()) == [], plus.plan_wait_rows(plus.load()))
    txt = plus.plan_wait_text(plus.load())
    check("١ نص", "كل ملف في خطتك بدأت فيه" in txt, txt)

    # ---------- ٢) ملفات في الخطة
    st = plus.load()
    st["plan_assigned"] = {
        plus.key("fiqh", "الوضوء"): t.isoformat(),
        plus.key("fiqh", "الصلاة"): (t - dt.timedelta(days=2)).isoformat(),
        plus.key("nahw", "المرفوعات"): t.isoformat(),
    }
    plus.save(st)
    rows = plus.plan_wait_rows(plus.load())
    check("٢ تلاتة", len(rows) == 3, rows)
    check("٢ الأقدم الأول", rows[0]["t"] == "الصلاة", rows)
    check("٢ العمر", rows[0]["age"] == 2, rows)
    txt = plus.plan_wait_text(plus.load())
    check("٢ نص العدد", "منهم <b>3</b> لسه ما اتفتحوش" in txt, txt)
    check("٢ نص فات", "فات من 2 يوم" in txt, txt)
    check("٢ نص أمر", "/plannow" in txt, txt)

    # ---------- ٣) ملف عليه ملاحظة يطلع من القائمة
    st = plus.load()
    st["notes"] = {plus.key("fiqh", "الوضوء"): "الفرق بين الفرض والسنة"}
    plus.save(st)
    rows = plus.plan_wait_rows(plus.load())
    check("٣ تانيين", len(rows) == 2, rows)
    check("٣ الوضوء مش موجود", all(r["t"] != "الوضوء" for r in rows), rows)

    # ---------- ٤) ملف اتراجع يطلع، والخلصان يطلع
    st = plus.load()
    st["notes_reviewed"] = {plus.key("nahw", "المرفوعات"): t.isoformat()}
    st["items"] = {plus.key("fiqh", "الصلاة"): {"done": t.isoformat()}}
    plus.save(st)
    check("٤ فاضي", plus.plan_wait_rows(plus.load()) == [], plus.plan_wait_rows(plus.load()))

    # ---------- ٥) مراجعات مسجلة
    st = plus.load()
    st["notes_reviewed"] = {}
    st["items"] = {plus.key("fiqh", "الصلاة"): {"done": ""},
                   plus.key("nahw", "المرفوعات"): {"reviews": 2}}
    st["plan_assigned"] = {plus.key("nahw", "المرفوعات"): t.isoformat()}
    plus.save(st)
    check("٥ اتراجع فمش مستني", plus.plan_wait_rows(plus.load()) == [],
          plus.plan_wait_rows(plus.load()))

    # ---------- ٦) أسباب الغلطات: مفيش
    b = plus.miss_reason_mix_rows(60, plus.load())
    check("٦ فاضي", b["rows"] == [], b)
    txt = plus.miss_reason_mix_text(60, plus.load())
    check("٦ نص", "مفيش أسباب غلطات" in txt, txt)

    # ---------- ٧) أسباب على مادتين
    st = plus.load()
    st["misses"] = [
        {"d": t.isoformat(), "sid": "fiqh", "why": "مش مركز"},
        {"d": t.isoformat(), "sid": "fiqh", "why": "مش مركز"},
        {"d": t.isoformat(), "sid": "fiqh", "why": "نسيت"},
        {"d": (t - dt.timedelta(days=1)).isoformat(), "sid": "nahw", "why": "مستعجل"},
    ]
    plus.save(st)
    b = plus.miss_reason_mix_rows(60, plus.load())
    rows = b["rows"]
    check("٧ مادتين", len(rows) == 2, rows)
    check("٧ الأول الفقه", rows[0]["sid"] == "fiqh" and rows[0]["total"] == 3, rows)
    check("٧ السبب الأكتر", rows[0]["why"] == "مش مركز" and rows[0]["why_n"] == 2, rows)
    check("٧ التاني", rows[1]["sid"] == "nahw" and rows[1]["total"] == 1, rows)
    txt = plus.miss_reason_mix_text(60, plus.load())
    check("٧ نص الإجمالي", "4</b> غلطة" in txt, txt)
    check("٧ نص متكرر", "السبب متكرر" in txt, txt)

    # ---------- ٨) بره النافذة
    st = plus.load()
    st["misses"] = [{"d": (t - dt.timedelta(days=200)).isoformat(), "sid": "fiqh", "why": "قديم"}]
    plus.save(st)
    check("٨ بره النافذة", plus.miss_reason_mix_rows(60, plus.load())["rows"] == [],
          plus.miss_reason_mix_rows(60, plus.load()))

    # ---------- ٩) الأوامر شغالة
    for cmd in ("/planwait", "/missreasonmix"):
        res = plus.handle_command(cmd)
        check("أمر %s شغال" % cmd, res is not None and isinstance(res[0], str) and res[0], res)
    res = plus.handle_command("/help")
    h = res[0] if res else ""
    for cmd in ("/planwait", "/missreasonmix"):
        check("الدليل فيه %s" % cmd, cmd in h, h[-200:])

    print()
    if FAILS:
        print("فشل: %d — %s" % (len(FAILS), ", ".join(FAILS)))
        return 1
    print("كل الاختبارات عدّت ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
