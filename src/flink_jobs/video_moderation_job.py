"""
Enhanced Flink job for video content moderation with NudeNet integration
"""
import os
import sys
import json
from typing import Dict, Any
from pyflink.datastream import StreamExecutionEnvironment
from pyflink.common.typeinfo import Types
from pyflink.datastream.functions import MapFunction
from loguru import logger

# Add src to path for imports
sys.path.append(os.path.join(os.path.dirname(__file__), '..', '..'))

from src.utils.video_processor import VideoProcessor
from src.models.nudenet_detector import NudeNetDetector
from src.config.settings import settings

class VideoModerationProcessor(MapFunction):
    """
    Flink MapFunction for processing video segments with content moderation
    """
    
    def __init__(self):
        self.video_processor = None
        self.nudenet_detector = None
        
    def open(self, runtime_context):
        """Initialize processors (called once per parallel instance)"""
        try:
            self.video_processor = VideoProcessor()
            self.nudenet_detector = NudeNetDetector()
            logger.info("Video moderation processor initialized")
        except Exception as e:
            logger.error(f"Failed to initialize processors: {str(e)}")
            raise
    
    def map(self, video_data: str) -> str:
        """
        Process video segment for content moderation
        
        Args:
            video_data: JSON string containing video info
            
        Returns:
            JSON string with moderation results
        """
        try:
            # Parse input data
            if isinstance(video_data, str):
                if video_data.startswith('{'):
                    # JSON input
                    data = json.loads(video_data)
                    video_path = data.get('video_path')
                    sensitivity = data.get('sensitivity_level', 'moderate')
                    video_id = data.get('video_id', 'unknown')
                else:
                    # Simple path input (backward compatibility)
                    video_path = video_data
                    sensitivity = 'moderate'
                    video_id = os.path.basename(video_path)
            else:
                video_path = str(video_data)
                sensitivity = 'moderate'
                video_id = os.path.basename(video_path)
            
            logger.info(f"Processing video: {video_id} at path: {video_path}")
            
            # Initialize result structure
            result = {
                'video_id': video_id,
                'video_path': video_path,
                'sensitivity_level': sensitivity,
                'status': 'processing',
                'decision': 'pending',
                'violations': [],
                'processing_time': 0,
                'error': None
            }
            
            # Validate video file
            is_valid, error_msg = self.video_processor.validate_video_file(video_path)
            if not is_valid:
                result.update({
                    'status': 'error',
                    'decision': 'reject',
                    'error': error_msg
                })
                return json.dumps(result)
            
            # Get video metadata
            video_info = self.video_processor.get_video_info(video_path)
            result['video_info'] = video_info
            
            # Extract frames with timestamps
            frames_with_timestamps = self.video_processor.extract_frames_with_timestamps(video_path)
            frame_paths = [frame[0] for frame in frames_with_timestamps]
            
            if not frame_paths:
                result.update({
                    'status': 'error',
                    'decision': 'reject',
                    'error': 'No frames could be extracted from video'
                })
                return json.dumps(result)
            
            # Analyze frames for nudity
            nudity_analysis = self.nudenet_detector.analyze_video_frames(
                frame_paths, 
                self.nudenet_detector.get_sensitivity_threshold(sensitivity)
            )
            
            # Process results and make decision
            decision_result = self._make_moderation_decision(nudity_analysis, sensitivity)
            
            # Update result with analysis
            result.update({
                'status': 'completed',
                'decision': decision_result['decision'],
                'violations': decision_result['violations'],
                'nudity_analysis': {
                    'has_nudity': nudity_analysis['has_nudity'],
                    'confidence': nudity_analysis['max_confidence'],
                    'violation_percentage': nudity_analysis['violation_percentage'],
                    'categories': nudity_analysis['categories'],
                    'timestamps': nudity_analysis['violation_timestamps']
                },
                'frames_analyzed': nudity_analysis['total_frames_analyzed'],
                'reasoning': decision_result['reasoning']
            })
            
            # Cleanup temporary frames
            self._cleanup_frames(frame_paths)
            
            logger.info(f"Completed processing {video_id}: {result['decision']}")
            return json.dumps(result)
            
        except Exception as e:
            error_msg = f"Error processing video: {str(e)}"
            logger.error(error_msg)
            
            result = {
                'video_id': video_id if 'video_id' in locals() else 'unknown',
                'video_path': video_path if 'video_path' in locals() else 'unknown',
                'status': 'error',
                'decision': 'reject',
                'error': error_msg,
                'violations': []
            }
            return json.dumps(result)
    
    def _make_moderation_decision(self, nudity_analysis: Dict, sensitivity_level: str) -> Dict:
        """Make final moderation decision based on analysis results"""
        violations = []
        decision = 'approve'
        reasoning_parts = []
        
        # Check nudity violations
        if nudity_analysis['has_nudity']:
            violation = {
                'type': 'nudity',
                'confidence': nudity_analysis['max_confidence'],
                'categories': nudity_analysis['categories'],
                'timestamps': nudity_analysis['violation_timestamps'],
                'severity': self._get_nudity_severity(nudity_analysis['categories'])
            }
            violations.append(violation)
            decision = 'reject'
            reasoning_parts.append(
                f"Nudity detected with {nudity_analysis['max_confidence']:.2f} confidence "
                f"exceeding {sensitivity_level} threshold"
            )
        
        # Future: Add other violation types (copyright, fraud, blur detection)
        # This is where you would integrate additional AI models
        
        reasoning = '; '.join(reasoning_parts) if reasoning_parts else 'All checks passed'
        
        return {
            'decision': decision,
            'violations': violations,
            'reasoning': reasoning
        }
    
    def _get_nudity_severity(self, categories: list) -> str:
        """Determine severity level based on detected categories"""
        explicit_categories = {'EXPOSED_GENITALIA_F', 'EXPOSED_GENITALIA_M', 'EXPOSED_ANUS'}
        
        if any(cat in explicit_categories for cat in categories):
            return 'high'
        elif 'EXPOSED_BREAST_F' in categories or 'EXPOSED_BUTTOCKS' in categories:
            return 'medium'
        else:
            return 'low'
    
    def _cleanup_frames(self, frame_paths: list):
        """Clean up temporary frame files"""
        for frame_path in frame_paths:
            try:
                if os.path.exists(frame_path):
                    os.remove(frame_path)
            except Exception as e:
                logger.warning(f"Could not cleanup frame {frame_path}: {str(e)}")

def create_video_moderation_job():
    """Create and configure the Flink video moderation job"""
    
    # Create execution environment
    env = StreamExecutionEnvironment.get_execution_environment()
    env.set_parallelism(settings.FLINK_PARALLELISM)
    
    # Enable checkpointing for fault tolerance
    env.enable_checkpointing(settings.FLINK_CHECKPOINT_INTERVAL)
    
    # Sample video data (in production, this would come from Kafka)
    sample_videos = [
        json.dumps({
            'video_id': 'test_001',
            'video_path': 'stream_data/720p_000.ts',
            'sensitivity_level': 'moderate'
        }),
        json.dumps({
            'video_id': 'test_002', 
            'video_path': 'stream_data/720p_001.ts',
            'sensitivity_level': 'strict'
        }),
        json.dumps({
            'video_id': 'test_003',
            'video_path': 'stream_data/720p_002.ts', 
            'sensitivity_level': 'lenient'
        })
    ]
    
    # Create data stream
    video_stream = env.from_collection(sample_videos, type_info=Types.STRING())
    
    # Apply video moderation processing
    moderation_results = video_stream.map(
        VideoModerationProcessor(),
        output_type=Types.STRING()
    )
    
    # Print results (in production, this would go to Kafka/database)
    moderation_results.print()
    
    return env

if __name__ == "__main__":
    """Run the video moderation job"""
    try:
        logger.info("Starting Video Content Moderation Job")
        
        # Create and execute job
        env = create_video_moderation_job()
        env.execute("Video Content Moderation Job")
        
        logger.info("Video moderation job completed successfully")
        
    except Exception as e:
        logger.error(f"Job execution failed: {str(e)}")
        raise
