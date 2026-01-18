"""Type stubs for pipe_stream.base module."""

from typing import Any, Dict, List, Optional
from abc import ABC, abstractmethod

class BaseServerHandle(ABC):
    """Base class for server handle with overridable message handling."""
    
    _handle: Any
    _child_callbacks: Dict[int, Dict[str, Any]]
    
    def __init__(self, handle: Any) -> None:
        """Initialize with a C++ server handle."""
        ...
    
    @property
    def handle(self) -> Any:
        """Get the underlying C++ handle."""
        ...
    
    def register_child(self, process: Any) -> int:
        """Register a child process."""
        ...
    
    def attach_worker(self, child_id: int, pipe_name: str, 
                     parser_config: Dict[str, Any]) -> None:
        """Attach a worker to a child process pipe with custom callback."""
        ...
    
    def detach_worker(self, child_id: int, pipe_name: str) -> None:
        """Detach a worker from a pipe."""
        ...
    
    def unregister_child(self, child_id: int) -> None:
        """Unregister a child process."""
        ...
    
    def get_children(self) -> List[int]:
        """Get list of registered child process IDs."""
        ...
    
    def get_process(self, child_id: int) -> Any:
        """Get the Process object for a child."""
        ...
    
    @abstractmethod
    def on_message(self, child_id: int, pipe_name: str, message: bytes,
                   metadata: Optional[Dict[str, int]], 
                   stats: Dict[str, int]) -> None:
        """Handle a message from a child process (override this)."""
        ...

class BaseClientHandle(ABC):
    """Base class for client handle with overridable message handling."""
    
    _handle: Any
    _pipe_callbacks: Dict[str, Any]
    
    def __init__(self, handle: Any) -> None:
        """Initialize with a C++ client handle."""
        ...
    
    @property
    def handle(self) -> Any:
        """Get the underlying C++ handle."""
        ...
    
    def attach_worker(self, pipe_name: str, parser_config: Dict[str, Any]) -> None:
        """Attach a worker to a pipe with custom callback."""
        ...
    
    def detach_worker(self, pipe_name: str) -> None:
        """Detach a worker from a pipe."""
        ...
    
    def get_worker(self, pipe_name: str) -> Optional[Any]:
        """Get the worker attached to a specific pipe."""
        ...
    
    def get_workers(self) -> Dict[str, Any]:
        """Get dictionary of all attached workers."""
        ...
    
    @abstractmethod
    def on_message(self, pipe_name: str, message: bytes,
                   metadata: Optional[Dict[str, int]], 
                   stats: Dict[str, int]) -> None:
        """Handle a message from a pipe (override this)."""
        ...

__all__: List[str]
