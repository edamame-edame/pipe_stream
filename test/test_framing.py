"""
Test suite for pipe_stream.framing module
"""

import pytest
import asyncio
import json
from io import BytesIO

from pipe_stream.framing import (
    Frame,
    FrameSplitter,
    FrameAssembler,
    FramingProtocol,
    FrameAssemblyError
)


class TestFrame:
    """Test Frame dataclass"""
    
    def test_frame_creation(self):
        """Test creating a frame"""
        frame = Frame("msg-123", 0, 5, "payload data")
        
        assert frame.message_id == "msg-123"
        assert frame.index == 0
        assert frame.total == 5
        assert frame.payload == "payload data"
    
    def test_frame_to_dict(self):
        """Test frame to dictionary conversion"""
        frame = Frame("msg-456", 2, 10, "test payload")
        result = frame.to_dict()
        
        assert result["type"] == "frame"
        assert result["message_id"] == "msg-456"
        assert result["index"] == 2
        assert result["total"] == 10
        assert result["payload"] == "test payload"
    
    def test_frame_from_dict(self):
        """Test creating frame from dictionary"""
        data = {
            "message_id": "msg-789",
            "index": 3,
            "total": 7,
            "payload": "reconstructed"
        }
        frame = Frame.from_dict(data)
        
        assert frame.message_id == "msg-789"
        assert frame.index == 3
        assert frame.total == 7
        assert frame.payload == "reconstructed"


class TestFrameSplitter:
    """Test FrameSplitter class"""
    
    def test_split_small_data(self):
        """Test splitting data smaller than limit (no split needed)"""
        splitter = FrameSplitter()
        data = "small data" * 100  # ~1KB
        
        frames = splitter.split(data)
        
        assert len(frames) == 1
        assert frames[0].index == 0
        assert frames[0].total == 1
        assert frames[0].payload == data
    
    def test_split_large_data(self):
        """Test splitting large data into multiple frames"""
        splitter = FrameSplitter()
        data = "x" * (100 * 1024)  # 100KB
        
        frames = splitter.split(data)
        
        # Should be split into at least 2 frames (64KB each)
        assert len(frames) >= 2
        
        # Check frame structure
        message_id = frames[0].message_id
        for i, frame in enumerate(frames):
            assert frame.message_id == message_id
            assert frame.index == i
            assert frame.total == len(frames)
            assert len(frame.payload) <= splitter.frame_size_limit
        
        # Verify data integrity
        reconstructed = ''.join(f.payload for f in frames)
        assert reconstructed == data
    
    def test_split_exactly_limit(self):
        """Test splitting data exactly at limit size"""
        splitter = FrameSplitter()
        data = "x" * splitter.frame_size_limit
        
        frames = splitter.split(data)
        
        assert len(frames) == 1
        assert frames[0].payload == data
    
    def test_split_just_over_limit(self):
        """Test splitting data just over limit"""
        splitter = FrameSplitter()
        data = "x" * (splitter.frame_size_limit + 1)
        
        frames = splitter.split(data)
        
        assert len(frames) == 2
        assert len(frames[0].payload) == splitter.frame_size_limit
        assert len(frames[1].payload) == 1
    
    def test_split_empty_data(self):
        """Test splitting empty data"""
        splitter = FrameSplitter()
        frames = splitter.split("")
        
        assert len(frames) == 0
    
    def test_split_custom_limit(self):
        """Test splitting with custom frame size limit"""
        splitter = FrameSplitter(frame_size_limit=1024)
        data = "x" * 3000
        
        frames = splitter.split(data)
        
        assert len(frames) == 3
        for frame in frames[:-1]:
            assert len(frame.payload) == 1024
        assert len(frames[-1].payload) == 3000 - (1024 * 2)
    
    def test_split_unicode_data(self):
        """Test splitting Unicode data"""
        splitter = FrameSplitter()
        data = "こんにちは🎉" * 1000
        
        frames = splitter.split(data)
        
        # Should handle Unicode correctly
        reconstructed = ''.join(f.payload for f in frames)
        assert reconstructed == data


class TestFrameAssembler:
    """Test FrameAssembler class"""
    
    def test_assemble_single_frame(self):
        """Test assembling a single frame message"""
        assembler = FrameAssembler()
        frame = Frame("msg-001", 0, 1, "complete message")
        
        assert assembler.add_frame(frame) is True
        assert assembler.is_complete("msg-001") is True
        
        result = assembler.try_assemble("msg-001")
        assert result == "complete message"
    
    def test_assemble_multiple_frames_in_order(self):
        """Test assembling multiple frames in order"""
        assembler = FrameAssembler()
        message_id = "msg-002"
        
        frames = [
            Frame(message_id, 0, 3, "first "),
            Frame(message_id, 1, 3, "second "),
            Frame(message_id, 2, 3, "third")
        ]
        
        for frame in frames:
            assembler.add_frame(frame)
        
        assert assembler.is_complete(message_id) is True
        result = assembler.try_assemble(message_id)
        assert result == "first second third"
    
    def test_assemble_out_of_order(self):
        """Test assembling frames received out of order"""
        assembler = FrameAssembler()
        message_id = "msg-003"
        
        # Add frames out of order
        frames = [
            Frame(message_id, 2, 4, "fourth"),
            Frame(message_id, 0, 4, "first "),
            Frame(message_id, 3, 4, "!"),
            Frame(message_id, 1, 4, "second third ")
        ]
        
        for frame in frames:
            assembler.add_frame(frame)
        
        assert assembler.is_complete(message_id) is True
        result = assembler.try_assemble(message_id)
        assert result == "first second third fourth!"
    
    def test_assemble_incomplete(self):
        """Test incomplete message (missing frames)"""
        assembler = FrameAssembler()
        message_id = "msg-004"
        
        assembler.add_frame(Frame(message_id, 0, 3, "first"))
        assembler.add_frame(Frame(message_id, 2, 3, "third"))
        # Missing frame 1
        
        assert assembler.is_complete(message_id) is False
        assert assembler.try_assemble(message_id) is None
    
    def test_assemble_duplicate_frames(self):
        """Test handling duplicate frames"""
        assembler = FrameAssembler()
        message_id = "msg-005"
        
        assembler.add_frame(Frame(message_id, 0, 2, "first"))
        assembler.add_frame(Frame(message_id, 0, 2, "duplicate"))  # Duplicate
        assembler.add_frame(Frame(message_id, 1, 2, "second"))
        
        assert assembler.is_complete(message_id) is True
        result = assembler.try_assemble(message_id)
        # Should use the overwritten duplicate
        assert result == "duplicatesecond"
    
    def test_assemble_invalid_frame(self):
        """Test adding invalid frames"""
        assembler = FrameAssembler()
        
        # Invalid: empty message_id
        assert assembler.add_frame(Frame("", 0, 1, "data")) is False
        
        # Invalid: total is 0
        assert assembler.add_frame(Frame("msg", 0, 0, "data")) is False
        
        # Invalid: index >= total
        assert assembler.add_frame(Frame("msg", 5, 5, "data")) is False
    
    def test_assemble_total_mismatch(self):
        """Test handling total mismatch in frames"""
        assembler = FrameAssembler()
        message_id = "msg-006"
        
        assembler.add_frame(Frame(message_id, 0, 3, "first"))
        # Different total
        result = assembler.add_frame(Frame(message_id, 1, 5, "second"))
        
        assert result is False
    
    def test_pending_count(self):
        """Test pending message count"""
        assembler = FrameAssembler()
        
        assert assembler.pending_count() == 0
        
        assembler.add_frame(Frame("msg-1", 0, 2, "data"))
        assert assembler.pending_count() == 1
        
        assembler.add_frame(Frame("msg-2", 0, 2, "data"))
        assert assembler.pending_count() == 2
        
        assembler.add_frame(Frame("msg-1", 1, 2, "data"))
        assembler.try_assemble("msg-1")
        assert assembler.pending_count() == 1
    
    def test_clear(self):
        """Test clearing all pending messages"""
        assembler = FrameAssembler()
        
        assembler.add_frame(Frame("msg-1", 0, 2, "data"))
        assembler.add_frame(Frame("msg-2", 0, 2, "data"))
        
        assert assembler.pending_count() == 2
        
        assembler.clear()
        assert assembler.pending_count() == 0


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


class TestFramingProtocol:
    """Test FramingProtocol class"""
    
    @pytest.mark.asyncio
    async def test_send_small_json(self):
        """Test sending small JSON (no splitting)"""
        writer = MockStreamWriter()
        protocol = FramingProtocol(writer=writer)
        
        obj = {"message": "small data"}
        await protocol.send_large_json(obj)
        
        data = writer.get_data()
        lines = data.decode('utf-8').strip().split('\n')
        
        assert len(lines) == 1
        parsed = json.loads(lines[0])
        assert parsed == obj
    
    @pytest.mark.asyncio
    async def test_send_large_json(self):
        """Test sending large JSON (with splitting)"""
        writer = MockStreamWriter()
        protocol = FramingProtocol(writer=writer, frame_size_limit=1024)
        
        # Create large object
        obj = {"data": "x" * 5000}
        await protocol.send_large_json(obj)
        
        data = writer.get_data()
        lines = data.decode('utf-8').strip().split('\n')
        
        # Should be split into multiple frames
        assert len(lines) > 1
        
        # All should be frame objects
        for line in lines:
            frame_obj = json.loads(line)
            assert frame_obj["type"] == "frame"
            assert "message_id" in frame_obj
            assert "index" in frame_obj
            assert "total" in frame_obj
            assert "payload" in frame_obj
    
    @pytest.mark.asyncio
    async def test_read_framed_single_message(self):
        """Test reading single unfragmented message"""
        obj = {"message": "test"}
        data = (json.dumps(obj) + '\n').encode('utf-8')
        
        reader = MockStreamReader(data)
        protocol = FramingProtocol(reader=reader)
        
        result = []
        async for msg in protocol.read_framed():
            result.append(msg)
        
        assert len(result) == 1
        assert result[0] == obj
    
    @pytest.mark.asyncio
    async def test_read_framed_reassembly(self):
        """Test reading and reassembling fragmented message"""
        writer = MockStreamWriter()
        protocol_send = FramingProtocol(writer=writer, frame_size_limit=1024)
        
        # Send large object
        original = {"data": "y" * 5000, "number": 42}
        await protocol_send.send_large_json(original)
        
        # Read back
        data = writer.get_data()
        reader = MockStreamReader(data)
        protocol_recv = FramingProtocol(reader=reader)
        
        result = []
        async for msg in protocol_recv.read_framed():
            result.append(msg)
        
        assert len(result) == 1
        assert result[0] == original
    
    @pytest.mark.asyncio
    async def test_read_framed_multiple_messages(self):
        """Test reading multiple messages (mixed fragmented and non-fragmented)"""
        writer = MockStreamWriter()
        protocol_send = FramingProtocol(writer=writer, frame_size_limit=1024)
        
        msg1 = {"small": "data"}
        msg2 = {"large": "x" * 3000}
        msg3 = {"another": "small"}
        
        await protocol_send.send_json(msg1)
        await protocol_send.send_large_json(msg2)
        await protocol_send.send_json(msg3)
        
        # Read back
        data = writer.get_data()
        reader = MockStreamReader(data)
        protocol_recv = FramingProtocol(reader=reader)
        
        result = []
        async for msg in protocol_recv.read_framed():
            result.append(msg)
        
        assert len(result) == 3
        assert result[0] == msg1
        assert result[1] == msg2
        assert result[2] == msg3
    
    @pytest.mark.asyncio
    async def test_read_framed_unicode(self):
        """Test reading fragmented Unicode data"""
        writer = MockStreamWriter()
        protocol_send = FramingProtocol(
            writer=writer, 
            frame_size_limit=1024,
            ensure_ascii=False
        )
        
        original = {"message": "こんにちは🎉" * 500}
        await protocol_send.send_large_json(original)
        
        # Read back
        data = writer.get_data()
        reader = MockStreamReader(data)
        protocol_recv = FramingProtocol(reader=reader)
        
        result = []
        async for msg in protocol_recv.read_framed():
            result.append(msg)
        
        assert len(result) == 1
        assert result[0] == original
    
    @pytest.mark.asyncio
    async def test_send_receive_roundtrip(self):
        """Test complete send/receive roundtrip with various sizes"""
        test_cases = [
            {"tiny": "data"},
            {"medium": "x" * 10000},
            {"large": "y" * 100000},
            {"unicode": "日本語テスト🎉" * 100}
        ]
        
        for original in test_cases:
            writer = MockStreamWriter()
            protocol_send = FramingProtocol(writer=writer, ensure_ascii=False)
            
            await protocol_send.send_large_json(original)
            
            data = writer.get_data()
            reader = MockStreamReader(data)
            protocol_recv = FramingProtocol(reader=reader)
            
            result = []
            async for msg in protocol_recv.read_framed():
                result.append(msg)
            
            assert len(result) == 1
            assert result[0] == original


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
