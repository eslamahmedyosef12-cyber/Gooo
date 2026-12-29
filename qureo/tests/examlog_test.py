#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /examlog و /examplanfile في كوريو."""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="qureo-el-")
os.environ["DB_PATH"] = str(Path(TMP) / "el.db")
os.environ["CERT_DIR"] = str(Path(TMP) / "certs")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["ADMIN_IDS"] = "900001"

import plus  # noqa: E402

FAILS = []


def check(name, cond, extra=""):
    if cond:
        print("  ok  %s" % name)
    else:
        print("  FAIL %s %s" % (name, extra))
        FAILS.append(name)


def main():
    plus.db.init_db()
    plus.ensure()
    uid = 7991
    plus.db.register_user(uid, "يوسف", "أولى ثانوي", "معهد", "01000000000")
    plus.db.touch_student(uid, "يوسف", "يوسف")

    txt = plus.exam_log_text(uid)
    check("من غير سجل بيقول", "مفيش نتايج" in txt or "لسه مفيش" in txt, txt[:140])

    plus.real_exam_add(uid, 2, 16, 20)
    plus.exam_feel_set(uid, 2, "صعب")
    rows = plus.exam_log(uid)
    check("فيه صف للمستوى 2", any(r["lv"] == 2 for r in rows), rows)
    r2 = [r for r in rows if r["lv"] == 2][0]
    check("النتيجة 80", int(round(r2["pct"])) == 80, r2)
    check("الإحساس مسجل", r2["feel"] == "hard", r2)

    txt = plus.exam_log_text(uid)
    check("النص فيه النتيجة", "80%" in txt, txt[:250])
    check("النص فيه الإحساس", "صعب" in txt, txt[:300])

    # خطة المستوى كملف
    path, info = plus.exam_plan_file(uid, 1)
    check("الملف اتعمل", bool(path) and os.path.exists(path), info)
    check("اسم الملف", info == "exam_plan_1.txt", info)
    if path:
        body = Path(path).read_text(encoding="utf-8")
        check("فيه عنوان الخطة", "خطة مستوى 1" in body, body[:120])
        check("فيه الدروس", "الدروس" in body, body[:300])

    plus.set_level_exam(uid, 1, (plus.today() + dt.timedelta(days=6)).isoformat())
    plus.set_exam_time(uid, 1, "09:00")
    path2, _info2 = plus.exam_plan_file(uid, 1)
    body2 = Path(path2).read_text(encoding="utf-8")
    check("فيه موعد الامتحان", "فاضل 6 يوم" in body2, body2[:300])
    check("فيه الوقت", "09:00" in body2, body2[:300])

    path3, info3 = plus.exam_plan_file(uid, "x")
    check("رقم غلط مرفوض", path3 is None, info3)

    if FAILS:
        print("\n%d فشل" % len(FAILS))
        return 1
    print("\nكل اختبارات سجل المستويات وملف الخطة ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
