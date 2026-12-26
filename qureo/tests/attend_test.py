#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: حضور الحصة /attend + /here + /attendhistory (كوريو).

    python tests/attend_test.py
"""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
TMP = tempfile.mkdtemp(prefix="qureo-at-")
os.environ["DB_PATH"] = str(Path(TMP) / "at.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["ADMIN_IDS"] = "777"
os.environ["CERT_DIR"] = str(Path(TMP) / "certs")

import db  # noqa: E402
import plus  # noqa: E402

FAILS = []
A, B, C = 220001, 220002, 220003
OWNER = 777


def check(name, cond, extra=""):
    if cond:
        print("  ok  %s" % name)
    else:
        print("  FAIL %s %s" % (name, extra))
        FAILS.append(name)


def main():
    db.init_db()
    plus.ensure()
    for uid, name in ((A, "ياسمين١٠"), (B, "عمر١٠"), (C, "سلمى١٠")):
        db.register_user(uid, name, "أولى ثانوي", "معهد", "0100000000%d" % (uid % 10))
        db.touch_student(uid, name, name)

    # ---------- قبل البدء
    check("مفيش حضور", plus.attend_state() is None, plus.attend_state())
    ok, msg = plus.attend_mark(A, "1234")
    check("حضور من غير حصة", ok is False and "مفيش حضور" in msg, msg)
    check("نص من غير حصة", "مفيش حضور شغال" in plus.attend_text(), plus.attend_text()[:200])

    # ---------- بدء الحصة
    ok, msg = plus.attend_start("1")
    d = plus.attend_state()
    check("بدأ الحضور", ok is True and d and d["open"] == 1, msg)
    check("أقل مدة ٥ دقايق", d["mins"] == 5, d)
    code = d["code"]
    check("الكود في الرسالة", code in msg, msg)

    ok, msg = plus.attend_mark(A, "0000")
    check("كود غلط", ok is False and "الكود غلط" in msg, msg)
    ok, msg = plus.attend_mark(A, code)
    check("حضور A اتسجل", ok is True and "اتسجل" in msg, msg)
    ok, msg = plus.attend_mark(A, code)
    check("مش بيتسجل مرتين", ok is False and "متسجل" in msg, msg)
    ok, msg = plus.attend_mark(B, code)
    check("حضور B اتسجل", ok is True, msg)

    rows = plus.attend_rows(d["session"])
    check("حضر ٢", len(rows) == 2, rows)
    check("الأسماء متجيبة", sorted(r["name"] for r in rows) == ["عمر١٠", "ياسمين١٠"], rows)

    txt = plus.attend_text()
    check("النص فيه الكود", code in txt, txt[:300])
    check("النص فيه حضر ٢", "2" in txt, txt[:300])
    check("النص فيه اللي لسه", "سلمى١٠" in txt, txt[:400])

    # ---------- انتهاء الوقت
    plus.attend_save({"code": code, "session": d["session"], "open": 1, "mins": 5,
                      "until": (plus.now() - dt.timedelta(minutes=1)).strftime(
                          "%Y-%m-%d %H:%M:%S")})
    ok, msg = plus.attend_mark(C, code)
    check("بعد الوقت مرفوض", ok is False and "خلص" in msg, msg)

    # ---------- القفل
    plus.attend_save({"code": code, "session": d["session"], "open": 1, "mins": 5,
                      "until": (plus.now() + dt.timedelta(minutes=5)).strftime(
                          "%Y-%m-%d %H:%M:%S")})
    txt = plus.attend_close()
    check("اتقفل", "اتقفل" in txt, txt[:200])
    check("الفايتين في النص", "سلمى١٠" in txt, txt[:400])
    check("الحالة مقفولة", (plus.attend_state() or {}).get("open") == 0, plus.attend_state())
    ok, msg = plus.attend_mark(C, code)
    check("مفيش تسجيل بعد القفل", ok is False, msg)
    check("قفل تاني مرفوض", "مفيش حضور" in plus.attend_close(), plus.attend_close()[:120])

    # ---------- السجل
    txt = plus.attend_history(A)
    check("سجل الطالب فيه ١ من ١", "1" in txt and "100%" in txt, txt[:300])
    txt = plus.attend_history(C)
    check("اللي غاب ٠٪", "0%" in txt, txt[:300])
    txt = plus.attend_history(OWNER)
    check("سجل المشرف فيه العدد", "عدد الحصص" in txt, txt[:300])
    check("سجل المشرف فيه الطلاب", "ياسمين١٠" in txt, txt[:400])

    # ---------- الأوامر متسجلة
    src = (ROOT / "plus.py").read_text(encoding="utf-8")
    for cmd in ("attend", "here", "attendhistory"):
        check("أمر /%s متسجل" % cmd, 'CommandHandler("%s"' % cmd in src)

    print()
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات حضور الحصة ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
