"""
pipe_stream.stream - Unified stdout/stderr stream processing

This module provides integrated stream handling for stdout and stderr,
maintaining temporal order and preventing deadlocks.
"""

from __future__ import annotations

import asyncio
import time
from typing import AsyncGenerator, Optional, Callable, Literal
from dataclasses import dataclass
import logging

logger = logging.getLogger(__name__)


@dataclass
class StreamEvent:
    """
    Stream event with channel identification and timestamp
    
    Attributes:
        channel: Stream channel ('stdout' or 'stderr')
        timestamp: Event timestamp in seconds
        data: Stream data (str or bytes)
    """
    channel: Literal["stdout", "stderr"]
    timestamp: float
    data: str | bytes
    
    def __lt__(self, other):
        """Compare by timestamp for sorting"""
        return self.timestamp < other.timestamp


class UnifiedStream:
    """
    Unified stream handler for stdout and stderr
    
    Manages concurrent reading from both stdout and stderr streams,
    maintaining temporal order and preventing deadlocks through
    asynchronous task management.
    """
    
    def __init__(
        self,
        stdout_reader: Optional[asyncio.StreamReader] = None,
        stderr_reader: Optional[asyncio.StreamReader] = None,
        decode: bool = True,
        encoding: str = 'utf-8',
        errors: str = 'replace'
    ):
        """
        Initialize unified stream
        
        Args:
            stdout_reader: asyncio StreamReader for stdout
            stderr_reader: asyncio StreamReader for stderr
            decode: If True, decode bytes to str
            encoding: Text encoding for decoding
            errors: Error handling for decoding
        """
        self.stdout_reader = stdout_reader
        self.stderr_reader = stderr_reader
        self.decode = decode
        self.encoding = encoding
        self.errors = errors
        
        self._queue: asyncio.Queue[Optional[StreamEvent]] = asyncio.Queue()
        self._tasks: list[asyncio.Task] = []
        self._running = False
    
    async def stream(self) -> AsyncGenerator[StreamEvent, None]:
        """
        Get unified stream of stdout/stderr events
        
        Yields:
            StreamEvent: Events in timestamp order
        
        Raises:
            RuntimeError: If no readers available
        """
        if not self.stdout_reader and not self.stderr_reader:
            raise RuntimeError("No stream readers available")
        
        # Start reading tasks
        await self._start_reading()
        
        # Start completion checker
        checker_task = asyncio.create_task(self._check_all_done())
        
        try:
            while True:
                # Get event from queue
                event = await self._queue.get()
                
                if event is None:
                    # Sentinel value indicating end of streams
                    break
                
                yield event
        finally:
            # Cleanup
            await self._stop_reading()
            # Cancel checker if still running
            if not checker_task.done():
                checker_task.cancel()
                try:
                    await checker_task
                except asyncio.CancelledError:
                    pass
    
    async def _start_reading(self):
        """Start reading tasks for stdout and stderr"""
        if self._running:
            return
        
        self._running = True
        
        # Create tasks for available streams
        if self.stdout_reader:
            task = asyncio.create_task(
                self._read_stream(self.stdout_reader, "stdout")
            )
            self._tasks.append(task)
        
        if self.stderr_reader:
            task = asyncio.create_task(
                self._read_stream(self.stderr_reader, "stderr")
            )
            self._tasks.append(task)
    
    async def _stop_reading(self):
        """Stop all reading tasks"""
        if not self._running:
            return
        
        self._running = False
        
        # Cancel all tasks
        for task in self._tasks:
            if not task.done():
                task.cancel()
        
        # Wait for cancellation
        if self._tasks:
            await asyncio.gather(*self._tasks, return_exceptions=True)
        
        self._tasks.clear()
    
    async def _read_stream(
        self,
        reader: asyncio.StreamReader,
        channel: Literal["stdout", "stderr"]
    ):
        """
        Read from a stream and push events to queue
        
        Args:
            reader: Stream reader
            channel: Channel name
        """
        try:
            while self._running:
                # Read line from stream
                line = await reader.readline()
                
                if not line:
                    # EOF reached
                    break
                
                # Decode if requested
                if self.decode:
                    try:
                        data = line.decode(self.encoding, errors=self.errors)
                    except Exception as e:
                        logger.warning(
                            f"Failed to decode {channel} data: {e}"
                        )
                        data = line  # Keep as bytes
                else:
                    data = line
                
                # Create event with timestamp
                event = StreamEvent(
                    channel=channel,
                    timestamp=time.time(),
                    data=data
                )
                
                # Add to queue
                await self._queue.put(event)
        
        except asyncio.CancelledError:
            # Task cancelled, exit cleanly
            pass
        except Exception as e:
            logger.error(f"Error reading from {channel}: {e}")
    
    async def _check_all_done(self):
        """Check if all reading tasks are complete and send sentinel"""
        # Wait for all tasks to complete
        if self._tasks:
            await asyncio.gather(*self._tasks, return_exceptions=True)
        
        # All tasks complete, send sentinel
        await self._queue.put(None)
    
    def is_running(self) -> bool:
        """Check if stream reading is active"""
        return self._running


class StreamFilter:
    """
    Filter for stream events
    
    Allows selective processing of stream events based on channel,
    patterns, or custom predicates.
    """
    
    def __init__(
        self,
        channels: Optional[set[Literal["stdout", "stderr"]]] = None,
        pattern: Optional[str] = None,
        predicate: Optional[Callable[[StreamEvent], bool]] = None
    ):
        """
        Initialize stream filter
        
        Args:
            channels: Set of channels to include (None = all)
            pattern: Text pattern to match (substring)
            predicate: Custom filter function
        """
        self.channels = channels
        self.pattern = pattern
        self.predicate = predicate
    
    def matches(self, event: StreamEvent) -> bool:
        """
        Check if event matches filter
        
        Args:
            event: Event to check
        
        Returns:
            bool: True if event matches filter
        """
        # Check channel filter
        if self.channels and event.channel not in self.channels:
            return False
        
        # Check pattern filter
        if self.pattern:
            data_str = event.data if isinstance(event.data, str) else str(event.data)
            if self.pattern not in data_str:
                return False
        
        # Check custom predicate
        if self.predicate and not self.predicate(event):
            return False
        
        return True
    
    async def filter_stream(
        self,
        stream: AsyncGenerator[StreamEvent, None]
    ) -> AsyncGenerator[StreamEvent, None]:
        """
        Filter stream events
        
        Args:
            stream: Input stream
        
        Yields:
            StreamEvent: Filtered events
        """
        async for event in stream:
            if self.matches(event):
                yield event


__all__ = [
    'StreamEvent',
    'UnifiedStream',
    'StreamFilter'
]
