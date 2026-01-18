"""
pipe_stream.manager - Advanced server handle manager with auto-attach and configuration

Provides a manager class that automatically attaches workers to child processes
with name-based instance management and dictionary-based configuration.
"""

from typing import Any, Callable, Dict, List, Optional, Union
import threading

from .base import BaseServerHandle
from pipe_stream import server, worker


class AutoAttachServerHandle(BaseServerHandle):
    """Server handle with automatic worker attachment and configuration.
    
    This class extends BaseServerHandle to provide:
    - Automatic worker attachment when child processes are registered
    - Name-based instance management (like logging module)
    - Dictionary-based configuration (like logging.dictConfig)
    
    Example:
        # Configuration-based initialization
        config = {
            'watchdog_timeout': 0.5,
            'pipes': {
                'stdout': {
                    'parser': {'type': 'delimiter', 'delimiter': b'\\n'},
                    'enabled': True
                },
                'stderr': {
                    'parser': {'type': 'delimiter', 'delimiter': b'\\n'},
                    'enabled': True
                }
            }
        }
        
        server = AutoAttachServerHandle.from_config(config)
        child_id = server.register_child(process)
        # Workers automatically attached to stdout and stderr!
    """
    
    def __init__(self, handle: Any = None, 
                 pipe_configs: Optional[Dict[str, Dict[str, Any]]] = None,
                 watchdog_timeout: Optional[float] = None):
        """Initialize with optional automatic pipe attachment configuration.
        
        Args:
            handle: ServerHandle from pipe_stream.server.create_server().
                   If None, creates a new server handle.
            pipe_configs: Dictionary mapping pipe names to their configurations.
                         Each config should have 'parser' and optional 'enabled' keys.
            watchdog_timeout: Optional timeout in seconds for message processing.
        """
        if handle is None:
            handle = server.create_server()
        
        super().__init__(handle, watchdog_timeout=watchdog_timeout)
        
        # Store pipe configurations for auto-attachment
        self._pipe_configs = pipe_configs or {}
        self._auto_attach_lock = threading.Lock()
    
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
        
        Example:
            config = {
                'watchdog_timeout': 0.5,
                'pipes': {
                    'stdout': {
                        'parser': {'type': 'delimiter', 'delimiter': b'\\n'},
                        'enabled': True
                    }
                }
            }
            server = AutoAttachServerHandle.from_config(config)
        """
        watchdog_timeout = config.get('watchdog_timeout')
        pipe_configs = config.get('pipes', {})
        
        return cls(
            handle=None,
            pipe_configs=pipe_configs,
            watchdog_timeout=watchdog_timeout
        )
    
    def register_child(self, process: Any, auto_attach: bool = True) -> int:
        """Register a child process with optional automatic worker attachment.
        
        Args:
            process: asyncio.subprocess.Process object.
            auto_attach: If True, automatically attach workers based on pipe_configs.
        
        Returns:
            int: Child process ID.
        """
        child_id = super().register_child(process)
        
        if auto_attach and self._pipe_configs:
            self._auto_attach_workers(child_id)
        
        return child_id
    
    def _auto_attach_workers(self, child_id: int) -> None:
        """Automatically attach workers to child based on pipe configurations.
        
        Args:
            child_id: Child process ID.
        """
        import asyncio
        
        with self._auto_attach_lock:
            for pipe_name, pipe_config in self._pipe_configs.items():
                # Check if pipe is enabled
                if not pipe_config.get('enabled', True):
                    continue
                
                # Get parser configuration
                parser_config = pipe_config.get('parser')
                if not parser_config:
                    continue
                
                try:
                    # Convert parser config to worker format if needed
                    worker_parser_config = self._convert_parser_config(parser_config)
                    
                    # Get the reader for the pipe
                    try:
                        reader = self._get_pipe_reader(child_id, pipe_name)
                    except Exception as e:
                        # If we can't get a synchronous reader, create AsyncReader wrapper
                        process = self.get_process(child_id)
                        
                        if pipe_name == 'stdout' and process.stdout:
                            stream = process.stdout
                        elif pipe_name == 'stderr' and process.stderr:
                            stream = process.stderr
                        else:
                            raise ValueError(f"Cannot access {pipe_name} for child {child_id}")
                        
                        # Create AsyncReader wrapper
                        class AsyncReader:
                            def __init__(self, stream_reader):
                                self._reader = stream_reader
                                self._loop = asyncio.get_event_loop()
                            
                            def read(self, size: int) -> bytes:
                                import concurrent.futures
                                future = asyncio.run_coroutine_threadsafe(
                                    self._reader.read(size), self._loop
                                )
                                return future.result()
                        
                        reader = AsyncReader(stream)
                    
                    # Attach worker
                    self.attach_worker(child_id, pipe_name, worker_parser_config, reader)
                except Exception as e:
                    import sys
                    print(f"[Warning] Failed to auto-attach worker for child {child_id} "
                          f"pipe {pipe_name}: {e}", file=sys.stderr)
    
    def _convert_parser_config(self, parser_config: Dict[str, Any]) -> Dict[str, Any]:
        """Convert parser configuration to worker module format.
        
        Args:
            parser_config: Parser configuration dictionary.
        
        Returns:
            Dict[str, Any]: Parser configuration in worker module format.
        """
        parser_type = parser_config.get('type')
        
        if parser_type == 'delimiter':
            delimiter = parser_config.get('delimiter', b'\n')
            if isinstance(delimiter, str):
                delimiter = delimiter.encode('utf-8')
            
            max_size = parser_config.get('max_message_size', parser_config.get('max_size', 1048576))
            return worker.create_delimiter_parser(delimiter, max_size)
        
        elif parser_type == 'fixed_length':
            message_size = parser_config.get('message_size')
            return worker.create_fixed_length_parser(message_size)
        
        elif parser_type == 'length_prefixed':
            length_field_size = parser_config.get('length_field_size')
            max_size = parser_config.get('max_message_size', parser_config.get('max_size', 1048576))
            return worker.create_length_prefixed_parser(length_field_size, max_size)
        
        elif parser_type == 'delim_with_start':
            start_delimiter = parser_config.get('start_delimiter', parser_config.get('start_code', b''))
            end_delimiter = parser_config.get('end_delimiter', b'')
            
            if isinstance(start_delimiter, str):
                start_delimiter = start_delimiter.encode('utf-8')
            if isinstance(end_delimiter, str):
                end_delimiter = end_delimiter.encode('utf-8')
            
            max_size = parser_config.get('max_message_size', parser_config.get('max_size', 1048576))
            return worker.create_delim_with_start_parser(start_delimiter, end_delimiter, max_size)
        
        elif parser_type == 'header_format':
            struct_format = parser_config.get('struct_format')
            length_field_index = parser_config.get('length_field_index')
            max_size = parser_config.get('max_message_size', parser_config.get('max_size', 1048576))
            return worker.create_header_format_parser(struct_format, length_field_index, max_size)
        
        else:
            # Return as-is if already in worker format
            return parser_config
    
    def on_message(self, child_id: int, pipe_name: str, message: bytes,
                   metadata: Optional[Dict[str, int]], 
                   stats: Dict[str, int]) -> None:
        """Default message handler (does nothing).
        
        Override this method in subclasses to implement custom message handling.
        
        Args:
            child_id: Child process ID.
            pipe_name: Pipe name.
            message: Message bytes.
            metadata: Message metadata.
            stats: Statistics.
        """
        pass


class ServerHandleManager:
    """Manager for named server handle instances (similar to logging module).
    
    Provides centralized management of server handles with name-based access,
    hierarchical naming, and configuration support.
    
    Example:
        # Get or create server handles by name
        manager = ServerHandleManager.get_instance()
        
        # Create from config
        config = {
            'servers': {
                'main_server': {
                    'watchdog_timeout': 0.5,
                    'pipes': {
                        'stdout': {'parser': {'type': 'delimiter', 'delimiter': b'\\n'}}
                    }
                }
            }
        }
        manager.configure(config)
        
        # Get server by name
        server = manager.get_server('main_server')
        
        # Or use factory function
        server = get_server('main_server')
    """
    
    _instance: Optional['ServerHandleManager'] = None
    _lock = threading.Lock()
    
    def __init__(self):
        """Initialize the server handle manager."""
        self._servers: Dict[str, AutoAttachServerHandle] = {}
        self._configs: Dict[str, Dict[str, Any]] = {}
        self._server_lock = threading.Lock()
    
    @classmethod
    def get_instance(cls) -> 'ServerHandleManager':
        """Get the singleton manager instance.
        
        Returns:
            ServerHandleManager: The singleton manager instance.
        """
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = cls()
        return cls._instance
    
    def configure(self, config: Dict[str, Any]) -> None:
        """Configure servers from dictionary (like logging.dictConfig).
        
        Args:
            config: Configuration dictionary with 'servers' key mapping
                   server names to their configurations.
        
        Example:
            config = {
                'servers': {
                    'app_server': {
                        'watchdog_timeout': 0.5,
                        'pipes': {
                            'stdout': {'parser': {'type': 'delimiter', 'delimiter': b'\\n'}}
                        }
                    },
                    'monitor_server': {
                        'watchdog_timeout': 1.0,
                        'pipes': {
                            'stderr': {'parser': {'type': 'delimiter', 'delimiter': b'\\n'}}
                        }
                    }
                }
            }
            manager.configure(config)
        """
        servers_config = config.get('servers', {})
        
        with self._server_lock:
            for name, server_config in servers_config.items():
                self._configs[name] = server_config
                
                # If server already exists, don't recreate it
                # Users should call reset() first if they want to recreate
                if name not in self._servers:
                    self._servers[name] = AutoAttachServerHandle.from_config(server_config)
    
    def get_server(self, name: str, 
                   config: Optional[Dict[str, Any]] = None) -> AutoAttachServerHandle:
        """Get or create a named server handle.
        
        Args:
            name: Server name (can use dot notation for hierarchy, e.g., 'app.worker1').
            config: Optional configuration to use if server doesn't exist.
        
        Returns:
            AutoAttachServerHandle: The named server handle.
        
        Example:
            server = manager.get_server('my_app')
            server = manager.get_server('my_app.worker', config={'watchdog_timeout': 0.5})
        """
        with self._server_lock:
            if name not in self._servers:
                # Check if we have a stored config
                server_config = self._configs.get(name, config)
                
                if server_config:
                    self._servers[name] = AutoAttachServerHandle.from_config(server_config)
                else:
                    # Create with default configuration
                    self._servers[name] = AutoAttachServerHandle()
            
            return self._servers[name]
    
    def get_all_servers(self) -> Dict[str, AutoAttachServerHandle]:
        """Get all registered server handles.
        
        Returns:
            Dict[str, AutoAttachServerHandle]: Dictionary of all server handles.
        """
        with self._server_lock:
            return self._servers.copy()
    
    def remove_server(self, name: str) -> None:
        """Remove a named server handle.
        
        Args:
            name: Server name to remove.
        """
        with self._server_lock:
            self._servers.pop(name, None)
            self._configs.pop(name, None)
    
    def reset(self) -> None:
        """Reset the manager, removing all server handles."""
        with self._server_lock:
            self._servers.clear()
            self._configs.clear()


# Module-level convenience functions (like logging module)
def get_server(name: str, config: Optional[Dict[str, Any]] = None) -> AutoAttachServerHandle:
    """Get or create a named server handle (convenience function).
    
    Args:
        name: Server name.
        config: Optional configuration.
    
    Returns:
        AutoAttachServerHandle: The named server handle.
    
    Example:
        server = get_server('my_app')
        child_id = server.register_child(process)
    """
    return ServerHandleManager.get_instance().get_server(name, config)


def configure_servers(config: Dict[str, Any]) -> None:
    """Configure servers from dictionary (convenience function).
    
    Args:
        config: Configuration dictionary.
    
    Example:
        configure_servers({
            'servers': {
                'app': {'watchdog_timeout': 0.5, 'pipes': {...}}
            }
        })
    """
    ServerHandleManager.get_instance().configure(config)


def reset_manager() -> None:
    """Reset the server manager (convenience function)."""
    ServerHandleManager.get_instance().reset()


__all__ = [
    'AutoAttachServerHandle',
    'ServerHandleManager',
    'get_server',
    'configure_servers',
    'reset_manager'
]
