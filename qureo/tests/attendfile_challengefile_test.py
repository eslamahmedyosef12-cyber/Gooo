#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /attendfile (كشف حضورك كملف) + /challengefile (ترتيب تحدي الفصل كملف) — كوريو.

    python tests/attendfile_challengefile_test.py
"""
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
TMP = tempfile.mkdtemp(prefix="qureo-atc-")
os.environ["DB_PATH"] = str(Path(TMP) / "atc.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["ADMIN_IDS"] = "777"
os.environ["CERT_DIR"] = str(Path(TMP) / "certs")

import db  # noqa: E402
import plus  # noqa: E402

FAILS = []
U = 370801
U2 = 370802


def check(name, cond, extra=""):
    if cond:
        print("  ok  %s" % name)
    else:
        print("  FAIL %s %s" % (name, extra))
        FAILS.append(name)


def main():
    db.init_db()
    plus.ensure()
    for uid, name in ((U, "يوسف"), (U2, "سارة")):
        db.register_user(uid, name, "تالتة ثانوي", "معهد", "01000000001")
        db.touch_student(uid, name, name)
    t = plus.today()

    # ---------- ١) كشف الحضور: مفيش حصص
    path, info = plus.attend_slip(U)
    check("مفيش حصص: مفيش ملف", path is None, info)
    check("الرسالة بتوجه لـ /here", "/here" in info, info)

    # ---------- ٢) كشف الحضور: ٣ حصص، حضر واحدة
    plus._ensure_attend()
    plus._exec("INSERT INTO px_attend(session,user_id,at) VALUES(?,?,?)",
               ("%s 10:00:00.000" % t.isoformat(), U, "%s 10:04:00" % t.isoformat()))
    plus._exec("INSERT INTO px_attend(session,user_id,at) VALUES(?,?,?)",
               ("%s 10:00:00.000" % t.isoformat(), U2, "%s 10:06:00" % t.isoformat()))
    for clock in ("17:00:00", "19:00:00"):
        plus._exec("INSERT INTO px_attend(session,user_id,at) VALUES(?,?,?)",
                   ("%s %s.000" % (t.isoformat(), clock), U2,
                    "%s %s" % (t.isoformat(), clock)))
    path, info = plus.attend_slip(U)
    check("الكشف اتجهّز", bool(path), info)
    check("اسم الملف", info == "attend-slip.txt", info)
    body = Path(path).read_text(encoding="utf-8")
    check("فيه العنوان", "كشف حضورك" in body, body[:200])
    check("فيه التاريخ", t.isoformat() in body, body[:300])
    check("فيه حاضر", "حاضر ✅" in body, body[:400])
    check("فيه غايب", "غايب ❌" in body, body[:400])
    check("فيه النسبة 33%", "حضرت 1 من 3 حصة (33%)" in body, body[:600])
    check("فيه تحذير الحضور", "حضورك واطي" in body, body[:600])

    # ---------- ٣) حضور أحسن: مفيش تحذير فوق ٧٠
    plus._exec("INSERT INTO px_attend(session,user_id,at) VALUES(?,?,?)",
               ("%s 17:00:00.000" % t.isoformat(), U, "%s 17:02:00" % t.isoformat()))
    path, info = plus.attend_slip(U)
    body = Path(path).read_text(encoding="utf-8")
    check("حضرت 2 من 3 (67%)", "حضرت 2 من 3 حصة (67%)" in body, body[-200:])
    check("لسه فيه تحذير تحت 70", "حضورك واطي" in body, body[-200:])
    plus._exec("INSERT INTO px_attend(session,user_id,at) VALUES(?,?,?)",
               ("%s 19:00:00.000" % t.isoformat(), U, "%s 19:02:00" % t.isoformat()))
    path, info = plus.attend_slip(U)
    body = Path(path).read_text(encoding="utf-8")
    check("حضرت 3 من 3 (100%)", "حضرت 3 من 3 حصة (100%)" in body, body[-200:])
    check("مفيش تحذير فوق 70", "حضورك واطي" not in body, body[-200:])
    check("الأمر متسجل", plus.cmd_attendfile in [getattr(h, "callback", None)
                                               for h in plus.command_handlers()])

    # ---------- ٤) تحدي الفصل: مفيش مشاركات
    path, info = plus.challenge_file()
    check("مفيش مشاركات: مفيش ملف", path is None, info)
    check("الرسالة بتوجه لـ /daily", "/daily" in info, info)

    # ---------- ٥) تحدي الفصل: مشاركات
    for _ in range(3):
        plus._exec("INSERT INTO px_events(user_id,kind,data,ts) VALUES(?,?,?,?)",
                   (U, "daily_answer", "1:ok", t.isoformat()))
    plus._exec("INSERT INTO px_events(user_id,kind,data,ts) VALUES(?,?,?,?)",
               (U2, "daily_answer", "1:ok", t.isoformat()))
    ok, msg = plus.set_class_quest(20)
    check("هدف التحدي اتحدد", ok is True, msg)
    path, info = plus.challenge_file()
    check("ملف التحدي اتجهّز", bool(path), info)
    check("اسم ملف التحدي", info == "class-challenge.txt", info)
    body = Path(path).read_text(encoding="utf-8")
    check("فيه العنوان", "ترتيب تحدي الفصل" in body, body[:200])
    check("فيه هدف التحدي", "التحدي: 20 إجابة" in body, body[:300])
    check("فيه الأول بالاسم", "يوسف" in body, body[:400])
    check("فيه التاني بالاسم", "سارة" in body, body[:400])
    check("فيه ترقيم", "1) يوسف — 3 إجابة" in body, body[:400])
    check("فيه التاني مرقّم", "2) سارة — 1 إجابة" in body, body[:400])
    check("الأمر متسجل", plus.cmd_challengefile in [getattr(h, "callback", None)
                                                  for h in plus.command_handlers()])

    print()
    if FAILS:
        print("FAILED %d: %s" % (len(FAILS), ", ".join(FAILS)))
        return 1
    print("كل الاختبارات عدّت ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
