from pydantic import BaseModel, EmailStr

# ------------------------------------------
# Request Schemas
# ------------------------------------------
class LoginRequest(BaseModel):
    email: EmailStr
    password: str

class RegisterRequest(BaseModel):
    email: EmailStr
    password: str
    confirm_password: str

# ------------------------------------------
# Response Schemas
# ------------------------------------------
class UserResponse(BaseModel):
    id: str
    email: str

class AuthResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserResponse