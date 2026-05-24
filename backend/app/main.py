# ============================================
# FastAPI Application Entry — backend/app/main.py
# ============================================
# This is the root of our backend.
# We create the FastAPI app instance here, configure
# CORS, and register all API routers.

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv
import os

# Load environment variables from .env file
load_dotenv()

# ------------------------------------------
# Create FastAPI application instance
# ------------------------------------------
app = FastAPI(
    title=os.getenv("APP_NAME", "AI Study Assistant"),
    version=os.getenv("APP_VERSION", "1.0.0"),
    description="Backend API for AI Study Assistant — RAG-powered study companion",
)

# ------------------------------------------
# Configure CORS (Cross-Origin Resource Sharing)
# ------------------------------------------
# WHY: Our React Native app (running on a different origin/port)
# needs permission to call our API. Without CORS, browsers and
# webviews block cross-origin requests.
frontend_url = os.getenv("FRONTEND_URL", "http://localhost:8081")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        frontend_url,
        # Expo Dev Client origins
        "http://localhost:19006",
        "http://localhost:19000",
        # Allow all localhost variants for development
        "http://127.0.0.1:8081",
        "http://127.0.0.1:19006",
    ],
    allow_credentials=True,
    allow_methods=["*"],  # Allow all HTTP methods
    allow_headers=["*"],  # Allow all headers
)

# ------------------------------------------
# Health check endpoint
# ------------------------------------------
@app.get("/health")
async def health_check():
    """Simple health check to verify the API is running."""
    return {
        "status": "healthy",
        "app": os.getenv("APP_NAME", "AI Study Assistant"),
        "version": os.getenv("APP_VERSION", "1.0.0"),
    }


# ------------------------------------------
# Register routers (will be added in Step 3)
# ------------------------------------------
# from app.api.routes import auth, documents, chat
# app.include_router(auth.router, prefix="/api/auth", tags=["Authentication"])
# app.include_router(documents.router, prefix="/api/documents", tags=["Documents"])
# app.include_router(chat.router, prefix="/api/chat", tags=["Chat"])