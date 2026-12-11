#!/usr/bin/env bash
# نشر المحرر على HTTPS مجاني (Cloudflare Quick Tunnel) — مناسب لتيليجرام والموبايل.
# المتطلب الوحيد: cloudflared (ملف واحد، مجاني).
#   Termux:  pkg install cloudflared   (أو نزّل الملف من github.com/cloudflare/cloudflared/releases)
#   لينكس :  نزّل cloudflared-linux-amd64 وسمّيه cloudflared وحطه في PATH
set -u
cd "$(dirname "$0")" || exit 1
PORT="${PORT:-8000}"
mkdir -p logs data

if ! command -v cloudflared >/dev/null 2>&1; then
  echo "❌ cloudflared مش موجود."
  echo "   نزّله من: https://github.com/cloudflare/cloudflared/releases"
  echo "   مثال: chmod +x cloudflared && mv cloudflared \$PREFIX/bin/   (Termux)"
  exit 1
fi

if [ -f logs/tunnel.pid ] && kill -0 "$(cat logs/tunnel.pid)" 2>/dev/null; then
  echo "ℹ️  النفق شغال بالفعل (pid $(cat logs/tunnel.pid))."
  [ -f data/webapp_url.txt ] && echo "🔗 $(cat data/webapp_url.txt)"
  exit 0
fi

attempt=0
URL=""
while [ "$attempt" -lt 3 ] && [ -z "$URL" ]; do
  attempt=$((attempt + 1))
  : > logs/tunnel.log
  nohup cloudflared tunnel --url "http://localhost:$PORT" --no-autoupdate >>logs/tunnel.log 2>&1 &
  echo $! > logs/tunnel.pid

  echo "⏳ محاولة $attempt: بستنى الرابط..."
  for _ in $(seq 1 30); do
    URL=$(grep -Eo 'https://[a-z0-9-]+\.trycloudflare\.com' logs/tunnel.log | head -1 || true)
    [ -n "$URL" ] && break
    if grep -qi "provisioning failed\|429\|failed" logs/tunnel.log && ! grep -qi "Retrying\|Registering connection" logs/tunnel.log; then
      break
    fi
    sleep 1
  done

  if [ -z "$URL" ]; then
    kill "$(cat logs/tunnel.pid)" 2>/dev/null || true
    if grep -q "429" logs/tunnel.log; then
      echo "⚠️  كلاودفلير رافض يعمل نفق مجاني دلوقتي (429 — كتير بيطلبوا في نفس الوقت)."
    else
      echo "⚠️  المحاولة $attempt فشلت. آخر سطور:"
      tail -3 logs/tunnel.log
    fi
    [ "$attempt" -lt 3 ] && { echo "   هجرب تاني بعد 20 ثانية..."; sleep 20; }
  fi
done

if [ -z "$URL" ]; then
  echo ""
  echo "❌ مش قادر أجيب رابط HTTPS دلوقتي."
  echo "   الحل: جرّب تشغّل الأمر ده تاني بعد شوية (المشكلة عند كلاودفلير مش عندك)."
  echo "   أو استخدم نفق باسم ثابت لو عندك دومين على كلاودفلير:"
  echo "     cloudflared tunnel login && cloudflared tunnel create qureo"
  echo "     cloudflared tunnel route dns qureo bot.yourdomain.com"
  echo "     cloudflared tunnel run --url http://localhost:$PORT qureo"
  echo "   وبعدين حط الرابط الثابت في WEBAPP_URL في .env."
  echo "   البوت شغال عادي من غير الرابط ده — بس زرار المحرر هيظهر كتعليمات بدل ما يفتح."
  exit 1
fi

echo "$URL" > data/webapp_url.txt
echo "✅ المحرر بقى على: $URL"
echo "   الرابط ده بيتغيّر كل مرة تشغّل النفق — البوت بيقراه من data/webapp_url.txt أوتوماتيك."
echo "   افتحه من الموبايل مرة عشان تتأكد إنه شغال قبل ما تبعت البوت لحد."
