#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: فحص البوت /health + تصدير الفصل /classexport (كوريو).

    python tests/health_classexport_test.py
"""
import json
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
TMP = tempfile.mkdtemp(prefix="qureo-hc-")
os.environ["DB_PATH"] = str(Path(TMP) / "hc.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["ADMIN_IDS"] = "777"
os.environ["CERT_DIR"] = str(Path(TMP) / "certs")

import db  # noqa: E402
import plus  # noqa: E402

FAILS = []
A, B = 225001, 225002


def check(name, cond, extra=""):
    if cond:
        print("  ok  %s" % name)
    else:
        print("  FAIL %s %s" % (name, extra))
        FAILS.append(name)


def main():
    db.init_db()
    plus.ensure()

    # ---------- health على قاعدة فاضية
    h = plus.health_stats()
    check("مفيش طلاب", h["students"] == 0, h)
    check("مفيش واجبات", h["assignments"] == 0, h)
    check("مفيش أسئلة", h["q_open"] == 0, h)
    txt = plus.health_text()
    check("النص بيقول مفيش طلاب", "مفيش طلاب" in txt, txt[:400])
    check("النص فيه الطلاب", "الطلاب" in txt, txt[:300])

    # ---------- بعد بيانات
    for uid, name in ((A, "ياسمين١٥"), (B, "عمر١٥")):
        db.register_user(uid, name, "أولى ثانوي", "معهد", "0100000000%d" % (uid % 10))
        db.touch_student(uid, name, name)
        plus._exec("UPDATE students SET last_active=? WHERE user_id=?",
                   (plus.now().strftime("%Y-%m-%d %H:%M:%S"), uid))
    plus.create_assignment(1, 1, 3, due=plus.today().isoformat())
    plus.ask_teacher(A, "سؤال")
    plus._exec("INSERT OR REPLACE INTO mistakes(user_id,level,qidx,hits,mastered,seen_at) "
               "VALUES(?,?,?,?,?,?)", (A, 1, 1, 1, 0, "2026-12-26 09:00:00"))
    plus.srs_add_pairs(A, [(1, 0)])
    plus.set_lesson_note(A, "1", "1", "ملاحظة")

    h = plus.health_stats()
    check("طلاب ٢", h["students"] == 2, h)
    check("نشطين النهارده", h["active_today"] == 2, h)
    check("واجب واحد", h["assignments"] == 1, h)
    check("سؤال مفتوح", h["q_open"] == 1, h)
    check("أخطاء مفتوحة", h["mistakes_open"] == 1, h)
    check("بطاقة واحدة", h["srs_cards"] == 1, h)
    check("ملاحظة درس", h["lesson_notes"] == 1, h)

    plus.attend_start("15")
    h = plus.health_stats()
    check("حضور مفتوح", h["attend_open"] is True, h)
    txt = plus.health_text()
    check("النص بيحذر من الحضور", "attend end" in txt, txt[:600])

    plus.live_quiz_start("1")
    txt = plus.health_text()
    check("النص بيحذر من المسابقة", "/livequiz end" in txt, txt[:700])
    plus.live_quiz_end()
    plus.attend_close()
    h = plus.health_stats()
    check("اتقفلوا", h["attend_open"] is False and h["quiz_open"] is False, h)

    # ---------- classexport
    data = plus.class_export_bytes()
    payload = json.loads(data.decode("utf-8"))
    check("الملف JSON", isinstance(payload, dict), type(payload))
    check("فيه الطلاب", len(payload["students"]) == 2, payload.get("students"))
    check("فيه الاسم", any(s["name"] == "ياسمين١٥" for s in payload["students"]),
          payload["students"])
    check("فيه الفحص", "students" in payload["health"], payload.get("health"))
    check("فيه الواجبات", len(payload["assignments"]) == 1, payload.get("assignments"))
    check("فيه الأسئلة", len(payload["open_questions"]) == 1, payload.get("open_questions"))
    check("فيه الحضور", isinstance(payload["attendance_by_week"], list),
          payload.get("attendance_by_week"))
    check("فيه وقت التوليد", bool(payload.get("generated")), payload.get("generated"))

    # ---------- الأوامر متسجلة
    src = (ROOT / "plus.py").read_text(encoding="utf-8")
    for cmd in ("health", "classexport"):
        check("أمر /%s متسجل" % cmd, 'CommandHandler("%s"' % cmd in src)

    print()
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات فحص البوت وتصدير الفصل ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
