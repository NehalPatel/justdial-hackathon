"""
Flink job for HLS stream content moderation
Processes .m3u8 playlists and .ts segments in real-time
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

from src.utils.hls_processor import HLSProcessor
from src.models.nudenet_detector import NudeNetDetector
from src.config.settings import settings

class HLSModerationProcessor(MapFunction):
    """
    Flink MapFunction for processing HLS streams with content moderation
    """
    
    def __init__(self):
        self.hls_processor = None
        self.nudenet_detector = None
        
    def open(self, runtime_context):
        """Initialize processors (called once per parallel instance)"""
        try:
            self.hls_processor = HLSProcessor()
            self.nudenet_detector = NudeNetDetector()
            logger.info("HLS moderation processor initialized")
        except Exception as e:
            logger.error(f"Failed to initialize HLS processors: {str(e)}")
            raise
    
    def map(self, hls_data: str) -> str:
        """
        Process HLS stream for content moderation
        
        Args:
            hls_data: JSON string containing HLS stream info
            
        Returns:
            JSON string with moderation results
        """
        try:
            # Parse input data
            if isinstance(hls_data, str):
                if hls_data.startswith('{'):
                    # JSON input
                    data = json.loads(hls_data)
                    m3u8_url = data.get('m3u8_url')
                    sensitivity = data.get('sensitivity_level', 'moderate')
                    stream_id = data.get('stream_id', 'unknown')
                    max_segments = data.get('max_segments', 5)
                else:
                    # Simple URL input (backward compatibility)
                    m3u8_url = hls_data
                    sensitivity = 'moderate'
                    stream_id = f"stream_{hash(m3u8_url) % 10000}"
                    max_segments = 5
            else:
                m3u8_url = str(hls_data)
                sensitivity = 'moderate'
                stream_id = f"stream_{hash(m3u8_url) % 10000}"
                max_segments = 5
            
            logger.info(f"Processing HLS stream: {stream_id} - {m3u8_url}")
            
            # Initialize result structure
            result = {
                'stream_id': stream_id,
                'm3u8_url': m3u8_url,
                'sensitivity_level': sensitivity,
                'status': 'processing',
                'decision': 'pending',
                'violations': [],
                'processing_time': 0,
                'error': None
            }
            
            # Process HLS stream
            hls_result = self.hls_processor.process_hls_for_moderation(m3u8_url, max_segments)
            
            if not hls_result['success']:
                result.update({
                    'status': 'error',
                    'decision': 'reject',
                    'error': hls_result['error']
                })
                return json.dumps(result)
            
            # Update result with HLS processing info
            result['stream_info'] = hls_result['stream_info']
            result['segments_processed'] = hls_result['segments_processed']
            result['frames_extracted'] = hls_result['frames_extracted']
            
            # Analyze frames for nudity if any were extracted
            if hls_result['frames']:
                nudity_analysis = self.nudenet_detector.analyze_video_frames(
                    hls_result['frames'],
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
                
                # Cleanup temporary files
                self._cleanup_hls_files(hls_result)
                
            else:
                result.update({
                    'status': 'completed',
                    'decision': 'approve',
                    'reasoning': 'No frames extracted for analysis - stream may be empty or inaccessible'
                })
            
            logger.info(f"Completed HLS processing {stream_id}: {result['decision']}")
            return json.dumps(result)
            
        except Exception as e:
            error_msg = f"Error processing HLS stream: {str(e)}"
            logger.error(error_msg)
            
            result = {
                'stream_id': stream_id if 'stream_id' in locals() else 'unknown',
                'm3u8_url': m3u8_url if 'm3u8_url' in locals() else 'unknown',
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
                'severity': self._get_nudity_severity(nudity_analysis['categories']),
                'violation_percentage': nudity_analysis['violation_percentage']
            }
            violations.append(violation)
            decision = 'reject'
            reasoning_parts.append(
                f"Nudity detected in {nudity_analysis['violation_percentage']:.1f}% of frames "
                f"with max confidence {nudity_analysis['max_confidence']:.2f} "
                f"exceeding {sensitivity_level} threshold"
            )
        
        # Future: Add other violation types for HLS streams
        # - Copyright detection on audio tracks
        # - Live stream fraud detection
        # - Real-time inappropriate content detection
        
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
    
    def _cleanup_hls_files(self, hls_result: Dict):
        """Clean up temporary HLS files"""
        try:
            # Cleanup frame files
            for frame_path in hls_result.get('frames', []):
                if os.path.exists(frame_path):
                    os.remove(frame_path)
            
            # Cleanup segment files
            if 'segment_paths' in hls_result:
                self.hls_processor.cleanup_segments(hls_result['segment_paths'])
                
        except Exception as e:
            logger.warning(f"Could not cleanup HLS files: {str(e)}")

def create_hls_moderation_job():
    """Create and configure the Flink HLS moderation job"""
    
    # Create execution environment
    env = StreamExecutionEnvironment.get_execution_environment()
    env.set_parallelism(settings.FLINK_PARALLELISM)
    
    # Enable checkpointing for fault tolerance
    env.enable_checkpointing(settings.FLINK_CHECKPOINT_INTERVAL)
    
    # Sample HLS streams (replace with your actual streams)
    sample_hls_streams = [
        json.dumps({
            'stream_id': 'justdial_stream_001',
            'm3u8_url': 'https://stream.jdmagicbox.com/comp/hls/011pxx11.xx11.250529145722.e3m2_syrczad0j293g4c.m3u8',
            'sensitivity_level': 'moderate',
            'max_segments': 3
        }),
        # Add more streams as needed
        json.dumps({
            'stream_id': 'test_stream_002',
            'm3u8_url': 'https://demo.unified-streaming.com/k8s/features/stable/video/tears-of-steel/tears-of-steel.ism/.m3u8',
            'sensitivity_level': 'strict',
            'max_segments': 2
        })
    ]
    
    # Create data stream
    hls_stream = env.from_collection(sample_hls_streams, type_info=Types.STRING())
    
    # Apply HLS moderation processing
    moderation_results = hls_stream.map(
        HLSModerationProcessor(),
        output_type=Types.STRING()
    )
    
    # Print results (in production, this would go to Kafka/database)
    moderation_results.print()
    
    return env

def create_kafka_hls_job():
    """Create HLS job with Kafka source (for production)"""
    env = StreamExecutionEnvironment.get_execution_environment()
    env.set_parallelism(settings.FLINK_PARALLELISM)
    env.enable_checkpointing(settings.FLINK_CHECKPOINT_INTERVAL)
    
    # TODO: Add Kafka source configuration
    # This would read HLS URLs from a Kafka topic in real-time
    # kafka_source = FlinkKafkaConsumer(
    #     topics=['hls-streams'],
    #     deserialization_schema=SimpleStringSchema(),
    #     properties={'bootstrap.servers': settings.KAFKA_BOOTSTRAP_SERVERS}
    # )
    
    # For now, return the basic job
    return create_hls_moderation_job()

if __name__ == "__main__":
    """Run the HLS moderation job"""
    try:
        logger.info("Starting HLS Content Moderation Job")
        
        # Create and execute job
        env = create_hls_moderation_job()
        env.execute("HLS Content Moderation Job")
        
        logger.info("HLS moderation job completed successfully")
        
    except Exception as e:
        logger.error(f"HLS job execution failed: {str(e)}")
        raise
