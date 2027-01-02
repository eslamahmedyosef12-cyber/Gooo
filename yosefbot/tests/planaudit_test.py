#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /planaudit (تدقيق الخطة) + /intentfit (نيتك مقابل الأرقام) — يوسف بوت."""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-pa-")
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
        {"k": "fiqh", "n": "الفقه", "items": [{"t": "الوضوء"}, {"t": "الصلاة"}, {"t": "الزكاة"}]},
        {"k": "nahw", "n": "النحو", "items": [{"t": "المرفوعات"}]},
    ])
    t = plus.now_local().date()

    # ---------- ١) خطة فاضية
    a = plus.plan_audit(plus.load())
    check("١ صفر", a["total"] == 0, a)
    txt = plus.plan_audit_text(plus.load())
    check("١ نص", "الخطة فاضية" in txt, txt)

    # ---------- ٢) خطة نضيفة
    st = plus.load()
    st["plan_assigned"] = {"fiqh::الوضوء": (t + dt.timedelta(days=1)).isoformat()}
    plus.save(st)
    a = plus.plan_audit(plus.load())
    check("٢ جاي", a["ahead"] == 1, a)
    check("٢ مفيش متأخر", a["overdue"] == [], a)
    check("٢ مفيش مشاكل", a["orphan"] == [], a)
    txt = plus.plan_audit_text(plus.load())
    check("٢ نص نضيف", "الخطة نضيفة" in txt, txt)

    # ---------- ٣) متأخر + خلص + مش موجود
    st = plus.load()
    st["plan_assigned"] = {
        "fiqh::الوضوء": (t - dt.timedelta(days=2)).isoformat(),   # متأخر
        "fiqh::الصلاة": (t - dt.timedelta(days=1)).isoformat(),   # خلص ولسه في الخطة
        "fiqh::ملف مش موجود": t.isoformat(),                      # مش في المادة
        "xx::حاجة": t.isoformat(),                                 # مادة مش موجودة
        "nahw::المرفوعات": (t + dt.timedelta(days=2)).isoformat(),  # جاي
    }
    st["items"] = {plus.key("fiqh", "الصلاة"): {"done": t.isoformat()}}
    plus.save(st)
    a = plus.plan_audit(plus.load())
    check("٣ الإجمالي", a["total"] == 5, a)
    check("٣ متأخر واحد", len(a["overdue"]) == 1, a["overdue"])
    check("٣ أيام التأخير", a["overdue"][0]["late"] == 2, a["overdue"])
    check("٣ الخلصان", len(a["done_left"]) == 1, a["done_left"])
    check("٣ المشاكل", len(a["orphan"]) == 2, a["orphan"])
    check("٣ الجاي", a["ahead"] == 1, a)
    txt = plus.plan_audit_text(plus.load())
    check("٣ نص متأخر", "فات من 2 يوم" in txt, txt)
    check("٣ نص خلص", "خلصوا ولسه في الخطة" in txt, txt)
    check("٣ نص مشاكل", "مشاكل لازم تتشال" in txt, txt)
    check("٣ نص أمر", "/planmove" in txt, txt)

    # ---------- ٤) تاريخ مبوّظ
    st = plus.load()
    st["plan_assigned"] = {"nahw::المرفوعات": "مش تاريخ"}
    plus.save(st)
    a = plus.plan_audit(plus.load())
    check("٤ تاريخ مبوّظ", len(a["orphan"]) == 1, a["orphan"])
    check("٤ السبب", a["orphan"][0]["why"] == "تاريخ مبوّظ", a["orphan"])

    # ---------- ٥) نية الأسبوع: مفيش حاجة
    b = plus.intent_fit(plus.load())
    check("٥ مفيش نية", b["intent"] == "", b)
    check("٥ مفيش هدف", b["goal"] == 0, b)
    txt = plus.intent_fit_text(plus.load())
    check("٥ نص", "لسه مفيش نية" in txt, txt)

    # ---------- ٦) نية وهدف
    st = plus.load()
    st["plan_assigned"] = {}
    st["week_intent"] = "أخلص ٣ ملفات"
    st["files_week_goal"] = 4
    plus.save(st)
    b = plus.intent_fit(plus.load())
    check("٦ النية", b["intent"] == "أخلص ٣ ملفات", b)
    check("٦ الهدف", b["goal"] == 4, b)
    txt = plus.intent_fit_text(plus.load())
    check("٦ نص النية", "أخلص ٣ ملفات" in txt, txt)
    check("٦ نص الهدف", "هدف الملفات" in txt, txt)

    # ---------- ٧) ملف خلص النهارده
    st = plus.load()
    st["items"] = {plus.key("fiqh", "الوضوء"): {"done": t.isoformat()}}
    plus.save(st)
    b = plus.intent_fit(plus.load())
    check("٧ خلصت واحد", b["done"] == 1, b)
    check("٧ فاضل", b["need"] == 3, b)
    txt = plus.intent_fit_text(plus.load())
    check("٧ نص فاضل", "فاضل <b>3</b> ملف" in txt, txt)

    # ---------- ٨) الهدف اتحقق
    st = plus.load()
    st["items"] = {plus.key("fiqh", tl): {"done": t.isoformat()}
                   for tl in ("الوضوء", "الصلاة", "الزكاة")}
    plus.save(st)
    b = plus.intent_fit(plus.load())
    check("٨ التلاتة", b["done"] == 3, b)
    check("٨ فاضل واحد", b["need"] == 1, b)
    st = plus.load()
    st["files_week_goal"] = 3
    plus.save(st)
    txt = plus.intent_fit_text(plus.load())
    check("٨ نص اتحقق", "الهدف اتحقق" in txt, txt)

    # ---------- ٩) الأوامر شغالة
    for cmd in ("/planaudit", "/intentfit"):
        res = plus.handle_command(cmd)
        check("أمر %s شغال" % cmd, res is not None and isinstance(res[0], str) and res[0], res)
    res = plus.handle_command("/help")
    h = res[0] if res else ""
    for cmd in ("/planaudit", "/intentfit"):
        check("الدليل فيه %s" % cmd, cmd in h, h[-200:])

    print()
    if FAILS:
        print("فشل: %d — %s" % (len(FAILS), ", ".join(FAILS)))
        return 1
    print("كل الاختبارات عدّت ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
