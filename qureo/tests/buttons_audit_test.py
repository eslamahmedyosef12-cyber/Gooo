#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""تدقيق الأزرار: مفيش زرار في أي كيبورد من غير معالج.

بيمسح كود البوت (كل ملفات .py في جذر المشروع) ويطلّع كل callback_data
مستخدمة، وكل الأنماط اللي المعالجات بتقبلها (startswith / == / pattern /
in / split(":")[0])، وأي زرار مستخدم من غير معالج = فشل.

    python tests/buttons_audit_test.py
"""
import io
import os
import re
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

FAILS = []
CUT = re.compile(r"[\{%]")


def check(name, cond, extra=""):
    if cond:
        print("  ok  %s" % name)
    else:
        print("  FAIL %s %s" % (name, extra))
        FAILS.append(name)


def _lit(raw):
    return CUT.split(raw, 1)[0].strip()


def used_keys(text):
    out = set()
    for m in re.finditer(r'callback_data=(f?)"([^"]+)"', text):
        k = _lit(m.group(2))
        if k:
            out.add(k)
    for m in re.finditer(r'"callback_data"\s*:\s*(f?)"([^"]+)"', text):
        k = _lit(m.group(2))
        if k:
            out.add(k)
    return out


def handled(text):
    starts, exact = set(), set()
    for m in re.finditer(r'\b(?:key|data|cb|d)\.startswith\(\s*f?"([^"]+)"', text):
        starts.add(m.group(1))
    for m in re.finditer(r'\b(?:key|data|cb|d)\s*==\s*f?"([^"]+)"', text):
        exact.add(m.group(1))
    for m in re.finditer(r'pattern\s*=\s*r?"\^?([A-Za-z0-9_:]+)"', text):
        starts.add(m.group(1))
    for m in re.finditer(r'\b(?:key|data|cb|d)\s+in\s+\(([^)]*)\)', text):
        for lit in re.findall(r'"([^"]+)"', m.group(1)):
            exact.add(lit)
    for m in re.finditer(r'split\(":"\)\[0\]\s*==\s*"([^"]+)"', text):
        starts.add(m.group(1) + ":")
    return starts, exact


def dead_in(text):
    used = used_keys(text)
    starts, exact = handled(text)
    dead = []
    for k in sorted(used):
        if k in exact:
            continue
        if any(k.startswith(s) for s in starts):
            continue
        dead.append(k)
    return dead, len(used)


def main():
    # ---------- التدقيق نفسه شغال (مش بيعدّي على الفاضي)
    sample = ('kb = [[{"text": "x", "callback_data": "zz:dead:" + n}]]\n'
              'if key == "zz:ok":\n    pass\n')
    dead, used = dead_in(sample)
    check("التدقيق بيكشف زرار ميت", dead == ["zz:dead:"] and used == 1, (dead, used))
    sample2 = ('kb = [[{"text": "x", "callback_data": "aa:go:1"}]]\n'
               'if key.startswith("aa:"):\n    pass\n')
    dead2, _ = dead_in(sample2)
    check("التدقيق بيسيب الزرار الشغال", dead2 == [], dead2)

    # ---------- كود البوت الحقيقي
    files = sorted(str(p) for p in ROOT.glob("*.py"))
    check("لقينا ملفات البوت", len(files) >= 2, files)
    text = ""
    for f in files:
        text += io.open(f, encoding="utf-8").read() + "\n"

    dead, used = dead_in(text)
    check("مفيش أزرار ميتة", dead == [], dead)
    check("في أزرار كتير متغطية", used >= 20, used)

    # ---------- كل ملف كيبورد بيستخدم أزرار حقيقية (مش فاضي)
    kb_files = [f for f in files if "callback_data" in io.open(f, encoding="utf-8").read()]
    check("في ملفات فيها كيبورد", len(kb_files) >= 1, kb_files)

    print("")
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل الأزرار ليها معالجات ✅ (%d زرار)" % used)
    return 0


if __name__ == "__main__":
    sys.exit(main())
