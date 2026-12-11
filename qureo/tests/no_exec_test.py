"""أمان: مفيش أي تنفيذ لكود الطالب في المشروع."""
import os, re, sys
root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
bad = re.compile(r"\b(subprocess|os\.system|os\.popen|exec\(|eval\(|child_process|vm\.run)")
fails = []
for dp, dn, fn in os.walk(root):
    dn[:] = [d for d in dn if d not in ("__pycache__", ".git")]
    for f in fn:
        if f.endswith((".py", ".js")) and f != "no_exec_test.py" and not ({"tools","tests"} & set(os.path.relpath(dp, root).split(os.sep))):
            txt = open(os.path.join(dp, f), encoding="utf-8").read()
            if bad.search(txt):
                fails.append(f)
if os.path.exists(os.path.join(root, "tools", "sandbox_run.js")):
    fails.append("sandbox_run.js")
sys.path.insert(0, root)
import codecheck
if hasattr(codecheck, "run_only") or hasattr(codecheck, "_run_js"):
    fails.append("codecheck exec api")
r = codecheck.compare("console.log(process.env.X)", ["console.log(1)"])
if r["ok"]:
    fails.append("wrong code accepted")
print("❌ " + ", ".join(fails)) if fails else print("✅ مفيش تنفيذ كود في المشروع")
sys.exit(1 if fails else 0)
