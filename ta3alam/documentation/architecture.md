# Architecture — تعلّم

Flutter client:
- Feature-first modules: auth, home, courses, lessons, editor, challenges, projects, AI, profile.
- API client owns HTTP and secure token storage.
- Presentation layer must not directly access database/network internals.

FastAPI backend:
- auth router, SQLAlchemy models, Pydantic schemas.
- Argon2 password hashes.
- Short-lived signed JWT access tokens.
- SQLite for development; PostgreSQL recommended for production.
- Code execution must later be an isolated service, never `exec()` in the API process.

Offline strategy:
- Authentication required at first use.
- After successful online authentication, persist session material securely.
- Cache lessons and progress locally in the next phase.
- Offline use must be limited to previously authenticated sessions and cached content.
