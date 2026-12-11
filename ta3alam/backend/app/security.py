import os
from datetime import datetime, timedelta, timezone
import jwt
from pwdlib import PasswordHash

password_hash = PasswordHash.recommended()
ALGORITHM = "HS256"

def get_secret() -> str:
    secret = os.getenv("SECRET_KEY", "")
    if len(secret) < 32 or secret == "REPLACE_WITH_A_LONG_RANDOM_SECRET":
        raise RuntimeError("Set SECRET_KEY to a random value of at least 32 characters.")
    return secret

def hash_password(password: str) -> str:
    return password_hash.hash(password)

def verify_password(password: str, hashed: str) -> bool:
    return password_hash.verify(password, hashed)

def create_access_token(user_id: int) -> str:
    minutes = int(os.getenv("ACCESS_TOKEN_MINUTES", "60"))
    now = datetime.now(timezone.utc)
    payload = {"sub": str(user_id), "iat": now, "exp": now + timedelta(minutes=minutes)}
    return jwt.encode(payload, get_secret(), algorithm=ALGORITHM)

def decode_access_token(token: str) -> int:
    payload = jwt.decode(token, get_secret(), algorithms=[ALGORITHM])
    return int(payload["sub"])
