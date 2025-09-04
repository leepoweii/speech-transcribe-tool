import io
import uuid
from typing import BinaryIO, Optional, Tuple
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.models.audio import AudioFile, AudioVersion
from app.core.config import settings


class DatabaseStorageService:
    """Service for storing audio files in PostgreSQL instead of S3"""
    
    def __init__(self, db: AsyncSession):
        self.db = db
    
    async def store_original_audio(
        self, 
        user_id: uuid.UUID,
        project_id: Optional[uuid.UUID],
        filename: str,
        file_data: bytes,
        content_type: str,
        metadata: dict = None
    ) -> AudioFile:
        """Store original uploaded audio file in database"""
        
        audio_file = AudioFile(
            user_id=user_id,
            project_id=project_id,
            filename=filename,
            original_data=file_data,
            original_format=self._extract_format_from_filename(filename),
            size_bytes=len(file_data)
        )
        
        # Add metadata if provided
        if metadata:
            audio_file.duration_sec = metadata.get('duration')
            audio_file.sample_rate = metadata.get('sample_rate')
            audio_file.channels = metadata.get('channels')
            audio_file.quality_score = metadata.get('quality_score')
        
        self.db.add(audio_file)
        # Don't commit here - let the caller handle the transaction
        await self.db.flush()
        await self.db.refresh(audio_file)
        
        return audio_file
    
    async def store_audio_version(
        self,
        audio_id: uuid.UUID,
        stage: str,
        data: bytes,
        format: str,
        content_type: str,
        info: dict = None
    ) -> AudioVersion:
        """Store a processed version of audio file"""
        
        version = AudioVersion(
            audio_id=audio_id,
            stage=stage,
            data=data,
            format=format,
            content_type=content_type,
            info=info or {}
        )
        
        self.db.add(version)
        await self.db.commit()
        await self.db.refresh(version)
        
        return version
    
    async def get_audio_file(self, audio_id: uuid.UUID) -> Optional[AudioFile]:
        """Get audio file by ID"""
        result = await self.db.execute(
            select(AudioFile).where(AudioFile.id == audio_id)
        )
        return result.scalar_one_or_none()
    
    async def get_audio_version(
        self, 
        audio_id: uuid.UUID, 
        stage: str
    ) -> Optional[AudioVersion]:
        """Get specific version of audio file"""
        result = await self.db.execute(
            select(AudioVersion).where(
                AudioVersion.audio_id == audio_id,
                AudioVersion.stage == stage
            )
        )
        return result.scalar_one_or_none()
    
    async def get_audio_data(
        self, 
        audio_id: uuid.UUID, 
        stage: str = "original"
    ) -> Optional[Tuple[bytes, str, str]]:
        """Get audio data for a specific stage
        
        Returns:
            Tuple of (data, format, content_type) or None
        """
        if stage == "original":
            audio_file = await self.get_audio_file(audio_id)
            if audio_file:
                content_type = self._get_content_type_from_format(audio_file.original_format)
                return audio_file.original_data, audio_file.original_format, content_type
        else:
            version = await self.get_audio_version(audio_id, stage)
            if version:
                return version.data, version.format, version.content_type
        
        return None
    
    async def create_temp_file(
        self, 
        audio_id: uuid.UUID, 
        stage: str = "original"
    ) -> Optional[str]:
        """Create a temporary file from stored audio data for processing
        
        Returns:
            Path to temporary file or None
        """
        import tempfile
        import os
        
        data_result = await self.get_audio_data(audio_id, stage)
        if not data_result:
            return None
        
        data, format, content_type = data_result
        
        # Create temp file with appropriate extension
        suffix = f".{format}" if format else ".wav"
        with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as temp_file:
            temp_file.write(data)
            return temp_file.name
    
    def cleanup_temp_file(self, file_path: str):
        """Clean up temporary file"""
        import os
        try:
            if os.path.exists(file_path):
                os.remove(file_path)
        except OSError:
            pass  # Ignore cleanup errors
    
    def _extract_format_from_filename(self, filename: str) -> str:
        """Extract file format from filename"""
        if '.' in filename:
            return filename.rsplit('.', 1)[1].lower()
        return 'unknown'
    
    def _get_content_type_from_format(self, format: str) -> str:
        """Get MIME content type from file format"""
        content_type_map = {
            'mp3': 'audio/mpeg',
            'wav': 'audio/wav',
            'mp4': 'audio/mp4',
            'm4a': 'audio/mp4',
            'webm': 'audio/webm',
            'ogg': 'audio/ogg',
            'flac': 'audio/flac'
        }
        return content_type_map.get(format.lower(), 'audio/octet-stream')