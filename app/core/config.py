from pydantic_settings import BaseSettings
from typing import List, Optional


class Settings(BaseSettings):
    # FastAPI
    FLASK_ENV: str = "development"
    FLASK_DEBUG: bool = True
    SECRET_KEY: str
    
    # Database
    DATABASE_URL: str
    
    # Google OAuth
    GOOGLE_CLIENT_ID: str
    GOOGLE_CLIENT_SECRET: str
    OAUTH_REDIRECT_URL: Optional[str] = None
    
    # OpenAI - Multiple keys for different purposes
    OPENAI_API_KEY: Optional[str] = None
    OPENAI_API_KEY_TRANSCRIBE: Optional[str] = None
    OPENAI_API_KEY_SUMMARY: Optional[str] = None
    
    # HuggingFace
    HUGGINGFACE_TOKEN: Optional[str] = None
    
    # Transcription Settings
    DEFAULT_MODEL: str = "gpt-4o-transcribe"
    MAX_FILE_SIZE_MB: int = 25
    
    # Limits
    MAX_UPLOAD_MB: int = 200
    OPENAI_MAX_SEC: int = 1400
    CHUNK_TARGET_SEC: int = 1340
    CHUNK_OVERLAP_SEC: int = 2
    
    # Admin
    ADMIN_PASSWORD: str = "admin123"
    ADMIN_EMAIL: str
    
    # Logging
    LOG_LEVEL: str = "INFO"
    
    # CORS
    CORS_ORIGINS: List[str] = ["http://localhost:5173", "http://localhost:3000"]
    
    # Storage mode - use database instead of S3
    USE_DATABASE_STORAGE: bool = True
    
    class Config:
        env_file = ".env"

    def get_openai_key(self, purpose: str = "general") -> Optional[str]:
        """Get the appropriate OpenAI key based on purpose"""
        if purpose == "transcribe" and self.OPENAI_API_KEY_TRANSCRIBE:
            return self.OPENAI_API_KEY_TRANSCRIBE
        elif purpose == "summary" and self.OPENAI_API_KEY_SUMMARY:
            return self.OPENAI_API_KEY_SUMMARY
        return self.OPENAI_API_KEY


settings = Settings()