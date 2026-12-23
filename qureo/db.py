# -*- coding: utf-8 -*-
"""قاعدة البيانات: SQLite مع WAL، ترحيل تلقائي للأعمدة، ونسخ احتياطي."""
import os
import sqlite3
import threading
import time
from contextlib import contextmanager
from pathlib import Path

DB_PATH = Path(os.getenv("DB_PATH", "./data/qureo_students.db")).expanduser()


def _ensure_dir():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)


_LOCAL = threading.local()


@contextmanager
def connection():
    """اتصال واحد لكل ثريد بيتعاد استخدامه — أسرع بكتير تحت الحمل.

    WAL + busy_timeout عشان طلبات كتير تكتب في نفس الوقت من غير ما تفشل.
    """
    _ensure_dir()
    c = getattr(_LOCAL, "conn", None)
    if c is None:
        c = sqlite3.connect(str(DB_PATH), timeout=30, check_same_thread=False)
        c.row_factory = sqlite3.Row
        c.execute("PRAGMA foreign_keys=ON")
        c.execute("PRAGMA journal_mode=WAL")
        c.execute("PRAGMA synchronous=NORMAL")
        c.execute("PRAGMA busy_timeout=30000")
        c.execute("PRAGMA temp_store=MEMORY")
        _LOCAL.conn = c
    try:
        yield c
        c.commit()
    except Exception:
        c.rollback()
        raise


def _columns(c, table):
    return {r["name"] for r in c.execute(f"PRAGMA table_info({table})")}


def _add_column(c, table, name, ddl):
    if name not in _columns(c, table):
        c.execute(f"ALTER TABLE {table} ADD COLUMN {name} {ddl}")


def init_db():
    with connection() as c:
        c.execute(
            """CREATE TABLE IF NOT EXISTS students(
                user_id INTEGER PRIMARY KEY,
                username TEXT DEFAULT '',
                full_name TEXT DEFAULT '',
                joined TEXT DEFAULT CURRENT_TIMESTAMP,
                last_level INTEGER DEFAULT 1,
                score INTEGER DEFAULT 0,
                answered INTEGER DEFAULT 0)"""
        )
        _add_column(c, "students", "last_lesson", "INTEGER DEFAULT 1")
        _add_column(c, "students", "last_page", "INTEGER DEFAULT 0")
        _add_column(c, "students", "editor_opened", "INTEGER DEFAULT 0")
        _add_column(c, "students", "xp", "INTEGER DEFAULT 0")
        _add_column(c, "students", "streak", "INTEGER DEFAULT 0")
        _add_column(c, "students", "best_streak", "INTEGER DEFAULT 0")
        _add_column(c, "students", "last_active", "TEXT")
        _add_column(c, "students", "reminders", "INTEGER DEFAULT 1")
        for _stmt in [x.strip() for x in _MISTAKES_DDL.split(";") if x.strip()]:
            c.execute(_stmt)
        c.execute(
            """CREATE TABLE IF NOT EXISTS lesson_progress(
                user_id INTEGER NOT NULL,
                level INTEGER NOT NULL,
                lesson INTEGER NOT NULL,
                seen_at TEXT DEFAULT CURRENT_TIMESTAMP,
                PRIMARY KEY(user_id, level, lesson))"""
        )
        c.execute(
            """CREATE TABLE IF NOT EXISTS exercise_marks(
                user_id INTEGER NOT NULL,
                level INTEGER NOT NULL,
                lesson INTEGER NOT NULL,
                ex_index INTEGER NOT NULL,
                mark TEXT NOT NULL DEFAULT 'done',
                ts TEXT DEFAULT CURRENT_TIMESTAMP,
                PRIMARY KEY(user_id, level, lesson, ex_index))"""
        )
        c.execute(
            """CREATE TABLE IF NOT EXISTS quiz_answers(
                user_id INTEGER NOT NULL,
                level INTEGER NOT NULL,
                qidx INTEGER NOT NULL,
                correct INTEGER NOT NULL DEFAULT 0,
                answered_at TEXT DEFAULT CURRENT_TIMESTAMP,
                PRIMARY KEY(user_id, level, qidx))"""
        )
        c.execute(
            """CREATE TABLE IF NOT EXISTS attempts(
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                level INTEGER,
                question TEXT,
                correct INTEGER,
                created TEXT DEFAULT CURRENT_TIMESTAMP)"""
        )
        c.execute(
            """CREATE TABLE IF NOT EXISTS projects(
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                name TEXT NOT NULL,
                language TEXT NOT NULL DEFAULT 'javascript',
                code TEXT NOT NULL DEFAULT '',
                created TEXT DEFAULT CURRENT_TIMESTAMP,
                updated TEXT DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY(user_id) REFERENCES students(user_id) ON DELETE CASCADE)"""
        )
        c.execute("CREATE INDEX IF NOT EXISTS idx_projects_user ON projects(user_id)")
        c.execute("CREATE INDEX IF NOT EXISTS idx_answers_user ON quiz_answers(user_id, level)")
        c.execute(
            """CREATE TABLE IF NOT EXISTS registrations(
                user_id INTEGER PRIMARY KEY,
                name TEXT NOT NULL,
                grade TEXT NOT NULL,
                school TEXT DEFAULT '',
                phone TEXT DEFAULT '',
                created TEXT DEFAULT CURRENT_TIMESTAMP,
                updated TEXT DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY(user_id) REFERENCES students(user_id) ON DELETE CASCADE)"""
        )
        _add_column(c, "registrations", "code", "TEXT")
        _add_column(c, "registrations", "pin_hash", "TEXT")
        _add_column(c, "registrations", "pin_salt", "TEXT")
        c.execute("CREATE UNIQUE INDEX IF NOT EXISTS idx_reg_code ON registrations(code)")
        c.execute("CREATE INDEX IF NOT EXISTS idx_reg_grade ON registrations(grade)")
        c.execute(
            """CREATE TABLE IF NOT EXISTS exam_results(
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                kind TEXT NOT NULL DEFAULT 'exam',
                level INTEGER DEFAULT 0,
                score INTEGER NOT NULL,
                total INTEGER NOT NULL,
                created TEXT DEFAULT CURRENT_TIMESTAMP)"""
        )
        c.execute("CREATE INDEX IF NOT EXISTS idx_exam_user ON exam_results(user_id, kind)")
        c.execute(
            """CREATE TABLE IF NOT EXISTS quiz_sessions(
                user_id INTEGER PRIMARY KEY,
                level INTEGER NOT NULL,
                question_json TEXT NOT NULL,
                updated TEXT DEFAULT CURRENT_TIMESTAMP)"""
        )


def touch_student(user_id, username="", full_name=""):
    with connection() as c:
        c.execute(
            "INSERT OR IGNORE INTO students(user_id,username,full_name) VALUES(?,?,?)",
            (user_id, username or "", full_name or "طالب"),
        )
        c.execute(
            "UPDATE students SET username=?,full_name=? WHERE user_id=?",
            (username or "", full_name or "طالب", user_id),
        )


CODE_ALPHABET = "ACDEFGHJKLMNPQRTUVWXY2346789"


def new_code():
    import secrets

    return "".join(secrets.choice(CODE_ALPHABET) for _ in range(6))


def hash_pin(pin: str, salt: str = "") -> tuple:
    import hashlib
    import secrets

    salt = salt or secrets.token_hex(8)
    h = hashlib.pbkdf2_hmac("sha256", str(pin).encode(), salt.encode(), 100_000)
    return h.hex(), salt


def set_pin(user_id, pin):
    h, salt = hash_pin(pin)
    with connection() as c:
        c.execute("UPDATE registrations SET pin_hash=?, pin_salt=?, updated=CURRENT_TIMESTAMP WHERE user_id=?", (h, salt, user_id))


def check_login(code: str, pin: str):
    """يرجّع صف التسجيل لو الكود والـPIN صح، وإلا None."""
    code = (code or "").strip().upper().replace("-", "").replace(" ", "")
    with connection() as c:
        row = c.execute("SELECT * FROM registrations WHERE UPPER(code)=?", (code,)).fetchone()
    if not row or not row["pin_hash"]:
        return None
    h, _ = hash_pin(pin, row["pin_salt"] or "")
    import hmac as _h

    return row if _h.compare_digest(h, row["pin_hash"]) else None


def find_by_code(code: str):
    code = (code or "").strip().upper().replace("-", "").replace(" ", "")
    with connection() as c:
        return c.execute("SELECT * FROM registrations WHERE UPPER(code)=?", (code,)).fetchone()


def move_account(old_uid: int, new_uid: int):
    """ينقل حساب طالب لحساب تيليجرام تاني (تسجيل الدخول من جهاز/حساب جديد)."""
    with connection() as c:
        c.execute("INSERT OR IGNORE INTO students(user_id,username,full_name) SELECT ?,username,full_name FROM students WHERE user_id=?", (new_uid, old_uid))
        c.execute("UPDATE registrations SET user_id=? WHERE user_id=?", (new_uid, old_uid))
        c.execute("UPDATE lesson_progress SET user_id=? WHERE user_id=?", (new_uid, old_uid))
        c.execute("UPDATE quiz_answers SET user_id=? WHERE user_id=?", (new_uid, old_uid))
        c.execute("UPDATE projects SET user_id=? WHERE user_id=?", (new_uid, old_uid))
        c.execute("DELETE FROM students WHERE user_id=?", (old_uid,))
        c.execute("DELETE FROM quiz_sessions WHERE user_id=?", (old_uid,))


def register_user(user_id, name, grade, school="", phone=""):
    with connection() as c:
        # لازم يكون فيه صف طالب الأول (المفتاح الأجنبي)
        c.execute(
            "INSERT OR IGNORE INTO students(user_id,full_name) VALUES(?,?)",
            (user_id, (name or "طالب").strip()[:60]),
        )
        c.execute(
            """INSERT INTO registrations(user_id,name,grade,school,phone) VALUES(?,?,?,?,?)
               ON CONFLICT(user_id) DO UPDATE SET
                 name=excluded.name, grade=excluded.grade, school=excluded.school,
                 phone=excluded.phone, updated=CURRENT_TIMESTAMP""",
            (user_id, name.strip()[:60], grade.strip()[:40], school.strip()[:60], phone.strip()[:20]),
        )
        row = c.execute("SELECT code FROM registrations WHERE user_id=?", (user_id,)).fetchone()
        if row and not row["code"]:
            code = new_code()
            while c.execute("SELECT 1 FROM registrations WHERE code=?", (code,)).fetchone():
                code = new_code()
            c.execute("UPDATE registrations SET code=? WHERE user_id=?", (code, user_id))
        c.execute("UPDATE students SET full_name=? WHERE user_id=?", (name.strip()[:60] or "طالب", user_id))


def mark_exercise(user_id, level, lesson, ex_index, mark):
    """mark: done (حليته) أو review (محتاج مراجعة)."""
    with connection() as c:
        c.execute(
            """INSERT INTO exercise_marks(user_id,level,lesson,ex_index,mark) VALUES(?,?,?,?,?)
               ON CONFLICT(user_id,level,lesson,ex_index) DO UPDATE SET
                 mark=excluded.mark, ts=CURRENT_TIMESTAMP""",
            (user_id, level, lesson, ex_index, mark),
        )


def exercise_marks(user_id, level, lesson):
    with connection() as c:
        rows = c.execute(
            "SELECT ex_index, mark FROM exercise_marks WHERE user_id=? AND level=? AND lesson=?",
            (user_id, level, lesson),
        ).fetchall()
    return {r["ex_index"]: r["mark"] for r in rows}


def lesson_progress(user_id, level):
    with connection() as c:
        rows = c.execute(
            "SELECT lesson FROM lesson_progress WHERE user_id=? AND level=?", (user_id, level)
        ).fetchall()
    return {r["lesson"] for r in rows}


def get_registration(user_id):
    with connection() as c:
        return c.execute("SELECT * FROM registrations WHERE user_id=?", (user_id,)).fetchone()


def list_registrations(limit=500):
    with connection() as c:
        return c.execute(
            """SELECT r.user_id, r.name, r.grade, r.school, r.phone, r.created,
                      s.score, s.answered, s.last_level,
                      (SELECT COUNT(*) FROM lesson_progress p WHERE p.user_id=r.user_id) AS lessons
               FROM registrations r LEFT JOIN students s ON s.user_id=r.user_id
               ORDER BY r.created DESC LIMIT ?""",
            (limit,),
        ).fetchall()


def registration_count():
    with connection() as c:
        return c.execute("SELECT COUNT(*) n FROM registrations").fetchone()["n"]


def add_xp(user_id, amount):
    if amount:
        with connection() as c:
            c.execute("UPDATE students SET xp=xp+?, score=score+? WHERE user_id=?", (amount, amount, user_id))


def xp_of(user_id):
    st = get_student(user_id)
    return st["xp"] if st and st["xp"] is not None else 0


def set_reminder(user_id, on: bool):
    with connection() as c:
        c.execute("UPDATE students SET reminders=? WHERE user_id=?", (1 if on else 0, user_id))


def reminder_on(user_id) -> bool:
    with connection() as c:
        row = c.execute("SELECT reminders FROM students WHERE user_id=?", (user_id,)).fetchone()
    return bool(row and (row["reminders"] is None or row["reminders"] == 1))


def touch_activity(user_id):
    """يحدّث سلسلة أيام المذاكرة ويرجّع طولها الحالي."""
    import datetime as _dt

    today = _dt.date.today()
    with connection() as c:
        row = c.execute("SELECT streak, best_streak, last_active FROM students WHERE user_id=?", (user_id,)).fetchone()
        if not row:
            return 0
        last = row["last_active"]
        streak = row["streak"] or 0
        if last == today.isoformat():
            return streak
        if last:
            try:
                prev = _dt.date.fromisoformat(last)
            except ValueError:
                prev = None
            streak = streak + 1 if prev and (today - prev).days == 1 else 1
        else:
            streak = 1
        best = max(streak, row["best_streak"] or 0)
        c.execute(
            "UPDATE students SET streak=?, best_streak=?, last_active=? WHERE user_id=?",
            (streak, best, today.isoformat(), user_id),
        )
        return streak


def leaderboard(limit=10):
    with connection() as c:
        return c.execute(
            """SELECT r.name, s.xp, s.streak, s.score
               FROM registrations r JOIN students s ON s.user_id=r.user_id
               ORDER BY COALESCE(s.xp,0) DESC, s.score DESC LIMIT ?""",
            (limit,),
        ).fetchall()


def save_exam(user_id, kind, score, total, level=0):
    with connection() as c:
        c.execute(
            "INSERT INTO exam_results(user_id,kind,level,score,total) VALUES(?,?,?,?,?)",
            (user_id, kind, level, score, total),
        )


def best_exam(user_id, kind="exam"):
    with connection() as c:
        return c.execute(
            "SELECT MAX(score*100.0/total) p, COUNT(*) n FROM exam_results WHERE user_id=? AND kind=?",
            (user_id, kind),
        ).fetchone()


def save_run(user_id, payload: str):
    with connection() as c:
        c.execute(
            "INSERT OR REPLACE INTO quiz_sessions(user_id,level,question_json,updated) VALUES(?,?,?,CURRENT_TIMESTAMP)",
            (user_id, int(payload and 0) or 0, payload),
        )


def load_run(user_id):
    with connection() as c:
        row = c.execute("SELECT question_json FROM quiz_sessions WHERE user_id=?", (user_id,)).fetchone()
    return row["question_json"] if row else None


def clear_run(user_id):
    with connection() as c:
        c.execute("DELETE FROM quiz_sessions WHERE user_id=?", (user_id,))


def get_student(user_id):
    with connection() as c:
        row = c.execute("SELECT * FROM students WHERE user_id=?", (user_id,)).fetchone()
        return dict(row) if row is not None else None


def set_position(user_id, level=None, lesson=None, page=None):
    sets, vals = [], []
    if level is not None:
        sets.append("last_level=?")
        vals.append(level)
    if lesson is not None:
        sets.append("last_lesson=?")
        vals.append(lesson)
    if page is not None:
        sets.append("last_page=?")
        vals.append(page)
    if not sets:
        return
    vals.append(user_id)
    with connection() as c:
        c.execute(f"UPDATE students SET {', '.join(sets)} WHERE user_id=?", vals)


def mark_lesson(user_id, level, lesson):
    with connection() as c:
        c.execute(
            "INSERT OR IGNORE INTO lesson_progress(user_id,level,lesson) VALUES(?,?,?)",
            (user_id, level, lesson),
        )


def lessons_seen(user_id, level):
    with connection() as c:
        return {
            r["lesson"]
            for r in c.execute(
                "SELECT lesson FROM lesson_progress WHERE user_id=? AND level=?", (user_id, level)
            )
        }


def lessons_seen_all(user_id):
    with connection() as c:
        rows = c.execute(
            "SELECT level, COUNT(*) n FROM lesson_progress WHERE user_id=? GROUP BY level", (user_id,)
        ).fetchall()
    return {r["level"]: r["n"] for r in rows}


_MISTAKES_DDL = """
CREATE TABLE IF NOT EXISTS mistakes(
    user_id INTEGER NOT NULL, level INTEGER NOT NULL, qidx INTEGER NOT NULL,
    hits INTEGER DEFAULT 1, mastered INTEGER DEFAULT 0, seen_at TEXT,
    PRIMARY KEY(user_id, level, qidx));
"""


def record_answer(user_id, level, qidx, correct, question=""):
    """يسجّل إجابة السؤال، ويحفظ الأفضل (لو جاوب صح قبل كده يفضل صح)."""
    with connection() as c:
        old = c.execute(
            "SELECT correct FROM quiz_answers WHERE user_id=? AND level=? AND qidx=?",
            (user_id, level, qidx),
        ).fetchone()
        first_time = old is None
        if first_time:
            c.execute(
                "INSERT INTO quiz_answers(user_id,level,qidx,correct) VALUES(?,?,?,?)",
                (user_id, level, qidx, int(bool(correct))),
            )
        elif correct and not old["correct"]:
            c.execute(
                "UPDATE quiz_answers SET correct=1, answered_at=CURRENT_TIMESTAMP "
                "WHERE user_id=? AND level=? AND qidx=?",
                (user_id, level, qidx),
            )
        c.execute(
            "INSERT INTO attempts(user_id,level,question,correct) VALUES(?,?,?,?)",
            (user_id, level, (question or "")[:300], int(bool(correct))),
        )
        # كراسة الأخطاء: كل غلطة بتتسجل، والإجابة الصح بعد الغلط بتقفل السؤال
        try:
            if correct:
                c.execute(
                    "UPDATE mistakes SET mastered=1 WHERE user_id=? AND level=? AND qidx=?",
                    (user_id, level, qidx),
                )
            else:
                c.execute(
                    "INSERT INTO mistakes(user_id,level,qidx,hits,mastered,seen_at) "
                    "VALUES(?,?,?,1,0,CURRENT_TIMESTAMP) "
                    "ON CONFLICT(user_id,level,qidx) DO UPDATE SET "
                    "hits=mistakes.hits+1, mastered=0, seen_at=CURRENT_TIMESTAMP",
                    (user_id, level, qidx),
                )
        except Exception:  # noqa: BLE001
            pass
        if correct and first_time:
            c.execute("UPDATE students SET score=score+10 WHERE user_id=?", (user_id,))
        c.execute("UPDATE students SET answered=answered+1 WHERE user_id=?", (user_id,))


def answer_map(user_id, level):
    with connection() as c:
        rows = c.execute(
            "SELECT qidx, correct FROM quiz_answers WHERE user_id=? AND level=?", (user_id, level)
        ).fetchall()
    return {r["qidx"]: r["correct"] for r in rows}


def quiz_summary(user_id, level):
    with connection() as c:
        row = c.execute(
            "SELECT COUNT(*) n, COALESCE(SUM(correct),0) ok FROM quiz_answers WHERE user_id=? AND level=?",
            (user_id, level),
        ).fetchone()
    return row["n"], row["ok"]


def recent_students(days=7):
    """الطلاب النشطين خلال آخر عدة أيام (للتذكير اليومي)."""
    with connection() as c:
        rows = c.execute(
            "SELECT user_id FROM students WHERE last_active IS NOT NULL "
            "AND datetime(last_active) >= datetime('now', ?)",
            (f"-{int(days)} days",),
        ).fetchall()
    return [r["user_id"] for r in rows]


def wrong_answers(user_id, limit=20):
    """الأسئلة اللي الطالب جاوبها غلط ولسه ما صححهاش، الأحدث الأول."""
    with connection() as c:
        rows = c.execute(
            "SELECT level, qidx FROM quiz_answers WHERE user_id=? AND correct=0 "
            "ORDER BY answered_at DESC LIMIT ?",
            (user_id, limit),
        ).fetchall()
    return [(r["level"], r["qidx"]) for r in rows]


def site_stats():
    """إحصائيات عامة للمشرف."""
    with connection() as c:
        one = lambda sql, *a: c.execute(sql, a).fetchone()[0]
        stats = {
            "students": one("SELECT COUNT(*) FROM students"),
            "registered": one("SELECT COUNT(*) FROM registrations"),
            "active_today": one(
                "SELECT COUNT(*) FROM students WHERE last_active IS NOT NULL "
                "AND date(last_active)=date('now')"
            ),
            "lessons_done": one("SELECT COUNT(*) FROM lesson_progress"),
            "answers": one("SELECT COUNT(*) FROM quiz_answers"),
            "correct": one("SELECT COALESCE(SUM(correct),0) FROM quiz_answers"),
            "attempts": one("SELECT COUNT(*) FROM attempts"),
            "projects": one("SELECT COUNT(*) FROM projects"),
            "xp_total": one("SELECT COALESCE(SUM(xp),0) FROM students"),
            "exams": one("SELECT COUNT(*) FROM exam_results"),
        }
        stats["grades"] = [
            (r["grade"], r["n"])
            for r in c.execute(
                "SELECT grade, COUNT(*) n FROM registrations GROUP BY grade ORDER BY n DESC"
            ).fetchall()
        ]
        stats["hardest"] = [
            (r["level"], r["qidx"], r["tries"], r["ok"])
            for r in c.execute(
                "SELECT level, qidx, COUNT(*) tries, COALESCE(SUM(correct),0) ok "
                "FROM quiz_answers GROUP BY level, qidx HAVING COUNT(*)>0 "
                "ORDER BY (CAST(SUM(correct) AS REAL)/COUNT(*)) ASC, COUNT(*) DESC LIMIT 5"
            ).fetchall()
        ]
    return stats


def projects_count(user_id):
    with connection() as c:
        return c.execute("SELECT COUNT(*) n FROM projects WHERE user_id=?", (user_id,)).fetchone()["n"]


def backup_db():
    if not DB_PATH.exists():
        return None
    dest = DB_PATH.with_name(DB_PATH.stem + "_backup_" + time.strftime("%Y%m%d_%H%M%S") + DB_PATH.suffix)
    with sqlite3.connect(str(DB_PATH)) as a, sqlite3.connect(str(dest)) as b:
        a.backup(b)
    backups = sorted(DB_PATH.parent.glob(DB_PATH.stem + "_backup_*" + DB_PATH.suffix))
    for old in backups[:-7]:
        old.unlink(missing_ok=True)
    return dest
