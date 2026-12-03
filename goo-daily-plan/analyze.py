# GOO Daily Report - Python analysis (works in Pydroid 3, standard library only)
# 1) In the app press "صدّر للبايثون". 2) Run this file. It reads the newest goo-report-*.json in Download.
import json, glob, os

DIRS = ["/storage/emulated/0/Download", "/sdcard/Download", "."]
files = []
for d in DIRS:
    files += glob.glob(os.path.join(d, "goo-report-*.json"))
if not files:
    raise SystemExit("مفيش ملف goo-report. اضغط 'صدّر للبايثون' في التطبيق الأول.")
path = max(files, key=os.path.getmtime)
r = json.load(open(path, encoding="utf-8"))

def fmt(m):
    m = int(m)
    return f"{m//60} س {m%60} د" if m >= 60 else f"{m} د"

apps = r.get("apps", [])
by = {"game": 0, "social": 0, "other": 0}
for a in apps:
    by[a.get("type", "other")] = by.get(a.get("type", "other"), 0) + int(a["minutes"])
total = int(r.get("total_minutes", 0))
done, tot = r.get("tasks_done", 0), r.get("tasks_total", 0)

print("=" * 34)
print("تقرير", r.get("exported_at", ""))
print("=" * 34)
print("الشاشة:", fmt(total))
print("ألعاب:", fmt(by["game"]), "| سوشيال:", fmt(by["social"]), "| باقي:", fmt(by["other"]))
print("مهام النهاردة:", f"{done}/{tot}", "| جلسات تركيز:", r.get("focus_sessions", 0))
print("-" * 34)
mx = max([int(a["minutes"]) for a in apps] + [1])
for a in apps[:10]:
    bar = "█" * max(1, int(20 * int(a["minutes"]) / mx))
    print(f"{a['app'][:16]:16} {fmt(a['minutes']):>9} {bar}")
print("-" * 34)
# simple focus score 0-100: tasks done up, games/social down
task_pct = (done / tot) if tot else 0.0
waste = (by["game"] + by["social"]) / total if total else 0.0
score = round(100 * (0.7 * task_pct + 0.3 * (1 - min(waste, 1))))
print("درجة اليوم:", score, "/ 100")
print("عاش يا بطل 🔥" if score >= 70 else "تقدر تعمل أحسن. ابدأ بحصة واحدة." )
