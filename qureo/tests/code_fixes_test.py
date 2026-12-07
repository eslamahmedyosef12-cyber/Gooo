# -*- coding: utf-8 -*-
"""إصلاحات كود اتقلب ترتيبه من الـPDF، وكارت كود فاضل فيه كلمة لوحدها."""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import bot  # noqa: E402
import content  # noqa: E402


def test_split3_returns_inside_function():
    blocks = content.level(14)["lessons"][0]["blocks"]
    lines = blocks[24]["lines"]
    assert lines == ["function split3(total) {", "let result = total / 3;", "return result;", "}"], lines
    assert not any(x.strip().startswith("} ;") for x in lines)


def test_random_solution_is_callable():
    blocks = content.level(14)["lessons"][0]["blocks"]
    sol = blocks[20]["solution"]
    assert sol == ["console.log(Math.random());"], sol


def test_no_lone_keyword_code_card():
    bad = []
    for lv in range(1, content.levels_count() + 1):
        for lesson in content.level(lv)["lessons"]:
            for card in bot.lesson_cards(lv, lesson["n"]):
                body = re.sub(r"<[^>]+>", "", card["text"]).strip()
                if body and re.fullmatch(r"(return|break|continue|else|\}|\{)\s*;?", body):
                    bad.append((lv, lesson["n"], body))
    assert not bad, bad[:5]


def test_stray_return_block_still_in_data_but_not_shown():
    blocks = content.level(13)["lessons"][0]["blocks"]
    assert blocks[29]["lines"] == ["return"]
    cards = bot.lesson_cards(13, 1)
    assert not any("<pre>return</pre>" in c["text"] for c in cards)


if __name__ == "__main__":
    test_split3_returns_inside_function()
    test_random_solution_is_callable()
    test_no_lone_keyword_code_card()
    test_stray_return_block_still_in_data_but_not_shown()
    print("✅ إصلاحات الكود المقلوب شغالة")
