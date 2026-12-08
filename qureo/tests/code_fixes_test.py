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
    assert blocks[20]["solution"] == ["console.log(Math.random());"]
    for lv, ls, bi in ((13, 3, 15), (13, 4, 7)):
        sol = content.level(lv)["lessons"][ls - 1]["blocks"][bi]["solution"]
        assert sol == ["console.log(Math.random());"], (lv, ls, bi, sol)


def test_no_solution_line_starts_with_paren():
    """قوس في أول السطر = الـPDF قلب ترتيب الأقواس."""
    pat = re.compile(r"^\s*\(\s*[A-Za-z_]")
    bad = []
    for lv in range(1, content.levels_count() + 1):
        for lesson in content.level(lv)["lessons"]:
            for b in lesson["blocks"]:
                for line in (b.get("solution") or []) + (b.get("lines") or []):
                    if pat.match(line):
                        bad.append((lv, lesson["n"], line))
        for q in content.level(lv).get("quiz") or []:
            if q.get("t") == "code":
                for line in q.get("answer") or []:
                    if pat.match(line):
                        bad.append((lv, 0, line))
    assert not bad, bad[:5]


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


def test_no_unbalanced_quote_in_code():
    """سطر كود فيه عدد فردي من علامات التنصيص = تنصيص ناقص من الاستخراج."""
    bad = []
    for lv in range(1, content.levels_count() + 1):
        for lesson in content.level(lv)["lessons"]:
            for b in lesson["blocks"]:
                for line in (b.get("lines") or []) + (b.get("solution") or []):
                    if line.replace('\\"', "").count('"') % 2 == 1:
                        bad.append((lv, lesson["n"], line))
        for q in content.level(lv).get("quiz") or []:
            if q.get("t") == "code":
                for line in q.get("answer") or []:
                    if line.replace('\\"', "").count('"') % 2 == 1:
                        bad.append((lv, 0, line))
    assert not bad, bad[:5]


if __name__ == "__main__":
    test_split3_returns_inside_function()
    test_random_solution_is_callable()
    test_no_solution_line_starts_with_paren()
    test_no_unbalanced_quote_in_code()
    test_no_lone_keyword_code_card()
    test_stray_return_block_still_in_data_but_not_shown()
    print("✅ إصلاحات الكود المقلوب شغالة")
