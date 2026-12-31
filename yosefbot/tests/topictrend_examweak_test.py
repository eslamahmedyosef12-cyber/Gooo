#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار: /topictrend (تغيّر ثقتك) + /examweak (امتحاناتك والمواضيع الضعيفة) — يوسف بوت."""
import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

TMP = tempfile.mkdtemp(prefix="yosef-ttw-")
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
        {"k": "nahw", "n": "النحو", "items": [{"t": "المرفوعات"}]},
        {"k": "eng", "n": "الإنجليزي", "items": [{"t": "القراءة"}]},
    ])
    today = plus.now_local().date()

    # ---------- ١) مفيش تاريخ تغيير
    txt = plus.topictrend_text(30, plus.load())
    check("مفيش تغيير: رسالة", "مفيش تغيير مسجل" in txt, txt[:200])
    check("مفيش تغيير: توجيه", "/topics" in txt, txt[:300])

    # ---------- ٢) أول تسجيل مش بيتحسب تغيير
    plus.add_topic("fiqh", "الوضوء", 2, st=plus.load())
    st = plus.load()
    check("أول تسجيل: تاريخ فاضي", st.get("topic_history") == [], st.get("topic_history"))
    txt = plus.topictrend_text(30, plus.load())
    check("أول تسجيل: لسه مفيش تغيير", "مفيش تغيير مسجل" in txt, txt[:200])

    # ---------- ٣) تحسّن
    plus.add_topic("fiqh", "الوضوء", 4, st=plus.load())
    st = plus.load()
    check("التغيير اتسجل", len(st.get("topic_history") or []) == 1, st.get("topic_history"))
    rec = (st.get("topic_history") or [{}])[0]
    check("التغيير فيه من وإلى", rec.get("from") == 2 and rec.get("c") == 4, rec)
    txt = plus.topictrend_text(30, plus.load())
    check("فيه عنوان التحسن", "اتحسنت" in txt, txt[:300])
    check("فيه الموضوع", "الوضوء" in txt, txt[:400])
    check("فيه 2/٥ → 4/٥", "2/٥ → 4/٥" in txt, txt[:400])

    # ---------- ٤) نزول
    plus.add_topic("nahw", "المرفوعات", 5, st=plus.load())
    plus.add_topic("nahw", "المرفوعات", 2, st=plus.load())
    txt = plus.topictrend_text(30, plus.load())
    check("فيه عنوان النزول", "نزلت" in txt, txt[:500])
    check("فيه 5/٥ → 2/٥", "5/٥ → 2/٥" in txt, txt[:500])

    # ---------- ٥) نفس الدرجة مش تغيير
    plus.add_topic("fiqh", "الصلاة", 3, st=plus.load())
    plus.add_topic("fiqh", "الصلاة", 3, st=plus.load())
    st = plus.load()
    check("نفس الدرجة مش مسجلة", len(st.get("topic_history") or []) == 2, st.get("topic_history"))

    # ---------- ٦) نافذة الأيام
    st = plus.load()
    st["topic_history"] = [{"sid": "fiqh", "t": "الوضوء", "c": 5, "from": 1,
                            "d": (today - dt.timedelta(days=60)).isoformat()}]
    plus.save(st)
    txt = plus.topictrend_text(7, plus.load())
    check("القديم برّه النافذة", "مفيش تغيير مسجل" in txt, txt[:300])

    # ---------- ٧) امتحانات ومواضيع ضعيفة
    txt = plus.exam_weak_text(plus.load())
    check("مفيش امتحانات: رسالة", "مفيش امتحانات جاية" in txt, txt[:200])
    check("مفيش امتحانات: توجيه", "/exam" in txt, txt[:300])

    st = plus.load()
    st["exams"] = {"fiqh": (today + dt.timedelta(days=3)).isoformat(),
                   "nahw": (today - dt.timedelta(days=2)).isoformat()}
    plus.save(st)
    txt = plus.exam_weak_text(plus.load())
    check("فيه عنوان", "امتحاناتك الجاية" in txt, txt[:200])
    check("فيه الفقه", "الفقه" in txt, txt[:400])
    check("فيه فاضل 3 يوم", "فاضل 3 يوم" in txt, txt[:400])
    check("الامتحان اللي فات مستبعد", "النحو" not in txt, txt[:400])
    plus.add_topic("fiqh", "الصلاة", 1, st=plus.load())
    txt = plus.exam_weak_text(plus.load())
    check("فيه الموضوع الضعيف", "الصلاة 1/٥" in txt, txt[:600])
    check("فيه توجيه الخطة", "/examplan fiqh" in txt, txt[-200:])

    st = plus.load()
    st["exams"] = {"nahw": today.isoformat(), "eng": today.isoformat()}
    plus.save(st)
    txt = plus.exam_weak_text(plus.load())
    check("امتحان النهارده", "النهارده" in txt, txt[:400])
    check("الموضوع الضعيف ظاهر", "المرفوعات 2/٥" in txt, txt[:400])
    check("مفيش مواضيع: توجيه", "/topics eng" in txt, txt[:500])

    # ---------- ٨) الأوامر في الدليل
    names = [c for _, rows in plus.HELP_GROUPS for c, _ in rows]
    check("/topictrend في الدليل", "/topictrend" in names, names[-6:])
    check("/examweak في الدليل", "/examweak" in names, names[-6:])

    print()
    if FAILS:
        print("FAILED %d: %s" % (len(FAILS), ", ".join(FAILS)))
        return 1
    print("كل الاختبارات عدّت ✅")
    return 0


if __name__ == "__main__":
    sys.exit(main())
