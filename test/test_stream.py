"""
Test suite for pipe_stream.stream module
"""

import pytest
import asyncio
from io import BytesIO

from pipe_stream.stream import (
    StreamEvent,
    UnifiedStream,
    StreamFilter
)


class TestStreamEvent:
    """Test StreamEvent dataclass"""
    
    def test_stream_event_creation(self):
        """Test creating a stream event"""
        event = StreamEvent("stdout", 1234.5, "test data")
        
        assert event.channel == "stdout"
        assert event.timestamp == 1234.5
        assert event.data == "test data"
    
    def test_stream_event_comparison(self):
        """Test stream event comparison by timestamp"""
        event1 = StreamEvent("stdout", 100.0, "first")
        event2 = StreamEvent("stderr", 200.0, "second")
        
        assert event1 < event2
        assert not (event2 < event1)
    
    def test_stream_event_channels(self):
        """Test different channel types"""
        stdout_event = StreamEvent("stdout", 0.0, "out")
        stderr_event = StreamEvent("stderr", 0.0, "err")
        
        assert stdout_event.channel == "stdout"
        assert stderr_event.channel == "stderr"


class MockStreamReader:
    """Mock asyncio.StreamReader for testing"""
    
    def __init__(self, lines: list[bytes]):
        self.lines = lines
        self.position = 0
    
    async def readline(self) -> bytes:
        """Read one line"""
        if self.position >= len(self.lines):
            return b''
        
        line = self.lines[self.position]
        self.position += 1
        await asyncio.sleep(0.001)  # Simulate I/O delay
        return line


class TestUnifiedStream:
    """Test UnifiedStream class"""
    
    @pytest.mark.asyncio
    async def test_stream_stdout_only(self):
        """Test streaming from stdout only"""
        lines = [b'line1\n', b'line2\n', b'line3\n']
        stdout = MockStreamReader(lines)
        
        stream = UnifiedStream(stdout_reader=stdout)
        
        result = []
        async for event in stream.stream():
            result.append(event)
        
        assert len(result) == 3
        for i, event in enumerate(result):
            assert event.channel == "stdout"
            assert event.data == f'line{i+1}\n'
    
    @pytest.mark.asyncio
    async def test_stream_stderr_only(self):
        """Test streaming from stderr only"""
        lines = [b'error1\n', b'error2\n']
        stderr = MockStreamReader(lines)
        
        stream = UnifiedStream(stderr_reader=stderr)
        
        result = []
        async for event in stream.stream():
            result.append(event)
        
        assert len(result) == 2
        for i, event in enumerate(result):
            assert event.channel == "stderr"
            assert event.data == f'error{i+1}\n'
    
    @pytest.mark.asyncio
    async def test_stream_both_stdout_stderr(self):
        """Test streaming from both stdout and stderr"""
        stdout_lines = [b'out1\n', b'out2\n']
        stderr_lines = [b'err1\n', b'err2\n']
        
        stdout = MockStreamReader(stdout_lines)
        stderr = MockStreamReader(stderr_lines)
        
        stream = UnifiedStream(
            stdout_reader=stdout,
            stderr_reader=stderr
        )
        
        result = []
        async for event in stream.stream():
            result.append(event)
        
        assert len(result) == 4
        
        # Check we got events from both channels
        channels = [e.channel for e in result]
        assert "stdout" in channels
        assert "stderr" in channels
    
    @pytest.mark.asyncio
    async def test_stream_temporal_ordering(self):
        """Test that events maintain temporal order"""
        stdout_lines = [b'out1\n'] * 10
        stderr_lines = [b'err1\n'] * 10
        
        stdout = MockStreamReader(stdout_lines)
        stderr = MockStreamReader(stderr_lines)
        
        stream = UnifiedStream(
            stdout_reader=stdout,
            stderr_reader=stderr
        )
        
        result = []
        async for event in stream.stream():
            result.append(event)
        
        # Check timestamps are monotonically increasing
        # (allowing for small variations due to concurrent execution)
        for i in range(len(result) - 1):
            # Events should be in rough timestamp order
            assert result[i].timestamp <= result[i+1].timestamp + 0.1
    
    @pytest.mark.asyncio
    async def test_stream_no_readers(self):
        """Test error when no readers provided"""
        stream = UnifiedStream()
        
        with pytest.raises(RuntimeError, match="No stream readers"):
            async for _ in stream.stream():
                pass
    
    @pytest.mark.asyncio
    async def test_stream_decode_utf8(self):
        """Test UTF-8 decoding"""
        lines = [
            'Hello\n'.encode('utf-8'),
            'こんにちは\n'.encode('utf-8'),
            '🎉\n'.encode('utf-8')
        ]
        stdout = MockStreamReader(lines)
        
        stream = UnifiedStream(stdout_reader=stdout, decode=True)
        
        result = []
        async for event in stream.stream():
            result.append(event)
        
        assert result[0].data == 'Hello\n'
        assert result[1].data == 'こんにちは\n'
        assert result[2].data == '🎉\n'
    
    @pytest.mark.asyncio
    async def test_stream_no_decode(self):
        """Test streaming without decoding (bytes)"""
        lines = [b'data1\n', b'data2\n']
        stdout = MockStreamReader(lines)
        
        stream = UnifiedStream(stdout_reader=stdout, decode=False)
        
        result = []
        async for event in stream.stream():
            result.append(event)
        
        assert result[0].data == b'data1\n'
        assert result[1].data == b'data2\n'
    
    @pytest.mark.asyncio
    async def test_stream_invalid_utf8(self):
        """Test handling invalid UTF-8 with error handling"""
        lines = [
            b'valid\n',
            b'\xff\xfe invalid\n',
            b'valid again\n'
        ]
        stdout = MockStreamReader(lines)
        
        stream = UnifiedStream(
            stdout_reader=stdout,
            decode=True,
            errors='replace'
        )
        
        result = []
        async for event in stream.stream():
            result.append(event)
        
        # Should have 3 events (invalid bytes replaced)
        assert len(result) == 3
    
    @pytest.mark.asyncio
    async def test_stream_empty_streams(self):
        """Test handling empty streams"""
        stdout = MockStreamReader([])
        stderr = MockStreamReader([])
        
        stream = UnifiedStream(
            stdout_reader=stdout,
            stderr_reader=stderr
        )
        
        result = []
        async for event in stream.stream():
            result.append(event)
        
        assert len(result) == 0
    
    @pytest.mark.asyncio
    async def test_stream_large_volume(self):
        """Test handling large volume of events"""
        stdout_lines = [f'stdout {i}\n'.encode() for i in range(100)]
        stderr_lines = [f'stderr {i}\n'.encode() for i in range(100)]
        
        stdout = MockStreamReader(stdout_lines)
        stderr = MockStreamReader(stderr_lines)
        
        stream = UnifiedStream(
            stdout_reader=stdout,
            stderr_reader=stderr
        )
        
        result = []
        async for event in stream.stream():
            result.append(event)
        
        assert len(result) == 200


class TestStreamFilter:
    """Test StreamFilter class"""
    
    def test_filter_by_channel_stdout(self):
        """Test filtering by stdout channel only"""
        filter = StreamFilter(channels={"stdout"})
        
        stdout_event = StreamEvent("stdout", 0.0, "out")
        stderr_event = StreamEvent("stderr", 0.0, "err")
        
        assert filter.matches(stdout_event) is True
        assert filter.matches(stderr_event) is False
    
    def test_filter_by_channel_stderr(self):
        """Test filtering by stderr channel only"""
        filter = StreamFilter(channels={"stderr"})
        
        stdout_event = StreamEvent("stdout", 0.0, "out")
        stderr_event = StreamEvent("stderr", 0.0, "err")
        
        assert filter.matches(stdout_event) is False
        assert filter.matches(stderr_event) is True
    
    def test_filter_by_pattern(self):
        """Test filtering by text pattern"""
        filter = StreamFilter(pattern="ERROR")
        
        error_event = StreamEvent("stdout", 0.0, "ERROR: failed")
        info_event = StreamEvent("stdout", 0.0, "INFO: success")
        
        assert filter.matches(error_event) is True
        assert filter.matches(info_event) is False
    
    def test_filter_by_predicate(self):
        """Test filtering by custom predicate"""
        def long_messages(event):
            return len(event.data) > 10
        
        filter = StreamFilter(predicate=long_messages)
        
        long_event = StreamEvent("stdout", 0.0, "a" * 20)
        short_event = StreamEvent("stdout", 0.0, "short")
        
        assert filter.matches(long_event) is True
        assert filter.matches(short_event) is False
    
    def test_filter_combined(self):
        """Test combining multiple filter criteria"""
        filter = StreamFilter(
            channels={"stderr"},
            pattern="ERROR"
        )
        
        match = StreamEvent("stderr", 0.0, "ERROR: critical")
        no_match1 = StreamEvent("stdout", 0.0, "ERROR: warning")
        no_match2 = StreamEvent("stderr", 0.0, "INFO: ok")
        
        assert filter.matches(match) is True
        assert filter.matches(no_match1) is False
        assert filter.matches(no_match2) is False
    
    def test_filter_no_criteria(self):
        """Test filter with no criteria (matches all)"""
        filter = StreamFilter()
        
        event1 = StreamEvent("stdout", 0.0, "anything")
        event2 = StreamEvent("stderr", 0.0, "everything")
        
        assert filter.matches(event1) is True
        assert filter.matches(event2) is True
    
    @pytest.mark.asyncio
    async def test_filter_stream(self):
        """Test filtering an async stream"""
        async def mock_stream():
            events = [
                StreamEvent("stdout", 1.0, "INFO: message 1"),
                StreamEvent("stderr", 2.0, "ERROR: message 2"),
                StreamEvent("stdout", 3.0, "INFO: message 3"),
                StreamEvent("stderr", 4.0, "ERROR: message 4"),
            ]
            for event in events:
                yield event
        
        filter = StreamFilter(channels={"stderr"})
        
        result = []
        async for event in filter.filter_stream(mock_stream()):
            result.append(event)
        
        assert len(result) == 2
        assert all(e.channel == "stderr" for e in result)
    
    @pytest.mark.asyncio
    async def test_filter_stream_pattern(self):
        """Test filtering stream by pattern"""
        async def mock_stream():
            events = [
                StreamEvent("stdout", 1.0, "DEBUG: trace"),
                StreamEvent("stdout", 2.0, "ERROR: failed"),
                StreamEvent("stdout", 3.0, "INFO: success"),
                StreamEvent("stdout", 4.0, "ERROR: timeout"),
            ]
            for event in events:
                yield event
        
        filter = StreamFilter(pattern="ERROR")
        
        result = []
        async for event in filter.filter_stream(mock_stream()):
            result.append(event)
        
        assert len(result) == 2
        assert all("ERROR" in e.data for e in result)


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
