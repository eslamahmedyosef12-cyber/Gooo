#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: بحث شامل /searchall + هدف البطاقات في /week (كوريو).

    python tests/searchall_test.py
"""
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
TMP = tempfile.mkdtemp(prefix="qureo-sa-")
os.environ["DB_PATH"] = str(Path(TMP) / "sa.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["ADMIN_IDS"] = "777"
os.environ["CERT_DIR"] = str(Path(TMP) / "certs")
os.environ.pop("WEBAPP_URL", None)

import db  # noqa: E402
import plus  # noqa: E402

FAILS = []
A = 401501
B = 401502


def check(name, cond, extra=""):
    if cond:
        print("  ok  %s" % name)
    else:
        print("  FAIL %s %s" % (name, extra))
        FAILS.append(name)


def main():
    db.init_db()
    plus.ensure()
    db.register_user(A, "نبيل٦٣", "أولى ثانوي", "معهد", "01000000191")
    db.touch_student(A, "نبيل٦٣", "نبيل٦٣")
    db.register_user(B, "أيمن٦٣", "أولى ثانوي", "معهد", "01000000192")

    # فاضي
    r = plus.search_all(A, "")
    check("كلمة فاضية", r["word"] == "" and not r["lessons"], r)
    t = plus.search_all_text(A, "")
    check("بيطلب كلمة", "اكتب كلمة" in t, t[:150])

    t = plus.search_all_text(A, "zzzz")
    check("مفيش نتايج", "مفيش نتايج" in t, t[:200])

    # ملاحظة درس
    plus._ensure_lesson_notes()
    plus.set_lesson_note(A, 2, 1, "المتغيرات في جافاسكريبت لازم تبدأ بحرف")
    # غلطة
    pool = plus.mcq_pool(3)
    mlv, mqi = pool[0]
    plus._exec("INSERT OR REPLACE INTO mistakes(user_id, level, qidx, hits, mastered) "
               "VALUES(?,?,?,?,?)", (A, mlv, mqi, 2, 0))
    q = plus.q_of(mlv, mqi) or {}
    word = None
    for w in str(q.get("q") or "").split():
        if len(w) > 4:
            word = w.strip("؟?.,،")
            break

    check("لقيت كلمة", bool(word), word)
    if word:
        t = plus.search_all_text(A, word)
        check("فيه نتيجة", "لقيت" in t, t[:300])
        check("فيه الأخطاء", "أخطاء" in t, t[:600])

    t = plus.search_all_text(A, "المتغيرات")
    check("فيه الملاحظات", "ملاحظات" in t, t[:600])
    check("فيه النص", "جافاسكريبت" in t, t[:800])

    # هدف البطاقات في الأسبوع
    plus.set_card_goal(A, 5)
    plus._exec("INSERT OR REPLACE INTO px_srs(user_id,level,qidx,ease,interval_days,"
               "reps,lapses,due,last) VALUES(?,?,?,2.5,1,1,0,?,?)",
               (A, 1, 0, plus.today().isoformat(), plus.today().isoformat()))
    wk = plus.week_text(A)
    check("تقرير الأسبوع فيه البطاقات", "بطاقات النهارده" in wk, wk[:900])

    # حد تاني من غير هدف
    wb = plus.week_text(B)
    check("حد تاني مفيش", "بطاقات النهارده" not in wb, wb[:700])

    h = plus.help_lines()
    check("الدليل فيه searchall", "/searchall" in h)

    print()
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات البحث-الشامل ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
