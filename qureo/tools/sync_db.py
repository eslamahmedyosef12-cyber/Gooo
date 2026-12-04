"""Copy the live sqlite DB into the private data repo and push it.

يشتغل على السيرفر (GitHub Actions) كل 3 دقايق، وكمان محليًا لو حبيت.
"""
import os
import sqlite3
import subprocess
import sys

SRC = os.environ.get("DB_PATH", "/tmp/live.db")
REPO = os.environ.get("DATA_REPO", "/tmp/data-repo")
DST = os.path.join(REPO, "live.db")


def run(*args):
    subprocess.run(args, cwd=REPO, check=False,
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def main() -> int:
    if not os.path.exists(SRC):
        print("no db yet")
        return 0
    try:
        src = sqlite3.connect(SRC)
        dst = sqlite3.connect(DST)
        src.backup(dst)
        dst.close()
        src.close()
    except Exception as exc:  # noqa: BLE001
        print("backup failed:", exc)
        return 1
    hb = os.environ.get("HEARTBEAT_PATH", "/tmp/bot_alive")
    if os.path.exists(hb):
        try:
            with open(hb, encoding="utf-8") as fh:
                alive = fh.read().strip()
            with open(os.path.join(REPO, "bot_alive.txt"), "w", encoding="utf-8") as fh:
                fh.write(alive + "\n")
        except Exception:  # noqa: BLE001
            pass
    act = os.environ.get("ACTIVITY_PATH", "/tmp/qureo_activity.jsonl")
    act_files = []
    if os.path.exists(act):
        try:
            import shutil

            shutil.copyfile(act, os.path.join(REPO, "activity.jsonl"))
            act_files.append("activity.jsonl")
        except Exception:  # noqa: BLE001
            pass
    run("git", "pull", "--rebase", "--quiet", "origin", "main")
    run("git", "add", "live.db", "bot_alive.txt", *act_files)
    run("git", "-c", "user.email=bot@users.noreply.github.com",
        "-c", "user.name=qureo-bot", "commit", "-m", "db sync")
    before = subprocess.run(["git", "rev-parse", "HEAD"], cwd=REPO,
                            capture_output=True, text=True).stdout.strip()
    run("git", "push", "--quiet", "origin", "HEAD:main")
    after = subprocess.run(["git", "rev-parse", "origin/main"], cwd=REPO,
                           capture_output=True, text=True).stdout.strip()
    if before and after and before != after:
        run("git", "pull", "--rebase", "--quiet", "origin", "main")
        run("git", "push", "--quiet", "origin", "HEAD:main")
    print("synced")
    return 0


if __name__ == "__main__":
    sys.exit(main())
