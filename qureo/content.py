# -*- coding: utf-8 -*-
"""طبقة المحتوى: تحميل المستويات عند الطلب فقط (مش كل المذكرة في الذاكرة)."""
import json
from functools import lru_cache
from pathlib import Path

CONTENT_DIR = Path(__file__).resolve().parent / "content"


@lru_cache(maxsize=1)
def index() -> dict:
    """فهرس صغير: عناوين المستويات والدروس + مراجعة سريعة."""
    return json.loads((CONTENT_DIR / "index.json").read_text(encoding="utf-8"))


@lru_cache(maxsize=4)
def level(n: int) -> dict:
    """مستوى واحد كامل (شرح + تمارين + اختبار)."""
    path = CONTENT_DIR / "levels" / f"{int(n):02d}.json"
    return json.loads(path.read_text(encoding="utf-8"))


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
