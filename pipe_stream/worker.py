"""
pipe_stream.worker - Stream parsing worker module

Python wrapper for the C++ message stream parser.
"""

from typing import TYPE_CHECKING, Any, Callable, Dict, Optional, Protocol

if TYPE_CHECKING:
    class _SupportsRead(Protocol):
        """Protocol for objects with a read method."""
        def read(self, size: int) -> bytes: ...

try:
    from pipe_stream import _worker
except ImportError:
    # Fallback before build
    _worker = None  # type: ignore

__version__ = '0.1.0'

if _worker:
    __all__ = [
        'create_worker', 'stop_worker', 'stop_all_workers', 'start_worker', 'is_worker_running',
        'create_delimiter_parser', 'create_delim_with_start_parser', 
        'create_fixed_length_parser', 'create_length_prefixed_parser', 
        'create_header_format_parser', 'WorkerHandle', 'version'
    ]
    
    WorkerHandle = _worker.WorkerHandle
    
    def create_worker(
        reader: Any,
        parser_config: Dict[str, Any],
        callback: Callable[[bytes, Optional[Dict[str, int]], Dict[str, int]], None],
        read_chunk_size: Optional[int] = None,
        drain_remaining: bool = False
    ) -> 'WorkerHandle':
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
        # If read_chunk_size not specified, get from parser_config (for fixed-length parser)
        if read_chunk_size is None:
            read_chunk_size = parser_config.get('_chunk_size', 1)
        
        return _worker.create_worker(
            reader, parser_config, callback, 
            read_chunk_size=read_chunk_size,
            drain_remaining=drain_remaining
        )
    
    def stop_worker(handle: 'WorkerHandle') -> None:
        """Stop the specified worker.
        
        Args:
            handle: Worker handle to stop.
        """
        _worker.stop_worker(handle)
    
    def stop_all_workers() -> None:
        """Stop all workers."""
        _worker.stop_all_workers()
    
    def start_worker(handle: 'WorkerHandle') -> None:
        """Start a worker (usually unnecessary as create_worker starts automatically).
        
        Note:
            This function is kept for compatibility.
            create_worker automatically starts the worker.
        
        Args:
            handle: Worker handle to start.
        """
        # Note: create_worker automatically starts, so this function is kept for compatibility
        pass
    
    def is_worker_running(handle: 'WorkerHandle') -> bool:
        """Check if worker is running (not implemented).
        
        Args:
            handle: Worker handle to check.
        
        Returns:
            bool: Always returns True (placeholder).
        
        Todo:
            Needs C++ side implementation.
        """
        # TODO: Needs C++ side implementation
        return True
    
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
        return {
            'type': 'delimiter',
            'delimiter': delimiter,
            'max_size': max_message_size
        }
    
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
        return {
            'type': 'delim_with_start',
            'start_code': start_delimiter,
            'end_delimiter': end_delimiter,
            'max_size': max_message_size
        }
    
    def create_fixed_length_parser(message_length: int) -> Dict[str, Any]:
        """Create fixed-length parser configuration.
        
        Args:
            message_length: Fixed message length in bytes.
        
        Returns:
            dict: Parser configuration dictionary.
        """
        return {
            'type': 'fixed_length',
            'message_size': message_length,
            '_chunk_size': message_length  # Fixed-length parser reads entire message at once
        }
    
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
        return {
            'type': 'length_prefixed',
            'length_field_size': length_bytes,
            'byteorder': byte_order,
            'max_size': max_message_size
        }
    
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
        return {
            'type': 'header_format',
            'struct_format': header_format,
            'length_field_index': length_field_index,
            'max_size': max_message_size
        }
    
    def version() -> str:
        """Get module version string.
        
        Returns:
            str: Version string.
        """
        return _worker.version()

else:
    __all__ = []
    
    class WorkerHandle:  # type: ignore
        """Placeholder WorkerHandle when module not built."""
        pass
    
    def create_worker(*args: Any, **kwargs: Any) -> 'WorkerHandle':
        raise ImportError("pipe_stream.worker module not built. Run 'python setup.py build' first.")
    
    def stop_worker(*args: Any, **kwargs: Any) -> None:
        raise ImportError("pipe_stream.worker module not built")
    
    def stop_all_workers(*args: Any, **kwargs: Any) -> None:
        raise ImportError("pipe_stream.worker module not built")
    
    def start_worker(*args: Any, **kwargs: Any) -> None:
        raise ImportError("pipe_stream.worker module not built")
    
    def is_worker_running(*args: Any, **kwargs: Any) -> bool:
        raise ImportError("pipe_stream.worker module not built")
    
    def create_delimiter_parser(*args: Any, **kwargs: Any) -> Dict[str, Any]:
        raise ImportError("pipe_stream.worker module not built")
    
    def create_delim_with_start_parser(*args: Any, **kwargs: Any) -> Dict[str, Any]:
        raise ImportError("pipe_stream.worker module not built")
    
    def create_fixed_length_parser(*args: Any, **kwargs: Any) -> Dict[str, Any]:
        raise ImportError("pipe_stream.worker module not built")
    
    def create_length_prefixed_parser(*args: Any, **kwargs: Any) -> Dict[str, Any]:
        raise ImportError("pipe_stream.worker module not built")
    
    def create_header_format_parser(*args: Any, **kwargs: Any) -> Dict[str, Any]:
        raise ImportError("pipe_stream.worker module not built")
    
    def version() -> str:
        return __version__
