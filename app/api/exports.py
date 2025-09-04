import uuid
from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import Response
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.core.database import get_db
from app.models.transcriptions import Transcription

router = APIRouter()

@router.get("/{transcription_id}")
async def export_transcription(
    transcription_id: str,
    fmt: str = Query(..., regex="^(txt|md)$", description="Export format: txt or md"),
    db: AsyncSession = Depends(get_db)
):
    """Export transcription in TXT or Markdown format"""
    
    try:
        # Get transcription
        result = await db.execute(
            select(Transcription).where(Transcription.id == uuid.UUID(transcription_id))
        )
        transcription = result.scalar_one_or_none()
        
        if not transcription:
            raise HTTPException(status_code=404, detail="Transcription not found")
        
        if fmt == "txt":
            # Simple text export
            content = transcription.text or "No transcription available"
            media_type = "text/plain"
            filename = f"transcription_{transcription_id[:8]}.txt"
            
        elif fmt == "md":
            # Markdown export with metadata
            segments = transcription.segments or []
            
            content_parts = [
                f"# Transcription Export\n\n",
                f"**Audio ID**: {transcription.audio_id}\n",
                f"**Model**: {transcription.model}\n", 
                f"**Language**: {transcription.language}\n",
                f"**Tokens**: {transcription.tokens}\n",
                f"**Created**: {transcription.created_at}\n\n",
                "---\n\n",
                "## Full Transcript\n\n"
            ]
            
            if segments:
                content_parts.append("### Timestamped Segments\n\n")
                for segment in segments:
                    start_time = segment.get('start', 0)
                    end_time = segment.get('end', 0)
                    text = segment.get('text', '')
                    confidence = segment.get('confidence', 0)
                    
                    # Format time as MM:SS
                    start_min, start_sec = divmod(int(start_time), 60)
                    end_min, end_sec = divmod(int(end_time), 60)
                    
                    content_parts.append(
                        f"**[{start_min:02d}:{start_sec:02d} - {end_min:02d}:{end_sec:02d}]** "
                        f"*(Confidence: {confidence:.1%})*\n\n{text}\n\n"
                    )
            else:
                content_parts.append(transcription.text or "No transcription available")
            
            content = "".join(content_parts)
            media_type = "text/markdown"
            filename = f"transcription_{transcription_id[:8]}.md"
        
        return Response(
            content=content,
            media_type=media_type,
            headers={
                "Content-Disposition": f"attachment; filename={filename}"
            }
        )
        
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid transcription ID format")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Export failed: {str(e)}")

@router.get("/")
async def exports_root():
    return {"message": "Export endpoints"}