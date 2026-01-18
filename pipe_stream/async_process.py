"""
Unified asynchronous process management with advanced features

This module provides the AsyncProcess class which integrates:
- NDJSON communication protocol
- Automatic frame splitting for large data
- Unified stdout/stderr streaming
- Process resource monitoring

Classes:
    AsyncProcess: High-level async subprocess with advanced features
"""

from __future__ import annotations

import asyncio
import logging
from typing import Optional, Dict, Any, AsyncGenerator, Union, List
from pathlib import Path

from .ndjson import NDJSONProtocol
from .framing import FramingProtocol
from .stream import UnifiedStream, StreamEvent, StreamFilter
from .monitoring import ProcessMonitor, ProcessStats

__all__ = ["AsyncProcess"]

logger = logging.getLogger(__name__)


class AsyncProcess:
    """
    Unified asynchronous process management
    
    Combines NDJSON/framing communication, unified streaming, and monitoring
    into a single high-level interface.
    
    Features:
        - NDJSON communication for structured data exchange
        - Automatic frame splitting for large data (>64KB)
        - Unified stdout/stderr stream with timestamps
        - Real-time process monitoring (CPU/memory/threads/IO)
        - Async/await interface
    
    Example:
        >>> async with AsyncProcess(['python', 'worker.py']) as proc:
        ...     # Send structured data
        ...     await proc.send_json({'command': 'process', 'data': [1, 2, 3]})
        ...     
        ...     # Receive response
        ...     response = await proc.read_json()
        ...     
        ...     # Monitor resources
        ...     stats = proc.get_stats()
        ...     print(f"CPU: {stats.cpu_percent:.1f}%")
        ...     
        ...     # Stream output
        ...     async for event in proc.stream():
        ...         print(f"[{event.channel}] {event.data}")
    """
    
    def __init__(
        self,
        args: Union[str, List[str]],
        *,
        cwd: Optional[Union[str, Path]] = None,
        env: Optional[Dict[str, str]] = None,
        enable_monitoring: bool = True,
        enable_framing: bool = True,
        decode_output: bool = True,
        encoding: str = "utf-8",
        **kwargs
    ):
        """
        Initialize AsyncProcess
        
        Args:
            args: Command and arguments (string or list)
            cwd: Working directory for subprocess
            env: Environment variables
            enable_monitoring: Enable process resource monitoring
            enable_framing: Enable automatic frame splitting for large data
            decode_output: Decode stdout/stderr to strings
            encoding: Text encoding for output
            **kwargs: Additional arguments for asyncio.create_subprocess_exec
        """
        self._args = args if isinstance(args, list) else [args]
        self._cwd = str(cwd) if cwd else None
        self._env = env
        self._enable_monitoring = enable_monitoring
        self._enable_framing = enable_framing
        self._decode_output = decode_output
        self._encoding = encoding
        self._kwargs = kwargs
        
        self._process: Optional[asyncio.subprocess.Process] = None
        self._protocol: Optional[Union[NDJSONProtocol, FramingProtocol]] = None
        self._stream: Optional[UnifiedStream] = None
        self._monitor: Optional[ProcessMonitor] = None
        
        self._started = False
        self._closed = False
    
    async def __aenter__(self):
        """Async context manager entry"""
        await self.start()
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Async context manager exit"""
        await self.close()
        return False
    
    async def start(self) -> None:
        """
        Start the subprocess
        
        Raises:
            RuntimeError: If already started
        """
        if self._started:
            raise RuntimeError("Process already started")
        
        # Create subprocess
        self._process = await asyncio.create_subprocess_exec(
            *self._args,
            stdin=asyncio.subprocess.PIPE,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
            cwd=self._cwd,
            env=self._env,
            **self._kwargs
        )
        
        # Initialize communication protocol
        if self._enable_framing:
            self._protocol = FramingProtocol(
                reader=self._process.stdout,
                writer=self._process.stdin
            )
        else:
            self._protocol = NDJSONProtocol(
                reader=self._process.stdout,
                writer=self._process.stdin
            )
        
        # Initialize unified stream
        self._stream = UnifiedStream(
            stdout_reader=self._process.stdout,
            stderr_reader=self._process.stderr,
            decode=self._decode_output,
            encoding=self._encoding
        )
        
        # Initialize process monitor
        if self._enable_monitoring:
            try:
                self._monitor = ProcessMonitor(self._process.pid)
            except Exception as e:
                logger.warning(f"Failed to initialize process monitor: {e}")
                self._monitor = None
        
        self._started = True
        logger.info(f"Process started: PID={self._process.pid}, args={self._args}")
    
    async def close(self) -> None:
        """
        Close the subprocess gracefully
        
        Attempts graceful shutdown, then forceful termination if needed.
        """
        if self._closed:
            return
        
        if self._process is not None:
            try:
                # Close stdin to signal completion
                if self._process.stdin and not self._process.stdin.is_closing():
                    self._process.stdin.close()
                    await self._process.stdin.wait_closed()
                
                # Wait for process to exit (with timeout)
                try:
                    await asyncio.wait_for(self._process.wait(), timeout=5.0)
                except asyncio.TimeoutError:
                    logger.warning(f"Process {self._process.pid} did not exit, terminating")
                    self._process.terminate()
                    
                    # Wait for termination
                    try:
                        await asyncio.wait_for(self._process.wait(), timeout=2.0)
                    except asyncio.TimeoutError:
                        logger.warning(f"Process {self._process.pid} did not terminate, killing")
                        self._process.kill()
                        await self._process.wait()
                
                logger.info(f"Process closed: PID={self._process.pid}, returncode={self._process.returncode}")
            
            except Exception as e:
                logger.error(f"Error closing process: {e}")
        
        self._closed = True
    
    @property
    def pid(self) -> Optional[int]:
        """Get process ID"""
        return self._process.pid if self._process else None
    
    @property
    def returncode(self) -> Optional[int]:
        """Get process return code (None if still running)"""
        return self._process.returncode if self._process else None
    
    def is_running(self) -> bool:
        """Check if process is running"""
        if not self._started or self._process is None:
            return False
        return self._process.returncode is None
    
    async def wait(self, timeout: Optional[float] = None) -> int:
        """
        Wait for process to complete
        
        Args:
            timeout: Maximum time to wait in seconds
            
        Returns:
            Process exit code
            
        Raises:
            asyncio.TimeoutError: If timeout expires
            RuntimeError: If process not started
        """
        if not self._started or self._process is None:
            raise RuntimeError("Process not started")
        
        if timeout is not None:
            await asyncio.wait_for(self._process.wait(), timeout=timeout)
        else:
            await self._process.wait()
        
        return self._process.returncode
    
    # ========================================================================
    # Communication methods
    # ========================================================================
    
    async def send_json(self, data: Any) -> None:
        """
        Send JSON data to subprocess
        
        Automatically uses framing for large data if enabled.
        
        Args:
            data: Data to send (must be JSON serializable)
            
        Raises:
            RuntimeError: If process not started
        """
        if not self._started or self._protocol is None:
            raise RuntimeError("Process not started")
        
        if isinstance(self._protocol, FramingProtocol):
            await self._protocol.send_large_json(data)
        else:
            await self._protocol.send_json(data)
    
    async def read_json(self, timeout: Optional[float] = None) -> Any:
        """
        Read JSON data from subprocess
        
        Automatically handles frame reassembly if needed.
        
        Args:
            timeout: Maximum time to wait in seconds
            
        Returns:
            Decoded JSON data
            
        Raises:
            asyncio.TimeoutError: If timeout expires
            RuntimeError: If process not started
        """
        if not self._started or self._protocol is None:
            raise RuntimeError("Process not started")
        
        if isinstance(self._protocol, FramingProtocol):
            if timeout is not None:
                return await asyncio.wait_for(
                    self._protocol.read_framed().__anext__(),
                    timeout=timeout
                )
            else:
                return await self._protocol.read_framed().__anext__()
        else:
            if timeout is not None:
                return await asyncio.wait_for(
                    self._protocol.read_ndjson().__anext__(),
                    timeout=timeout
                )
            else:
                return await self._protocol.read_ndjson().__anext__()
    
    async def communicate(
        self,
        data: Any,
        timeout: Optional[float] = None
    ) -> Any:
        """
        Send data and wait for response
        
        Args:
            data: Data to send
            timeout: Maximum time to wait for response
            
        Returns:
            Response data
        """
        await self.send_json(data)
        return await self.read_json(timeout=timeout)
    
    # ========================================================================
    # Streaming methods
    # ========================================================================
    
    async def stream(self) -> AsyncGenerator[StreamEvent, None]:
        """
        Get unified stream of stdout/stderr events
        
        Yields:
            StreamEvent with channel, timestamp, and data
            
        Raises:
            RuntimeError: If process not started
        """
        if not self._started or self._stream is None:
            raise RuntimeError("Process not started")
        
        async for event in self._stream.stream():
            yield event
    
    def create_filter(
        self,
        channel: Optional[str] = None,
        pattern: Optional[str] = None,
        predicate: Optional[callable] = None
    ) -> StreamFilter:
        """
        Create a stream filter
        
        Args:
            channel: Filter by channel ('stdout' or 'stderr')
            pattern: Filter by regex pattern in data
            predicate: Custom filter function
            
        Returns:
            StreamFilter instance
        """
        channels = {channel} if channel else None
        return StreamFilter(
            channels=channels,
            pattern=pattern,
            predicate=predicate
        )
    
    # ========================================================================
    # Monitoring methods
    # ========================================================================
    
    def get_stats(self) -> Optional[ProcessStats]:
        """
        Get current process statistics
        
        Returns:
            ProcessStats with CPU/memory/thread/IO info, or None if monitoring disabled
        """
        if self._monitor is None:
            return None
        
        try:
            return self._monitor.get_stats()
        except Exception as e:
            logger.error(f"Failed to get process stats: {e}")
            return None
    
    def is_monitor_available(self) -> bool:
        """Check if process monitoring is available"""
        return self._monitor is not None
