"""تصحيح كود الطالب مقارنة بالحل المرجعي — من غير تنفيذ أي كود.

الطالب بيبعت كوده في رسالة، وإحنا بنقارنه بالحل بعد تطبيع بسيط
(مسافات، علامات تنصيص، الفاصلة المنقوطة)، وبعدين بنقول له أول اختلاف.
"""

import difflib
import html
import os
import re
import shutil
import subprocess
import tempfile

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


def _node_output(src: str, timeout: float = 4.0):
    """يشغّل الكود بـ node (لو موجود) ويرجّع (الحالة، الناتج). الحالة: ok / error / timeout."""
    node = shutil.which("node")
    if not node or not src.strip():
        return None
    with tempfile.TemporaryDirectory() as d:
        path = os.path.join(d, "main.js")
        with open(path, "w", encoding="utf-8") as f:
            f.write(src)
        try:
            r = subprocess.run(
                [node, path], capture_output=True, text=True, timeout=timeout, cwd=d
            )
        except (subprocess.TimeoutExpired, OSError):
            return ("timeout", "")
    if r.returncode != 0:
        lines = [ln.strip() for ln in (r.stderr or "").splitlines() if ln.strip()]
        pick = next(
            (ln for ln in lines if "Error" in ln or "error" in ln), lines[0] if lines else ""
        )
        return ("error", pick[:300])
    return ("ok", (r.stdout or "").strip())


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
    got_run = None
    if src and len(src) <= 4000:
        got_run = _node_output(src)
        want_run = _node_output(sol)
        if (
            got_run
            and want_run
            and got_run[0] == "ok"
            and want_run[0] == "ok"
            and got_run[1] == want_run[1]
            and want_run[1]
        ):
            return {
                "ok": True,
                "score": 100,
                "notes": ["كودك مكتوب بطريقة مختلفة عن الحل، بس لما شغّلته طلع نفس الناتج بالظبط ✅"],
                "want": "",
                "got": "",
                "by_output": True,
            }
        if got_run and got_run[0] == "error":
            notes.insert(
                0, f"الكود بيدي خطأ لما بيتشغّل: <code>{html.escape(got_run[1])}</code>"
            )
        elif got_run and got_run[0] == "timeout":
            notes.insert(0, "الكود بيلفّ في حلقة من غير ما يقف — شوف شرط الخروج في الـ loop.")
    want, got = _first_diff(a, b)
    if not a:
        notes.append("مفيش كود في الرسالة — ابعته كرسالة نص عادية من غير صورة.")
    if got_run and got_run[0] == "error":
        # الكود مش بيشتغل خالص — مش هنقول له "تمام" حتى لو شبه الحل.
        return {
            "ok": False,
            "score": min(score, 90),
            "notes": notes,
            "want": want,
            "got": got,
            "runtime_error": True,
        }
    return {"ok": score >= 95, "score": score, "notes": notes, "want": want, "got": got}
