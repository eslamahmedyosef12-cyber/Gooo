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
    for lesson in data.get("lessons", []):
        for b in lesson.get("blocks", []):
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
    for q in data.get("quiz", []):
        if q.get("q"):
            q["q"] = textfix.clean(q["q"])
        if q.get("why"):
            q["why"] = textfix.clean(q["why"])
        if q.get("options"):
            q["options"] = textfix.clean_list(q["options"])
    return data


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
