import uuid
import subprocess
import tempfile
import os
import json
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import get_db
from app.services.storage import DatabaseStorageService

router = APIRouter()

class AudioAnalysisRequest(BaseModel):
    audio_id: str

class AudioAnalysisResponse(BaseModel):
    duration_sec: float
    format: str
    sample_rate: int
    channels: int
    size_bytes: int
    quality_score: float

@router.post("/analyze", response_model=AudioAnalysisResponse)
async def analyze_audio(
    request: AudioAnalysisRequest,
    db: AsyncSession = Depends(get_db)
):
    """Analyze uploaded audio file using ffprobe"""
    
    try:
        storage = DatabaseStorageService(db)
        audio_id = uuid.UUID(request.audio_id)
        
        # Get audio file from database
        audio_file = await storage.get_audio_file(audio_id)
        if not audio_file:
            raise HTTPException(status_code=404, detail="Audio file not found")
        
        # Create temporary file for analysis
        temp_path = await storage.create_temp_file(audio_id, "original")
        if not temp_path:
            raise HTTPException(status_code=500, detail="Could not create temporary file")
        
        try:
            # Use ffprobe to analyze the audio
            ffprobe_cmd = [
                'ffprobe',
                '-v', 'quiet',
                '-print_format', 'json',
                '-show_format',
                '-show_streams',
                temp_path
            ]
            
            result = subprocess.run(ffprobe_cmd, capture_output=True, text=True)
            
            if result.returncode != 0:
                raise HTTPException(status_code=500, detail="Audio analysis failed")
            
            probe_data = json.loads(result.stdout)
            
            # Extract audio stream info
            audio_stream = None
            for stream in probe_data.get('streams', []):
                if stream.get('codec_type') == 'audio':
                    audio_stream = stream
                    break
            
            if not audio_stream:
                raise HTTPException(status_code=400, detail="No audio stream found")
            
            # Extract metadata
            format_info = probe_data.get('format', {})
            duration = float(format_info.get('duration', 0))
            sample_rate = int(audio_stream.get('sample_rate', 0))
            channels = int(audio_stream.get('channels', 0))
            
            # Calculate rough quality score (0-10)
            # Based on sample rate, channels, and bit rate
            bit_rate = int(format_info.get('bit_rate', 0)) if format_info.get('bit_rate') else 128000
            
            quality_score = min(10.0, max(0.0,
                (sample_rate / 44100) * 3 +  # Sample rate contribution (0-3)
                (channels / 2) * 2 +          # Channel contribution (0-2)
                (bit_rate / 320000) * 5       # Bit rate contribution (0-5)
            ))
            
            # Update database with analysis results
            audio_file.duration_sec = duration
            audio_file.sample_rate = sample_rate
            audio_file.channels = channels
            audio_file.quality_score = round(quality_score, 1)
            
            await db.commit()
            
            return AudioAnalysisResponse(
                duration_sec=duration,
                format=audio_file.original_format or "unknown",
                sample_rate=sample_rate,
                channels=channels,
                size_bytes=audio_file.size_bytes or 0,
                quality_score=round(quality_score, 1)
            )
            
        finally:
            # Clean up temporary file
            storage.cleanup_temp_file(temp_path)
            
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid audio ID format")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Analysis failed: {str(e)}")

@router.get("/")
async def audio_root():
    return {"message": "Audio endpoints"}