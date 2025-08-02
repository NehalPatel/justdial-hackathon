import os
import time
from concurrent.futures import ThreadPoolExecutor
import threading

class SimpleProcessSegment:
    """Simulates the MapFunction from Flink"""

    def map(self, ts_path):
        """
        Process each .ts segment file path
        Returns tuple of (file_path, file_exists)
        """
        thread_id = threading.current_thread().name
        file_exists = os.path.exists(ts_path)

        print(f"[{thread_id}] Processing: {ts_path} - Exists: {file_exists}")

        # Simulate some processing time
        time.sleep(0.5)

        return (ts_path, file_exists)

def process_segments_parallel(segment_paths, parallelism=4):
    """
    Process segments in parallel (simulates Flink's parallel processing)
    """
    processor = SimpleProcessSegment()
    results = []

    print(f"🔄 Processing {len(segment_paths)} segments with parallelism={parallelism}")
    print("="*60)

    # Use ThreadPoolExecutor to simulate Flink's parallel processing
    with ThreadPoolExecutor(max_workers=parallelism, thread_name_prefix="Worker") as executor:
        # Submit all tasks
        future_to_path = {
            executor.submit(processor.map, path): path
            for path in segment_paths
        }

        # Collect results as they complete
        for future in future_to_path:
            try:
                result = future.result()
                results.append(result)
                print(f"✅ Result: {result}")
            except Exception as e:
                path = future_to_path[future]
                print(f"❌ Error processing {path}: {str(e)}")
                results.append((path, False))

    return results

def main():
    """Main function to test segment processing"""
    print("🚀 Simple Segment Processing Test")
    print("="*50)

    # Same segment paths as in the Flink code
    segment_paths = [
        'stream_data/720p_000.ts',
        'stream_data/720p_001.ts',
        'stream_data/720p_002.ts',
        'stream_data/720p_003.ts'
    ]

    print(f"📦 Segment files to process:")
    for i, path in enumerate(segment_paths, 1):
        exists = "✅" if os.path.exists(path) else "❌"
        print(f"   {i}. {path} {exists}")

    print(f"\n⚙️  Starting parallel processing...")
    start_time = time.time()

    # Process segments in parallel
    results = process_segments_parallel(segment_paths, parallelism=4)

    end_time = time.time()
    processing_time = end_time - start_time

    # Display results
    print(f"\n📊 Processing Results:")
    print("="*40)
    print(f"⏱️  Total processing time: {processing_time:.2f} seconds")
    print(f"📦 Total segments processed: {len(results)}")

    successful = len([r for r in results if r[1] == True])
    failed = len([r for r in results if r[1] == False])

    print(f"✅ Successful: {successful}")
    print(f"❌ Failed: {failed}")

    print(f"\n📋 Detailed Results:")
    for i, (path, exists) in enumerate(results, 1):
        status = "EXISTS" if exists else "NOT FOUND"
        print(f"   {i}. {os.path.basename(path)} - {status}")

    # Simulate what Flink would output
    print(f"\n🔍 Flink-style Output:")
    for path, exists in results:
        print(f"({path}, {exists})")

    print(f"\n✅ Test completed successfully!")

    return results

if __name__ == "__main__":
    main()
