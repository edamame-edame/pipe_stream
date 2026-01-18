"""
Test suite for process monitoring module

Tests the ProcessStats and ProcessMonitor classes for monitoring
subprocess statistics including CPU, memory, threads, and I/O.
"""

import pytest
import time
import sys
import subprocess
import os
from datetime import datetime, timedelta

from pipe_stream.monitoring import ProcessStats, ProcessMonitor


# ============================================================================
# Test ProcessStats
# ============================================================================

class TestProcessStats:
    """Test ProcessStats dataclass"""
    
    def test_stats_creation(self):
        """Test creating ProcessStats instance"""
        stats = ProcessStats(
            cpu_percent=25.5,
            user_time_ms=1000,
            system_time_ms=500,
            memory_rss_bytes=1024 * 1024 * 10,  # 10 MB
            memory_vms_bytes=1024 * 1024 * 50,  # 50 MB
            memory_peak_bytes=1024 * 1024 * 15,  # 15 MB
            thread_count=4,
            io_read_bytes=1024 * 100,
            io_write_bytes=1024 * 50,
            io_read_count=10,
            io_write_count=5,
            timestamp=datetime.now()
        )
        
        assert stats.cpu_percent == 25.5
        assert stats.user_time_ms == 1000
        assert stats.system_time_ms == 500
        assert stats.memory_rss_bytes == 1024 * 1024 * 10
        assert stats.thread_count == 4
    
    def test_stats_default_values(self):
        """Test default values in ProcessStats"""
        stats = ProcessStats()
        
        assert stats.cpu_percent == 0.0
        assert stats.user_time_ms == 0
        assert stats.system_time_ms == 0
        assert stats.memory_rss_bytes == 0
        assert stats.thread_count == 0
        assert isinstance(stats.timestamp, datetime)
    
    def test_memory_properties_mb(self):
        """Test memory properties in megabytes"""
        stats = ProcessStats(
            memory_rss_bytes=1024 * 1024 * 10,  # 10 MB
            memory_vms_bytes=1024 * 1024 * 50,  # 50 MB
            memory_peak_bytes=1024 * 1024 * 15  # 15 MB
        )
        
        assert abs(stats.memory_rss_mb - 10.0) < 0.01
        assert abs(stats.memory_vms_mb - 50.0) < 0.01
        assert abs(stats.memory_peak_mb - 15.0) < 0.01
    
    def test_total_cpu_time(self):
        """Test total CPU time calculation"""
        stats = ProcessStats(
            user_time_ms=1000,
            system_time_ms=500
        )
        
        assert stats.total_cpu_time_ms == 1500
    
    def test_calculate_cpu_usage(self):
        """Test CPU usage calculation between snapshots"""
        # Create two snapshots 1 second apart
        stats1 = ProcessStats(
            user_time_ms=1000,
            system_time_ms=500,
            timestamp=datetime.now()
        )
        
        time.sleep(0.1)  # 100ms delay
        
        stats2 = ProcessStats(
            user_time_ms=1100,  # +100ms CPU time
            system_time_ms=550,  # +50ms CPU time
            timestamp=datetime.now()
        )
        
        cpu_usage = stats2.calculate_cpu_usage(stats1)
        
        # Total CPU time increased by 150ms over ~100ms real time
        # Should be around 150% (considering measurement overhead)
        assert cpu_usage > 100.0  # At least 100%
        assert cpu_usage < 300.0  # But reasonable
    
    def test_calculate_cpu_usage_zero_time(self):
        """Test CPU usage calculation with zero time delta"""
        stats = ProcessStats(
            user_time_ms=1000,
            system_time_ms=500
        )
        
        cpu_usage = stats.calculate_cpu_usage(stats)
        assert cpu_usage == 0.0


# ============================================================================
# Test ProcessMonitor
# ============================================================================

class TestProcessMonitor:
    """Test ProcessMonitor class"""
    
    def test_monitor_current_process(self):
        """Test monitoring current process"""
        monitor = ProcessMonitor(os.getpid())
        
        assert monitor.pid == os.getpid()
        assert monitor.is_running()
    
    def test_monitor_invalid_process(self):
        """Test monitoring non-existent process"""
        # Use a very high PID unlikely to exist
        invalid_pid = 99999999
        
        with pytest.raises(ValueError):
            ProcessMonitor(invalid_pid)
    
    def test_get_stats_current_process(self):
        """Test getting statistics for current process"""
        monitor = ProcessMonitor(os.getpid())
        
        stats = monitor.get_stats()
        
        # Validate stats structure
        assert isinstance(stats, ProcessStats)
        assert stats.memory_rss_bytes > 0
        assert stats.memory_vms_bytes > 0
        assert stats.thread_count >= 1
        assert isinstance(stats.timestamp, datetime)
    
    def test_get_stats_cpu_percentage(self):
        """Test CPU percentage calculation with real workload"""
        monitor = ProcessMonitor(os.getpid())
        
        # First call - no previous stats
        stats1 = monitor.get_stats()
        assert stats1.cpu_percent == 0.0
        
        # Do some CPU work
        time.sleep(0.1)
        result = sum(i * i for i in range(100000))
        
        # Second call - should calculate percentage
        stats2 = monitor.get_stats()
        
        # CPU time should have increased
        assert stats2.total_cpu_time_ms >= stats1.total_cpu_time_ms
        # CPU percentage may be low but should be calculated
        assert stats2.cpu_percent >= 0.0
    
    def test_monitor_subprocess(self):
        """Test monitoring a subprocess"""
        # Start a long-running subprocess
        process = subprocess.Popen(
            [sys.executable, "-c", "import time; time.sleep(10)"],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE
        )
        
        try:
            monitor = ProcessMonitor(process.pid)
            
            assert monitor.is_running()
            
            # Get statistics
            stats = monitor.get_stats()
            assert stats.memory_rss_bytes > 0
            assert stats.thread_count >= 1
            
        finally:
            # Cleanup
            process.terminate()
            process.wait(timeout=5)
    
    def test_monitor_subprocess_termination(self):
        """Test monitoring subprocess that terminates"""
        # Start a short-lived subprocess
        process = subprocess.Popen(
            [sys.executable, "-c", "print('hello')"],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE
        )
        
        # Wait for it to finish
        process.wait(timeout=5)
        
        # Create monitor after process exits
        with pytest.raises(ValueError):
            ProcessMonitor(process.pid)
    
    def test_is_running_terminated_process(self):
        """Test is_running for terminated process"""
        # Start and immediately terminate subprocess
        process = subprocess.Popen(
            [sys.executable, "-c", "pass"],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE
        )
        
        pid = process.pid
        process.wait(timeout=5)
        
        # Try to check if it's running (may work briefly)
        # The process should not be running
        time.sleep(0.5)  # Give OS time to clean up
        
        try:
            monitor = ProcessMonitor(pid)
            # If monitor creation succeeds (race condition), 
            # is_running should return False
            assert not monitor.is_running()
        except ValueError:
            # Expected - process no longer exists
            pass
    
    def test_memory_tracking(self):
        """Test memory statistics tracking"""
        monitor = ProcessMonitor(os.getpid())
        
        stats1 = monitor.get_stats()
        
        # Allocate some memory
        data = [0] * 1000000  # Allocate ~8MB (assuming 8 bytes per int)
        
        time.sleep(0.1)
        stats2 = monitor.get_stats()
        
        # Memory should have increased
        assert stats2.memory_rss_bytes >= stats1.memory_rss_bytes
        
        # Keep reference to prevent GC
        _ = len(data)
    
    def test_thread_count(self):
        """Test thread count reporting"""
        import threading
        
        monitor = ProcessMonitor(os.getpid())
        
        stats1 = monitor.get_stats()
        initial_threads = stats1.thread_count
        
        # Create additional threads
        stop_event = threading.Event()
        
        def worker():
            stop_event.wait()
        
        threads = [threading.Thread(target=worker) for _ in range(3)]
        for t in threads:
            t.start()
        
        time.sleep(0.1)
        
        stats2 = monitor.get_stats()
        
        # Should have at least 3 more threads
        assert stats2.thread_count >= initial_threads + 3
        
        # Cleanup
        stop_event.set()
        for t in threads:
            t.join()
    
    def test_io_statistics(self):
        """Test I/O statistics reporting"""
        import tempfile
        
        monitor = ProcessMonitor(os.getpid())
        
        stats1 = monitor.get_stats()
        
        # Perform some I/O
        with tempfile.NamedTemporaryFile(mode='w', delete=False) as f:
            temp_path = f.name
            f.write("x" * 10000)  # Write 10KB
        
        # Read it back
        with open(temp_path, 'r') as f:
            _ = f.read()
        
        os.unlink(temp_path)
        
        stats2 = monitor.get_stats()
        
        # I/O should have increased (may be 0 on some platforms)
        assert stats2.io_write_bytes >= stats1.io_write_bytes
        assert stats2.io_read_bytes >= stats1.io_read_bytes
    
    def test_stats_timestamp(self):
        """Test statistics timestamp is recent"""
        monitor = ProcessMonitor(os.getpid())
        
        before = datetime.now()
        stats = monitor.get_stats()
        after = datetime.now()
        
        # Timestamp should be between before and after
        assert before <= stats.timestamp <= after
    
    def test_multiple_stat_calls(self):
        """Test multiple consecutive stat calls"""
        monitor = ProcessMonitor(os.getpid())
        
        stats_list = []
        for _ in range(5):
            stats = monitor.get_stats()
            stats_list.append(stats)
            time.sleep(0.05)
        
        # All should succeed
        assert len(stats_list) == 5
        
        # Timestamps should be increasing
        for i in range(1, len(stats_list)):
            assert stats_list[i].timestamp > stats_list[i-1].timestamp


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
