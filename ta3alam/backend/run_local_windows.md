Windows:
1. python -m venv .venv
2. .venv\\Scripts\\activate
3. pip install -r requirements.txt
4. Copy .env.example to .env and replace SECRET_KEY with a long random secret.
5. uvicorn app.main:app --host 0.0.0.0 --port 8000
