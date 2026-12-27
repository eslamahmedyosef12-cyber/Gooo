#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: تلميح تمرين /hint + الحل المرجعي /solution (كوريو).

    python tests/hint_solution_test.py
"""
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
TMP = tempfile.mkdtemp(prefix="qureo-hs-")
os.environ["DB_PATH"] = str(Path(TMP) / "hs.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["ADMIN_IDS"] = "777"
os.environ["CERT_DIR"] = str(Path(TMP) / "certs")

import db  # noqa: E402
import plus  # noqa: E402
from content import level as clevel  # noqa: E402

FAILS = []
A = 310001


def check(name, cond, extra=""):
    if cond:
        print("  ok  %s" % name)
    else:
        print("  FAIL %s %s" % (name, extra))
        FAILS.append(name)


def find_lesson(with_hint=False, with_solution=False, min_ex=1):
    for lv in (1, 2):
        for ls, lesson in enumerate(clevel(lv)["lessons"], 1):
            ex = [b for b in lesson["blocks"] if b.get("t") == "ex"]
            if len(ex) < min_ex:
                continue
            if with_hint and not any(str(b.get("hint") or "").strip() for b in ex):
                continue
            if with_solution and not any(b.get("solution") for b in ex):
                continue
            return lv, ls, ex
    return None, None, None


def main():
    db.init_db()
    plus.ensure()
    db.register_user(A, "سارة٢٢", "أولى ثانوي", "معهد", "01000000009")
    db.touch_student(A, "سارة٢٢", "سارة٢٢")

    lv, ls, ex = find_lesson(with_hint=True, with_solution=True, min_ex=1)
    check("فيه درس بتلميح وحل", lv is not None, (lv, ls))
    if not lv:
        return 1

    # ---------- التلميح
    txt = plus.hint_text(A, lv, ls)
    check("عنوان التلميح", "تلميح م%d" % lv in txt, txt[:200])
    hint = next((str(b.get("hint")) for b in ex if str(b.get("hint") or "").strip()), "")
    check("فيه نص التلميح", hint[:20] in txt, txt[:400])
    check("فيه فتح التمرين", "/practice %d %d" % (lv, ls) in txt, txt[:600])

    # ---------- الحل
    stxt = plus.solution_text(A, lv, ls)
    check("عنوان الحل", "حل تمرين" in stxt, stxt[:200])
    sol = next((b.get("solution") for b in ex if b.get("solution")), [])
    check("فيه سطر الحل", str(sol[0])[:20] in stxt, stxt[:400])

    # ---------- تمرين معيّن
    t2 = plus.hint_text(A, lv, ls, 1)
    check("تمرين 1 محدد", "تمرين 1 من" in t2, t2[:200])

    # ---------- مدخلات غلط
    check("مدخلات غلط", "hint 2 3" in plus.hint_text(A, "x", "y"), plus.hint_text(A, "x", "y")[:120])
    check("درس مش موجود", "مش موجود" in plus.hint_text(A, lv, 999), plus.hint_text(A, lv, 999)[:120])
    check("مستوى مش موجود", "مش موجود" in plus.solution_text(A, 999, 1),
          plus.solution_text(A, 999, 1)[:120])

    # ---------- درس من غير تمارين
    bare = None
    for i, lesson in enumerate(clevel(1)["lessons"], 1):
        if not [b for b in lesson["blocks"] if b.get("t") == "ex"]:
            bare = i
            break
    if bare:
        check("درس من غير تمارين", "مفيهوش تمارين" in plus.hint_text(A, 1, bare),
              plus.hint_text(A, 1, bare)[:120])

    # ---------- درس من غير حل مرجعي
    lv2, ls2, ex2 = find_lesson(with_hint=False, min_ex=1)
    empty_sol = None
    for lv3 in (1, 2, 3):
        for ls3, lesson in enumerate(clevel(lv3)["lessons"], 1):
            for b in lesson["blocks"]:
                if b.get("t") == "ex" and not b.get("solution"):
                    empty_sol = (lv3, ls3)
                    break
            if empty_sol:
                break
        if empty_sol:
            break
    if empty_sol:
        out = plus.solution_text(A, empty_sol[0], empty_sol[1])
        check("تمرين من غير حل", "مفيهوش حل مرجعي" in out or "الحل المرجعي" in out, out[:200])

    print()
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات التلميح والحل ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
