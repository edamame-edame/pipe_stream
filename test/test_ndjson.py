"""
Test suite for pipe_stream.ndjson module
"""

import pytest
import asyncio
import json
from io import BytesIO

from pipe_stream.ndjson import (
    NDJSONEncoder,
    NDJSONDecoder,
    NDJSONProtocol,
    NDJSONDecodeError
)


class TestNDJSONEncoder:
    """Test NDJSONEncoder class"""
    
    def test_encode_simple_dict(self):
        """Test encoding a simple dictionary"""
        encoder = NDJSONEncoder()
        obj = {"key": "value", "number": 42}
        result = encoder.encode(obj)
        
        assert result.endswith(b'\n')
        parsed = json.loads(result.decode('utf-8').strip())
        assert parsed == obj
    
    def test_encode_list(self):
        """Test encoding a list"""
        encoder = NDJSONEncoder()
        obj = [1, 2, 3, "four"]
        result = encoder.encode(obj)
        
        assert result.endswith(b'\n')
        parsed = json.loads(result.decode('utf-8').strip())
        assert parsed == obj
    
    def test_encode_unicode(self):
        """Test encoding Unicode characters (Japanese)"""
        encoder = NDJSONEncoder(ensure_ascii=False)
        obj = {"message": "こんにちは", "emoji": "🎉"}
        result = encoder.encode(obj)
        
        parsed = json.loads(result.decode('utf-8').strip())
        assert parsed == obj
    
    def test_encode_with_newline_in_value(self):
        """Test encoding JSON with newline in value"""
        encoder = NDJSONEncoder()
        obj = {"text": "line1\nline2\nline3"}
        result = encoder.encode(obj)
        
        # Should be single line (newline escaped)
        assert result.count(b'\n') == 1  # Only trailing newline
        parsed = json.loads(result.decode('utf-8').strip())
        assert parsed == obj
    
    def test_encode_not_serializable(self):
        """Test encoding non-serializable object"""
        encoder = NDJSONEncoder()
        obj = {"func": lambda x: x}
        
        with pytest.raises(TypeError):
            encoder.encode(obj)


class TestNDJSONDecoder:
    """Test NDJSONDecoder class"""
    
    def test_decode_valid_json(self):
        """Test decoding valid JSON"""
        decoder = NDJSONDecoder()
        line = b'{"key": "value", "number": 42}'
        result = decoder.decode(line)
        
        assert result == {"key": "value", "number": 42}
    
    def test_decode_unicode(self):
        """Test decoding Unicode JSON"""
        decoder = NDJSONDecoder()
        line = '{"message": "こんにちは"}'.encode('utf-8')
        result = decoder.decode(line)
        
        assert result == {"message": "こんにちは"}
    
    def test_decode_invalid_json(self):
        """Test decoding invalid JSON"""
        decoder = NDJSONDecoder()
        line = b'{invalid json}'
        
        with pytest.raises(NDJSONDecodeError):
            decoder.decode(line)
    
    def test_decode_invalid_utf8(self):
        """Test decoding invalid UTF-8"""
        decoder = NDJSONDecoder()
        line = b'\xff\xfe invalid utf8'
        
        with pytest.raises(NDJSONDecodeError):
            decoder.decode(line)
    
    def test_decode_empty_line(self):
        """Test decoding empty line"""
        decoder = NDJSONDecoder()
        
        with pytest.raises(NDJSONDecodeError):
            decoder.decode(b'')
    
    def test_decode_whitespace_only(self):
        """Test decoding whitespace-only line"""
        decoder = NDJSONDecoder()
        
        with pytest.raises(NDJSONDecodeError):
            decoder.decode(b'   ')


class MockStreamReader:
    """Mock asyncio.StreamReader for testing"""
    
    def __init__(self, data: bytes):
        self.data = data
        self.position = 0
    
    async def readline(self) -> bytes:
        """Read one line from data"""
        if self.position >= len(self.data):
            return b''
        
        start = self.position
        end = self.data.find(b'\n', start)
        
        if end == -1:
            # No newline found, return remaining data
            self.position = len(self.data)
            return self.data[start:]
        
        self.position = end + 1
        return self.data[start:self.position]


class MockStreamWriter:
    """Mock asyncio.StreamWriter for testing"""
    
    def __init__(self):
        self.data = BytesIO()
    
    def write(self, data: bytes):
        """Write data to buffer"""
        self.data.write(data)
    
    async def drain(self):
        """Drain (no-op for mock)"""
        pass
    
    def close(self):
        """Close (no-op for mock)"""
        pass
    
    async def wait_closed(self):
        """Wait for close (no-op for mock)"""
        pass
    
    def get_data(self) -> bytes:
        """Get written data"""
        return self.data.getvalue()


class TestNDJSONProtocol:
    """Test NDJSONProtocol class"""
    
    @pytest.mark.asyncio
    async def test_send_json(self):
        """Test sending JSON"""
        writer = MockStreamWriter()
        protocol = NDJSONProtocol(writer=writer)
        
        await protocol.send_json({"key": "value"})
        
        data = writer.get_data()
        assert data.endswith(b'\n')
        parsed = json.loads(data.decode('utf-8').strip())
        assert parsed == {"key": "value"}
    
    @pytest.mark.asyncio
    async def test_read_ndjson_single_line(self):
        """Test reading single NDJSON line"""
        data = b'{"key": "value"}\n'
        reader = MockStreamReader(data)
        protocol = NDJSONProtocol(reader=reader)
        
        result = []
        async for obj in protocol.read_ndjson():
            result.append(obj)
        
        assert len(result) == 1
        assert result[0] == {"key": "value"}
    
    @pytest.mark.asyncio
    async def test_read_ndjson_multiple_lines(self):
        """Test reading multiple NDJSON lines"""
        data = b'{"a": 1}\n{"b": 2}\n{"c": 3}\n'
        reader = MockStreamReader(data)
        protocol = NDJSONProtocol(reader=reader)
        
        result = []
        async for obj in protocol.read_ndjson():
            result.append(obj)
        
        assert len(result) == 3
        assert result[0] == {"a": 1}
        assert result[1] == {"b": 2}
        assert result[2] == {"c": 3}
    
    @pytest.mark.asyncio
    async def test_read_ndjson_with_empty_lines(self):
        """Test reading NDJSON with empty lines"""
        data = b'{"a": 1}\n\n{"b": 2}\n'
        reader = MockStreamReader(data)
        protocol = NDJSONProtocol(reader=reader)
        
        result = []
        async for obj in protocol.read_ndjson():
            result.append(obj)
        
        assert len(result) == 2
        assert result[0] == {"a": 1}
        assert result[1] == {"b": 2}
    
    @pytest.mark.asyncio
    async def test_read_ndjson_decode_error_with_handler(self):
        """Test reading NDJSON with decode error and handler"""
        data = b'{"valid": 1}\n{invalid}\n{"valid": 2}\n'
        reader = MockStreamReader(data)
        
        errors = []
        def error_handler(error, line):
            errors.append((error, line))
        
        protocol = NDJSONProtocol(reader=reader, on_decode_error=error_handler)
        
        result = []
        async for obj in protocol.read_ndjson():
            result.append(obj)
        
        assert len(result) == 2
        assert result[0] == {"valid": 1}
        assert result[1] == {"valid": 2}
        assert len(errors) == 1
    
    @pytest.mark.asyncio
    async def test_read_ndjson_decode_error_without_handler(self):
        """Test reading NDJSON with decode error and no handler"""
        data = b'{invalid}\n'
        reader = MockStreamReader(data)
        protocol = NDJSONProtocol(reader=reader)
        
        with pytest.raises(NDJSONDecodeError):
            async for obj in protocol.read_ndjson():
                pass
    
    @pytest.mark.asyncio
    async def test_send_receive_unicode(self):
        """Test send and receive with Unicode"""
        writer = MockStreamWriter()
        protocol_send = NDJSONProtocol(writer=writer, ensure_ascii=False)
        
        await protocol_send.send_json({"message": "こんにちは", "emoji": "🎉"})
        
        data = writer.get_data()
        reader = MockStreamReader(data)
        protocol_recv = NDJSONProtocol(reader=reader)
        
        result = []
        async for obj in protocol_recv.read_ndjson():
            result.append(obj)
        
        assert len(result) == 1
        assert result[0] == {"message": "こんにちは", "emoji": "🎉"}
    
    @pytest.mark.asyncio
    async def test_close(self):
        """Test closing protocol"""
        writer = MockStreamWriter()
        protocol = NDJSONProtocol(writer=writer)
        
        await protocol.close()
        # Should not raise exception


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
