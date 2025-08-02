import os
from pyflink.datastream import StreamExecutionEnvironment
from pyflink.common.typeinfo import Types
from pyflink.datastream.functions import MapFunction

# Set up Flink environment
env = StreamExecutionEnvironment.get_execution_environment()
env.set_parallelism(4)

class SimpleProcessSegment(MapFunction):
    def map(self, ts_path):
        """
        Process each .ts segment file path
        Returns tuple of (file_path, file_exists)
        """
        file_exists = os.path.exists(ts_path)
        print(f"Processing: {ts_path} - Exists: {file_exists}")
        return (ts_path, file_exists)

def main():
    """Main function to run the Flink job"""

    segment_paths = [
        'stream_data/720p_000.ts',
        'stream_data/720p_001.ts',
        'stream_data/720p_002.ts',
        'stream_data/720p_003.ts'
    ]

    # Create data stream from collection
    ds = env.from_collection(segment_paths, type_info=Types.STRING())

    # Apply the processing function
    results = ds.map(
        SimpleProcessSegment(),
        output_type=Types.TUPLE([Types.STRING(), Types.BOOLEAN()])
    )

    # Print results
    results.print()

    # Execute the job
    env.execute("Simple Segment Test")

if __name__ == "__main__":
    main()
