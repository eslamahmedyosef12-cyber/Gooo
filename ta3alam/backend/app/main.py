from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from .database import Base, engine
from . import models
from .auth import router as auth_router

Base.metadata.create_all(bind=engine)

app = FastAPI(title="Taalam API", version="0.2.0")
# Restrict origins before production deployment. Mobile native clients are not
# governed by browser CORS, but this allows local web-based development.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost", "http://127.0.0.1"],
    allow_credentials=False,
    allow_methods=["GET", "POST"],
    allow_headers=["Authorization", "Content-Type"],
)
app.include_router(auth_router)

@app.get("/health")
def health():
    return {"status": "ok", "service": "taalam-api"}
