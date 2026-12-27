#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: آخر مشروع /projectlast + تلميحات درس /exhints (كوريو).

    python tests/projectlast_exhints_test.py
"""
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
TMP = tempfile.mkdtemp(prefix="qureo-pl-")
os.environ["DB_PATH"] = str(Path(TMP) / "pl.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["ADMIN_IDS"] = "777"
os.environ["CERT_DIR"] = str(Path(TMP) / "certs")
os.environ.pop("WEBAPP_URL", None)

import db  # noqa: E402
import plus  # noqa: E402
from content import level as clevel  # noqa: E402

FAILS = []
A = 365001


def check(name, cond, extra=""):
    if cond:
        print("  ok  %s" % name)
    else:
        print("  FAIL %s %s" % (name, extra))
        FAILS.append(name)


def main():
    db.init_db()
    plus.ensure()
    db.register_user(A, "هبة٢٢", "أولى ثانوي", "معهد", "01000000014")
    db.touch_student(A, "هبة٢٢", "هبة٢٢")

    # ---------- آخر مشروع
    check("مفيش مشاريع", "لسه مفيش مشاريع" in plus.project_last_text(A),
          plus.project_last_text(A)[:150])

    plus._exec("INSERT INTO projects(user_id,name,language,code,created,updated) "
               "VALUES(?,?,?,?,?,?)",
               (A, "قديم", "python", "a=1", "2026-12-01 10:00:00", "2026-12-02 10:00:00"))
    plus._exec("INSERT INTO projects(user_id,name,language,code,created,updated) "
               "VALUES(?,?,?,?,?,?)",
               (A, "جديد", "javascript", "console.log(1)", "2026-12-10 10:00:00",
                "2026-12-25 10:00:00"))

    last = plus.project_last_text(A)
    check("عنوان آخر مشروع", "آخر مشروع شغلت عليه" in last, last[:200])
    check("فيه الأحدث", "جديد" in last, last[:400])
    check("مش القديم", "قديم" not in last, last[:400])

    # ---------- تلميحات الدرس
    ls = None
    for i, lesson in enumerate(clevel(1)["lessons"], 1):
        ex = [b for b in lesson["blocks"] if b.get("t") == "ex"]
        if len(ex) >= 2:
            ls = i
            break
    check("فيه درس بتمارين", ls is not None, ls)
    idx = plus.ex_list(1, ls)
    hints = [str(clevel(1)["lessons"][ls - 1]["blocks"][j].get("hint") or "").strip()
             for j in idx]

    txt = plus.lesson_hints_text(A, 1, ls)
    check("عنوان التلميحات", "تلميحات تمارين م1" in txt, txt[:200])
    check("فيه العدد", "من <b>%d</b> تمرين" % len(idx) in txt, txt[:600])
    if any(hints):
        first_hint = [h for h in hints if h][0]
        check("فيه تلميح فعلي", first_hint[:20] in txt, txt[:800])
    check("فيه فتح التمارين", "/exercises 1 %d" % ls in txt, txt[:800])

    check("مدخلات غلط", "exhints 2 3" in plus.lesson_hints_text(A, "x", "y"),
          plus.lesson_hints_text(A, "x", "y")[:120])
    check("درس مش موجود", "مش موجود" in plus.lesson_hints_text(A, 1, 999),
          plus.lesson_hints_text(A, 1, 999)[:120])
    bare = None
    for i, lesson in enumerate(clevel(1)["lessons"], 1):
        if not [b for b in lesson["blocks"] if b.get("t") == "ex"]:
            bare = i
            break
    if bare:
        check("درس من غير تمارين", "مفيهوش تمارين" in plus.lesson_hints_text(A, 1, bare),
              plus.lesson_hints_text(A, 1, bare)[:120])

    print()
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات آخر مشروع وتلميحات الدرس ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
