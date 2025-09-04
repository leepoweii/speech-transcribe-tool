import asyncio
import os
import subprocess
import tempfile
import logging
from typing import List, Tuple, Optional, Dict, Any
from pathlib import Path
import uuid

logger = logging.getLogger(__name__)


class AudioProcessingService:
    """Service for audio processing, chunking, and format conversion"""
    
    # Safe limits (below OpenAI API hard limits)
    MAX_CHUNK_SIZE_MB = 24  # Below 25MB API limit
    MAX_CHUNK_DURATION_SEC = 1340  # Below 1400sec API limit
    CHUNK_OVERLAP_SEC = 2  # Overlap between chunks for context
    
    def __init__(self, temp_dir: Optional[str] = None):
        self.temp_dir = temp_dir or tempfile.gettempdir()
        
    async def analyze_audio_file(self, file_path: str) -> Dict[str, Any]:
        """
        Analyze audio file with ffprobe to get metadata
        
        Args:
            file_path: Path to audio file
            
        Returns:
            Audio metadata including duration, format, size, etc.
        """
        try:
            # Get file info with ffprobe
            cmd = [
                "ffprobe", "-v", "quiet", "-print_format", "json",
                "-show_format", "-show_streams", file_path
            ]
            
            # Run ffprobe asynchronously
            import asyncio
            process = await asyncio.create_subprocess_exec(
                *cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )
            stdout, stderr = await process.communicate()
            
            if process.returncode != 0:
                raise subprocess.CalledProcessError(process.returncode, cmd, stderr.decode())
            
            import json
            probe_data = json.loads(stdout.decode())
            
            # Extract relevant information
            format_info = probe_data.get("format", {})
            streams = probe_data.get("streams", [])
            audio_stream = next((s for s in streams if s.get("codec_type") == "audio"), {})
            
            duration = float(format_info.get("duration", 0))
            size_bytes = int(format_info.get("size", 0))
            size_mb = size_bytes / (1024 * 1024)
            
            sample_rate = int(audio_stream.get("sample_rate", 0))
            channels = int(audio_stream.get("channels", 0))
            
            # Calculate quality score (simplified)
            quality_score = self._calculate_quality_score(
                sample_rate, channels, duration, size_bytes
            )
            
            analysis = {
                "duration_sec": duration,
                "size_bytes": size_bytes,
                "size_mb": round(size_mb, 2),
                "sample_rate": sample_rate,
                "channels": channels,
                "format": format_info.get("format_name", "unknown"),
                "codec": audio_stream.get("codec_name", "unknown"),
                "bit_rate": int(audio_stream.get("bit_rate", 0)),
                "quality_score": quality_score,
                "needs_chunking": duration > self.MAX_CHUNK_DURATION_SEC or size_mb > self.MAX_CHUNK_SIZE_MB,
                "estimated_chunks": self._estimate_chunk_count(duration, size_mb)
            }
            
            logger.info(f"Audio analysis complete: {duration:.1f}s, {size_mb:.1f}MB, quality: {quality_score}")
            return analysis
            
        except subprocess.CalledProcessError as e:
            logger.error(f"ffprobe failed: {e}")
            raise ValueError(f"Could not analyze audio file: {e}")
        except Exception as e:
            logger.error(f"Audio analysis failed: {e}")
            raise
    
    def _calculate_quality_score(
        self, 
        sample_rate: int, 
        channels: int, 
        duration: float, 
        size_bytes: int
    ) -> float:
        """
        Calculate a simple quality score (0-10) based on audio properties
        
        Args:
            sample_rate: Audio sample rate in Hz
            channels: Number of audio channels
            duration: Duration in seconds
            size_bytes: File size in bytes
            
        Returns:
            Quality score from 0 to 10
        """
        if duration <= 0:
            return 0.0
        
        # Calculate average bitrate
        bitrate = (size_bytes * 8) / duration  # bits per second
        
        # Score factors
        sample_rate_score = min(sample_rate / 48000, 1.0) * 3  # Up to 3 points for sample rate
        channel_score = min(channels / 2, 1.0) * 2  # Up to 2 points for channels
        bitrate_score = min(bitrate / 320000, 1.0) * 5  # Up to 5 points for bitrate
        
        total_score = sample_rate_score + channel_score + bitrate_score
        return round(min(total_score, 10.0), 1)
    
    def _estimate_chunk_count(self, duration: float, size_mb: float) -> int:
        """
        Estimate how many chunks will be needed
        
        Args:
            duration: Audio duration in seconds
            size_mb: File size in MB
            
        Returns:
            Estimated number of chunks
        """
        duration_chunks = max(1, int((duration + self.MAX_CHUNK_DURATION_SEC - 1) // self.MAX_CHUNK_DURATION_SEC))
        size_chunks = max(1, int((size_mb + self.MAX_CHUNK_SIZE_MB - 1) // self.MAX_CHUNK_SIZE_MB))
        return max(duration_chunks, size_chunks)
    
    async def convert_to_wav(self, input_path: str, output_path: str) -> Dict[str, Any]:
        """
        Convert audio file to WAV format (16kHz mono) for optimal transcription
        
        Args:
            input_path: Input audio file path
            output_path: Output WAV file path
            
        Returns:
            Conversion result with metadata
        """
        try:
            # Convert to WAV 16kHz mono
            cmd = [
                "ffmpeg", "-i", input_path,
                "-ac", "1",  # Mono
                "-ar", "16000",  # 16kHz sample rate
                "-c:a", "pcm_s16le",  # 16-bit PCM
                "-y",  # Overwrite output file
                output_path
            ]
            
            logger.info(f"Converting to WAV: {input_path} -> {output_path}")
            
            # Run ffmpeg asynchronously
            process = await asyncio.create_subprocess_exec(
                *cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )
            stdout, stderr = await process.communicate()
            
            if process.returncode != 0:
                raise subprocess.CalledProcessError(process.returncode, cmd, stderr.decode())
            
            conversion_log = stderr.decode()
            
            # Get converted file info
            converted_analysis = await self.analyze_audio_file(output_path)
            
            return {
                "success": True,
                "output_path": output_path,
                "converted_analysis": converted_analysis,
                "conversion_log": conversion_log
            }
            
        except subprocess.CalledProcessError as e:
            logger.error(f"Audio conversion failed: {e}")
            raise ValueError(f"Could not convert audio file: {e}")
    
    def calculate_chunk_ranges(self, duration: float) -> List[Tuple[float, float]]:
        """
        Calculate optimal chunk time ranges with overlap
        
        Args:
            duration: Total audio duration in seconds
            
        Returns:
            List of (start_time, end_time) tuples for each chunk
        """
        if duration <= self.MAX_CHUNK_DURATION_SEC:
            return [(0, duration)]
        
        chunks = []
        start = 0
        
        while start < duration:
            end = min(start + self.MAX_CHUNK_DURATION_SEC, duration)
            chunks.append((start, end))
            
            # Move start position forward, accounting for overlap
            if end < duration:  # Not the last chunk
                start += self.MAX_CHUNK_DURATION_SEC - self.CHUNK_OVERLAP_SEC
            else:
                break
                
        logger.info(f"Calculated {len(chunks)} chunks for {duration:.1f}s audio")
        return chunks
    
    async def create_audio_chunks(
        self, 
        input_path: str, 
        chunk_ranges: List[Tuple[float, float]]
    ) -> List[Dict[str, Any]]:
        """
        Create audio chunk files from the input file
        
        Args:
            input_path: Input audio file path
            chunk_ranges: List of (start, end) time ranges
            
        Returns:
            List of chunk information dictionaries
        """
        chunks = []
        
        for i, (start_time, end_time) in enumerate(chunk_ranges):
            # Initialize chunk_info first
            chunk_id = str(uuid.uuid4())
            chunk_filename = f"chunk_{i:03d}_{chunk_id}.mp3"
            chunk_path = os.path.join(self.temp_dir, chunk_filename)
            
            chunk_info = {
                "index": i,
                "chunk_id": chunk_id,
                "file_path": chunk_path,
                "start_time": start_time,
                "end_time": end_time,
                "duration": end_time - start_time,
                "status": "creating"
            }
            
            try:
                # Extract chunk with ffmpeg (use MP3 encoding for smaller file size)
                duration = end_time - start_time
                cmd = [
                    "ffmpeg", "-i", input_path,
                    "-ss", str(start_time),
                    "-t", str(duration),
                    "-ac", "1",  # Mono
                    "-ar", "16000",  # 16kHz sample rate
                    "-b:a", "64k",  # Low bitrate for size control
                    "-y",
                    chunk_path
                ]
                
                logger.info(f"Creating chunk {i}: {start_time:.1f}s - {end_time:.1f}s using command: {' '.join(cmd)}")
                
                # Run ffmpeg asynchronously
                process = await asyncio.create_subprocess_exec(
                    *cmd,
                    stdout=asyncio.subprocess.PIPE,
                    stderr=asyncio.subprocess.PIPE
                )
                stdout, stderr = await process.communicate()
                
                if process.returncode != 0:
                    raise subprocess.CalledProcessError(process.returncode, cmd, stderr.decode())
                
                # Analyze chunk
                logger.info(f"Analyzing created chunk {i} at {chunk_path}")
                chunk_analysis = await self.analyze_audio_file(chunk_path)
                logger.info(f"Chunk {i} analysis: {chunk_analysis['size_mb']:.1f}MB, {chunk_analysis['duration_sec']:.1f}s, {chunk_analysis['sample_rate']}Hz, {chunk_analysis['channels']} channels")
                
                # Update chunk_info with analysis results
                chunk_info.update({
                    "size_bytes": chunk_analysis["size_bytes"],
                    "size_mb": chunk_analysis["size_mb"],
                    "status": "created"
                })
                
                chunks.append(chunk_info)
                
                # Verify chunk is within safe limits
                if chunk_analysis["size_mb"] > self.MAX_CHUNK_SIZE_MB:
                    logger.error(f"Chunk {i} size ({chunk_analysis['size_mb']:.1f}MB) exceeds limit")
                    chunk_info["status"] = "failed"
                    chunk_info["error"] = f"Chunk size {chunk_analysis['size_mb']:.1f}MB exceeds {self.MAX_CHUNK_SIZE_MB}MB limit"
                else:
                    logger.info(f"Chunk {i} created successfully: {chunk_analysis['size_mb']:.1f}MB, {chunk_info['duration']:.1f}s")
                
                chunks.append(chunk_info)
                
            except subprocess.CalledProcessError as e:
                logger.error(f"Chunk creation failed for chunk {i}: {e}")
                chunk_info.update({
                    "error": str(e),
                    "status": "failed"
                })
                chunks.append(chunk_info)
        
        logger.info(f"Created {len([c for c in chunks if c['status'] == 'created'])} chunks successfully")
        return chunks
    
    async def process_audio_for_transcription(
        self, 
        input_path: str
    ) -> Dict[str, Any]:
        """
        Complete audio processing pipeline for transcription
        
        Args:
            input_path: Input audio file path
            
        Returns:
            Processing result with chunks and metadata
        """
        try:
            # 1. Analyze original file
            logger.info("Starting audio processing pipeline")
            original_analysis = await self.analyze_audio_file(input_path)
            
            # 2. Convert to optimal format (WAV 16kHz mono)
            wav_filename = f"converted_{uuid.uuid4()}.wav"
            wav_path = os.path.join(self.temp_dir, wav_filename)
            conversion_result = await self.convert_to_wav(input_path, wav_path)
            
            # 3. Calculate chunks if needed
            duration = conversion_result["converted_analysis"]["duration_sec"]
            chunk_ranges = self.calculate_chunk_ranges(duration)
            
            # 4. Create chunks
            chunks = await self.create_audio_chunks(wav_path, chunk_ranges)
            
            result = {
                "success": True,
                "original_analysis": original_analysis,
                "converted_path": wav_path,
                "converted_analysis": conversion_result["converted_analysis"],
                "chunk_count": len(chunks),
                "chunks": chunks,
                "processing_metadata": {
                    "max_chunk_size_mb": self.MAX_CHUNK_SIZE_MB,
                    "max_chunk_duration_sec": self.MAX_CHUNK_DURATION_SEC,
                    "overlap_sec": self.CHUNK_OVERLAP_SEC
                }
            }
            
            logger.info(f"Audio processing complete: {len(chunks)} chunks created")
            return result
            
        except Exception as e:
            logger.error(f"Audio processing pipeline failed: {e}")
            raise
    
    def cleanup_temp_files(self, file_paths: List[str]):
        """
        Clean up temporary files
        
        Args:
            file_paths: List of file paths to clean up
        """
        for file_path in file_paths:
            try:
                if os.path.exists(file_path):
                    os.remove(file_path)
                    logger.debug(f"Cleaned up temp file: {file_path}")
            except OSError as e:
                logger.warning(f"Could not clean up temp file {file_path}: {e}")
    
    async def merge_transcription_segments(
        self, 
        chunk_results: List[Dict[str, Any]], 
        chunk_ranges: List[Tuple[float, float]]
    ) -> Dict[str, Any]:
        """
        Merge transcription results from multiple chunks
        
        Args:
            chunk_results: List of transcription results from each chunk
            chunk_ranges: Original chunk time ranges
            
        Returns:
            Merged transcription with adjusted timestamps
        """
        merged_text = ""
        merged_segments = []
        
        for i, (chunk_result, (start_time, end_time)) in enumerate(zip(chunk_results, chunk_ranges)):
            if "error" in chunk_result:
                logger.warning(f"Skipping failed chunk {i}: {chunk_result['error']}")
                continue
                
            chunk_text = chunk_result.get("text", "")
            chunk_segments = chunk_result.get("segments", [])
            
            # Add chunk text
            if merged_text and chunk_text:
                merged_text += " " + chunk_text
            elif chunk_text:
                merged_text = chunk_text
            
            # Adjust segment timestamps and add to merged segments
            for segment in chunk_segments:
                adjusted_segment = segment.copy()
                # Adjust timestamps by adding chunk start time
                if "start" in adjusted_segment:
                    adjusted_segment["start"] += start_time
                if "end" in adjusted_segment:
                    adjusted_segment["end"] += start_time
                    
                merged_segments.append(adjusted_segment)
        
        # Remove duplicate segments at chunk boundaries (basic deduplication)
        if len(merged_segments) > 1:
            merged_segments = self._deduplicate_segments(merged_segments)
        
        return {
            "text": merged_text,
            "segments": merged_segments,
            "chunk_count": len(chunk_results),
            "successful_chunks": len([r for r in chunk_results if "error" not in r])
        }
    
    def _deduplicate_segments(self, segments: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Remove duplicate segments that may occur at chunk boundaries
        
        Args:
            segments: List of transcription segments
            
        Returns:
            Deduplicated segments
        """
        if not segments:
            return segments
        
        deduplicated = [segments[0]]
        
        for segment in segments[1:]:
            last_segment = deduplicated[-1]
            
            # Check for potential duplicates based on text similarity and timing
            if self._segments_similar(last_segment, segment):
                # Skip this segment as it's likely a duplicate
                logger.debug(f"Skipping duplicate segment: {segment.get('text', '')[:50]}...")
                continue
            
            deduplicated.append(segment)
        
        return deduplicated
    
    def _segments_similar(self, seg1: Dict[str, Any], seg2: Dict[str, Any]) -> bool:
        """
        Check if two segments are similar (potential duplicates)
        
        Args:
            seg1: First segment
            seg2: Second segment
            
        Returns:
            True if segments are likely duplicates
        """
        text1 = seg1.get("text", "").strip().lower()
        text2 = seg2.get("text", "").strip().lower()
        
        if not text1 or not text2:
            return False
        
        # Simple similarity check - could be improved with edit distance
        if text1 == text2:
            return True
        
        # Check if one is contained in the other (partial overlap)
        if len(text1) > 20 and len(text2) > 20:
            if text1 in text2 or text2 in text1:
                return True
        
        return False