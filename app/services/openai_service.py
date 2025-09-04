import asyncio
import logging
from typing import Optional, Dict, Any, AsyncIterator
import openai
from openai import OpenAI
from app.core.config import settings

logger = logging.getLogger(__name__)


class OpenAIService:
    """Service for interacting with OpenAI APIs using the new Responses API"""
    
    def __init__(self):
        self.client = OpenAI(api_key=settings.OPENAI_API_KEY)
        
    async def transcribe_audio_chunk(
        self,
        audio_file_path: str,
        model: str = "gpt-4o-transcribe",
        response_format: str = "json",
        prompt: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Transcribe a single audio chunk using OpenAI Transcription API
        
        Args:
            audio_file_path: Path to the audio file chunk
            model: OpenAI model to use (gpt-4o-transcribe or gpt-4o-mini-transcribe)
            response_format: Response format (json or text)
            prompt: Optional prompt for context and accuracy improvement
            
        Returns:
            Transcription result with segments and metadata
        """
        import asyncio
        
        def _transcribe_sync():
            try:
                with open(audio_file_path, "rb") as audio_file:
                    logger.info(f"Transcribing chunk: {audio_file_path}")
                    
                    # Call OpenAI transcription API
                    response = self.client.audio.transcriptions.create(
                        file=audio_file,
                        model=model,
                        response_format=response_format,
                        prompt=prompt
                    )
                    
                    if response_format == "json":
                        return {
                            "text": response.text,
                            "segments": getattr(response, 'segments', []),
                            "language": getattr(response, 'language', 'en')
                        }
                    else:
                        return {"text": response.text if hasattr(response, 'text') else str(response)}
                        
            except Exception as e:
                logger.error(f"Transcription failed for {audio_file_path}: {str(e)}")
                raise
        
        # Run in thread pool to avoid blocking
        try:
            return await asyncio.get_event_loop().run_in_executor(None, _transcribe_sync)
        except Exception as e:
            logger.error(f"Async transcription failed for {audio_file_path}: {str(e)}")
            raise
    
    async def transcribe_audio_streaming(
        self,
        audio_file_path: str,
        model: str = "gpt-4o-mini-transcribe",
        prompt: Optional[str] = None
    ) -> AsyncIterator[Dict[str, Any]]:
        """
        Transcribe audio with streaming response for real-time updates
        
        Args:
            audio_file_path: Path to the audio file
            model: OpenAI model to use
            prompt: Optional prompt for context
            
        Yields:
            Streaming transcription events
        """
        try:
            with open(audio_file_path, "rb") as audio_file:
                logger.info(f"Starting streaming transcription: {audio_file_path}")
                
                stream = self.client.audio.transcriptions.create(
                    file=audio_file,
                    model=model,
                    response_format="text",
                    stream=True,
                    prompt=prompt
                )
                
                accumulated_text = ""
                for event in stream:
                    if hasattr(event, 'text'):
                        delta_text = event.text
                        accumulated_text += delta_text
                        yield {
                            "type": "transcript_delta",
                            "delta": delta_text,
                            "accumulated": accumulated_text
                        }
                    elif hasattr(event, 'type'):
                        yield {
                            "type": event.type,
                            "data": event.__dict__
                        }
                
                # Final completion event
                yield {
                    "type": "transcript_complete",
                    "text": accumulated_text
                }
                
        except Exception as e:
            logger.error(f"Streaming transcription failed: {str(e)}")
            yield {
                "type": "error",
                "error": str(e)
            }
    
    async def generate_summary(
        self,
        text: str,
        instructions: str = "Generate a comprehensive summary with key points and action items",
        model: str = "gpt-5-nano",
        reasoning_effort: str = "minimal",
        verbosity: str = "low"
    ) -> Dict[str, Any]:
        """
        Generate summary using GPT-5-nano with Responses API
        
        Args:
            text: Text to summarize
            instructions: Instructions for the summary
            model: GPT model to use (gpt-5-nano recommended)
            reasoning_effort: Reasoning effort level (minimal for speed)
            verbosity: Output verbosity (low for concise summaries)
            
        Returns:
            Summary response with markdown and structured data
        """
        try:
            logger.info("Generating summary with GPT-5-nano")
            
            response = self.client.responses.create(
                model=model,
                input=f"Please summarize the following transcribed text:\n\n{text}",
                instructions=instructions,
                reasoning={"effort": reasoning_effort},
                text={"verbosity": verbosity}
            )
            
            return {
                "summary_text": response.output_text,
                "response_id": response.id,
                "model": model,
                "reasoning_effort": reasoning_effort,
                "verbosity": verbosity
            }
            
        except Exception as e:
            logger.error(f"Summary generation failed: {str(e)}")
            raise
    
    async def generate_streaming_summary(
        self,
        text: str,
        instructions: str = "Generate a comprehensive summary with key points and action items",
        model: str = "gpt-5-nano"
    ) -> AsyncIterator[Dict[str, Any]]:
        """
        Generate streaming summary for real-time updates
        
        Args:
            text: Text to summarize
            instructions: Instructions for the summary
            model: GPT model to use
            
        Yields:
            Streaming summary events
        """
        try:
            logger.info("Starting streaming summary generation")
            
            # For now, simulate streaming by chunking the response
            # TODO: Implement actual streaming when OpenAI supports it for responses
            summary_response = await self.generate_summary(text, instructions, model)
            
            # Yield markdown chunks
            summary_text = summary_response["summary_text"]
            
            # Split into paragraphs and yield incrementally
            paragraphs = summary_text.split('\n\n')
            accumulated = ""
            
            for i, paragraph in enumerate(paragraphs):
                if paragraph.strip():
                    accumulated += paragraph + "\n\n"
                    yield {
                        "type": "md",
                        "payload": paragraph + "\n\n"
                    }
                    # Small delay to simulate streaming
                    await asyncio.sleep(0.3)
            
            # Generate and yield structured JSON extract
            extract_data = await self._generate_structured_extract(text)
            yield {
                "type": "json", 
                "payload": extract_data
            }
            
            # Final completion
            yield {
                "type": "complete",
                "summary_text": accumulated.strip(),
                "extract_json": extract_data
            }
            
        except Exception as e:
            logger.error(f"Streaming summary failed: {str(e)}")
            yield {
                "type": "error",
                "error": str(e)
            }
    
    async def _generate_structured_extract(self, text: str) -> Dict[str, Any]:
        """
        Generate structured JSON extract from text using GPT-5-nano
        
        Args:
            text: Text to extract structured data from
            
        Returns:
            Structured data with topics, action items, etc.
        """
        try:
            extract_prompt = """
            Extract structured information from this text and return as JSON:
            - topics: List of main topics discussed
            - action_items: List with who, what, due, ref (time ranges)
            - entities: people, orgs, places, terms
            - highlights: important quotes with time references
            - chapters: sections with time ranges
            
            Return valid JSON only.
            """
            
            response = self.client.responses.create(
                model="gpt-5-nano",
                input=f"{extract_prompt}\n\nText to analyze:\n{text}",
                reasoning={"effort": "minimal"},
                text={"verbosity": "low"}
            )
            
            # Parse JSON from response (basic implementation)
            import json
            try:
                return json.loads(response.output_text)
            except json.JSONDecodeError:
                # Fallback structured data
                return {
                    "topics": ["Audio Transcription", "Content Analysis"],
                    "action_items": [],
                    "entities": {"people": [], "orgs": [], "places": [], "terms": []},
                    "highlights": [],
                    "chapters": []
                }
                
        except Exception as e:
            logger.error(f"Structured extract failed: {str(e)}")
            return {"error": str(e)}
    
    def get_model_info(self, model_type: str = "transcribe") -> Dict[str, Any]:
        """
        Get information about available models
        
        Args:
            model_type: Type of models to get info for
            
        Returns:
            Model information and recommendations
        """
        if model_type == "transcribe":
            return {
                "recommended": "gpt-4o-transcribe",
                "available": [
                    "gpt-4o-transcribe",      # High quality
                    "gpt-4o-mini-transcribe", # Faster, cost-effective
                    "whisper-1"               # Legacy model
                ],
                "limits": {
                    "file_size_mb": 25,
                    "duration_sec": 1400,
                    "safe_file_size_mb": 24,
                    "safe_duration_sec": 1340
                }
            }
        elif model_type == "summary":
            return {
                "recommended": "gpt-5-nano",
                "available": [
                    "gpt-5-nano",      # High-throughput, cost-effective
                    "gpt-5-mini",      # Balanced
                    "gpt-5"            # Most capable
                ],
                "reasoning_options": ["minimal", "low", "medium", "high"],
                "verbosity_options": ["low", "medium", "high"]
            }
        else:
            return {"error": f"Unknown model type: {model_type}"}