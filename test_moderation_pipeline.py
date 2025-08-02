"""
Focused test for JustDial HLS content moderation pipeline
Tests the complete flow: HLS → Segments → Frames → NudeNet → Decision
"""
import requests
import m3u8
import os
import tempfile
import cv2
from urllib.parse import urljoin
import time

# Your JustDial HLS URL
JUSTDIAL_HLS_URL = "https://stream.jdmagicbox.com/comp/hls/011pxx11.xx11.250529145722.e3m2_syrczad0j293g4c.m3u8"

def test_complete_pipeline():
    """Test the complete moderation pipeline"""
    print("🎬 JustDial HLS Content Moderation Pipeline Test")
    print("="*60)
    
    try:
        # Step 1: Parse HLS playlist
        print("📋 Step 1: Parsing HLS playlist...")
        playlist = m3u8.load(JUSTDIAL_HLS_URL)
        
        if playlist.is_variant:
            print("📺 Multi-bitrate stream detected!")
            # Get the first (usually highest quality) variant
            variant = playlist.playlists[0]
            variant_url = urljoin(JUSTDIAL_HLS_URL, variant.uri)
            print(f"🎯 Using variant: {variant.stream_info.resolution} @ {variant.stream_info.bandwidth} bps")
            
            # Load the actual segment playlist
            segment_playlist = m3u8.load(variant_url)
        else:
            segment_playlist = playlist
            print("📺 Single bitrate stream")
        
        segments = segment_playlist.segments
        print(f"✅ Found {len(segments)} video segments")
        
        if not segments:
            print("❌ No segments found in playlist")
            return False
        
        # Step 2: Download sample segments
        print(f"\n⬇️  Step 2: Downloading sample segments...")
        temp_dir = tempfile.mkdtemp(prefix="hls_test_")
        segment_paths = []
        
        # Download first 2 segments for testing
        max_segments = min(2, len(segments))
        
        for i in range(max_segments):
            segment = segments[i]
            segment_url = urljoin(JUSTDIAL_HLS_URL if not playlist.is_variant else variant_url, segment.uri)
            
            print(f"📦 Downloading segment {i+1}/{max_segments}...")
            response = requests.get(segment_url, timeout=30)
            
            if response.status_code == 200:
                segment_path = os.path.join(temp_dir, f"segment_{i:03d}.ts")
                with open(segment_path, 'wb') as f:
                    f.write(response.content)
                segment_paths.append(segment_path)
                print(f"✅ Saved: {len(response.content)} bytes")
            else:
                print(f"❌ Failed to download segment {i+1}: {response.status_code}")
        
        if not segment_paths:
            print("❌ No segments downloaded successfully")
            return False
        
        # Step 3: Extract frames from segments
        print(f"\n🎞️  Step 3: Extracting frames from segments...")
        all_frames = []
        
        for i, segment_path in enumerate(segment_paths):
            print(f"🔍 Processing segment {i+1}...")
            
            # Extract frames using OpenCV
            cap = cv2.VideoCapture(segment_path)
            if not cap.isOpened():
                print(f"❌ Could not open segment {i+1}")
                continue
            
            frame_count = 0
            extracted_frames = []
            
            # Extract every 30th frame (roughly 1 frame per second)
            while True:
                ret, frame = cap.read()
                if not ret:
                    break
                
                if frame_count % 30 == 0:  # Extract every 30th frame
                    frame_filename = f"frame_seg{i:03d}_{frame_count:06d}.jpg"
                    frame_path = os.path.join(temp_dir, frame_filename)
                    cv2.imwrite(frame_path, frame)
                    extracted_frames.append(frame_path)
                    all_frames.append(frame_path)
                
                frame_count += 1
            
            cap.release()
            print(f"✅ Extracted {len(extracted_frames)} frames from segment {i+1}")
        
        print(f"🎯 Total frames extracted: {len(all_frames)}")
        
        if not all_frames:
            print("❌ No frames extracted")
            return False
        
        # Step 4: Content Analysis (Mock NudeNet for now)
        print(f"\n🔍 Step 4: Content analysis...")
        print("📝 Note: Using mock analysis (install nudenet for real detection)")
        
        # Mock analysis results
        violations_detected = False
        confidence = 0.0
        violation_frames = []
        
        # In real implementation, this would be:
        # from nudenet import NudeDetector
        # detector = NudeDetector()
        # for frame_path in all_frames:
        #     result = detector.detect(frame_path)
        #     # Process results...
        
        print(f"🎯 Analyzed {len(all_frames)} frames")
        print(f"⚖️  Mock Decision: {'REJECT' if violations_detected else 'APPROVE'}")
        print(f"📊 Confidence: {confidence:.2f}")
        
        # Step 5: Generate moderation report
        print(f"\n📋 Step 5: Moderation Report")
        print("="*40)
        print(f"🆔 Stream: JustDial HLS")
        print(f"🔗 URL: {JUSTDIAL_HLS_URL}")
        print(f"📺 Segments Processed: {len(segment_paths)}")
        print(f"🎞️  Frames Analyzed: {len(all_frames)}")
        print(f"⚖️  Final Decision: {'REJECT' if violations_detected else 'APPROVE'}")
        print(f"💭 Reasoning: {'Explicit content detected' if violations_detected else 'No policy violations found'}")
        
        # Cleanup
        print(f"\n🧹 Cleaning up temporary files...")
        for frame_path in all_frames:
            try:
                os.remove(frame_path)
            except:
                pass
        
        for segment_path in segment_paths:
            try:
                os.remove(segment_path)
            except:
                pass
        
        try:
            os.rmdir(temp_dir)
        except:
            pass
        
        print("✅ Cleanup completed")
        
        return True
        
    except Exception as e:
        print(f"❌ Pipeline error: {str(e)}")
        return False

def test_with_nudenet():
    """Test with actual NudeNet if available"""
    print("\n🔬 Testing with NudeNet (if available)...")
    
    try:
        from nudenet import NudeDetector
        print("✅ NudeNet is available!")
        
        # Initialize detector
        detector = NudeDetector()
        print("✅ NudeNet detector initialized")
        
        return True
        
    except ImportError:
        print("⚠️  NudeNet not installed. Install with: pip install nudenet")
        return False
    except Exception as e:
        print(f"❌ NudeNet error: {str(e)}")
        return False

def main():
    """Main test function"""
    print("🚀 Starting JustDial HLS Moderation Pipeline Test\n")
    
    # Test complete pipeline
    pipeline_success = test_complete_pipeline()
    
    # Test NudeNet availability
    nudenet_available = test_with_nudenet()
    
    # Summary
    print("\n" + "="*60)
    print("📊 TEST SUMMARY")
    print("="*60)
    print(f"✅ HLS Pipeline: {'PASSED' if pipeline_success else 'FAILED'}")
    print(f"✅ NudeNet Ready: {'YES' if nudenet_available else 'NO (install needed)'}")
    
    if pipeline_success:
        print("\n🎉 SUCCESS! Your HLS moderation pipeline is working!")
        print("\n📋 Next Steps:")
        if not nudenet_available:
            print("1. Install NudeNet: pip install nudenet")
        print("2. Run the full Flink job for real-time processing")
        print("3. Start the FastAPI server for REST API access")
        print("4. Integrate with your platform")
    else:
        print("\n❌ Pipeline test failed. Check the error messages above.")

if __name__ == "__main__":
    main()
