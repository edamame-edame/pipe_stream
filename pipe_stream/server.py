"""
pipe_stream.server - PipeServer for managing child processes (1:N communication)
"""

from typing import Any, List

try:
    from pipe_stream import _server
except ImportError:
    _server = None  # type: ignore

__version__ = '0.1.0'

if _server:
    __all__ = [
        'create_server', 'register_child', 'attach_worker', 'detach_worker',
        'unregister_child', 'get_children', 'get_process', 'ServerHandle', 'version'
    ]
    
    ServerHandle = _server.ServerHandle
    
    def create_server() -> 'ServerHandle':
        """Create a server handle (manages multiple child processes)."""
        return _server.create_server()
    
    def register_child(handle: 'ServerHandle', process: Any) -> int:
        """Register a child process. Pass asyncio.subprocess.Process. Returns: child_id."""
        return _server.register_child(handle, process)
    
    def attach_worker(handle: 'ServerHandle', child_id: int, pipe_name: str, worker_handle: Any) -> None:
        """Attach a worker to a child process pipe (stdin/stdout/stderr)."""
        _server.attach_worker(handle, child_id, pipe_name, worker_handle)
    
    def detach_worker(handle: 'ServerHandle', child_id: int, pipe_name: str) -> None:
        """Detach a worker from a pipe."""
        _server.detach_worker(handle, child_id, pipe_name)
    
    def unregister_child(handle: 'ServerHandle', child_id: int) -> None:
        """Unregister a child process."""
        _server.unregister_child(handle, child_id)
    
    def get_children(handle: 'ServerHandle') -> List[int]:
        """Get list of registered child process IDs."""
        return list(_server.get_children(handle))
    
    def get_process(handle: 'ServerHandle', child_id: int) -> Any:
        """Get the Process object for a child."""
        return _server.get_process(handle, child_id)
    
    def version() -> str:
        """Get module version string."""
        return _server.version()

else:
    __all__ = []
    
    class ServerHandle:  # type: ignore
        """Placeholder ServerHandle when module not built."""
        pass
    
    def create_server(*args: Any, **kwargs: Any) -> 'ServerHandle':
        raise ImportError("pipe_stream.server module not built")
    
    def register_child(*args, **kwargs):
        raise ImportError("pipe_stream.server module not built")
    
    def attach_worker(*args, **kwargs):
        raise ImportError("pipe_stream.server module not built")
    
    def detach_worker(*args, **kwargs):
        raise ImportError("pipe_stream.server module not built")
    
    def unregister_child(*args, **kwargs):
        raise ImportError("pipe_stream.server module not built")
    
    def get_children(*args, **kwargs):
        raise ImportError("pipe_stream.server module not built")
    
    def get_process(*args, **kwargs):
        raise ImportError("pipe_stream.server module not built")
    
    def version():
        return __version__
