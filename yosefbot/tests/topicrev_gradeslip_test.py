#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /topicrev + /topicrevdone (مراجعة المواضيع) + /gradeslip (كشف الدرجات كملف) — يوسف بوت."""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-trg-")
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
    today = plus.now_local().date()

    # ---------- ١) مفيش مواضيع
    txt = plus.topic_rev_text(7, plus.load())
    check("مفيش مواضيع: رسالة", "مفيش مواضيع مسجلة" in txt, txt[:200])

    # ---------- ٢) موضوع ضعيف داخل القائمة
    plus.add_topic("fiqh", "الوضوء", 2, st=plus.load())
    rows = plus.topic_rev_rows(7, plus.load())
    check("الموضوع الضعيف ظاهر", len(rows) == 1 and rows[0]["title"] == "الوضوء", rows)
    check("متعلّم ضعيف", rows[0]["weak"] is True, rows)
    txt = plus.topic_rev_text(7, plus.load())
    check("فيه العنوان", "مواضيع محتاجة مراجعة" in txt, txt[:200])
    check("فيه سبب الضعف", "ثقة ضعيفة" in txt, txt[:400])
    check("فيه إنه ما اتراجعش", "لسه ما راجعتهاش" in txt, txt[:400])

    # ---------- ٣) موضوع قوي جديد مش في القائمة
    plus.add_topic("nahw", "المرفوعات", 4, st=plus.load())
    rows = plus.topic_rev_rows(7, plus.load())
    check("القوي الجديد مش مستحق", [r["title"] for r in rows] == ["الوضوء"], rows)

    # ---------- ٤) موضوع قوي قديم بقى مستحق
    st = plus.load()
    st["topics"]["nahw"]["المرفوعات"] = {"c": 4,
                                         "d": (today - dt.timedelta(days=20)).isoformat()}
    plus.save(st)
    rows = plus.topic_rev_rows(7, plus.load())
    check("القديم بقى مستحق", "المرفوعات" in [r["title"] for r in rows], rows)
    check("القديم مش ضعيف", [r for r in rows if r["title"] == "المرفوعات"][0]["weak"] is False, rows)

    # ---------- ٥) تسجيل مراجعة
    ok, msg = plus.topic_rev_done("fiqh::الوضوء", plus.load())
    check("المراجعة اتسجلت", ok is True, msg)
    check("الرسالة فيها الموضوع", "الوضوء" in msg, msg)
    st = plus.load()
    check("التاريخ اتسجل", (st.get("topic_review") or {}).get("fiqh::الوضوء") == today.isoformat(),
          st.get("topic_review"))
    rows = plus.topic_rev_rows(7, plus.load())
    check("الوضوء خرج من القائمة", "الوضوء" not in [r["title"] for r in rows], rows)

    # ---------- ٦) أخطاء التسجيل
    ok, msg = plus.topic_rev_done("الوضوء", plus.load())
    check("من غير :: مرفوض", ok is False, msg)
    check("الرسالة بتوضح الشكل", "fiqh::" in msg, msg)
    ok, msg = plus.topic_rev_done("xxx::الوضوء", plus.load())
    check("مادة غلط مرفوضة", ok is False, msg)
    ok, msg = plus.topic_rev_done("fiqh::الحج", plus.load())
    check("موضوع مش موجود مرفوض", ok is False, msg)
    ok, msg = plus.topic_rev_done("fiqh::الوضو", plus.load())
    check("اسم ناقص اتطابق", ok is True, msg)

    # ---------- ٧) كشف الدرجات
    txt = plus.grade_slip_text(plus.load())
    check("مفيش درجات: رسالة", "مفيش درجات مسجلة" in txt, txt[:200])
    check("مفيش درجات: توجيه", "/grade" in txt, txt[:300])

    ok, msg = plus.add_grade("fiqh", "18/20", "اختبار ١", st=plus.load())
    check("درجة اتسجلت", ok is True, msg)
    ok, msg = plus.add_grade("fiqh", "9/10", "اختبار ٢", st=plus.load())
    check("درجة تانية اتسجلت", ok is True, msg)
    plus.set_target("fiqh", 95, st=plus.load())
    txt = plus.grade_slip_text(plus.load())
    check("فيه العنوان", "كشف درجاتي" in txt, txt[:200])
    check("فيه المادة", "الفقه" in txt, txt[:400])
    check("فيه الدرجة الأولى", "18/20 (90%)" in txt, txt[:500])
    check("فيه الدرجة التانية", "9/10 (90%)" in txt, txt[:500])
    check("فيه المعدل", "المعدل: 90%" in txt, txt[:600])
    check("فيه الهدف والفاضل", "هدفك 95% — فاضل 5 نقطة" in txt, txt[:700])
    check("فيه التاريخ", today.isoformat() in txt, txt[:400])

    plus.set_target("fiqh", 80, st=plus.load())
    txt = plus.grade_slip_text(plus.load())
    check("فوق الهدف", "إنت فوقه" in txt, txt[:700])

    # ---------- ٨) الأوامر في الدليل والماركر في bot.py
    names = [c for _, rows in plus.HELP_GROUPS for c, _ in rows]
    check("/topicrev في الدليل", "/topicrev" in names, names[-6:])
    check("/topicrevdone في الدليل", "/topicrevdone" in names, names[-6:])
    check("/gradeslip في الدليل", "/gradeslip" in names, names[-6:])
    bot_src = (HERE / "bot.py").read_text(encoding="utf-8")
    check("ماركر gradeslip في bot.py", 'doc == "gradeslip"' in bot_src, "")
    check("bot.py بيستخدم grade_slip_text", "plus.grade_slip_text()" in bot_src, "")

    print()
    if FAILS:
        print("FAILED %d: %s" % (len(FAILS), ", ".join(FAILS)))
        return 1
    print("كل الاختبارات عدّت ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
