#!/data/data/com.termux/files/usr/bin/bash
set -e
cd "$(dirname "$0")"
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
if [ ! -f .env ]; then
  SECRET=$(python -c 'import secrets; print(secrets.token_urlsafe(48))')
  printf 'SECRET_KEY=%s\nACCESS_TOKEN_MINUTES=60\nDATABASE_URL=sqlite:///./taalam.db\n' "$SECRET" > .env
fi
set -a
source .env
set +a
uvicorn app.main:app --host 0.0.0.0 --port 8000
