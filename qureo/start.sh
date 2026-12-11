#!/usr/bin/env bash
# تشغيل البوت + واجهة الويب مع إعادة تشغيل ذكية (باك أوف) بدل حلقة 5 ثواني.
set -u
cd "$(dirname "$0")" || exit 1

if [ ! -f .env ]; then
  cp .env.example .env
  echo "⚠️  اتنسخ ملف .env — افتحه وحدّد BOT_TOKEN وباقي القيم، وبعدين شغّل تاني."
  exit 78
fi

set -a
# shellcheck disable=SC1091
. ./.env
set +a

DB="${DB_PATH:-./data/qureo_students.db}"
mkdir -p "$(dirname "$DB")" logs

echo "🔎 بفحص التوكن..."
if ! python bot.py --check; then
  echo "❌ BOT_TOKEN غلط أو مقطوع. صحّحه في .env (خده من @BotFather) وشغّل تاني."
  echo "   البوت مش هيحاول يعيد التشغيل بتوكن غلط."
  exit 78
fi

supervise() {
  local name="$1"; shift
  local backoff=5
  while true; do
    "$@"
    local code=$?
    if [ "$code" -eq 78 ]; then
      echo "❌ $name: خطأ في الإعدادات — وقفت."
      return 78
    fi
    echo "$(date '+%F %T') $name وقف (كود $code) — إعادة محاولة بعد ${backoff}s" | tee -a "logs/$name.log"
    sleep "$backoff"
    backoff=$(( backoff * 2 ))
    [ "$backoff" -gt 300 ] && backoff=300
  done
}

supervise bot python bot.py & BOT_PID=$!
supervise web python -m uvicorn webapp:app --host "${WEB_HOST:-0.0.0.0}" --port "${PORT:-8000}" & WEB_PID=$!

cleanup() {
  echo "🛑 بوقف..."
  kill "$BOT_PID" "$WEB_PID" 2>/dev/null || true
  wait 2>/dev/null || true
}
trap cleanup INT TERM EXIT

wait -n "$BOT_PID" "$WEB_PID" 2>/dev/null || wait
cleanup
