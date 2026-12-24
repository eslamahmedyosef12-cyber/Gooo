#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار مكافأة إتمام الواجب وتأخير الطلاب (كوريو).

    python tests/assign_award_test.py
"""
import asyncio
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
TMP = tempfile.mkdtemp(prefix="qureo-aw-")
os.environ["DB_PATH"] = str(Path(TMP) / "aw.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["ADMIN_IDS"] = "777"
os.environ["CERT_DIR"] = str(Path(TMP) / "certs")

import db  # noqa: E402
import plus  # noqa: E402

FAILS = []
S1, S2 = 9501, 9502


def check(name, cond, extra=""):
    if cond:
        print("  ok  %s" % name)
    else:
        print("  FAIL %s %s" % (name, extra))
        FAILS.append(name)


async def run():
    db.init_db()
    plus.ensure()
    plus.assign_table()
    for uid, name in ((S1, "أحمد"), (S2, "منى")):
        db.register_user(uid, name, "أولى ثانوي", "معهد", "01000000000")
        db.touch_student(uid, name, name)

    # واجبين: واحد معاده عدّى وواحد لسه
    past = (dt.date.today() - dt.timedelta(days=2)).isoformat()
    a1, _ = plus.create_assignment(2, 1, 2, past)
    a2, _ = plus.create_assignment(3, 1, 1, (dt.date.today() + dt.timedelta(days=3)).isoformat())

    # من غير إتمام: مفيش مكافآت
    check("مفيش مكافآت من غير إتمام", plus.assignment_completion_awards() == [])

    # S1 خلّص الواجب الأول
    db.mark_lesson(S1, 2, 1)
    db.mark_lesson(S1, 2, 2)
    awards = plus.assignment_completion_awards()
    check("مكافأة واحدة", len(awards) == 1, awards)
    check("المكافأة للطالب الصح", awards and awards[0][0] == S1, awards)
    check("النص فيه تهنئة", awards and "خلّصت واجب" in awards[0][1], awards[0][1] if awards else "")
    check("النص فيه XP", awards and "XP" in awards[0][1], awards[0][1] if awards else "")
    check("المكافأة مش بتتكرر", plus.assignment_completion_awards() == [])

    # تفاصيل الواجب: المتأخر معلّم
    text = plus.assignment_detail_text(a1)
    check("التفاصيل فيها علامة تأخير", "⏰" in text, text[:400])
    check("التفاصيل بتقول عدد المتأخرين", "عدّى عليهم التسليم" in text, text[-300:])

    # الواجب اللي لسه معاده مجاش: مفيش تأخير
    text = plus.assignment_detail_text(a2)
    check("واجب لسه مجاش مش متأخر", "عدّى عليهم التسليم" not in text, text[-200:])

    print("")
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات مكافأة الواجب والتأخير ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(asyncio.get_event_loop().run_until_complete(run()))
