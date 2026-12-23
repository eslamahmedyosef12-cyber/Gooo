# -*- coding: utf-8 -*-
"""مصدر واحد لكل روابط صاحب البوت — أي رابط يتغيّر هنا بس.

ممنوع تمامًا: قناة اليوتيوب القديمة (اتقفلت) — مش بتتضاف هنا ولا في أي مكان تاني.
"""

OWNER_LABEL = "👤 المصري Goo"

PROFILE_LINKS = [
    ("👤 المصري Goo — تيليجرام", "https://t.me/Gx_o5"),
    ("💬 واتساب", "https://wa.me/201144864084"),
    ("📘 فيسبوك", "https://www.facebook.com/profile.php?id=61597513671526"),
    ("🌐 GOO Hub", "https://goo-hub.surge.sh"),
]

BOT_LINKS = [
    ("📣 قناة المراجعات", "https://t.me/AzharGoo2027"),
    ("🤖 بوت المراجعات", "https://t.me/AzharGoo2027Bot"),
    ("📚 بوت Qureo", "https://t.me/goo_qureo_bot"),
]

# أي دومين من دول ممنوع يظهر في أي زرار أو رسالة
BANNED_HOSTS = ("youtube.com", "youtu.be", "youtube")


def all_links():
    """كل الروابط اللي بتظهر للطالب، بنفس الترتيب في كل بوت."""
    return PROFILE_LINKS + BOT_LINKS


def check_links():
    """بيرجّع الروابط الممنوعة اللي اتلقطت (لازم تفضل فاضية)."""
    bad = []
    for label, url in all_links():
        low = (url or "").lower()
        if any(host in low for host in BANNED_HOSTS):
            bad.append((label, url))
    return bad


def links_text(title=None) -> str:
    head = title or OWNER_LABEL
    return "%s\n\nكل حساباتي في مكان واحد — اضغط على أي زر:" % head


def links_rows(with_back=True):
    rows = [[{"text": label, "url": url}] for label, url in all_links()]
    if with_back:
        rows.append([{"text": "🔙 رجوع", "callback_data": "home"}])
    return rows
