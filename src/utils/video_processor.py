"""
Video processing utilities for frame extraction and format handling
"""
import cv2
import os
import tempfile
from typing import List, Tuple, Optional
import ffmpeg
from loguru import logger
from src.config.settings import settings

class VideoProcessor:
    """Handles video processing operations like frame extraction and format conversion"""
    
    def __init__(self):
        self.supported_formats = settings.SUPPORTED_FORMATS
        self.frame_rate = settings.FRAME_EXTRACTION_RATE
        
    def extract_frames(self, video_path: str, output_dir: Optional[str] = None) -> List[str]:
        """
        Extract frames from video at specified rate
        
        Args:
            video_path: Path to input video file
            output_dir: Directory to save extracted frames (optional)
            
        Returns:
            List of frame file paths
        """
        if not self.is_supported_format(video_path):
            raise ValueError(f"Unsupported video format: {video_path}")
            
        if output_dir is None:
            output_dir = tempfile.mkdtemp()
            
        os.makedirs(output_dir, exist_ok=True)
        
        frame_paths = []
        
        try:
            # Open video file
            cap = cv2.VideoCapture(video_path)
            
            if not cap.isOpened():
                raise ValueError(f"Could not open video file: {video_path}")
                
            fps = cap.get(cv2.CAP_PROP_FPS)
            frame_interval = int(fps / self.frame_rate) if fps > 0 else 30
            
            frame_count = 0
            saved_count = 0
            
            while True:
                ret, frame = cap.read()
                
                if not ret:
                    break
                    
                # Save frame at specified interval
                if frame_count % frame_interval == 0:
                    timestamp = frame_count / fps if fps > 0 else saved_count
                    frame_filename = f"frame_{saved_count:06d}_{timestamp:.2f}s.jpg"
                    frame_path = os.path.join(output_dir, frame_filename)
                    
                    cv2.imwrite(frame_path, frame)
                    frame_paths.append(frame_path)
                    saved_count += 1
                    
                frame_count += 1
                
            cap.release()
            logger.info(f"Extracted {len(frame_paths)} frames from {video_path}")
            
        except Exception as e:
            logger.error(f"Error extracting frames from {video_path}: {str(e)}")
            raise
            
        return frame_paths
    
    def get_video_info(self, video_path: str) -> dict:
        """
        Get video metadata information
        
        Args:
            video_path: Path to video file
            
        Returns:
            Dictionary containing video metadata
        """
        try:
            probe = ffmpeg.probe(video_path)
            video_stream = next((stream for stream in probe['streams'] 
                               if stream['codec_type'] == 'video'), None)
            
            if video_stream is None:
                raise ValueError("No video stream found")
                
            info = {
                'duration': float(probe['format']['duration']),
                'width': int(video_stream['width']),
                'height': int(video_stream['height']),
                'fps': eval(video_stream['r_frame_rate']),
                'codec': video_stream['codec_name'],
                'format': probe['format']['format_name'],
                'size_bytes': int(probe['format']['size'])
            }
            
            return info
            
        except Exception as e:
            logger.error(f"Error getting video info for {video_path}: {str(e)}")
            raise
    
    def is_supported_format(self, video_path: str) -> bool:
        """Check if video format is supported"""
        extension = os.path.splitext(video_path)[1].lower().lstrip('.')
        return extension in self.supported_formats
    
    def validate_video_file(self, video_path: str) -> Tuple[bool, str]:
        """
        Validate video file for processing
        
        Args:
            video_path: Path to video file
            
        Returns:
            Tuple of (is_valid, error_message)
        """
        if not os.path.exists(video_path):
            return False, "Video file does not exist"
            
        if not self.is_supported_format(video_path):
            return False, f"Unsupported format. Supported: {self.supported_formats}"
            
        try:
            # Check file size
            file_size_mb = os.path.getsize(video_path) / (1024 * 1024)
            if file_size_mb > settings.MAX_VIDEO_SIZE_MB:
                return False, f"File too large: {file_size_mb:.1f}MB (max: {settings.MAX_VIDEO_SIZE_MB}MB)"
                
            # Try to get video info to validate format
            info = self.get_video_info(video_path)
            
            if info['duration'] <= 0:
                return False, "Invalid video duration"
                
            return True, "Valid video file"
            
        except Exception as e:
            return False, f"Video validation error: {str(e)}"
    
    def extract_frames_with_timestamps(self, video_path: str) -> List[Tuple[str, float]]:
        """
        Extract frames with their corresponding timestamps
        
        Args:
            video_path: Path to input video file
            
        Returns:
            List of tuples (frame_path, timestamp_seconds)
        """
        frames = self.extract_frames(video_path)
        frames_with_timestamps = []
        
        for frame_path in frames:
            # Extract timestamp from filename
            filename = os.path.basename(frame_path)
            timestamp_str = filename.split('_')[-1].replace('s.jpg', '')
            timestamp = float(timestamp_str)
            frames_with_timestamps.append((frame_path, timestamp))
            
        return frames_with_timestamps
