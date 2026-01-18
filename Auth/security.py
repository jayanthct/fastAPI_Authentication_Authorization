from fastapi import Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from datetime import datetime, timedelta
from fastapi import HTTPException, status
import jwt
import secrets
import hashlib

from dotenv import load_dotenv
import os

load_dotenv()

# Fetch variables
SECRET_KEY = os.getenv("secret_key")
ALGORITHM = "HS256"

def hash_item(item: str) -> str:
    return hashlib.sha256(item.encode('utf-8')).hexdigest()

def generate_access_token(user):
    payload = {
        "sub": str(user.id),
        "role": user.role.value, 
        "iat": datetime.utcnow(),
        "exp": datetime.utcnow() + timedelta(minutes=3)
    }
    return jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)

security = HTTPBearer()

def verify_access_token(credentials: HTTPAuthorizationCredentials = Depends(security)):
    token = credentials.credentials
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        return payload
    except jwt.ExpiredSignatureError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token has expired"
        )
    except jwt.InvalidTokenError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token"
        )

def generate_refresh_token() -> str:
    return secrets.token_urlsafe(32)


