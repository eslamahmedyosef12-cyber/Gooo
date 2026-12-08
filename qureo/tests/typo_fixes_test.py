# -*- coding: utf-8 -*-
"""كلمات اتقلب ترتيب حروفها في الاستخراج (هلل بدل لله)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import content  # noqa: E402

GOOD = "الحمد لله"


def says():
    for lv in range(1, content.levels_count() + 1):
        for lesson in content.level(lv)["lessons"]:
            for b in lesson["blocks"]:
                if b.get("t") == "say" and b.get("text"):
                    yield lv, lesson["n"], b["text"]


def test_no_swapped_hamd():
    bad = [(lv, ls, t[:40]) for lv, ls, t in says() if "هلل" in t]
    assert not bad, bad[:5]


def test_hamd_fixed():
    hits = [t for _, _, t in says() if GOOD in t]
    assert len(hits) >= 2, len(hits)


if __name__ == "__main__":
    test_no_swapped_hamd()
    test_hamd_fixed()
    print("✅ الكلمات المقلوبة اتصلحت")
