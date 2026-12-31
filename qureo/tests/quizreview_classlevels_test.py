#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /quizreview (مراجعة آخر كويز) + /classlevels (توزيع الفصل) — كوريو.

    python tests/quizreview_classlevels_test.py
"""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
TMP = tempfile.mkdtemp(prefix="qureo-qr-")
os.environ["DB_PATH"] = str(Path(TMP) / "qr.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["ADMIN_IDS"] = "777"
os.environ["CERT_DIR"] = str(Path(TMP) / "certs")

import db  # noqa: E402
import plus  # noqa: E402

FAILS = []
A = 220501
B = 220502
C = 220503


def check(name, cond, extra=""):
    if cond:
        print("  ok  %s" % name)
    else:
        print("  FAIL %s %s" % (name, extra))
        FAILS.append(name)


def qa(uid, level, qidx, correct, at):
    plus._exec("INSERT OR REPLACE INTO quiz_answers(user_id,level,qidx,correct,answered_at) "
               "VALUES(?,?,?,?,?)", (uid, level, qidx, correct, at))


def main():
    db.init_db()
    plus.ensure()
    for uid, name in ((A, "يوسف"), (B, "مريم"), (C, "كريم")):
        db.register_user(uid, name, "تالتة ثانوي", "معهد", "0100000000%d" % (uid % 10))
        db.touch_student(uid, name, name)
    now = dt.datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S")
    old = (dt.datetime.utcnow() - dt.timedelta(hours=3)).strftime("%Y-%m-%d %H:%M:%S")
    mid = (dt.datetime.utcnow() - dt.timedelta(minutes=4)).strftime("%Y-%m-%d %H:%M:%S")
    prev = (dt.datetime.utcnow() - dt.timedelta(minutes=9)).strftime("%Y-%m-%d %H:%M:%S")

    # ---------- ١) مفيش كويز لسه
    check("من غير إجابات: مفيش جلسة", plus.last_quiz_session(A) is None)
    txt = plus.quiz_review_text(A)
    check("النص بيقول لسه ما جاوبتش", "لسه ما جاوبتش" in txt, txt[:200])

    # ---------- ٢) جلسة كويز مستوى ٣: ٢ صح و١ غلط + سؤال كود غلط
    lv = 3
    data = plus.C.level(lv)
    quiz = data.get("quiz") or []
    mcq = [i for i, q in enumerate(quiz) if q.get("t") == "mcq" and q.get("options")]
    code = [i for i, q in enumerate(quiz) if q.get("t") != "mcq"]
    check("مستوى ٣ فيه أسئلة اختيار", len(mcq) >= 2, mcq)
    check("مستوى ٣ فيه سؤال كود", len(code) >= 1, code)
    good, bad = mcq[0], mcq[1]
    qa(A, lv, good, 1, mid)
    qa(A, lv, bad, 0, now)
    qa(A, lv, code[0], 0, prev)
    qa(A, lv, 9, 0, old)        # خارج نافذة الجلسة (٣ ساعات)
    qa(A, 2, good, 0, prev)     # مستوى تاني — مش من الجلسة

    sess = plus.last_quiz_session(A)
    check("الجلسة على مستوى ٣", sess and sess["level"] == lv, sess and sess["level"])
    check("الجلسة فيها ٣ إجابات بس", sess and len(sess["rows"]) == 3,
          sess and len(sess["rows"]))

    d = plus.quiz_review(A)
    check("عدد إجابات الكويز ٣", d["n"] == 3, d["n"])
    check("صح ١", d["ok"] == 1, d["ok"])
    check("الدقة ٣٣٪", d["acc"] is not None and int(round(d["acc"])) == 33, d["acc"])
    check("غلطة اختيار واحدة معروضة", len(d["wrong"]) == 1, d["wrong"])
    check("سؤال الكود اتحسب مخفي", d["hidden"] == 1, d["hidden"])
    check("السؤال المعروض هو الغلط", d["wrong"][0]["qidx"] == bad, d["wrong"][0])

    txt = plus.quiz_review_text(A)
    check("النص فيه المستوى", "مستوى <b>3</b>" in txt, txt[:300])
    check("النص فيه النتيجة ١/٣", "1/3" in txt, txt[:300])
    check("النص فيه رقم السؤال", ("سؤال %d" % (bad + 1)) in txt, txt[:600])
    check("النص فيه الشرح", "why" not in txt and len(txt) > 200, txt[:600])
    check("النص فيه تنبيه سؤال الكود", "سؤال كود" in txt, txt[-300:])
    check("النص فيه نصيحة تدريب", "/repeatwrong" in txt, txt[-300:])
    q_bad = quiz[bad]
    check("النص فيه نص السؤال", str(q_bad.get("q") or "")[:20] in txt, txt[:600])

    # ---------- ٣) كويز كله صح
    D = 220504
    db.register_user(D, "سلمى", "تالتة ثانوي", "معهد", "01000000009")
    db.touch_student(D, "سلمى", "سلمى")
    qa(D, lv, good, 1, now)
    qa(D, lv, bad, 1, mid)
    d2 = plus.quiz_review(D)
    check("كله صح: صفر غلطات", d2["n"] == 2 and d2["ok"] == 2 and not d2["wrong"], d2)
    txt2 = plus.quiz_review_text(D)
    check("النص بيهنّي", "كل إجاباتك صح" in txt2, txt2[:300])

    # ---------- ٤) توزيع الفصل
    plus._exec("UPDATE students SET last_level=? WHERE user_id=?", (2, A))
    plus._exec("UPDATE students SET last_level=? WHERE user_id=?", (2, B))
    plus._exec("UPDATE students SET last_level=? WHERE user_id=?", (3, C))
    plus._exec("UPDATE students SET last_level=NULL WHERE user_id=?", (D,))
    rows = plus.class_levels()
    by = {r["level"]: r["students"] for r in rows}
    check("مستوى ١ فيه اللي من غير مستوى", by.get(1) == 1, by)
    check("مستوى ٢ فيه ٢ طالب", by.get(2) == 2, by)
    check("مستوى ٣ فيه ١ طالب", by.get(3) == 1, by)
    lv2 = [r for r in rows if r["level"] == 2][0]
    check("مستوى ٢ عنده إجابات", lv2["answers"] >= 1, lv2)

    txt3 = plus.class_levels_text()
    check("النص فيه توزيع", "توزيع الفصل" in txt3, txt3[:200])
    check("النص فيه مستوى ٢", "مستوى <b>2</b>" in txt3, txt3[:600])
    check("النص فيه متوسط الفصل", "متوسط الفصل" in txt3, txt3[-300:])
    check("المتوسط ٢٫٠", "2.0" in txt3, txt3[-300:])
    check("النص فيه أكبر تجمع", "أكبر تجمع" in txt3, txt3[-300:])

    print()
    if FAILS:
        print("FAILED %d: %s" % (len(FAILS), ", ".join(FAILS)))
        return 1
    print("كل الاختبارات عدّت ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
