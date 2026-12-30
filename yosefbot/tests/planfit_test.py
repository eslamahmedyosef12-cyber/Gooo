#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /planfit (خطة النهارده واقعية؟) + /subjgoal (هدف وقت لكل مادة)."""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-planfit-")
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
        {"k": "alg", "n": "الجبر", "items": [{"t": "المعادلات"}, {"t": "الدوال"}]},
    ])
    t = plus.now_local().date()

    # ---------- ١) مفيش خطة
    txt = plus.plan_fit_text(plus.load())
    check("مفيش خطة مستحقة", "مفيش ملفات مستحقة" in txt, txt[:250])

    # ---------- ٢) خطة كبيرة مقابل وقت قليل
    st = plus.load()
    st["plan_assigned"] = {
        "fiqh::الوضوء": t.isoformat(),
        "fiqh::الصلاة": t.isoformat(),
        "alg::المعادلات": (t - dt.timedelta(days=1)).isoformat(),
        "alg::الدوال": (t + dt.timedelta(days=5)).isoformat(),  # لسه مش مستحق
    }
    st["items"] = {"fiqh::الزكاة": {"done": t.isoformat()}}
    st["minutes_by_day"] = {(t - dt.timedelta(days=i)).isoformat(): 30 for i in range(3)}
    plus.save(st)

    f = plus.plan_fit(plus.load())
    check("٣ ملفات مستحقة", f["pending"] == 3, f)
    check("متوسط الملف ٩٠ (ملف واحد خلص في الأسبوع)", f["per_file"] == 90.0, f)
    check("محتاج ٢٧٠ دقيقة", f["need"] == 270.0, f)
    check("متوسط اليوم ٣٠", f["per_day"] == 30.0, f)

    txt = plus.plan_fit_text(plus.load())
    check("النص فيه الخطة أكبر", "الخطة أكبر من وقتك" in txt, txt[:600])
    check("النص فيه العدد", "<b>3</b> ملف" in txt, txt[:400])

    # ---------- ٣) خطة أخف من الوقت
    st = plus.load()
    st["minutes_by_day"] = {(t - dt.timedelta(days=i)).isoformat(): 200 for i in range(3)}
    st["plan_assigned"] = {"fiqh::الوضوء": t.isoformat()}
    st["items"] = {"fiqh::الزكاة": {"done": t.isoformat()}}
    for i in range(9):
        st["items"]["alg::ملف%d" % i] = {"done": t.isoformat()}
    plus.save(st)
    txt = plus.plan_fit_text(plus.load())
    check("النص فيه الخطة أخف", "الخطة أخف من طاقتك" in txt, txt[:600])

    # ---------- ٤) أهداف وقت المواد
    txt = plus.subj_goal_text(plus.load())
    check("مفيش أهداف", "/subjgoal fiqh 120" in txt, txt[:250])

    ok, msg = plus.subj_goal_set("fiqh", 120, plus.load())
    check("هدف الفقه اتحدد", ok, msg)
    ok2, _ = plus.subj_goal_set("alg", 60, plus.load())
    check("هدف الجبر اتحدد", ok2)
    bad, _ = plus.subj_goal_set("xxx", 60, plus.load())
    check("مادة غلط مرفوضة", not bad)
    bad2, _ = plus.subj_goal_set("fiqh", 0, plus.load())
    check("هدف صفر مرفوض", not bad2)

    # وقت الأسبوع ده: ٣٠ الفقه النهارده + ٤٥ الجبر النهارده
    plus.subj_time_add("fiqh", 30, plus.load())
    plus.subj_time_add("alg", 45, plus.load())

    rows = plus.subj_goal_rows(plus.load())
    check("مادتين في الأهداف", len(rows) == 2, rows)
    fiqh = [r for r in rows if r["sid"] == "fiqh"][0]
    alg = [r for r in rows if r["sid"] == "alg"][0]
    check("الفقه ٣٠ من ١٢٠", fiqh["min"] == 30 and fiqh["goal"] == 120, fiqh)
    check("الفقه ٢٥٪", fiqh["pct"] == 25, fiqh)
    check("الجبر ٧٥٪", alg["pct"] == 75, alg)
    check("الأبعد عن الهدف الأول", rows[0]["sid"] == "fiqh", rows)

    txt = plus.subj_goal_text(plus.load())
    check("النص فيه النسبة", "25%" in txt, txt[:500])
    check("النص فيه أبعد مادة", "أبعد مادة عن هدفها" in txt, txt[:600])

    # ---------- ٥) الأوامر شغالة
    res = plus.handle_command("/planfit")
    check("أمر الخطة شغال", bool(res and res[0]), res)
    res2 = plus.handle_command("/subjgoal")
    check("أمر الأهداف شغال", bool(res2 and res2[0]), res2)
    res3 = plus.handle_command("/subjgoal alg 90")
    check("تحديد هدف من الأمر", bool(res3 and "90" in res3[0]), res3)
    st = plus.load()
    check("الهدف اتحفظ", st["subj_goal"].get("alg") == 90, st["subj_goal"])

    if FAILS:
        print("\n%d فشل" % len(FAILS))
        return 1
    print("\nكل اختبارات الخطة الواقعية وأهداف المواد ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
