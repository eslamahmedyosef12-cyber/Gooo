#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /backup (نسخة قاعدة البيانات) + /classplanfile (خطة الحصص كملف) — كوريو.

    python tests/backup_classplanfile_test.py
"""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
TMP = tempfile.mkdtemp(prefix="qureo-bkp-")
os.environ["DB_PATH"] = str(Path(TMP) / "bkp.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["ADMIN_IDS"] = "777"
os.environ["CERT_DIR"] = str(Path(TMP) / "certs")

import db  # noqa: E402
import plus  # noqa: E402

FAILS = []
U = 370601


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

    # ---------- ١) النسخة الاحتياطية
    path, info = plus.backup_file()
    check("النسخة اتجهّزت", bool(path), info)
    check("اسم الملف backup", info.startswith("qureo-backup-") and info.endswith(".db"), info)
    check("الملف موجود", path and Path(path).exists(), path)
    src = Path(str(db.DB_PATH))
    check("نفس حجم القاعدة", Path(path).stat().st_size == src.stat().st_size,
          (Path(path).stat().st_size, src.stat().st_size))
    check("نفس محتوى القاعدة", Path(path).read_bytes() == src.read_bytes())
    cbs = [getattr(h, "callback", None) for h in plus.command_handlers()]
    check("أمر /backup متسجل", plus.cmd_backup in cbs, [getattr(c, "__name__", c) for c in cbs][-5:])

    # ---------- ٢) مفيش حصص: رسالة توجيه
    path, info = plus.classplan_file()
    check("مفيش حصص: مفيش ملف", path is None, info)
    check("الرسالة بتوجه لـ /classplan", "/classplan" in info, info)

    # ---------- ٣) حصص متخططة
    ok, msg = plus.classplan_add(t.isoformat(), "مراجعة الوحدة 2")
    check("حصة النهارده اتسجلت", ok is True, msg)
    ok, msg = plus.classplan_add((t + dt.timedelta(days=1)).isoformat(), "حل امتحان شامل")
    check("حصة بكرة اتسجلت", ok is True, msg)
    ok, msg = plus.classplan_add((t - dt.timedelta(days=2)).isoformat(), "حصة قديمة")
    check("حصة قديمة اتسجلت", ok is True, msg)

    path, info = plus.classplan_file()
    check("الملف اتجهّز", bool(path), info)
    check("اسم ملف الخطة", info == "class-plan.txt", info)
    body = Path(path).read_text(encoding="utf-8")
    check("فيه العنوان", "خطة حصص الفصل" in body, body[:200])
    check("فيه تاريخ التوليد", t.isoformat() in body, body[:200])
    check("فيه حصة النهارده", "مراجعة الوحدة 2" in body, body[:500])
    check("مكتوب النهارده", "النهارده" in body, body[:500])
    check("فيه حصة بكرة", "حل امتحان شامل" in body, body[:600])
    check("مكتوب بكرة", "بكرة" in body, body[:600])
    check("الحصة القديمة مستبعدة", "حصة قديمة" not in body, body[:700])
    check("الترقيم 1)", "1)" in body, body[:400])
    check("الترقيم 2)", "2)" in body, body[:600])
    cbs = [getattr(h, "callback", None) for h in plus.command_handlers()]
    check("أمر /classplanfile متسجل", plus.cmd_classplanfile in cbs,
          [getattr(c, "__name__", c) for c in cbs][-5:])

    # ---------- ٤) حصة بعيدة: «بعد N يوم»
    plus.classplan_add((t + dt.timedelta(days=6)).isoformat(), "مراجعة نهائية")
    path, info = plus.classplan_file()
    body = Path(path).read_text(encoding="utf-8")
    check("مكتوب بعد 6 يوم", "بعد 6 يوم" in body, body[:800])

    print()
    if FAILS:
        print("FAILED %d: %s" % (len(FAILS), ", ".join(FAILS)))
        return 1
    print("كل الاختبارات عدّت ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
