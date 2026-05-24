import os

def create_file(path, content):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(content.strip())
    print(f"✅ Created: {path}")

create_file("backend/app/services/auth_service.py", """
from app.core.supabase import supabase
from fastapi import HTTPException
import logging

logger = logging.getLogger(__name__)

async def register_user(email: str, password: str):
    try:
        response = supabase.auth.sign_up({
            "email": email,
            "password": password
        })
        
        if response.user is None:
            raise HTTPException(status_code=400, detail="Registration failed")
            
        if response.session is None:
            return {
                "access_token": None,
                "user": {
                    "id": response.user.id,
                    "email": response.user.email
                },
                "message": "Verification email sent. Please confirm your email to log in."
            }
            
        return {
            "access_token": response.session.access_token,
            "user": {
                "id": response.user.id,
                "email": response.user.email
            }
        }
    except Exception as e:
        logger.error(f"Registration error: {e}")
        error_msg = str(e)
        if "already registered" in error_msg:
            raise HTTPException(status_code=400, detail="An account with this email already exists")
        raise HTTPException(status_code=400, detail=error_msg)

async def login_user(email: str, password: str):
    try:
        # FIX: Changed sign_in_password to sign_in_with_password
        response = supabase.auth.sign_in_with_password({
            "email": email, 
            "password": password
        })
        
        if response.user is None or response.session is None:
            raise HTTPException(status_code=401, detail="Invalid credentials or email not confirmed")
            
        return {
            "access_token": response.session.access_token,
            "user": {
                "id": response.user.id,
                "email": response.user.email
            }
        }
    except Exception as e:
        logger.error(f"Login error from Supabase: {e}")
        raise HTTPException(status_code=401, detail=f"Login failed: {str(e)}")

async def get_current_user(token: str):
    try:
        response = supabase.auth.get_user(token)
        return response.user
    except Exception:
        return None
""")

print("\n✅ Auth Service method name fixed! Restart your server.")