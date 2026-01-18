import datetime
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from Database.db_models import RefreshToken, UserDBModel as User
from Database.db import get_db
from Auth.security import generate_access_token, generate_refresh_token, hash_item
from pydantic import BaseModel

auth_router = APIRouter(prefix="/auth", tags=["Authentication"])

class RegisterRequest(BaseModel):
    username: str
    password: str
    
class LoginRequest(BaseModel):
    username: str
    password: str

@auth_router.post("/register", status_code=status.HTTP_201_CREATED)
def register(request: RegisterRequest, db:Session = Depends(get_db)):
    
    is_existing_user = (db.query(User).filter(User.username == request.username).first())

    if is_existing_user:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Username already exists"
        )
    
    hashed_password = hash_item(request.password)

    new_user = User(username=request.username, hashed_password=hashed_password)
    db.add(new_user)
    db.commit()
    db.refresh(new_user)
    return {"message": "User registered successfully"}

@auth_router.post("/login")
def login(request: LoginRequest, db:Session = Depends(get_db)):
    user = db.query(User).filter(User.username == request.username).first()
    if not user or user.hashed_password != hash_item(request.password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid username or password"
        )

    db.query(RefreshToken).filter(
        RefreshToken.user_id == user.id
    ).delete()
    
    access_token = generate_access_token(user)
    refresh_token = generate_refresh_token()
    
    refresh_token_db = RefreshToken(
        user_id=user.id,
        token_hash=hash_item(refresh_token),
        expires_at=datetime.datetime.now() + datetime.timedelta(days=7)
    )
    
    db.add(refresh_token_db)
    db.commit()
    db.refresh(refresh_token_db)
    
    return {
        "message": "Login successful",
        'data': {
            "access_token": access_token,
            "refresh_token": refresh_token,
        "token_type": "bearer"
        },
    }
    
@auth_router.post("/refresh")
def refresh_token(refresh_token: str, db:Session = Depends(get_db)):
    hashed_token = hash_item(refresh_token)
    
    token_record = (db.query(RefreshToken)
    .filter(
        RefreshToken.token_hash == hashed_token,
        RefreshToken.expires_at > datetime.datetime.now(),
        RefreshToken.revoked == False
    )
    .one_or_none()
)

    if not token_record:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired refresh token"
        )
    
    user = db.query(User).filter(User.id == token_record.user_id).first()
    new_access_token = generate_access_token(user)
    
    return {
        "access_token": new_access_token,
        "token_type": "bearer"
    }

@auth_router.post("/logout")
def logout(refresh_token: str, db: Session = Depends(get_db)):
    """Logout by revoking the refresh token"""
    hashed_token = hash_item(refresh_token)
    
    token_record = db.query(RefreshToken).filter(
        RefreshToken.token_hash == hashed_token,
        RefreshToken.revoked == False
    ).first()
    
    if not token_record:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid refresh token"
        )
    
    # Revoke the token
    token_record.revoked = True
    db.commit()
    
    return {"message": "Logout successful"}

