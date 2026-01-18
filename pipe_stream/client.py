"""
pipe_stream.client - PipeClient for communicating via sys.stdin/stdout/stderr (1:1 communication)
"""

from typing import Any, Dict, Optional

try:
    from pipe_stream import _client
except ImportError:
    _client = None  # type: ignore

__version__ = '0.1.0'

if _client:
    __all__ = [
        'create_client', 'attach_worker', 'detach_worker', 
        'get_worker', 'get_workers', 'ClientHandle', 'version'
    ]
    
    ClientHandle = _client.ClientHandle
    
    def create_client() -> 'ClientHandle':
        """Create a client handle (uses own stdin/stdout/stderr)."""
        return _client.create_client()
    
    def attach_worker(handle: 'ClientHandle', pipe_name: str, worker_handle: Any) -> None:
        """Attach a worker to a pipe (stdin/stdout/stderr)."""
        _client.attach_worker(handle, pipe_name, worker_handle)
    
    def detach_worker(handle: 'ClientHandle', pipe_name: str) -> None:
        """Detach a worker from a pipe."""
        _client.detach_worker(handle, pipe_name)
    
    def get_worker(handle: 'ClientHandle', pipe_name: str) -> Optional[Any]:
        """Get the worker attached to a specific pipe."""
        return _client.get_worker(handle, pipe_name)
    
    def get_workers(handle: 'ClientHandle') -> Dict[str, Any]:
        """Get dictionary of all attached workers."""
        return _client.get_workers(handle)
    
    def version() -> str:
        """Get module version string."""
        return _client.version()

else:
    __all__ = []
    
    class ClientHandle:  # type: ignore
        """Placeholder ClientHandle when module not built."""
        pass
    
    def create_client(*args: Any, **kwargs: Any) -> 'ClientHandle':
        raise ImportError("pipe_stream.client module not built")
    
    def attach_worker(*args: Any, **kwargs: Any) -> None:
        raise ImportError("pipe_stream.client module not built")
    
    def detach_worker(*args: Any, **kwargs: Any) -> None:
        raise ImportError("pipe_stream.client module not built")
    
    def get_worker(*args: Any, **kwargs: Any) -> Optional[Any]:
        raise ImportError("pipe_stream.client module not built")
    
    def get_workers(*args: Any, **kwargs: Any) -> Dict[str, Any]:
        raise ImportError("pipe_stream.client module not built")
    
    def version():
        return __version__
