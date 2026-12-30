#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /subjtime (وقت كل مادة) + /subjbalance (موازنة الوقت)."""
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-subj-")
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
        {"k": "alg", "n": "الجبر", "items": [{"t": "المعادلات"}]},
        {"k": "naw", "n": "النحو", "items": [{"t": "المبتدأ"}]},
    ])

    # ---------- ١) مفيش وقت مسجل
    txt = plus.subj_time_text(plus.load())
    check("من غير تسجيل بيقول", "/subjtime fiqh 30" in txt, txt[:200])

    # ---------- ٢) تسجيل وقت
    ok, msg = plus.subj_time_add("fiqh", 40, plus.load())
    check("تسجيل ٤٠ في الفقه", ok, msg)
    st = plus.load()
    plus.subj_time_add("fiqh", 20, st)
    st = plus.load()
    plus.subj_time_add("alg", 60, st)

    st = plus.load()
    check("الفقه ٦٠", st["minutes_sid"]["fiqh"] == 60, st["minutes_sid"])
    check("الجبر ٦٠", st["minutes_sid"]["alg"] == 60, st["minutes_sid"])
    check("مجموع الدقايق ١٢٠", st["minutes"] == 120, st["minutes"])
    check("سجل اليوم", sum(st["minutes_by_day"].values()) == 120, st["minutes_by_day"])

    ok2, msg2 = plus.subj_time_add("xxx", 30, plus.load())
    check("مادة غلط بترفض", not ok2, msg2)
    ok3, msg3 = plus.subj_time_add("fiqh", "abc", plus.load())
    check("دقايق غلط بترفض", not ok3, msg3)
    ok4, msg4 = plus.subj_time_add("fiqh", 0, plus.load())
    check("صفر بترفض", not ok4, msg4)

    # ---------- ٣) تقرير وقت كل مادة
    d = plus.subj_time_rows(plus.load())
    check("مادتين في التقرير", len(d["rows"]) == 2, d)
    check("المجموع ١٢٠", d["total"] == 120, d)
    check("كل واحدة ٥٠٪", {r["pct"] for r in d["rows"]} == {50}, d["rows"])
    txt = plus.subj_time_text(plus.load())
    check("النص فيه الفقه", "الفقه" in txt, txt[:300])
    check("النص فيه أكتر مادة", "أكتر مادة واخدة وقتك" in txt, txt[:400])

    # ---------- ٤) موازنة الوقت
    b = plus.subj_balance(plus.load())
    check("٣ مواد", len(b["rows"]) == 3, b)
    check("شغل الفقه ٦٠٪", [r for r in b["rows"] if r["sid"] == "fiqh"][0]["share_work"] == 60,
          b["rows"])
    check("النحو وقته ٠", [r for r in b["rows"] if r["sid"] == "naw"][0]["share_time"] == 0,
          b["rows"])
    check("النحو في المقدمة", b["rows"][0]["sid"] == "naw", b["rows"][0])
    txt = plus.subj_balance_text(plus.load())
    check("النص فيه تحذير", "وقتك مش واخد باله" in txt, txt[:500])
    check("النص فيه النحو", "النحو" in txt, txt[:500])

    # ---------- ٥) الأوامر شغالة
    res = plus.handle_command("/subjtime")
    check("أمر وقت كل مادة شغال", bool(res and res[0]), res)
    res2 = plus.handle_command("/subjtime alg 15")
    check("أمر التسجيل شغال", bool(res2 and "15" in res2[0]), res2)
    res3 = plus.handle_command("/subjbalance")
    check("أمر الموازنة شغال", bool(res3 and res3[0]), res3)
    st = plus.load()
    check("التسجيل من الأمر اتحفظ", st["minutes_sid"].get("alg") == 75, st["minutes_sid"])

    if FAILS:
        print("\n%d فشل" % len(FAILS))
        return 1
    print("\nكل اختبارات وقت المواد وموازنة الوقت ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
