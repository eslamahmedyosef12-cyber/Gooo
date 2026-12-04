# -*- coding: utf-8 -*-
"""طبقة المحتوى: تحميل المستويات عند الطلب فقط (مش كل المذكرة في الذاكرة)."""
import json
from functools import lru_cache
from pathlib import Path

import textfix

CONTENT_DIR = Path(__file__).resolve().parent / "content"


@lru_cache(maxsize=1)
def index() -> dict:
    """فهرس صغير: عناوين المستويات والدروس + مراجعة سريعة."""
    return json.loads((CONTENT_DIR / "index.json").read_text(encoding="utf-8"))


@lru_cache(maxsize=1)
def fixes() -> dict:
    """الخلاصات المكتوبة بإيد (تتطبق فوق المحتوى المستخرج من الـPDF)."""
    p = CONTENT_DIR / "summary_fixes.json"
    if not p.exists():
        return {}
    return json.loads(p.read_text(encoding="utf-8"))


@lru_cache(maxsize=4)
def level(n: int) -> dict:
    """مستوى واحد كامل (شرح + تمارين + اختبار)."""
    path = CONTENT_DIR / "levels" / f"{int(n):02d}.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    fix = fixes()
    if fix:
        for lesson in data.get("lessons", []):
            pts = fix.get(f"{int(n)}:{lesson.get('n')}")
            if pts:
                lesson["summary"] = list(pts)
                lesson["summary_source"] = "hand"
    extra = extra_exercises()
    if extra:
        for lesson in data.get("lessons", []):
            for item in extra.get(f"{int(n)}:{lesson.get('n')}", []):
                lesson.setdefault("blocks", []).append(dict(item))
    for lesson in data.get("lessons", []):
        blocks = lesson.get("blocks", [])
        # تمارين "شغّل الكود زي ما هو" ملهاش حل في الأصل، ومفيش زر تشغيل في تيليجرام:
        # بنحوّلها لمهمة "اكتب الكود بإيدك" وحلّها آخر كود قبلها، فتبقى قابلة للتصحيح.
        for idx, b in enumerate(blocks):
            if b.get("t") != "ex" or (b.get("solution") or []):
                continue
            prev = None
            for j in range(idx - 1, -1, -1):
                if blocks[j].get("t") == "code" and blocks[j].get("lines"):
                    prev = blocks[j]
                    break
            if not prev:
                continue
            b["solution"] = list(prev["lines"])
            b["prompt"] = [
                "اكتب الكود اللي فوق بإيدك في محررك (من غير نسخ ولصق)، وشغّله، "
                "وبعدين ابعته هنا — هقارنه بالكود الأصلي وأقولك لو فيه فرق."
            ]
            b["auto"] = True
        for b in blocks:
            if b.get("t") == "ex":
                if b.get("prompt"):
                    b["prompt"] = textfix.clean_list(b["prompt"])
                if b.get("hint"):
                    b["hint"] = textfix.clean(b["hint"])
            elif b.get("t") == "ask":
                if b.get("q"):
                    b["q"] = textfix.clean(b["q"])
                if b.get("options"):
                    b["options"] = textfix.clean_list(b["options"])
    ans = quiz_answer_fixes()
    if ans:
        for qi, q in enumerate(data.get("quiz", [])):
            fixed = ans.get(f"{int(n)}:{qi}")
            if isinstance(fixed, int) and 0 <= fixed < len(q.get("options") or []):
                q["answer"] = fixed
    for q in data.get("quiz", []):
        if q.get("q"):
            q["q"] = textfix.clean(q["q"])
        if q.get("why"):
            q["why"] = textfix.clean(q["why"])
        if q.get("options"):
            q["options"] = textfix.clean_list(q["options"])
    return data


@lru_cache(maxsize=1)
def quiz_answer_fixes() -> dict:
    """تصحيحات إجابات اتأكدت بتشغيل الكود فعليًا (مفتاح: 'مستوى:ترتيب السؤال')."""
    p = CONTENT_DIR / "quiz_answer_fixes.json"
    if not p.exists():
        return {}
    return json.loads(p.read_text(encoding="utf-8"))


@lru_cache(maxsize=1)
def extra_exercises() -> dict:
    """تمارين إضافية مكتوبة بإيد لدروس ناقصة (بتتضاف وقت التحميل)."""
    p = CONTENT_DIR / "extra_exercises.json"
    if not p.exists():
        return {}
    return json.loads(p.read_text(encoding="utf-8"))


def has_hand_summary(lv: int, ls: int) -> bool:
    return f"{int(lv)}:{int(ls)}" in fixes()


def levels_count() -> int:
    return len(index()["levels"])


def level_title(n: int) -> str:
    for lv in index()["levels"]:
        if lv["n"] == n:
            return lv["title"]
    return f"المستوى {n}"


def level_brief(n: int) -> dict:
    for lv in index()["levels"]:
        if lv["n"] == n:
            return lv
    return {"n": n, "title": f"المستوى {n}", "lessons": [], "quiz_count": 0, "intro": ""}


def stats() -> dict:
    return index().get("stats", {})
