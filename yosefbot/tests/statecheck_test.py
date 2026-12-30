#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /statecheck (فحص وتنضيف الحالة) + /missbysubj (أخطاء كل مادة)."""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-state-")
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

    # ---------- ١) حالة نضيفة
    st = plus.load()
    st["plan_assigned"] = {"fiqh::الوضوء": t.isoformat()}
    st["exams"] = {"alg": (t + dt.timedelta(days=10)).isoformat()}
    plus.save(st)
    d = plus.state_issues(plus.load())
    check("مفيش مشاكل", d["total"] == 0, d)
    txt = plus.state_check_text(plus.load())
    check("نص نضيف", "كل حاجة نضيفة" in txt, txt[:250])

    # ---------- ٢) مشاكل: ملف مش موجود، ملف خلص، تاريخ غلط
    st = plus.load()
    st["plan_assigned"] = {
        "fiqh::الوضوء": t.isoformat(),
        "fiqh::ملف_وهمي": t.isoformat(),
        "alg::المعادلات": "مش تاريخ",
    }
    st["items"] = {"fiqh::الوضوء": {"done": t.isoformat()}}
    st["exams"] = {"alg": "2026-13-45"}
    plus.save(st)

    d = plus.state_issues(plus.load())
    check("ملف وهمي", "fiqh::ملف_وهمي" in d["orphans"], d)
    check("ملف خلص ولسه في الخطة", "fiqh::الوضوء" in d["done_left"], d)
    check("تاريخ غلط", len(d["bad_dates"]) == 2, d["bad_dates"])
    check("المجموع ٤", d["total"] == 4, d["total"])

    txt = plus.state_check_text(plus.load())
    check("النص فيه تحذير", "/statecheck fix" in txt, txt[:400])
    check("النص فيه مش موجود", "مش موجود في المنهج" in txt, txt[:400])

    # ---------- ٣) التنضيف
    n = plus.state_clean(plus.load())
    check("اتنضف ٤", n == 4, n)
    d2 = plus.state_issues(plus.load())
    check("بقيت نضيفة", d2["total"] == 0, d2)
    st = plus.load()
    check("الخطة فضيت", st["plan_assigned"] == {}, st["plan_assigned"])
    check("امتحان غلط اتمسح", "alg" not in st["exams"], st["exams"])

    # ---------- ٤) أخطاء لكل مادة
    txt = plus.miss_by_subj_text(plus.load())
    check("مفيش أخطاء", "/miss fiqh" in txt, txt[:250])

    st = plus.load()
    st["misses"] = [
        {"d": t.isoformat(), "sid": "fiqh", "why": "نسيت"},
        {"d": (t - dt.timedelta(days=3)).isoformat(), "sid": "fiqh", "why": "استعجال"},
        {"d": t.isoformat(), "sid": "alg", "why": "حساب"},
        {"d": (t - dt.timedelta(days=90)).isoformat(), "sid": "alg", "why": "قديم"},
    ]
    st["mistake_bank"] = [
        {"d": t.isoformat(), "sid": "fiqh", "what": "غ١", "why": "", "fixed": ""},
        {"d": t.isoformat(), "sid": "alg", "what": "غ٢", "why": "", "fixed": t.isoformat()},
    ]
    plus.save(st)

    rows = plus.miss_by_subj(plus.load())
    check("مادتين", len(rows) == 2, rows)
    fiqh = [r for r in rows if r["sid"] == "fiqh"][0]
    alg = [r for r in rows if r["sid"] == "alg"][0]
    check("الفقه ٣", fiqh["total"] == 3, fiqh)
    check("الفقه ١ مفتوح في البنك", fiqh["open"] == 1, fiqh)
    check("الجبر ٢ (القديم مستبعد)", alg["total"] == 2, alg)
    check("الجبر مفيش مفتوح", alg["open"] == 0, alg)
    check("الفقه الأول", rows[0]["sid"] == "fiqh", rows)

    txt = plus.miss_by_subj_text(plus.load())
    check("النص فيه الفقه", "الفقه" in txt, txt[:400])
    check("النص فيه أكتر مادة", "أكتر مادة بتغلط فيها" in txt, txt[:500])

    # ---------- ٥) الأوامر شغالة
    res = plus.handle_command("/statecheck")
    check("أمر الفحص شغال", bool(res and res[0]), res)
    res2 = plus.handle_command("/missbysubj")
    check("أمر الأخطاء شغال", bool(res2 and res2[0]), res2)

    if FAILS:
        print("\n%d فشل" % len(FAILS))
        return 1
    print("\nكل اختبارات فحص الحالة وأخطاء المواد ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
