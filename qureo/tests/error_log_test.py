"""on_error بيسجل نوع الخطأ ومكانه في activity من غير نص الخطأ."""
import asyncio, json, os, sys, tempfile
from types import SimpleNamespace as NS
root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, root)
os.environ["DB_PATH"] = os.path.join(tempfile.mkdtemp(), "t.db"); os.environ["BOT_TOKEN"] = "1:a"
import bot
bot.ACTIVITY_PATH = os.path.join(tempfile.mkdtemp(), "a.jsonl")
from telegram import Update
try:
    raise ValueError("SECRET-TOKEN-TEXT")
except ValueError as e:
    err = e
class Msg:
    async def reply_text(self, *a, **k): pass
upd = Update.de_json({"update_id": 1, "message": {"message_id": 1, "date": 0, "chat": {"id": 5, "type": "private"}, "from": {"id": 5, "is_bot": False, "first_name": "x"}, "text": "/start"}}, None)
try:
    asyncio.run(bot.on_error(upd, NS(error=err)))
except RuntimeError:
    pass  # no live bot to reply with in the test
rows = [json.loads(l) for l in open(bot.ACTIVITY_PATH)]
assert rows and rows[-1]["kind"] == "error" and "ValueError" in rows[-1]["data"], rows
assert "SECRET" not in rows[-1]["data"]
print("✅ الأخطاء بتتسجل من غير نص الخطأ")
