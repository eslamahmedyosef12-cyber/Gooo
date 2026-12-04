"""يفحص كل أمثلة الكود في المنهج بـ node --check (لو node متاح)."""
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def main() -> int:
    if not shutil.which("node"):
        print("node مش موجود — الفحص اتخطى")
        return 0
    total = 0
    fails = []
    for path in sorted((ROOT / "content" / "levels").glob("*.json")):
        data = json.loads(path.read_text(encoding="utf-8"))
        for li, lesson in enumerate(data.get("lessons", [])):
            for bi, block in enumerate(lesson.get("blocks", [])):
                if block.get("t") != "code":
                    continue
                code = "\n".join(block.get("lines") or []).strip()
                if not code or "تكملة" in code.splitlines()[0]:
                    continue  # مقتطف تكملة مقصود، مش برنامج كامل
                total += 1
                with tempfile.NamedTemporaryFile("w", suffix=".js", delete=False) as fh:
                    fh.write(code + "\n")
                    tmp = fh.name
                res = subprocess.run(["node", "--check", tmp], capture_output=True, text=True)
                Path(tmp).unlink(missing_ok=True)
                if res.returncode != 0:
                    fails.append((path.stem, li, bi, code.splitlines()[0][:50]))
    ex_total = 0
    for path in sorted((ROOT / "content" / "levels").glob("*.json")):
        data = json.loads(path.read_text(encoding="utf-8"))
        for li, lesson in enumerate(data.get("lessons", [])):
            for bi, block in enumerate(lesson.get("blocks", [])):
                if block.get("t") != "ex":
                    continue
                sol = block.get("solution") or []
                if isinstance(sol, str):
                    sol = [sol]
                code = "\n".join(sol).strip()
                if not code:
                    continue
                ex_total += 1
                with tempfile.NamedTemporaryFile("w", suffix=".js", delete=False) as fh:
                    fh.write(code + "\n")
                    tmp = fh.name
                res = subprocess.run(["node", "--check", tmp], capture_output=True, text=True)
                Path(tmp).unlink(missing_ok=True)
                if res.returncode != 0:
                    fails.append((path.stem, li, bi, "حل تمرين: " + code.splitlines()[0][:40]))
    quiz_total = 0
    for path in sorted((ROOT / "content" / "levels").glob("*.json")):
        data = json.loads(path.read_text(encoding="utf-8"))
        for qi, item in enumerate(data.get("quiz", [])):
            if item.get("t") != "code":
                continue
            ans = item.get("answer") or []
            if isinstance(ans, str):
                ans = [ans]
            code = "\n".join(ans).strip()
            if not code:
                continue
            quiz_total += 1
            with tempfile.NamedTemporaryFile("w", suffix=".js", delete=False) as fh:
                fh.write(code + "\n")
                tmp = fh.name
            res = subprocess.run(["node", "--check", tmp], capture_output=True, text=True)
            Path(tmp).unlink(missing_ok=True)
            if res.returncode != 0:
                fails.append((path.stem, qi, -1, "حل سؤال كود: " + code.splitlines()[0][:40]))
    print(
        f"أمثلة الكود: {total} — حلول التمارين: {ex_total} — أسئلة الكود: {quiz_total} "
        f"— أخطاء syntax: {len(fails)}"
    )
    for f in fails:
        print("  ", f)
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
