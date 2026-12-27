#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: سجل خطتك /planhistory + ملاحظاتك بمادة /notesby (البوت الخاص).

    python yosefbot/tests/planhistory_notesby_test.py
"""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-ph-")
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

    # ---------- سجل الخطة
    txt = plus.plan_history_text()
    check("مفيش تغييرات", "مفيش تغييرات" in txt, txt[:150])

    st = plus.load()
    st["plan_assigned"] = {"fiqh::الوضوء": today.isoformat()}
    plus.save(st)
    st = plus.load()
    check("التغيير الأول مش مسجل", not (st.get("plan_log") or []), st.get("plan_log"))

    st = plus.load()
    st["plan_assigned"] = {"fiqh::الوضوء": today.isoformat(),
                           "nahw::المرفوعات": today.isoformat()}
    plus.save(st)
    st = plus.load()
    log = st.get("plan_log") or []
    check("اتسجل تغيير", len(log) == 1, log)
    check("من ١ لـ ٢", (log[0]["from"], log[0]["to"]) == (1, 2), log[0])
    check("فيه وقت", len(str(log[0]["ts"])) >= 10, log[0])

    txt = plus.plan_history_text()
    check("عنوان", "سجل تغييرات خطتك" in txt, txt[:150])
    check("دلوقتي ٢", "دلوقتي في خطتك <b>2</b>" in txt, txt[:200])
    check("فيه السطر", "من 1 لـ 2 ملف" in txt, txt[:400])
    check("فيه التلميح", "/planundo" in txt, txt[:400])

    # تفريغ الخطة
    st = plus.load()
    st["plan_assigned"] = {}
    plus.save(st)
    txt = plus.plan_history_text()
    check("اتسجل التفريغ", "من 2 لـ 0 ملف" in txt, txt[:500])

    # الرجوع ميسجلش تغيير جديد
    before = len(plus.load().get("plan_log") or [])
    plus.plan_undo()
    after = len(plus.load().get("plan_log") or [])
    check("الرجوع مش بيتسجل", after == before, (before, after))

    # السجل محدود بـ ٢٠
    st = plus.load()
    st["plan_log"] = [{"ts": "2026-12-01 10:00", "from": i, "to": i + 1} for i in range(25)]
    plus.save(st)
    for i in range(25):
        s2 = plus.load()
        s2["plan_assigned"] = {"fiqh::ملف%d" % i: today.isoformat()}
        plus.save(s2)
    check("محدود", len(plus.load().get("plan_log") or []) <= 20, len(plus.load().get("plan_log") or []))

    # ---------- ملاحظات بمادة
    txt = plus.notes_by_text()
    check("مفيش ملاحظات", "مفيش ملاحظات" in txt, txt[:150])

    plus.add_note("fiqh", "الوضوء", "راجع الخطوات")
    plus.add_note("fiqh", "الصلاة", "الأركان")
    plus.add_note("nahw", "المرفوعات", "الفاعل")

    rows = plus.notes_by_rows()
    check("مادتين", len(rows) == 2, rows)
    check("الفقه الأول", rows[0]["sid"] == "fiqh" and rows[0]["total"] == 2, rows[0])
    check("كلها جديدة", rows[0]["fresh"] == 2, rows[0])

    # مراجعة ملاحظة
    st = plus.load()
    st.setdefault("notes_reviewed", {})[plus.key("fiqh", "الوضوء")] = today.isoformat()
    plus.save(st)
    rows = plus.notes_by_rows()
    fiqh = [r for r in rows if r["sid"] == "fiqh"][0]
    check("واحدة اتراجعت", (fiqh["total"], fiqh["reviewed"], fiqh["fresh"]) == (2, 1, 1), fiqh)

    txt = plus.notes_by_text()
    check("عنوان", "ملاحظاتك مادة بمادة" in txt, txt[:150])
    check("فيه الإجمالي", "3</b> ملاحظة" in txt, txt[:200])
    check("فيه الجديدة", "1</b> جديدة" in txt, txt[:300])
    check("فيه الاسم", "الفقه" in txt, txt[:400])

    # ---------- من الأوامر
    out = plus.handle_command("/planhistory")
    check("أمر planhistory", out and "سجل تغييرات خطتك" in out[0], (out or [None])[0])
    out = plus.handle_command("/سجل_خطتي")
    check("العربي سجل", out and "سجل تغييرات خطتك" in out[0], (out or [None])[0])
    out = plus.handle_command("/notesby")
    check("أمر notesby", out and "ملاحظاتك مادة بمادة" in out[0], (out or [None])[0])
    out = plus.handle_command("/ملاحظاتي_بمادة")
    check("العربي ملاحظاتي", out and "ملاحظاتك مادة بمادة" in out[0], (out or [None])[0])

    h = plus.help_text()
    check("الدليل فيه planhistory", "/planhistory" in h, "")
    check("الدليل فيه notesby", "/notesby" in h, "")

    print()
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات سجل-الخطة والملاحظات-بمادة ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
