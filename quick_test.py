"""
Quick test for JustDial HLS stream
"""
import requests

url = "https://stream.jdmagicbox.com/comp/hls/011pxx11.xx11.250529145722.e3m2_syrczad0j293g4c.m3u8"

try:
    print("Testing HLS URL...")
    response = requests.get(url, timeout=10)
    print(f"Status: {response.status_code}")
    
    if response.status_code == 200:
        content = response.text
        print(f"Content length: {len(content)} characters")
        print("First few lines:")
        print(content[:200])
        
        # Count segments
        segments = [line for line in content.split('\n') if line.strip() and not line.startswith('#')]
        print(f"Found {len(segments)} segments")
        
    else:
        print(f"Failed: {response.status_code}")
        
except Exception as e:
    print(f"Error: {e}")
