#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار قائمة الطلاب /roster وسؤال اليوم /qotd (كوريو).

    python tests/roster_qotd_test.py
"""
import asyncio
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
TMP = tempfile.mkdtemp(prefix="qureo-rq-")
os.environ["DB_PATH"] = str(Path(TMP) / "rq.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["ADMIN_IDS"] = "777"
os.environ["CERT_DIR"] = str(Path(TMP) / "certs")

import db  # noqa: E402
import plus  # noqa: E402

FAILS = []
A, B, Cc = 10091, 10092, 10093


def check(name, cond, extra=""):
    if cond:
        print("  ok  %s" % name)
    else:
        print("  FAIL %s %s" % (name, extra))
        FAILS.append(name)


async def run():
    db.init_db()
    plus.ensure()
    for uid, name in ((A, "أحمد"), (B, "منى"), (Cc, "سامي")):
        db.register_user(uid, name, "أولى ثانوي", "معهد", "01000000000")
        db.touch_student(uid, name, name)

    # ---------- قائمة الطلاب
    rows = plus.roster_rows()
    check("٣ طلاب", len(rows) == 3, rows)
    check("فيهم أحمد", any(r["name"] == "أحمد" for r in rows), rows)
    text = plus.roster_text()
    check("النص فيه طلاب كوريو", "طلاب كوريو" in text, text[:120])
    check("النص فيه الإجمالي", "إجمالي الطلاب" in text, text)

    # ---------- تقدم
    with db.connection() as c:
        c.execute("INSERT OR REPLACE INTO lesson_progress(user_id,level,lesson) VALUES(?,1,1)", (A,))
        c.execute("INSERT OR REPLACE INTO lesson_progress(user_id,level,lesson) VALUES(?,1,2)", (A,))
    db.record_answer(A, 1, 0, True, "س")
    db.record_answer(A, 1, 1, False, "س")

    rows = plus.roster_rows()
    me = [r for r in rows if r["uid"] == A][0]
    check("دروسين", me["lessons"] == 2, me)
    check("دقة ٥٠", me["acc"] == 50, me)
    text = plus.roster_text()
    check("النص فيه ٥٠٪", "50%" in text, text)
    check("النص فيه أحمد", "أحمد" in text, text)

    # ---------- الترتيب بالأحدث نشاطًا
    with db.connection() as c:
        c.execute("UPDATE students SET last_active=? WHERE user_id=?",
                  ((plus.today() - dt.timedelta(days=3)).isoformat(), B))
    with db.connection() as c:
        c.execute("UPDATE students SET last_active=? WHERE user_id=?",
                  (plus.today().isoformat(), A))
    rows = plus.roster_rows()
    check("الأحدث الأول", rows[0]["uid"] == A, rows)

    # ---------- سؤال اليوم
    lv, qi, q = plus.qotd_pick()
    check("في سؤال", q is not None, (lv, qi))
    check("سؤال MCQ", q.get("t") == "mcq" and q.get("options"), q.get("t"))
    lv2, qi2, _q2 = plus.qotd_pick()
    check("نفس السؤال في نفس اليوم", (lv, qi) == (lv2, qi2), ((lv, qi), (lv2, qi2)))

    text, kb = plus.qotd_view(A)
    check("النص فيه سؤال اليوم", "سؤال اليوم" in text, text[:200])
    check("فيه أزرار إجابات", kb is not None and len(kb.inline_keyboard) >= 2,
          kb and len(kb.inline_keyboard))
    datas = [b.callback_data for row in kb.inline_keyboard for b in row]
    check("زرار px:qotd:0", "px:qotd:0" in datas, datas)

    answer = int(q.get("answer", 0) or 0)
    text, _kb = plus.qotd_submit(A, answer)
    check("الإجابة الصح بتقول صح", "صح" in text, text[:200])
    check("بيبان توزيع الفصل", "الفصل جاوب" in text, text)
    check("فيه علامة صح على الصح", "✅" in text, text)

    # ---------- إجابة تانية مرفوضة (بيظهر النتيجة)
    other = (answer + 1) % len(q["options"])
    text2, _kb = plus.qotd_submit(A, other)
    check("الإجابة التانية مش بتغيّر", plus.qotd_answer_of(A)["opt"] == answer,
          plus.qotd_answer_of(A))

    # ---------- طالب تاني
    text_b, _kb = plus.qotd_submit(B, other)
    check("منى جاوبت غلط", "غلط" in text_b, text_b[:150])
    check("٢ في التوزيع", "2" in text_b, text_b)

    # ---------- الأوامر
    handlers = [getattr(h, "commands", None) for h in plus.command_handlers()]
    check("الأمر /roster متسجل", any(c and "roster" in c for c in handlers), handlers)
    check("الأمر /qotd متسجل", any(c and "qotd" in c for c in handlers), handlers)

    print("")
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات قائمة الطلاب وسؤال اليوم ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(asyncio.get_event_loop().run_until_complete(run()))
