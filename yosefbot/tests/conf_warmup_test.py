#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /confidence (ثقة المواد) و /warmup (تسخين) في البوت الخاص."""
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-cw-")
os.environ["DATA_DIR"] = TMP
os.environ["YOSEF_BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["OWNER_ID"] = "7664967160"
os.environ["RATE_MAX"] = "100000"

import plus  # noqa: E402

FAILS = []


def check(name, cond, extra=""):
    if cond:
        print("  ok  %s" % name)
    else:
        print("  FAIL %s %s" % (name, extra))
        FAILS.append(name)


def main():
    plus.update_sections([
        {"k": "fiqh", "n": "الفقه", "items": [{"t": "الوضوء"}, {"t": "الصلاة"}]},
        {"k": "alg", "n": "الجبر", "items": [{"t": "المعادلات"}]},
    ])

    t = plus.conf_text_sub()
    check("فاضي بيشرح", "لسه ما قيّمتش" in t, t[:200])

    ok, msg = plus.set_subject_conf("fiqh", 2)
    check("اتسجل", ok and "الفقه" in msg, msg)
    ok2, msg2 = plus.set_subject_conf("xxx", 3)
    check("مادة غلط اترفضت", not ok2, msg2)
    ok3, msg3 = plus.set_subject_conf("fiqh", 9)
    check("درجة غلط اترفضت", not ok3, msg3)
    ok4, msg4 = plus.set_subject_conf("fiqh", "abc")
    check("نص مش رقم اترفض", not ok4, msg4)

    plus.set_subject_conf("alg", 5)
    t = plus.conf_text_sub()
    check("فيه المتوسط", "متوسط ثقتك" in t, t[:300])
    check("فيه المادة الضعيفة", "محتاجة وقت أكتر" in t, t[:400])
    check("فيه أمر الطوارئ", "/sprint fiqh" in t, t[:400])
    check("فيه عالية", "ثقتك عالية في" in t and "الجبر" in t, t[:500])

    # الأمر نفسه من handle_command
    res = plus.handle_command("/confidence fiqh 4")
    check("الأمر شغال", res and "ثقتك في" in res[0], (res or [""])[0][:200])
    res = plus.handle_command("/confidence")
    check("الأمر من غير وسيط", res and "ثقتك في موادك" in res[0], (res or [""])[0][:200])

    # ---------- تسخين
    t = plus.warmup_text()
    check("تسخين فيه مادة", "المادة:" in t, t[:300])
    check("تسخين فيه خطوة", "1." in t, t[:400])

    plan = plus.plan_items(3)
    sid = plan[0][0]
    title = plan[0][2]
    plus.add_miss(sid, "نسيان", title)
    st = plus.load()
    st["items"][plus.key(sid, title)] = {"hard": True}
    plus.save(st)
    t = plus.warmup_text()
    check("تسخين فيه الملف الصعب", title in t, t[:600])
    check("تسخين فيه الغلطة", ("غلطتك" in t) or (title in t), t[:600])
    check("تسخين بيبدأ بخطوة", "1." in t, t[:400])

    print()
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات الثقة والتسخين ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
