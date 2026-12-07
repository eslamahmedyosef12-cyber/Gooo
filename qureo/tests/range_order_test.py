# -*- coding: utf-8 -*-
"""نطاق أرقام مقلوب (زي ٤–٢) مش بيحصل غير لما الـPDF يقلب الترتيب — لازم يتصلح."""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import content  # noqa: E402

AR = "٠١٢٣٤٥٦٧٨٩"
RANGE = re.compile(r"([0-9" + AR + r"]{1,3})\s*[–—]\s*([0-9" + AR + r"]{1,3})")


def to_num(s):
    return int("".join(str(AR.index(c)) if c in AR else c for c in s))


def texts_of(level_no):
    data = content.level(level_no)
    for x in data.get("learn") or []:
        yield (level_no, 0, "level_learn", x)
    for lesson in data["lessons"]:
        for x in lesson.get("learn") or []:
            yield (level_no, lesson["n"], "learn", x)
        if lesson.get("title"):
            yield (level_no, lesson["n"], "title", lesson["title"])
        for b in lesson["blocks"]:
            t = b.get("t")
            if t == "say":
                yield (level_no, lesson["n"], "say", b.get("text") or "")
            elif t == "ex":
                yield (level_no, lesson["n"], "ex", " ".join(b.get("prompt") or []))
                if b.get("hint"):
                    yield (level_no, lesson["n"], "hint", b["hint"])
            elif t == "ask":
                yield (level_no, lesson["n"], "ask", b.get("q") or "")
                for o in b.get("options") or []:
                    yield (level_no, lesson["n"], "ask_opt", o)
    for q in data.get("quiz") or []:
        yield (level_no, 0, "quiz", q.get("q") or "")
        if q.get("why"):
            yield (level_no, 0, "quiz_why", q["why"])
        for o in q.get("options") or []:
            yield (level_no, 0, "quiz_opt", o)


def test_no_descending_range():
    bad = []
    for lv in range(1, content.levels_count() + 1):
        for lv_no, ls, field, text in texts_of(lv):
            for m in RANGE.finditer(text):
                try:
                    a, b = to_num(m.group(1)), to_num(m.group(2))
                except ValueError:
                    continue
                if a > b and b > 0:
                    bad.append((lv_no, ls, field, m.group(0), text[:50]))
    assert not bad, bad[:6]


def test_known_ranges_ascend():
    l1 = content.level(1)["lessons"][5]["blocks"][4]["text"]
    assert "٢–٤" in l1 and "٤–٢" not in l1, l1
    l17 = content.level(17)["lessons"][0]["blocks"][65]["text"]
    assert "15–16" in l17 and "16–15" not in l17, l17


if __name__ == "__main__":
    test_no_descending_range()
    test_known_ranges_ascend()
    print("✅ نطاقات الأرقام بترتيبها الصح")
