import asyncio
import uuid
import json
import logging
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.core.database import get_db
from app.services.openai_service import OpenAIService
from app.models.transcriptions import Transcription
from app.models.summaries import Summary

logger = logging.getLogger(__name__)
router = APIRouter()

class SummaryRequest(BaseModel):
    transcription_id: str
    instructions: str = "Generate a comprehensive summary with key points, action items, and structured insights"

@router.post("/stream")
async def stream_summary(
    request: SummaryRequest,
    db: AsyncSession = Depends(get_db)
):
    """Generate real streaming summary from transcription using GPT-5-nano"""
    
    try:
        # Get transcription
        result = await db.execute(
            select(Transcription).where(Transcription.id == uuid.UUID(request.transcription_id))
        )
        transcription = result.scalar_one_or_none()
        
        if not transcription:
            raise HTTPException(status_code=404, detail="Transcription not found")
        
        if not transcription.text or not transcription.text.strip():
            raise HTTPException(status_code=400, detail="Transcription has no text to summarize")

        async def generate_summary():
            try:
                # Initialize OpenAI service
                openai_service = OpenAIService()
                
                logger.info(f"Starting real GPT-5-nano summary for transcription {request.transcription_id}")
                
                # Stream summary generation
                async for event in openai_service.generate_streaming_summary(
                    text=transcription.text,
                    instructions=request.instructions,
                    model="gpt-5-nano"
                ):
                    if event["type"] == "md":
                        # Stream markdown content
                        yield f"data: {json.dumps({'type': 'md', 'payload': event['payload']})}\n\n"
                        
                    elif event["type"] == "json":
                        # Stream structured JSON extract
                        yield f"data: {json.dumps({'type': 'json', 'payload': event['payload']})}\n\n"
                        
                    elif event["type"] == "complete":
                        # Save to database
                        summary = Summary(
                            transcription_id=uuid.UUID(request.transcription_id),
                            model="gpt-5-nano",
                            summary_md=event["summary_text"],
                            extract_json=event["extract_json"]
                        )
                        
                        db.add(summary)
                        await db.commit()
                        await db.refresh(summary)
                        
                        # Final completion event
                        yield f"data: {json.dumps({'type': 'complete', 'summary_id': str(summary.id), 'model': 'gpt-5-nano', 'reasoning_effort': 'minimal', 'verbosity': 'low'})}\n\n"
                        
                        logger.info(f"Summary completed and saved: {summary.id}")
                        break
                        
                    elif event["type"] == "error":
                        logger.error(f"Summary generation error: {event['error']}")
                        yield f"data: {json.dumps({'type': 'error', 'error': event['error']})}\n\n"
                        break
                
            except Exception as e:
                logger.error(f"Summary generation failed: {str(e)}")
                yield f"data: {json.dumps({'type': 'error', 'error': str(e)})}\n\n"
        
        return StreamingResponse(
            generate_summary(),
            media_type="text/plain",
            headers={
                "Cache-Control": "no-cache",
                "Connection": "keep-alive", 
                "Content-Type": "text/event-stream",
            }
        )
        
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid transcription ID format")
    except Exception as e:
        logger.error(f"Summary stream initialization failed: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Summary generation failed: {str(e)}")

@router.post("/generate")
async def generate_summary_sync(
    request: SummaryRequest,
    db: AsyncSession = Depends(get_db)
):
    """Generate summary synchronously (non-streaming) using GPT-5-nano"""
    
    try:
        # Get transcription
        result = await db.execute(
            select(Transcription).where(Transcription.id == uuid.UUID(request.transcription_id))
        )
        transcription = result.scalar_one_or_none()
        
        if not transcription:
            raise HTTPException(status_code=404, detail="Transcription not found")
        
        if not transcription.text or not transcription.text.strip():
            raise HTTPException(status_code=400, detail="Transcription has no text to summarize")
        
        # Initialize OpenAI service
        openai_service = OpenAIService()
        
        logger.info(f"Generating synchronous summary with GPT-5-nano for transcription {request.transcription_id}")
        
        # Generate summary
        summary_result = await openai_service.generate_summary(
            text=transcription.text,
            instructions=request.instructions,
            model="gpt-5-nano",
            reasoning_effort="minimal",
            verbosity="low"
        )
        
        # Generate structured extract
        extract_data = await openai_service._generate_structured_extract(transcription.text)
        
        # Save to database
        summary = Summary(
            transcription_id=uuid.UUID(request.transcription_id),
            model="gpt-5-nano",
            summary_md=summary_result["summary_text"],
            extract_json=extract_data
        )
        
        db.add(summary)
        await db.commit()
        await db.refresh(summary)
        
        logger.info(f"Synchronous summary completed and saved: {summary.id}")
        
        return {
            "summary_id": str(summary.id),
            "transcription_id": request.transcription_id,
            "model": "gpt-5-nano",
            "reasoning_effort": "minimal",
            "verbosity": "low",
            "summary_text": summary_result["summary_text"],
            "extract_json": extract_data,
            "response_id": summary_result.get("response_id"),
            "created_at": summary.created_at.isoformat()
        }
        
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid transcription ID format")
    except Exception as e:
        logger.error(f"Synchronous summary generation failed: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Summary generation failed: {str(e)}")

@router.get("/transcription/{transcription_id}")
async def get_transcription_summaries(
    transcription_id: str,
    db: AsyncSession = Depends(get_db)
):
    """Get all summaries for a transcription"""
    
    try:
        # Verify transcription exists
        transcription_result = await db.execute(
            select(Transcription).where(Transcription.id == uuid.UUID(transcription_id))
        )
        transcription = transcription_result.scalar_one_or_none()
        
        if not transcription:
            raise HTTPException(status_code=404, detail="Transcription not found")
        
        # Get all summaries for this transcription
        summaries_result = await db.execute(
            select(Summary)
            .where(Summary.transcription_id == uuid.UUID(transcription_id))
            .order_by(Summary.created_at.desc())
        )
        summaries = summaries_result.scalars().all()
        
        return {
            "transcription_id": transcription_id,
            "transcription_text_length": len(transcription.text or ""),
            "summary_count": len(summaries),
            "summaries": [
                {
                    "summary_id": str(summary.id),
                    "model": summary.model,
                    "created_at": summary.created_at.isoformat(),
                    "summary_preview": (summary.summary_md or "")[:200] + "..." if len(summary.summary_md or "") > 200 else summary.summary_md,
                    "extract_topics": summary.extract_json.get("topics", []) if summary.extract_json else [],
                    "action_item_count": len(summary.extract_json.get("action_items", [])) if summary.extract_json else 0
                }
                for summary in summaries
            ]
        }
        
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid transcription ID format")
    except Exception as e:
        logger.error(f"Failed to get summaries: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to get summaries: {str(e)}")

@router.get("/{summary_id}")
async def get_summary(
    summary_id: str,
    db: AsyncSession = Depends(get_db)
):
    """Get a specific summary by ID"""
    
    try:
        result = await db.execute(
            select(Summary).where(Summary.id == uuid.UUID(summary_id))
        )
        summary = result.scalar_one_or_none()
        
        if not summary:
            raise HTTPException(status_code=404, detail="Summary not found")
        
        return {
            "summary_id": str(summary.id),
            "transcription_id": str(summary.transcription_id),
            "model": summary.model,
            "created_at": summary.created_at.isoformat(),
            "summary_md": summary.summary_md,
            "extract_json": summary.extract_json
        }
        
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid summary ID format")
    except Exception as e:
        logger.error(f"Failed to get summary: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to get summary: {str(e)}")

@router.delete("/{summary_id}")
async def delete_summary(
    summary_id: str,
    db: AsyncSession = Depends(get_db)
):
    """Delete a specific summary"""
    
    try:
        result = await db.execute(
            select(Summary).where(Summary.id == uuid.UUID(summary_id))
        )
        summary = result.scalar_one_or_none()
        
        if not summary:
            raise HTTPException(status_code=404, detail="Summary not found")
        
        await db.delete(summary)
        await db.commit()
        
        logger.info(f"Deleted summary: {summary_id}")
        return {"message": f"Summary {summary_id} deleted successfully"}
        
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid summary ID format")
    except Exception as e:
        logger.error(f"Failed to delete summary: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to delete summary: {str(e)}")

@router.get("/")
async def summary_root():
    return {
        "message": "Real GPT-5-nano summary endpoints",
        "model": "gpt-5-nano",
        "configuration": {
            "reasoning_effort": "minimal",
            "verbosity": "low"
        },
        "features": [
            "Streaming markdown generation",
            "Structured JSON extraction",
            "Action items and key points",
            "High-throughput processing",
            "Low latency responses"
        ],
        "endpoints": [
            "POST /stream - Streaming summary generation",
            "POST /generate - Synchronous summary generation",
            "GET /transcription/{id} - Get all summaries for transcription",
            "GET /{id} - Get specific summary",
            "DELETE /{id} - Delete summary"
        ]
    }