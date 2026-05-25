from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv
import os

from app.api.routes import auth, documents, chat
from app.core.config import get_settings

load_dotenv()

settings = get_settings()

# ------------------------------------------
# Modern Lifespan Event Handler (Replaces on_event)
# ------------------------------------------
@asynccontextmanager
async def lifespan(app: FastAPI):
    # Code BEFORE the yield runs on STARTUP
    print("⚡ Warming up ChromaDB & Embeddings...")
    # Importing the module forces it to initialize globally
    from app.services import vector_service
    print("✅ Services warmed up and ready!")
    
    yield # The app runs while yielded
    
    # Code AFTER the yield runs on SHUTDOWN (if needed later)
    print("👋 Shutting down...")

# ------------------------------------------
# Create FastAPI application instance
# ------------------------------------------
app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="Backend API for AI Study Assistant — RAG-powered study companion",
    swagger_ui_parameters={"persistAuthorization": True},
    lifespan=lifespan # Attach the lifespan handler here
)

# ------------------------------------------
# Configure CORS
# ------------------------------------------
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        settings.FRONTEND_URL,
        "http://localhost:19006",
        "http://localhost:19000",
        "http://127.0.0.1:8081",
        "http://127.0.0.1:19006",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ------------------------------------------
# Health check endpoint
# ------------------------------------------
@app.get("/health")
async def health_check():
    return {
        "status": "healthy",
        "app": settings.APP_NAME,
        "version": settings.APP_VERSION,
    }

# ------------------------------------------
# Register Routers
# ------------------------------------------
app.include_router(auth.router, prefix="/api/auth", tags=["Authentication"])
app.include_router(documents.router, prefix="/api/documents", tags=["Documents"])
app.include_router(chat.router, prefix="/api/chat", tags=["Chat"])