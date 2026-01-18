"""Type stubs for pipe_stream.server module."""

from typing import Any, List

__version__: str

class ServerHandle:
    """Handle to a pipe server managing multiple child processes."""
    ...

def create_server() -> ServerHandle:
    """Create a server handle (manages multiple child processes).
    
    Returns:
        ServerHandle: Server handle object.
    """
    ...

def register_child(handle: ServerHandle, process: Any) -> int:
    """Register a child process.
    
    Args:
        handle: Server handle.
        process: asyncio.subprocess.Process object.
    
    Returns:
        int: Child process ID.
    """
    ...

def attach_worker(
    handle: ServerHandle, 
    child_id: int, 
    pipe_name: str, 
    worker_handle: Any
) -> None:
    """Attach a worker to a child process pipe (stdin/stdout/stderr).
    
    Args:
        handle: Server handle.
        child_id: Child process ID.
        pipe_name: Pipe name ('stdin', 'stdout', or 'stderr').
        worker_handle: Worker handle to attach.
    """
    ...

def detach_worker(handle: ServerHandle, child_id: int, pipe_name: str) -> None:
    """Detach a worker from a pipe.
    
    Args:
        handle: Server handle.
        child_id: Child process ID.
        pipe_name: Pipe name ('stdin', 'stdout', or 'stderr').
    """
    ...

def unregister_child(handle: ServerHandle, child_id: int) -> None:
    """Unregister a child process.
    
    Args:
        handle: Server handle.
        child_id: Child process ID.
    """
    ...

def get_children(handle: ServerHandle) -> List[int]:
    """Get list of registered child process IDs.
    
    Args:
        handle: Server handle.
    
    Returns:
        List[int]: List of child process IDs.
    """
    ...

def get_process(handle: ServerHandle, child_id: int) -> Any:
    """Get the Process object for a child.
    
    Args:
        handle: Server handle.
        child_id: Child process ID.
    
    Returns:
        Process object.
    """
    ...

def version() -> str:
    """Get module version string.
    
    Returns:
        str: Version string.
    """
    ...
