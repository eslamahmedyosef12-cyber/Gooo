# -*- coding: utf-8 -*-
"""اختبار واجهة المحرر (FastAPI) — الدخول بكود الطالب + PIN، وعزل المشاريع بين الطلاب.

بيشتغل من غير إنترنت ومن غير تيليجرام: بيبني قاعدة بيانات مؤقتة، بيسجّل طالبين،
وبيمشي على كل مسارات /api بتاعة المحرر.
"""
import hashlib
import hmac
import json
import os
import sys
import tempfile
import time
import urllib.parse
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

os.environ["DB_PATH"] = tempfile.mktemp(prefix="qureo_web_", suffix=".db")
os.environ["BOT_TOKEN"] = "123456:TEST-TOKEN-FOR-WEBAPP"
os.environ["DEV_MODE"] = "false"

import db  # noqa: E402
import webapp  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

ok = 0
bad = []


def check(cond, label):
    global ok
    if cond:
        ok += 1
        print(f"  ✅ {label}")
    else:
        bad.append(label)
        print(f"  ❌ {label}")


def main():
    db.init_db()
    db.register_user(1001, "طالب تجريبي", "الأول الثانوي")
    db.set_pin(1001, "4321")
    db.register_user(2002, "طالب تاني", "الثاني الثانوي")
    db.set_pin(2002, "9876")
    code1 = db.get_registration(1001)["code"]
    code2 = db.get_registration(2002)["code"]

    c = TestClient(webapp.app)

    r = c.get("/healthz")
    check(r.status_code == 200, "/healthz شغال")

    r = c.get("/")
    check(r.status_code == 200 and "QUREO" in r.text, "الصفحة الرئيسية بتفتح")

    r = c.post("/api/login", json={"code": code1, "pin": "0000"})
    check(r.status_code == 401, "PIN غلط بيترفض")

    r = c.post("/api/login", json={"code": code1, "pin": "4321"})
    check(r.status_code == 200 and r.json().get("token"), "الدخول بكود + PIN صح")
    tok1 = r.json()["token"]
    h1 = {"Authorization": f"Bearer {tok1}"}

    r = c.post("/api/login", json={"code": code2, "pin": "9876"})
    tok2 = r.json()["token"]
    h2 = {"Authorization": f"Bearer {tok2}"}

    r = c.get("/api/me", headers=h1)
    check(r.status_code == 200 and r.json()["name"] == "طالب تجريبي", "/api/me بيرجّع اسم الطالب")
    check(r.json().get("code", "").replace("-", "").upper() == code1.replace("-", "").upper(), "الكود بيظهر في الملف")

    r = c.get("/api/projects")
    check(r.status_code in (401, 403, 422), "من غير توكن مفيش مشاريع")

    r = c.get("/api/projects", headers={"Authorization": "Bearer nonsense"})
    check(r.status_code == 401, "توكن مزيف بيترفض")

    r = c.post("/api/projects", json={"name": "مشروعي", "language": "javascript", "code": "console.log(1);"}, headers=h1)
    check(r.status_code in (200, 201), "إنشاء مشروع")
    pid = r.json().get("id")

    r = c.post("/api/projects", json={"name": "مشروع تاني", "language": "python", "code": "print(2)"}, headers=h1)
    check(r.status_code in (200, 201), "مشروع تاني لنفس الطالب")

    r = c.get("/api/projects", headers=h1)
    check(r.status_code == 200 and len(r.json()) == 2, "قائمة مشاريع الطالب فيها 2")

    r = c.get(f"/api/projects/{pid}", headers=h1)
    check(r.status_code == 200 and "console.log" in r.json().get("code", ""), "فتح مشروع بالكود")

    r = c.put(f"/api/projects/{pid}", json={"name": "مشروعي المعدل", "language": "javascript", "code": "console.log(2);"}, headers=h1)
    check(r.status_code == 200, "تعديل المشروع")

    r = c.get(f"/api/projects/{pid}", headers=h2)
    check(r.status_code == 404, "طالب تاني مش بيشوف مشروع غيره")

    r = c.put(f"/api/projects/{pid}", json={"name": "x", "language": "javascript", "code": "hack()"}, headers=h2)
    check(r.status_code == 404, "طالب تاني مش بيقدر يعدل مشروع غيره")

    r = c.delete(f"/api/projects/{pid}", headers=h2)
    check(r.status_code == 404, "طالب تاني مش بيقدر يحذف مشروع غيره")

    r = c.get("/api/projects", headers=h2)
    check(r.status_code == 200 and len(r.json()) == 0, "مشاريع الطالب التاني فاضية")

    r = c.post("/api/projects", json={"name": "x" * 61, "language": "javascript", "code": "a"}, headers=h1)
    check(r.status_code == 422, "اسم مشروع أطول من 60 بيترفض")

    r = c.post("/api/projects", json={"name": "big", "language": "javascript", "code": "a" * 25001}, headers=h1)
    check(r.status_code == 422, "كود أطول من 25,000 بيترفض")

    r = c.delete(f"/api/projects/{pid}", headers=h1)
    check(r.status_code == 200, "حذف المشروع")

    r = c.get("/api/projects", headers=h1)
    check(len(r.json()) == 1, "بعد الحذف فضل مشروع واحد")

    # ---- مسار تيليجرام: initData موقّع بـ HMAC ----
    def make_init_data(uid, tamper=False):
        data = {
            "auth_date": str(int(time.time())),
            "query_id": "AAEtest",
            "user": json.dumps({"id": uid, "first_name": "طالب تيليجرام", "username": "tgtest"}, ensure_ascii=False),
        }
        check = "\n".join(f"{k}={v}" for k, v in sorted(data.items()))
        secret = hmac.new(b"WebAppData", os.environ["BOT_TOKEN"].encode(), hashlib.sha256).digest()
        sig = hmac.new(secret, check.encode(), hashlib.sha256).hexdigest()
        if tamper:
            sig = "0" * len(sig)
        data["hash"] = sig
        return urllib.parse.urlencode(data)

    good = make_init_data(1001)
    r = c.get("/api/me", headers={"X-Telegram-Init-Data": good})
    check(r.status_code == 200 and "تيليجرام" in r.json()["name"], "initData موقّع صح بيدخل")

    r = c.get("/api/me", headers={"X-Telegram-Init-Data": make_init_data(1001, tamper=True)})
    check(r.status_code == 401, "initData متلاعب فيه بيترفض")

    old = urllib.parse.urlencode({"auth_date": "1000000000", "user": json.dumps({"id": 1001}), "hash": "x"})
    r = c.get("/api/me", headers={"X-Telegram-Init-Data": old})
    check(r.status_code == 401, "initData قديم (أكتر من يوم) بيترفض")

    print("\n" + "=" * 50)
    if bad:
        print(f"❌ فشل {len(bad)}: " + " | ".join(bad))
        return 1
    print(f"✅ كل اختبارات المحرر نجحت ({ok})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
