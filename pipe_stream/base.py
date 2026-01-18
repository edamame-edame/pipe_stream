"""
pipe_stream.base - Base classes for extensible server/client handles

Provides Python-side base classes that wrap C++ handles and allow
inheritance with custom message handling callbacks.
"""

from typing import Any, Callable, Dict, List, Optional
from abc import ABC, abstractmethod
import os
import threading
import time
import sys
import atexit
import weakref
import warnings


class _FileDescriptorReader:
    """Wrapper for reading from a file descriptor synchronously.
    
    This is used to wrap asyncio pipe handles for synchronous reading
    by the worker threads.
    """
    
    def __init__(self, fd: int):
        """Initialize with a file descriptor.
        
        Args:
            fd: File descriptor to read from.
        """
        self._fd = fd
    
    def read(self, size: int) -> bytes:
        """Read from the file descriptor.
        
        Args:
            size: Number of bytes to read.
        
        Returns:
            bytes: Data read from the file descriptor.
        """
        return os.read(self._fd, size)


class BaseServerHandle(ABC):
    """Base class for server handle with overridable message handling.
    
    Inherit from this class to implement custom command handlers.
    The C++ functionality cannot be overridden, but you can add
    message/command handling logic by overriding on_message().
    
    Example:
        class MyServer(BaseServerHandle):
            def on_message(self, child_id: int, pipe_name: str, 
                          message: bytes, metadata: Optional[Dict], stats: Dict):
                # Custom message handling logic
                if message.startswith(b'CMD:'):
                    self.handle_command(child_id, message)
    """
    
    def __init__(self, handle: Any, watchdog_timeout: Optional[float] = None):
        """Initialize with a C++ server handle.
        
        Args:
            handle: ServerHandle from pipe_stream.server.create_server()
            watchdog_timeout: Optional timeout in seconds for message processing.
                            If set, a warning will be issued if on_message takes longer.
        """
        self._handle = handle
        self._child_callbacks: Dict[int, Dict[str, Callable]] = {}
        self._child_workers: Dict[int, Dict[str, Any]] = {}  # Store worker handles
        self._watchdog_timeout = watchdog_timeout
        self._watchdog_lock = threading.Lock()
        self._watchdog_active: Dict[str, float] = {}  # Track active message processing
        
        # Register cleanup check at exit
        self._cleanup_registered = False
        self._register_cleanup()
    
    def _register_cleanup(self):
        """Register cleanup function to run at exit."""
        if not self._cleanup_registered:
            self._cleanup_registered = True
            # Use weakref to avoid keeping object alive
            weak_self = weakref.ref(self)
            
            def cleanup_check():
                obj = weak_self()
                if obj is not None and obj._child_workers:
                    children = list(obj._child_workers.keys())
                    try:
                        warnings.warn(
                            f"BaseServerHandle destroyed with {len(children)} child(ren) still registered. "
                            f"Auto-cleanup in progress...",
                            ResourceWarning,
                            stacklevel=2
                        )
                    except:
                        pass
                    
                    # Clean up each child
                    for child_id in children:
                        try:
                            obj.unregister_child(child_id)
                        except Exception:
                            pass
            
            atexit.register(cleanup_check)
    
    @property
    def handle(self) -> Any:
        """Get the underlying C++ handle."""
        return self._handle
    
    def register_child(self, process: Any) -> int:
        """Register a child process.
        
        Args:
            process: asyncio.subprocess.Process object.
        
        Returns:
            int: Child process ID.
        """
        from pipe_stream import server
        return server.register_child(self._handle, process)
    
    def attach_worker(self, child_id: int, pipe_name: str, 
                     parser_config: Dict[str, Any],
                     reader: Any = None) -> None:
        """Attach a worker to a child process pipe with custom callback.
        
        Args:
            child_id: Child process ID.
            pipe_name: Pipe name ('stdin', 'stdout', or 'stderr').
            parser_config: Parser configuration dictionary.
            reader: Optional reader object with read() method. 
                   If not provided, will attempt to extract from process.
        """
        from pipe_stream import server, worker
        
        # Create callback that routes to on_message with optional watchdog
        def callback(message: bytes, metadata: Optional[Dict[str, int]], 
                    stats: Dict[str, int]) -> None:
            if self._watchdog_timeout:
                self._call_with_watchdog(child_id, pipe_name, message, metadata, stats)
            else:
                self.on_message(child_id, pipe_name, message, metadata, stats)
        
        # Store callback reference
        if child_id not in self._child_callbacks:
            self._child_callbacks[child_id] = {}
        self._child_callbacks[child_id][pipe_name] = callback
        
        # Get reader if not provided
        if reader is None:
            reader = self._get_pipe_reader(child_id, pipe_name)
        
        # Create worker with our callback
        worker_handle = worker.create_worker(reader, parser_config, callback)
        
        # Store worker handle
        if child_id not in self._child_workers:
            self._child_workers[child_id] = {}
        self._child_workers[child_id][pipe_name] = worker_handle
        
        # Attach to server
        server.attach_worker(self._handle, child_id, pipe_name, worker_handle)
    
    def detach_worker(self, child_id: int, pipe_name: str) -> None:
        """Detach a worker from a pipe.
        
        Args:
            child_id: Child process ID.
            pipe_name: Pipe name.
        """
        from pipe_stream import server, worker
        
        # Stop worker first
        if child_id in self._child_workers:
            worker_handle = self._child_workers[child_id].get(pipe_name)
            if worker_handle:
                worker.stop_worker(worker_handle)
                self._child_workers[child_id].pop(pipe_name, None)
        
        # Detach from server
        server.detach_worker(self._handle, child_id, pipe_name)
        
        # Clean up callback reference
        if child_id in self._child_callbacks:
            self._child_callbacks[child_id].pop(pipe_name, None)
    
    def unregister_child(self, child_id: int) -> None:
        """Unregister a child process.
        
        Args:
            child_id: Child process ID.
        """
        from pipe_stream import server, worker
        
        # Stop all workers for this child
        if child_id in self._child_workers:
            for pipe_name, worker_handle in list(self._child_workers[child_id].items()):
                worker.stop_worker(worker_handle)
            self._child_workers.pop(child_id, None)
        
        # Unregister from server
        server.unregister_child(self._handle, child_id)
        
        # Clean up all callbacks for this child
        self._child_callbacks.pop(child_id, None)
    
    def get_children(self) -> List[int]:
        """Get list of registered child process IDs.
        
        Returns:
            List[int]: List of child process IDs.
        """
        from pipe_stream import server
        return server.get_children(self._handle)
    
    def get_process(self, child_id: int) -> Any:
        """Get the Process object for a child.
        
        Args:
            child_id: Child process ID.
        
        Returns:
            Process object.
        """
        from pipe_stream import server
        return server.get_process(self._handle, child_id)
    
    def _get_pipe_reader(self, child_id: int, pipe_name: str) -> Any:
        """Get the reader for a child's pipe.
        
        Args:
            child_id: Child process ID.
            pipe_name: Pipe name.
        
        Returns:
            Reader object with read() method.
        """
        import io
        import os
        process = self.get_process(child_id)
        
        # Get the underlying transport and extract file descriptor/handle
        if pipe_name == 'stdout':
            stream = process.stdout
        elif pipe_name == 'stderr':
            stream = process.stderr
        else:
            raise ValueError(f"Cannot read from {pipe_name}")
        
        # Extract file descriptor from asyncio.StreamReader
        if hasattr(stream, '_transport'):
            transport = stream._transport
            if hasattr(transport, '_pipe'):
                # Windows: _pipe is a Handle object
                pipe_handle = transport._pipe
                if hasattr(pipe_handle, 'fileno'):
                    fd = pipe_handle.fileno()
                    # Create a synchronous file object from the file descriptor
                    # Note: We must not close this fd as it's owned by asyncio
                    return _FileDescriptorReader(fd)
        
        raise RuntimeError(f"Cannot extract file descriptor from {pipe_name}")
    
    def _call_with_watchdog(self, child_id: int, pipe_name: str, message: bytes,
                           metadata: Optional[Dict[str, int]], 
                           stats: Dict[str, int]) -> None:
        """Call on_message with watchdog timeout monitoring.
        
        Args:
            child_id: Child process ID.
            pipe_name: Pipe name.
            message: Message data.
            metadata: Optional metadata dictionary.
            stats: Statistics dictionary.
        """
        key = f"{child_id}:{pipe_name}"
        start_time = time.time()
        
        with self._watchdog_lock:
            self._watchdog_active[key] = start_time
        
        try:
            self.on_message(child_id, pipe_name, message, metadata, stats)
            
            elapsed = time.time() - start_time
            if elapsed > self._watchdog_timeout:
                print(f"[Watchdog Warning] on_message for child {child_id} pipe {pipe_name} "
                      f"took {elapsed:.3f}s (timeout: {self._watchdog_timeout}s)", 
                      file=sys.stderr)
        finally:
            with self._watchdog_lock:
                self._watchdog_active.pop(key, None)
    
    @abstractmethod
    def on_message(self, child_id: int, pipe_name: str, message: bytes,
                   metadata: Optional[Dict[str, int]], 
                   stats: Dict[str, int]) -> None:
        """Handle a message from a child process.
        
        Override this method to implement custom message handling logic.
        
        Args:
            child_id: Child process ID that sent the message.
            pipe_name: Pipe name ('stdout' or 'stderr').
            message: Message payload (bytes).
            metadata: Optional message metadata (sequence_id, timestamp_ns).
            stats: Statistics (message count, etc.).
        """
        pass


class BaseClientHandle(ABC):
    """Base class for client handle with overridable message handling.
    
    Inherit from this class to implement custom command handlers.
    The C++ functionality cannot be overridden, but you can add
    message/command handling logic by overriding on_message().
    
    Example:
        class MyClient(BaseClientHandle):
            def on_message(self, pipe_name: str, message: bytes, 
                          metadata: Optional[Dict], stats: Dict):
                # Custom message handling logic
                if message.startswith(b'CMD:'):
                    self.handle_command(message)
    """
    
    def __init__(self, handle: Any, watchdog_timeout: Optional[float] = None):
        """Initialize with a C++ client handle.
        
        Args:
            handle: ClientHandle from pipe_stream.client.create_client()
            watchdog_timeout: Optional timeout in seconds for message processing.
                            If set, a warning will be issued if on_message takes longer.
        """
        self._handle = handle
        self._pipe_callbacks: Dict[str, Callable] = {}
        self._pipe_workers: Dict[str, Any] = {}  # Store worker handles
        self._watchdog_timeout = watchdog_timeout
        self._watchdog_lock = threading.Lock()
        self._watchdog_active: Dict[str, float] = {}  # Track active message processing
        
        # Register cleanup check at exit
        self._cleanup_registered = False
        self._register_cleanup()
    
    def _register_cleanup(self):
        """Register cleanup function to run at exit."""
        if not self._cleanup_registered:
            self._cleanup_registered = True
            # Use weakref to avoid keeping object alive
            weak_self = weakref.ref(self)
            
            def cleanup_check():
                obj = weak_self()
                if obj is not None and obj._pipe_workers:
                    pipes = list(obj._pipe_workers.keys())
                    try:
                        warnings.warn(
                            f"BaseClientHandle destroyed with {len(pipes)} pipe(s) still attached. "
                            f"Auto-cleanup in progress...",
                            ResourceWarning,
                            stacklevel=2
                        )
                    except:
                        pass
                    
                    # Clean up each pipe worker
                    for pipe_name in pipes:
                        try:
                            obj.detach_worker(pipe_name)
                        except Exception:
                            pass
            
            atexit.register(cleanup_check)
    
    @property
    def handle(self) -> Any:
        """Get the underlying C++ handle."""
        return self._handle
    
    def attach_worker(self, pipe_name: str, parser_config: Dict[str, Any],
                     reader: Any = None) -> None:
        """Attach a worker to a pipe with custom callback.
        
        Args:
            pipe_name: Pipe name ('stdin', 'stdout', or 'stderr').
            parser_config: Parser configuration dictionary.
            reader: Optional reader object with read() method.
                   If not provided, uses sys.stdin/stdout/stderr.buffer.
        """
        from pipe_stream import client, worker
        import sys
        
        # Create callback that routes to on_message with optional watchdog
        def callback(message: bytes, metadata: Optional[Dict[str, int]], 
                    stats: Dict[str, int]) -> None:
            if self._watchdog_timeout:
                self._call_with_watchdog(pipe_name, message, metadata, stats)
            else:
                self.on_message(pipe_name, message, metadata, stats)
        
        # Store callback reference
        self._pipe_callbacks[pipe_name] = callback
        
        # Get the appropriate pipe
        if reader is None:
            if pipe_name == 'stdin':
                reader = sys.stdin.buffer
            elif pipe_name == 'stdout':
                reader = sys.stdout.buffer
            elif pipe_name == 'stderr':
                reader = sys.stderr.buffer
            else:
                raise ValueError(f"Invalid pipe name: {pipe_name}")
        
        # Create worker with our callback
        worker_handle = worker.create_worker(reader, parser_config, callback)
        
        # Store worker handle
        self._pipe_workers[pipe_name] = worker_handle
        
        # Attach to client
        client.attach_worker(self._handle, pipe_name, worker_handle)
    
    def detach_worker(self, pipe_name: str) -> None:
        """Detach a worker from a pipe.
        
        Args:
            pipe_name: Pipe name.
        """
        from pipe_stream import client, worker
        
        # Stop worker first
        worker_handle = self._pipe_workers.get(pipe_name)
        if worker_handle:
            worker.stop_worker(worker_handle)
            self._pipe_workers.pop(pipe_name, None)
        
        # Detach from client
        client.detach_worker(self._handle, pipe_name)
        
        # Clean up callback reference
        self._pipe_callbacks.pop(pipe_name, None)
    
    def get_worker(self, pipe_name: str) -> Optional[Any]:
        """Get the worker attached to a specific pipe.
        
        Args:
            pipe_name: Pipe name.
        
        Returns:
            Worker handle if attached, None otherwise.
        """
        from pipe_stream import client
        return client.get_worker(self._handle, pipe_name)
    
    def get_workers(self) -> Dict[str, Any]:
        """Get dictionary of all attached workers.
        
        Returns:
            Dict[str, Any]: Dictionary mapping pipe names to worker handles.
        """
        from pipe_stream import client
        return client.get_workers(self._handle)
    
    def _call_with_watchdog(self, pipe_name: str, message: bytes,
                           metadata: Optional[Dict[str, int]], 
                           stats: Dict[str, int]) -> None:
        """Call on_message with watchdog timeout monitoring.
        
        Args:
            pipe_name: Pipe name.
            message: Message data.
            metadata: Optional metadata dictionary.
            stats: Statistics dictionary.
        """
        start_time = time.time()
        
        with self._watchdog_lock:
            self._watchdog_active[pipe_name] = start_time
        
        try:
            self.on_message(pipe_name, message, metadata, stats)
            
            elapsed = time.time() - start_time
            if elapsed > self._watchdog_timeout:
                print(f"[Watchdog Warning] on_message for pipe {pipe_name} "
                      f"took {elapsed:.3f}s (timeout: {self._watchdog_timeout}s)", 
                      file=sys.stderr)
        finally:
            with self._watchdog_lock:
                self._watchdog_active.pop(pipe_name, None)
    
    @abstractmethod
    def on_message(self, pipe_name: str, message: bytes,
                   metadata: Optional[Dict[str, int]], 
                   stats: Dict[str, int]) -> None:
        """Handle a message from a pipe.
        
        Override this method to implement custom message handling logic.
        
        Args:
            pipe_name: Pipe name that received the message.
            message: Message payload (bytes).
            metadata: Optional message metadata (sequence_id, timestamp_ns).
            stats: Statistics (message count, etc.).
        """
        pass


__all__ = ['BaseServerHandle', 'BaseClientHandle']
