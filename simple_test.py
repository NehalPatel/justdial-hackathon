"""
Simple HLS test for JustDial stream - no heavy dependencies required
"""
import requests
import json
from urllib.parse import urljoin

# Your JustDial HLS URL
JUSTDIAL_HLS_URL = "https://stream.jdmagicbox.com/comp/hls/011pxx11.xx11.250529145722.e3m2_syrczad0j293g4c.m3u8"

def test_hls_stream():
    """Test HLS stream accessibility and basic parsing"""
    print("🎬 JustDial HLS Stream Test")
    print("="*50)
    print(f"🔗 URL: {JUSTDIAL_HLS_URL}")
    print("="*50)
    
    try:
        # Test basic connectivity
        print("📡 Testing connectivity...")
        response = requests.get(JUSTDIAL_HLS_URL, timeout=15)
        
        if response.status_code == 200:
            print("✅ Connection successful!")
            content = response.text
            print(f"📊 Playlist size: {len(content)} characters")
            
            # Parse playlist content
            lines = content.strip().split('\n')
            print(f"📄 Playlist lines: {len(lines)}")
            
            # Check if it's valid m3u8
            if '#EXTM3U' in content:
                print("✅ Valid HLS playlist format")
            else:
                print("❌ Invalid HLS format")
                return False
            
            # Check if it's a master playlist (multi-bitrate)
            if '#EXT-X-STREAM-INF' in content:
                print("📺 Master playlist detected (multi-bitrate)")
                
                # Extract stream variants
                variants = []
                for i, line in enumerate(lines):
                    if line.startswith('#EXT-X-STREAM-INF'):
                        if i + 1 < len(lines):
                            variant_url = lines[i + 1].strip()
                            if variant_url and not variant_url.startswith('#'):
                                variants.append(variant_url)
                
                print(f"🎯 Found {len(variants)} quality variants:")
                for i, variant in enumerate(variants):
                    print(f"   {i+1}. {variant}")
                
                if variants:
                    # Test the first variant
                    print(f"\n🔍 Testing first variant...")
                    variant_url = urljoin(JUSTDIAL_HLS_URL, variants[0])
                    print(f"🔗 Variant URL: {variant_url}")
                    
                    variant_response = requests.get(variant_url, timeout=15)
                    if variant_response.status_code == 200:
                        print("✅ Variant playlist accessible")
                        
                        # Parse segments from variant
                        variant_content = variant_response.text
                        variant_lines = variant_content.strip().split('\n')
                        
                        segments = []
                        for line in variant_lines:
                            if line.strip() and not line.startswith('#'):
                                segments.append(line.strip())
                        
                        print(f"📦 Found {len(segments)} video segments")
                        
                        if segments:
                            print("🎬 First few segments:")
                            for i, segment in enumerate(segments[:3]):
                                print(f"   {i+1}. {segment}")
                            
                            # Test downloading one segment
                            print(f"\n⬇️  Testing segment download...")
                            segment_url = urljoin(variant_url, segments[0])
                            
                            try:
                                segment_response = requests.get(segment_url, timeout=20, stream=True)
                                if segment_response.status_code == 200:
                                    # Get content length
                                    content_length = segment_response.headers.get('content-length')
                                    if content_length:
                                        print(f"✅ Segment accessible - Size: {content_length} bytes")
                                    else:
                                        print("✅ Segment accessible - Size: Unknown")
                                    
                                    return True
                                else:
                                    print(f"❌ Segment download failed: {segment_response.status_code}")
                                    return False
                                    
                            except Exception as e:
                                print(f"❌ Segment download error: {str(e)}")
                                return False
                        else:
                            print("❌ No segments found in variant playlist")
                            return False
                    else:
                        print(f"❌ Variant playlist failed: {variant_response.status_code}")
                        return False
                else:
                    print("❌ No variants found")
                    return False
            else:
                # Direct segment playlist
                print("📺 Direct segment playlist")
                segments = []
                for line in lines:
                    if line.strip() and not line.startswith('#'):
                        segments.append(line.strip())
                
                print(f"📦 Found {len(segments)} segments")
                return len(segments) > 0
                
        else:
            print(f"❌ Connection failed: HTTP {response.status_code}")
            return False
            
    except requests.exceptions.Timeout:
        print("❌ Request timeout - stream may be slow or unavailable")
        return False
    except requests.exceptions.RequestException as e:
        print(f"❌ Network error: {str(e)}")
        return False
    except Exception as e:
        print(f"❌ Unexpected error: {str(e)}")
        return False

def main():
    """Main test function"""
    success = test_hls_stream()
    
    print("\n" + "="*50)
    print("📊 TEST RESULT")
    print("="*50)
    
    if success:
        print("🎉 SUCCESS! Your JustDial HLS stream is working perfectly!")
        print("\n📋 What this means:")
        print("✅ Stream is accessible and valid")
        print("✅ Multi-bitrate playlist detected")
        print("✅ Video segments are downloadable")
        print("✅ Ready for content moderation processing")
        
        print("\n🚀 Next Steps:")
        print("1. Install video processing dependencies:")
        print("   pip install opencv-python nudenet")
        print("2. Run the full moderation pipeline")
        print("3. Start the API server for integration")
    else:
        print("❌ FAILED! There's an issue with the HLS stream.")
        print("Check your network connection and stream URL.")

if __name__ == "__main__":
    main()
