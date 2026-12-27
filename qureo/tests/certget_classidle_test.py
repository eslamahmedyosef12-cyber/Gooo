#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: شهادة برمزها /certget + طلاب نايمين /classidle (كوريو).

    python tests/certget_classidle_test.py
"""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
TMP = tempfile.mkdtemp(prefix="qureo-cg-")
os.environ["DB_PATH"] = str(Path(TMP) / "cg.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["ADMIN_IDS"] = "777"
os.environ["CERT_DIR"] = str(Path(TMP) / "certs")
os.environ.pop("WEBAPP_URL", None)

import db  # noqa: E402
import plus  # noqa: E402

FAILS = []
A = 398401
B = 398402


def check(name, cond, extra=""):
    if cond:
        print("  ok  %s" % name)
    else:
        print("  FAIL %s %s" % (name, extra))
        FAILS.append(name)


def set_active(uid, day):
    plus._exec("UPDATE students SET last_active=? WHERE user_id=?", (day, uid))


def main():
    db.init_db()
    plus.ensure()
    db.register_user(A, "مريم٢٧", "أولى ثانوي", "معهد", "01000000023")
    db.touch_student(A, "مريم٢٧", "مريم٢٧")
    db.register_user(B, "جنى٢٨", "تانية ثانوي", "معهد", "01000000024")
    db.touch_student(B, "جنى٢٨", "جنى٢٨")

    today = plus.today()

    # ---------- شهادة برمزها
    res = plus.cert_get(A, "")
    check("كود فاضي", res.get("image") is None and "اكتب رمز" in res["text"], res)
    res = plus.cert_get(A, "QR-3-NOPE1")
    check("كود مش بتاعه", res.get("image") is None and "مش من شهاداتك" in res["text"], res)

    plus._exec("INSERT INTO px_certs(user_id, kind, ref, code) VALUES(?,?,?,?)",
               (A, "level", "3", "QR-3-HHHHH"))
    plus._exec("INSERT INTO px_certs(user_id, kind, ref, code) VALUES(?,?,?,?)",
               (B, "level", "2", "QR-2-OTHER"))
    res = plus.cert_get(A, "qr-3-hhhhh")
    check("بتاعته اتعرفت", res.get("image") is not None or "شهادة" in str(res.get("text")),
          res)
    check("مش بيرجّع شهادة غيره", plus.cert_get(A, "QR-2-OTHER").get("image") is None,
          plus.cert_get(A, "QR-2-OTHER"))
    check("الصورة اتعملت", bool(res.get("image")) and Path(res["image"]).exists(), res.get("image"))

    plus._exec("INSERT INTO px_certs(user_id, kind, ref, code) VALUES(?,?,?,?)",
               (A, "all", "0", "QR-ALL-AAAAA"))
    res2 = plus.cert_get(A, "QR-ALL-AAAAA")
    check("شهادة كورس", bool(res2.get("image")) or "كورس" in str(res2.get("text")), res2)

    # ---------- طلاب نايمين
    set_active(A, (today - dt.timedelta(days=1)).isoformat())
    set_active(B, (today - dt.timedelta(days=12)).isoformat())
    rows = plus.class_idle(7)
    names = [r["name"] for r in rows]
    check("الغايب بس", "جنى٢٨" in names and "مريم٢٧" not in names, names)
    check("عدد الأيام", [r for r in rows if r["name"] == "جنى٢٨"][0]["days"] == 12, rows)

    rows = plus.class_idle(30)
    check("مدة أكبر = مفيش", rows == [], rows)

    txt = plus.class_idle_text(7)
    check("عنوان", "مش فاتحين البوت" in txt, txt[:150])
    check("فيه الاسم", "جنى٢٨" in txt, txt[:400])
    check("فيه العدد", "من 2 غايبين" in txt or "من <b>2</b>" in txt or "2</b> طالب" in txt,
          txt[:300])

    set_active(B, today.isoformat())
    txt = plus.class_idle_text(7)
    check("كله نشيط", "الفصل كله نشيط" in txt, txt[:200])

    # ---------- الدليل
    h = plus.help_lines()
    check("الدليل فيه certget", "/certget" in h, "")
    check("الدليل فيه classidle", "/classidle" in h, "")

    print()
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات شهادة-الرمز والطلاب-النايمين ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
