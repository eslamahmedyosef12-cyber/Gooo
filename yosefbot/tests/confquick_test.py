#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /confquick (تقييم بأزرار) + سؤال الثقة بعد جلسة التركيز."""
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-cq-")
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


def keys_of(kb):
    out = []
    for row in (kb or {}).get("inline_keyboard", []) or []:
        for b in row:
            out.append(b.get("callback_data") or "")
    return out


def main():
    plus.update_sections([
        {"k": "fiqh", "n": "الفقه", "items": [{"t": "الوضوء"}]},
        {"k": "alg", "n": "الجبر", "items": [{"t": "المعادلات"}]},
    ])

    t = plus.conf_quick_text()
    check("فاضي", "لسه ما قيّمتش" in t, t[:200])
    kb = plus.conf_quick_kb()
    check("فيه زر المواد", "p:board" in keys_of(kb), keys_of(kb))

    plus.set_subject_conf("fiqh", 2)
    plus.set_subject_conf("alg", 4)
    t = plus.conf_quick_text()
    check("فيه المادتين", "الفقه" in t and "الجبر" in t, t[:400])
    kb = plus.conf_quick_kb()
    ks = keys_of(kb)
    check("٥ أزرار للمادة", len([k for k in ks if k.startswith("p:conf:fiqh:")]) == 5, ks)

    res = plus.handle_command("/confquick")
    check("الأمر شغال", res and "تقييم سريع" in res[0], (res or [""])[0][:150])

    # كولباك التقييم
    out = plus.handle_callback("p:conf:fiqh:5")
    check("الكولباك شغال", out and "ثقتك في" in out[0], (out or [""])[0][:200])
    st = plus.load()
    check("الثقة اتحدثت", int((st.get("conf") or {}).get("fiqh")) == 5, st.get("conf"))

    out = plus.handle_callback("p:conf:xxx:3")
    check("مادة غلط بترجع رسالة", out and "مفيش مادة" in out[0], (out or [""])[0][:200])

    # سؤال الثقة بعد جلسة التركيز
    st = plus.load()
    st["pending_focus_mark"] = {"sid": "alg", "title": "المعادلات"}
    plus.save(st)
    p = plus.focus_finished_prompt()
    check("السؤال فيه الثقة", p and "/confidence alg" in p, p)
    st = plus.load()
    st["pending_focus_mark"] = {"sid": "", "title": "بدون مادة"}
    plus.save(st)
    p2 = plus.focus_finished_prompt()
    check("من غير مادة مفيش سطر", p2 and "/confidence" not in p2, p2)

    print()
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات التقييم السريع وسؤال الجلسة ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
