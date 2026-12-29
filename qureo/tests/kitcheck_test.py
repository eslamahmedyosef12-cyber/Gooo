#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /kitcheck وتذكير الشنطة قبل الامتحان (كوريو)."""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="qureo-kc-")
os.environ["DB_PATH"] = str(Path(TMP) / "kc.db")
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


def main():
    plus.db.init_db()
    plus.ensure()
    uid = 7301
    plus.db.register_user(uid, "يوسف", "أولى ثانوي", "معهد", "01000000000")
    plus.db.touch_student(uid, "يوسف", "يوسف")
    plus.set_quiet(uid, "off")

    t = plus.kit_check_text(uid)
    check("فيه العد", "جاهز: <b>0</b>" in t, t[:300])
    check("فيه ناقص", "ناقص:" in t, t[:300])
    check("فيه أول عنصر", plus.KIT_DEFAULT[0] in t, t[:400])

    missing = plus.kit_missing(uid)
    check("قائمة الناقص", len(missing) == len(plus.KIT_DEFAULT), missing)

    for i in range(1, len(plus.KIT_DEFAULT) + 1):
        plus.kit_done(uid, i)
    t = plus.kit_check_text(uid)
    check("كله جاهز", "كل حاجة موجودة" in t, t[:300])
    check("مفيش ناقص", not plus.kit_missing(uid), plus.kit_missing(uid))

    # تذكير مسائي: امتحان بكرة والشنطة ناقصة
    plus.kit_reset(uid)
    plus.set_exam_date(uid, (plus.today() + dt.timedelta(days=1)).isoformat())
    early = dt.datetime.combine(plus.today(), dt.time(10, 0))
    late = dt.datetime.combine(plus.today(), dt.time(20, 0))
    check("قبل ٦ مفيش تذكير", not [x for x in plus.kit_reminder_targets(early) if x[0] == uid],
          plus.kit_reminder_targets(early))
    out = [x for x in plus.kit_reminder_targets(late) if x[0] == uid]
    check("بعد ٦ فيه تذكير", len(out) == 1, out)
    if out:
        check("التذكير فيه الناقص", "شنطتك ناقصة" in out[0][1], out[0][1][:300])
    check("مش بيتكرر", not [x for x in plus.kit_reminder_targets(late) if x[0] == uid],
          plus.kit_reminder_targets(late))

    # شنطة كاملة: مفيش تذكير
    plus.meta_set("kitremind:%d" % uid, "")
    for i in range(1, len(plus.KIT_DEFAULT) + 1):
        plus.kit_done(uid, i)
    check("كاملة مفيش تذكير", not [x for x in plus.kit_reminder_targets(late) if x[0] == uid],
          plus.kit_reminder_targets(late))

    # امتحان بعيد: مفيش تذكير
    plus.kit_reset(uid)
    plus.set_exam_date(uid, (plus.today() + dt.timedelta(days=5)).isoformat())
    plus.meta_set("kitremind:%d" % uid, "")
    check("امتحان بعيد مفيش تذكير",
          not [x for x in plus.kit_reminder_targets(late) if x[0] == uid],
          plus.kit_reminder_targets(late))

    print()
    if FAILS:
        print("%d فشل" % len(FAILS))
        return 1
    print("كل اختبارات فحص الشنطة وتذكيرها ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
