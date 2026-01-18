"""
pipe_stream.framing - Frame splitting and assembly for large data transmission

This module provides automatic fragmentation of large messages into
fixed-size frames for efficient transmission over pipes.
"""

from __future__ import annotations

import uuid
import json
from typing import List, Dict, Optional, Any, AsyncGenerator
from dataclasses import dataclass
import logging

from pipe_stream.ndjson import NDJSONProtocol

logger = logging.getLogger(__name__)


class FrameAssemblyError(Exception):
    """Exception raised when frame assembly fails"""
    pass


@dataclass
class Frame:
    """
    Frame structure for fragmented data
    
    Attributes:
        message_id: UUID for message identification
        index: Frame index (0-based)
        total: Total number of frames
        payload: Frame data
    """
    message_id: str
    index: int
    total: int
    payload: str
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert frame to dictionary"""
        return {
            "type": "frame",
            "message_id": self.message_id,
            "index": self.index,
            "total": self.total,
            "payload": self.payload
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'Frame':
        """Create frame from dictionary"""
        return cls(
            message_id=data["message_id"],
            index=data["index"],
            total=data["total"],
            payload=data["payload"]
        )


class FrameSplitter:
    """
    Splits large data into fixed-size frames
    
    Handles automatic fragmentation of large messages for transmission.
    """
    
    FRAME_SIZE_LIMIT = 64 * 1024  # 64KB per frame
    
    def __init__(self, frame_size_limit: Optional[int] = None):
        """
        Initialize frame splitter
        
        Args:
            frame_size_limit: Custom frame size limit in bytes
        """
        self.frame_size_limit = frame_size_limit or self.FRAME_SIZE_LIMIT
    
    def split(self, data: str) -> List[Frame]:
        """
        Split data into frames
        
        Args:
            data: Data string to split
        
        Returns:
            List[Frame]: List of frames
        """
        if not data:
            return []
        
        # Check if splitting is needed
        if len(data) <= self.frame_size_limit:
            # Single frame
            message_id = str(uuid.uuid4())
            return [Frame(message_id, 0, 1, data)]
        
        # Calculate number of frames
        total_frames = (len(data) + self.frame_size_limit - 1) // self.frame_size_limit
        
        # Generate message ID
        message_id = str(uuid.uuid4())
        
        # Split data
        frames = []
        offset = 0
        for i in range(total_frames):
            chunk_size = min(self.frame_size_limit, len(data) - offset)
            payload = data[offset:offset + chunk_size]
            frames.append(Frame(message_id, i, total_frames, payload))
            offset += chunk_size
        
        return frames


class FrameAssembler:
    """
    Assembles fragmented frames back into complete messages
    
    Handles reconstruction of messages from multiple frames,
    including out-of-order arrival and missing frame detection.
    """
    
    def __init__(self, timeout: float = 60.0):
        """
        Initialize frame assembler
        
        Args:
            timeout: Timeout for incomplete messages in seconds
        """
        self.pending: Dict[str, Dict[int, str]] = {}
        self.totals: Dict[str, int] = {}
        self.timeout = timeout
    
    def add_frame(self, frame: Frame) -> bool:
        """
        Add a frame to the assembler
        
        Args:
            frame: Frame to add
        
        Returns:
            bool: True if frame was added successfully
        """
        if not frame.message_id or frame.total == 0:
            return False
        
        if frame.index >= frame.total:
            return False
        
        # Initialize if first frame
        if frame.message_id not in self.pending:
            self.pending[frame.message_id] = {}
            self.totals[frame.message_id] = frame.total
        else:
            # Validate consistency
            if self.totals[frame.message_id] != frame.total:
                logger.warning(f"Total mismatch for message {frame.message_id}")
                return False
        
        # Store frame (overwrites duplicates)
        self.pending[frame.message_id][frame.index] = frame.payload
        
        return True
    
    def try_assemble(self, message_id: str) -> Optional[str]:
        """
        Try to assemble complete message
        
        Args:
            message_id: Message ID to assemble
        
        Returns:
            Optional[str]: Complete message if available
        """
        if not self.is_complete(message_id):
            return None
        
        try:
            frames_dict = self.pending[message_id]
            total = self.totals[message_id]
            
            # Assemble in order
            result = []
            for i in range(total):
                if i not in frames_dict:
                    logger.error(f"Missing frame {i} for message {message_id}")
                    return None
                result.append(frames_dict[i])
            
            # Clean up
            del self.pending[message_id]
            del self.totals[message_id]
            
            return ''.join(result)
        
        except Exception as e:
            logger.error(f"Assembly failed for message {message_id}: {e}")
            # Clean up on error
            self.pending.pop(message_id, None)
            self.totals.pop(message_id, None)
            return None
    
    def is_complete(self, message_id: str) -> bool:
        """
        Check if message is complete
        
        Args:
            message_id: Message ID to check
        
        Returns:
            bool: True if all frames received
        """
        if message_id not in self.pending:
            return False
        
        total = self.totals.get(message_id, 0)
        return len(self.pending[message_id]) == total and total > 0
    
    def pending_count(self) -> int:
        """Get number of pending messages"""
        return len(self.pending)
    
    def clear(self):
        """Clear all pending messages"""
        self.pending.clear()
        self.totals.clear()


class FramingProtocol(NDJSONProtocol):
    """
    NDJSON protocol with automatic frame splitting
    
    Extends NDJSONProtocol to handle large data by automatically
    splitting into frames.
    """
    
    def __init__(self, *args, frame_size_limit: Optional[int] = None, **kwargs):
        """
        Initialize framing protocol
        
        Args:
            *args: Arguments for NDJSONProtocol
            frame_size_limit: Custom frame size limit
            **kwargs: Keyword arguments for NDJSONProtocol
        """
        super().__init__(*args, **kwargs)
        self.splitter = FrameSplitter(frame_size_limit)
        self.assembler = FrameAssembler()
    
    async def send_large_json(self, obj: Any) -> None:
        """
        Send large JSON with automatic frame splitting
        
        Args:
            obj: Python object to send
        
        Raises:
            TypeError: If object is not JSON serializable
            IOError: If write fails
        """
        # Serialize to JSON string
        try:
            data = json.dumps(obj, ensure_ascii=self.encoder.ensure_ascii)
        except (TypeError, ValueError) as e:
            raise TypeError(f"Object is not JSON serializable: {e}") from e
        
        # Check if splitting needed
        if len(data) <= self.splitter.frame_size_limit:
            # Send as single message
            await self.send_json(obj)
        else:
            # Split into frames and send
            frames = self.splitter.split(data)
            logger.info(f"Splitting large data into {len(frames)} frames")
            
            for frame in frames:
                await self.send_json(frame.to_dict())
    
    async def read_framed(self) -> AsyncGenerator[Any, None]:
        """
        Read messages with automatic frame assembly
        
        Yields:
            Any: Decoded Python objects (assembled from frames)
        
        Raises:
            IOError: If read fails
            FrameAssemblyError: If frame assembly fails
        """
        async for obj in self.read_ndjson():
            # Check if it's a frame
            if isinstance(obj, dict) and obj.get("type") == "frame":
                try:
                    frame = Frame.from_dict(obj)
                    
                    if not self.assembler.add_frame(frame):
                        logger.warning(f"Failed to add frame: {frame}")
                        continue
                    
                    # Try to assemble
                    if self.assembler.is_complete(frame.message_id):
                        assembled = self.assembler.try_assemble(frame.message_id)
                        
                        if assembled is not None:
                            # Parse assembled JSON
                            try:
                                result = json.loads(assembled)
                                yield result
                            except json.JSONDecodeError as e:
                                logger.error(f"Failed to parse assembled JSON: {e}")
                                raise FrameAssemblyError(f"Invalid assembled JSON: {e}") from e
                
                except KeyError as e:
                    logger.warning(f"Invalid frame structure: {e}")
                    continue
            else:
                # Regular message (not a frame)
                yield obj


__all__ = [
    'Frame',
    'FrameSplitter',
    'FrameAssembler',
    'FramingProtocol',
    'FrameAssemblyError'
]
