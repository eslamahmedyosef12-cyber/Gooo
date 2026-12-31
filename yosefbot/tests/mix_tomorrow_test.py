#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /mix (جلسة منوّعة) + /tomorrow (خطة بكرة) — يوسف بوت."""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-mxt-")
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

    # ---------- ١) جلسة فاضية
    txt = plus.mix_text(30, plus.load())
    check("فيه بلوك الخطة", "خطة النهارده" in txt or "مفيش حاجة مستحقة" in txt, txt[:300])

    # ---------- ٢) جلسة ببلوكات
    st = plus.load()
    st["notes_srs"] = {plus.key("fiqh", "الوضوء"): {"due": today.isoformat(), "reps": 1}}
    st["items"] = {plus.key("nahw", "المرفوعات"): {"done": "", "reviews": 0,
                                                  "next": "", "saved": False, "hard": True}}
    plus.save(st)
    plus.add_topic("fiqh", "الصلاة", 1, st=plus.load())
    txt = plus.mix_text(30, plus.load())
    check("فيه العنوان", "جلسة مذاكرة 30 دقيقة" in txt, txt[:200])
    check("فيه بلوك البطاقات", "بطاقات مستحقة" in txt, txt[:400])
    check("فيه أمر المراجعة", "/reviewall" in txt, txt[:400])
    check("فيه بلوك الصعب", "الملفات الصعبة" in txt, txt[:500])
    check("فيه أمر الصعب", "/hardrev" in txt, txt[:500])
    check("فيه بلوك المواضيع", "مواضيع ضعيفة" in txt, txt[:600])
    check("فيه الموضوع الضعيف", "الصلاة" in txt, txt[:600])
    check("فيه الإجمالي", "إجمالي: <b>" in txt, txt[-200:])
    import re as _re
    mins = [int(x) for x in _re.findall(r"— (\d+) دقيقة", txt)]
    check("٣ بلوكات على الأقل", len(mins) >= 3, mins)
    check("كل بلوك ٥ دقايق أو أكتر", all(m >= 5 for m in mins), mins)
    tot = int(_re.search(r"إجمالي: <b>(\d+)</b>", txt).group(1))
    check("الإجمالي = مجموع البلوكات", tot == sum(mins), (tot, mins))

    # ---------- ٣) مدة مخصّصة
    txt = plus.mix_text(45, plus.load())
    check("مدة 45", "جلسة مذاكرة 45 دقيقة" in txt, txt[:200])
    txt = plus.mix_text("كلام", plus.load())
    check("مدة غلط ترجع 30", "جلسة مذاكرة 30 دقيقة" in txt, txt[:200])
    txt = plus.mix_text(5, plus.load())
    check("أقل من 15 تترفع", "جلسة مذاكرة 15 دقيقة" in txt, txt[:200])

    # ---------- ٤) خطة بكرة: فاضية
    txt = plus.tomorrow_text(plus.load())
    check("بكرة: فيه العنوان", "خطة بكرة" in txt, txt[:200])
    check("بكرة: التاريخ", (today + dt.timedelta(days=1)).isoformat() in txt, txt[:200])
    check("بكرة: قسم الخطة موجود", ("فاضل في خطتك" in txt) or ("خطتك فاضية" in txt), txt[:400])
    check("بكرة: فيه أمر الجلسة", "/mix 30" in txt, txt[-200:])

    # ---------- ٥) خطة بكرة: امتحان بكرة + بطاقات + موضوع ضعيف
    st = plus.load()
    st["exams"] = {"fiqh": (today + dt.timedelta(days=1)).isoformat(),
                   "nahw": (today + dt.timedelta(days=4)).isoformat()}
    plus.save(st)
    txt = plus.tomorrow_text(plus.load())
    check("بكرة: فيه الامتحان", "امتحان بكرة" in txt, txt[:400])
    check("بكرة: اسم المادة", "الفقه" in txt, txt[:400])
    check("بكرة: أمر خطة الامتحان", "/examplan fiqh" in txt, txt[:400])
    exam_line = [ln for ln in txt.splitlines() if "امتحان بكرة" in ln]
    check("بكرة: سطر الامتحان فيه الفقه بس",
          bool(exam_line) and "الفقه" in exam_line[0] and "النحو" not in exam_line[0], exam_line)
    check("بكرة: البطاقات", "بطاقات مستحقة بكرة" in txt, txt[:600])
    check("بكرة: الموضوع الضعيف", "الصلاة" in txt, txt[:600])

    # ---------- ٦) الأوامر في الدليل
    names = [c for _, rows in plus.HELP_GROUPS for c, _ in rows]
    check("/mix في الدليل", "/mix" in names, names[-6:])
    check("/tomorrow في الدليل", "/tomorrow" in names, names[-6:])

    print()
    if FAILS:
        print("FAILED %d: %s" % (len(FAILS), ", ".join(FAILS)))
        return 1
    print("كل الاختبارات عدّت ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
