"""
Simple HLS stream test for JustDial URL
Tests basic connectivity and stream info without heavy dependencies
"""
import requests
import re
from urllib.parse import urljoin

# Your JustDial HLS URL
JUSTDIAL_HLS_URL = "https://stream.jdmagicbox.com/comp/hls/011pxx11.xx11.250529145722.e3m2_syrczad0j293g4c.m3u8"

def test_hls_basic():
    """Basic HLS stream connectivity test"""
    print("🔍 Testing JustDial HLS Stream")
    print("="*50)
    print(f"URL: {JUSTDIAL_HLS_URL}")
    print("="*50)
    
    try:
        # Test basic connectivity
        print("📡 Testing connectivity...")
        response = requests.get(JUSTDIAL_HLS_URL, timeout=10)
        
        if response.status_code == 200:
            print("✅ Connection successful!")
            print(f"📊 Response size: {len(response.content)} bytes")
        else:
            print(f"❌ HTTP Error: {response.status_code}")
            return False
        
        # Check if it's valid m3u8 content
        content = response.text
        print("\n📋 Analyzing playlist content...")
        
        if '#EXTM3U' not in content:
            print("❌ Invalid m3u8 format - missing #EXTM3U header")
            return False
        else:
            print("✅ Valid m3u8 format detected")
        
        # Extract segment information
        segments = []
        lines = content.strip().split('\n')
        
        for i, line in enumerate(lines):
            if line.startswith('#EXTINF:'):
                # Next line should be the segment URL
                if i + 1 < len(lines):
                    segment_url = lines[i + 1].strip()
                    if segment_url and not segment_url.startswith('#'):
                        segments.append(segment_url)
        
        print(f"📺 Found {len(segments)} video segments")
        
        if segments:
            print("\n🎬 First few segments:")
            for i, segment in enumerate(segments[:3]):
                print(f"   {i+1}. {segment}")
            
            # Test downloading first segment
            print(f"\n⬇️  Testing segment download...")
            first_segment_url = urljoin(JUSTDIAL_HLS_URL, segments[0])
            
            try:
                segment_response = requests.get(first_segment_url, timeout=15)
                if segment_response.status_code == 200:
                    print(f"✅ Segment download successful!")
                    print(f"📦 Segment size: {len(segment_response.content)} bytes")
                    
                    # Save sample segment for testing
                    with open('sample_segment.ts', 'wb') as f:
                        f.write(segment_response.content)
                    print("💾 Saved sample segment as 'sample_segment.ts'")
                    
                else:
                    print(f"❌ Segment download failed: {segment_response.status_code}")
                    
            except Exception as e:
                print(f"❌ Segment download error: {str(e)}")
        
        # Show playlist details
        print(f"\n📄 Playlist Analysis:")
        target_duration = None
        version = None
        is_live = True
        
        for line in lines:
            if line.startswith('#EXT-X-TARGETDURATION:'):
                target_duration = line.split(':')[1].strip()
            elif line.startswith('#EXT-X-VERSION:'):
                version = line.split(':')[1].strip()
            elif line.startswith('#EXT-X-ENDLIST'):
                is_live = False
        
        print(f"   - Version: {version or 'Not specified'}")
        print(f"   - Target Duration: {target_duration or 'Not specified'}s")
        print(f"   - Stream Type: {'Live' if is_live else 'VOD (Video on Demand)'}")
        print(f"   - Total Segments: {len(segments)}")
        
        return True
        
    except requests.exceptions.RequestException as e:
        print(f"❌ Network error: {str(e)}")
        return False
    except Exception as e:
        print(f"❌ Unexpected error: {str(e)}")
        return False

def test_segment_processing():
    """Test if we can process the downloaded segment"""
    print("\n🔧 Testing segment processing...")
    
    try:
        import os
        if not os.path.exists('sample_segment.ts'):
            print("❌ No sample segment found. Run basic test first.")
            return False
        
        # Try to get basic info about the segment
        file_size = os.path.getsize('sample_segment.ts')
        print(f"📦 Segment file size: {file_size} bytes")
        
        if file_size > 0:
            print("✅ Segment file is valid (non-zero size)")
            
            # Check if it's a valid TS file (basic check)
            with open('sample_segment.ts', 'rb') as f:
                header = f.read(4)
                if header.startswith(b'\x47'):  # TS packet sync byte
                    print("✅ Valid MPEG-TS format detected")
                else:
                    print("⚠️  File may not be standard MPEG-TS format")
            
            return True
        else:
            print("❌ Segment file is empty")
            return False
            
    except Exception as e:
        print(f"❌ Error processing segment: {str(e)}")
        return False

def main():
    """Main test function"""
    print("🎬 JustDial HLS Stream Basic Test")
    print("This will test your HLS stream without heavy dependencies")
    print()
    
    # Test 1: Basic HLS connectivity and parsing
    basic_success = test_hls_basic()
    
    if basic_success:
        print("\n" + "="*50)
        # Test 2: Segment processing
        segment_success = test_segment_processing()
        
        print("\n" + "="*50)
        print("📊 TEST SUMMARY")
        print("="*50)
        print(f"✅ HLS Stream Access: {'PASSED' if basic_success else 'FAILED'}")
        print(f"✅ Segment Processing: {'PASSED' if segment_success else 'FAILED'}")
        
        if basic_success and segment_success:
            print("\n🎉 SUCCESS! Your HLS stream is accessible and processable.")
            print("\n📋 Next Steps:")
            print("1. Install minimal dependencies: pip install -r requirements_minimal.txt")
            print("2. Run the full moderation pipeline")
            print("3. Test with NudeNet for content analysis")
        else:
            print("\n⚠️  Partial success. Stream is accessible but may need troubleshooting.")
    else:
        print("\n❌ Basic connectivity test failed. Check your network connection and URL.")

if __name__ == "__main__":
    main()
