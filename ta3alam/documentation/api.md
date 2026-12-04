# API Contract

POST /auth/register
{ "display_name": "Student", "email": "student@example.com", "password": "minimum8chars" }

POST /auth/login
{ "email": "student@example.com", "password": "minimum8chars" }

Both return:
{ "access_token": "...", "token_type": "bearer", "user": { "id": 1, "display_name": "...", "email": "..." } }

GET /auth/me
Authorization: Bearer <access_token>

GET /health
{ "status": "ok", "service": "taalam-api" }
