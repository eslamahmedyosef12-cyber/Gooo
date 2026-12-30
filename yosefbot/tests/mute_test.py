#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /mute (كتم التنبيهات) + /subjnext (تذاكر إيه دلوقتي)."""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-mute-")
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
        {"k": "naw", "n": "النحو", "items": [{"t": "المبتدأ"}]},
    ])
    t = plus.now_local().date()

    # ---------- ١) مفيش كتم
    check("مفيش كتم", plus.mute_state(plus.load()) is None)
    txt = plus.mute_text(plus.load())
    check("النص شغال عادي", "شغالة عادي" in txt, txt[:200])

    # ---------- ٢) كتم ساعتين
    ok, msg = plus.mute_set("2h", plus.load())
    check("اتكتم ساعتين", ok, msg)
    until = plus.mute_state(plus.load())
    check("الكتم شغال", until is not None, until)
    check("فاضل أقل من ٣ ساعات", until - plus.now_local() < dt.timedelta(hours=3), until)
    txt = plus.mute_text(plus.load())
    check("النص فيه متوقفة", "متوقفة" in txt, txt[:300])

    # ---------- ٣) كتم أيام + إلغاء
    ok2, _ = plus.mute_set("3d", plus.load())
    check("اتكتم ٣ أيام", ok2)
    until = plus.mute_state(plus.load())
    check("أكثر من يومين", until - plus.now_local() > dt.timedelta(days=2), until)
    ok3, msg3 = plus.mute_set("off", plus.load())
    check("الكتم اتلغى", ok3 and plus.mute_state(plus.load()) is None, msg3)

    bad, _ = plus.mute_set("abc", plus.load())
    check("مدة غلط مرفوضة", not bad)
    bad2, _ = plus.mute_set("500h", plus.load())
    check("مدة كبيرة مرفوضة", not bad2)

    # ---------- ٤) تذاكر إيه دلوقتي
    st = plus.load()
    st["exams"] = {"alg": (t + dt.timedelta(days=2)).isoformat()}
    plus.save(st)
    rows = plus.subj_next(plus.load())
    check("فيه ترشيح", bool(rows), rows)
    check("الجبر الأول (امتحان قريب)", rows[0]["sid"] == "alg", rows[0])
    check("السبب فيه الامتحان", any("امتحانها" in w for w in rows[0]["why"]), rows[0]["why"])

    txt = plus.subj_next_text(plus.load())
    check("النص فيه ابدأ", "ابدأ بـ" in txt, txt[:300])
    check("النص فيه الجبر", "الجبر" in txt, txt[:400])

    # ---------- ٥) وقت مسجل يقلل الأولوية
    st = plus.load()
    st["subj_goal"] = {"alg": 60}
    this_mon = t - dt.timedelta(days=t.weekday())
    st["subj_day"] = {"alg::%s" % this_mon.isoformat(): 60}
    plus.save(st)
    rows = plus.subj_next(plus.load())
    check("الجبر لسه موجود", any(r["sid"] == "alg" for r in rows), rows)
    check("النحو دخل الترشيح", any(r["sid"] == "naw" for r in rows), rows)

    # ---------- ٦) مفيش ترشيح
    st = plus.load()
    st["exams"] = {}
    st["items"] = {plus.key("fiqh", "الوضوء"): {"done": t.isoformat()},
                   plus.key("fiqh", "الصلاة"): {"done": t.isoformat()},
                   plus.key("alg", "المعادلات"): {"done": t.isoformat()},
                   plus.key("naw", "المبتدأ"): {"done": t.isoformat()}}
    plus.save(st)
    rows = plus.subj_next(plus.load())
    check("مفيش ترشيح", rows == [], rows)
    txt = plus.subj_next_text(plus.load())
    check("النص كله تمام", "كل حاجة متظبطة" in txt, txt[:250])

    # ---------- ٧) الأوامر شغالة
    res = plus.handle_command("/mute")
    check("أمر الكتم شغال", bool(res and res[0]), res)
    res2 = plus.handle_command("/mute 1h")
    check("كتم من الأمر", bool(res2 and "متوقفة" in res2[0]), res2)
    res3 = plus.handle_command("/mute off")
    check("إلغاء من الأمر", bool(res3 and res3[0]), res3)
    res4 = plus.handle_command("/subjnext")
    check("أمر الترشيح شغال", bool(res4 and res4[0]), res4)

    if FAILS:
        print("\n%d فشل" % len(FAILS))
        return 1
    print("\nكل اختبارات كتم التنبيهات وترشيح المادة ناجحة ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
