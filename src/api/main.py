"""
FastAPI application for Video Content Moderation Plugin
"""
from fastapi import FastAPI, File, UploadFile, HTTPException, BackgroundTasks
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from typing import Optional, Dict, Any
import os
import tempfile
import uuid
import json
from loguru import logger

from src.config.settings import settings
from src.utils.video_processor import VideoProcessor
from src.utils.hls_processor import HLSProcessor
from src.models.nudenet_detector import NudeNetDetector

# Initialize FastAPI app
app = FastAPI(
    title=settings.APP_NAME,
    version=settings.VERSION,
    description="AI-powered video content moderation plugin"
)

# Global instances
video_processor = VideoProcessor()
hls_processor = HLSProcessor()
nudenet_detector = NudeNetDetector()

# Request/Response models
class ModerationRequest(BaseModel):
    video_path: str
    sensitivity_level: str = "moderate"
    video_id: Optional[str] = None

class ModerationResponse(BaseModel):
    video_id: str
    decision: str
    confidence: float
    violations: list
    reasoning: str
    processing_time: float

class ConfigRequest(BaseModel):
    sensitivity_levels: Optional[Dict[str, float]] = None
    nudenet_threshold: Optional[float] = None

class HLSRequest(BaseModel):
    m3u8_url: str
    sensitivity_level: str = "moderate"
    max_segments: int = 5
    stream_id: Optional[str] = None

# In-memory storage for demo (use database in production)
processing_results = {}

@app.get("/")
async def root():
    """Health check endpoint"""
    return {
        "message": "Video Content Moderation Plugin API",
        "version": settings.VERSION,
        "status": "running"
    }

@app.post(f"{settings.API_PREFIX}/analyze-video")
async def analyze_video(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    sensitivity_level: str = "moderate"
):
    """
    Upload and analyze video for content moderation
    
    Args:
        file: Video file upload
        sensitivity_level: Detection sensitivity (strict/moderate/lenient)
        
    Returns:
        Analysis job ID for tracking results
    """
    try:
        # Generate unique job ID
        job_id = str(uuid.uuid4())
        
        # Validate file format
        if not file.filename:
            raise HTTPException(status_code=400, detail="No filename provided")
            
        file_extension = os.path.splitext(file.filename)[1].lower().lstrip('.')
        if file_extension not in settings.SUPPORTED_FORMATS:
            raise HTTPException(
                status_code=400, 
                detail=f"Unsupported format. Supported: {settings.SUPPORTED_FORMATS}"
            )
        
        # Save uploaded file temporarily
        temp_dir = tempfile.mkdtemp()
        temp_file_path = os.path.join(temp_dir, f"{job_id}_{file.filename}")
        
        with open(temp_file_path, "wb") as buffer:
            content = await file.read()
            buffer.write(content)
        
        # Initialize processing status
        processing_results[job_id] = {
            "status": "queued",
            "video_id": job_id,
            "filename": file.filename,
            "sensitivity_level": sensitivity_level,
            "created_at": None
        }
        
        # Start background processing
        background_tasks.add_task(
            process_video_async, 
            job_id, 
            temp_file_path, 
            sensitivity_level
        )
        
        logger.info(f"Started processing job {job_id} for file {file.filename}")
        
        return {
            "job_id": job_id,
            "status": "queued",
            "message": "Video uploaded successfully. Processing started.",
            "filename": file.filename
        }
        
    except Exception as e:
        logger.error(f"Error in analyze_video: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post(f"{settings.API_PREFIX}/analyze-hls")
async def analyze_hls_stream(
    background_tasks: BackgroundTasks,
    hls_request: HLSRequest
):
    """
    Analyze HLS stream for content moderation
    
    Args:
        hls_request: HLS stream analysis request
        
    Returns:
        Analysis job ID for tracking results
    """
    try:
        # Generate unique job ID
        job_id = str(uuid.uuid4())
        
        # Validate HLS URL
        is_valid, error_msg = hls_processor.validate_hls_url(hls_request.m3u8_url)
        if not is_valid:
            raise HTTPException(status_code=400, detail=f"Invalid HLS URL: {error_msg}")
        
        # Initialize processing status
        processing_results[job_id] = {
            "status": "queued",
            "stream_id": hls_request.stream_id or job_id,
            "m3u8_url": hls_request.m3u8_url,
            "sensitivity_level": hls_request.sensitivity_level,
            "max_segments": hls_request.max_segments,
            "created_at": None
        }
        
        # Start background processing
        background_tasks.add_task(
            process_hls_async,
            job_id,
            hls_request.m3u8_url,
            hls_request.sensitivity_level,
            hls_request.max_segments
        )
        
        logger.info(f"Started HLS processing job {job_id} for stream {hls_request.m3u8_url}")
        
        return {
            "job_id": job_id,
            "status": "queued",
            "message": "HLS stream analysis started.",
            "m3u8_url": hls_request.m3u8_url
        }
        
    except Exception as e:
        logger.error(f"Error in analyze_hls_stream: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get(f"{settings.API_PREFIX}/results/{{job_id}}")
async def get_results(job_id: str):
    """
    Get analysis results for a specific job
    
    Args:
        job_id: Job ID returned from analyze-video endpoint
        
    Returns:
        Analysis results or status
    """
    if job_id not in processing_results:
        raise HTTPException(status_code=404, detail="Job ID not found")
    
    result = processing_results[job_id]
    
    if result["status"] == "processing":
        return {
            "job_id": job_id,
            "status": "processing",
            "message": "Analysis in progress..."
        }
    elif result["status"] == "completed":
        return result
    elif result["status"] == "error":
        return {
            "job_id": job_id,
            "status": "error",
            "error": result.get("error", "Unknown error occurred")
        }
    else:
        return result

@app.post(f"{settings.API_PREFIX}/config")
async def update_config(config: ConfigRequest):
    """
    Update plugin configuration
    
    Args:
        config: Configuration parameters to update
        
    Returns:
        Updated configuration
    """
    try:
        updated_settings = {}
        
        if config.sensitivity_levels:
            # Update sensitivity levels (would persist to database in production)
            updated_settings["sensitivity_levels"] = config.sensitivity_levels
            
        if config.nudenet_threshold:
            # Update NudeNet threshold
            updated_settings["nudenet_threshold"] = config.nudenet_threshold
            
        logger.info(f"Configuration updated: {updated_settings}")
        
        return {
            "message": "Configuration updated successfully",
            "updated_settings": updated_settings
        }
        
    except Exception as e:
        logger.error(f"Error updating config: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get(f"{settings.API_PREFIX}/metrics")
async def get_metrics():
    """
    Get processing metrics and statistics
    
    Returns:
        System metrics and processing statistics
    """
    try:
        total_jobs = len(processing_results)
        completed_jobs = len([r for r in processing_results.values() if r["status"] == "completed"])
        error_jobs = len([r for r in processing_results.values() if r["status"] == "error"])
        processing_jobs = len([r for r in processing_results.values() if r["status"] == "processing"])
        
        # Calculate approval/rejection rates
        decisions = [r.get("decision") for r in processing_results.values() if r.get("decision")]
        approved = len([d for d in decisions if d == "approve"])
        rejected = len([d for d in decisions if d == "reject"])
        
        metrics = {
            "total_videos_processed": total_jobs,
            "completed": completed_jobs,
            "processing": processing_jobs,
            "errors": error_jobs,
            "approval_rate": (approved / len(decisions) * 100) if decisions else 0,
            "rejection_rate": (rejected / len(decisions) * 100) if decisions else 0,
            "system_status": "healthy" if error_jobs < total_jobs * 0.1 else "degraded"
        }
        
        return metrics
        
    except Exception as e:
        logger.error(f"Error getting metrics: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

async def process_video_async(job_id: str, video_path: str, sensitivity_level: str):
    """
    Background task for processing video content moderation
    
    Args:
        job_id: Unique job identifier
        video_path: Path to uploaded video file
        sensitivity_level: Detection sensitivity level
    """
    try:
        # Update status to processing
        processing_results[job_id]["status"] = "processing"
        
        # Validate video file
        is_valid, error_msg = video_processor.validate_video_file(video_path)
        if not is_valid:
            processing_results[job_id].update({
                "status": "error",
                "error": error_msg
            })
            return
        
        # Get video info
        video_info = video_processor.get_video_info(video_path)
        
        # Extract frames
        frames_with_timestamps = video_processor.extract_frames_with_timestamps(video_path)
        frame_paths = [frame[0] for frame in frames_with_timestamps]
        
        if not frame_paths:
            processing_results[job_id].update({
                "status": "error",
                "error": "No frames could be extracted from video"
            })
            return
        
        # Analyze with NudeNet
        nudity_analysis = nudenet_detector.analyze_video_frames(
            frame_paths,
            nudenet_detector.get_sensitivity_threshold(sensitivity_level)
        )
        
        # Make moderation decision
        decision = "reject" if nudity_analysis["has_nudity"] else "approve"
        
        violations = []
        if nudity_analysis["has_nudity"]:
            violations.append({
                "type": "nudity",
                "confidence": nudity_analysis["max_confidence"],
                "categories": nudity_analysis["categories"],
                "timestamps": nudity_analysis["violation_timestamps"]
            })
        
        reasoning = f"Nudity detected with {nudity_analysis['max_confidence']:.2f} confidence" if nudity_analysis["has_nudity"] else "All checks passed"
        
        # Update results
        processing_results[job_id].update({
            "status": "completed",
            "decision": decision,
            "confidence": nudity_analysis["max_confidence"],
            "violations": violations,
            "reasoning": reasoning,
            "video_info": video_info,
            "frames_analyzed": nudity_analysis["total_frames_analyzed"],
            "violation_percentage": nudity_analysis["violation_percentage"]
        })
        
        # Cleanup
        for frame_path in frame_paths:
            try:
                if os.path.exists(frame_path):
                    os.remove(frame_path)
            except:
                pass
                
        if os.path.exists(video_path):
            os.remove(video_path)
            
        logger.info(f"Completed processing job {job_id}: {decision}")
        
    except Exception as e:
        error_msg = f"Processing error: {str(e)}"
        logger.error(f"Job {job_id} failed: {error_msg}")
        
        processing_results[job_id].update({
            "status": "error",
            "error": error_msg
        })

async def process_hls_async(job_id: str, m3u8_url: str, sensitivity_level: str, max_segments: int = 5):
    """
    Background task for processing HLS stream content moderation
    
    Args:
        job_id: Unique job identifier
        m3u8_url: HLS stream URL
        sensitivity_level: Detection sensitivity level
        max_segments: Maximum segments to process
    """
    try:
        # Update status to processing
        processing_results[job_id]["status"] = "processing"
        
        # Process HLS stream
        hls_result = hls_processor.process_hls_for_moderation(m3u8_url, max_segments)
        
        if not hls_result['success']:
            processing_results[job_id].update({
                "status": "error",
                "error": hls_result['error']
            })
            return
        
        # Analyze frames if any were extracted
        if hls_result['frames']:
            nudity_analysis = nudenet_detector.analyze_video_frames(
                hls_result['frames'],
                nudenet_detector.get_sensitivity_threshold(sensitivity_level)
            )
            
            # Make moderation decision
            decision = "reject" if nudity_analysis["has_nudity"] else "approve"
            
            violations = []
            if nudity_analysis["has_nudity"]:
                violations.append({
                    "type": "nudity",
                    "confidence": nudity_analysis["max_confidence"],
                    "categories": nudity_analysis["categories"],
                    "timestamps": nudity_analysis["violation_timestamps"],
                    "violation_percentage": nudity_analysis["violation_percentage"]
                })
            
            reasoning = f"Nudity detected in {nudity_analysis['violation_percentage']:.1f}% of frames with max confidence {nudity_analysis['max_confidence']:.2f}" if nudity_analysis["has_nudity"] else "All checks passed"
            
            # Update results
            processing_results[job_id].update({
                "status": "completed",
                "decision": decision,
                "confidence": nudity_analysis["max_confidence"],
                "violations": violations,
                "reasoning": reasoning,
                "stream_info": hls_result['stream_info'],
                "segments_processed": hls_result['segments_processed'],
                "frames_analyzed": nudity_analysis["total_frames_analyzed"],
                "violation_percentage": nudity_analysis["violation_percentage"]
            })
        else:
            processing_results[job_id].update({
                "status": "completed",
                "decision": "approve",
                "reasoning": "No frames extracted - stream may be empty or inaccessible",
                "segments_processed": hls_result.get('segments_processed', 0)
            })
        
        logger.info(f"Completed HLS processing job {job_id}: {processing_results[job_id]['decision']}")
        
    except Exception as e:
        error_msg = f"HLS processing error: {str(e)}"
        logger.error(f"Job {job_id} failed: {error_msg}")
        
        processing_results[job_id].update({
            "status": "error",
            "error": error_msg
        })

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "main:app",
        host=settings.API_HOST,
        port=settings.API_PORT,
        reload=settings.DEBUG
    )
