"""تصحيح كود الطالب مقارنة بالحل المرجعي — من غير تنفيذ أي كود.

الطالب بيبعت كوده في رسالة، وإحنا بنقارنه بالحل بعد تطبيع بسيط
(مسافات، علامات تنصيص، الفاصلة المنقوطة)، وبعدين بنقول له أول اختلاف.
"""

import difflib
import re

TOKEN_RE = re.compile(
    r'"(?:[^"\\]|\\.)*"'
    r"|'(?:[^'\\]|\\.)*'"
    r"|[A-Za-z_$][A-Za-z0-9_$]*"
    r"|\d+(?:\.\d+)?"
    r"|===|!==|==|!=|<=|>=|&&|\|\||=>"
    r"|\S"
)

FENCE_RE = re.compile(r"^\s*```[A-Za-z]*\s*|\s*```\s*$", re.S)
BLOCK_COMMENT_RE = re.compile(r"/\*.*?\*/", re.S)
LINE_COMMENT_RE = re.compile(r"//[^\n]*")

SMART_MAP = {
    "\u201c": '"',
    "\u201d": '"',
    "\u201e": '"',
    "\u2018": "'",
    "\u2019": "'",
    "\u061b": ";",
    "\u00a0": " ",
}


def clean(src: str) -> str:
    """يشيل أسوار الماركداون والعلامات الذكية اللي بتيجي من الموبايل."""
    s = src or ""
    s = FENCE_RE.sub("", s.strip())
    for k, v in SMART_MAP.items():
        s = s.replace(k, v)
    return s.strip()


def tokens(src: str):
    s = LINE_COMMENT_RE.sub(" ", BLOCK_COMMENT_RE.sub(" ", clean(src)))
    out = []
    for t in TOKEN_RE.findall(s):
        if t == ";":  # الفاصلة المنقوطة اختيارية في المقارنة
            continue
        if t[:1] in "\"'" and len(t) >= 2:
            t = '"' + t[1:-1] + '"'
        out.append(t)
    return out


def _balance_notes(src: str):
    notes = []
    for op, cl, label in (("(", ")", "الأقواس"), ("[", "]", "الأقواس المربعة"), ("{", "}", "الأقواس المعقوفة")):
        if src.count(op) != src.count(cl):
            notes.append(f"{label} مش متوازنة: عندك {src.count(op)} {op} و{src.count(cl)} {cl}.")
    if src.count('"') % 2 or src.count("'") % 2:
        notes.append("فيه علامة تنصيص مفتوحة من غير قفل.")
    return notes


def _case_notes(src: str):
    notes = []
    for wrong, right in (("Console.", "console."), ("console.Log", "console.log"),
                         ("Function ", "function "), ("Document.", "document."),
                         ("Window.", "window.")):
        if wrong in src and wrong != right:
            notes.append(f"اكتب <code>{right}</code> بحروف صغيرة مش <code>{wrong.strip()}</code>.")
    return notes


def _first_diff(a, b):
    """أول موضع بيختلف فيه كود الطالب عن الحل."""
    sm = difflib.SequenceMatcher(a=a, b=b, autojunk=False)
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag == "equal":
            continue
        got = " ".join(a[i1:i2])[:120] or "(ناقص)"
        want = " ".join(b[j1:j2])[:120] or "(زيادة عندك)"
        return want, got
    return "", ""


def compare(student: str, solution_lines) -> dict:
    """يرجّع dict: ok / score / notes / want / got."""
    sol = "\n".join(solution_lines or [])
    a, b = tokens(student), tokens(sol)
    if not b:
        return {
            "ok": False,
            "score": 0,
            "notes": ["التمرين ده مفيهوش حل مرجعي جاهز — راجعه مع معلمك."],
            "want": "",
            "got": "",
        }
    if a == b:
        return {"ok": True, "score": 100, "notes": [], "want": "", "got": ""}

    score = int(round(100 * difflib.SequenceMatcher(a=a, b=b, autojunk=False).ratio()))
    src = clean(student)
    notes = _balance_notes(src) + _case_notes(src)
    want, got = _first_diff(a, b)
    if not a:
        notes.append("مفيش كود في الرسالة — ابعته كرسالة نص عادية من غير صورة.")
    # ok يعني "مطابق بالظبط" بس. قبل كده كان score>=95، فكود فيه غلطة صغيرة
    # (زي 250*2 بدل 250*1 أو حرف ناقص في نص) كان بيتعلّم "تمام" والتمرين بيتحسب
    # محلول وهو غلط. القريب بيتقاله "قريب جدًا" مع أول فرق، من غير ما يتحسب.
    return {"ok": False, "score": score, "notes": notes, "want": want, "got": got}
