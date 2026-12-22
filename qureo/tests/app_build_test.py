#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""يتأكد إن التطبيق بيتبني بكل الهاندلرز (قديمة + جديدة) من غير شبكة.

    python tests/app_build_test.py
"""
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
TMP = tempfile.mkdtemp(prefix="qureo-app-")
os.environ["DB_PATH"] = str(Path(TMP) / "app.db")
os.environ["BOT_TOKEN"] = "123456:TESTTOKENabcdefghijklmnopqrstuvwxyz"
os.environ["ADMIN_IDS"] = "777"
os.environ["PTB_STATE"] = str(Path(TMP) / "state.pickle")

import bot  # noqa: E402
import plus  # noqa: E402

FAILS = []


def check(name, cond, extra=""):
    if cond:
        print("  ok  %s" % name)
    else:
        print("  FAIL %s %s" % (name, extra))
        FAILS.append(name)


def main():
    app = bot.build_app()
    groups = app.handlers
    total = sum(len(v) for v in groups.values())
    check("التطبيق اتبنى", app is not None)
    check("عدد الهاندلرز معقول", total >= 20, total)

    cmds = set()
    callbacks = 0

    def collect(h):
        nonlocal callbacks
        cmds.update(set(getattr(h, "commands", None) or []))
        if h.__class__.__name__ == "CallbackQueryHandler":
            callbacks += 1
        for sub in getattr(h, "entry_points", None) or []:
            collect(sub)
        for state in (getattr(h, "states", None) or {}).values():
            for sub in state or []:
                collect(sub)
        for sub in getattr(h, "fallbacks", None) or []:
            collect(sub)

    for group in groups.values():
        for h in group:
            collect(h)
    for c in ("daily", "mock", "cards", "freeze", "week", "league", "cert", "owner",
              "announce", "ban", "unban", "start", "register", "login", "progress"):
        check("أمر /%s مسجل" % c, c in cmds, sorted(cmds))
    check("هاندلر أزرار النظام الجديد", callbacks >= 2, callbacks)
    print("\n%d فشل" % len(FAILS))
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
