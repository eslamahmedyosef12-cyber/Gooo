#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /levelslip (كشف تقدم المستويات) + /mistakeslip (كراسة الأخطاء) — كوريو.

    python tests/levelslip_mistakeslip_test.py
"""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
TMP = tempfile.mkdtemp(prefix="qureo-lms-")
os.environ["DB_PATH"] = str(Path(TMP) / "lms.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["ADMIN_IDS"] = "777"
os.environ["CERT_DIR"] = str(Path(TMP) / "certs")

import db  # noqa: E402
import plus  # noqa: E402

FAILS = []
U = 371401


def check(name, cond, extra=""):
    if cond:
        print("  ok  %s" % name)
    else:
        print("  FAIL %s %s" % (name, extra))
        FAILS.append(name)


def main():
    db.init_db()
    plus.ensure()
    db.register_user(U, "يوسف", "تالتة ثانوي", "معهد", "01000000001")
    db.touch_student(U, "يوسف", "يوسف")
    t = plus.today()

    # ---------- ١) كشف المستويات: طالب جديد
    path, info = plus.levels_slip_file(U)
    check("مستويات: اتجهّز", bool(path), info)
    check("مستويات: اسم الملف", info == "levels-slip.txt", info)
    body = Path(path).read_text(encoding="utf-8")
    check("مستويات: فيه العنوان", "كشف تقدمي في المستويات" in body, body[:200])
    check("مستويات: مفيش نشاط", "لسه ما بدأتش أي مستوى" in body, body[:400])

    # ---------- ٢) كشف المستويات: نشاط
    db.mark_lesson(U, 3, 1)
    db.mark_lesson(U, 3, 2)
    plus._exec("INSERT OR REPLACE INTO quiz_answers(user_id,level,qidx,correct) VALUES(?,?,?,?)",
               (U, 3, 0, 1))
    plus._exec("INSERT OR REPLACE INTO quiz_answers(user_id,level,qidx,correct) VALUES(?,?,?,?)",
               (U, 3, 1, 0))
    plus._exec("INSERT OR REPLACE INTO mistakes(user_id,level,qidx,hits,mastered,seen_at) "
               "VALUES(?,?,?,?,?,?)", (U, 3, 1, 2, 0, t.isoformat()))
    plus.set_level_exam(U, 3, (t + dt.timedelta(days=5)).isoformat())
    path, info = plus.levels_slip_file(U)
    body = Path(path).read_text(encoding="utf-8")
    check("مستويات: فيه المستوى 3", "مستوى 3" in body, body[:400])
    check("مستويات: فيه الدروس", "الدروس: 2 من" in body, body[:500])
    check("مستويات: فيه الأسئلة", "الأسئلة: 2 · الدقة 50%" in body, body[:600])
    check("مستويات: فيه الأخطاء", "أخطاء مفتوحة: 1" in body, body[:700])
    check("مستويات: فيه الامتحان", "فاضل 5 يوم" in body, body[:800])
    check("مستويات: عدد المستويات النشطة", "مستويات فيها نشاط: 1" in body, body[-300:])

    # ---------- ٣) كراسة الأخطاء: فاضية
    plus._exec("DELETE FROM mistakes WHERE user_id=?", (U,))
    path, info = plus.mistakes_slip_file(U)
    check("كراسة: مفيش أخطاء", path is None, info)
    check("كراسة: الرسالة", "مفيش أخطاء مفتوحة" in info, info)

    # ---------- ٤) كراسة الأخطاء: بيانات
    plus._exec("INSERT OR REPLACE INTO mistakes(user_id,level,qidx,hits,mastered,seen_at) "
               "VALUES(?,?,?,?,?,?)", (U, 3, 1, 2, 0, t.isoformat()))
    plus._exec("INSERT OR REPLACE INTO mistakes(user_id,level,qidx,hits,mastered,seen_at) "
               "VALUES(?,?,?,?,?,?)", (U, 2, 4, 5, 0, t.isoformat()))
    plus._exec("INSERT OR REPLACE INTO mistakes(user_id,level,qidx,hits,mastered,seen_at) "
               "VALUES(?,?,?,?,?,?)", (U, 2, 6, 1, 0, t.isoformat()))
    plus._exec("INSERT OR REPLACE INTO mistakes(user_id,level,qidx,hits,mastered,seen_at) "
               "VALUES(?,?,?,?,?,?)", (U, 4, 0, 3, 1, t.isoformat()))
    path, info = plus.mistakes_slip_file(U)
    check("كراسة: اتجهّزت", bool(path), info)
    check("كراسة: اسم الملف", info == "mistakes-slip.txt", info)
    body = Path(path).read_text(encoding="utf-8")
    check("كراسة: فيه العنوان", "كراسة أخطائي" in body, body[:200])
    check("كراسة: مستوى 2", "مستوى 2 — 2 غلطة مفتوحة" in body, body[:400])
    check("كراسة: مستوى 3", "مستوى 3 — 1 غلطة مفتوحة" in body, body[:500])
    check("كراسة: المقفول مستبعد", "مستوى 4" not in body, body[:600])
    check("كراسة: السؤال مرقّم من ١", "سؤال 5 (كررتها 5 مرة)" in body, body[:500])
    check("كراسة: الترتيب بالتكرار", body.index("سؤال 5") < body.index("سؤال 7"), body[:500])
    check("كراسة: الإجمالي", "إجمالي الأخطاء المفتوحة: 3" in body, body[-300:])
    check("كراسة: فيه علامة التعلّم", "☐" in body, body[:500])

    # ---------- ٥) الأوامر متسجلة
    cbs = [getattr(h, "callback", None) for h in plus.command_handlers()]
    check("أمر levelslip متسجل", plus.cmd_levelslip in cbs, "")
    check("أمر mistakeslip متسجل", plus.cmd_mistakeslip in cbs, "")

    print()
    if FAILS:
        print("FAILED %d: %s" % (len(FAILS), ", ".join(FAILS)))
        return 1
    print("كل الاختبارات عدّت ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
