import asyncio
import uuid
import json
import logging
from typing import Dict, List
from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.core.database import get_db
from app.services.storage import DatabaseStorageService
from app.services.openai_service import OpenAIService
from app.services.audio_processing import AudioProcessingService
from app.models.transcriptions import Transcription

logger = logging.getLogger(__name__)
router = APIRouter()

# In-memory job storage (in production, use Redis or database)
active_jobs: Dict[str, dict] = {}

class TranscriptionRequest(BaseModel):
    audio_id: str

class TranscriptionResponse(BaseModel):
    job_id: str

@router.post("/chunked", response_model=TranscriptionResponse)
async def start_chunked_transcription(
    request: TranscriptionRequest,
    db: AsyncSession = Depends(get_db)
):
    """Start real chunked transcription job with OpenAI"""
    
    try:
        storage = DatabaseStorageService(db)
        audio_id = uuid.UUID(request.audio_id)
        
        # Get audio file
        audio_file = await storage.get_audio_file(audio_id)
        if not audio_file:
            raise HTTPException(status_code=404, detail="Audio file not found")
        
        if not audio_file.duration_sec:
            raise HTTPException(status_code=400, detail="Audio file must be analyzed first")
        
        # Generate job ID
        job_id = str(uuid.uuid4())
        
        # Initialize services
        openai_service = OpenAIService()
        audio_service = AudioProcessingService()
        
        # Store job info
        active_jobs[job_id] = {
            "audio_id": str(audio_id),
            "status": "started",
            "progress": 0,
            "current_step": "initializing",
            "openai_service": openai_service,
            "audio_service": audio_service,
            "storage_service": storage
        }
        
        logger.info(f"Started transcription job {job_id} for audio {audio_id}")
        return TranscriptionResponse(job_id=job_id)
        
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid audio ID format")
    except Exception as e:
        logger.error(f"Failed to start transcription: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to start transcription: {str(e)}")

@router.get("/progress")
async def transcription_progress(
    request: Request,
    job_id: str,
    db: AsyncSession = Depends(get_db)
):
    """SSE endpoint for real transcription progress with OpenAI"""
    
    if job_id not in active_jobs:
        raise HTTPException(status_code=404, detail="Job not found")
    
    async def event_stream():
        job = active_jobs[job_id]
        temp_files_to_cleanup = []
        
        try:
            logger.info(f"Starting SSE stream for job {job_id}")
            
            # Get services from job
            openai_service = job["openai_service"]
            audio_service = job["audio_service"]
            storage_service = job["storage_service"]
            
            audio_id = uuid.UUID(job["audio_id"])
            
            # Send initial status
            logger.info(f"Sending initial event for job {job_id}")
            yield f"data: {json.dumps({'event': 'started', 'job_id': job_id})}\n\n"
            
            # Step 1: Get audio file and create temporary file
            job["current_step"] = "preparing"
            yield f"data: {json.dumps({'event': 'preparing', 'message': 'Preparing audio file for processing...'})}\n\n"
            
            # Step 1: Create temporary file from stored audio data
            logger.info("Creating temporary audio file")
            temp_audio_path = await storage_service.create_temp_file(audio_id, "original")
            if not temp_audio_path:
                raise ValueError("Could not create temporary audio file")
            
            temp_files_to_cleanup.append(temp_audio_path)
            job["progress"] = 10
            
            yield f"data: {json.dumps({'event': 'processing', 'message': 'Created temporary audio file', 'progress': 10})}\n\n"
            await asyncio.sleep(0.5)
            
            # Step 2: Process audio (convert + chunk if needed)
            logger.info("Processing audio for transcription")
            job["current_step"] = "processing"
            yield f"data: {json.dumps({'event': 'processing', 'message': 'Processing audio...', 'progress': 20})}\n\n"
            
            processing_result = await audio_service.process_audio_for_transcription(temp_audio_path)
            chunks_info = processing_result["chunks"]
            
            # Add processed files to cleanup
            temp_files_to_cleanup.append(processing_result["converted_path"])
            for chunk in chunks_info:
                if chunk.get("file_path"):
                    temp_files_to_cleanup.append(chunk["file_path"])
            
            job["progress"] = 30
            yield f"data: {json.dumps({'event': 'processing', 'message': f'Created {len(chunks_info)} chunks for transcription', 'progress': 30})}\n\n"
            await asyncio.sleep(0.5)
            
            # Step 3: Transcribe chunks
            logger.info(f"Starting transcription of {len(chunks_info)} chunks")
            job["current_step"] = "transcribing"
            
            chunk_results = []
            total_chunks = len(chunks_info)
            
            for i, chunk_info in enumerate(chunks_info):
                if chunk_info["status"] != "created":
                    logger.warning(f"Skipping failed chunk {i}")
                    chunk_results.append({"error": chunk_info.get("error", "Chunk creation failed")})
                    continue
                
                try:
                    chunk_path = chunk_info["file_path"]
                    duration = chunk_info["duration"]
                    
                    logger.info(f"Transcribing chunk {i+1}/{total_chunks}")
                    
                    # Calculate progress (30% to 80% for transcription)
                    progress = 30 + int((i / total_chunks) * 50)
                    yield f"data: {json.dumps({'event': 'chunk_started', 'chunk_index': i, 'seconds': duration, 'progress': progress})}\n\n"
                    
                    # Transcribe chunk
                    chunk_result = await openai_service.transcribe_audio_chunk(
                        audio_file_path=chunk_path,
                        model="gpt-4o-transcribe",
                        response_format="json"
                    )
                    
                    chunk_results.append(chunk_result)
                    
                    # Update progress
                    progress = 30 + int(((i + 1) / total_chunks) * 50)
                    text_preview = chunk_result.get('text', '')[:100]
                    yield f"data: {json.dumps({'event': 'chunk_done', 'chunk_index': i, 'progress': progress, 'text_preview': text_preview})}\n\n"
                    
                    logger.info(f"Chunk {i+1} completed: {len(text_preview)} chars")
                    await asyncio.sleep(0.2)
                    
                except Exception as e:
                    logger.error(f"Chunk {i+1} transcription failed: {str(e)}")
                    chunk_results.append({"error": str(e)})
                    yield f"data: {json.dumps({'event': 'chunk_error', 'chunk_index': i, 'error': str(e)})}\n\n"
            
            # Step 4: Merge chunk results
            logger.info("Merging transcription chunks")
            job["current_step"] = "merging"
            job["progress"] = 85
            yield f"data: {json.dumps({'event': 'merge_started', 'message': 'Merging transcription segments...', 'progress': 85})}\n\n"
            
            # Calculate chunk time ranges for merging
            chunk_ranges = audio_service.calculate_chunk_ranges(processing_result["converted_analysis"]["duration_sec"])
            
            merged_result = await audio_service.merge_transcription_segments(chunk_results, chunk_ranges)
            
            job["progress"] = 90
            yield f"data: {json.dumps({'event': 'merge_done', 'message': 'Transcription merged successfully', 'progress': 90})}\n\n"
            
            logger.info(f"Merged transcription: {len(merged_result.get('text', ''))} characters, {len(merged_result.get('segments', []))} segments")
            
            # Step 3: Save to database
            job["current_step"] = "saving"
            job["progress"] = 90
            
            yield f"data: {json.dumps({'event': 'merge_started', 'message': 'Saving transcription...', 'progress': 90})}\n\n"
            await asyncio.sleep(0.5)
            
            transcription = Transcription(
                audio_id=audio_id,
                model="gpt-4o-transcribe",
                language="en",  # TODO: Detect language from OpenAI response
                text=merged_result["text"],
                tokens=len(merged_result["text"].split()) if merged_result["text"] else 0,
                segments=merged_result["segments"]
            )
            
            db.add(transcription)
            await db.commit()
            await db.refresh(transcription)
            
            job["transcription_id"] = str(transcription.id)
            job["progress"] = 95
            
            yield f"data: {json.dumps({'event': 'merge_done', 'transcription_id': str(transcription.id), 'progress': 95})}\n\n"
            await asyncio.sleep(0.5)
            
            # Step 5: Complete
            job["status"] = "completed"
            job["progress"] = 100
            job["current_step"] = "completed"
            
            logger.info(f"Transcription job {job_id} completed successfully")
            yield f"data: {json.dumps({'event': 'complete', 'transcription_id': str(transcription.id), 'progress': 100, 'text_preview': merged_result.get('text', '')[:200]})}\n\n"
            
        except Exception as e:
            logger.error(f"Transcription job {job_id} failed: {str(e)}")
            job["status"] = "failed"
            job["error"] = str(e)
            yield f"data: {json.dumps({'event': 'error', 'message': str(e), 'step': job.get('current_step', 'unknown')})}\n\n"
            
        finally:
            # Clean up temporary files
            if temp_files_to_cleanup:
                audio_service.cleanup_temp_files(temp_files_to_cleanup)
                logger.info(f"Cleaned up {len(temp_files_to_cleanup)} temporary files")
            
            # Clean up job after a delay
            asyncio.create_task(_cleanup_job_after_delay(job_id, delay_seconds=300))  # 5 minutes
    
    return StreamingResponse(
        event_stream(),
        media_type="text/plain",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "Content-Type": "text/event-stream",
        }
    )

def _generate_context_prompt(previous_results: List[Dict], chunk_index: int) -> str:
    """
    Generate context prompt for better transcription accuracy
    
    Args:
        previous_results: Previous transcription results for context
        chunk_index: Current chunk index
        
    Returns:
        Context prompt for OpenAI
    """
    if chunk_index == 0 or not previous_results:
        return "High quality audio transcription. Include proper punctuation and capitalization."
    
    # Use the last transcription result for context
    last_result = previous_results[-1]
    last_text = last_result.get("text", "").strip()
    
    if last_text:
        # Get last few words for context
        words = last_text.split()
        context_words = " ".join(words[-10:]) if len(words) > 10 else last_text
        return f"Continue transcribing. Previous context: ...{context_words}"
    
    return "Continue transcribing audio with proper punctuation and capitalization."

async def _cleanup_job_after_delay(job_id: str, delay_seconds: int = 300):
    """Clean up job from memory after delay"""
    await asyncio.sleep(delay_seconds)
    if job_id in active_jobs:
        del active_jobs[job_id]
        logger.debug(f"Cleaned up job {job_id} from memory")

@router.get("/job/{job_id}")
async def get_job_status(job_id: str):
    """Get current job status"""
    if job_id not in active_jobs:
        raise HTTPException(status_code=404, detail="Job not found")
    
    job = active_jobs[job_id]
    return {
        "job_id": job_id,
        "status": job.get("status", "unknown"),
        "progress": job.get("progress", 0),
        "current_step": job.get("current_step", "unknown"),
        "transcription_id": job.get("transcription_id"),
        "chunk_count": len(job.get("chunks", [])),
        "error": job.get("error")
    }

@router.delete("/job/{job_id}")
async def cancel_job(job_id: str):
    """Cancel a running transcription job"""
    if job_id not in active_jobs:
        raise HTTPException(status_code=404, detail="Job not found")
    
    job = active_jobs[job_id]
    job["status"] = "cancelled"
    
    # Cleanup will happen automatically
    return {"message": f"Job {job_id} cancelled"}

@router.get("/transcription/{transcription_id}")
async def get_transcription(
    transcription_id: str,
    db: AsyncSession = Depends(get_db)
):
    """Get transcription by ID for results page"""
    try:
        result = await db.execute(
            select(Transcription).where(Transcription.id == uuid.UUID(transcription_id))
        )
        transcription = result.scalar_one_or_none()
        
        if not transcription:
            raise HTTPException(status_code=404, detail="Transcription not found")
        
        return {
            "id": str(transcription.id),
            "audio_id": str(transcription.audio_id),
            "model": transcription.model,
            "language": transcription.language,
            "text": transcription.text,
            "tokens": transcription.tokens,
            "segments": transcription.segments,
            "created_at": transcription.created_at.isoformat()
        }
        
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid transcription ID format")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get transcription: {str(e)}")

@router.get("/")
async def transcribe_root():
    return {
        "message": "Real OpenAI transcription endpoints",
        "models": {
            "primary": "gpt-4o-transcribe",
            "fallback": "gpt-4o-mini-transcribe"
        },
        "features": [
            "Smart audio chunking (<24MB, <1340s)",
            "Context-aware transcription",
            "Real-time SSE progress updates",
            "Automatic segment merging",
            "Temporary file cleanup"
        ]
    }