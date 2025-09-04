from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text
from app.core.config import settings
from app.core.database import engine
from app.models import Base
from app.api import auth, upload, audio, transcribe, summary, exports

app = FastAPI(
    title="Speech Transcription Tool",
    description="FastAPI backend for speech transcription with OpenAI integration",
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include API routers
app.include_router(auth.router, prefix="/api/auth", tags=["auth"])
app.include_router(upload.router, prefix="/api/upload", tags=["upload"])
app.include_router(audio.router, prefix="/api/audio", tags=["audio"])
app.include_router(transcribe.router, prefix="/api/transcribe", tags=["transcribe"])
app.include_router(summary.router, prefix="/api/summary", tags=["summary"])
app.include_router(exports.router, prefix="/api/exports", tags=["exports"])

# Mount SQLAdmin
from app.admin.views import admin_app
app.mount("/admin", admin_app)

@app.on_event("startup")
async def startup_event():
    # Tables are created via migrations, but we can verify connection
    try:
        async with engine.begin() as conn:
            # Test connection
            await conn.execute(text("SELECT 1"))
        print("✅ Database connection successful")
    except Exception as e:
        print(f"⚠️  Database connection warning: {e}")
        # Don't fail startup for database connection issues

@app.get("/")
async def root():
    return {"message": "Speech Transcription Tool API"}

@app.get("/health")
async def health_check():
    return {"status": "healthy"}