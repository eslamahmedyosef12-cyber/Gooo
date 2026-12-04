# -*- coding: utf-8 -*-
"""تنظيف نص عربي اتكسّر من الـPDF (فواصل جوه الأرقام، نقط زيادة، مسافات).

القواعد دي محافظة: بتعدّل الشكل من غير ما تغيّر المعنى، وبتتطبق وقت التحميل
عشان تفضل شغالة لو المحتوى اتبنى تاني من الملف الأصلي.
"""

import re

RULES = [
    # "يساوي، 1" / "هي، 100" — فاصلة دخلت مكان علامة يساوي
    (re.compile(r"(\b(?:يساوي|هي|هو|كذلك|من أو يساوي|أو))\s*،\s*(?=[\d\"'(])"), r"\1 "),
    # فاصلة قبل رقم على طول
    (re.compile(r"\s*،\s*(?=\d)"), " "),
    # نقط متتالية من التكسير
    (re.compile(r"\.{2,}"), "."),
    # مسافة قبل الفاصلة أو النقطة
    (re.compile(r"\s+([،.])"), r"\1"),
    # مسافات زيادة
    (re.compile(r"[ \t]{2,}"), " "),
    # "إذن." في وسط الجملة
    (re.compile(r"إذن\.\s*(?=[أ-ي])"), "إذن "),
    # أقواس مقلوبة من الـPDF: ")نص("
    (re.compile(r"\)\s*([^()]{1,40}?)\s*\("), r"(\1)"),
]

KEEP = re.compile(r"[\u0600-\u06FF]")


def clean(s: str) -> str:
    if not s or not isinstance(s, str):
        return s
    out = s.strip()
    for pat, rep in RULES:
        out = pat.sub(rep, out)
    return out.strip()


def clean_list(items):
    return [clean(x) for x in (items or [])]
