#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /classaward (طالب الأسبوع) + /classreward (مكافأة التحدي) — كوريو.

    python tests/classaward_classreward_test.py
"""
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
TMP = tempfile.mkdtemp(prefix="qureo-car-")
os.environ["DB_PATH"] = str(Path(TMP) / "car.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["ADMIN_IDS"] = "777"
os.environ["CERT_DIR"] = str(Path(TMP) / "certs")

import db  # noqa: E402
import plus  # noqa: E402

FAILS = []
A = 310501
B = 310502


def check(name, cond, extra=""):
    if cond:
        print("  ok  %s" % name)
    else:
        print("  FAIL %s %s" % (name, extra))
        FAILS.append(name)


def main():
    db.init_db()
    plus.ensure()
    for uid, name in ((A, "يوسف"), (B, "مريم")):
        db.register_user(uid, name, "تالتة ثانوي", "معهد", "0100000000%d" % (uid % 10))
        db.touch_student(uid, name, name)

    # ---------- ١) مفيش نشاط
    txt = plus.class_award_text()
    check("مفيش نشاط", "مفيش نشاط مسجل" in txt, txt[:200])
    check("أرجع لستة فاضية", plus.class_award_rows() == [], plus.class_award_rows())

    # ---------- ٢) نشاط: مريم إجابات + حضور، يوسف محاكاة
    ts = plus.now().strftime("%Y-%m-%d %H:%M:%S")
    for _ in range(6):
        plus._exec("INSERT INTO px_events(user_id,kind,data,ts) VALUES(?,?,?,?)",
                   (B, "qotd", "ok", ts))
    plus._ensure_attend()
    for i in range(2):
        plus._exec("INSERT OR IGNORE INTO px_attend(session,user_id,at) VALUES(?,?,?)",
                   ("2026-12-3%d 10:00:00.000" % i, B, ts))
    plus._exec("INSERT INTO px_mock(user_id,picked,answers,started,deadline,state,score,total)"
               " VALUES(?,?,?,?,?,?,?,?)", (A, "[]", "{}", ts, ts, "done", 8, 10))

    rows = plus.class_award_rows()
    check("طالبين في الترتيب", len(rows) == 2, rows)
    by = {r["uid"]: r for r in rows}
    check("يوسف عنده محاكاة", by[A]["mocks"] == 1, by[A])
    check("مريم عندها ٦ إجابات", by[B]["answers"] == 6, by[B])
    check("مريم عندها حضورين", by[B]["attend"] == 2, by[B])
    check("نقاط مريم ١٢", by[B]["score"] == 12, by[B])
    check("نقاط يوسف ٥", by[A]["score"] == 5, by[A])
    check("مريم الأول", rows[0]["uid"] == B, rows[0])

    txt = plus.class_award_text()
    check("النص فيه الفايز", "الفايز" in txt and "مريم" in txt, txt[:300])
    check("النص فيه النقاط", "12" in txt, txt[:300])
    check("النص فيه التفاصيل", "إجابة صح" in txt and "حصة حضور" in txt, txt[:500])
    check("النص فيه التلميح", "classquest" in txt, txt[-200:])

    # ---------- ٣) مكافأة التحدي
    txt = plus.class_reward_text()
    check("مفيش مكافأة", "مفيش مكافأة" in txt, txt[:200])
    ok, msg = plus.class_reward_set("")
    check("نص فاضي مرفوض", ok is False, msg)
    ok, msg = plus.class_reward_set("رحلة آخر السنة")
    check("المكافأة اتحددت", ok is True, msg)
    check("المكافأة محفوظة", plus.class_reward_get() == "رحلة آخر السنة",
          plus.class_reward_get())

    txt = plus.class_reward_text()
    check("النص فيها المكافأة", "رحلة آخر السنة" in txt, txt[:300])
    check("النص فيها الهدف مش متحدد", "classquest" in txt, txt[:400])

    # ---------- ٤) المكافأة بتظهر في تحدي الفصل
    plus.set_class_quest("5")
    txt = plus.class_quest_text(B)
    check("التحدي فيه المكافأة", "رحلة آخر السنة" in txt, txt[:600])
    check("التحدي فيه التقدم", "وصلنا" in txt, txt[:400])

    txt = plus.class_reward_text()
    check("النص فيها التقدم", "التقدم" in txt, txt[:400])

    ok, msg = plus.class_reward_set("off")
    check("المكافأة اتشالت", ok is True and "اتشالت" in msg, msg)
    check("مفيش مكافأة بعد المسح", plus.class_reward_get() == "", plus.class_reward_get())
    txt = plus.class_quest_text(B)
    check("التحدي مش فيه مكافأة", "رحلة آخر السنة" not in txt, txt[:600])

    print()
    if FAILS:
        print("FAILED %d: %s" % (len(FAILS), ", ".join(FAILS)))
        return 1
    print("كل الاختبارات عدّت ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
