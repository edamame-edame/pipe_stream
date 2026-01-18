"""Type stubs for pipe_stream.worker module."""

from typing import Any, Callable, Dict, Optional, Protocol

__version__: str

class WorkerHandle:
    """Handle to a running stream parser worker thread."""
    
    def start(self) -> None:
        """Start the worker thread (usually called automatically)."""
        ...
    
    def stop(self) -> None:
        """Stop the worker thread and wait for completion."""
        ...

class _SupportsRead(Protocol):
    """Protocol for objects with a read method."""
    
    def read(self, size: int) -> bytes:
        """Read up to size bytes from the stream."""
        ...

def create_worker(
    reader: _SupportsRead,
    parser_config: Dict[str, Any],
    callback: Callable[[bytes, Optional[Dict[str, int]], Dict[str, int]], None],
    read_chunk_size: Optional[int] = None,
    drain_remaining: bool = False
) -> WorkerHandle:
    """Create and start a stream parsing worker.
    
    Args:
        reader: Object with read(n) method.
        parser_config: Parser configuration dictionary.
        callback: Callback function for received messages.
        read_chunk_size: Number of bytes to read at once (auto-detect if None).
        drain_remaining: Process remaining buffer on stop.
    
    Returns:
        WorkerHandle: Worker handle object.
    """
    ...

def stop_worker(handle: WorkerHandle) -> None:
    """Stop the specified worker.
    
    Args:
        handle: Worker handle to stop.
    """
    ...

def stop_all_workers() -> None:
    """Stop all workers."""
    ...

def start_worker(handle: WorkerHandle) -> None:
    """Start a worker (usually unnecessary as create_worker starts automatically).
    
    Note:
        This function is kept for compatibility.
        create_worker automatically starts the worker.
    
    Args:
        handle: Worker handle to start.
    """
    ...

def is_worker_running(handle: WorkerHandle) -> bool:
    """Check if worker is running (not implemented).
    
    Args:
        handle: Worker handle to check.
    
    Returns:
        bool: Always returns True (placeholder).
    """
    ...

def create_delimiter_parser(
    delimiter: bytes = b'\n',
    max_message_size: int = 1048576
) -> Dict[str, Any]:
    """Create delimiter parser configuration.
    
    Args:
        delimiter: Message delimiter (default: newline).
        max_message_size: Maximum message size in bytes.
    
    Returns:
        dict: Parser configuration dictionary.
    """
    ...

def create_delim_with_start_parser(
    start_delimiter: bytes, 
    end_delimiter: bytes, 
    max_message_size: int = 1048576
) -> Dict[str, Any]:
    """Create start-end delimiter parser configuration.
    
    Args:
        start_delimiter: Message start delimiter.
        end_delimiter: Message end delimiter.
        max_message_size: Maximum message size in bytes.
    
    Returns:
        dict: Parser configuration dictionary.
    """
    ...

def create_fixed_length_parser(message_length: int) -> Dict[str, Any]:
    """Create fixed-length parser configuration.
    
    Args:
        message_length: Fixed message length in bytes.
    
    Returns:
        dict: Parser configuration dictionary.
    """
    ...

def create_length_prefixed_parser(
    length_bytes: int = 4, 
    byte_order: str = 'big',
    max_message_size: int = 10485760
) -> Dict[str, Any]:
    """Create length-prefixed parser configuration.
    
    Args:
        length_bytes: Length field size in bytes (1, 2, 4, or 8).
        byte_order: Byte order ('big' or 'little').
        max_message_size: Maximum message size in bytes.
    
    Returns:
        dict: Parser configuration dictionary.
    """
    ...

def create_header_format_parser(
    header_format: str,
    length_field_index: int = 0,
    max_message_size: int = 10485760
) -> Dict[str, Any]:
    """Create header format parser configuration.
    
    Args:
        header_format: struct format string (e.g., 'BBH' for 1+1+2 bytes).
        length_field_index: Index of length field in header.
        max_message_size: Maximum message size in bytes.
    
    Returns:
        dict: Parser configuration dictionary.
    """
    ...

def version() -> str:
    """Get module version string.
    
    Returns:
        str: Version string.
    """
    ...
