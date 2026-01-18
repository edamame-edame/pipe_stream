"""
Test suite for AsyncProcess unified interface

Tests the AsyncProcess class which integrates NDJSON, framing,
streaming, and monitoring features.
"""

import pytest
import asyncio
import sys
import json
import time
from pathlib import Path

from pipe_stream.async_process import AsyncProcess


# ============================================================================
# Helper worker scripts
# ============================================================================

ECHO_WORKER = """
import sys
import json

# Echo worker - reads JSON, echoes back
for line in sys.stdin:
    data = json.loads(line)
    print(json.dumps({"echo": data}), flush=True)
"""

OUTPUT_WORKER = """
import sys
import time

# Output worker - writes to stdout and stderr
print("stdout message 1", flush=True)
print("stderr message 1", file=sys.stderr, flush=True)
time.sleep(0.1)
print("stdout message 2", flush=True)
print("stderr message 2", file=sys.stderr, flush=True)
"""

LARGE_DATA_WORKER = """
import sys
import json

# Large data worker - handles large payloads
for line in sys.stdin:
    data = json.loads(line)
    
    if data.get("command") == "generate":
        size = data.get("size", 1000)
        result = {"data": "x" * size}
        print(json.dumps(result), flush=True)
    else:
        print(json.dumps({"error": "unknown command"}), flush=True)
"""

CPU_WORKER = """
import sys
import json
import time

# CPU-intensive worker for monitoring tests
for line in sys.stdin:
    data = json.loads(line)
    
    if data.get("command") == "work":
        # Do some CPU work
        result = sum(i * i for i in range(100000))
        print(json.dumps({"result": result}), flush=True)
    elif data.get("command") == "sleep":
        time.sleep(data.get("duration", 0.1))
        print(json.dumps({"slept": True}), flush=True)
    else:
        print(json.dumps({"error": "unknown command"}), flush=True)
"""


# ============================================================================
# Test AsyncProcess Basic Features
# ============================================================================

class TestAsyncProcessBasic:
    """Test basic AsyncProcess functionality"""
    
    @pytest.mark.asyncio
    async def test_process_creation(self):
        """Test creating and starting process"""
        async with AsyncProcess([sys.executable, "-c", "import time; time.sleep(0.1)"]) as proc:
            assert proc.pid is not None
            assert proc.is_running()
            await proc.wait()
            assert not proc.is_running()
            assert proc.returncode == 0
    
    @pytest.mark.asyncio
    async def test_context_manager(self):
        """Test async context manager"""
        proc = AsyncProcess([sys.executable, "-c", "pass"])
        
        assert not proc.is_running()
        
        async with proc:
            assert proc.is_running()
        
        # Should be closed after exit
        await asyncio.sleep(0.1)
        assert not proc.is_running()
    
    @pytest.mark.asyncio
    async def test_manual_start_close(self):
        """Test manual start and close"""
        proc = AsyncProcess([sys.executable, "-c", "import time; time.sleep(0.5)"])
        
        await proc.start()
        assert proc.is_running()
        
        await proc.close()
        assert not proc.is_running()
    
    @pytest.mark.asyncio
    async def test_wait_with_timeout(self):
        """Test waiting with timeout"""
        async with AsyncProcess([sys.executable, "-c", "import time; time.sleep(2)"]) as proc:
            # Should timeout
            with pytest.raises(asyncio.TimeoutError):
                await proc.wait(timeout=0.1)
    
    @pytest.mark.asyncio
    async def test_returncode(self):
        """Test getting return code"""
        async with AsyncProcess([sys.executable, "-c", "import sys; sys.exit(42)"]) as proc:
            await proc.wait()
            assert proc.returncode == 42


# ============================================================================
# Test Communication
# ============================================================================

class TestAsyncProcessCommunication:
    """Test JSON communication features"""
    
    @pytest.mark.asyncio
    async def test_send_receive_json(self):
        """Test sending and receiving JSON"""
        async with AsyncProcess(
            [sys.executable, "-c", ECHO_WORKER],
            enable_framing=False
        ) as proc:
            # Send data
            await proc.send_json({"message": "hello"})
            
            # Read response
            response = await proc.read_json(timeout=2.0)
            
            assert response == {"echo": {"message": "hello"}}
    
    @pytest.mark.asyncio
    async def test_communicate(self):
        """Test communicate (send + receive)"""
        async with AsyncProcess(
            [sys.executable, "-c", ECHO_WORKER],
            enable_framing=False
        ) as proc:
            response = await proc.communicate({"test": "data"}, timeout=2.0)
            assert response == {"echo": {"test": "data"}}
    
    @pytest.mark.asyncio
    async def test_multiple_messages(self):
        """Test multiple message exchange"""
        async with AsyncProcess(
            [sys.executable, "-c", ECHO_WORKER],
            enable_framing=False
        ) as proc:
            for i in range(5):
                response = await proc.communicate({"count": i}, timeout=2.0)
                assert response == {"echo": {"count": i}}
    
    @pytest.mark.asyncio
    async def test_large_data_without_framing(self):
        """Test large data without framing (should work for moderate sizes)"""
        async with AsyncProcess(
            [sys.executable, "-c", LARGE_DATA_WORKER],
            enable_framing=False
        ) as proc:
            # 10KB should work without framing
            response = await proc.communicate(
                {"command": "generate", "size": 10000},
                timeout=2.0
            )
            
            assert "data" in response
            assert len(response["data"]) == 10000


# ============================================================================
# Test Streaming
# ============================================================================

class TestAsyncProcessStreaming:
    """Test unified streaming features"""
    
    @pytest.mark.asyncio
    async def test_stream_output(self):
        """Test streaming stdout and stderr"""
        async with AsyncProcess([sys.executable, "-c", OUTPUT_WORKER]) as proc:
            events = []
            
            async for event in proc.stream():
                events.append(event)
            
            # Should have both stdout and stderr events
            stdout_events = [e for e in events if e.channel == "stdout"]
            stderr_events = [e for e in events if e.channel == "stderr"]
            
            assert len(stdout_events) >= 2
            assert len(stderr_events) >= 2
            
            # Check content (decoded)
            stdout_data = "".join(e.data for e in stdout_events)
            stderr_data = "".join(e.data for e in stderr_events)
            
            assert "stdout message 1" in stdout_data
            assert "stderr message 1" in stderr_data
    
    @pytest.mark.asyncio
    async def test_stream_filter_stdout(self):
        """Test filtering stdout only"""
        async with AsyncProcess([sys.executable, "-c", OUTPUT_WORKER]) as proc:
            stdout_filter = proc.create_filter(channel="stdout")
            events = []
            
            async for event in proc.stream():
                if stdout_filter.matches(event):
                    events.append(event)
            
            # All should be stdout
            assert all(e.channel == "stdout" for e in events)
            assert len(events) >= 2
    
    @pytest.mark.asyncio
    async def test_stream_no_decode(self):
        """Test streaming without decoding"""
        async with AsyncProcess(
            [sys.executable, "-c", "print('test')"],
            decode_output=False
        ) as proc:
            events = []
            
            async for event in proc.stream():
                events.append(event)
            
            # Data should be bytes
            assert all(isinstance(e.data, bytes) for e in events)


# ============================================================================
# Test Monitoring
# ============================================================================

class TestAsyncProcessMonitoring:
    """Test process monitoring features"""
    
    @pytest.mark.asyncio
    async def test_monitoring_enabled(self):
        """Test monitoring is enabled by default"""
        async with AsyncProcess([sys.executable, "-c", "import time; time.sleep(0.5)"]) as proc:
            assert proc.is_monitor_available()
            
            stats = proc.get_stats()
            assert stats is not None
            assert stats.memory_rss_bytes > 0
            assert stats.thread_count >= 1
    
    @pytest.mark.asyncio
    async def test_monitoring_disabled(self):
        """Test disabling monitoring"""
        async with AsyncProcess(
            [sys.executable, "-c", "pass"],
            enable_monitoring=False
        ) as proc:
            assert not proc.is_monitor_available()
            assert proc.get_stats() is None
    
    @pytest.mark.asyncio
    async def test_cpu_monitoring(self):
        """Test CPU usage monitoring"""
        async with AsyncProcess(
            [sys.executable, "-c", CPU_WORKER],
            enable_framing=False
        ) as proc:
            # Get baseline
            stats1 = proc.get_stats()
            assert stats1 is not None
            
            # Do some work
            await proc.communicate({"command": "work"}, timeout=2.0)
            
            # CPU time should have increased
            stats2 = proc.get_stats()
            assert stats2.total_cpu_time_ms >= stats1.total_cpu_time_ms
    
    @pytest.mark.asyncio
    async def test_memory_monitoring(self):
        """Test memory usage monitoring"""
        async with AsyncProcess(
            [sys.executable, "-c", "import time; time.sleep(0.5)"]
        ) as proc:
            stats = proc.get_stats()
            
            assert stats.memory_rss_bytes > 0
            assert stats.memory_vms_bytes > 0
            assert stats.memory_rss_mb > 0


# ============================================================================
# Test Integration Scenarios
# ============================================================================

class TestAsyncProcessIntegration:
    """Test integrated usage scenarios"""
    
    @pytest.mark.asyncio
    async def test_concurrent_communication_and_monitoring(self):
        """Test using communication and monitoring together"""
        async with AsyncProcess(
            [sys.executable, "-c", ECHO_WORKER],
            enable_framing=False
        ) as proc:
            # Send message
            response = await proc.communicate({"test": 123}, timeout=2.0)
            assert response == {"echo": {"test": 123}}
            
            # Check stats
            stats = proc.get_stats()
            assert stats is not None
            assert stats.memory_rss_bytes > 0
    
    @pytest.mark.asyncio
    async def test_process_lifecycle(self):
        """Test complete process lifecycle"""
        proc = AsyncProcess([sys.executable, "-c", ECHO_WORKER], enable_framing=False)
        
        # Start
        await proc.start()
        assert proc.is_running()
        assert proc.pid is not None
        
        # Communicate
        response = await proc.communicate({"lifecycle": "test"}, timeout=2.0)
        assert response["echo"]["lifecycle"] == "test"
        
        # Monitor
        stats = proc.get_stats()
        assert stats is not None
        
        # Close
        await proc.close()
        assert not proc.is_running()
    
    @pytest.mark.asyncio
    async def test_error_handling_dead_process(self):
        """Test handling of dead process"""
        async with AsyncProcess([sys.executable, "-c", "pass"]) as proc:
            # Wait for process to exit
            await proc.wait()
            
            # Should not be running
            assert not proc.is_running()
            
            # Stats should still work (returns last state or error)
            stats = proc.get_stats()
            # May return None if process no longer exists
    
    @pytest.mark.asyncio
    async def test_cwd_and_env(self):
        """Test working directory and environment variables"""
        import tempfile
        import os
        
        with tempfile.TemporaryDirectory() as tmpdir:
            test_env = os.environ.copy()
            test_env["TEST_VAR"] = "test_value"
            
            script = """
import os
import json
print(json.dumps({
    "cwd": os.getcwd(),
    "env": os.environ.get("TEST_VAR")
}), flush=True)
"""
            
            async with AsyncProcess(
                [sys.executable, "-c", script],
                cwd=tmpdir,
                env=test_env,
                enable_framing=False
            ) as proc:
                response = await proc.read_json(timeout=2.0)
                
                assert response["cwd"] == tmpdir
                assert response["env"] == "test_value"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
