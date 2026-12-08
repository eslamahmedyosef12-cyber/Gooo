# -*- coding: utf-8 -*-
"""خطوات التمرين لازم تبقى جوه التمرين مش في كارت شرح بعده."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import bot  # noqa: E402
import content  # noqa: E402

# (مستوى، درس، رقم البلوك) — تمارين خطواتها كانت في كارت شرح بعدها
MERGED = [(3, 2, 18), (5, 1, 7), (7, 2, 4)]
# تمرين خطوته بتظهر أصلا كتعليق على كارت الكود اللي بعده، فمش بنكررها
KEPT = [(3, 2, 26), (4, 1, 20)]


def prompt_of(lv, ls, bi):
    blocks = content.level(lv)["lessons"][ls - 1]["blocks"]
    return " ".join(blocks[bi].get("prompt") or [])


def test_steps_moved_into_exercise():
    for lv, ls, bi in MERGED:
        blocks = content.level(lv)["lessons"][ls - 1]["blocks"]
        say = blocks[bi + 1].get("text") or ""
        prompt = prompt_of(lv, ls, bi)
        assert say.strip(), (lv, ls, bi)
        head = say.strip()[:25]
        assert head in prompt, (lv, ls, bi, prompt[:60])


def test_steps_visible_in_lesson_card():
    for lv, ls, bi in MERGED:
        cards = bot.lesson_cards(lv, ls)
        card = next(c for c in cards if c["kind"] == "ex" and c["bi"] == bi)
        say = content.level(lv)["lessons"][ls - 1]["blocks"][bi + 1].get("text") or ""
        assert say.strip()[:20] in card["text"], (lv, ls, bi)


def test_caption_steps_not_duplicated():
    for lv, ls, bi in KEPT:
        prompt = prompt_of(lv, ls, bi)
        assert "اعرض قيمة allowance" not in prompt, prompt


def test_story_line_not_swallowed():
    blocks = content.level(5)["lessons"][0]["blocks"]
    say = next(b["text"] for b in blocks if b.get("t") == "say" and "كان سهلا جدا" in (b.get("text") or ""))
    for lesson in content.level(5)["lessons"]:
        for b in lesson["blocks"]:
            if b.get("t") == "ex":
                assert say not in " ".join(b.get("prompt") or [])


def test_no_empty_exercise_card():
    """مفيش تمرين بيتعرض من غير نص — لو نصه ضاع، تعليماته السطر اللي بعده."""
    import re as _re
    empty = []
    for lv in range(1, content.levels_count() + 1):
        for lesson in content.level(lv)["lessons"]:
            for card in bot.lesson_cards(lv, lesson["n"]):
                if card["kind"] != "ex":
                    continue
                body = _re.sub(r"<[^>]+>", "", card["text"]).strip()
                if len(body) <= len("🏋️ تمرين 9") + 2:
                    empty.append((lv, lesson["n"], card["bi"], body))
    assert not empty, empty[:5]


def test_empty_prompt_takes_following_say():
    blocks = content.level(5)["lessons"][2]["blocks"]
    assert blocks[7]["t"] == "ex"
    assert " ".join(blocks[7]["prompt"]).strip() == "أدخل نفس البرنامج كما يلي.", blocks[7]["prompt"]


if __name__ == "__main__":
    test_steps_moved_into_exercise()
    test_steps_visible_in_lesson_card()
    test_caption_steps_not_duplicated()
    test_no_empty_exercise_card()
    test_empty_prompt_takes_following_say()
    test_story_line_not_swallowed()
    print("✅ خطوات التمارين رجعت جوه التمارين")
