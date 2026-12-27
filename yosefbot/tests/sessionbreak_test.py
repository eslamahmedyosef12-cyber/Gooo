#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: الراحة بين جلساتك /sessionbreak (البوت الخاص).

    python yosefbot/tests/sessionbreak_test.py
"""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-sb-")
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


def add_session(ts, minutes=25):
    st = plus.load()
    st.setdefault("sessions_log", []).append({"ts": ts, "min": minutes, "item": ""})
    plus.save(st)


def main():
    plus.update_sections([
        {"k": "fiqh", "n": "الفقه", "items": [{"t": "الوضوء"}]},
    ])
    now = plus.now_local()

    d = plus.session_breaks()
    check("مفيش جلسات", d["n"] == 0, d)
    txt = plus.session_break_text()
    check("رسالة فاضية", "محتاج جلسة تانية" in txt, txt[:150])

    # جلسة واحدة بس
    add_session((now - dt.timedelta(hours=3)).strftime("%Y-%m-%d %H:%M:%S"))
    d = plus.session_breaks()
    check("جلسة واحدة = مفيش فواصل", d["n"] == 0 and d["sessions"] == 1, d)

    # ٣ جلسات بفواصل ١٠ و ٤٠ دقيقة
    add_session((now - dt.timedelta(hours=2, minutes=50)).strftime("%Y-%m-%d %H:%M:%S"))
    add_session((now - dt.timedelta(hours=2, minutes=10)).strftime("%Y-%m-%d %H:%M:%S"))
    d = plus.session_breaks()
    check("٢ فاصل", d["n"] == 2, d)
    check("٣ جلسات", d["sessions"] == 3, d)
    check("متوسط ٢٥", d["avg"] == 25, d)
    check("أقصر ١٠", d["short"] == 10, d)
    check("أطول ٤٠", d["long"] == 40, d)

    txt = plus.session_break_text()
    check("عنوان", "الراحة بين جلساتك" in txt, txt[:150])
    check("فيه المتوسط", "متوسط الراحة: <b>25</b>" in txt, txt[:300])
    check("فيه الأقصر", "أقصر راحة: 10" in txt, txt[:400])
    check("فيه نصيحة", ("متوازن" in txt or "قصيرة" in txt or "طويلة" in txt), txt[-300:])

    # فاصل طويل
    st = plus.load()
    st["sessions_log"] = []
    plus.save(st)
    base = now - dt.timedelta(hours=5)
    add_session(base.strftime("%Y-%m-%d %H:%M:%S"))
    add_session((base + dt.timedelta(minutes=90)).strftime("%Y-%m-%d %H:%M:%S"))
    txt = plus.session_break_text()
    check("نصيحة طويلة", "الفواصل طويلة" in txt, txt[:400])

    # الجلسات القديمة مش بتتحسب
    old = (now - dt.timedelta(days=20)).strftime("%Y-%m-%d %H:%M:%S")
    add_session(old)
    d = plus.session_breaks()
    check("القديم مستبعد", d["sessions"] == 2, d)

    # ---------- من الأوامر
    out = plus.handle_command("/sessionbreak")
    check("أمر sessionbreak", out and "الراحة بين جلساتك" in out[0], (out or [None])[0])
    out = plus.handle_command("/راحتي")
    check("العربي راحتي", out and "الراحة بين جلساتك" in out[0], (out or [None])[0])

    h = plus.help_text()
    check("الدليل فيه sessionbreak", "/sessionbreak" in h, "")

    print()
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات الراحة-بين-الجلسات ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
