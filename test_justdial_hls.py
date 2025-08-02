"""
Test script for JustDial HLS stream content moderation
Tests the specific HLS URL provided by the user
"""
import asyncio
import requests
import json
import time
from loguru import logger

# JustDial HLS URL
JUSTDIAL_HLS_URL = "https://stream.jdmagicbox.com/comp/hls/011pxx11.xx11.250529145722.e3m2_syrczad0j293g4c.m3u8"

# API Configuration
API_BASE_URL = "http://localhost:8000"
API_PREFIX = "/api/v1"

def test_hls_validation():
    """Test HLS URL validation"""
    print("🔍 Testing HLS URL validation...")
    
    try:
        # Import HLS processor
        import sys
        import os
        sys.path.append(os.path.join(os.path.dirname(__file__), 'src'))
        
        from src.utils.hls_processor import HLSProcessor
        
        hls_processor = HLSProcessor()
        is_valid, message = hls_processor.validate_hls_url(JUSTDIAL_HLS_URL)
        
        print(f"✅ HLS URL Validation: {'VALID' if is_valid else 'INVALID'}")
        print(f"📝 Message: {message}")
        
        if is_valid:
            # Get stream info
            stream_info = hls_processor.get_hls_info(JUSTDIAL_HLS_URL)
            print(f"📊 Stream Info:")
            print(f"   - Total Segments: {stream_info['total_segments']}")
            print(f"   - Target Duration: {stream_info['target_duration']}s")
            print(f"   - Is Live: {stream_info['is_live']}")
            print(f"   - Version: {stream_info['version']}")
            
        return is_valid
        
    except Exception as e:
        print(f"❌ Error during validation: {str(e)}")
        return False

def test_api_hls_analysis():
    """Test HLS analysis via API"""
    print("\n🚀 Testing HLS analysis via API...")
    
    try:
        # Prepare request data
        hls_request = {
            "m3u8_url": JUSTDIAL_HLS_URL,
            "sensitivity_level": "moderate",
            "max_segments": 3,
            "stream_id": "justdial_test_001"
        }
        
        # Submit HLS analysis request
        print("📤 Submitting HLS analysis request...")
        response = requests.post(
            f"{API_BASE_URL}{API_PREFIX}/analyze-hls",
            json=hls_request,
            timeout=30
        )
        
        if response.status_code != 200:
            print(f"❌ API request failed: {response.status_code}")
            print(f"📝 Response: {response.text}")
            return False
        
        result = response.json()
        job_id = result["job_id"]
        
        print(f"✅ Analysis started successfully!")
        print(f"🆔 Job ID: {job_id}")
        print(f"📝 Status: {result['status']}")
        
        # Poll for results
        print("\n⏳ Waiting for analysis results...")
        max_attempts = 30  # 5 minutes max
        attempt = 0
        
        while attempt < max_attempts:
            time.sleep(10)  # Wait 10 seconds between checks
            attempt += 1
            
            # Get results
            results_response = requests.get(f"{API_BASE_URL}{API_PREFIX}/results/{job_id}")
            
            if results_response.status_code != 200:
                print(f"❌ Error getting results: {results_response.status_code}")
                continue
            
            results = results_response.json()
            status = results.get("status", "unknown")
            
            print(f"📊 Attempt {attempt}: Status = {status}")
            
            if status == "completed":
                print("\n🎉 Analysis completed!")
                print_analysis_results(results)
                return True
            elif status == "error":
                print(f"❌ Analysis failed: {results.get('error', 'Unknown error')}")
                return False
            elif status == "processing":
                print("⚙️  Still processing...")
                continue
            else:
                print(f"🔄 Status: {status}")
        
        print("⏰ Timeout waiting for results")
        return False
        
    except Exception as e:
        print(f"❌ Error during API test: {str(e)}")
        return False

def print_analysis_results(results):
    """Print formatted analysis results"""
    print("\n" + "="*60)
    print("📋 ANALYSIS RESULTS")
    print("="*60)
    
    print(f"🆔 Stream ID: {results.get('stream_id', 'N/A')}")
    print(f"🔗 HLS URL: {results.get('m3u8_url', 'N/A')}")
    print(f"⚖️  Decision: {results.get('decision', 'N/A').upper()}")
    print(f"🎯 Confidence: {results.get('confidence', 0):.2f}")
    print(f"📈 Sensitivity: {results.get('sensitivity_level', 'N/A')}")
    
    # Stream processing info
    print(f"\n📺 Stream Processing:")
    print(f"   - Segments Processed: {results.get('segments_processed', 0)}")
    print(f"   - Frames Analyzed: {results.get('frames_analyzed', 0)}")
    
    # Violations
    violations = results.get('violations', [])
    if violations:
        print(f"\n⚠️  VIOLATIONS DETECTED ({len(violations)}):")
        for i, violation in enumerate(violations, 1):
            print(f"   {i}. Type: {violation.get('type', 'Unknown')}")
            print(f"      Confidence: {violation.get('confidence', 0):.2f}")
            print(f"      Categories: {', '.join(violation.get('categories', []))}")
            if 'violation_percentage' in violation:
                print(f"      Violation %: {violation['violation_percentage']:.1f}%")
            if violation.get('timestamps'):
                timestamps = violation['timestamps'][:5]  # Show first 5
                print(f"      Timestamps: {timestamps}")
    else:
        print(f"\n✅ No violations detected")
    
    # Reasoning
    reasoning = results.get('reasoning', 'No reasoning provided')
    print(f"\n💭 Reasoning: {reasoning}")
    
    # Stream info
    stream_info = results.get('stream_info', {})
    if stream_info:
        print(f"\n📊 Stream Information:")
        print(f"   - Total Segments: {stream_info.get('total_segments', 'N/A')}")
        print(f"   - Is Live: {stream_info.get('is_live', 'N/A')}")
        print(f"   - Target Duration: {stream_info.get('target_duration', 'N/A')}s")

def test_flink_job():
    """Test Flink HLS job directly"""
    print("\n🔧 Testing Flink HLS job directly...")
    
    try:
        import sys
        import os
        sys.path.append(os.path.join(os.path.dirname(__file__), 'src'))
        
        from src.flink_jobs.hls_moderation_job import HLSModerationProcessor
        
        # Create processor
        processor = HLSModerationProcessor()
        processor.open(None)  # Initialize
        
        # Test data
        test_data = json.dumps({
            'stream_id': 'justdial_flink_test',
            'm3u8_url': JUSTDIAL_HLS_URL,
            'sensitivity_level': 'moderate',
            'max_segments': 2
        })
        
        print("⚙️  Running Flink processor...")
        result = processor.map(test_data)
        
        # Parse and display result
        result_data = json.loads(result)
        print("✅ Flink processing completed!")
        print_analysis_results(result_data)
        
        return True
        
    except Exception as e:
        print(f"❌ Error during Flink test: {str(e)}")
        return False

def main():
    """Main test function"""
    print("🎬 JustDial HLS Stream Content Moderation Test")
    print("=" * 60)
    print(f"🔗 Testing URL: {JUSTDIAL_HLS_URL}")
    print("=" * 60)
    
    # Test 1: HLS URL Validation
    validation_success = test_hls_validation()
    
    if not validation_success:
        print("❌ HLS validation failed. Cannot proceed with further tests.")
        return
    
    # Test 2: API-based analysis
    print("\n" + "="*60)
    api_success = test_api_hls_analysis()
    
    # Test 3: Direct Flink job test
    print("\n" + "="*60)
    flink_success = test_flink_job()
    
    # Summary
    print("\n" + "="*60)
    print("📊 TEST SUMMARY")
    print("="*60)
    print(f"✅ HLS Validation: {'PASSED' if validation_success else 'FAILED'}")
    print(f"✅ API Analysis: {'PASSED' if api_success else 'FAILED'}")
    print(f"✅ Flink Job: {'PASSED' if flink_success else 'FAILED'}")
    
    if validation_success and (api_success or flink_success):
        print("\n🎉 Overall: SUCCESS - Your HLS stream can be processed!")
    else:
        print("\n❌ Overall: Some tests failed. Check the logs above.")

if __name__ == "__main__":
    main()
