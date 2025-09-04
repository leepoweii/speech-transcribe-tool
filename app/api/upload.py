import uuid
from fastapi import APIRouter, Depends, File, UploadFile, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import get_db
from app.services.storage import DatabaseStorageService
from app.models.projects import Project

router = APIRouter()

@router.post("/")
@router.post("")
async def upload_audio(
    file: UploadFile = File(...),
    db: AsyncSession = Depends(get_db)
):
    """Upload audio file and store in database"""
    
    # Validate file type
    if not file.content_type or not file.content_type.startswith('audio/'):
        raise HTTPException(status_code=400, detail="Only audio files are supported")
    
    # Validate file size (25MB limit)
    max_size = 25 * 1024 * 1024  # 25MB
    file_content = await file.read()
    if len(file_content) > max_size:
        raise HTTPException(status_code=400, detail="File size exceeds 25MB limit")
    
    try:
        from app.models.users import User
        from sqlalchemy import select
        
        storage = DatabaseStorageService(db)
        
        # Get or create a default user for MVP (TODO: implement user authentication)
        result = await db.execute(
            select(User).where(User.email == "default@example.com")
        )
        default_user = result.scalar_one_or_none()
        
        if not default_user:
            default_user = User(
                email="default@example.com",
                name="Default User"
            )
            db.add(default_user)
            await db.flush()  # Get the ID without committing
        
        # Create project
        project = Project(
            user_id=default_user.id,
            name=f"Project for {file.filename}"
        )
        db.add(project)
        await db.flush()  # Get the ID without committing
        
        # Store the audio file
        audio_file = await storage.store_original_audio(
            user_id=default_user.id,
            project_id=project.id,
            filename=file.filename or "unknown",
            file_data=file_content,
            content_type=file.content_type or "audio/octet-stream"
        )
        
        # Commit the transaction
        await db.commit()
        
        return {
            "audio_id": str(audio_file.id),
            "project_id": str(project.id),
            "filename": audio_file.filename,
            "size_bytes": audio_file.size_bytes
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Upload failed: {str(e)}")

@router.get("/")
async def upload_root():
    return {"message": "Upload endpoints"}