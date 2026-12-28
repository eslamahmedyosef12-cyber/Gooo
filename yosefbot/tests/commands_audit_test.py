#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: كل أمر مذكور في الدليل له معالج فعلي (البوت الخاص).

    python yosefbot/tests/commands_audit_test.py
"""
import os
import re
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-ca-")
os.environ["DATA_DIR"] = TMP
os.environ["YOSEF_BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["OWNER_ID"] = "7664967160"
os.environ["RATE_MAX"] = "100000"

import plus  # noqa: E402

SRC = (HERE / "plus.py").read_text(encoding="utf-8")
FAILS = []


def check(name, cond, extra=""):
    if cond:
        print("  ok  %s" % name)
    else:
        print("  FAIL %s %s" % (name, extra))
        FAILS.append(name)


def handled_commands():
    out = set()
    for m in re.finditer(r'cmd in \(([^)]*)\)', SRC):
        for part in re.findall(r'"(/[^"\s]+)"', m.group(1)):
            out.add(part.lower())
    for m in re.finditer(r'cmd == "(/[^"\s]+)"', SRC):
        out.add(m.group(1).lower())
    for m in re.finditer(r'CommandHandler\("([A-Za-z0-9_]+)"', SRC):
        out.add("/" + m.group(1).lower())
    return out


def help_commands():
    out = []
    for line in plus.help_text().splitlines():
        for m in re.finditer(r'<code>(/[A-Za-z][A-Za-z0-9_]*)</code>', line):
            out.append(m.group(1).lower())
    return out


def main():
    handled = handled_commands()
    listed = help_commands()
    check("الدليل فيه أوامر", len(listed) > 50, len(listed))
    check("فيه معالجات", len(handled) > 50, len(handled))

    dead = sorted(set(c for c in listed if c not in handled))
    check("كل أمر في الدليل له معالج", not dead, dead)

    dup = sorted(c for c in set(listed) if listed.count(c) > 1)
    check("مفيش أمر متكرر في الدليل", not dup, dup)

    print()
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل الأوامر في الدليل ليها معالجات ✅ (%d أمر)" % len(set(listed)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
