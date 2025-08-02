"""
Basic moderation test for JustDial HLS stream
Tests HLS processing without heavy AI dependencies
"""
import requests
import json
import tempfile
import os
from urllib.parse import urljoin

# Your JustDial HLS URL
JUSTDIAL_HLS_URL = "https://stream.jdmagicbox.com/comp/hls/011pxx11.xx11.250529145722.e3m2_syrczad0j293g4c.m3u8"

def parse_m3u8_playlist(url):
    """Parse m3u8 playlist and return segments"""
    response = requests.get(url, timeout=15)
    if response.status_code != 200:
        raise Exception(f"Failed to fetch playlist: {response.status_code}")
    
    content = response.text
    lines = content.strip().split('\n')
    
    # Check if it's a master playlist
    if '#EXT-X-STREAM-INF' in content:
        # Master playlist - get first variant
        for i, line in enumerate(lines):
            if line.startswith('#EXT-X-STREAM-INF'):
                if i + 1 < len(lines):
                    variant_url = lines[i + 1].strip()
                    if variant_url and not variant_url.startswith('#'):
                        # Get the variant playlist
                        full_variant_url = urljoin(url, variant_url)
                        return parse_m3u8_playlist(full_variant_url)
    else:
        # Direct segment playlist
        segments = []
        for line in lines:
            if line.strip() and not line.startswith('#'):
                segments.append(line.strip())
        return segments
    
    return []

def download_segments(base_url, segments, max_segments=2):
    """Download HLS segments"""
    downloaded = []
    temp_dir = tempfile.mkdtemp(prefix="hls_moderation_")
    
    for i, segment in enumerate(segments[:max_segments]):
        try:
            segment_url = urljoin(base_url, segment)
            print(f"📦 Downloading segment {i+1}/{max_segments}: {segment}")
            
            response = requests.get(segment_url, timeout=30)
            if response.status_code == 200:
                segment_path = os.path.join(temp_dir, f"segment_{i:03d}.ts")
                with open(segment_path, 'wb') as f:
                    f.write(response.content)
                
                downloaded.append({
                    'path': segment_path,
                    'size': len(response.content),
                    'url': segment_url
                })
                print(f"✅ Downloaded: {len(response.content)} bytes")
            else:
                print(f"❌ Failed: {response.status_code}")
        except Exception as e:
            print(f"❌ Error downloading segment {i+1}: {str(e)}")
    
    return downloaded, temp_dir

def mock_content_analysis(segments):
    """Mock content analysis (simulates AI processing)"""
    print("🔍 Performing content analysis...")
    
    # Simulate processing time and analysis
    import time
    time.sleep(1)  # Simulate processing time
    
    # Mock results
    total_segments = len(segments)
    violations_detected = False  # Mock: no violations for demo
    confidence = 0.0
    
    analysis_result = {
        'segments_analyzed': total_segments,
        'violations_detected': violations_detected,
        'confidence': confidence,
        'violation_timestamps': [],
        'categories': [],
        'reasoning': 'Mock analysis - no violations detected'
    }
    
    return analysis_result

def make_moderation_decision(analysis_result, sensitivity_level='moderate'):
    """Make final moderation decision"""
    decision = 'approve' if not analysis_result['violations_detected'] else 'reject'
    
    return {
        'decision': decision,
        'confidence': analysis_result['confidence'],
        'reasoning': analysis_result['reasoning'],
        'sensitivity_level': sensitivity_level,
        'violations': analysis_result.get('violations', [])
    }

def cleanup_files(temp_dir, segments):
    """Clean up temporary files"""
    try:
        for segment in segments:
            if os.path.exists(segment['path']):
                os.remove(segment['path'])
        os.rmdir(temp_dir)
        print("🧹 Cleanup completed")
    except Exception as e:
        print(f"⚠️  Cleanup warning: {str(e)}")

def test_moderation_pipeline():
    """Test the complete moderation pipeline"""
    print("🎬 JustDial HLS Content Moderation Pipeline Test")
    print("="*60)
    print(f"🔗 Stream: {JUSTDIAL_HLS_URL}")
    print("="*60)
    
    try:
        # Step 1: Parse HLS playlist
        print("\n📋 Step 1: Parsing HLS playlist...")
        segments = parse_m3u8_playlist(JUSTDIAL_HLS_URL)
        print(f"✅ Found {len(segments)} video segments")
        
        if not segments:
            print("❌ No segments found")
            return False
        
        # Step 2: Download segments
        print(f"\n⬇️  Step 2: Downloading segments...")
        downloaded_segments, temp_dir = download_segments(JUSTDIAL_HLS_URL, segments, max_segments=2)
        
        if not downloaded_segments:
            print("❌ No segments downloaded")
            return False
        
        print(f"✅ Downloaded {len(downloaded_segments)} segments")
        
        # Step 3: Content analysis (mock)
        print(f"\n🔍 Step 3: Content analysis...")
        analysis_result = mock_content_analysis(downloaded_segments)
        print(f"✅ Analysis completed")
        
        # Step 4: Moderation decision
        print(f"\n⚖️  Step 4: Making moderation decision...")
        decision_result = make_moderation_decision(analysis_result, 'moderate')
        print(f"✅ Decision: {decision_result['decision'].upper()}")
        
        # Step 5: Generate report
        print(f"\n📋 Step 5: Moderation Report")
        print("="*40)
        print(f"🆔 Stream: JustDial HLS")
        print(f"🔗 URL: {JUSTDIAL_HLS_URL}")
        print(f"📺 Segments Processed: {len(downloaded_segments)}")
        print(f"⚖️  Final Decision: {decision_result['decision'].upper()}")
        print(f"🎯 Confidence: {decision_result['confidence']:.2f}")
        print(f"📊 Sensitivity Level: {decision_result['sensitivity_level']}")
        print(f"💭 Reasoning: {decision_result['reasoning']}")
        
        if decision_result['violations']:
            print(f"⚠️  Violations:")
            for violation in decision_result['violations']:
                print(f"   - {violation}")
        else:
            print(f"✅ No violations detected")
        
        # Step 6: Cleanup
        print(f"\n🧹 Step 6: Cleanup...")
        cleanup_files(temp_dir, downloaded_segments)
        
        return True
        
    except Exception as e:
        print(f"❌ Pipeline error: {str(e)}")
        return False

def test_api_simulation():
    """Simulate API response format"""
    print(f"\n🔌 API Response Simulation")
    print("="*40)
    
    # Simulate what the API would return
    api_response = {
        "job_id": "test_12345",
        "status": "completed",
        "stream_id": "justdial_test",
        "m3u8_url": JUSTDIAL_HLS_URL,
        "decision": "approve",
        "confidence": 0.0,
        "sensitivity_level": "moderate",
        "segments_processed": 2,
        "violations": [],
        "reasoning": "Mock analysis - no policy violations detected",
        "processing_time": "2.3 seconds"
    }
    
    print("📤 API Response:")
    print(json.dumps(api_response, indent=2))

def main():
    """Main test function"""
    print("🚀 Starting Basic HLS Moderation Test")
    print("(This test uses mock AI analysis - install opencv-python and nudenet for real analysis)")
    print()
    
    # Test pipeline
    pipeline_success = test_moderation_pipeline()
    
    if pipeline_success:
        # Show API simulation
        test_api_simulation()
    
    # Summary
    print("\n" + "="*60)
    print("📊 TEST SUMMARY")
    print("="*60)
    
    if pipeline_success:
        print("🎉 SUCCESS! Basic moderation pipeline is working!")
        print("\n📋 What was tested:")
        print("✅ HLS playlist parsing")
        print("✅ Video segment downloading")
        print("✅ Mock content analysis")
        print("✅ Moderation decision making")
        print("✅ Report generation")
        
        print("\n🚀 Next Steps:")
        print("1. Install AI dependencies: pip install opencv-python nudenet")
        print("2. Run full AI-powered analysis")
        print("3. Start the FastAPI server")
        print("4. Integrate with your platform")
    else:
        print("❌ Pipeline test failed. Check the error messages above.")

if __name__ == "__main__":
    main()
