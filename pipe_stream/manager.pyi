"""Type stubs for pipe_stream.manager module."""

from typing import Any, Callable, Dict, List, Optional
from pipe_stream.base import BaseServerHandle

class AutoAttachServerHandle(BaseServerHandle):
    """Server handle with automatic worker attachment and configuration.
    
    This class extends BaseServerHandle to provide:
    - Automatic worker attachment when child processes are registered
    - Name-based instance management (like logging module)
    - Dictionary-based configuration (like logging.dictConfig)
    """
    
    _pipe_configs: Dict[str, Dict[str, Any]]
    _auto_attach_lock: Any
    
    def __init__(
        self,
        handle: Optional[Any] = None,
        pipe_configs: Optional[Dict[str, Dict[str, Any]]] = None,
        watchdog_timeout: Optional[float] = None
    ) -> None:
        """Initialize with optional automatic pipe attachment configuration.
        
        Args:
            handle: ServerHandle from pipe_stream.server.create_server().
                   If None, creates a new server handle.
            pipe_configs: Dictionary mapping pipe names to their configurations.
                         Each config should have 'parser' and optional 'enabled' keys.
            watchdog_timeout: Optional timeout in seconds for message processing.
        """
        ...
    
    @classmethod
    def from_config(cls, config: Dict[str, Any]) -> 'AutoAttachServerHandle':
        """Create server handle from dictionary configuration.
        
        Args:
            config: Configuration dictionary with keys:
                - watchdog_timeout: Optional float for watchdog timeout
                - pipes: Dict mapping pipe names to pipe configurations
                  Each pipe config has:
                    - parser: Parser configuration dict
                    - enabled: Boolean (default True)
        
        Returns:
            AutoAttachServerHandle: Configured server handle instance.
        """
        ...
    
    def register_child(self, process: Any, auto_attach: bool = True) -> int:
        """Register a child process with optional automatic worker attachment.
        
        Args:
            process: asyncio.subprocess.Process object.
            auto_attach: If True, automatically attach workers based on pipe_configs.
        
        Returns:
            int: Child process ID.
        """
        ...
    
    def _auto_attach_workers(self, child_id: int) -> None:
        """Automatically attach workers to child based on pipe configurations.
        
        Args:
            child_id: Child process ID.
        """
        ...
    
    def _convert_parser_config(self, parser_config: Dict[str, Any]) -> Dict[str, Any]:
        """Convert parser configuration to worker module format.
        
        Args:
            parser_config: Parser configuration dictionary.
        
        Returns:
            Dict[str, Any]: Parser configuration in worker module format.
        """
        ...
    
    def on_message(
        self,
        child_id: int,
        pipe_name: str,
        message: bytes,
        metadata: Optional[Dict[str, int]],
        stats: Dict[str, int]
    ) -> None:
        """Default message handler (does nothing).
        
        Override this method in subclasses to implement custom message handling.
        
        Args:
            child_id: Child process ID.
            pipe_name: Pipe name.
            message: Message bytes.
            metadata: Message metadata.
            stats: Statistics.
        """
        ...


class ServerHandleManager:
    """Manager for named server handle instances (similar to logging module).
    
    Provides centralized management of server handles with name-based access,
    hierarchical naming, and configuration support.
    """
    
    _instance: Optional['ServerHandleManager']
    _servers: Dict[str, AutoAttachServerHandle]
    _configs: Dict[str, Dict[str, Any]]
    _server_lock: Any
    
    def __init__(self) -> None:
        """Initialize the server handle manager."""
        ...
    
    @classmethod
    def get_instance(cls) -> 'ServerHandleManager':
        """Get the singleton manager instance.
        
        Returns:
            ServerHandleManager: The singleton manager instance.
        """
        ...
    
    def configure(self, config: Dict[str, Any]) -> None:
        """Configure servers from dictionary (like logging.dictConfig).
        
        Args:
            config: Configuration dictionary with 'servers' key mapping
                   server names to their configurations.
        """
        ...
    
    def get_server(
        self,
        name: str,
        config: Optional[Dict[str, Any]] = None
    ) -> AutoAttachServerHandle:
        """Get or create a named server handle.
        
        Args:
            name: Server name (can use dot notation for hierarchy, e.g., 'app.worker1').
            config: Optional configuration to use if server doesn't exist.
        
        Returns:
            AutoAttachServerHandle: The named server handle.
        """
        ...
    
    def get_all_servers(self) -> Dict[str, AutoAttachServerHandle]:
        """Get all registered server handles.
        
        Returns:
            Dict[str, AutoAttachServerHandle]: Dictionary of all server handles.
        """
        ...
    
    def remove_server(self, name: str) -> None:
        """Remove a named server handle.
        
        Args:
            name: Server name to remove.
        """
        ...
    
    def reset(self) -> None:
        """Reset the manager, removing all server handles."""
        ...


def get_server(name: str, config: Optional[Dict[str, Any]] = None) -> AutoAttachServerHandle:
    """Get or create a named server handle (convenience function).
    
    Args:
        name: Server name.
        config: Optional configuration.
    
    Returns:
        AutoAttachServerHandle: The named server handle.
    """
    ...


def configure_servers(config: Dict[str, Any]) -> None:
    """Configure servers from dictionary (convenience function).
    
    Args:
        config: Configuration dictionary with 'servers' key.
    """
    ...


def reset_manager() -> None:
    """Reset the server manager (convenience function)."""
    ...


__all__: list[str]
