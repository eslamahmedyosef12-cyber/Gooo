#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: مواضيع محتاجة تحديث /topicsstale + دين النوم /sleepdebt (البوت الخاص).

    python yosefbot/tests/topicsstale_sleepdebt_test.py
"""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-ts-")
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

    # ---------- مواضيع محتاجة تحديث
    check("من غير مواضيع", "كل مواضيعك محدّثة" in plus.topics_stale_text(21, st),
          plus.topics_stale_text(21, st)[:200])

    st["topics"] = {
        "fiqh": {"الوضوء": {"c": 2, "d": iso(-40)},
                 "الصلاة": {"c": 4, "d": iso(-2)}},
        "alg": {"المعادلات": {"c": 3, "d": iso(-25)}},
    }
    plus.save(st)
    st = plus.load()

    rows = plus.topics_stale(21, st)
    check("موضوعين قديمين", len(rows) == 2, rows)
    check("الأقدم الأول", rows[0]["title"] == "الوضوء", rows[0])
    check("عمر ٤٠ يوم", rows[0]["age"] == 40, rows[0]["age"])
    check("المعادلات التاني", rows[1]["title"] == "المعادلات", rows[1])

    txt = plus.topics_stale_text(21, st)
    check("النص فيه العدد", "2" in txt, txt[:300])
    check("النص فيه الوضوء", "الوضوء" in txt, txt[:400])
    check("النص فيه أمر التحديث", "/topics fiqh" in txt, txt[:600])

    check("بحد ٦٠ يوم مفيش حاجة", len(plus.topics_stale(60, st)) == 0,
          plus.topics_stale(60, st))

    # ---------- دين النوم
    check("من غير هدف", "مفيش هدف نوم" in plus.sleep_debt_text(st),
          plus.sleep_debt_text(st)[:200])

    st["sleep_goal"] = 7
    plus.save(st)
    st = plus.load()
    check("من غير تسجيل", "مفيش نوم مسجل" in plus.sleep_debt_text(st),
          plus.sleep_debt_text(st)[:200])

    st["sleep"] = {iso(-1): 5.0, iso(-2): 6.0, iso(-3): 8.0, iso(-4): 7.0}
    plus.save(st)
    st = plus.load()

    d = plus.sleep_debt(st=st)
    check("٤ ليالي", d["logged"] == 4, d["logged"])
    check("دين ٣ ساعات", abs(d["debt"] - 3.0) < 1e-9, d["debt"])
    check("زيادة ساعة", abs(d["surplus"] - 1.0) < 1e-9, d["surplus"])
    check("متوسط ٦.٥", abs(d["avg"] - 6.5) < 1e-9, d["avg"])

    txt = plus.sleep_debt_text(st)
    check("النص فيه دين", "دين نوم" in txt, txt[:400])
    check("النص فيه التعويض", "تعويضه" in txt, txt[:500])

    st["sleep"] = {iso(-1): 8.0, iso(-2): 8.0}
    plus.save(st)
    st = plus.load()
    txt = plus.sleep_debt_text(st)
    check("من غير دين", "مفيش دين" in txt, txt[:400])

    # ---------- الأوامر موصولة
    for cmd in ("/topicsstale", "/sleepdebt"):
        res = plus.handle_command(cmd)
        check("أمر %s شغال" % cmd, bool(res) and bool(res[0]), (res or [""])[0][:80])

    print()
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات المواضيع القديمة ودين النوم ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
