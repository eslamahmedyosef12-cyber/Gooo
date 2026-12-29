#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /srsleech و /whatsnew في البوت الخاص."""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-sl-")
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
        {"k": "fiqh", "n": "الفقه", "items": [{"t": "الوضوء"}]},
        {"k": "alg", "n": "الجبر", "items": [{"t": "المعادلات"}]},
    ])
    d0 = dt.date.fromisoformat(plus.today())

    txt = plus.srs_leech_text(plus.load())
    check("من غير بطاقات بيقول", "مفيش بطاقة" in txt, txt[:140])

    st = plus.load()
    st["notes"]["fiqh::الوضوء"] = "ملاحظة"
    st["notes_srs"]["fiqh::الوضوء"] = {"due": (d0 - dt.timedelta(days=1)).isoformat(),
                                       "reps": 5, "last": d0.isoformat()}
    st["notes"]["alg::المعادلات"] = "ملاحظة ٢"
    st["notes_srs"]["alg::المعادلات"] = {"due": (d0 + dt.timedelta(days=5)).isoformat(),
                                         "reps": 1, "last": d0.isoformat()}
    plus.save(st)

    rows = plus.srs_leech(plus.load())
    check("بس المتكررة", len(rows) == 1, rows)
    check("المادة صح", rows[0]["sid"] == "fiqh", rows)
    check("المراجعات صح", rows[0]["reps"] == 5, rows)
    check("مستحقة", rows[0]["overdue"] is True, rows)
    txt = plus.srs_leech_text(plus.load())
    check("النص فيه البطاقة", "الوضوء" in txt, txt[:250])
    check("النص بيقول مستحقة", "مستحقة" in txt, txt[:250])

    rows = plus.srs_leech(plus.load(), min_reps=1)
    check("حد أقل بيجيب الاتنين", len(rows) == 2, rows)
    check("الأكتر تكرارًا الأول", rows[0]["reps"] >= rows[1]["reps"], rows)

    txt = plus.whats_new_text()
    check("الجديد فيه أوامر", "/srsleech" in txt and "/examagenda" in txt, txt[:200])
    txt2 = plus.whats_new_text(3)
    check("الحد شغال", len([l for l in txt2.split("\n") if l.startswith("<code>")]) == 3, txt2)

    res = plus.handle_command("/srsleech")
    check("الأمر شغال", bool(res and res[0]), (res[0][:60] if res else ""))
    res2 = plus.handle_command("/whatsnew")
    check("أمر الجديد شغال", bool(res2 and res2[0]), (res2[0][:60] if res2 else ""))

    if FAILS:
        print("\n%d فشل" % len(FAILS))
        return 1
    print("\nكل اختبارات البطاقات المنسية والجديد ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
