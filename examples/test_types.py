"""Test type checking with pipe_stream."""

from pipe_stream import worker
from typing import Optional, Dict

def callback(message: bytes, metadata: Optional[Dict[str, int]], stats: Dict[str, int]) -> None:
    """Example callback with proper type hints."""
    print(f"Message: {message}")
    if metadata:
        print(f"Metadata: {metadata}")
    print(f"Stats: {stats}")

# Create parser config
parser_config = worker.create_delimiter_parser(b'\n', max_message_size=1024)

# Type checker should understand these
handle: worker.WorkerHandle  # Should not cause "undefined" error
version_str: str = worker.version()

# All functions should have proper type hints
worker.stop_all_workers()  # Should be recognized
