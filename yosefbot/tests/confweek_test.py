#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /confweek (حصيلة أسبوع الثقة) في البوت الخاص."""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-cw2-")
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

    t = plus.conf_week_text()
    check("فاضي", "مفيش تقييمات الأسبوع ده" in t, t[:200])

    plus.set_subject_conf("fiqh", 1)
    plus.set_subject_conf("alg", 5)
    t = plus.conf_week_text()
    check("فيه العدد", "قيّمت <b>2</b> مرة" in t, t[:400])
    check("فيه المتوسط", "متوسط" in t, t[:400])

    plus.set_subject_conf("fiqh", 4)
    plus.set_subject_conf("alg", 1)
    t = plus.conf_week_text()
    check("فيه اتحسن", "اتحسن" in t, t[:500])
    check("فيه نزل", "نزل" in t, t[:500])
    check("فيه الضعيف", "لسه ضعيف" in t, t[:600])

    old = (dt.date.fromisoformat(plus.today()) - dt.timedelta(days=9)).isoformat()
    st = plus.load()
    st["conf_hist"].append({"d": old, "k": "fiqh", "s": 1})
    plus.save(st)
    t = plus.conf_week_text()
    check("القديم مش محسوب", "قيّمت <b>4</b> مرة" in t, t[:400])

    res = plus.handle_command("/confweek")
    check("الأمر شغال", res and "حصيلة ثقتك" in res[0], (res or [""])[0][:150])

    print()
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات أسبوع الثقة ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
