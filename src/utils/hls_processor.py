"""
HLS (HTTP Live Streaming) processor for handling .m3u8 playlists and .ts segments
"""
import requests
import os
import tempfile
import re
from typing import List, Dict, Optional, Tuple
from urllib.parse import urljoin, urlparse
import m3u8
from loguru import logger
import cv2
import time

class HLSProcessor:
    """Handles HLS stream processing for video content moderation"""
    
    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        })
        
    def download_hls_segments(self, m3u8_url: str, max_segments: int = 10) -> List[str]:
        """
        Download HLS segments from m3u8 playlist
        
        Args:
            m3u8_url: URL to the .m3u8 playlist file
            max_segments: Maximum number of segments to download
            
        Returns:
            List of local paths to downloaded .ts segments
        """
        try:
            logger.info(f"Processing HLS stream: {m3u8_url}")
            
            # Parse the m3u8 playlist
            playlist = m3u8.load(m3u8_url)
            
            if not playlist.segments:
                raise ValueError("No segments found in HLS playlist")
            
            # Create temporary directory for segments
            temp_dir = tempfile.mkdtemp(prefix="hls_segments_")
            segment_paths = []
            
            # Download segments (limit to max_segments for processing efficiency)
            segments_to_process = playlist.segments[:max_segments]
            
            for i, segment in enumerate(segments_to_process):
                try:
                    # Get absolute URL for segment
                    segment_url = urljoin(m3u8_url, segment.uri)
                    
                    # Download segment
                    response = self.session.get(segment_url, timeout=30)
                    response.raise_for_status()
                    
                    # Save segment to temp file
                    segment_filename = f"segment_{i:03d}.ts"
                    segment_path = os.path.join(temp_dir, segment_filename)
                    
                    with open(segment_path, 'wb') as f:
                        f.write(response.content)
                    
                    segment_paths.append(segment_path)
                    logger.info(f"Downloaded segment {i+1}/{len(segments_to_process)}: {segment_filename}")
                    
                    # Small delay to avoid overwhelming the server
                    time.sleep(0.1)
                    
                except Exception as e:
                    logger.warning(f"Failed to download segment {i}: {str(e)}")
                    continue
            
            logger.info(f"Successfully downloaded {len(segment_paths)} segments to {temp_dir}")
            return segment_paths
            
        except Exception as e:
            logger.error(f"Error processing HLS stream {m3u8_url}: {str(e)}")
            raise
    
    def extract_frames_from_segments(self, segment_paths: List[str], frames_per_segment: int = 3) -> List[Tuple[str, float, str]]:
        """
        Extract frames from HLS segments
        
        Args:
            segment_paths: List of .ts segment file paths
            frames_per_segment: Number of frames to extract per segment
            
        Returns:
            List of tuples (frame_path, timestamp, source_segment)
        """
        all_frames = []
        
        for segment_idx, segment_path in enumerate(segment_paths):
            try:
                # Extract frames from this segment
                frames = self._extract_frames_from_segment(
                    segment_path, 
                    segment_idx, 
                    frames_per_segment
                )
                all_frames.extend(frames)
                
            except Exception as e:
                logger.warning(f"Failed to extract frames from segment {segment_path}: {str(e)}")
                continue
        
        logger.info(f"Extracted {len(all_frames)} total frames from {len(segment_paths)} segments")
        return all_frames
    
    def _extract_frames_from_segment(self, segment_path: str, segment_idx: int, frames_per_segment: int) -> List[Tuple[str, float, str]]:
        """Extract frames from a single .ts segment"""
        frames = []
        
        try:
            cap = cv2.VideoCapture(segment_path)
            if not cap.isOpened():
                raise ValueError(f"Could not open segment: {segment_path}")
            
            # Get segment info
            total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
            fps = cap.get(cv2.CAP_PROP_FPS) or 25  # Default to 25 fps if unknown
            
            if total_frames == 0:
                logger.warning(f"No frames found in segment {segment_path}")
                return frames
            
            # Calculate frame interval
            frame_interval = max(1, total_frames // frames_per_segment)
            
            # Create output directory for this segment's frames
            segment_dir = os.path.join(os.path.dirname(segment_path), f"frames_seg_{segment_idx:03d}")
            os.makedirs(segment_dir, exist_ok=True)
            
            frame_count = 0
            extracted_count = 0
            
            while extracted_count < frames_per_segment:
                ret, frame = cap.read()
                if not ret:
                    break
                
                # Extract frame at interval
                if frame_count % frame_interval == 0:
                    # Calculate timestamp (approximate)
                    timestamp = (segment_idx * 10) + (frame_count / fps)  # Assume 10s segments
                    
                    # Save frame
                    frame_filename = f"frame_seg{segment_idx:03d}_{extracted_count:03d}_{timestamp:.2f}s.jpg"
                    frame_path = os.path.join(segment_dir, frame_filename)
                    
                    cv2.imwrite(frame_path, frame)
                    frames.append((frame_path, timestamp, segment_path))
                    extracted_count += 1
                
                frame_count += 1
            
            cap.release()
            
        except Exception as e:
            logger.error(f"Error extracting frames from segment {segment_path}: {str(e)}")
        
        return frames
    
    def get_hls_info(self, m3u8_url: str) -> Dict:
        """
        Get information about HLS stream
        
        Args:
            m3u8_url: URL to the .m3u8 playlist
            
        Returns:
            Dictionary with stream information
        """
        try:
            playlist = m3u8.load(m3u8_url)
            
            info = {
                'url': m3u8_url,
                'is_live': playlist.is_endlist is False,
                'total_segments': len(playlist.segments),
                'target_duration': playlist.target_duration,
                'version': playlist.version,
                'segments': []
            }
            
            # Get segment info
            for i, segment in enumerate(playlist.segments[:5]):  # First 5 segments
                segment_info = {
                    'index': i,
                    'uri': segment.uri,
                    'duration': segment.duration,
                    'absolute_url': urljoin(m3u8_url, segment.uri)
                }
                info['segments'].append(segment_info)
            
            return info
            
        except Exception as e:
            logger.error(f"Error getting HLS info for {m3u8_url}: {str(e)}")
            raise
    
    def validate_hls_url(self, m3u8_url: str) -> Tuple[bool, str]:
        """
        Validate HLS URL accessibility
        
        Args:
            m3u8_url: URL to validate
            
        Returns:
            Tuple of (is_valid, message)
        """
        try:
            if not m3u8_url.endswith('.m3u8'):
                return False, "URL must end with .m3u8"
            
            # Try to fetch the playlist
            response = self.session.get(m3u8_url, timeout=10)
            response.raise_for_status()
            
            # Check if it's a valid m3u8 content
            content = response.text
            if '#EXTM3U' not in content:
                return False, "Invalid m3u8 format - missing #EXTM3U header"
            
            # Try to parse with m3u8 library
            playlist = m3u8.loads(content)
            if not playlist.segments:
                return False, "No video segments found in playlist"
            
            return True, f"Valid HLS stream with {len(playlist.segments)} segments"
            
        except requests.exceptions.RequestException as e:
            return False, f"Network error: {str(e)}"
        except Exception as e:
            return False, f"Validation error: {str(e)}"
    
    def cleanup_segments(self, segment_paths: List[str]):
        """Clean up downloaded segment files"""
        for segment_path in segment_paths:
            try:
                # Remove segment file
                if os.path.exists(segment_path):
                    os.remove(segment_path)
                
                # Remove segment directory if empty
                segment_dir = os.path.dirname(segment_path)
                if os.path.exists(segment_dir) and not os.listdir(segment_dir):
                    os.rmdir(segment_dir)
                    
            except Exception as e:
                logger.warning(f"Could not cleanup segment {segment_path}: {str(e)}")
    
    def process_hls_for_moderation(self, m3u8_url: str, max_segments: int = 5) -> Dict:
        """
        Complete HLS processing pipeline for content moderation
        
        Args:
            m3u8_url: HLS stream URL
            max_segments: Maximum segments to process
            
        Returns:
            Dictionary with processing results
        """
        try:
            # Validate URL
            is_valid, message = self.validate_hls_url(m3u8_url)
            if not is_valid:
                return {
                    'success': False,
                    'error': message,
                    'frames': [],
                    'segments_processed': 0
                }
            
            # Get stream info
            stream_info = self.get_hls_info(m3u8_url)
            
            # Download segments
            segment_paths = self.download_hls_segments(m3u8_url, max_segments)
            
            if not segment_paths:
                return {
                    'success': False,
                    'error': 'No segments could be downloaded',
                    'frames': [],
                    'segments_processed': 0
                }
            
            # Extract frames
            frames_with_info = self.extract_frames_from_segments(segment_paths)
            
            return {
                'success': True,
                'stream_info': stream_info,
                'segments_processed': len(segment_paths),
                'frames_extracted': len(frames_with_info),
                'frames': [frame[0] for frame in frames_with_info],  # Just frame paths
                'frames_with_timestamps': frames_with_info,
                'segment_paths': segment_paths
            }
            
        except Exception as e:
            logger.error(f"HLS processing failed for {m3u8_url}: {str(e)}")
            return {
                'success': False,
                'error': str(e),
                'frames': [],
                'segments_processed': 0
            }
