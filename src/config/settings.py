"""
Configuration settings for the Video Content Moderation Plugin
"""
from pydantic import BaseSettings
from typing import Dict, Any
import os

class Settings(BaseSettings):
    # Application Settings
    APP_NAME: str = "Video Content Moderation Plugin"
    VERSION: str = "1.0.0"
    DEBUG: bool = True
    
    # API Settings
    API_HOST: str = "0.0.0.0"
    API_PORT: int = 8000
    API_PREFIX: str = "/api/v1"
    
    # Flink Settings
    FLINK_PARALLELISM: int = 4
    FLINK_CHECKPOINT_INTERVAL: int = 60000  # 60 seconds
    
    # Video Processing Settings
    SUPPORTED_FORMATS: list = ["mp4", "mov", "avi", "wmv", "ts"]
    MAX_VIDEO_SIZE_MB: int = 500
    FRAME_EXTRACTION_RATE: int = 1  # Extract 1 frame per second
    
    # AI Model Settings
    NUDENET_MODEL_PATH: str = "models/nudenet"
    NUDENET_THRESHOLD: float = 0.6
    
    # Sensitivity Levels
    SENSITIVITY_LEVELS: Dict[str, float] = {
        "strict": 0.3,
        "moderate": 0.6,
        "lenient": 0.8
    }
    
    # Copyright Detection Settings
    COPYRIGHT_THRESHOLD: float = 0.7
    AUDIO_FINGERPRINT_ENABLED: bool = True
    
    # Fraud Detection Settings
    FRAUD_DETECTION_ENABLED: bool = True
    TEXT_EXTRACTION_ENABLED: bool = True
    
    # Storage Settings
    TEMP_STORAGE_PATH: str = "temp/"
    RESULTS_STORAGE_PATH: str = "results/"
    
    # Database Settings
    DATABASE_URL: str = "postgresql://user:password@localhost/video_moderation"
    REDIS_URL: str = "redis://localhost:6379"
    
    # Kafka Settings (for production streaming)
    KAFKA_BOOTSTRAP_SERVERS: str = "localhost:9092"
    KAFKA_VIDEO_TOPIC: str = "video-uploads"
    KAFKA_RESULTS_TOPIC: str = "moderation-results"
    
    # Logging Settings
    LOG_LEVEL: str = "INFO"
    LOG_FILE: str = "logs/video_moderation.log"
    
    class Config:
        env_file = ".env"
        case_sensitive = True

# Global settings instance
settings = Settings()
