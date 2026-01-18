"""Type stubs for async_process module"""

import asyncio
from typing import Optional, Dict, Any, AsyncGenerator, Union, List, Callable
from pathlib import Path

from .stream import StreamEvent, StreamFilter
from .monitoring import ProcessStats

class AsyncProcess:
    """Unified asynchronous process management"""
    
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
        **kwargs: Any
    ) -> None: ...
    
    async def __aenter__(self) -> "AsyncProcess": ...
    async def __aexit__(self, exc_type: Any, exc_val: Any, exc_tb: Any) -> bool: ...
    
    async def start(self) -> None: ...
    async def close(self) -> None: ...
    
    @property
    def pid(self) -> Optional[int]: ...
    
    @property
    def returncode(self) -> Optional[int]: ...
    
    def is_running(self) -> bool: ...
    
    async def wait(self, timeout: Optional[float] = None) -> int: ...
    
    # Communication
    async def send_json(self, data: Any) -> None: ...
    async def read_json(self, timeout: Optional[float] = None) -> Any: ...
    async def communicate(self, data: Any, timeout: Optional[float] = None) -> Any: ...
    
    # Streaming
    async def stream(self) -> AsyncGenerator[StreamEvent, None]: ...
    def create_filter(
        self,
        channel: Optional[str] = None,
        pattern: Optional[str] = None,
        predicate: Optional[Callable[[StreamEvent], bool]] = None
    ) -> StreamFilter: ...
    
    # Monitoring
    def get_stats(self) -> Optional[ProcessStats]: ...
    def is_monitor_available(self) -> bool: ...
