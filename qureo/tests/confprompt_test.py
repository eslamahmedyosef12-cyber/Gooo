#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: سؤال التقييم بعد الدرس (/confprompt) + أزراره (كوريو)."""
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="qureo-cpr-")
os.environ["DB_PATH"] = str(Path(TMP) / "cpr.db")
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
    uid = 6701
    plus.db.register_user(uid, "يوسف", "أولى ثانوي", "معهد", "01000000000")
    plus.db.touch_student(uid, "يوسف", "يوسف")
    plus.set_quiet(uid, "off")

    check("شغال افتراضيًا", plus.conf_prompt_on(uid), plus.conf_prompt_on(uid))

    targets = plus.conf_prompt_targets()
    mine = [t for t in targets if t[0] == uid]
    check("واحد رسالة", len(mine) == 1, mine)
    if mine:
        ks = keys_of(mine[0][2])
        check("فيه ٥ أزرار درجات", len([k for k in ks if k.startswith("px:conf:")]) == 5, ks)
        check("فيه زر إقفال", "px:confoff" in ks, ks)
        check("النص فيه الدرس", "خلّصت" in mine[0][1], mine[0][1][:120])

    check("مش بيتبعت تاني نفس اليوم", not [t for t in plus.conf_prompt_targets() if t[0] == uid],
          plus.conf_prompt_targets())

    # بعد التقييم مفيش سؤال
    plus.meta_set(plus.CONF_PROMPT_SENT % uid, "")
    plus.set_lesson_conf(uid, 1, 1, 4)
    check("مش بيسأل عن المُقيَّم", not [t for t in plus.conf_prompt_targets() if t[0] == uid],
          plus.conf_prompt_targets())

    # إقفال السؤال
    ok, msg = plus.set_conf_prompt(uid, "off")
    check("اتقفل", ok and not plus.conf_prompt_on(uid), msg)
    plus.meta_set(plus.CONF_PROMPT_SENT % uid, "")
    check("مقفول مفيش رسالة", not [t for t in plus.conf_prompt_targets() if t[0] == uid],
          plus.conf_prompt_targets())
    ok2, msg2 = plus.set_conf_prompt(uid, "on")
    check("اتشغل", ok2 and plus.conf_prompt_on(uid), msg2)
    ok3, msg3 = plus.set_conf_prompt(uid, "maybe")
    check("قيمة غلط", not ok3, msg3)

    print()
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات سؤال التقييم ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
