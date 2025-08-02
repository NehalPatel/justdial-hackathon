# Video Content Moderation Plugin

A real-time video content moderation system using Apache Flink and AI models for detecting policy violations in user-uploaded videos.

## Features

- **Real-time Processing**: Apache Flink streaming for high-throughput video analysis
- **AI-Powered Detection**: NudeNet for explicit content detection
- **Multiple Sensitivity Levels**: Configurable strict/moderate/lenient thresholds
- **Timestamped Results**: Precise violation timestamps for review
- **RESTful API**: Easy integration with existing platforms
- **Scalable Architecture**: Handles high-volume concurrent uploads

## Quick Start

### 1. Installation

```bash
# Clone the repository
cd justdial-hackathon

# Install dependencies
pip install -r requirements.txt

# Create necessary directories
mkdir -p temp results logs stream_data
```

### 2. Run the API Server

```bash
# Start the FastAPI server
cd src
python -m api.main
```

The API will be available at `http://localhost:8000`

### 3. Run Flink Job (Alternative Processing)

```bash
# Run the Flink streaming job
cd src
python -m flink_jobs.video_moderation_job
```

## API Usage

### Upload Video for Analysis

```bash
curl -X POST "http://localhost:8000/api/v1/analyze-video" \
  -H "Content-Type: multipart/form-data" \
  -F "file=@your_video.mp4" \
  -F "sensitivity_level=moderate"
```

### Get Results

```bash
curl "http://localhost:8000/api/v1/results/{job_id}"
```

### Example Response

```json
{
  "job_id": "abc123",
  "status": "completed",
  "decision": "reject",
  "confidence": 0.85,
  "violations": [
    {
      "type": "nudity",
      "confidence": 0.85,
      "categories": ["EXPOSED_BREAST_F"],
      "timestamps": [15.2, 18.7]
    }
  ],
  "reasoning": "Nudity detected with 0.85 confidence exceeding moderate threshold"
}
```

## Configuration

Edit `src/config/settings.py` to customize:

- **Sensitivity Levels**: Adjust detection thresholds
- **Supported Formats**: Add/remove video formats
- **Processing Settings**: Frame extraction rate, file size limits
- **Flink Settings**: Parallelism, checkpointing

## Architecture

```
Video Upload → FastAPI → Video Processor → NudeNet → Decision Engine → Results
                ↓
         Flink Stream Processing (Alternative)
```

## Components

- **`src/api/`**: FastAPI REST API endpoints
- **`src/flink_jobs/`**: Apache Flink streaming jobs
- **`src/models/`**: AI model integrations (NudeNet)
- **`src/utils/`**: Video processing utilities
- **`src/config/`**: Configuration management

## Supported Video Formats

- MP4, MOV, AVI, WMV, TS

## Detection Types

### Currently Implemented
- ✅ **Nudity Detection**: Using NudeNet with categorization and timestamping

### Planned Features
- 🔄 **Copyright Detection**: Audio fingerprinting and visual similarity
- 🔄 **Fraud Detection**: Text extraction and pattern matching
- 🔄 **Blur Detection**: Inappropriate content identification

## Development

### Adding New Detection Models

1. Create model wrapper in `src/models/`
2. Integrate in `VideoModerationProcessor`
3. Update decision logic
4. Add API endpoints

### Testing

```bash
# Run tests
pytest tests/

# Test with sample video
python scripts/test_sample_video.py
```

## Production Deployment

### With Kafka (Recommended)

1. Set up Kafka cluster
2. Configure `KAFKA_BOOTSTRAP_SERVERS` in settings
3. Deploy Flink job to cluster
4. Scale API servers behind load balancer

### Performance Tuning

- Adjust `FLINK_PARALLELISM` based on CPU cores
- Optimize `FRAME_EXTRACTION_RATE` for speed vs accuracy
- Configure database connection pooling
- Enable Redis caching for repeated analyses

## Monitoring

- **Metrics Endpoint**: `/api/v1/metrics`
- **Health Check**: `/`
- **Logs**: Check `logs/video_moderation.log`

## Troubleshooting

### Common Issues

1. **NudeNet Installation**: Ensure PyTorch is installed first
2. **FFmpeg Missing**: Install FFmpeg for video processing
3. **Memory Issues**: Reduce frame extraction rate or video size limits
4. **Flink Errors**: Check Java installation and FLINK_HOME

### Performance Issues

- Monitor CPU/memory usage during processing
- Adjust parallelism settings
- Consider GPU acceleration for AI models

## License

MIT License - See LICENSE file for details
