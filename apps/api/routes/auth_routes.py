"""Authentication routes"""
from fastapi import APIRouter, HTTPException, status, Depends
from auth import (
    UserCreate, UserLogin, TokenResponse, UserResponse,
    create_user, authenticate_user, create_access_token, 
    create_refresh_token, verify_token, get_current_user
)
from database.connection import get_db, get_cursor

router = APIRouter(prefix="/auth", tags=["Authentication"])

@router.post("/signup", response_model=TokenResponse)
async def signup(user_data: UserCreate):
    """Register a new user"""
    user = create_user(user_data)
    
    # Include email and name in token to avoid DB lookups later
    access_token = create_access_token(user["id"], user.get("email"), user.get("name"))
    refresh_token = create_refresh_token(user["id"])
    
    return TokenResponse(
        access_token=access_token,
        refresh_token=refresh_token
    )

@router.post("/login", response_model=TokenResponse)
async def login(credentials: UserLogin):
    """Login with email and password"""
    user = authenticate_user(credentials.email, credentials.password)
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password"
        )
    
    # Include email and name in token to avoid DB lookups later
    access_token = create_access_token(user["id"], user.get("email"), user.get("name"))
    refresh_token = create_refresh_token(user["id"])
    
    return TokenResponse(
        access_token=access_token,
        refresh_token=refresh_token
    )

@router.post("/refresh", response_model=TokenResponse)
async def refresh_token_endpoint(refresh_token: str):
    """Refresh access token using refresh token"""
    payload = verify_token(refresh_token, "refresh")
    
    if not payload or not payload.get("sub"):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired refresh token"
        )
    
    user_id = payload.get("sub")
    
    # For refresh, we need to get user info from DB
    with get_db() as conn:
        cursor = get_cursor(conn)
        cursor.execute("SELECT id, email, name FROM users WHERE id = %s", (user_id,))
        user = cursor.fetchone()
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found"
        )
    
    new_access_token = create_access_token(user["id"], user.get("email"), user.get("name"))
    new_refresh_token = create_refresh_token(user["id"])
    
    return TokenResponse(
        access_token=new_access_token,
        refresh_token=new_refresh_token
    )

@router.get("/me", response_model=UserResponse)
async def get_me(current_user: dict = Depends(get_current_user)):
    """Get current user info"""
    # For /me endpoint, we need created_at which isn't in the token
    # So we query the DB here (but this is only called once on app load)
    with get_db() as conn:
        cursor = get_cursor(conn)
        cursor.execute(
            "SELECT id, email, name, created_at FROM users WHERE id = %s", 
            (current_user["id"],)
        )
        user = cursor.fetchone()
    
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    return UserResponse(**user)
