"""Authentication utilities"""
import uuid
import hashlib
from datetime import datetime, timedelta
from typing import Optional
from jose import JWTError, jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel, EmailStr
from config import settings
from database.connection import get_db, get_cursor

# Use bcrypt directly instead of passlib (avoids compatibility issues)
import bcrypt

security = HTTPBearer()

# Pydantic models
class UserCreate(BaseModel):
    email: EmailStr
    password: str
    name: Optional[str] = None

class UserLogin(BaseModel):
    email: EmailStr
    password: str

class UserResponse(BaseModel):
    id: str
    email: str
    name: Optional[str]
    created_at: datetime

class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"

# Password hashing (using bcrypt directly)
def hash_password(password: str) -> str:
    # Encode password and hash it
    password_bytes = password.encode('utf-8')
    salt = bcrypt.gensalt()
    hashed = bcrypt.hashpw(password_bytes, salt)
    return hashed.decode('utf-8')

def verify_password(plain_password: str, hashed_password: str) -> bool:
    try:
        password_bytes = plain_password.encode('utf-8')
        hashed_bytes = hashed_password.encode('utf-8')
        return bcrypt.checkpw(password_bytes, hashed_bytes)
    except Exception:
        return False

# JWT token functions
def create_access_token(user_id: str, email: str = None, name: str = None) -> str:
    """Create access token with user info embedded to avoid DB lookups"""
    expire = datetime.utcnow() + timedelta(minutes=settings.access_token_expire_minutes)
    to_encode = {
        "sub": user_id, 
        "exp": expire, 
        "type": "access",
        "email": email,
        "name": name,
    }
    return jwt.encode(to_encode, settings.jwt_secret, algorithm=settings.jwt_algorithm)

def create_refresh_token(user_id: str) -> str:
    expire = datetime.utcnow() + timedelta(days=settings.refresh_token_expire_days)
    to_encode = {"sub": user_id, "exp": expire, "type": "refresh"}
    token = jwt.encode(to_encode, settings.jwt_secret, algorithm=settings.jwt_algorithm)
    
    # Store refresh token in database
    with get_db() as conn:
        cursor = get_cursor(conn)
        cursor.execute(
            "INSERT INTO sessions (id, user_id, refresh_token, expires_at) VALUES (%s, %s, %s, %s)",
            (str(uuid.uuid4()), user_id, token, expire)
        )
        conn.commit()
    
    return token

def verify_token(token: str, token_type: str = "access") -> Optional[dict]:
    """Verify a JWT token and return the full payload"""
    try:
        payload = jwt.decode(token, settings.jwt_secret, algorithms=[settings.jwt_algorithm])
        if payload.get("type") != token_type:
            return None
        return payload
    except JWTError:
        return None

async def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)) -> dict:
    """Get current user from JWT token - NO DATABASE QUERY needed!"""
    token = credentials.credentials
    payload = verify_token(token, "access")
    
    if not payload or not payload.get("sub"):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token"
        )
    
    # Return user info from the token directly - no DB query!
    return {
        "id": payload.get("sub"),
        "email": payload.get("email"),
        "name": payload.get("name"),
    }

# User CRUD operations
def create_user(user_data: UserCreate) -> dict:
    """Create a new user"""
    user_id = str(uuid.uuid4())
    password_hash = hash_password(user_data.password)
    
    with get_db() as conn:
        cursor = get_cursor(conn)
        
        # Check if email exists
        cursor.execute("SELECT id FROM users WHERE email = %s", (user_data.email,))
        if cursor.fetchone():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Email already registered"
            )
        
        cursor.execute(
            "INSERT INTO users (id, email, password_hash, name) VALUES (%s, %s, %s, %s)",
            (user_id, user_data.email, password_hash, user_data.name)
        )
        conn.commit()
        
        cursor.execute("SELECT id, email, name, created_at FROM users WHERE id = %s", (user_id,))
        return cursor.fetchone()

def authenticate_user(email: str, password: str) -> Optional[dict]:
    """Authenticate a user by email and password"""
    with get_db() as conn:
        cursor = get_cursor(conn)
        cursor.execute("SELECT * FROM users WHERE email = %s", (email,))
        user = cursor.fetchone()
    
    if not user or not verify_password(password, user["password_hash"]):
        return None
    
    return user
