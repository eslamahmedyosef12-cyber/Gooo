"""/start لطالب مسجل عنده بيانات قديمة لازم يتردّ عليه بالدرس، مش بخطأ مؤقت."""
import asyncio, os, shutil, sqlite3, sys, tempfile
from types import SimpleNamespace as NS

root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, root)
tmp = tempfile.mkdtemp()
os.environ["DB_PATH"] = os.path.join(tmp, "t.db")
os.environ["BOT_TOKEN"] = "123:abc"
import db  # noqa: E402
db.init_db()
import bot  # noqa: E402

uid = 4242
db.touch_student(uid, "u", "U")
c = sqlite3.connect(os.environ["DB_PATH"])
cols = [r[1] for r in c.execute("pragma table_info(registrations)")]
vals = {"user_id": uid, "name": "n", "grade": "g", "school": "s", "phone": "", "code": "C1", "pin_hash": "h", "pin_salt": "s"}
use = [k for k in cols if k in vals]
c.execute(f"insert into registrations ({','.join(use)}) values ({','.join('?'*len(use))})", [vals[k] for k in use])
c.commit(); c.close()
db.set_position(uid, 1, 1, 2)

sent = []
class Msg:
    async def reply_text(self, t, **k): sent.append(t)
u = NS(id=uid, username="u", full_name="U", first_name="U")
upd = NS(effective_user=u, message=Msg(), effective_message=Msg(), callback_query=None)
asyncio.run(bot.start(upd, NS(user_data={}, args=[])))
assert sent and "خطأ" not in sent[0], sent
st = db.get_student(uid)
assert isinstance(st, dict) and st.get("last_level") == 1
print("✅ /start لطالب مسجل بيفتح الدرس")
shutil.rmtree(tmp, ignore_errors=True)
