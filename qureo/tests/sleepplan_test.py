#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: سؤال تأمل /reflectprompt + خطة النوم /sleepplan (كوريو).

    python tests/sleepplan_test.py
"""
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
TMP = tempfile.mkdtemp(prefix="qureo-sp-")
os.environ["DB_PATH"] = str(Path(TMP) / "sp.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["ADMIN_IDS"] = "777"
os.environ["CERT_DIR"] = str(Path(TMP) / "certs")
os.environ.pop("WEBAPP_URL", None)

import db  # noqa: E402
import plus  # noqa: E402

FAILS = []
A = 401801
B = 401802


def check(name, cond, extra=""):
    if cond:
        print("  ok  %s" % name)
    else:
        print("  FAIL %s %s" % (name, extra))
        FAILS.append(name)


def main():
    db.init_db()
    plus.ensure()
    db.register_user(A, "رافت٦٦", "أولى ثانوي", "معهد", "01000000211")
    db.touch_student(A, "رافت٦٦", "رافت٦٦")
    db.register_user(B, "هيثم٦٦", "أولى ثانوي", "معهد", "01000000212")

    # سؤال التأمل
    p1 = plus.reflect_prompt()
    check("فيه سؤال", bool(p1) and len(p1) > 10, p1)
    check("ثابت في الأسبوع", plus.reflect_prompt() == p1, (p1, plus.reflect_prompt()))
    check("من القايمة", p1 in plus.REFLECT_PROMPTS, p1)

    t = plus.reflect_prompt_text(A)
    check("فيه العنوان", "سؤال تأمل الأسبوع" in t, t[:200])
    check("فيه السؤال", p1 in t, t[:300])
    check("فيه الدعوة", "/reflect" in t, t[:400])

    plus.set_reflection(A, "الأسبوع ده ضيّعت وقت كتير على الموبايل")
    t = plus.reflect_prompt_text(A)
    check("بيقول سجلت", "سجلت تأملك" in t, t[:300])

    # خطة النوم
    check("مفيش وقت صحيان", plus.wake_time(A) == "", plus.wake_time(A))
    t = plus.sleep_plan_text(A)
    check("بيطلب الوقت", "حدد وقت صحيانك" in t, t[:250])

    ok, msg = plus.set_wake_time(A, "06:30")
    check("اتحدد", ok and plus.wake_time(A) == "06:30", msg)
    check("وقت غلط مرفوض", plus.set_wake_time(A, "25:00")[0] is False)
    check("حروف مرفوضة", plus.set_wake_time(A, "س")[0] is False)
    check("فاضي مرفوض", plus.set_wake_time(A, "")[0] is False)

    # 06:30 - 8h - 15m = 22:15
    p = plus.sleep_plan(A)
    check("وقت النوم", p["bed"] == "22:15", p)

    plus.set_sleep_goal(A, 7)
    p = plus.sleep_plan(A)
    check("مع هدف ٧", p["bed"] == "23:15", p)

    t = plus.sleep_plan_text(A)
    check("فيه الصحيان", "06:30" in t, t[:300])
    check("فيه النوم", "23:15" in t, t[:400])

    # عبر منتصف الليل
    plus.set_sleep_goal(A, 8)
    plus.set_wake_time(A, "05:00")
    p = plus.sleep_plan(A)
    check("عبر نص الليل", p["bed"] == "20:45", p)

    # حد تاني مستقل
    check("حد تاني فاضي", plus.wake_time(B) == "", plus.wake_time(B))

    h = plus.help_lines()
    check("الدليل فيه reflectprompt", "/reflectprompt" in h)
    check("الدليل فيه sleepplan", "/sleepplan" in h)

    print()
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات خطة-النوم ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
