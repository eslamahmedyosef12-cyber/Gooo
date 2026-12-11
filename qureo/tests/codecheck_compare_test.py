#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""تصحيح كود الطالب: "تمام" معناها مطابق بالظبط، مش "قريب".

قبل كده كان أي كود بنسبة تشابه 95%+ بيتعلّم "✅ تمام" والتمرين بيتحسب محلول،
فكود فيه غلطة صغيرة (250*2 بدل 250*1، أو حرف ناقص في نص) كان بيعدّي غلط.

    python tests/codecheck_compare_test.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import codecheck  # noqa: E402

REF = [
    'console.log("Cup of coffee");',
    "console.log(250*1);",
    'console.log("codycoins");',
]


def case(name, code, want_ok):
    res = codecheck.compare(code, REF)
    assert res["ok"] is want_ok, f"{name}: ok={res['ok']} score={res['score']} want/got={res['want']!r}/{res['got']!r}"


def main():
    exact = "\n".join(REF)
    case("مطابق", exact, True)
    case("مسافات زيادة", 'console.log( "Cup of coffee" ) ;\nconsole.log( 250 * 1 );\nconsole.log("codycoins")', True)
    case("من غير فاصلة منقوطة", 'console.log("Cup of coffee")\nconsole.log(250*1)\nconsole.log("codycoins")', True)
    case("تنصيص فردي", "console.log('Cup of coffee');\nconsole.log(250*1);\nconsole.log('codycoins');", True)
    case("تنصيص ذكي من الموبايل", exact.replace('"', "\u201d"), True)
    case("تعليق زيادة", exact + "\n// تم", True)

    # دي الأهم: قريب بس غلط
    case("رقم غلط (250*2)", exact.replace("250*1", "250*2"), False)
    case("حرف ناقص في نص", exact.replace("codycoins", "codycoin"), False)
    case("سطر ناقص", REF[0] + "\n" + REF[2], False)
    case("كود فاضي", "", False)

    res = codecheck.compare("", REF)
    assert res["notes"], "لازم يقول للطالب إن مفيش كود في الرسالة"
    print("✅ تصحيح الكود بيفرّق بين المطابق والقريب")


if __name__ == "__main__":
    main()
