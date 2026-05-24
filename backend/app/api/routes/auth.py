from fastapi import APIRouter, HTTPException, Depends
from app.schemas.auth import LoginRequest, RegisterRequest, AuthResponse, UserResponse
from app.services import auth_service

router = APIRouter()

@router.post("/register", response_model=AuthResponse)
async def register(request: RegisterRequest):
    if request.password != request.confirm_password:
        raise HTTPException(status_code=400, detail="Passwords do not match")
    
    result = await auth_service.register_user(request.email, request.password)
    return AuthResponse(**result)

@router.post("/login", response_model=AuthResponse)
async def login(request: LoginRequest):
    result = await auth_service.login_user(request.email, request.password)
    return AuthResponse(**result)

@router.get("/me", response_model=UserResponse)
async def get_me(token: str = "missing"):
    # In a real app, we'd extract the token from the Authorization header
    user = await auth_service.get_current_user(token)
    if not user:
        raise HTTPException(status_code=401, detail="Invalid token")
    return UserResponse(**user)