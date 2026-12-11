# -*- coding: utf-8 -*-
"""سؤال الدرس لازم يظهر كارت جوه الدرس — علامة الاستفهام مش سبب لإخفاء السؤال."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import bot  # noqa: E402
import content  # noqa: E402


def asks_of(level_no, lesson_no):
    lesson = content.level(level_no)["lessons"][lesson_no - 1]
    return [(bi, b) for bi, b in enumerate(lesson.get("blocks") or []) if b.get("t") == "ask"]


def test_every_ask_has_card():
    missing = []
    total = 0
    for lv in range(1, content.levels_count() + 1):
        for lesson in content.level(lv)["lessons"]:
            shown = {c["bi"] for c in bot.lesson_cards(lv, lesson["n"]) if c["kind"] in ("ask", "ask_static")}
            for bi, b in asks_of(lv, lesson["n"]):
                total += 1
                if bi not in shown:
                    missing.append((lv, lesson["n"], bi, (b.get("q") or "")[:40]))
    assert total >= 20, total
    assert not missing, missing[:5]


def test_question_mark_kept():
    assert bot._ask_ok({"t": "ask", "q": "هل سيعرض البرنامج التالي «true» أم «false»؟", "options": [], "answer": -1})
    assert bot._ask_ok({"t": "ask", "q": "ما نوع البرنامج التالي؟", "options": ["سلسلة نصية", "القيمة العددية"], "answer": -1})


def test_empty_or_foreign_ask_dropped():
    assert not bot._ask_ok({"t": "ask", "q": "", "options": []})
    assert not bot._ask_ok({"t": "ask", "q": "ok?", "options": []})


def test_static_ask_keeps_think_line():
    txt = bot.ask_text({"t": "ask", "q": "ماذا تسمى علامة &؟", "options": [], "answer": -1}, reveal=True)
    assert "علامة &" in txt
    assert "فكّر" in txt


def test_static_ask_lists_options():
    txt = bot.ask_text({"t": "ask", "q": "هل سيخرج البرنامج true أم false؟", "options": ["true", "false"], "answer": -1}, reveal=True)
    assert "• true" in txt and "• false" in txt


def test_interactive_ask_keeps_buttons():
    b = {"t": "ask", "q": "ماذا تسمى الشاشة السوداء التي تكتب فيها برنامجك؟",
         "options": ["المحرر", "السبورة", "المفكر"], "answer": 0}
    kind = "ask" if b.get("answer", -1) >= 0 else "ask_static"
    assert kind == "ask"
    txt = bot.ask_text(b)
    assert "فكّر" not in txt


if __name__ == "__main__":
    test_every_ask_has_card()
    test_question_mark_kept()
    test_empty_or_foreign_ask_dropped()
    test_static_ask_keeps_think_line()
    test_static_ask_lists_options()
    test_interactive_ask_keeps_buttons()
    print("✅ كروت الأسئلة ظاهرة")
