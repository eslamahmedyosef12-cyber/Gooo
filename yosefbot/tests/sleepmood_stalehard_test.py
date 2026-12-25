#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: نومك وطاقتك /sleepmood + الصعب اللي سيبته /stalehard (البوت الخاص).

    python yosefbot/tests/sleepmood_stalehard_test.py
"""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-sm-")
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
        {"k": "fiqh", "n": "الفقه", "items": [{"t": "درس %d" % i} for i in range(1, 4)]},
        {"k": "alg", "n": "الجبر", "items": [{"t": "درس %d" % i} for i in range(1, 3)]},
    ])
    st = plus.load()
    td = plus.now_local().date()
    iso = lambda i: (td + dt.timedelta(days=i)).isoformat()  # noqa: E731

    # ---------- نومك وطاقتك
    check("من غير بيانات", "محتاج تسجل نومك" in plus.sleep_mood_text(st),
          plus.sleep_mood_text(st)[:250])

    st["sleep"] = {iso(-1): 8.0, iso(-2): 5.0, iso(-3): 7.5, iso(-4): 4.5}
    st["mood"] = {iso(-1): 5, iso(-2): 2, iso(-3): 4, iso(-4): 1}
    plus.save(st)
    st = plus.load()

    d = plus.sleep_mood(st=st)
    check("ليلتين كويسة", d["good"] == 2, d)
    check("ليلتين قصيرة", d["short"] == 2, d)
    check("متوسط الكويس ٤.٥", abs(d["good_avg"] - 4.5) < 1e-9, d["good_avg"])
    check("متوسط القصير ١.٥", abs(d["short_avg"] - 1.5) < 1e-9, d["short_avg"])

    txt = plus.sleep_mood_text(st)
    check("النص فيه الكويس", "٧+ ساعات" in txt, txt[:400])
    check("النص فيه القصير", "أقل من ٦" in txt, txt[:400])
    check("النص فيه الفرق", "طاقتك أعلى" in txt, txt[:600])

    st["sleep"] = {iso(-1): 5.0, iso(-2): 5.5}
    st["mood"] = {iso(-1): 2, iso(-2): 2}
    plus.save(st)
    st = plus.load()
    txt = plus.sleep_mood_text(st)
    check("من غير أيام كويسة", "مفيش ليالي ٧+" in txt, txt[:400])

    # ---------- الصعب اللي سيبته
    check("من غير صعب", "كل ملفاتك الصعبة لسه طازة" in plus.stale_hard_text(st),
          plus.stale_hard_text(st)[:250])

    st["items"] = {
        "fiqh::درس 1": {"hard": True, "done": iso(-20)},
        "fiqh::درس 2": {"hard": True, "done": iso(-2)},
        "alg::درس 1": {"hard": True},
    }
    plus.save(st)
    st = plus.load()

    rows = plus.stale_hard(14, st)
    check("ملفين قديمين", len(rows) == 2, rows)
    check("الأقدم الأول", rows[0]["title"] == "درس 1", rows[0])
    check("عمر ٢٠ يوم", rows[0]["age"] == 20, rows[0]["age"])
    check("ملف من غير تاريخ موجود", any(r["age"] is None for r in rows), rows)
    check("الحديث مش موجود", not any(r["title"] == "درس 2" for r in rows), rows)

    txt = plus.stale_hard_text(st, 14)
    check("النص فيه العدد", "2" in txt, txt[:300])
    check("النص فيه الاسم", "الفقه" in txt, txt[:400])
    check("النص فيه خلصته", "خلصته" in txt or "لسه مفتوح" in txt, txt[:500])

    check("بحد ٣٠ يوم ملف واحد", len(plus.stale_hard(30, st)) == 1, plus.stale_hard(30, st))

    # ---------- الأوامر موصولة
    for cmd in ("/sleepmood", "/stalehard"):
        res = plus.handle_command(cmd)
        check("أمر %s شغال" % cmd, bool(res) and bool(res[0]), (res or [""])[0][:80])

    print()
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات النوم والطاقة والصعب المسيب ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
