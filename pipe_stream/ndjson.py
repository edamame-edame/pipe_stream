"""
pipe_stream.ndjson - NDJSON (Newline Delimited JSON) protocol implementation

This module provides encoding and decoding functionality for NDJSON format,
where each line represents a complete JSON object.
"""

from __future__ import annotations

import json
import asyncio
from typing import Any, AsyncGenerator, Optional, Callable
import logging

logger = logging.getLogger(__name__)


class NDJSONDecodeError(Exception):
    """Exception raised when NDJSON decoding fails"""
    pass


class NDJSONEncoder:
    """
    Encoder for NDJSON format
    
    Converts Python objects to NDJSON format (one JSON per line).
    """
    
    def __init__(self, ensure_ascii: bool = False):
        """
        Initialize NDJSON encoder
        
        Args:
            ensure_ascii: If True, escape non-ASCII characters
        """
        self.ensure_ascii = ensure_ascii
    
    def encode(self, obj: Any) -> bytes:
        """
        Encode Python object to NDJSON bytes
        
        Args:
            obj: Python object (dict, list, str, int, float, etc.)
        
        Returns:
            bytes: NDJSON formatted bytes (JSON + newline)
        
        Raises:
            TypeError: If object is not JSON serializable
        """
        try:
            json_str = json.dumps(obj, ensure_ascii=self.ensure_ascii)
            return (json_str + '\n').encode('utf-8')
        except (TypeError, ValueError) as e:
            raise TypeError(f"Object is not JSON serializable: {e}") from e


class NDJSONDecoder:
    """
    Decoder for NDJSON format
    
    Parses NDJSON lines into Python objects.
    """
    
    def decode(self, line: bytes) -> Any:
        """
        Decode NDJSON line to Python object
        
        Args:
            line: NDJSON line bytes (should not include newline)
        
        Returns:
            Any: Decoded Python object
        
        Raises:
            NDJSONDecodeError: If decoding fails
        """
        if not line or line.isspace():
            raise NDJSONDecodeError("Empty or whitespace-only line")
        
        try:
            text = line.decode('utf-8')
            return json.loads(text)
        except UnicodeDecodeError as e:
            raise NDJSONDecodeError(f"Invalid UTF-8 encoding: {e}") from e
        except json.JSONDecodeError as e:
            raise NDJSONDecodeError(f"Invalid JSON: {e}") from e


class NDJSONProtocol:
    """
    NDJSON protocol implementation for async streams
    
    Provides high-level API for sending and receiving NDJSON messages
    over asyncio streams.
    """
    
    def __init__(
        self,
        reader: Optional[asyncio.StreamReader] = None,
        writer: Optional[asyncio.StreamWriter] = None,
        ensure_ascii: bool = False,
        on_decode_error: Optional[Callable[[Exception, bytes], None]] = None
    ):
        """
        Initialize NDJSON protocol
        
        Args:
            reader: asyncio StreamReader for reading
            writer: asyncio StreamWriter for writing
            ensure_ascii: If True, escape non-ASCII characters
            on_decode_error: Optional callback for decode errors
        """
        self.reader = reader
        self.writer = writer
        self.encoder = NDJSONEncoder(ensure_ascii=ensure_ascii)
        self.decoder = NDJSONDecoder()
        self.on_decode_error = on_decode_error
    
    async def send_json(self, obj: Any) -> None:
        """
        Send Python object as NDJSON
        
        Args:
            obj: Python object to send
        
        Raises:
            TypeError: If object is not JSON serializable
            IOError: If write fails
        """
        if self.writer is None:
            raise RuntimeError("Writer not available")
        
        try:
            data = self.encoder.encode(obj)
            self.writer.write(data)
            await self.writer.drain()
        except Exception as e:
            logger.error(f"Failed to send JSON: {e}")
            raise
    
    async def read_ndjson(self) -> AsyncGenerator[Any, None]:
        """
        Read NDJSON messages from stream
        
        Yields:
            Any: Decoded Python objects
        
        Raises:
            IOError: If read fails
        """
        if self.reader is None:
            raise RuntimeError("Reader not available")
        
        while True:
            try:
                # Read one line
                line = await self.reader.readline()
                
                if not line:
                    # EOF reached
                    break
                
                # Remove trailing newline
                line = line.rstrip(b'\r\n')
                
                if not line:
                    # Empty line, skip
                    continue
                
                # Decode and yield
                try:
                    obj = self.decoder.decode(line)
                    yield obj
                except NDJSONDecodeError as e:
                    if self.on_decode_error:
                        self.on_decode_error(e, line)
                    else:
                        logger.warning(f"NDJSON decode error: {e}, line: {line[:100]}")
                        # Re-raise if no error handler
                        raise
            
            except asyncio.CancelledError:
                # Task cancelled, exit cleanly
                break
            except Exception as e:
                logger.error(f"Error reading NDJSON: {e}")
                raise
    
    async def close(self) -> None:
        """Close the writer if available"""
        if self.writer:
            try:
                self.writer.close()
                await self.writer.wait_closed()
            except Exception as e:
                logger.warning(f"Error closing writer: {e}")


__all__ = [
    'NDJSONEncoder',
    'NDJSONDecoder',
    'NDJSONProtocol',
    'NDJSONDecodeError'
]
