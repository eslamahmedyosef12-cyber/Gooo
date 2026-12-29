#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /targetreview و /examagenda في البوت الخاص."""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-tr-")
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
    d0 = dt.date.fromisoformat(plus.today())

    txt = plus.target_review_text(plus.load())
    check("من غير حاجة بيقول", "مفيش مواد" in txt, txt[:140])

    plus.add_grade("fiqh", "15/20", name="اختبار", st=plus.load())
    rows, changed = plus.target_review(plus.load())
    check("درجة واحدة مش كفاية", any(r["why"] == "محتاج درجتين على الأقل" for r in rows), rows)

    plus.add_grade("fiqh", "16/20", name="اختبار", st=plus.load())
    rows, _ = plus.target_review(plus.load())
    f = [r for r in rows if r["sid"] == "fiqh"][0]
    check("اقترح هدف", f["suggest"] is not None, f)
    check("الاقتراح فوق المتوسط", f["suggest"] > int(round(f["cur"])), f)
    check("مفيش هدف قديم", f["old"] is None, f)

    st = plus.load()
    st.setdefault("targets", {})["fiqh"] = 60
    plus.save(st)
    txt = plus.target_review_text(plus.load())
    check("بيقول هدفك القديم", "هدفك 60" in txt, txt[:300])
    check("بيطلب apply", "/targetreview apply" in txt, txt[:300])

    rows, changed = plus.target_review(plus.load(), apply=True)
    check("اتطبق هدف واحد", changed == 1, changed)
    st = plus.load()
    check("الهدف الجديد اتخزن", int(st["targets"]["fiqh"]) == f["suggest"],
          st.get("targets"))
    txt = plus.target_review_text(plus.load(), apply=True)
    check("بعد التطبيق بقى مظبوط", "مظبوط" in txt, txt[:200])

    res = plus.exam_agenda_text("xxx")
    check("مادة غلط مرفوضة", "مش موجودة" in res, res[:120])

    st = plus.load()
    st["exams"]["fiqh"] = (d0 + dt.timedelta(days=3)).isoformat()
    st["plan_assigned"][plus.key("fiqh", "الصلاة")] = (d0 - dt.timedelta(days=2)).isoformat()
    st["notes"]["fiqh::الوضوء"] = "ملاحظة"
    st["notes_srs"]["fiqh::الوضوء"] = {"due": (d0 - dt.timedelta(days=1)).isoformat(),
                                       "reps": 1, "last": d0.isoformat()}
    st["doubts"].append({"d": plus.today(), "sid": "fiqh", "q": "سؤال", "done": ""})
    plus.save(st)

    d, err = plus.exam_agenda("fiqh", plus.load())
    check("فيه ملف متأخر", bool(d) and d["file"] is not None, d)
    check("فيه بطاقة مستحقة", bool(d) and d["cards"] == 1, d)
    check("فيه سؤال مفتوح", bool(d) and d["doubts"] == 1, d)
    check("فاضل 3 أيام", bool(d) and d["days"] == 3, d)
    txt = plus.exam_agenda_text("fiqh", plus.load())
    check("النص فيه الخطوات", "ابدأ بـ" in txt and "بطاقة" in txt and "سؤال" in txt, txt[:400])

    res = plus.handle_command("/targetreview")
    check("أمر الأهداف شغال", bool(res and res[0]), (res[0][:60] if res else ""))
    res2 = plus.handle_command("/examagenda fiqh")
    check("أمر الأجندة شغال", bool(res2 and res2[0]), (res2[0][:60] if res2 else ""))

    if FAILS:
        print("\n%d فشل" % len(FAILS))
        return 1
    print("\nكل اختبارات مراجعة الأهداف وأجندة المادة ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
