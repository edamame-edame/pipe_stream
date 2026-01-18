"""Type stubs for pipe_stream.client module."""

from typing import Any, Dict, Optional

__version__: str

class ClientHandle:
    """Handle to a pipe client communicating via sys.stdin/stdout/stderr."""
    ...

def create_client() -> ClientHandle:
    """Create a client handle (uses own stdin/stdout/stderr).
    
    Returns:
        ClientHandle: Client handle object.
    """
    ...

def attach_worker(
    handle: ClientHandle, 
    pipe_name: str, 
    worker_handle: Any
) -> None:
    """Attach a worker to a pipe (stdin/stdout/stderr).
    
    Args:
        handle: Client handle.
        pipe_name: Pipe name ('stdin', 'stdout', or 'stderr').
        worker_handle: Worker handle to attach.
    """
    ...

def detach_worker(handle: ClientHandle, pipe_name: str) -> None:
    """Detach a worker from a pipe.
    
    Args:
        handle: Client handle.
        pipe_name: Pipe name ('stdin', 'stdout', or 'stderr').
    """
    ...

def get_worker(handle: ClientHandle, pipe_name: str) -> Optional[Any]:
    """Get the worker attached to a specific pipe.
    
    Args:
        handle: Client handle.
        pipe_name: Pipe name ('stdin', 'stdout', or 'stderr').
    
    Returns:
        Worker handle if attached, None otherwise.
    """
    ...

def get_workers(handle: ClientHandle) -> Dict[str, Any]:
    """Get dictionary of all attached workers.
    
    Args:
        handle: Client handle.
    
    Returns:
        Dict[str, Any]: Dictionary mapping pipe names to worker handles.
    """
    ...

def version() -> str:
    """Get module version string.
    
    Returns:
        str: Version string.
    """
    ...
