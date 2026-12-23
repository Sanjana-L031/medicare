"""
Authentication endpoints
Includes rate limiting for security
"""
from fastapi import APIRouter, HTTPException, status, Depends, Request
from app.schemas.auth import (
    UserRegisterSchema,
    UserLoginSchema,
    TokenSchema,
    TokenRefreshSchema,
    UserResponseSchema
)
from app.models.user import UserInDB
from app.core.security import (
    get_password_hash,
    verify_password,
    create_access_token,
    create_refresh_token,
    decode_token
)
from app.core.database import get_users_collection
from app.core.dependencies import get_current_user
from app.core.security_utils import rate_limiter
from datetime import datetime, timedelta
from bson import ObjectId
import logging

logger = logging.getLogger(__name__)
router = APIRouter()


@router.post("/register", response_model=UserResponseSchema, status_code=status.HTTP_201_CREATED)
async def register(user_data: UserRegisterSchema, request: Request):
    """
    Register a new user
    Rate limited to 5 registrations per hour per IP
    
    - **name**: User's full name
    - **email**: Valid email address (will be username)
    - **password**: At least 8 characters with uppercase, lowercase, and digit
    - **phone**: Optional phone number
    - **date_of_birth**: Optional date of birth (YYYY-MM-DD)
    - **gender**: Optional gender
    - **preferred_language**: Language preference (default: en)
    """
    # Rate limiting by IP
    client_ip = request.client.host
    is_allowed, error_msg = rate_limiter.check_rate_limit(
        identifier=f"register:{client_ip}",
        max_requests=5,
        window_seconds=3600  # 1 hour
    )
    
    if not is_allowed:
        logger.warning(f"Registration rate limit exceeded for IP: {client_ip}")
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=error_msg
        )
    
    users_collection = get_users_collection()
    
    # Check if user already exists
    existing_user = await users_collection.find_one({"email": user_data.email.lower()})
    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email already registered"
        )
    
    # Hash password
    password_hash = get_password_hash(user_data.password)
    
    # Create user document
    user_dict = user_data.dict(exclude={"password"})
    user_dict["email"] = user_dict["email"].lower()
    user_dict["password_hash"] = password_hash
    user_dict["is_active"] = True
    user_dict["is_verified"] = False
    user_dict["created_at"] = datetime.utcnow()
    user_dict["updated_at"] = datetime.utcnow()
    
    # Insert user
    result = await users_collection.insert_one(user_dict)
    
    # Get created user
    created_user = await users_collection.find_one({"_id": result.inserted_id})
    
    return UserResponseSchema(
        id=str(created_user["_id"]),
        name=created_user["name"],
        email=created_user["email"],
        phone=created_user.get("phone"),
        date_of_birth=created_user.get("date_of_birth"),
        gender=created_user.get("gender"),
        preferred_language=created_user["preferred_language"],
        is_active=created_user["is_active"],
        is_verified=created_user["is_verified"],
        created_at=created_user["created_at"].isoformat()
    )


@router.post("/login", response_model=TokenSchema)
async def login(credentials: UserLoginSchema, request: Request):
    """
    User login
    Rate limited to 10 attempts per hour per IP
    
    Returns access and refresh tokens
    """
    # Rate limiting by IP
    client_ip = request.client.host
    is_allowed, error_msg = rate_limiter.check_rate_limit(
        identifier=f"login:{client_ip}",
        max_requests=10,
        window_seconds=3600  # 1 hour
    )
    
    if not is_allowed:
        logger.warning(f"Login rate limit exceeded for IP: {client_ip}")
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=error_msg
        )
    
    users_collection = get_users_collection()
    
    # Find user by email
    user = await users_collection.find_one({"email": credentials.email.lower()})
    
    if not user or not verify_password(credentials.password, user["password_hash"]):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    if not user.get("is_active", True):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Account is inactive"
        )
    
    # Create tokens
    user_id = str(user["_id"])
    access_token = create_access_token({"sub": user_id})
    refresh_token = create_refresh_token({"sub": user_id})
    
    # Update last login and preferred language if provided
    update_data = {"updated_at": datetime.utcnow()}
    if credentials.preferred_language:
        update_data["preferred_language"] = credentials.preferred_language
    
    await users_collection.update_one(
        {"_id": user["_id"]},
        {"$set": update_data}
    )
    
    return TokenSchema(
        access_token=access_token,
        refresh_token=refresh_token,
        token_type="bearer"
    )


@router.post("/refresh", response_model=TokenSchema)
async def refresh_token(refresh_data: TokenRefreshSchema):
    """
    Refresh access token using refresh token
    """
    # Decode refresh token
    payload = decode_token(refresh_data.refresh_token)
    if not payload:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired refresh token",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    # Check token type
    if payload.get("type") != "refresh":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token type",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    # Get user ID
    user_id = payload.get("sub")
    if not user_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token payload"
        )
    
    # Verify user exists and is active
    users_collection = get_users_collection()
    user = await users_collection.find_one({"_id": ObjectId(user_id)})
    
    if not user or not user.get("is_active", True):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found or inactive"
        )
    
    # Create new tokens
    access_token = create_access_token({"sub": user_id})
    new_refresh_token = create_refresh_token({"sub": user_id})
    
    return TokenSchema(
        access_token=access_token,
        refresh_token=new_refresh_token,
        token_type="bearer"
    )


@router.post("/logout")
async def logout(current_user: dict = Depends(get_current_user)):
    """
    User logout (client should delete tokens)
    """
    return {
        "message": "Logged out successfully",
        "detail": "Please delete your tokens on the client side"
    }


@router.get("/me", response_model=UserResponseSchema)
async def get_current_user_info(current_user: dict = Depends(get_current_user)):
    """
    Get current authenticated user information
    """
    return UserResponseSchema(
        id=str(current_user["_id"]),
        name=current_user["name"],
        email=current_user["email"],
        phone=current_user.get("phone"),
        date_of_birth=current_user.get("date_of_birth"),
        gender=current_user.get("gender"),
        preferred_language=current_user.get("preferred_language", "en"),
        is_active=current_user.get("is_active", True),
        is_verified=current_user.get("is_verified", False),
        created_at=current_user["created_at"].isoformat()
    )
