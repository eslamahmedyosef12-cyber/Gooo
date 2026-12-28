#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: أزرار تقييم الثقة + تعلّم مهام خطة الثقة (كوريو)."""
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="qureo-ck-")
os.environ["DB_PATH"] = str(Path(TMP) / "ck.db")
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


def keys_of(kb):
    out = []
    for row in getattr(kb, "inline_keyboard", []) or []:
        for b in row:
            out.append(getattr(b, "callback_data", "") or "")
    return out


def main():
    plus.db.init_db()
    plus.ensure()
    uid = 6501
    plus.db.register_user(uid, "يوسف", "أولى ثانوي", "معهد", "01000000000")
    plus.db.touch_student(uid, "يوسف", "يوسف")

    # كيبورد فاضي (مفيش دروس ضعيفة) — بس خطة ورجوع
    kb = plus.conf_kb(uid)
    check("كيبورد فاضي فيه خطة", "px:confplan" in keys_of(kb), keys_of(kb))
    check("كيبورد فاضي مفيش تقييم", not any(k.startswith("px:conf:") for k in keys_of(kb)), keys_of(kb))

    plus.set_lesson_conf(uid, 1, 1, 1)
    plus.set_lesson_conf(uid, 1, 2, 2)
    plus.set_lesson_conf(uid, 1, 3, 5)
    kb = plus.conf_kb(uid)
    ks = keys_of(kb)
    check("فيه أزرار للضعيف", "px:conf:1:1" in ks and "px:conf:1:2" in ks, ks)
    check("الواثق مش في الأزرار", "px:conf:1:3" not in ks, ks)

    # اختيار الدرجة
    text, kb2 = plus.conf_rate_prompt(uid, 1, 1)
    ks2 = keys_of(kb2)
    check("فيه ٥ درجات", len([k for k in ks2 if k.count(":") == 4]) == 5, ks2)
    check("النص فيه الدرس", "ثقتك في" in text, text[:120])
    text3, kb3 = plus.conf_rate_prompt(uid, 99, 99)
    check("درس غلط يرجع القائمة", "ثقتك في الدروس" in text3, text3[:120])

    # تعلّم مهام خطة الثقة
    t = plus.conf_plan_text(uid)
    check("فيه أمر done", "/confplan done" in t, t[:500])
    t2 = plus.conf_plan_done(uid)
    check("اتعلم النهارده", "✅" in t2 and "متسجلة" in t2, t2[:400])
    check("اليوم في السجل", plus.today().isoformat() in plus.conf_plan_done_days(uid),
          plus.conf_plan_done_days(uid))
    t3 = plus.conf_plan_done(uid)
    check("مش بيتكرر", "متسجل خلاص" in t3, t3[:200])

    # من غير دروس ضعيفة
    plus.set_lesson_conf(uid, 1, 1, 5)
    plus.set_lesson_conf(uid, 1, 2, 5)
    check("مفيش ضعيف", "مفيش دروس ضعيفة" in plus.conf_plan_done(uid), plus.conf_plan_done(uid)[:120])

    print()
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات أزرار الثقة وخطتها ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
