# -*- coding: utf-8 -*-
"""تنظيف نص عربي اتكسّر من الـPDF (أقواس اتقلبت، نقط زيادة، مسافات).

فيه مستويين:
- clean(): القواعد القديمة + الجديدة، بتتطبق على أسئلة الاختبار والتمارين.
- clean_text(): القواعد الآمنة بس (أقواس ونقط قبل الأرقام ومسافات)، بتتطبق على
  كلام القصة والشرح، عشان ما نلمسش النقط اللي في وسط الكلام (...).
الاتنين بيتطبقوا وقت التحميل عشان يفضلوا شغالين لو المحتوى اتبنى تاني.
"""

import re

# قواعد الأقواس والنقط — آمنة على أي نص عربي
SAFE_RULES = [
    # "( )console" / "(.)or" / "( )Rounding off" — الكلمة الإنجليزية اتزحزحت برّه القوسين
    (re.compile(r"\(\s*\.?\s*\)\s*([A-Za-z][A-Za-z0-9_]*(?:\s+[A-Za-z][A-Za-z0-9_]*)*)"), r"(\1)"),
    # "(.)0" — الرقم اتزحزح برّه القوسين
    (re.compile(r"\(\s*\.\s*\)\s*(\d)"), r"(\1)"),
    # "إلى)( Math.random" — القوسين اتقلبوا حوالين اسم دالة منقطة
    (re.compile(r"([\u0600-\u06FF])\s*\)\s*\(\s*([A-Za-z][A-Za-z0-9_]*(?:\.[A-Za-z][A-Za-z0-9_]*)+)\s*"), r"\1 \2()"),
    (re.compile(r"\)\s*\(\s*([A-Za-z][A-Za-z0-9_]*(?:\.[A-Za-z][A-Za-z0-9_]*)+)\s*"), r"\1()"),
    # "وحدة التحكم) (Console" — القوسين اتقلبوا في النص العربي
    (re.compile(r"([\u0600-\u06FF])\s*\)\s*\(\s*([A-Za-z][A-Za-z0-9_. ]*?)\s*([\u0600-\u06FF،؛؟!.]|$)"), r"\1 (\2)\3"),
    # "هي.0" / "القيمة.5" — النقطة اتزحزحت قبل الرقم
    (re.compile(r"([\u0600-\u06FF])\.(?=\d)"), r"\1 "),
    # مسافة ناقصة حوالين الأقواس وسط الكلام العربي
    (re.compile(r"([\u0600-\u06FF])\("), r"\1 ("),
    (re.compile(r"\)(?=[\u0621-\u064A])"), ") "),
    # مسافات زيادة
    (re.compile(r"[ \t]{2,}"), " "),
]

RULES = [
    # "يساوي، 1" / "هي، 100" — فاصلة دخلت مكان علامة يساوي
    (re.compile(r"(\b(?:يساوي|تساوي|هي|هو|كذلك|من أو يساوي|أو|له|المتغير))\s*،\s*(?=[\d\"'(])"), r"\1 "),
    # نقط متتالية من التكسير
    (re.compile(r"\.{2,}"), "."),
    # "إذن." في وسط الجملة
    (re.compile(r"إذن\.\s*(?=[أ-ي])"), "إذن "),
] + SAFE_RULES + [
    # مسافة قبل الفاصلة أو النقطة
    (re.compile(r"\s+([،.])"), r"\1"),
]

KEEP = re.compile(r"[\u0600-\u06FF]")


def _apply(rules, s: str) -> str:
    out = s.strip()
    for pat, rep in rules:
        out = pat.sub(rep, out)
    return out.strip()


def clean(s: str) -> str:
    """تنظيف كامل: أسئلة الاختبار والتمارين."""
    if not s or not isinstance(s, str):
        return s
    return _apply(RULES, s)


def clean_text(s: str) -> str:
    """تنظيف آمن لكلام القصة والشرح — مابيمسحش النقط اللي في وسط الكلام."""
    if not s or not isinstance(s, str):
        return s
    return _apply(SAFE_RULES, s)


def clean_list(items):
    return [clean(x) for x in (items or [])]


def clean_text_list(items):
    return [clean_text(x) for x in (items or [])]
