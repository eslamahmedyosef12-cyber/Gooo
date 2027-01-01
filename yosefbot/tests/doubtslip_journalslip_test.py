#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /doubtslip (كشف الأسئلة) + /journalslip (التأملات) — يوسف بوت."""
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-djs-")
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
        {"k": "nahw", "n": "النحو", "items": [{"t": "المرفوعات"}]},
    ])

    # ---------- ١) كشف الأسئلة: فاضي
    txt = plus.doubts_slip_text(plus.load())
    check("أسئلة: فيه العنوان", "أسئلتي للمدرس" in txt, txt[:200])
    check("أسئلة: فاضي", "مفيش أسئلة مسجلة" in txt, txt[:300])
    check("أسئلة: توجيه", "/doubt" in txt, txt[:300])

    # ---------- ٢) كشف الأسئلة: بيانات
    ok, msg = plus.doubt_add("fiqh", "إزاي أحسب نصيب الأم؟", plus.load())
    check("سؤال اتسجل", ok is True, msg)
    ok, msg = plus.doubt_add("nahw", "إيه الفرق بين الفاعل ونائب الفاعل؟", plus.load())
    check("سؤال تاني اتسجل", ok is True, msg)
    plus.doubt_done(1, plus.load())
    txt = plus.doubts_slip_text(plus.load())
    check("أسئلة: فيه الفقه", "الفقه" in txt, txt[:500])
    check("أسئلة: فيه النحو", "النحو" in txt, txt[:600])
    check("أسئلة: فيه السؤال", "إزاي أحسب نصيب الأم؟" in txt, txt[:500])
    check("أسئلة: علامة المسؤول", "[x]" in txt, txt[:600])
    check("أسئلة: علامة المفتوح", "[ ]" in txt, txt[:600])
    check("أسئلة: العدد", "مفتوح: 1 · اتسأل: 1" in txt, txt[:400])

    # ---------- ٣) كشف التأملات: فاضي
    txt = plus.journal_slip_text(6, plus.load())
    check("تأملات: فيه العنوان", "تأملاتي الأسبوعية" in txt, txt[:200])
    check("تأملات: فاضي", "مفيش تأملات مسجلة" in txt, txt[:300])
    check("تأملات: توجيه", "/reflect" in txt, txt[:300])

    # ---------- ٤) كشف التأملات: بيانات
    st = plus.load()
    st["journal"] = {"2026-W52": "أسبوع كويس، ذاكرت ٤ أيام",
                     "2027-W01": "بدأت الترم بجد"}
    plus.save(st)
    txt = plus.journal_slip_text(6, plus.load())
    check("تأملات: فيه الأسبوع", "2027-W01" in txt, txt[:400])
    check("تأملات: فيه النص", "بدأت الترم بجد" in txt, txt[:400])
    check("تأملات: فيه الأسبوع القديم", "أسبوع كويس" in txt, txt[:600])
    check("تأملات: العدد", "عدد الأسابيع: 2" in txt, txt[-200:])
    txt2 = plus.journal_slip_text(1, plus.load())
    check("تأملات: حد الأسابيع", "عدد الأسابيع: 1" in txt2, txt2[-200:])

    # ---------- ٥) الأوامر والماركرات
    names = [c for _, rows in plus.HELP_GROUPS for c, _ in rows]
    check("/doubtslip في الدليل", "/doubtslip" in names, names[-6:])
    check("/journalslip في الدليل", "/journalslip" in names, names[-6:])
    bot_src = (HERE / "bot.py").read_text(encoding="utf-8")
    check("ماركر doubtslip", 'doc == "doubtslip"' in bot_src, "")
    check("ماركر journalslip", 'doc == "journalslip"' in bot_src, "")
    check("bot بيستخدم doubts_slip_text", "plus.doubts_slip_text()" in bot_src, "")
    check("bot بيستخدم journal_slip_text", "plus.journal_slip_text()" in bot_src, "")

    print()
    if FAILS:
        print("FAILED %d: %s" % (len(FAILS), ", ".join(FAILS)))
        return 1
    print("كل الاختبارات عدّت ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
