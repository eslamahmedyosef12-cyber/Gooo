#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار أطول سلسلة إجابات /bestrun ومستويات بتلخبط الطلاب /confusion (كوريو).

    python tests/bestrun_confusion_test.py
"""
import asyncio
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
TMP = tempfile.mkdtemp(prefix="qureo-br-")
os.environ["DB_PATH"] = str(Path(TMP) / "br.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["ADMIN_IDS"] = "777"
os.environ["CERT_DIR"] = str(Path(TMP) / "certs")

import db  # noqa: E402
import plus  # noqa: E402

FAILS = []
A, B = 10081, 10082


def check(name, cond, extra=""):
    if cond:
        print("  ok  %s" % name)
    else:
        print("  FAIL %s %s" % (name, extra))
        FAILS.append(name)


async def run():
    db.init_db()
    plus.ensure()
    for uid, name in ((A, "أحمد"), (B, "منى")):
        db.register_user(uid, name, "أولى ثانوي", "معهد", "01000000000")
        db.touch_student(uid, name, name)

    # ---------- مفيش إجابات
    best, total, cur = plus.best_run(A)
    check("مفيش إجابات", (best, total, cur) == (0, 0, 0), (best, total, cur))
    text = plus.bestrun_text(A)
    check("النص بيشرح", "لسه ما جاوبتش" in text, text[:150])

    # ---------- صح صح صح غلط صح صح غلط
    seq = [True, True, True, False, True, True, False]
    for i, ok in enumerate(seq):
        db.record_answer(A, 1, i % 4, ok, "س")

    best, total, cur = plus.best_run(A)
    check("٧ إجابات", total == 7, total)
    check("أطول سلسلة ٣", best == 3, best)
    check("الحالية صفر", cur == 0, cur)

    text = plus.bestrun_text(A)
    check("النص فيه الأطول", "أطول سلسلة" in text and "3" in text, text[:300])
    check("النص فيه الإجمالي", "إجمالي إجاباتك" in text, text)
    check("النص فيه اتقطعت", "اتقطعت" in text, text)
    check("النص فيه فاضل", "فاضل" in text, text)

    # ---------- سلسلة حالية
    db.record_answer(A, 2, 0, True, "س")
    db.record_answer(A, 2, 1, True, "س")
    best, total, cur = plus.best_run(A)
    check("الحالية ٢", cur == 2, cur)
    check("الأطول لسه ٣", best == 3, best)
    text = plus.bestrun_text(A)
    check("النص فيه الحالية", "سلسلتك الحالية" in text, text)

    # ---------- منى منفصلة
    check("منى مفيش إجابات", plus.best_run(B)[1] == 0, plus.best_run(B))

    # ---------- مستويات بتلخبط الطلاب
    rows, total = plus.confusion_levels()
    check("مفيش ملاحظات", rows == [] and total == 0, (rows, total))
    text = plus.confusion_text()
    check("النص بيشرح", "لسه مفيش ملاحظات" in text, text[:150])

    plus.add_level_note(A, 2, "الجزء ده مش فاهمه")
    plus.add_level_note(A, 2, "تاني مرة أرجعله")
    plus.add_level_note(B, 2, "صعب شوية")
    plus.add_level_note(B, 5, "حاسس إني ضايع")

    rows, total = plus.confusion_levels()
    check("مستويين", len(rows) == 2 and total == 4, (rows, total))
    check("المستوى ٢ الأول بـ٣", int(rows[0]["level"]) == 2 and int(rows[0]["n"]) == 3, rows[0])
    check("طالبين على المستوى ٢", int(rows[0]["u"]) == 2, rows[0])
    check("المستوى ٥ في الآخر", int(rows[1]["level"]) == 5, rows[1])

    text = plus.confusion_text()
    check("النص فيه المستوى", "م2" in text, text[:300])
    check("النص فيه العدد", "3" in text, text)
    check("النص فيه نموذج ملاحظة", "💬" in text, text)
    check("النص فيه الإجمالي", "إجمالي الملاحظات" in text, text)

    # ---------- الأوامر
    handlers = [getattr(h, "commands", None) for h in plus.command_handlers()]
    check("الأمر /bestrun متسجل", any(c and "bestrun" in c for c in handlers), handlers)
    check("الأمر /confusion متسجل", any(c and "confusion" in c for c in handlers), handlers)

    print("")
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات السلسلة وملاحظات الطلاب ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(asyncio.get_event_loop().run_until_complete(run()))
