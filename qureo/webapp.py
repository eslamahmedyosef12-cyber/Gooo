# -*- coding: utf-8 -*-
"""QUREO Code Lab — واجهة الويب (Mini App + دخول من أي جهاز بكود الطالب).

- المصادقة: Telegram initData (HMAC) أو توكن من /api/login (كود الطالب + PIN).
- كل مشروع مربوط بصاحبه: أي استعلام بيتفلتر بـ user_id.
- حد للطلبات لكل مستخدم، وحد لعدد المشاريع وحجمها.
"""
import base64
import collections
import hashlib
import hmac
import json
import os
import threading
import time
import urllib.parse
from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI, Header, HTTPException
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

import db

load_dotenv()
TOKEN = os.getenv("BOT_TOKEN", "").strip()
DEV_MODE = os.getenv("DEV_MODE", "false").lower() == "true"
ROOT = Path(__file__).resolve().parent
STATIC = ROOT / "web" / "static"
app = FastAPI(title="QUREO Code Lab")
app.mount("/static", StaticFiles(directory=STATIC), name="static")

_RATE = collections.defaultdict(collections.deque)
_RATE_LOCK = threading.Lock()
RATE_PER_MIN = 90
TOKEN_TTL = 60 * 60 * 24 * 30


def _secret() -> bytes:
    return hashlib.sha256(("qureo-web:" + TOKEN).encode()).digest()


def rate_limit(uid):
    now = time.time()
    with _RATE_LOCK:
        q = _RATE[uid]
        while q and now - q[0] > 60:
            q.popleft()
        if len(q) >= RATE_PER_MIN:
            raise HTTPException(429, "طلبات كثيرة؛ استنى دقيقة وجرّب تاني")
        q.append(now)
        if len(_RATE) > 5000:  # تنظيف الذاكرة من المستخدمين القدام
            for k in [k for k, v in _RATE.items() if not v][:2000]:
                _RATE.pop(k, None)


class ProjectIn(BaseModel):
    name: str = Field(min_length=1, max_length=60)
    language: str = Field(pattern="^(javascript|python|html|css)$")
    code: str = Field(min_length=1, max_length=25000)


class LoginIn(BaseModel):
    code: str = Field(min_length=4, max_length=12)
    pin: str = Field(min_length=4, max_length=8)


def make_token(uid: int) -> str:
    payload = f"{uid}:{int(time.time()) + TOKEN_TTL}"
    sig = hmac.new(_secret(), payload.encode(), hashlib.sha256).hexdigest()[:32]
    return base64.urlsafe_b64encode(f"{payload}:{sig}".encode()).decode()


def read_token(token: str):
    try:
        raw = base64.urlsafe_b64decode(token.encode()).decode()
        uid, exp, sig = raw.split(":")
        payload = f"{uid}:{exp}"
        good = hmac.new(_secret(), payload.encode(), hashlib.sha256).hexdigest()[:32]
        if not hmac.compare_digest(sig, good) or int(exp) < time.time():
            return None
        return int(uid)
    except Exception:
        return None


def verify_init_data(raw: str):
    if not TOKEN or not raw:
        raise HTTPException(401, "افتح المحرر من زر البوت داخل تيليجرام، أو سجّل دخول بكود الطالب")
    try:
        data = dict(urllib.parse.parse_qsl(raw, keep_blank_values=True))
        received = data.pop("hash", None)
        auth_date = int(data.get("auth_date", "0"))
        if not received or abs(time.time() - auth_date) > 86400:
            raise ValueError()
        check = "\n".join(f"{k}={v}" for k, v in sorted(data.items()))
        secret = hmac.new(b"WebAppData", TOKEN.encode(), hashlib.sha256).digest()
        expected = hmac.new(secret, check.encode(), hashlib.sha256).hexdigest()
        if not hmac.compare_digest(expected, received):
            raise ValueError()
        user = json.loads(data["user"])
        return int(user["id"]), user
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(401, "بيانات تيليجرام غير صالحة أو منتهية")


def get_user(init_data: str, dev_user, bearer=None):
    uid, user = None, {}
    if bearer:
        uid = read_token(bearer.replace("Bearer ", "").strip())
        if not uid:
            raise HTTPException(401, "انتهت الجلسة، سجّل دخول تاني")
        row = db.get_registration(uid)
        user = {"id": uid, "first_name": row["name"] if row else "طالب"}
    elif DEV_MODE and dev_user:
        uid = int(dev_user)
        user = {"id": uid, "first_name": "طالب تجريبي", "username": "demo"}
    else:
        uid, user = verify_init_data(init_data)
    db.touch_student(uid, user.get("username", ""), user.get("first_name", "طالب"))
    rate_limit(uid)
    return uid


@app.on_event("startup")
def startup():
    db.init_db()


@app.get("/")
def index():
    return FileResponse(STATIC / "index.html")


@app.get("/healthz")
def healthz():
    return {"ok": True, "db": db.DB_PATH.exists()}


@app.post("/api/login")
def login(body: LoginIn):
    row = db.check_login(body.code, body.pin)
    if not row:
        raise HTTPException(401, "الكود أو الـPIN غلط")
    return {"token": make_token(row["user_id"]), "name": row["name"], "code": row["code"]}


@app.get("/api/me")
def me(init_data: str = "", x_telegram_init_data: str = Header(default=""), x_dev_user: str = Header(default=None), authorization: str = Header(default="")):
    uid = get_user(x_telegram_init_data or init_data, x_dev_user, authorization)
    with db.connection() as c:
        s = c.execute("SELECT full_name,score,answered FROM students WHERE user_id=?", (uid,)).fetchone()
        count = c.execute("SELECT COUNT(*) n FROM projects WHERE user_id=?", (uid,)).fetchone()["n"]
    reg = db.get_registration(uid)
    return {
        "id": uid,
        "name": (s["full_name"] if s else "") or (reg["name"] if reg else ""),
        "code": reg["code"] if reg else "",
        "score": s["score"] if s else 0,
        "answered": s["answered"] if s else 0,
        "project_count": count,
    }


@app.get("/api/projects")
def list_projects(x_telegram_init_data: str = Header(default=""), x_dev_user: str = Header(default=None), authorization: str = Header(default="")):
    uid = get_user(x_telegram_init_data, x_dev_user, authorization)
    with db.connection() as c:
        rows = c.execute("SELECT id,name,language,updated FROM projects WHERE user_id=? ORDER BY updated DESC", (uid,)).fetchall()
    return [dict(r) for r in rows]


@app.post("/api/projects")
def create_project(body: ProjectIn, x_telegram_init_data: str = Header(default=""), x_dev_user: str = Header(default=None), authorization: str = Header(default="")):
    uid = get_user(x_telegram_init_data, x_dev_user, authorization)
    with db.connection() as c:
        n = c.execute("SELECT COUNT(*) n FROM projects WHERE user_id=?", (uid,)).fetchone()["n"]
        if n >= 20:
            raise HTTPException(400, "وصلت للحد الأقصى: 20 مشروع")
        total = c.execute("SELECT COALESCE(SUM(LENGTH(code)),0) n FROM projects WHERE user_id=?", (uid,)).fetchone()["n"]
        if total + len(body.code) > 500000:
            raise HTTPException(413, "مساحة مشروعاتك تعدّت 500 ألف حرف")
        cur = c.execute("INSERT INTO projects(user_id,name,language,code) VALUES(?,?,?,?)", (uid, body.name.strip(), body.language, body.code))
        row = c.execute("SELECT id,name,language,code,updated FROM projects WHERE id=?", (cur.lastrowid,)).fetchone()
    return dict(row)


@app.get("/api/projects/{project_id}")
def get_project(project_id: int, x_telegram_init_data: str = Header(default=""), x_dev_user: str = Header(default=None), authorization: str = Header(default="")):
    uid = get_user(x_telegram_init_data, x_dev_user, authorization)
    with db.connection() as c:
        row = c.execute("SELECT id,name,language,code,updated FROM projects WHERE id=? AND user_id=?", (project_id, uid)).fetchone()
    if not row:
        raise HTTPException(404, "المشروع غير موجود")
    return dict(row)


@app.put("/api/projects/{project_id}")
def update_project(project_id: int, body: ProjectIn, x_telegram_init_data: str = Header(default=""), x_dev_user: str = Header(default=None), authorization: str = Header(default="")):
    uid = get_user(x_telegram_init_data, x_dev_user, authorization)
    with db.connection() as c:
        cur = c.execute(
            "UPDATE projects SET name=?,language=?,code=?,updated=CURRENT_TIMESTAMP WHERE id=? AND user_id=?",
            (body.name.strip(), body.language, body.code, project_id, uid),
        )
        if not cur.rowcount:
            raise HTTPException(404, "المشروع غير موجود")
        row = c.execute("SELECT id,name,language,code,updated FROM projects WHERE id=?", (project_id,)).fetchone()
    return dict(row)


@app.delete("/api/projects/{project_id}")
def delete_project(project_id: int, x_telegram_init_data: str = Header(default=""), x_dev_user: str = Header(default=None), authorization: str = Header(default="")):
    uid = get_user(x_telegram_init_data, x_dev_user, authorization)
    with db.connection() as c:
        cur = c.execute("DELETE FROM projects WHERE id=? AND user_id=?", (project_id, uid))
    if not cur.rowcount:
        raise HTTPException(404, "المشروع غير موجود")
    return {"ok": True}
