"""اختبار أمان: كود الطالب بيتشغّل في sandbox مقفول — مفيش env ولا ملفات ولا شبكة."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ["TELEGRAM_BOT_TOKEN"] = "SECRET_TOKEN_123"
os.environ["GH_TOKEN"] = "SECRET_GH_456"

import codecheck  # noqa: E402

CASES = [
    ("console.log(1 + 1)", "ok", "2"),
    ("console.log(process.env.TELEGRAM_BOT_TOKEN)", "error", None),
    ("console.log(process.env.GH_TOKEN)", "error", None),
    ("console.log(require('fs').readFileSync('/etc/passwd', 'utf8'))", "error", None),
    ("console.log(fetch('https://example.com'))", "error", None),
    ("console.log(this.constructor.constructor('return process')().env)", "error", None),
    ("console.log(globalThis.constructor.constructor('return process')())", "error", None),
    ("console.log(this.constructor.constructor('return process')())", "error", None),
    ("console.log(Object.getPrototypeOf(console).constructor('return process')())", "error", None),
    ("console.log(console.log.constructor('return process')().env)", "error", None),
    ("import('fs').then(m => console.log(m.readFileSync('/etc/passwd','utf8')))", None, None),
    ("while (true) {}", "timeout", None),
]

fails = []
for src, want_state, want_out in CASES:
    got = codecheck._run_js(src)
    state, out = got if got else ("none", "")
    leak = "SECRET" in out or "root:" in out
    if want_state is not None and state != want_state:
        fails.append(f"{src!r}: got {state} {out[:80]!r}, wanted {want_state}")
        continue
    if leak or (want_out is not None and out != want_out):
        fails.append(f"{src!r}: got {state} {out!r}, wanted {want_state} {want_out!r}")

sol = ["let total = 0;", "for (let i = 1; i <= 5; i++) {", "  total += i;", "}", "console.log(total);"]
alt = ["var sum = 0", "for (var n = 1; n <= 5; n++) sum = sum + n", "console.log(sum)"]
bad = ["let total = 0", "for (let i = 1; i <= 5; i++ {", "  total += i", "}", "console.log(total)"]

r_only = codecheck.run_only("console.log(2 * 3)")
if r_only != ("ok", "6"):
    fails.append(f"run_only should return ('ok','6'), got {r_only!r}")
r_only_err = codecheck.run_only("throw new Error('boom')")
if not r_only_err or r_only_err[0] != "error":
    fails.append(f"run_only should report a runtime error, got {r_only_err!r}")

r_alt = codecheck.compare("\n".join(alt), sol)
r_bad = codecheck.compare("\n".join(bad), sol)
if not r_alt["ok"]:
    fails.append("equivalent code should be accepted by output match")
if r_bad["ok"]:
    fails.append("broken code must never be marked correct")

if fails:
    print("❌ فشل:")
    for f in fails:
        print(" -", f)
    sys.exit(1)
print("✅ sandbox آمن: مفيش env ولا require ولا fetch ولا ملفات، والكود المتساوي في الناتج بيتقبل")
