#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /confhistory (تاريخ الثقة) + /hardimport (ملفات صعبة دفعة) — يوسف بوت."""
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-chi-")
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
        {"k": "fiqh", "n": "الفقه", "items": [{"t": "الوضوء"}, {"t": "الصلاة"}, {"t": "الزكاة"}]},
    ])

    # ---------- ١) تاريخ الثقة فاضي
    txt = plus.conf_history_text("fiqh", plus.load())
    check("مفيش تقييمات", "مفيش تقييمات" in txt, txt[:200])
    check("النص فيه أمر التقييم", "/confidence" in txt, txt[:300])

    # ---------- ٢) تقييمات على أيام مختلفة
    st = plus.load()
    st["conf_hist"] = [
        {"d": "2026-12-20", "k": "fiqh", "s": 2},
        {"d": "2026-12-24", "k": "fiqh", "s": 4},
        {"d": "2026-12-28", "k": "fiqh", "s": 5},
        {"d": "2026-12-26", "k": "alg", "s": 1},
    ]
    plus.save(st)
    rows = plus.conf_history("fiqh", plus.load())
    check("٣ تقييمات للمادة", len(rows) == 3, rows)
    check("مرتبين بالوقت", [r["d"] for r in rows] == ["2026-12-20", "2026-12-24", "2026-12-28"], rows)
    check("مادة تانية مش مختلطة", all(r["s"] in (2, 4, 5) for r in rows), rows)

    txt = plus.conf_history_text("fiqh", plus.load())
    check("النص فيه المادة", "الفقه" in txt, txt[:200])
    check("النص فيه تحسّن", "اتحسنت" in txt and "+3" in txt, txt[-300:])
    check("النص فيه ٥", "5" in txt, txt[-300:])

    # ---------- ٣) نزول
    st = plus.load()
    st["conf_hist"] = [
        {"d": "2026-12-20", "k": "alg", "s": 4},
        {"d": "2026-12-28", "k": "alg", "s": 2},
    ]
    plus.save(st)
    txt = plus.conf_history_text("alg", plus.load())
    check("النص فيه نزول", "نزلت" in txt, txt[-300:])

    # ---------- ٤) ثابتة
    st = plus.load()
    st["conf_hist"] = [
        {"d": "2026-12-20", "k": "alg", "s": 3},
        {"d": "2026-12-28", "k": "alg", "s": 3},
    ]
    plus.save(st)
    txt = plus.conf_history_text("alg", plus.load())
    check("النص فيه ثابتة", "ثابتة" in txt, txt[-300:])

    # ---------- ٥) ملفات صعبة دفعة واحدة
    ok, msg = plus.hard_import("", "الوضوء", plus.load())
    check("مادة فاضية مرفوضة", ok is False, msg)
    ok, msg = plus.hard_import("fiqh", "", plus.load())
    check("نص فاضي مرفوض", ok is False, msg)
    ok, msg = plus.hard_import("fiqh", "ملف مش موجود", plus.load())
    check("كله غلط مرفوض", ok is False, msg)

    ok, msg = plus.hard_import("fiqh", "الوضوء | الصلاة | كلام غلط", plus.load())
    check("التعليم نجح", ok is True, msg)
    check("الرسالة فيها ٢", "<b>2</b>" in msg, msg)
    check("الرسالة فيها اللي ما اتقريش", "ما اتقريش" in msg, msg)
    st = plus.load()
    check("الوضوء صعب", plus.is_hard("fiqh", "الوضوء", st) is True, st["items"])
    check("الصلاة صعبة", plus.is_hard("fiqh", "الصلاة", st) is True, st["items"])
    check("الزكاة مش صعبة", plus.is_hard("fiqh", "الزكاة", st) is False, st["items"])

    ok, msg = plus.hard_import("fiqh", "الوضوء | الزكاة", plus.load())
    check("دفعة تانية نجحت", ok is True, msg)
    check("الرسالة فيها كان متعلّم", "كان متعلّم" in msg, msg)
    st = plus.load()
    check("الوضوء لسه صعب", plus.is_hard("fiqh", "الوضوء", st) is True, st["items"])
    check("الزكاة بقت صعبة", plus.is_hard("fiqh", "الزكاة", st) is True, st["items"])

    ok, msg = plus.hard_import("fiqh", "الوضوء", plus.load())
    check("كله متعلّم قبل كده", ok is True, msg)
    check("مفيش تعليم جديد", "اتعلّم: <b>0</b>" in msg, msg)
    check("الوضوء ما اتشالش", plus.is_hard("fiqh", "الوضوء", plus.load()) is True,
          plus.load()["items"])

    print()
    if FAILS:
        print("FAILED %d: %s" % (len(FAILS), ", ".join(FAILS)))
        return 1
    print("كل الاختبارات عدّت ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
